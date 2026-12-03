from pathlib import Path
from decimal import Decimal
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dataset" / "processed"
REPORTS = ROOT / "reports" / "tables"
REPORTS.mkdir(parents=True, exist_ok=True)

ZERO = Decimal("0")
PRECISION = Decimal("0.0001")
MIN_ORDERS = 10
MIN_RECEIVED = 1000
STATUS_NAMES = {1: "Pending", 2: "Approved", 3: "Rejected", 4: "Complete"}


def read_csv(path):
    if not path.exists():
        raise SystemExit(f"Missing file: {path}. Run the previous stages first.")
    return pd.read_csv(path, dtype=str, keep_default_na=False)


orders = read_csv(DATA / "purchase_orders.csv")
lines = read_csv(DATA / "purchase_order_lines.csv")
suppliers = read_csv(DATA / "suppliers.csv")

for frame, keys in [(orders, ["purchase_order_id"]),
                    (lines, ["purchase_order_id", "purchase_order_detail_id"]),
                    (suppliers, ["vendor_id"])]:
    if frame.empty or frame[keys].eq("").any().any() or frame.duplicated(keys).any():
        raise SystemExit(f"Empty data or invalid keys: {keys}")

for frame in [orders, lines, suppliers]:
    frame["vendor_id"] = frame["vendor_id"].astype(int)
for frame in [orders, lines]:
    frame["status_id"] = frame["status_id"].astype(int)
    if not frame["status_id"].isin(STATUS_NAMES).all():
        raise SystemExit("Unknown order status.")
    matched = frame.merge(suppliers[["vendor_id", "vendor_name"]],
                          on="vendor_id", how="left", suffixes=("", "_master"),
                          validate="many_to_one")
    if not matched["vendor_name"].eq(matched["vendor_name_master"]).all():
        raise SystemExit("Supplier names or IDs do not match the master.")

if lines["product_id"].eq("").any():
    raise SystemExit("Missing product ID.")

quantity_fields = ["ordered_quantity", "received_quantity",
                   "rejected_quantity", "stocked_quantity"]
header_fields = ["subtotal", "tax_amount", "freight", "total_due"]

for frame, fields in [(orders, header_fields + ["line_count"] + quantity_fields),
                      (lines, ["line_total", "unit_price"] + quantity_fields)]:
    for field in fields:
        frame[field] = frame[field].map(Decimal)
        if not frame[field].map(lambda v: v.is_finite() and v >= 0).all():
            raise SystemExit(f"Invalid value in {field}.")

if not orders["total_due"].eq(orders["subtotal"] + orders["tax_amount"] + orders["freight"]).all():
    raise SystemExit("Header amounts do not reconcile.")
if not lines["line_total"].eq(lines["ordered_quantity"] * lines["unit_price"]).all():
    raise SystemExit("Line amounts do not reconcile.")
if not lines["stocked_quantity"].eq(lines["received_quantity"] - lines["rejected_quantity"]).all():
    raise SystemExit("Receipt quantities do not reconcile.")

# Verify order and line grain before grouping by vendor.
match = lines.merge(orders[["purchase_order_id", "vendor_id", "status_id"]],
                    on="purchase_order_id", how="left", suffixes=("", "_header"),
                    validate="many_to_one")
for field in ["vendor_id", "status_id"]:
    if not match[field].eq(match[field + "_header"]).all():
        raise SystemExit(f"Order-line mismatch: {field}")

line_summary = lines.groupby("purchase_order_id").agg(
    line_count=("purchase_order_detail_id", "size"),
    subtotal=("line_total", "sum"),
    ordered_quantity=("ordered_quantity", "sum"),
    received_quantity=("received_quantity", "sum"),
    rejected_quantity=("rejected_quantity", "sum"),
    stocked_quantity=("stocked_quantity", "sum"),
)
header = orders.set_index("purchase_order_id")
if set(header.index) != set(line_summary.index):
    raise SystemExit("Purchase order keys do not reconcile with the lines.")
