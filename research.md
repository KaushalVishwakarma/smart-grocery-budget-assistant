# Step 1: Research & Problem Lock

**Beneficiary:** My Mother (Sushila), who manages daily and weekly grocery and household shopping for our family.
**Place:** Kirana Store, Sabzi Mandi, and Local Market (Mira Road)
**Date:** 2026-12-03

---

## 1. The Problem (5 Lines)

My mother regularly visits our nearby local market and kirana store to buy groceries, vegetables, dairy, fruits, and household essentials for our family.
Because most local market purchases happen in cash or via small individual UPI transfers without itemized digital receipts, she estimates the budget for the next shopping cycle from memory.
Prices of daily perishables like tomatoes, onions, potatoes, and dairy fluctuate frequently from week to week.
Without a simple way to look back at past spending across categories, it is hard to see which categories quietly drive up the bill or how much cash/UPI to set aside next time.
She needs a lightweight tool that turns simple purchase logs into total/average spending, top categories, and a realistic budget estimate for the next cycle.

---

## 2. Two Existing Solutions & Why They Do Not Fit Her

1. **Axio (formerly Walnut) / Automated SMS Expense Trackers**
   - *How it works:* Reads bank/UPI SMS alerts automatically to categorize spending.
   - *Why it does not fit:* At our local *sabzi mandi* and neighbourhood stalls, she pays either in cash (which shows up only as a lump-sum ATM withdrawal) or via personal P2P UPI QR codes (which appear as generic `"Paid to <Person Name>"` alerts). Axio dumps these into `"Transfer"` or `"Uncategorized"` and cannot separate vegetables from groceries or household items—plus it pushes loan/credit prompts she does not want.

2. **Splitwise / Spreadsheets (Excel / Google Sheets)**
   - *How it works:* Splitwise tracks shared IOUs across people; Excel/Sheets allows manual row-by-row tracking with formulas.
   - *Why it does not fit:* Splitwise is built for settling debts between flatmates/groups, not estimating a single household's next shopping-cycle budget. Raw spreadsheets require remembering formulas, formatting, and manual category grouping on a phone or laptop every time, which creates friction for quick weekly planning.

---

## 3. Two Sources Actually Read (with 3-Line Notes)

1. **Reserve Bank of India (RBI) Working Paper No. 08/2024 — *"Vegetables Inflation in India: A Study of Tomato, Onion and Potato (TOP)"*** (Ranjana Roy et al., 2024 — `rbi.org.in` Working Paper Series)
     This RBI study shows that Tomato, Onion, and Potato (TOP) drive sharp spikes in India's food inflation due to weather shocks, seasonal supply gaps, and value-chain markups.
     Farmers receive only about 33%–37% of the retail rupee paid by consumers, while middle-layer logistics and seasonal shortages create rapid retail price swings.
     This explains why estimating a household's vegetable budget from last month's memory fails—a practical budget needs a small volatility buffer rather than a strict bare average.

2. **MoSPI Consumer Price Index (CPI) Base Revision (2024 = 100) / Household Consumption Expenditure Survey 2023–24** (search on `mospi.gov.in`)
     MoSPI's revised CPI basket assigns **36.75%** weight to Food and Non-Alcoholic Beverages (down from 45.86% in the 2012 series, yet still the largest single household consumption group).
     Because food and daily groceries make up over a third of typical Indian household expenditure, even small unmonitored overspending in staples and perishables meaningfully affects monthly finances.
     Tracking category-level shares (e.g., staples vs. perishables) helps a household focus attention where it actually changes the total bill.

