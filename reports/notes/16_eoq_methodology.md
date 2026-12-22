# Stage 16 — Economic Order Quantity (EOQ) & Replenishment Cost Analysis

## Objective

Explore the ordering-versus-holding-cost trade-off for purchased products with sufficient recorded sales history. This is a deterministic, illustrative lot-sizing model, not an operational purchasing recommendation or a measurement of actual replenishment costs.

## Inputs and coverage

Run the earlier stages first. Stage 16 reads the following existing files in `reports/tables/`:

| File | Purpose |
| --- | --- |
| `08_product_spend.csv` | Historical completed purchase-order line quantities, line counts and ordered line values |
| `08_spend_validation.csv` | Upstream spend validation |
| `12_product_stock.csv` | Product master, supply type, standard cost, recorded inventory and stock thresholds |
| `12_inventory_validation.csv` | Upstream inventory validation |
| `15_daily_demand_profile.csv` | Product-window sales quantities, calendar lengths, history eligibility, ABC/XYZ and stock information |
| `15_replenishment_scenarios.csv` | Modeled safety stock and reorder point for a fixed 14-day, nominal 95% scenario |
| `15_validation.csv` | Upstream replenishment validation |

The primary window is August 2013–May 2014 (304 calendar days); the sensitivity window is August 2013–July 2014 (365 calendar days). Calendar days with no recorded activity are retained through the Stage 15 input. The shorter window is an evidence-coverage choice, not proof of complete demand measurement. Recorded sales are a proxy, not actual unconstrained customer demand or a forecast.

The review retains all 504 master products in each window. EOQ eligibility requires:
- Purchased supply type (manufactured products require a different production-lot model).
- Positive recorded sales and at least 30 positive-sales days and six positive-sales months, as in Stage 15.
- Positive recorded standard cost.

The exclusions are mutually exclusive in the order listed in the script. Missing inventory is distinct from recorded zero stock. Noneligible products retain their descriptive fields but have blank EOQ and cost estimates. Eligibility is a screening rule, not forecast validation. Historical purchase activity and work-order activity are not substituted for sales demand.

## Model and assumptions

| Symbol | Definition |
| --- | --- |
| D | Annualized recorded sales = observed quantity / calendar days × 365 |
| S | Assumed USD cost per product-specific order event: $25, $50 or $100 |
| C | Product master standard cost, used as an illustrative unit-value proxy |
| i | Assumed annual holding-cost rate: 10%, 20% or 30% |
| H | Annual holding cost per unit = C × i |
| Q | Lot quantity (recorded sales units) |
| SS | Stage 15 modeled integer safety stock, fixed 14-day and nominal 95% baseline, for the same product and window |

Baseline: S = $50, i = 20%. Both are assumptions; they are not measured company cost parameters. The nine S–i combinations are evaluated for each eligible product and window.

- Continuous EOQ = sqrt(2 × D × S / H).
- Integer EOQ = the feasible integer at least one with the lowest annual cycle cost; compare floor and ceiling of the continuous optimum, breaking ties toward the smaller lot.
- Annual order equivalents = D / Q (fractional mathematical expectation, not actual purchase orders).
- Modeled cycle days = 365 × Q / D.
- Annual ordering cost = D × S / Q.
- Annual cycle holding cost = H × Q / 2.
- Annual safety-stock holding cost = H × SS.
- Annual cycle relevant cost = ordering + cycle holding.
- Annual relevant cost with buffer = ordering + cycle holding + safety-stock holding.

The fixed buffer does not affect the EOQ minimizer. The model assumes stationary deterministic annual demand, constant unit value and order cost, instantaneous lot replenishment, continuous review and no planned shortages. It does not account for uncertain lead times, joint ordering, pack sizes, supplier minimum quantities, discounts, budgets, storage constraints, production capacity, unmet demand, returns or shortage costs. Acquisition cost is excluded because it is constant with Q under the model. Standard cost may differ from actual procurement cost; the model cannot demonstrate realized savings, achieved service levels, or an optimal real procurement policy. Currency totals are illustrative model outputs, with no purchasing/sales unit conversion or supplier feasibility implied.

## Comparisons

