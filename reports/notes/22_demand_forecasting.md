# Stage 22 — Demand forecasting and predictive inventory planning

## Decision summary

A simple three-month moving average (MA3) is a more defensible planning anchor than the product-specific model-selection strategy on the observed holdout. Even MA3 has large errors: the forecasts are useful for stress-testing replenishment plans, not for automatically releasing stock or issuing orders.

The MA3 baseline identifies **9 immediate lead-time flags**, compared with six in Stage 19. All six earlier flags remain, and three previous buffer-risk items move into the immediate group. At the weekly-review target, 71 products have $2,823,569 above target; 31 have $326,811 below target. Both amounts are at standard cost, not recoverable cash or lost revenue.

[Forecasts](../tables/22_ma3_forecast.csv) · [Inventory plan](../tables/22_inventory_plan.csv) · [Scenario comparison](../tables/22_inventory_strategy_comparison.csv) · [Validation](../tables/22_validation.csv) · [Run guide](../../22_run_FA.md)

## Where to start

| Section | Question | Output |
|---|---|---|
| 22.01 | What dates are usable? | [Coverage](../tables/22_calendar.csv) · [Monthly sales](../tables/22_monthly_demand.csv) · [Catalog](../tables/22_scope.csv) |
| 22.02 | Which patterns occur? | [ADI and CV²](../tables/22_demand_patterns.csv) |
| 22.03 | What is the baseline? | [MA3](../tables/22_ma3_forecast.csv) · [Rolling forecasts](../tables/22_backtest.csv) |
| 22.04 | Which models qualify? | [Selection](../tables/22_model_selection.csv) · [Projections](../tables/22_future_forecast.csv) |
| 22.05 | Which sparse items warrant review? | [Sparse comparisons](../tables/22_sparse_model_accuracy.csv) |
| 22.06 | How accurate are the forecasts? | [Methods](../tables/22_model_accuracy.csv) · [Same rows](../tables/22_matched_models.csv) · [Categories](../tables/22_category_accuracy.csv) · [Selected model by product](../tables/22_product_accuracy.csv) · [Horizons](../tables/22_multihorizon_accuracy.csv) · [Forecast detail](../tables/22_multihorizon_backtest.csv) |
| 22.07 | Which months show bias? | [Monthly errors](../tables/22_monthly_accuracy.csv) · [Selected predictions](../tables/22_selected_holdout.csv) |
| 22.08 | How much does the buffer matter? | [Sensitivity](../tables/22_buffer_sensitivity.csv) |
| 22.09 | Which thresholds change? | [Reorder points and targets](../tables/22_inventory_plan.csv) |
| 22.10 | Which products face a lead-time gap? | [Risk matrix](../tables/22_risk_matrix.csv) · [MA3 detail](../tables/22_inventory_scenarios.csv) · [Scenario totals](../tables/22_scenario_summary.csv) |
| 22.11 | How persistent is excess? | [Excess matrix](../tables/22_excess_matrix.csv) · [Categories](../tables/22_inventory_categories.csv) · [All cases](../tables/22_inventory_strategy_scenarios.csv) |
| 22.12 | Who should review each product? | [Ordered queue](../tables/22_review_queue.csv) · [Strategy totals](../tables/22_inventory_strategy_comparison.csv) |

## Data and scope

The Stage 14 monthly Sales stream combines the prior current and archive transaction extracts. Its 39-month grid (May 2011–July 2014) contains 504 products and 19,656 SKU-months. June 2014 records 2,130 sold units and July zero; these two months stay in the coverage audit but not the training or testing data. The 37 usable months contain 18,648 SKU-months. The 10-month totals for August 2013–May 2014 agree with Stage 19 for every product. A zero in the grid means no recorded sale, not necessarily zero demand; demand lost to stockouts and internal consumption are unknown.

The Stage 19 catalog is retained in full; only 102 previously screened products receive planning targets (60 bikes, 22 accessories and 20 clothing, valued at $7.92M). Another 16 sparse-sales items are forecast for review but receive no automated replenishment target. The remaining 386 products remain outside forecasting. The fixed cohort was screened using information through May 2014, so this is a retrospective evaluation conditional on that cohort, not an out-of-sample test of product selection itself. The stock balance is the existing inventory snapshot, not a reconstructed balance as of May 31; no historical inventory-policy simulation is claimed.

