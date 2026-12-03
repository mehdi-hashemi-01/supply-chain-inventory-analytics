from pathlib import Path
from decimal import Decimal
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "dataset" / "processed"
REPORTS = ROOT / "reports" / "tables"
REPORTS.mkdir(parents=True, exist_ok=True)

money_fields = ["subtotal", "tax_amount", "freight", "total_due", "line_total_sum"]
quantity_fields = ["ordered_quantity", "received_quantity",
                   "rejected_quantity", "stocked_quantity"]
precision = Decimal("0.0001")

orders = pd.read_csv(DATA / "purchase_orders.csv", dtype=str, keep_default_na=False)
if orders.empty or orders["purchase_order_id"].eq("").any() or orders["purchase_order_id"].duplicated().any():
    raise SystemExit("Missing or duplicate order keys. Check stage 05.")

orders["order_date"] = pd.to_datetime(orders["order_date"], format="%Y-%m-%d", errors="raise")
if orders["order_date"].isna().any():
    raise SystemExit("Missing order dates.")
orders["status_id"] = orders["status_id"].astype(int)
if not orders["status_id"].isin([1, 2, 3, 4]).all():
    raise SystemExit("Unknown order status.")
for field in money_fields + quantity_fields + ["line_count"]:
    orders[field] = orders[field].map(Decimal)
    if not orders[field].map(lambda value: value.is_finite() and value >= 0).all():
        raise SystemExit(f"Invalid value in {field}.")

if not orders["subtotal"].eq(orders["line_total_sum"]).all():
    raise SystemExit("Order subtotals do not match line totals.")
if not orders["total_due"].eq(orders["subtotal"] + orders["tax_amount"] + orders["freight"]).all():
    raise SystemExit("Total due does not reconcile.")
if not orders["stocked_quantity"].eq(orders["received_quantity"] - orders["rejected_quantity"]).all():
    raise SystemExit("Receipt quantities do not reconcile.")

orders["month"] = orders["order_date"].dt.to_period("M")
orders["year"] = orders["order_date"].dt.year
start = orders["order_date"].min().normalize()
end = orders["order_date"].max().normalize()
months = pd.period_range(start, end, freq="M")
years = range(start.year, end.year + 1)

print(f"Loaded {len(orders):,} purchase orders")
print(f"Observed order dates: {start.date()} to {end.date()}")

# Coverage comes from the full order population, not each status filter.
def full_month(period):
    return period.start_time.normalize() >= start and period.end_time.normalize() <= end


def full_year(year):
    return pd.Timestamp(year, 1, 1) >= start and pd.Timestamp(year, 12, 31) <= end


def divide(num, den, percentage=False):
    if not den:
        return None
    value = Decimal(str(num)) / Decimal(str(den))
    if percentage:
        value *= 100
    return value.quantize(precision)


def total(data, column):
    return sum(data[column], Decimal("0"))


def summarize(data):
    count = len(data)
    subtotal = total(data, "subtotal")
    ordered = total(data, "ordered_quantity")
    received = total(data, "received_quantity")
    rejected = total(data, "rejected_quantity")
    stocked = total(data, "stocked_quantity")
    return {
        "order_count": count,
        "line_count": total(data, "line_count"),
        "completed_order_count": int(data["status_id"].eq(4).sum()),
        "suppliers_with_orders": data["vendor_id"].nunique(),
        "ordered_line_value": subtotal,
        "tax_amount": total(data, "tax_amount"),
        "freight": total(data, "freight"),
        "total_due": total(data, "total_due"),
        "average_order_value": divide(subtotal, count),
        "ordered_quantity": ordered,
        "received_quantity": received,
        "rejected_quantity": rejected,
        "stocked_quantity": stocked,
        "receipt_fulfillment_rate_pct": divide(received, ordered, True),
        "rejected_unit_rate_pct": divide(rejected, received, True),
        "accepted_vs_ordered_rate_pct": divide(stocked, ordered, True),
    }


growth_fields = ["ordered_line_value", "order_count", "ordered_quantity", "average_order_value"]


