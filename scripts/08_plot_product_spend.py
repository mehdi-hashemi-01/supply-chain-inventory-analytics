from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MaxNLocator, PercentFormatter


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports" / "tables"
FIGURES = ROOT / "assets" / "figures"
FIGURES.mkdir(parents=True, exist_ok=True)

products = pd.read_csv(REPORTS / "08_product_spend.csv")
categories = pd.read_csv(REPORTS / "08_category_spend.csv")
subcategories = pd.read_csv(REPORTS / "08_subcategory_spend.csv")
concentration = pd.read_csv(REPORTS / "08_spend_concentration.csv").set_index("scope")
product_change = pd.read_csv(REPORTS / "08_product_spend_change.csv")
category_change = pd.read_csv(REPORTS / "08_category_spend_change.csv")

complete = products[products["scope"] == "Completed orders"].copy()
category = categories[categories["scope"] == "Completed orders"].copy()
subcategory = subcategories[subcategories["scope"] == "Completed orders"].copy()
changes = product_change[product_change["scope"] == "Completed orders"].copy()
category_changes = category_change[category_change["scope"] == "Completed orders"].copy()

navy = "#17334A"
teal = "#147D78"
coral = "#C65B4B"
gold = "#D49B37"
muted = "#5E7180"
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
    fig.text(0.055, 0.035, f"ADVENTUREWORKS  /  STAGE 08     |     {source}",
             fontsize=9, color=muted)
    fig.savefig(FIGURES / filename, dpi=200, facecolor="white")
    plt.close(fig)
    print(f"Saved {filename}")


def style(ax, horizontal=False):
    ax.set_axisbelow(True)
    axis = ax.xaxis if horizontal else ax.yaxis
    axis.grid(True, color=grid, linewidth=0.8)
    ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
    ax.tick_params(axis="both", length=0, pad=6)


def usd(value, position=None):
    if abs(value) >= 1e6:
        return f"${value / 1e6:,.2f}M"
    if abs(value) >= 1e3:
        return f"${value / 1e3:,.0f}k"
    return f"${value:,.0f}"


def qty(value, position=None):
    return f"{value / 1e3:,.0f}k" if abs(value) >= 1000 else f"{value:,.0f}"


def name_label(value, limit=34):
    value = str(value)
    return value if len(value) <= limit else value[:limit - 1] + "…"


def no_data(ax, message):
    ax.set_axis_off()
    ax.text(0.5, 0.5, message, ha="center", va="center",
            transform=ax.transAxes, fontsize=13, color=muted)


def ranked_bars(ax, data, field, labels, formatter, colors):
    if data.empty:
        no_data(ax, "No purchase records")
        return
    y = np.arange(len(data))
    values = data[field].to_numpy(dtype=float)
    bars = ax.barh(y, values, height=0.62, color=colors)
    ax.set_yticks(y, labels)
    ax.bar_label(bars, labels=[formatter(v) for v in values], padding=5, fontsize=10)
    high = max(1, values.max())
    ax.set_xlim(0, high * 1.24)
    if values.max() == 0:
        ax.set_xticks([0])
    ax.xaxis.set_major_formatter(FuncFormatter(formatter))
    if values.max() > 0:
        ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
    style(ax, horizontal=True)
    ax.invert_yaxis()


# Product ranking uses only the completed-order population.
fig, ax = plt.subplots(figsize=(13, 7.6), facecolor="white")
heading(fig, "Which products account for the most purchasing value?",
        "Completed orders  |  Line totals exclude tax and freight")
fig.subplots_adjust(left=0.32, right=0.94, top=0.80, bottom=0.15)
top = complete.sort_values("spend_rank").head(10)
labels = [name_label(v, 42) for v in top["product_name"]]
colors = np.where(top["category_name"].eq("Unclassified"), gold, teal)
ranked_bars(ax, top, "ordered_line_value", labels, usd, colors)
fig.text(0.32, 0.09, "Gold = unclassified product  |  Teal = classified product", fontsize=10, color=muted)
save(fig, "08_top_products_by_spend.png", "08_product_spend.csv")

# Preserve the unclassified group in both category and subcategory views.
fig, axes = plt.subplots(1, 2, figsize=(15, 7.0), facecolor="white")
heading(fig, "Where is purchasing value concentrated by classification?",
        "Completed orders  |  The unclassified group remains in the denominator")
fig.subplots_adjust(left=0.16, right=0.93, top=0.77, bottom=0.18, wspace=0.64)
for ax, data, label_field, title, limit in [
    (axes[0], category, "category_name", "All purchased categories", None),
    (axes[1], subcategory, "subcategory_name", f"Top {min(10, len(subcategory))} purchased subcategories", 10),
]:
    data = data.sort_values("spend_rank")
    if limit is not None:
        data = data.head(limit)
    ax.set_title(title, fontsize=13, fontweight="bold", loc="left")
    labels = [name_label(v, 25) for v in data[label_field]]
    colors = np.where(data[label_field].eq("Unclassified"), gold, teal)
    ranked_bars(ax, data, "ordered_line_value", labels, usd, colors)
fig.text(0.16, 0.10, "Gold = unclassified  |  Amounts use the recorded product classifications", color=muted, fontsize=10)
save(fig, "08_category_spend.png", "08_category_spend.csv / 08_subcategory_spend.csv")