![Data coverage](../../assets/figures/22_sales_coverage.png)
![Demand profile](../../assets/figures/22_seasonal_profile.png)

## Methods and forecast evaluation

Training is expanded at each monthly origin. Drop months before the first positive sale in each training slice rather than treating them as observed launch-period zeros. Retain subsequent zero-sales months. Four selection months (October 2013–January 2014) choose a per-SKU model by MAE over matching eligible origins, with a minimum of three. Four subsequent holdout months (February–May 2014) measure one-step accuracy; model choices remain frozen, but parameters update using only records available before each prediction. MA3 is retained as a simple fixed comparator and planning anchor. After evaluation, forecasts for June–August 2014 refit on records through May. There is no actual future-demand validation for those dates.

The eight methods are naive, flat three-month moving average, simple exponential smoothing (alpha 0.3), seasonal naive (lag 12), additive Holt–Winters (alpha 0.3, beta 0.1, gamma 0.2), SARIMA(1,0,0)(0,1,0)[12], Croston and the Syntetos–Boylan approximation (SBA; alpha 0.2). The SARIMA candidate is a deliberately limited conditional least-squares AR(1) model on seasonal differences with a bounded AR coefficient; it is not an automated order search or a maximum-likelihood fit. Seasonal naive needs 12 months of post-first-sale history, Holt–Winters 24 and seasonal AR 26. Croston/SBA require at least two positive events and at least one subsequent zero. Fixed smoothing parameters limit tuning on short series. Forecasts are clipped at zero.

| Strategy (same 408 SKU-months) | MAE | RMSE | WAPE | Bias | MASE |
|---|---:|---:|---:|---:|---:|
| MA3 | 64.08 | 99.06 | 62.75% | -7.97% | 1.70 |
| SES | 65.71 | 99.48 | 64.34% | -3.63% | 1.75 |
| Naive | 103.67 | 156.54 | 101.51% | -7.42% | 2.59 |
| Selected strategy | 78.21 | 130.10 | 76.59% | -4.55% | 1.91 |

WAPE = sum(abs(predicted - actual)) / sum(actual); bias = sum(predicted - actual) / sum(actual). Both are undefined when the actual total is zero. MASE uses the mean absolute one-step naive difference in the training slice at that origin; it excludes undefined/zero scales, rather than substituting zero. It is not "one minus accuracy." All 408 planning observations have a defined scale. Lower WAPE and MAE for MA3, rather than the lower signed bias of the selected method, support the use of MA3 for scenario planning. This is not a claim of statistical superiority or of generalization beyond this holdout. Seasonal and intermittent candidates have fewer eligible rows in the planning cohort; the model report pairs them with the frozen selected method on the same rows. For example, seasonal naive covers 177/408 observations; seasonal AR only 28/408.

| Category | MA3 WAPE | Selected WAPE |
|---|---:|---:|
| Accessories | 34.35% | 44.38% |
| Bikes | 81.57% | 85.85% |
| Clothing | 84.80% | 114.21% |

The planning cohort has 41,667 recorded units in the four holdout months, of which MA3 forecasts 38,346. The portfolio-level bias is modest relative to absolute SKU-level errors; over- and under-forecasts cancel. The very large swings across months are consistent with uneven recorded activity and should not be extrapolated as stable seasonality.

### Why compare on identical months?

MA3 had the lowest WAPE among methods covering all 408 selection rows, at 19.07%, followed by naive at 20.79% and SES at 23.11%. The February–May WAPE of 62.75% represents a 43.68 percentage point deterioration. In February, MA3 forecast 9,683 units against 4,275 recorded. In March it projected 8,124 against 18,764 recorded. The direction switched again in April and May. Check posting batches and order dates before treating this as customer seasonality.

Seasonal naive scored 51.17% on 177 test rows. MA3 scored 49.81% on those same rows. The restricted SARIMA fit scored 53.66% versus 57.54% for MA3, but covered only 28 rows. The matched report defines the difference as candidate WAPE minus matched MA3 WAPE, in percentage points. A negative value favors the candidate.

![Monthly error](../../assets/figures/22_monthly_error.png)

![Model comparison](../../assets/figures/22_model_accuracy.png)
![Holdout forecast](../../assets/figures/22_holdout_forecasts.png)
![Category accuracy](../../assets/figures/22_category_accuracy.png)
![Bias](../../assets/figures/22_forecast_bias.png)

