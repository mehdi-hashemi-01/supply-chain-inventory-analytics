# Stage 18 — Slow-Moving & Non-Moving Inventory Risk Analysis

**Start with 43 class A products worth $7.65M that had no recorded sales from August 2013 through May 2014.** Split this first review between sales operations (24 products, $5.63M) and production planning (19 products, $2.02M). Their questions differ. Sales operations can check whether replacement models took over. Production planners can verify whether materials still go into active assemblies.

[Open the offline queue](../18_inventory_review.html) · [Review priorities](../tables/18_review_priorities.csv) · [Validation](../tables/18_movement_validation.csv)

## What the data support

The inventory snapshot contains 228 products with positive stock and standard cost, valued at $20,092,679. Another 200 have zero standard cost, four show zero stock and 72 lack a stock record. All 504 remain in the [product register](../tables/18_inventory_movement.csv). The last three groups have separate data checks and contribute no amounts to the value analysis.

The [sales history](../tables/18_sales_recency.csv) covers 37 interior months from May 2011 through May 2014. The 304 days from August 2013 through May 2014 form the primary screen used in Stage 17. The cutoff avoids the thin June and July 2014 sales records. Inventory comes from a single snapshot whose timing cannot be matched to the cutoff. All values use standard cost. The results cannot establish the physical age of stock, actual consumption, obsolescence or cash that could be released.

| Evidence for the 228 products | Products | Stock at cost | Review decision |
|---|---:|---:|---|
| Earlier sales, none in the primary window | 59 | $7,665,097 | Check the last selling period and subsequent activity |
| No positive sales in all 37 months | 22 | $1,215,036 | Verify whether external sales are expected |
| Active and flagged | 45 | $3,253,061 | Compare sales with stock and internal requirements |
| Active and monitored | 102 | $7,959,485 | Recheck in the next cycle |

The first three rows total **126 products and $12,133,194**, or **60.39%** of valued stock. The 81 products without recent sales account for $8.88M. Of the remaining 147 active products, 45 have annualized sales below recorded stock. Sparse sales history applies to 44 of these 45. Treat their ratios cautiously.

![How long since the last sale](../../assets/figures/18_movement_recency.png)

## Why a sale last month can still trigger a review

The screen starts with elapsed days since the last positive sale. The ratio then compares annualized primary-window sales units with snapshot quantity. For example, product 747 sold 191 units over 304 days against 834 recorded units. Its ratio is 191 × 365 ÷ 304 ÷ 834 = **0.275×**. Its last sale was only 30 days before the cutoff. A recency-only rule would miss it and 27 other low-ratio products with sales in the last 30 days.

| Movement | Starting sales gap | Final products | Stock value |
|---|---|---:|---:|
| Fast | 0–30 days | 98 | $7,910,529 |
| Moderate | 31–90 days | 4 | $48,956 |
| Slow | 91–180 days | 41 | $2,864,822 |
| Very slow | 181–365 days | 22 | $1,960,121 |
| Non-moving candidate | More than 365 days since a known sale | 41 | $6,093,215 |
| No history | No sale observed in 37 months | 22 | $1,215,036 |

For active products, a ratio below 1× places an item at least in Slow. Fewer than 30 selling days or fewer than six selling months places it at least in Moderate. The more cautious class applies. The last four classes enter review. These are proposed screening rules. The [class summary](../tables/18_movement_summary.csv) shows the final assignments. Counts by gap alone differ from final counts.

Stage 16 provides exact dates within the primary window. For earlier history, Stage 14 supplies monthly totals. The script reports a minimum gap measured from month-end and a maximum gap from month-start. Eight products worth $977,165 last sold in May 2013. Their gap spans **365–395 days**. The baseline uses 365 and flags the ambiguity. With exact dates, up to eight more products could cross the strict 365-day threshold. All eight already qualify for review. Products without a sale have blank gaps.

![Products by movement](../../assets/figures/18_movement_distribution.png)
![Balances by movement](../../assets/figures/18_movement_value.png)
![Sales gap versus stock at cost](../../assets/figures/18_movement_stock_recency.png)

## ABC and Pareto answer different questions

