# Stage 15 — Safety Stock & Reorder Point Analysis

## Objective

Use the reconciled transaction history, inventory snapshot, ABC–XYZ classifications,
and recorded scheduling references to explore replenishment thresholds under explicit assumptions.
The results are scenarios for analytical review, not recommended order quantities or
validated service-level policies.

## Inputs

Use the existing project files. Do not copy the transaction archive or large extracts to Git.

| File | Purpose |
|:--|:--|
| `dataset/processed/transaction_history.csv` | Native transaction dates, product IDs, types, quantities and source labels from stage 14 |
| `reports/tables/14_transaction_source.csv` | Independent source/SQL totals and date ranges |
| `reports/tables/14_monthly_product_activity.csv` | Full zero-inclusive monthly grid for reconciliation |
| `reports/tables/14_product_xyz.csv` | Product master, inventory snapshot, ABC, original sales XYZ |
| `reports/tables/14_coverage_window_comparison.csv` | Ten-month sensitivity classifications |
| `reports/tables/12_product_stock.csv` | Independent stock values and thresholds |
| `reports/tables/11_supplier_product_lead_time.csv` | Completed-order supplier/product lead-time references |
| `reports/tables/11_lead_time_summary.csv` | Observed 14-day planned receipt interval |
| `reports/tables/11_lead_time_validation.csv`, `12_inventory_validation.csv`, `13_abc_validation.csv`, `14_xyz_validation.csv`, `14_independent_review.csv` | Validation gates |

The native transaction export must include transaction ID, product ID, date,
transaction type, quantity and source table. Both snake_case and original
SQL-style names are accepted. A monthly aggregate cannot recover daily variability.

## Run locally

Extract the ZIP into the existing repository root. It adds two scripts and this note;
it does not replace the existing README, reports, SQL or scripts.

In PyCharm, with the same Python environment as previous stages:

1. Run `scripts/15_analyze_safety_stock.py`. If the daily source extract is missing,
   rerun `scripts/14_export_transaction_history.py` first and complete stage 14.
2. Check `reports/tables/15_validation.csv`. Every row should be PASS.
3. Run `scripts/15_plot_safety_stock.py`.

No command-line arguments are required. The scripts use pandas, NumPy and
Matplotlib (and the Python standard library). Stage 15 itself does not connect to SQL Server.

## Observation windows and eligibility

- Primary: August 1, 2013 through May 31, 2014 (304 calendar days).
- Sensitivity: August 1, 2013 through July 31, 2014 (365 calendar days).
- Use all 504 master products in each daily sales profile. Include days with no
  recorded transaction as zero recorded activity, not proven zero underlying demand.
- Only sales (S) are used as the observed sales-demand proxy. Purchases (P)
  and work orders (W) are reported separately for coverage diagnostics, not
  interpreted as consumer demand or component consumption.
- A product is scenario eligible when it has at least 30 positive-sales days
  and at least six positive-sales months. Products with no recorded sales and
  sparse positive activity remain visible but have no modeled thresholds.
  Eligibility is an analytical screening choice, not a statistically validated
  minimum or a sufficient condition for reliable forecasting.
- Daily intermittency is flagged when more than 50% of calendar days have
  zero recorded sales. Monthly XYZ classifications retain the same stage 14
  thresholds; the original and shorter-window labels are both preserved.

The shorter window avoids the visibly unequal June/July tail, but is not
guaranteed to represent complete underlying demand. Sales can be censored by
stock availability and other recording limitations.

## Scenario formulas

For a fixed lead time L in calendar days, daily recorded sales mean mu,
population standard deviation sigma (ddof=0), and standard normal quantile z:

- Expected lead-time sales = mu * L
- IID lead-time standard deviation = sigma * sqrt(L)
- Raw safety stock = z * sigma * sqrt(L)
- Calculated safety stock = ceil(raw safety stock)
- Calculated reorder point = ceil(expected lead-time sales + raw safety stock)
- Days of recorded sales coverage = recorded on-hand quantity / mu

Use z = inv_cdf(nominal cycle service level) at levels 90%, 95% and 99%.
The 95% / 14-day case is the common baseline. Round thresholds separately
up to a whole recorded quantity unit.