def add_growth(current, previous, prefix, comparable):
    for field in growth_fields:
        current[prefix + "_" + field + "_pct"] = None
    current[prefix + "_order_count_effect"] = None
    current[prefix + "_average_order_value_effect"] = None
    if not comparable or previous is None:
        return

    for field in growth_fields:
        old = previous[field]
        new = current[field]
        if field == "average_order_value":
            if previous["order_count"] and current["order_count"]:
                old = previous["ordered_line_value"] / previous["order_count"]
                new = current["ordered_line_value"] / current["order_count"]
        if old is not None and new is not None and old != 0:
            current[prefix + "_" + field + "_pct"] = divide(new - old, old, True)

    # Split the subtotal change into order count and average order value effects.
    old_count = previous["order_count"]
    new_count = current["order_count"]
    if old_count > 0 and new_count > 0:
        old_value = previous["ordered_line_value"]
        new_value = current["ordered_line_value"]
        count_effect = ((new_count - old_count) * old_value / old_count).quantize(precision)
        value_effect = new_value - old_value - count_effect
        current[prefix + "_order_count_effect"] = count_effect
        current[prefix + "_average_order_value_effect"] = value_effect


def save(rows, filename, columns=None):
    frame = pd.DataFrame(rows, columns=columns)
    frame.to_csv(REPORTS / filename, index=False, encoding="utf-8-sig")
    print(f"Saved {filename}: {len(frame):,} rows")
    return frame


scopes = {
    "All statuses": orders,
    "Completed orders": orders[orders["status_id"] == 4],
}
monthly_rows = []
yearly_rows = []
comparable_rows = []
season_rows = []
extreme_rows = []
validation_rows = []

# Intersect the fully covered calendar months across all observed years.
common_months = set(range(1, 13))
for year in years:
    common_months &= {period.month for period in months if period.year == year and full_month(period)}
common_months = sorted(common_months)
common_label = "|".join(f"{month:02d}" for month in common_months)
complete_years = [year for year in years if full_year(year)]
print(f"Full calendar years: {complete_years}")
print(f"Comparable full months: {common_label or 'None'}")

