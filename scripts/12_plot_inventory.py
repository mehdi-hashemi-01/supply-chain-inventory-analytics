from pathlib import Path
from textwrap import fill
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MaxNLocator, PercentFormatter


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports" / "tables"
FIGURES = ROOT / "assets" / "figures"
FIGURES.mkdir(parents=True, exist_ok=True)

summary = pd.read_csv(REPORTS / "12_inventory_summary.csv").iloc[0]
states = pd.read_csv(REPORTS / "12_stock_status.csv")
categories = pd.read_csv(REPORTS / "12_category_stock.csv")
segments = pd.read_csv(REPORTS / "12_product_segment_stock.csv")
locations = pd.read_csv(REPORTS / "12_location_stock.csv")
coverage = pd.read_csv(REPORTS / "12_inventory_location_coverage.csv")
products = pd.read_csv(REPORTS / "12_product_stock.csv")
validation = pd.read_csv(REPORTS / "12_inventory_validation.csv")

if validation.empty or not validation.status.eq("PASS").all():
    raise SystemExit("Run the inventory analysis and resolve failed checks first.")

navy = "#17334A"
teal = "#147D78"
gold = "#D49B37"
coral = "#C65B4B"
muted = "#5E7180"
light = "#A5B6C2"
grid = "#DDE6EB"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11,
    "text.color": navy, "axes.labelcolor": muted,
    "xtick.color": muted, "ytick.color": navy,
})


def heading(fig, title, subtitle):
    fig.text(0.055, 0.94, title, fontsize=22, fontweight="bold")
    fig.text(0.055, 0.895, subtitle, fontsize=11, color=muted)


def save(fig, filename, source):
    fig.text(0.055, 0.035, f"ADVENTUREWORKS  /  STAGE 12     |     {source}",
             fontsize=9, color=muted)
    fig.savefig(FIGURES / filename, dpi=200, facecolor="white")
    plt.close(fig)
    print(f"Saved {filename}")


def style(ax, horizontal=False):
    ax.set_axisbelow(True)
    (ax.xaxis if horizontal else ax.yaxis).grid(True, color=grid, linewidth=0.8)
    ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
    ax.tick_params(axis="both", length=0, pad=6)


def usd(value):
    if abs(value) >= 1e6:
        return f"${value / 1e6:.2f}M"
    if abs(value) >= 1000:
        return f"${value / 1000:,.1f}k"
    return f"${value:,.0f}"


def note(fig, text):
    fig.text(0.055, 0.085, text, fontsize=10, color=muted)


# 1. Coverage and threshold status, with exclusive product states.
fig, axes = plt.subplots(1, 2, figsize=(16, 7.3), facecolor="white")
heading(fig, "How much of the product master has recorded stock?",
        "Product-level stock | Missing inventory is not recorded zero stock")
fig.subplots_adjust(left=0.18, right=0.95, top=0.73, bottom=0.20, wspace=0.48)
ax = axes[0]
labels = ["Positive recorded stock", "Recorded zero stock", "No inventory record"]
values = [summary.positive_stock_products, summary.zero_stock_products, summary.missing_products]
bars = ax.barh(labels, values, height=0.58, color=[teal, coral, light])
ax.bar_label(bars, labels=[f"{n:,.0f} ({n / summary.product_count:.1%})" for n in values], padding=5, fontsize=10)
ax.set_xlim(0, max(1, max(values)) * 1.38)
ax.invert_yaxis()
ax.set_title("Stock record coverage", loc="left", fontsize=13, fontweight="bold")
ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=5))
style(ax, True)

ax = axes[1]
colors = {
    "No inventory record": light, "Recorded zero": coral, "Below both": coral,
    "Below safety only": gold, "Below reorder only": gold, "At or above both": teal,
}
bars = ax.barh(states.stock_status, states.product_count,
               color=states.stock_status.map(colors), height=0.60)
ax.bar_label(bars, labels=[f"{n:,}" for n in states.product_count], padding=5)
ax.set_xlim(0, max(1, states.product_count.max()) * 1.23)
ax.invert_yaxis()
ax.set_title("Mutually exclusive stock states", loc="left", fontsize=13, fontweight="bold")
ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=5))
style(ax, True)
note(fig, "Threshold states use total product stock and strict less-than comparisons. Recorded zero takes precedence.")
save(fig, "12_inventory_coverage.png", "12_inventory_summary.csv / 12_stock_status.csv")


# 2. Compare coverage and estimated value by category.
fig, axes = plt.subplots(1, 2, figsize=(16, 7.0), facecolor="white")
heading(fig, "Where are product coverage gaps and inventory value concentrated?",
        "All master categories | Unclassified products remain in the population")
