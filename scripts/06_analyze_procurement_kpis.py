from pathlib import Path
from decimal import Decimal
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "dataset" / "processed"
REPORT_DIR = ROOT / "reports" / "tables"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

statuses = {1: "Pending", 2: "Approved", 3: "Rejected", 4: "Complete"}
amount_fields = ["subtotal", "tax_amount", "freight", "total_due"]
quantity_fields = ["ordered_quantity", "received_quantity",
                   "rejected_quantity", "stocked_quantity"]


def load_data(filename):
    path = DATA_DIR / filename
    if not path.is_file():
        raise SystemExit(f"Missing {path}. Run stage 04 first.")
    data = pd.read_csv(path, dtype=str, keep_default_na=False)
    print(f"Loaded {filename}: {len(data):,} rows")
    return data


def divide(numerator, denominator, percentage=False):
    if denominator == 0:
        return None
    value = Decimal(str(numerator)) / Decimal(str(denominator))
    if percentage:
        value *= 100
    return value.quantize(Decimal("0.0001"))


def exact_sum(data, column):
    return sum(data[column], Decimal("0"))


def save_report(data, filename):
    data.to_csv(REPORT_DIR / filename, index=False, encoding="utf-8-sig")
    print(f"Saved {filename}: {len(data):,} rows")


orders = load_data("purchase_orders.csv")
lines = load_data("purchase_order_lines.csv")

for field in amount_fields + quantity_fields:
    orders[field] = orders[field].map(Decimal)
for field in ["unit_price", "line_total"] + quantity_fields:
    lines[field] = lines[field].map(Decimal)

orders["status_id"] = orders["status_id"].astype(int)
lines["status_id"] = lines["status_id"].astype(int)

# Keep the order and line grains separate.
if orders["purchase_order_id"].eq("").any() or orders["purchase_order_id"].duplicated().any():
    raise SystemExit("Order keys are missing or duplicated. Check stage 05.")
line_keys = ["purchase_order_id", "purchase_order_detail_id"]
if lines[line_keys].eq("").any().any() or lines.duplicated(line_keys).any():
    raise SystemExit("Line keys are missing or duplicated. Check stage 05.")
if not orders["status_id"].isin(statuses).all() or not lines["status_id"].isin(statuses).all():
    raise SystemExit("Unknown order status. Check the prepared files.")
order_status = orders.set_index("purchase_order_id")["status_id"]
if not lines["purchase_order_id"].map(order_status).eq(lines["status_id"]).all():
    raise SystemExit("Order and line statuses do not match.")

all_order_count = len(orders)
all_total_due = exact_sum(orders, "total_due")