The separate three-month backtest uses two fixed origins in February and March, each forecasting all three horizons without updating inside that window. On 204 planning forecasts per horizon and strategy, MA3 WAPE is 69.75%, 51.70%, and 53.27%; selected-strategy WAPE is 74.37%, 47.70%, and 60.66%. The two origin windows overlap and are not independent evidence. The selected strategy does better at horizon two but not one or three.

For the 16 sparse products, 12 are intermittent and four have insufficient recent positive events under the ADI–CV² classification. Only 35 units were recorded during their 64 holdout observations. MA3 MAE is 0.87 units but WAPE is 159.05%; Croston MAE is 31.39 and SBA 28.19. Long gaps after historical sales can leave Croston estimates elevated. This is a strong reason to keep these items outside automatic target calculations. Use ADI (months / positive months) and CV² of positive sizes on up to the last 12 months since the first positive sale, with cutoffs 1.32 and 0.49. Retain distinct no-history, no-recent-activity, and insufficient-event groups.

![Demand patterns](../../assets/figures/22_demand_patterns.png)
![Sparse sales](../../assets/figures/22_sparse_demand_accuracy.png)
![Multi-horizon accuracy](../../assets/figures/22_multihorizon_accuracy.png)

## Future projections and inventory logic

For the 102 planning products, MA3 projects 12,464 units per month in June, July and August (37,392 total). The SKU-specific selected strategy projects 12,781, 12,611 and 12,316 units, respectively. MA3 stays flat by construction, not because a stable outlook has been established.

At each protection period, spread the forecast evenly across the calendar days of the respective forecast month. The baseline assumes 14 days to replenish and a seven-day review interval. A monthly error buffer uses the four holdout errors of the corresponding strategy:

- Forecast demand across h days = sum(monthly forecast × overlap days / days in month).
- Illustrative buffer(h) = ceil(1.645 × monthly holdout RMSE × demand factor × h / 30).
- Reorder threshold = ceil(expected lead-time demand + lead-time buffer).
- Weekly-review target = ceil(expected lead-plus-review demand + corresponding buffer).
- Excess / shortfall = positive parts of stock minus target / target minus stock, valued at recorded standard cost.

Monthly residuals are not daily demand variance. The linear horizon scaling and 1.645 multiplier are an explicit sensitivity assumption, not a statistically calibrated 95% service level. Only four one-month errors are available per product; the same holdout estimates the future buffer after evaluation, and the resulting inventory policy is not independently backtested. No purchase orders, reserved inventory, supplier capacity, lead-time distribution, MOQ or BOM use are assumed known. Always validate these before changing orders.

![Future forecast](../../assets/figures/22_future_forecast.png)
![Reorder threshold comparison](../../assets/figures/22_reorder_comparison.png)

## Inventory findings

| Baseline status | Stage 19 historical-average model | Stage 22 MA3 | Stage 22 selected |
|---|---:|---:|---:|
| Lead-time risk | 6 | 9 | 11 |
| Above target | 70 | 71 | 70 |
| Below full target (all risk bands) | 31 | 31 | 32 |
| At target | 1 | 0 | 0 |
| Above-target value | $2,737,163 | $2,823,569 | $2,797,196 |
| Below-target value | $300,578 | $326,811 | $427,961 |

The MA3 reorder threshold is lower on 81 products and higher on 21 relative to Stage 19. Both the central forecast and the buffer rule changed, so do not attribute this difference solely to forecast method. Of the nine lead-time flags, six are Class C and three are zero-stock items. No Class A or B item has a baseline lead-time flag. Bikes retain $2.76M of above-target value while clothing has $76,925 below target and five of the immediate flags. Accessories contributes another four immediate flags. Hitch Rack - 4-Bike has the largest modeled lead-time gap at $5,732; next are Short-Sleeve Classic Jersey, L ($3,412) and XL ($3,221). The lead-time gap is a subset of the full-target gap and cannot be added to it.

![ABC risk matrix](../../assets/figures/22_stockout_matrix.png)
![Category value gaps](../../assets/figures/22_excess_inventory.png)
![Immediate review](../../assets/figures/22_review_priorities.png)

