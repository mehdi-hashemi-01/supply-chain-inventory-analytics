SET NOCOUNT ON;

-- 1. Purchase orders: one row per order.
WITH line_summary AS (
    SELECT
        PurchaseOrderID,
        COUNT(*) AS line_count,
        COUNT(DISTINCT ProductID) AS distinct_products,
        SUM(CAST(OrderQty AS bigint)) AS ordered_quantity,
        SUM(ReceivedQty) AS received_quantity,
        SUM(RejectedQty) AS rejected_quantity,
        SUM(StockedQty) AS stocked_quantity,
        SUM(CAST(LineTotal AS decimal(19, 4))) AS line_total_sum
    FROM Purchasing.PurchaseOrderDetail
    GROUP BY PurchaseOrderID
)
SELECT
    h.PurchaseOrderID AS purchase_order_id,
    h.VendorID AS vendor_id,
    v.Name AS vendor_name,
    h.EmployeeID AS employee_id,
    h.ShipMethodID AS ship_method_id,
    h.Status AS status_id,
    CASE h.Status
        WHEN 1 THEN 'Pending'
        WHEN 2 THEN 'Approved'
        WHEN 3 THEN 'Rejected'
        WHEN 4 THEN 'Complete'
        ELSE 'Unknown'
    END AS order_status,
    CAST(h.OrderDate AS date) AS order_date,
    DATEFROMPARTS(YEAR(h.OrderDate), MONTH(h.OrderDate), 1) AS order_month,
    YEAR(h.OrderDate) AS order_year,
    CAST(h.ShipDate AS date) AS estimated_ship_date,
    CASE
        WHEN h.ShipDate >= h.OrderDate
        THEN DATEDIFF(day, h.OrderDate, h.ShipDate)
    END AS estimated_ship_days,
    CASE WHEN h.ShipDate < h.OrderDate THEN 1 ELSE 0 END AS invalid_ship_date,
    CAST(h.SubTotal AS decimal(19, 4)) AS subtotal,
    CAST(h.TaxAmt AS decimal(19, 4)) AS tax_amount,
    CAST(h.Freight AS decimal(19, 4)) AS freight,
    CAST(h.TotalDue AS decimal(19, 4)) AS total_due,
    COALESCE(s.line_count, 0) AS line_count,
    COALESCE(s.distinct_products, 0) AS distinct_products,
    COALESCE(s.ordered_quantity, 0) AS ordered_quantity,
    COALESCE(s.received_quantity, 0) AS received_quantity,
    COALESCE(s.rejected_quantity, 0) AS rejected_quantity,
    COALESCE(s.stocked_quantity, 0) AS stocked_quantity,
    COALESCE(s.line_total_sum, 0) AS line_total_sum
FROM Purchasing.PurchaseOrderHeader AS h
INNER JOIN Purchasing.Vendor AS v
    ON h.VendorID = v.BusinessEntityID
LEFT JOIN line_summary AS s
    ON h.PurchaseOrderID = s.PurchaseOrderID
ORDER BY h.PurchaseOrderID;


