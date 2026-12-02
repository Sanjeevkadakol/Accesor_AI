import html
from io import BytesIO
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models import Scan


def generate_scan_pdf(scan: Scan) -> bytes:
    """Generate a downloadable PDF accessibility assessment report."""
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=letter, title="Web Accessor Accessibility Report")
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("Web Accessor — WCAG 2.2 Accessibility Report", styles["Title"]))
    elements.append(Spacer(1, 12))
    elements.append(Paragraph(f"<b>Target URL:</b> {scan.url}", styles["Normal"]))
    elements.append(Paragraph(f"<b>Status:</b> {scan.status}", styles["Normal"]))
    elements.append(Paragraph(f"<b>Pages Scanned:</b> {scan.total_pages}", styles["Normal"]))
    elements.append(Paragraph(f"<b>Total Violations Found:</b> {scan.total_violations}", styles["Normal"]))
    elements.append(Paragraph(f"<b>Fixed Violations:</b> {scan.fixed_violations}", styles["Normal"]))

    if scan.accessibility_score_before is not None:
        elements.append(
            Paragraph(
                f"<b>Accessibility Score (Before -> After):</b> "
                f"{scan.accessibility_score_before}% -> {scan.accessibility_score_after or 'N/A'}%",
                styles["Normal"],
            )
        )
    elements.append(Spacer(1, 18))

    for page in scan.pages:
        elements.append(Paragraph(f"Page: {page.url}", styles["Heading2"]))
        if not page.violations:
            elements.append(Paragraph("No WCAG 2.2 violations detected on this page.", styles["Normal"]))
            elements.append(Spacer(1, 10))
            continue

        table_data = [["Rule ID", "Impact", "Status", "Target Selector", "AI Repair / Suggested Fix"]]
        cell_style = styles["Normal"]
        cell_style.fontSize = 7.5
        cell_style.leading = 9.5

        for v in page.violations:
            patch_text = "No patch generated"
            if v.patches:
                p = v.patches[0]
                code_preview = (p.suggested_code[:120] + "...") if len(p.suggested_code) > 120 else p.suggested_code
                expl = (p.explanation[:100] + "...") if p.explanation and len(p.explanation) > 100 else (p.explanation or "")
                patch_text = f"<b>[{html.escape(p.patch_type.upper())}]</b> {html.escape(expl)}<br/><font name='Courier' size='6.5'>{html.escape(code_preview)}</font>"

            sel = (v.target_selector[:40] + "...") if len(v.target_selector) > 40 else v.target_selector
            table_data.append(
                [
                    Paragraph(html.escape(v.rule_id), cell_style),
                    Paragraph(html.escape(v.impact), cell_style),
                    Paragraph(html.escape(v.status), cell_style),
                    Paragraph(html.escape(sel), cell_style),
                    Paragraph(patch_text, cell_style),
                ]
            )

        table = Table(table_data, colWidths=[75, 48, 48, 120, 210])
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        elements.append(table)
        elements.append(Spacer(1, 14))

    doc.build(elements)
    return buffer.getvalue()
