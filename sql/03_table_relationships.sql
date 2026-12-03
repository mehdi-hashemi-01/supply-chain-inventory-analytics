SET NOCOUNT ON;

-- 1. Primary key columns in their declared order.
SELECT
    s.name AS schema_name,
    t.name AS table_name,
    k.name AS primary_key,
    ic.key_ordinal AS key_position,
    c.name AS column_name
FROM sys.key_constraints k
INNER JOIN sys.tables t ON k.parent_object_id = t.object_id
INNER JOIN sys.schemas s ON t.schema_id = s.schema_id
INNER JOIN sys.index_columns ic
    ON ic.object_id = t.object_id
    AND ic.index_id = k.unique_index_id
INNER JOIN sys.columns c
    ON c.object_id = ic.object_id
    AND c.column_id = ic.column_id
WHERE k.type = 'PK' AND ic.key_ordinal > 0
AND (
    (s.name = 'Purchasing' AND t.name IN (
        'Vendor', 'PurchaseOrderHeader', 'PurchaseOrderDetail', 'ProductVendor'
    ))
    OR (s.name = 'Production' AND t.name IN (
        'Product', 'ProductCategory', 'ProductSubcategory', 'ProductInventory',
        'Location', 'TransactionHistory', 'TransactionHistoryArchive', 'WorkOrder'
    ))
)
ORDER BY schema_name, table_name, key_position;

-- 2. Declared foreign keys from the selected tables.
SELECT
    fk.name AS foreign_key,
    cs.name AS child_schema,
    ct.name AS child_table,
    cc.name AS child_column,
    ps.name AS parent_schema,
    pt.name AS parent_table,
    pc.name AS parent_column,
    fkc.constraint_column_id AS key_position,
    fk.is_disabled,
    fk.is_not_trusted
FROM sys.foreign_keys fk
INNER JOIN sys.foreign_key_columns fkc ON fk.object_id = fkc.constraint_object_id
INNER JOIN sys.tables ct ON fkc.parent_object_id = ct.object_id
INNER JOIN sys.schemas cs ON ct.schema_id = cs.schema_id
INNER JOIN sys.columns cc
    ON cc.object_id = ct.object_id AND cc.column_id = fkc.parent_column_id
INNER JOIN sys.tables pt ON fkc.referenced_object_id = pt.object_id
INNER JOIN sys.schemas ps ON pt.schema_id = ps.schema_id
INNER JOIN sys.columns pc
    ON pc.object_id = pt.object_id AND pc.column_id = fkc.referenced_column_id
WHERE (
    (cs.name = 'Purchasing' AND ct.name IN (
        'Vendor', 'PurchaseOrderHeader', 'PurchaseOrderDetail', 'ProductVendor'
    ))
    OR (cs.name = 'Production' AND ct.name IN (
        'Product', 'ProductCategory', 'ProductSubcategory', 'ProductInventory',
        'Location', 'TransactionHistory', 'TransactionHistoryArchive', 'WorkOrder'
    ))
)
ORDER BY child_schema, child_table, foreign_key, key_position;

