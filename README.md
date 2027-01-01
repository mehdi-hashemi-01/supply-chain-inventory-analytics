<div align="center">

# Supply Chain & Inventory Analytics

**Procurement, supplier performance, stock management and production analysis with AdventureWorks**

![SQL Server](https://img.shields.io/badge/SQL_Server-T--SQL-CC2927?logo=microsoftsqlserver&logoColor=white)
![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![pyodbc](https://img.shields.io/badge/pyodbc-Database_Connectivity-25665B)
[![Dataset](https://img.shields.io/badge/Dataset-AdventureWorks2022-087E8B)](https://learn.microsoft.com/en-us/sql/samples/adventureworks-install-configure)
![Status](https://img.shields.io/badge/Analysis-Stage_23_Simulation_Tested-25665B)

[Overview](#overview) · [Results](#results) · [Inventory efficiency](#inventory-turnover-and-inventory-efficiency-stage-17) · [Inventory risk](#slow-moving-and-non-moving-inventory-risk-analysis-stage-18) · [Excess and stockout risk](#excess-inventory-and-stockout-risk-analysis-stage-19) · [Working capital](#working-capital-and-inventory-optimization-analysis-stage-20) · [Power BI](#supply-chain-executive-dashboard-stage-21) · [Demand forecasting](#demand-forecasting-and-predictive-inventory-planning-stage-22) · [Inventory simulation](#inventory-policy-simulation-and-optimization-stage-23) · [Business questions](#business-questions) · [Definitions and limitations](#definitions-and-limitations) · [Dataset](#dataset) · [Script guide](#script-guide) · [Run locally](#run-locally)

</div>

## Overview

Buying decisions affect more than the purchase price. Rejected goods, supplier dependencies and insufficient stock can disrupt production, while excess inventory can tie up working capital. I wanted to explore how these problems could be investigated using operational data rather than isolated sales figures.

This project uses the AdventureWorks2022 OLTP database, focusing on purchasing, suppliers, inventory and manufacturing. SQL Server is used to inspect and query the source tables, and Python exports the results into reproducible CSV reports. The analysis is organized into numbered stages so that the findings can be traced back to the original data.

Stages 01–14 cover **12 source tables, 117 columns, 81 data quality checks, 12 relationship paths, 10 join-impact tests, five prepared datasets, two additional inventory location extracts, 94 exported reports (including three supplementary stage 14 checks) and 55 figures**. The first stages establish source coverage and safe join patterns; the preparation stage builds five analytical datasets. The reconciliation stage independently reconstructs the expected export values from raw source records and checks the existing CSVs. All 13,969 keys and 428,767 field values match, with **94 of 94 control totals and 17 of 17 integrity checks passing**.

The first procurement analysis builds on those reconciled exports: 3,689 completed orders represent $56.82M in ordered line value across 79 suppliers and 211 products. The completed-order received-unit rejection rate is 1.19%. The time-series analysis establishes that completed-order value increased by 449.25% between the two full calendar years, 2012 and 2013, principally through growth in order count. All 22 temporal aggregation controls reconcile to the stage 06 baseline. Product spend is concentrated: 28 of 211 completed-order products account for 80.29% of ordered line value. Unclassified products represent $20.62M (36.29%) of completed-order value. The August 2013 purchase-mix analysis attributes 93.93% of the recorded increase to products with completed orders in August but not July. All 106 stage 08 validation controls pass.

Supplier performance analysis identifies 38 of 51 volume-eligible suppliers with one or both relative benchmark flags; these suppliers account for $42.00M (73.92%) of completed-order line value. All 142 stage 09 validation controls pass. The detailed quality analysis estimates $685,702.20 of rejected material at recorded line prices in completed orders. Only 39 of 406 observed supplier–product pairs reach 81.25% of that value; 41 of 86 sufficiently observed pairs have higher rejection rates than the other recorded suppliers of the same product. All 284 stage 10 reconciliation checks pass. Planned timing is remarkably uniform: every completed order has a nine-day estimated shipment interval and every completed purchase line has a 14-day expected receipt interval. All 8,169 completed lines are scheduled one to five days shorter than their recorded supplier–product lead-time references. Seven invalid due dates occur in two approved orders. All 451 stage 11 controls pass.

Inventory analysis identifies 432 covered products (85.71%), 69 below at least one recorded threshold and 72 missing inventory records, all manufactured salable frames. The $20.09M estimated valuation is concentrated in bikes and components (94.56%), but 200 positive-stock products have zero recorded standard cost. All 95 stage 12 validation controls pass. Inventory ABC classification assigns 86 of 228 eligible products to class A, representing 80.35% of the estimated inventory value. Nine historical purchase class A products have positive stock but zero standard cost. All 32 stage 13 report-level validation controls pass. Stage 14 extends the inventory analysis from financial importance to recorded activity variability. It reconciles 202,696 transactions and classifies sales, purchasing and work-order activity separately across all 504 products. The recent sales matrix identifies 38 AY and five AZ products, while 43 class A products without recorded sales in the same window hold $7.65M in estimated inventory value. These are review candidates rather than evidence of obsolete stock. All 127 script-level controls and 59 additional report-level checks pass. Removing the final two months changes the work-order class of 101 products, highlighting the importance of stream-specific date coverage before modeling replenishment.

Stage 16 moves from inventory segmentation to **economic order quantity (EOQ) and replenishment cost scenarios**, using stage 15's recorded-sales profiles and modeled stock buffers. Of 504 master products, 42 meet the purchase-lot model's eligibility rules. At the illustrative $50 order-event cost and 20% annual holding rate, the median integer EOQ is 232.5 units and the median modeled cycle lasts 62.42 days. The combined annual ordering, cycle holding and buffer holding cost is $48,582.53, compared with $55,405.07 and $54,105.03 for hypothetical 30- and 60-day sales lots. All 62 exported validation checks pass. The stage adds eight CSV reports and seven figures; its conclusions are conditional on the cost assumptions and sales coverage, not established procurement savings.

[Stage 17](#inventory-turnover-and-inventory-efficiency-stage-17) examines how product selection changes the sales-to-stock ratio. **81 products without recorded sales hold $8.88M (44.20%) of stock value.** Excluding them raises the ratio from 1.88× to 3.36× with no change in recorded sales. In the separate 42-product replenishment model, 30-day lots turn fastest while EOQ has the lowest annual ordering and holding cost.

[Stage 18](#slow-moving-and-non-moving-inventory-risk-analysis-stage-18) combines those 81 products with 45 that still sell slowly relative to their stock. **126 products worth \$12.13M** enter the [review queue](reports/tables/18_review_priorities.csv). Of these, 117 appear under all seven sets of screening rules. The proposed first review covers 43 high-value products without recent sales.

[Stage 19](#excess-inventory-and-stockout-risk-analysis-stage-19) tests whether stock can cover demand until replenishment. Six products fall short in every scenario. At the other end, 42 products stay above target in all seven cases. These groups give procurement and production planners separate starting points for review.

[Stage 20](#working-capital-and-inventory-optimization-analysis-stage-20) compares five inventory reduction plans. Bringing 31 products up to target while cutting only stock above all seven targets could reduce modeled inventory by **9.47%**. The result reverses under a 28-day supply delay.

[Stage 22](#demand-forecasting-and-predictive-inventory-planning-stage-22) tests eight forecasting methods on recorded sales. A three-month moving average (MA3) had the lowest error among methods covering all 102 planning products. Nine purchased items may run short before replenishment. Three of them account for **85.5% of the \$14,467 lead-time gap**. [See the review queue](reports/tables/22_review_queue.csv).

One of the most important findings is that joining order lines directly to both the product-vendor and inventory tables by product alone increases 8,845 rows to 50,426 and overstates the ordered line value by $232.43 million. The correct joins preserve the original counts and amounts. Seven date exceptions and incomplete product classification remain documented rather than being silently corrected or removed.

[Stage 23](#inventory-policy-simulation-and-optimization-stage-23) compares replenishment rules for the same 102 products. A daily fixed-lot rule improves simulated immediate fill from 93.69% to 96.51%. It requires about \$980,000 more average stock at standard cost and costs only \$3,341 less per year. The capital commitment is the main reason to start with a pilot.

## Results

| Business question | Result | Detail |
|:--|:--|:--|
| How much purchasing activity is recorded? | **4,012 purchase orders** and **8,845 order lines**, averaging 2.20 lines per order. | [Table inventory](reports/tables/01_table_inventory.csv) |
| How many orders are marked as complete? | **3,689 orders (91.95%)** have status 4. | [Order status counts](reports/tables/01_purchase_order_status.csv) |
| How many orders have rejected status? | **86 orders (2.14%)** have status 3. This is an order-status measure, not an item rejection rate. | [Order status counts](reports/tables/01_purchase_order_status.csv) |
| How many products and suppliers are available for analysis? | **504 products**, **104 vendors** and **460 product-vendor records**. | [Table inventory](reports/tables/01_table_inventory.csv) |
| What inventory data are available? | **1,069 product-location records** and 14 location master records. | [Inventory sample](reports/tables/01_inventory_sample.csv) · [Table inventory](reports/tables/01_table_inventory.csv) |
| How much historical transaction data are available? | **202,696 rows** across transaction history and its archive. | [Date coverage](reports/tables/01_date_coverage.csv) |
| Can production activity be analyzed? | **72,591 work orders**, with start dates between June 2011 and June 2014. | [Table inventory](reports/tables/01_table_inventory.csv) · [Date coverage](reports/tables/01_date_coverage.csv) |
| Are the selected keys and join paths consistent? | **No duplicate keys** across 12 tables and **no orphan rows** across 11 checked relationships. | [Duplicate keys](reports/tables/02_duplicate_keys.csv) · [Relationship checks](reports/tables/02_relationship_checks.csv) |
| Do the recorded amounts and quantities reconcile? | **Zero discrepancies** across five full-table reconciliation checks. | [Reconciliation](reports/tables/02_reconciliation_checks.csv) |
| Are there date exceptions? | **7 of 8,845 lines (0.08%)** have a due date before the associated order date. | [Date checks](reports/tables/02_date_checks.csv) |
| How often does a line record a receipt shortfall or a rejection? | **380 lines (4.30%)** received fewer units than ordered; **563 lines (6.37%)** have a positive rejected quantity. | [Operational observations](reports/tables/02_business_review.csv) |
| How complete are product classification and inventory coverage? | **295 of 504 products** have a subcategory, while **432 of 504** have at least one inventory record. | [Missing values](reports/tables/02_missing_values.csv) · [Operational observations](reports/tables/02_business_review.csv) |
| Can raw joins change purchasing totals? | Joining both raw product-vendor and inventory records raises the line count from 8,845 to **50,426 (5.70×)** and the line value from $63.79M to $296.22M. | [Join impact](reports/tables/03_join_impact.csv) |
| What happens when unclassified products are dropped? | An inner category join removes **6,892 lines (77.92%)** and $22.31M in ordered line value. | [Join coverage](reports/tables/03_line_join_coverage.csv) |
| Are the declared foreign keys active? | All **19 declared foreign keys** from the selected tables are enabled and trusted: 11 within the project scope and eight to other tables. | [Foreign keys](reports/tables/03_foreign_keys.csv) |
| How many suppliers and products have recorded purchase activity? | **86 of 104 vendors** and **265 of 504 products** appear in purchase orders or lines. | [Relationship cardinality](reports/tables/03_relationship_cardinality.csv) |
| Did the prepared datasets preserve the intended grain? | **5 of 5 passed** the row-count and key checks; 13,969 rows across the five exports, with no missing or duplicate keys. | [Preparation summary](reports/tables/04_preparation_summary.csv) |
| Did preparation preserve the financial control totals? | The order total of **\$70.48M** and line value of **\$63.79M** match the stage 03 baseline exactly. | [Preparation profile](reports/tables/04_preparation_profile.csv) |
| How many products have recorded zero stock? | **4 of 432** covered products (0.93%) have zero recorded quantity; 72 products have no inventory record. | [Preparation profile](reports/tables/04_preparation_profile.csv) |
| Have the prepared files been reconciled independently? | **13,969 matched keys**, 428,767 compared field values, no discrepancies, and 94 control totals and 17 integrity checks passed. | [Reconciliation summary](reports/tables/05_reconciliation_summary.csv) · [Integrity checks](reports/tables/05_integrity_checks.csv) |
| How much ordered value is associated with completed orders? | **\$56.82M** in line value and **\$62.79M** in header total due across 3,689 completed orders. | [Control totals](reports/tables/05_control_totals.csv) |
| Does order status change the recorded rejection rate? | **3.12%** across all received units versus **1.19%** for completed orders; rejected-status orders account for 64.30% of rejected units. | [Control totals](reports/tables/05_control_totals.csv) |
| What is the recorded inventory estimate? | **335,974 recorded units** across covered products, valued at **$20.09M** using standard cost. This is not a verified accounting balance. | [Control totals](reports/tables/05_control_totals.csv) |
| What does the completed purchasing population look like? | **79 suppliers, 211 products and 8,169 lines** across 3,689 orders; mean order subtotal $15,402.56. | [Procurement KPIs](reports/tables/06_procurement_kpis.csv) |
| Which order status warrants a closer financial review? | **12 approved orders (0.30%)** represent $2.38M in total due (3.38%); their average subtotal is 11.71 times that of completed orders. | [Status KPIs](reports/tables/06_order_status_kpis.csv) |
| Is the average order value representative? | The completed-order mean subtotal is **\$15,402.56**, versus a median of **\$2,366.85**; the distribution is strongly right-skewed. | [Order value distribution](reports/tables/06_order_value_distribution.csv) |
| How much ordered quantity was recorded as accepted on completed orders? | **2,035,606 units (97.87% of ordered units)**; 19,783 units were not received and 24,445 received units were rejected. | [Procurement KPIs](reports/tables/06_procurement_kpis.csv) |
| What drove the growth between the full calendar years? | Completed-order value increased **449.25%** from 2012 to 2013, while order count increased 458.59% and mean order value fell 1.67%. | [Yearly procurement](reports/tables/07_yearly_procurement.csv) |
| When did the purchasing activity change most sharply? | In August 2013, completed-order value rose from \$69,961 in July to **\$4.996M**, with 328 orders versus 11. | [Monthly procurement](reports/tables/07_monthly_procurement.csv) |
| Does growth persist over matched calendar months? | May–August completed-order value increased from \$5.99M in 2013 to **\$15.07M in 2014 (+151.50%)**. | [Comparable years](reports/tables/07_comparable_years.csv) |
| Does the late-record decline mean no new orders? | August 2014 records **48 orders worth $743,151.66**, but none are marked complete. | [Monthly procurement](reports/tables/07_monthly_procurement.csv) |
| Do monthly and yearly amounts reconcile to the KPI baseline? | **22 of 22** temporal aggregation controls pass at source precision. | [Trend validation](reports/tables/07_trend_validation.csv) |
| Which product accounts for the most completed-order purchasing value? | **HL Crankarm ($3.15M, 5.55%)**, with 67,100 recorded ordered units. | [Product spend](reports/tables/08_product_spend.csv) |
| Which groups account for the most completed-order value? | Components **\$24.49M (43.11%)**, unclassified \$20.62M (36.29%), and accessories \$11.71M (20.60%). | [Category spend](reports/tables/08_category_spend.csv) |
| How concentrated is purchasing value? | **28 of 211 products (13.27%)** reach 80.29% of completed-order value; 30 of 265 reach 80.68% of all-status value. | [Spend concentration](reports/tables/08_spend_concentration.csv) |
| Which products explain the August 2013 change? | **185 August-only products** account for $4.63M (93.93%) of the $4.93M completed-order increase; 17 products appear in both months. | [Product spend change](reports/tables/08_product_spend_change.csv) |
| Do product and category reports reconcile? | **106 of 106** validation controls pass, including the stage 03 unclassified baseline and stage 06 and 07 totals. | [Spend validation](reports/tables/08_spend_validation.csv) |
| How much supplier activity is recorded? | Of 104 master suppliers, **79 have completed orders**, seven have only approved orders and 18 have no recorded orders. | [Supplier coverage](reports/tables/09_supplier_coverage.csv) |
| Which supplier accounts for the most completed-order value? | **Superior Bicycles (\$4.10M, 7.22%)**; the top ten suppliers account for \$24.81M (43.66%). | [Supplier performance](reports/tables/09_supplier_performance.csv) |
| Which suppliers merit performance review? | **38 of 51 eligible suppliers** fall outside at least one portfolio benchmark; their completed-order value totals $42.00M (73.92%). | [Supplier review](reports/tables/09_supplier_review.csv) |
| Do supplier-level results reconcile? | **142 of 142** controls pass across the prepared row counts, procurement baselines, product detail, supplier-status rollups, coverage and review population. | [Supplier validation](reports/tables/09_supplier_validation.csv) |
| How much material was rejected on completed orders? | **24,445 units (1.19%)**, with an estimated line-price value of $685,702.20, affecting 399 orders (10.82%). | [Quality summary](reports/tables/10_quality_summary.csv) |
| Which supplier has the largest estimated value of rejected material? | **Superior Bicycles (\$49,949.20)**; SUPERSALES INC. leads in quantity (1,061 units) but not value (\$222.81). | [Supplier quality](reports/tables/10_supplier_quality.csv) |
| Where is the strongest product-level quality exposure? | **LL Mountain Tire** has the highest rejected quantity (984) and estimated rejected value ($31,987.87). | [Product quality](reports/tables/10_product_quality.csv) |
| Does overall supplier quality hide product-specific differences? | **41 of 86 eligible supplier–product pairs** have higher rejection rates than other recorded suppliers of the same product; Chicago City Saddles has the largest positive gap (+3.14 pp). | [Supplier–product quality](reports/tables/10_supplier_product_quality.csv) |
| How concentrated is estimated rejected value? | **39 of 406 pairs (9.61%)** reach 81.25% of completed-order estimated rejected value. | [Rejection concentration](reports/tables/10_rejection_concentration.csv) |
| Do quality measures reconcile across reports? | **284 of 284** controls pass, including supplier, product, pair, month and order-status rollups. | [Quality validation](reports/tables/10_quality_validation.csv) |
| What lead times are recorded for completed orders? | **9 calendar days** to estimated shipment, **14 days** to expected receipt, and **5 days** between those dates; no variation within the completed population. | [Lead-time summary](reports/tables/11_lead_time_summary.csv) |
| Do planned receipt intervals match the master-data lead time? | All **8,169 completed lines** are scheduled 1–5 days shorter than their reference; 406 observed pairs have reference lead times of 15–19 days. | [Reference comparisons](reports/tables/11_supplier_product_lead_time.csv) |
| Where are timing exceptions concentrated? | **7 lines in 2 approved orders**, with due dates 7 or 162 days before the order date; no completed lines are excluded. | [Scheduling exceptions](reports/tables/11_lead_time_exceptions.csv) |
| Can timing distinguish the major suppliers? | All 79 suppliers with completed orders meet the 10-observation rule for both intervals and have identical median and P90 values (9 and 14 days). | [Supplier timing](reports/tables/11_supplier_lead_time.csv) |
| Do timing reports reconcile? | **451 of 451** validation controls pass, including the preceding stages' order, line, supplier and pair counts. | [Lead-time validation](reports/tables/11_lead_time_validation.csv) |
| How many products are below recorded stock thresholds? | **69 of 432 covered products (15.97%)** below safety stock, including seven below reorder point; four have zero stock. | [Stock status](reports/tables/12_stock_status.csv) · [Inventory summary](reports/tables/12_inventory_summary.csv) |
| Where are missing inventory records concentrated? | All **72 uncovered products** are manufactured salable Mountain, Road or Touring Frames; Components coverage is 46.27%. | [Product stock](reports/tables/12_product_stock.csv) · [Category stock](reports/tables/12_category_stock.csv) |
| Where is estimated stock value concentrated? | Bikes and Components account for **94.56%**; Final Assembly and Finished Goods Storage hold 76.62% of estimated standard-cost value. | [Category stock](reports/tables/12_category_stock.csv) · [Location stock](reports/tables/12_location_stock.csv) |
| Does positive stock always contribute to estimated value? | **200 positive-stock products have zero standard cost**, accounting for 250,808 recorded quantities (74.65% of the pooled total). | [Product stock](reports/tables/12_product_stock.csv) |
| Which products warrant inventory review? | **141 distinct products**: 69 threshold-review candidates and 72 inventory-coverage-review candidates. | [Stock review](reports/tables/12_stock_review.csv) |
| Do inventory reports reconcile? | **95 of 95** validation controls pass, including product, category, segment and location rollups. | [Inventory validation](reports/tables/12_inventory_validation.csv) |
| How concentrated is estimated inventory value? | **86 of 228 eligible products (37.72%)** are inventory class A, accounting for $16.15M (80.35%) of estimated stock value. | [ABC summary](reports/tables/13_abc_summary.csv) |
| Does inventory value reflect historical purchase importance? | **9 of 28 purchase class A items** have positive stock but zero standard cost; their historical completed-order line value is $14.07M. | [Purchase comparison](reports/tables/13_abc_purchase_comparison.csv) |
| Do the ABC reports reconcile? | **32 of 32** report-level controls pass; the separate review also reproduced the ABC assignments and cumulative shares. | [ABC validation](reports/tables/13_abc_validation.csv) |
| How much recorded historical activity is available for XYZ? | **202,696 transactions** across sales, purchase and work order; 58,968 product/type/month rows after building the 39-month interior grid. | [Transaction source](reports/tables/14_transaction_source.csv) · [Monthly activity](reports/tables/14_monthly_product_activity.csv) |
| How consistent is recent recorded product activity? | The sales X/Y/Z counts are **19 / 117 / 50**, purchase **167 / 44 / 0**, and work order **66 / 106 / 17**; products with no recorded activity remain separate. | [XYZ summary](reports/tables/14_xyz_summary.csv) |
| Which high-value inventory groups warrant review? | **38 AY and 5 AZ products** have recent recorded sales; 43 inventory class A products without recent recorded sales hold $7.65M (38.08% of estimated inventory value). | [ABC–XYZ matrix](reports/tables/14_abc_xyz_matrix.csv) |
| Where do sales and recorded stock coverage diverge? | **36 products** with recent sales lack inventory records; three more have recorded zero stock. These are coverage and stock-review flags, not historical stockout evidence. | [Product XYZ](reports/tables/14_product_xyz.csv) · [XYZ review](reports/tables/14_xyz_review.csv) |
| How stable is purchasing within high-spend groups? | All **28 purchase class A and 18 class B** products are X in the recent window; eleven purchase AX products are below safety stock. | [ABC–XYZ matrix](reports/tables/14_abc_xyz_matrix.csv) |
| Does the historical window affect XYZ results? | Compared with 39 interior months, **186 sales, 211 purchase and 191 work-order** product classes change in the recent 12 months. | [Window comparison](reports/tables/14_xyz_window_comparison.csv) |
| What happens when the final two months are excluded? | **44 sales, 10 purchase and 101 work-order** classes change; the shorter window is an additional coverage sensitivity test, not proof of data completeness. | [Coverage summary](reports/tables/14_coverage_window_summary.csv) |
| Do the XYZ reports reconcile? | **127 of 127** script controls and **59 of 59** supplementary report-level checks pass. A fresh recalculation also matches every product class in all three windows. | [XYZ validation](reports/tables/14_xyz_validation.csv) · [Independent review](reports/tables/14_independent_review.csv) |
| Which products have enough evidence for the purchase EOQ model? | **42 of 504 (8.33%)**; 239 manufactured products, 199 purchased products without recorded sales and 24 with sparse sales are excluded. | [Eligibility](reports/tables/16_eoq_eligibility.csv) |
| What lot size and replenishment interval does the baseline model produce? | Median EOQ **232.5 units** (range 46–1,476); median cycle **62.42 days** at $50 per order event and a 20% holding rate. | [EOQ scenarios](reports/tables/16_eoq_scenarios.csv) |
| How do different hypothetical lot quantities compare? | Annual modeled cost with buffer: **\$48,582.53 (EOQ)**, \$55,405.07 (30-day lot) and \$54,105.03 (60-day lot). | [Policy comparison](reports/tables/16_eoq_policy_comparison.csv) |
| How sensitive is EOQ to assumed cost inputs? | Across nine scenarios, median EOQ ranges from **134.0 to 464.5 units**; aggregate annual cycle cost ranges from $14.99k to $51.93k. | [Scenario summary](reports/tables/16_eoq_scenario_summary.csv) |
| Is the historical purchase evidence sufficient to establish actual savings? | Only **10 of 42** eligible products have completed PO-line history; 32 do not. | [Product review](reports/tables/16_eoq_product_review.csv) |
| Does the historical sales window affect lot size? | All **42 matched products** have a lower EOQ in the 12-month window; median product-level change −7.56%. | [Window sensitivity](reports/tables/16_eoq_window_sensitivity.csv) |
| Do the EOQ results reconcile? | **62 of 62** exported validation checks pass; the scenario and policy formulas were also recalculated from the exported CSVs. | [EOQ validation](reports/tables/16_eoq_validation.csv) |
| How much valued stock has no recorded sales? | **81 products, $8.88M (44.20%)**, including $7.65M in class A. | [Stock coverage](reports/tables/17_turnover_coverage.csv) · [Product review](reports/tables/17_turnover_review.csv) |
| How sensitive is the sales-to-stock ratio to product selection? | **1.88×** across 228 valued products, **3.36×** for 147 with sales and **4.63×** for 99 with sufficient history. | [Scope comparison](reports/tables/17_turnover_summary.csv) |
| Which low ratios warrant more data? | **44 of 45** active products below 1× have sparse sales histories. | [Product results](reports/tables/17_turnover_products.csv) |
| How much does the observation window matter? | All 99 screened ratios fall in the longer window. **60 products have unchanged sales quantities** across the two windows. | [Window comparison](reports/tables/17_turnover_window_sensitivity.csv) |
| Does the fastest modeled turnover minimize cost? | The 30-day lot reaches **9.21×** versus **8.23×** for EOQ, with **$6,822.54** more annual ordering and holding expense. | [Policy summary](reports/tables/17_turnover_policy_summary.csv) |
| Do the stage 17 results reconcile? | **88 of 88 checks passed** in the reference run without an accounting input. | [Turnover validation](reports/tables/17_turnover_validation.csv) |
| How much inventory warrants a closer look? | **126 of 228 valued products**, representing **\$12.13M (60.39%)** at standard cost. | [Movement summary](reports/tables/18_movement_summary.csv) |
| Which products account for most of that value? | The first **49 products** account for **80.07%** of the reviewed balance. | [Pareto ranking](reports/tables/18_inventory_pareto.csv) |
| Where should the first review start? | **43 class A products** without recent sales, split between sales operations and production planning. | [Priority list](reports/tables/18_review_priorities.csv) · [Offline dashboard](reports/18_inventory_review.html) |
| Which products remain on the list across scenarios? | **117 products worth \$11.43M** appear in all seven scenarios. | [Sensitivity by product](reports/tables/18_sensitivity_products.csv) |
| Which products could run out before replenishment? | **Six** have less than 14 days of cover. Three have zero recorded units. | [Stockout screen](reports/tables/19_stockout_risk.csv) |
| How much stock differs from the baseline target? | **70 products** are \$2.74M above target and **31** are \$300,578 below. One matches its target. | [Baseline targets](reports/tables/19_target_inventory.csv) |
| How does a one-week supply delay affect availability? | At unchanged demand, the lead-time risk count rises from **6 to 13**. | [Scenario results](reports/tables/19_scenario_summary.csv) |
| What can planners reduce after filling baseline gaps? | Across 102 products, the full plan lowers inventory value by **\$749,839 (9.47%)**. | [Five policies](reports/tables/20_policies.csv) |
| How sensitive is the result to supply delays? | At historical demand, a 28-day wait requires **\$505,393 more** than the recorded balance. | [Stress tests](reports/tables/20_stress.csv) |
| Where should production planning start? | Seven bike variants account for **58.2%** of the eligible reduction. | [Product ranking](reports/tables/20_pilot.csv) |
| Which method had the lowest error at full coverage? | MA3 had **62.75% WAPE** versus 76.59% for the models selected per product across 408 holdout observations. | [Matched comparisons](reports/tables/22_matched_models.csv) |
| Which shortage should procurement check first? | Hitch Rack - 4-Bike has zero recorded stock and a 128-unit lead-time gap. | [Review queue](reports/tables/22_review_queue.csv) |
| What changes if delivery takes four weeks and demand rises 20%? | MA3 lead-time flags rise from 9 to 21. The weekly shortfall rises from \$326,811 to \$3,824,309. | [Scenario results](reports/tables/22_scenario_summary.csv) |
| Which risks persist across assumptions? | Six products fall short of lead-time demand in all 12 cases. Another 38 stay above every target by a combined minimum of \$921,380 at cost. | [Product scenarios](reports/tables/22_inventory_strategy_scenarios.csv) |
| Which policy supplies at least 95% of units immediately for every item in the baseline test? | Both refined policies reach the target by point estimate. The daily rule costs \$234,330 less per year than the refined periodic alternative. | [Final scenarios](reports/tables/23_final_scenarios.csv) |
| Could the annual cost advantage reverse? | Yes. At a 20% carrying rate, the break-even fee against weekly review is \$49.16 per event. | [Repricing](reports/tables/23_final_prices.csv) |

### Database coverage and initial checks

The database was restored as `AdventureWorks2022` and inspected on SQL Server build `17.0.1000.7` (SQL Server 2025). All nine expected reports were exported successfully. The selected tables contain **290,336 rows in total**; this is a sum of table row counts, not a count of distinct orders, transactions or business events.

| Schema | Table | Rows |
|:--|:--|--:|
| Purchasing | PurchaseOrderHeader | 4,012 |
| Purchasing | PurchaseOrderDetail | 8,845 |
| Purchasing | Vendor | 104 |
| Purchasing | ProductVendor | 460 |
| Production | Product | 504 |
| Production | ProductCategory | 4 |
| Production | ProductSubcategory | 37 |
| Production | ProductInventory | 1,069 |
| Production | Location | 14 |
| Production | TransactionHistory | 113,443 |
| Production | TransactionHistoryArchive | 89,253 |
| Production | WorkOrder | 72,591 |
| | **Total** | **290,336** |

The column profile contains 117 declared columns, of which 19 allow null values. The subsequent full-column checks found null values in 15 of those 19 columns. Nullability and actual missing values are reported separately because several nullable fields are fully populated.

[Database information](reports/tables/01_database_info.csv) · [Table inventory](reports/tables/01_table_inventory.csv) · [Column profile](reports/tables/01_column_profile.csv)

### Historical coverage

| Date field | First date | Last date | Non-null records |
|:--|:--|:--|--:|
| PurchaseOrderHeader.OrderDate | 2011-04-16 | 2014-09-22 | 4,012 |
| PurchaseOrderHeader.ShipDate | 2011-04-25 | 2014-10-17 | 4,012 |
| PurchaseOrderDetail.DueDate | 2011-04-30 | 2014-10-22 | 8,845 |
| TransactionHistory.TransactionDate | 2013-07-31 | 2014-08-03 | 113,443 |
| TransactionHistoryArchive.TransactionDate | 2011-04-16 | 2013-07-30 | 89,253 |
| WorkOrder.StartDate | 2011-06-03 | 2014-06-02 | 72,591 |

Purchase orders span more than three years. Both 2011 and 2014 are partial purchase years, so comparing their annual totals directly with full years could give a misleading impression of growth or decline.

The archive ends on July 30, 2013, and the current transaction history begins on July 31, 2013. The date ranges are consecutive and do not overlap. The quality checks found no duplicate transaction keys within either table and no shared `TransactionID` values between them. The 202,696 rows can therefore be combined without duplicating those identifiers. This does not imply that every calendar day is represented or that all transaction types measure the same business activity. [Duplicate keys](reports/tables/02_duplicate_keys.csv) · [Archive checks](reports/tables/02_business_review.csv)

All 4,012 purchase orders have a recorded `ShipDate`, despite the column allowing nulls. A populated shipment date is not evidence that an order was physically delivered or received.

[Date coverage](reports/tables/01_date_coverage.csv)

### Purchase order status

| Status code | Status | Orders | Share |
|--:|:--|--:|--:|
| 1 | Pending | 225 | 5.61% |
| 2 | Approved | 12 | 0.30% |
| 3 | Rejected | 86 | 2.14% |
| 4 | Complete | 3,689 | 91.95% |
| | **Total** | **4,012** | **100.00%** |

Most purchase orders are marked as complete. The remaining 323 orders represent 8.05% of the recorded order population. The status distribution reconciles exactly to the number of purchase order header rows.

This distinction matters when calculating purchasing KPIs. All-order activity and completed-order spend answer different questions. Rejected orders should not be treated as completed purchases, and an order's status should not be confused with the rejection of individual received units.

[Order status counts](reports/tables/01_purchase_order_status.csv)

### Purchase orders and line-level quantities

There are 4,012 purchase order headers and 8,845 order lines. The two tables have different grains: the header describes the order and its total amount, while the detail table describes the products within that order.

For example, the first available purchase order has the following line:

| Field | Value |
|:--|--:|
| Ordered quantity | 4 |
| Unit price | 50.2600 |
| Line total | 201.0400 |
| Received quantity | 3 |
| Rejected quantity | 0 |
| Stocked quantity | 3 |

The sample demonstrates the difference between ordered, received and accepted quantities. A shortfall against the ordered quantity does not automatically mean that the missing unit was rejected.

The first five sampled purchase order headers and the first five sampled detail rows were checked against these identities:

- `LineTotal = OrderQty × UnitPrice`
- `StockedQty = ReceivedQty − RejectedQty`
- `TotalDue = SubTotal + TaxAmt + Freight`

All ten sampled rows satisfied the relevant calculation identities. The full-table reconciliation performed in the second stage confirms that the same relationships hold across all 4,012 orders and 8,845 order lines. [Reconciliation checks](reports/tables/02_reconciliation_checks.csv)

[Purchase order sample](reports/tables/01_purchase_order_sample.csv) · [Order detail sample](reports/tables/01_purchase_order_detail_sample.csv)

### Inventory by location

A product can appear in more than one inventory location. The inventory sample includes three records for product ID 1:

| Product ID | Location ID | Shelf | Bin | Quantity |
|--:|--:|:--|--:|--:|
| 1 | 1 | A | 1 | 408 |
| 1 | 6 | B | 5 | 324 |
| 1 | 50 | A | 5 | 353 |
| | | | **Sample total** | **1,085** |

Comparing each location's quantity with a product-level reorder point could incorrectly flag a shortage. Inventory quantities must first be aggregated at the product level, with the appropriate stock population defined explicitly.

The recorded inventory is a snapshot, not a series of daily balances. It can support an assessment of stock against the recorded `SafetyStockLevel` and `ReorderPoint`, but it cannot establish how often a product ran out of stock in the past.

[Inventory sample](reports/tables/01_inventory_sample.csv) · [Column profile](reports/tables/01_column_profile.csv)

### Data quality assessment

The second stage performs **81 checks** on the source tables. It separates structural and calculation checks from missing-value profiling and observations that require business context. No source records were deleted, overwritten or filled in automatically.

| Check group | Checks | Result |
|:--|--:|:--|
| Missing values in nullable columns | 19 | 15 columns contain nulls; four contain none |
| Duplicate keys | 12 | No duplicate key groups or extra rows |
| Main join relationships | 11 | No orphan rows |
| Date sequences | 6 | Four checks have no issues, one flags seven lines, and one has no eligible values |
| Numeric ranges and codes | 17 | No issues detected |
| Financial and quantity reconciliation | 5 | No discrepancies detected |
| Operational observations | 11 | Four checks have nonzero findings |
| **Total** | **81** | |

These are check results rather than counts of distinct affected records. The same row can appear in more than one check, so the findings should not be added together to estimate the number of problematic records.

[Missing values](reports/tables/02_missing_values.csv) · [Duplicate keys](reports/tables/02_duplicate_keys.csv) · [Relationship checks](reports/tables/02_relationship_checks.csv) · [Date checks](reports/tables/02_date_checks.csv) · [Numeric checks](reports/tables/02_numeric_checks.csv) · [Reconciliation](reports/tables/02_reconciliation_checks.csv) · [Operational observations](reports/tables/02_business_review.csv)

### Missing values and product classification

| Field | Null rows | Share | Treatment |
|:--|--:|--:|:--|
| Product.DiscontinuedDate | 504 / 504 | 100.00% | Retain null; no discontinuation date is recorded |
| WorkOrder.ScrapReasonID | 71,862 / 72,591 | 99.00% | Compare with scrapped quantity; do not assume all nulls are errors |
| Vendor.PurchasingWebServiceURL | 98 / 104 | 94.23% | Not needed for supplier performance metrics |
| Product.SellEndDate | 406 / 504 | 80.56% | Preserve the absence of an end date |
| ProductVendor.OnOrderQty | 305 / 460 | 66.30% | Keep missing quantities distinct from recorded zeros |
| Product.SizeUnitMeasureCode | 328 / 504 | 65.08% | Preserve unknown or inapplicable measurement codes |
| Product.Weight | 299 / 504 | 59.33% | Do not fill missing weights with an arbitrary value |
| Product.ProductSubcategoryID | 209 / 504 | 41.47% | Keep the products in an explicit unclassified group |
| Product.ProductModelID | 209 / 504 | 41.47% | Retain products without a recorded model |

Four nullable fields are fully populated: purchase order `ShipDate`, work order `EndDate`, and the product-vendor fields `LastReceiptCost` and `LastReceiptDate`. Their completeness does not establish that the dates represent actual receipt events.

Only **295 of 504 products (58.53%)** have a subcategory ID. The other 209 products would disappear from a product-level report if an inner join were used on that field. Category reports must retain unclassified products using a left join so that purchasing or inventory totals are not understated.

Only 729 work orders have a recorded scrap reason. This count is not the number of work orders with scrapped units; the relationship between `ScrapReasonID` and `ScrappedQty` must be examined separately. Product attributes such as color, style, size and weight are also incomplete, but they are not required to calculate basic purchasing totals.

[Full missing-value profile](reports/tables/02_missing_values.csv)

### Key uniqueness and referential integrity

All 12 tested key definitions are unique, including the composite keys in `PurchaseOrderDetail`, `ProductVendor` and `ProductInventory`. None of the 11 checked join paths has an orphan row.

| Relationship | Eligible child rows | Orphans |
|:--|--:|--:|
| PurchaseOrderHeader → Vendor | 4,012 | 0 |
| PurchaseOrderDetail → PurchaseOrderHeader | 8,845 | 0 |
| PurchaseOrderDetail → Product | 8,845 | 0 |
| ProductVendor → Vendor | 460 | 0 |
| ProductVendor → Product | 460 | 0 |
| Product → ProductSubcategory | 295 | 0 |
| ProductSubcategory → ProductCategory | 37 | 0 |
| ProductInventory → Product | 1,069 | 0 |
| ProductInventory → Location | 1,069 | 0 |
| TransactionHistory → Product | 113,443 | 0 |
| WorkOrder → Product | 72,591 | 0 |

All 4,012 purchase orders also have at least one detail row. The 89,253 archived transaction records reference products in the product master. These results support the main analytical joins; they do not justify summing header amounts after joining to a one-to-many detail table.

[Duplicate keys](reports/tables/02_duplicate_keys.csv) · [Relationship checks](reports/tables/02_relationship_checks.csv) · [Operational observations](reports/tables/02_business_review.csv)

### Date consistency

Seven of the 8,845 purchase order lines have a `DueDate` earlier than their parent order's `OrderDate` (**0.0791%** of lines). These seven records are not necessarily seven distinct orders.

| Check | Eligible rows | Exceptions |
|:--|--:|--:|
| ShipDate before OrderDate | 4,012 | 0 |
| DueDate before OrderDate | 8,845 | 7 |
| SellEndDate before SellStartDate | 98 | 0 |
| DiscontinuedDate before SellStartDate | 0 | Not evaluable |
| WorkOrder.EndDate before StartDate | 72,591 | 0 |
| WorkOrder.DueDate before StartDate | 72,591 | 0 |

The seven lines should remain in quantity and spend analyses. Their invalid order-to-due-date intervals must be flagged and excluded from calculations that depend on a valid date sequence. A valid date sequence is not proof of actual delivery or receipt.

[Date checks](reports/tables/02_date_checks.csv)

### Financial and quantity reconciliation

All 17 numeric-range and code checks returned zero issues. The tested fields include order status, prices, receipt quantities, stock thresholds, credit ratings, production quantities and transaction types.

| Reconciliation rule | Rows evaluated | Discrepancies |
|:--|--:|--:|
| LineTotal = OrderQty × UnitPrice | 8,845 | 0 |
| StockedQty = ReceivedQty − RejectedQty | 8,845 | 0 |
| TotalDue = SubTotal + TaxAmt + Freight | 4,012 | 0 |
| SubTotal = SUM(LineTotal) per order | 4,012 | 0 |
| WorkOrder.StockedQty = OrderQty − ScrappedQty | 72,591 | 0 |

The order-level and line-level amounts reconcile exactly within the tested source arithmetic. This makes them suitable inputs for procurement metrics once the analysis population, including order status, has been defined. The result is a consistency check, not evidence that the orders were paid.

[Numeric checks](reports/tables/02_numeric_checks.csv) · [Reconciliation checks](reports/tables/02_reconciliation_checks.csv)

### Receipt outcomes and supplier quality

| Observation | Affected rows | Share of order lines |
|:--|--:|--:|
| ReceivedQty below OrderQty | 380 | 4.30% |
| ReceivedQty above OrderQty | 0 | 0.00% |
| RejectedQty greater than zero | 563 | 6.37% |

The receipt shortfall and rejection figures are calculated over all 8,845 purchase order lines, regardless of status. A line with a positive rejected quantity can also have a receipt shortfall, so the groups are not necessarily disjoint.

The 6.37% figure is the incidence of line-level rejections, not a rate of rejected units. Supplier rankings should use the ratio of summed rejected units to summed received units, alongside the number of evaluated lines and receipt volumes. Order status should also be considered before interpreting recorded shortfalls as supplier performance problems.

[Operational observations](reports/tables/02_business_review.csv)

### Inventory coverage and replenishment thresholds

| Inventory observation | Products | Share |
|:--|--:|--:|
| At least one inventory record | 432 | 85.71% |
| No inventory record | 72 | 14.29% |
| ReorderPoint below SafetyStockLevel | 504 | 100.00% |

The 72 products without inventory records must remain in the product master. Their absence from the location-level stock table does not establish that their true stock is zero or that they experienced a stockout. Later inventory analysis should report coverage and product eligibility separately.

Every product has a recorded reorder point lower than its safety stock level. Rather than silently changing the thresholds or assuming the usual relationship between them, the project will retain the source definitions and report comparisons against each threshold separately. Under strict less-than comparisons, products below the recorded reorder point are also below the recorded safety stock level, so the two flag counts must not be added as independent shortage groups.

[Operational observations](reports/tables/02_business_review.csv)

### Table relationships and join integrity

The third stage examines how the source tables connect and how their grain affects financial and operational analysis. It extracts declared keys from SQL Server, profiles 12 parent-to-child paths and compares ten alternative joins against their original row counts and amounts. All queries are read-only.

#### Primary keys and foreign keys

All 12 selected tables have a declared primary key: nine use a single column and three use a composite key.

| Table | Composite primary key | Grain |
|:--|:--|:--|
| PurchaseOrderDetail | PurchaseOrderID, PurchaseOrderDetailID | One item line within an order |
| ProductVendor | ProductID, BusinessEntityID | One product-vendor association |
| ProductInventory | ProductID, LocationID | One product-location association |

The foreign-key report contains 19 declared constraints originating in the selected tables. Eleven reference tables within the project scope and eight reference tables outside it. All 19 are enabled and trusted. The archived transaction table is an exception to the declared relationship pattern: its product references were checked against the product master in stage 02, but the archive-to-product link is not a declared foreign key in the extracted metadata.

![Table relationships showing 12 selected tables and their parent-to-child paths](assets/figures/03_table_relationships.png)

[Primary keys](reports/tables/03_primary_keys.csv) · [Foreign keys](reports/tables/03_foreign_keys.csv)

#### Relationship cardinality

The following profile measures actual data coverage rather than relying only on schema definitions. Parent records without children are included in the parent counts.

| Parent → Child | Parents | Parents without children | Parents with multiple children | Maximum children per parent |
|:--|--:|--:|--:|--:|
| ProductCategory → ProductSubcategory | 4 | 0 | 4 | 14 |
| ProductSubcategory → Product | 37 | 0 | 28 | 43 |
| Vendor → PurchaseOrderHeader | 104 | 18 | 82 | 51 |
| PurchaseOrderHeader → PurchaseOrderDetail | 4,012 | 0 | 2,362 | 30 |
| Vendor → ProductVendor | 104 | 18 | 57 | 30 |
| Product → ProductVendor | 504 | 239 | 152 | 3 |
| Product → PurchaseOrderDetail | 504 | 239 | 213 | 130 |
| Product → ProductInventory | 504 | 72 | 378 | 6 |
| Location → ProductInventory | 14 | 0 | 14 | 251 |
| Product → TransactionHistory | 504 | 63 | 438 | 4,187 |
| Product → TransactionHistoryArchive | 504 | 7 | 473 | 1,034 |
| Product → WorkOrder | 504 | 266 | 238 | 1,105 |

Of the 504 products, 265 have purchase lines and 152 have multiple vendor associations. A further 378 have inventory records at more than one location. Eighty-six vendors have at least one purchase order. The absence of purchasing activity does not establish that a vendor or product is inactive.

Every purchase order has at least one line: 1,650 orders have exactly one line and 2,362 have multiple lines. The largest order contains 30 lines, making it particularly important to keep the order and line grains separate.

[Relationship cardinality](reports/tables/03_relationship_cardinality.csv)

#### Join impact on record counts

Referential integrity alone does not guarantee a safe analytical join. A one-to-many relationship can create additional rows even when every foreign key is valid. An inner join can also remove eligible records when a dimension attribute is optional.

| Join strategy | Before | After | Row change | Result |
|:--|--:|--:|--:|:--|
| Header + raw order detail | 4,012 | 8,845 | +120.46% | Header grain lost |
| Header + grouped order detail | 4,012 | 4,012 | 0.00% | Preserved |
| Detail + header + vendor + product | 8,845 | 8,845 | 0.00% | Preserved |
| Detail + category (inner joins) | 8,845 | 1,953 | −77.92% | Unclassified lines removed |
| Detail + category (left joins) | 8,845 | 8,845 | 0.00% | Preserved |
| Detail + ProductVendor (ProductID only) | 8,845 | 17,790 | +101.13% | Fan-out |
| Detail + ProductVendor (product and vendor) | 8,845 | 8,845 | 0.00% | Preserved |
| Detail + raw inventory | 8,845 | 24,752 | +179.84% | Fan-out |
| Detail + product-level inventory summary | 8,845 | 8,845 | 0.00% | Preserved |
| Detail + raw ProductVendor and raw inventory | 8,845 | 50,426 | +470.11% | Compounded fan-out |

![Order-line counts after alternative joins](assets/figures/03_join_row_impact.png)

Five of the ten tested join strategies preserve the intended grain and amount. The other five either remove valid records or multiply existing ones. The dashed line in the figure marks the expected order-line count of 8,845.

[Join impact tests](reports/tables/03_join_impact.csv)

#### Financial consequences of incorrect joins

The order-header tests sum `TotalDue`, whereas the order-line tests sum `LineTotal`. These measures have different grains and include different components; they are compared within their own groups, not added together.

| Join strategy | Correct amount | Amount after join | Amount change |
|:--|--:|--:|--:|
| Header + raw order detail (TotalDue) | $70,479,332.64 | $180,741,104.49 | +156.45% |
| Header + grouped order detail (TotalDue) | $70,479,332.64 | $70,479,332.64 | 0.00% |
| Detail + category, inner joins (LineTotal) | $63,791,994.84 | $41,482,429.44 | −34.97% |
| Detail + raw ProductVendor (LineTotal) | $63,791,994.84 | $115,839,961.03 | +81.59% |
| Detail + raw inventory (LineTotal) | $63,791,994.84 | $161,373,810.23 | +152.97% |
| Detail + both raw tables (LineTotal) | $63,791,994.84 | $296,219,780.24 | +364.35% |

![Financial impact of incorrect joins at order and order-line grain](assets/figures/03_join_amount_impact.png)

Summing repeated header totals after joining the raw order detail table adds \$110.26 million to the reported `TotalDue`. Joining both raw product-vendor and inventory records to purchase lines is even more damaging: it adds **\$232,427,785.41** to the line value and creates 41,581 additional rows. The correctly grouped or keyed joins return the original financial totals.

All amounts in these tests include every order status. They demonstrate the effect of join design and should not be interpreted as completed purchases, actual payments or financial losses.

[Join impact tests](reports/tables/03_join_impact.csv)

#### Product classification and join coverage

| Coverage group | Purchase lines | Distinct orders | Distinct products | Ordered line value |
|:--|--:|--:|--:|--:|
| All purchase lines | 8,845 | 4,012 | 265 | $63,791,994.84 |
| Product without a subcategory | 6,892 | 3,123 | 182 | $22,309,565.40 |
| Product-vendor pair missing from current master | 0 | 0 | 0 | $0.00 |
| Purchased product without an inventory record | 0 | 0 | 0 | $0.00 |

![Share of purchase lines and ordered value associated with unclassified products](assets/figures/03_classification_coverage.png)

Although 41.47% of all product master records lack a subcategory, those products represent 77.92% of purchase lines and 34.97% of ordered line value. An inner join would therefore remove a substantial part of the purchasing history. Category fields will be joined using left joins, with missing classifications displayed as **Unclassified** while retaining the original null keys.

Every purchase line matches a product-vendor pair in the current master, and all 265 purchased products have at least one inventory record. This confirms join coverage at the time of the source snapshot; it does not prove that the supplier relationship or stock quantity was the same when each historical purchase occurred. The 72 master products without inventory records must still be retained in product-level analyses.

[Line join coverage](reports/tables/03_line_join_coverage.csv)

#### Product-level join fan-out

Fan-out occurs when multiple records match the same base record. Joining a purchase line to all vendors for a product and then to all inventory locations multiplies both sets of matches.

| Product | Purchase lines | Vendor records | Inventory records | Rows after both raw joins |
|:--|--:|--:|--:|--:|
| HL Crankarm | 130 | 3 | 3 | 1,170 |
| Chainring Bolts | 125 | 3 | 3 | 1,125 |
| Chainring Nut | 125 | 3 | 3 | 1,125 |
| Chainring | 124 | 3 | 3 | 1,116 |
| LL Spindle/Axle | 102 | 2 | 3 | 612 |

![Product-level example of join fan-out and the five largest projected row counts](assets/figures/03_product_fanout.png)

For HL Crankarm (ProductID 319), the raw join creates nine records for each original purchase line: 130 × 3 × 3 = 1,170 rows. The other products follow the same multiplication principle. Across all 504 master products, the projected counts of 17,790, 24,752 and 50,426 match the direct vendor, inventory and combined join tests exactly.

The product-vendor join must use both `ProductID` and the order header's `VendorID` (matching `ProductVendor.BusinessEntityID`). Inventory must be aggregated to the product level before it is attached to product-level measures. Even aggregated stock should not be summed after it has been repeated across purchase lines.

[Product fan-out report](reports/tables/03_product_fanout.csv)

#### Source column definitions

The assessment retrieves descriptions for 39 columns directly from the database's extended properties. These definitions clarify several business metrics:

| Field | Source meaning | Analytical treatment |
|:--|:--|:--|
| PurchaseOrderHeader.ShipDate | Estimated shipment date from the vendor | Scheduled shipment interval, not actual delivery |
| PurchaseOrderDetail.DueDate | Expected receipt date | Planned order-to-due-date interval |
| ProductVendor.AverageLeadTime | Recorded average days from order placement to receipt | Supplier master attribute, not a measured lead time for each order |
| ProductVendor.StandardPrice | Usual selling price from the vendor | Reference price; not necessarily the historical price at the order date |
| PurchaseOrderDetail.ReceivedQty | Quantity actually received | Receipt volume |
| PurchaseOrderDetail.RejectedQty | Quantity rejected during inspection | Rejection measure using eligible received units |
| PurchaseOrderDetail.StockedQty | Received quantity less rejected quantity | Accepted units |
| Product.ReorderPoint | Inventory level triggering purchase or work order | Product-level replenishment threshold |
| Product.SafetyStockLevel | Minimum inventory quantity | Product-level safety threshold |
| ProductInventory.ModifiedDate | Last record update time | Not a series of historical stock balances |
| TransactionHistory.TransactionType | P = PurchaseOrder, S = SalesOrder, W = WorkOrder | Separate business activities before calculating flows |
| TransactionHistory.ReferenceOrderID | Related purchase, sales or work order ID | Interpret in the context of transaction type |

An estimated shipment date cannot establish whether a supplier met a receipt deadline. Actual on-time delivery and per-order receipt lead time require receipt timestamps that have not been established in the selected purchasing tables.

[Source column definitions](reports/tables/03_column_definitions.csv)

#### Rules for the preparation stage

| Analytical dataset | Grain | Join and aggregation rule |
|:--|:--|:--|
| Purchase orders | One order | Keep TotalDue at order grain; aggregate line quantities separately before attaching them |
| Purchase order lines | One order line | Join header, vendor and product on their keys; left join optional classification |
| Supplier master | One vendor | Use BusinessEntityID; count product relationships separately |
| Product master | One product | Retain all products and use left joins for optional category attributes |
| Inventory summary | One product | Aggregate location rows by ProductID; preserve missing-stock coverage separately |

These rules are based on the observed join tests and are implemented in stage 04. The resulting datasets preserve separate order, order-line, supplier, product and inventory grains.

### Data preparation and integration

The fourth stage turns the verified source tables into five analytical CSV datasets. T-SQL handles the joins, aggregation, date features and status labels. Python exports the result sets and checks the expected row count, missing keys and duplicate keys before writing the prepared files. If any of those checks fails, the existing prepared datasets are not overwritten. The source database remains unchanged.

#### Prepared datasets and grain

| Dataset | Key | Source rows | Prepared rows | Columns | Status |
|:--|:--|--:|--:|--:|:--|
| purchase_orders.csv | purchase_order_id | 4,012 | 4,012 | 24 | PASS |
| purchase_order_lines.csv | purchase_order_id + purchase_order_detail_id | 8,845 | 8,845 | 35 | PASS |
| suppliers.csv | vendor_id | 104 | 104 | 7 | PASS |
| products.csv | product_id | 504 | 504 | 27 | PASS |
| inventory_summary.csv | product_id | 504 | 504 | 17 | PASS |

All five exports match their source row counts and contain no missing or duplicate primary keys. The total of 13,969 exported rows describes the combined sizes of these files, not a count of distinct business events. Inventory summary uses the product master as its expected row population, rather than the 1,069 location-level inventory records.

The order export aggregates line quantities before joining them to header records; header totals are not copied into the order-line export. Category and subcategory display labels are filled with `Unclassified` when unavailable, while the identifiers remain null. The product-vendor join uses both product and vendor identifiers. Supplier reference prices and lead times describe the current master records, not necessarily the historical terms of each order.

[Preparation summary](reports/tables/04_preparation_summary.csv)

#### Financial control totals

| Measure | Stage 03 source baseline | Stage 04 export profile | Difference |
|:--|--:|--:|--:|
| TotalDue, all order statuses | $70,479,332.6383 | $70,479,332.6383 | $0.0000 |
| LineTotal, all order statuses | $63,791,994.8380 | $63,791,994.8380 | $0.0000 |

Both control totals match exactly at the source's four-decimal precision. This is consistent with the join-impact findings and provides a useful check against fan-out or omitted purchase lines. The independent per-key and quantity reconciliation was subsequently completed in stage 05. These totals count all order statuses and are neither actual payments nor completed-order spend.

#### Coverage and preparation decisions

| Metric | Result | Treatment |
|:--|--:|:--|
| Completed orders | 3,689 | Preserve order status for later filters |
| Orders without detail lines | 0 | All orders have at least one line |
| Missing estimated shipment dates | 0 | Retain the source's estimated-shipment meaning |
| Invalid shipment date sequences | 0 | Keep the estimated shipment interval separate from actual lead time |
| Unclassified purchase lines | 6,892 | Retain every line and display Unclassified |
| Invalid due date sequences | 7 | Flag the lines and leave planned due interval null |
| Purchase lines missing a current product-vendor pair | 0 | Retain current reference attributes without treating them as historical |
| Vendors without current product associations | 18 | Preserve in supplier master |
| Products without a subcategory | 209 | Preserve in product master |
| Products without current vendor associations | 239 | Preserve in product master |
| Inventory location records represented | 1,069 | Aggregate stock quantities by product |

All 16 profile results are provided in the CSV. The counts agree with the corresponding earlier quality and relationship reports where a baseline is available. The newly prepared fields preserve the distinction between estimated shipment dates, expected receipt dates and actual receipt outcomes.

#### Inventory coverage: zero versus missing stock

| Inventory observation | Products | Share of product master |
|:--|--:|--:|
| Recorded positive stock | 428 | 84.92% |
| Recorded zero stock | 4 | 0.79% |
| No inventory record | 72 | 14.29% |
| **Total** | **504** | **100.00%** |

![Inventory coverage showing positive stock, recorded zero stock and missing inventory records](assets/figures/04_inventory_coverage.png)

The aggregation keeps all 504 master products, with 432 having at least one inventory location record. Given the earlier check found no negative location quantities, the 432 covered products consist of 428 with positive recorded stock and four with zero recorded stock. This is a more useful distinction than filling all missing quantities with zero. The four zero-stock products account for 0.93% of the 432 covered products; they do not establish a historical stockout rate or the number of products experiencing an operational shortage.

For the other 72 products, stock quantity and estimated inventory value remain null, while the location count is zero and `has_inventory_record` is set to zero. The estimated inventory value uses recorded product stock multiplied by standard cost. This is a stock snapshot valuation, not a verified accounting balance. The location update timestamps describe the last updates of the individual source records, rather than a common historical snapshot date.

[Preparation profile](reports/tables/04_preparation_profile.csv)

#### Preparation outcome

The five exports passed the initial preparation checks. Stage 05 independently reconciles them to the source at the row and field level, in addition to the aggregate checks below.

### Source-to-export reconciliation and validation

The fifth stage independently validates the prepared CSV files against the original database. Instead of rerunning the stage 04 joins, the SQL query reads eight raw source tables. Python reconstructs the expected classifications, date features, grouped order quantities, supplier associations and inventory balances, then compares them to the existing exports. Neither the database nor the prepared files are modified.

#### Key and field reconciliation

| Dataset | Source rows | Matched keys | Compared fields per row | Compared field values | Mismatched values |
|:--|--:|--:|--:|--:|--:|
| purchase_orders.csv | 4,012 | 4,012 | 24 | 96,288 | 0 |
| purchase_order_lines.csv | 8,845 | 8,845 | 35 | 309,575 | 0 |
| suppliers.csv | 104 | 104 | 7 | 728 | 0 |
| products.csv | 504 | 504 | 27 | 13,608 | 0 |
| inventory_summary.csv | 504 | 504 | 17 | 8,568 | 0 |
| **Total** | **13,969** | **13,969** | | **428,767** | **0** |

All five datasets passed. No source keys are missing, no unexpected keys are present and neither the reconstructed records nor the prepared files contain missing or duplicate key rows. No columns are missing or additional, no malformed CSV issues were found and no field values differ. The discrepancy file contains its header only.

These field comparisons include the keys and nullable fields. The total row count is the sum of the five file sizes, not a count of unique business events. Reconciliation supports the consistency of the prepared data with the selected source and transformation rules, not the completeness of the underlying operational history.

[Reconciliation summary](reports/tables/05_reconciliation_summary.csv) · [Row differences](reports/tables/05_row_differences.csv)

#### Financial control totals

All 94 aggregate comparisons passed. Costs, order counts and quantities were checked for each order status as well as across all order statuses. Financial comparisons use decimal arithmetic at the recorded four-decimal precision.

| Measure | Source | Prepared | Difference |
|:--|--:|--:|--:|
| Purchase orders | 4,012 | 4,012 | 0 |
| Purchase lines | 8,845 | 8,845 | 0 |
| Subtotal / ordered line value | $63,791,994.8380 | $63,791,994.8380 | $0.0000 |
| Tax amount | $5,103,359.5740 | $5,103,359.5740 | $0.0000 |
| Freight | $1,583,978.2263 | $1,583,978.2263 | $0.0000 |
| Total due | $70,479,332.6383 | $70,479,332.6383 | $0.0000 |

| Order status | Orders | Lines | Ordered line value | Total due |
|:--|--:|--:|--:|--:|
| Pending | 225 | 477 | $3,505,773.4680 | $3,873,879.6844 |
| Approved | 12 | 57 | $2,164,338.9150 | $2,380,772.8065 |
| Rejected | 86 | 142 | $1,301,825.9205 | $1,438,517.6426 |
| Complete | 3,689 | 8,169 | $56,820,056.5345 | $62,786,162.5048 |
| **All statuses** | **4,012** | **8,845** | **\$63,791,994.8380** | **\$70,479,332.6383** |

Completed orders represent 91.95% of the recorded order count and 89.08% of the total due. Their ordered line value and header total are different measures because the latter includes tax and freight. Neither should be described as actual cash payments. Stage 06 reports completed orders and the wider order population separately.

[Control totals](reports/tables/05_control_totals.csv)

#### Quantity reconciliation and receipt outcomes

| Order status | Ordered | Received | Rejected units | Stocked units |
|:--|--:|--:|--:|--:|
| Pending | 125,801 | 124,537 | 1,510 | 123,027 |
| Approved | 96,255 | 95,965 | 0 | 95,965 |
| Rejected | 46,747 | 46,746 | 46,745 | 1 |
| Complete | 2,079,834 | 2,060,051 | 24,445 | 2,035,606 |
| **All statuses** | **2,348,637** | **2,327,299** | **72,700** | **2,254,599** |

The prepared orders and lines both reproduce these source quantity totals. Across all statuses, the recorded receipt quantity is 21,338 units below the ordered quantity. On completed orders, the difference is 19,783 units. These are aggregate item quantities as recorded in the source; they are not physical weights or volumes.

A useful finding is the difference between line-level rejection incidence (6.37% of lines in stage 02) and the received-unit rejection rate. The denominator for the latter is the summed received quantity, not the number of lines or orders.

| Measure | All order statuses | Completed orders |
|:--|--:|--:|
| Received units / ordered units | 99.09% | 99.05% |
| Rejected units / received units | 3.12% | 1.19% |
| Accepted units / received units | 96.88% | 98.81% |
| Accepted units / ordered units | 96.00% | 97.87% |

![Recorded rejection quantities and received-unit rejection rates by order status](assets/figures/05_rejection_by_order_status.png)

Only 86 orders have rejected status, but those orders account for 46,745 of the 72,700 rejected units (**64.30%**). In that group, almost every recorded received unit was rejected during inspection. Filtering by completed status reduces the observed received-unit rejection rate from 3.12% to 1.19%. This demonstrates why the order population must be defined before interpreting supplier-quality KPIs. It does not establish an independent measure of overall supplier performance or a causal explanation for the rejected order status.

[Control totals](reports/tables/05_control_totals.csv)

#### Inventory and master-data reconciliation

| Measure | Source | Prepared | Difference |
|:--|--:|--:|--:|
| Vendors | 104 | 104 | 0 |
| Products | 504 | 504 | 0 |
| Product-vendor associations (by supplier) | 460 | 460 | 0 |
| Product-vendor associations (by product) | 460 | 460 | 0 |
| Product-level inventory rows | 504 | 504 | 0 |
| Location-level inventory records represented | 1,069 | 1,069 | 0 |
| Products with inventory records | 432 | 432 | 0 |
| Recorded stock quantity | 335,974 | 335,974 | 0 |
| Estimated stock value at standard cost | $20,092,679.1712 | $20,092,679.1712 | $0.0000 |

The inventory quantity and estimated value reconcile at product level as well as in aggregate. The valuation includes recorded inventory quantities multiplied by the product's standard cost and excludes the 72 products without inventory records. The four products with recorded zero quantity contribute zero stock value rather than being classified as missing. Summing location records is necessary to reconcile the stock quantity, but aggregating the value does not establish an accounting balance or the amount of excess stock.

#### Cross-file integrity and business-rule checks

All 17 integrity checks passed with zero issues across 92,836 row-check evaluations. The same record may be evaluated by several rules.

| Check group | Checks | Result |
|:--|--:|:--|
| References between orders, lines, suppliers, products and inventory | 6 | 6 passed |
| Names, classification, header attributes and product attributes | 4 | 4 passed |
| Header and line quantity/financial identities | 5 | 5 passed |
| Missing-inventory and invalid-date handling | 2 | 2 passed |
| **Total** | **17** | **17 passed** |

All order lines link to their order, supplier and product. Vendor names, product attributes, status labels and dates agree across the relevant exports. The order-level aggregates match their line-level quantities and financial values. The checks also confirm that missing inventory is kept distinct from zero stock, and that all seven invalid due-date sequences retain their original dates while leaving the derived planned interval null.

[Integrity checks](reports/tables/05_integrity_checks.csv)

The five prepared datasets, 94 control totals and 17 cross-file checks are now reconciled against the selected source and rules. This completes the data foundation for procurement KPI analysis. The known source limitations remain relevant, including incomplete classification, planned rather than actual shipment information, and inventory available only as recorded stock balances.

### Procurement KPIs

Stage 06 uses the reconciled `purchase_orders.csv` and `purchase_order_lines.csv` exports to establish a purchasing baseline. The analysis keeps financial amounts at order-header grain and receipt quantities at order-line grain. It reports both the full recorded population and completed orders (status 4), with a separate breakdown for each of the four statuses. Amounts are aggregated with decimal arithmetic; rates divide summed quantities instead of averaging percentages across lines.

#### Overall purchasing performance

| Metric | All statuses | Completed orders |
|:--|--:|--:|
| Purchase orders | 4,012 | 3,689 |
| Purchase lines | 8,845 | 8,169 |
| Distinct suppliers with orders | 86 | 79 |
| Distinct purchased products | 265 | 211 |
| Order subtotal / ordered line value | $63,791,994.84 | $56,820,056.53 |
| Tax | $5,103,359.57 | $4,545,604.51 |
| Freight | $1,583,978.23 | $1,420,501.46 |
| Total due | $70,479,332.64 | $62,786,162.50 |
| Average order subtotal | $15,900.30 | $15,402.56 |
| Average order total due | $17,567.13 | $17,019.83 |
| Average lines per order | 2.20 | 2.21 |
| Share of all recorded orders | 100.00% | 91.95% |
| Share of all recorded total due | 100.00% | 89.08% |

![Completed-order procurement KPI scorecard](assets/figures/06_procurement_overview.png)

The complete-order population covers 79 of the 86 vendors with recorded purchasing activity and 211 of the 265 products appearing on purchase lines. Seven vendors and 54 products appear in purchase records but not in completed orders. This is a distinction between observed populations, not evidence that these vendors or products are inactive. Distinct supplier and product counts cannot be added across statuses because the same entity can appear in several groups.

[Procurement KPIs](reports/tables/06_procurement_kpis.csv) · [KPI definitions](reports/tables/06_kpi_definitions.csv)

#### Order status and financial exposure

| Status | Orders | Share of orders | Total due | Share of total due | Mean subtotal per order |
|:--|--:|--:|--:|--:|--:|
| Pending | 225 | 5.61% | $3,873,879.68 | 5.50% | $15,581.22 |
| Approved | 12 | 0.30% | $2,380,772.81 | 3.38% | $180,361.58 |
| Rejected | 86 | 2.14% | $1,438,517.64 | 2.04% | $15,137.51 |
| Complete | 3,689 | 91.95% | $62,786,162.50 | 89.08% | $15,402.56 |

![Share of recorded order count and total due by order status](assets/figures/06_order_status_mix.png)

The 12 approved orders stand out. They account for just 0.30% of order count but 3.38% of total due. Their mean subtotal is 11.71 times the completed-order mean, and they contain 4.75 lines per order compared with 2.21 for complete orders. The 237 pending and approved orders together represent $6.25M in recorded total due. These are useful groups for an order-level review; the status and amount fields alone do not establish unpaid liabilities, delays or the reasons for the higher order values.

[Order status KPIs](reports/tables/06_order_status_kpis.csv)

#### Purchase value, tax and freight

| Cost component | All-status amount | Share of all-status total due | Completed-order amount | Share of completed total due |
|:--|--:|--:|--:|--:|
| Ordered line value | $63.79M | 90.51% | $56.82M | 90.50% |
| Tax | $5.10M | 7.24% | $4.55M | 7.24% |
| Freight | $1.58M | 2.25% | $1.42M | 2.26% |
| **Total due** | **\$70.48M** | **100.00%** | **\$62.79M** | **100.00%** |

![Recorded order total split into subtotal, tax and freight](assets/figures/06_procurement_cost_breakdown.png)

The cost mix changes little between the two populations. On completed orders, tax and freight add approximately $5.97M to the subtotal, accounting for 9.50% of total due. Freight alone is $1.42M, which provides a useful baseline for later supplier and period comparisons. These shares do not measure transport efficiency or potential cost savings.

[Cost breakdown](reports/tables/06_cost_breakdown.csv)

#### Order value distribution

| Subtotal statistic | All statuses | Completed orders |
|:--|--:|--:|
| Minimum | $37.08 | $37.08 |
| 25th percentile | $389.66 | $395.96 |
| Median | $2,934.54 | $2,366.85 |
| Mean | $15,900.30 | $15,402.56 |
| 75th percentile | $28,199.33 | $28,072.28 |
| 90th percentile | $43,878.45 | $43,878.45 |
| Maximum | $997,680.00 | $152,581.28 |

The mean completed-order subtotal is about 6.51 times the median. Large purchases pull the average upward; the median is a better description of a typical order in this dataset. The largest recorded subtotal across all statuses is $997,680, much higher than the completed-order maximum. The distribution report also includes percentiles for total due. A high amount is a reason to investigate the order, not a reason to discard it or classify it as an error without additional evidence.

[Order value distribution](reports/tables/06_order_value_distribution.csv)

#### Receipt fulfillment and quality

| Measure | All statuses | Completed orders |
|:--|--:|--:|
| Ordered units | 2,348,637 | 2,079,834 |
| Received units | 2,327,299 | 2,060,051 |
| Net receipt shortfall | 21,338 | 19,783 |
| Rejected received units | 72,700 | 24,445 |
| Accepted (stocked) units | 2,254,599 | 2,035,606 |
| Receipt fulfillment (received / ordered) | 99.09% | 99.05% |
| Rejected units / received units | 3.12% | 1.19% |
| Accepted units / received units | 96.88% | 98.81% |
| Accepted units / ordered units | 96.00% | 97.87% |
| Lines with rejected units | 563 (6.37%) | 399 (4.88%) |
| Lines with a receipt shortfall | 380 (4.30%) | 355 (4.35%) |

![Recorded received and accepted ratios and received-unit rejection rate](assets/figures/06_receipt_performance.png)

Receiving nearly all ordered units does not mean that all of them were accepted. For completed orders, the gap between ordered and accepted quantities is 44,228 units: 19,783 not received in the recorded quantities and 24,445 rejected after receipt. The receipt fulfillment rate is 99.05%, while accepted quantity as a share of ordered quantity is 97.87%. These are volume-weighted ratios of recorded item quantities, not on-time delivery or a count of fully fulfilled orders.

The all-status rejection rate is 3.12% versus 1.19% for completed orders. Rejected-status orders contribute 46,745 of the 72,700 rejected units (64.30%), with 46,746 received units in that group. Completed-only analysis provides a useful operating baseline, but excluding rejected statuses would hide an important part of the quality picture. Future supplier comparisons should retain both scopes and account for received volume and small samples.

[Procurement KPIs](reports/tables/06_procurement_kpis.csv) · [Order status KPIs](reports/tables/06_order_status_kpis.csv)

#### KPI validation and outcome

The five exported stage 06 reports were reviewed against the reconciled baselines. All 85 applicable procurement control totals from stage 05 match at the recorded precision, and all 14 additive metrics reconcile across the four status groups to the all-status totals. The cost breakdown, ratio calculations, means and order-count fields in the distribution report also agree with the KPI tables. Percentiles are checked for consistency and ordering; their exact values cannot be independently recomputed from aggregate reports alone.

The KPI dictionary documents 30 measures, their grain, units and calculation definitions. Rates with a zero denominator are left undefined rather than set to zero; the overall completion rate is reported only for the full order population. Stage 07 uses this baseline to examine monthly and annual changes, with the partial boundary periods treated separately.

### Monthly and yearly procurement trends

Stage 07 groups the reconciled order headers by `order_date`. It retains the full 42-month calendar sequence from April 2011 through September 2014, including months with no recorded orders. Each population has 42 monthly rows and four annual rows. The order-date cohorts use the recorded status at the time of the extract, not the date when an order was completed or paid.

April 2011 and September 2014 are partial boundary months. The 40 remaining months are inside the observed date range; this does not certify complete operational history. Only 2012 and 2013 have full calendar-year windows. Monthly growth is calculated only when both the current and comparison months are complete and the denominator is nonzero. Annual growth between full years is available for 2013 versus 2012. A three-month trailing average uses three consecutive full calendar months, including zero-record months.

#### Recorded annual totals

| Year | Calendar coverage | All orders | All-status line value | Completed orders | Completed-order line value | Completed mean order value |
|:--|:--|--:|--:|--:|--:|--:|
| 2011 | Partial | 28 | $403,135.80 | 24 | $398,330.59 | $16,597.11 |
| 2012 | Full | 252 | $3,926,893.05 | 227 | $3,547,702.18 | $15,628.64 |
| 2013 | Full | 1,307 | $20,064,797.68 | 1,268 | $19,485,801.45 | $15,367.35 |
| 2014 | Partial | 2,425 | $39,397,168.31 | 2,170 | $33,388,222.32 | $15,386.28 |

Completed-order activity in 2014 accounts for 58.76% of the recorded completed-order line value across the entire dataset. Because the year ends in September, the 2014 annual total is not an ordinary full-year comparison.

| Completed-order change, 2013 versus 2012 | Result |
|:--|--:|
| Ordered line value | +449.25% |
| Order count | +458.59% |
| Ordered units | +465.77% |
| Average order subtotal | -1.67% |
| Order count effect | +$16,269,418.36 |
| Average order value effect | -$331,319.09 |
| **Net change in ordered line value** | **+$15,938,099.27** |

Purchasing growth between the two full years was driven primarily by order volume rather than a larger average order. The decomposition uses the previous period's average order value to measure the count effect, then the current order count to measure the average-value effect. The two effects add to the observed change; the interaction is assigned to the average-value effect. This is an arithmetic explanation, not a causal model or evidence of changes in unit prices.

[Yearly procurement](reports/tables/07_yearly_procurement.csv)

#### Matched calendar-month comparison

May through August are the four full calendar months shared by every observed year. Comparing those months avoids treating partial years as if they were full years.

| Year (May–August) | All orders | All-status line value | Completed orders | Completed-order line value | Completed-order YoY |
|:--|--:|--:|--:|--:|--:|
| 2011 | 0 | $0.00 | 0 | $0.00 | — |
| 2012 | 84 | $1,377,202.38 | 75 | $1,255,789.37 | — |
| 2013 | 420 | $6,282,721.38 | 400 | $5,993,895.16 | +377.30% |
| 2014 | 1,207 | $19,801,327.74 | 970 | $15,074,594.58 | +151.50% |

![Recorded annual totals and matched May–August comparison](assets/figures/07_yearly_procurement_comparison.png)

The 2014 matched-period completed value grew by $9.08M compared with 2013. Order count rose 142.50% and average order value rose 3.71%. The count effect accounts for $8.54M (94.06% of the increase), while the average-value effect contributes $0.54M. The increase is therefore predominantly associated with more orders. Growth from the zero-record May–August period in 2011 is undefined, not infinite or zero percent.

[Comparable years](reports/tables/07_comparable_years.csv)

#### Monthly activity and the August 2013 change

![Monthly recorded order value, count and three-month moving average](assets/figures/07_monthly_procurement_trends.png)

August 2013 marks the clearest increase in recorded purchasing activity. In the completed population, second-half 2013 value reached $17.90M, or 91.86% of that year's value, compared with $1.59M in the first half. The change is concentrated in an increase in activity rather than a steady rise throughout the period.

| Completed-order measure | July 2013 | August 2013 | MoM change |
|:--|--:|--:|--:|
| Order count | 11 | 328 | +2,881.82% |
| Ordered line value | $69,961.15 | $4,995,848.51 | +7,040.89% |
| Average order value | $6,360.10 | $15,231.25 | +139.48% |

The $4,925,887.35 increase comprises a $2,016,153.24 count effect and a $2,909,734.11 average-value effect under the baseline convention above. Both components matter in this particular month. The exceptionally large percentage growth also reflects the small July baseline. August 2013 is a useful candidate for a product- and supplier-level investigation; the aggregate data do not establish the business cause.

![Month-over-month and year-over-year growth in completed-order value](assets/figures/07_procurement_growth.png)

The growth plot uses a symmetric log scale outside the ±100% range so ordinary changes remain visible beside very large percentages. No plotted value is clipped or capped. Undefined comparisons remain blank. The largest completed-order YoY increase is July 2014 (+5,576.38%), also against a small July 2013 base.

[Monthly procurement](reports/tables/07_monthly_procurement.csv)

#### Order status near the end of the dataset

| Order month | All orders | Completed orders | All-status line value | Completed-order line value |
|:--|--:|--:|--:|--:|
| June 2014 | 378 | 372 | $6,700,780.14 | $5,626,919.03 |
| July 2014 | 432 | 254 | $6,824,989.46 | $3,971,261.65 |
| August 2014 | 48 | 0 | $743,151.66 | $0.00 |
| September 2014 (partial) | 1 | 0 | $1,020.00 | $0.00 |

The July 2014 order cohort contains 432 recorded orders, of which 254 (58.80%) are marked complete. August contains 48 recorded orders, but none are marked complete. This distinction prevents a zero completed-order value from being interpreted as no purchasing activity. The observed status mix and the sample's end date may affect interpretation; the available status fields do not establish when orders changed status or prove a decline in actual demand, a supply disruption, or delayed fulfillment.

#### Peak and low months

| Rank | Highest completed-order month | Line value | Orders |
|--:|:--|--:|--:|
| 1 | June 2014 | $5,626,919.03 | 372 |
| 2 | May 2014 | $5,476,413.90 | 344 |
| 3 | April 2014 | $5,002,762.19 | 333 |

![Highest and lowest completed-order values in full calendar months](assets/figures/07_peak_low_months.png)

These three months contribute 48.24% of the recorded 2014 completed-order subtotal. Across all statuses, July 2014 instead ranks first ($6.82M). Eleven full calendar months have no recorded orders across all statuses, and twelve full months have no completed orders. May, June and July 2011 are the first three of the tied zero-value months, not the only lowest months. Missing operational coverage cannot be ruled out from the order records.

[Peak and low months](reports/tables/07_peak_low_months.csv)

#### Calendar-month purchasing profile

![Average recorded completed-order subtotal by calendar month in 2012 and 2013](assets/figures/07_procurement_seasonality.png)

The calendar-month profile uses both full calendar years only, giving every month the same two-year coverage. August has the highest mean completed-order value (\$2.71M), followed by December (\$2.19M) and September (\$1.81M). July has the lowest mean (\$0.11M). However, August 2013 alone contributes 92.30% of the combined August value in 2012 and 2013. The sharp activity change and only two full years mean the pattern is descriptive rather than reliable evidence of recurring seasonality. It should not be used by itself for seasonal demand forecasting.

[Monthly seasonality](reports/tables/07_monthly_seasonality.csv)

#### Temporal aggregation validation

All 22 checks (11 additive metrics in each scope) reconcile the monthly and annual totals to stage 06, with no discrepancies. The annual and matched-month rollups, growth rates, change decomposition, moving averages, seasonality profile and ranked periods were also recalculated from the monthly reports. Monetary totals preserve source precision. Non-additive measures such as distinct supplier counts are independently calculated in each scope and period rather than summed from monthly totals; exact distinct counts cannot be verified from aggregate reports alone.

The temporal baseline is now ready for product and category purchasing analysis, where the composition of recorded purchasing activity can be examined.

[Trend validation](reports/tables/07_trend_validation.csv)


### Product and category spend analysis

This stage allocates the recorded value of purchase-order lines to products, categories and subcategories. The completed-order population is the main baseline. All-status results are retained separately so that the analysis can be reconciled to the source and compared with the completed-only population.

The analysis reads the prepared purchase-order lines rather than joining the raw supplier or inventory tables again. Spend is the sum of line totals, excluding tax and freight. Distinct orders and suppliers are calculated within each group; group-level distinct counts cannot be added to recover the overall count. Weighted unit price is ordered line value divided by ordered quantity for a single product.

#### Highest-value products

| Rank | Product | Recorded line value | Share of completed-order value |
|--:|:--|--:|--:|
| 1 | HL Crankarm | $3,152,757.30 | 5.55% |
| 2 | ML Mountain Pedal | $2,443,448.70 | 4.30% |
| 3 | ML Road Pedal | $2,151,297.23 | 3.79% |
| 4 | Rear Brakes | $2,050,153.88 | 3.61% |
| 5 | Front Brakes | $2,050,153.88 | 3.61% |
| 6 | HL Mountain Tire | $1,974,564.90 | 3.48% |
| 7 | ML Road Tire | $1,714,730.33 | 3.02% |
| 8 | HL Road Rim | $1,708,897.58 | 3.01% |
| 9 | HL Mountain Pedal | $1,662,922.80 | 2.93% |
| 10 | ML Mountain Tire | $1,659,007.35 | 2.92% |

HL Crankarm leads both order populations. Rear Brakes and Front Brakes have equal recorded line value; the rank uses product ID to break ties. HL Crankarm and HL Road Rim have no recorded product subcategory. Their purchases remain in the totals and rankings.

![Top products by recorded purchasing value](assets/figures/08_top_products_by_spend.png)

[Full product spend report](reports/tables/08_product_spend.csv)

#### Category and subcategory breakdown

| Category | All-status line value | Completed line value | Completed share | Completed products | Completed lines |
|:--|--:|--:|--:|--:|--:|
| Components | $26,742,023.18 | $24,493,090.44 | 43.11% | 19 | 1,095 |
| Unclassified | $22,309,565.40 | $20,619,435.64 | 36.29% | 182 | 6,418 |
| Accessories | $12,671,935.67 | $11,707,530.45 | 20.60% | 10 | 656 |
| Clothing | $2,068,470.60 | $0.00 | 0.00% | 0 | 0 |
| **Total** | **\$63,791,994.84** | **\$56,820,056.53** | **100.00%** | **211** | **8,169** |

Clothing appears in the all-status report but not in completed orders. Bikes does not appear in either purchased category population. Displayed amounts are rounded; the CSVs retain source precision. Unclassified products make up 78.57% of completed lines (6,418 of 8,169) and 36.29% of value, demonstrating why an inner category join would obscure a material part of procurement.

| Completed-order subcategory | Recorded line value | Share |
|:--|--:|--:|
| Unclassified | $20,619,435.64 | 36.29% |
| Pedals | $12,233,298.00 | 21.53% |
| Tires and Tubes | $11,707,530.45 | 20.60% |
| Saddles | $8,115,099.30 | 14.28% |
| Brakes | $4,100,307.75 | 7.22% |
| Chains | $44,385.39 | 0.08% |

![Recorded category and subcategory spend](assets/figures/08_category_spend.png)

[Category spend](reports/tables/08_category_spend.csv) · [Subcategory spend](reports/tables/08_subcategory_spend.csv)

#### Product spend concentration

Products are sorted by descending ordered line value. The cumulative share is calculated separately for each scope and the minimum number reaching at least 80% is selected from unrounded amounts.

| Metric | All statuses | Completed orders |
|:--|--:|--:|
| Purchased products | 265 | 211 |
| Top 1 share | 5.27% | 5.55% |
| Top 5 share | 20.40% | 20.85% |
| Top 10 share | 35.13% | 36.20% |
| Top 20 share | 61.02% | 62.99% |
| Products reaching at least 80% | 30 | 28 |
| Share of products reaching threshold | 11.32% | 13.27% |
| Cumulative spend immediately before threshold | 79.30% (29 products) | 78.36% (27 products) |
| Cumulative spend at threshold | 80.68% | 80.29% |

A small share of purchased products accounts for most recorded purchase value. The 28 highest-value completed-order products are a practical starting point for price and supplier reviews, but spend concentration alone does not establish supply dependency or inventory risk. Those questions require additional supplier and stock measures.

![Cumulative product purchasing value](assets/figures/08_product_spend_pareto.png)

[Spend concentration](reports/tables/08_spend_concentration.csv)

#### Quantity versus purchasing value

HL Crankarm has 67,100 recorded ordered units and ranks first by both quantity and value. Decal 1 and Decal 2 each have 56,250 ordered units, but only $11,812.50 in recorded line value each (spend ranks 78 and 79). Quantity rankings therefore tell a different story from value rankings. Recorded quantities are not standardized physical volumes; products may have different units of measure.

![Quantity ranking compared with value ranking](assets/figures/08_product_quantity_vs_value.png)

#### Product mix around the August 2013 activity change

The temporal analysis identified a sharp change in purchasing activity between July and August 2013. This stage uses an outer join on product and category keys to preserve groups purchased in only one month. The completed-order line value increased from $69,961.1535 to $4,995,848.5080, a difference of $4,925,887.3545.

| Category | July value | August value | Net change | Contribution |
|:--|--:|--:|--:|--:|
| Unclassified | $35,316.93 | $1,992,457.91 | $1,957,140.98 | 39.73% |
| Components | $34,644.23 | $1,978,998.00 | $1,944,353.78 | 39.47% |
| Accessories | $0.00 | $1,024,392.60 | $1,024,392.60 | 20.80% |
| **Total** | **\$69,961.15** | **\$4,995,848.51** | **\$4,925,887.35** | **100.00%** |

Accessories has no completed-order baseline in July, so its growth rate is undefined rather than zero. All three groups have positive net changes. The largest product-level increase is HL Crankarm ($337,265.78). None of the 202 products observed in either month shows a negative net line-value change.

| Product comparison group | Products (completed scope) | July value | August value | Net change | Share of net change |
|:--|--:|--:|--:|--:|--:|
| August only | 185 | $0.00 | $4,626,897.59 | $4,626,897.59 | 93.93% |
| Both months | 17 | $69,961.15 | $368,950.92 | $298,989.77 | 6.07% |
| July only | 0 | $0.00 | $0.00 | $0.00 | 0.00% |

For the 17 shared products, using each product's July weighted unit value, the quantity effect sums to $298,250.5680 and the unit-value effect to $739.2000. Their sum reconciles exactly to the $298,989.7680 shared-product change. The unit-value effect includes changes in the mix of purchase lines and suppliers; it is not a pure price or causal effect. The 185 August-only products are new to this two-month completed-order comparison, not necessarily newly introduced products.

All statuses show a similar pattern: 183 August-only products contribute $4,666,414.3365 (92.28%) of the $5,056,969.3650 net change. The 19 shared products contribute $390,555.0285 (7.72%). Product composition and higher ordered quantities explain the arithmetic change; the underlying demand or operating decisions cannot be determined from these aggregates alone.

![July to August 2013 product and category changes](assets/figures/08_august_2013_spend_change.png)

[Product change](reports/tables/08_product_spend_change.csv) · [Category change](reports/tables/08_category_spend_change.csv)

#### Spend validation and outcome

All 106 controls pass. The product, category and subcategory reports independently reconcile to the stage 06 ordered value, line count and four recorded quantity totals, and both monthly change reports reconcile to the July and August stage 07 controls. The all-status unclassified group also matches the stage 03 source-level join coverage exactly.

The exported group totals, hierarchy rollups, rankings, weighted rates, cumulative shares, 80% thresholds, monthly changes and quantity/unit-value effects were independently recalculated from the reports. The source-derived distinct order and supplier counts pass the script checks; distinct counts cannot be reconstructed fully from grouped reports without the underlying line data.

The purchasing baseline is ready for supplier performance analysis, where financial exposure can be compared with receipt fulfillment and quality outcomes.

[Spend validation](reports/tables/08_spend_validation.csv)


### Supplier performance analysis

This stage moves from product purchasing patterns to the suppliers associated with those purchases. It combines the prepared order, order-line and supplier-master datasets without repeating header values at line grain. Financial measures are summed once per order or line at the appropriate level; receipt and rejection rates are calculated from the summed quantities rather than from an average of line-level percentages.

The analysis preserves all 104 supplier-master records in both the all-status and completed-order reports, even when a supplier has no purchases in the relevant scope. The completed-order population is used for operational comparisons; status counts are available separately. Supplier master flags and product counts are recorded attributes, not reconstructed historical values.

#### Supplier activity coverage

| Supplier activity group | Suppliers | Share of master | All orders | All-status line value | Completed line value |
|:--|--:|--:|--:|--:|--:|
| Completed order activity | 79 | 75.96% | 4,000 | $61,627,655.92 | $56,820,056.53 |
| Other statuses only | 7 | 6.73% | 12 | $2,164,338.92 | $0.00 |
| No recorded orders | 18 | 17.31% | 0 | $0.00 | $0.00 |
| **Total** | **104** | **100.00%** | **4,012** | **\$63,791,994.84** | **\$56,820,056.53** |

The seven suppliers with no completed orders account for all 12 approved orders (and all $2.16M of approved-order line value) in the source. Integrated Sport Products alone accounts for $1,078,941.60 across four approved orders. Their recorded status warrants a separate review, but it does not establish a quality issue, a payment or an actual outstanding liability. The 18 suppliers without recorded orders are not necessarily inactive in every business process.

![Supplier activity coverage](assets/figures/09_supplier_activity_coverage.png)

[Supplier coverage report](reports/tables/09_supplier_coverage.csv) · [Supplier order status](reports/tables/09_supplier_order_status.csv)

#### Highest-value purchasing suppliers

| Rank | Supplier | Completed line value | Spend share | Completed orders | Completion rate |
|--:|:--|--:|--:|--:|--:|
| 1 | Superior Bicycles | $4,100,307.75 | 7.22% | 45 | 90.00% |
| 2 | Professional Athletic Consultants | $2,931,505.50 | 5.16% | 47 | 94.00% |
| 3 | Chicago City Saddles | $2,831,442.08 | 4.98% | 47 | 92.16% |
| 4 | Jackson Authority | $2,317,871.33 | 4.08% | 47 | 92.16% |
| 5 | Vision Cycles, Inc. | $2,315,809.65 | 4.08% | 46 | 92.00% |
| 6 | Sport Fan Co. | $2,196,919.73 | 3.87% | 46 | 92.00% |
| 7 | Proseware, Inc. | $2,104,664.10 | 3.70% | 46 | 90.20% |
| 8 | Greenwood Athletic Company | $2,018,408.70 | 3.55% | 46 | 90.20% |
| 9 | Crowley Sport | $2,018,408.70 | 3.55% | 46 | 90.20% |
| 10 | Mitchell Sports | $1,974,530.25 | 3.48% | 45 | 90.00% |

Superior Bicycles leads the recorded completed-order purchasing value with $4.10M (7.22%). The ten largest suppliers together contribute $24,809,867.7750 (43.66%) of completed-order line value. The all-status top ten account for $27,149,331.8250 (42.56%). The equally valued Greenwood Athletic Company and Crowley Sport are ordered by supplier ID. These figures represent monetary exposure, not supplier dependency at product level.

![Top suppliers by recorded purchasing value](assets/figures/09_top_suppliers_by_spend.png)

[Supplier performance report](reports/tables/09_supplier_performance.csv)

#### Order status and completion

Completion rates divide completed orders by **all recorded orders for the same supplier**. Among the ten highest-value completed-order suppliers, the range is 90% to 94%. Professional Athletic Consultants records 47 completed orders out of 50; Superior Bicycles records 45 out of 50. Status composition is descriptive, not a reconstruction of order status transitions. Rejected order status is also distinct from the rejected quantity among received units.

![Supplier order status composition](assets/figures/09_supplier_order_status_mix.png)

#### Relative receipt and quality benchmarking

The completed-order portfolio has a receipt fulfillment rate of 99.0488% (received / ordered) and a received-unit rejection rate of 1.1866% (rejected / received). Supplier metrics use the same denominators. The review requires at least 10 completed orders and 1,000 recorded received units, a transparent screening rule rather than a statistical guarantee or contractual target. Flags compare exact ratios before rounding displayed values. A high rejection rate, a low receipt rate, or both can trigger a review; no composite score is assigned.

| Supplier | Receipt fulfillment | Unit rejection | Review group |
|:--|--:|--:|:--|
| Superior Bicycles | 98.90% | 1.23% | Both benchmarks |
| Professional Athletic Consultants | 99.31% | 0.96% | Meets both |
| Chicago City Saddles | 99.32% | 0.66% | Meets both |
| Jackson Authority | 99.14% | 1.20% | Quality benchmark |
| Vision Cycles, Inc. | 99.28% | 1.41% | Quality benchmark |
| Sport Fan Co. | 99.25% | 1.23% | Quality benchmark |
| Proseware, Inc. | 99.26% | 1.36% | Quality benchmark |
| Greenwood Athletic Company | 98.92% | 1.15% | Receipt benchmark |
| Crowley Sport | 99.09% | 1.42% | Quality benchmark |
| Mitchell Sports | 99.28% | 1.39% | Quality benchmark |

Eight of the ten largest suppliers have at least one relative flag, accounting for $19.05M in completed-order line value. Superior Bicycles merits a closer review because of the recorded $4.10M exposure, 545-unit receipt shortfall and 603 rejected units. Professional Athletic Consultants and Chicago City Saddles meet both relative benchmarks despite their high purchasing values.

![Receipt and rejection rates for the ten highest-value suppliers](assets/figures/09_supplier_receipt_quality.png)

#### Review groups and financial exposure

| Review group | Suppliers | Completed line value | Share of completed value | Rejected units |
|:--|--:|--:|--:|--:|
| Meets both benchmarks | 13 | $14,379,868.00 | 25.31% | 4,964 |
| Quality benchmark only | 11 | $19,812,200.10 | 34.87% | 8,300 |
| Receipt benchmark only | 7 | $7,798,016.63 | 13.72% | 4,266 |
| Both benchmarks | 20 | $14,389,230.14 | 25.32% | 6,915 |
| Insufficient volume | 28 | $440,741.68 | 0.78% | 0 |
| **Total** | **79** | **$56,820,056.53** | **100.00%** | **24,445** |

Fifty-one suppliers meet the review volume requirements, representing 99.22% of completed-order value. Of those, 38 have at least one relative flag and 13 meet both benchmarks. The 38 flagged suppliers account for $41,999,446.8600 (73.92% of completed-order value) and 19,481 rejected units (79.69% of completed-order rejected units). This is the recorded purchase value associated with those suppliers, not an estimate of loss or savings. The quality-specific flag covers 31 suppliers (11 quality-only and 20 both), $34.20M of completed value and 15,215 rejected units. The receipt-specific flag covers 27 suppliers, with overlap between the flag categories.

The 28 suppliers below the review volume thresholds have zero recorded rejected units and represent only 0.78% of completed-order value. They are retained without assigning a favorable quality flag, because a zero observed rejection count is not evidence of perfect future quality.

![Financial exposure versus received-unit rejection rate](assets/figures/09_supplier_spend_vs_rejection.png)

[Supplier review report](reports/tables/09_supplier_review.csv)

#### Rate versus incident volume

Rate-based screening and absolute rejected quantities answer different questions. Among eligible suppliers, Sport Playground records the highest received-unit rejection rate (1.9767%, 492 of 24,890 received units). SUPERSALES INC. records the highest absolute rejected quantity (1,061 of 111,193 received units) despite a rejection rate of 0.9542%, below the portfolio rate. Vision Cycles, Inc. has 849 rejected units and a 1.4135% rejection rate while ranking fifth by completed-order purchasing value.

These differences suggest examining both product mix and the quantities or monetary values associated with rejected material before prioritizing corrective actions. The available records do not distinguish root causes, actual return amounts, supplier credits or product-specific contractual tolerances.

#### Supplier validation and outcome

All 142 validation checks pass. The supplier-level totals reconcile to stage 06, status-level totals reconcile to the corresponding order-status KPI report, and the script compares product keys and six additive product metrics with stage 08. The supplier-status rollups reconcile to both supplier scopes, while the activity groups and review population preserve the expected counts and amounts. The exported totals, rates, flags, rankings and supplier-status relationships were independently recalculated from the reports. Product-level and distinct-product checks reported by the script depend on the underlying prepared lines, which cannot be reconstructed fully from supplier aggregates alone.

The supplier reports provide a reliable descriptive baseline for a more detailed quality and rejection analysis.

[Supplier validation](reports/tables/09_supplier_validation.csv)


### Supplier quality and rejection analysis

The previous stage compares supplier-wide receipt and rejection rates. This stage investigates the affected material itself: how much was rejected, how frequently orders were affected, how much the rejected material was worth at the recorded purchase-line price, and whether the same product has different recorded quality outcomes across suppliers. All-status and completed-order populations remain separate.

#### Rejection volume, incidence and estimated value

| Metric | All statuses | Completed orders |
|:--|--:|--:|
| Recorded orders | 4,012 | 3,689 |
| Purchase lines | 8,845 | 8,169 |
| Received quantity | 2,327,299 | 2,060,051 |
| Rejected quantity | 72,700 | 24,445 |
| Received-unit rejection rate | 3.1238% | 1.1866% |
| Lines with rejected material | 563 | 399 |
| Rejection line rate | 6.37% | 4.88% |
| Orders with rejected material | 507 | 399 |
| Rejection order rate | 12.64% | 10.82% |
| Estimated rejected value | $2,028,853.11 | $685,702.20 |
| Rejected value / ordered line value | 3.18% | 1.21% |
| Rejected value / estimated received value | 3.21% | 1.22% |

Estimated rejected value is calculated at purchase-line grain as `RejectedQty × UnitPrice`, then summed. The same calculation with received and stocked quantities provides an exact valuation reconciliation: estimated received value equals estimated stocked value plus estimated rejected value. The amounts exclude tax and freight. They measure recorded material value, not net losses, returns, refunds, replacement costs or actual supplier credits.

The completed orders contain 399 affected orders (10.82%) even though only 1.19% of received units are rejected. This difference is important when assessing operational workload: a small unit-level rejection rate does not mean only a small fraction of orders is affected.

| Current order status | Rejected units | Estimated rejected value | Share of all rejected units | Share of all estimated rejected value |
|:--|--:|--:|--:|--:|
| Complete | 24,445 | $685,702.20 | 33.62% | 33.80% |
| Rejected | 46,745 | $1,301,711.87 | 64.30% | 64.16% |
| Pending | 1,510 | $41,439.05 | 2.08% | 2.04% |
| Approved | 0 | $0.00 | 0.00% | 0.00% |

Rejected-status orders alone contribute 64.16% of recorded estimated rejected value. Their receipt outcomes differ considerably from those of completed orders, so a single all-status quality rate is not a suitable operational baseline. Order status describes the recorded order state, not the cause or timing of material rejection. Amounts are rounded independently for display.

![Rejection quantity and value by order status](assets/figures/10_rejection_by_status.png)

[Quality summary](reports/tables/10_quality_summary.csv)

#### Supplier rejection rankings

| Supplier | Rejected units | Received-unit rejection rate | Estimated rejected value |
|:--|--:|--:|--:|
| Superior Bicycles | 603 | 1.23% | $49,949.20 |
| Inline Accessories | 492 | 1.89% | $30,990.83 |
| Victory Bikes | 739 | 1.01% | $28,516.98 |
| Vista Road Bikes | 822 | 1.60% | $27,929.92 |
| Vision Cycles, Inc. | 849 | 1.41% | $27,777.05 |

Superior Bicycles accounts for 7.28% of the completed-order estimated rejected value, the largest supplier contribution. Its entire rejected value is associated with Front Brakes and Rear Brakes. SUPERSALES INC. leads the quantity ranking at 1,061 rejected units but has only $222.81 of estimated rejected value. Sport Playground records the highest rejection rate among volume-eligible suppliers (1.9767%), with 492 rejected units and an estimated value of $5,320.98.

A supplier can have a relatively low rate but costly rejected material, or a substantial number of inexpensive rejected units. Quantity, rate and estimated value should therefore be reviewed together. Of the 79 suppliers observed in completed orders, 49 record a positive rejected quantity.

![Supplier rankings by rejected quantity and estimated value](assets/figures/10_supplier_rejection_ranking.png)

[Supplier quality report](reports/tables/10_supplier_quality.csv)

#### Product rejection rankings

| Product | Rejected units | Received-unit rejection rate | Estimated rejected value |
|:--|--:|--:|--:|
| LL Mountain Tire | 984 | 2.21% | $31,987.87 |
| HL Mountain Pedal | 492 | 1.89% | $30,990.83 |
| HL Crankarm | 628 | 0.94% | $29,171.56 |
| LL Mountain Pedal | 902 | 1.81% | $28,403.53 |
| LL Road Pedal | 902 | 2.06% | $28,403.53 |

LL Mountain Tire ranks first by both rejected quantity and estimated rejected value. HL Crankarm, the largest purchased product by value in stage 08, has a below-portfolio rejection rate but still ranks third by estimated rejected value. Metal Sheet 1 has the highest rejection rate among volume-eligible products (3.45%, 247 of 7,150 received units), but its estimated rejected value is only $2,188.91. Sixty-five of 211 purchased products record any rejected quantity.

These results point to different review priorities for product-specific quality and financial exposure. The individual quantities reflect source units of measure and are not standardized physical volumes across products. Equal ranking amounts are ordered by identifier.

![Product rankings by rejected quantity and estimated value](assets/figures/10_product_rejection_ranking.png)

[Product quality report](reports/tables/10_product_quality.csv)

#### Same-product supplier comparisons

Supplier-wide rates can conceal differences in the purchased product mix. The peer comparison calculates each observed supplier–product pair's rejection rate and compares it with the pooled rate for all other recorded suppliers of that same product within the same order scope. Both the pair and the pooled peers must have at least 10 orders and 1,000 received units. The signed difference is expressed in percentage points; a positive exact difference is a descriptive review flag rather than a statistical test.

| Supplier | Product | Pair rate | Other suppliers' rate | Gap | Estimated rejected value |
|:--|:--|--:|--:|--:|--:|
| Chicago City Saddles | HL Road Seat/Saddle | 3.14% | 0.00% | +3.14 pp | $13,428.16 |
| Victory Bikes | HL Road Tire | 2.29% | 0.14% | +2.15 pp | $17,818.40 |
| American Bikes | HL Road Rim | 1.92% | 0.00% | +1.92 pp | $18,246.31 |
| West Junction Cycles | HL Crankarm | 1.93% | 0.33% | +1.60 pp | $22,838.89 |
| Victory Bikes | Touring Tire | 1.52% | 0.00% | +1.52 pp | $10,345.91 |

Chicago City Saddles met both supplier-wide benchmarks in stage 09, with a rejection rate of 0.6599%. Its HL Road Seat/Saddle purchases, however, record 328 rejected units out of 10,450 received, while the other recorded suppliers have zero rejected units out of 20,900 received. That is a 3.14 percentage-point gap. This is a more specific quality review opportunity than treating the entire supplier as underperforming.

| Peer comparison coverage | Pairs | Rejected quantity | Estimated rejected value |
|:--|--:|--:|--:|
| Eligible, above peer rejection rate | 41 | 11,297 | $342,007.24 |
| Eligible, at or below peer rejection rate | 45 | 6,772 | $192,987.17 |
| No eligible peer comparison | 320 | 6,376 | $150,707.79 |
| **Total** | **406** | **24,445** | **$685,702.20** |

The 41 positive-gap pairs account for almost half (49.88%) of estimated rejected value. The 320 non-eligible pairs must not be interpreted as meeting a quality benchmark. Of the 406 completed-order pairs, 59 have no other recorded completed-order supplier for that product. For example, Inline Accessories–HL Mountain Pedal accounts for $30,990.83 in estimated rejected value but has no observed peer within this scope. The absence of observed peers does not establish that alternative qualified suppliers are unavailable.

![Supplier–product value rankings and peer rejection gaps](assets/figures/10_supplier_product_quality.png)

[Supplier–product quality report](reports/tables/10_supplier_product_quality.csv)

#### Monthly quality trends

Quality outcomes are grouped by order date, not by actual receipt or rejection date. The time series retains the same 42-month calendar and partial-month flags established in stage 07. The three-month weighted rate sums rejected and received quantities over consecutive full calendar months before taking their ratio; months without received units have undefined monthly rates, not zero rejection rates.

| Observation | Month | Rejection rate | Rejected quantity | Estimated rejected value |
|:--|:--|--:|--:|--:|
| Highest all-status monthly rate | September 2012 | 36.62% | 2,282 | $50,061.10 |
| Highest completed-order monthly rate | February 2013 | 2.68% | 91 | $1,982.01 |
| Highest completed-order monthly rejected value | August 2013 | 1.22% | 2,271 | $71,646.91 |
| Highest completed-order monthly rejected quantity | June 2014 | 1.20% | 2,442 | $60,931.58 |

From August 2013 through July 2014, the monthly completed-order rejection rates remain between 1.0574% and 1.3245%, yet this period contributes approximately 90.00% of the completed-order estimated rejected value. The sharp increase in purchasing activity identified in stage 07 helps explain why the financial value of rejected goods grew even when unit rejection rates remained comparatively stable. These are descriptive order cohorts; product mix, prices and recorded statuses may change across periods.

![Monthly rejection rates and estimated rejected value](assets/figures/10_monthly_rejection_trends.png)

[Monthly quality report](reports/tables/10_monthly_quality.csv)

#### Pareto analysis of rejected material

The concentration analysis ranks observed suppliers, products and supplier–product pairs independently by rejected quantity and estimated rejected value. The minimum groups reaching 80% are identified using exact cumulative values, including zero-rejection groups in the observed-population denominator.

| Grain | Observed groups | Groups reaching 80% of rejected quantity | Quantity group share | Groups reaching 80% of estimated rejected value | Value group share |
|:--|--:|--:|--:|--:|--:|
| Suppliers | 79 | 29 | 36.71% | 23 | 29.11% |
| Products | 211 | 33 | 15.64% | 25 | 11.85% |
| Supplier–product pairs | 406 | 51 | 12.56% | 39 | 9.61% |

In completed orders, 25 of 211 products reach 81.45% of estimated rejected value; 39 of 406 pairs reach 81.25%. At the supplier level, 23 of 79 suppliers reach 81.63%. The pair-level analysis is therefore a focused starting point for investigating the most economically significant recorded quality incidents. This is a concentration finding, not a forecast of savings from corrective actions.

![Rejection concentration by analytical grain](assets/figures/10_rejection_pareto.png)

[Rejection concentration report](reports/tables/10_rejection_concentration.csv)

#### Quality validation and outcome

All **284 of 284** stage 10 controls pass. The analysis checks the stage 06 procurement and order-status totals, the stage 07 monthly baseline, stage 08 product detail and stage 09 supplier detail. Supplier–product amounts reconcile to their parent grains; additive quantities and estimated values reconcile across scopes. The seven output reports include 165 observed supplier-scope records, 476 product-scope records, 866 observed pair-scope records and 84 monthly records. Unique order counts must not be added across product or pair groups because an order can contain multiple products.

The exported summary, rollups, rates, peer calculations, rank order, concentration thresholds and rolling rates were also checked independently against the preceding CSV reports and each other. These report-level checks do not replace the original row-level validation performed when the prepared purchase lines were generated. No actual receipt timestamps, quality inspection reasons or supplier-credit records are available to establish root cause, delivery timing or realized loss.

[Quality validation](reports/tables/10_quality_validation.csv)

### Lead time and delivery interval analysis

The timing analysis distinguishes purchase-order scheduling from observed delivery performance. The source supplies an order date, an estimated shipment date, an expected receipt date and a supplier–product reference average lead time. There is no reliable actual receipt timestamp for each order line, so these measures are not on-time delivery or actual lead-time KPIs.

#### Metric definitions and observation grain

| Metric | Calculation | Grain |
|:--|:--|:--|
| Order to estimated shipment | Estimated shipment date − order date | One observation per purchase order |
| Order to expected receipt | Due date − order date | One observation per purchase line |
| Estimated shipment to due date | Due date − estimated shipment date | One observation per line with both order-to-date intervals valid |
| Reference average lead time | Recorded supplier–product `AverageLeadTime` | One observation per distinct observed pair |
| Planned-reference gap | Planned order-to-due interval − recorded reference lead time | One comparable purchase line |

All intervals are calendar days. Missing dates and negative order-to-date intervals are excluded from the relevant timing statistics, not replaced with zero. A negative shipment-to-due interval, if the two underlying order-to-date intervals are valid, is retained and flagged as a scheduling inconsistency. Reference values must be positive and linked to the recorded supplier–product pair.

#### Planned intervals and their variability

| Population and metric | Valid / observed | Mean (days) | Median | P90 | Min–max | Sample SD |
|:--|--:|--:|--:|--:|:--|--:|
| All statuses: order to estimated shipment | 4,012 / 4,012 | 9.05 | 9 | 9 | 9–25 | 0.87 |
| All statuses: order to expected receipt | 8,838 / 8,845 | 14.15 | 14 | 14 | 14–223 | 3.23 |
| All statuses: estimated shipment to due date | 8,838 / 8,845 | 5.06 | 5 | 5 | 5–198 | 2.63 |
| Completed: order to estimated shipment | 3,689 / 3,689 | 9.00 | 9 | 9 | 9–9 | 0.00 |
| Completed: order to expected receipt | 8,169 / 8,169 | 14.00 | 14 | 14 | 14–14 | 0.00 |
| Completed: estimated shipment to due date | 8,169 / 8,169 | 5.00 | 5 | 5 | 5–5 | 0.00 |

![Exact-day scheduling distributions](assets/figures/11_interval_distributions.png)

The zero standard deviations in the completed population reflect identical recorded planned intervals, not guaranteed supplier reliability. The all-status population contains 4,000 nine-day shipment schedules (99.70%) and 12 schedules of 25 days (all approved orders). Of the 8,838 valid expected-receipt intervals, 8,788 (99.43%) equal 14 days. The remaining 50 belong to approved orders: 42 at 30 days, six at 74 days, one at 141 days and one at 223 days. Unusual positive intervals are retained rather than declared errors solely because they are large.

[Lead-time summary](reports/tables/11_lead_time_summary.csv) · [Exact-day distributions](reports/tables/11_lead_time_distribution.csv)

#### Supplier timing comparison

The ten highest-value suppliers meeting the minimum of ten valid observations for both intervals are displayed below. All 79 completed-order suppliers meet that rule, and they all have a median and P90 of nine days to estimated shipment and 14 days to expected receipt. The P90 is the 90th percentile; the coincident median and P90 markers reflect equality in the underlying records.

![Supplier timing](assets/figures/11_supplier_timing.png)

The planned timing fields cannot distinguish actual delivery reliability among suppliers in this population. The receipt and quality differences identified in stages 09 and 10 therefore remain separate from timing performance.

[Supplier lead-time report](reports/tables/11_supplier_lead_time.csv)

#### Planned receipt versus supplier–product reference

The 406 distinct pairs observed in completed orders have recorded reference values of 15–19 days (pair-weighted mean 16.94, median 17). All their planned receipt intervals equal 14 days. The signed difference is therefore negative on every one of the 8,169 comparable lines, averaging −2.99 days with a median of −3 days.

| Reference (days) | Observed pairs | Comparable lines | Planned minus reference | Share of valid lines |
|--:|--:|--:|--:|--:|
| 15 | 82 | 1,858 | −1 | 22.74% |
| 16 | 88 | 1,413 | −2 | 17.30% |
| 17 | 109 | 1,986 | −3 | 24.31% |
| 18 | 26 | 780 | −4 | 9.55% |
| 19 | 101 | 2,132 | −5 | 26.10% |
| **Total** | **406** | **8,169** | | **100.00%** |

![Reference lead-time alignment](assets/figures/11_reference_lead_time.png)

The largest gap group (−5 days) accounts for $20.83M in completed ordered line value (36.66%). Of all completed pairs, 343 have at least ten comparable lines and 63 have fewer. The volume threshold is a descriptive review rule, not a significance test. Reference values are counted once at pair grain; signed gaps are weighted by purchase-line frequency. These differences justify reviewing planning assumptions and the effective dates of master-data references, not claiming late deliveries. The reference values were not necessarily in effect when the historical orders were placed.

[Supplier–product lead time](reports/tables/11_supplier_product_lead_time.csv)

#### Monthly order cohorts

![Monthly planned timing](assets/figures/11_monthly_timing.png)

There are 42 calendar months from April 2011 to September 2014, including two partial boundary months. The 29 months with completed orders show the same median and P90 intervals: nine and 14 days. Months without valid observations remain gaps rather than zero-day intervals. The final partial month, September 2014, has just one approved order and two valid lines: 25 days to estimated shipment and 30 days to expected receipt. Its difference from earlier monthly medians does not establish a deterioration in delivery service.

[Monthly lead-time report](reports/tables/11_monthly_lead_time.csv)

#### Scheduling exceptions

All seven invalid expected-receipt dates occur in approved orders (status 2), representing 0.08% of all 8,845 lines and 12.28% of the 57 approved lines. They are concentrated in two orders:

| Order ID | Supplier | Invalid lines | Raw order-to-due interval |
|--:|:--|--:|--:|
| 4003 | Integrated Sport Products | 1 | −162 days |
| 4006 | International Trek Center | 6 | −7 days |

There are no missing estimated shipment or expected receipt dates, negative order-to-ship intervals, or missing/invalid lead-time references. No negative shipment-to-due intervals occur among lines with both valid order-to-date intervals. The seven invalid lines are excluded from planned due, shipment-to-due and reference-gap calculations, but their recorded financial amounts and order membership are preserved.

![Scheduling exception review](assets/figures/11_scheduling_exceptions.png)

[Exception details](reports/tables/11_lead_time_exceptions.csv)

#### Timing validation and outcome

All **451 of 451** stage 11 controls pass. The analysis checks prepared interval calculations, source keys and attributes, stage 04 coverage, stage 06 population totals, stage 07 monthly counts, and stage 09 and 10 supplier/pair baselines. It reconciles valid and excluded observation counts, exact-day frequencies and additive interval statistics without summing medians or repeating header observations at line grain.

The supplied exports were also independently checked at report level: exact-day frequencies reproduce the summary means, medians, standard deviations, percentiles and sign counts; supplier and monthly rollups match summary totals; supplier and pair keys, counts and amounts match their earlier-stage reports; exception date arithmetic matches the recorded dates. This review does not rerun the source SQL or the prepared row-level data. The absence of actual delivery timestamps rules out calculating actual lead time, on-time delivery, delivery delays or lead-time variability for safety-stock models from these planned dates.

[Lead-time validation](reports/tables/11_lead_time_validation.csv)

### Inventory coverage and stock availability

Stage 12 extends the reconciled product and inventory summaries with two read-only location extracts: 1,069 product-location records and the full 14-location master. The analysis retains all 504 master products and aggregates stock across locations before comparing it with product-level thresholds. Quantity and estimated value can be summed across locations, but distinct product counts cannot.

#### Stock coverage and recorded threshold states

| Metric | Recorded result |
|:--|--:|
| Product master | 504 |
| Products with inventory records | 432 (85.71%) |
| Positive recorded stock | 428 |
| Recorded zero stock | 4 |
| No inventory record | 72 (14.29%) |
| Recorded quantity (pooled units) | 335,974 |
| Estimated value at current standard cost | $20,092,679.17 |
| Below safety stock | 69 (15.97% of covered products) |
| Below reorder point | 7 (1.62% of covered products) |
| At or above both thresholds | 363 (84.03% of covered products) |

Threshold flags use strict less-than comparisons. For this population, every below-reorder product is also below safety stock. The flags therefore must not be added together. The mutually exclusive states below give recorded zero precedence; the below-both state contains only positive-stock products.

| Exclusive state | Products |
|:--|--:|
| At or above both | 363 |
| Below safety only | 62 |
| Below reorder only | 0 |
| Below both (positive stock) | 3 |
| Recorded zero | 4 |
| No inventory record | 72 |
| **Total** | **504** |

One product, Touring-1000 Yellow, 54, has stock equal to its reorder point (75) and below its safety stock (100). It is not a below-reorder case. Missing inventory quantities and the corresponding threshold flags remain undefined rather than being imputed as zero.

![Inventory coverage and exclusive stock states](assets/figures/12_inventory_coverage.png)

[Inventory summary](reports/tables/12_inventory_summary.csv) · [Stock status](reports/tables/12_stock_status.csv) · [Product stock](reports/tables/12_product_stock.csv)

#### Coverage, thresholds and value by product category

| Category | Covered / master | Below safety | Below reorder | Estimated value | Value share |
|:--|--:|--:|--:|--:|--:|
| Accessories | 29 / 29 | 4 (13.79%) | 1 | $88,212 | 0.44% |
| Bikes | 97 / 97 | 1 (1.03%) | 0 | $14.62M | 72.78% |
| Clothing | 35 / 35 | 3 (8.57%) | 3 | $138,133 | 0.69% |
| Components | 62 / 134 | 6 (9.68%) | 1 | $4.38M | 21.78% |
| Unclassified | 209 / 209 | 55 (26.32%) | 2 | $866,845 | 4.31% |

All 72 uncovered products belong to Components: 22 Mountain Frames, 32 Road Frames and 18 Touring Frames. They are manufactured salable products according to their recorded master flags. This concentration calls for a coverage and production-data review, not an assumption that all 72 have zero stock.

Bikes and Components account for 94.56% of the recorded standard-cost estimate. Unclassified products represent 55 of the 69 safety-stock flags (79.71%) despite contributing only 4.31% of estimated value.

![Inventory coverage and value by category](assets/figures/12_category_inventory.png)

#### Thresholds by supply and goods type

| Supply / goods type | Covered / master | Below safety | Below reorder | Estimated value |
|:--|--:|--:|--:|--:|
| Manufactured / Not salable | 27 / 27 | 0 (0.00%) | 0 | $866,845 |
| Manufactured / Salable | 140 / 212 | 1 (0.71%) | 0 | $18.69M |
| Purchased / Not salable | 182 / 182 | 55 (30.22%) | 2 | $0 |
| Purchased / Salable | 83 / 83 | 13 (15.66%) | 5 | $532,939 |

Rates use covered products only. Purchased products account for 68 of the 69 safety-stock flags. The material-supply segment has the highest observed below-safety rate. The lower below-reorder rate reflects the recorded threshold definitions, not proof that future demand can be met.

![Threshold flags by category and product segment](assets/figures/12_threshold_comparison.png)

[Category stock](reports/tables/12_category_stock.csv) · [Product segment stock](reports/tables/12_product_segment_stock.csv)

#### Location-level concentration and product distribution

All 14 master locations have inventory records. The highest recorded quantities and the highest financial estimates are associated with different locations.

| Location | Recorded quantity | Estimated value |
|:--|--:|--:|
| Subassembly | 95,477 | $1.67M |
| Miscellaneous Storage | 83,173 | $788.5k |
| Tool Crib | 72,899 | $246.4k |
| Final Assembly | 20,419 | $8.15M |
| Finished Goods Storage | 17,319 | $7.24M |

Subassembly, Miscellaneous Storage and Tool Crib account for 74.87% of the pooled quantity. Final Assembly and Finished Goods Storage hold 76.62% of the estimated value but only 11.23% of the pooled quantity. Product quantities may use different units, so these percentages describe the recorded numerical totals rather than standardized physical volumes or warehouse utilization.

![Inventory quantity and value by location](assets/figures/12_inventory_by_location.png)

| Recorded locations per product | Products |
|--:|--:|
| 0 | 72 |
| 1 | 54 |
| 2 | 140 |
| 3 | 231 |
| 6 | 7 |

Of the 432 covered products, 378 (87.50%) have records in more than one location. A product-level threshold should be assessed against aggregated stock, while actual availability at the point of use requires location, reservation and transfer information.

[Location stock](reports/tables/12_location_stock.csv) · [Inventory location coverage](reports/tables/12_inventory_location_coverage.csv)

#### Valuation coverage and zero standard cost

The standard-cost estimate is not a complete measure of material importance. Across all 504 products:

| Valuation / coverage state | Products |
|:--|--:|
| Positive stock and positive standard cost | 228 |
| Positive stock and zero standard cost | 200 |
| Recorded zero stock | 4 |
| No inventory record | 72 |

The 200 positive-stock, zero-cost products are unclassified and not salable according to the master data: 182 purchased and 18 manufactured. They account for 250,808 of the 335,974 pooled recorded quantities (74.65%) and 55 of 69 safety-stock flags. Sheet Metal Racks, Paint Shop and Paint Storage contain positive recorded quantities but have zero estimated value.

Joining the 182 purchased zero-cost products to the distinct completed-order product totals from stage 08 identifies $20,619,435.64 in historical ordered line value. This confirms that zero recorded standard cost does not imply zero purchasing expenditure or zero economic importance. Historical ordered value is not a substitute for the value of the recorded stock, however; it belongs to a different period and measure.

For subsequent inventory ABC classification, use positively valued covered products for the cumulative-value ranking and keep zero-cost positive-stock, recorded-zero and missing-inventory products in separate review groups. Procurement ABC is a distinct analysis and should not be substituted for an inventory valuation.

![Stock valuation coverage and zero standard cost](assets/figures/12_inventory_valuation_coverage.png)

[Product stock](reports/tables/12_product_stock.csv) · [Historical product spend](reports/tables/08_product_spend.csv)

#### Product-level review priorities

Seven products are strictly below the recorded reorder point, including all four recorded zero-stock products.

| Product | Recorded stock | Safety stock | Reorder point | Reorder gap |
|:--|--:|--:|--:|--:|
| Lower Head Race | 701 | 1,000 | 750 | 49 |
| Hex Nut 1 | 725 | 1,000 | 750 | 25 |
| HL Mountain Seat/Saddle | 355 | 500 | 375 | 20 |
| Women's Tights, M | 0 | 4 | 3 | 3 |
| Half-Finger Gloves, M | 0 | 4 | 3 | 3 |
| Hitch Rack - 4-Bike | 0 | 4 | 3 | 3 |
| Short-Sleeve Classic Jersey, M | 0 | 4 | 3 | 3 |

The greatest recorded safety-stock gaps are Lower Head Race (299), Hex Nut 1 (275), Hex Nut 8 (230) and Internal Lock Washer 3 (224). All ten products with the largest gaps have zero recorded standard cost. A financial-only ranking would therefore miss these threshold-review candidates.

![Product-location distribution and largest safety-stock gaps](assets/figures/12_stock_review.png)

The stock-review report contains 141 distinct products: 69 with threshold flags and 72 with missing inventory records. A safety-stock gap is the positive difference between the recorded safety level and recorded aggregate stock, while a reorder gap uses the reorder point. Neither is a replenishment recommendation: demand, reservations, open supply, lead-time uncertainty and stock policies must first be established. The recorded zero-stock observations are not a history of operational stockouts.

[Stock review](reports/tables/12_stock_review.csv)

#### Inventory validation and outcome

All **95 of 95** stage 12 validation controls pass. Product-location quantities and exact decimal standard-cost values reconcile to the stage 05 controls; product, category, supply/goods type and location rollups preserve the same 335,974 quantity and $20,092,679.1712 value. Stock-state and review populations reconcile to the full 504-product master. Additional report-level cross-checks independently recomputed flags, gaps, ratios, group totals, review membership and cross-stage controls from the exported CSVs (255 checks passed). These additional checks verify the reports against one another, not a new independent database extraction.

[Inventory validation](reports/tables/12_inventory_validation.csv)

### ABC inventory classification (stage 13)

The inventory ABC analysis ranks products by recorded stock multiplied by standard cost. The A and B cumulative boundaries are 80% and 95%; products crossing a boundary remain in the earlier class, and equal-value products stay together. This is snapshot-value ABC, not annual consumption-value ABC. Products with missing inventory, zero stock or positive stock with zero standard cost are preserved outside the ABC classes.

| Inventory group | Products | Estimated value | Share of estimated value | Below safety stock | Below reorder point |
|:--|--:|--:|--:|--:|--:|
| A | 86 | $16,145,122.03 | 80.35% | 1 | 0 |
| B | 47 | $2,986,177.11 | 14.86% | 0 | 0 |
| C | 95 | $961,380.04 | 4.78% | 9 | 1 |
| Zero standard cost | 200 | $0 | 0% | 55 | 2 |
| Zero stock | 4 | $0 | 0% | 4 | 4 |
| No inventory record | 72 | Unknown | — | — | — |

Class A contains 37.72% of eligible products, or 17.06% of the full product master. All 86 are marked as manufactured products. The largest estimated inventory value belongs to HL Mountain Frame - Black, 38 (\$616,360.19). The inventory value totals \$20,092,679.1712 across recorded stock.

![ABC inventory value concentration](assets/figures/13_inventory_abc_pareto.png)

![Inventory classification populations](assets/figures/13_inventory_abc_population.png)

![Estimated inventory value by class](assets/figures/13_inventory_abc_value.png)

Historical purchase ABC uses completed-order line value across the entire observed purchase history, without annualizing it. Its 28 class A products account for $45.62M of $56.82M historical value. Nineteen are inventory class C and nine have positive inventory but zero standard cost; none are inventory class A or B. Those nine zero-cost products account for $14.07M of historical purchase value. The two classifications answer different business questions, and no observed purchase value does not imply no demand.

![Inventory and historical purchase ABC comparison](assets/figures/13_inventory_purchase_abc_matrix.png)

The difference is consistent with the supply types: all 133 inventory class A and B products are marked as manufactured and have no positive completed-order purchase value in the observed history. Together they account for 95.22% of estimated stock value. Class A consists of 62 bikes, 17 components and seven unclassified products. The nine zero-standard-cost purchase class A items represent 24.76% of all completed-order line value. They are a priority for reviewing cost master data, rather than automatically treating them as low-value stock.

| Purchase ABC group | Products | Historical purchase value share | Below safety stock |
|:--|--:|--:|--:|
| A | 28 | 80.29% | 11 (39.29%) |
| B | 18 | 14.73% | 5 (27.78%) |
| C | 165 | 4.97% | 48 (29.09%) |

Eleven purchase class A products are below safety stock: seven inventory class C products and four positive-stock products with zero standard cost. HL Mountain Seat/Saddle is also below its reorder point (355 recorded units against 375), and has $1.51M of historical completed-order line value. Conversely, Touring-1000 Yellow, 54 is the only inventory class A product below safety stock, with 75 units against 100 and an estimated stock value of $111,145.34. Its stock equals its recorded reorder point, so it is not below that threshold under the strict comparison rule.

Of 69 products below safety stock, 55 have zero standard cost. The review report retains 286 products with at least one threshold, coverage or valuation issue; the reason field uses a precedence rule, while the separate flags retain overlaps. Low financial value does not establish low operational importance, and the reported gaps are not order recommendations.

![Stock thresholds by ABC class](assets/figures/13_abc_threshold_review.png)

All 32 report-level validation checks passed using the exported stage 08 and 12 CSVs. The seven reports from the local run match the previous exported results. A separate set of 89 report-level comparisons reproduced both ABC assignments, ranks and cumulative shares, checked product-level inputs against stages 08 and 12, reconciled group summaries and verified the review population. A floating-point difference of approximately $0.00000000745 in the historical purchase total is within the configured tolerance. No fresh SQL Server extraction was performed.

[Product ABC](reports/tables/13_product_abc.csv) · [Class summary](reports/tables/13_abc_summary.csv) · [Category breakdown](reports/tables/13_abc_by_category.csv) · [Purchase comparison](reports/tables/13_abc_purchase_comparison.csv) · [Purchase classes](reports/tables/13_purchase_abc_summary.csv) · [Stock review](reports/tables/13_abc_stock_review.csv) · [Validation](reports/tables/13_abc_validation.csv)

### XYZ inventory classification and ABC–XYZ matrix (stage 14)

**Completed — 127/127 script controls and 59/59 additional report-level checks passed.**

Stage 13 established the financial inventory groups. Stage 14 adds a separate activity-variability dimension using the current and archived transaction tables. The reconciled source population is 202,696 transactions (113,443 current and 89,253 archived). The export retains the source label and native transaction key; a second SQL query provides source/type row counts, quantities and date ranges for reconciliation.

Sales (`S`) is the primary observed-demand proxy. Purchases (`P`) and work orders (`W`) are analyzed separately as procurement and production activity. None of these streams is a direct measurement of unconstrained customer demand or actual component consumption. They are never netted or added together as demand.

| Setting | Definition |
|:--|:--|
| Primary observation window | August 2013–July 2014, the latest 12 interior calendar months |
| Long-window comparison | May 2011–July 2014, all 39 interior calendar months |
| Tail-coverage sensitivity | August 2013–May 2014, the same start month with the last two months removed |
| Monthly grid | All 504 product IDs × three transaction types × 39 months |
| CV | Population standard deviation of monthly recorded quantity divided by its mean |
| X / Y / Z | CV ≤ 0.50 / 0.50 < CV ≤ 1.00 / CV > 1.00 |
| No activity | No positive recorded quantity within the selected window; CV and ADI undefined |
| ADI | Number of observed months divided by months with positive activity |

Both boundary months are excluded conservatively. An interior month with no recorded transaction is represented by zero recorded activity; this does not certify complete operational coverage or product availability throughout the window. The first observed transaction date and intermittent-activity flag are retained to support lifecycle and sparse-history review. The CV thresholds are configurable analytical choices rather than contractual targets. Window changes measure sensitivity, not predictive accuracy.

The main matrix crosses inventory ABC with sales XYZ; purchase and work-order matrices are available independently in the same report. A separate historical purchase ABC–purchase XYZ comparison keeps the high-spend zero-standard-cost products visible. All six inventory groups remain in the population, including unvalued stock, zero stock and missing inventory records. Existing stock alerts are retained without converting missing quantities to zero.

#### Source reconciliation and XYZ results

| Transaction stream | Archive rows | Current rows | Total rows | Last recorded date |
|:--|--:|--:|--:|:--|
| Sales | 46,742 | 74,575 | 121,317 | 2014-06-30 |
| Purchase | 922 | 7,866 | 8,788 | 2014-08-03 |
| Work order | 41,589 | 31,002 | 72,591 | 2014-06-02 |
| Total | 89,253 | 113,443 | 202,696 | |

Source/type counts, quantities and date ranges agree with the exported SQL controls. The monthly grid contains 58,968 rows; the two-window product report contains 3,024 rows. Recalculation from the monthly grid confirms the means, population standard deviations, CV, ADI and classes (allowing eight-decimal CSV rounding).

| Stream (August 2013–July 2014) | X | Y | Z | No activity | Positive activity |
|:--|--:|--:|--:|--:|--:|
| Sales | 19 | 117 | 50 | 318 | 186 |
| Purchase | 167 | 44 | 0 | 293 | 211 |
| Work order | 66 | 106 | 17 | 315 | 189 |

Among products with activity, 79.15% of purchase-active items are X, compared with 10.22% for sales and 34.92% for work orders. The difference describes recorded activity, not the predictability of unconstrained demand. The 318, 293 and 315 no-activity counts are specific to their respective streams; these groups can overlap and should not be added as distinct products.

![XYZ population by transaction stream](assets/figures/14_xyz_population.png)

![Variability and zero months](assets/figures/14_cv_intermittency.png)

#### Financial importance and recorded sales

| Inventory group | X | Y | Z | No activity |
|:--|--:|--:|--:|--:|
| A | 0 | 38 | 5 | 43 |
| B | 0 | 27 | 8 | 12 |
| C | 18 | 31 | 20 | 26 |
| Zero standard cost | 0 | 0 | 0 | 200 |
| Zero stock | 1 | 2 | 0 | 1 |
| No inventory record | 0 | 19 | 17 | 36 |

The 43 class A products without recorded sales in the recent window account for $7.65M of estimated inventory value (38.08% of the total). The other 43 class A products fall in AY or AZ and hold $8.49M in estimated inventory value. These groups can guide the level of attention given to a product, but the valuation basis is a stock snapshot rather than annual consumption. Of those, 36 have sales in the longer 39-month window and 15 have work-order activity in the recent window. Seven have no sales in either window. These are lifecycle and stock-use review candidates, not proven obsolete or excess inventory.

Three of the four products with recorded zero stock have recent sales activity: Short-Sleeve Classic Jersey, M (363 units; X), Half-Finger Gloves, M (1,615; Y) and Hitch Rack - 4-Bike (2,151; Y). Each has activity in 11 of the 12 months. A further 36 products with no inventory record have recent sales activity. Missing records must not be interpreted as zero stock; historical sales and the inventory snapshot also do not establish contemporaneous shortages.

![Inventory ABC and sales XYZ](assets/figures/14_abc_xyz_matrix.png)

#### Purchase ABC and purchase XYZ

All 28 purchase class A items and all 18 class B items fall in X in the recent window. Class C contains 121 X and 44 Y items. The 28 AX products represent $45.62M in historical completed-order line value; 11 are below the recorded safety threshold and one is below the reorder threshold. Among 200 positive-stock zero-standard-cost items, 182 have purchase activity (138 X and 44 Y). Financial valuation gaps therefore remain relevant even when recorded replenishment activity is relatively regular.

![Purchase ABC and purchase XYZ](assets/figures/14_purchase_abc_xyz_matrix.png)

#### Window sensitivity and coverage limitation

The longer window provides a useful contrast with the recent classifications.

| Stream (May 2011–July 2014) | X | Y | Z | No activity | Positive activity |
|:--|--:|--:|--:|--:|--:|
| Sales | 0 | 30 | 236 | 238 | 266 |
| Purchase | 0 | 0 | 211 | 293 | 211 |
| Work order | 3 | 79 | 156 | 266 | 238 |

Compared with all 39 interior months, 186 sales classifications (36.90%), 211 purchase classifications (41.87%) and 191 work-order classifications (37.90%) change in the recent 12 months. All 211 purchase-active products are Z over the longer window, consistent with the earlier change in purchasing activity. A longer history also includes periods before some products were first observed. This is a sensitivity comparison, not a forecast test.

![Window sensitivity](assets/figures/14_xyz_window_sensitivity.png)

![Historical transaction calendar](assets/figures/14_transaction_activity_calendar.png)

The final recorded sales date is June 30, 2014, and the final work-order date is June 2, whereas purchase transactions continue through August 3. June contains 2,130 sales rows and 205 work-order rows, compared with 8,626 and 3,421 in May. July has no sales or work-order rows but 904 purchase rows. Calendar interior months are therefore not necessarily fully observed for each stream.

As a supplementary sensitivity test, retain the original start month and remove June and July 2014. This yields a ten-month window (August 2013–May 2014). The original classifications remain unchanged in the primary reports.

| Stream | X (10 months) | Y | Z | No activity | Changed vs. 12 months |
|:--|--:|--:|--:|--:|--:|
| Sales | 57 | 85 | 44 | 318 | 44 |
| Purchase | 159 | 52 | 0 | 293 | 10 |
| Work order | 165 | 9 | 15 | 315 | 101 |

The number of active products is unchanged in the three streams, but their classes shift. For sales, 38 products move from Y to X and six from Z to Y. For purchasing, nine move from X to Y and one from Y to X. For work orders, 99 move from Y to X and two from Z to Y. The work-order change affects 53.44% of the 189 active products, or 20.04% of the full product master. Removing the tail months does not prove that the shorter window is operationally complete. For subsequent inventory-planning scenarios, establish stream-specific observation dates, compare alternative windows, and distinguish sales proxies from purchasing and production quantities. Do not use purchase or work-order quantities as actual consumption, or infer realized delivery lead times from planned dates.

![Coverage sensitivity](assets/figures/14_xyz_coverage_sensitivity.png)

The supplementary script `14_check_window_coverage.py` reproduces the ten-month test and saves two CSVs and one additional figure. `14_verify_xyz_reports.py` independently checks 59 report-level comparisons using the monthly grid, stage 13 classification and the original stage 14 exports. All pass. A subsequent review of the submitted local-run CSVs independently rebuilt the CV-based labels from the 58,968-row monthly grid. All 1,512 product–stream classifications match in each of the 12-, 39- and 10-month windows (4,536 comparisons with no mismatches). Both displayed ABC–XYZ matrices agree with the reported counts and each cross-classification preserves all 504 products. The raw transactions and local SQL Server were not re-extracted during this review; source-level checks are based on the submitted SQL control report.

[Transaction source](reports/tables/14_transaction_source.csv) · [Activity calendar](reports/tables/14_activity_calendar.csv) · [Monthly product activity](reports/tables/14_monthly_product_activity.csv) · [Product XYZ](reports/tables/14_product_xyz.csv) · [XYZ summary](reports/tables/14_xyz_summary.csv) · [ABC–XYZ matrix](reports/tables/14_abc_xyz_matrix.csv)

[Window comparison](reports/tables/14_xyz_window_comparison.csv) · [Coverage comparison](reports/tables/14_coverage_window_comparison.csv) · [Coverage summary](reports/tables/14_coverage_window_summary.csv) · [XYZ review](reports/tables/14_xyz_review.csv) · [XYZ validation](reports/tables/14_xyz_validation.csv) · [Independent review](reports/tables/14_independent_review.csv)

### Replenishment inputs used in stages 16 and 17 (stage 15)

Stage 15 provides daily sales profiles for both observation windows. A product meets the history threshold if it records sales on at least 30 days across at least six months. The 14-day lead-time scenario with a nominal 95% cycle service level supplies the modeled safety stock and reorder point. Stage 16 holds that buffer fixed when comparing lot costs. Stage 17 uses the history threshold to compare product groups and carries the buffer into the policy comparison. The nominal service level is a model input.

### Economic order quantity and replenishment cost analysis (stage 16)

**Completed — 62/62 exported validation checks passed.**

An inventory threshold helps identify when stock needs attention, but it does not determine the size of the next replenishment lot. This stage uses the Economic Order Quantity (EOQ) model to explore the balance between the cost of placing an order and the cost of holding cycle inventory. It builds on the daily recorded-sales profiles and the fixed 14-day, nominal 95% safety-stock scenario from stage 15. The stage 15 quantities are inputs, not newly estimated in this analysis.

The primary observation window is August 1, 2013–May 31, 2014 (304 calendar days). August 1, 2013–July 31, 2014 (365 days) is retained for a sensitivity comparison, because the sales stream has weaker coverage toward its end. Days without recorded sales remain in the denominator. Annualizing recorded sales provides a consistent activity proxy for the model; it does not produce a demand forecast.

#### Eligibility and data coverage

| Product group | 10-month window | 12-month window | Share of master products |
|:--|--:|--:|--:|
| Eligible purchased products | 42 | 42 | 8.33% |
| Manufactured products | 239 | 239 | 47.42% |
| Purchased products with no recorded sales | 199 | 199 | 39.48% |
| Purchased products with sparse sales | 24 | 24 | 4.76% |
| Purchased products with nonpositive cost (exclusive reason) | 0 | 0 | 0.00% |
| Total | 504 | 504 | 100.00% |

EOQ eligibility requires a purchased item, positive sales on at least 30 days and in at least six months, and positive recorded standard cost. The exclusion reasons are mutually exclusive. Of the 265 purchased products, only 42 (15.85%) meet every condition. No product falls into the final nonpositive-cost exclusion category; this does not mean that all purchased products have positive standard cost, since earlier exclusions take precedence.

![Purchase EOQ eligibility in both observation windows](assets/figures/16_eoq_eligibility.png)

The eligible population is identical in both windows. The modest coverage is important: extending the model to every purchased product would require treating missing or sparse sales history as reliable demand information. Manufactured items instead require a production-lot model that accounts for their own production constraints and consumption. EOQ and cost fields remain undefined for ineligible products.

#### Lot-sizing model and baseline results

| Parameter | Definition or setting |
|:--|:--|
| D | Annualized recorded sales = recorded sales / calendar days × 365 |
| S | Assumed cost per product-specific order event: $25, $50 or $100 |
| C | Recorded product standard cost, used as an illustrative unit-value proxy |
| i | Assumed annual holding rate: 10%, 20% or 30% |
| H | Annual holding cost per unit = C × i |
| Q | Lot size in recorded sales units |
| SS | Stage 15 modeled integer safety stock for the matching product and window |
| Baseline | S = $50, i = 20% |

The continuous EOQ is `sqrt(2DS/H)`. Because lots are expressed in whole recorded units, the model compares the feasible floor and ceiling of the continuous optimum and selects the integer quantity with the lower annual cycle cost (the smaller lot wins a tie). Annual order equivalents are D/Q, the modeled cycle length is 365Q/D calendar days, and average cycle stock is Q/2.

| Baseline measure (42 eligible products) | Result |
|:--|--:|
| Minimum / maximum integer EOQ | 46 / 1,476 units |
| Median integer EOQ | 232.5 units |
| Median modeled cycle length | 62.42 days |
| Median annual order equivalents | 5.85 |
| Sales XYZ groups | 28 X / 14 Y |

The median lot size can be fractional because it summarizes an even number of integer observations. Individual modeled lots are whole units. Products with more annualized sales generally have larger EOQs, although the scatter is wide because the optimum also depends on the unit holding cost. The eligible set contains 28 relatively stable X products and 14 Y products with moderate monthly sales variability. These historical classes do not establish that future sales are deterministic.

![Modeled integer lot quantities and replenishment intervals](assets/figures/16_eoq_baseline.png)

A median cycle of just over two months illustrates why assigning one replenishment quantity rule to every product may be unsuitable. The cycle durations and order equivalents are mathematical planning quantities; they are not observed purchase-order counts or a contractual replenishment schedule.

#### Why the EOQ is a modeled cost minimum

The annual ordering cost is DS/Q, while cycle holding cost is HQ/2. Placing larger orders reduces the number of modeled order events but increases average cycle stock. The sum of the two produces a U-shaped cost curve, with the continuous minimum where ordering and cycle holding costs are equal. A fixed safety-stock holding cost H × SS is added to the total relevant cost but does not change the lot-size minimum.

| Example product | Annualized recorded sales | Integer EOQ | Minimum annual cycle cost |
|:--|--:|--:|--:|
| Water Bottle - 30 oz. | 6,429.52 | 1,312 | $489.89 |
| AWC Logo Cap | 4,414.82 | 565 | $781.80 |
| Sport-100 Helmet, Blue | 3,899.74 | 386 | $1,010.28 |

![Ordering, cycle holding and combined cost curves for selected products](assets/figures/16_eoq_cost_curves.png)

The three examples show why sales volume alone is not enough to determine lot sizes. The helmet has a smaller modeled lot than the water bottle but a higher minimum cycle cost, reflecting the different standard-cost-based holding expenses. Costs rise on either side of the optimum. The curves exclude acquisition, shortage and constant safety-stock holding costs; the slight integer rounding does not materially change the minimum.

#### Cost assumptions and sensitivity

Nine combinations of order-event cost and holding rate are evaluated for the same 42 eligible products in each window.

| Assumed order-event cost | Median EOQ at 10% holding | At 20% | At 30% |
|:--|--:|--:|--:|
| $25 | 232.5 | 164.5 | 134.0 |
| $50 | 328.5 | 232.5 | 190.0 |
| $100 | 464.5 | 328.5 | 268.5 |

![Sensitivity of median EOQ and aggregate annual cycle cost](assets/figures/16_eoq_cost_sensitivity.png)

At the 20% holding rate, increasing the assumed cost per order event from $25 to $100 raises the median EOQ from 164.5 to 328.5 units. Doubling the $50 baseline order cost increases it by about 41%; tripling the holding rate from 10% to 30% at $50 reduces it from 328.5 to 190.0 units. This direction follows the square-root dependence of the model on S/H.

Across the nine primary-window scenarios, the aggregate annual **cycle** cost ranges from \$14,992.29 (\$25, 10%) to \$51,934.81 (\$100, 30%). The baseline is \$29,984.58 before the safety-stock buffer. The differences reflect changed cost assumptions, not opportunities to choose whichever cost input produces the lowest expense. Without measured order-processing and inventory carrying costs, the sensitivity grid is more informative than a single supposedly precise EOQ value.

#### Comparison with hypothetical replenishment lot sizes

The integer EOQ is compared with lots equal to 30 or 60 calendar days of mean recorded sales, rounded up to whole units. All three alternatives use the same annualized sales, order-event cost, holding rate and safety-stock quantity for each product.

| Modeled annual cost | Integer EOQ | 30-day sales lot | 60-day sales lot |
|:--|--:|--:|--:|
| Ordering | $14,993.99 | $25,396.23 | $12,741.09 |
| Cycle holding | $14,990.59 | $11,410.88 | $22,765.99 |
| Ordering + cycle holding | $29,984.58 | $36,807.11 | $35,507.08 |
| Safety-stock holding | $18,597.95 | $18,597.95 | $18,597.95 |
| Total relevant cost with buffer | **\$48,582.53** | \$55,405.07 | \$54,105.03 |

Totals are calculated before rounding, so displayed components may differ from their displayed sum by one cent.

![Modeled annual cost comparison and product-level cycle-cost premiums](assets/figures/16_eoq_policy_comparison.png)

The 30-day lot incurs more ordering expense; the 60-day lot lowers that expense but increases cycle holding cost. EOQ balances both and is the least expensive of the three under the stated assumptions. Its total modeled cost with buffer is $6,822.54 lower than the 30-day alternative (12.31% relative to the 30-day total) and $5,522.50 lower than the 60-day alternative (10.21% relative to the 60-day total). The constant buffer accounts for about 38.3% of the baseline total and cancels in lot-size cost differences.

At product level, the median cycle-cost premium above EOQ is 27.22% for 30-day lots and 10.36% for 60-day lots; the largest premiums are 161.47% and 52.00%, respectively. This dispersion shows that a common lot-size rule affects products unevenly. Although the 60-day alternative is closer to the median modeled cycle length, it is not necessarily suitable for every product. These are hypothetical lot-size comparisons, not simulations of actual periodic-review systems or evidence of realized savings.

#### Historical purchasing evidence and stock context

Only 10 of the 42 eligible products (23.81%) have completed historical purchase-order line records. The remaining 32 (76.19%) have no such records in the available completed-order population. All ten observed products have the same historical mean ordered PO-line quantity of 550, despite having different modeled EOQs.

![Completed PO-line coverage and descriptive historical lot quantities](assets/figures/16_eoq_purchase_history_context.png)

The historical quantity is therefore useful as context, but not a cost benchmark: a purchase-order line is not necessarily a replenishment event, the purchasing and sales periods differ, and purchase and sales units of measure are not demonstrated to be equivalent. The stage 15 baseline also identifies 18 of 42 eligible products with recorded stock below the modeled reorder point. Those flags describe a comparison with recorded on-hand inventory, not inventory position or a confirmed need to order the calculated EOQ. In practice, reservations, open purchase orders and unit conversions are needed before turning these quantities into purchasing instructions.

#### Sales-window sensitivity

| Baseline measure | 10 months | 12 months |
|:--|--:|--:|
| Matched eligible products | 42 | 42 |
| Median integer EOQ | 232.5 | 217.5 |
| EOQ range | 46–1,476 | 43–1,385 |

![Matched product EOQ sensitivity to extending the sales window](assets/figures/16_eoq_window_sensitivity.png)

All 42 matched products have lower modeled integer EOQs in the 12-month comparison. The median of the individual percentage changes is −7.56%, with changes ranging from −8.82% to −4.65%. The two months added to the primary window, June and July 2014, have comparatively weak or absent recorded sales coverage, lowering the annualized sales proxy for these products. This result is consistent with the coverage findings of stage 14. It should not be interpreted as a uniform decrease in actual customer demand or as a forecast accuracy measure.

#### Validation and practical interpretation

All 62 checks in the stage 16 validation report pass, including upstream stage 08, 12 and 15 validation statuses, the two complete 504-product windows, eligibility gates, product/scenario keys, formulas, adjacent-integer optimality, cost reconciliation and monotonic cost-input sensitivity. The exported data contain 1,008 product-window records, 756 eligible product-window-cost scenarios and 252 policy comparisons. An additional CSV-level review recalculated annualization, holding costs, EOQs, ordering, cycle and buffer costs for all 756 scenarios, verified the integer minima against adjacent lot quantities, and reproduced the costs and EOQ comparisons for all 252 policy records at the reported precision. The local SQL Server and upstream raw-data extraction were not rerun for this review.

EOQ is best treated here as a transparent baseline for reviewing lot quantities. The model assumes stationary deterministic sales demand, constant unit and order-event costs, instantaneous lot replenishment, continuous review and no planned shortages. It does not account for uncertain lead times, joint ordering, pack sizes, supplier minimums, quantity discounts, storage constraints, capacity, shortage cost or capital budgets. Before operational deployment, establish a reliable demand forecast, actual replenishment-event and holding costs, compatible purchase/sales units, supplier and storage constraints, realized lead times and inventory position. The modeled cost reductions are not realized savings.

[Eligibility](reports/tables/16_eoq_eligibility.csv) · [Product review](reports/tables/16_eoq_product_review.csv) · [EOQ scenarios](reports/tables/16_eoq_scenarios.csv) · [Scenario summary](reports/tables/16_eoq_scenario_summary.csv) · [Policy comparison](reports/tables/16_eoq_policy_comparison.csv) · [Window sensitivity](reports/tables/16_eoq_window_sensitivity.csv) · [Cost curves](reports/tables/16_eoq_cost_curve.csv) · [Validation](reports/tables/16_eoq_validation.csv) · [Methodology](reports/notes/16_eoq_methodology.md)

### Inventory turnover and inventory efficiency (stage 17)

**Which products deserve a closer look?** In the ten months ending May 2014, 81 products with positive inventory value had no recorded sales. They account for **\$8.88M of the \$20.09M stock estimate**. Eight bicycle variants alone account for \$2.71M of that balance. These eight items offer a practical starting point for a review of product availability, sales history and lifecycle.

[Product review](reports/tables/17_turnover_review.csv) · [Scope comparison](reports/tables/17_turnover_summary.csv) · [Policy results](reports/tables/17_turnover_policy_summary.csv) · [Methodology](reports/notes/17_inventory_turnover.md)

#### What the inventory records can tell us

The extracts contain one stock snapshot. Its date cannot be matched reliably to either sales window. Calculating historical accounting turnover would also require cost of goods sold (COGS) and average inventory value for the same period. The analysis therefore uses three distinct measures.

| Measure | Calculation | Use |
|:--|:--|:--|
| Sales-to-stock ratio | Annualized recorded sales at standard cost / recorded stock value at standard cost | Compare the scale of sales with the available stock snapshot |
| Modeled annual turnover | Annualized sales at standard cost / modeled average stock value | Compare the stage 16 lot sizes for the same 42 purchased products |
| Accounting turnover | Period COGS / average of opening and closing inventory values | Calculate period turnover when matched accounting records are supplied |

For each product, the script multiplies recorded sales units by 365 and divides by calendar days in the window. It values both sales units and stock units at the same standard cost. For a group, it divides the sum of annualized sales at cost by the sum of stock values for those same products. This gives higher-value balances more weight. **Days of cover** equal 365 divided by the positive group ratio. The calculation assumes the observed sales rate continues and cannot predict a stockout date.

#### Which products enter the comparison?

Of 504 products, 72 have no stock record, four have a recorded zero balance and 200 have positive stock with zero standard cost. The script leaves their ratios blank. Sales appear for 36 products with missing stock records and three with zero stock. Checking when those balances were recorded would help explain the apparent mismatch.

The remaining **228 products** have both positive stock and positive standard cost. They fall into three mutually exclusive groups.

| Sales history, August 2013–May 2014 | Products | Stock value | Share of stock value |
|:--|--:|--:|--:|
| Sales on at least 30 days across at least six months | 99 | $7,916,513 | 39.40% |
| Some sales, below the history threshold | 48 | $3,296,032 | 16.40% |
| No recorded sales | 81 | $8,880,133 | 44.20% |

![Product coverage and estimated stock value by sales history](assets/figures/17_turnover_coverage.png)

#### Why the ratio changes with the product selection

| Products included | Count | Annualized sales at standard cost | Sales-to-stock ratio | Days of cover |
|:--|--:|--:|--:|--:|
| All products with positive stock value | 228 | $37.68M | 1.88× | 194.63 |
| Products with recorded sales | 147 | $37.68M | 3.36× | 108.61 |
| Products meeting the sales history threshold | 99 | $36.65M | 4.63× | 78.84 |

![Weighted sales-to-stock ratios and days of cover for three nested product groups](assets/figures/17_turnover_scope.png)

The first two rows have exactly the same annualized sales. Removing the $8.88M held in products without recorded sales reduces the denominator enough to raise the ratio from **1.88× to 3.36×**. Applying the history threshold raises it again to 4.63×, but the remaining products represent only 39.40% of stock value. All three rows describe the same period. Comparing them as successive performance improvements would be misleading.

#### Category mix and sales velocity

Bikes and components together represent **94.56% of stock value**. They also illustrate why a single sales-based measure can be difficult to interpret across categories.

| Category | Products | Sales-to-stock ratio | Share of stock value |
|:--|--:|--:|--:|
| Bikes | 97 | 2.42× | 72.78% |
| Components | 62 | 0.23× | 21.78% |
| Unclassified | 9 | 0.00× | 4.31% |
| Clothing | 32 | 6.33× | 0.69% |
| Accessories | 28 | 4.09× | 0.44% |

![Category sales-to-stock ratios alongside each category’s share of recorded stock value](assets/figures/17_turnover_categories.png)

Clothing has the highest ratio, yet it represents less than 1% of stock value. Bikes have a much larger influence on the overall result. For components, 30 of the 62 products have no sales and the other 32 have sparse histories. A sales-only measure can miss parts issued to production. Review material issues and bills of materials before considering reductions in component inventory.

Among the 147 products with sales, 45 have annualized sales below the stock quantity shown in the snapshot. **44 of those 45 have sparse sales histories** and account for 99.82% of the group's $3.25M stock value. Only *Classic Vest, L* meets the history threshold and falls below 1×, at 0.83×. At the other extreme, *Bike Wash - Dissolver* has a ratio of 78.28× and 4.66 days of cover. For that item, check incoming supply and recent availability before interpreting fast movement as good service.

![Stock value against annualized sales relative to stock, with sparse and screened histories separated on logarithmic axes](assets/figures/17_turnover_velocity.png)

#### Where to start the stock review

Of the $8.88M held in items without recorded sales, **43 class A products account for $7.65M (86.17%)**. The eight highest balances are all class A bikes and together represent 30.55% of the no-sales value. *Road-150 Red, 44* leads at $484,199, followed by *Mountain-100 Black, 42* at $368,230.

![Eight largest balances among products without recorded sales in the ten-month window](assets/figures/17_turnover_no_sales.png)

Start with these eight product IDs and check their last sale dates, model replacements and transfers. A separate review is warranted for the nine non-salable items worth $866,845. Internal consumption could explain why stock remains on hand without customer sales. The $8.88M measures the value to investigate. The available records cannot establish how much is obsolete or recoverable.

#### What changes when June and July are included?

The stock snapshot and product membership remain fixed. Extending the window from 304 to 365 days lowers the ratio from 1.88× to 1.56× for all valued products, from 3.36× to 2.80× for active products and from 4.63× to 3.86× for the screened group.

![Ten-month and twelve-month sales-to-stock ratios for matched product groups](assets/figures/17_turnover_windows.png)

All 99 screened products have a lower ratio in the longer window. **For 60 of them, total recorded sales units are identical across the two windows.** For these products, the change in the annualization factor alone gives `304 / 365 − 1 = −16.71%`, which also explains the median product-level change. Stage 14 found fewer sales records in June 2014 and none in July. Confirm the coverage of those months before attributing the decrease to weaker demand.

#### Does faster modeled turnover reduce replenishment cost?

For the 42 purchased products eligible in stage 16, modeled average stock equals half a replenishment lot plus safety stock. The comparison holds sales rates and buffers fixed across lot rules and uses the same $50 order-event cost and 20% annual holding rate. The modeled balances and product population differ from those used in the snapshot analysis.

| Lot rule | Modeled average stock value | Annual turns | Inventory days | Annual ordering and holding cost |
|:--|--:|--:|--:|--:|
| 30 days of sales | $150,044 | **9.21×** | 39.61 | $55,405.07 |
| Integer EOQ | \$167,943 | 8.23× | 44.34 | **\$48,582.53** |
| 60 days of sales | $206,820 | 6.68× | 54.60 | $54,105.03 |

![Modeled annual turnover and ordering plus holding costs for the three lot rules](assets/figures/17_turnover_policies.png)

The 30-day lot carries about \$17,899 less average stock than EOQ. More frequent ordering raises annual ordering expense by \$10,402.24, while cycle holding expense falls by \$3,579.71. With the same safety-stock buffer, the 30-day lot costs **\$6,822.54 more per year** using unrounded inputs. The 60-day lot also costs more than EOQ, by \$5,522.50, because higher holding expense outweighs the reduction in ordering expense. The preferred policy therefore depends on the objective. The 30-day rule uses the least average stock, while EOQ minimizes modeled ordering and holding cost. Actual savings and service levels remain unmeasured.

#### Validation and reproducibility

The [reference run](reports/tables/17_turnover_validation.csv) passed **88 of 88 checks** using the stage 16 exports. The checks cover 1,008 product-window rows, consistent stock balances, valid denominators, weighted ratios, segment totals, 504 matched product records and 252 product-window-policy comparisons. The optional [accounting report](reports/tables/17_turnover_accounting.csv) contains column headers only because no matched accounting data were supplied.

### Slow-moving and non-moving inventory risk analysis (stage 18)

**Which products should the team investigate first?** Start with the 43 class A products that recorded no sales from August 2013 through May 2014. They account for \$7.65M of the \$12.13M under review. Sales operations can check whether customers moved to replacement models for 24 of these products. Production planners can check internal requirements for the other 19.

[Review queue](reports/tables/18_review_priorities.csv) · [Offline dashboard](reports/18_inventory_review.html) · [Analysis notes](reports/notes/18_inventory_movement.md) · [Validation](reports/tables/18_movement_validation.csv)

#### From 228 valued products to 126 review candidates

Stage 17 identified 81 products with no sales in the ten-month window. Looking back to May 2011 separates products that once sold from those with no recorded sale anywhere in the 37-month history. The distinction matters when choosing what to check next.

| Recorded sales through 31 May 2014 | Products | Stock at standard cost | First question |
|:--|--:|--:|:--|
| Sales before August 2013 only | 59 | \$7,665,097 | Did a replacement model or a change in sales coverage explain the gap? |
| No sale in 37 months | 22 | \$1,215,036 | Was the product intended for external sale or internal use? |
| Recent sales, annualized units below snapshot stock | 45 | \$3,253,061 | Do intermittent sales or production needs explain the balance? |
| Recent sales, no review trigger | 102 | \$7,959,485 | Has the sales pattern changed since the last review? |

The first three groups account for **126 products worth \$12,133,194**, or **60.39% of the \$20.09M valued inventory**. The [product register](reports/tables/18_inventory_movement.csv) also retains the 200 products with zero standard cost, four with zero stock and 72 with missing inventory records. Each has a separate data check. The financial analysis covers only the 228 products with positive stock and cost.

![Stock value by movement class, including \$6.09M in non-moving candidates](assets/figures/18_movement_value.png)

#### Why a recent sale can hide a slow-moving balance

Of the 130 products with a sale in the last 30 days, only 98 qualify as Fast. Four have too few selling days or months to qualify. The other **28 hold \$2.33M** and have annualized sales below the recorded quantity on hand. A review based only on the last sale date would miss all 28.

For example, **HL Mountain Frame - Black, 38** (747) sold 191 units in 304 days. Against 834 recorded units, its annualized sales-to-stock ratio is `(191 × 365 / 304) / 834 = 0.275×`. The last sale occurred 30 days before the cutoff. Both this frame and its silver counterpart (748) had work orders in all ten months. Together they account for \$1.17M. Production planners should check material issues and assembly requirements before changing replenishment.

![Eight highest-value products with recorded sales in the review queue](assets/figures/18_movement_slow.png)

The initial classification uses elapsed days since the last positive sale. An active product with a ratio below 1× enters Slow or a slower class. Fewer than 30 selling days or fewer than six active months prevents a Fast classification. The more cautious rule takes precedence.

| Class | Initial sales gap | Products by gap alone | Final products | Final stock value |
|:--|:--|--:|--:|--:|
| Fast | 0–30 days | 130 | 98 | \$7,910,529 |
| Moderate | 31–90 days | 11 | 4 | \$48,956 |
| Slow | 91–180 days | 2 | 41 | \$2,864,822 |
| Very slow | 181–365 days | 22 | 22 | \$1,960,121 |
| Non-moving candidate | More than 365 days since a known sale | 41 | 41 | \$6,093,215 |
| No history | No sale in 37 months | 22 | 22 | \$1,215,036 |

The last four classes enter review. Of the 81 products with no recent sales, 41 had a known gap above 365 days, 18 fell into Very slow and 22 lacked an observed sale date. The other four Very slow products still had sales in the primary window.

<details>
<summary>Compare sales gaps, final movement classes and inventory balances</summary>

![Product counts before applying sales frequency and stock coverage rules](assets/figures/18_movement_recency.png)

![Final counts after applying sales history and stock coverage rules](assets/figures/18_movement_distribution.png)

![Stock value for the 206 products with a recorded sale month, with horizontal ranges for uncertain dates](assets/figures/18_movement_stock_recency.png)

</details>

The reference data provide exact dates in the primary window and monthly totals for earlier sales. For eight products worth \$977,165, the last recorded sale was in May 2013. Their possible gaps span **365–395 days**. The baseline uses the shortest gap, so all eight remain in Very slow until exact dates are available. All eight already qualify for review. The scatter plot excludes the 22 products with no recorded sale month.

#### Where value is concentrated

The [ABC matrix](reports/tables/18_abc_movement_matrix.csv) combines stage 13 inventory value classes with the six movement classes. **52 class A products hold \$9.96M, or 82.10% of the reviewed value.** Among them, 27 products worth \$5.73M had a known sales gap above one year. Seven others worth \$707,924 have no recorded sales in the entire history.

![ABC matrix with product counts and standard-cost stock values for each movement class](assets/figures/18_movement_abc.png)

Bikes and components together account for **\$11.19M, or 92.26% of reviewed value**. Bikes have the largest balance under review at \$6.87M, representing 47.0% of bike stock. Components have a smaller balance of \$4.33M but a much larger share of their category at 98.9%. That share makes internal usage records particularly important. Customer sales alone cannot measure how many components an assembly line consumes.

![Reviewed value by category compared with the share of each category under review](assets/figures/18_movement_categories.png)

#### Pareto ranking and operational priorities

The [Pareto ranking](reports/tables/18_inventory_pareto.csv) orders the 126 products by descending stock value. The first 48 account for 79.36%. Adding **ML Mountain Rear Wheel (824)** brings the first 49 to **\$9,714,514, or 80.07%** of the review balance. Those 49 include 40 P1 products and nine P2 products.

![Cumulative share of reviewed stock value crosses 80 percent at product 49](assets/figures/18_movement_pareto.png)

The [operational queue](reports/tables/18_review_priorities.csv) gives precedence to high-value products without recent sales. Within a priority, the largest balances come first. This explains why the two mountain frames rank first and second by value but 44th and 45th in the queue.

| Priority | Selection rule | Products | Stock value | Suggested first reviewers |
|:--|:--|--:|--:|:--|
| P1 | Class A without recent sales | 43 | \$7,652,143 | Sales operations 24, production planning 19 |
| P2 | Remaining flagged A and class B without recent sales | 21 | \$3,198,338 | Sales operations 5, production planning 12, inventory planning 4 |
| P3 | Remaining flagged B and C | 62 | \$1,282,713 | Sales operations 13, production planning 36, inventory planning 13 |

![Stock value by review priority and proposed team](assets/figures/18_movement_priorities.png)

**A practical first review.** Thirteen Road-150 and Mountain-100 variants worth \$4.14M share May 2012 as their last recorded sales month. Check selling dates, model replacements and transfers together, starting with Road-150 Red, 44 (750). Across the full 81-product group without recent sales, 32 had work orders, three had purchases and 46 had neither during the same ten months. Work orders provide a reason to investigate internal activity. Actual consumption requires material issue records.

#### How much depends on the cutoffs?

| Scenario | Sales gap boundaries in days | Ratio floor | Products under review | Stock value |
|:--|:--|--:|--:|--:|
| Narrow | 45 / 120 / 240 / 540 | 0.5× | 117 | \$11.43M |
| Base | 30 / 90 / 180 / 365 | 1× | 126 | \$12.13M |
| Wide | 15 / 60 / 120 / 270 | 2× | 143 | \$13.11M |

**117 products appear in all seven scenarios.** They represent 94.18% of the baseline review value. Changing only the ratio floor to 0.5× removes nine products worth \$706,116. Raising it to 2× adds 17 worth \$981,010. Moving only the 90-day cutoff to 60 or 120 days leaves the list unchanged. For this dataset, validating the ratio floor with planners would do more to refine the queue than adjusting the sales gap.

![Seven scenarios compare the number of products and value under review](assets/figures/18_movement_sensitivity.png)

**Limits and validation.** The stock snapshot cannot be reliably aligned with the sales cutoff. Sales recency measures elapsed time since a recorded sale, and the physical age of stock remains unknown. The \$12.13M is the balance to investigate. Estimating excess quantities, write-offs or recoverable cash would require verified usage, lifecycle and inventory records. All 53 reference checks passed, including sales reconciliation, ABC totals, queue membership and the Pareto threshold.

### Excess inventory and stockout risk analysis (stage 19)

**Protect availability first.** Six products cannot cover the assumed 14-day wait at the recorded sales rate. Meanwhile, bikes account for 97.5% of the value above target. Reducing orders across the board would expose the items with the least cover to further risk.

[Analysis notes](reports/notes/19_inventory_risk.md) · [Review queue](reports/tables/19_inventory_actions.csv) · [Offline dashboard](reports/19_inventory_risk_dashboard.html) · [Run guide in Persian](19_run_FA.md)

#### Which products enter the model?

Of 504 products, 102 meet the selection criteria. They have a recorded balance, positive standard cost, eligibility for external sales and sales on at least 30 days across at least six months from August 2013 through May 2014. The model retains three zero balances alongside 99 positive balances. It covers 42 purchased products and 60 manufactured bikes.

The screen excludes 72 missing balances, 200 zero-cost products, 71 components or potential internal-use items, 43 remaining products without recent sales and 16 with sparse histories, in that order. Only one of the 126 stage 18 review candidates qualifies here. Stage 18 values whole balances with movement concerns. Stage 19 values only deviations from targets. Adding those amounts would mix measures and risk double counting.

#### Baseline inventory risk matrix

The baseline assumes 14 days to replenish and seven days between reviews. Median cover is **82.8 days**. Six products have less than 14 days of cover, while 16 have at least 180 days. A single median conceals both extremes.

| Stock value class | Lead-time risk | Buffer risk | Other below target | At target | Above target | Total |
|:--|--:|--:|--:|--:|--:|--:|
| A | 0 | 0 | 8 | 1 | 25 | 34 |
| B | 0 | 0 | 1 | 0 | 25 | 26 |
| C | 3 | 12 | 4 | 0 | 20 | 39 |
| Zero stock | 3 | 0 | 0 | 0 | 0 | 3 |
| **Total** | **6** | **12** | **13** | **1** | **70** | **102** |

The six immediate cases have less stock than expected sales during the wait. Twelve more can cover that demand but fall below the reorder threshold. Another 13 reach the threshold but fall short of the weekly review target. All 18 products in the first two groups fall outside classes A and B. Prioritizing by stock value alone would miss every one of them.

![Baseline risk by ABC class and zero balance](assets/figures/19_inventory_matrix.png)

<details>
<summary>Inspect the distribution, days of cover and product targets</summary>

![Products by risk group](assets/figures/19_inventory_distribution.png)

![Calendar days of cover](assets/figures/19_inventory_coverage.png)

![Recorded units versus modeled target units](assets/figures/19_inventory_target.png)

</details>

#### Which gaps need action?

Recorded inventory totals \$7.92M against a modeled target of \$5.48M. Summing the gaps separately by product gives **\$2,737,163 above target** and **\$300,578 below** at standard cost. Different sizes and models cannot automatically substitute for one another.

| Category | Products | Above target | Below target | Lead-time risks |
|:--|--:|--:|--:|--:|
| Bikes | 60 | \$2,669,368 | \$198,062 | 0 |
| Clothing | 20 | \$22,443 | \$70,744 | 4 |
| Accessories | 22 | \$45,353 | \$31,772 | 2 |

Category amounts are rounded independently. Fifty bikes exceed target, nine fall short and one matches it. **Road-250 Red, 58** has the largest baseline excess at \$259,676. Even its smallest modeled excess is \$181,929. Check size-specific orders and production commitments before postponing a build.

The **\$10,223 lead-time gap** is part of the \$300,578 target shortfall. Hitch Rack - 4-Bike accounts for \$4,404. Three sizes of Short-Sleeve Classic Jersey, Half-Finger Gloves M and Bike Wash - Dissolver make up the rest. Verify physical quantities, reservations and confirmed receipts for these six first.

<details>
<summary>Compare values by category and inspect individual products</summary>

![Gross gaps at standard cost](assets/figures/19_inventory_valuation.png)

![Gaps within each category](assets/figures/19_inventory_categories.png)

![Six lead-time gaps](assets/figures/19_inventory_stockout.png)

![Eight largest excess balances](assets/figures/19_inventory_excess.png)

</details>

#### Demand and replenishment scenarios

All seven cases hold recorded stock and the 102 products fixed. Each row describes a separate assumption. Lead risks are included in the below-target count. Products exactly at target appear in neither directional count.

| Scenario | Demand | Lead days | Above target | Below target | Lead risks | Above value | Below value |
|---|---:|---:|---:|---:|---:|---:|---:|
| Baseline | 100% | 14 | 70 | 31 | 6 | \$2,737,163 | \$300,578 |
| Low demand | 80% | 14 | 80 | 22 | 6 | \$3,593,038 | \$73,192 |
| High demand | 120% | 14 | 65 | 37 | 8 | \$2,152,453 | \$800,350 |
| Supply delay | 100% | 21 | 64 | 38 | 13 | \$2,091,487 | \$874,760 |
| Severe supply delay | 100% | 28 | 53 | 48 | 15 | \$1,619,465 | \$1,555,810 |
| Combined stress | 120% | 28 | 49 | 53 | 18 | \$1,174,475 | \$2,672,717 |
| Demand shock | 150% | 21 | 42 | 58 | 18 | \$1,050,418 | \$3,154,124 |

At baseline demand, adding seven days to supply time raises lead risks from six to 13. A 20% demand rise alone adds two. Combined stress and demand shock both flag 18 products. Combined stress has the larger lead gap (\$44,361 versus \$39,105), while demand shock has the larger full target gap. Timing matters for the immediate check. The longer protection period also includes the weekly review and safety buffer.

With a 28-day wait and unchanged demand, the two sides differ by just \$63,655. That small net difference hides **\$3.18M in gross product-level gaps**. Check availability by product even when the portfolio appears balanced.

![Above-target and below-target values across seven scenarios](assets/figures/19_inventory_scenarios.png)

<details>
<summary>Isolate demand and lead-time effects</summary>

![Demand changes at a fixed 14-day wait](assets/figures/19_inventory_demand.png)

![Lead-time changes at historical demand](assets/figures/19_inventory_lead_time.png)

</details>

#### Review sequence and stage 20 inputs

| Priority | Products | Planner action |
|:--|--:|:--|
| P1 | 6 | Check available units and delivery dates immediately. All six face lead-time risk in every case. |
| P2 | 14 | Review baseline buffer risks and additional products exposed under stress. Check alternative supply dates. |
| P3 | 53 | Review remaining baseline shortfalls and persistent excess against open orders and production plans. |
| Monitor | 29 | Reassess after updated demand or receipt information. |

<details>
<summary>View the proposed review sequence</summary>

![One priority per product across scenarios](assets/figures/19_inventory_actions.png)

</details>

For stage 20, filter the review queue to `above_cases = 7`. These **42 products** have \$1.86M above target at baseline. Summing their individual minimum excess values across the seven cases gives **\$1,050,418**. Use this group to investigate deferrable purchases and production. Confirm commitments, minimum lots and the timing of cash payments before estimating working capital release. The scenario results alone establish neither recoverable cash nor realized savings.

### Working capital and inventory optimization analysis (stage 20)

**The full plan lowers inventory value from \$7.92M to \$7.17M after replenishing 31 products.** The opportunity is concentrated in bikes, while clothing needs more investment. Start by checking the next production runs for three bike variants and confirming inbound deliveries for the six products at immediate risk.

[Product balances](reports/tables/20_products.csv) · [Replenishment needs](reports/tables/20_funding.csv) · [Validation checks](reports/tables/20_validation.csv)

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

The percentages apply only to units above each product’s highest target. All five plans restore baseline shortages, so even the 0% plan changes inventory. At 25%, the reductions leave \$43,611 to fund. At 50%, the first positive option in the chart, they exceed the funding requirement by \$220,239. The full plan lowers inventory value by 9.47%. Totals use unrounded standard costs.

**Where does the result turn positive?** A separate calculation using [product balances](reports/tables/20_products.csv) tests every whole percentage from 0 to 100. At 29%, the plan still requires \$5,785. At **30%**, it reduces net inventory value by \$7,737. The threshold reflects whole units and this specific product mix.

For each percentage, multiply each product’s eligible units by the proposed share, round down to whole units and multiply by its standard cost. Sum these values and subtract the baseline funding requirement once.

![Net inventory reduction by policy](assets/figures/20_policies.png)

#### Which categories need additional stock?

| Category | Products eligible for cuts | Gross reduction | Baseline funding | Net reduction |
|---|---:|---:|---:|---:|
| Bikes | 27 | \$1,005,121 | \$198,062 | \$807,059 |
| Accessories | 13 | \$37,241 | \$31,772 | \$5,469 |
| Clothing | 2 | \$8,055 | \$70,744 | −\$62,689 |

Bikes account for 95.7% of the gross reduction, yet nine bike variants still need replenishment. Accessories show a small net change because reductions on 13 products largely offset funding needs on nine others. For clothing, review receipts and allocations first. Cutting every category by the same percentage would overlook these differences. Values round independently.

<details>
<summary>Funding thresholds and category effects</summary>

![Whole-unit replenishment costs](assets/figures/20_funding.png)

![Category impact](assets/figures/20_categories.png)

</details>

#### What is the smallest pilot by product count?

The seven products in the chart are all bikes and account for **58.2%** of the eligible reduction. The two largest together reach \$290,671, short of the \$300,578 funding benchmark. Adding seven units of Road-250 Black, 52 closes the difference. Its chart label of \$85,522 covers all 55 eligible units. The [pilot](reports/tables/20_pilot.csv) uses only seven of them.

| Product | Units to review | Value |
|---|---:|---:|
| Road-250 Red, 58 | 117 | \$181,929 |
| Touring-2000 Blue, 50 | 144 | \$108,742 |
| Road-250 Black, 52 | 7 | \$10,885 |

The three lines total \$301,555 before individual display rounding. This minimizes the number of products touched for the benchmark. Other combinations may have lower execution costs. Check reserved quantities and build schedules before acting. A deferred build may avoid only part of its standard cost.

![Largest eligible balances](assets/figures/20_products.png)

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

At historical demand, extending lead time from 14 to 21 days leaves \$175,658 of the modeled reduction. At 28 days, the plan requires \$505,393 above the original inventory balance. The shortfalls occur on products that already lack enough stock for the stress cases. Across all five policies, changing the cut percentage leaves each scenario’s remaining gap unchanged.

The baseline and low-demand results coincide because both retain the same baseline replenishment and neither requires further purchases or production. The model makes no second round of cuts when demand falls. Treat the seven cases as alternatives. Their probabilities are unknown.

![Investment under stress](assets/figures/20_stress.png)

#### How should finance interpret the result?

At an illustrative 20% annual rate, carrying cost falls from \$1,583,303 to \$1,433,335 if both balances represent year-round averages. Each five-point increase in the rate adds about \$37,492 to the full plan’s estimated annual benefit. The 25% plan increases carrying cost at every positive rate because replenishment exceeds the reduction. Changing the rate changes the magnitude of the result while preserving the ranking of the five policies.

The [cost table](reports/tables/20_holding_cost.csv) estimates annual reductions of \$74,984 to \$224,952 for the full plan. Keep these annual estimates separate from the one-time inventory change. Fixed storage costs may remain unchanged.

![Annual carrying cost sensitivity](assets/figures/20_holding.png)

With all other working capital accounts fixed, the full plan reduces the inventory component of operating working capital by \$749,839. The data cannot establish the change in total net working capital or cash flow. A cash purchase, supplier credit and a sale on account affect different balance sheet accounts. Verify actual purchasing and production costs, payment dates, receivables and payables before forecasting liquidity. The model assumes replenishment is available when needed and does not measure realized service levels.

### Supply chain executive dashboard (stage 21)

[Power BI project](powerbi/SupplyChain.pbip) · [Report guide](powerbi/README.md) · [DAX](powerbi/Measures.dax) · [Reference preview](Preview.html) · [Setup in Persian](START_FA.md)

Download the project folders together and refresh in Desktop. The six pages cover executive results, procurement, supplier performance, inventory movement, replenishment risk and working capital. The independent HTML summary opens locally. Structural checks passed. Desktop rendering remains unverified.

Across 3,689 completed orders, 38 of the 51 suppliers meeting the volume thresholds warrant review. Check the six immediate availability risks separately. Under baseline assumptions the full plan reduces modeled stock value by 9.47%. With a 28-day wait at historical demand, the portfolio instead requires an additional USD 505,393.

The [model builder](scripts/21_dashboard.py) embeds eight CSV inputs into seven reporting tables. Monthly purchases and supplier totals cover the same orders. Adding them would double count purchasing. The 228 valued products and 102 planning items also overlap. Keep their results separate.

### Demand forecasting and predictive inventory planning (stage 22)

[Methods and assumptions](reports/notes/22_demand_forecasting.md) · [Forecast results](reports/tables/22_matched_models.csv) · [Review queue](reports/tables/22_review_queue.csv) · [Stage 22 files](#stage-22--demand-forecasting-output-files) · [Persian run guide](22_run_FA.md)

**Use the three-month moving average (MA3) for the first planning review.** It had the lowest error among methods that covered all 102 products. Even so, it missed the timing of large swings in sales. Procurement should check nine purchased items before the next receipt. Production planning has a separate task, reviewing bike variants that remain above target even under stress.

#### 22.01–22.02 · Which sales histories support a forecast?

The Stage 14 sales series reconciles to Stage 19 for all 504 products over August 2013–May 2014. The catalog records only 2,130 units in June 2014 and none in July. I kept both months in the coverage audit and used **May 2011–May 2014** for modeling. Treating the last two months as a collapse in demand would pull the forecast down just before the planning period.

| Group | Products | Planning use |
|:--|--:|:--|
| Stage 19 planning group | 102 | Forecast and compare inventory targets for 60 bikes, 22 accessories and 20 clothing items |
| Sparse sales | 16 | Forecast for manual review and withhold automatic targets |
| Remaining catalog | 386 | Retain in the coverage audit and check other demand sources before setting targets |

I measured the interval between sales (ADI) and the variation in positive sales quantities (CV²) over the latest 12 months or the shorter history since the first sale. All 102 planning products fall in the smooth group. That classification describes sales frequency and size. It offers little protection against several products moving sharply in the same month. With only three or four observations per calendar month and a changing sales mix, the evidence for a repeatable annual pattern is weak.

<details>
<summary>Sales coverage, demand patterns and calendar effects</summary>

![Catalog sales taper off after May 2014](assets/figures/22_sales_coverage.png)

![Demand histories and planning eligibility for all 504 products](assets/figures/22_demand_patterns.png)

![Monthly medians and ranges across years for the 102 planning products](assets/figures/22_seasonal_profile.png)

</details>

#### 22.03–22.05 · When did a different model help?

I compared eight methods. For each product, the selection rule used mean absolute error (MAE) on at least three comparable monthly forecasts from October 2013 through January 2014. I froze those choices in January, then expanded the training history through the month before each February–May prediction. The four holdout months produced **408 product-months** for each full-coverage strategy.

| Full-coverage strategy | MAE (units) | RMSE (units) | WAPE | Signed bias | MASE |
|:--|--:|--:|--:|--:|--:|
| **MA3** | **64.08** | **99.06** | **62.75%** | −7.97% | **1.70** |
| Simple exponential smoothing (SES) | 65.71 | 99.48 | 64.34% | −3.63% | 1.75 |
| Model selected per product | 78.21 | 130.10 | 76.59% | −4.55% | 1.91 |
| Last observed month (naive) | 103.67 | 156.54 | 101.51% | −7.42% | 2.59 |

**What explains the 13.84 percentage point gap?** The selection rule kept MA3 for 47 products. Of the 55 switches, 17 reduced holdout MAE and 38 increased it. The largest problem was carrying the last month forward. This raised error on 24 of the 27 products assigned the naive forecast. All six switches to seasonal naive improved MAE, a small group worth retesting. These counts compare [selected product errors](reports/tables/22_product_accuracy.csv) with the [MA3 backtest](reports/tables/22_backtest.csv) on the same months.

Partial coverage changes the comparison. Seasonal naive produced 51.17% WAPE on 177 eligible rows, where MA3 reached 49.81%. The restricted seasonal AR model beat MA3 by 3.88 percentage points on just 28 rows. Neither comparison supports a portfolio-wide switch.

<details>
<summary>Matched comparisons for all five methods with partial coverage</summary>

| Method | Eligible rows | Method WAPE | MA3 on those rows |
|:--|--:|--:|--:|
| Seasonal naive | 177 | 51.17% | 49.81% |
| Additive Holt–Winters | 47 | 51.55% | 52.22% |
| Croston | 32 | 56.07% | 57.30% |
| Syntetos–Boylan approximation (SBA) | 32 | 55.59% | 57.30% |
| SARIMA(1,0,0)(0,1,0)[12] | 28 | 53.66% | 57.54% |

The gray bars below use the per-product selection strategy on matching rows. The table above uses MA3 as its comparator.

![Holdout WAPE and coverage for every candidate and the selected strategy](assets/figures/22_model_accuracy.png)

</details>

**Sparse sales need a separate decision.** The 16 review products recorded only 35 units across 64 observations. MA3 missed by 0.87 units on average, yet WAPE reached 159.05% because its denominator was so small. Croston and SBA had MAEs of 31.39 and 28.19 units. Check whether these products are still active and whether internal consumption is missing before planning receipts.

<details>
<summary>Forecast errors for the 16 sparse-sales products</summary>

![MAE for six methods on the same 64 sparse-sales observations](assets/figures/22_sparse_demand_accuracy.png)

</details>

#### 22.06–22.07 · Why did error rise when total volume barely changed?

Recorded sales rose just **0.52%**, from 41,453 units in the selection period to 41,667 in the holdout. MA3 WAPE rose from **19.07% to 62.75%**. The four-month total hides the operational problem. MA3 overestimated sales in February and April across all three categories, then underestimated them in March and May.

![Monthly recorded units and rolling forecasts show the March peak and April reversal](assets/figures/22_holdout_forecasts.png)

| Holdout month | Recorded units | MA3 units, rounded | Forecast minus recorded | SKU-level WAPE |
|:--|--:|--:|--:|--:|
| February 2014 | 4,275 | 9,683 | +5,408 | 126.7% |
| March 2014 | 18,764 | 8,124 | −10,640 | 56.8% |
| April 2014 | 5,297 | 11,093 | +5,796 | 115.7% |
| May 2014 | 13,331 | 9,445 | −3,886 | 29.6% |

February had the highest percentage error. **March had the largest aggregate miss in units**, with 10,640 more units recorded than forecast. Check posting dates, order batches and product availability in these months before making a seasonal adjustment.

| Category | MA3 WAPE | Selected WAPE | MA3 lead-time flags | Above target | Below target |
|:--|--:|--:|--:|--:|--:|
| Accessories | 34.35% | 44.38% | 4 | \$44,288 | \$36,608 |
| Bikes | 81.57% | 85.85% | 0 | \$2,757,970 | \$213,278 |
| Clothing | 84.80% | 114.21% | 5 | \$21,310 | \$76,925 |

Clothing showed the largest benefit from MA3, a 29.41 percentage point reduction in WAPE versus per-product selection. Bikes illustrate why bias alone can mislead. The selected forecasts had only +0.37% aggregate bias for bikes while absolute errors reached 85.85% of recorded units. Overestimates and underestimates canceled in the total.

<details>
<summary>Monthly errors, category accuracy and signed bias</summary>

![Monthly MA3 WAPE before and after the January selection cutoff](assets/figures/22_monthly_error.png)

![WAPE for MA3 and the selected strategy by category](assets/figures/22_category_accuracy.png)

![Signed forecast errors alternate across all three categories](assets/figures/22_forecast_bias.png)

</details>

**June–August 2014 outlook.** MA3 projects 12,464 units each month, or **37,392 units** over three months. The selected models project approximately 12,781, 12,611 and 12,316 units. The totals differ by less than 1%, yet the two baseline plans flag nine and eleven products respectively. The flat MA3 profile follows from holding the March–May average constant. Future sales remain unverified.

<details>
<summary>Three-month projections and a separate test by forecast horizon</summary>

![Recorded sales through May and alternative forecasts through August 2014](assets/figures/22_future_forecast.png)

Two fixed forecasts starting in February and March give 204 observations per horizon. MA3 had lower WAPE in month one (69.75% versus 74.37%) and month three (53.27% versus 60.66%). The selected strategy won in month two (47.70% versus 51.70%). These windows overlap and cover fewer start dates than the rolling test.

![WAPE by horizon for two overlapping forecast windows](assets/figures/22_multihorizon_accuracy.png)

</details>

#### 22.08–22.09 · How do forecast errors change inventory targets?

The baseline allows **14 calendar days for replenishment and seven days between reviews**. The reorder point covers the lead time plus a buffer. The weekly target covers 21 days plus a buffer for that longer period. Both use the product's own forecast errors.

| Error multiplier | Below reorder point | Below weekly target | Weekly target gap at cost |
|:--|--:|--:|--:|
| 0 | 9 | 14 | \$28,903 |
| 1.0 | 16 | 23 | \$86,060 |
| **1.645** | **19** | **31** | **\$326,811** |
| 2.0 | 22 | 37 | \$591,116 |

Moving from 1.0 to 1.645 adds **\$240,751** to the modeled gap and puts eight more products below target. The same nine products fall short of expected lead-time sales at every setting because this test excludes the buffer. With four monthly errors per product, 1.645 is an illustrative assumption. A 95% service commitment would require separate validation.

| MA3 reorder point compared with | Lower | Unchanged | Higher |
|:--|--:|--:|--:|
| Recorded product master | 48 | 1 | 53 |
| Stage 19 historical model | 81 | 0 | 21 |

The reference matters. All 20 clothing products have a higher MA3 point than their recorded setting, yet 16 have a lower point than Stage 19. Both the sales estimate and the buffer formula changed. Compare proposed changes with the product master before revising operating settings.

<details>
<summary>Buffer sensitivity and reorder comparisons</summary>

![How four buffer multipliers change product counts and funding gaps](assets/figures/22_buffer_sensitivity.png)

![Direction of change by category against both reorder references](assets/figures/22_master_reorder.png)

![Product-level reorder points under Stage 19 and MA3](assets/figures/22_reorder_comparison.png)

</details>

#### 22.10 · Which products need an immediate supply check?

Of 102 products, **31 fall below the weekly target**. Nine lack stock for expected sales before replenishment, ten more fall inside the buffer and twelve more fall short only at the weekly review horizon. The remaining 71 exceed target. The nine immediate cases include six Class C products and three with zero recorded stock. A review restricted to high-value inventory would miss all nine.

The six original Stage 19 lead-time flags remain. Three items previously in the buffer group now face a lead-time gap under MA3 — Hydration Pack - 70 oz., Water Bottle - 30 oz. and Half-Finger Gloves, L.

| First procurement checks | Recorded units | Whole units short over 14 days | Gap at standard cost |
|:--|--:|--:|--:|
| Hitch Rack - 4-Bike | 0 | 128 | \$5,732 |
| Short-Sleeve Classic Jersey, L | 36 | 83 | \$3,412 |
| Short-Sleeve Classic Jersey, XL | 72 | 78 | \$3,221 |

These three account for **85.5% of the \$14,467 lead-time gap**. For the hitch rack, expected sales of 127.71 units imply a rounded gap of 128, a buffered reorder point of 300 and a weekly target of 450. Each describes a different threshold. Confirm inbound receipts and reservations before sizing an order. Dollar gaps use unrounded lead-time sales.

![Nine purchased products ranked by expected lead-time gap at standard cost](assets/figures/22_review_priorities.png)

<details>
<summary>Risk by inventory class and value by product category</summary>

![Risk classification for all 102 products by ABC class and zero stock](assets/figures/22_stockout_matrix.png)

![Standard-cost gaps above and below target by category](assets/figures/22_excess_inventory.png)

</details>

#### 22.11 · Which gaps survive longer lead times and higher demand?

The baseline places **\$2,823,569 above target** and **\$326,811 below target** on different products. Bikes account for 97.7% of the above-target value and \$213,278 of the shortfall, with no immediate lead-time flag. The shortfall relates to later coverage. A surplus in one bike variant cannot cover another variant's orders.

| MA3 scenario | Demand factor | Lead days | Lead-time flags | SKUs below target | Above target | Below target |
|:--|--:|--:|--:|--:|--:|--:|
| Low demand | 80% | 14 | 6 | 23 | \$3,656,796 | \$86,581 |
| Baseline | 100% | 14 | 9 | 31 | \$2,823,569 | \$326,811 |
| High demand | 120% | 14 | 13 | 37 | \$2,250,409 | \$831,429 |
| Supply delay | 100% | 21 | 14 | 39 | \$1,913,342 | \$1,207,888 |
| Severe delay | 100% | 28 | 18 | 52 | \$1,336,988 | \$2,401,633 |
| Combined stress | 120% | 28 | 21 | 62 | \$977,214 | \$3,824,309 |

In these tests, one extra week of lead time raises the shortfall more than a 20% demand increase. With a 28-day lead time and 20% more demand, the gap grows to **11.7 times** the baseline. Verify delivery dates before committing to broad inventory reductions.

The six MA3 scenarios leave 39 products above every target. Requiring the same result under both forecast strategies narrows the list to **38 products**. Summing each product's smallest excess across the 12 cases gives **\$921,380**, including \$879,418 in bikes. Start with Road-250 Red, 58, which retains at least 118 excess units worth \$183,484. Check variant-specific reservations and production lots before deferring a batch.

<details>
<summary>Demand and supply scenarios and persistent excess by class</summary>

![Lead-time flags rise from nine to 21 under combined stress](assets/figures/22_risk_scenarios.png)

![Class A retains the largest above-target value across the six MA3 cases](assets/figures/22_excess_matrix.png)

</details>

#### 22.12 · Weekly inventory review

The [ranked queue](reports/tables/22_review_queue.csv) assigns each product once. The owner field separates purchased items from manufactured ones.

| Priority | Products | Decision for the next review |
|:--|--:|:--|
| P1 | 9 | Procurement checks physical stock, allocations and inbound dates immediately. Six products show a lead-time gap in all 12 cases. |
| P2 | 12 | Confirm receipts for products exposed to a buffer gap or a delay under at least one MA3 scenario. |
| P3 | 49 | Check remaining weekly shortfalls and persistent surpluses. Review production commitments before deferring supply. |
| Monitor | 32 | Reassess after the next sales update or a change in lead time. |

**Limits on use.** Sales can omit unmet demand and internal consumption. The fixed Stage 19 group uses information through May 2014, so the backtest measures forecasting performance within that group. The inventory snapshot lacks a verified cutoff date. The exercise cannot establish historical stockout rates or a realized return from changing the policy. Each scenario uses the same stock balance. Keep the lead-time gap within the weekly shortfall, keep scenarios separate and avoid adding the persistent excess to Stage 20 capital estimates.

[36 validation checks](reports/tables/22_validation.csv) and [20 numerical controls](tests/test_22_forecasting.py) passed. The six reference inputs reproduce all 28 Stage 22 tables offline. The plotting script generates 19 PNG figures. Stage 21 Power BI rendering remains a separate verification task.

### Inventory policy simulation and optimization (stage 23)

[Methods and results](reports/notes/23_inventory_policy.md) · [Final SKU decisions](reports/tables/23_final_plan.csv) · [Scenario tests](reports/tables/23_final_scenarios.csv) · [Downloadable dashboard](23_policy_dashboard.html) · [Persian run guide](23_run_FA.md)

Stage 22 estimated future demand and identified gaps against modeled inventory targets. The next question is how often to review stock and how much to replenish. Stage 23 compares fixed-lot and periodic policies for the same 102 planning products, including 42 purchased items and 60 manufactured bikes.

The simulations use the Stage 22 three-month moving average (MA3) and its forecast errors to generate uncertain daily demand over a hypothetical 365-day year. The baseline lead time is 14 days. The cost model uses \$50 per positive product receipt (an ordering or production setup charge) and an annual holding rate of 20% on positive on-hand inventory at standard cost. Unfilled demand is backordered. The 16 sparse-sales review products remain outside automated planning.

#### First search and independent validation

The initial grid compares six strategies. It evaluates 65 candidate rows per item and retains a separate set of 256 simulated test years per product.

| First-pass strategy | Annual holding and order cost | Immediate unit fill |
|:--|--:|--:|
| Product master reorder point + EOQ | \$641,378 | 68.23% |
| Stage 22 reorder point + EOQ | \$613,850 | 93.81% |
| Stage 22 weekly target | \$917,675 | 92.98% |
| Tuned fixed lot | \$940,616 | 96.87% |
| Tuned periodic | \$1,229,894 | 96.92% |
| Initially selected policy mix | \$965,857 | 96.87% |

![Screening results from the first search](assets/figures/23_first_pass.png)

Using the Stage 22 reorder point with EOQ substantially improves service relative to the product master settings, but still misses the 95% immediate-fill objective. The initial selected mix reaches 96.87% across the portfolio, while eight products remain below 95% individually. A portfolio average can hide weak service at specific SKUs. The tuned fixed-lot comparison also includes one fallback, so the first-pass results are retained as a screening exercise.

#### How much does higher service cost?

The refined search tests five EOQ lot multiples and three periodic review intervals. For each of these eight designs, it searches for the minimum whole-unit reorder point or order-up-to target that meets the chosen per-product fill requirement. The search uses 512 simulated years. The 96.5% search threshold gives the policy a margin above the 95% target before independent testing.

| Minimum simulated fill per product | Annual cost in the search sample |
|--:|--:|
| 90% | \$603,299 |
| 95% | \$808,524 |
| 96% | \$879,224 |
| **96.5%** | **\$922,441** |
| 98% | \$1,110,026 |
| 99% | \$1,360,799 |

![Cost at six service requirements](assets/figures/23_frontier.png)

The service–cost frontier becomes steeper near 100%. Moving from a 95% to a 96.5% minimum adds about \$113,917 in annual modeled cost. Raising the minimum further to 99% adds another \$438,358. Service targets should therefore reflect the consequences of shortages, product value and customer commitments. The amounts in this table belong to the search sample and are kept separate from independent test results.

#### Which replenishment policy is worth testing?

The settings were frozen before the final test, which uses 1,024 new paired simulated years per scenario. Each policy faces the same demand paths within a scenario. All 102 products favor daily fixed-lot replenishment within the tested designs and cost assumptions. Daily review approximates continuous review (r,Q). The periodic alternative (P,S) replenishes up to a target every 3, 7 or 14 days.

| Baseline measure | Stage 22 weekly | Refined periodic | Refined daily |
|:--|--:|--:|--:|
| Annual holding and order cost | \$926,092 | \$1,157,080 | **\$922,751** |
| Units filled immediately | 93.69% | 96.53% | **96.51%** |
| Complete receipt cycles without a backlog | 95.06% | **96.12%** | 88.34% |
| Products below 95% immediate fill (point estimates) | 79 | 0 | 0 |

![Annual cost and service for all three inventory policies](assets/figures/23_policy_review.png)

The daily policy supplies about 4,277 additional units immediately in a simulated year and improves portfolio fill by 2.83 percentage points using the unrounded results. All 102 product-level point estimates meet the 95% target. The refined periodic policy delivers almost the same unit fill but costs about \$234,330 more per year and has the highest cycle service.

Immediate unit fill is the share of requested units supplied at once. Cycle service is the share of complete receipt-to-receipt cycles that have no closing backlog. A long replenishment cycle can contain a shortage even when almost all units are supplied immediately. The lower cycle service of daily fixed-lot replenishment matters if customers or production lines cannot tolerate interruptions.

#### What changes in lot sizes and reorder points?

![Selected lots and reorder points](assets/figures/23_settings.png)

The EOQ provides a starting lot quantity. Many selected quantities sit above the EOQ equality line, especially for bikes. The chosen order thresholds also differ by product. The final daily reorder points are higher for 69 products and lower for 33 relative to Stage 22. These changes arise from jointly selecting a lot size and a reorder point subject to a simulated service requirement. They should be checked against supplier lot multiples, production batch sizes, capacity and storage restrictions before use.

#### The cost advantage is small and depends on stock commitment

| Annual cost component | Stage 22 weekly | Refined daily |
|:--|--:|--:|
| Ordering and setup | \$264,296 | \$64,963 |
| Inventory holding | \$661,795 | \$857,788 |
| Combined cost (from unrounded components) | \$926,092 | \$922,751 |

![Modeled annual ordering and holding cost](assets/figures/23_cost_components.png)

The daily rule reduces order and setup expense by about \$199,334 (75.4%). Holding expense rises by about \$195,993 (29.6%). At the 20% carrying rate, this implies **\$979,964 more average inventory value at standard cost**. Annual operating expense falls by only \$3,341, or approximately 0.36%. The additional stock is a material capital commitment. It also shows why the earlier excess-inventory reduction scenarios and the service-constrained replenishment simulation need to be considered together. Their modeled benefits cannot simply be added.

![Distribution of paired cost differences](assets/figures/23_paired_cost.png)

The paired cost differences (refined daily minus weekly) are spread on either side of zero. Their mean is -\$3,341. Some simulated years favor the weekly rule on cost, even though the daily rule costs less on average. The [paired outcomes](reports/tables/23_final_paths.csv) provide a more useful view of the risk than the average alone.

#### How sensitive is the policy to cost assumptions?

The first-pass candidate grid is repriced at nine combinations of ordering and holding cost. Each cell below counts products whose selected rules change relative to the \$50 and 20% baseline.

| Charge per event | 10% holding rate | 20% holding rate | 30% holding rate |
|--:|--:|--:|--:|
| \$25 | 0 | 27 | 46 |
| \$50 | 51 | 0 | 16 |
| \$100 | 74 | 51 | 16 |

![Changes to first-pass choices when costs change](assets/figures/23_sensitivity.png)

The choice changes for as many as 74 of the 102 products. Halving both cost rates together leaves the ranking unchanged in the same grid. Changing their ratio can make different lots or review intervals economical. This is a repricing and reselection of the initial candidates. Recalculated EOQs are included in the CSV for comparison.

For the frozen final rules, the break-even event charge against Stage 22 weekly replenishment is **\$49.16** at a 20% holding rate. Since the assumed charge is \$50, even a small change in cost assumptions can reverse the annual advantage. Actual procurement transaction costs and manufacturing setup costs should be estimated separately before any pilot. The [final repricing report](reports/tables/23_final_prices.csv) supports that discussion.

#### How well does the refined policy handle higher demand and delivery delays?

| Scenario | Weekly unit fill | Refined daily unit fill | Daily cycle service | SKUs below 95% (weekly / daily) |
|:--|--:|--:|--:|--:|
| Baseline | 93.69% | 96.51% | 88.34% | 79 / 0 |
| Low demand | 97.06% | 98.53% | 94.48% | 18 / 0 |
| High demand | 87.02% | 93.66% | 81.91% | 102 / 98 |
| 21-day lead time | 79.07% | 89.78% | 74.88% | 102 / 102 |
| 28-day lead time | 59.90% | 81.40% | 61.00% | 102 / 102 |
| Combined stress | 46.34% | 72.65% | 48.84% | 102 / 102 |
| Half volatility | 99.60% | 99.25% | 95.44% | 1 / 0 |

![Immediate fill and products missing the target under seven scenarios](assets/figures/23_stress.png)

Each row represents a separate stress test with unchanged policy settings. The combined case assumes a 28-day lead time and 20% higher demand. Daily fill is 26.31 percentage points higher than weekly fill in that case, yet both policies miss the service objective for every SKU. Even a one-week supply delay brings all 102 refined daily estimates below target. With half the demand-rate volatility, weekly fill is slightly higher across the portfolio, while the daily rule has no individual point estimate below 95%.

![Service by unit and cycle](assets/figures/23_service.png)

The two service measures deteriorate together under severe disruptions, with only 48.84% of complete cycles free of backlog under combined stress. Recalculate reorder points when lead times or expected demand change, and review whether alternative suppliers or changes in production schedules can reduce supply delays. Lower holding expense during a disruption can reflect depleted stock.

#### Which service estimates need additional testing?

![Monte Carlo intervals for ten products](assets/figures/23_uncertainty.png)

Although every refined daily point estimate passes 95% in the baseline, the approximate individual 95% Monte Carlo intervals cross the target for two products.

| Product | Immediate fill estimate |
|:--|--:|
| Women's Mountain Shorts, L | 95.13% |
| Touring-1000 Blue, 60 | 95.60% |

These two products should be retested before their rules are released. For the other 100 products, the individual simulated lower confidence limits are at least 95%. These intervals quantify the numerical uncertainty from simulated paths and do not provide simultaneous coverage or account for errors in the demand model, cost inputs or supplier assumptions.

#### Which opening balances need a physical check?

A separate 14-day stock exposure check starts with recorded inventory and assumes no inbound receipts or open orders. It evaluates 256 simulated demand paths.

| Product | Mean shortfall at standard cost | Paths with a shortfall |
|:--|--:|--:|
| Hitch Rack - 4-Bike | \$6,038 | 100.0% |
| Short-Sleeve Classic Jersey, L | \$3,410 | 92.6% |
| Short-Sleeve Classic Jersey, XL | \$3,291 | 74.2% |
| Touring-1000 Blue, 60 | \$1,771 | 3.1% |
| Mountain-200 Black, 42 | \$1,169 | 3.5% |
| Classic Vest, S | \$1,066 | 35.9% |
| Road-350-W Yellow, 48 | \$1,002 | 1.6% |
| Half-Finger Gloves, M | \$875 | 100.0% |

![Short-term exposure with no inbound receipts](assets/figures/23_snapshot.png)

The first three products represent the largest mean shortfalls in the opening-stock test. Hitch Rack - 4-Bike and Half-Finger Gloves, M have a shortage in all 256 simulated paths. The two high-cost bikes near the top of the table show why probability and dollar exposure should both be considered. A rare shortage can still be expensive. Confirm physical balances, reservations and expected receipts before placing any orders. The reported shortfalls are valued at standard cost, and should not be interpreted as lost revenue or actual future stockouts.

#### Business recommendation and limitations

- Pilot daily fixed-lot replenishment with selected products where immediate unit fill is the main objective. Keep optimized periodic review available for items where disruption-free cycles are more important.
- Confirm purchasing and production setup costs, storage capacity and the affordability of the higher average stock commitment with the relevant teams.
- Resolve opening-stock risks first, retest the two uncertain SKUs, and revise thresholds promptly if delivery times change.
- Track both fill rate and cycle service during the pilot, together with actual stock value, backorders, order frequency and total replenishment expense.

The analysis extends the June MA3 sales rate over a hypothetical year. Recorded sales may omit unfulfilled and internal demand. The cost model excludes shortage penalties, monitoring, expediting, capacity restrictions and lost contribution margin. The first-pass and refined estimates use different simulation samples. They should be compared only within their respective experiments. Conclusions apply to the modeled assumptions and evaluated designs. They do not establish realized savings or historical service rates.

The scripts produce 21 CSV reports, 11 PNG figures and an offline dashboard. The supplied reference run passed [25 first-pass checks](reports/tables/23_validation.csv), [17 refinement checks](reports/tables/23_refined_validation.csv) and [eight numerical tests](tests/test_23_inventory.py). Start with the [final product plan](reports/tables/23_final_plan.csv) for the frozen decisions, and retain the original search outputs for audit.

## Business questions

| Area | Question |
|:--|:--|
| Procurement | Which vendors, products and categories account for most ordered spend? |
| Purchasing trends | How do order count, ordered quantity and unit price change over time? |
| Supplier quality | Which vendors have high rejection rates among received units? |
| Supplier dependency | How concentrated are purchases, and which products depend on a small supplier base? |
| Purchasing prices | How do observed purchase prices compare with the recorded supplier standard prices? |
| Planned lead time | How do scheduled shipment and receipt intervals compare with supplier–product lead-time references? |
| Stock availability | Which products have recorded stock below their product-level thresholds? |
| Inventory value | How much inventory value is concentrated in individual products and locations? |
| ABC classification | Which products account for the largest share of ordered expenditure or estimated stock value? |
| XYZ classification | How variable is recorded product activity once zero-activity months are retained, and how sensitive are the classes to the observation window? |
| ABC–XYZ segmentation | Which financially important products have variable, intermittent or absent recorded sales or replenishment activity? |
| Replenishment planning | How would inventory thresholds change under explicit demand-proxy and lead-time assumptions? |
| Economic order quantity | How do eligible product lot sizes and modeled relevant costs change with order-event costs, carrying rates and sales coverage? |
| Inventory efficiency | Where does high stock value coincide with low sales, and how sensitive is the ratio to sales history and product selection? |
| Replenishment trade-offs | Which lot rule minimizes average stock and which minimizes annual ordering and holding cost? |
| Inventory movement | Which products still warrant review after a recent sale, and how does the choice of thresholds affect the list? |
| Review priorities | How does a ranking by stock value differ from prioritizing class A products without recent sales? |
| Excess and stockout risk | Which products may run out before replenishment, and which remain above target when demand or lead time changes? |
| Working capital | Which reductions preserve all tested targets, and when would the portfolio need extra funding? |
| Demand forecasting | Does a more complex method beat a simple moving average on held-out sales, and how does forecast uncertainty affect the reorder threshold? |
| Predictive inventory planning | Which products face a lead-time gap across both forecasting strategies, and which remain above every tested target? |
| Inventory policy | Which lot size and threshold minimize modeled cost at the required fill rate, and what happens if receipts are late? |
| Production | How do work order quantities and scrap vary across products and time? |

### Business implications of the analysis

| Observation | Implication for the analysis |
|:--|:--|
| 91.95% of orders are marked complete. | Define the order population before reporting spend and compare status groups separately. |
| An order can contain several lines. | Aggregate header and line amounts at their proper levels to prevent double counting. |
| Stock is distributed across locations. | Compare total product stock with product-level thresholds and retain location-level data for allocation analysis. |
| The purchase history has incomplete boundary years. | Use comparable periods when examining annual changes. |
| Operational history and its archive have consecutive date ranges and no shared transaction IDs. | Combine them without duplicating those IDs, while checking the transaction-type definitions before calculating flows. |
| 209 products have no subcategory. | Preserve them in an unclassified group rather than dropping them during the product and category joins. |
| Seven order lines have a due date before the order date. | Keep their financial amounts but exclude invalid intervals from relevant date-based metrics. |
| 380 lines show receipt shortfalls and 563 contain rejected units. | Segment by supplier, volume and order status before interpreting supplier performance. |
| 72 products have no inventory record. | Separate missing stock coverage from recorded zero quantity and measured stock risk. |
| Reorder points are below safety stock levels for all products. | Use the recorded thresholds separately and document their overlap. |
| Joining both raw product-vendor and inventory tables by product alone adds 41,581 rows. | Correct the join keys and grain before measuring procurement spend. |
| 77.92% of lines have no product subcategory. | Preserve the $22.31M of ordered line value associated with unclassified products. |
| The source defines ShipDate as estimated shipment. | Do not report the difference between shipment and due dates as actual delivery punctuality. |
| Four products have recorded zero stock, while 72 have no stock record. | Use distinct coverage and zero-stock flags; do not impute missing quantities as zero. |
| Five prepared datasets passed initial grain checks and both financial control totals match. | Use the independently reconciled exports for KPI analysis while retaining the documented source limitations. |
| Rejected-status orders account for 64.30% of rejected units. | Report received-unit rejection rates by order status before comparing suppliers. |
| Inventory reconciles to 335,974 recorded units and $20.09M at standard cost. | Use the covered product population and label estimated valuation separately from actual inventory accounting. |
| Approved orders have disproportionately high recorded amounts (12 orders, $2.38M total due). | Review large approved orders by product, vendor and date; do not infer payment status from order status. |
| The mean completed-order subtotal is 6.51 times its median. | Show medians and percentiles alongside the mean; inspect unusually large orders in context. |
| Completed orders record 99.05% receipt fulfillment but 97.87% acceptance relative to ordered units. | Separate receipt shortfall from quality rejection, and keep quantity-based rates distinct from line incidence. |
| Completed-order value grew 449.25% from 2012 to 2013 while average value fell 1.67%. | Distinguish order-count growth from changes in mean order value before interpreting the drivers. |
| August 2013 marks a sharp increase in both order count and value. | Examine changes in product and supplier composition around that month; avoid causal conclusions from aggregates. |
| August 2014 has 48 orders and zero completed orders. | Separate order-date cohorts from the recorded status and do not infer actual demand or delivery delays from the completed-only series. |
| August is the highest average calendar month across only two complete years. | Treat the profile as descriptive; account for the major 2013 activity change before fitting seasonal forecasts. |
| 28 products account for 80.29% of completed-order value. | Prioritize high-value products for pricing and supplier review; measure supplier dependency separately. |
| Unclassified products account for $20.62M of completed-order value. | Improve classification coverage and retain unclassified products in financial denominators. |
| Products appearing only in August explain 93.93% of the completed-order increase from July 2013. | Review product and supplier composition around the activity shift before attributing it to a change in prices or demand. |
| High recorded quantities do not necessarily imply high purchasing value. | Compare unit value and financial importance, while retaining the limitations of recorded units of measure. |
| Seven suppliers have only approved orders, accounting for $2.16M in ordered line value. | Review the recorded approved-order population separately from supplier receipt and quality outcomes. |
| Superior Bicycles has the highest completed-order value and both relative benchmark flags. | Start review with high-value suppliers, while keeping rate deviations and absolute affected quantities in context. |
| 38 volume-eligible suppliers account for 73.92% of completed-order value and at least one benchmark flag. | Use the scorecard as a screening aid rather than treating exposure as a loss or the relative mean as a contractual target. |
| SUPERSALES INC. has the most rejected units even though its rejection rate is below the portfolio rate. | Compare rejection rates, absolute quantities and product-specific monetary exposure before prioritizing quality follow-up. |
| Completed orders contain $685,702.20 of estimated rejected material, with 399 affected orders. | Track both unit rejection and order incidence; investigate material value before estimating actual loss. |
| Chicago City Saddles meets the portfolio benchmarks but records a +3.14 pp gap for HL Road Seat/Saddle. | Investigate the particular product and purchase conditions rather than assigning a blanket supplier rating. |
| 39 supplier–product pairs reach 81.25% of completed-order estimated rejected value. | Focus quality review at the pair grain; retain high-value pairs with no eligible comparison as separate review candidates. |
| Completed-order monthly rejection rates remain relatively stable after August 2013 while rejected value rises. | Review purchase volume, price and product mix alongside quality rates. |
| Every completed order and line has the same planned shipment and receipt intervals (9 and 14 days). | Do not rank supplier actual delivery performance or estimate actual lead-time variability from fixed scheduling fields. |
| All 8,169 completed lines have a planned interval one to five days shorter than the recorded reference. | Review scheduling assumptions and master-data effective dates, beginning with high-value pairs; do not treat negative gaps as observed delays. |
| Seven invalid due dates arise in two approved orders. | Retain source records, review dates with the data owner and exclude only the affected timing metrics. |
| All 72 missing inventory records are manufactured salable frame products. | Inspect coverage and product lifecycle information before interpreting actual availability. |
| 69 covered products fall below safety stock, including seven below reorder point. | Review stock thresholds, demand and replenishment information; keep the missing-stock group separate. |
| 200 positive-stock products have zero standard cost, including 182 purchased products with $20.62M of historical completed-order line value. | Review cost master data and keep zero-cost stock separate from low-value ABC items. |
| Final Assembly and Finished Goods Storage account for 76.62% of estimated inventory value. | Compare financial exposure separately from raw quantities and location-specific availability. |
| Inventory class A contains 86 products and 80.35% of estimated inventory value. | Prioritize high-value stock for review, while evaluating operational importance separately. |
| Nine purchase class A products have positive inventory but zero standard cost. | Investigate financial master-data coverage; high-spend items should not be treated as low-value based on a zero cost field. |
| 43 inventory A products without recent recorded sales hold $7.65M at standard cost. | Review product lifecycle, production use and historical sales before concluding that stock is excessive or obsolete. |
| 38 AY and five AZ products combine class A inventory value with moderate or high recent sales variability. | Examine their recorded demand proxy, intermittency and replenishment assumptions before setting stock policies. |
| 36 products with recent sales have no inventory record; three more have recorded zero stock. | Investigate stock coverage and timing before inferring actual availability or historical stockouts. |
| All 28 purchase class A and 18 purchase class B products are X in the recent window. | Use the result for procurement activity review, not as evidence of stable customer demand or material consumption. |
| Excluding June and July 2014 changes 101 work-order classes, 44 sales classes and ten purchase classes. | Test stream-specific observation windows before moving from descriptive statistics to replenishment scenarios. |
| Only 42 purchased products meet the EOQ history and cost requirements. | Restrict model-based lot sizing to the screened population; investigate sparse activity and production-specific needs separately. |
| Baseline EOQ produces 12.31% and 10.21% lower modeled relevant cost than the 30- and 60-day lot alternatives. | Use the comparison to review lot-sizing trade-offs; obtain measured cost inputs and operational constraints before estimating actual savings. |
| Only 10 eligible EOQ products have completed PO-line history, and all 42 have lower EOQ estimates in the longer window. | Verify historical coverage, unit conversions and demand estimation before using modeled lots in procurement decisions. |
| Eight class A bike variants account for $2.71M in stock without recorded sales. | Review model replacements, sales dates and transfers for these eight items first. |
| All 32 components with positive sales and stock value have sparse histories. | Check internal material issues before interpreting low sales as slow consumption. |
| The 30-day sales lot turns fastest but costs $6,822.54 more per year than EOQ in the model. | Evaluate average inventory, ordering costs and service requirements together. |
| 28 products worth \$2.33M sold within 30 days but had annualized sales below recorded stock. | Combine recency with stock coverage and check internal use before changing order sizes. |
| Thirteen bike variants worth \$4.14M share a last sale month of May 2012. | Check model transitions and sales coverage across the two product families together. |
| Three immediate risks have zero stock and three are in class C. | Check coverage independently of the ABC ranking. |
| The full plan reduces bike inventory by \$807,059 while clothing needs \$62,689 more. | Review production lots and clothing receipts separately. Confirm timing and avoidable costs before forecasting cash flow. |
| MA3 misses March sales by 10,640 units despite similar four-month totals. | Review monthly posting patterns and compare errors by product before using a portfolio forecast to size orders. |
| Nine purchased items lack lead-time cover, while 38 items retain at least \$921,380 above target across all cases. | Separate immediate receipt checks from decisions to defer future production. |
| The daily policy reaches 96.51% fill but only 88.34% cycle service. | Agree on the service metric and check funding before adopting a replenishment rule. |

These observations guide the analysis. The relative supplier flags identify review priorities, not confirmed causes, contractual failures, stock shortages or potential savings.

## Definitions and limitations

- **Purchase spend:** ordered line value and header totals describe order amounts recorded in the source. They do not establish paid expenditure or cash flow. Tax and freight are kept separate from line amounts when required by the metric.
- **Order grain:** header-level measures use `PurchaseOrderID`; detail-level measures use the order and order-line keys. Header totals must not be summed after being repeated across detail rows. The ten join-impact tests show why row counts and amount reconciliation are both needed. All five prepared datasets passed the initial checks and the independent source-to-export comparison in stage 05. Row-level reconciliation and aggregate controls are reported separately.
- **Master data:** product-vendor associations, reference prices and inventory quantities describe the available source records. Joining them to historical purchases does not establish their historical values or effective dates.
- **Order population:** completed orders are the primary purchasing baseline, while all-status and per-status metrics retain visibility into rejected, pending and approved activity. Status counts and distinct supplier or product counts answer different questions; distinct counts across groups are not additive.
- **Receipt and quality measures:** ordered, received, rejected and stocked quantities measure different outcomes. A received-unit rejection rate uses summed received units as its denominator. Rates are undefined for a zero denominator. Receipt fulfillment does not measure timely delivery, acceptance or order-level fill rate.
- **Order value distribution:** the order mean, median and percentiles are calculated at order grain. Unusually large purchases are retained unless there is evidence of a source error.
- **Time coverage:** the purchase-order observation window spans April 16, 2011 to September 22, 2014. The boundary months and years are partial. Complete calendar windows indicate dates within the observed range, not guaranteed completeness of operational activity. Zero-record months remain in the series.
- **Time-based metrics:** purchase order date defines each cohort. Recorded status is not a history of status transitions. Growth requires comparable periods and a nonzero baseline; average order value requires orders. The arithmetic count/value decomposition uses the preceding average value and current order count. Two full calendar years are insufficient to establish recurring seasonality.
- **Product spend and concentration:** rankings use the recorded line value in each scope and the observed purchased-product population, not all master products. The minimum count reaching 80% is calculated from exact cumulative amounts. The recorded classification is not reconstructed historically. Quantities pooled across products may mix different units of measure.
- **Product mix change:** July-to-August 2013 comparisons retain products observed in only one month. Growth is undefined when the preceding amount is zero. The quantity effect holds each shared product's preceding weighted unit value constant; the residual unit-value effect includes purchase-line and supplier mix changes and does not establish a pure price effect.
- **Supplier benchmarking:** receipt and quality flags use exact weighted completed-order portfolio rates and minimum-volume thresholds (10 completed orders and 1,000 received units). These thresholds are analytical choices, not industry standards, contractual targets or statistical confidence tests. Pooling quantities across products can mix units and product quality characteristics; supplier comparisons are not adjusted for product mix. A supplier without completed orders has no completed-scope spend rank, receipt rate or unit rejection rate. Order completion rates use all recorded orders for the supplier.
- **Supplier financial exposure:** value associated with a flagged supplier is not the value of rejected goods, an estimate of losses, or evidence of a financial liability. Supplier spend concentration does not establish product-level dependency.
- **Estimated rejected value:** rejected quantity multiplied by the recorded line unit price, excluding tax and freight. It is an exposure estimate at purchase prices, not an actual cost of poor quality or realized financial loss. Rejection-order and rejection-line rates measure incident frequency and have distinct denominators.
- **Same-product comparison:** peer rates pool other recorded suppliers of the same product within the same scope. The 10-order and 1,000-received-unit thresholds apply to both groups. Comparisons are not matched by date, batch, inspection process or contract; a positive gap does not demonstrate causation or a statistically significant difference. No observed peer does not prove a sole-source contract.
- **Rejection trends and Pareto:** monthly outcomes belong to order-date cohorts. Rolling rejection rates use sums over three consecutive full calendar months and remain undefined for zero received quantity. Concentration rankings retain all observed groups at each grain; groups with no rejected material have no positive-amount rank.
- **Lead time:** the source defines `ShipDate` as an estimated shipment date and `DueDate` as an expected receipt date. These dates can support planned interval analysis. The recorded supplier `AverageLeadTime` is a master-data attribute. Actual per-order lead time and on-time delivery cannot be inferred without reliable receipt timestamps.
- **Planned interval statistics:** calendar days are used; shipment intervals are measured at order grain, receipt intervals and signed reference gaps at line grain, and reference lead times at distinct observed supplier–product grain. Invalid order-to-date intervals are excluded from applicable measures, not imputed. The ten-valid-observation rule is a reporting threshold. Fixed planned intervals and differences from current recorded references are not estimates of actual lead-time uncertainty.
- **Inventory:** `ProductInventory` represents recorded quantities by product and location. Aggregate by product before using product-level safety stock and reorder points. Historical stockouts and inventory turnover require additional evidence, such as historical balances and a suitable flow or cost measure.
- **Stock thresholds:** compare aggregated recorded product quantity strictly below each recorded product threshold; equality is not below. Threshold flags can overlap. A zero quantity is a known source observation, whereas products without inventory records have undefined stock and threshold measures. A positive gap is not an order quantity recommendation.
- **Valuation:** current recorded standard cost multiplied by recorded quantity provides an estimated inventory valuation, not a verified accounting carrying value. Positive quantities with zero standard cost contribute zero to this estimate; they should not be interpreted as economically unimportant or automatically classified as low-value ABC stock. Historical purchase value is a separate measure.
- **Location coverage:** distinct products may occur at several locations; their counts are non-additive. Quantities pooled across products may mix units of measure. Modification dates are source record update timestamps, not historical balance or receipt dates.
- **Missing values:** the project retains optional and inapplicable values. Products without a subcategory are included as unclassified, not discarded. A missing inventory record and a missing on-order quantity are distinct from an explicitly recorded zero.
- **Date exceptions:** seven order lines have a due date earlier than the order date. They remain eligible for financial measures when the applicable order-status criteria are met, but not for valid order-to-due-date intervals.
- **ABC classification:** inventory ABC ranks positive recorded stock values at standard cost; the separate purchase ABC ranks positive historical completed-order line values. Both use the 80% and 95% cumulative boundaries with the boundary-crossing and equal-value rules described in stage 13. Neither is annual consumption-value ABC. Missing stock, recorded zero stock and positive stock with zero standard cost are preserved separately.
- **XYZ classification:** CV uses the population standard deviation of monthly recorded quantities divided by their mean, with zero-activity months included. X is CV ≤ 0.50; Y is 0.50 < CV ≤ 1.00; Z is CV > 1.00. CV and ADI are undefined for a product with no positive activity. The thresholds are configurable analytical choices, not validated forecasting or service-level categories.
- **Transaction streams and coverage:** sales (S) are a proxy for recorded demand, purchase (P) measures replenishment activity and work order (W) measures recorded production activity. The three streams are not combined into consumption. Interior calendar months do not guarantee complete source coverage for each stream. Sales and work orders end before purchasing, so the 12-, 39- and 10-month comparisons are descriptive sensitivity checks rather than forecast validation.
- **Inventory segmentation:** the ABC–XYZ matrices combine current recorded stock valuation or historical purchase value with historical activity classes. Each population includes all 504 product IDs; values across transaction streams are repeated product-level attributes and must not be added. No recorded activity is not proof of zero demand, and the snapshot cannot establish historical availability or stockouts.
- **EOQ and modeled replenishment:** annualized recorded sales D = sales quantity × 365 / window days; H = recorded standard cost × assumed annual holding rate; continuous EOQ = sqrt(2DS/H). The modeled integer quantity minimizes ordering plus cycle holding cost, excluding acquisition and shortage costs. The fixed stage 15 safety-stock holding cost is included only in the relevant cost with buffer. The assumed order-event expense and carrying rate are not observed business costs; 30- and 60-day lots are quantity benchmarks, not periodic-review simulations. Historical PO-line quantities are descriptive and may use different units than sales. Recorded stock is not inventory position. Cost and coverage sensitivity cannot establish actual savings, service attainment or forecast accuracy.
- **Sales-to-stock ratio and cover days.** Include only products with positive stock and standard cost. A valued item without recorded sales contributes zero annualized sales and retains its full stock value. Its individual cover days are undefined. Group ratios divide aggregate annualized sales at standard cost by the matching stock value. The groups overlap and cannot be summed.
- **Turnover and inventory days.** The policy model uses average cycle stock plus a safety buffer. Accounting turnover requires period COGS and comparable opening and closing values. Period inventory days equal the period length divided by positive period turnover. A two-point average can be sensitive to seasonal balances.
- **Sales recency and movement.** The stage 18 reference run uses the shortest possible gap when only a sale month is known. No history means no positive sale observed from May 2011 through May 2014. Missing sale dates remain blank. The movement classes are review rules and do not measure physical inventory age.
- **Value under review.** Each flagged product contributes its snapshot quantity times standard cost once. Pareto shares use flagged stock as the denominator. Category review rates use all valued stock in each category. The same products recur in different breakdowns and scenarios.
- **Stage 19 assumptions.** Daily demand `d` is recorded sales divided by 304 calendar days times scenario factor `m`. Cover is recorded stock divided by daily demand. For horizon `h`, the buffer is `ceil(B × m × sqrt(h / 14))`, using the stage 16 rounded 14-day safety stock `B`. This assumes independent daily variation and a fixed lead time per case.
- **Planning thresholds.** For lead time `L`, the reorder threshold is `ceil(d × L + buffer(L))`. The target is `ceil(d × (L + 7) + buffer(L + 7))`. Multiply each positive unit gap by product standard cost. The immediate gap uses unrounded lead-time demand. The model uses recorded stock as a proxy for inventory position. Snapshot timing, allocations, outstanding orders and actual receipts remain unverified. Flags do not establish historical stockouts or their probabilities.
- **Stage 22 error measures.** Error equals forecast minus actual sales. MAE averages absolute errors. RMSE is the square root of the mean squared error. WAPE divides total absolute error by recorded units. Signed bias divides total signed error by recorded units. Both ratios use percentages and require a positive denominator. MASE averages absolute errors scaled by the mean absolute change between adjacent training months for that product and forecast date, excluding zero scales.
- **Stage 22 safety stock.** Spread each monthly projection evenly over its calendar days. For demand multiplier `m` and horizon `h` in days, use `ceil(k × RMSE × m × h / 30)` as the buffer. Add it to the scenario demand for the same horizon and round up to whole units. Use `h = L` for the reorder point and `h = L + 7` for the weekly target. The baseline uses `m = 1`, `k = 1.645` and `L = 14`. The same four months used to evaluate forecasts supply the RMSE for future planning. The inventory policy still needs an independent test.
- **Stage 23 simulation.** Fill counts immediately served units. Cycle service counts complete receipt cycles with no closing backlog. Inventory position includes on-order stock and subtracts backorders. Annual cost combines positive on-hand holding cost and one charge per positive product receipt. See the [policy assumptions](reports/notes/23_inventory_policy.md).
- **Coverage and quality:** 81 initial checks include uniqueness, selected relationships and reconciliation on the full source tables. Later stage-specific controls and supplementary report-level checks are documented with their outputs. A zero issue count applies only to the tested rule and eligible rows; it does not certify every possible aspect of data quality.
- **Sample data:** AdventureWorks is a fictional business database. Findings are used to demonstrate analytical methods, not to make claims about a real company's performance.

## Dataset

The **AdventureWorks2022 OLTP sample database** is provided by Microsoft. It models a fictional bicycle manufacturer and contains related records for purchasing, production, products, sales and other business areas. This project focuses on the Purchasing and Production schemas.

[Download AdventureWorks2022.bak](https://github.com/Microsoft/sql-server-samples/releases/download/adventureworks/AdventureWorks2022.bak) · [Microsoft documentation](https://learn.microsoft.com/en-us/sql/samples/adventureworks-install-configure)

Use the full OLTP backup rather than AdventureWorksLT or AdventureWorksDW.

| Table | What one row describes | Use in this analysis |
|:--|:--|:--|
| `Purchasing.PurchaseOrderHeader` | One purchase order | Vendor, order date, status, subtotal, tax and freight |
| `Purchasing.PurchaseOrderDetail` | One order line | Product, ordered quantity, unit price, due date and receipt quantities |
| `Purchasing.Vendor` | One vendor | Supplier identity, credit rating and active/preferred flags |
| `Purchasing.ProductVendor` | One product-vendor relationship | Standard price, average lead time, last receipt and order limits |
| `Production.Product` | One product | Product details, standard cost, safety stock and reorder point |
| `Production.ProductSubcategory` | One product subcategory | Product classification |
| `Production.ProductCategory` | One product category | Higher-level classification |
| `Production.ProductInventory` | One product-location record | Recorded stock quantity, shelf and bin |
| `Production.Location` | One location | Location descriptions and operational attributes |
| `Production.TransactionHistory` | One recorded product transaction | Recent historical activity and transaction types |
| `Production.TransactionHistoryArchive` | One archived product transaction | Earlier historical activity |
| `Production.WorkOrder` | One manufacturing work order | Production quantities, dates and scrap quantities |

### Key relationships available in the source

```mermaid
flowchart TD
    V["Vendor"] -->|"BusinessEntityID / VendorID"| H["Purchase Order Header"]
    H -->|"PurchaseOrderID"| D["Purchase Order Detail"]
    P["Product"] -->|"ProductID"| D
    V -->|"BusinessEntityID"| PV["Product Vendor"]
    P -->|"ProductID"| PV
    C["Product Category"] -->|"ProductCategoryID"| SC["Product Subcategory"]
    SC -->|"ProductSubcategoryID"| P
    P -->|"ProductID"| I["Product Inventory"]
    L["Location"] -->|"LocationID"| I
    P -->|"ProductID"| TH["Transaction History"]
    P -->|"ProductID"| TA["Transaction History Archive"]
    P -->|"ProductID"| W["Work Order"]
```

The diagram shows the main join paths used in the project. Stage 03 extracts the declared foreign key inventory for these source tables and checks observed cardinality. The archive-to-product connection is logical rather than a declared foreign key. Product-vendor and inventory tables each contain multiple records per product; the verified join strategies above preserve the intended grain.

## Script guide

| Script | What to learn | Input | Result to inspect |
|:--|:--|:--|:--|
| [01_data_understanding.sql](sql/01_data_understanding.sql) | Inspect table counts, metadata, date ranges, grouped statuses and source records using T-SQL | AdventureWorks2022 | Nine SQL result sets |
| [01_export_data_understanding.py](scripts/01_export_data_understanding.py) | Connect with pyodbc, execute a SQL batch, read multiple result sets and export CSV reports | SQL script + AdventureWorks2022 | [Table inventory](reports/tables/01_table_inventory.csv) · [Column profile](reports/tables/01_column_profile.csv) · [Date coverage](reports/tables/01_date_coverage.csv) |
| [02_data_quality.sql](sql/02_data_quality.sql) | Profile actual nulls, use GROUP BY and HAVING for composite keys, check joins and date ranges, reconcile amounts | AdventureWorks2022 | Seven SQL result sets covering 81 checks |
| [02_export_data_quality.py](scripts/02_export_data_quality.py) | Export quality checks to CSV and distinguish checks with findings from counts of affected records | SQL script + AdventureWorks2022 | [Quality reports](reports/tables/02_business_review.csv) · [Date checks](reports/tables/02_date_checks.csv) · [Reconciliation](reports/tables/02_reconciliation_checks.csv) |
| [03_table_relationships.sql](sql/03_table_relationships.sql) | Inspect key metadata, profile relationship cardinality, compare joins and test fan-out | AdventureWorks2022 | Seven SQL result sets |
| [03_export_table_relationships.py](scripts/03_export_table_relationships.py) | Export relationship checks and column definitions to CSV | SQL script + AdventureWorks2022 | [Join impact](reports/tables/03_join_impact.csv) · [Relationship cardinality](reports/tables/03_relationship_cardinality.csv) |
| [03_plot_relationships.py](scripts/03_plot_relationships.py) | Visualize verified join behavior, missing classification and product fan-out with Matplotlib | Stage 03 CSV reports | Five PNG figures in `assets/figures/` |
| [04_data_preparation.sql](sql/04_data_preparation.sql) | Build separate analytical grains with CTEs, grouped summaries, keyed joins and date features | AdventureWorks2022 | Five datasets and a source row-count result set |
| [04_export_prepared_data.py](scripts/04_export_prepared_data.py) | Compare source and output counts, validate keys and export prepared CSVs | SQL script + AdventureWorks2022 | [Preparation summary](reports/tables/04_preparation_summary.csv) · [Preparation profile](reports/tables/04_preparation_profile.csv) |
| [04_plot_preparation.py](scripts/04_plot_preparation.py) | Visualize recorded inventory coverage and distinguish zero from missing stock | Stage 04 profile | [Inventory coverage](assets/figures/04_inventory_coverage.png) |
| [05_reconciliation_source.sql](sql/05_reconciliation_source.sql) | Extract raw source records independently of the preparation joins | AdventureWorks2022 | Eight source result sets |
| [05_reconcile_prepared_data.py](scripts/05_reconcile_prepared_data.py) | Compare exact key sets, field values, decimal totals and cross-file rules | Stage 04 datasets + raw source records | [Reconciliation summary](reports/tables/05_reconciliation_summary.csv) · [Control totals](reports/tables/05_control_totals.csv) · [Integrity checks](reports/tables/05_integrity_checks.csv) |
| [05_plot_reconciliation.py](scripts/05_plot_reconciliation.py) | Compare recorded receipt outcomes by status using reconciled totals | Stage 05 control totals | [Status and rejection comparison](assets/figures/05_rejection_by_order_status.png) |
| [06_analyze_procurement_kpis.py](scripts/06_analyze_procurement_kpis.py) | Calculate status-scoped metrics, exact monetary totals, distinct counts, weighted ratios and order-value percentiles | Prepared purchase orders and lines | [Procurement KPIs](reports/tables/06_procurement_kpis.csv) · [Status KPIs](reports/tables/06_order_status_kpis.csv) · [KPI definitions](reports/tables/06_kpi_definitions.csv) |
| [06_plot_procurement_kpis.py](scripts/06_plot_procurement_kpis.py) | Present purchase metrics, status mix, cost components and quantity-weighted receipt outcomes | Stage 06 CSV reports | Four procurement PNG figures in `assets/figures/` |
| [07_analyze_procurement_trends.py](scripts/07_analyze_procurement_trends.py) | Aggregate calendar periods, handle zero and partial months, calculate MoM/YoY and moving averages, decompose changes and reconcile totals | Prepared purchase orders + stage 06 KPI baseline | [Monthly procurement](reports/tables/07_monthly_procurement.csv) · [Comparable years](reports/tables/07_comparable_years.csv) · [Trend validation](reports/tables/07_trend_validation.csv) |
| [07_plot_procurement_trends.py](scripts/07_plot_procurement_trends.py) | Visualize purchase activity, comparable annual totals, growth, calendar-month profiles and peak/low months | Stage 07 CSV reports | Five temporal PNG figures in `assets/figures/` |
| [08_analyze_product_spend.py](scripts/08_analyze_product_spend.py) | Group at multiple grains, calculate weighted prices and spend shares, rank products, find the Pareto threshold and compare monthly product mix | Prepared purchase-order lines + stages 03, 06 and 07 controls | [Product spend](reports/tables/08_product_spend.csv) · [Spend concentration](reports/tables/08_spend_concentration.csv) · [Spend validation](reports/tables/08_spend_validation.csv) |
| [08_plot_product_spend.py](scripts/08_plot_product_spend.py) | Present product and category rankings, cumulative spend, quantity/value contrasts and signed monthly changes | Stage 08 CSV reports | Five PNG figures in `assets/figures/` |
| [09_analyze_supplier_performance.py](scripts/09_analyze_supplier_performance.py) | Preserve supplier coverage, aggregate order and line metrics at the correct grain, calculate weighted benchmarks and validate supplier/status rollups | Prepared purchase orders, lines and supplier master + stages 04, 06 and 08 controls | [Performance](reports/tables/09_supplier_performance.csv) · [Review](reports/tables/09_supplier_review.csv) · [Validation](reports/tables/09_supplier_validation.csv) |
| [09_plot_supplier_performance.py](scripts/09_plot_supplier_performance.py) | Visualize supplier activity, financial exposure, order status and performance against relative benchmarks | Stage 09 CSV reports | Five supplier PNG figures in `assets/figures/` |
| [10_analyze_supplier_quality.py](scripts/10_analyze_supplier_quality.py) | Calculate line-price rejection estimates, order and line incidence, quality rollups, peer rates, three-month weighted rates and Pareto thresholds | Prepared purchase-order lines + stages 06–09 controls | [Quality summary](reports/tables/10_quality_summary.csv) · [Supplier–product quality](reports/tables/10_supplier_product_quality.csv) · [Quality validation](reports/tables/10_quality_validation.csv) |
| [10_plot_supplier_quality.py](scripts/10_plot_supplier_quality.py) | Compare status outcomes, rejection rankings, product-level peer gaps, monthly rates and concentration | Stage 10 CSV reports | Six quality PNG figures in `assets/figures/` |
| [11_analyze_lead_time.py](scripts/11_analyze_lead_time.py) | Calculate calendar-day intervals, track invalid dates, compare pair references, summarize percentiles and validate counts and rollups | Prepared purchase orders and lines + stages 04, 06, 07, 09 and 10 controls | [Summary](reports/tables/11_lead_time_summary.csv) · [Pair comparisons](reports/tables/11_supplier_product_lead_time.csv) · [Validation](reports/tables/11_lead_time_validation.csv) |
| [11_plot_lead_time.py](scripts/11_plot_lead_time.py) | Visualize exact-day intervals, supplier medians and P90, reference alignment, monthly cohorts and scheduling exceptions | Stage 11 CSV reports | Five timing PNG figures in `assets/figures/` |
| [12_inventory_locations.sql](sql/12_inventory_locations.sql) | Extract product-location quantities and the full location master without changing source records | AdventureWorks2022 | Two additional location extracts |
| [12_export_inventory_locations.py](scripts/12_export_inventory_locations.py) | Export and validate the two location datasets at their native grain | Stage 12 SQL + AdventureWorks2022 | Local inventory_locations.csv and locations.csv |
| [12_analyze_inventory.py](scripts/12_analyze_inventory.py) | Preserve missing-stock coverage, assess distinct threshold states, aggregate segments and locations, reconcile exact decimal values | Prepared products and inventory summary + location extracts + earlier controls | [Inventory summary](reports/tables/12_inventory_summary.csv) · [Stock review](reports/tables/12_stock_review.csv) · [Validation](reports/tables/12_inventory_validation.csv) |
| [12_plot_inventory.py](scripts/12_plot_inventory.py) | Visualize stock coverage, thresholds, location distribution, safety-stock gaps and zero-cost valuation coverage | Stage 12 CSV reports | Six inventory PNG figures in `assets/figures/` |
| [13_analyze_abc_inventory.py](scripts/13_analyze_abc_inventory.py) | Classify positive inventory values, preserve exceptions, compare historical purchasing ABC and reconcile totals | Stage 08 and 12 CSV reports | Seven stage 13 CSV reports |
| [13_plot_abc_inventory.py](scripts/13_plot_abc_inventory.py) | Visualize class populations, concentration, value, cross-classification and threshold flags | Stage 13 reports | Five PNG figures |
| [14_transaction_history.sql](sql/14_transaction_history.sql) | Combine source tables using UNION ALL while retaining native keys | AdventureWorks2022 | Historical transaction export |
| [14_export_transaction_history.py](scripts/14_export_transaction_history.py) | Extract transactions and independent SQL control totals | Stage 14 SQL + AdventureWorks2022 | Two local CSV files |
| [14_analyze_xyz_inventory.py](scripts/14_analyze_xyz_inventory.py) | Build zero-inclusive monthly grids, calculate CV and ADI, classify each stream and compare ABC–XYZ groups and windows | Transaction extracts + stage 13 reports | Nine stage 14 reports |
| [14_plot_xyz_inventory.py](scripts/14_plot_xyz_inventory.py) | Compare variability classes, activity coverage and cross-classification matrices | Stage 14 reports | Six PNG figures |
| [14_check_window_coverage.py](scripts/14_check_window_coverage.py) | Test sensitivity to the final two months | Stage 14 reports | Two CSV reports and one PNG |
| [14_verify_xyz_reports.py](scripts/14_verify_xyz_reports.py) | Independently reconcile reported metrics | Stage 13 and 14 reports | One CSV report |
| [16_analyze_eoq.py](scripts/16_analyze_eoq.py) | Screen purchase EOQ eligibility, calculate integer lot optima and costs, compare 30/60-day lots, sensitivity and historical purchasing context | Stage 08, 12 and 15 CSV reports | Eight EOQ CSV reports including [validation](reports/tables/16_eoq_validation.csv) |
| [16_plot_eoq.py](scripts/16_plot_eoq.py) | Visualize eligibility, baseline lots, cost minima, assumptions, policy comparisons, purchase history and window sensitivity | Stage 16 reports | Seven PNG figures |
| [17_analyze_inventory_turnover.py](scripts/17_analyze_inventory_turnover.py) | Calculate weighted sales-to-stock ratios, cover days, segment summaries, policy turnover and optional accounting metrics | Three stage 16 CSVs and an optional ledger | [Summary](reports/tables/17_turnover_summary.csv) · [Checks](reports/tables/17_turnover_validation.csv) |
| [17_plot_inventory_turnover.py](scripts/17_plot_inventory_turnover.py) | Compare product coverage, categories, sales history, observation windows and lot rules | Validated stage 17 reports | Seven PNG figures |
| [18_export_product_context.py](scripts/18_export_product_context.py) | Optionally retrieve selling dates and last positive sale dates | [Read-only SQL](sql/18_product_context.sql) and AdventureWorks2022 | Local product context CSV |
| [18_analyze_inventory_movement.py](scripts/18_analyze_inventory_movement.py) | Classify movement, rank review candidates and compare seven scenarios | Stage 14, 16 and 17 reports or reference inputs | 13 CSV reports including validation |
| [18_plot_inventory_movement.py](scripts/18_plot_inventory_movement.py) | Render movement, value and priority comparisons | Validated stage 18 reports and [HTML template](scripts/18_review_template.html) | Ten PNG figures and an [offline dashboard](reports/18_inventory_review.html) |
| [19_analyze_inventory_risk.py](scripts/19_analyze_inventory_risk.py) | Calculate product targets, value gaps and assign review priorities | Stage 16 and 18 reports or reference inputs | 12 CSV reports including validation |
| [19_plot_inventory_risk.py](scripts/19_plot_inventory_risk.py) | Compare inventory risks and scenarios | Stage 19 reports and [HTML template](scripts/19_dashboard.html) | 12 PNG figures and an [offline dashboard](reports/19_inventory_risk_dashboard.html) |
| [20_working_capital.py](scripts/20_working_capital.py) | Model inventory investment and reductions | Stage 19 or reference data | Eight CSV reports |
| [20_plot_capital.py](scripts/20_plot_capital.py) | Compare policies and stress cases | Stage 20 reports | Six PNG figures |
| [22_analyze_demand_forecasting.py](scripts/22_analyze_demand_forecasting.py) | Score eight methods and build SKU review priorities | Stage 14 and 19 exports or reference files | 28 CSV reports |
| [22_plot_demand_forecasting.py](scripts/22_plot_demand_forecasting.py) | Compare forecast errors, stock thresholds and scenarios | Validated Stage 22 tables | 19 PNG figures |
| [23_simulate_inventory.py](scripts/23_simulate_inventory.py) | Compare initial inventory rules | Four Stage 22 inputs | 13 CSV files |
| [23_refine_inventory.py](scripts/23_refine_inventory.py) | Find minimum integer levels and independently test three policies | Same Stage 22 inputs | Eight CSV files |
| [23_plot_inventory.py](scripts/23_plot_inventory.py) | Plot policy costs and service | Simulation outputs | 11 PNG charts |
| [23_policy_dashboard.py](scripts/23_policy_dashboard.py) | Build offline filters and repricing controls | Final detail and plan | One HTML dashboard |

### Stage 01 — Data understanding output files

| Report | Contents |
|:--|:--|
| [01_database_info.csv](reports/tables/01_database_info.csv) | Database name and SQL Server version |
| [01_table_inventory.csv](reports/tables/01_table_inventory.csv) | Exact row counts for the 12 selected tables |
| [01_column_profile.csv](reports/tables/01_column_profile.csv) | Declared data types, nullability and column definitions |
| [01_date_coverage.csv](reports/tables/01_date_coverage.csv) | First and last recorded dates and non-null date counts |
| [01_purchase_order_status.csv](reports/tables/01_purchase_order_status.csv) | Order counts by status |
| [01_purchase_order_sample.csv](reports/tables/01_purchase_order_sample.csv) | Sample purchase order headers |
| [01_purchase_order_detail_sample.csv](reports/tables/01_purchase_order_detail_sample.csv) | Sample purchase order lines |
| [01_vendor_sample.csv](reports/tables/01_vendor_sample.csv) | Sample vendor attributes |
| [01_inventory_sample.csv](reports/tables/01_inventory_sample.csv) | Sample product-location inventory records |

### Stage 02 — Data quality output files

| Report | Contents |
|:--|:--|
| [02_missing_values.csv](reports/tables/02_missing_values.csv) | Null counts and percentages for 19 nullable fields |
| [02_duplicate_keys.csv](reports/tables/02_duplicate_keys.csv) | Duplicate key groups and extra rows for 12 tables |
| [02_relationship_checks.csv](reports/tables/02_relationship_checks.csv) | Eligible child rows and missing parent records along 11 relationships |
| [02_date_checks.csv](reports/tables/02_date_checks.csv) | Six date sequence checks and exception counts |
| [02_numeric_checks.csv](reports/tables/02_numeric_checks.csv) | Seventeen numeric-range and code checks |
| [02_reconciliation_checks.csv](reports/tables/02_reconciliation_checks.csv) | Five checks of financial and quantity identities |
| [02_business_review.csv](reports/tables/02_business_review.csv) | Eleven operational observations, including receipt shortfalls, inventory coverage and archive overlap |

### Stage 03 — Table relationships output files

| Report | Contents |
|:--|:--|
| [03_primary_keys.csv](reports/tables/03_primary_keys.csv) | Declared primary key columns and their positions |
| [03_foreign_keys.csv](reports/tables/03_foreign_keys.csv) | Declared foreign keys, parent/child columns and constraint status |
| [03_relationship_cardinality.csv](reports/tables/03_relationship_cardinality.csv) | Observed coverage and child counts for 12 parent-to-child paths |
| [03_join_impact.csv](reports/tables/03_join_impact.csv) | Ten join comparisons at order and order-line grain |
| [03_line_join_coverage.csv](reports/tables/03_line_join_coverage.csv) | Purchase-line coverage for category, product-vendor and inventory joins |
| [03_product_fanout.csv](reports/tables/03_product_fanout.csv) | Product-level vendor, inventory and purchase-line counts with projected fan-out |
| [03_column_definitions.csv](reports/tables/03_column_definitions.csv) | Source descriptions for 39 selected columns |

### Stage 03 — Figures

| Figure | Purpose |
|:--|:--|
| [03_table_relationships.png](assets/figures/03_table_relationships.png) | Main parent-to-child relationships and source table counts |
| [03_join_row_impact.png](assets/figures/03_join_row_impact.png) | Row retention and multiplication by join strategy |
| [03_join_amount_impact.png](assets/figures/03_join_amount_impact.png) | Financial distortion at both order and order-line grain |
| [03_classification_coverage.png](assets/figures/03_classification_coverage.png) | Unclassified share of purchase lines and ordered value |
| [03_product_fanout.png](assets/figures/03_product_fanout.png) | Worked example of compounded joins and the five largest fan-outs |

### Stage 04 — Preparation output files

The prepared files are generated into `dataset/processed/` and are excluded from Git along with the local database backup. Run the exporter to create them locally.

| Dataset | Contents |
|:--|:--|
| `purchase_orders.csv` | One row per purchase order; header totals, status, dates and grouped line quantities |
| `purchase_order_lines.csv` | One row per purchase line; product, supplier, quantities, line value and current supplier reference attributes |
| `suppliers.csv` | All vendor master records and counts of current product associations |
| `products.csv` | All product master records, optional classification, costs, stock thresholds and current supplier counts |
| `inventory_summary.csv` | Product-level aggregate of location quantities, stock coverage and estimated inventory value |

| Report or figure | Contents |
|:--|:--|
| [04_preparation_summary.csv](reports/tables/04_preparation_summary.csv) | Row counts, column counts, missing and duplicate keys, and initial validation status for each dataset |
| [04_preparation_profile.csv](reports/tables/04_preparation_profile.csv) | Sixteen preparation metrics, including baseline amounts, null coverage, date flags and recorded zero stock |
| [04_inventory_coverage.png](assets/figures/04_inventory_coverage.png) | Inventory coverage split into positive stock, recorded zero and missing inventory records |

### Stage 05 — Reconciliation output files

| Report or figure | Contents |
|:--|:--|
| [05_reconciliation_summary.csv](reports/tables/05_reconciliation_summary.csv) | Key, schema and row-level comparison status for all five prepared datasets |
| [05_row_differences.csv](reports/tables/05_row_differences.csv) | Individual mismatched keys, fields and other discrepancies; empty apart from the header when all match |
| [05_control_totals.csv](reports/tables/05_control_totals.csv) | 94 source-to-export aggregate checks, including status-level amounts and quantities |
| [05_integrity_checks.csv](reports/tables/05_integrity_checks.csv) | 17 cross-file relationship, calculation and missing-data checks |
| [05_rejection_by_order_status.png](assets/figures/05_rejection_by_order_status.png) | Recorded rejected units and received-unit rejection rate by order status |

### Stage 06 — Procurement KPI output files

| Report or figure | Contents |
|:--|:--|
| [06_procurement_kpis.csv](reports/tables/06_procurement_kpis.csv) | Overall and completed-order baseline metrics |
| [06_order_status_kpis.csv](reports/tables/06_order_status_kpis.csv) | Separate metrics for Pending, Approved, Rejected and Complete orders |
| [06_cost_breakdown.csv](reports/tables/06_cost_breakdown.csv) | Subtotal, tax and freight amounts and shares in both populations |
| [06_order_value_distribution.csv](reports/tables/06_order_value_distribution.csv) | Descriptive statistics and percentiles for subtotal and total due |
| [06_kpi_definitions.csv](reports/tables/06_kpi_definitions.csv) | Definitions, units and grain of 30 measures |
| [06_procurement_overview.png](assets/figures/06_procurement_overview.png) | Completed-order performance scorecard |
| [06_order_status_mix.png](assets/figures/06_order_status_mix.png) | Order-count share versus total-due share |
| [06_procurement_cost_breakdown.png](assets/figures/06_procurement_cost_breakdown.png) | Financial components of recorded order totals |
| [06_receipt_performance.png](assets/figures/06_receipt_performance.png) | Receipt fulfillment, accepted units and quality rejection by scope |

### Stage 07 — Procurement trend output files

| Report or figure | Contents |
|:--|:--|
| [07_monthly_procurement.csv](reports/tables/07_monthly_procurement.csv) | 84 month-scope rows, including growth rates, moving averages and additive change effects |
| [07_yearly_procurement.csv](reports/tables/07_yearly_procurement.csv) | Eight year-scope rows, calendar coverage and full-year comparisons |
| [07_comparable_years.csv](reports/tables/07_comparable_years.csv) | Eight year-scope rows for May–August, the common full months |
| [07_monthly_seasonality.csv](reports/tables/07_monthly_seasonality.csv) | 24 calendar-month profiles using the two complete years |
| [07_peak_low_months.csv](reports/tables/07_peak_low_months.csv) | Top and bottom three full calendar months for each scope |
| [07_trend_validation.csv](reports/tables/07_trend_validation.csv) | 22 additive controls reconciling monthly and yearly totals to stage 06 |
| [07_monthly_procurement_trends.png](assets/figures/07_monthly_procurement_trends.png) | Historical value, order count and three-month trailing average |
| [07_yearly_procurement_comparison.png](assets/figures/07_yearly_procurement_comparison.png) | Recorded annual totals and matched calendar months |
| [07_procurement_growth.png](assets/figures/07_procurement_growth.png) | MoM and YoY with undefined rates omitted and an explicit symmetric log scale |
| [07_procurement_seasonality.png](assets/figures/07_procurement_seasonality.png) | Descriptive average monthly values across the two full years |
| [07_peak_low_months.png](assets/figures/07_peak_low_months.png) | Highest and lowest full calendar months |

### Stage 08 — Product and category spend output files

| Report or figure | Contents |
|:--|:--|
| [08_product_spend.csv](reports/tables/08_product_spend.csv) | 476 product-scope rows with ranked spend, quantities, weighted unit value and cumulative shares |
| [08_category_spend.csv](reports/tables/08_category_spend.csv) | Seven category-scope rows, including unclassified products |
| [08_subcategory_spend.csv](reports/tables/08_subcategory_spend.csv) | 31 subcategory-scope rows |
| [08_spend_concentration.csv](reports/tables/08_spend_concentration.csv) | Two scope-level summaries of top-product shares and exact 80% thresholds |
| [08_product_spend_change.csv](reports/tables/08_product_spend_change.csv) | 404 product-scope rows comparing July and August 2013, including quantity and unit-value effects |
| [08_category_spend_change.csv](reports/tables/08_category_spend_change.csv) | Six category-scope rows with net changes and growth contributions |
| [08_spend_validation.csv](reports/tables/08_spend_validation.csv) | 106 controls compared with stages 03, 06 and 07 |
| [08_top_products_by_spend.png](assets/figures/08_top_products_by_spend.png) | Top 10 completed-order products by recorded line value |
| [08_category_spend.png](assets/figures/08_category_spend.png) | Category and subcategory purchasing value |
| [08_product_spend_pareto.png](assets/figures/08_product_spend_pareto.png) | Cumulative value and 80% concentration thresholds in both scopes |
| [08_product_quantity_vs_value.png](assets/figures/08_product_quantity_vs_value.png) | Comparison of raw recorded quantity and line-value rankings |
| [08_august_2013_spend_change.png](assets/figures/08_august_2013_spend_change.png) | Category changes and largest absolute product changes |

### Stage 09 — Supplier performance output files

| Report or figure | Contents |
|:--|:--|
| [09_supplier_performance.csv](reports/tables/09_supplier_performance.csv) | 208 supplier-scope rows, including master-only suppliers, spend ranks and weighted receipt metrics |
| [09_supplier_order_status.csv](reports/tables/09_supplier_order_status.csv) | 231 observed supplier-status combinations |
| [09_supplier_coverage.csv](reports/tables/09_supplier_coverage.csv) | Three mutually exclusive supplier activity groups |
| [09_supplier_review.csv](reports/tables/09_supplier_review.csv) | 79 completed-order supplier scorecards with eligibility and exact-ratio flags |
| [09_supplier_validation.csv](reports/tables/09_supplier_validation.csv) | 142 reconciliation controls |
| [09_top_suppliers_by_spend.png](assets/figures/09_top_suppliers_by_spend.png) | Top completed-order supplier spend rankings |
| [09_supplier_activity_coverage.png](assets/figures/09_supplier_activity_coverage.png) | Master coverage and recorded all-status line value |
| [09_supplier_order_status_mix.png](assets/figures/09_supplier_order_status_mix.png) | All-status order-count composition of top completed-order suppliers |
| [09_supplier_receipt_quality.png](assets/figures/09_supplier_receipt_quality.png) | Quantity-weighted rates compared with the portfolio |
| [09_supplier_spend_vs_rejection.png](assets/figures/09_supplier_spend_vs_rejection.png) | Spend, rejection rates and the five highest-value quality flags |

### Stage 10 — Supplier quality and rejection output files

| Report or figure | Contents |
|:--|:--|
| [10_quality_summary.csv](reports/tables/10_quality_summary.csv) | Five scope/status rows with unit, incident and line-price value measures |
| [10_supplier_quality.csv](reports/tables/10_supplier_quality.csv) | 165 observed supplier-scope rows with quality rates, quantities and value rankings |
| [10_product_quality.csv](reports/tables/10_product_quality.csv) | 476 observed product-scope rows with quality measures and rankings |
| [10_supplier_product_quality.csv](reports/tables/10_supplier_product_quality.csv) | 866 observed supplier–product-scope records with peer coverage, rates and gaps |
| [10_monthly_quality.csv](reports/tables/10_monthly_quality.csv) | 84 monthly scope records with boundary flags and three-month weighted rates |
| [10_rejection_concentration.csv](reports/tables/10_rejection_concentration.csv) | 12 scope/grain/measure concentration summaries |
| [10_quality_validation.csv](reports/tables/10_quality_validation.csv) | 284 reconciliation controls |
| [10_rejection_by_status.png](assets/figures/10_rejection_by_status.png) | Share of recorded rejected quantities and estimated value by order status |
| [10_supplier_rejection_ranking.png](assets/figures/10_supplier_rejection_ranking.png) | Top suppliers by rejected quantity and estimated value |
| [10_product_rejection_ranking.png](assets/figures/10_product_rejection_ranking.png) | Top products by rejected quantity and estimated value |
| [10_supplier_product_quality.png](assets/figures/10_supplier_product_quality.png) | Highest-value pairs and positive same-product peer gaps |
| [10_monthly_rejection_trends.png](assets/figures/10_monthly_rejection_trends.png) | Monthly order cohorts and weighted three-month quality rates |
| [10_rejection_pareto.png](assets/figures/10_rejection_pareto.png) | Concentration curves across suppliers, products and pairs |

### Stage 11 — Lead time and delivery interval output files

| Report or figure | Contents |
|:--|:--|
| [11_lead_time_summary.csv](reports/tables/11_lead_time_summary.csv) | 25 scope/metric rows with coverage, interval statistics and signed counts |
| [11_lead_time_distribution.csv](reports/tables/11_lead_time_distribution.csv) | 107 exact-day frequency rows with shares of valid observations |
| [11_supplier_lead_time.csv](reports/tables/11_supplier_lead_time.csv) | 825 supplier-scope-metric rows at their native observation grain |
| [11_supplier_product_lead_time.csv](reports/tables/11_supplier_product_lead_time.csv) | 866 observed pair-scope rows with reference, planned timing and valid comparison counts |
| [11_monthly_lead_time.csv](reports/tables/11_monthly_lead_time.csv) | 336 month-scope-metric rows covering 42 months, with partial-month and coverage flags |
| [11_lead_time_exceptions.csv](reports/tables/11_lead_time_exceptions.csv) | Seven invalid expected-receipt-date records with source keys and dates |
| [11_lead_time_validation.csv](reports/tables/11_lead_time_validation.csv) | 451 timing validation controls |
| [11_interval_distributions.png](assets/figures/11_interval_distributions.png) | Exact-day interval distributions, including rare large values |
| [11_supplier_timing.png](assets/figures/11_supplier_timing.png) | Planned median and P90 intervals by major supplier |
| [11_reference_lead_time.png](assets/figures/11_reference_lead_time.png) | Distinct pair alignment and line-weighted signed gaps |
| [11_monthly_timing.png](assets/figures/11_monthly_timing.png) | Monthly order cohorts with boundary flags and gaps |
| [11_scheduling_exceptions.png](assets/figures/11_scheduling_exceptions.png) | Counts of date and reference issues at the native grain |

### Stage 12 — Inventory coverage and stock availability output files

The additional local extracts, `inventory_locations.csv` (1,069 product-location rows) and `locations.csv` (14 location rows), remain in `dataset/processed/` and are excluded from Git.

| Report or figure | Contents |
|:--|:--|
| [12_inventory_summary.csv](reports/tables/12_inventory_summary.csv) | Overall coverage, thresholds, quantity and estimated value |
| [12_product_stock.csv](reports/tables/12_product_stock.csv) | 504 products including missing-record flags, stock gaps and current recorded cost |
| [12_stock_status.csv](reports/tables/12_stock_status.csv) | Six mutually exclusive stock states |
| [12_category_stock.csv](reports/tables/12_category_stock.csv) | Five product categories including Unclassified |
| [12_product_segment_stock.csv](reports/tables/12_product_segment_stock.csv) | Four supply and goods-type segments |
| [12_location_stock.csv](reports/tables/12_location_stock.csv) | All 14 inventory locations with additive quantity and estimated value |
| [12_inventory_location_coverage.csv](reports/tables/12_inventory_location_coverage.csv) | Product counts by number of recorded locations |
| [12_stock_review.csv](reports/tables/12_stock_review.csv) | 141 distinct threshold or coverage review candidates |
| [12_inventory_validation.csv](reports/tables/12_inventory_validation.csv) | 95 validation controls |
| [12_inventory_coverage.png](assets/figures/12_inventory_coverage.png) | Stock coverage and mutually exclusive states |
| [12_category_inventory.png](assets/figures/12_category_inventory.png) | Category coverage and estimated value |
| [12_threshold_comparison.png](assets/figures/12_threshold_comparison.png) | Threshold rates by covered category and segment |
| [12_inventory_by_location.png](assets/figures/12_inventory_by_location.png) | Recorded quantity and estimated value by location |
| [12_stock_review.png](assets/figures/12_stock_review.png) | Product-location distribution and largest safety-stock gaps |
| [12_inventory_valuation_coverage.png](assets/figures/12_inventory_valuation_coverage.png) | Zero-cost positive stock, positive valuation, zero stock and missing inventory |

### Stage 13 — ABC inventory output files

| Report | Contents |
|:--|:--|
| [13_product_abc.csv](reports/tables/13_product_abc.csv) | Product-level classes, ranks and review flags |
| [13_abc_summary.csv](reports/tables/13_abc_summary.csv) | Inventory class totals |
| [13_abc_by_category.csv](reports/tables/13_abc_by_category.csv) | Category and inventory class totals |
| [13_abc_purchase_comparison.csv](reports/tables/13_abc_purchase_comparison.csv) | Cross-classification counts and values |
| [13_purchase_abc_summary.csv](reports/tables/13_purchase_abc_summary.csv) | Historical purchase ABC totals |
| [13_abc_stock_review.csv](reports/tables/13_abc_stock_review.csv) | Products requiring threshold, coverage or cost review |
| [13_abc_validation.csv](reports/tables/13_abc_validation.csv) | Report-level reconciliation checks |

### Stage 14 — XYZ inventory output files

| File | Contents |
|:--|:--|
| `14_transaction_source.csv` | SQL and CSV source/type totals and date ranges |
| `14_activity_calendar.csv` | Monthly transaction coverage and boundary flags |
| `14_monthly_product_activity.csv` | Zero-inclusive product/type/month grid |
| `14_product_xyz.csv` | Product metrics and classes for each stream and window |
| `14_xyz_summary.csv` | Class counts, values and threshold alerts |
| `14_abc_xyz_matrix.csv` | Inventory and procurement ABC–XYZ cross-classifications |
| `14_xyz_window_comparison.csv` | Classification changes between windows |
| `14_xyz_review.csv` | Product-level activity, financial and stock review fields |
| `14_xyz_validation.csv` | Source, coverage and rollup checks |
| `14_xyz_population.png` | Recent XYZ populations by stream |
| `14_cv_intermittency.png` | CV versus zero-month share |
| `14_abc_xyz_matrix.png` | Inventory ABC and sales XYZ |
| `14_purchase_abc_xyz_matrix.png` | Historical purchase ABC and purchase XYZ |
| `14_xyz_window_sensitivity.png` | Share of products changing XYZ class |
| `14_transaction_activity_calendar.png` | Recorded transaction coverage over time |
| `14_coverage_window_comparison.csv` | Product-level ten-month sensitivity results |
| `14_coverage_window_summary.csv` | Class counts and changes in the supplementary window |
| `14_independent_review.csv` | 59 additional report-level checks |
| `14_xyz_coverage_sensitivity.png` | Comparison of ten- and twelve-month classes |

### Stage 16 — EOQ and replenishment cost output files

| File | Contents |
|:--|:--|
| `16_eoq_eligibility.csv` | Eight window and observed exclusive eligibility-state counts |
| `16_eoq_product_review.csv` | 1,008 product-window records including excluded products and stock/purchase context |
| `16_eoq_scenarios.csv` | 756 eligible product-window-cost scenarios |
| `16_eoq_scenario_summary.csv` | 18 window and cost-assumption rollups |
| `16_eoq_policy_comparison.csv` | 252 product-window-lot-policy comparisons |
| `16_eoq_window_sensitivity.csv` | 504 matched product records across the two windows |
| `16_eoq_cost_curve.csv` | 171 lot-quantity observations for the three illustrative products |
| `16_eoq_validation.csv` | 62 validation checks |
| `16_eoq_eligibility.png` | Product eligibility by sales observation window |
| `16_eoq_baseline.png` | Modeled lot size and cycle length |
| `16_eoq_cost_curves.png` | Ordering/holding-cost trade-off for three products |
| `16_eoq_cost_sensitivity.png` | Sensitivity to nine cost-input assumptions |
| `16_eoq_policy_comparison.png` | Cost components and product-level premiums |
| `16_eoq_purchase_history_context.png` | Completed purchasing evidence and historical line quantities |
| `16_eoq_window_sensitivity.png` | Matched EOQ changes across sales windows |
| [16_eoq_methodology.md](reports/notes/16_eoq_methodology.md) | Definitions, assumptions, limitations and verified run summary |

### Stage 17 — Inventory turnover and efficiency output files

| Report | Contents | Reference rows |
|:--|:--|--:|
| [Products](reports/tables/17_turnover_products.csv) | One record per product and sales window | 1,008 |
| [Coverage](reports/tables/17_turnover_coverage.csv) | Mutually exclusive coverage groups by window | 12 |
| [Summary](reports/tables/17_turnover_summary.csv) | Population, value, weighted ratio and days of cover by scope | 10 |
| [Segments](reports/tables/17_turnover_segments.csv) | Category, ABC, XYZ, supply type and sales velocity by scope and window | 98 |
| [Review](reports/tables/17_turnover_review.csv) | Primary review reason and value rank by product | 504 |
| [Window sensitivity](reports/tables/17_turnover_window_sensitivity.csv) | Matched products with changes in ratios and cover | 504 |
| [Policy detail](reports/tables/17_turnover_policy_products.csv) | Product, window and lot rule | 252 |
| [Policy summary](reports/tables/17_turnover_policy_summary.csv) | Average modeled stock value, turns, days and annual cost | 6 |
| [Accounting](reports/tables/17_turnover_accounting.csv) | Optional product-level ledger calculation | 0 |
| [Validation](reports/tables/17_turnover_validation.csv) | Control results for the reference run | 88 |

The [analysis section](#inventory-turnover-and-inventory-efficiency-stage-17) includes all seven figures. The [English report](reports/notes/17_inventory_turnover.md) and [Persian run guide](reports/notes/17_run_FA.md) provide additional detail.

### Stage 18 — Slow-moving and non-moving inventory output files

| Report | Contents | Reference rows |
|:--|:--|--:|
| [Product register](reports/tables/18_inventory_movement.csv) | All products with sales, stock, work orders and review status | 504 |
| [Sales recency](reports/tables/18_sales_recency.csv) | Observed sale dates, minimum and maximum gaps and date precision | 504 |
| [Movement summary](reports/tables/18_movement_summary.csv) | Counts and values by final class | 6 |
| [ABC matrix](reports/tables/18_abc_movement_matrix.csv) | Inventory class by movement class, including empty cells | 18 |
| [Value breakdowns](reports/tables/18_inventory_exposure.csv) | Filter by one dimension at a time before totaling values | 27 |
| [No recent sales](reports/tables/18_no_recent_sales.csv) | No recorded sale in the primary ten months | 81 |
| [Non-moving candidates](reports/tables/18_non_moving_products.csv) | Known sales gap strictly above 365 days | 41 |
| [Active review list](reports/tables/18_slow_moving_products.csv) | Products with recent sales that still trigger review | 45 |
| [Pareto ranking](reports/tables/18_inventory_pareto.csv) | Stock value rank and cumulative share of reviewed value | 126 |
| [Priority queue](reports/tables/18_review_priorities.csv) | Operational rank, suggested team and action | 126 |
| [Scenario summary](reports/tables/18_movement_sensitivity.csv) | Review totals and changes against baseline | 7 |
| [Scenario detail](reports/tables/18_sensitivity_products.csv) | One row per valued product and scenario | 1,596 |
| [Validation](reports/tables/18_movement_validation.csv) | Checks for the standalone reference run | 53 |

The [stage 18 analysis](#slow-moving-and-non-moving-inventory-risk-analysis-stage-18) includes all ten figures. Download the [interactive review queue](reports/18_inventory_review.html) and open it locally in a browser. Filter by priority, ABC class, owner or movement, then select a product for the evidence behind its rank. The Pareto cutoff always refers to the full queue.

### Stage 19 — Excess inventory and stockout risk output files

| Reference report | Rows | Contents |
|:--|--:|:--|
| [19_inventory_coverage.csv](reports/tables/19_inventory_coverage.csv) | 504 | Stock and sales coverage |
| [19_inventory_risk.csv](reports/tables/19_inventory_risk.csv) | 504 | Catalog eligibility and baseline status |
| [19_target_inventory.csv](reports/tables/19_target_inventory.csv) | 102 | Baseline targets and buffers |
| [19_abc_risk_matrix.csv](reports/tables/19_abc_risk_matrix.csv) | 20 | ABC class by risk group |
| [19_category_risk.csv](reports/tables/19_category_risk.csv) | 3 | Gross gaps by category |
| [19_excess_inventory.csv](reports/tables/19_excess_inventory.csv) | 70 | Above-target products |
| [19_inventory_shortfall.csv](reports/tables/19_inventory_shortfall.csv) | 31 | All below-target products |
| [19_stockout_risk.csv](reports/tables/19_stockout_risk.csv) | 18 | Lead-time risk in at least one case |
| [19_scenario_analysis.csv](reports/tables/19_scenario_analysis.csv) | 714 | Product and scenario combinations |
| [19_scenario_summary.csv](reports/tables/19_scenario_summary.csv) | 7 | One row per scenario |
| [19_inventory_actions.csv](reports/tables/19_inventory_actions.csv) | 102 | One ranked action per product |
| [19_inventory_validation.csv](reports/tables/19_inventory_validation.csv) | 63 | Reference checks |

### Stage 20 — Working capital output files

[Analysis](reports/notes/20_capital.md) · [Persian run guide](20_run_FA.md)

| Report | Reference rows | Use |
|---|---:|---|
| [20_products.csv](reports/tables/20_products.csv) | 102 | Product limits and owners |
| [20_categories.csv](reports/tables/20_categories.csv) | 3 | Financial impact by category |
| [20_funding.csv](reports/tables/20_funding.csv) | 31 | Baseline replenishment needs |
| [20_policies.csv](reports/tables/20_policies.csv) | 5 | Five reduction policies |
| [20_holding_cost.csv](reports/tables/20_holding_cost.csv) | 25 | Annual rate sensitivity |
| [20_stress.csv](reports/tables/20_stress.csv) | 35 | Fixed plans under seven scenarios |
| [20_pilot.csv](reports/tables/20_pilot.csv) | 42 | Ranked reduction candidates |
| [20_validation.csv](reports/tables/20_validation.csv) | 69 | Input and model checks |

### Stage 22 — Demand forecasting output files

[Analysis notes](reports/notes/22_demand_forecasting.md) · [Planning priorities](reports/tables/22_review_queue.csv) · [Reproduction guide](22_run_FA.md)

| Output | Description |
|:--|:--|
| [22_calendar.csv](reports/tables/22_calendar.csv) | Monthly source coverage and cutoff decisions |
| [22_monthly_demand.csv](reports/tables/22_monthly_demand.csv) | Recorded sales by product and month |
| [22_scope.csv](reports/tables/22_scope.csv) | Product eligibility and scope |
| [22_demand_patterns.csv](reports/tables/22_demand_patterns.csv) | Recent sales intervals and variability |
| [22_backtest.csv](reports/tables/22_backtest.csv) | Candidate forecasts and training cutoffs by month |
| [22_model_selection.csv](reports/tables/22_model_selection.csv) | Model chosen per product before the holdout |
| [22_selected_holdout.csv](reports/tables/22_selected_holdout.csv) | Selected forecasts and actual sales in the test window |
| [22_model_accuracy.csv](reports/tables/22_model_accuracy.csv) | Holdout errors and coverage for eight candidates and the selection strategy |
| [22_matched_models.csv](reports/tables/22_matched_models.csv) | MA3 comparison on matching rows in both periods |
| [22_monthly_accuracy.csv](reports/tables/22_monthly_accuracy.csv) | Monthly volumes, errors and bias |
| [22_product_accuracy.csv](reports/tables/22_product_accuracy.csv) | Selected model performance by product |
| [22_category_accuracy.csv](reports/tables/22_category_accuracy.csv) | MA3 and selected strategy by category and scope |
| [22_sparse_model_accuracy.csv](reports/tables/22_sparse_model_accuracy.csv) | Matched sparse-sales model results |
| [22_multihorizon_backtest.csv](reports/tables/22_multihorizon_backtest.csv) | Fixed-origin forecasts and observations |
| [22_multihorizon_accuracy.csv](reports/tables/22_multihorizon_accuracy.csv) | Forecast error for each of three horizons |
| [22_ma3_forecast.csv](reports/tables/22_ma3_forecast.csv) | June–August projections from the three-month average |
| [22_future_forecast.csv](reports/tables/22_future_forecast.csv) | June–August projections from the selected methods |
| [22_inventory_plan.csv](reports/tables/22_inventory_plan.csv) | MA3 thresholds, stock and order-point comparisons |
| [22_inventory_categories.csv](reports/tables/22_inventory_categories.csv) | Baseline target gaps and lead-time flags by category |
| [22_risk_matrix.csv](reports/tables/22_risk_matrix.csv) | Inventory class and baseline risk by number and value |
| [22_buffer_sensitivity.csv](reports/tables/22_buffer_sensitivity.csv) | Four alternative safety stock multipliers |
| [22_inventory_scenarios.csv](reports/tables/22_inventory_scenarios.csv) | MA3 product results under six conditions |
| [22_scenario_summary.csv](reports/tables/22_scenario_summary.csv) | MA3 scenario totals |
| [22_excess_matrix.csv](reports/tables/22_excess_matrix.csv) | Above-target quantities and values by class and scenario |
| [22_inventory_strategy_scenarios.csv](reports/tables/22_inventory_strategy_scenarios.csv) | Product detail for both strategies across all six cases |
| [22_inventory_strategy_comparison.csv](reports/tables/22_inventory_strategy_comparison.csv) | Totals for the 12 strategy and scenario combinations |
| [22_review_queue.csv](reports/tables/22_review_queue.csv) | Priority, owner, whole-unit gaps and persistent excess |
| [22_validation.csv](reports/tables/22_validation.csv) | Results of 36 input and output checks |

### Stage 23 — Inventory policy output files

| Output | Description |
|:--|:--|
| [23_final_plan.csv](reports/tables/23_final_plan.csv) | Start here. One decision per product, with owners and retest flags |
| [23_final_scenarios.csv](reports/tables/23_final_scenarios.csv) | Final three policies under seven scenarios |
| [23_final_detail.csv](reports/tables/23_final_detail.csv) | All product, scenario and policy combinations |
| [23_integer_search.csv](reports/tables/23_integer_search.csv) | Integer thresholds at six fill requirements |
| [23_final_frontier.csv](reports/tables/23_final_frontier.csv) | Portfolio cost by service requirement |
| [23_final_prices.csv](reports/tables/23_final_prices.csv) | Annual differences and break-even fees with settings fixed |
| [23_final_paths.csv](reports/tables/23_final_paths.csv) | Independent paired portfolio outcomes |
| [23_refined_validation.csv](reports/tables/23_refined_validation.csv) | 17 final checks |
| [23_inputs.csv](reports/tables/23_inputs.csv) | Recorded stock, demand, costs, error scale and integer EOQ |
| [23_scenarios.csv](reports/tables/23_scenarios.csv) | First-pass assumptions and random seed |
| [23_search.csv](reports/tables/23_search.csv) | First-pass candidate grid |
| [23_portfolio.csv](reports/tables/23_portfolio.csv) | First-pass comparison of six strategies |
| [23_policy_detail.csv](reports/tables/23_policy_detail.csv) | First-pass results by product and case |
| [23_policy_mix.csv](reports/tables/23_policy_mix.csv) | First-pass lot and review mix |
| [23_categories.csv](reports/tables/23_categories.csv) | First-pass category comparisons |
| [23_recommendations.csv](reports/tables/23_recommendations.csv) | Initial decisions retained for audit |
| [23_cost_sensitivity.csv](reports/tables/23_cost_sensitivity.csv) | First-pass grid repriced at nine cost settings |
| [23_service_frontier.csv](reports/tables/23_service_frontier.csv) | First-pass cost by service screen and feasibility flag |
| [23_paths.csv](reports/tables/23_paths.csv) | First-pass paired portfolio outcomes |
| [23_exposure.csv](reports/tables/23_exposure.csv) | Opening stock check without inbound receipts |
| [23_validation.csv](reports/tables/23_validation.csv) | 25 checks on first-pass outputs |

## Run locally
### 1. Restore the database

- Install [SQL Server Developer](https://www.microsoft.com/en-us/sql-server/sql-server-downloads) (2022 or newer) and [SQL Server Management Studio](https://learn.microsoft.com/en-us/ssms/install/install).
- Download the full AdventureWorks2022 backup from the dataset link above.
- Connect to the local SQL Server instance in SSMS using Windows Authentication.
- In Object Explorer, right-click **Databases → Restore Database**. Select **Device**, add the backup file and restore it under the name `AdventureWorks2022`.
- Open `sql/01_data_understanding.sql`, select `AdventureWorks2022` in the database selector and run the script.

DataGrip can also be used as a SQL client once the database has been restored. Neither SSMS nor DataGrip replaces the SQL Server database engine.

### 2. Set up Python

Install [Microsoft ODBC Driver 18 for SQL Server](https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server), then install the project dependencies in the Python environment used by the IDE:

```bash
pip install -r requirements.txt
```

### 3. Export the initial reports

Open `scripts/01_export_data_understanding.py` and set the connection parameters:

```python
SERVER = r"tcp:localhost,1433"
DATABASE = "AdventureWorks2022"
```

The example uses Windows Authentication and the local SQL Server TCP port 1433. Change the host and port to match the actual instance if necessary. The trusted-certificate setting is intended for local development.

Run the script directly from PyCharm, or from the repository root:

```bash
python scripts/01_export_data_understanding.py
```

The script executes the SQL file and exports nine CSV reports to `reports/tables/`. The source tables are not modified.

### 4. Run the data quality assessment

Use the same connection settings in `scripts/02_export_data_quality.py`. Run the file in PyCharm after the first stage, or run:

```bash
python scripts/02_export_data_quality.py
```

The Python script executes `sql/02_data_quality.sql` and exports the seven quality reports to `reports/tables/`. The query can also be executed directly from SSMS or DataGrip using the AdventureWorks2022 database. The source remains read-only. Check the findings CSVs before joining tables or deciding how to handle missing values.

### 5. Inspect relationships and generate figures

Use the same database connection settings in `scripts/03_export_table_relationships.py`. Run the file in PyCharm to export all seven stage 03 reports. The SQL script reads key metadata and source tables without modifying them.

After the reports have been generated, run `scripts/03_plot_relationships.py` in PyCharm. This script reads the CSV reports and saves five PNG figures to `assets/figures/`. It does not need a database connection. The plotting dependencies are already listed in `requirements.txt`.

### 6. Build the prepared datasets

Run `scripts/04_export_prepared_data.py` in PyCharm using the same SQL Server connection settings. The script executes `sql/04_data_preparation.sql`, validates each result's key and row count against its source, then exports the five datasets to `dataset/processed/` and two small reports to `reports/tables/`.

Review the preparation summary before analyzing the exports. The five prepared CSV files remain local; they can be regenerated from the original database. Run `scripts/04_plot_preparation.py` to recreate the inventory coverage figure from the profile report.

### 7. Reconcile the prepared datasets

Run `scripts/05_reconcile_prepared_data.py` in PyCharm after stage 04. It reads the five existing CSV datasets and the raw source records from AdventureWorks2022, independently reconstructs the expected values, and writes four reconciliation reports to `reports/tables/`. The prepared files remain unchanged.

Review all failed checks or individual differences before proceeding to KPI calculations. A successful run reports five datasets, 94 control totals and 17 integrity checks passed, with zero row-difference records. Run `scripts/05_plot_reconciliation.py` to recreate the status-level rejection figure from the reconciled control totals.

### 8. Calculate procurement KPIs

Run `scripts/06_analyze_procurement_kpis.py` in PyCharm after the reconciliation stage. It reads `dataset/processed/purchase_orders.csv` and `dataset/processed/purchase_order_lines.csv`, checks that keys, statuses and control totals reconcile, and writes five CSV reports to `reports/tables/`. Then run `scripts/06_plot_procurement_kpis.py` to generate four PNG figures in `assets/figures/`. Neither script needs a database connection.

### 9. Analyze procurement trends

After stage 06, run `scripts/07_analyze_procurement_trends.py` in PyCharm. It reads `dataset/processed/purchase_orders.csv` and the stage 06 KPI baseline, generates six time-series reports and checks 22 additive controls. Run `scripts/07_plot_procurement_trends.py` next to reproduce the five PNG figures. Neither script connects to SQL Server.

### 10. Analyze product and category spend

After stage 07, run `scripts/08_analyze_product_spend.py` in PyCharm. It reads `dataset/processed/purchase_order_lines.csv` and the stage 03, 06 and 07 control reports; it writes seven CSV reports to `reports/tables/`. Review the 106 spend validation checks before running `scripts/08_plot_product_spend.py`, which creates five figures. Neither script requires a connection to SQL Server.

### 11. Analyze supplier performance

Run `scripts/09_analyze_supplier_performance.py` after stage 08. It reads `dataset/processed/purchase_orders.csv`, `purchase_order_lines.csv` and `suppliers.csv` alongside the stage 04, 06 and 08 control reports. Review the 142 control results and the five supplier reports in `reports/tables/`. Then run `scripts/09_plot_supplier_performance.py` to recreate the five figures. Neither script connects to SQL Server.

### 12. Analyze supplier quality and rejection

Run `scripts/10_analyze_supplier_quality.py` in PyCharm after stage 09. It reads `dataset/processed/purchase_order_lines.csv` together with the stage 06 procurement and status KPIs, stage 07 monthly reports, stage 08 product-spend report and stage 09 supplier-performance report. Review the 284 validation checks and seven quality reports in `reports/tables/`. Then run `scripts/10_plot_supplier_quality.py` to recreate the six quality charts in `assets/figures/`. Neither script needs a database connection.

### 13. Analyze lead time and planned delivery intervals

Run `scripts/11_analyze_lead_time.py` in PyCharm after stage 10. It reads the prepared purchase orders and lines, the stage 04 preparation profile, stage 06 KPI/status reports, stage 07 monthly report, stage 09 supplier performance and stage 10 supplier–product quality report. Review the 451 controls and seven timing CSVs in `reports/tables/`. Then run `scripts/11_plot_lead_time.py` to recreate the five timing figures in `assets/figures/`. Neither script needs a database connection.

### 14. Analyze inventory coverage and stock availability

After stage 11, run `scripts/12_export_inventory_locations.py` in PyCharm with the same SQL Server connection used in the preparation stage. It exports the two additional read-only location datasets without replacing the five stage 04 datasets. Run `scripts/12_analyze_inventory.py` to validate the product and location aggregates and generate nine CSV reports. Check that all 95 validation controls pass, then run `scripts/12_plot_inventory.py` to reproduce the six figures. The analysis and plotting scripts do not connect to SQL Server.

### 15. Classify inventory by ABC

Run `scripts/13_analyze_abc_inventory.py` in PyCharm using `08_product_spend.csv`, `12_product_stock.csv` and `12_inventory_summary.csv` from `reports/tables/`. Review the seven CSV reports and confirm that all validation checks pass. Run `scripts/13_plot_abc_inventory.py` to generate five PNG figures. No database connection is required.

### 16. Classify historical product activity by XYZ

Run `scripts/14_export_transaction_history.py` using the local SQL Server connection (adjust SERVER if necessary). This performs read-only queries and saves `transaction_history.csv` and `transaction_history_controls.csv` under `dataset/processed/`. Next, run `scripts/14_analyze_xyz_inventory.py`, which requires the three existing stage 13 reports: product ABC, ABC summary and ABC validation. Check the stage 14 validation report before running `scripts/14_plot_xyz_inventory.py`. The analysis and plotting steps do not connect to SQL Server. Keep the two raw extracts local and do not commit them to Git. Run `14_check_window_coverage.py` and `14_verify_xyz_reports.py` for the supplementary sensitivity and report-level checks.

### 17. Model economic order quantities and replenishment costs (stage 16)

Ensure the stage 08 and 12 reports and the preceding stage 15 daily-demand, replenishment-scenario and validation CSVs are in `reports/tables/`. In PyCharm, run `scripts/16_analyze_eoq.py`; verify that the 62 checks in `16_eoq_validation.csv` pass. Then run `scripts/16_plot_eoq.py` to recreate the seven PNG figures in `assets/figures/`. Both scripts use paths relative to their own location and require no command-line arguments or database connection. Order-event costs and holding rates are configurable at the top of the analysis script; keep the baseline in the configured grids. See [the methodology notes](reports/notes/16_eoq_methodology.md) for the inputs and assumptions.

### 18. Analyze inventory turnover and efficiency (stage 17)

In PyCharm, run `scripts/17_analyze_inventory_turnover.py` with `16_eoq_product_review.csv`, `16_eoq_policy_comparison.csv` and `16_eoq_validation.csv` in `reports/tables/`. Confirm that all checks in `17_turnover_validation.csv` pass. Then run `scripts/17_plot_inventory_turnover.py` to generate seven PNG figures in `assets/figures/`. Neither script requires a database connection or command-line arguments.

For accounting turnover, copy the [CSV template](reports/notes/17_accounting_input_template.csv) to `dataset/processed/17_accounting_input.csv` and populate it with one row per known product for a common period. Use inclusive dates in `YYYY-MM-DD` format and nonnegative COGS and inventory balances in one currency on the same valuation basis. Omit the input file to reproduce the reference run. Keep private ledger data and any derived accounting results out of public commits.

### 19. Review slow-moving and non-moving stock (stage 18)

In PyCharm, run [18_analyze_inventory_movement.py](scripts/18_analyze_inventory_movement.py), verify that every row in [validation](reports/tables/18_movement_validation.csv) passes and run [18_plot_inventory_movement.py](scripts/18_plot_inventory_movement.py). Keep the HTML template beside the scripts and retain the reference folder in both modes. See the [Persian run guide](18_run_FA.md) for setup.

- **Reference run.** Set `INPUT_MODE` to `"reference"` to reproduce the figures above from the three files in `reference/18_inputs/`. This runs 53 checks without SQL Server.
- **Project run.** The default `"auto"` mode uses `14_monthly_product_activity.csv`, `16_eoq_product_review.csv`, `17_turnover_products.csv` and `17_turnover_validation.csv` in `reports/tables/`. With all four files present it runs 54 checks. With none it uses the reference inputs. A partial set stops the run.
- **Optional date enrichment.** For a project run, configure the local connection in [18_export_product_context.py](scripts/18_export_product_context.py) and run it first. The analysis reads `dataset/processed/18_product_context.csv` and performs three additional checks. Exact dates may change the classification of borderline products. Keep the extract local. Review the embedded product data in the dashboard before publishing a new run.

### 20. Compare inventory targets and stockout risks (stage 19)

Run [19_analyze_inventory_risk.py](scripts/19_analyze_inventory_risk.py) with pandas and NumPy. Check that every [validation row](reports/tables/19_inventory_validation.csv) passes. Then run [19_plot_inventory_risk.py](scripts/19_plot_inventory_risk.py) with Matplotlib and open the downloaded dashboard locally.

Set `MODE` to `reference` for the bundled inputs. The default `auto` mode uses `16_eoq_product_review.csv`, `16_eoq_validation.csv`, `18_inventory_movement.csv` and `18_movement_validation.csv` from `reports/tables/` when all four exist. A partial set stops the run. With none present the script uses the reference inputs. Rerunning replaces stage 19 outputs.

### 21. Assess working capital (stage 20)

Run [20_working_capital.py](scripts/20_working_capital.py) in PyCharm with pandas and NumPy, verify the validation report and run [20_plot_capital.py](scripts/20_plot_capital.py) with Matplotlib. The default `auto` mode uses `19_scenario_analysis.csv`, `19_scenario_summary.csv` and `19_inventory_validation.csv` in `reports/tables/`. A partial set stops the run. With none present the script uses the bundled inputs. Set `MODE` to `reference` to reproduce the figures independently.

### 22. Forecast recorded sales and plan inventory (stage 22)

From the repository root, use a Python environment with NumPy, pandas and Matplotlib. The default `MODE = "auto"` in the analysis script uses all six project inputs when available and the packaged reference inputs when none are present. A partial set stops the run. Set `MODE = "reference"` to reproduce the packaged results independently of earlier stages.

```bash
python scripts/22_analyze_demand_forecasting.py
python tests/test_22_forecasting.py
python scripts/22_plot_demand_forecasting.py
```

Check for 36 passes in the [validation report](reports/tables/22_validation.csv), 20 passing [numerical controls](tests/test_22_forecasting.py), 28 CSV reports and 19 PNG charts. The [SQL query](sql/22_monthly_recorded_sales.sql) provides an optional source comparison. The reference run works without SQL Server or Power BI. [Persian instructions for PyCharm](22_run_FA.md).

### 23. Simulate and optimize inventory policies

Run from the root with a Python environment containing NumPy, pandas and Matplotlib. The default auto mode reads the four Stage 22 files together from reports/tables or uses the bundled reference set when all are absent. A partial set stops the run. Set MODE to "reference" in the simulation script to force the bundled data. No database or Power BI connection is needed.

```bash
python -m pip install -r requirements-stage23.txt
python scripts/23_simulate_inventory.py
python scripts/23_refine_inventory.py
python tests/test_23_inventory.py
python scripts/23_plot_inventory.py
python scripts/23_policy_dashboard.py
```

The packaged run passed 42 output checks and [eight tests](tests/test_23_inventory.py). Download and open [23_policy_dashboard.html](23_policy_dashboard.html) locally to filter products and reprice the frozen rules. [Persian instructions](23_run_FA.md) explain the files and assumptions.

## Repository structure

| Folder | Contents |
|:--|:--|
| `dataset/` | Local database backup and data exports, downloaded separately |
| `dataset/processed/` | Five stage 04 analysis datasets, two stage 12 location extracts and two stage 14 transaction extracts (excluded from Git) |
| `sql/` | Numbered T-SQL inspection and analysis queries |
| `scripts/` | Python scripts for database access, report exports and further analysis |
| `reports/tables/` | Numbered CSV reports |
| `reports/notes/` | Analysis notes and metric definitions |
| `reports/` | Offline HTML inventory review and risk dashboards |
| `reference/18_inputs/` | Stage 18 sample inputs for reproducible offline analysis |
| `reference/20_inputs/` | Stage 19 inputs for offline working capital analysis |
| `reference/19_inputs/` | Stage 19 product and movement inputs for offline analysis |
| `assets/figures/` | Numbered PNG figures, including seven EOQ charts, seven inventory efficiency charts, ten inventory movement charts, twelve risk charts and six working capital charts from stages 16–20 |
| `powerbi/` | Stage 21 report, semantic model and DAX reference |
| `reference/22_inputs/` | Validated Stage 14 and 19 inputs for offline forecasting |
| `reference/23_inputs/` | Stage 22 reference files for policy simulation |
| `tests/` | Stage 22 numerical controls and Stage 23 simulation tests |

The original database backup and local database files are excluded from Git. The small CSV reports are retained alongside the analysis code so the results can be reviewed and reproduced.

## Maintainer

[Mehdi Hashemi](https://github.com/mehdi-hashemi-01)
