import json
import shutil
import subprocess
from pathlib import Path
from typing import Any
from urllib.parse import urljoin, urlparse

import httpx
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright

from app.config import settings

AXE_CDN_URL = "https://cdnjs.cloudflare.com/ajax/libs/axe-core/4.10.2/axe.min.js"


def _get_axe_source() -> str:
    """Load axe-core JS from local cache, downloading once if needed."""
    cache_path = settings.data_path / "axe.min.js"
    if cache_path.exists():
        return cache_path.read_text(encoding="utf-8")
    resp = httpx.get(AXE_CDN_URL, timeout=20.0)
    resp.raise_for_status()
    cache_path.write_text(resp.text, encoding="utf-8")
    return resp.text


def _same_origin(base_url: str, target_url: str) -> bool:
    b = urlparse(base_url)
    t = urlparse(target_url)
    return b.scheme == t.scheme and b.netloc == t.netloc


def _inject_base_href(html: str, base_url: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    if soup.head:
        existing = soup.head.find("base")
        if not existing:
            base_tag = soup.new_tag("base", href=base_url)
            soup.head.insert(0, base_tag)
    return str(soup)


def run_lighthouse_accessibility(url: str) -> float | None:
    """Run Lighthouse CLI for accessibility score (0-100) if installed."""
    if not settings.LIGHTHOUSE_ENABLED:
        return None
    if shutil.which("lighthouse") is None:
        return None

    try:
        cmd = [
            "lighthouse",
            url,
            "--only-categories=accessibility",
            "--output=json",
            "--quiet",
            '--chrome-flags=--headless --no-sandbox --disable-gpu',
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if proc.returncode != 0 or not proc.stdout:
            return None
        data = json.loads(proc.stdout)
        score = data.get("categories", {}).get("accessibility", {}).get("score")
        return round(score * 100, 1) if score is not None else None
    except Exception:
        return None


async def _run_custom_accessibility_checks(page) -> list[dict[str, Any]]:
    """Run additional WCAG 2.2 heuristic checks beyond axe-core."""
    return await page.evaluate(
        """() => {
            const extra = [];

            // 1. Generic or filename-like alt text
            const badAltRegex = /^(image|img|photo|picture|icon|logo|banner|graphic|\\d+|.*\\.(png|jpe?g|gif|webp|svg))$/i;
            const badImgs = Array.from(document.querySelectorAll('img[alt]')).filter(img => {
                const alt = (img.getAttribute('alt') || '').trim();
                return alt.length > 0 && badAltRegex.test(alt);
            });
            if (badImgs.length > 0) {
                extra.push({
                    id: 'non-descriptive-alt',
                    impact: 'serious',
                    tags: ['wcag2a', 'wcag111'],
                    description: 'Image has generic or filename-like alt text that does not describe its content.',
                    help: 'Replace generic alt text with a meaningful description.',
                    helpUrl: 'https://www.w3.org/WAI/WCAG22/Understanding/non-text-content.html',
                    nodes: badImgs.slice(0, 5).map(el => ({
                        target: [el.id ? '#' + el.id : 'img[alt="' + el.getAttribute('alt') + '"]'],
                        html: el.outerHTML.slice(0, 300)
                    }))
                });
            }

            // 2. Positive tabindex anti-pattern (tabindex > 0)
            const posTab = Array.from(document.querySelectorAll('[tabindex]')).filter(el => {
                const val = parseInt(el.getAttribute('tabindex'), 10);
                return !isNaN(val) && val > 0;
            });
            if (posTab.length > 0) {
                extra.push({
                    id: 'positive-tabindex',
                    impact: 'moderate',
                    tags: ['wcag2a', 'wcag243'],
                    description: 'Avoid positive tabindex values (> 0) as they disrupt natural keyboard focus order.',
                    help: 'Use tabindex="0" or native semantic HTML elements instead.',
                    helpUrl: 'https://www.w3.org/WAI/WCAG22/Understanding/focus-order.html',
                    nodes: posTab.slice(0, 5).map(el => ({
                        target: [el.id ? '#' + el.id : el.tagName.toLowerCase() + '[tabindex]'],
                        html: el.outerHTML.slice(0, 300)
                    }))
                });
            }

            // 3. Clickable non-semantic elements (div/span with onclick but no role/tabindex)
            const clickableDivs = Array.from(document.querySelectorAll('div[onclick], span[onclick]')).filter(el => {
                return !el.hasAttribute('role') || !el.hasAttribute('tabindex');
            });
            if (clickableDivs.length > 0) {
                extra.push({
                    id: 'clickable-non-semantic',
                    impact: 'critical',
                    tags: ['wcag2a', 'wcag211', 'wcag412'],
                    description: 'Clickable <div> or <span> lacks keyboard accessibility (role="button" and tabindex="0").',
                    help: 'Use a native <button> or add role="button" and tabindex="0".',
                    helpUrl: 'https://www.w3.org/WAI/WCAG22/Understanding/keyboard.html',
                    nodes: clickableDivs.slice(0, 5).map(el => ({
                        target: [el.id ? '#' + el.id : el.tagName.toLowerCase() + '[onclick]'],
                        html: el.outerHTML.slice(0, 300)
                    }))
                });
            }

            return extra;
        }"""
    )


async def _run_axe_on_page(page) -> dict[str, Any]:
    axe_source = _get_axe_source()
    await page.add_script_tag(content=axe_source)
    result = await page.evaluate(
        """async () => {
            return await axe.run(document, {
                runOnly: {
                    type: 'tag',
                    values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa', 'wcag22aa']
                }
            });
        }"""
    )
    try:
        custom_violations = await _run_custom_accessibility_checks(page)
        if custom_violations:
            result.setdefault("violations", []).extend(custom_violations)
    except Exception:
        pass
    return result


async def crawl_and_scan(start_url: str, max_pages: int, scan_dir: Path) -> list[dict[str, Any]]:
    """Crawl up to max_pages same-origin URLs and run axe-core + snapshot + screenshot."""
    scan_dir.mkdir(parents=True, exist_ok=True)
    visited: set[str] = set()
    queue: list[str] = [start_url]
    results: list[dict[str, Any]] = []

    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1280, "height": 800},
            bypass_csp=True,
        )

        while queue and len(results) < max_pages:
            current_url = queue.pop(0).split("#")[0]
            if current_url in visited:
                continue
            visited.add(current_url)

            page = await context.new_page()
            try:
                await page.goto(current_url, wait_until="networkidle", timeout=30000)
                title = await page.title()
                raw_html = await page.content()
                snapshot_html = _inject_base_href(raw_html, current_url)

                axe_result = await _run_axe_on_page(page)

                page_idx = len(results) + 1
                screenshot_path = scan_dir / f"page_{page_idx}_before.png"
                await page.screenshot(path=str(screenshot_path), full_page=True)

                # Discover same-origin links
                links = await page.evaluate(
                    """() => Array.from(document.querySelectorAll('a[href]'))
                        .map(a => a.getAttribute('href'))"""
                )
                for href in links:
                    if not href or href.startswith(("mailto:", "tel:", "javascript:")):
                        continue
                    abs_url = urljoin(current_url, href).split("#")[0]
                    if _same_origin(start_url, abs_url) and abs_url not in visited and abs_url not in queue:
                        queue.append(abs_url)

                results.append(
                    {
                        "url": current_url,
                        "title": title,
                        "original_html": snapshot_html,
                        "before_screenshot_path": str(screenshot_path),
                        "axe_raw_before": axe_result,
                    }
                )
            except Exception as exc:
                results.append(
                    {
                        "url": current_url,
                        "title": "Scan Error",
                        "original_html": f"<html><body><p>Error scanning {current_url}: {exc}</p></body></html>",
                        "before_screenshot_path": None,
                        "axe_raw_before": {"violations": [], "passes": []},
                    }
                )
            finally:
                await page.close()

        await browser.close()

    return results


