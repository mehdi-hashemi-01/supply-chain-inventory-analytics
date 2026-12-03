from pathlib import Path
from collections import defaultdict
from datetime import datetime
from decimal import Decimal, InvalidOperation
import csv

import pyodbc


ROOT = Path(__file__).resolve().parents[1]
SQL_FILE = ROOT / "sql" / "05_reconciliation_source.sql"
DATA_DIR = ROOT / "dataset" / "processed"
REPORT_DIR = ROOT / "reports" / "tables"

SERVER = r"tcp:localhost,1433"
DATABASE = "AdventureWorks2022"

keys = {
    "purchase_orders.csv": ["purchase_order_id"],
    "purchase_order_lines.csv": ["purchase_order_id", "purchase_order_detail_id"],
    "suppliers.csv": ["vendor_id"],
    "products.csv": ["product_id"],
    "inventory_summary.csv": ["product_id"],
}
statuses = {1: "Pending", 2: "Approved", 3: "Rejected", 4: "Complete"}
quantity_fields = ["ordered_quantity", "received_quantity",
                   "rejected_quantity", "stocked_quantity"]
reference_fields = [
    "reference_average_lead_time", "reference_standard_price",
    "reference_last_receipt_cost", "reference_last_receipt_date",
    "reference_min_order_qty", "reference_max_order_qty",
    "reference_on_order_qty", "reference_unit_measure_code",
]
category_fields = ["category_id", "category_name", "subcategory_id", "subcategory_name"]


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        return reader.fieldnames or [], list(reader)


def save_csv(filename, columns, rows):
    with (REPORT_DIR / filename).open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def group_rows(rows, field):
    grouped = defaultdict(list)
    for row in rows:
        grouped[row[field]].append(row)
    return grouped


def date_only(value):
    return value.date() if isinstance(value, datetime) else value


def trim(value):
    return value.rstrip(" ") if isinstance(value, str) else value


def key_of(row, fields):
    return tuple(str(row.get(field)) if row.get(field) not in (None, "") else ""
                 for field in fields)


def number(value):
    result = Decimal(str(value))
    if not result.is_finite():
        raise ValueError("Non-finite number")
    return result


def same_value(expected, actual):
    if expected is None:
        return actual == ""
    if isinstance(expected, (int, float, Decimal)):
        try:
            return number(expected) == number(actual)
        except (InvalidOperation, ValueError, TypeError):
            return False
    return str(expected) == actual


# Read the existing exports. Do not regenerate them during reconciliation.
prepared = {}
for filename in keys:
    path = DATA_DIR / filename
    if not path.is_file():
        raise SystemExit(f"Missing {path}. Run stage 04 first.")
    prepared[filename] = read_csv(path)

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

if not SQL_FILE.is_file():
    raise SystemExit(f"Missing SQL file: {SQL_FILE}")

print(f"Connecting to {DATABASE} on {SERVER}...")
try:
    connection = pyodbc.connect(connection_string, timeout=10, autocommit=True)
except pyodbc.Error as error:
    raise SystemExit(f"Connection failed: {error}")

source_sets = []
try:
    cursor = connection.cursor()
    cursor.execute(SQL_FILE.read_text(encoding="utf-8-sig"))
    while True:
        if cursor.description:
            columns = [column[0] for column in cursor.description]
            rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
            source_sets.append(rows)
            print(f"Source result {len(source_sets)}: {len(rows):,} rows")
        if not cursor.nextset():
            break
    cursor.close()
finally:
    connection.close()

if len(source_sets) != 8:
    raise RuntimeError(f"Expected 8 source result sets, got {len(source_sets)}.")

(headers, details, vendors, products, product_vendors,
 inventory_records, categories, subcategories) = source_sets

header_by_id = {r["purchase_order_id"]: r for r in headers}
vendor_by_id = {r["vendor_id"]: r for r in vendors}
product_by_id = {r["product_id"]: r for r in products}
category_by_id = {r["category_id"]: r for r in categories}
subcategory_by_id = {r["subcategory_id"]: r for r in subcategories}
vendor_pairs = {(r["product_id"], r["vendor_id"]): r for r in product_vendors}

