SET NOCOUNT ON;

-- 1. Check actual null values in the 19 nullable columns.
WITH null_counts AS (
    SELECT 'Production.Product' AS table_name, 'Color' AS column_name,
        COUNT_BIG(*) AS total_rows, COUNT_BIG(*) - COUNT_BIG(Color) AS null_rows
    FROM Production.Product
    UNION ALL
    SELECT 'Production.Product', 'Size', COUNT_BIG(*), COUNT_BIG(*) - COUNT_BIG(Size)
    FROM Production.Product
    UNION ALL
    SELECT 'Production.Product', 'SizeUnitMeasureCode', COUNT_BIG(*), COUNT_BIG(*) - COUNT_BIG(SizeUnitMeasureCode)
    FROM Production.Product
    UNION ALL
    SELECT 'Production.Product', 'WeightUnitMeasureCode', COUNT_BIG(*), COUNT_BIG(*) - COUNT_BIG(WeightUnitMeasureCode)
    FROM Production.Product
    UNION ALL
    SELECT 'Production.Product', 'Weight', COUNT_BIG(*), COUNT_BIG(*) - COUNT_BIG(Weight)
    FROM Production.Product
    UNION ALL
    SELECT 'Production.Product', 'ProductLine', COUNT_BIG(*), COUNT_BIG(*) - COUNT_BIG(ProductLine)
    FROM Production.Product
    UNION ALL
    SELECT 'Production.Product', 'Class', COUNT_BIG(*), COUNT_BIG(*) - COUNT_BIG(Class)
    FROM Production.Product
    UNION ALL
    SELECT 'Production.Product', 'Style', COUNT_BIG(*), COUNT_BIG(*) - COUNT_BIG(Style)
    FROM Production.Product
    UNION ALL
    SELECT 'Production.Product', 'ProductSubcategoryID', COUNT_BIG(*), COUNT_BIG(*) - COUNT_BIG(ProductSubcategoryID)
    FROM Production.Product
    UNION ALL
    SELECT 'Production.Product', 'ProductModelID', COUNT_BIG(*), COUNT_BIG(*) - COUNT_BIG(ProductModelID)
    FROM Production.Product
    UNION ALL
    SELECT 'Production.Product', 'SellEndDate', COUNT_BIG(*), COUNT_BIG(*) - COUNT_BIG(SellEndDate)
    FROM Production.Product
    UNION ALL
    SELECT 'Production.Product', 'DiscontinuedDate', COUNT_BIG(*), COUNT_BIG(*) - COUNT_BIG(DiscontinuedDate)
    FROM Production.Product
    UNION ALL
    SELECT 'Production.WorkOrder', 'EndDate', COUNT_BIG(*), COUNT_BIG(*) - COUNT_BIG(EndDate)
    FROM Production.WorkOrder
    UNION ALL
    SELECT 'Production.WorkOrder', 'ScrapReasonID', COUNT_BIG(*), COUNT_BIG(*) - COUNT_BIG(ScrapReasonID)
    FROM Production.WorkOrder
    UNION ALL
    SELECT 'Purchasing.ProductVendor', 'LastReceiptCost', COUNT_BIG(*), COUNT_BIG(*) - COUNT_BIG(LastReceiptCost)
    FROM Purchasing.ProductVendor
    UNION ALL
    SELECT 'Purchasing.ProductVendor', 'LastReceiptDate', COUNT_BIG(*), COUNT_BIG(*) - COUNT_BIG(LastReceiptDate)
    FROM Purchasing.ProductVendor
    UNION ALL
    SELECT 'Purchasing.ProductVendor', 'OnOrderQty', COUNT_BIG(*), COUNT_BIG(*) - COUNT_BIG(OnOrderQty)
    FROM Purchasing.ProductVendor
    UNION ALL
    SELECT 'Purchasing.PurchaseOrderHeader', 'ShipDate', COUNT_BIG(*), COUNT_BIG(*) - COUNT_BIG(ShipDate)
    FROM Purchasing.PurchaseOrderHeader
    UNION ALL
    SELECT 'Purchasing.Vendor', 'PurchasingWebServiceURL', COUNT_BIG(*), COUNT_BIG(*) - COUNT_BIG(PurchasingWebServiceURL)
    FROM Purchasing.Vendor
)
SELECT table_name, column_name, total_rows, null_rows,
    CAST(100.0 * null_rows / NULLIF(total_rows, 0) AS decimal(6, 2)) AS null_pct
FROM null_counts
ORDER BY table_name, column_name;

