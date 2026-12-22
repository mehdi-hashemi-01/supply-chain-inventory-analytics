"""Stage 18 | Render ten PNGs from validated CSVs. Run after the analysis."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.ticker import FuncFormatter, PercentFormatter
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
T = ROOT / "reports" / "tables"
OUT = ROOT / "assets" / "figures"
INK, TEAL, GOLD, RED, NAVY, GRAY = "#163447", "#107E78", "#D59B31", "#BB5949", "#23597A", "#637D89"
PALETTE = [TEAL, "#6DBAB1", GOLD, "#D6773D", RED, GRAY]
LABELS = ["Fast", "Moderate", "Slow", "Very slow", "Non-moving\ncandidate", "No history"]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12, "text.color": INK,
                     "axes.labelcolor": GRAY, "xtick.color": INK, "ytick.color": INK,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "axes.spines.bottom": False,
                     "xtick.major.size": 0, "ytick.major.size": 0, "axes.titleweight": "bold",
                     "text.parse_math": False})


def read(name):
    return pd.read_csv(T / f"18_{name}.csv")


def money(v):
    return f"${v/1e6:.2f}M" if v >= 1e6 else f"${v/1000:,.1f}k" if v >= 1000 else f"${v:,.0f}"


def page(title, sub):
    f = plt.figure(figsize=(15, 8), facecolor="white")
    f.text(.045, .912, title, size=23, weight="bold")
    f.text(.045, .85, sub, color=GRAY, size=13)
    return f


def save(f, name, note, source):
    f.text(.045, .082, note, size=11.4, color=GRAY)
    f.text(.045, .037, "ADVENTUREWORKS   /   STAGE 18      •      SALES THROUGH MAY 2014      /      18_"
           + source + ".csv", size=9, color=GRAY)
    f.savefig(OUT / f"18_movement_{name}.png", dpi=155)
    plt.close(f)


def bars(f, box, labels, values, colors, title, fmt=str, maximum=None, annotations=None):
    ax = f.add_axes(box)
    y = np.arange(len(labels))
    ax.barh(y, values, height=.56, color=colors)
    ax.set_yticks(y, labels)
    ax.tick_params(axis="y", pad=10)
    ax.invert_yaxis()
    ax.set_xticks([])
    ax.set_title(title, loc="left", pad=12, color=INK, fontsize=15)
    top = maximum or max(max(values), .01)
    ax.set_xlim(0, top * 1.25)
    for i, value in enumerate(values):
        ax.text(value + top * .018, i, annotations[i] if annotations else fmt(value),
                va="center", weight="bold", size=12)
    return ax


def distributions(d):
    g = read("movement_summary")
    n = int(g.products.sum())
    f = page("How many products need a closer look?",
             f"{n} products with positive stock and cost   |   Movement combines recency, sales history and stock coverage.")
    bars(f, [.205, .165, .72, .59], LABELS, g.products, PALETTE, "Products by movement class",
         annotations=[f"{v}   ({v/n:.1%})" for v in g.products])
    save(f, "distribution", "The last four groups enter review. No history means no positive sale from May 2011 through May 2014.", "movement_summary")
    f = page("Where is inventory value concentrated?",
             f"{money(g.stock_value.sum())} at standard cost   |   The review list covers {g.review_value.sum()/g.stock_value.sum():.1%} of valued stock.")
    bars(f, [.205, .165, .72, .59], LABELS, g.stock_value, PALETTE, "Snapshot value by movement class",
         annotations=[f"{money(v)}   ({share:.1f}%)" for v, share in zip(g.stock_value, g.share_of_valued_pct)])
    save(f, "value", "Stock value measures the balance to investigate. Recoverable value and write-offs are unknown.", "movement_summary")
    f = page("How long since the last recorded sale?",
             "Elapsed days through 31 May 2014   |   Earlier monthly records use the shortest possible gap.")
    groups = ["0–30 days", "31–90 days", "91–180 days", "181–365 days", "Over 365 days", "No sale in 37 months"]
    counts = d.recency_band.value_counts().reindex(g.movement, fill_value=0)
    bars(f, [.23, .165, .69, .59], groups, counts, PALETTE, "Products by sales gap")
    b = int(d.boundary_uncertain.sum())
    save(f, "recency", f"{b} products span a cutoff. The sales gap measures time since a sale. The age of units in stock is unknown.", "sales_recency")


def matrix():
    m = read("abc_movement_matrix")
    v = m.stock_value.to_numpy().reshape(3, 6)
    n = m.products.to_numpy().reshape(3, 6)
    f = page("Which ABC groups hold slow-moving stock?",
             "Each cell shows stock value and product count. Darker shading indicates more value at standard cost.")
    ax = f.add_axes([.12, .265, .84, .47])
    ax.imshow(v, aspect="auto", cmap=LinearSegmentedColormap.from_list("value", ["#F1F6F8", "#8ACDC4", "#116965", INK]),
              vmin=0, vmax=v.max())
    ax.set_xticks(range(6), LABELS)
    ax.set_yticks(range(3), ["Class A", "Class B", "Class C"])
    ax.tick_params(pad=12)
    for i in range(3):
        for j in range(6):
            c = "white" if v[i, j] > v.max() * .50 else INK
            ax.text(j, i-.11, money(v[i, j]), ha="center", va="center", color=c, size=15, weight="bold")
            ax.text(j, i+.13, f"{n[i,j]} products", ha="center", va="center", color=c, size=11)
    for x in np.arange(.5, 5, 1):
        ax.axvline(x, color="white", lw=3)
    for y in [.5, 1.5]:
        ax.axhline(y, color="white", lw=3)
    save(f, "abc", "ABC reflects snapshot stock value. Read the last four columns together to identify review candidates.", "abc_movement_matrix")


def ranking():
    q = read("slow_moving_products").nlargest(8, "estimated_inventory_value")
    f = page("Which products still sell but warrant review?",
             "Eight largest balances among flagged products with sales   |   Labels show value and annualized sales relative to stock.")
    bars(f, [.345, .16, .55, .60], q.product_name, q.estimated_inventory_value, TEAL, "Stock at standard cost",
         annotations=[f"{money(v)}   •   {r:.2f}×" for v, r in zip(q.estimated_inventory_value, q.snapshot_turns_proxy)])
    save(f, "slow", "For components, check material issues and production requirements before reducing orders.", "slow_moving_products")
    p = read("inventory_pareto")
    k = int(p.first_80_pct.sum())
    share = p.cumulative_pct.iloc[k-1]
    f = page("How many products account for 80% of review value?",
             f"The first {k} of {len(p)} products account for {share:.2f}% of {money(p.estimated_inventory_value.sum())} in flagged stock.")
    a = f.add_axes([.10, .221, .80, .54])
    a.bar(p.value_rank, p.estimated_inventory_value, width=.94, color=np.where(p.first_80_pct, TEAL, "#AFC2CB"))
    a.yaxis.set_major_formatter(FuncFormatter(lambda v, _: money(v)))
    a.set_xlim(.4, len(p)+.6)
    a.set_xlabel("Product rank by descending stock value", labelpad=10)
    a.set_ylabel("Value per product", labelpad=12)
    a.tick_params(pad=6)
    b = a.twinx()
    b.plot(p.value_rank, p.cumulative_pct, color=INK, lw=2.8)
    b.set_ylim(0, 105)
    b.yaxis.set_major_formatter(PercentFormatter(100))
    b.set_ylabel("Cumulative share", labelpad=10)
    b.axhline(80, color=GOLD, linestyle="--", lw=1.5)
    b.vlines(k, 0, share, color=GOLD, linestyles="--", lw=1.5)
    b.scatter([k], [share], color=RED, s=65, zorder=4)
    b.text(k + 2, 67, f"Rank {k}   /   {share:.2f}%", weight="bold")
    save(f, "pareto", "Bars show individual balances. The line accumulates only flagged stock. The highlighted group includes the crossing product.", "inventory_pareto")


def scatter(d):
    z = d[d.days_min.notna()]
    f = page("Does a recent sale rule out a large stock balance?",
             f"{len(z)} products with a known sale month   |   {len(d)-len(z)} without a sale in the 37-month history are excluded from this plot.")
    a = f.add_axes([.115, .23, .84, .49])
    for key, color, label in [("Recent", TEAL, "Sales in the last 10 months"), ("Earlier only", RED, "Earlier sales only")]:
        part = z[z.sales_pattern == key]
        a.hlines(part.estimated_inventory_value, part.days_min, part.days_max, color=color, lw=1.5, alpha=.65)
        a.scatter(part.days_min, part.estimated_inventory_value, color=color, s=55, alpha=.8,
                  edgecolors="white", linewidths=.6, label=label)
    a.set_yscale("log")
    a.set_xlim(-12, max(400, z.days_max.max()+25))
    a.axvline(365, color=GOLD, ls="--", lw=1.6)
    a.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:,.0f}"))
    a.set_axisbelow(True)
    a.grid(axis="y", color="#DCE6E8")
    a.set_ylabel("Stock value at standard cost (log)", labelpad=10)
    a.set_xlabel("Days since last recorded sale", labelpad=9)
    a.legend(loc="lower left", bbox_to_anchor=(0, 1), frameon=False, ncol=2)
    a.tick_params(pad=6)
    save(f, "stock_recency", "Horizontal ranges show date uncertainty. The dashed line marks 365 days. Points can overlap.", "inventory_movement")


def comparison():
    e = read("inventory_exposure")
    g = e[e.dimension.eq("category_name")].sort_values("review_value", ascending=False)
    f = page("Which categories warrant the most attention?",
             "Flagged stock value and its share of each category’s total valued stock   |   Categories differ in how they use inventory.")
    bars(f, [.16, .19, .396, .54], g.segment, g.review_value, NAVY, "Value under review", money)
    bars(f, [.585, .19, .37, .54], [""]*len(g), g.review_within_group_pct, TEAL, "Share within category", lambda x: f"{x:.1f}%", 100)
    save(f, "categories", "Sales may understate component usage. Unclassified items require a separate check of internal demand.", "inventory_exposure")
    s = read("movement_sensitivity")
    colors = [TEAL if x == "Base" else NAVY for x in s.scenario]
    f = page("How sensitive is the review list to the cutoffs?",
             "Narrow and Wide change all limits. Other tests change only the annual ratio floor or the sales gap in days.")
    bars(f, [.147, .16, .39, .59], s.scenario, s.reviewed, colors, "Products flagged")
    bars(f, [.56, .16, .39, .59], [""]*len(s), s.review_value, colors, "Stock value under review", money)
    save(f, "sensitivity", "Base uses 90 days and 1×. All scenarios retain items without recent sales. A different class may leave review status unchanged.", "movement_sensitivity")
    q = read("review_priorities")
    f = page("Who should review each balance first?",
             "Review queue by priority and suggested owner   |   Each product appears once. Values use standard cost.")
    g = q.groupby(["priority", "review_route"]).estimated_inventory_value.agg(["size", "sum"])
    routes = [r for r in ["Sales operations", "Production planning", "Inventory planning", "Product lifecycle"]
              if r in q.review_route.values]
    a = f.add_axes([.125, .24, .79, .46])
    y = np.arange(3)
    base = np.zeros(3)
    for route, color in zip(routes, [NAVY, TEAL, GOLD, RED]):
        amounts = g.xs(route, level=1).reindex(["P1", "P2", "P3"], fill_value=0)
        a.barh(y, amounts["sum"], left=base, color=color, height=.55, label=route)
        base += amounts["sum"].to_numpy()
    a.set_yticks(y, ["P1", "P2", "P3"], weight="bold", size=14)
    a.set_xticks([])
    a.set_xlim(0, 1.25*base.max())
    a.invert_yaxis()
    a.legend(loc="lower left", bbox_to_anchor=(-.02, 1.02), frameon=False, ncol=len(routes), fontsize=11)
    for i, v in enumerate(base):
        a.text(v + .015*base.max(), i, f"{money(v)}   •   {sum(q.priority == 'P'+str(i+1))} products",
               weight="bold", va="center")
    save(f, "priorities", "P1 covers class A without recent sales. P2 covers other flagged A and silent B. P3 covers all remaining flagged items.", "review_priorities")


def dashboard():
    template = (ROOT / "scripts" / "18_review_template.html").read_text(encoding="utf-8")
    payload = read("review_priorities").to_json(orient="records", force_ascii=True).replace("<", r"\u003c")
    target = ROOT / "reports" / "18_inventory_review.html"
    target.write_text(template.replace("__REVIEW_DATA__", payload), encoding="utf-8")


def main():
    valid = read("movement_validation")
    if valid.empty or not valid.status.eq("PASS").all():
        raise ValueError("Resolve the Stage 18 checks before plotting.")
    OUT.mkdir(parents=True, exist_ok=True)
    d = read("inventory_movement").query("stock_status == 'Valued'")
    distributions(d)
    matrix()
    ranking()
    scatter(d)
    comparison()
    dashboard()
    print("Saved 10 PNG figures in", OUT)


if __name__ == "__main__":
    main()
