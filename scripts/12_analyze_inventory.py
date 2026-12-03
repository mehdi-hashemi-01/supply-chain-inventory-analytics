from pathlib import Path
from decimal import Decimal
import pandas as pd
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dataset" / "processed"
REPORTS = ROOT / "reports" / "tables"
REPORTS.mkdir(parents=True, exist_ok=True)


def read_csv(path):
    if not path.is_file():
        raise SystemExit(f"Missing file: {path}. Run the previous export scripts first.")
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def integers(frame, columns, nullable=False):
    for column in columns:
        values = pd.to_numeric(frame[column].replace("", np.nan), errors="raise")
        if (not nullable and values.isna().any()) or ((values.dropna() % 1) != 0).any():
            raise SystemExit(f"Invalid integer values in {column}")
        frame[column] = values.astype("Int64")


def money(value):
    return Decimal(value) if value != "" else None


def total(series):
    values = series.dropna()
    return sum(values) if len(values) else None


def pct(n, d):
    return 100 * n / d if d else np.nan


def flag_count(series):
    return int(series.fillna(False).sum())


def save(frame, filename):
    frame.to_csv(REPORTS / filename, index=False, encoding="utf-8-sig", float_format="%.4f")
    print(f"Saved {filename}: {len(frame):,} rows")


inventory = read_csv(DATA / "inventory_summary.csv")
products = read_csv(DATA / "products.csv")
detail = read_csv(DATA / "inventory_locations.csv")
locations = read_csv(DATA / "locations.csv")

print("Checking prepared product inventory and location records...")

for frame, keys in [(inventory, ["product_id"]), (products, ["product_id"]),
                    (detail, ["product_id", "location_id"]), (locations, ["location_id"])]:
    integers(frame, keys)
    if frame.empty or frame.duplicated(keys).any():
        raise SystemExit(f"Empty file or duplicate keys: {keys}")

if set(inventory.product_id) != set(products.product_id):
    raise SystemExit("Inventory summary and product master have different product IDs.")
if not detail.product_id.isin(products.product_id).all():
    raise SystemExit("Unknown product in inventory location records.")
if not detail.location_id.isin(locations.location_id).all():
    raise SystemExit("Unknown location in inventory location records.")

attributes = ["product_name", "subcategory_id", "subcategory_name", "category_id",
              "category_name", "make_flag", "finished_goods_flag",
              "safety_stock_level", "reorder_point", "standard_cost"]

checks = []


def check(group, metric, expected, actual):
    expected = Decimal(str(expected))
    actual = Decimal(str(actual))
    checks.append({
        "check_group": group, "metric": metric, "expected": expected,
        "actual": actual, "difference": actual - expected,
        "status": "PASS" if expected == actual else "FAIL",
    })


def stop_if_failed():
    validation = pd.DataFrame(checks)
    if validation.status.eq("FAIL").any():
        save(validation, "12_inventory_validation.csv")
        print(validation[validation.status.eq("FAIL")].to_string(index=False))
        raise SystemExit("Inventory validation failed. Existing analysis reports were not replaced.")


# Compare master attributes at product grain.
compared = inventory[["product_id"] + attributes].merge(
    products[["product_id"] + attributes], on="product_id", suffixes=("_inventory", "_product"),
    validate="one_to_one"
)
for column in attributes:
    a = compared[column + "_inventory"]
    b = compared[column + "_product"]
    if column == "standard_cost":
        a, b = a.map(money), b.map(money)
    check("Master attributes", column + "_mismatches", 0, int(a.ne(b).sum()))

integers(inventory, ["make_flag", "finished_goods_flag", "safety_stock_level",
                     "reorder_point", "has_inventory_record", "inventory_location_count"])
integers(inventory, ["stock_quantity"], nullable=True)
integers(products, ["current_vendor_count"])
integers(detail, ["stock_quantity"])