-- 2. Purchase lines: retain optional categories and use both supplier keys.
SELECT
    d.PurchaseOrderID AS purchase_order_id,
    d.PurchaseOrderDetailID AS purchase_order_detail_id,
    h.VendorID AS vendor_id,
    v.Name AS vendor_name,
    d.ProductID AS product_id,
    p.Name AS product_name,
    p.ProductNumber AS product_number,
    c.ProductCategoryID AS category_id,
    COALESCE(c.Name, 'Unclassified') AS category_name,
    sc.ProductSubcategoryID AS subcategory_id,
    COALESCE(sc.Name, 'Unclassified') AS subcategory_name,
    h.Status AS status_id,
    CASE h.Status
        WHEN 1 THEN 'Pending'
        WHEN 2 THEN 'Approved'
        WHEN 3 THEN 'Rejected'
        WHEN 4 THEN 'Complete'
        ELSE 'Unknown'
    END AS order_status,
    CAST(h.OrderDate AS date) AS order_date,
    DATEFROMPARTS(YEAR(h.OrderDate), MONTH(h.OrderDate), 1) AS order_month,
    YEAR(h.OrderDate) AS order_year,
    CAST(h.ShipDate AS date) AS estimated_ship_date,
    CAST(d.DueDate AS date) AS due_date,
    CASE
        WHEN d.DueDate >= h.OrderDate
        THEN DATEDIFF(day, h.OrderDate, d.DueDate)
    END AS planned_due_days,
    CASE WHEN d.DueDate < h.OrderDate THEN 1 ELSE 0 END AS invalid_due_date,
    d.OrderQty AS ordered_quantity,
    CAST(d.UnitPrice AS decimal(19, 4)) AS unit_price,
    CAST(d.LineTotal AS decimal(19, 4)) AS line_total,
    d.ReceivedQty AS received_quantity,
    d.RejectedQty AS rejected_quantity,
    d.StockedQty AS stocked_quantity,
    CASE WHEN pv.ProductID IS NULL THEN 0 ELSE 1 END AS current_vendor_match,
    pv.AverageLeadTime AS reference_average_lead_time,
    CAST(pv.StandardPrice AS decimal(19, 4)) AS reference_standard_price,
    CAST(pv.LastReceiptCost AS decimal(19, 4)) AS reference_last_receipt_cost,
    CAST(pv.LastReceiptDate AS date) AS reference_last_receipt_date,
    pv.MinOrderQty AS reference_min_order_qty,
    pv.MaxOrderQty AS reference_max_order_qty,
    pv.OnOrderQty AS reference_on_order_qty,
    RTRIM(pv.UnitMeasureCode) AS reference_unit_measure_code
FROM Purchasing.PurchaseOrderDetail AS d
INNER JOIN Purchasing.PurchaseOrderHeader AS h
    ON d.PurchaseOrderID = h.PurchaseOrderID
INNER JOIN Purchasing.Vendor AS v
    ON h.VendorID = v.BusinessEntityID
INNER JOIN Production.Product AS p
    ON d.ProductID = p.ProductID
LEFT JOIN Production.ProductSubcategory AS sc
    ON p.ProductSubcategoryID = sc.ProductSubcategoryID
LEFT JOIN Production.ProductCategory AS c
    ON sc.ProductCategoryID = c.ProductCategoryID
LEFT JOIN Purchasing.ProductVendor AS pv
    ON d.ProductID = pv.ProductID
    AND h.VendorID = pv.BusinessEntityID
ORDER BY d.PurchaseOrderID, d.PurchaseOrderDetailID;


-- 3. Supplier master: one row per vendor, including vendors without purchases.
WITH supplier_products AS (
    SELECT
        BusinessEntityID,
        COUNT(*) AS product_count
    FROM Purchasing.ProductVendor
    GROUP BY BusinessEntityID
)
SELECT
    v.BusinessEntityID AS vendor_id,
    v.AccountNumber AS account_number,
    v.Name AS vendor_name,
    v.CreditRating AS credit_rating,
    CAST(v.PreferredVendorStatus AS int) AS preferred_vendor,
    CAST(v.ActiveFlag AS int) AS active_vendor,
    COALESCE(s.product_count, 0) AS current_product_count
FROM Purchasing.Vendor AS v
LEFT JOIN supplier_products AS s
    ON v.BusinessEntityID = s.BusinessEntityID
ORDER BY v.BusinessEntityID;


