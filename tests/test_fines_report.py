import re
import unittest
from datetime import date

from fines_report import fines_report_pdf_bytes


class FinesReportTests(unittest.TestCase):
    def test_report_contains_landscape_pdf_for_multiple_fines(self):
        fines = [
            {
                "id": "fine-1",
                "driver": "علي",
                "amount": 5000,
                "reason": "تأخير",
                "date": date(2026, 12, 5),
            },
            {
                "id": "fine-2",
                "driver": "علي",
                "amount": 2500,
                "reason": "مخالفة",
                "date": date(2026, 12, 6),
            },
        ]

        pdf = fines_report_pdf_bytes(fines, date(2026, 12, 6), "شركة تجريبية")

        self.assertTrue(pdf.startswith(b"%PDF-"))
        media_box = re.search(rb"/MediaBox\s*\[([^]]+)\]", pdf)
        self.assertIsNotNone(media_box)
        coordinates = [float(value) for value in media_box.group(1).split()]
        width = coordinates[2] - coordinates[0]
        height = coordinates[3] - coordinates[1]
        self.assertGreater(width, height)

    def test_empty_fines_report_is_rejected(self):
        with self.assertRaises(ValueError):
            fines_report_pdf_bytes([], date(2026, 12, 6))

    def test_long_fines_report_continues_across_pages(self):
        fines = [
            {
                "id": f"fine-{index}",
                "driver": f"مندوب {index % 8}",
                "amount": 1000 + index,
                "reason": "مخالفة تعليمات التسليم",
                "date": date(2026, 12, 6),
            }
            for index in range(80)
        ]

        pdf = fines_report_pdf_bytes(fines, date(2026, 12, 6))

        page_count = len(re.findall(rb"/Type\s*/Page\b", pdf))
        self.assertGreater(page_count, 1)


if __name__ == "__main__":
    unittest.main()