inventory["standard_cost"] = inventory.standard_cost.map(money)
inventory["estimated_inventory_value"] = inventory.estimated_inventory_value.map(money)
covered = inventory.has_inventory_record.eq(1)
missing = inventory.has_inventory_record.eq(0)

check("Input rules", "unknown_coverage_flags", 0, int((~inventory.has_inventory_record.isin([0, 1])).sum()))
check("Input rules", "unknown_product_flags", 0, int((~inventory.make_flag.isin([0, 1]) | ~inventory.finished_goods_flag.isin([0, 1])).sum()))
check("Input rules", "nonpositive_thresholds", 0, int((inventory.safety_stock_level.le(0) | inventory.reorder_point.le(0)).sum()))
check("Input rules", "invalid_costs", 0, sum(v is None or not v.is_finite() or v < 0 for v in inventory.standard_cost))
check("Input rules", "negative_location_quantity", 0, int(detail.stock_quantity.lt(0).sum()))
check("Input rules", "negative_vendor_count", 0, int(products.current_vendor_count.lt(0).sum()))
check("Input rules", "blank_location_names", 0, int(locations.location_name.str.strip().eq("").sum()))
check("Coverage rules", "missing_stock_fields_on_covered_products", 0, int((covered & (inventory.stock_quantity.isna() | inventory.estimated_inventory_value.isna() | inventory.inventory_location_count.le(0))).sum()))
check("Coverage rules", "stock_fields_on_uncovered_products", 0, int((missing & (inventory.stock_quantity.notna() | inventory.estimated_inventory_value.notna() | inventory.inventory_location_count.ne(0))).sum()))
check("Coverage rules", "negative_product_quantity", 0, flag_count(inventory.stock_quantity.lt(0)))
stop_if_failed()

# Rebuild product totals from the separate location export.
by_product = detail.groupby("product_id").agg(
    rebuilt_stock=("stock_quantity", "sum"),
    rebuilt_locations=("location_id", "size"),
).reset_index()
rebuilt = inventory.merge(by_product, on="product_id", how="left", validate="one_to_one")
check("Location reconciliation", "coverage_mismatches", 0, int(rebuilt.has_inventory_record.ne(rebuilt.rebuilt_locations.notna().astype(int)).sum()))
check("Location reconciliation", "location_count_mismatches", 0, int(rebuilt.inventory_location_count.ne(rebuilt.rebuilt_locations.fillna(0)).sum()))
same_stock = rebuilt.stock_quantity.eq(rebuilt.rebuilt_stock).fillna(False) | (rebuilt.stock_quantity.isna() & rebuilt.rebuilt_stock.isna())
check("Location reconciliation", "product_quantity_mismatches", 0, int((~same_stock).sum()))
expected_values = [
    cost * int(qty) if pd.notna(qty) else None
    for cost, qty in zip(inventory.standard_cost, inventory.stock_quantity)
]
check("Location reconciliation", "product_value_mismatches", 0, sum(a != b for a, b in zip(expected_values, inventory.estimated_inventory_value)))
stop_if_failed()

# Independently compare totals with earlier reports.
profile = read_csv(REPORTS / "04_preparation_profile.csv").set_index("metric").value
controls = read_csv(REPORTS / "05_control_totals.csv")
controls = controls[controls.group.eq("inventory_summary")].set_index("metric")
source_counts = read_csv(REPORTS / "01_table_inventory.csv")
source_counts = source_counts.set_index(source_counts.columns[0])[source_counts.columns[1]]
rules = read_csv(REPORTS / "02_business_review.csv").set_index("observation").flagged_rows

for metric, actual in [
    ("products_with_inventory_record", int(covered.sum())),
    ("products_without_inventory_record", int(missing.sum())),
    ("inventory_location_records", len(detail)),
    ("recorded_zero_stock_products", flag_count(inventory.stock_quantity.eq(0))),
]:
    check("Stage 04 profile", metric, profile.loc[metric], actual)

