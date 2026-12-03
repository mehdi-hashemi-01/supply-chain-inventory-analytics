from pathlib import Path
import csv

import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports" / "tables"
FIGURES = ROOT / "assets" / "figures"
FIGURES.mkdir(parents=True, exist_ok=True)

with (REPORTS / "04_preparation_profile.csv").open(encoding="utf-8-sig") as file:
    profile = {row["metric"]: int(row["value"])
               for row in csv.DictReader(file)
               if row["dataset"] == "inventory_summary"}

recorded = profile["products_with_inventory_record"]
missing = profile["products_without_inventory_record"]
zero = profile["recorded_zero_stock_products"]
positive = recorded - zero
total = recorded + missing

navy = "#17334A"
teal = "#147D78"
coral = "#C65B4B"
gold = "#D49B37"
muted = "#5E7180"

fig, ax = plt.subplots(figsize=(11.5, 5.6), facecolor="white")
fig.text(0.055, 0.92, "Inventory coverage after preparation",
         fontsize=23, fontweight="bold", color=navy)
fig.text(0.055, 0.865, "Missing inventory records are not the same as recorded zero stock",
         color=muted, fontsize=11)

ax.set_position([0.04, 0.14, 0.43, 0.66])
colors = [teal, coral, gold]
values = [positive, zero, missing]
labels = ["Recorded positive stock", "Recorded zero stock", "No inventory record"]

ax.pie(values, colors=colors, startangle=90, counterclock=False,
       wedgeprops={"width": 0.28, "edgecolor": "white", "linewidth": 2})
ax.text(0, 0.08, f"{total:,}", ha="center", va="center",
        fontsize=31, color=navy, fontweight="bold")
ax.text(0, -0.17, "Master products", ha="center", va="center",
        fontsize=11, color=muted)

for i, (name, value, color) in enumerate(zip(labels, values, colors)):
    y = 0.69 - i * 0.17
    fig.text(0.51, y, "●", color=color, fontsize=22, va="center")
    fig.text(0.55, y + 0.025, name, fontsize=13, color=navy, fontweight="bold")
    fig.text(0.55, y - 0.025, f"{value:,} products  |  {value/total:.2%}",
             fontsize=12, color=muted)

fig.text(0.51, 0.15, f"{zero/recorded:.2%} of products with recorded stock have zero quantity.",
         fontsize=11, color=coral, fontweight="bold")
fig.text(0.055, 0.04, "ADVENTUREWORKS  /  STAGE 04     |     04_preparation_profile.csv",
         fontsize=9, color=muted)

path = FIGURES / "04_inventory_coverage.png"
fig.savefig(path, dpi=200, facecolor="white")
plt.close(fig)
print(f"Saved {path}")
