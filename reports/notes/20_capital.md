### Working capital and inventory optimization analysis (stage 20)

**Start with three bike variants and verify the six urgent replenishment cases in parallel.** At standard cost, a reduction of 268 units across those variants would match the value required to bring 31 products up to their baseline targets. Production planning must verify which future builds can actually be deferred.

#### How much of the balance can planners review?

The comparison covers 102 products worth \$7,916,513. It carries forward the August 2013 to May 2014 sales rates, a weekly review and seven stage 19 scenarios. For each product, the reduction limit is the positive difference between recorded units and the highest target across the seven cases. This leaves 42 products with \$1,050,418 eligible for review, about 38.4% of the \$2,737,163 baseline excess. The other \$1.69M protects against higher targets in at least one case.

For a fixed stock snapshot, taking every eligible unit maximizes the reduction subject to keeping each affected product at or above all seven targets. The calculation ignores minimum lots, substitution, transition time and contractual restrictions. Products already below a scenario target receive no cuts.

#### How much funding does each plan require?

Covering expected lead-time demand on six products requires \$10,285 after rounding units up per product. Stage 19 valued fractional gaps at \$10,223. Reaching reorder thresholds costs \$63,581 across 18 products. Restoring all 31 baseline targets requires \$300,578. Each estimate starts from the original stock. Only the last enters the plans below.

| Share of eligible units | Gross reduction | Net reduction after funding | Ending inventory | Annual cost reduction at 20% |
|---|---:|---:|---:|---:|
| 0% | \$0 | −\$300,578 | \$8,217,092 | −\$60,116 |
| 25% | \$256,967 | −\$43,611 | \$7,960,124 | −\$8,722 |
| 50% | \$520,818 | \$220,239 | \$7,696,274 | \$44,048 |
| 75% | \$781,422 | \$480,843 | \$7,435,670 | \$96,169 |
| 100% | \$1,050,418 | \$749,839 | \$7,166,674 | \$149,968 |

Each plan rounds reductions down per product. The zero row funds shortages without cutting any stock. The first tested share with a positive net reduction is 50%. The full plan lowers inventory value by 9.47%. Dollar totals use unrounded inputs.

![Net inventory reduction by policy](../../assets/figures/20_policies.png)

Bikes contribute \$807,059 of net reduction and accessories \$5,469. Clothing needs an additional \$62,689. Product balances remain separate even within a category.

<details>
<summary>Funding thresholds and category effects</summary>

![Whole-unit replenishment costs](../../assets/figures/20_funding.png)

![Category impact](../../assets/figures/20_categories.png)

</details>

#### What is the smallest pilot by product count?

Rank eligible balances by standard-cost reduction capacity. The largest two together reach \$290,671, short of the \$300,578 benchmark. A third product closes the difference. The pilot uses all eligible units of the first two and rounds up the required units of the third.

| Product | Units to review | Value |
|---|---:|---:|
| Road-250 Red, 58 | 117 | \$181,929 |
| Touring-2000 Blue, 50 | 144 | \$108,742 |
| Road-250 Black, 52 | 7 | \$10,885 |

The three lines total \$301,555 before individual display rounding. This minimizes the number of products touched for the benchmark. Other combinations may have lower execution costs. Check reserved quantities and build schedules before acting. A deferred build may avoid only part of its standard cost.

![Largest eligible balances](../../assets/figures/20_products.png)

#### What changes if supply slows or demand rises?

Apply the same full plan to each scenario. For each product, calculate the remaining positive difference between the scenario target and planned units. Value that gap at standard cost and subtract it from the baseline net reduction. The last column assumes those extra units can be supplied. The risk count is measured before this extra replenishment.

| Scenario | Remaining target gap | Lead-time risks | Net reduction after extra funding |
|---|---:|---:|---:|
| Baseline | \$0 | 0 | \$749,839 |
| Low demand | \$0 | 0 | \$749,839 |
| High demand | \$499,771 | 0 | \$250,068 |
| Supply delay | \$574,181 | 0 | \$175,658 |
| Severe supply delay | \$1,255,232 | 2 | −\$505,393 |
| Combined stress | \$2,372,139 | 3 | −\$1,622,300 |
| Demand shock | \$2,853,546 | 3 | −\$2,103,707 |

At historical demand, a 21-day lead time leaves a positive reduction. A 28-day wait requires additional investment. These gaps persist even at zero cuts because the affected products already lack enough stock for the stress cases. Forecast changes and confirmed receipts should trigger a fresh review. The seven cases are alternatives without probability weights.

![Investment under stress](../../assets/figures/20_stress.png)

#### How should finance interpret the result?

At an illustrative 20% annual rate, carrying cost falls from \$1,583,303 to \$1,433,335 if both balances represent year-round averages. Rates of 10% to 30% put the annual reduction between \$74,984 and \$224,952. Keep these annual estimates separate from the one-time inventory change. Fixed storage costs may remain unchanged.

![Annual carrying cost sensitivity](../../assets/figures/20_holding.png)

With all other working capital accounts fixed, the full plan reduces the inventory component of operating working capital by \$749,839. The data cannot establish the change in total net working capital or cash flow. A cash purchase, supplier credit and a sale on account affect different balance sheet accounts. Verify actual purchasing and production costs, payment dates, receivables and payables before forecasting liquidity. The model assumes replenishment is available when needed and does not measure realized service levels.