# Cumulative spend curve; each scope has its own purchased-product denominator.
fig, ax = plt.subplots(figsize=(11.5, 6.5), facecolor="white")
heading(fig, "How many products account for 80% of purchasing value?",
        "Products ranked by descending line value within each order population")
fig.subplots_adjust(left=0.12, right=0.93, top=0.77, bottom=0.22)
for scope, data, color in [
    ("All statuses", products[products["scope"] == "All statuses"], navy),
    ("Completed orders", complete, teal),
]:
    data = data.sort_values("spend_rank")
    if data.empty or data["ordered_line_value"].sum() <= 0:
        continue
    x = data["spend_rank"] / len(data) * 100
    y = data["cumulative_spend_share_pct"]
    ax.plot([0, *x], [0, *y], color=color, lw=2.2, label=scope)
    stats = concentration.loc[scope]
    point = stats["product_share_to_80_pct_spend"]
    count = int(stats["products_to_80_pct_spend"])
    ax.scatter([point], [y.iloc[count - 1]], color=color, s=55, zorder=5)
    fig.text(0.12, 0.115 if scope == "All statuses" else 0.075,
             f"{scope}: {count:,} of {len(data):,} products ({point:.1f}%) reach at least 80% of value",
             fontsize=10, color=color, fontweight="bold")
ax.axhline(80, color=gold, linestyle="--", linewidth=1.5)
ax.text(99, 82, "80% of value", ha="right", color=muted, fontsize=10)
ax.plot([0, 100], [0, 100], color=grid, ls=":", lw=1.2)
ax.set_xlim(0, 100)
ax.set_ylim(0, 104)
ax.set_xlabel("Share of purchased products")
ax.set_ylabel("Cumulative share of purchase value")
ax.xaxis.set_major_formatter(PercentFormatter(100))
ax.yaxis.set_major_formatter(PercentFormatter(100))
if ax.get_legend_handles_labels()[0]:
    ax.legend(loc="lower right", frameon=False)
style(ax)
save(fig, "08_product_spend_pareto.png", "08_product_spend.csv / 08_spend_concentration.csv")

# Raw recorded quantities can vary by product unit of measure.
fig, axes = plt.subplots(1, 2, figsize=(15.5, 7.4), facecolor="white")
heading(fig, "High-volume products are not always high-value products",
        "Completed orders  |  Rankings use recorded quantities, not standardized physical volumes")
fig.subplots_adjust(left=0.23, right=0.94, top=0.78, bottom=0.16, wspace=0.83)
for ax, field, title, fmt, color in [
    (axes[0], "ordered_quantity", "Top 8 by ordered quantity", qty, navy),
    (axes[1], "ordered_line_value", "Top 8 by ordered value", usd, teal),
]:
    data = complete.sort_values([field, "product_id"], ascending=[False, True]).head(8)
    labels = [name_label(v, 28) for v in data["product_name"]]
    ax.set_title(title, fontsize=13, fontweight="bold", loc="left")
    ranked_bars(ax, data, field, labels, fmt, color)
fig.text(0.055, 0.08, "Different products may use different units; quantity rankings should be interpreted with that limitation.",
         fontsize=10, color=muted)
save(fig, "08_product_quantity_vs_value.png", "08_product_spend.csv")

# Show signed changes and keep products that appear in only one month.
fig, axes = plt.subplots(1, 2, figsize=(15.5, 7.5), facecolor="white")
net = changes["line_value_change"].sum()
heading(fig, "What changed between July and August 2013?",
        f"Completed orders  |  Net change {usd(net)}  |  Positive and negative line-value differences")
fig.subplots_adjust(left=0.18, right=0.94, top=0.77, bottom=0.16, wspace=0.66)
for ax, data, label_field, title, limit in [
    (axes[0], category_changes, "category_name", "Category-level change", None),
    (axes[1], changes, "product_name", "Largest 10 absolute product changes", 10),
]:
    if data.empty:
        no_data(ax, "No purchase records in either month")
        continue
    data = data.copy()
    if limit is not None:
        data["absolute_change"] = data["line_value_change"].abs()
        data = data.sort_values(["absolute_change", "product_id"], ascending=[False, True]).head(limit)
    data = data.sort_values("line_value_change", ascending=False)
    values = data["line_value_change"].to_numpy(dtype=float)
    y = np.arange(len(data))
    bars = ax.barh(y, values, height=0.62, color=np.where(values >= 0, teal, coral))
    ax.set_yticks(y, [name_label(v, 29) for v in data[label_field]])
    scale = max(1, abs(values).max())
    left = min(0, values.min()) - scale * 0.30 if values.min() < 0 else 0
    right = max(0, values.max()) + scale * 0.24
    ax.set_xlim(left, right)
    ax.bar_label(bars, labels=[("+" if v > 0 else "") + usd(v) for v in values], fontsize=9, padding=4)
    ax.axvline(0, color=muted, lw=0.8)
    ax.xaxis.set_major_formatter(FuncFormatter(usd))
    ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold")
    style(ax, horizontal=True)
    ax.invert_yaxis()
fig.text(0.055, 0.09, "Teal = increase  |  Coral = decrease  |  Product bars show a subset of the full reconciled change",
         color=muted, fontsize=10)
save(fig, "08_august_2013_spend_change.png", "08_product_spend_change.csv / 08_category_spend_change.csv")

print("Product spend charts completed.")