details_by_order = group_rows(details, "purchase_order_id")
products_by_vendor = group_rows(product_vendors, "vendor_id")
vendors_by_product = group_rows(product_vendors, "product_id")
inventory_by_product = group_rows(inventory_records, "product_id")


def classification(product):
    subcategory = subcategory_by_id.get(product["subcategory_id"], {})
    category = category_by_id.get(subcategory.get("category_id"), {})
    return {
        "subcategory_id": subcategory.get("subcategory_id"),
        "subcategory_name": subcategory.get("subcategory_name") or "Unclassified",
        "category_id": category.get("category_id"),
        "category_name": category.get("category_name") or "Unclassified",
    }


def order_features(header):
    order_date = date_only(header["order_date"])
    return {
        "order_status": statuses.get(header["status_id"], "Unknown"),
        "order_date": order_date,
        "order_month": order_date.replace(day=1),
        "order_year": order_date.year,
        "estimated_ship_date": date_only(header["estimated_ship_date"]),
    }


# Rebuild the expected values independently in Python from the raw rows.
expected = {filename: [] for filename in keys}

for header in headers:
    row = header.copy()
    order_id = header["purchase_order_id"]
    order_lines = details_by_order[order_id]
    ship = header["estimated_ship_date"]
    order = header["order_date"]
    row.update(order_features(header))
    row["vendor_name"] = vendor_by_id[header["vendor_id"]]["vendor_name"]
    row["invalid_ship_date"] = int(ship is not None and ship < order)
    row["estimated_ship_days"] = (
        (date_only(ship) - date_only(order)).days
        if ship is not None and ship >= order else None
    )
    row["line_count"] = len(order_lines)
    row["distinct_products"] = len({r["product_id"] for r in order_lines})
    for field in quantity_fields:
        row[field] = sum(r[field] for r in order_lines)
    row["line_total_sum"] = sum(r["line_total"] for r in order_lines)
    expected["purchase_orders.csv"].append(row)

for detail in details:
    row = detail.copy()
    header = header_by_id[detail["purchase_order_id"]]
    product = product_by_id[detail["product_id"]]
    row["vendor_id"] = header["vendor_id"]
    row["vendor_name"] = vendor_by_id[header["vendor_id"]]["vendor_name"]
    row["product_name"] = product["product_name"]
    row["product_number"] = product["product_number"]
    row["status_id"] = header["status_id"]
    row.update(order_features(header))
    row.update(classification(product))
    due = detail["due_date"]
    order = header["order_date"]
    row["due_date"] = date_only(due)
    row["invalid_due_date"] = int(due < order)
    row["planned_due_days"] = (
        (date_only(due) - date_only(order)).days if due >= order else None
    )
    pair = vendor_pairs.get((detail["product_id"], header["vendor_id"]))
    row["current_vendor_match"] = int(pair is not None)
    for field in reference_fields:
        row[field] = pair[field] if pair is not None else None
    row["reference_last_receipt_date"] = date_only(row["reference_last_receipt_date"])
    row["reference_unit_measure_code"] = trim(row["reference_unit_measure_code"])
    expected["purchase_order_lines.csv"].append(row)

for vendor in vendors:
    row = vendor.copy()
    row["current_product_count"] = len(products_by_vendor[vendor["vendor_id"]])
    expected["suppliers.csv"].append(row)