-- 2. Check repeated keys, including composite keys.
SELECT 'Purchasing.PurchaseOrderHeader' AS table_name,
    'PurchaseOrderID' AS key_columns,
    COUNT_BIG(*) AS duplicate_key_groups,
    COALESCE(SUM(key_count - 1), 0) AS extra_rows
FROM (
    SELECT COUNT_BIG(*) AS key_count
    FROM Purchasing.PurchaseOrderHeader
    GROUP BY PurchaseOrderID
    HAVING COUNT_BIG(*) > 1
) AS duplicates
UNION ALL
SELECT 'Purchasing.PurchaseOrderDetail', 'PurchaseOrderID, PurchaseOrderDetailID',
    COUNT_BIG(*), COALESCE(SUM(key_count - 1), 0)
FROM (
    SELECT COUNT_BIG(*) AS key_count
    FROM Purchasing.PurchaseOrderDetail
    GROUP BY PurchaseOrderID, PurchaseOrderDetailID
    HAVING COUNT_BIG(*) > 1
) AS duplicates
UNION ALL
SELECT 'Purchasing.Vendor', 'BusinessEntityID',
    COUNT_BIG(*), COALESCE(SUM(key_count - 1), 0)
FROM (
    SELECT COUNT_BIG(*) AS key_count
    FROM Purchasing.Vendor
    GROUP BY BusinessEntityID
    HAVING COUNT_BIG(*) > 1
) AS duplicates
UNION ALL
SELECT 'Purchasing.ProductVendor', 'ProductID, BusinessEntityID',
    COUNT_BIG(*), COALESCE(SUM(key_count - 1), 0)
FROM (
    SELECT COUNT_BIG(*) AS key_count
    FROM Purchasing.ProductVendor
    GROUP BY ProductID, BusinessEntityID
    HAVING COUNT_BIG(*) > 1
) AS duplicates
UNION ALL
SELECT 'Production.Product', 'ProductID',
    COUNT_BIG(*), COALESCE(SUM(key_count - 1), 0)
FROM (
    SELECT COUNT_BIG(*) AS key_count
    FROM Production.Product
    GROUP BY ProductID
    HAVING COUNT_BIG(*) > 1
) AS duplicates
UNION ALL
SELECT 'Production.ProductCategory', 'ProductCategoryID',
    COUNT_BIG(*), COALESCE(SUM(key_count - 1), 0)
FROM (
    SELECT COUNT_BIG(*) AS key_count
    FROM Production.ProductCategory
    GROUP BY ProductCategoryID
    HAVING COUNT_BIG(*) > 1
) AS duplicates
UNION ALL
SELECT 'Production.ProductSubcategory', 'ProductSubcategoryID',
    COUNT_BIG(*), COALESCE(SUM(key_count - 1), 0)
FROM (
    SELECT COUNT_BIG(*) AS key_count
    FROM Production.ProductSubcategory
    GROUP BY ProductSubcategoryID
    HAVING COUNT_BIG(*) > 1
) AS duplicates
UNION ALL
SELECT 'Production.ProductInventory', 'ProductID, LocationID',
    COUNT_BIG(*), COALESCE(SUM(key_count - 1), 0)
FROM (
    SELECT COUNT_BIG(*) AS key_count
    FROM Production.ProductInventory
    GROUP BY ProductID, LocationID
    HAVING COUNT_BIG(*) > 1
) AS duplicates
UNION ALL
SELECT 'Production.Location', 'LocationID',
    COUNT_BIG(*), COALESCE(SUM(key_count - 1), 0)
FROM (
    SELECT COUNT_BIG(*) AS key_count
    FROM Production.Location
    GROUP BY LocationID
    HAVING COUNT_BIG(*) > 1
) AS duplicates
UNION ALL
SELECT 'Production.TransactionHistory', 'TransactionID',
    COUNT_BIG(*), COALESCE(SUM(key_count - 1), 0)
FROM (
    SELECT COUNT_BIG(*) AS key_count
    FROM Production.TransactionHistory
    GROUP BY TransactionID
    HAVING COUNT_BIG(*) > 1
) AS duplicates
UNION ALL
SELECT 'Production.TransactionHistoryArchive', 'TransactionID',
    COUNT_BIG(*), COALESCE(SUM(key_count - 1), 0)
FROM (
    SELECT COUNT_BIG(*) AS key_count
    FROM Production.TransactionHistoryArchive
    GROUP BY TransactionID
    HAVING COUNT_BIG(*) > 1
) AS duplicates
UNION ALL
SELECT 'Production.WorkOrder', 'WorkOrderID',
    COUNT_BIG(*), COALESCE(SUM(key_count - 1), 0)