for field in ["line_count", "subtotal"] + quantity_fields:
    if not header[field].eq(line_summary[field].reindex(header.index)).all():
        raise SystemExit(f"Order-level reconciliation failed: {field}")

print(f"Loaded {len(suppliers):,} suppliers, {len(orders):,} orders and {len(lines):,} lines.")


def total(frame, field):
    return sum(frame[field], ZERO)


def ratio(num, den, percentage=False):
    if not den:
        return None
    value = Decimal(str(num)) / Decimal(str(den))
    if percentage:
        value *= 100
    return value.quantize(PRECISION)


# Header amounts are summed once per order; receipt outcomes use lines.
def summarize(order_rows, line_rows):
    ordered = total(line_rows, "ordered_quantity")
    received = total(line_rows, "received_quantity")
    rejected = total(line_rows, "rejected_quantity")
    stocked = total(line_rows, "stocked_quantity")
    value = total(line_rows, "line_total")
    count = len(order_rows)
    reject_lines = int(line_rows["rejected_quantity"].gt(0).sum())
    short_lines = int(line_rows["received_quantity"].lt(line_rows["ordered_quantity"]).sum())
    return {
        "order_count": count,
        "line_count": len(line_rows),
        "product_count": line_rows["product_id"].nunique(),
        "ordered_line_value": value,
        "tax_amount": total(order_rows, "tax_amount"),
        "freight": total(order_rows, "freight"),
        "total_due": total(order_rows, "total_due"),
        "average_order_value": ratio(value, count),
        "ordered_quantity": ordered,
        "received_quantity": received,
        "rejected_quantity": rejected,
        "stocked_quantity": stocked,
        "receipt_shortfall_quantity": ordered - received,
        "receipt_fulfillment_rate_pct": ratio(received, ordered, True),
        "rejected_unit_rate_pct": ratio(rejected, received, True),
        "accepted_vs_ordered_rate_pct": ratio(stocked, ordered, True),
        "lines_with_rejection": reject_lines,
        "rejection_line_rate_pct": ratio(reject_lines, len(line_rows), True),
        "lines_with_short_receipt": short_lines,
        "short_receipt_line_rate_pct": ratio(short_lines, len(line_rows), True),
    }


additive = ["order_count", "line_count", "ordered_line_value", "tax_amount",
            "freight", "total_due"] + quantity_fields + [
                "receipt_shortfall_quantity", "lines_with_rejection", "lines_with_short_receipt"]
metrics = list(summarize(orders.iloc[:0], lines.iloc[:0]))
scopes = {
    "All statuses": (orders, lines),
    "Completed orders": (orders[orders["status_id"].eq(4)], lines[lines["status_id"].eq(4)]),
}

performance_frames = []
status_rows = []
checks = []


def check(scope, group, metric, expected, actual):
    expected = Decimal(str(expected))
    actual = Decimal(str(actual))
    checks.append({
        "scope": scope, "check_group": group, "metric": metric,
        "expected": expected, "actual": actual, "difference": actual - expected,
        "status": "PASS" if actual == expected else "FAIL",
    })


baseline = read_csv(REPORTS / "06_procurement_kpis.csv").set_index("scope")
status_baseline = read_csv(REPORTS / "06_order_status_kpis.csv").set_index("status_id")
prep = read_csv(REPORTS / "04_preparation_summary.csv").set_index("dataset")
product_baseline = read_csv(REPORTS / "08_product_spend.csv")

check("Master", "Prepared row counts vs stage 04", "suppliers", prep.loc["suppliers.csv", "prepared_rows"], len(suppliers))
check("Master", "Prepared row counts vs stage 04", "purchase_orders", prep.loc["purchase_orders.csv", "prepared_rows"], len(orders))
check("Master", "Prepared row counts vs stage 04", "purchase_order_lines", prep.loc["purchase_order_lines.csv", "prepared_rows"], len(lines))