for product in products:
    product_id = product["product_id"]
    row = product.copy()
    row.update(classification(product))
    # Preserve the source subcategory ID, even when the lookup is absent.
    row["subcategory_id"] = product["subcategory_id"]
    for field in ["size_unit", "weight_unit", "product_line", "product_class", "product_style"]:
        row[field] = trim(row[field])
    for field in ["sell_start_date", "sell_end_date", "discontinued_date"]:
        row[field] = date_only(row[field])
    row["current_vendor_count"] = len(vendors_by_product[product_id])
    expected["products.csv"].append(row)

    stock_rows = inventory_by_product[product_id]
    stock = sum(r["stock_quantity"] for r in stock_rows) if stock_rows else None
    stock_fields = ["product_id", "product_name", "subcategory_id", "make_flag",
                    "finished_goods_flag", "safety_stock_level", "reorder_point", "standard_cost"]
    inventory = {field: product[field] for field in stock_fields}
    inventory.update(classification(product))
    inventory["subcategory_id"] = product["subcategory_id"]
    inventory.update({
        "has_inventory_record": int(bool(stock_rows)),
        "inventory_location_count": len(stock_rows),
        "stock_quantity": stock,
        "estimated_inventory_value": stock * product["standard_cost"] if stock is not None else None,
        "first_record_update": min(r["record_update"] for r in stock_rows) if stock_rows else None,
        "last_record_update": max(r["record_update"] for r in stock_rows) if stock_rows else None,
    })
    expected["inventory_summary.csv"].append(inventory)

REPORT_DIR.mkdir(parents=True, exist_ok=True)
summary = []
differences = []


def add_difference(dataset, key, issue, column="", source_value="", prepared_value=""):
    differences.append({
        "dataset": dataset, "key": " | ".join(key), "issue": issue,
        "column": column, "source_value": source_value, "prepared_value": prepared_value,
    })


def index_rows(dataset, rows, key_fields, source=False):
    index = {}
    missing = duplicates = 0
    prefix = "source_" if source else "prepared_"
    for row in rows:
        key = key_of(row, key_fields)
        if "" in key:
            missing += 1
            add_difference(dataset, key, prefix + "missing_key")
        elif key in index:
            duplicates += 1
            add_difference(dataset, key, prefix + "duplicate_key")
        else:
            index[key] = row
    return index, missing, duplicates


print("\nComparing keys and field values...")
for filename, key_fields in keys.items():
    columns, actual_rows = prepared[filename]
    source_rows = expected[filename]
    source_index, source_missing, source_duplicates = index_rows(
        filename, source_rows, key_fields, source=True
    )
    actual_index, missing, duplicates = index_rows(filename, actual_rows, key_fields)
    source_columns = set(source_rows[0]) if source_rows else set(key_fields)
    missing_columns = source_columns - set(columns)
    extra_columns = set(columns) - source_columns
    # Extra unnamed CSV values and duplicate headers are malformed.
    malformed = (len(columns) - len(set(columns))
                 + sum(None in row or any(v is None for v in row.values()) for row in actual_rows))
    for field in sorted(missing_columns):
        add_difference(filename, (), "missing_column", field)
    for field in sorted(extra_columns):
        add_difference(filename, (), "extra_column", field)
    if malformed:
        add_difference(filename, (), "malformed_csv", prepared_value=malformed)
    missing_keys = source_index.keys() - actual_index.keys()
    extra_keys = actual_index.keys() - source_index.keys()
    matched_keys = source_index.keys() & actual_index.keys()

    for key in sorted(missing_keys):
        add_difference(filename, key, "missing_source_key")
    for key in sorted(extra_keys):
        add_difference(filename, key, "unexpected_prepared_key")

    differing_rows = differing_cells = 0
    for key in sorted(matched_keys):
        row_changed = False
        for field in sorted(source_columns & set(columns)):
            source_value = source_index[key][field]
            actual_value = actual_index[key].get(field)
            if not same_value(source_value, actual_value):
                row_changed = True
                differing_cells += 1
                add_difference(filename, key, "value_mismatch", field, source_value, actual_value)
        differing_rows += int(row_changed)

    passed = not any([len(source_rows) != len(actual_rows), source_missing,
                      source_duplicates, missing, duplicates, missing_columns,
                      extra_columns, malformed, missing_keys, extra_keys, differing_cells])
    summary.append({
        "dataset": filename,
        "source_rows": len(source_rows), "prepared_rows": len(actual_rows),
        "matched_keys": len(matched_keys), "missing_source_keys": len(missing_keys),
        "unexpected_prepared_keys": len(extra_keys),
        "source_missing_key_rows": source_missing, "source_duplicate_key_rows": source_duplicates,
        "prepared_missing_key_rows": missing, "prepared_duplicate_key_rows": duplicates,
        "missing_columns": len(missing_columns), "extra_columns": len(extra_columns),
        "malformed_csv_issues": malformed, "mismatched_rows": differing_rows,
        "mismatched_values": differing_cells, "status": "PASS" if passed else "FAIL",
    })
    print(f"{filename}: {len(matched_keys):,} matched keys | {differing_cells:,} value differences | {summary[-1]['status']}")