fig.subplots_adjust(left=0.17, right=0.95, top=0.73, bottom=0.20, wspace=0.52)
data = categories.sort_values("product_count", ascending=False)
ax = axes[0]
y = np.arange(len(data))
covered_pct = data.coverage_pct
ax.barh(y, covered_pct, color=teal, height=0.57, label="Inventory record")
ax.barh(y, 100 - covered_pct, left=covered_pct, color=light, height=0.57, label="No record")
for i, row in enumerate(data.itertuples()):
    if row.coverage_pct >= 15:
        ax.text(row.coverage_pct / 2, i, f"{row.covered_products}/{row.product_count}", ha="center",
                va="center", color="white", fontsize=10, fontweight="bold")
    if row.missing_products and row.coverage_pct < 85:
        ax.text((100 + row.coverage_pct) / 2, i, f"{row.missing_products}", ha="center",
                va="center", fontsize=10, fontweight="bold")
ax.set_yticks(y, data.category_name)
ax.invert_yaxis()
ax.set_xlim(0, 100)
ax.xaxis.set_major_formatter(PercentFormatter(100))
ax.set_title("Coverage by category", loc="left", fontsize=13, fontweight="bold")
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.095), frameon=False, ncol=2, fontsize=9)
style(ax, True)

ax = axes[1]
data = categories.sort_values("estimated_inventory_value", ascending=False, na_position="last")
values = data.estimated_inventory_value.fillna(0)
bars = ax.barh(data.category_name, values, color=[gold if x == "Unclassified" else teal for x in data.category_name], height=0.6)
ax.bar_label(bars, labels=[usd(v) if pd.notna(v) else "No record" for v in data.estimated_inventory_value], padding=5, fontsize=10)
ax.set_xlim(0, max(1, values.max()) * 1.3)
ax.invert_yaxis()
ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: usd(value)))
ax.xaxis.set_major_locator(MaxNLocator(nbins=4))
ax.set_title("Estimated value at standard cost", loc="left", fontsize=13, fontweight="bold")
style(ax, True)
note(fig, "Coverage uses all category products; valuation covers recorded stock only and is not an accounting balance.")
save(fig, "12_category_inventory.png", "12_category_stock.csv")


# 3. Report threshold incidence without adding overlapping flags.
fig, axes = plt.subplots(1, 2, figsize=(16, 7.3), facecolor="white")
heading(fig, "Which product groups warrant a stock threshold review?",
        "Rates use only products with inventory records | The two threshold flags may overlap")
fig.subplots_adjust(left=0.17, right=0.95, top=0.73, bottom=0.21, wspace=0.55)
for ax, data, labels, title in [
    (axes[0], categories, categories.category_name, "Product category"),
    (axes[1], segments, segments.supply_type + " / " + segments.goods_type, "Supply and goods type"),
]:
    y = np.arange(len(data))
    for col, offset, color, label in [
        ("below_safety_pct_covered", -0.18, coral, "Below safety stock"),
        ("below_reorder_pct_covered", 0.18, gold, "Below reorder point"),
    ]:
        rates = data[col]
        bars = ax.barh(y + offset, rates.fillna(0), height=0.32, color=color, label=label)
        ax.bar_label(bars, labels=[f"{v:.1f}%" if pd.notna(v) else "N/A" for v in rates], padding=4, fontsize=9)
    ax.set_yticks(y, [fill(f"{label} (n={n})", 27) for label, n in zip(labels, data.covered_products)])
    ax.invert_yaxis()
    ax.set_xlim(0, 117)
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.xaxis.set_major_formatter(PercentFormatter(100))
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold")
    style(ax, True)
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, 0.115), ncol=2, frameon=False)
note(fig, "n = covered products. A threshold flag screens recorded stock, not an actual or historical stockout.")
save(fig, "12_threshold_comparison.png", "12_category_stock.csv / 12_product_segment_stock.csv")


# 4. Compare quantity and valuation across the full location master.
fig, axes = plt.subplots(1, 2, figsize=(16, 8.5), facecolor="white")
heading(fig, "Where is recorded inventory held?",
        "Product-location quantities | Value uses current product standard cost")
fig.subplots_adjust(left=0.20, right=0.95, top=0.79, bottom=0.17, wspace=0.57)
for ax, column, title, color in [
    (axes[0], "recorded_stock_quantity", "Recorded quantity", navy),
    (axes[1], "estimated_inventory_value", "Estimated inventory value", teal),
]:
    data = locations.sort_values(column, ascending=False, na_position="last")
    values = data[column].fillna(0)
    y = np.arange(len(data))
    ax.barh(y, values, color=color, height=0.61)
    ax.set_yticks(y, [fill(name, 25) for name in data.location_name])
    ax.invert_yaxis()
    ax.set_xlim(0, max(1, values.max()) * 1.28)
    for i, value in enumerate(data[column]):
        text = "No record" if pd.isna(value) else (usd(value) if column.endswith("value") else f"{value:,.0f}")
        ax.text((0 if pd.isna(value) else value) + max(1, values.max()) * 0.02, i, text, va="center", fontsize=9)
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold")
    ax.xaxis.set_major_locator(MaxNLocator(nbins=4))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _, value_axis=column.endswith("value"): usd(v) if value_axis else f"{v:,.0f}"))
    style(ax, True)