FROM (
    SELECT COUNT_BIG(*) AS key_count
    FROM Production.WorkOrder
    GROUP BY WorkOrderID
    HAVING COUNT_BIG(*) > 1
) AS duplicates
ORDER BY table_name;

-- 3. Check missing parent records along the main join paths.
SELECT 'PurchaseOrderHeader -> Vendor' AS relationship,
    COUNT_BIG(*) AS checked_rows,
    COUNT_BIG(CASE WHEN v.BusinessEntityID IS NULL THEN 1 END) AS orphan_rows
FROM Purchasing.PurchaseOrderHeader h
LEFT JOIN Purchasing.Vendor v ON h.VendorID = v.BusinessEntityID
UNION ALL
SELECT 'PurchaseOrderDetail -> PurchaseOrderHeader', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN h.PurchaseOrderID IS NULL THEN 1 END)
FROM Purchasing.PurchaseOrderDetail d
LEFT JOIN Purchasing.PurchaseOrderHeader h ON d.PurchaseOrderID = h.PurchaseOrderID
UNION ALL
SELECT 'PurchaseOrderDetail -> Product', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN p.ProductID IS NULL THEN 1 END)
FROM Purchasing.PurchaseOrderDetail d
LEFT JOIN Production.Product p ON d.ProductID = p.ProductID
UNION ALL
SELECT 'ProductVendor -> Vendor', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN v.BusinessEntityID IS NULL THEN 1 END)
FROM Purchasing.ProductVendor pv
LEFT JOIN Purchasing.Vendor v ON pv.BusinessEntityID = v.BusinessEntityID
UNION ALL
SELECT 'ProductVendor -> Product', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN p.ProductID IS NULL THEN 1 END)
FROM Purchasing.ProductVendor pv
LEFT JOIN Production.Product p ON pv.ProductID = p.ProductID
UNION ALL
SELECT 'Product -> ProductSubcategory', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN s.ProductSubcategoryID IS NULL THEN 1 END)
FROM Production.Product p
LEFT JOIN Production.ProductSubcategory s ON p.ProductSubcategoryID = s.ProductSubcategoryID
WHERE p.ProductSubcategoryID IS NOT NULL
UNION ALL
SELECT 'ProductSubcategory -> ProductCategory', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN c.ProductCategoryID IS NULL THEN 1 END)
FROM Production.ProductSubcategory s
LEFT JOIN Production.ProductCategory c ON s.ProductCategoryID = c.ProductCategoryID
UNION ALL
SELECT 'ProductInventory -> Product', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN p.ProductID IS NULL THEN 1 END)
FROM Production.ProductInventory i
LEFT JOIN Production.Product p ON i.ProductID = p.ProductID
UNION ALL
SELECT 'ProductInventory -> Location', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN l.LocationID IS NULL THEN 1 END)
FROM Production.ProductInventory i
LEFT JOIN Production.Location l ON i.LocationID = l.LocationID
UNION ALL
SELECT 'TransactionHistory -> Product', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN p.ProductID IS NULL THEN 1 END)
FROM Production.TransactionHistory t
LEFT JOIN Production.Product p ON t.ProductID = p.ProductID
UNION ALL
SELECT 'WorkOrder -> Product', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN p.ProductID IS NULL THEN 1 END)
FROM Production.WorkOrder w
LEFT JOIN Production.Product p ON w.ProductID = p.ProductID;

-- 4. Check date sequences using available dates only.
SELECT 'PurchaseOrderHeader' AS table_name,
    'ShipDate before OrderDate' AS check_name,
    COUNT_BIG(*) AS checked_rows,
    COUNT_BIG(CASE WHEN ShipDate < OrderDate THEN 1 END) AS issue_count
FROM Purchasing.PurchaseOrderHeader
WHERE ShipDate IS NOT NULL
UNION ALL
SELECT 'PurchaseOrderDetail', 'DueDate before OrderDate', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN d.DueDate < h.OrderDate THEN 1 END)
FROM Purchasing.PurchaseOrderDetail d
INNER JOIN Purchasing.PurchaseOrderHeader h ON d.PurchaseOrderID = h.PurchaseOrderID
UNION ALL
SELECT 'Product', 'SellEndDate before SellStartDate', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN SellEndDate < SellStartDate THEN 1 END)
FROM Production.Product
WHERE SellEndDate IS NOT NULL
UNION ALL
SELECT 'Product', 'DiscontinuedDate before SellStartDate', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN DiscontinuedDate < SellStartDate THEN 1 END)
FROM Production.Product
WHERE DiscontinuedDate IS NOT NULL
UNION ALL
SELECT 'WorkOrder', 'EndDate before StartDate', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN EndDate < StartDate THEN 1 END)
FROM Production.WorkOrder
WHERE EndDate IS NOT NULL
UNION ALL
SELECT 'WorkOrder', 'DueDate before StartDate', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN DueDate < StartDate THEN 1 END)
FROM Production.WorkOrder;

