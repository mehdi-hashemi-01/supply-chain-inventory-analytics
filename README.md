<div align="center">

# Supply Chain & Inventory Analytics

**Procurement, supplier performance, stock management and production analysis with AdventureWorks**

![SQL Server](https://img.shields.io/badge/SQL_Server-T--SQL-CC2927?logo=microsoftsqlserver&logoColor=white)
![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![pyodbc](https://img.shields.io/badge/pyodbc-Database_Connectivity-25665B)
[![Dataset](https://img.shields.io/badge/Dataset-AdventureWorks2022-087E8B)](https://learn.microsoft.com/en-us/sql/samples/adventureworks-install-configure)
![Status](https://img.shields.io/badge/Analysis-Step_01_Completed-25665B)

[Overview](#overview) · [Results](#results) · [Business questions](#business-questions) · [Definitions and limitations](#definitions-and-limitations) · [Dataset](#dataset) · [Script guide](#script-guide) · [Run locally](#run-locally)

</div>

## Overview

Buying decisions affect more than the purchase price. Rejected goods, supplier dependencies and insufficient stock can disrupt production, while excess inventory can tie up working capital. I wanted to explore how these problems could be investigated using operational data rather than isolated sales figures.

This project uses the AdventureWorks2022 OLTP database, focusing on purchasing, suppliers, inventory and manufacturing. SQL Server is used to inspect and query the source tables, and Python exports the results into reproducible CSV reports. The analysis is organized into numbered stages so that the findings can be traced back to the original data.

The first stage is complete. It covers **12 source tables, 117 columns and nine exported reports**, including table sizes, date coverage, order statuses and sample records. Procurement spend, supplier rankings, inventory risk and Power BI reporting will be developed after the data quality and relationship checks.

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

The column profile contains 117 declared columns, of which 19 allow null values. A nullable column does not necessarily contain missing data. Actual missing-value counts, duplicate keys and inconsistencies still need to be measured on the full tables.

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

The archive ends on July 30, 2013, and the current transaction history begins on July 31, 2013. The date ranges are consecutive and do not overlap. The two tables provide a useful basis for examining historical transactions after verifying their keys and checking for gaps and duplicates. Their combined row count is not yet a validated count of distinct transactions.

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

All ten sampled rows satisfied the relevant calculation identities. This is an initial spot check, not a full reconciliation of the 4,012 orders and 8,845 lines.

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

## Business questions

| Area | Question |
|:--|:--|
| Procurement | Which vendors, products and categories account for most ordered spend? |
| Purchasing trends | How do order count, ordered quantity and unit price change over time? |
| Supplier quality | Which vendors have high rejection rates among received units? |
| Supplier dependency | How concentrated are purchases, and which products depend on a small supplier base? |
| Purchasing prices | How do observed purchase prices compare with the recorded supplier standard prices? |
| Stock availability | Which products have recorded stock below their product-level thresholds? |
| Inventory value | How much inventory value is concentrated in individual products and locations? |
| ABC classification | Which products account for the largest share of ordered expenditure or estimated stock value? |
| Production | How do work order quantities and scrap vary across products and time? |

### Business implications of the initial inspection

| Observation | Implication for the analysis |
|:--|:--|
| 91.95% of orders are marked complete. | Define the order population before reporting spend and compare status groups separately. |
| An order can contain several lines. | Aggregate header and line amounts at their proper levels to prevent double counting. |
| Stock is distributed across locations. | Compare total product stock with product-level thresholds and retain location-level data for allocation analysis. |
| The purchase history has incomplete boundary years. | Use comparable periods when examining annual changes. |
| Operational history and its archive cover different periods. | Validate transaction keys and combine the tables before calculating historical metrics. |

These observations guide the analysis. They do not yet identify a particular underperforming vendor, establish a stock shortage or quantify potential savings.

## Definitions and limitations

- **Purchase spend:** ordered line value and header totals describe purchase commitments recorded in the source. They do not establish paid expenditure or cash flow. Tax and freight are kept separate from line amounts when required by the metric.
- **Order grain:** header-level measures use `PurchaseOrderID`; detail-level measures use the order and order-line keys. Header totals must not be summed after being repeated across detail rows.
- **Receipt and quality measures:** ordered, received, rejected and stocked quantities measure different outcomes. A received-unit rejection rate should use received units as its denominator and handle zero-receipt cases explicitly.
- **Lead time:** purchase and scheduled dates can support interval analysis. The recorded supplier `AverageLeadTime` is a master-data attribute. Neither establishes actual delivery punctuality without reliable receipt timestamps.
- **Inventory:** `ProductInventory` represents recorded quantities by product and location. Aggregate by product before using product-level safety stock and reorder points. Historical stockouts and inventory turnover require additional evidence, such as historical balances and a suitable flow or cost measure.
- **Valuation:** standard cost multiplied by recorded quantity can provide an estimated inventory valuation. It is not a verified accounting carrying value.
- **Coverage and quality:** the nine initial exports contain metadata, counts and selected samples. Full source-table validation is not yet complete. Transaction types, key uniqueness and quantity definitions must be verified before historical flow analysis.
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

The diagram shows the main join paths used in the project. It is a guide to the analytical model, not a completed foreign-key audit. Product-vendor relationships and product inventory each contain multiple rows per product, so joining them directly to order lines can multiply quantities and spend.

## Script guide

| Script | What to learn | Input | Result to inspect |
|:--|:--|:--|:--|
| [01_data_understanding.sql](sql/01_data_understanding.sql) | Inspect table counts, metadata, date ranges, grouped statuses and source records using T-SQL | AdventureWorks2022 | Nine SQL result sets |
| [01_export_data_understanding.py](scripts/01_export_data_understanding.py) | Connect with pyodbc, execute a SQL batch, read multiple result sets and export CSV reports | SQL script + AdventureWorks2022 | [Table inventory](reports/tables/01_table_inventory.csv) · [Column profile](reports/tables/01_column_profile.csv) · [Date coverage](reports/tables/01_date_coverage.csv) |

### Initial output files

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

## Repository structure

| Folder | Contents |
|:--|:--|
| `dataset/` | Local database backup and data exports, downloaded separately |
| `sql/` | Numbered T-SQL inspection and analysis queries |
| `scripts/` | Python scripts for database access, report exports and further analysis |
| `reports/tables/` | Numbered CSV reports |
| `reports/notes/` | Analysis notes and metric definitions |
| `assets/figures/` | Analysis charts and dashboard previews, added as the analysis progresses |
| `powerbi/` | Power BI report files, reserved for the reporting stage |

The original database backup and local database files are excluded from Git. The small CSV reports are retained alongside the analysis code so the results can be reviewed and reproduced.

## Maintainer

[Mehdi Hashemi](https://github.com/mehdi-hashemi-01)