for metric, actual in [
    ("row_count", len(inventory)),
    ("inventory_location_count", len(detail)),
    ("has_inventory_record", int(covered.sum())),
    ("stock_quantity", total(inventory.stock_quantity)),
    ("estimated_inventory_value", total(inventory.estimated_inventory_value)),
]:
    check("Stage 05 controls", metric, controls.loc[metric, "prepared_value"], actual)
    check("Stage 05 source", metric, controls.loc[metric, "source_value"], actual)

for table, actual in [("Production.Product", len(products)),
                      ("Production.ProductInventory", len(detail)),
                      ("Production.Location", len(locations))]:
    check("Stage 01 source counts", table, source_counts.loc[table], actual)

check("Stage 02 rules", "reorder_below_safety", rules.loc["ReorderPoint below SafetyStockLevel"],
      int(inventory.reorder_point.lt(inventory.safety_stock_level).sum()))
check("Stage 02 rules", "no_inventory_record", rules.loc["No inventory record"], int(missing.sum()))

relationships = read_csv(REPORTS / "03_relationship_cardinality.csv").set_index("relationship")
for name, key, parent in [("Product -> ProductInventory", "product_id", products),
                          ("Location -> ProductInventory", "location_id", locations)]:
    counts = detail.groupby(key).size().reindex(parent[key], fill_value=0)
    for metric, actual in [
        ("parents_without_children", int(counts.eq(0).sum())),
        ("parents_with_one_child", int(counts.eq(1).sum())),
        ("parents_with_many_children", int(counts.gt(1).sum())),
        ("matched_child_rows", int(counts.sum())),
        ("max_children_per_parent", int(counts.max())),
    ]:
        check("Stage 03 relationships", name + " / " + metric,
              relationships.loc[name, metric], actual)
stop_if_failed()

print("Calculating stock coverage and replenishment flags...")

stock = inventory.merge(products[["product_id", "product_number", "current_vendor_count"]],
                        on="product_id", validate="one_to_one")

# Missing inventory is unknown, not zero. Flags stay blank for those products.
stock["below_safety_stock"] = stock.stock_quantity.lt(stock.safety_stock_level)
stock["below_reorder_point"] = stock.stock_quantity.lt(stock.reorder_point)
stock["at_safety_stock"] = stock.stock_quantity.eq(stock.safety_stock_level)
stock["at_reorder_point"] = stock.stock_quantity.eq(stock.reorder_point)
stock["safety_stock_gap"] = (stock.safety_stock_level - stock.stock_quantity).clip(lower=0)
stock["reorder_point_gap"] = (stock.reorder_point - stock.stock_quantity).clip(lower=0)
stock["stock_to_safety_pct"] = stock.stock_quantity / stock.safety_stock_level * 100
stock["stock_to_reorder_pct"] = stock.stock_quantity / stock.reorder_point * 100

# Exclusive groups avoid counting the same product twice.
stock["stock_status"] = "At or above both"
safety = stock.below_safety_stock.fillna(False)
reorder = stock.below_reorder_point.fillna(False)
stock.loc[safety & ~reorder, "stock_status"] = "Below safety only"
stock.loc[~safety & reorder, "stock_status"] = "Below reorder only"
stock.loc[safety & reorder, "stock_status"] = "Below both"
stock.loc[stock.stock_quantity.eq(0).fillna(False), "stock_status"] = "Recorded zero"
stock.loc[stock.has_inventory_record.eq(0), "stock_status"] = "No inventory record"

stock["supply_type"] = stock.make_flag.map({0: "Purchased", 1: "Manufactured"})
stock["goods_type"] = stock.finished_goods_flag.map({0: "Not salable", 1: "Salable"})

