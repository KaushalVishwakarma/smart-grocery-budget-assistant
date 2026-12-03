# Smart Grocery Budget Assistant

**Person:** Sushila (Mother — Household Grocery & Kitchen Manager)
**Place:** Kirana Store, Sabzi Mandi, and Local Market, Mira Road
**Date:** 2026-12-03
**Demo Video (3-min screen recording):** `[Add your screen recording link here]`

---

## What This Tool Does

A lightweight, zero-dependency Python CLI tool that reads my mother's real grocery and household purchase log from [data.csv](data.csv) and outputs:
- Total spending and average expense per purchase
- Top spending categories
- Cash vs. UPI split (`--detailed`)
- A suggested budget for the next cycle (baseline + 5% volatility buffer, rounded up to the nearest ₹100)

---

## How to Run

```bash
# Default summary (reads data.csv)
python grocery_budget.py

# Detailed category breakdown, Cash vs. UPI split, and planning takeaway
python grocery_budget.py --detailed

# Custom buffer (e.g. 10%) or rounding step (e.g. ₹50)
python grocery_budget.py data.csv --top 4 --buffer 0.10 --round-to 50

# JSON output
python grocery_budget.py --json

# Run automated tests
python -m unittest -v test_grocery_budget.py
```

---

## Real Output (on `data.csv`)

```text
Total Expenses: ₹6,500

Average Expense Per Purchase: ₹216.67

Top Spending Categories:
1. Household - ₹2,210
2. Milk,Curd - ₹1,630
3. Grocery - ₹1,350

Suggested Budget For Next Purchase:
₹6,900

--- Detailed Breakdown & Insights ---
Purchases Analyzed: 30 (across 1 cycle(s))
Baseline Cycle Spend: ₹6,500
Volatility Buffer Applied: 5.0% (rounded up to nearest ₹100)

All Categories:
- Household: ₹2,210 (34.0% | 8 purchases)
- Milk,Curd: ₹1,630 (25.1% | 9 purchases)
- Grocery: ₹1,350 (20.8% | 3 purchases)
- Vegetable: ₹1,310 (20.2% | 10 purchases)

Payment Modes:
- Cash: ₹3,480 (53.5% | 15 purchases)
- UPI: ₹3,020 (46.5% | 15 purchases)

Costliest Purchases (Where Lower-Price Alternatives Help Most):
- Wheat (Grocery): ₹600
- grain, Dal (Grocery): ₹500
- washing liquid (Household): ₹500

Planning Takeaway:
- Household is the largest spending driver at 34.0% across 8 purchases; reviewing items here offers the biggest budget impact.
```

---

## What It Gets Wrong (Honest Limitations)

1. **Treats all categories with the same 5% buffer:** Staples and detergents (`Household` / `Grocery`) stay relatively steady, while perishables like tomatoes or onions (`Vegetable`) can jump 30%–50% in a bad week. A flat 5% buffer underestimates vegetable spikes and over-buffers fixed-price items.
2. **Cannot predict one-off events:** Festivals, visiting guests, or bulk stock-ups (like a 10 kg wheat sack) distort a single month's total; the tool assumes the next cycle looks broadly like past cycles.
3. **Blind to unlogged or misclassified items:** If an item like cooking oil is logged under `HouseHold` instead of `Grocery`, or a small cash purchase is forgotten, the category breakdown shifts.
4. **No item-level unit price tracking:** It tracks total ₹ spent per row rather than ₹/kg inflation across trips, so it flags *where* spending went, not *whether* unit prices rose.
5. **Small sample risk:** A 1-month log (`30` rows, `1 cycle`) cannot separate seasonal trends from normal spending.

---

## Repository Files

- `research.md` — Problem lock, existing alternatives, and source notes
- `fieldwork.md` — On-site visit notes, timestamped photos, and conversation with Sushila
- `data.csv` — 30 purchase entries collected for November 2026
- `grocery_budget.py` — CSV parser, spending analyzer, Indian rupee formatter, and CLI
- `test_grocery_budget.py` — Unit tests covering formatting, dirty CSV rows, multi-month weighting, and CLI execution
- `reflection.md` — Personal reflection on the process
- `ai-chats/` — Exported AI conversations used during the assignment