for scope, data in scopes.items():
    print(f"\nAnalyzing {scope}...")
    month_groups = dict(tuple(data.groupby("month")))
    year_groups = dict(tuple(data.groupby("year")))
    empty = data.iloc[:0]
    monthly = {}

    for period in months:
        group = month_groups.get(period, empty)
        row = {
            "scope": scope,
            "month": str(period),
            "year": period.year,
            "month_number": period.month,
            "full_calendar_month": full_month(period),
            "observed_order_days": group["order_date"].nunique(),
        }
        row.update(summarize(group))
        for lag, prefix in [(1, "mom"), (12, "yoy")]:
            previous = monthly.get(period - lag)
            current_full = row["full_calendar_month"]
            comparable = current_full and previous is not None and previous["full_calendar_month"]
            add_growth(row, previous, prefix, comparable)
        monthly[period] = row

    # Partial boundary months break the rolling window; zero-order months stay in it.
    frame = pd.DataFrame(monthly.values())
    full_values = frame["ordered_line_value"].astype(float).where(frame["full_calendar_month"])
    rolling = full_values.rolling(3, min_periods=3).mean().round(4)
    for row, value in zip(monthly.values(), rolling):
        row["rolling_3_month_line_value"] = None if pd.isna(value) else value
        monthly_rows.append(row)

    yearly = {}
    comparable_yearly = {}
    for year in years:
        group = year_groups.get(year, empty)
        row = {
            "scope": scope,
            "year": year,
            "full_calendar_year": full_year(year),
            "months_in_observed_window": sum(period.year == year for period in months),
            "full_calendar_months": sum(period.year == year and full_month(period) for period in months),
        }
        row.update(summarize(group))
        previous = yearly.get(year - 1)
        add_growth(row, previous, "yoy",
                   row["full_calendar_year"] and previous is not None and previous["full_calendar_year"])
        yearly[year] = row
        yearly_rows.append(row)

        if common_months:
            same_months = group[group["order_date"].dt.month.isin(common_months)]
            comparison = {
                "scope": scope,
                "year": year,
                "comparable_months": common_label,
                "month_count": len(common_months),
            }
            comparison.update(summarize(same_months))
            add_growth(comparison, comparable_yearly.get(year - 1), "yoy", True)
            comparable_yearly[year] = comparison
            comparable_rows.append(comparison)

    # Use only full calendar years so each month has the same year coverage.
    for month in range(1, 13):
        selected = [row for period, row in monthly.items()
                    if period.month == month and period.year in complete_years]
        year_count = len(selected)
        line_value = sum((row["ordered_line_value"] for row in selected), Decimal("0"))
        order_count = sum(row["order_count"] for row in selected)
        quantity = sum((row["ordered_quantity"] for row in selected), Decimal("0"))
        season_rows.append({
            "scope": scope,
            "month_number": month,
            "full_year_count": year_count,
            "years_used": "|".join(str(year) for year in complete_years),
            "average_monthly_line_value": divide(line_value, year_count),
            "average_monthly_order_count": divide(order_count, year_count),
            "average_monthly_ordered_quantity": divide(quantity, year_count),
            "average_order_value": divide(line_value, order_count),
        })

    # Rank complete months only, keeping zero-activity months in the comparison.
    eligible = [row for row in monthly.values() if row["full_calendar_month"]]
    for label, direction in [("Highest", -1), ("Lowest", 1)]:
        ranked = sorted(eligible, key=lambda row: (direction * row["ordered_line_value"], row["month"]))
        for rank, row in enumerate(ranked[:3], start=1):
            extreme_rows.append({
                "scope": scope,
                "group": label,
                "rank": rank,
                "month": row["month"],
                "ordered_line_value": row["ordered_line_value"],
                "order_count": row["order_count"],
                "average_order_value": row["average_order_value"],
                "ordered_quantity": row["ordered_quantity"],
            })

# Reconcile additive totals to the completed stage 06 analysis.
baseline = pd.read_csv(REPORTS / "06_procurement_kpis.csv", dtype=str, keep_default_na=False).set_index("scope")
additive_fields = ["order_count", "line_count", "completed_order_count", "ordered_line_value",
                   "tax_amount", "freight", "total_due"] + quantity_fields
for scope in scopes:
    for field in additive_fields:
        expected = Decimal(baseline.loc[scope, field])
        monthly_total = sum(Decimal(str(row[field])) for row in monthly_rows if row["scope"] == scope)
        yearly_total = sum(Decimal(str(row[field])) for row in yearly_rows if row["scope"] == scope)
        validation_rows.append({
            "scope": scope,
            "metric": field,
            "stage_06_value": expected,
            "monthly_total": monthly_total,
            "yearly_total": yearly_total,
            "status": "PASS" if monthly_total == yearly_total == expected else "FAIL",
        })
validation = save(validation_rows, "07_trend_validation.csv")
if not validation["status"].eq("PASS").all():
    print(validation[validation["status"] == "FAIL"].to_string(index=False))
    raise SystemExit("Trend totals do not reconcile to stage 06. Check input files.")

save(monthly_rows, "07_monthly_procurement.csv")
save(yearly_rows, "07_yearly_procurement.csv")
compare_columns = ["scope", "year", "comparable_months", "month_count"] + list(summarize(orders)) + [
    "yoy_" + field + "_pct" for field in growth_fields
] + ["yoy_order_count_effect", "yoy_average_order_value_effect"]
save(comparable_rows, "07_comparable_years.csv", compare_columns)
save(season_rows, "07_monthly_seasonality.csv")
save(extreme_rows, "07_peak_low_months.csv",
     ["scope", "group", "rank", "month", "ordered_line_value", "order_count",
      "average_order_value", "ordered_quantity"])
print(f"\nTrend validation: {len(validation)} of {len(validation)} PASS")
print(f"Reports saved to: {REPORTS}")
