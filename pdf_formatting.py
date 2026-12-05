from __future__ import annotations

import glob
import html
import os
import tempfile
import urllib.request
from datetime import date

try:
    import arabic_reshaper
    from bidi.algorithm import get_display
except ImportError:  # pragma: no cover
    arabic_reshaper = None
    get_display = None


def format_pdf_date(value: date) -> str:
    """Keep date digits and separators in left-to-right order in RTL PDF text."""
    return f"\u200e{value:%Y/%m/%d}\u200e"


def shape_arabic_pdf(value: object) -> str:
    """Reshape and apply bidi ordering so Arabic glyphs render connected in PDFs."""
    text = str(value)
    if arabic_reshaper is None or get_display is None:
        return text
    try:
        return get_display(arabic_reshaper.reshape(text))
    except Exception:
        return text


def escape_pdf_paragraph(value: object) -> str:
    """Shape Arabic text and escape XML entities for ReportLab Paragraphs."""
    shaped = shape_arabic_pdf(value).replace("\n", "<br/>")
    return html.escape(shaped).replace("&lt;br/&gt;", "<br/>")


def add_pdf_page_footer(canvas, doc, font_name: str, report_name: str = "") -> None:
    """Draw a crisp, optional report name and page number on every printed page."""
    canvas.saveState()
    try:
        width, height = doc.pagesize
        canvas.setStrokeColorRGB(0.55, 0.58, 0.62)
        canvas.setLineWidth(0.5)
        canvas.line(24, 17, width - 24, 17)
        canvas.setFont(font_name, 8.5)
        canvas.setFillColorRGB(0.25, 0.27, 0.30)
        if report_name:
            canvas.drawRightString(width - 24, 8, shape_arabic_pdf(report_name))
        canvas.drawCentredString(width / 2, 8, f"{canvas.getPageNumber()}")
    finally:
        canvas.restoreState()


def _try_register_font(font_key: str, path: str) -> bool:
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    if not path or not os.path.exists(path):
        return False
    try:
        pdfmetrics.registerFont(TTFont(font_key, path))
        return True
    except Exception:
        return False


def _download_font(url_candidates: tuple[str, ...], filename: str) -> str | None:
    tmp_path = os.path.join(tempfile.gettempdir(), filename)
    if os.path.exists(tmp_path):
        return tmp_path
    for url in url_candidates:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                with open(tmp_path, "wb") as f:
                    f.write(resp.read())
            return tmp_path
        except Exception:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except OSError:
                    pass
    return None


def register_arabic_print_fonts() -> tuple[str, str]:
    """
    Register crisp Arabic regular + bold TrueType fonts for sharp PDF printing.
    Prefers clean sans-serif Arabic fonts (NotoSansArabic / Tahoma / Arial)
    before Naskh/Amiri so small numbers and letters stay sharp on paper.
    Returns (regular_font_name, bold_font_name).
    """
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.pdfmetrics import getRegisteredFontNames

    regular_key = "ArabicPrint"
    bold_key = "ArabicPrint-Bold"

    registered = set(getRegisteredFontNames())
    if regular_key in registered:
        return regular_key, (bold_key if bold_key in registered else regular_key)

    font_pairs = [
        # Linux (fonts-noto package) — Sans Arabic is sharpest for printed tables
        (
            ["/usr/share/fonts/truetype/noto/NotoSansArabic-Regular.ttf",
             "/usr/share/fonts/truetype/noto/NotoSansArabic*.ttf"],
            ["/usr/share/fonts/truetype/noto/NotoSansArabic-Bold.ttf",
             "/usr/share/fonts/truetype/noto/NotoSansArabic*Bold*.ttf"],
        ),
        (
            ["/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
             "/usr/share/fonts/truetype/noto/NotoNaskhArabic*.ttf"],
            ["/usr/share/fonts/truetype/noto/NotoNaskhArabic-Bold.ttf",
             "/usr/share/fonts/truetype/noto/NotoNaskhArabic*Bold*.ttf"],
        ),
        (
            ["/usr/share/fonts/truetype/noto/Noto*Arabic*.ttf"],
            ["/usr/share/fonts/truetype/noto/Noto*Arabic*Bold*.ttf"],
        ),
        # Windows — Tahoma & Arial have crisp Arabic glyphs and bold weights
        (
            ["C:/Windows/Fonts/tahoma.ttf"],
            ["C:/Windows/Fonts/tahomabd.ttf"],
        ),
        (
            ["C:/Windows/Fonts/arial.ttf"],
            ["C:/Windows/Fonts/arialbd.ttf"],
        ),
        (
            ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"],
            ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"],
        ),
        (
            ["/usr/share/fonts/truetype/freefont/FreeSans.ttf"],
            ["/usr/share/fonts/truetype/freefont/FreeSansBold.ttf"],
        ),
    ]

    found_regular = False
    found_bold = False

    for reg_patterns, bold_patterns in font_pairs:
        for pattern in reg_patterns:
            for path in sorted(glob.glob(pattern)):
                if "bold" in os.path.basename(path).lower():
                    continue
                if _try_register_font(regular_key, path):
                    found_regular = True
                    break
            if found_regular:
                break
        if found_regular:
            for b_pattern in bold_patterns:
                for b_path in sorted(glob.glob(b_pattern)):
                    if _try_register_font(bold_key, b_path):
                        found_bold = True
                        break
                if found_bold:
                    break
            break

    if not found_regular:
        reg_dl = _download_font(
            (
                "https://github.com/notofonts/arabic/raw/main/fonts/NotoSansArabic/full/ttf/NotoSansArabic-Regular.ttf",
                "https://github.com/google/fonts/raw/main/ofl/amiri/Amiri-Regular.ttf",
                "https://cdn.jsdelivr.net/gh/google/fonts@main/ofl/amiri/Amiri-Regular.ttf",
            ),
            "ArabicPrint-Regular.ttf",
        )
        if reg_dl and _try_register_font(regular_key, reg_dl):
            found_regular = True
            bold_dl = _download_font(
                (
                    "https://github.com/notofonts/arabic/raw/main/fonts/NotoSansArabic/full/ttf/NotoSansArabic-Bold.ttf",
                    "https://github.com/google/fonts/raw/main/ofl/amiri/Amiri-Bold.ttf",
                    "https://cdn.jsdelivr.net/gh/google/fonts@main/ofl/amiri/Amiri-Bold.ttf",
                ),
                "ArabicPrint-Bold.ttf",
            )
            if bold_dl and _try_register_font(bold_key, bold_dl):
                found_bold = True

    if not found_regular:
        return "Helvetica", "Helvetica-Bold"

    actual_bold = bold_key if found_bold else regular_key
    try:
        pdfmetrics.registerFontFamily(
            regular_key,
            normal=regular_key,
            bold=actual_bold,
        )
    except Exception:
        pass

    return regular_key, actual_bold
