import json
import re
from typing import Any

import tinycss2
from bs4 import BeautifulSoup
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.config import settings
from app.services.rag import retrieve_wcag_context


def _fallback_patch(rule_id: str, target_selector: str, html_snippet: str) -> dict[str, Any]:
    """Deterministic fallback when Grok API key is not configured or unavailable."""
    if rule_id == "image-alt":
        fixed = re.sub(r"<img\b(?![^>]*\balt=)", '<img alt="Descriptive image"', html_snippet, count=1)
        return {
            "patch_type": "html",
            "suggested_code": fixed,
            "explanation": "Added a descriptive alt attribute to satisfy WCAG 2.2 SC 1.1.1.",
        }
    if rule_id == "color-contrast":
        return {
            "patch_type": "css",
            "suggested_code": f"{target_selector} {{ color: #111827 !important; background-color: #ffffff !important; }}",
            "explanation": "Increased text-to-background contrast ratio above 4.5:1 (WCAG 2.2 SC 1.4.3).",
        }
    if rule_id in ("button-name", "link-name"):
        fixed = re.sub(
            r"<(button|a)\b(?![^>]*\baria-label=)",
            r'<\1 aria-label="Accessible action"',
            html_snippet,
            count=1,
        )
        return {
            "patch_type": "html",
            "suggested_code": fixed,
            "explanation": "Added aria-label so assistive technologies can announce the control's purpose.",
        }
    if rule_id == "html-has-lang":
        return {
            "patch_type": "html",
            "suggested_code": '<html lang="en">',
            "explanation": "Added lang=\"en\" to the root <html> element (WCAG 2.2 SC 3.1.1).",
        }
    if rule_id == "target-size":
        return {
            "patch_type": "css",
            "suggested_code": f"{target_selector} {{ min-width: 24px !important; min-height: 24px !important; display: inline-flex; align-items: center; justify-content: center; }}",
            "explanation": "Increased interactive target size to at least 24x24 CSS pixels (WCAG 2.2 SC 2.5.8).",
        }
    return {
        "patch_type": "css",
        "suggested_code": f"{target_selector}:focus-visible {{ outline: 2px solid #2563eb; outline-offset: 2px; }}",
        "explanation": f"Applied accessible focus/styling patch for rule '{rule_id}'.",
    }


def generate_repair_patch(
    rule_id: str,
    impact: str,
    description: str,
    target_selector: str,
    html_snippet: str,
) -> dict[str, Any]:
    """Use RAG + Grok API to generate a targeted HTML, CSS, or JS accessibility patch."""
    rag_refs = retrieve_wcag_context(rule_id, description, k=2)
    rag_text = "\n\n".join(f"[{r['wcag']}]\n{r['content']}" for r in rag_refs)

    if not settings.GROK_API_KEY or settings.GROK_API_KEY == "your_grok_api_key_here":
        patch = _fallback_patch(rule_id, target_selector, html_snippet)
        patch["rag_references"] = rag_refs
        return patch

    llm = ChatOpenAI(
        api_key=settings.GROK_API_KEY,
        base_url=settings.GROK_BASE_URL,
        model=settings.GROK_MODEL,
        temperature=0.1,
    )

    system_prompt = (
        "You are a senior web accessibility engineer. Fix the WCAG 2.2 violation using the provided "
        "WCAG reference. Return ONLY valid JSON with keys: "
        '"patch_type" ("html" | "css" | "js"), '
        '"suggested_code" (for html: the corrected HTML element; for css: valid CSS rule targeting the selector; '
        'for js: minimal DOM script), and '
        '"explanation" (concise 1-2 sentence explanation). '
        "Never delete or hide the element to bypass the rule."
    )

    user_prompt = (
        f"Rule ID: {rule_id} (Impact: {impact})\n"
        f"Description: {description}\n"
        f"Target CSS Selector: {target_selector}\n"
        f"Original HTML:\n{html_snippet}\n\n"
        f"WCAG 2.2 Context:\n{rag_text}"
    )

    try:
        response = llm.invoke([SystemMessage(content=system_prompt), HumanMessage(content=user_prompt)])
        raw = response.content.strip()
        # Strip markdown code fences if present
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.DOTALL).strip()
        parsed = json.loads(raw)
        if parsed.get("patch_type") == "css":
            # Validate CSS syntax with tinycss2
            rules = tinycss2.parse_stylesheet(parsed["suggested_code"], skip_whitespace=True)
            if not rules:
                raise ValueError("Empty CSS generated")
        parsed["rag_references"] = rag_refs
        return parsed
    except Exception:
        patch = _fallback_patch(rule_id, target_selector, html_snippet)
        patch["rag_references"] = rag_refs
        return patch


def apply_patches_to_html(original_html: str, patches: list[dict[str, str]]) -> str:
    """Apply HTML, CSS, and JS patches to a page's HTML snapshot."""
    soup = BeautifulSoup(original_html, "html.parser")
    css_blocks: list[str] = []
    js_blocks: list[str] = []

    for p in patches:
        ptype = p.get("patch_type", "html")
        selector = p.get("target_selector", "")
        code = p.get("suggested_code", "")
        if not code:
            continue

        if ptype == "css":
            css_blocks.append(code)
        elif ptype == "js":
            js_blocks.append(code)
        elif ptype == "html" and selector:
            try:
                el = soup.select_one(selector)
                if el:
                    new_el = BeautifulSoup(code, "html.parser")
                    if new_el.contents:
                        el.replace_with(new_el.contents[0])
            except Exception:
                continue

    if css_blocks and soup.head:
        style_tag = soup.new_tag("style", attrs={"data-web-accessor": "true"})
        style_tag.string = "\n".join(css_blocks)
        soup.head.append(style_tag)

    if js_blocks and soup.body:
        script_tag = soup.new_tag("script", attrs={"data-web-accessor": "true"})
        script_tag.string = "\n".join(js_blocks)
        soup.body.append(script_tag)

    return str(soup)
