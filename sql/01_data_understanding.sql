SET NOCOUNT ON;

IF OBJECT_ID('Purchasing.PurchaseOrderHeader', 'U') IS NULL
    THROW 50001, 'Select the full AdventureWorks database before running this script.', 1;

-- Database information
SELECT
    DB_NAME() AS database_name,
    CAST(SERVERPROPERTY('ProductVersion') AS varchar(32)) AS sql_server_version;

-- Exact row counts for the tables used in the analysis
SELECT 'Purchasing.Vendor' AS table_name, COUNT_BIG(*) AS row_count
FROM Purchasing.Vendor
UNION ALL
SELECT 'Purchasing.PurchaseOrderHeader', COUNT_BIG(*)
FROM Purchasing.PurchaseOrderHeader
UNION ALL
SELECT 'Purchasing.PurchaseOrderDetail', COUNT_BIG(*)
FROM Purchasing.PurchaseOrderDetail
UNION ALL
SELECT 'Purchasing.ProductVendor', COUNT_BIG(*)
FROM Purchasing.ProductVendor
UNION ALL
SELECT 'Production.Product', COUNT_BIG(*)
FROM Production.Product
UNION ALL
SELECT 'Production.ProductCategory', COUNT_BIG(*)
FROM Production.ProductCategory
UNION ALL
SELECT 'Production.ProductSubcategory', COUNT_BIG(*)
FROM Production.ProductSubcategory
UNION ALL
SELECT 'Production.ProductInventory', COUNT_BIG(*)
FROM Production.ProductInventory
UNION ALL
SELECT 'Production.Location', COUNT_BIG(*)
FROM Production.Location
UNION ALL
SELECT 'Production.TransactionHistory', COUNT_BIG(*)
FROM Production.TransactionHistory
UNION ALL
SELECT 'Production.TransactionHistoryArchive', COUNT_BIG(*)
FROM Production.TransactionHistoryArchive
UNION ALL
SELECT 'Production.WorkOrder', COUNT_BIG(*)
FROM Production.WorkOrder
ORDER BY table_name;

-- Column names and declared data types
SELECT
    TABLE_SCHEMA AS schema_name,
    TABLE_NAME AS table_name,
    ORDINAL_POSITION AS column_position,
    COLUMN_NAME AS column_name,
    DATA_TYPE AS data_type,
    IS_NULLABLE AS is_nullable,
    CHARACTER_MAXIMUM_LENGTH AS max_length,
    NUMERIC_PRECISION AS numeric_precision,
    NUMERIC_SCALE AS numeric_scale
FROM INFORMATION_SCHEMA.COLUMNS
WHERE
    (TABLE_SCHEMA = 'Purchasing' AND TABLE_NAME IN (
        'Vendor', 'PurchaseOrderHeader', 'PurchaseOrderDetail', 'ProductVendor'
    ))
    OR
    (TABLE_SCHEMA = 'Production' AND TABLE_NAME IN (
        'Product', 'ProductCategory', 'ProductSubcategory', 'ProductInventory',
        'Location', 'TransactionHistory', 'TransactionHistoryArchive', 'WorkOrder'
    ))
ORDER BY TABLE_SCHEMA, TABLE_NAME, ORDINAL_POSITION;

-- Date ranges
SELECT 'PurchaseOrderHeader.OrderDate' AS date_field,
    MIN(OrderDate) AS first_date,
    MAX(OrderDate) AS last_date,
    COUNT_BIG(OrderDate) AS non_null_dates
FROM Purchasing.PurchaseOrderHeader
UNION ALL
SELECT 'PurchaseOrderHeader.ShipDate',
    MIN(ShipDate), MAX(ShipDate), COUNT_BIG(ShipDate)
FROM Purchasing.PurchaseOrderHeader
UNION ALL
SELECT 'PurchaseOrderDetail.DueDate',
    MIN(DueDate), MAX(DueDate), COUNT_BIG(DueDate)
FROM Purchasing.PurchaseOrderDetail
UNION ALL
SELECT 'TransactionHistory.TransactionDate',
    MIN(TransactionDate), MAX(TransactionDate), COUNT_BIG(TransactionDate)
FROM Production.TransactionHistory
UNION ALL
SELECT 'TransactionHistoryArchive.TransactionDate',
    MIN(TransactionDate), MAX(TransactionDate), COUNT_BIG(TransactionDate)
FROM Production.TransactionHistoryArchive
UNION ALL
SELECT 'WorkOrder.StartDate',
    MIN(StartDate), MAX(StartDate), COUNT_BIG(StartDate)
FROM Production.WorkOrder;

-- Inspect purchase order status before deciding which orders to include.
SELECT Status AS order_status, COUNT_BIG(*) AS order_count
FROM Purchasing.PurchaseOrderHeader
GROUP BY Status
ORDER BY Status;

SELECT TOP (5)
    PurchaseOrderID, VendorID, Status, OrderDate, ShipDate,
    SubTotal, TaxAmt, Freight, TotalDue
FROM Purchasing.PurchaseOrderHeader
ORDER BY PurchaseOrderID;

SELECT TOP (5)
    PurchaseOrderID, PurchaseOrderDetailID, ProductID, DueDate,
    OrderQty, UnitPrice, LineTotal, ReceivedQty, RejectedQty, StockedQty
FROM Purchasing.PurchaseOrderDetail
ORDER BY PurchaseOrderID, PurchaseOrderDetailID;

SELECT TOP (5)
    BusinessEntityID, Name, CreditRating, PreferredVendorStatus, ActiveFlag
FROM Purchasing.Vendor
ORDER BY BusinessEntityID;

SELECT TOP (5)
    ProductID, LocationID, Shelf, Bin, Quantity
FROM Production.ProductInventory
ORDER BY ProductID, LocationID;
