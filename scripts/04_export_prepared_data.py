from pathlib import Path
import csv

import pyodbc


ROOT = Path(__file__).resolve().parents[1]
SQL_FILE = ROOT / "sql" / "04_data_preparation.sql"
DATA_DIR = ROOT / "dataset" / "processed"
REPORT_DIR = ROOT / "reports" / "tables"

SERVER = r"tcp:localhost,1433"
DATABASE = "AdventureWorks2022"

output_keys = {
    "purchase_orders.csv": ["purchase_order_id"],
    "purchase_order_lines.csv": ["purchase_order_id", "purchase_order_detail_id"],
    "suppliers.csv": ["vendor_id"],
    "products.csv": ["product_id"],
    "inventory_summary.csv": ["product_id"],
}

drivers = pyodbc.drivers()
if "ODBC Driver 18 for SQL Server" in drivers:
    driver = "ODBC Driver 18 for SQL Server"
elif "ODBC Driver 17 for SQL Server" in drivers:
    driver = "ODBC Driver 17 for SQL Server"
else:
    raise SystemExit("Install Microsoft ODBC Driver 18 for SQL Server.")

connection_string = (
    f"DRIVER={{{driver}}};"
    f"SERVER={SERVER};"
    f"DATABASE={DATABASE};"
    "Trusted_Connection=yes;"
    "Encrypt=yes;"
    "TrustServerCertificate=yes;"
)


def save_csv(path, columns, rows):
    with path.open("w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


if not SQL_FILE.is_file():
    raise SystemExit(f"SQL file not found: {SQL_FILE}")

print(f"Connecting to {DATABASE} on {SERVER}...")
try:
    connection = pyodbc.connect(connection_string, timeout=10, autocommit=True)
except pyodbc.Error as error:
    print("Connection failed.")
    print(error)
    raise SystemExit(1)

result_sets = []

try:
    cursor = connection.cursor()
    print("Running data preparation queries...")
    cursor.execute(SQL_FILE.read_text(encoding="utf-8-sig"))

    while True:
        if cursor.description:
            columns = [column[0] for column in cursor.description]
            rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
            result_sets.append((columns, rows))
            print(f"Result set {len(result_sets)}: {len(rows):,} rows")

        if not cursor.nextset():
            break

    cursor.close()
finally:
    connection.close()

if len(result_sets) != len(output_keys) + 1:
    raise RuntimeError(f"Expected 6 result sets, received {len(result_sets)}.")

source_counts = {
    row["dataset"]: row["source_rows"]
    for row in result_sets[-1][1]
}
if set(source_counts) != set(output_keys):
    raise RuntimeError("Source count report does not match the output files.")

REPORT_DIR.mkdir(parents=True, exist_ok=True)
DATA_DIR.mkdir(parents=True, exist_ok=True)

# Check the row count and key before writing the prepared datasets.
summary = []
prepared = {}

for filename, (columns, rows) in zip(output_keys, result_sets[:-1]):
    key_columns = output_keys[filename]
    keys = [tuple(row[column] for column in key_columns) for row in rows]
    missing_keys = sum(any(value is None for value in key) for key in keys)
    duplicate_keys = len(keys) - len(set(keys))
    source_rows = source_counts[filename]

    passed = (
        len(rows) == source_rows
        and missing_keys == 0
        and duplicate_keys == 0
    )
    summary.append({
        "dataset": filename,
        "key": " + ".join(key_columns),
        "source_rows": source_rows,
        "prepared_rows": len(rows),
        "column_count": len(columns),
        "row_difference": len(rows) - source_rows,
        "missing_key_rows": missing_keys,
        "duplicate_key_rows": duplicate_keys,
        "status": "PASS" if passed else "FAIL",
    })
    prepared[filename] = (columns, rows)
    print(f"{filename}: {len(rows):,} rows | {'PASS' if passed else 'FAIL'}")

summary_path = REPORT_DIR / "04_preparation_summary.csv"
save_csv(summary_path, list(summary[0]), summary)

if any(row["status"] == "FAIL" for row in summary):
    print(f"Check {summary_path} before continuing.")
    raise SystemExit("Validation failed. Prepared datasets were not overwritten.")

for filename, (columns, rows) in prepared.items():
    save_csv(DATA_DIR / filename, columns, rows)
    print(f"Saved {filename}")

# A small profile to review the important preparation decisions.
orders = prepared["purchase_orders.csv"][1]
lines = prepared["purchase_order_lines.csv"][1]
suppliers = prepared["suppliers.csv"][1]
products = prepared["products.csv"][1]
inventory = prepared["inventory_summary.csv"][1]

profile_checks = [
    ("purchase_orders", "completed_orders", sum(r["status_id"] == 4 for r in orders)),
    ("purchase_orders", "orders_without_lines", sum(r["line_count"] == 0 for r in orders)),
    ("purchase_orders", "missing_estimated_ship_date", sum(r["estimated_ship_date"] is None for r in orders)),
    ("purchase_orders", "invalid_ship_dates", sum(r["invalid_ship_date"] for r in orders)),
    ("purchase_orders", "total_due_all_statuses", sum(r["total_due"] for r in orders)),
    ("purchase_order_lines", "unclassified_lines", sum(r["subcategory_id"] is None for r in lines)),
    ("purchase_order_lines", "invalid_due_dates", sum(r["invalid_due_date"] for r in lines)),
    ("purchase_order_lines", "missing_current_vendor_pair", sum(r["current_vendor_match"] == 0 for r in lines)),
    ("purchase_order_lines", "line_value_all_statuses", sum(r["line_total"] for r in lines)),
    ("suppliers", "vendors_without_current_products", sum(r["current_product_count"] == 0 for r in suppliers)),
    ("products", "unclassified_products", sum(r["subcategory_id"] is None for r in products)),
    ("products", "products_without_current_vendors", sum(r["current_vendor_count"] == 0 for r in products)),
    ("inventory_summary", "products_with_inventory_record", sum(r["has_inventory_record"] == 1 for r in inventory)),
    ("inventory_summary", "products_without_inventory_record", sum(r["has_inventory_record"] == 0 for r in inventory)),
    ("inventory_summary", "inventory_location_records", sum(r["inventory_location_count"] for r in inventory)),
    ("inventory_summary", "recorded_zero_stock_products", sum(r["has_inventory_record"] == 1 and r["stock_quantity"] == 0 for r in inventory)),
]

profile = [
    {"dataset": dataset, "metric": metric, "value": value}
    for dataset, metric, value in profile_checks
]
save_csv(REPORT_DIR / "04_preparation_profile.csv", ["dataset", "metric", "value"], profile)

print("\nData preparation completed.")
print(f"Prepared data: {DATA_DIR}")
print(f"Validation reports: {REPORT_DIR}")