The [ABC matrix](../tables/18_abc_movement_matrix.csv) uses the existing inventory value classes. The 52 flagged A items hold **$9.96M**, or **82.10%** of the reviewed balance. Within A, 27 products have more than a year since their last recorded sale and hold $5.73M. Seven others have no observed sales history and hold $707,924. Those seven need evidence of a sales channel or internal use before a sales-based conclusion is credible.

![ABC by sales movement](../../assets/figures/18_movement_abc.png)

The [Pareto ranking](../tables/18_inventory_pareto.csv) sorts all 126 flagged balances from largest to smallest, breaking ties by product ID. The first 48 account for 79.36%. Adding **ML Mountain Rear Wheel (824)** brings the first 49 to **$9,714,514, or 80.07%**. The denominator is the reviewed balance. This group includes 40 P1 products and nine P2 products. A team focused on dollar coverage could start here. A team investigating missing sales should start with the P1 queue.

![Pareto curve for the flagged population](../../assets/figures/18_movement_pareto.png)

## Where to start

| Priority | Rule | Products | Stock value |
|---|---|---:|---:|
| P1 | Class A with no sales in the primary window | 43 | $7,652,143 |
| P2 | Other flagged A plus B without recent sales | 21 | $3,198,338 |
| P3 | Remaining flagged B and C | 62 | $1,282,713 |

The [operating queue](../tables/18_review_priorities.csv) orders products by priority, descending value and product ID. It includes the evidence, proposed owner, next action and independent value rank for each product. The [exposure report](../tables/18_inventory_exposure.csv) shows alternative breakdowns of the same inventory. Filter one dimension at a time to avoid counting stock repeatedly.

- **Sales operations.** Thirteen Road-150 and Mountain-100 variants worth $4.14M last sold in May 2012. Start with Road-150 Red, 44 (750), valued at $484,199. Check model replacements, selling dates, transfers and service commitments. A common last-sale month could reflect a lifecycle transition or a coverage break. The reference files cannot establish which.
- **Production planning.** Components account for $4.33M of flagged value, or 98.88% of the category. HL Mountain Frame products 747 and 748 together hold $1.17M. Both have work orders in every primary-window month. Review bills of material, actual material issues and open production needs before changing replenishment. A work order records activity and cannot verify units consumed.
- **Inventory planning.** For the 17 products routed here, compare confirmed orders, lot sizes and unit conversions. Recheck recent transactions before using any screen to revise purchase quantities.

Across the 81 products without recent sales, 32 show work orders, three show purchases and 46 show neither during the same ten months. The [no-recent-sales report](../tables/18_no_recent_sales.csv) keeps all 81. The [strict candidate list](../tables/18_non_moving_products.csv) includes only the 41 with a known gap above 365 days. The [active review list](../tables/18_slow_moving_products.csv) contains the separate 45 still selling.

![Priority by proposed owner](../../assets/figures/18_movement_priorities.png)
![High-value products with sales](../../assets/figures/18_movement_slow.png)
![Category totals and within-category rates](../../assets/figures/18_movement_categories.png)

## How stable is the queue?

| Scenario | Day cutoffs | Ratio floor | Reviewed | Stock value |
|---|---|---:|---:|---:|
| Narrow | 45 / 120 / 240 / 540 | 0.5× | 117 | $11.43M |
| Base | 30 / 90 / 180 / 365 | 1× | 126 | $12.13M |
| Wide | 15 / 60 / 120 / 270 | 2× | 143 | $13.11M |

The 117 products passing the narrow screen remain in both broader queues. Changing only the ratio floor reproduces the change in queue size. Moving only the 90-day boundary to 60 or 120 days leaves membership unchanged. That makes the ratio assumption the first one to test with planners. [Scenario totals](../tables/18_movement_sensitivity.csv) and [product assignments](../tables/18_sensitivity_products.csv) cover seven scenarios.

![Sensitivity to review thresholds](../../assets/figures/18_movement_sensitivity.png)

## Reproduction and limitations

The reference run passed 53 checks. Rebuilding from the prior project reports adds a Stage 17 status check. The optional SQL extract adds three checks and can change exact date classifications and lifecycle routing. This write-up documents the frozen reference run. The two Python scripts regenerate tables, charts and the offline review page. See the [PyCharm guide](../../18_run_FA.md).
