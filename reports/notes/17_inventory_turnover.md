# Stage 17 — Inventory Turnover & Inventory Efficiency Analysis

**Which products warrant a closer look, and does faster turnover mean lower cost?** For the ten months through May 2014, 81 products with positive valued stock have no recorded sales. They account for **$8.88 million**, or **44.20%** of the stock value in the analysis. A separate simulation of 42 purchased products shows why the fastest turnover and the lowest replenishment cost can point to different lot sizes.

[Product review](../tables/17_turnover_review.csv) · [Scope comparison](../tables/17_turnover_summary.csv) · [Policy results](../tables/17_turnover_policy_summary.csv) · [Validation](../tables/17_turnover_validation.csv)

## What the available records measure

The AdventureWorks extracts contain a product-level stock snapshot, standard costs and sales activity. They lack a series of inventory balances and matched cost of goods sold (COGS). This limits the historical analysis to a **sales-to-stock proxy**. The stock snapshot has no verified alignment with either sales window. The policy simulation and the optional accounting calculation each use a separate denominator.

| Measure | Numerator | Denominator | Interpretation |
|---|---|---|---|
| Snapshot proxy | Recorded sales units × 365 / window days, valued at standard cost | Stock units in the snapshot × standard cost | Annualized sales relative to a single balance |
| Modeled annual turns | Annualized sales at standard cost | (Lot size / 2 + modeled safety stock) × standard cost | Simulated stock efficiency for a given lot size |
| Optional accounting turnover | Actual period COGS | (Opening inventory value + closing inventory value) / 2 | Period turnover for a supplied ledger row |

Group ratios use the sum of the numerator divided by the sum of the denominator for exactly the same products. Each product contributes once per group. This gives more weight to higher-value stock. A separate median gives each product equal weight. Never sum rows across overlapping scopes, windows, policies or segmentation dimensions.

## Coverage and product mix

The primary window covers August 1, 2013 through May 31, 2014 (304 days). The comparison adds June and July 2014 (365 days in total). Calendar days with no recorded sales stay in the annualization denominator.

![Catalog coverage and valuation](../../assets/figures/17_turnover_coverage.png)

Of 504 products, 72 lack a stock record, four have recorded zero stock, and 200 have positive stock with zero standard cost. Their proxy ratios are blank. There are 36 products with sales and a missing stock record, plus three with sales and zero recorded stock. Review their balance dates and inventory records before inferring availability.

The remaining 228 have positive stock and standard cost. The 99 screened products have sales on at least 30 days across at least six months. Another 48 have some sales but fall short of this criterion. The final 81 have zero recorded sales. They contribute zero sales flow and retain their stock value in the broadest ratio. Their individual days of cover are undefined.

| Primary sample | Products | Stock value | Annualized sales at standard cost | Weighted proxy | Aggregate cover |
|---|---:|---:|---:|---:|---:|
| All valued | 228 | $20,092,679 | $37,681,605 | 1.88× | 194.63 days |
| Active, including sparse histories | 147 | $11,212,546 | $37,681,605 | 3.36× | 108.61 days |
| Screened | 99 | $7,916,513 | $36,652,748 | 4.63× | 78.84 days |

![Sample effects on ratios and cover](../../assets/figures/17_turnover_scope.png)

The first two rows have identical annualized sales. Removing the $8.88 million of stock without recorded sales raises the ratio from 1.88× to 3.36× solely by changing the denominator. The screened sample covers 39.40% of total stock value. Its higher ratio reflects a change in product mix. The figures do not measure an improvement over time.

Aggregate days of cover equal 365 divided by the positive weighted proxy. They describe stock relative to recorded activity. They cannot predict a stockout date. Very small positive sales quantities can produce extreme coverage estimates.

## Categories, value and sales frequency

![Category-level ratio and stock value shares](../../assets/figures/17_turnover_categories.png)

Bikes account for 72.78% of valued stock and have a ratio of 2.42×. Clothing reaches 6.33× but accounts for just 0.69% of stock value. Components hold 21.78% of the value and have a ratio of 0.23×. All 32 components with positive stock value and sales have sparse histories. None pass the activity screen. Check production issues and bill-of-materials usage before interpreting their low sales volumes as slow consumption.

![Snapshot value and sales velocity for active products](../../assets/figures/17_turnover_velocity.png)

Of the 147 active products, 45 have annualized sales below one stock balance. **44 of these 45** have sparse sales histories. Classic Vest, L is the only screened product below this threshold, at 0.83×. At the other extreme, Bike Wash - Dissolver has a ratio of 78.28× and 4.66 days of cover. The first case calls for a review of how much stock is held. The second calls for checking open supply and recent availability. Neither ratio establishes a service failure.

The segment report groups positive ratios into below 1, 1 to below 4, 4 to below 12, and 12 or more. These cutoffs represent descriptive groups. A product exactly on a boundary enters the higher group. The report also preserves the inventory ABC class and the sales XYZ class for each specific window.

## Stock without recorded sales

![Largest stock balances without recorded sales](../../assets/figures/17_turnover_no_sales.png)

