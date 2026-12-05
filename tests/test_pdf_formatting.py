import unittest
from datetime import date

import arabic_reshaper
from bidi.algorithm import get_display

from pdf_formatting import (
    escape_pdf_paragraph,
    format_pdf_date,
    register_arabic_print_fonts,
    shape_arabic_pdf,
)


class PdfDateFormattingTests(unittest.TestCase):
    def test_date_keeps_slashes_and_order_in_arabic_pdf_text(self):
        formatted_date = format_pdf_date(date(2026, 10, 7))
        displayed_text = get_display(
            arabic_reshaper.reshape(f"تاريخ الكشف: {formatted_date}")
        )

        self.assertIn("2026/10/07", formatted_date)
        self.assertIn("2026/10/07", displayed_text)

    def test_currency_and_xml_escaping_in_pdf_paragraphs(self):
        shaped_amount = shape_arabic_pdf("1,250 د.ع")
        self.assertIn("1,250", shaped_amount)
        self.assertNotIn("د.ع", shaped_amount)  # reshaped & bidi-ordered Arabic glyphs

        escaped = escape_pdf_paragraph("شركة <أ&ب>")
        self.assertIn("&lt;", escaped)
        self.assertIn("&amp;", escaped)

    def test_register_arabic_print_fonts_provides_regular_and_bold(self):
        reg_font, bold_font = register_arabic_print_fonts()
        self.assertTrue(reg_font)
        self.assertTrue(bold_font)
        self.assertNotEqual(reg_font, "Helvetica")


if __name__ == "__main__":
    unittest.main()
