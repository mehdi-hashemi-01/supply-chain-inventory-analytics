# Stage 19 — Excess inventory and stockout risk

**Check availability on six products first.** Three show zero units (859, 876 and 882). The others have about 4.7 to 8.3 days of cover. All six fall short of expected lead-time demand in every scenario. The largest baseline gap belongs to Hitch Rack - 4-Bike (876), at $4,404 of standard cost. Verify available units, reservations and incoming deliveries before acting.

[Dashboard](../19_inventory_risk_dashboard.html) · [Action list](../tables/19_inventory_actions.csv) · [Validation](../tables/19_inventory_validation.csv) · [PyCharm instructions](../../19_run_FA.md)

## Coverage and purpose

The [catalog](../tables/19_inventory_risk.csv) retains all 504 products. The baseline uses 102 products with known stock, positive cost, external sales eligibility and sales on at least 30 days across at least six months. They include 42 purchased items and 60 manufactured bikes. Stock worth $7.92M enters the model. The same timing assumptions make scenarios comparable across supply types. Actual production and procurement cycles may differ.

The exclusion rules run in order. Missing balances (72), zero cost (200), possible internal use or components (71), no recent sales (43 remaining) and sparse sales (16 remaining) require separate checks. An observed zero balance is valid for three eligible products. Stage 18 reviewed slow movement, while this model requires sustained sales evidence. Only one of the 126 Stage 18 candidates qualifies here. Do not add the two stages’ values.

[Coverage](../tables/19_inventory_coverage.csv) includes the recorded safety and reorder thresholds. Across the catalog, 69 known balances fall below recorded safety stock and seven below the recorded reorder point. These are separate comparisons. The master reorder point is below master safety stock in this dataset. Stage 19 calculates its own planning thresholds.

## Baseline and interpretation

| Status | Products | Meaning |
|---|---:|---|
| Lead-time risk | 6 | Stock below expected demand during the wait |
| Buffer risk | 12 | Covers the wait but falls below the modeled reorder point |
| Below target | 13 | Reaches reorder point but falls below periodic target |
| At target | 1 | Exactly at the rounded target |
| Above target | 70 | Stock exceeds target |

The first three rows total 31 products with $300,578 below target. The **$10,223 lead-time gap** is a subset of that exposure. Adding the two amounts would double count. Among the six immediate flags, three are C and three have zero stock outside the ABC ranking. Checking only A products would miss all six.

![Risk distribution](../../assets/figures/19_inventory_distribution.png)
![ABC risk matrix](../../assets/figures/19_inventory_matrix.png)
![Lead-time gaps](../../assets/figures/19_inventory_stockout.png)

## Where to investigate above-target stock

The baseline identifies $2.74M above target. Bikes contribute $2.67M, or 97.5%. There are 50 bikes above target, nine below and one exactly at target. The biggest individual balance above target is Road-250 Red, 58 at $259,676. Its smallest excess across the scenarios is $181,929. Check outstanding sales orders, product substitutions and production commitments first.

For Stage 20, filter the action list to the 42 products with seven above-target cases. Their baseline excess is $1.86M. Summing each product’s smallest excess yields **$1.05M**. This measures sensitivity within the tested range only. It cannot establish recoverable cash, realizable prices or actual savings.

![Value gaps](../../assets/figures/19_inventory_valuation.png)
![Category comparison](../../assets/figures/19_inventory_categories.png)
![Largest excess balances](../../assets/figures/19_inventory_excess.png)

## Scenario comparison

| Scenario | Demand | Lead days | Above target | Below target | Lead risks | Above value | Below value |
|---|---:|---:|---:|---:|---:|---:|---:|
| Baseline | 100% | 14 | 70 | 31 | 6 | $2,737,163 | $300,578 |
| Low demand | 80% | 14 | 80 | 22 | 6 | $3,593,038 | $73,192 |
| High demand | 120% | 14 | 65 | 37 | 8 | $2,152,453 | $800,350 |
| Supply delay | 100% | 21 | 64 | 38 | 13 | $2,091,487 | $874,760 |
| Severe supply delay | 100% | 28 | 53 | 48 | 15 | $1,619,465 | $1,555,810 |
| Combined stress | 120% | 28 | 49 | 53 | 18 | $1,174,475 | $2,672,717 |
| Demand shock | 150% | 21 | 42 | 58 | 18 | $1,050,418 | $3,154,124 |

At baseline demand, adding seven days to supply time raises lead risks from six to 13. A 20% demand rise alone adds two. Combined stress and demand shock both flag 18 products. Combined stress has the larger lead gap ($44,361 versus $39,105), while demand shock has the larger full target gap. Timing matters for the immediate check. The longer protection period also includes the weekly review and safety buffer.

![All scenarios](../../assets/figures/19_inventory_scenarios.png)
![Demand sensitivity](../../assets/figures/19_inventory_demand.png)
![Lead sensitivity](../../assets/figures/19_inventory_lead_time.png)

## Calculation and controls

For August 2013 through May 2014, daily demand proxy d equals recorded sales units divided by 304 and multiplied by scenario factor m. Coverage equals stock divided by d. The reference buffer B is the Stage 16 export of the modeled 14-day safety stock. The model scales the rounded buffer with the square root of the horizon and assumes constant relative demand variability. This illustrative approximation assumes independent daily variation and fixed lead time in each scenario. It does not estimate a service probability.

- Buffer for h days = ceil(B × m × sqrt(h / 14)).
- Reorder threshold = ceil(d × L + buffer for L days).
- Periodic target = ceil(d × (L + 7) + buffer for L + 7 days). Seven days is an assumed review interval.
- Excess and shortfall are the positive parts of stock minus target and target minus stock. Multiply each by unit standard cost. Lead gap is the positive part of d × L minus stock, before rounding. Buffer gap compares stock with the lead buffer alone.
- P1 covers baseline lead risks (6). P2 covers remaining lead risks in other scenarios or baseline buffer risks (14). P3 covers remaining baseline shortfalls and persistent excess (53). Monitor covers the remaining 29. Each product has one priority. Scenario frequencies are counts without probability weights.

![Coverage](../../assets/figures/19_inventory_coverage.png)
![Targets](../../assets/figures/19_inventory_target.png)
![Priority](../../assets/figures/19_inventory_actions.png)

The [baseline targets](../tables/19_target_inventory.csv), [excess](../tables/19_excess_inventory.csv), [shortfalls](../tables/19_inventory_shortfall.csv), [lead risks in any case](../tables/19_stockout_risk.csv), [matrix](../tables/19_abc_risk_matrix.csv) and [categories](../tables/19_category_risk.csv) use the same product keys. The [714 scenario rows](../tables/19_scenario_analysis.csv) support the [seven summaries](../tables/19_scenario_summary.csv). Select one scenario before summing values.

The stock snapshot cannot be aligned to the sales cutoff. The screen omits outstanding orders, backorders, reservations, inbound receipts, capacity and material consumption. Targets use on-hand quantities as a proxy for inventory position. Outcomes are conditional comparisons. No historical stockout or purchase requirement is established.
