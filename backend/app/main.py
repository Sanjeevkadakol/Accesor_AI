import httpx
from pathlib import Path
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, Response
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from app.config import settings
from app.database import Base, engine, get_db
from app.models import CodePatch, PageScan, Scan
from app.schemas import CodePatchOut, PatchApprovalUpdate, ScanCreate, ScanDetailOut, ScanOut
from app.services.pipeline import execute_scan_pipeline
from app.services.report import generate_scan_pdf

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Web Accessor API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Serve screenshots & artifacts
settings.data_path.mkdir(parents=True, exist_ok=True)
app.mount("/data", StaticFiles(directory=str(settings.data_path)), name="data")


@app.get("/api/health")
def health():
    return {"status": "ok", "use_celery": settings.USE_CELERY}


@app.post("/api/scans", response_model=ScanOut)
def create_scan(payload: ScanCreate, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    target_url = str(payload.url)
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
    try:
        resp = httpx.head(target_url, headers=headers, timeout=8.0, follow_redirects=True)
        if resp.status_code >= 400 and resp.status_code != 403:
            resp = httpx.get(target_url, headers=headers, timeout=8.0, follow_redirects=True)
        if resp.status_code >= 400 and resp.status_code != 403:
            raise HTTPException(
                status_code=400,
                detail=f"URL returned HTTP {resp.status_code} and cannot be scanned.",
            )
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=400,
            detail=f"URL is unreachable or invalid: {exc}",
        )

    scan = Scan(
        url=target_url,
        max_pages=min(max(payload.max_pages, 1), settings.MAX_CRAWL_PAGES),
        status="pending",
    )
    db.add(scan)
    db.commit()
    db.refresh(scan)

    if settings.USE_CELERY:
        from app.workers.celery_app import run_scan_task

        run_scan_task.delay(scan.id, payload.run_lighthouse)
    else:
        background_tasks.add_task(execute_scan_pipeline, scan.id, payload.run_lighthouse)

    return scan


@app.get("/api/scans", response_model=list[ScanOut])
def list_scans(db: Session = Depends(get_db)):
    return db.query(Scan).order_by(Scan.created_at.desc()).limit(50).all()


@app.get("/api/scans/{scan_id}", response_model=ScanDetailOut)
def get_scan(scan_id: int, db: Session = Depends(get_db)):
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    return scan


@app.get("/api/pages/{page_id}/preview/{kind}", response_class=HTMLResponse)
def preview_page_html(
    page_id: int, kind: str, highlight: bool = False, db: Session = Depends(get_db)
):
    page = db.query(PageScan).filter(PageScan.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    html = page.improved_html if kind == "improved" else page.original_html
    if not html:
        return HTMLResponse(content="<html><body>No snapshot available</body></html>")
    if kind == "improved" and highlight and page.violations:
        selectors = [v.target_selector for v in page.violations if v.target_selector]
        if selectors:
            css_rules = "\n".join(
                f"{sel} {{ outline: 3px dashed #000000 !important; box-shadow: 0 0 0 5px #ffffff !important; }}"
                for sel in selectors[:40]
            )
            highlight_tag = f"<style data-web-accessor-highlight='true'>{css_rules}</style>"
            html = html.replace("</head>", f"{highlight_tag}</head>") if "</head>" in html else html + highlight_tag
    return HTMLResponse(content=html)


@app.patch("/api/patches/{patch_id}", response_model=CodePatchOut)
def update_patch_approval(
    patch_id: int, payload: PatchApprovalUpdate, db: Session = Depends(get_db)
):
    patch = db.query(CodePatch).filter(CodePatch.id == patch_id).first()
    if not patch:
        raise HTTPException(status_code=404, detail="Patch not found")
    if payload.approval_status not in ("pending", "approved", "rejected"):
        raise HTTPException(status_code=400, detail="Invalid approval_status")
    patch.approval_status = payload.approval_status
    if payload.suggested_code is not None:
        patch.suggested_code = payload.suggested_code
    db.commit()
    db.refresh(patch)
    return patch


@app.post("/api/pages/{page_id}/revalidate")
async def revalidate_page(page_id: int, db: Session = Depends(get_db)):
    from app.services.repair import apply_patches_to_html
    from app.services.scanner import revalidate_html_with_axe

    page = db.query(PageScan).filter(PageScan.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")

    patches = []
    for v in page.violations:
        for p in v.patches:
            if p.approval_status != "rejected":
                patches.append(
                    {
                        "patch_type": p.patch_type,
                        "target_selector": p.target_selector,
                        "suggested_code": p.suggested_code,
                    }
                )

    improved_html = apply_patches_to_html(page.original_html or "", patches)
    page.improved_html = improved_html

    shot_path = (
        Path(page.after_screenshot_path)
        if page.after_screenshot_path
        else settings.data_path / f"scan_{page.scan_id}" / f"page_{page.id}_after.png"
    )
    axe_after = await revalidate_html_with_axe(page.url, patches, improved_html, shot_path)
    page.after_screenshot_path = str(shot_path)
    page.axe_raw_after = axe_after

    remaining = {
        (rv.get("id"), (n.get("target") or [""])[0])
        for rv in axe_after.get("violations", [])
        for n in rv.get("nodes", [])
    }
    fixed_count = 0
    for v in page.violations:
        if (v.rule_id, v.target_selector) not in remaining:
            v.status = "verified"
            for p in v.patches:
                p.validation_passed = 1
            fixed_count += 1
        else:
            v.status = "failed"
    db.commit()
    return {"status": "revalidated", "fixed_violations": fixed_count}


@app.get("/api/scans/{scan_id}/report.pdf")
def download_pdf_report(scan_id: int, db: Session = Depends(get_db)):
    scan = db.query(Scan).filter(Scan.id == scan_id).first()
    if not scan:
        raise HTTPException(status_code=404, detail="Scan not found")
    pdf_bytes = generate_scan_pdf(scan)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="accessibility_report_{scan_id}.pdf"'},
    )


@app.get("/api/pages/{page_id}/download")
def download_improved_html(page_id: int, db: Session = Depends(get_db)):
    page = db.query(PageScan).filter(PageScan.id == page_id).first()
    if not page:
        raise HTTPException(status_code=404, detail="Page not found")
    return Response(
        content=page.improved_html or page.original_html or "",
        media_type="text/html",
        headers={"Content-Disposition": f'attachment; filename="improved_page_{page_id}.html"'},
    )