The normal approximation assumes a roughly stationary independent daily
recorded-demand process, fixed lead time and appropriate demand uncertainty.
Neither those assumptions nor the nominal service level are verified by
the historical data. These are nominal cycle service levels, not fill rates
or measured probabilities of meeting future demand.

As a diagnostic, calculate the nearest-rank empirical quantile of overlapping
L-calendar-day sales totals in the same historical window, along with the
share of such totals at or below the normal scenario ROP. The latter is
an in-window descriptive share, not independent predictive validation.
Intermittency, serial dependence and sparse history can make the normal
approximation a poor fit.

## Lead-time assumptions

For all eligible products, compare a common baseline of 14 calendar days
with hypothetical 7- and 21-day scenarios. Fourteen days is the planned
receipt interval found in stage 11 completed purchase lines. It is not
an observed delivery time and is only a hypothetical replenishment
interval for manufactured products.

For eligible purchased products with completed-order supplier/product
reference records and valid comparisons, also evaluate the minimum,
unweighted median rounded up to a whole day, and maximum of the recorded
reference days across their observed pairs. Each pair counts once; this
does not identify the supplier for a future order. Reference attributes
have no demonstrated historical effective dates. Do not infer actual
lead-time variance or manufacturing lead time from these fields.

## Review and limitations

Compare the existing product-level SafetyStockLevel and ReorderPoint with
the scenarios and retain the original inventory class, purchase ABC,
original sales XYZ and ten-month sales XYZ.

A missing stock record remains missing: model demand and thresholds may be
available, but on-hand comparisons are undefined. Recorded zero stock
is a known observation and has zero days of coverage when mean sales are positive.
No-sales coverage is undefined. All stock comparisons use recorded on-hand
quantity and strict less-than flags. A gap to a scenario threshold is not
a recommendation to place an order.

Inventory position (on hand plus on-order minus backorders/commitments), actual
receipt dates, lead-time variability, unmet demand, BOM consumption and private
supplier terms are not established by these inputs. The stock snapshot and
historical activity are not necessarily contemporaneous. Raw quantities
must not be pooled as standardized physical units across unrelated products.

The financial and activity review fields provide separate priorities,
not an optimized reorder policy or a supplier score.

## Generated reports

| Output | Grain / purpose |
|:--|:--|
| `15_activity_coverage.csv` | Stream and window, coverage dates and observed counts |
| `15_daily_demand_profile.csv` | Product/window, daily mean, variation, availability and eligibility |
| `15_lead_time_assumptions.csv` | Product, common scenario and observed reference ranges |
| `15_replenishment_scenarios.csv` | Eligible product/window/lead scenario/nominal service; modeled and empirical thresholds |
| `15_scenario_summary.csv` | Window/lead scenario/service; counts and covered-product shares |
| `15_stock_threshold_review.csv` | All 504 products, primary 95%/14-day model, recorded thresholds and review fields |
| `15_window_sensitivity.csv` | All 504 products, matched eligibility and scenario differences |
| `15_validation.csv` | Source, prior-stage, formula, population and consistency controls |

All reports go to `reports/tables/`. Validation failures stop analysis and
prevent plotting. If a run fails, do not interpret older reports.

## Generated figures

All figures are PNG files in `assets/figures/`.

- `15_sales_history_coverage.png`
- `15_daily_sales_variability.png`
- `15_service_level_sensitivity.png`
- `15_recorded_vs_calculated_thresholds.png`
- `15_lead_time_sensitivity.png`
- `15_window_sensitivity.png`
- `15_abc_xyz_stock_review.png`

## Development verification

The scripts were compiled and exercised end-to-end on a temporary synthetic
transaction-date fixture preserving the previously supplied monthly quantities
and counts (202,577 interior-month rows). The existing stage 11, 12 and 14
reports were used for structural checks; the synthetic source controls and
stage 13 gate were only test fixtures. All 72 script controls passed and
all seven charts rendered. No synthetic results or fixtures are included.
The actual daily transaction extract and SQL Server were not accessible
during development. Run the scripts against the original local extract
before reporting any stage 15 business findings.