- Compare integer EOQ against hypothetical quantities equal to 30 and 60 calendar days of mean recorded sales (rounded up to a whole unit). Use identical D, S, H and SS within each product-window comparison. This compares lot sizes, not actual periodic-review policies; cost differences are modeled, not actual savings.
- Compare matching eligible products between 10- and 12-month windows using identical S and i. Changes reflect sensitivity to observed time coverage, not forecast error.
- Show completed historical PO-line quantity only as descriptive context. A PO line is not necessarily a replenishment event, historical purchase coverage differs from the sales window, and purchase and sales units are not demonstrated to be equivalent. No historical purchase cost baseline or observed savings is inferred.
- Carry forward Stage 15 modeled reorder-point and stock flag only as separate context. On-hand stock is not inventory position. EOQ estimates are not order recommendations.

## Verified run results

The analysis and plotting scripts were executed on supplied Stage 08, 12 and 15 CSVs (not a new database extraction).

| Evidence | Primary 10-month window | Sensitivity 12-month window |
| --- | ---: | ---: |
| Master products | 504 | 504 |
| EOQ-eligible purchased products | 42 | 42 |
| Manufactured products | 239 | 239 |
| Purchased, no recorded sales | 199 | 199 |
| Purchased, sparse sales history | 24 | 24 |
| Purchased, nonpositive cost (exclusive reason) | 0 | 0 |

For 42 eligible products at the illustrative $50 / 20% baseline in the primary window:
- Integer EOQ median: 232.5 units (individual lot sizes are integers), range 46–1,476 units.
- Median modeled cycle length: 62.42 days; median annual order equivalents: 5.85.
- Completed historical PO-line evidence: 10 products; no such evidence: 32.
- Stage 15 baseline ROP flag: 18 products with recorded stock below the modeled threshold.
- Annual modeled ordering cost: $14,993.99; cycle holding cost: $14,990.59; safety-stock holding cost: $18,597.95.

| Hypothetical lot policy | Annual cycle relevant cost | Annual relevant cost with buffer |
| --- | ---: | ---: |
| Integer EOQ | $29,984.58 | $48,582.53 |
| 30-day sales lot | $36,807.11 | $55,405.07 |
| 60-day sales lot | $35,507.08 | $54,105.03 |

All 42 matched products have lower modeled integer EOQ in the 12-month window; the median percentage change is −7.56%. The change is evidence-window sensitivity, not forecast validation.

## Outputs

| CSV in `reports/tables/` | Grain | Rows in verified run |
| --- | --- | ---: |
| `16_eoq_eligibility.csv` | Window × observed exclusive eligibility state | 8 |
| `16_eoq_product_review.csv` | Product × window | 1,008 |
| `16_eoq_scenarios.csv` | Eligible product × window × order-cost × holding-rate scenario | 756 |
| `16_eoq_scenario_summary.csv` | Window × order-cost × holding-rate scenario | 18 |
| `16_eoq_policy_comparison.csv` | Eligible product × window × lot policy | 252 |
| `16_eoq_window_sensitivity.csv` | Product | 504 |
| `16_eoq_cost_curve.csv` | Example product × integer lot quantity | 171 |
| `16_eoq_validation.csv` | Validation check | 62 |

Figures in `assets/figures/`:
1. `16_eoq_eligibility.png` — population and eligibility.
2. `16_eoq_baseline.png` — modeled lot size and cycle length.
3. `16_eoq_cost_curves.png` — ordering/holding cost trade-off for three highest-activity eligible products.
4. `16_eoq_cost_sensitivity.png` — nine cost-input combinations.
5. `16_eoq_policy_comparison.png` — modeled cost components and lot-policy premiums.
6. `16_eoq_purchase_history_context.png` — purchase-line evidence and descriptive quantities.
7. `16_eoq_window_sensitivity.png` — matched lot-size change between windows.

Validation: 62/62 checks passed, including upstream validations, key uniqueness, population and window coverage, stock reconciliation, EOQ formulas, integer optimality against adjacent quantities, cost component reconciliation, scenario monotonicity and blank values for ineligible products.

## How to run (PyCharm / Windows)

Extract the ZIP into the existing project root so that the `scripts/`, `reports/` and `assets/` folders merge with the existing structure. Keep upstream CSVs in place. Dependencies: Python 3, pandas, NumPy and Matplotlib.

1. Run `scripts/16_analyze_eoq.py`.
2. Check `reports/tables/16_eoq_validation.csv` (all statuses must be PASS).
3. Run `scripts/16_plot_eoq.py`.

No command-line parameters or SQL connection are required. The scripts resolve paths relative to their own location. Ordering-cost and holding-rate constants can be edited at the top of the analysis script; keep baseline constants in the configured grids. Default CSVs and PNGs supplied in the ZIP reflect the verified input data and default assumptions.

## Suggested commit

`feat: implement EOQ and replenishment cost analysis`
