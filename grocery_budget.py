"""Smart Grocery Budget Assistant.

Analyzes historical grocery and household purchase records from a CSV file
and produces spending summaries plus a practical budget estimate for the next
shopping cycle.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_CEILING, ROUND_HALF_UP
from pathlib import Path
from typing import Iterable

DEFAULT_BUFFER_RATE = Decimal("0.05")
DEFAULT_ROUNDING_STEP = Decimal("100")
DEFAULT_TOP_CATEGORIES = 3

CATEGORY_ALIASES = ("category", "cat", "group", "type")
AMOUNT_ALIASES = ("amount", "price", "cost", "spend", "expense", "total")
DATE_ALIASES = ("date", "purchase_date", "day")
ITEM_ALIASES = ("item", "description", "name", "product")
PAYMENT_ALIASES = ("payment_mode", "payment", "mode", "method")
DATE_FORMATS = ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y", "%Y/%m/%d")


@dataclass(frozen=True)
class PurchaseRecord:
    """Single validated grocery purchase row."""

    category: str
    amount: Decimal
    purchase_date: date | None = None
    item: str = ""
    payment_mode: str = ""


@dataclass(frozen=True)
class CategorySummary:
    """Aggregated spending metrics for one category."""

    category: str
    total: Decimal
    count: int
    share_pct: Decimal


@dataclass(frozen=True)
class PaymentSummary:
    """Aggregated spending metrics for one payment mode."""

    mode: str
    total: Decimal
    count: int
    share_pct: Decimal


@dataclass(frozen=True)
class BudgetReport:
    """Complete spending analysis and next-cycle budget recommendation."""

    total_expenses: Decimal
    purchase_count: int
    average_per_purchase: Decimal
    categories: list[CategorySummary]
    suggested_budget: Decimal
    baseline_cycle_spend: Decimal
    cycle_count: int
    buffer_rate: Decimal
    rounding_step: Decimal
    payment_modes: list[PaymentSummary] = field(default_factory=list)
    top_items: list[PurchaseRecord] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def _clean_header(header: str) -> str:
    return header.strip().lower().replace(" ", "_")


def _find_column(fieldnames: Iterable[str], aliases: tuple[str, ...]) -> str | None:
    normalized = {_clean_header(name): name for name in fieldnames if name}
    for alias in aliases:
        if alias in normalized:
            return normalized[alias]
    return None


def _normalize_category(raw: str | None) -> str:
    if not raw:
        return "Uncategorized"
    collapsed = " ".join(raw.strip().split())
    if not collapsed:
        return "Uncategorized"
    return collapsed.title()


def _normalize_payment_mode(raw: str | None) -> str:
    if not raw or not raw.strip():
        return ""
    cleaned = " ".join(raw.strip().split())
    if cleaned.lower() == "upi":
        return "UPI"
    return cleaned.title()


def _parse_amount(raw: str | None) -> Decimal:
    if raw is None:
        raise ValueError("missing amount")
    cleaned = raw.strip()
    for token in ("₹", "Rs.", "Rs", "INR", ","):
        cleaned = cleaned.replace(token, "")
    cleaned = cleaned.strip()
    if not cleaned:
        raise ValueError("empty amount")
    try:
        value = Decimal(cleaned)
    except InvalidOperation as exc:
        raise ValueError(f"invalid number '{raw}'") from exc
    if not value.is_finite() or value <= 0:
        raise ValueError(f"amount must be positive, got '{raw}'")
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _parse_date(raw: str | None) -> date | None:
    if not raw or not raw.strip():
        return None
    text = raw.strip()
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"unrecognized date '{raw}'")


def load_purchases(csv_path: Path) -> tuple[list[PurchaseRecord], list[str]]:
    """Load and validate purchase records from a CSV file.

    Returns a tuple of (valid_records, warnings).
    Raises FileNotFoundError if csv_path does not exist, or ValueError if
    required columns are missing or no valid records exist.
    """
    if not csv_path.exists():
        raise FileNotFoundError(f"CSV file not found: {csv_path}")

    warnings: list[str] = []
    records: list[PurchaseRecord] = []

    with csv_path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if not reader.fieldnames:
            raise ValueError("CSV file is empty or missing a header row.")

        category_col = _find_column(reader.fieldnames, CATEGORY_ALIASES)
        amount_col = _find_column(reader.fieldnames, AMOUNT_ALIASES)
        date_col = _find_column(reader.fieldnames, DATE_ALIASES)
        item_col = _find_column(reader.fieldnames, ITEM_ALIASES)
        payment_col = _find_column(reader.fieldnames, PAYMENT_ALIASES)

        missing = []
        if not category_col:
            missing.append("category")
        if not amount_col:
            missing.append("amount")
        if missing:
            raise ValueError(
                f"CSV missing required column(s): {', '.join(missing)}"
            )

        for row_num, row in enumerate(reader, start=2):
            if not any((v or "").strip() for v in row.values()):
                continue

            try:
                amount = _parse_amount(row.get(amount_col))
            except ValueError as err:
                warnings.append(f"Row {row_num} skipped: {err}")
                continue

            parsed_date: date | None = None
            if date_col:
                try:
                    parsed_date = _parse_date(row.get(date_col))
                except ValueError as err:
                    warnings.append(f"Row {row_num} date ignored: {err}")

            category = _normalize_category(row.get(category_col))
            item = (row.get(item_col) or "").strip() if item_col else ""
            payment_mode = (
                _normalize_payment_mode(row.get(payment_col)) if payment_col else ""
            )
            records.append(
                PurchaseRecord(
                    category=category,
                    amount=amount,
                    purchase_date=parsed_date,
                    item=item,
                    payment_mode=payment_mode,
                )
            )

    if not records:
        raise ValueError("No valid purchase records found in CSV.")

    return records, warnings


def _compute_cycle_baseline(records: list[PurchaseRecord]) -> tuple[Decimal, int]:
    """Estimate baseline spend for one shopping cycle.

    If records span multiple calendar months, uses a recency-weighted average
    of monthly totals so newer spending patterns carry more weight. Otherwise
    uses the single-cycle total directly.
    """
    dated_records = [r for r in records if r.purchase_date is not None]
    if not dated_records:
        total = sum((r.amount for r in records), Decimal("0"))
        return total, 1

    monthly_totals: dict[tuple[int, int], Decimal] = defaultdict(Decimal)
    for record in dated_records:
        assert record.purchase_date is not None
        key = (record.purchase_date.year, record.purchase_date.month)
        monthly_totals[key] += record.amount

    if len(monthly_totals) <= 1:
        total = sum((r.amount for r in records), Decimal("0"))
        return total, 1

    ordered_months = [monthly_totals[k] for k in sorted(monthly_totals)]
    # Linear recency weights (1, 2, ..., n) adapt gently to recent price/habit shifts.
    weighted_sum = sum(
        (Decimal(idx) * amount for idx, amount in enumerate(ordered_months, start=1)),
        Decimal("0"),
    )
    total_weight = Decimal(sum(range(1, len(ordered_months) + 1)))
    baseline = (weighted_sum / total_weight).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    return baseline, len(ordered_months)


def _round_up_to_step(amount: Decimal, step: Decimal) -> Decimal:
    if step <= 0:
        return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    units = (amount / step).to_integral_value(rounding=ROUND_CEILING)
    return (units * step).quantize(Decimal("0.01"))


def analyze_purchases(
    records: list[PurchaseRecord],
    *,
    buffer_rate: Decimal = DEFAULT_BUFFER_RATE,
    rounding_step: Decimal = DEFAULT_ROUNDING_STEP,
    warnings: list[str] | None = None,
) -> BudgetReport:
    """Analyze purchase records and compute spending & next-budget metrics."""
    if not records:
        raise ValueError("Cannot analyze an empty list of purchase records.")
    if buffer_rate < 0:
        raise ValueError("buffer_rate cannot be negative.")
    if rounding_step < 0:
        raise ValueError("rounding_step cannot be negative.")

    total_expenses = sum((r.amount for r in records), Decimal("0")).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    purchase_count = len(records)
    average_per_purchase = (total_expenses / Decimal(purchase_count)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )

    category_totals: dict[str, Decimal] = defaultdict(Decimal)
    category_counts: dict[str, int] = defaultdict(int)
    payment_totals: dict[str, Decimal] = defaultdict(Decimal)
    payment_counts: dict[str, int] = defaultdict(int)
    for record in records:
        category_totals[record.category] += record.amount
        category_counts[record.category] += 1
        if record.payment_mode:
            payment_totals[record.payment_mode] += record.amount
            payment_counts[record.payment_mode] += 1

    categories = [
        CategorySummary(
            category=cat,
            total=cat_total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
            count=category_counts[cat],
            share_pct=((cat_total / total_expenses) * Decimal("100")).quantize(
                Decimal("0.1"), rounding=ROUND_HALF_UP
            ),
        )
        for cat, cat_total in category_totals.items()
    ]
    categories.sort(key=lambda c: (-c.total, c.category))

    payment_modes = [
        PaymentSummary(
            mode=mode,
            total=mode_total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP),
            count=payment_counts[mode],
            share_pct=((mode_total / total_expenses) * Decimal("100")).quantize(
                Decimal("0.1"), rounding=ROUND_HALF_UP
            ),
        )
        for mode, mode_total in payment_totals.items()
    ]
    payment_modes.sort(key=lambda p: (-p.total, p.mode))

    baseline_cycle_spend, cycle_count = _compute_cycle_baseline(records)
    buffered = (baseline_cycle_spend * (Decimal("1") + buffer_rate)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    suggested_budget = _round_up_to_step(buffered, rounding_step)
    top_items = sorted(records, key=lambda r: (-r.amount, r.category, r.item))[:5]

    return BudgetReport(
        total_expenses=total_expenses,
        purchase_count=purchase_count,
        average_per_purchase=average_per_purchase,
        categories=categories,
        suggested_budget=suggested_budget,
        baseline_cycle_spend=baseline_cycle_spend,
        cycle_count=cycle_count,
        buffer_rate=buffer_rate,
        rounding_step=rounding_step,
        payment_modes=payment_modes,
        top_items=top_items,
        warnings=list(warnings or ()),
    )


def format_inr(amount: Decimal, *, force_decimals: bool = False) -> str:
    """Format a Decimal value using Indian numbering commas and ₹ prefix."""
    rounded = amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    negative = rounded < 0
    absolute = abs(rounded)

    whole_part, frac_part = f"{absolute:.2f}".split(".")
    if len(whole_part) > 3:
        last_three = whole_part[-3:]
        remaining = whole_part[:-3]
        groups: list[str] = []
        while len(remaining) > 2:
            groups.append(remaining[-2:])
            remaining = remaining[:-2]
        if remaining:
            groups.append(remaining)
        formatted_int = ",".join(reversed(groups)) + "," + last_three
    else:
        formatted_int = whole_part

    show_decimals = force_decimals or frac_part != "00"
    sign = "-" if negative else ""
    if show_decimals:
        return f"{sign}₹{formatted_int}.{frac_part}"
    return f"{sign}₹{formatted_int}"


def format_summary(
    report: BudgetReport, *, top_n: int = DEFAULT_TOP_CATEGORIES
) -> str:
    """Format the concise budget report matching the expected CLI output."""
    top_categories = report.categories[:top_n]
    lines = [
        f"Total Expenses: {format_inr(report.total_expenses)}",
        "",
        f"Average Expense Per Purchase: {format_inr(report.average_per_purchase, force_decimals=True)}",
        "",
        "Top Spending Categories:",
    ]
    for idx, summary in enumerate(top_categories, start=1):
        lines.append(f"{idx}. {summary.category} - {format_inr(summary.total)}")
    lines.extend(
        [
            "",
            "Suggested Budget For Next Purchase:",
            format_inr(report.suggested_budget),
        ]
    )
    return "\n".join(lines)


def format_detailed_report(
    report: BudgetReport, *, top_n: int = DEFAULT_TOP_CATEGORIES
) -> str:
    """Format the standard summary plus actionable category and planning insights."""
    base = format_summary(report, top_n=top_n)
    buffer_pct = (report.buffer_rate * Decimal("100")).quantize(Decimal("0.1"))

    lines = [
        base,
        "",
        "--- Detailed Breakdown & Insights ---",
        f"Purchases Analyzed: {report.purchase_count} (across {report.cycle_count} cycle(s))",
        f"Baseline Cycle Spend: {format_inr(report.baseline_cycle_spend)}",
        f"Volatility Buffer Applied: {buffer_pct}% (rounded up to nearest {format_inr(report.rounding_step)})",
        "",
        "All Categories:",
    ]
    for summary in report.categories:
        lines.append(
            f"- {summary.category}: {format_inr(summary.total)} "
            f"({summary.share_pct}% | {summary.count} purchases)"
        )

    if report.payment_modes:
        lines.extend(["", "Payment Modes:"])
        for mode_summary in report.payment_modes:
            lines.append(
                f"- {mode_summary.mode}: {format_inr(mode_summary.total)} "
                f"({mode_summary.share_pct}% | {mode_summary.count} purchases)"
            )

    if report.top_items:
        lines.extend(["", "Costliest Purchases (Where Lower-Price Alternatives Help Most):"])
        for entry in report.top_items[:top_n]:
            label = entry.item or entry.category
            lines.append(
                f"- {label} ({entry.category}): {format_inr(entry.amount)}"
            )

    if report.categories:
        top = report.categories[0]
        lines.extend(
            [
                "",
                "Planning Takeaway:",
                f"- {top.category} is the largest spending driver at {top.share_pct}% "
                f"across {top.count} purchases; reviewing items here offers the biggest budget impact.",
            ]
        )

    return "\n".join(lines)


def report_to_dict(report: BudgetReport) -> dict[str, object]:
    """Serialize a BudgetReport into JSON-friendly primitives."""
    return {
        "total_expenses": float(report.total_expenses),
        "purchase_count": report.purchase_count,
        "average_per_purchase": float(report.average_per_purchase),
        "categories": [
            {
                "category": c.category,
                "total": float(c.total),
                "count": c.count,
                "share_pct": float(c.share_pct),
            }
            for c in report.categories
        ],
        "payment_modes": [
            {
                "mode": p.mode,
                "total": float(p.total),
                "count": p.count,
                "share_pct": float(p.share_pct),
            }
            for p in report.payment_modes
        ],
        "top_items": [
            {
                "item": r.item or r.category,
                "category": r.category,
                "amount": float(r.amount),
            }
            for r in report.top_items
        ],
        "baseline_cycle_spend": float(report.baseline_cycle_spend),
        "cycle_count": report.cycle_count,
        "buffer_rate": float(report.buffer_rate),
        "rounding_step": float(report.rounding_step),
        "suggested_budget": float(report.suggested_budget),
        "warnings": report.warnings,
    }


def build_parser() -> argparse.ArgumentParser:
    default_csv = Path(__file__).with_name("data.csv")
    parser = argparse.ArgumentParser(
        description="Analyze grocery purchase CSV records and estimate the next budget."
    )
    parser.add_argument(
        "csv_file",
        nargs="?",
        type=Path,
        default=default_csv,
        help=f"Path to grocery purchases CSV file (default: {default_csv.name})",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=DEFAULT_TOP_CATEGORIES,
        help=f"Number of top categories to display (default: {DEFAULT_TOP_CATEGORIES})",
    )
    parser.add_argument(
        "--buffer",
        type=Decimal,
        default=DEFAULT_BUFFER_RATE,
        help=f"Price fluctuation buffer rate as decimal (default: {DEFAULT_BUFFER_RATE})",
    )
    parser.add_argument(
        "--round-to",
        type=Decimal,
        default=DEFAULT_ROUNDING_STEP,
        help=f"Round suggested budget up to nearest increment (default: {DEFAULT_ROUNDING_STEP})",
    )
    parser.add_argument(
        "--detailed",
        action="store_true",
        help="Include full category shares, cycle info, and planning takeaways.",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output the report as JSON.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = build_parser()
    args = parser.parse_args(argv)

    if args.top < 1:
        print("Error: --top must be at least 1.", file=sys.stderr)
        return 2

    try:
        records, warnings = load_purchases(args.csv_file)
        report = analyze_purchases(
            records,
            buffer_rate=args.buffer,
            rounding_step=args.round_to,
            warnings=warnings,
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    for warning in report.warnings:
        print(f"Warning: {warning}", file=sys.stderr)

    if args.json:
        print(json.dumps(report_to_dict(report), indent=2, ensure_ascii=False))
    elif args.detailed:
        print(format_detailed_report(report, top_n=args.top))
    else:
        print(format_summary(report, top_n=args.top))

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
