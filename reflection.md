# Step 4: Reflection

## What I Got Wrong at the Start
When I first framed the problem statement, I put myself (`Kaushal`) as the person benefiting from the tool and assumed household budgeting failed because nobody recorded expenses at all. Reading the assignment rules carefully and talking to my mother (`Sushila`) proved both wrong. First, the tool needed to help someone else—my mother, who actually does the shopping. Second, she already writes daily expenses down in a handwritten notebook and actively compares prices or switches to cheaper alternatives. Her real problem wasn't missing data; it was that 30 scattered daily notebook entries don't show category totals (for example, `Household` reached ₹2,210—more than `Grocery` at ₹1,350 or `Vegetable` at ₹1,310) or convert cleanly into next month's budget. I also initially entered my November notebook table transposed (dates across columns instead of rows), which had to be restructured into `data.csv`.

## What I Would Cut
If I rebuilt this strictly for my mother's weekly workflow, I would cut the `--json` output mode, multi-month recency weighting, and some of the extra CLI flags (`--round-to`, `--top`). For a single-month household notebook, one clear command (`python grocery_budget.py`) showing category totals, Cash vs. UPI split, costliest single items, and a straightforward suggested budget is all she actually uses.

## Where AI Helped
AI saved significant time on structuring clean Python code (`grocery_budget.py`), handling Indian rupee formatting (`₹6,500`), parsing messy CSV edge cases (like `"Milk,Curd"` or invalid rows), and writing `unittest` checks. Running those tests actually caught a subtle `Decimal` rounding bug where `4666.67 * 1.05 = 4900.0035` jumped an extra ₹100 during ceiling rounding. AI also helped structure the step-by-step Git commits and quickly transpose my wide Excel layout into row-based `data.csv`.

## Where AI Wasted Time or Got Things Wrong
Before checking the assignment's real-data rules, AI generated a dummy `sample_purchases.csv` with made-up round numbers, which had to be removed later so it wouldn't conflict with my real notebook data. Some generated text also made wrong assumptions before seeing my actual entries—for example, hardcoding a takeaway about *"bulk staple purchases"* even when `Household` (soaps and detergents) turned out to be the top category instead of `Grocery`, which had to be corrected after running the tool on `data.csv`.

