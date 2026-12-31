# 23 — Inventory policy simulation and optimization

[Decisions by product](../tables/23_final_plan.csv) · [Scenario comparison](../tables/23_final_scenarios.csv) · [Offline dashboard](../../23_policy_dashboard.html) · [Persian guide](../../23_run_FA.md)

## Decision

Pilot daily fixed-lot replenishment if the business measures service by the proportion of units it can supply immediately. Keep optimized periodic review on the shortlist if a shortage anywhere in a replenishment cycle is unacceptable. Check capital requirements and actual setup costs before changing the product master.

![Three replenishment strategies on identical test paths](../../assets/figures/23_policy_review.png)

The refined daily rule delivered about 4,277 more units immediately each simulated year than the Stage 22 weekly rule. It also tied up an estimated **$979,964 more in average inventory at standard cost**. A lower annual operating expense can coincide with a higher working capital requirement. This additional balance is a difference between two simulated operating policies. It cannot be combined with the snapshot gaps in stages 19–22.

## 23.01 · Scope and objectives

The inputs are the [Stage 22 extracts](../../reference/23_inputs/) for 42 purchased items and 60 manufactured bikes, the same 102 products as the planning analysis. The 16 sparse-sales items remain outside automated planning. The primary constraint is a 95% unit fill rate per SKU. This is a proposed threshold. The objective minimizes holding and order/setup cost subject to that constraint. Service is enforced through a screening requirement, with a stricter 96.5% search target to allow for noise. Capacity, budget and shared order constraints are absent, so the search is separable by product.

The main experiment represents recurring operation. A [separate check](../tables/23_exposure.csv) starts with recorded stock and assumes no inbound supply before the lead time ends. For each of 256 draws, it measures the positive part of demand minus stock. The first-pass risk estimate for Hitch Rack - 4-Bike is 100% in those draws because recorded stock is zero. The average uncovered value is approximately $6,038. This snapshot needs a physical count and an open-order check. It cannot describe the service achieved after the proposed policy is running.

![Opening inventory exposure](../../assets/figures/23_snapshot.png)

## 23.02 · Demand and timing

Stage 22 observed sales through May 2014. Daily mean demand equals the June MA3 projection divided by 30. Holding this rate for a 365-day year creates a common scenario for policy comparison. The year is hypothetical. Sales can be censored by prior shortages and omit internal consumption.

- Let M be the monthly projection and E the RMSE of four prior one-month forecasts. The assumed demand-rate CV is `sqrt(max(E² − M, 0)) / M`. This subtracts a Poisson variance floor. Treating forecast error as demand dispersion is a modeling assumption.
- Each simulated year has a randomized 30-day block boundary. Within each block, log demand intensity has a common and a product-specific independent standard normal shock with equal weights, `z = (market + item) / sqrt(2)`. The 0.5 log-shock correlation is illustrative.
- With volatility factor v and demand factor f, `sigma² = log(1 + (v × CV)²)`. Daily quantities are independent conditional Poisson draws with mean `f × M / 30 × exp(sigma × z − sigma² / 2)`. This preserves the expected rate while allowing bursts. Real calendar effects and lead-time distributions require additional data.
- Lead time is fixed within a case. The tests vary demand, delivery time and volatility. Both demand and delay change in the combined case. Mutually exclusive cases have no assigned probabilities.
- Within each replication, all policies see identical product demand paths. Market shocks are shared across SKUs for portfolio aggregation. NumPy uses seed 23017 with separate streams for search, initial tests, refinement and final tests. The analysis treats annual paths as independent replicates.

## 23.03 · Daily review and periodic review

At dawn, receive due supply, clear backorders, then review inventory position before serving that day's new demand. Position equals on-hand plus scheduled units minus backlog. Receipts take L calendar days. Positive on-hand and backorders are the positive and negative parts of net stock. All unmet units wait until a later receipt. Only units filled at first request count as immediate service.

**Daily (r,Q).** Review inventory position every morning, a daily approximation to continuous review. At or below r, add the smallest positive multiple of Q that brings the position above r. Multiple lots on the same day incur one product-specific order charge.

