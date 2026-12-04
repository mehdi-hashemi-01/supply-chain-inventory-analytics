SELECT 'Current' AS source_table, TransactionID AS transaction_id,
       ProductID AS product_id, TransactionDate AS transaction_date,
       TransactionType AS transaction_type, Quantity AS quantity
FROM Production.TransactionHistory
UNION ALL
SELECT 'Archive', TransactionID, ProductID, TransactionDate,
       TransactionType, Quantity
FROM Production.TransactionHistoryArchive;
