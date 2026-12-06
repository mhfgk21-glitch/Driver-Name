from __future__ import annotations

from datetime import date
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    LongTable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    TableStyle,
)

import pdf_formatting
from pdf_formatting import escape_pdf_paragraph, format_pdf_date, register_arabic_print_fonts


def add_pdf_page_footer_if_available(canvas, doc, font_name: str, report_name: str) -> None:
    footer = getattr(pdf_formatting, "add_pdf_page_footer", None)
    if footer is not None:
        footer(canvas, doc, font_name, report_name)


def _paragraph(value: object, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape_pdf_paragraph(value), style)


def fines_report_pdf_bytes(
    fine_entries: list[dict[str, object]],
    report_date: date,
    company_name: str = "",
) -> bytes:
    if not fine_entries:
        raise ValueError("A fines report requires at least one fine entry.")

    font_regular, font_bold = register_arabic_print_fonts()
    output = BytesIO()
    company_suffix = f" - {company_name.strip()}" if company_name.strip() else ""
    report_title = f"كشف الغرامات التفصيلي{company_suffix}"
    document = SimpleDocTemplate(
        output,
        pagesize=landscape(A4),
        rightMargin=24,
        leftMargin=24,
        topMargin=26,
        bottomMargin=28,
        title=report_title,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "FineReportTitle",
        parent=styles["Title"],
        fontName=font_bold,
        fontSize=18,
        leading=24,
        alignment=TA_CENTER,
        textColor=colors.black,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "FineReportSubtitle",
        parent=styles["Normal"],
        fontName=font_bold,
        fontSize=10.5,
        leading=15,
        alignment=TA_CENTER,
        textColor=colors.black,
        spaceAfter=12,
    )
    header_style = ParagraphStyle(
        "FineReportHeader",
        parent=styles["Normal"],
        fontName=font_bold,
        fontSize=10,
        leading=13,
        alignment=TA_CENTER,
        textColor=colors.black,
    )
    cell_style = ParagraphStyle(
        "FineReportCell",
        parent=styles["Normal"],
        fontName=font_regular,
        fontSize=9.5,
        leading=13,
        alignment=TA_CENTER,
        textColor=colors.black,
    )
    driver_style = ParagraphStyle(
        "FineReportDriver",
        parent=cell_style,
        fontName=font_bold,
        alignment=TA_RIGHT,
    )
    reason_style = ParagraphStyle(
        "FineReportReason",
        parent=cell_style,
        alignment=TA_RIGHT,
    )
    total_style = ParagraphStyle(
        "FineReportTotal",
        parent=cell_style,
        fontName=font_bold,
    )

    total_amount = sum(int(entry["amount"]) for entry in fine_entries)
    detail_rows = [[
        _paragraph("مبلغ الغرامة (د.ع)", header_style),
        _paragraph("المندوب", header_style),
        _paragraph("التاريخ", header_style),
        _paragraph("سبب الغرامة", header_style),
    ]]
    summary_by_driver: dict[str, dict[str, int]] = {}
    for entry in fine_entries:
        driver = str(entry["driver"])
        amount = int(entry["amount"])
        fine_date = entry["date"]
        if not isinstance(fine_date, date):
            fine_date = date.fromisoformat(str(fine_date))
        detail_rows.append([
            _paragraph(f"{amount:,}", cell_style),
            _paragraph(driver, driver_style),
            _paragraph(format_pdf_date(fine_date), cell_style),
            _paragraph(entry["reason"], reason_style),
        ])
        driver_summary = summary_by_driver.setdefault(
            driver, {"count": 0, "amount": 0}
        )
        driver_summary["count"] += 1
        driver_summary["amount"] += amount

    detail_rows.append([
        _paragraph(f"{total_amount:,}", total_style),
        "",
        "",
        _paragraph("إجمالي الغرامات", total_style),
    ])
    details_table = LongTable(
        detail_rows,
        colWidths=[120, 160, 100, 405],
        repeatRows=1,
        hAlign="CENTER",
    )
    details_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e5e7eb")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#f3f4f6")]),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#e5e7eb")),
        ("BOX", (0, 0), (-1, -1), 1.2, colors.black),
        ("LINEBELOW", (0, 0), (-1, 0), 1.2, colors.black),
        ("LINEABOVE", (0, -1), (-1, -1), 1.2, colors.black),
        ("INNERGRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#334155")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))

    summary_style = ParagraphStyle(
        "FineReportSection",
        parent=styles["Heading2"],
        fontName=font_bold,
        fontSize=12,
        leading=16,
        alignment=TA_RIGHT,
        textColor=colors.black,
        spaceAfter=6,
    )
    summary_rows = [[
        _paragraph("إجمالي الغرامات (د.ع)", header_style),
        _paragraph("عدد الغرامات", header_style),
        _paragraph("المندوب", header_style),
    ]]
    for driver, totals in sorted(summary_by_driver.items()):
        summary_rows.append([
            _paragraph(f"{totals['amount']:,}", cell_style),
            _paragraph(f"{totals['count']:,}", cell_style),
            _paragraph(driver, driver_style),
        ])
    summary_table = LongTable(
        summary_rows,
        colWidths=[180, 130, 475],
        repeatRows=1,
        hAlign="CENTER",
    )
    summary_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e5e7eb")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f3f4f6")]),
        ("BOX", (0, 0), (-1, -1), 1.2, colors.black),
        ("INNERGRID", (0, 0), (-1, -1), 0.6, colors.HexColor("#334155")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))

    date_text = format_pdf_date(report_date)
    story = [
        _paragraph(report_title, title_style),
        _paragraph(
            f"تاريخ التقرير: {date_text} | عدد الغرامات: {len(fine_entries):,} | "
            f"الإجمالي: {total_amount:,} د.ع",
            subtitle_style,
        ),
        details_table,
        Spacer(1, 12),
        _paragraph("ملخص الغرامات حسب المندوب", summary_style),
        summary_table,
    ]

    def _draw_page(canvas, doc):
        add_pdf_page_footer_if_available(canvas, doc, font_regular, report_title)

    document.build(story, onFirstPage=_draw_page, onLaterPages=_draw_page)
    return output.getvalue()
