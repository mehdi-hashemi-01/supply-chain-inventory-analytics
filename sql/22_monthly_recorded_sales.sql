-- Optional source check: same Sales stream used in stage 14.
-- June and July remain in the audit calendar, not the forecast fit.
WITH months AS (
    SELECT CAST('20110501' AS date) AS month_start
    UNION ALL
    SELECT DATEADD(month, 1, month_start)
    FROM months
    WHERE month_start < '20140701'
),
sales AS (
    SELECT ProductID, TransactionDate, Quantity
    FROM Production.TransactionHistory
    WHERE TransactionType = 'S'
      AND TransactionDate >= '20110501' AND TransactionDate < '20140801'
    UNION ALL
    SELECT ProductID, TransactionDate, Quantity
    FROM Production.TransactionHistoryArchive
    WHERE TransactionType = 'S'
      AND TransactionDate >= '20110501' AND TransactionDate < '20140801'
),
monthly AS (
    SELECT ProductID, DATEFROMPARTS(YEAR(TransactionDate), MONTH(TransactionDate), 1) AS month_start,
           SUM(CAST(Quantity AS bigint)) AS quantity, COUNT_BIG(*) AS transaction_count
    FROM sales
    GROUP BY ProductID, DATEFROMPARTS(YEAR(TransactionDate), MONTH(TransactionDate), 1)
)
SELECT p.ProductID AS product_id, 'S' AS transaction_type,
       CONVERT(char(7), m.month_start, 120) AS month,
       COALESCE(s.quantity, 0) AS quantity,
       COALESCE(s.transaction_count, 0) AS transaction_count, 'Sales' AS activity
FROM Production.Product p
CROSS JOIN months m
LEFT JOIN monthly s ON s.ProductID = p.ProductID AND s.month_start = m.month_start
ORDER BY p.ProductID, m.month_start
OPTION (MAXRECURSION 100);
