SET NOCOUNT ON;

-- Keep the product-location key and every recorded quantity.
SELECT
    ProductID AS product_id,
    LocationID AS location_id,
    Shelf AS shelf,
    Bin AS bin,
    Quantity AS stock_quantity,
    ModifiedDate AS modified_date
FROM Production.ProductInventory
ORDER BY ProductID, LocationID;

-- Keep the full location master, including locations with no stock records.
SELECT
    LocationID AS location_id,
    Name AS location_name
FROM Production.Location
ORDER BY LocationID;
