from __future__ import annotations

from datetime import date
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.platypus import (
    LongTable,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
import pdf_formatting
from pdf_formatting import (
    escape_pdf_paragraph,
    format_pdf_date,
    register_arabic_print_fonts,
)


def add_pdf_page_footer_if_available(canvas, doc, font_name, report_name=""):
    footer = getattr(pdf_formatting, "add_pdf_page_footer", None)
    if footer is not None:
        footer(canvas, doc, font_name, report_name)


def _paragraph(value: object, style: ParagraphStyle) -> Paragraph:
    return Paragraph(escape_pdf_paragraph(value), style)


def profit_report_pdf_bytes(
    driver_summary,
    gross_revenue: int,
    vehicle_transport: int,
    fines: int,
    report_date: date,
    company_name: str = "",
    card_fee: int | None = None,
    vehicle_transport_return: int = 0,
    special_expenses: int = 0,
) -> bytes:
    total_cards = int(driver_summary["عدد الطلبات"].sum())
    driver_wages = int(driver_summary["المبلغ"].sum())
    gross_revenue = int(gross_revenue)
    vehicle_transport_mail = int(vehicle_transport)
    vehicle_transport_return = int(vehicle_transport_return)
    vehicle_transport = vehicle_transport_mail + vehicle_transport_return
    special_expenses = int(special_expenses)
    fines = int(fines)
    net_profit = gross_revenue - driver_wages - vehicle_transport - special_expenses - fines
    profit_margin = net_profit / gross_revenue * 100 if gross_revenue else 0.0

    font_regular, font_bold = register_arabic_print_fonts()
    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=A4,
        rightMargin=24,
        leftMargin=24,
        topMargin=26,
        bottomMargin=24,
        title="تقرير الأرباح",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ProfitTitle",
        parent=styles["Title"],
        fontName=font_bold,
        fontSize=18,
        leading=24,
        alignment=TA_CENTER,
        textColor=colors.black,
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "ProfitSubtitle",
        parent=styles["Normal"],
        fontName=font_bold,
        fontSize=11,
        leading=15,
        alignment=TA_CENTER,
        textColor=colors.black,
        spaceAfter=14,
    )
    section_style = ParagraphStyle(
        "ProfitSection",
        parent=styles["Heading2"],
        fontName=font_bold,
        fontSize=12.5,
        leading=18,
        alignment=TA_RIGHT,
        textColor=colors.black,
        spaceBefore=8,
        spaceAfter=6,
    )
    header_style = ParagraphStyle(
        "ProfitHeaderCell",
        parent=styles["Normal"],
        fontName=font_bold,
        fontSize=10.5,
        leading=14,
        alignment=TA_CENTER,
        textColor=colors.black,
    )
    cell_style = ParagraphStyle(
        "ProfitCell",
        parent=styles["Normal"],
        fontName=font_regular,
        fontSize=10,
        leading=13.5,
        alignment=TA_CENTER,
        textColor=colors.black,
    )
    cell_bold_style = ParagraphStyle(
        "ProfitCellBold",
        parent=cell_style,
        fontName=font_bold,
        textColor=colors.black,
    )
    driver_style = ParagraphStyle(
        "ProfitDriverCell",
        parent=cell_style,
        fontName=font_bold,
        alignment=TA_RIGHT,
    )
    small_style = ParagraphStyle(
        "ProfitSmall",
        parent=styles["Normal"],
        fontName=font_regular,
        fontSize=9.5,
        leading=13,
        alignment=TA_CENTER,
        textColor=colors.black,
    )

    date_text = format_pdf_date(report_date)
    report_title = f"تقرير الأرباح{f' - {company_name.strip()}' if company_name.strip() else ''}"
    story = [
        _paragraph(report_title, title_style),
        _paragraph(f"تاريخ التقرير: {date_text}", subtitle_style),
        _paragraph("الملخص المالي", section_style),
    ]

    financial_rows = [
        [_paragraph("القيمة (د.ع)", header_style), _paragraph("البيان", header_style)],
    ]
    if card_fee is not None:
        financial_rows.extend([
            [_paragraph(f"{total_cards:,}", cell_style), _paragraph("عدد البطايق", cell_bold_style)],
            [_paragraph(f"{int(card_fee):,}", cell_style), _paragraph("أجرة البطاقة الواحدة", cell_bold_style)],
        ])
    financial_rows.extend([
        [_paragraph(f"{gross_revenue:,}", cell_style), _paragraph("الإيرادات الكلية", cell_bold_style)],
        [_paragraph(f"- {driver_wages:,}", cell_style), _paragraph("أجور المندوبين", cell_bold_style)],
        [_paragraph(f"- {vehicle_transport_mail:,}", cell_style), _paragraph("أجور نقل السيارة — البريد", cell_bold_style)],
        [_paragraph(f"- {vehicle_transport_return:,}", cell_style), _paragraph("أجور نقل السيارة — الراجع", cell_bold_style)],
        [_paragraph(f"- {special_expenses:,}", cell_style), _paragraph("مصروفات خاصة", cell_bold_style)],
        [_paragraph(f"- {fines:,}", cell_style), _paragraph("الغرامات", cell_bold_style)],
        [_paragraph(f"- {driver_wages + vehicle_transport + special_expenses + fines:,}", cell_style), _paragraph("إجمالي الخصومات", cell_bold_style)],
        [_paragraph(f"{net_profit:,}", cell_bold_style), _paragraph("صافي الأرباح", cell_bold_style)],
        [_paragraph(f"{profit_margin:.1f}%", cell_bold_style), _paragraph("هامش الربح", cell_bold_style)],
    ])
    financial_table = Table(financial_rows, colWidths=[255, 292], hAlign="CENTER")
    financial_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e5e7eb")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.black),
        ("BACKGROUND", (0, 1), (-1, -3), colors.white),
        ("BACKGROUND", (0, -2), (-1, -2), colors.HexColor("#e5e7eb")),
        ("BACKGROUND", (0, -1), (-1, -1), colors.white),
        ("BOX", (0, 0), (-1, -1), 1.5, colors.black),
        ("LINEBELOW", (0, 0), (-1, 0), 1.5, colors.black),
        ("LINEABOVE", (0, -2), (-1, -2), 1.5, colors.black),
        ("INNERGRID", (0, 0), (-1, -1), 0.8, colors.HexColor("#1f2937")),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.extend([financial_table, Spacer(1, 14)])
    story.append(_paragraph("تفاصيل أجور المندوبين", section_style))

    detail_rows = [[
        _paragraph("الأجر المستحق (د.ع)", header_style),
        _paragraph("أجر الطلب (د.ع)", header_style),
        _paragraph("عدد الطلبات", header_style),
        _paragraph("القسم", header_style),
        _paragraph("المندوب", header_style),
    ]]
    for _, row in driver_summary.iterrows():
        detail_rows.append([
            _paragraph(f"{int(row['المبلغ']):,}", cell_bold_style),
            _paragraph(f"{int(row['التسعيرة']):,}", cell_style),
            _paragraph(f"{int(row['عدد الطلبات']):,}", cell_style),
            _paragraph(row["القسم"], cell_style),
            _paragraph(row["المندوب"], driver_style),
        ])
    detail_rows.append([
        _paragraph(f"{driver_wages:,}", cell_bold_style),
        "",
        _paragraph(f"{total_cards:,}", cell_bold_style),
        "",
        _paragraph("الإجمالي", cell_bold_style),
    ])
    detail_table = LongTable(
        detail_rows,
        colWidths=[110, 88, 78, 66, 205],
        repeatRows=1,
        hAlign="CENTER",
    )
    detail_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e5e7eb")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.black),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#f3f4f6")]),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#e5e7eb")),
        ("BOX", (0, 0), (-1, -1), 1.5, colors.black),
        ("LINEBELOW", (0, 0), (-1, 0), 1.5, colors.black),
        ("LINEABOVE", (0, -1), (-1, -1), 1.5, colors.black),
        ("INNERGRID", (0, 0), (-1, -1), 0.8, colors.HexColor("#1f2937")),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    story.extend([
        detail_table,
        Spacer(1, 14),
        _paragraph("تم إعداد التقرير آليًا من كشف المحاسبة والتسعيرات المعتمدة.", small_style),
    ])
    def _draw_page(canvas, doc):
        add_pdf_page_footer_if_available(
            canvas,
            doc,
            font_regular,
            f"{report_title} - {date_text}",
        )

    document.build(story, onFirstPage=_draw_page, onLaterPages=_draw_page)
    return output.getvalue()
