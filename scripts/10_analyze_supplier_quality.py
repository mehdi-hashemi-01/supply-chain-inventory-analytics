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


def read_csv(path):
    if not path.exists():
        raise SystemExit(f"Missing file: {path}. Run the previous stages first.")
    return pd.read_csv(path, dtype=str, keep_default_na=False)


lines = read_csv(DATA / "purchase_order_lines.csv")
keys = ["purchase_order_id", "purchase_order_detail_id"]
if lines.empty or lines[keys].eq("").any().any() or lines.duplicated(keys).any():
    raise SystemExit("Empty data or invalid purchase line keys.")
if lines[["vendor_id", "product_id"]].eq("").any().any():
    raise SystemExit("Missing supplier or product ID.")

lines["status_id"] = lines["status_id"].astype(int)
if not lines["status_id"].isin([1, 2, 3, 4]).all():
    raise SystemExit("Unknown order status.")
lines["order_date"] = pd.to_datetime(lines["order_date"], format="%Y-%m-%d")
if lines["order_date"].isna().any():
    raise SystemExit("Missing order date.")
lines["month"] = lines["order_date"].dt.strftime("%Y-%m")

quantity_fields = ["ordered_quantity", "received_quantity",
                   "rejected_quantity", "stocked_quantity"]
for field in ["line_total", "unit_price"] + quantity_fields:
    lines[field] = lines[field].map(Decimal)
    if not lines[field].map(lambda v: v.is_finite() and v >= 0).all():
        raise SystemExit(f"Invalid value in {field}.")
if not lines["line_total"].eq(lines["ordered_quantity"] * lines["unit_price"]).all():
    raise SystemExit("Line values do not reconcile.")
if not lines["stocked_quantity"].eq(lines["received_quantity"] - lines["rejected_quantity"]).all():
    raise SystemExit("Receipt quantities do not reconcile.")

supplier_keys = ["vendor_id", "vendor_name"]
product_keys = ["product_id", "product_name", "product_number",
                "category_id", "category_name", "subcategory_id", "subcategory_name"]
for level in ["category", "subcategory"]:
    lines.loc[lines[level + "_id"].eq(""), level + "_name"] = "Unclassified"
for fields in [supplier_keys, product_keys]:
    if lines[fields].drop_duplicates()[fields[0]].duplicated().any():
        raise SystemExit(f"Inconsistent attributes: {fields[0]}")
if lines[["purchase_order_id", "vendor_id", "status_id", "order_date"]].drop_duplicates()["purchase_order_id"].duplicated().any():
    raise SystemExit("Inconsistent order-level attributes.")

# Value at recorded line price, not a confirmed loss or refund.
lines["estimated_rejected_value"] = lines["rejected_quantity"] * lines["unit_price"]
lines["estimated_received_value"] = lines["received_quantity"] * lines["unit_price"]
lines["estimated_stocked_value"] = lines["stocked_quantity"] * lines["unit_price"]
print(f"Loaded {len(lines):,} purchase lines.")


def total(frame, field):
    return sum(frame[field], ZERO)


def ratio(num, den, percentage=True):
    if not den:
        return None
    value = Decimal(str(num)) / Decimal(str(den))
    return (value * (100 if percentage else 1)).quantize(PRECISION)


def summarize(data):
    ordered = total(data, "ordered_quantity")
    received = total(data, "received_quantity")
    rejected = total(data, "rejected_quantity")
    stocked = total(data, "stocked_quantity")
    value = total(data, "line_total")
    rejected_value = total(data, "estimated_rejected_value")
    received_value = total(data, "estimated_received_value")
    stocked_value = total(data, "estimated_stocked_value")
    affected = data[data["rejected_quantity"].gt(0)]
    orders = data["purchase_order_id"].nunique()
    rejected_orders = affected["purchase_order_id"].nunique()
    return {
        "order_count": orders,
        "line_count": len(data),
        "supplier_count": data["vendor_id"].nunique(),
        "product_count": data["product_id"].nunique(),
        "ordered_line_value": value,
        "ordered_quantity": ordered,
        "received_quantity": received,
        "rejected_quantity": rejected,
        "stocked_quantity": stocked,
        "receipt_shortfall_quantity": ordered - received,
        "lines_with_rejection": len(affected),
        "orders_with_rejection": rejected_orders,
        "lines_with_short_receipt": int(data["received_quantity"].lt(data["ordered_quantity"]).sum()),
        "estimated_received_value": received_value,
        "estimated_rejected_value": rejected_value,
        "estimated_stocked_value": stocked_value,
        "receipt_fulfillment_rate_pct": ratio(received, ordered),
        "rejected_unit_rate_pct": ratio(rejected, received),
        "rejection_line_rate_pct": ratio(len(affected), len(data)),
        "rejection_order_rate_pct": ratio(rejected_orders, orders),
        "rejected_value_share_of_ordered_pct": ratio(rejected_value, value),
        "rejected_value_share_of_received_pct": ratio(rejected_value, received_value),
    }


