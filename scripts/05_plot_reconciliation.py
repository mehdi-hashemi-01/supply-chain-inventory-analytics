from pathlib import Path
import csv

import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter


ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "reports" / "tables" / "05_control_totals.csv"
FIGURES = ROOT / "assets" / "figures"
FIGURES.mkdir(parents=True, exist_ok=True)

groups = {}
with REPORT.open(encoding="utf-8-sig", newline="") as file:
    for row in csv.DictReader(file):
        if row["group"].startswith("purchase_orders / "):
            status = row["group"].split(" / ")[1]
            groups.setdefault(status, {})[row["metric"]] = float(row["prepared_value"])

statuses = ["Complete", "Pending", "Approved", "Rejected"]
rejected = [groups[s]["rejected_quantity"] for s in statuses]
rates = [100 * groups[s]["rejected_quantity"] / groups[s]["received_quantity"]
         if groups[s]["received_quantity"] else 0 for s in statuses]
all_orders = groups["All statuses"]
rejected_share = groups["Rejected"]["rejected_quantity"] / all_orders["rejected_quantity"]
order_share = groups["Rejected"]["row_count"] / all_orders["row_count"]

navy = "#17334A"
teal = "#147D78"
coral = "#C65B4B"
gold = "#D49B37"
muted = "#5E7180"
colors = [teal, gold, "#A5B5BF", coral]

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "text.color": navy,
    "axes.labelcolor": muted,
    "xtick.color": muted,
    "ytick.color": navy,
})
fig, axes = plt.subplots(1, 2, figsize=(13.2, 6), facecolor="white")
fig.text(0.055, 0.93, "Order status changes the rejection picture",
         fontsize=23, fontweight="bold")
fig.text(0.055, 0.88, "Reconciled quantities across all recorded purchase order statuses",
         fontsize=11, color=muted)
fig.subplots_adjust(left=0.15, right=0.93, top=0.76, bottom=0.25, wspace=0.43)

for ax, values, title, fmt, max_value in [
    (axes[0], rejected, "Rejected units", lambda x: f"{x:,.0f}", 60000),
    (axes[1], rates, "Rejected / received units", lambda x: f"{x:.2f}%" if x < 99.995 else f"{x:.3f}%", 122),
]:
    bars = ax.barh(statuses, values, color=colors, height=0.57)
    ax.set_title(title, fontsize=14, fontweight="bold", loc="left", pad=12)
    ax.set_xlim(0, max_value)
    ax.invert_yaxis()
    ax.set_axisbelow(True)
    ax.xaxis.grid(True, color="#DDE6EB", linewidth=0.8)
    ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
    ax.tick_params(axis="both", length=0, pad=6)
    for bar, value in zip(bars, values):
        ax.text(value + max_value * 0.022, bar.get_y() + bar.get_height()/2,
                fmt(value), va="center", fontsize=11, fontweight="bold")
axes[0].xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x/1000:.0f}k"))
axes[1].set_xticks([0, 25, 50, 75, 100])
axes[1].xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x:.0f}%"))

fig.text(0.055, 0.13,
         f"Rejected-status orders: {order_share:.2%} of orders, but {rejected_share:.2%} of rejected units.",
         fontsize=13, fontweight="bold", color=coral)
fig.text(0.055, 0.086,
         "Use order-status segments before interpreting receipt and quality metrics.",
         fontsize=10, color=muted)
fig.text(0.055, 0.035, "ADVENTUREWORKS  /  STAGE 05     |     05_control_totals.csv",
         fontsize=9, color=muted)
path = FIGURES / "05_rejection_by_order_status.png"
fig.savefig(path, dpi=200, facecolor="white")
plt.close(fig)
print(f"Saved {path}")
