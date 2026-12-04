from pathlib import Path
import csv
import pyodbc

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'dataset' / 'processed'
SERVER = r'tcp:localhost,1433'
DATABASE = 'AdventureWorks2022'
DRIVER = 'ODBC Driver 18 for SQL Server'


def export_query(cursor, query, path):
    cursor.execute(query)
    columns = [column[0] for column in cursor.description]
    temp = path.with_suffix('.tmp')
    count = 0
    with temp.open('w', encoding='utf-8-sig', newline='') as file:
        writer = csv.writer(file)
        writer.writerow(columns)
        while True:
            rows = cursor.fetchmany(10000)
            if not rows:
                break
            writer.writerows(rows)
            count += len(rows)
    temp.replace(path)
    print(f'{path.name}: {count:,} rows')


def main():
    DATA.mkdir(parents=True, exist_ok=True)
    connection_string = (
        f'DRIVER={{{DRIVER}}};SERVER={SERVER};DATABASE={DATABASE};'
        'Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;'
    )
    query = (ROOT / 'sql' / '14_transaction_history.sql').read_text(encoding='utf-8')
    # Independent source totals for checking the exported rows.
    controls = '''
    SELECT 'Current' AS source_table, TransactionType AS transaction_type,
           COUNT_BIG(*) AS row_count, SUM(CAST(Quantity AS bigint)) AS total_quantity,
           MIN(TransactionDate) AS first_date, MAX(TransactionDate) AS last_date
    FROM Production.TransactionHistory GROUP BY TransactionType
    UNION ALL
    SELECT 'Archive', TransactionType, COUNT_BIG(*), SUM(CAST(Quantity AS bigint)),
           MIN(TransactionDate), MAX(TransactionDate)
    FROM Production.TransactionHistoryArchive GROUP BY TransactionType;
    '''
    print(f'Connecting to {DATABASE} on {SERVER}...')
    connection = pyodbc.connect(connection_string, timeout=15)
    try:
        cursor = connection.cursor()
        export_query(cursor, query, DATA / 'transaction_history.csv')
        export_query(cursor, controls, DATA / 'transaction_history_controls.csv')
    finally:
        connection.close()
    print('Transaction export completed.')


if __name__ == '__main__':
    main()