note(fig, "Location product counts are not additive across locations. Recorded quantities may mix product units.")
save(fig, "12_inventory_by_location.png", "12_location_stock.csv")


# 5. Multiple inventory locations and threshold review priorities.
fig, axes = plt.subplots(1, 2, figsize=(16, 7.2), facecolor="white")
heading(fig, "How widely are stocks distributed and which gaps are largest?",
        "Location coverage at product grain | Largest recorded safety-stock gaps")
fig.subplots_adjust(left=0.10, right=0.95, top=0.73, bottom=0.21, wspace=0.72)
ax = axes[0]
bars = ax.bar(coverage.inventory_location_count.astype(str), coverage.product_count,
              color=[light if n == 0 else teal for n in coverage.inventory_location_count], width=0.7)
ax.bar_label(bars, padding=4, fontsize=10)
ax.set_ylim(0, max(1, coverage.product_count.max()) * 1.17)
ax.set_ylabel("Product count")
ax.set_xlabel("Number of recorded inventory locations")
ax.set_title("Product-location coverage", loc="left", fontsize=13, fontweight="bold")
style(ax)

ax = axes[1]
data = products[products.safety_stock_gap.gt(0)].sort_values(["safety_stock_gap", "product_id"], ascending=[False, True]).head(10)
if len(data):
    bars = ax.barh([fill(name, 25) for name in data.product_name], data.safety_stock_gap,
                   color=[coral if qty == 0 else gold for qty in data.stock_quantity], height=0.6)
    ax.bar_label(bars, labels=[f"{v:,.0f}" for v in data.safety_stock_gap], padding=5, fontsize=10)
    ax.set_xlim(0, data.safety_stock_gap.max() * 1.28)
    ax.invert_yaxis()
    ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=4))
    style(ax, True)
else:
    ax.set_axis_off()
    ax.text(0.5, 0.5, "No positive recorded safety-stock gaps", ha="center", va="center", transform=ax.transAxes)
ax.set_title("Top 10 recorded safety-stock gaps", loc="left", fontsize=13, fontweight="bold")
note(fig, "Gap = max(safety stock − recorded stock, 0). Missing stock is excluded; quantities may mix units. Gaps are not order recommendations.")
save(fig, "12_stock_review.png", "12_inventory_location_coverage.csv / 12_product_stock.csv")

# 6. Distinguish recorded stock from its contribution to estimated value.
covered = products.has_inventory_record.eq(1)
positive_stock = covered & products.stock_quantity.gt(0)
zero_cost = positive_stock & products.standard_cost.eq(0)
positive_cost = positive_stock & products.standard_cost.gt(0)
zero_stock = covered & products.stock_quantity.eq(0)
fig, axes = plt.subplots(1, 2, figsize=(16, 7), facecolor="white")
heading(fig, "Does recorded stock always contribute to estimated value?",
        "Current recorded standard cost | Zero cost is not proof of zero economic value")
fig.subplots_adjust(left=0.25, right=0.95, top=0.73, bottom=0.22, wspace=0.66)
ax = axes[0]
labels = ["Positive stock, positive cost", "Positive stock, zero cost",
          "Recorded zero stock", "No inventory record"]
counts = [positive_cost.sum(), zero_cost.sum(), zero_stock.sum(), (~covered).sum()]
bars = ax.barh(labels, counts, color=[teal, gold, coral, light], height=0.58)
ax.bar_label(bars, labels=[f"{n:,}" for n in counts], padding=5, fontsize=11)
ax.set_xlim(0, max(1, max(counts)) * 1.22)
ax.invert_yaxis()
ax.set_title("Product valuation coverage", loc="left", fontsize=13, fontweight="bold")
ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=5))
style(ax, True)

ax = axes[1]
qty = [products.loc[zero_cost, "stock_quantity"].sum(),
       products.loc[positive_cost, "stock_quantity"].sum()]
total = sum(qty)
shares = [100 * n / total if total else 0 for n in qty]
bars = ax.barh(["Zero standard cost", "Positive standard cost"], shares,
               color=[gold, teal], height=0.48)
ax.bar_label(bars, labels=[f"{v:.1f}%" if total else "N/A" for v in shares],
             padding=5, fontsize=11)
ax.set_xlim(0, 115)
ax.set_xticks([0, 25, 50, 75, 100])
ax.xaxis.set_major_formatter(PercentFormatter(100))
ax.invert_yaxis()
ax.set_title("Share of recorded quantity", loc="left", fontsize=13, fontweight="bold")
style(ax, True)
fig.text(0.055, 0.125, "Estimated value: " + usd(summary.estimated_inventory_value)
         + "  |  Positive stock with zero standard cost: " + f"{zero_cost.sum():,} products",
         fontsize=12, color=navy, fontweight="bold")
note(fig, "Quantity shares pool recorded quantities across products and may mix units; they are not physical-volume shares.")
save(fig, "12_inventory_valuation_coverage.png", "12_product_stock.csv / 12_inventory_summary.csv")


print("Inventory charts completed.")