for scope, (scope_orders, scope_lines) in scopes.items():
    print(f"Analyzing {scope}...")
    rows = []
    for vendor in suppliers.sort_values("vendor_id").to_dict("records"):
        vendor_id = vendor["vendor_id"]
        oh = scope_orders[scope_orders["vendor_id"].eq(vendor_id)]
        ol = scope_lines[scope_lines["vendor_id"].eq(vendor_id)]
        row = {"scope": scope, **vendor, **summarize(oh, ol)}
        row["has_purchase_activity"] = int(len(oh) > 0)
        rows.append(row)

    frame = pd.DataFrame(rows)
    frame = frame.sort_values(["has_purchase_activity", "ordered_line_value", "vendor_id"],
                              ascending=[False, False, True]).reset_index(drop=True)
    value = total(frame, "ordered_line_value")
    rank = 0
    ranks = []
    for row in frame.to_dict("records"):
        if row["has_purchase_activity"]:
            rank += 1
            ranks.append(rank)
        else:
            ranks.append(None)
    frame["spend_rank"] = pd.array(ranks, dtype="Int64")
    frame["spend_share_pct"] = [ratio(v, value, True) for v in frame["ordered_line_value"]]
    performance_frames.append(frame)

    ref = baseline.loc[scope]
    check(scope, "Supplier rollup vs stage 06", "supplier_master_count", len(suppliers), len(frame))
    for field in additive:
        check(scope, "Supplier rollup vs stage 06", field, ref[field], total(frame, field))
    check(scope, "Distinct counts vs stage 06", "suppliers_with_orders", ref["suppliers_with_orders"],
          frame["has_purchase_activity"].sum())
    check(scope, "Distinct counts vs stage 06", "purchased_products", ref["purchased_products"],
          scope_lines["product_id"].nunique())

    # Product-level checks link the supplier analysis to stage 08.
    grouped = scope_lines.groupby("product_id").agg(
        ordered_line_value=("line_total", "sum"),
        line_count=("purchase_order_detail_id", "size"),
        ordered_quantity=("ordered_quantity", "sum"),
        received_quantity=("received_quantity", "sum"),
        rejected_quantity=("rejected_quantity", "sum"),
        stocked_quantity=("stocked_quantity", "sum"),
    )
    ref_products = product_baseline[product_baseline["scope"].eq(scope)].set_index("product_id")
    check(scope, "Product detail vs stage 08", "different_product_keys", 0,
          len(set(grouped.index) ^ set(ref_products.index)))
    for field in grouped.columns:
        actual = grouped[field].map(lambda v: Decimal(str(v)))
        expected = ref_products[field].map(Decimal).reindex(grouped.index)
        check(scope, "Product detail vs stage 08", field + "_mismatches", 0,
              int((~actual.eq(expected)).sum()))

# Order status is a separate population, not a received-unit quality label.
for status_id, status_name in STATUS_NAMES.items():
    status_orders = orders[orders["status_id"].eq(status_id)]
    status_lines = lines[lines["status_id"].eq(status_id)]
    start = len(status_rows)
    for vendor_id in sorted(status_orders["vendor_id"].unique()):
        oh = status_orders[status_orders["vendor_id"].eq(vendor_id)]
        ol = status_lines[status_lines["vendor_id"].eq(vendor_id)]
        name = suppliers.loc[suppliers["vendor_id"].eq(vendor_id), "vendor_name"].iloc[0]
        status_rows.append({"vendor_id": vendor_id, "vendor_name": name,
                            "status_id": status_id, "order_status": status_name,
                            **summarize(oh, ol)})
    part = pd.DataFrame(status_rows[start:], columns=[
        "vendor_id", "vendor_name", "status_id", "order_status"] + metrics)
    ref = status_baseline.loc[str(status_id)]
    for field in additive:
        check(status_name, "Status rollup vs stage 06", field, ref[field], total(part, field))
    check(status_name, "Status rollup vs stage 06", "suppliers_with_orders", ref["suppliers_with_orders"], len(part))
    check(status_name, "Status rollup vs stage 06", "purchased_products",
          ref["purchased_products"], status_lines["product_id"].nunique())