-- 3. Count matching children per parent (including parents with no children).
WITH relationship_counts AS (
    SELECT 'PurchaseOrderHeader -> PurchaseOrderDetail' AS relationship,
        COALESCE(c.child_count, 0) AS child_count
    FROM Purchasing.PurchaseOrderHeader p
    LEFT JOIN (
        SELECT PurchaseOrderID, COUNT_BIG(*) AS child_count
        FROM Purchasing.PurchaseOrderDetail
        GROUP BY PurchaseOrderID
    ) c ON p.PurchaseOrderID = c.PurchaseOrderID
    UNION ALL
    SELECT 'Vendor -> PurchaseOrderHeader' AS relationship,
        COALESCE(c.child_count, 0) AS child_count
    FROM Purchasing.Vendor p
    LEFT JOIN (
        SELECT VendorID, COUNT_BIG(*) AS child_count
        FROM Purchasing.PurchaseOrderHeader
        GROUP BY VendorID
    ) c ON p.BusinessEntityID = c.VendorID
    UNION ALL
    SELECT 'Product -> PurchaseOrderDetail' AS relationship,
        COALESCE(c.child_count, 0) AS child_count
    FROM Production.Product p
    LEFT JOIN (
        SELECT ProductID, COUNT_BIG(*) AS child_count
        FROM Purchasing.PurchaseOrderDetail
        GROUP BY ProductID
    ) c ON p.ProductID = c.ProductID
    UNION ALL
    SELECT 'Vendor -> ProductVendor' AS relationship,
        COALESCE(c.child_count, 0) AS child_count
    FROM Purchasing.Vendor p
    LEFT JOIN (
        SELECT BusinessEntityID, COUNT_BIG(*) AS child_count
        FROM Purchasing.ProductVendor
        GROUP BY BusinessEntityID
    ) c ON p.BusinessEntityID = c.BusinessEntityID
    UNION ALL
    SELECT 'Product -> ProductVendor' AS relationship,
        COALESCE(c.child_count, 0) AS child_count
    FROM Production.Product p
    LEFT JOIN (
        SELECT ProductID, COUNT_BIG(*) AS child_count
        FROM Purchasing.ProductVendor
        GROUP BY ProductID
    ) c ON p.ProductID = c.ProductID
    UNION ALL
    SELECT 'Product -> ProductInventory' AS relationship,
        COALESCE(c.child_count, 0) AS child_count
    FROM Production.Product p
    LEFT JOIN (
        SELECT ProductID, COUNT_BIG(*) AS child_count
        FROM Production.ProductInventory
        GROUP BY ProductID
    ) c ON p.ProductID = c.ProductID
    UNION ALL
    SELECT 'Location -> ProductInventory' AS relationship,
        COALESCE(c.child_count, 0) AS child_count
    FROM Production.Location p
    LEFT JOIN (
        SELECT LocationID, COUNT_BIG(*) AS child_count
        FROM Production.ProductInventory
        GROUP BY LocationID
    ) c ON p.LocationID = c.LocationID
    UNION ALL
    SELECT 'ProductCategory -> ProductSubcategory' AS relationship,
        COALESCE(c.child_count, 0) AS child_count
    FROM Production.ProductCategory p
    LEFT JOIN (
        SELECT ProductCategoryID, COUNT_BIG(*) AS child_count
        FROM Production.ProductSubcategory
        GROUP BY ProductCategoryID
    ) c ON p.ProductCategoryID = c.ProductCategoryID
    UNION ALL
    SELECT 'ProductSubcategory -> Product' AS relationship,
        COALESCE(c.child_count, 0) AS child_count
    FROM Production.ProductSubcategory p
    LEFT JOIN (
        SELECT ProductSubcategoryID, COUNT_BIG(*) AS child_count
        FROM Production.Product
        GROUP BY ProductSubcategoryID
    ) c ON p.ProductSubcategoryID = c.ProductSubcategoryID
    UNION ALL
    SELECT 'Product -> TransactionHistory' AS relationship,
        COALESCE(c.child_count, 0) AS child_count
    FROM Production.Product p
    LEFT JOIN (
        SELECT ProductID, COUNT_BIG(*) AS child_count
        FROM Production.TransactionHistory
        GROUP BY ProductID
    ) c ON p.ProductID = c.ProductID
    UNION ALL
    SELECT 'Product -> TransactionHistoryArchive' AS relationship,
        COALESCE(c.child_count, 0) AS child_count
    FROM Production.Product p
    LEFT JOIN (
        SELECT ProductID, COUNT_BIG(*) AS child_count
        FROM Production.TransactionHistoryArchive
        GROUP BY ProductID
    ) c ON p.ProductID = c.ProductID
    UNION ALL
    SELECT 'Product -> WorkOrder' AS relationship,
        COALESCE(c.child_count, 0) AS child_count
    FROM Production.Product p
    LEFT JOIN (
        SELECT ProductID, COUNT_BIG(*) AS child_count
        FROM Production.WorkOrder
        GROUP BY ProductID
    ) c ON p.ProductID = c.ProductID
)
SELECT
    relationship,
    COUNT_BIG(*) AS parent_rows,
    COUNT_BIG(CASE WHEN child_count = 0 THEN 1 END) AS parents_without_children,
    COUNT_BIG(CASE WHEN child_count = 1 THEN 1 END) AS parents_with_one_child,
    COUNT_BIG(CASE WHEN child_count > 1 THEN 1 END) AS parents_with_many_children,
    SUM(child_count) AS matched_child_rows,
    MAX(child_count) AS max_children_per_parent,
    CAST(AVG(CAST(child_count AS decimal(19, 4))) AS decimal(19, 2)) AS avg_children_per_parent