**Periodic (P,S).** Every 3, 7 or 14 days, order the gap from position to S if positive. The Stage 22 reference uses the original weekly target at P = 7. A single receipt may cover many outstanding customer requests.

The simulator calculates these balances directly from cumulative demand. It begins with a uniform order-cycle position or review-day offset. A 45-day demand prefix supplies the history for outstanding receipts and the previous review. The maximum tested lead plus review interval is 42 days. This construction removes dependence on a single starting balance. For fixed lots, the position after review on day u is `r + 1 + ((initial phase − cumulative demand before u) mod Q)`. For periodic review, position is S immediately after each review. Subtract demand from the last covered review through today to recover closing net stock. An independent daily ledger tests receipt timing, overlapping replenishments, multiple lots and gaps with zero demand.

## 23.04 · Economic order quantities and first search

The Stage 16 cost assumptions are $50 per product event and 20% per year on average positive closing stock at standard cost. Manufactured items use the same fee as an illustrative setup charge. Recompute annualized D from MA3 and choose the cheaper positive integer adjacent to `sqrt(2 × D × fee / (unit cost × rate))` under the classical ordering and cycle holding cost formula.

The [first grid](../tables/23_search.csv) crosses five rounded EOQ multiples (0.5, 1, 1.5, 2 and 3) and three periodic alternatives with eight safety multipliers (0, 0.5, 1, 1.645, 2, 2.5, 3 and 4). It also includes the recorded reorder point paired with EOQ. That pairing is a constructed comparator. The data do not establish the actual ordering practice. The first grid uses 65 candidate rows per item, including possible coincident thresholds.

The initial level uses mean demand over the lead time for Q, or lead plus review for periodic, plus the Stage 22 linearly scaled error buffer. An exact Stage 22 threshold takes precedence at its original 1.645 setting. The search uses 96 simulated years at a 96% screen and tests 256 new years. When no candidate passes within one family, its comparison uses the highest-fill candidate. The fixed-lot family required this fallback for Road-250 Black, 44. The pooled selection could meet the search screen on every item.

![Initial grid comparison](../../assets/figures/23_first_pass.png)

Eight individual products missed the 95% objective despite a 96.87% portfolio fill estimate. This led to the second experiment. Keep first-pass outputs and final outputs separate. The weekly comparator differs slightly between experiments because they use independent random draws.

## 23.05 · Integer threshold optimization

The [refined search](../tables/23_integer_search.csv) uses 512 fresh paths and the same eight lot or review designs. For each day with demand d, express opening net stock as `level + a`. Unit j can be filled immediately if `level ≥ j − a`. A cumulative count of these required levels yields the smallest nonnegative integer covering the desired fraction of demand. The previous integer is checked explicitly. At fixed design, receipt counts are independent of the threshold under backordering and holding costs increase weakly with it. The minimum feasible integer therefore minimizes modeled cost for that design.

Select the lowest-cost feasible design at each service screen. The final rule uses the 96.5% screen for all SKUs. The periodic comparator uses the cheapest of the three periodic designs under that same screen. The resulting optimum applies to this design set, cost model and simulation sample. Other lot sizes, review periods and shared capacity could change the choice.

![Search cost by service requirement](../../assets/figures/23_frontier.png)

The simulated search cost increases from $808,524 at a 95% screen to $922,441 at 96.5%, then $1,110,026 at 98%. These values describe the search sample. Independent test costs below use frozen rules.

The selected design uses daily fixed lots for all 102 products. Twenty-five products stay at EOQ, 34 move to 1.5 times EOQ, 37 move to twice EOQ and six move to three times EOQ. Compared with Stage 22, 69 reorder points rise and 33 fall. Daily review has no separate monitoring charge. The conclusion depends on the ability to monitor positions daily.

![Selected quantity versus EOQ and reorder point versus Stage 22](../../assets/figures/23_settings.png)

## 23.06 · Independent validation and service

The [final comparison](../tables/23_final_scenarios.csv) uses 1,024 new paired years per scenario. The fill rate is total units supplied immediately divided by total units requested. Cycle service counts complete positive-receipt intervals with no end-of-day backlog, divided by all complete intervals. The first and last partial cycles are excluded. Ratios pool units or cycles across items. Policies change cycle frequency and length, so cycle service can move in the opposite direction to unit fill.