performance = pd.concat(performance_frames, ignore_index=True)
all_vendors, complete = [f.set_index("vendor_id").copy() for f in performance_frames]
status = pd.DataFrame(status_rows, columns=["vendor_id", "vendor_name", "status_id", "order_status"] + metrics)
status["share_of_supplier_orders_pct"] = [
    ratio(r["order_count"], all_vendors.loc[r["vendor_id"], "order_count"], True)
    for r in status.to_dict("records")
]
status["share_of_supplier_line_value_pct"] = [
    ratio(r["ordered_line_value"], all_vendors.loc[r["vendor_id"], "ordered_line_value"], True)
    for r in status.to_dict("records")
]

for field in additive:
    all_status_totals = status.groupby("vendor_id")[field].sum().reindex(all_vendors.index, fill_value=ZERO)
    completed_totals = status[status["status_id"].eq(4)].set_index("vendor_id")[field].reindex(complete.index, fill_value=ZERO)
    check("All statuses", "Supplier status consistency", field + "_mismatches", 0,
          int((~all_status_totals.eq(all_vendors[field])).sum()))
    check("Completed orders", "Supplier status consistency", field + "_mismatches", 0,
          int((~completed_totals.eq(complete[field])).sum()))

# Keep master-only suppliers separate from suppliers with other-status orders.
coverage_rows = []
completed_counts = complete["order_count"].reindex(all_vendors.index)
for cohort, ids in [
    ("Completed order activity", complete.index[complete["order_count"].gt(0)]),
    ("Other statuses only", all_vendors.index[all_vendors["order_count"].gt(0) & completed_counts.eq(0)]),
    ("No recorded orders", all_vendors.index[all_vendors["order_count"].eq(0)]),
]:
    a = all_vendors.loc[ids]
    c = complete.loc[ids]
    coverage_rows.append({
        "activity_group": cohort,
        "supplier_count": len(ids),
        "supplier_share_pct": ratio(len(ids), len(suppliers), True),
        "all_order_count": total(a, "order_count"),
        "completed_order_count": total(c, "order_count"),
        "all_ordered_line_value": total(a, "ordered_line_value"),
        "completed_ordered_line_value": total(c, "ordered_line_value"),
    })
coverage = pd.DataFrame(coverage_rows)

check("Master", "Coverage partition", "supplier_count", len(suppliers), total(coverage, "supplier_count"))
for scope, prefix in [("All statuses", "all"), ("Completed orders", "completed")]:
    for field in ["order_count", "ordered_line_value"]:
        check(scope, "Coverage partition", field, baseline.loc[scope, field], total(coverage, prefix + "_" + field))

# Compare eligible completed-order suppliers with the weighted portfolio rates.
portfolio = baseline.loc["Completed orders"]
receipt_num = Decimal(portfolio["received_quantity"])
receipt_den = Decimal(portfolio["ordered_quantity"])
reject_num = Decimal(portfolio["rejected_quantity"])
reject_den = Decimal(portfolio["received_quantity"])
receipt_benchmark = ratio(receipt_num, receipt_den, True)
reject_benchmark = ratio(reject_num, reject_den, True)