async def revalidate_html_with_axe(
    url: str, patches: list[dict[str, str]], patched_html: str, screenshot_path: Path
) -> dict[str, Any]:
    """Load live URL in Playwright, inject patches, re-run axe-core, and capture after screenshot."""
    screenshot_path.parent.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        context = await browser.new_context(
            viewport={"width": 1280, "height": 800},
            bypass_csp=True,
        )
        page = await context.new_page()
        try:
            try:
                await page.goto(url, wait_until="networkidle", timeout=25000)
            except Exception:
                await page.set_content(patched_html, wait_until="networkidle", timeout=20000)

            css_blocks = [pt["suggested_code"] for pt in patches if pt.get("patch_type") == "css" and pt.get("suggested_code")]
            if css_blocks:
                await page.add_style_tag(content="\n".join(css_blocks))

            html_patches = [pt for pt in patches if pt.get("patch_type") == "html" and pt.get("target_selector") and pt.get("suggested_code")]
            if html_patches:
                await page.evaluate(
                    """(items) => {
                        for (const item of items) {
                            try {
                                const el = document.querySelector(item.target_selector);
                                if (el) el.outerHTML = item.suggested_code;
                            } catch (e) {}
                        }
                    }""",
                    html_patches,
                )

            js_blocks = [pt["suggested_code"] for pt in patches if pt.get("patch_type") == "js" and pt.get("suggested_code")]
            for js in js_blocks:
                await page.evaluate(js)

            axe_result = await _run_axe_on_page(page)
            await page.screenshot(path=str(screenshot_path), full_page=True)
            return axe_result
        finally:
            await browser.close()
