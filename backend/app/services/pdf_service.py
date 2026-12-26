"""
Care Advice Report PDF Generation Service
Generates professional, printable, and downloadable Care Advice Reports using ReportLab.
Includes:
- Patient details, intake answers, uploaded image
- AI assessment results, confidence, and risk level
- Prominent Emergency alerts (if triggered)
- Structured clinical recommendations
- Mandatory non-diagnosis and non-prescription disclaimers
"""

import io
from pathlib import Path
from typing import Dict, Any
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage, KeepTogether, HRFlowable
)
from backend.app.core.config import IMAGES_DIR

def generate_care_advice_pdf(assessment: Dict[str, Any]) -> io.BytesIO:
    """
    Constructs a professional Care Advice Report PDF in memory.
    Returns a BytesIO stream containing the generated PDF document.
    """
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        rightMargin=36,
        leftMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()

    # Custom typography styles
    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=20,
        leading=24,
        textColor=colors.HexColor("#1e293b"),
        alignment=0
    )

    subtitle_style = ParagraphStyle(
        "DocSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#64748b")
    )

    h2_style = ParagraphStyle(
        "Heading2Custom",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=16,
        textColor=colors.HexColor("#0f172a"),
        spaceBefore=10,
        spaceAfter=4
    )

    body_style = ParagraphStyle(
        "BodyCustom",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#334155")
    )

    bold_label_style = ParagraphStyle(
        "BoldLabel",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#1e293b")
    )

    alert_style = ParagraphStyle(
        "AlertText",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#991b1b")
    )

    disclaimer_style = ParagraphStyle(
        "DisclaimerText",
        parent=styles["Normal"],
        fontName="Helvetica-Oblique",
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#475569")
    )

    story = []

    # Header section
    story.append(Paragraph("SKIN HEALTH ASSESSMENT", subtitle_style))
    story.append(Paragraph("Care Advice Report", title_style))
    story.append(Paragraph(f"Generated: {assessment.get('created_at', 'N/A')}  |  ID: {assessment.get('id', 'N/A')[:8]}", subtitle_style))
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#0284c7"), spaceAfter=12))

    # Emergency Alert Banner if triggered
    if assessment.get("emergency_triggered", False):
        emergency_msgs = assessment.get("emergency_messages", [])
        msgs_str = "<br/>• " + "<br/>• ".join(emergency_msgs) if emergency_msgs else "Critical red-flag symptoms reported."
        alert_content = (
            f"<b>CRITICAL EMERGENCY WARNING:</b><br/>"
            f"Immediate emergency medical attention is strongly advised based on the following reported warning signs:{msgs_str}<br/>"
            f"<b>Action:</b> Call emergency medical services (911 / 1122) or report to the nearest hospital emergency room immediately."
        )
        alert_table = Table(
            [[Paragraph(alert_content, alert_style)]],
            colWidths=[540]
        )
        alert_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#fee2e2")),
            ("BORDER", (0, 0), (-1, -1), 1.5, colors.HexColor("#ef4444")),
            ("PADDING", (0, 0), (-1, -1), 10),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE")
        ]))
        story.append(alert_table)
        story.append(Spacer(1, 12))

    # Patient & Intake Info Table
    intake = assessment.get("intake_data", {})
    patient_name = intake.get("patient_name") or assessment.get("patient_name", "Anonymous")
    age_group = (intake.get("age_group") or "Not specified").replace("_", " ").title()
    gender = (intake.get("gender") or "Not specified").capitalize()
    duration = (intake.get("duration") or "Not specified").capitalize()
    recent_change = (intake.get("recent_change") or "Not specified").capitalize()
    body_area = (intake.get("body_area") or "Not specified").capitalize()
    symptoms_list = intake.get("symptoms", [])
    symptoms_str = ", ".join([s.replace("_", " ").title() for s in symptoms_list]) if symptoms_list else "None reported"

    patient_table_data = [
        [
            Paragraph("<b>Patient Name:</b>", bold_label_style),
            Paragraph(patient_name, body_style),
            Paragraph("<b>Age Group:</b>", bold_label_style),
            Paragraph(age_group, body_style)
        ],
        [
            Paragraph("<b>Gender:</b>", bold_label_style),
            Paragraph(gender, body_style),
            Paragraph("<b>Body Area:</b>", bold_label_style),
            Paragraph(body_area, body_style)
        ],
        [
            Paragraph("<b>Duration:</b>", bold_label_style),
            Paragraph(duration, body_style),
            Paragraph("<b>Recent Change:</b>", bold_label_style),
            Paragraph(recent_change, body_style)
        ],
        [
            Paragraph("<b>Symptoms:</b>", bold_label_style),
            Paragraph(symptoms_str, body_style),
            Paragraph("", body_style),
            Paragraph("", body_style)
        ]
    ]

    patient_table = Table(patient_table_data, colWidths=[100, 170, 100, 170])
    patient_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e2e8f0")),
        ("PADDING", (0, 0), (-1, -1), 5),
        ("VALIGN", (0, 0), (-1, -1), "TOP")
    ]))

    story.append(Paragraph("Patient & Intake Summary", h2_style))
    story.append(patient_table)
    story.append(Spacer(1, 12))

    # Assessment & Photo Side-by-Side or Sequential Block
    risk_level = assessment.get("risk_level", "Medium")
    risk_color = "#dc2626" if risk_level == "High" else ("#d97706" if risk_level == "Medium" else "#16a34a")
    confidence = assessment.get("model_confidence", 0.0)
    conf_label = assessment.get("confidence_label", "Moderate Confidence")
    pred_display = assessment.get("predicted_class_display", "Under Review")
    is_abstained = assessment.get("is_abstained", False)

    # Prepare Image flowable
    img_filename = assessment.get("image_filename", "")
    img_flowable = None
    if img_filename:
        img_path = IMAGES_DIR / img_filename
        if img_path.exists():
            try:
                # Resize image proportionally to fit roughly 160x160
                img_flowable = RLImage(str(img_path), width=160, height=160)
            except Exception as e:
                print(f"Error loading image into PDF: {e}")

    results_markup = (
        f"<b>Predicted Visual Pattern:</b> {pred_display}<br/><br/>"
        f"<b>Model Confidence:</b> {confidence*100:.1f}% ({conf_label})<br/><br/>"
        f"<b>Risk Level:</b> <font color='{risk_color}'><b>{risk_level.upper()} RISK</b></font><br/><br/>"
        f"<b>Status:</b> {'Abstained (Clinician Review Required)' if is_abstained else 'Classification Rendered'}<br/><br/>"
        f"<b>Note:</b> Output represents mathematical pattern matching on training data, NOT a definitive diagnosis."
    )

    if img_flowable:
        assessment_block = Table(
            [[img_flowable, Paragraph(results_markup, body_style)]],
            colWidths=[180, 360]
        )
        assessment_block.setStyle(TableStyle([
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f1f5f9")),
            ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#cbd5e1")),
            ("PADDING", (0, 0), (-1, -1), 8)
        ]))
    else:
        assessment_block = Table(
            [[Paragraph(results_markup, body_style)]],
            colWidths=[540]
        )
        assessment_block.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f1f5f9")),
            ("BOX", (0, 0), (-1, -1), 1, colors.HexColor("#cbd5e1")),
            ("PADDING", (0, 0), (-1, -1), 8)
        ]))

    story.append(Paragraph("AI Visual Assessment Results", h2_style))
    story.append(assessment_block)
    story.append(Spacer(1, 12))

    # Care Advice Box
    care_advice = assessment.get("care_advice", "Please consult a healthcare provider.")
    advice_content = f"<b>Clinical Care Guidance:</b><br/>{care_advice}"
    advice_table = Table([[Paragraph(advice_content, body_style)]], colWidths=[540])
    advice_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f0fdf4") if risk_level == "Low" else (colors.HexColor("#fef2f2") if risk_level == "High" else colors.HexColor("#fffbeb"))),
        ("BOX", (0, 0), (-1, -1), 1, colors.HexColor(risk_color)),
        ("PADDING", (0, 0), (-1, -1), 10),
        ("VALIGN", (0, 0), (-1, -1), "TOP")
    ]))

    story.append(Paragraph("Recommended Action & Care Advice", h2_style))
    story.append(advice_table)
    story.append(Spacer(1, 14))

    # Mandatory Legal & Safety Disclaimer
    disclaimer_text = (
        "<b>MANDATORY NOTICE & CLINICAL DISCLAIMER:</b><br/>"
        "This document is a Care Advice Report generated by an informational computer-vision demonstration tool. "
        "It is <b>NOT</b> a medical diagnosis, clinical evaluation, or prescription. Artificial intelligence models can produce "
        "incorrect or incomplete predictions. Skin diseases can present similarly, and early-stage malignant conditions can mimic benign spots. "
        "Do not start, stop, or change medications or therapies without consulting a board-certified dermatologist or qualified healthcare provider."
    )
    disclaimer_table = Table([[Paragraph(disclaimer_text, disclaimer_style)]], colWidths=[540])
    disclaimer_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f8fafc")),
        ("LINEBEFORE", (0, 0), (0, 0), 3, colors.HexColor("#64748b")),
        ("PADDING", (0, 0), (-1, -1), 8)
    ]))
    story.append(disclaimer_table)

    # Build document
    doc.build(story)
    buffer.seek(0)
    return buffer
