from pathlib import Path
from decimal import Decimal
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dataset" / "processed"
REPORTS = ROOT / "reports" / "tables"
REPORTS.mkdir(parents=True, exist_ok=True)

ZERO = Decimal("0")
PRECISION = Decimal("0.0001")
JULY = "2013-07"
AUGUST = "2013-08"

lines = pd.read_csv(DATA / "purchase_order_lines.csv", dtype=str, keep_default_na=False)
if lines.empty:
    raise SystemExit("No purchase lines found. Run stage 04 first.")
keys = ["purchase_order_id", "purchase_order_detail_id"]
if lines[keys].eq("").any().any() or lines.duplicated(keys).any():
    raise SystemExit("Missing or duplicate purchase line keys. Check stage 05.")
if lines[["product_id", "vendor_id"]].eq("").any().any():
    raise SystemExit("Missing product or vendor ID.")
lines["product_id"] = lines["product_id"].astype(int)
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

# Keep missing classification as an explicit group.
for level in ["category", "subcategory"]:
    lines.loc[lines[level + "_id"].eq(""), level + "_name"] = "Unclassified"
    if lines[level + "_name"].eq("").any():
        raise SystemExit(f"Missing {level} name for a nonempty ID.")

category_keys = ["category_id", "category_name"]
subcategory_keys = category_keys + ["subcategory_id", "subcategory_name"]
product_keys = ["product_id", "product_name", "product_number"] + subcategory_keys
if lines[product_keys].drop_duplicates()["product_id"].duplicated().any():
    raise SystemExit("Inconsistent product attributes in purchase lines.")
for cols in [category_keys, ["subcategory_id", "subcategory_name"] + category_keys]:
    classified = lines[lines[cols[0]].ne("")][cols].drop_duplicates()
    if classified[cols[0]].duplicated().any():
        raise SystemExit("Inconsistent classification attributes.")

print(f"Loaded {len(lines):,} purchase lines")
print("Aggregating product and category purchasing data...")

def total(data, field):
    return sum(data[field], ZERO)


def ratio(num, den, percentage=False):
    if not den:
        return None
    result = Decimal(str(num)) / Decimal(str(den))
    if percentage:
        result *= 100
    return result.quantize(PRECISION)


# Spend excludes header-level tax and freight.
def summarize(data):
    value = total(data, "line_total")
    ordered = total(data, "ordered_quantity")
    received = total(data, "received_quantity")
    rejected = total(data, "rejected_quantity")
    stocked = total(data, "stocked_quantity")
    return {
        "line_count": len(data),
        "order_count": data["purchase_order_id"].nunique(),
        "supplier_count": data["vendor_id"].nunique(),
        "product_count": data["product_id"].nunique(),
        "ordered_line_value": value,
        "ordered_quantity": ordered,
        "received_quantity": received,
        "rejected_quantity": rejected,
        "stocked_quantity": stocked,
        "receipt_fulfillment_rate_pct": ratio(received, ordered, True),
        "rejected_unit_rate_pct": ratio(rejected, received, True),
    }


metric_fields = list(summarize(lines.iloc[:0]))
additive = ["line_count", "ordered_line_value"] + quantity_fields


def aggregate(data, group_keys, product=False):
    rows = []
    for group, part in data.groupby(group_keys, sort=False, dropna=False):
        row = dict(zip(group_keys, group))
        row.update(summarize(part))
        if product:
            row["weighted_average_unit_price"] = ratio(row["ordered_line_value"], row["ordered_quantity"])
        rows.append(row)
    columns = group_keys + metric_fields + (["weighted_average_unit_price"] if product else [])
    return pd.DataFrame(rows, columns=columns)


def rank_spend(frame, group_keys):
    frame = frame.sort_values(["ordered_line_value"] + group_keys,
                              ascending=[False] + [True] * len(group_keys)).reset_index(drop=True)
    value = total(frame, "ordered_line_value")
    quantity = total(frame, "ordered_quantity")
    running = ZERO
    shares = []
    cumulative = []
    for amount in frame["ordered_line_value"]:
        running += amount
        shares.append(ratio(amount, value, True))
        cumulative.append(ratio(running, value, True))
    frame["spend_rank"] = range(1, len(frame) + 1)
    frame["spend_share_pct"] = shares
    frame["cumulative_spend_share_pct"] = cumulative
    frame["ordered_quantity_share_pct"] = [ratio(q, quantity, True) for q in frame["ordered_quantity"]]
    return frame


