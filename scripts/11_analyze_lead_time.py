from pathlib import Path
from decimal import Decimal
import pandas as pd
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dataset" / "processed"
REPORTS = ROOT / "reports" / "tables"
REPORTS.mkdir(parents=True, exist_ok=True)

MIN_OBSERVATIONS = 10
COMPLETE = "Completed orders"
ALL = "All statuses"


def read_csv(path):
    if not path.is_file():
        raise SystemExit(f"Missing file: {path}. Run the previous stages first.")
    return pd.read_csv(path, dtype=str, keep_default_na=False)


orders = read_csv(DATA / "purchase_orders.csv")
lines = read_csv(DATA / "purchase_order_lines.csv")
order_key = "purchase_order_id"
line_keys = [order_key, "purchase_order_detail_id"]
pair_keys = ["vendor_id", "product_id"]
for frame, keys in [(orders, [order_key]), (lines, line_keys)]:
    if frame.empty or frame[keys].eq("").any().any() or frame.duplicated(keys).any():
        raise SystemExit("Empty data, missing key or duplicate purchase record.")
if not orders.status_id.isin(["1", "2", "3", "4"]).all():
    raise SystemExit("Unknown order status.")
if lines[pair_keys].eq("").any().any():
    raise SystemExit("Missing supplier or product ID.")

checks = []


def check(scope, group, metric, expected, actual):
    expected = Decimal(str(expected))
    actual = Decimal(str(actual))
    checks.append({
        "scope": scope, "check_group": group, "metric": metric,
        "expected": expected, "actual": actual, "difference": actual - expected,
        "status": "PASS" if expected == actual else "FAIL",
    })


def same_values(actual, expected):
    return int((~(actual.eq(expected) | (actual.isna() & expected.isna()))).sum())


def sum_money(frame, column):
    return sum(map(Decimal, frame[column]), Decimal("0"))


# Verify header attributes before using dates at line grain.
header_columns = ["vendor_id", "vendor_name", "status_id", "order_date", "estimated_ship_date"]
header = lines[[order_key] + header_columns].merge(
    orders[[order_key] + header_columns], on=order_key, how="left",
    suffixes=("_line", "_header"), validate="many_to_one", indicator=True,
)
check(ALL, "Header and line keys", "orphan_lines", 0, header["_merge"].ne("both").sum())
check(ALL, "Header and line keys", "orders_without_lines", 0,
      len(set(orders[order_key]) - set(lines[order_key])))
for column in header_columns:
    check(ALL, "Header and line attributes", column + "_mismatches", 0,
          header[column + "_line"].ne(header[column + "_header"]).sum())

if lines.groupby("vendor_id").vendor_name.nunique().gt(1).any():
    raise SystemExit("Inconsistent supplier names.")
if lines.groupby("product_id").product_name.nunique().gt(1).any():
    raise SystemExit("Inconsistent product names.")
if lines.groupby(pair_keys).reference_average_lead_time.nunique().gt(1).any():
    raise SystemExit("Inconsistent lead-time reference within a supplier-product pair.")

# Dates are calendar dates. Missing and invalid intervals remain unavailable.
for frame in (orders, lines):
    for column in ["order_date", "estimated_ship_date"]:
        frame[column] = pd.to_datetime(frame[column], format="%Y-%m-%d")
    if frame.order_date.isna().any():
        raise SystemExit("Missing purchase order date.")
    frame["month"] = frame.order_date.dt.strftime("%Y-%m")
    frame["raw_ship_days"] = (frame.estimated_ship_date - frame.order_date).dt.days
    frame["ship_days"] = frame.raw_ship_days.where(frame.raw_ship_days.ge(0))

lines["due_date"] = pd.to_datetime(lines["due_date"], format="%Y-%m-%d")
lines["raw_due_days"] = (lines.due_date - lines.order_date).dt.days
lines["due_days"] = lines.raw_due_days.where(lines.raw_due_days.ge(0))
lines["ship_to_due_days"] = (lines.due_date - lines.estimated_ship_date).dt.days.where(
    lines.ship_days.notna() & lines.due_days.notna()
)
if not lines.current_vendor_match.isin(["0", "1"]).all():
    raise SystemExit("Unknown current supplier-product match flag.")

reference = pd.to_numeric(lines.reference_average_lead_time.mask(
    lines.reference_average_lead_time.eq("")), errors="raise")
lines["reference_days"] = reference.where(
    np.isfinite(reference) & reference.gt(0) & lines.current_vendor_match.eq("1")
)
lines["planned_reference_gap_days"] = lines.due_days - lines.reference_days