# Use the same denominators for every product-level breakdown.
def summarize(frame):
    n = len(frame)
    covered_count = int(frame.has_inventory_record.sum())
    below_safety = flag_count(frame.below_safety_stock)
    below_reorder = flag_count(frame.below_reorder_point)
    below_either = flag_count(frame.below_safety_stock | frame.below_reorder_point)
    both = flag_count(frame.below_safety_stock & frame.below_reorder_point)
    return {
        "product_count": n,
        "covered_products": covered_count,
        "missing_products": n - covered_count,
        "coverage_pct": pct(covered_count, n),
        "positive_stock_products": flag_count(frame.stock_quantity.gt(0)),
        "zero_stock_products": flag_count(frame.stock_quantity.eq(0)),
        "zero_stock_pct_covered": pct(flag_count(frame.stock_quantity.eq(0)), covered_count),
        "below_safety_products": below_safety,
        "below_reorder_products": below_reorder,
        "below_either_products": below_either,
        "below_both_products": both,
        "below_safety_pct_covered": pct(below_safety, covered_count),
        "below_reorder_pct_covered": pct(below_reorder, covered_count),
        "at_safety_products": flag_count(frame.at_safety_stock),
        "at_reorder_products": flag_count(frame.at_reorder_point),
        "recorded_stock_quantity": total(frame.stock_quantity),
        "estimated_inventory_value": total(frame.estimated_inventory_value),
        "inventory_location_records": int(frame.inventory_location_count.sum()),
    }


overall = pd.DataFrame([{"scope": "All products", **summarize(stock)}])
categories = pd.DataFrame([
    {"category_name": category, **summarize(group)}
    for category, group in stock.groupby("category_name", sort=True, dropna=False)
])
segments = pd.DataFrame([
    {"supply_type": supply, "goods_type": goods, **summarize(group)}
    for (supply, goods), group in stock.groupby(["supply_type", "goods_type"], sort=True)
])

status_order = ["No inventory record", "Recorded zero", "Below both", "Below safety only",
                "Below reorder only", "At or above both"]
states = pd.DataFrame([
    {"stock_status": state, "product_count": int(stock.stock_status.eq(state).sum()),
     "share_pct_master": pct(int(stock.stock_status.eq(state).sum()), len(stock))}
    for state in status_order
])

counts = stock.inventory_location_count.value_counts().sort_index()
location_counts = pd.DataFrame({
    "inventory_location_count": counts.index,
    "product_count": counts.values,
    "share_pct_master": counts.values / len(stock) * 100,
})

# Value location stock with the same product standard cost used in stage 04.
detail = detail.merge(stock[["product_id", "standard_cost"]], on="product_id", validate="many_to_one")
detail["estimated_inventory_value"] = [cost * int(qty) for cost, qty in zip(detail.standard_cost, detail.stock_quantity)]
location_rows = []
for loc in locations.itertuples(index=False):
    part = detail[detail.location_id.eq(loc.location_id)]
    location_rows.append({
        "location_id": loc.location_id,
        "location_name": loc.location_name,
        "product_location_records": len(part),
        "positive_stock_records": flag_count(part.stock_quantity.gt(0)),
        "zero_stock_records": flag_count(part.stock_quantity.eq(0)),
        "recorded_stock_quantity": total(part.stock_quantity),
        "estimated_inventory_value": total(part.estimated_inventory_value),
    })
location_summary = pd.DataFrame(location_rows)
stock_total = total(stock.stock_quantity)
value_total = total(stock.estimated_inventory_value)
location_summary["quantity_share_pct"] = [
    pct(int(qty), int(stock_total)) if pd.notna(qty) else np.nan
    for qty in location_summary.recorded_stock_quantity
]
location_summary["value_share_pct"] = [
    pct(float(value), float(value_total)) if pd.notna(value) else np.nan
    for value in location_summary.estimated_inventory_value
]
location_summary = location_summary.sort_values(["estimated_inventory_value", "location_id"], ascending=[False, True])

# Keep missing-coverage reviews separate from measured threshold alerts.
review = stock[stock.stock_status.ne("At or above both")].copy()
review["review_type"] = np.where(review.has_inventory_record.eq(0), "Coverage review", "Threshold review")
priority = {state: n for n, state in enumerate(["Recorded zero", "Below both", "Below reorder only", "Below safety only", "No inventory record"])}
review = review.assign(sort_group=review.stock_status.map(priority)).sort_values(
    ["sort_group", "reorder_point_gap", "safety_stock_gap", "product_id"],
    ascending=[True, False, False, True]).drop(columns="sort_group")

