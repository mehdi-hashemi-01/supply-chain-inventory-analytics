-- Optional read-only extract. Same May 2011 through May 2014 horizon as the monthly screen.
WITH sales AS (
    SELECT ProductID, TransactionDate FROM Production.TransactionHistory
    WHERE TransactionType = 'S' AND Quantity > 0
    UNION ALL
    SELECT ProductID, TransactionDate FROM Production.TransactionHistoryArchive
    WHERE TransactionType = 'S' AND Quantity > 0
), dates AS (
    SELECT ProductID, CAST(MAX(TransactionDate) AS date) AS last_sale_date
    FROM sales WHERE TransactionDate >= '20110501' AND TransactionDate < '20140601'
    GROUP BY ProductID
)
SELECT p.ProductID AS product_id, CAST('20140531' AS date) AS as_of,
       d.last_sale_date, CAST(p.SellStartDate AS date) AS sell_start,
       CAST(p.SellEndDate AS date) AS sell_end, CAST(p.DiscontinuedDate AS date) AS discontinued
FROM Production.Product AS p
LEFT JOIN dates AS d ON p.ProductID = d.ProductID
ORDER BY p.ProductID;