metrics = list(summarize(lines.iloc[:0]))
base_fields = ["line_count", "ordered_line_value"] + quantity_fields + [
    "receipt_shortfall_quantity", "lines_with_rejection", "lines_with_short_receipt"]
additive = base_fields + ["estimated_received_value", "estimated_rejected_value",
                          "estimated_stocked_value"]


def aggregate(data, group_keys):
    rows = []
    for group, part in data.groupby(group_keys, sort=False, dropna=False):
        row = dict(zip(group_keys, group))
        row.update(summarize(part))
        rows.append(row)
    return pd.DataFrame(rows, columns=group_keys + metrics)


def rank_quality(frame, ids):
    frame = frame.copy().reset_index(drop=True)
    frame["volume_eligible"] = [
        int(n >= MIN_ORDERS and q >= MIN_RECEIVED)
        for n, q in zip(frame["order_count"], frame["received_quantity"])
    ]

    # Rank eligible rates with exact ratios, rather than the rounded display rate.
    eligible = frame[frame["volume_eligible"].eq(1)].copy()
    eligible["exact_rate"] = [q / r for q, r in zip(eligible["rejected_quantity"], eligible["received_quantity"])]
    eligible = eligible.sort_values(["exact_rate"] + ids, ascending=[False] + [True] * len(ids))
    ranks = {i: rank for rank, i in enumerate(eligible.index, 1)}
    frame["rejection_rate_rank"] = pd.array([ranks.get(i) for i in frame.index], dtype="Int64")

    for field, prefix in [("rejected_quantity", "rejected_quantity"),
                          ("estimated_rejected_value", "rejected_value")]:
        ordered = frame[frame[field].gt(0)].sort_values([field] + ids, ascending=[False] + [True] * len(ids))
        amount = total(frame, field)
        running = ZERO
        ranks = {}
        shares = {}
        for rank, (i, row) in enumerate(ordered.iterrows(), 1):
            running += row[field]
            ranks[i] = rank
            shares[i] = ratio(running, amount)
        frame[prefix + "_rank"] = pd.array([ranks.get(i) for i in frame.index], dtype="Int64")
        frame[prefix + "_share_pct"] = [ratio(v, amount) for v in frame[field]]
        frame[prefix + "_cumulative_share_pct"] = [shares.get(i) for i in frame.index]
    return frame.sort_values(["estimated_rejected_value"] + ids,
                             ascending=[False] + [True] * len(ids)).reset_index(drop=True)


def concentration(scope, grain, frame, field):
    amount = total(frame, field)
    values = sorted(frame.loc[frame[field].gt(0), field], reverse=True)
    reached = None
    running = ZERO
    at_threshold = None
    for i, value in enumerate(values, 1):
        running += value
        if running >= amount * Decimal("0.8"):
            reached = i
            at_threshold = ratio(running, amount)
            break
    return {
        "scope": scope, "grain": grain, "measure": field,
        "observed_groups": len(frame),
        "groups_with_positive_measure": len(values),
        "total_measure": amount,
        "top_5_share_pct": ratio(sum(values[:5], ZERO), amount),
        "groups_to_80_pct": reached,
        "observed_group_share_to_80_pct": ratio(reached, len(frame)) if reached is not None else None,
        "cumulative_share_at_threshold_pct": at_threshold,
    }


def compare_peers(pairs, products):
    # Compare each supplier with other recorded suppliers of the same product.
    p = products.set_index("product_id")
    rows = []
    for row in pairs.to_dict("records"):
        overall = p.loc[row["product_id"]]
        other_orders = int(overall["order_count"] - row["order_count"])
        other_received = overall["received_quantity"] - row["received_quantity"]
        other_rejected = overall["rejected_quantity"] - row["rejected_quantity"]
        other_rate = ratio(other_rejected, other_received)
        eligible = (row["volume_eligible"] == 1 and other_orders >= MIN_ORDERS
                    and other_received >= MIN_RECEIVED)
        row["other_supplier_count"] = int(overall["supplier_count"] - 1)
        row["other_supplier_order_count"] = other_orders
        row["other_supplier_received_quantity"] = other_received
        row["other_supplier_rejected_quantity"] = other_rejected
        row["other_supplier_rejection_rate_pct"] = other_rate
        row["peer_review_eligible"] = int(eligible)
        row["rejection_rate_gap_pp"] = None
        row["above_peer_rejection_rate"] = None
        if eligible:
            gap = (row["rejected_quantity"] / row["received_quantity"]
                   - other_rejected / other_received) * 100
            row["rejection_rate_gap_pp"] = gap.quantize(PRECISION)
            row["above_peer_rejection_rate"] = int(gap > 0)
        rows.append(row)
    extra = ["other_supplier_count", "other_supplier_order_count",
             "other_supplier_received_quantity", "other_supplier_rejected_quantity",
             "other_supplier_rejection_rate_pct", "peer_review_eligible",
             "rejection_rate_gap_pp", "above_peer_rejection_rate"]
    return pd.DataFrame(rows, columns=list(pairs.columns) + extra)