def calculate_kpis(order_data, line_data, scope):
    order_count = len(order_data)
    line_count = len(line_data)
    subtotal = exact_sum(order_data, "subtotal")
    tax = exact_sum(order_data, "tax_amount")
    freight = exact_sum(order_data, "freight")
    total_due = exact_sum(order_data, "total_due")
    ordered = exact_sum(line_data, "ordered_quantity")
    received = exact_sum(line_data, "received_quantity")
    rejected = exact_sum(line_data, "rejected_quantity")
    stocked = exact_sum(line_data, "stocked_quantity")

    # Guard the financial and quantity totals used in this scope.
    if subtotal != exact_sum(line_data, "line_total") or total_due != subtotal + tax + freight:
        raise SystemExit(f"Financial totals do not reconcile: {scope}")
    for field in quantity_fields:
        if exact_sum(order_data, field) != exact_sum(line_data, field):
            raise SystemExit(f"Quantity totals do not reconcile: {scope} / {field}")
    if stocked != received - rejected:
        raise SystemExit(f"Receipt quantities do not reconcile: {scope}")

    complete_count = int((order_data["status_id"] == 4).sum())
    rejection_lines = int((line_data["rejected_quantity"] > 0).sum())
    short_receipt_lines = int((line_data["received_quantity"] < line_data["ordered_quantity"]).sum())

    return {
        "scope": scope,
        "order_count": order_count,
        "line_count": line_count,
        "suppliers_with_orders": order_data["vendor_id"].nunique(),
        "purchased_products": line_data["product_id"].nunique(),
        "completed_order_count": complete_count,
        # Completion is measured against the full order population only.
        "order_completion_rate_pct": divide(complete_count, order_count, True) if scope == "All statuses" else None,
        "share_of_all_orders_pct": divide(order_count, all_order_count, True),
        "ordered_line_value": subtotal,
        "tax_amount": tax,
        "freight": freight,
        "total_due": total_due,
        "share_of_all_total_due_pct": divide(total_due, all_total_due, True),
        "average_order_value": divide(subtotal, order_count),
        "average_order_total_due": divide(total_due, order_count),
        "average_lines_per_order": divide(line_count, order_count),
        "ordered_quantity": ordered,
        "received_quantity": received,
        "rejected_quantity": rejected,
        "stocked_quantity": stocked,
        "receipt_shortfall_quantity": ordered - received,
        "receipt_fulfillment_rate_pct": divide(received, ordered, True),
        "rejected_unit_rate_pct": divide(rejected, received, True),
        "accepted_unit_rate_pct": divide(stocked, received, True),
        "accepted_vs_ordered_rate_pct": divide(stocked, ordered, True),
        "lines_with_rejection": rejection_lines,
        "rejection_line_rate_pct": divide(rejection_lines, line_count, True),
        "lines_with_short_receipt": short_receipt_lines,
        "short_receipt_line_rate_pct": divide(short_receipt_lines, line_count, True),
        "freight_share_of_total_due_pct": divide(freight, total_due, True),
        "tax_share_of_total_due_pct": divide(tax, total_due, True),
    }


print("\nCalculating procurement KPIs...")
overall = calculate_kpis(orders, lines, "All statuses")
completed_orders = orders[orders["status_id"] == 4]
completed_lines = lines[lines["status_id"] == 4]
completed = calculate_kpis(completed_orders, completed_lines, "Completed orders")

kpis = pd.DataFrame([overall, completed])
save_report(kpis, "06_procurement_kpis.csv")

by_status = []
for status_id, status_name in statuses.items():
    status_orders = orders[orders["status_id"] == status_id]
    status_lines = lines[lines["status_id"] == status_id]
    result = calculate_kpis(status_orders, status_lines, status_name)
    result["status_id"] = status_id
    by_status.append(result)
    print(f"{status_name}: {result['order_count']:,} orders")

status_kpis = pd.DataFrame(by_status)
save_report(status_kpis, "06_order_status_kpis.csv")

# The order subtotal, tax and freight make up the recorded total due.
cost_rows = []
for result in [overall, completed]:
    for component, field in [
        ("Ordered line value", "ordered_line_value"),
        ("Tax", "tax_amount"),
        ("Freight", "freight"),
    ]:
        amount = result[field]
        cost_rows.append({
            "scope": result["scope"],
            "component": component,
            "amount": amount,
            "share_of_total_due_pct": divide(amount, result["total_due"], True),
        })
save_report(pd.DataFrame(cost_rows), "06_cost_breakdown.csv")

# Compare the mean with percentiles to reveal skew in individual orders.
distribution = []
for scope, data in [("All statuses", orders), ("Completed orders", completed_orders)]:
    for field in ["subtotal", "total_due"]:
        values = data[field].astype(float)
        distribution.append({
            "scope": scope,
            "amount_field": field,
            "order_count": len(values),
            "minimum": round(values.min(), 4),
            "p25": round(values.quantile(0.25), 4),
            "median": round(values.median(), 4),
            "mean": divide(exact_sum(data, field), len(values)),
            "p75": round(values.quantile(0.75), 4),
            "p90": round(values.quantile(0.90), 4),
            "maximum": round(values.max(), 4),
        })
save_report(pd.DataFrame(distribution), "06_order_value_distribution.csv")

