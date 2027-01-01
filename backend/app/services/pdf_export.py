"""PDF report generation (SRS FR-54).

Requires reportlab (included in requirements.txt).
Falls back gracefully if reportlab is not yet installed.
"""

from __future__ import annotations

import io
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Category, Complaint, Feedback, Organization


def _safe_reportlab():
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.platypus import (
            HRFlowable,
            Paragraph,
            SimpleDocTemplate,
            Spacer,
            Table,
            TableStyle,
        )
        return colors, A4, getSampleStyleSheet, ParagraphStyle, cm, HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
    except ImportError:
        return None


def generate_complaint_report(db: Session, *, user, scope: str) -> bytes:
    rl = _safe_reportlab()
    if rl is None:
        raise RuntimeError("reportlab is not installed. Run: pip install reportlab")

    colors, A4, getSampleStyleSheet, ParagraphStyle, cm, HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle = rl

    conditions = []
    if scope == "citizen":
        conditions.append(Complaint.user_id == user.user_id)
    elif scope == "organization":
        from app.services.complaints import _org_ids_of
        org_ids = list(_org_ids_of(user))
        if "SUPER_ADMIN" not in {ur.role.role_name for ur in user.roles}:
            if org_ids:
                conditions.append(Complaint.organization_id.in_(org_ids))
            else:
                conditions.append(Complaint.complaint_id.is_(None))

    complaints = db.execute(
        select(Complaint, Category)
        .join(Category, Complaint.category_id == Category.category_id)
        .where(*conditions)
        .order_by(Complaint.created_at.desc())
    ).all()

    status_counts = {}
    for c, _ in complaints:
        status_counts[c.status] = status_counts.get(c.status, 0) + 1

    avg_rating = db.scalar(select(func.avg(Feedback.rating))) or 0

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                             leftMargin=2*cm, rightMargin=2*cm,
                             topMargin=2*cm, bottomMargin=2*cm)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("title", parent=styles["Title"], fontSize=20,
                                  textColor=colors.HexColor("#1e51b4"))
    heading_style = ParagraphStyle("heading", parent=styles["Heading2"],
                                    textColor=colors.HexColor("#1e51b4"))
    normal = styles["Normal"]

    story = []

    # Header
    story.append(Paragraph("CivicEye", title_style))
    story.append(Paragraph("Complaint Activity Report", styles["Heading1"]))
    story.append(Paragraph(
        f"Generated: {datetime.now().strftime('%d %B %Y at %H:%M')} · "
        f"Scope: {scope.replace('_', ' ').title()}", normal))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cbd5e1")))
    story.append(Spacer(1, 0.4*cm))

    # Summary stats
    story.append(Paragraph("Summary", heading_style))
    summary_data = [
        ["Total complaints", str(len(complaints))],
        ["Resolved / Closed", str(status_counts.get("RESOLVED", 0) + status_counts.get("CLOSED", 0))],
        ["Pending (Submitted/Under Review/Verified)", str(
            sum(status_counts.get(s, 0) for s in ("SUBMITTED", "UNDER_REVIEW", "VERIFIED")))],
        ["In Progress", str(status_counts.get("IN_PROGRESS", 0))],
        ["Rejected", str(status_counts.get("REJECTED", 0))],
        ["Withdrawn", str(status_counts.get("WITHDRAWN", 0))],
        ["Average citizen rating", f"{float(avg_rating):.1f} / 5" if avg_rating else "No ratings yet"],
    ]
    summary_table = Table(summary_data, colWidths=[10*cm, 6*cm])
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eff6ff")),
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(summary_table)
    story.append(Spacer(1, 0.6*cm))

    # By status breakdown
    if status_counts:
        story.append(Paragraph("Complaints by Status", heading_style))
        status_data = [["Status", "Count"]] + sorted(status_counts.items(), key=lambda x: -x[1])
        status_table = Table(status_data, colWidths=[10*cm, 6*cm])
        status_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e51b4")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
            ("FONTSIZE", (0, 0), (-1, -1), 10),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(status_table)
        story.append(Spacer(1, 0.6*cm))

    # Complaint listing
    story.append(Paragraph("Complaint Details", heading_style))
    table_data = [["Reference", "Title", "Category", "Status", "Priority", "Date"]]
    for complaint, category in complaints[:100]:  # cap at 100 rows for readability
        table_data.append([
            complaint.reference_number,
            (complaint.title[:40] + "…") if len(complaint.title) > 40 else complaint.title,
            category.category_name,
            complaint.status.replace("_", " ").title(),
            complaint.priority,
            complaint.created_at.strftime("%d/%m/%Y") if complaint.created_at else "",
        ])
    listing_table = Table(table_data, colWidths=[2.8*cm, 5.5*cm, 3.5*cm, 2.5*cm, 1.8*cm, 2.5*cm])
    listing_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e51b4")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#e2e8f0")),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(listing_table)

    if len(complaints) > 100:
        story.append(Spacer(1, 0.3*cm))
        story.append(Paragraph(
            f"Note: Showing first 100 of {len(complaints)} complaints. "
            "Use the CSV export for the full dataset.", normal))

    story.append(Spacer(1, 0.6*cm))
    story.append(HRFlowable(width="100%", thickness=1, color=colors.HexColor("#cbd5e1")))
    story.append(Spacer(1, 0.2*cm))
    story.append(Paragraph(
        "CivicEye · Intelligent Public Problem Reporting and Resolution Platform · "
        "Pilot: Shikarpur, Sindh, Pakistan",
        ParagraphStyle("footer", parent=normal, fontSize=8, textColor=colors.HexColor("#94a3b8"))))

    doc.build(story)
    return buffer.getvalue()
