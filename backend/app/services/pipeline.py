import asyncio
from datetime import datetime, timezone
from pathlib import Path

from app.config import settings
from app.database import SessionLocal
from app.models import CodePatch, PageScan, Scan, Violation
from app.services.repair import apply_patches_to_html, generate_repair_patch
from app.services.scanner import (
    crawl_and_scan,
    revalidate_html_with_axe,
    run_lighthouse_accessibility,
)


def _compute_score(axe_result: dict) -> float:
    violations = len(axe_result.get("violations", []))
    passes = len(axe_result.get("passes", []))
    total = violations + passes
    if total == 0:
        return 100.0
    return round((passes / total) * 100, 1)


async def _run_pipeline_async(scan_id: int, run_lighthouse: bool = True) -> None:
    db = SessionLocal()
    try:
        scan = db.query(Scan).filter(Scan.id == scan_id).first()
        if not scan:
            return

        scan.status = "scanning"
        db.commit()

        scan_dir = settings.data_path / f"scan_{scan.id}"
        scanned_pages = await crawl_and_scan(scan.url, scan.max_pages, scan_dir)

        total_violations = 0
        fixed_violations = 0
        scores_before: list[float] = []
        scores_after: list[float] = []

        lh_score = run_lighthouse_accessibility(scan.url) if run_lighthouse else None

        scan.status = "repairing"
        db.commit()

        for idx, pdata in enumerate(scanned_pages, start=1):
            axe_before = pdata["axe_raw_before"]
            scores_before.append(_compute_score(axe_before))

            page_rec = PageScan(
                scan_id=scan.id,
                url=pdata["url"],
                title=pdata["title"],
                original_html=pdata["original_html"],
                before_screenshot_path=pdata["before_screenshot_path"],
                lighthouse_score_before=lh_score if idx == 1 else None,
                axe_raw_before=axe_before,
            )
            db.add(page_rec)
            db.commit()
            db.refresh(page_rec)

            page_patches: list[dict[str, str]] = []

            for v in axe_before.get("violations", []):
                rule_id = v.get("id", "unknown")
                impact = v.get("impact") or "moderate"
                wcag_tags = v.get("tags", [])
                description = v.get("description", "")
                help_text = v.get("help", "")
                help_url = v.get("helpUrl", "")

                for node in v.get("nodes", [])[:5]:  # cap nodes per rule for speed
                    target_list = node.get("target", [])
                    selector = target_list[0] if target_list else "body"
                    html_snippet = node.get("html", "")

                    v_rec = Violation(
                        page_id=page_rec.id,
                        rule_id=rule_id,
                        impact=impact,
                        wcag_tags=wcag_tags,
                        description=description,
                        help_text=help_text,
                        help_url=help_url,
                        target_selector=selector,
                        html_snippet=html_snippet,
                        status="open",
                    )
                    db.add(v_rec)
                    db.commit()
                    db.refresh(v_rec)
                    total_violations += 1

                    patch_data = generate_repair_patch(
                        rule_id=rule_id,
                        impact=impact,
                        description=description,
                        target_selector=selector,
                        html_snippet=html_snippet,
                    )
                    patch_rec = CodePatch(
                        violation_id=v_rec.id,
                        patch_type=patch_data["patch_type"],
                        target_selector=selector,
                        original_code=html_snippet,
                        suggested_code=patch_data["suggested_code"],
                        explanation=patch_data.get("explanation", ""),
                        rag_references=patch_data.get("rag_references", []),
                        approval_status="pending",
                    )
                    db.add(patch_rec)
                    v_rec.status = "patched"
                    db.commit()

                    page_patches.append(
                        {
                            "patch_type": patch_data["patch_type"],
                            "target_selector": selector,
                            "suggested_code": patch_data["suggested_code"],
                        }
                    )

            # Apply patches & revalidate with Playwright + axe-core
            scan.status = "validating"
            db.commit()

            improved_html = apply_patches_to_html(pdata["original_html"], page_patches)
            page_rec.improved_html = improved_html

            after_shot = scan_dir / f"page_{idx}_after.png"
            try:
                axe_after = await revalidate_html_with_axe(
                    pdata["url"], page_patches, improved_html, after_shot
                )
                page_rec.after_screenshot_path = str(after_shot)
                page_rec.axe_raw_after = axe_after
                scores_after.append(_compute_score(axe_after))

                remaining_rules = {
                    (rv.get("id"), (n.get("target") or [""])[0])
                    for rv in axe_after.get("violations", [])
                    for n in rv.get("nodes", [])
                }
                for v_rec in page_rec.violations:
                    if (v_rec.rule_id, v_rec.target_selector) not in remaining_rules:
                        v_rec.status = "verified"
                        for p_rec in v_rec.patches:
                            p_rec.validation_passed = 1
                        fixed_violations += 1
                    else:
                        v_rec.status = "failed"
            except Exception:
                scores_after.append(scores_before[-1])

            db.commit()

        scan.total_pages = len(scanned_pages)
        scan.total_violations = total_violations
        scan.fixed_violations = fixed_violations
        scan.accessibility_score_before = (
            round(sum(scores_before) / len(scores_before), 1) if scores_before else 100.0
        )
        scan.accessibility_score_after = (
            round(sum(scores_after) / len(scores_after), 1) if scores_after else 100.0
        )
        scan.status = "completed"
        scan.completed_at = datetime.now(timezone.utc)
        db.commit()
    except Exception as exc:
        scan = db.query(Scan).filter(Scan.id == scan_id).first()
        if scan:
            scan.status = "failed"
            scan.error_message = str(exc)
            db.commit()
    finally:
        db.close()


def execute_scan_pipeline(scan_id: int, run_lighthouse: bool = True) -> None:
    """Sync entrypoint for Celery worker or FastAPI BackgroundTasks."""
    asyncio.run(_run_pipeline_async(scan_id, run_lighthouse=run_lighthouse))