check(ALL, "Prepared interval checks", "estimated_ship_days_mismatches", 0,
      same_values(orders.ship_days, pd.to_numeric(orders.estimated_ship_days.mask(orders.estimated_ship_days.eq("")))))
check(ALL, "Prepared interval checks", "planned_due_days_mismatches", 0,
      same_values(lines.due_days, pd.to_numeric(lines.planned_due_days.mask(lines.planned_due_days.eq("")))))
check(ALL, "Prepared interval checks", "invalid_ship_flag_mismatches", 0,
      same_values(orders.raw_ship_days.lt(0).astype(int), orders.invalid_ship_date.astype(int)))
check(ALL, "Prepared interval checks", "invalid_due_flag_mismatches", 0,
      same_values(lines.raw_due_days.lt(0).astype(int), lines.invalid_due_date.astype(int)))
valid = lines.ship_to_due_days.notna()
check(ALL, "Prepared interval checks", "interval_identity_mismatches", 0,
      same_values(lines.loc[valid, "ship_to_due_days"],
                  lines.loc[valid, "due_days"] - lines.loc[valid, "ship_days"]))

profile = read_csv(REPORTS / "04_preparation_profile.csv").set_index("metric")
for metric, actual in [
    ("completed_orders", orders.status_id.eq("4").sum()),
    ("missing_estimated_ship_date", orders.estimated_ship_date.isna().sum()),
    ("invalid_ship_dates", orders.raw_ship_days.lt(0).sum()),
    ("invalid_due_dates", lines.raw_due_days.lt(0).sum()),
    ("missing_current_vendor_pair", lines.current_vendor_match.eq("0").sum()),
]:
    check(ALL, "Stage 04 profile", metric, profile.loc[metric, "value"], actual)

# Each metric has its own observation grain.
metrics = {
    "estimated_ship_days": ("order", "ship_days"),
    "planned_due_days": ("line", "due_days"),
    "scheduled_ship_to_due_days": ("line", "ship_to_due_days"),
    "reference_lead_days": ("supplier_product", "reference_days"),
    "planned_reference_gap_days": ("line", "planned_reference_gap_days"),
}


def metric_values(o, l):
    pairs = l.drop_duplicates(pair_keys)
    frames = {"order": o, "line": l, "supplier_product": pairs}
    return {name: frames[grain][field] for name, (grain, field) in metrics.items()}


def stats(series):
    observed = series.dropna()
    n = len(observed)
    return {
        "observations": len(series),
        "valid_observations": n,
        "excluded_observations": len(series) - n,
        "valid_share_pct": 100 * n / len(series) if len(series) else np.nan,
        "sum_days": observed.sum(),
        "mean_days": observed.mean(),
        "median_days": observed.median() if n else np.nan,
        "std_days": observed.std(ddof=1) if n > 1 else np.nan,
        "min_days": observed.min(),
        "p10_days": observed.quantile(0.10) if n else np.nan,
        "p90_days": observed.quantile(0.90) if n else np.nan,
        "max_days": observed.max(),
        "negative_count": int(observed.lt(0).sum()),
        "zero_count": int(observed.eq(0).sum()),
        "positive_count": int(observed.gt(0).sum()),
        "negative_share_pct": 100 * observed.lt(0).sum() / n if n else np.nan,
        "volume_eligible": int(n >= MIN_OBSERVATIONS),
    }


def summarize(o, l, keys, include_reference=True):
    rows = []
    for metric, series in metric_values(o, l).items():
        if metric == "reference_lead_days" and not include_reference:
            continue
        rows.append({**keys, "metric": metric, "grain": metrics[metric][0], **stats(series)})
    return rows


def compare_counts(scope, group, actual, baseline, keys, columns):
    actual = actual.set_index(keys)
    baseline = baseline.set_index(keys)
    check(scope, group, "key_differences", 0, len(set(actual.index) ^ set(baseline.index)))
    for column in columns:
        ref = baseline[column].map(Decimal).reindex(actual.index)
        current = actual[column].map(lambda v: Decimal(str(v)))
        check(scope, group, column + "_mismatches", 0, (~current.eq(ref)).sum())


kpis = read_csv(REPORTS / "06_procurement_kpis.csv").set_index("scope")
status_kpis = read_csv(REPORTS / "06_order_status_kpis.csv").set_index("status_id")
monthly_base = read_csv(REPORTS / "07_monthly_procurement.csv")
supplier_base = read_csv(REPORTS / "09_supplier_performance.csv")
pair_base = read_csv(REPORTS / "10_supplier_product_quality.csv")

scopes = {
    ALL: None, COMPLETE: "4", "Pending": "1", "Approved": "2", "Rejected": "3",
}
summary_rows, distribution_rows, supplier_rows = [], [], []
pair_rows, monthly_rows, exception_rows = [], [], []

