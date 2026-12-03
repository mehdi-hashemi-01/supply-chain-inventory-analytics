from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
from matplotlib.ticker import FuncFormatter
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports" / "tables"
FIGURES = ROOT / "assets" / "figures"
FIGURES.mkdir(parents=True, exist_ok=True)

joins = pd.read_csv(REPORTS / "03_join_impact.csv").set_index("test_id")
coverage = pd.read_csv(REPORTS / "03_line_join_coverage.csv")
fanout = pd.read_csv(REPORTS / "03_product_fanout.csv")
relationships = pd.read_csv(REPORTS / "03_relationship_cardinality.csv")

NAVY = "#17334A"
TEAL = "#147D78"
CORAL = "#C65B4B"
GOLD = "#D49B37"
MUTED = "#5E7180"
GRID = "#DDE6EB"
PALE = "#F2F6F8"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "text.color": NAVY,
    "axes.labelcolor": MUTED,
    "xtick.color": MUTED,
    "ytick.color": NAVY,
    "axes.edgecolor": GRID,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "savefig.facecolor": "white",
})


def heading(fig, title, subtitle):
    fig.text(0.055, 0.94, title, fontsize=24, fontweight="bold", color=NAVY)
    fig.text(0.055, 0.896, subtitle, fontsize=11, color=MUTED)


def save(fig, filename, source):
    fig.text(0.055, 0.035, f"ADVENTUREWORKS  /  STAGE 03     |     {source}",
             fontsize=9, color=MUTED)
    fig.savefig(FIGURES / filename, dpi=200)
    plt.close(fig)
    print(f"Saved {filename}")


def bar_style(ax):
    ax.set_axisbelow(True)
    ax.xaxis.grid(True, color=GRID, linewidth=0.8)
    ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
    ax.tick_params(axis="both", length=0, pad=7)
    ax.invert_yaxis()


# Relationship map: solid lines are declared FKs, dashed is a logical link.
counts = {}
for row in relationships.itertuples(index=False):
    parent, child = row.relationship.split(" -> ")
    counts[parent] = row.parent_rows
    counts[child] = row.matched_child_rows

# Matched product rows are only the classified subset; use full parent count.
counts["Product"] = int(relationships.loc[
    relationships["relationship"] == "Product -> ProductInventory", "parent_rows"
].iloc[0])

fig, ax = plt.subplots(figsize=(15, 8.3))
heading(fig, "How the source tables connect",
        "Parent-to-child paths  |  12 tables  |  All relationships shown are one-to-many")
ax.set_position([0.04, 0.12, 0.92, 0.72])
ax.set_xlim(0, 15.6)
ax.set_ylim(0, 7.55)
ax.axis("off")

# Position and size of each table card.
nodes = {
    "ProductCategory": (6.25, 6.9, 2.85),
    "ProductSubcategory": (6.25, 5.55, 2.85),
    "Product": (6.25, 3.8, 2.35),
    "Vendor": (1.35, 3.8, 2.15),
    "ProductVendor": (3.72, 3.8, 2.0),
    "PurchaseOrderHeader": (1.55, 1.45, 2.85),
    "PurchaseOrderDetail": (6.25, 1.45, 2.9),
    "ProductInventory": (10.3, 3.8, 2.8),
    "Location": (14.0, 3.8, 2.55),
    "TransactionHistory": (10.3, 6.3, 3.05),
    "TransactionHistoryArchive": (13.7, 6.3, 3.45),
    "WorkOrder": (10.3, 1.45, 2.65),
}

# Attach arrows to the edges of cards.
links = [
    ("ProductCategory", "ProductSubcategory", "bottom", "top", False),
    ("ProductSubcategory", "Product", "bottom", "top", False),
    ("Vendor", "ProductVendor", "right", "left", False),
    ("Product", "ProductVendor", "left", "right", False),
    ("Vendor", "PurchaseOrderHeader", "bottom", "top", False),
    ("PurchaseOrderHeader", "PurchaseOrderDetail", "right", "left", False),
    ("Product", "PurchaseOrderDetail", "bottom", "top", False),
    ("Product", "ProductInventory", "right", "left", False),
    ("Location", "ProductInventory", "left", "right", False),
    ("Product", "TransactionHistory", "topright", "bottom", False),
    ("Product", "TransactionHistoryArchive", "topright", "bottom", True),
    ("Product", "WorkOrder", "bottomright", "left", False),
]


def port(name, side):
    x, y, w = nodes[name]
    offsets = {
        "left": (-w / 2, 0), "right": (w / 2, 0),
        "top": (0, 0.38), "bottom": (0, -0.38),
        "topright": (w / 2, 0.28), "bottomright": (w / 2, -0.28)
    }
    dx, dy = offsets[side]
    return x + dx, y + dy