baseline = read_csv(REPORTS / "06_procurement_kpis.csv").set_index("scope")
status_baseline = read_csv(REPORTS / "06_order_status_kpis.csv").set_index("status_id")
supplier_baseline = read_csv(REPORTS / "09_supplier_performance.csv")
product_baseline = read_csv(REPORTS / "08_product_spend.csv")
monthly_baseline = read_csv(REPORTS / "07_monthly_procurement.csv")

scopes = {
    "All statuses": lines,
    "Completed orders": lines[lines["status_id"].eq(4)],
}
summary_rows = []
group_reports = {"supplier": [], "product": [], "supplier_product": []}
monthly_rows = []
concentration_rows = []
checks = []


def check(scope, group, metric, expected, actual):
    expected = Decimal(str(expected))
    actual = Decimal(str(actual))
    checks.append({
        "scope": scope, "check_group": group, "metric": metric,
        "expected": expected, "actual": actual, "difference": actual - expected,
        "status": "PASS" if expected == actual else "FAIL",
    })


def compare_groups(scope, group, frame, reference, ids, fields):
    frame = frame.set_index(ids)
    reference = reference.set_index(ids)
    check(scope, group, "key_differences", 0, len(set(frame.index) ^ set(reference.index)))
    for field in fields:
        expected = reference[field].map(Decimal).reindex(frame.index)
        actual = frame[field].map(lambda v: Decimal(str(v)))
        check(scope, group, field + "_mismatches", 0, int((~actual.eq(expected)).sum()))


for scope, data in scopes.items():
    print(f"Analyzing {scope}...")
    overall = summarize(data)
    summary_rows.append({"scope": scope, **overall})
    ref = baseline.loc[scope]
    for field in base_fields + ["order_count"]:
        check(scope, "Overall vs stage 06", field, ref[field], overall[field])
    for field, ref_field in [("supplier_count", "suppliers_with_orders"), ("product_count", "purchased_products")]:
        check(scope, "Overall vs stage 06", field, ref[ref_field], overall[field])

    groups = {}
    for grain, group_keys, ids in [
        ("supplier", supplier_keys, ["vendor_id"]),
        ("product", product_keys, ["product_id"]),
        ("supplier_product", supplier_keys + product_keys, ["vendor_id", "product_id"]),
    ]:
        frame = rank_quality(aggregate(data, group_keys), ids)
        for field in additive:
            check(scope, f"{grain} rollup", field, overall[field], total(frame, field))
        for field in ["rejected_quantity", "estimated_rejected_value"]:
            concentration_rows.append(concentration(scope, grain, frame, field))
        groups[grain] = frame
        print(f"  {grain.replace('_', ' ').title()} groups: {len(frame):,}")

    sref = supplier_baseline[supplier_baseline["scope"].eq(scope) & supplier_baseline["has_purchase_activity"].eq("1")]
    compare_groups(scope, "Supplier detail vs stage 09", groups["supplier"], sref,
                   ["vendor_id"], base_fields + ["order_count", "product_count"])
    pref = product_baseline[product_baseline["scope"].eq(scope)]
    compare_groups(scope, "Product detail vs stage 08", groups["product"], pref,
                   ["product_id"], ["line_count", "order_count", "supplier_count", "ordered_line_value"] + quantity_fields)

    # Reconcile the supplier-product grain back to each parent group.
    pairs = groups["supplier_product"]
    for grain, key in [("supplier", "vendor_id"), ("product", "product_id")]:
        pair_totals = pairs.groupby(key)[additive].sum().reset_index()
        compare_groups(scope, f"Pair rollup to {grain}", pair_totals, groups[grain],
                       [key], additive)
    groups["supplier_product"] = compare_peers(pairs, groups["product"])
    for grain, frame in groups.items():
        frame.insert(0, "scope", scope)
        group_reports[grain].append(frame)

    # Use the same calendar and boundary-month flags as stage 07.
    calendar = monthly_baseline[monthly_baseline["scope"].eq(scope)].sort_values("month")
    if calendar.empty or calendar["month"].duplicated().any():
        raise SystemExit(f"Invalid monthly baseline for {scope}.")
    expected_months = pd.period_range(calendar["month"].iloc[0], calendar["month"].iloc[-1], freq="M").astype(str)
    if list(calendar["month"]) != list(expected_months):
        raise SystemExit("Monthly baseline has a calendar gap.")
    check(scope, "Monthly scope", "months_outside_baseline", 0, len(set(data["month"]) - set(calendar["month"])))
    rows = []
    for month in calendar.to_dict("records"):
        part = data[data["month"].eq(month["month"])]
        row = {
            "scope": scope, "month": month["month"],
            "full_calendar_month": month["full_calendar_month"],
            **summarize(part),
        }
        rows.append(row)
    for i, row in enumerate(rows):
        window = rows[max(0, i - 2):i + 1]
        row["rolling_3_month_rejection_rate_pct"] = None
        if len(window) == 3 and all(r["full_calendar_month"].lower() == "true" for r in window):
            received = sum(r["received_quantity"] for r in window)
            rejected = sum(r["rejected_quantity"] for r in window)
            row["rolling_3_month_rejection_rate_pct"] = ratio(rejected, received)
    month_frame = pd.DataFrame(rows)
    compare_groups(scope, "Monthly detail vs stage 07", month_frame, calendar,
                   ["month"], ["order_count", "line_count", "ordered_line_value"] + quantity_fields)
    for field in additive:
        check(scope, "Monthly rollup", field, overall[field], total(month_frame, field))
    monthly_rows.extend(rows)

