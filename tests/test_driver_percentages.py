import unittest

from driver_percentages import (
    STATUS_DEFERRED,
    STATUS_DELIVERED,
    STATUS_IN_DELIVERY,
    STATUS_RETURNED,
    build_driver_percentage_rows,
    build_percentage_dataframe,
    build_percentage_text_output,
    format_percentage,
    summarize_percentage_rows,
)


class DriverPercentageTests(unittest.TestCase):
    def setUp(self):
        self.all_processed = {
            STATUS_DELIVERED: {
                "أحمد علي": {"codes": [], "entries": [], "count": 18},
                "سجاد كريم ": {"codes": [], "entries": [], "count": 10},
                "زينب حسن": {"codes": [], "entries": [], "count": 0},
            },
            STATUS_RETURNED: {
                "أحمد علي": {"codes": [], "entries": [], "count": 2},
                "زينب حسن": {"codes": [], "entries": [], "count": 4},
            },
            STATUS_DEFERRED: {
                "سجاد  كريم": {"codes": [], "entries": [], "count": 0},
                "مصطفى عادل": {"codes": [], "entries": [], "count": 5},
            },
            STATUS_IN_DELIVERY: None,
        }

    def test_calculates_delivery_rate_out_of_100(self):
        rows = build_driver_percentage_rows(self.all_processed)
        by_name = {r["name"]: r for r in rows}

        self.assertEqual(by_name["سجاد كريم"]["delivered"], 10)
        self.assertEqual(by_name["سجاد كريم"]["total"], 10)
        self.assertEqual(by_name["سجاد كريم"]["rate_text"], "100%")

        self.assertEqual(by_name["أحمد علي"]["delivered"], 18)
        self.assertEqual(by_name["أحمد علي"]["returned"], 2)
        self.assertEqual(by_name["أحمد علي"]["total"], 20)
        self.assertEqual(by_name["أحمد علي"]["rate_text"], "90%")

        self.assertEqual(by_name["زينب حسن"]["rate_text"], "0%")
        self.assertEqual(by_name["مصطفى عادل"]["rate_text"], "0%")

    def test_sorting_modes(self):
        desc_names = [
            r["name"]
            for r in build_driver_percentage_rows(self.all_processed, sort_mode="rate_desc")
        ]
        self.assertEqual(desc_names[:2], ["سجاد كريم", "أحمد علي"])

        asc_names = [
            r["name"]
            for r in build_driver_percentage_rows(self.all_processed, sort_mode="rate_asc")
        ]
        self.assertEqual(asc_names[-2:], ["أحمد علي", "سجاد كريم"])

        alpha_names = [
            r["name"]
            for r in build_driver_percentage_rows(self.all_processed, sort_mode="name_asc")
        ]
        self.assertEqual(alpha_names, sorted(alpha_names))

    def test_search_query_filters_drivers(self):
        rows = build_driver_percentage_rows(self.all_processed, search_query="أحمد")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["name"], "أحمد علي")
        self.assertEqual(rows[0]["rate_text"], "90%")

    def test_rounding_never_falsely_claims_100_or_0_percent(self):
        self.assertEqual(format_percentage(1999 / 2000 * 100, 1999, 2000), "99.9%")
        self.assertEqual(format_percentage(1 / 2000 * 100, 1, 2000), "0.1%")
        self.assertEqual(format_percentage(2 / 3 * 100, 2, 3), "66.7%")
        self.assertEqual(format_percentage(100.0, 5, 5), "100%")
        self.assertEqual(format_percentage(0.0, 0, 5), "0%")

    def test_summary_and_text_output(self):
        rows = build_driver_percentage_rows(self.all_processed)
        summary = summarize_percentage_rows(rows)
        self.assertEqual(summary["driver_count"], 4)
        self.assertEqual(summary["total_delivered"], 28)
        self.assertEqual(summary["total_orders"], 39)
        self.assertEqual(summary["perfect_count"], 1)
        self.assertEqual(summary["top_driver_name"], "سجاد كريم")
        self.assertEqual(summary["overall_rate_text"], "71.8%")

        brief_text = build_percentage_text_output(rows, include_details=False)
        self.assertIn("★ نتائج المندوبين من 100% ★", brief_text)
        self.assertIn("90% (18 / 20)", brief_text)
        self.assertNotIn("الراجع:", brief_text)

        detailed_text = build_percentage_text_output(
            rows,
            include_details=True,
            active_statuses=(STATUS_DELIVERED, STATUS_RETURNED, STATUS_DEFERRED),
        )
        self.assertIn("نسبة التسليم: 90% (18 / 20)", detailed_text)
        self.assertIn("الراجع: 2", detailed_text)
        self.assertNotIn("قيد التوصيل:", detailed_text)

    def test_dataframe_structure_and_empty_case(self):
        rows = build_driver_percentage_rows(self.all_processed)
        df = build_percentage_dataframe(rows)
        self.assertEqual(
            list(df.columns),
            [
                "المندوب",
                "نسبة التسليم %",
                "تم التسليم",
                "قيد التوصيل",
                "المؤجل",
                "الراجع",
                "إجمالي الطلبات",
            ],
        )
        self.assertEqual(len(df), 4)
        self.assertEqual(df.iloc[0]["نسبة التسليم %"], 100.0)

        empty_rows = build_driver_percentage_rows(self.all_processed, search_query="غير موجود")
        self.assertEqual(build_percentage_text_output(empty_rows), "لا توجد نتائج مطابقة.")
        self.assertTrue(build_percentage_dataframe(empty_rows).empty)


if __name__ == "__main__":
    unittest.main()