def concentration(frame):
    value = total(frame, "ordered_line_value")
    running = ZERO
    count_80 = None
    if value > 0:
        for i, amount in enumerate(frame["ordered_line_value"], 1):
            running += amount
            if running >= value * Decimal("0.8"):
                count_80 = i
                break
    return {
        "purchased_products": len(frame),
        "ordered_line_value": value,
        "top_1_product_share_pct": ratio(total(frame.head(1), "ordered_line_value"), value, True),
        "top_5_product_share_pct": ratio(total(frame.head(5), "ordered_line_value"), value, True),
        "top_10_product_share_pct": ratio(total(frame.head(10), "ordered_line_value"), value, True),
        "top_20_product_share_pct": ratio(total(frame.head(20), "ordered_line_value"), value, True),
        "products_to_80_pct_spend": count_80,
        "product_share_to_80_pct_spend": ratio(count_80, len(frame), True) if count_80 is not None else None,
    }


def compare_months(data, group_keys, product=False):
    before = aggregate(data[data["month"] == JULY], group_keys, product)
    after = aggregate(data[data["month"] == AUGUST], group_keys, product)
    # Outer join retains products that appear in only one of the months.
    keep = group_keys + additive + ["order_count", "supplier_count", "product_count"]
    if product:
        keep += ["weighted_average_unit_price"]
    frame = before[keep].merge(after[keep], on=group_keys, how="outer",
                               suffixes=("_july", "_august"), validate="one_to_one")
    count_fields = additive + ["order_count", "supplier_count", "product_count"]
    for field in count_fields:
        for suffix in ["_july", "_august"]:
            column = field + suffix
            frame[column] = frame[column].map(lambda v: ZERO if pd.isna(v) else Decimal(str(v)))

    july_total = total(frame, "ordered_line_value_july")
    august_total = total(frame, "ordered_line_value_august")
    delta = august_total - july_total
    frame["line_value_change"] = frame["ordered_line_value_august"] - frame["ordered_line_value_july"]
    frame["ordered_quantity_change"] = frame["ordered_quantity_august"] - frame["ordered_quantity_july"]
    frame["spend_share_july_pct"] = [ratio(v, july_total, True) for v in frame["ordered_line_value_july"]]
    frame["spend_share_august_pct"] = [ratio(v, august_total, True) for v in frame["ordered_line_value_august"]]
    rows = []
    for row in frame.to_dict("records"):
        july, aug = row["ordered_line_value_july"], row["ordered_line_value_august"]
        q_july, q_aug = row["ordered_quantity_july"], row["ordered_quantity_august"]
        row["spend_share_change_pp"] = ((aug / august_total - july / july_total) * 100).quantize(PRECISION) if july_total and august_total else None
        row["contribution_to_net_change_pct"] = ratio(row["line_value_change"], delta, True)
        row["line_value_mom_pct"] = ratio(row["line_value_change"], july, True)
        row["comparison_group"] = (
            "Both months" if row["line_count_july"] and row["line_count_august"]
            else "August only" if row["line_count_august"] else "July only"
        )
        if product:
            row["quantity_effect"] = None
            row["unit_value_effect"] = None
            if q_july and q_aug:
                # The unit-value effect includes price and purchasing-mix differences.
                qty_effect = ((q_aug - q_july) * july / q_july).quantize(PRECISION)
                row["quantity_effect"] = qty_effect
                row["unit_value_effect"] = row["line_value_change"] - qty_effect
        rows.append(row)
    extra = ["spend_share_change_pp", "contribution_to_net_change_pct",
             "line_value_mom_pct", "comparison_group"]
    if product:
        extra += ["quantity_effect", "unit_value_effect"]
    changes = pd.DataFrame(rows, columns=list(frame.columns) + extra)
    changes = changes.sort_values(["line_value_change"] + group_keys,
                                 ascending=[False] + [True] * len(group_keys)).reset_index(drop=True)
    changes["change_rank"] = range(1, len(changes) + 1)
    return changes


baseline = pd.read_csv(REPORTS / "06_procurement_kpis.csv", dtype=str).set_index("scope")
monthly = pd.read_csv(REPORTS / "07_monthly_procurement.csv", dtype=str).set_index(["scope", "month"])
coverage = pd.read_csv(REPORTS / "03_line_join_coverage.csv", dtype=str).set_index("coverage_group")