# Preserve rejected-status orders as a separate population.
for sid, scope in [(1, "Pending"), (2, "Approved"), (3, "Rejected")]:
    row = summarize(lines[lines["status_id"].eq(sid)])
    summary_rows.append({"scope": scope, **row})
    ref = status_baseline.loc[str(sid)]
    for field in base_fields + ["order_count"]:
        check(scope, "Status vs stage 06", field, ref[field], row[field])
    check(scope, "Status vs stage 06", "supplier_count", ref["suppliers_with_orders"], row["supplier_count"])
    check(scope, "Status vs stage 06", "product_count", ref["purchased_products"], row["product_count"])

summary = pd.DataFrame(summary_rows)
all_row = summary[summary["scope"].eq("All statuses")].iloc[0]
status_rows = summary[summary["scope"].ne("All statuses")]
for field in additive + ["order_count", "orders_with_rejection"]:
    check("All statuses", "Status partition", field, all_row[field], total(status_rows, field))
for scope, data in scopes.items():
    row = summarize(data)
    check(scope, "Value identity", "received_value", row["estimated_received_value"],
          row["estimated_stocked_value"] + row["estimated_rejected_value"])
summary["share_of_all_rejected_quantity_pct"] = [ratio(v, all_row["rejected_quantity"]) for v in summary["rejected_quantity"]]
summary["share_of_all_rejected_value_pct"] = [ratio(v, all_row["estimated_rejected_value"]) for v in summary["estimated_rejected_value"]]

validation = pd.DataFrame(checks)
validation.to_csv(REPORTS / "10_quality_validation.csv", index=False, encoding="utf-8-sig")
if not validation["status"].eq("PASS").all():
    print(validation[validation["status"].eq("FAIL")].to_string(index=False))
    raise SystemExit("Quality controls failed. Check the prepared files and previous reports.")

outputs = {
    "10_quality_summary.csv": summary,
    "10_supplier_quality.csv": pd.concat([frame for frame in group_reports["supplier"] if not frame.empty], ignore_index=True),
    "10_product_quality.csv": pd.concat([frame for frame in group_reports["product"] if not frame.empty], ignore_index=True),
    "10_supplier_product_quality.csv": pd.concat([frame for frame in group_reports["supplier_product"] if not frame.empty], ignore_index=True),
    "10_monthly_quality.csv": pd.DataFrame(monthly_rows),
    "10_rejection_concentration.csv": pd.DataFrame(concentration_rows),
}
for filename, frame in outputs.items():
    frame.to_csv(REPORTS / filename, index=False, encoding="utf-8-sig")
    print(f"Saved {filename}: {len(frame):,} rows")
print(f"Quality validation: {len(validation)} of {len(validation)} PASS")
print(f"Reports saved to: {REPORTS}")