| Scenario | Lead flags | Below target | Above target | Above value | Below value |
|---|---:|---:|---:|---:|---:|
| Baseline (14 days, 100%) | 9 | 31 | 71 | $2,823,569 | $326,811 |
| Low demand (14 days, 80%) | 6 | 23 | 79 | $3,656,796 | $86,581 |
| High demand (14 days, 120%) | 13 | 37 | 65 | $2,250,409 | $831,429 |
| Supply delay (21 days, 100%) | 14 | 39 | 63 | $1,913,342 | $1,207,888 |
| Severe delay (28 days, 100%) | 18 | 52 | 49 | $1,336,988 | $2,401,633 |
| Combined stress (28 days, 120%) | 21 | 62 | 39 | $977,214 | $3,824,309 |

This six-case grid uses the MA3 anchor; the alternate selected strategy runs the identical grid. Neither grid is additive. The 39 products with positive excess in every MA3 scenario retain $977,214 of summed per-product minimum excess. It is not a cash-release estimate or a guarantee against stockouts. Do not add it to the Stage 20 reduction opportunity. In combined stress the below-target amount grows more than elevenfold vs baseline. The priorities are 9 P1 (immediate), 12 P2 (supply review), 49 P3 (planning review), 32 monitor. Prioritize verification of incoming supply; review persistent above-target bikes only after commitments and product substitutions are checked.

![Risk scenarios](../../assets/figures/22_risk_scenarios.png)

## Replenishment decisions

Compare the product master with the MA3 plan before adjusting any threshold. The forecast reorder point is higher for 53 products, lower for 48 and unchanged for one. All 20 clothing items have a higher modeled point than their recorded setting, even though 16 have a lower point than the Stage 19 estimate. The two comparisons answer different questions.

![Recorded and modeled reorder points](../../assets/figures/22_master_reorder.png)

Holding demand and lead time fixed, increasing the error multiplier from 1.0 to 2.0 raises the number below the weekly target from 23 to 37 and the gap from $86,060 to $591,116. The immediate lead-demand count stays at nine because its definition excludes safety stock. Calibrate buffers with a longer daily demand and supplier history before changing service commitments.

![Error buffer sensitivity](../../assets/figures/22_buffer_sensitivity.png)

Across **both forecast strategies and all six scenarios**, 38 products retain $921,380 of minimum excess in aggregate. For each SKU, take the lowest above-target balance over the 12 combinations, then sum the minima. Bikes contribute $879,418, including $183,484 for Road-250 Red, 58. Mountain-500 Silver, 42 leaves the 39-item MA3-only list when both strategies are required. The smaller pool is contained in the larger one.

![ABC excess by scenario](../../assets/figures/22_excess_matrix.png)

### Reading the action queue

1. P1 covers the nine purchased items that fall short of baseline lead demand. Check receipts and reservations for Hitch Rack - 4-Bike first. Its recorded balance is zero and expected lead demand is 127.71 units. The gap rounds up to 128 whole units, while the 450-unit weekly target includes an additional week and the modeled buffer.
2. P2 covers 12 other products with a baseline buffer gap or a lead gap in at least one MA3 scenario. Confirm the next inbound date and available allocations.
3. P3 covers 49 remaining products below the baseline target or above all six MA3 targets. Prioritize the 38 products with excess under both methods for a production or purchasing review. Monitor the remaining 32 products in the separate Monitor band.

Each SKU appears once. The suggested owner follows the purchased or manufactured flag. Within priority, sort by baseline lead gap value, then target shortfall, then minimum excess value across both methods, all descending. The lead-gap dollar field uses unrounded expected demand. Whole-unit gaps describe different protection periods and overlap. The 12 combinations have no assigned probabilities, so counts of flagged cases cannot be converted to empirical stockout probabilities.

## Reproducibility

The packaged reference inputs are the verified Stage 14 Sales-only rows, activity calendar and checks, plus Stage 19 catalog, baseline targets and checks. No synthetic records, raw database connection or external forecasting package is needed. The reference and project runs produced 28 byte-identical CSV reports. All 36 validation checks and 20 numerical checks passed. The optional SQL source query was provided for local comparison; it was not executed against a live SQL Server here. The analysis includes 19 PNG figures. Stage 21 Power BI files remain unchanged; the new CSVs can be imported into an additional report page separately.