for parent, child, start, end, logical in links:
    ax.annotate("", xy=port(child, end), xytext=port(parent, start),
                arrowprops=dict(arrowstyle="-|>", color=MUTED,
                                linewidth=1.4, mutation_scale=11,
                                linestyle="--" if logical else "-",
                                shrinkA=1, shrinkB=1))

for name, (x, y, w) in nodes.items():
    purchase = name in ["Vendor", "ProductVendor", "PurchaseOrderHeader", "PurchaseOrderDetail"]
    color = TEAL if purchase else NAVY
    ax.add_patch(FancyBboxPatch((x - w / 2, y - 0.38), w, 0.76,
                                boxstyle="round,pad=0.02,rounding_size=0.13",
                                facecolor="#E8F4F2" if purchase else PALE,
                                edgecolor=color, linewidth=1.3, zorder=3))
    display = name.replace("TransactionHistoryArchive", "TransactionHistory\nArchive")
    size = 9 if name == "TransactionHistoryArchive" else 10
    ax.text(x, y + 0.09, display, ha="center", va="center", fontsize=size,
            color=color, fontweight="bold", zorder=4, linespacing=0.95)
    ax.text(x, y - (0.25 if "\n" in display else 0.16),
            f"{int(counts[name]):,} rows", ha="center", va="center",
            fontsize=9, color=MUTED, zorder=4)

ax.plot([0.2, 0.7], [0.35, 0.35], color=MUTED, lw=1.5)
ax.text(0.82, 0.35, "Declared foreign key", va="center", fontsize=10)
ax.plot([4.3, 4.8], [0.35, 0.35], color=MUTED, lw=1.5, ls="--")
ax.text(4.92, 0.35, "Logical archive link", va="center", fontsize=10)
ax.text(10.0, 0.35, "Teal = Purchasing  /  Navy = Production", color=MUTED, va="center", fontsize=10)
save(fig, "03_table_relationships.png", "Relationship cardinality and foreign key reports")

# Compare order-line counts; header-level tests use a separate grain.
ids = [3, 4, 5, 6, 7, 8, 9, 10]
labels = [
    "Header + vendor + product", "Category: inner join", "Category: left join",
    "ProductVendor: product only", "ProductVendor: composite key",
    "Inventory: raw", "Inventory: grouped", "Raw vendor + raw inventory"
]
valid = [True, False, True, False, True, False, True, False]
values = joins.loc[ids, "joined_rows"]
base = int(joins.loc[3, "base_rows"])
fig, ax = plt.subplots(figsize=(12, 7.1))
heading(fig, "The cost of an incorrect join",
        f"Order-line grain  |  A valid join preserves all {base:,} purchase lines")
fig.subplots_adjust(left=0.30, right=0.91, top=0.79, bottom=0.14)
bars = ax.barh(labels, values, height=0.64, color=[TEAL if x else CORAL for x in valid])
ax.axvline(base, color=NAVY, ls="--", lw=1.3, zorder=1)
ax.set_xlim(0, 61000)
ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"{x/1000:.0f}k"))
ax.set_xlabel("Rows after join")
bar_style(ax)
for bar, value in zip(bars, values):
    ax.text(value + 850, bar.get_y() + bar.get_height() / 2,
            f"{value:,}  ({value/base:.2f}×)", va="center", fontsize=10,
            fontweight="bold")
save(fig, "03_join_row_impact.png", "03_join_impact.csv")

# Keep order totals separate from order-line amounts.
fig, axes = plt.subplots(1, 2, figsize=(15, 7.5), gridspec_kw={"width_ratios": [1, 1.35]})
heading(fig, "Incorrect joins distort financial totals",
        "All order statuses  |  Recorded order amounts, not actual payments")
fig.subplots_adjust(left=0.16, right=0.95, top=0.76, bottom=0.23, wspace=0.63)
groups = [
    (axes[0], [1, 2], ["Raw details", "Grouped details"], "Order header · TotalDue", [False, True]),
    (axes[1], [3, 4, 6, 8, 10], ["Valid joins", "Category: inner", "Raw vendor", "Raw inventory", "Both raw tables"],
     "Order line · LineTotal", [True, False, False, False, False])
]
for ax, test_ids, names, title, flags in groups:
    base_amount = float(joins.loc[test_ids[0], "base_amount"]) / 1e6
    amounts = joins.loc[test_ids, "joined_amount"] / 1e6
    bars = ax.barh(names, amounts, color=[TEAL if x else CORAL for x in flags], height=0.61)
    ax.axvline(base_amount, color=NAVY, ls="--", linewidth=1.4)
    ax.set_title(title, loc="left", fontsize=14, fontweight="bold", pad=15)
    ax.set_xlim(0, max(amounts) * 1.3)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: f"${x:.0f}M"))
    bar_style(ax)
    for bar, value in zip(bars, amounts):
        ax.text(value + max(amounts) * 0.025, bar.get_y() + bar.get_height() / 2,
                f"${value:.2f}M", va="center", fontsize=10, fontweight="bold",
                bbox=dict(facecolor="white", edgecolor="none", pad=1.1))
    ax.set_xlabel(f"Correct total: ${base_amount:.2f}M")