-- 4. Product master: preserve all products and the original category keys.
WITH product_suppliers AS (
    SELECT
        ProductID,
        COUNT(*) AS vendor_count
    FROM Purchasing.ProductVendor
    GROUP BY ProductID
)
SELECT
    p.ProductID AS product_id,
    p.Name AS product_name,
    p.ProductNumber AS product_number,
    CAST(p.MakeFlag AS int) AS make_flag,
    CAST(p.FinishedGoodsFlag AS int) AS finished_goods_flag,
    p.Color AS color,
    p.Size AS size,
    RTRIM(p.SizeUnitMeasureCode) AS size_unit,
    p.Weight AS weight,
    RTRIM(p.WeightUnitMeasureCode) AS weight_unit,
    RTRIM(p.ProductLine) AS product_line,
    RTRIM(p.Class) AS product_class,
    RTRIM(p.Style) AS product_style,
    p.ProductModelID AS product_model_id,
    p.ProductSubcategoryID AS subcategory_id,
    COALESCE(sc.Name, 'Unclassified') AS subcategory_name,
    c.ProductCategoryID AS category_id,
    COALESCE(c.Name, 'Unclassified') AS category_name,
    p.SafetyStockLevel AS safety_stock_level,
    p.ReorderPoint AS reorder_point,
    CAST(p.StandardCost AS decimal(19, 4)) AS standard_cost,
    CAST(p.ListPrice AS decimal(19, 4)) AS list_price,
    p.DaysToManufacture AS days_to_manufacture,
    CAST(p.SellStartDate AS date) AS sell_start_date,
    CAST(p.SellEndDate AS date) AS sell_end_date,
    CAST(p.DiscontinuedDate AS date) AS discontinued_date,
    COALESCE(s.vendor_count, 0) AS current_vendor_count
FROM Production.Product AS p
LEFT JOIN Production.ProductSubcategory AS sc
    ON p.ProductSubcategoryID = sc.ProductSubcategoryID
LEFT JOIN Production.ProductCategory AS c
    ON sc.ProductCategoryID = c.ProductCategoryID
LEFT JOIN product_suppliers AS s
    ON p.ProductID = s.ProductID
ORDER BY p.ProductID;


-- 5. Inventory: aggregate location rows before joining to the product master.
WITH stock_summary AS (
    SELECT
        ProductID,
        COUNT(*) AS location_count,
        SUM(CAST(Quantity AS bigint)) AS stock_quantity,
        MIN(ModifiedDate) AS first_record_update,
        MAX(ModifiedDate) AS last_record_update
    FROM Production.ProductInventory
    GROUP BY ProductID
)
SELECT
    p.ProductID AS product_id,
    p.Name AS product_name,
    p.ProductSubcategoryID AS subcategory_id,
    COALESCE(sc.Name, 'Unclassified') AS subcategory_name,
    c.ProductCategoryID AS category_id,
    COALESCE(c.Name, 'Unclassified') AS category_name,
    CAST(p.MakeFlag AS int) AS make_flag,
    CAST(p.FinishedGoodsFlag AS int) AS finished_goods_flag,
    p.SafetyStockLevel AS safety_stock_level,
    p.ReorderPoint AS reorder_point,
    CAST(p.StandardCost AS decimal(19, 4)) AS standard_cost,
    CASE WHEN s.ProductID IS NULL THEN 0 ELSE 1 END AS has_inventory_record,
    COALESCE(s.location_count, 0) AS inventory_location_count,
    s.stock_quantity AS stock_quantity,
    CAST(s.stock_quantity * p.StandardCost AS decimal(19, 4)) AS estimated_inventory_value,
    s.first_record_update,
    s.last_record_update
FROM Production.Product AS p
LEFT JOIN stock_summary AS s
    ON p.ProductID = s.ProductID
LEFT JOIN Production.ProductSubcategory AS sc
    ON p.ProductSubcategoryID = sc.ProductSubcategoryID
LEFT JOIN Production.ProductCategory AS c
    ON sc.ProductCategoryID = c.ProductCategoryID
ORDER BY p.ProductID;


-- 6. Source row counts used to check the grain of each export.
SELECT 'purchase_orders.csv' AS dataset, COUNT_BIG(*) AS source_rows
FROM Purchasing.PurchaseOrderHeader
UNION ALL
SELECT 'purchase_order_lines.csv', COUNT_BIG(*)
FROM Purchasing.PurchaseOrderDetail
UNION ALL
SELECT 'suppliers.csv', COUNT_BIG(*)
FROM Purchasing.Vendor
UNION ALL
SELECT 'products.csv', COUNT_BIG(*)
FROM Production.Product
UNION ALL
SELECT 'inventory_summary.csv', COUNT_BIG(*)
FROM Production.Product;