review_rows = []
for vendor_id, row in complete[complete["has_purchase_activity"].eq(1)].iterrows():
    order_count = row["order_count"]
    received = row["received_quantity"]
    ordered = row["ordered_quantity"]
    rejected = row["rejected_quantity"]
    eligible = (order_count >= MIN_ORDERS and received >= MIN_RECEIVED
                and ordered > 0 and receipt_den > 0 and reject_den > 0)
    # Exact comparisons avoid making decisions on rounded displayed rates.
    receipt_flag = int(received * receipt_den < receipt_num * ordered) if eligible else None
    rejection_flag = int(rejected * reject_den > reject_num * received) if eligible else None
    if not eligible:
        flag = "Insufficient volume"
    elif receipt_flag and rejection_flag:
        flag = "Both benchmarks"
    elif receipt_flag:
        flag = "Receipt benchmark"
    elif rejection_flag:
        flag = "Quality benchmark"
    else:
        flag = "Meets both benchmarks"
    all_count = all_vendors.loc[vendor_id, "order_count"]
    review_rows.append({
        "vendor_id": vendor_id,
        "vendor_name": row["vendor_name"],
        "spend_rank": int(row["spend_rank"]),
        "ordered_line_value": row["ordered_line_value"],
        "spend_share_pct": row["spend_share_pct"],
        "all_order_count": all_count,
        "completed_order_count": order_count,
        "order_completion_rate_pct": ratio(order_count, all_count, True),
        "product_count": row["product_count"],
        "ordered_quantity": ordered,
        "received_quantity": received,
        "rejected_quantity": rejected,
        "receipt_fulfillment_rate_pct": row["receipt_fulfillment_rate_pct"],
        "rejected_unit_rate_pct": row["rejected_unit_rate_pct"],
        "receipt_benchmark_pct": receipt_benchmark,
        "rejection_benchmark_pct": reject_benchmark,
        "minimum_completed_orders": MIN_ORDERS,
        "minimum_received_quantity": MIN_RECEIVED,
        "eligible_for_review": int(eligible),
        "below_receipt_benchmark": receipt_flag,
        "above_rejection_benchmark": rejection_flag,
        "top_10_spend": int(row["spend_rank"] <= 10),
        "review_group": flag,
    })
review_columns = ["vendor_id", "vendor_name", "spend_rank", "ordered_line_value",
                  "spend_share_pct", "all_order_count", "completed_order_count",
                  "order_completion_rate_pct", "product_count", "ordered_quantity",
                  "received_quantity", "rejected_quantity", "receipt_fulfillment_rate_pct",
                  "rejected_unit_rate_pct", "receipt_benchmark_pct", "rejection_benchmark_pct",
                  "minimum_completed_orders", "minimum_received_quantity", "eligible_for_review",
                  "below_receipt_benchmark", "above_rejection_benchmark", "top_10_spend", "review_group"]
review = pd.DataFrame(review_rows, columns=review_columns)
check("Completed orders", "Review coverage", "suppliers", portfolio["suppliers_with_orders"], len(review))
check("Completed orders", "Review coverage", "ordered_line_value", portfolio["ordered_line_value"], total(review, "ordered_line_value"))

# Completion rate is meaningful over all recorded orders, not completed-only rows.
performance["all_order_count"] = performance["vendor_id"].map(all_vendors["order_count"])
performance["completed_order_count"] = performance["vendor_id"].map(complete["order_count"])
performance["order_completion_rate_pct"] = [
    ratio(c, a, True) for c, a in zip(performance["completed_order_count"], performance["all_order_count"])
]
validation = pd.DataFrame(checks)
validation.to_csv(REPORTS / "09_supplier_validation.csv", index=False, encoding="utf-8-sig")
if not validation["status"].eq("PASS").all():
    print(validation[validation["status"].eq("FAIL")].to_string(index=False))
    raise SystemExit("Supplier controls failed. Check the prepared files and previous reports.")

for frame, filename in [
    (performance, "09_supplier_performance.csv"),
    (status, "09_supplier_order_status.csv"),
    (coverage, "09_supplier_coverage.csv"),
    (review, "09_supplier_review.csv"),
]:
    frame.to_csv(REPORTS / filename, index=False, encoding="utf-8-sig")
    print(f"Saved {filename}: {len(frame):,} rows")

print(f"Supplier validation: {len(validation)} of {len(validation)} PASS")
print(f"Reports saved to: {REPORTS}")