save_csv("05_reconciliation_summary.csv", list(summary[0]), summary)
save_csv("05_row_differences.csv",
         ["dataset", "key", "issue", "column", "source_value", "prepared_value"], differences)


# Control totals retain exact decimal precision and separate order statuses.
controls = []


def total(rows, field, allow_null=False):
    try:
        values = []
        for row in rows:
            value = row[field]
            if allow_null and value in (None, ""):
                continue
            values.append(number(value))
        return sum(values, Decimal("0"))
    except (KeyError, InvalidOperation, ValueError, TypeError):
        return None


def control(group, metric, source_value, prepared_value):
    valid = source_value is not None and prepared_value is not None
    difference = prepared_value - source_value if valid else None
    controls.append({
        "group": group, "metric": metric, "source_value": source_value,
        "prepared_value": prepared_value, "difference": difference,
        "status": "PASS" if valid and difference == 0 else "FAIL",
    })


for filename in ["purchase_orders.csv", "purchase_order_lines.csv"]:
    source_rows = expected[filename]
    actual_rows = prepared[filename][1]
    fields = (
        ["subtotal", "tax_amount", "freight", "total_due", "line_count", "line_total_sum"] + quantity_fields
        if filename == "purchase_orders.csv" else ["line_total"] + quantity_fields
    )
    for status in ["All", 1, 2, 3, 4]:
        a = source_rows if status == "All" else [r for r in source_rows if r["status_id"] == status]
        b = actual_rows if status == "All" else [r for r in actual_rows if r.get("status_id") == str(status)]
        group = filename.replace(".csv", "") + " / " + statuses.get(status, "All statuses")
        control(group, "row_count", len(a), len(b))
        for field in fields:
            control(group, field, total(a, field), total(b, field))

for filename, fields in [
    ("suppliers.csv", ["current_product_count"]),
    ("products.csv", ["current_vendor_count"]),
    ("inventory_summary.csv", ["inventory_location_count", "has_inventory_record",
                               "stock_quantity", "estimated_inventory_value"]),
]:
    a, b = expected[filename], prepared[filename][1]
    group = filename.replace(".csv", "")
    control(group, "row_count", len(a), len(b))
    for field in fields:
        allow_null = field in ["stock_quantity", "estimated_inventory_value"]
        control(group, field, total(a, field, allow_null), total(b, field, allow_null))

save_csv("05_control_totals.csv", list(controls[0]), controls)


# Cross-file checks also test the exports without using the database.
orders = prepared["purchase_orders.csv"][1]
lines = prepared["purchase_order_lines.csv"][1]
supplier_rows = prepared["suppliers.csv"][1]
product_rows = prepared["products.csv"][1]
stock_rows = prepared["inventory_summary.csv"][1]
order_lookup = {r.get("purchase_order_id"): r for r in orders}
supplier_lookup = {r.get("vendor_id"): r for r in supplier_rows}
product_lookup = {r.get("product_id"): r for r in product_rows}
stock_lookup = {r.get("product_id"): r for r in stock_rows}
line_groups = defaultdict(list)
for row in lines:
    line_groups[row.get("purchase_order_id")].append(row)

integrity = []


def check(name, rows, predicate):
    failures = 0
    for row in rows:
        try:
            failures += int(not predicate(row))
        except (KeyError, TypeError, ValueError, InvalidOperation, AttributeError):
            failures += 1
    integrity.append({
        "check": name, "checked_rows": len(rows), "issue_count": failures,
        "status": "PASS" if failures == 0 else "FAIL",
    })


def matches_lookup(row, lookup, key, fields):
    parent = lookup[row[key]]
    return all(row[field] == parent[field] for field in fields)