scopes = {
    "All statuses": lines,
    "Completed orders": lines[lines["status_id"] == 4],
}
outputs = {"product": [], "category": [], "subcategory": [],
           "product_change": [], "category_change": []}
concentration_rows = []
checks = []


def check(scope, group, metric, expected, actual):
    expected = Decimal(str(expected))
    actual = Decimal(str(actual))
    checks.append({
        "scope": scope, "check_group": group, "metric": metric,
        "expected": expected, "actual": actual, "difference": actual - expected,
        "status": "PASS" if actual == expected else "FAIL",
    })


for scope, data in scopes.items():
    print(f"\nAnalyzing {scope}...")
    ref = baseline.loc[scope]
    overall = summarize(data)
    for field, stage06_field in [("order_count", "order_count"),
                                  ("supplier_count", "suppliers_with_orders"),
                                  ("product_count", "purchased_products")]:
        check(scope, "Distinct counts vs stage 06", field, ref[stage06_field], overall[field])

    for name, group_keys in [("product", product_keys), ("category", category_keys),
                              ("subcategory", subcategory_keys)]:
        frame = rank_spend(aggregate(data, group_keys, product=name == "product"), group_keys)
        for field in additive:
            check(scope, f"{name} totals vs stage 06", field, ref[field], total(frame, field))
        if name == "product":
            concentration_rows.append({"scope": scope, **concentration(frame)})
        frame.insert(0, "scope", scope)
        outputs[name].append(frame)
        print(f"  {name.title()} groups: {len(frame):,}")

    for name, group_keys in [("product_change", product_keys), ("category_change", category_keys)]:
        frame = compare_months(data, group_keys, product=name == "product_change")
        for month, suffix in [(JULY, "_july"), (AUGUST, "_august")]:
            ref_month = monthly.loc[(scope, month)]
            for field in additive:
                check(scope, f"{name} {month} vs stage 07", field, ref_month[field], total(frame, field + suffix))
            if name == "product_change":
                source = summarize(data[data["month"] == month])
                for field, reference in [("order_count", "order_count"), ("supplier_count", "suppliers_with_orders")]:
                    check(scope, f"{month} distinct counts vs stage 07", field, ref_month[reference], source[field])
        expected = Decimal(monthly.loc[(scope, AUGUST), "ordered_line_value"]) - Decimal(monthly.loc[(scope, JULY), "ordered_line_value"])
        check(scope, f"{name} net change vs stage 07", "line_value_change", expected, total(frame, "line_value_change"))
        frame.insert(0, "scope", scope)
        outputs[name].append(frame)
        print(f"  {name.replace('_', ' ').title()} groups: {len(frame):,}")

# Check classification coverage against the earlier source-level join inspection.
unclassified = summarize(lines[lines["subcategory_id"] == ""])
ref_coverage = coverage.loc["Product has no subcategory"]
for field, reference in [("line_count", "order_lines"), ("order_count", "distinct_orders"),
                         ("product_count", "distinct_products"), ("ordered_line_value", "ordered_line_value")]:
    check("All statuses", "Unclassified subcategory vs stage 03", field, ref_coverage[reference], unclassified[field])


def save(frame, filename):
    frame.to_csv(REPORTS / filename, index=False, encoding="utf-8-sig")
    print(f"Saved {filename}: {len(frame):,} rows")


validation = pd.DataFrame(checks)
save(validation, "08_spend_validation.csv")
if not validation["status"].eq("PASS").all():
    print(validation[validation["status"] == "FAIL"].to_string(index=False))
    raise SystemExit("Spend totals do not reconcile. Check the prepared files.")

names = {
    "product": "08_product_spend.csv",
    "category": "08_category_spend.csv",
    "subcategory": "08_subcategory_spend.csv",
    "product_change": "08_product_spend_change.csv",
    "category_change": "08_category_spend_change.csv",
}
for name, filename in names.items():
    save(pd.concat(outputs[name], ignore_index=True), filename)
save(pd.DataFrame(concentration_rows), "08_spend_concentration.csv")

print(f"\nSpend validation: {len(validation)} of {len(validation)} PASS")
print(f"Reports saved to: {REPORTS}")