print("Reconciling stock reports...")
base = overall.iloc[0]
additive = ["product_count", "covered_products", "missing_products", "positive_stock_products",
            "zero_stock_products", "below_safety_products", "below_reorder_products",
            "below_either_products", "below_both_products", "at_safety_products", "at_reorder_products",
            "recorded_stock_quantity", "estimated_inventory_value", "inventory_location_records"]
for label, frame in [("Category rollup", categories), ("Segment rollup", segments)]:
    for metric in additive:
        check(label, metric, base[metric], total(frame[metric]))
check("Stock states", "all_products", len(stock), int(states.product_count.sum()))
check("Stock states", "uncovered_products", base.missing_products, int(states.loc[states.stock_status.eq("No inventory record"), "product_count"].sum()))
check("Stock states", "zero_stock_products", base.zero_stock_products, int(states.loc[states.stock_status.eq("Recorded zero"), "product_count"].sum()))
check("Stock states", "covered_threshold_alerts", base.below_either_products, int(review.has_inventory_record.sum()))
check("Stock states", "both_thresholds", base.below_both_products, int(base.below_safety_products + base.below_reorder_products - base.below_either_products))
check("Stock states", "unknown_threshold_flags_on_covered", 0, int(stock.loc[stock.has_inventory_record.eq(1), ["below_safety_stock", "below_reorder_point"]].isna().sum().sum()))
check("Stock states", "known_threshold_flags_on_uncovered", 0, int(stock.loc[stock.has_inventory_record.eq(0), ["below_safety_stock", "below_reorder_point"]].notna().sum().sum()))
check("Location coverage", "products", len(stock), int(location_counts.product_count.sum()))
check("Location coverage", "product_location_records", len(detail), int((location_counts.inventory_location_count * location_counts.product_count).sum()))
check("Location rollup", "location_master_rows", len(locations), len(location_summary))
check("Location rollup", "product_location_records", len(detail), int(location_summary.product_location_records.sum()))
check("Location rollup", "recorded_stock_quantity", stock_total, total(location_summary.recorded_stock_quantity))
check("Location rollup", "estimated_inventory_value", value_total, total(location_summary.estimated_inventory_value))
check("Location rollup", "record_partition", len(detail), int((location_summary.positive_stock_records + location_summary.zero_stock_records).sum()))
stop_if_failed()

# Add value shares using the recorded stock valuation as the denominator.
for frame in (overall, categories, segments):
    frame["inventory_value_share_pct"] = [
        pct(float(v), float(value_total)) if pd.notna(v) else np.nan
        for v in frame.estimated_inventory_value
    ]

for column in ["below_safety_stock", "below_reorder_point", "at_safety_stock", "at_reorder_point"]:
    stock[column] = stock[column].astype("Int64")
    review[column] = review[column].astype("Int64")

for filename, frame in [
    ("12_inventory_summary.csv", overall),
    ("12_product_stock.csv", stock.sort_values("product_id")),
    ("12_category_stock.csv", categories),
    ("12_product_segment_stock.csv", segments),
    ("12_stock_status.csv", states),
    ("12_inventory_location_coverage.csv", location_counts),
    ("12_location_stock.csv", location_summary),
    ("12_stock_review.csv", review),
    ("12_inventory_validation.csv", pd.DataFrame(checks)),
]:
    save(frame, filename)

print("\nInventory summary:")
print(overall[["product_count", "covered_products", "missing_products", "zero_stock_products",
               "below_safety_products", "below_reorder_products", "estimated_inventory_value"]].to_string(index=False))
print(f"Validation: {len(checks)}/{len(checks)} PASS")
print("Inventory analysis completed.")