FROM relationship_counts
GROUP BY relationship
ORDER BY relationship;

-- 4. Compare row counts and financial totals before and after common joins.
-- All order statuses are included. These are join checks, not spend KPIs.
WITH base_totals AS (
    SELECT 'Order header' AS data_grain, 'TotalDue' AS amount_field,
        COUNT_BIG(*) AS base_rows,
        COALESCE(SUM(CAST(TotalDue AS decimal(19, 4))), 0) AS base_amount
    FROM Purchasing.PurchaseOrderHeader
    UNION ALL
    SELECT 'Order line', 'LineTotal', COUNT_BIG(*),
        COALESCE(SUM(CAST(LineTotal AS decimal(19, 4))), 0)
    FROM Purchasing.PurchaseOrderDetail
),
join_results AS (
    SELECT 1 AS test_id, 'Order header' AS data_grain,
        'Header + raw detail (inner join)' AS join_path,
        COUNT_BIG(*) AS joined_rows,
        COALESCE(SUM(CAST(h.TotalDue AS decimal(19, 4))), 0) AS joined_amount
    FROM Purchasing.PurchaseOrderHeader h
    INNER JOIN Purchasing.PurchaseOrderDetail d
        ON h.PurchaseOrderID = d.PurchaseOrderID
    UNION ALL
    SELECT 2, 'Order header', 'Header + grouped detail (left join)',
        COUNT_BIG(*), COALESCE(SUM(CAST(h.TotalDue AS decimal(19, 4))), 0)
    FROM Purchasing.PurchaseOrderHeader h
    LEFT JOIN (
        SELECT PurchaseOrderID, SUM(LineTotal) AS line_total
        FROM Purchasing.PurchaseOrderDetail
        GROUP BY PurchaseOrderID
    ) d ON h.PurchaseOrderID = d.PurchaseOrderID
    UNION ALL
    SELECT 3, 'Order line', 'Detail + header + vendor + product (inner joins)',
        COUNT_BIG(*), COALESCE(SUM(CAST(d.LineTotal AS decimal(19, 4))), 0)
    FROM Purchasing.PurchaseOrderDetail d
    INNER JOIN Purchasing.PurchaseOrderHeader h ON d.PurchaseOrderID = h.PurchaseOrderID
    INNER JOIN Purchasing.Vendor v ON h.VendorID = v.BusinessEntityID
    INNER JOIN Production.Product p ON d.ProductID = p.ProductID
    UNION ALL
    SELECT 4, 'Order line', 'Detail + product + category (inner joins)',
        COUNT_BIG(*), COALESCE(SUM(CAST(d.LineTotal AS decimal(19, 4))), 0)
    FROM Purchasing.PurchaseOrderDetail d
    INNER JOIN Production.Product p ON d.ProductID = p.ProductID
    INNER JOIN Production.ProductSubcategory s ON p.ProductSubcategoryID = s.ProductSubcategoryID
    INNER JOIN Production.ProductCategory c ON s.ProductCategoryID = c.ProductCategoryID
    UNION ALL
    SELECT 5, 'Order line', 'Detail + product + category (left joins)',
        COUNT_BIG(*), COALESCE(SUM(CAST(d.LineTotal AS decimal(19, 4))), 0)
    FROM Purchasing.PurchaseOrderDetail d
    LEFT JOIN Production.Product p ON d.ProductID = p.ProductID
    LEFT JOIN Production.ProductSubcategory s ON p.ProductSubcategoryID = s.ProductSubcategoryID
    LEFT JOIN Production.ProductCategory c ON s.ProductCategoryID = c.ProductCategoryID
    UNION ALL
    SELECT 6, 'Order line', 'Detail + ProductVendor (ProductID only)',
        COUNT_BIG(*), COALESCE(SUM(CAST(d.LineTotal AS decimal(19, 4))), 0)
    FROM Purchasing.PurchaseOrderDetail d
    LEFT JOIN Purchasing.ProductVendor pv ON d.ProductID = pv.ProductID
    UNION ALL
    SELECT 7, 'Order line', 'Detail + ProductVendor (ProductID and VendorID)',
        COUNT_BIG(*), COALESCE(SUM(CAST(d.LineTotal AS decimal(19, 4))), 0)
    FROM Purchasing.PurchaseOrderDetail d
    LEFT JOIN Purchasing.PurchaseOrderHeader h ON d.PurchaseOrderID = h.PurchaseOrderID
    LEFT JOIN Purchasing.ProductVendor pv
        ON d.ProductID = pv.ProductID AND h.VendorID = pv.BusinessEntityID
    UNION ALL
    SELECT 8, 'Order line', 'Detail + raw inventory by ProductID',
        COUNT_BIG(*), COALESCE(SUM(CAST(d.LineTotal AS decimal(19, 4))), 0)
    FROM Purchasing.PurchaseOrderDetail d
    LEFT JOIN Production.ProductInventory i ON d.ProductID = i.ProductID
    UNION ALL
    SELECT 9, 'Order line', 'Detail + grouped inventory by ProductID',
        COUNT_BIG(*), COALESCE(SUM(CAST(d.LineTotal AS decimal(19, 4))), 0)
    FROM Purchasing.PurchaseOrderDetail d
    LEFT JOIN (
        SELECT ProductID, SUM(CAST(Quantity AS bigint)) AS total_quantity
        FROM Production.ProductInventory
        GROUP BY ProductID
    ) i ON d.ProductID = i.ProductID
    UNION ALL
    SELECT 10, 'Order line', 'Detail + raw ProductVendor and inventory by ProductID',
        COUNT_BIG(*), COALESCE(SUM(CAST(d.LineTotal AS decimal(19, 4))), 0)
    FROM Purchasing.PurchaseOrderDetail d
    LEFT JOIN Purchasing.ProductVendor pv ON d.ProductID = pv.ProductID
    LEFT JOIN Production.ProductInventory i ON d.ProductID = i.ProductID
)
SELECT
    j.test_id,
    j.data_grain,
    j.join_path,
    b.amount_field,
    b.base_rows,
    j.joined_rows,
    j.joined_rows - b.base_rows AS row_difference,
    CAST(1.0 * j.joined_rows / NULLIF(b.base_rows, 0) AS decimal(19, 4)) AS row_multiplier,
    CAST(b.base_amount AS decimal(28, 4)) AS base_amount,
    CAST(j.joined_amount AS decimal(28, 4)) AS joined_amount,
    CAST(j.joined_amount AS decimal(28, 4)) - CAST(b.base_amount AS decimal(28, 4)) AS amount_difference
