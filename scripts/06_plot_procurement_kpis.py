from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.ticker import PercentFormatter
import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports" / "tables"
FIGURES = ROOT / "assets" / "figures"
FIGURES.mkdir(parents=True, exist_ok=True)

kpis = pd.read_csv(REPORTS / "06_procurement_kpis.csv").set_index("scope")
status = pd.read_csv(REPORTS / "06_order_status_kpis.csv")
cost = pd.read_csv(REPORTS / "06_cost_breakdown.csv")

all_orders = kpis.loc["All statuses"]
complete = kpis.loc["Completed orders"]

navy = "#17334A"
teal = "#147D78"
coral = "#C65B4B"
gold = "#D49B37"
muted = "#5E7180"
pale = "#F2F6F8"
grid = "#DDE6EB"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "text.color": navy,
    "axes.labelcolor": muted,
    "xtick.color": muted,
    "ytick.color": navy,
})


def heading(fig, title, subtitle):
    fig.text(0.055, 0.94, title, fontsize=23, fontweight="bold")
    fig.text(0.055, 0.89, subtitle, fontsize=11, color=muted)


def save(fig, filename, source):
    fig.text(0.055, 0.035, f"ADVENTUREWORKS  /  STAGE 06     |     {source}",
             fontsize=9, color=muted)
    fig.savefig(FIGURES / filename, dpi=200, facecolor="white")
    plt.close(fig)
    print(f"Saved {filename}")


def dollars(value):
    if pd.isna(value):
        return "N/A"
    return f"${value/1e6:,.2f}M" if abs(value) >= 1e6 else f"${value:,.2f}"


def pct(value):
    return "N/A" if pd.isna(value) else f"{value:.2f}%"


def count(value):
    return "N/A" if pd.isna(value) else f"{value:,.0f}"


def bar_style(ax):
    ax.set_axisbelow(True)
    ax.xaxis.grid(True, color=grid, linewidth=0.8)
    ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
    ax.tick_params(axis="both", length=0, pad=6)
    ax.invert_yaxis()


# Completed-order KPI scorecard.
fig = plt.figure(figsize=(14, 7.5), facecolor="white")
heading(fig, "Procurement performance at a glance",
        "Completed purchase orders (status 4)  |  Recorded order amounts, not actual payments")
cards = [
    ("Ordered line value", dollars(complete.ordered_line_value), "Excludes tax and freight"),
    ("Total due", dollars(complete.total_due), "Includes tax and freight"),
    ("Purchase orders", count(complete.order_count), f"{pct(all_orders.order_completion_rate_pct)} of all recorded orders"),
    ("Average order value", dollars(complete.average_order_value), "Subtotal per order"),
    ("Purchasing suppliers", count(complete.suppliers_with_orders), "Distinct vendors in completed orders"),
    ("Purchased products", count(complete.purchased_products), "Distinct products in completed lines"),
    ("Receipt fulfillment", pct(complete.receipt_fulfillment_rate_pct), "Received / ordered units"),
    ("Rejected unit rate", pct(complete.rejected_unit_rate_pct), "Rejected / received units"),
]
for i, (label, value, note) in enumerate(cards):
    x = 0.055 + (i % 4) * 0.23
    y = 0.53 - (i // 4) * 0.30
    fig.patches.append(FancyBboxPatch(
        (x, y), 0.205, 0.23, transform=fig.transFigure,
        boxstyle="round,pad=0.012,rounding_size=0.012",
        facecolor=pale, edgecolor="none"
    ))
    fig.text(x + 0.018, y + 0.175, label, fontsize=11, color=muted)
    fig.text(x + 0.018, y + 0.092, value, fontsize=24, fontweight="bold",
             color=coral if i == 7 else teal)
    fig.text(x + 0.018, y + 0.035, note, fontsize=8.5, color=muted)
fig.text(0.055, 0.11, f"All statuses: {count(all_orders.order_count)} orders  |  "
         f"{dollars(all_orders.total_due)} total due", fontsize=13, fontweight="bold")
save(fig, "06_procurement_overview.png", "06_procurement_kpis.csv")

# Order share versus financial share for each status.
status = status.sort_values("status_id", ascending=False)
names = status["scope"].tolist()
y = np.arange(len(names))
fig, ax = plt.subplots(figsize=(12, 6), facecolor="white")
heading(fig, "The order mix is not the same as the value mix",
        "Share of all recorded purchase orders and total due by current status")
fig.subplots_adjust(left=0.16, right=0.92, top=0.77, bottom=0.25)
for offset, field, color, label in [
    (-0.17, "share_of_all_orders_pct", teal, "Share of orders"),
    (0.17, "share_of_all_total_due_pct", gold, "Share of total due"),
]:
    values = status[field].fillna(0)
    bars = ax.barh(y + offset, values, height=0.28, color=color, label=label)
    for bar, value, raw in zip(bars, values, status[field]):
        ax.text(value + 1.1, bar.get_y() + bar.get_height()/2, pct(raw),
                va="center", fontsize=10, fontweight="bold")
ax.set_yticks(y, names)
ax.set_xlim(0, 110)
ax.set_xticks([0, 20, 40, 60, 80, 100])
ax.xaxis.set_major_formatter(PercentFormatter(100))
bar_style(ax)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.17), ncol=2, frameon=False, fontsize=10)
save(fig, "06_order_status_mix.png", "06_order_status_kpis.csv")