def order_quantities_match(row):
    items = line_groups[row["purchase_order_id"]]
    if number(row["line_count"]) != len(items):
        return False
    if number(row["distinct_products"]) != len({item["product_id"] for item in items}):
        return False
    return all(number(row[field]) == total(items, field) for field in quantity_fields) and (
        number(row["line_total_sum"]) == total(items, "line_total")
    )


def inventory_nulls_match(row):
    if row["has_inventory_record"] == "0":
        return (number(row["inventory_location_count"]) == 0
                and all(row[field] == "" for field in [
                    "stock_quantity", "estimated_inventory_value", "first_record_update", "last_record_update"
                ]))
    if row["has_inventory_record"] == "1":
        return (number(row["inventory_location_count"]) > 0
                and number(row["stock_quantity"]) >= 0
                and number(row["estimated_inventory_value"]) ==
                number(row["stock_quantity"]) * number(row["standard_cost"])
                and bool(row["first_record_update"]) and bool(row["last_record_update"]))
    return False


check("Orders reference supplier master", orders, lambda r: r["vendor_id"] in supplier_lookup)
check("Lines reference order header", lines, lambda r: r["purchase_order_id"] in order_lookup)
check("Lines reference supplier master", lines, lambda r: r["vendor_id"] in supplier_lookup)
check("Lines reference product master", lines, lambda r: r["product_id"] in product_lookup)
check("Inventory references product master", stock_rows, lambda r: r["product_id"] in product_lookup)
check("Every product has inventory summary row", product_rows, lambda r: r["product_id"] in stock_lookup)
check("Order vendor name matches supplier", orders,
      lambda r: matches_lookup(r, supplier_lookup, "vendor_id", ["vendor_name"]))
check("Line vendor, status and dates match order", lines,
      lambda r: matches_lookup(r, order_lookup, "purchase_order_id",
                               ["vendor_id", "vendor_name", "status_id", "order_status",
                                "order_date", "order_month", "order_year", "estimated_ship_date"]))
check("Line product and classification match master", lines,
      lambda r: matches_lookup(r, product_lookup, "product_id",
                               ["product_name", "product_number"] + category_fields))
check("Inventory attributes match product master", stock_rows,
      lambda r: matches_lookup(r, product_lookup, "product_id",
                               ["product_name", "make_flag", "finished_goods_flag", "standard_cost",
                                "safety_stock_level", "reorder_point"] + category_fields))
check("Order quantities and line value match detail", orders, order_quantities_match)
check("Header subtotal equals grouped line value", orders,
      lambda r: number(r["subtotal"]) == number(r["line_total_sum"]))
check("Header total equals subtotal plus tax and freight", orders,
      lambda r: number(r["total_due"]) == number(r["subtotal"]) + number(r["tax_amount"]) + number(r["freight"]))
check("Line total equals ordered quantity times price", lines,
      lambda r: number(r["line_total"]) == number(r["ordered_quantity"]) * number(r["unit_price"]))
check("Stocked quantity equals received minus rejected", lines,
      lambda r: number(r["stocked_quantity"]) == number(r["received_quantity"]) - number(r["rejected_quantity"]))
check("Missing inventory is distinct from recorded zero", stock_rows, inventory_nulls_match)
check("Invalid due dates have no planned interval", lines,
      lambda r: ((r["invalid_due_date"] == "1" and r["planned_due_days"] == "")
                 or (r["invalid_due_date"] == "0" and number(r["planned_due_days"]) >= 0)))

save_csv("05_integrity_checks.csv", list(integrity[0]), integrity)

print("\nReconciliation results")
for label, report in [("Datasets", summary), ("Control totals", controls), ("Integrity checks", integrity)]:
    passed = sum(row["status"] == "PASS" for row in report)
    print(f"{label}: {passed}/{len(report)} passed")
print(f"Difference records: {len(differences):,}")
print(f"Reports saved to: {REPORT_DIR}")

if any(row["status"] != "PASS" for report in [summary, controls, integrity] for row in report):
    raise SystemExit("Validation failed. Review the reports before KPI analysis.")

print("Reconciliation completed successfully.")