-- 5. Check numerical ranges and status codes.
SELECT 'PurchaseOrderHeader' AS table_name, 'Status outside 1-4' AS check_name,
    COUNT_BIG(*) AS checked_rows,
    COUNT_BIG(CASE WHEN Status NOT BETWEEN 1 AND 4 THEN 1 END) AS issue_count
FROM Purchasing.PurchaseOrderHeader
UNION ALL
SELECT 'PurchaseOrderHeader', 'Negative subtotal, tax or freight', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN SubTotal < 0 OR TaxAmt < 0 OR Freight < 0 THEN 1 END)
FROM Purchasing.PurchaseOrderHeader
UNION ALL
SELECT 'PurchaseOrderDetail', 'Non-positive order quantity', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN OrderQty <= 0 THEN 1 END)
FROM Purchasing.PurchaseOrderDetail
UNION ALL
SELECT 'PurchaseOrderDetail', 'Negative unit price', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN UnitPrice < 0 THEN 1 END)
FROM Purchasing.PurchaseOrderDetail
UNION ALL
SELECT 'PurchaseOrderDetail', 'Negative receipt, rejection or stocked quantity', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN ReceivedQty < 0 OR RejectedQty < 0 OR StockedQty < 0 THEN 1 END)
FROM Purchasing.PurchaseOrderDetail
UNION ALL
SELECT 'PurchaseOrderDetail', 'Rejected quantity exceeds received quantity', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN RejectedQty > ReceivedQty THEN 1 END)
FROM Purchasing.PurchaseOrderDetail
UNION ALL
SELECT 'Vendor', 'Credit rating outside 1-5', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN CreditRating NOT BETWEEN 1 AND 5 THEN 1 END)
FROM Purchasing.Vendor
UNION ALL
SELECT 'ProductVendor', 'Non-positive average lead time', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN AverageLeadTime < 1 THEN 1 END)
FROM Purchasing.ProductVendor
UNION ALL
SELECT 'ProductVendor', 'Invalid order quantity limits', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN MinOrderQty <= 0 OR MaxOrderQty < MinOrderQty THEN 1 END)
FROM Purchasing.ProductVendor
UNION ALL
SELECT 'ProductVendor', 'Non-positive standard price', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN StandardPrice <= 0 THEN 1 END)
FROM Purchasing.ProductVendor
UNION ALL
SELECT 'ProductVendor', 'Negative on-order quantity', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN OnOrderQty < 0 THEN 1 END)
FROM Purchasing.ProductVendor
WHERE OnOrderQty IS NOT NULL
UNION ALL
SELECT 'Product', 'Negative standard cost or list price', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN StandardCost < 0 OR ListPrice < 0 THEN 1 END)
FROM Production.Product
UNION ALL
SELECT 'Product', 'Non-positive stock thresholds', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN SafetyStockLevel <= 0 OR ReorderPoint <= 0 THEN 1 END)
FROM Production.Product
UNION ALL
SELECT 'ProductInventory', 'Negative inventory quantity', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN Quantity < 0 THEN 1 END)
FROM Production.ProductInventory
UNION ALL
SELECT 'WorkOrder', 'Invalid production quantities', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN OrderQty <= 0 OR StockedQty < 0 OR ScrappedQty < 0
        OR ScrappedQty > OrderQty THEN 1 END)
FROM Production.WorkOrder
UNION ALL
SELECT 'TransactionHistory', 'Unknown transaction type', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN TransactionType NOT IN ('P', 'S', 'W') THEN 1 END)
FROM Production.TransactionHistory
UNION ALL
SELECT 'TransactionHistoryArchive', 'Unknown transaction type', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN TransactionType NOT IN ('P', 'S', 'W') THEN 1 END)
FROM Production.TransactionHistoryArchive;

-- 6. Reconcile amounts and quantities.
SELECT 'PurchaseOrderDetail' AS table_name,
    'LineTotal vs OrderQty * UnitPrice' AS check_name,
    COUNT_BIG(*) AS checked_rows,
    COUNT_BIG(CASE WHEN LineTotal <> OrderQty * UnitPrice THEN 1 END) AS issue_count