print(f"Loaded {len(orders):,} orders and {len(lines):,} lines.")

for scope, status in scopes.items():
    o = orders if status is None else orders[orders.status_id.eq(status)]
    l = lines if status is None else lines[lines.status_id.eq(status)]
    print(f"Analyzing {scope}...")

    baseline = kpis.loc[scope] if scope in (ALL, COMPLETE) else status_kpis.loc[status]
    for key, actual in [
        ("order_count", len(o)), ("line_count", len(l)),
        ("suppliers_with_orders", o.vendor_id.nunique()), ("purchased_products", l.product_id.nunique()),
        ("ordered_line_value", sum_money(l, "line_total")),
    ]:
        check(scope, "Stage 06 KPIs", key, baseline[key], actual)

    summaries = summarize(o, l, {"scope": scope})
    summary_rows.extend(summaries)
    for row in summaries:
        name = row["metric"]
        series = metric_values(o, l)[name].dropna()
        counts = series.value_counts().sort_index()
        for day, count in counts.items():
            distribution_rows.append({"scope": scope, "metric": name, "grain": row["grain"],
                                      "days": day, "count": count,
                                      "share_pct": 100 * count / len(series)})
        check(scope, "Distribution", name + "_count", row["valid_observations"], counts.sum())
        check(scope, "Distribution", name + "_sum_days", row["sum_days"],
              sum(day * count for day, count in counts.items()))
        check(scope, "Coverage", name + "_partition", row["observations"],
              row["valid_observations"] + row["excluded_observations"])

    if scope not in (ALL, COMPLETE):
        continue

    # Supplier statistics: order dates are counted once per order.
    supplier_counts = []
    scope_supplier_rows = []
    for vendor_id, vendor_orders in o.groupby("vendor_id"):
        vendor_lines = l[l.vendor_id.eq(vendor_id)]
        keys = {"scope": scope, "vendor_id": vendor_id,
                "vendor_name": vendor_orders.vendor_name.iloc[0],
                "order_count": len(vendor_orders), "line_count": len(vendor_lines),
                "ordered_line_value": sum_money(vendor_lines, "line_total")}
        scope_supplier_rows.extend(summarize(vendor_orders, vendor_lines, keys))
        supplier_counts.append(keys)
    supplier_rows.extend(scope_supplier_rows)
    ref = supplier_base[supplier_base.scope.eq(scope) & supplier_base.has_purchase_activity.eq("1")]
    supplier_count_frame = pd.DataFrame(supplier_counts, columns=[
        "scope", "vendor_id", "vendor_name", "order_count", "line_count", "ordered_line_value"])
    compare_counts(scope, "Stage 09 supplier coverage", supplier_count_frame, ref,
                   ["vendor_id"], ["order_count", "line_count", "ordered_line_value"])

    # Reference lead time is counted once per observed supplier-product pair.
    scope_pairs = []
    for (vendor_id, product_id), group in l.groupby(pair_keys):
        planned = stats(group.due_days)
        gap = stats(group.planned_reference_gap_days)
        scope_pairs.append({
            "scope": scope, "vendor_id": vendor_id, "vendor_name": group.vendor_name.iloc[0],
            "product_id": product_id, "product_name": group.product_name.iloc[0],
            "order_count": group[order_key].nunique(), "line_count": len(group),
            "ordered_line_value": sum_money(group, "line_total"),
            "reference_lead_days": group.reference_days.iloc[0],
            "valid_planned_lines": planned["valid_observations"],
            "excluded_planned_lines": planned["excluded_observations"],
            "mean_planned_days": planned["mean_days"], "median_planned_days": planned["median_days"],
            "p90_planned_days": planned["p90_days"], "std_planned_days": planned["std_days"],
            "valid_gap_lines": gap["valid_observations"], "mean_gap_days": gap["mean_days"],
            "median_gap_days": gap["median_days"], "negative_gap_lines": gap["negative_count"],
            "zero_gap_lines": gap["zero_count"], "positive_gap_lines": gap["positive_count"],
            "gap_volume_eligible": gap["volume_eligible"],
        })
    pair_rows.extend(scope_pairs)
    pair_count_frame = pd.DataFrame(scope_pairs, columns=[
        "scope", "vendor_id", "product_id", "order_count", "line_count", "ordered_line_value"])
    ref = pair_base[pair_base.scope.eq(scope)]
    compare_counts(scope, "Stage 10 pair coverage", pair_count_frame, ref,
                   pair_keys, ["order_count", "line_count", "ordered_line_value"])

    # Keep zero-activity months and boundary flags from stage 07.
    calendar = monthly_base[monthly_base.scope.eq(scope)].sort_values("month")
    if calendar.empty or calendar.month.duplicated().any():
        raise SystemExit("Invalid stage 07 calendar.")
    if list(calendar.month) != list(pd.period_range(calendar.month.iloc[0], calendar.month.iloc[-1], freq="M").astype(str)):
        raise SystemExit("Stage 07 calendar has missing months.")
    check(scope, "Monthly scope", "months_outside_calendar", 0,
          len(set(o.month) - set(calendar.month)))
    scope_monthly_rows = []
    for month in calendar.to_dict("records"):
        mo, ml = o[o.month.eq(month["month"])], l[l.month.eq(month["month"])]
        check(scope, "Stage 07 monthly counts", month["month"] + "_orders", month["order_count"], len(mo))
        check(scope, "Stage 07 monthly counts", month["month"] + "_lines", month["line_count"], len(ml))
        keys = {"scope": scope, "month": month["month"], "full_calendar_month": month["full_calendar_month"],
                "order_count": len(mo), "line_count": len(ml)}
        scope_monthly_rows.extend(summarize(mo, ml, keys, include_reference=False))
    monthly_rows.extend(scope_monthly_rows)

    for name, rows in [("Supplier", scope_supplier_rows), ("Monthly", scope_monthly_rows)]:
        for summary in summaries:
            metric = summary["metric"]
            if name == "Monthly" and metric == "reference_lead_days":
                continue
            group = [r for r in rows if r["metric"] == metric]
            for field in ("observations", "valid_observations", "excluded_observations",
                          "sum_days", "negative_count", "zero_count", "positive_count"):
                check(scope, name + " rollup", metric + "_" + field,
                      summary[field], sum(r[field] for r in group))