FROM join_results j
INNER JOIN base_totals b ON j.data_grain = b.data_grain
ORDER BY j.test_id;

-- 5. Measure optional master-data coverage at order-line grain.
WITH line_context AS (
    SELECT
        d.PurchaseOrderID,
        d.PurchaseOrderDetailID,
        d.ProductID,
        d.LineTotal,
        p.ProductSubcategoryID,
        pv.ProductID AS vendor_match,
        i.ProductID AS inventory_match
    FROM Purchasing.PurchaseOrderDetail d
    INNER JOIN Purchasing.PurchaseOrderHeader h ON d.PurchaseOrderID = h.PurchaseOrderID
    INNER JOIN Production.Product p ON d.ProductID = p.ProductID
    LEFT JOIN Purchasing.ProductVendor pv
        ON d.ProductID = pv.ProductID AND h.VendorID = pv.BusinessEntityID
    LEFT JOIN (
        SELECT DISTINCT ProductID
        FROM Production.ProductInventory
    ) i ON d.ProductID = i.ProductID
)
SELECT 'All purchase lines' AS coverage_group,
    COUNT_BIG(*) AS order_lines,
    COUNT(DISTINCT PurchaseOrderID) AS distinct_orders,
    COUNT(DISTINCT ProductID) AS distinct_products,
    COALESCE(SUM(CAST(LineTotal AS decimal(19, 4))), 0) AS ordered_line_value
FROM line_context
UNION ALL
SELECT 'Product has no subcategory', COUNT_BIG(*),
    COUNT(DISTINCT PurchaseOrderID), COUNT(DISTINCT ProductID),
    COALESCE(SUM(CAST(LineTotal AS decimal(19, 4))), 0)
FROM line_context
WHERE ProductSubcategoryID IS NULL
UNION ALL
SELECT 'Product-vendor pair not in current master', COUNT_BIG(*),
    COUNT(DISTINCT PurchaseOrderID), COUNT(DISTINCT ProductID),
    COALESCE(SUM(CAST(LineTotal AS decimal(19, 4))), 0)