FROM Purchasing.PurchaseOrderDetail
UNION ALL
SELECT 'PurchaseOrderDetail', 'StockedQty vs ReceivedQty - RejectedQty', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN StockedQty <> ReceivedQty - RejectedQty THEN 1 END)
FROM Purchasing.PurchaseOrderDetail
UNION ALL
SELECT 'PurchaseOrderHeader', 'TotalDue vs SubTotal + TaxAmt + Freight', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN TotalDue <> SubTotal + TaxAmt + Freight THEN 1 END)
FROM Purchasing.PurchaseOrderHeader
UNION ALL
SELECT 'PurchaseOrderHeader', 'SubTotal vs sum of order lines', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN h.SubTotal <> d.line_total THEN 1 END)
FROM Purchasing.PurchaseOrderHeader h
INNER JOIN (
    SELECT PurchaseOrderID, SUM(LineTotal) AS line_total
    FROM Purchasing.PurchaseOrderDetail
    GROUP BY PurchaseOrderID
) d ON h.PurchaseOrderID = d.PurchaseOrderID
UNION ALL
SELECT 'WorkOrder', 'StockedQty vs OrderQty - ScrappedQty', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN StockedQty <> OrderQty - ScrappedQty THEN 1 END)
FROM Production.WorkOrder;

-- 7. These observations need context, not automatic cleaning.
SELECT 'PurchaseOrderHeader' AS table_name,
    'Order has no detail rows' AS observation,
    COUNT_BIG(*) AS checked_rows,
    COUNT_BIG(CASE WHEN d.PurchaseOrderID IS NULL THEN 1 END) AS flagged_rows
FROM Purchasing.PurchaseOrderHeader h
LEFT JOIN (
    SELECT DISTINCT PurchaseOrderID
    FROM Purchasing.PurchaseOrderDetail
) d ON h.PurchaseOrderID = d.PurchaseOrderID
UNION ALL
SELECT 'PurchaseOrderDetail', 'Received quantity below ordered quantity', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN ReceivedQty < OrderQty THEN 1 END)
FROM Purchasing.PurchaseOrderDetail
UNION ALL
SELECT 'PurchaseOrderDetail', 'Received quantity above ordered quantity', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN ReceivedQty > OrderQty THEN 1 END)
FROM Purchasing.PurchaseOrderDetail
UNION ALL
SELECT 'PurchaseOrderDetail', 'Received units were rejected', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN RejectedQty > 0 THEN 1 END)
FROM Purchasing.PurchaseOrderDetail
UNION ALL
SELECT 'PurchaseOrderHeader', 'Complete order without ShipDate', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN ShipDate IS NULL THEN 1 END)
FROM Purchasing.PurchaseOrderHeader
WHERE Status = 4
UNION ALL
SELECT 'Product', 'ReorderPoint below SafetyStockLevel', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN ReorderPoint < SafetyStockLevel THEN 1 END)
FROM Production.Product
UNION ALL
SELECT 'Product', 'No inventory record', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN i.ProductID IS NULL THEN 1 END)
FROM Production.Product p
LEFT JOIN (
    SELECT DISTINCT ProductID
    FROM Production.ProductInventory
) i ON p.ProductID = i.ProductID
UNION ALL
SELECT 'TransactionHistoryArchive', 'Product missing from current product master', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN p.ProductID IS NULL THEN 1 END)
FROM Production.TransactionHistoryArchive a
LEFT JOIN Production.Product p ON a.ProductID = p.ProductID
UNION ALL
SELECT 'TransactionHistory', 'TransactionID also present in archive', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN a.TransactionID IS NOT NULL THEN 1 END)
FROM Production.TransactionHistory t
LEFT JOIN (
    SELECT DISTINCT TransactionID
    FROM Production.TransactionHistoryArchive
) a ON t.TransactionID = a.TransactionID
UNION ALL
SELECT 'TransactionHistory', 'Non-positive transaction quantity or negative cost', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN Quantity <= 0 OR ActualCost < 0 THEN 1 END)
FROM Production.TransactionHistory
UNION ALL
SELECT 'TransactionHistoryArchive', 'Non-positive transaction quantity or negative cost', COUNT_BIG(*),
    COUNT_BIG(CASE WHEN Quantity <= 0 OR ActualCost < 0 THEN 1 END)
FROM Production.TransactionHistoryArchive;
