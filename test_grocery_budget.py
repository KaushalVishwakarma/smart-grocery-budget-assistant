"""Unit tests for Smart Grocery Budget Assistant."""

from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from decimal import Decimal
from pathlib import Path

import grocery_budget as gb


class FormatInrTests(unittest.TestCase):
    def test_standard_and_indian_grouping(self) -> None:
        self.assertEqual(gb.format_inr(Decimal("4850")), "₹4,850")
        self.assertEqual(gb.format_inr(Decimal("242.5"), force_decimals=True), "₹242.50")
        self.assertEqual(gb.format_inr(Decimal("125000")), "₹1,25,000")
        self.assertEqual(gb.format_inr(Decimal("1234567.89")), "₹12,34,567.89")
        self.assertEqual(gb.format_inr(Decimal("-500")), "-₹500")


class RobustnessAndLogicTests(unittest.TestCase):
    def _write_temp_csv(self, content: str) -> Path:
        handle = tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", encoding="utf-8", delete=False
        )
        handle.write(content)
        handle.close()
        path = Path(handle.name)
        self.addCleanup(lambda: path.unlink(missing_ok=True))
        return path

    def test_summary_output_format_and_budget(self) -> None:
        csv_path = self._write_temp_csv(
            "date,category,item,amount\n"
            "2026-11-01,Groceries,Rice & Flour,2200\n"
            "2026-11-02,Vegetables,Tomatoes & Onions,1450\n"
            "2026-11-03,Dairy,Milk & Curd,700\n"
            "2026-11-04,Fruits,Bananas,300\n"
            "2026-11-05,Household Essentials,Soap,200\n"
        )
        records, warnings = gb.load_purchases(csv_path)
        self.assertEqual(warnings, [])
        report = gb.analyze_purchases(records, warnings=warnings)
        output = gb.format_summary(report)

        expected = "\n".join(
            [
                "Total Expenses: ₹4,850",
                "",
                "Average Expense Per Purchase: ₹970.00",
                "",
                "Top Spending Categories:",
                "1. Groceries - ₹2,200",
                "2. Vegetables - ₹1,450",
                "3. Dairy - ₹700",
                "",
                "Suggested Budget For Next Purchase:",
                "₹5,100",
            ]
        )
        self.assertEqual(output, expected)

    def test_dirty_csv_cleaning_payment_modes_and_warnings(self) -> None:
        csv_path = self._write_temp_csv(
            "Purchase Date,Category,Item,Price,Payment_mode\n"
            "01/11/2026,  vegetables ,Tomatoes,\"₹1,200\",cash\n"
            "02/11/2026,VEGETABLES,Onions,Rs. 300,Upi\n"
            "03/11/2026,,Mystery Item,100,upi\n"
            "04/11/2026,Dairy,Milk,-50,cash\n"
            "05/11/2026,Dairy,Curd,abc,upi\n"
        )
        records, warnings = gb.load_purchases(csv_path)
        self.assertEqual(len(records), 3)
        self.assertEqual(len(warnings), 2)

        report = gb.analyze_purchases(records, warnings=warnings)
        self.assertEqual(report.total_expenses, Decimal("1600.00"))
        self.assertEqual(report.categories[0].category, "Vegetables")
        self.assertEqual(report.categories[0].total, Decimal("1500.00"))
        self.assertEqual(report.categories[1].category, "Uncategorized")
        self.assertEqual(report.payment_modes[0].mode, "Cash")
        self.assertEqual(report.payment_modes[0].total, Decimal("1200.00"))
        self.assertEqual(report.payment_modes[1].mode, "UPI")
        self.assertEqual(report.payment_modes[1].total, Decimal("400.00"))
        self.assertEqual(report.top_items[0].item, "Tomatoes")
        self.assertEqual(report.top_items[0].amount, Decimal("1200.00"))

    def test_multi_month_recency_weighted_budget(self) -> None:
        csv_path = self._write_temp_csv(
            "date,category,amount\n"
            "2026-10-05,Groceries,4000\n"
            "2026-11-05,Groceries,5000\n"
        )
        records, _ = gb.load_purchases(csv_path)
        report = gb.analyze_purchases(records)
        # Weighted baseline = (1*4000 + 2*5000) / 3 = 4666.67; * 1.05 = 4900.00
        self.assertEqual(report.cycle_count, 2)
        self.assertEqual(report.baseline_cycle_spend, Decimal("4666.67"))
        self.assertEqual(report.suggested_budget, Decimal("4900.00"))

    def test_missing_columns_raises(self) -> None:
        csv_path = self._write_temp_csv("date,item\n2026-11-01,Milk\n")
        with self.assertRaises(ValueError):
            gb.load_purchases(csv_path)

    def test_cli_main_defaults_to_data_csv(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = gb.main([])
        self.assertEqual(code, 0)
        self.assertIn("Total Expenses:", buf.getvalue())
        self.assertIn("Suggested Budget For Next Purchase:", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