FROM line_context
WHERE vendor_match IS NULL
UNION ALL
SELECT 'Product has no inventory record', COUNT_BIG(*),
    COUNT(DISTINCT PurchaseOrderID), COUNT(DISTINCT ProductID),
    COALESCE(SUM(CAST(LineTotal AS decimal(19, 4))), 0)
FROM line_context
WHERE inventory_match IS NULL;

-- 6. Estimate row multiplication for each product before joining raw tables.
WITH product_counts AS (
    SELECT
        p.ProductID,
        p.Name AS product_name,
        COALESCE(d.line_count, 0) AS purchase_lines,
        COALESCE(v.vendor_count, 0) AS vendor_records,
        COALESCE(i.location_count, 0) AS inventory_records
    FROM Production.Product p
    LEFT JOIN (
        SELECT ProductID, COUNT_BIG(*) AS line_count
        FROM Purchasing.PurchaseOrderDetail
        GROUP BY ProductID
    ) d ON p.ProductID = d.ProductID
    LEFT JOIN (
        SELECT ProductID, COUNT_BIG(*) AS vendor_count
        FROM Purchasing.ProductVendor
        GROUP BY ProductID
    ) v ON p.ProductID = v.ProductID
    LEFT JOIN (
        SELECT ProductID, COUNT_BIG(*) AS location_count
        FROM Production.ProductInventory
        GROUP BY ProductID
    ) i ON p.ProductID = i.ProductID
)
SELECT
    ProductID,
    product_name,
    purchase_lines,
    vendor_records,
    inventory_records,
    purchase_lines * CASE WHEN vendor_records = 0 THEN 1 ELSE vendor_records END
        AS rows_after_vendor_join,
    purchase_lines * CASE WHEN inventory_records = 0 THEN 1 ELSE inventory_records END
        AS rows_after_inventory_join,
    purchase_lines
        * CASE WHEN vendor_records = 0 THEN 1 ELSE vendor_records END
        * CASE WHEN inventory_records = 0 THEN 1 ELSE inventory_records END
        AS rows_after_both_joins
FROM product_counts
ORDER BY rows_after_both_joins DESC, ProductID;

-- 7. Read the database's own descriptions of fields used in the analysis.
SELECT
    s.name AS schema_name,
    t.name AS table_name,
    c.name AS column_name,
    CAST(ep.value AS nvarchar(4000)) AS column_description
FROM sys.tables t
INNER JOIN sys.schemas s ON t.schema_id = s.schema_id
INNER JOIN sys.columns c ON t.object_id = c.object_id
LEFT JOIN sys.extended_properties ep
    ON ep.class = 1
    AND ep.major_id = c.object_id
    AND ep.minor_id = c.column_id
    AND ep.name = 'MS_Description'
WHERE
    (s.name = 'Purchasing' AND t.name = 'PurchaseOrderHeader'
        AND c.name IN ('Status', 'OrderDate', 'ShipDate', 'SubTotal', 'TotalDue'))
    OR (s.name = 'Purchasing' AND t.name = 'PurchaseOrderDetail'
        AND c.name IN ('DueDate', 'OrderQty', 'UnitPrice', 'LineTotal',
                       'ReceivedQty', 'RejectedQty', 'StockedQty'))
    OR (s.name = 'Purchasing' AND t.name = 'ProductVendor'
        AND c.name IN ('AverageLeadTime', 'StandardPrice', 'LastReceiptCost',
                       'LastReceiptDate', 'OnOrderQty'))
    OR (s.name = 'Production' AND t.name = 'Product'
        AND c.name IN ('SafetyStockLevel', 'ReorderPoint', 'StandardCost',
                       'FinishedGoodsFlag', 'SellEndDate'))
    OR (s.name = 'Production' AND t.name = 'ProductInventory'
        AND c.name IN ('Quantity', 'LocationID', 'ModifiedDate'))
    OR (s.name = 'Production' AND t.name IN ('TransactionHistory', 'TransactionHistoryArchive')
        AND c.name IN ('TransactionType', 'ReferenceOrderID', 'ReferenceOrderLineID',
                       'Quantity', 'ActualCost'))
    OR (s.name = 'Production' AND t.name = 'WorkOrder'
        AND c.name IN ('OrderQty', 'StockedQty', 'ScrappedQty', 'ScrapReasonID'))
ORDER BY schema_name, table_name, column_name;