inflation = joins.loc[10, "amount_difference"] / 1e6
fig.text(0.055, 0.10, f"${inflation:.2f}M overstatement from joining raw vendor and inventory tables",
         fontsize=13, fontweight="bold", color=CORAL)
save(fig, "03_join_amount_impact.png", "03_join_impact.csv")

# Missing category coverage, measured by both line count and ordered value.
all_lines = coverage.iloc[0]
missing = coverage.loc[coverage["coverage_group"] == "Product has no subcategory"].iloc[0]
line_share = missing.order_lines / all_lines.order_lines
value_share = missing.ordered_line_value / all_lines.ordered_line_value
fig, axes = plt.subplots(1, 2, figsize=(12, 6.1))
heading(fig, "Unclassified products cannot be dropped",
        "An inner category join removes valid purchasing activity")
fig.subplots_adjust(left=0.11, right=0.89, top=0.76, bottom=0.17, wspace=0.18)
for ax, share, center, detail, name in [
    (axes[0], line_share, f"{line_share:.2%}", f"{int(missing.order_lines):,} of {int(all_lines.order_lines):,} lines", "Purchase lines"),
    (axes[1], value_share, f"{value_share:.2%}", f"{missing.ordered_line_value/1e6:.2f}M of {all_lines.ordered_line_value/1e6:.2f}M USD", "Ordered line value")
]:
    ax.pie([share, 1-share], colors=[GOLD, TEAL], startangle=90, counterclock=False,
           wedgeprops=dict(width=0.27, edgecolor="white", linewidth=3))
    ax.text(0, 0.08, center, ha="center", va="center", fontsize=27, fontweight="bold")
    ax.text(0, -0.16, detail, ha="center", va="center", fontsize=9, color=MUTED)
    ax.set_title(name, fontsize=14, fontweight="bold", pad=12)
fig.legend(["Unclassified", "Classified"], loc="lower center", bbox_to_anchor=(0.5, 0.08),
           ncol=2, frameon=False, labelcolor=NAVY)
save(fig, "03_classification_coverage.png", "03_line_join_coverage.csv")

# Show how multiple matching rows compound for a single product.
top = fanout.sort_values(["rows_after_both_joins", "ProductID"], ascending=[False, True]).head(5)
example = top.iloc[0]
fig, ax = plt.subplots(figsize=(12, 7.8))
heading(fig, "How one purchase line becomes nine rows",
        "Join fan-out  |  Example from the product with the largest projected row count")
fig.subplots_adjust(left=0.27, right=0.91, top=0.51, bottom=0.12)
labels = ["Original purchase lines", "Matching vendor records", "Matching inventory records", "Incorrect joined rows"]
numbers = [example.purchase_lines, example.vendor_records, example.inventory_records, example.rows_after_both_joins]
for i, (label, number) in enumerate(zip(labels, numbers)):
    x = 0.055 + i * 0.235
    color = CORAL if i == 3 else TEAL
    fig.patches.append(FancyBboxPatch((x, 0.63), 0.19, 0.16, transform=fig.transFigure,
                      boxstyle="round,pad=0.012,rounding_size=0.012",
                      facecolor="#FFF1EE" if i == 3 else PALE, edgecolor="none"))
    fig.text(x + 0.095, 0.727, f"{int(number):,}", fontsize=24,
             fontweight="bold", color=color, ha="center", va="center")
    fig.text(x + 0.095, 0.665, label, fontsize=9, color=MUTED, ha="center", va="center")
    if i < 3:
        fig.text(x + 0.212, 0.72, "×" if i < 2 else "=", fontsize=20, color=MUTED,
                 ha="center", va="center")
fig.text(0.055, 0.818, f"{example.product_name}  ·  ProductID {int(example.ProductID)}",
         fontsize=12, color=NAVY, fontweight="bold")
ax.barh(top.product_name, top.rows_after_both_joins, height=0.64, color=CORAL, label="After both joins")
ax.barh(top.product_name, top.purchase_lines, height=0.64, color=TEAL, label="Original lines")
ax.set_xlim(0, top.rows_after_both_joins.max() * 1.22)
bar_style(ax)
for i, value in enumerate(top.rows_after_both_joins):
    ax.text(value + 18, i, f"{value:,}", va="center", fontsize=10, fontweight="bold")
ax.set_title("Top five products by projected joined rows", loc="left", fontsize=13, fontweight="bold", pad=12)
ax.legend(loc="lower right", frameon=False, fontsize=10)
ax.set_xlabel("Purchase-line rows")
save(fig, "03_product_fanout.png", "03_product_fanout.csv")

print("Relationship figures completed.")