| Final baseline | Weekly reference | Refined daily | Refined periodic |
|:--|--:|--:|--:|
| Immediate unit fill | 93.69% | 96.51% | 96.53% |
| Complete cycles without a backlog | 95.06% | 88.34% | 96.12% |
| Products below 95% fill | 79 | 0 | 0 |
| Expected units delayed per year | 9,550 | 5,273 | 5,253 |
| Mean daily backlog in units | 132.1 | 52.9 | 71.8 |
| Events per year | 5,286 | 1,299 | 4,070 |
| Annual holding cost | $661,795 | $857,788 | $953,597 |
| Annual order cost | $264,296 | $64,963 | $203,484 |
| Annual cost | $926,092 | $922,751 | $1,157,080 |

Totals use full precision. The refined periodic policy costs about $234,330 more per year than the daily solution but has 7.78 percentage points higher cycle service. Operations that prioritize avoiding any shortage in a cycle should consider periodic review and evaluate it against their own service constraint.

![Fill rate and cycle service](../../assets/figures/23_service.png)

The refined daily fill rate has a 95% Monte Carlo interval of 96.35–96.67%. All 102 point estimates pass, but two individual lower bounds fall below 95%. Retest Women's Mountain Shorts, L (95.14% point estimate, 94.36% lower bound) and Touring-1000 Blue, 60 (95.60%, 94.90%). The other 100 remain pilot candidates subject to operational review. The intervals use an annual-path ratio standard error for fill and paired annual differences for cost. They describe Monte Carlo noise only, with no simultaneous guarantee across all products.

![Lowest individual confidence limits](../../assets/figures/23_uncertainty.png)

## 23.07 · Costs, working capital and assumptions

Against the weekly reference, lower ordering expense offsets $195,993 in additional annual holding cost. The net modeled cost advantage is **$3,341 per year**, about 0.36%. Its approximate 95% paired interval is $2,536–$4,145. The refined policy was cheaper in only 60.35% of simulated years. An outcome in one year may differ materially from the long-run mean.

![Cost breakdown](../../assets/figures/23_cost_components.png)

![Distribution of paired annual cost changes](../../assets/figures/23_paired_cost.png)

At a 20% carrying rate, the break-even fee is **$49.16 per event**, close to the assumed $50. At $25 the daily plan costs $96,326 more per year. [Final pricing](../tables/23_final_prices.csv) changes prices while holding the selected settings fixed. The [first-pass sensitivity](../tables/23_cost_sensitivity.csv) instead chooses again from the original grid at nine combinations, reporting recalculated EOQ as a diagnostic.

![First-pass cost sensitivity](../../assets/figures/23_sensitivity.png)

The cost model excludes shortage penalties, lost margin, purchasing spend, production constraints, expediting and the cost of daily monitoring. The shift in average stock value alone warrants a cash and storage review. A saving in the simulation is not realized cash.

## 23.08 · Stress and release criteria

Holding the daily settings fixed, fill drops to 93.66% under 20% higher demand, 89.78% with a 21-day lead and 72.65% under 28 days plus 20% higher demand. Halving demand-rate volatility raises fill to 99.25%. A lower holding cost under stress can reflect depleted stock. Do not rank disrupted policies on holding cost alone.

![Scenario results](../../assets/figures/23_stress.png)

1. Review the [final SKU list](../tables/23_final_plan.csv), starting with the two retest flags. Confirm available stock, backorders, inbound dates, minimum lots, pack sizes and actual production setup charges.
2. For Hitch Rack - 4-Bike, the simulated threshold is 405 units and the fixed lot is 290. At an inventory position of zero the policy would require two lots. Do not issue that order from a zero stock snapshot without checking inbound units.
3. Pilot a limited group, log demand and unfilled units daily, and track receipt dates and cycle service. Refit if realized lead times depart from 14 days. Approve a wider rollout only after checking service, space and the extra inventory commitment.
4. Revisit the sales model with more history. Four monthly forecast errors cannot identify the daily demand process or the degree of cross-product correlation. No live purchase orders or manufacturing instructions were created.