# Cost components at the header grain.
components = ["Ordered line value", "Tax", "Freight"]
colors = [teal, gold, "#A5B5BF"]
scopes = ["All statuses", "Completed orders"]
fig, ax = plt.subplots(figsize=(12, 6), facecolor="white")
heading(fig, "What makes up the recorded order total?",
        "Subtotal, tax and freight at order-header grain")
fig.subplots_adjust(left=0.19, right=0.92, top=0.74, bottom=0.34)
left = np.zeros(len(scopes))
for component, color in zip(components, colors):
    subset = cost[cost["component"] == component].set_index("scope").loc[scopes]
    shares = subset["share_of_total_due_pct"].fillna(0).to_numpy()
    bars = ax.barh(scopes, shares, left=left, color=color, height=0.48, label=component)
    for bar, share in zip(bars, shares):
        if share >= 12:
            ax.text(bar.get_x() + share/2, bar.get_y() + bar.get_height()/2,
                    pct(share), ha="center", va="center", color="white", fontweight="bold")
    left += shares
ax.set_xlim(0, 100)
ax.xaxis.set_major_formatter(PercentFormatter(100))
bar_style(ax)
fig.legend(loc="lower center", bbox_to_anchor=(0.55, 0.225), ncol=3, frameon=False)
for i, scope in enumerate(scopes):
    row = cost[cost["scope"] == scope].set_index("component")
    fig.text(0.055, 0.19 - i * 0.052,
             f"{scope}:  Subtotal {dollars(row.loc['Ordered line value', 'amount'])}  |  "
             f"Tax {dollars(row.loc['Tax', 'amount'])}  |  Freight {dollars(row.loc['Freight', 'amount'])}",
             fontsize=11, color=muted)
save(fig, "06_procurement_cost_breakdown.png", "06_cost_breakdown.csv")

# Report volume-weighted rates, with the appropriate denominators.
fig, axes = plt.subplots(1, 2, figsize=(13.2, 6.1), facecolor="white",
                         gridspec_kw={"width_ratios": [1.35, 1]})
heading(fig, "Receipt outcomes depend on the order population",
        "Volume-weighted ratios  |  Received, accepted and rejected quantities")
fig.subplots_adjust(left=0.20, right=0.93, top=0.75, bottom=0.22, wspace=0.54)
groups = [
    (axes[0], ["receipt_fulfillment_rate_pct", "accepted_vs_ordered_rate_pct"],
     ["Received / ordered", "Accepted / ordered"], "Order fulfillment", 110),
    (axes[1], ["rejected_unit_rate_pct"], ["Rejected / received"], "Quality rejection",
     max(5, float(kpis["rejected_unit_rate_pct"].fillna(0).max()) * 1.33)),
]
for ax, fields, labels, title, limit in groups:
    y = np.arange(len(fields))
    for offset, scope, color in [(-0.17, "All statuses", navy), (0.17, "Completed orders", teal)]:
        raw = kpis.loc[scope, fields].astype(float)
        bars = ax.barh(y + offset, raw.fillna(0), height=0.28, color=color, label=scope)
        for bar, value in zip(bars, raw):
            ax.text(bar.get_width() + limit*0.018, bar.get_y() + bar.get_height()/2,
                    pct(value), va="center", fontsize=10, fontweight="bold")
    ax.set_yticks(y, labels)
    ax.set_title(title, fontsize=14, fontweight="bold", loc="left")
    ax.set_xlim(0, limit)
    ax.xaxis.set_major_formatter(PercentFormatter(100))
    bar_style(ax)
axes[0].set_xticks([0, 25, 50, 75, 100])
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, 0.10),
           ncol=2, frameon=False)
save(fig, "06_receipt_performance.png", "06_procurement_kpis.csv")

print("Procurement charts completed.")