The 43 class A products in this group account for $7.65 million of the $8.88 million. Road-150 Red, 44 leads the list at $484,199. Nine of the 81 products are marked as non-salable and account for $866,845. Review product retirement dates, longer sales history, transfers, production consumption and unit conversions before deciding how much of any balance is excess.

The review file assigns one primary reason per item. Missing balances take precedence, followed by zero balances, missing valuation due to zero cost, no sales, sparse history, a ratio below one, an existing modeled reorder flag and a ratio of at least 12. Other products are marked for monitoring. The reorder flag remains available separately when reasons overlap. Value ranks are calculated within a reason for positively valued items only.

## Window sensitivity

![Ten-month and twelve-month comparison](../../assets/figures/17_turnover_windows.png)

The weighted proxy falls from 4.63× to 3.86× for the screened group. All 99 matched screened products have lower ratios in the longer window. The median individual change is −16.71%. Adding 61 calendar days with no additional sales would mechanically reduce the rate by 16.71% because the annualization factor changes from 365/304 to 365/365. Stage 14 identified fewer sales records in June and none in July. Coverage is therefore a plausible explanation for much of the difference. The two overlapping windows cannot establish a business trend.

## Replenishment efficiency for the 42 EOQ products

![Simulated turns and replenishment costs](../../assets/figures/17_turnover_policies.png)

| Lot rule | Modeled average inventory value | Annual turns | Inventory days | Annual ordering and holding cost |
|---|---:|---:|---:|---:|
| 30 days of sales | $150,044 | 9.21× | 39.61 | $55,405.07 |
| Integer EOQ | $167,943 | 8.23× | 44.34 | $48,582.53 |
| 60 days of sales | $206,820 | 6.68× | 54.60 | $54,105.03 |

The 30-day lot has the fastest modeled turnover. It carries about $17,899 less average inventory than EOQ, while its annual ordering and holding cost is $6,822.54 higher. Smaller lots raise the number of ordering events. The 60-day lot ties up more stock and costs $5,522.50 more per year than EOQ. The comparison uses the stage 16 baseline of $50 per product-specific order event and a 20% annual holding rate, including the same buffer for each product across policies. These are hypothetical costs. Procurement feasibility, shortages and realized savings remain unmeasured.

## Reproduce in PyCharm

Extract the stage files into the existing repository root. Use Python 3.9 or newer with pandas, NumPy and Matplotlib. No SQL connection, command-line flags or changes to previous scripts are required.

1. Confirm that `reports/tables/` contains `16_eoq_product_review.csv`, `16_eoq_policy_comparison.csv` and `16_eoq_validation.csv`. Run the stage 16 analysis first if needed.
2. Run [17_analyze_inventory_turnover.py](../../scripts/17_analyze_inventory_turnover.py). Review the validation status before using the outputs.
3. Run [17_plot_inventory_turnover.py](../../scripts/17_plot_inventory_turnover.py). It reads the stage 17 reports and writes seven PNG files under `assets/figures/`.

The packaged results use the archived stage 16 CSVs and their default assumptions. All 88 checks passed without a ledger. The checks cover product keys, dates, source consistency, missing values, weighted ratios, segment totals, eligibility, policy costs and output validity. They do not verify the raw SQL source. The interpretation above refers to that run. Update the written findings if inputs change.

### Optional accounting input

Copy the [empty template](17_accounting_input_template.csv) to `dataset/processed/17_accounting_input.csv` only if matched accounting data are available. Supply one row per known product ID for a single common period. Use dates in `YYYY-MM-DD` format with inclusive bounds, nonnegative amounts in one currency, and a consistent valuation basis. Keep the ledger local. Review the generated accounting CSV before sharing it.

The script reports period turnover, annualized turnover (period turnover × 365 / period days) and inventory days (period days / period turnover). The two-balance approximation may misrepresent seasonal or volatile inventory. Zero average inventory leaves both turnover and days blank. With positive average inventory and zero COGS, turnover is zero and days remain blank. With no input, the accounting CSV contains headers only. Remove the optional input before rerunning the reference case.

### Report index

| File in reports/tables | Grain | Reference rows |
|---|---|---:|
| [Products](../tables/17_turnover_products.csv) | Product × window | 1,008 |
| [Coverage](../tables/17_turnover_coverage.csv) | Window × mutually exclusive group | 12 |
| [Summary](../tables/17_turnover_summary.csv) | Window × sample | 10 |
| [Segments](../tables/17_turnover_segments.csv) | Window × sample × dimension × observed segment | 98 |
| [Review](../tables/17_turnover_review.csv) | Product, primary window | 504 |
| [Window sensitivity](../tables/17_turnover_window_sensitivity.csv) | Matched master product | 504 |
| [Policy products](../tables/17_turnover_policy_products.csv) | Eligible product × window × policy | 252 |
| [Policy summary](../tables/17_turnover_policy_summary.csv) | Window × policy | 6 |
| [Accounting](../tables/17_turnover_accounting.csv) | Supplied product and period | 0 |
| [Validation](../tables/17_turnover_validation.csv) | Check | 88 |
