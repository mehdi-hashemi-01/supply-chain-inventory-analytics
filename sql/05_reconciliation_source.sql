SET NOCOUNT ON;

-- Raw source records, without the preparation joins or aggregations.
SELECT
    PurchaseOrderID AS purchase_order_id,
    VendorID AS vendor_id,
    EmployeeID AS employee_id,
    ShipMethodID AS ship_method_id,
    Status AS status_id,
    OrderDate AS order_date,
    ShipDate AS estimated_ship_date,
    CAST(SubTotal AS decimal(19, 4)) AS subtotal,
    CAST(TaxAmt AS decimal(19, 4)) AS tax_amount,
    CAST(Freight AS decimal(19, 4)) AS freight,
    CAST(TotalDue AS decimal(19, 4)) AS total_due
FROM Purchasing.PurchaseOrderHeader;

SELECT
    PurchaseOrderID AS purchase_order_id,
    PurchaseOrderDetailID AS purchase_order_detail_id,
    ProductID AS product_id,
    DueDate AS due_date,
    OrderQty AS ordered_quantity,
    CAST(UnitPrice AS decimal(19, 4)) AS unit_price,
    CAST(LineTotal AS decimal(19, 4)) AS line_total,
    ReceivedQty AS received_quantity,
    RejectedQty AS rejected_quantity,
    StockedQty AS stocked_quantity
FROM Purchasing.PurchaseOrderDetail;

SELECT
    BusinessEntityID AS vendor_id,
    AccountNumber AS account_number,
    Name AS vendor_name,
    CreditRating AS credit_rating,
    CAST(PreferredVendorStatus AS int) AS preferred_vendor,
    CAST(ActiveFlag AS int) AS active_vendor
FROM Purchasing.Vendor;

SELECT
    ProductID AS product_id,
    Name AS product_name,
    ProductNumber AS product_number,
    CAST(MakeFlag AS int) AS make_flag,
    CAST(FinishedGoodsFlag AS int) AS finished_goods_flag,
    Color AS color,
    Size AS size,
    SizeUnitMeasureCode AS size_unit,
    Weight AS weight,
    WeightUnitMeasureCode AS weight_unit,
    ProductLine AS product_line,
    Class AS product_class,
    Style AS product_style,
    ProductModelID AS product_model_id,
    ProductSubcategoryID AS subcategory_id,
    SafetyStockLevel AS safety_stock_level,
    ReorderPoint AS reorder_point,
    CAST(StandardCost AS decimal(19, 4)) AS standard_cost,
    CAST(ListPrice AS decimal(19, 4)) AS list_price,
    DaysToManufacture AS days_to_manufacture,
    SellStartDate AS sell_start_date,
    SellEndDate AS sell_end_date,
    DiscontinuedDate AS discontinued_date
FROM Production.Product;

SELECT
    ProductID AS product_id,
    BusinessEntityID AS vendor_id,
    AverageLeadTime AS reference_average_lead_time,
    CAST(StandardPrice AS decimal(19, 4)) AS reference_standard_price,
    CAST(LastReceiptCost AS decimal(19, 4)) AS reference_last_receipt_cost,
    LastReceiptDate AS reference_last_receipt_date,
    MinOrderQty AS reference_min_order_qty,
    MaxOrderQty AS reference_max_order_qty,
    OnOrderQty AS reference_on_order_qty,
    UnitMeasureCode AS reference_unit_measure_code
FROM Purchasing.ProductVendor;

SELECT
    ProductID AS product_id,
    LocationID AS location_id,
    Quantity AS stock_quantity,
    ModifiedDate AS record_update
FROM Production.ProductInventory;

SELECT
    ProductCategoryID AS category_id,
    Name AS category_name
FROM Production.ProductCategory;

SELECT
    ProductSubcategoryID AS subcategory_id,
    ProductCategoryID AS category_id,
    Name AS subcategory_name
FROM Production.ProductSubcategory;