definitions = [
    ("order_count", "Order", "orders", "Count of unique purchase order IDs in the scope"),
    ("line_count", "Order line", "lines", "Count of purchase order detail rows"),
    ("suppliers_with_orders", "Order", "suppliers", "Distinct vendor IDs with orders in the scope"),
    ("purchased_products", "Order line", "products", "Distinct product IDs in purchase lines"),
    ("completed_order_count", "Order", "orders", "Count of orders with status 4"),
    ("order_completion_rate_pct", "Order", "%", "Completed orders / all recorded orders; only reported for all statuses"),
    ("share_of_all_orders_pct", "Order", "%", "Scope order count / all-order count"),
    ("ordered_line_value", "Order", "USD", "Sum of SubTotal; matches the sum of LineTotal; not actual paid spend"),
    ("tax_amount", "Order", "USD", "Sum of TaxAmt"),
    ("freight", "Order", "USD", "Sum of Freight"),
    ("total_due", "Order", "USD", "Sum of TotalDue = subtotal + tax + freight; not actual payments"),
    ("share_of_all_total_due_pct", "Order", "%", "Scope total due / all-status total due"),
    ("average_order_value", "Order", "USD/order", "Sum of subtotal / order count; excludes tax and freight"),
    ("average_order_total_due", "Order", "USD/order", "Sum of total due / order count; includes tax and freight"),
    ("average_lines_per_order", "Order", "lines/order", "Line count / order count"),
    ("ordered_quantity", "Order line", "recorded units", "Sum of OrderQty"),
    ("received_quantity", "Order line", "recorded units", "Sum of ReceivedQty"),
    ("rejected_quantity", "Order line", "recorded units", "Sum of RejectedQty"),
    ("stocked_quantity", "Order line", "recorded units", "Sum of StockedQty = received minus rejected"),
    ("receipt_shortfall_quantity", "Order line", "recorded units", "Sum of ordered quantity minus received quantity; net recorded shortfall"),
    ("receipt_fulfillment_rate_pct", "Order line", "%", "Sum of received quantity / sum of ordered quantity"),
    ("rejected_unit_rate_pct", "Order line", "%", "Sum of rejected quantity / sum of received quantity"),
    ("accepted_unit_rate_pct", "Order line", "%", "Sum of stocked quantity / sum of received quantity"),
    ("accepted_vs_ordered_rate_pct", "Order line", "%", "Sum of stocked quantity / sum of ordered quantity"),
    ("lines_with_rejection", "Order line", "lines", "Count of lines with rejected quantity greater than zero"),
    ("rejection_line_rate_pct", "Order line", "%", "Lines with a positive rejected quantity / all lines in scope"),
    ("lines_with_short_receipt", "Order line", "lines", "Count of lines whose received quantity is below ordered quantity"),
    ("short_receipt_line_rate_pct", "Order line", "%", "Lines with a receipt shortfall / all lines in scope"),
    ("freight_share_of_total_due_pct", "Order", "%", "Sum of freight / sum of total due"),
    ("tax_share_of_total_due_pct", "Order", "%", "Sum of tax / sum of total due"),
]
save_report(pd.DataFrame(definitions, columns=["metric", "grain", "unit", "definition"]),
            "06_kpi_definitions.csv")

print("\nCompleted-order procurement KPIs")
print(f"Orders: {completed['order_count']:,}")
print(f"Ordered line value: ${completed['ordered_line_value']:,.2f}")
print(f"Total due: ${completed['total_due']:,.2f}")
print(f"Suppliers with orders: {completed['suppliers_with_orders']:,}")
print(f"Purchased products: {completed['purchased_products']:,}")
print(f"Receipt fulfillment: {completed['receipt_fulfillment_rate_pct']}%")
print(f"Rejected unit rate: {completed['rejected_unit_rate_pct']}%")
print(f"Accepted unit rate: {completed['accepted_unit_rate_pct']}%")
print(f"\nReports saved to: {REPORT_DIR}")
