"""Create the Stage 17 PNG figures from validated CSV reports."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
FIGURES = ROOT / "assets" / "figures"
PRIMARY = "Coverage check 10 months"
LONG = "Recent 12 months"
NAVY, TEAL, GOLD, RUST, SLATE = "#17354A", "#137C77", "#D39B34", "#B75846", "#637986"
GRID, LIGHT = "#DCE5E9", "#A8BAC4"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": NAVY,
                     "axes.labelcolor": SLATE, "xtick.color": SLATE, "ytick.color": NAVY,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "axes.spines.bottom": False,
                     "axes.axisbelow": True, "xtick.major.size": 0, "ytick.major.size": 0,
                     "axes.titleweight": "bold", "axes.titlecolor": NAVY, "axes.titlepad": 14})


def read(label):
    file = TABLES / f"17_turnover_{label}.csv"
    if not file.exists():
        raise FileNotFoundError(f"Missing {file}. Run 17_analyze_inventory_turnover.py first.")
    return pd.read_csv(file, encoding="utf-8-sig")


def page(title, subtitle):
    fig = plt.figure(figsize=(14, 7.5), facecolor="white")
    fig.text(.045, .93, title, size=22, weight="bold", va="top")
    fig.text(.045, .848, subtitle, size=12, color=SLATE, va="top")
    return fig


def finish(fig, suffix, foot, source):
    fig.text(.045, .084, foot, color=SLATE, size=10.5)
    fig.text(.045, .042, f"ADVENTUREWORKS   /   STAGE 17      •      17_turnover_{source}.csv", color=SLATE, size=9)
    path = FIGURES / f"17_turnover_{suffix}.png"
    fig.savefig(path, dpi=160)
    plt.close(fig)
    print("Saved", path.name)


def bars(ax, labels, values, colors, heading, formatter, scale=1.28):
    y = np.arange(len(labels))
    ax.barh(y, values, height=.52, color=colors)
    limit = max(max(values) * scale, .01)
    ax.set_xlim(0, limit)
    ax.set_ylim(len(labels) - .5, -.5)
    ax.set_yticks(y, labels, fontsize=11)
    ax.tick_params(axis="y", pad=9)
    ax.set_xticks([])
    ax.set_title(heading, loc="left", size=13)
    for k, value in enumerate(values):
        ax.text(value + limit * .018, k, formatter(value), ha="left", va="center",
                weight="bold", fontsize=11)


def pair(fig, left=.16, middle=.61):
    return fig.add_axes([left, .205, middle - left - .085, .49]), fig.add_axes([middle, .205, .965 - middle, .49])


def coverage():
    g = read("coverage")
    order = ["Screened", "Sparse", "No recorded sales", "Zero cost", "Zero stock", "Missing record"]
    g = g[g.window.eq(PRIMARY)].set_index("coverage_group").reindex(order)
    colors = [TEAL, GOLD, NAVY, LIGHT, RUST, SLATE]
    fig = page("Which products support a sales-to-stock comparison?",
               "August 2013–May 2014  |  Product counts cover the full catalog. Value shares use positive stock and cost.")
    a, b = pair(fig, .18, .625)
    bars(a, order, g.products.fillna(0), colors, "Products by coverage group", lambda v: f"{v:,.0f}")
    bars(b, [""] * 3, g.snapshot_value.iloc[:3].fillna(0) / 1e6, colors[:3],
         "Value of stock in the first three groups", lambda v: f"${v:.2f}M")
    b.set_yticks(range(3), ["Screened", "Sparse", "No sales"], fontsize=10)
    b.tick_params(axis="y", pad=5)
    finish(fig, "coverage", "Screened products have sales on at least 30 days across at least six months. A missing record has no assigned stock value.", "coverage")


def scopes():
    g = read("summary")
    names = ["All valued", "Active", "Screened"]
    g = g[g.window.eq(PRIMARY)].set_index("scope").loc[names]
    labels = [f"{name}  (n={n})" for name, n in zip(names, g.products)]
    fig = page("How much does the choice of products change the ratio?",
               "August 2013–May 2014  |  The three groups overlap. Each step narrows the same starting population.")
    a, b = pair(fig, .18, .605)
    colors = [NAVY, GOLD, TEAL]
    bars(a, labels, g.weighted_turns_proxy, colors, "Annualized sales / snapshot stock", lambda v: f"{v:.2f}×")
    bars(b, [""] * 3, g.aggregate_cover_days, colors, "Aggregate days of cover", lambda v: f"{v:.1f} d")
    finish(fig, "scope", "Both totals use standard cost. Active products have recorded sales. The screened group also meets the sales history threshold.", "summary")


def categories():
    g = read("segments")
    g = g[g.window.eq(PRIMARY) & g.scope.eq("All valued") & g.dimension.eq("category_name")]
    g = g.sort_values("weighted_turns_proxy", ascending=False)
    fig = page("Which categories hold the most stock relative to sales?",
               "August 2013–May 2014  |  All products with positive recorded stock and positive standard cost")
    a, b = pair(fig, .178, .605)
    bars(a, [f"{x}  ({n})" for x, n in zip(g.segment, g.products)], g.weighted_turns_proxy,
         TEAL, "Annualized sales / snapshot stock", lambda v: f"{v:.2f}×")
    bars(b, [""] * len(g), g.pct_of_scope_value, NAVY, "Share of stock value", lambda v: f"{v:.2f}%")
    finish(fig, "categories", "Sales alone can understate component use in production. A ratio of zero indicates no sales recorded in this window.", "segments")


def velocity():
    p = read("products")
    p = p[p.window.eq(PRIMARY) & p.snapshot_turns_proxy.gt(0)]
    fig = page("Where do high stock values coincide with low sales?",
               "Active products with positive stock and standard cost  |  August 2013–May 2014  |  Both axes use a log scale")
    ax = fig.add_axes([.105, .245, .83, .455])
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.grid(True, color=GRID)
    ax.axvline(1, color=SLATE, ls="--", lw=1.3)
    for history, color in [("Sparse", GOLD), ("Screened", TEAL)]:
        sub = p[p.history.eq(history)]
        ax.scatter(sub.snapshot_turns_proxy, sub.estimated_inventory_value, color=color,
                   edgecolor="white", linewidth=.6, alpha=.85, s=57, label=f"{history} history  (n={len(sub)})")
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.015), frameon=False, ncol=2, borderaxespad=0)
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${v:,.0f}"))
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}×"))
    ax.set_xlabel("Annualized recorded sales / snapshot stock", labelpad=10)
    ax.set_ylabel("Stock value at standard cost", labelpad=12)
    finish(fig, "velocity", "The dashed line marks one year of sales at the observed rate. Sparse histories can produce extreme ratios and warrant a separate review.", "products")


def exposure():
    p = read("review")
    g = p[p.stock_status.eq("Valued") & p.history.eq("No recorded sales")].nlargest(8, "estimated_inventory_value")
    fig = page("Which stocked products have no recorded sales?",
               "Highest stock values among products without sales in August 2013–May 2014  |  Standard-cost estimate")
    ax = fig.add_axes([.25, .18, .70, .53])
    if len(g):
        bars(ax, g.product_name.tolist(), g.estimated_inventory_value, NAVY,
             "Recorded stock value", lambda v: f"${v:,.0f}", 1.18)
    else:
        ax.axis("off")
        ax.text(.5, .5, "No products meet this screen.", ha="center")
    finish(fig, "no_sales", "Check sales coverage, product lifecycle and internal use before treating these balances as excess stock.", "review")


def sensitivity():
    g = read("summary")
    names = ["All valued", "Active", "Screened"]
    t = g.pivot(index="scope", columns="window", values="weighted_turns_proxy").loc[names]
    w = read("window_sensitivity")
    m = w[w.matched_screened.eq(1)]
    fig = page("How sensitive is the ratio to the sales window?",
               "The stock snapshot stays fixed. The longer window adds June and July 2014, when sales records thin out.")
    ax = fig.add_axes([.15, .21, .775, .47])
    y = np.arange(len(names))
    for shift, window, color, label in [(-.16, PRIMARY, TEAL, "10 months"), (.16, LONG, SLATE, "12 months")]:
        values = t[window].to_numpy()
        ax.barh(y + shift, values, height=.26, color=color, label=label)
        for i, val in enumerate(values):
            ax.text(val + .055, i+shift, f"{val:.2f}×", va="center", weight="bold")
    ax.set_xlim(0, np.max(t.values) * 1.16)
    ax.set_yticks(y, names)
    ax.invert_yaxis()
    ax.set_xticks([])
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.01), frameon=False, ncol=2)
    finish(fig, "windows", f"Among {len(m)} matched screened products, {m.direction.eq('Lower').sum()} have lower ratios in the 12-month window. Median product-level change: {m.change_pct.median():+.2f}%.", "window_sensitivity")


def policies():
    g = read("policy_summary")
    names = ["30-day sales lot", "Integer EOQ", "60-day sales lot"]
    g = g[g.window.eq(PRIMARY)].set_index("policy").loc[names]
    n = int(g.products.iloc[0])
    fig = page("Does faster modeled turnover also minimize cost?",
               f"{n} eligible purchased products  |  Modeled average stock includes safety stock and half a replenishment lot.")
    a, b = pair(fig, .17, .61)
    colors = [GOLD, TEAL, SLATE]
    bars(a, names, g.modeled_turns, colors, "Modeled annual turns", lambda v: f"{v:.2f}×")
    bars(b, [""] * 3, g.annual_relevant_cost, colors, "Annual ordering and holding cost", lambda v: f"${v:,.0f}")
    finish(fig, "policies", "The three scenarios use the same sales rates and cost assumptions. The comparison does not establish realized savings.", "policy_summary")


if __name__ == "__main__":
    checks = read("validation")
    if checks.empty or not checks.status.eq("PASS").all():
        raise ValueError("Resolve the Stage 17 validation errors before plotting.")
    FIGURES.mkdir(parents=True, exist_ok=True)
    for plot in [coverage, scopes, categories, velocity, exposure, sensitivity, policies]:
        plot()