# Keep date exceptions at their native grain. One record can have multiple flags.
exception_columns = [order_key, "purchase_order_detail_id", "vendor_id", "vendor_name",
                     "product_id", "product_name", "status_id", "order_date",
                     "estimated_ship_date", "due_date", "raw_ship_days", "raw_due_days",
                     "ship_to_due_days", "reference_average_lead_time"]
for grain, frame, rules in [
    ("order", orders, [
        ("Missing estimated shipment date", orders.estimated_ship_date.isna()),
        ("Estimated shipment before order", orders.raw_ship_days.lt(0)),
    ]),
    ("line", lines, [
        ("Missing expected receipt date", lines.due_date.isna()),
        ("Expected receipt before order", lines.raw_due_days.lt(0)),
        ("Expected receipt before estimated shipment", lines.ship_to_due_days.lt(0)),
        ("Missing or invalid lead-time reference", lines.reference_days.isna()),
    ]),
]:
    for issue, mask in rules:
        affected = frame.loc[mask].reindex(columns=exception_columns)
        for row in affected.to_dict("records"):
            exception_rows.append({"issue": issue, "grain": grain, **row})
        check(ALL, "Exception detail", issue, mask.sum(),
              sum(r["issue"] == issue for r in exception_rows))

# Order and line metrics partition by status; reference pairs can overlap.
summary = pd.DataFrame(summary_rows)
for metric in metrics:
    if metric == "reference_lead_days":
        continue
    part = summary[summary.metric.eq(metric)].set_index("scope")
    for field in ("observations", "valid_observations", "excluded_observations", "sum_days"):
        check(ALL, "Status partition", metric + "_" + field,
              part.loc[ALL, field], part.drop(ALL)[field].sum())

validation = pd.DataFrame(checks)
validation.to_csv(REPORTS / "11_lead_time_validation.csv", index=False, encoding="utf-8-sig")
if not validation.status.eq("PASS").all():
    print(validation[validation.status.eq("FAIL")].to_string(index=False))
    raise SystemExit("Lead-time validation failed. Check the prepared files and previous reports.")

outputs = {
    "11_lead_time_summary.csv": summary,
    "11_lead_time_distribution.csv": pd.DataFrame(distribution_rows, columns=[
        "scope", "metric", "grain", "days", "count", "share_pct"]),
    "11_supplier_lead_time.csv": pd.DataFrame(supplier_rows),
    "11_supplier_product_lead_time.csv": pd.DataFrame(pair_rows),
    "11_monthly_lead_time.csv": pd.DataFrame(monthly_rows),
    "11_lead_time_exceptions.csv": pd.DataFrame(exception_rows, columns=["issue", "grain"] + exception_columns),
}
for filename, frame in outputs.items():
    frame.to_csv(REPORTS / filename, index=False, encoding="utf-8-sig", float_format="%.4f")
    print(f"Saved {filename}: {len(frame):,} rows")

print(f"Lead-time validation: {len(validation)} of {len(validation)} PASS")
print("All intervals describe estimated or planned dates, not actual delivery.")
