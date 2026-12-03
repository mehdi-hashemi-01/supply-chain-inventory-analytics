from pathlib import Path
import csv
import pyodbc


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dataset" / "processed"
SQL_FILE = ROOT / "sql" / "12_inventory_locations.sql"

SERVER = r"tcp:localhost,1433"
DATABASE = "AdventureWorks2022"

drivers = pyodbc.drivers()
if "ODBC Driver 18 for SQL Server" in drivers:
    driver = "ODBC Driver 18 for SQL Server"
elif "ODBC Driver 17 for SQL Server" in drivers:
    driver = "ODBC Driver 17 for SQL Server"
else:
    raise SystemExit("Install Microsoft ODBC Driver 18 for SQL Server.")

connection_string = (
    f"DRIVER={{{driver}}};SERVER={SERVER};DATABASE={DATABASE};"
    "Trusted_Connection=yes;Encrypt=yes;TrustServerCertificate=yes;"
)

files = {
    "inventory_locations.csv": ["product_id", "location_id"],
    "locations.csv": ["location_id"],
}

print(f"Connecting to {DATABASE} on {SERVER}...")
results = []

try:
    connection = pyodbc.connect(connection_string, timeout=10, autocommit=True)
    try:
        cursor = connection.cursor()
        cursor.execute(SQL_FILE.read_text(encoding="utf-8-sig"))
        while True:
            if cursor.description:
                columns = [column[0] for column in cursor.description]
                rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
                results.append((columns, rows))
            if not cursor.nextset():
                break
        cursor.close()
    finally:
        connection.close()
except pyodbc.Error as error:
    raise SystemExit(f"SQL Server export failed: {error}")

if len(results) != len(files):
    raise SystemExit("Unexpected number of SQL result sets.")

# Validate both exports before writing either one.
for (filename, keys), (columns, rows) in zip(files.items(), results):
    values = [tuple(row[key] for key in keys) for row in rows]
    if not rows or any(None in key for key in values) or len(values) != len(set(values)):
        raise SystemExit(f"Empty result, missing key or duplicate key: {filename}")

location_ids = {row["location_id"] for row in results[1][1]}
if any(row["location_id"] not in location_ids for row in results[0][1]):
    raise SystemExit("Inventory contains an unknown location.")

DATA.mkdir(parents=True, exist_ok=True)
for filename, (columns, rows) in zip(files, results):
    with (DATA / filename).open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Saved {filename}: {len(rows):,} rows")

print("Inventory location export completed.")
