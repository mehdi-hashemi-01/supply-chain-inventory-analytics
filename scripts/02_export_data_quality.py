from pathlib import Path
import csv

import pyodbc


ROOT = Path(__file__).resolve().parents[1]
SQL_FILE = ROOT / "sql" / "02_data_quality.sql"
REPORT_DIR = ROOT / "reports" / "tables"

# Match the host and port in DataGrip.
SERVER = r"tcp:localhost,1433"
DATABASE = "AdventureWorks2022"

drivers = pyodbc.drivers()

if "ODBC Driver 18 for SQL Server" in drivers:
    driver = "ODBC Driver 18 for SQL Server"
elif "ODBC Driver 17 for SQL Server" in drivers:
    driver = "ODBC Driver 17 for SQL Server"
else:
    raise SystemExit("Install Microsoft ODBC Driver 18 for SQL Server.")

# Windows authentication for the local SQL Server instance.
connection_string = (
    f"DRIVER={{{driver}}};"
    f"SERVER={SERVER};"
    f"DATABASE={DATABASE};"
    "Trusted_Connection=yes;"
    "Encrypt=yes;"
    "TrustServerCertificate=yes;"
)

output_files = [
    "02_missing_values.csv",
    "02_duplicate_keys.csv",
    "02_relationship_checks.csv",
    "02_date_checks.csv",
    "02_numeric_checks.csv",
    "02_reconciliation_checks.csv",
    "02_business_review.csv",
]

if not SQL_FILE.is_file():
    raise SystemExit(f"SQL file not found: {SQL_FILE}")

sql = SQL_FILE.read_text(encoding="utf-8-sig")

print(f"ODBC Driver: {driver}")
print(f"Connecting to {DATABASE} on {SERVER}...")

try:
    connection = pyodbc.connect(
        connection_string,
        timeout=10,
        autocommit=True
    )
except pyodbc.Error as error:
    print("Connection failed.")
    print(error)
    print("Check the SQL Server service, host, port and database name.")
    raise SystemExit(1)

try:
    print("Connected.")
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    cursor = connection.cursor()
    print("Running data quality checks...")
    cursor.execute(sql)

    file_index = 0

    while True:
        if cursor.description:
            if file_index >= len(output_files):
                raise RuntimeError("Unexpected SQL result set.")

            columns = [column[0] for column in cursor.description]
            rows = cursor.fetchall()

            output_path = REPORT_DIR / output_files[file_index]

            with output_path.open("w", newline="", encoding="utf-8-sig") as file:
                writer = csv.writer(file)
                writer.writerow(columns)
                writer.writerows(rows)

            file_index += 1
            print(f"[{file_index}/{len(output_files)}] "
                  f"{output_path.name}: {len(rows):,} rows")

            count_columns = [
                "null_rows", "duplicate_key_groups", "orphan_rows",
                "issue_count", "flagged_rows"
            ]
            for name in count_columns:
                if name in columns:
                    index = columns.index(name)
                    findings = sum(1 for row in rows if row[index] > 0)
                    print(f"  Checks with findings: {findings}/{len(rows)}")
                    break

        if not cursor.nextset():
            break

    if file_index != len(output_files):
        raise RuntimeError(
            f"Expected {len(output_files)} results, got {file_index}."
        )

    cursor.close()

finally:
    connection.close()

print("Data quality assessment completed.")
print(f"Reports saved to: {REPORT_DIR}")
