"""Stage 16: visualize EOQ coverage, cost trade-offs and sensitivity."""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import FuncFormatter, MaxNLocator

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
FIGURES = ROOT / "assets" / "figures"
PRIMARY = "Coverage check 10 months"
SENSITIVITY = "Recent 12 months"
NAVY, TEAL, GOLD, CORAL, GRAY = "#173449", "#147D78", "#D59B38", "#BF594A", "#A5B5C0"
MUTED, GRID = "#687985", "#DEE5E7"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11, "text.color": NAVY,
    "axes.labelcolor": MUTED, "axes.edgecolor": GRID, "xtick.color": MUTED, "ytick.color": NAVY,
    "axes.titleweight": "bold", "axes.titlesize": 14, "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.spines.bottom": False, "figure.facecolor": "white", "axes.facecolor": "white",
    "savefig.facecolor": "white",
})


def read(name):
    return pd.read_csv(TABLES / name, encoding="utf-8-sig")


def figure(title, subtitle, note, source, ncols=1, figsize=(14, 7)):
    fig, axes = plt.subplots(1, ncols, figsize=figsize, squeeze=False)
    fig.subplots_adjust(left=.10, right=.95, top=.75, bottom=.22, wspace=.35)
    fig.text(.055, .96, title, fontsize=22, fontweight="bold", va="top")
    fig.text(.055, .89, subtitle, fontsize=11, color=MUTED, va="top")
    fig.text(.055, .075, note, fontsize=10, color=MUTED, va="top", wrap=True)
    fig.text(.055, .028, "ADVENTUREWORKS  /  STAGE 16     |     " + source,
             fontsize=9, color=MUTED, va="bottom")
    return fig, axes.ravel()


def save(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIGURES / name, dpi=180, bbox_inches="tight", pad_inches=.18)
    plt.close(fig)
    print(f"Saved {name}")


def grid(ax, axis="y"):
    ax.grid(axis=axis, color=GRID, linewidth=.8)
    ax.tick_params(length=0)


def money(x, _=None):
    return f"${x/1000:,.1f}k" if abs(x) >= 1000 else f"${x:,.0f}"


def eligibility_chart(eligibility):
    fig, (a,) = figure("Which products have enough evidence for a purchase EOQ model?",
        "All 504 master products | Purchased, sufficient recorded-sales history and positive standard cost",
        "Manufactured items need a distinct production model. No recorded sales does not establish zero demand.",
        "16_eoq_eligibility.csv")
    states = ["EOQ eligible", "Manufactured: separate production model", "Purchased: no recorded sales",
              "Purchased: sparse sales history", "Purchased: nonpositive standard cost"]
    colors = [TEAL, NAVY, GRAY, GOLD, CORAL]
    labels = ["EOQ eligible", "Manufactured", "Purchased: no sales", "Purchased: sparse sales",
              "Purchased: nonpositive cost"]
    for i, window in enumerate([PRIMARY, SENSITIVITY]):
        counts = eligibility[eligibility.window.eq(window)].set_index("eoq_status").products
        left = 0
        for state, color, label in zip(states, colors, labels):
            n = int(counts.get(state, 0))
            a.barh(i, n, left=left, height=.54, color=color, label=label if i == 0 else None)
            if n:
                a.text(left+n/2, i, str(n), ha="center", va="center", color="white",
                       fontsize=10 if n < 30 else 12, fontweight="bold")
            left += n
    a.set_yticks([0, 1], ["10 months", "12 months"])
    a.invert_yaxis()
    a.set_xlim(0, 504)
    a.set_xlabel("Products")
    fig.subplots_adjust(bottom=.29)
    handles, legend_labels = a.get_legend_handles_labels()
    fig.legend(handles, legend_labels, loc="center", bbox_to_anchor=(.5, .15), ncol=5, frameon=False, fontsize=9)
    grid(a, "x")
    save(fig, "16_eoq_eligibility.png")


def baseline_chart(base, subtitle):
    fig, (a, b) = figure("How large are modeled lots and replenishment intervals?", subtitle,
        "Annualized recorded sales are a proxy, not a forecast. Modeled order equivalents are fractional planning quantities.",
        "16_eoq_scenarios.csv", ncols=2)
    for cls in ["X", "Y", "Z"]:
        sub = base[base.window_sales_xyz.eq(cls)]
        if len(sub):
            color = {"X": TEAL, "Y": GOLD, "Z": CORAL}[cls]
            a.scatter(sub.annualized_recorded_sales, sub.eoq_integer, c=color, label=cls, alpha=.8, s=48)
    a.set_xscale("log")
    a.set_yscale("log")
    a.set_xlabel("Annualized recorded sales (log)")
    a.set_ylabel("Integer EOQ (log)")
    a.set_title("Lot size versus recorded activity", loc="left")
    a.legend(frameon=False, title="Sales XYZ")
    grid(a, "both")
    b.hist(base.cycle_days, bins=10, color=TEAL, edgecolor="white")
    median = base.cycle_days.median()
    b.axvline(median, color=GOLD, lw=2, ls="--", label=f"Median: {median:.1f} days")
    b.set_title("Modeled order-cycle length", loc="left")
    b.set_xlabel("Calendar days per modeled lot")
    b.set_ylabel("Products")
    b.yaxis.set_major_locator(MaxNLocator(integer=True))
    b.legend(frameon=False)
    grid(b)
    save(fig, "16_eoq_baseline.png")


def cost_curves(curves, subtitle):
    fig, axes = figure("Why is EOQ a cost minimum under the model?", subtitle,
        "Three highest-activity eligible products. Curves exclude acquisition, shortage and constant safety-stock holding costs.",
        "16_eoq_cost_curve.csv", ncols=3, figsize=(16, 7))
    from textwrap import fill
    for ax, (_, sub) in zip(axes, curves.groupby("product_id", sort=False)):
        q = sub.lot_quantity
        ax.plot(q, sub.annual_ordering_cost, color=NAVY, label="Ordering")
        ax.plot(q, sub.annual_cycle_holding_cost, color=GOLD, label="Cycle holding")
        ax.plot(q, sub.annual_cycle_relevant_cost, color=TEAL, lw=2.5, label="Combined")
        optimum = sub[sub.is_eoq.eq(1)].iloc[0]
        ax.scatter(optimum.lot_quantity, optimum.annual_cycle_relevant_cost, color=CORAL, zorder=4)
        ax.axvline(optimum.lot_quantity, ls="--", color=CORAL, alpha=.7)
        ax.text(.96, .91, f"EOQ = {int(optimum.lot_quantity):,}", transform=ax.transAxes,
                ha="right", fontsize=10, color=CORAL, fontweight="bold")
        ax.set_title(fill(sub.product_name.iloc[0], 24), loc="left", fontsize=12)
        ax.set_xlabel("Lot quantity (recorded units)")
        ax.yaxis.set_major_formatter(FuncFormatter(money))
        grid(ax)
    axes[0].set_ylabel("Modeled annual cost")
    fig.subplots_adjust(bottom=.27)
    handles, legend_labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, legend_labels, loc="center", bbox_to_anchor=(.5, .14), ncol=3, frameon=False)
    save(fig, "16_eoq_cost_curves.png")


def sensitivity_chart(summary):
    fig, (a, b) = figure("How sensitive are EOQ results to unobserved cost inputs?",
        "Primary ten-month window | Same eligible product population in every cost scenario",
        "Assumed per-product order costs and annual holding rates are illustrative. No actual cost optimization is established.",
        "16_eoq_scenario_summary.csv", ncols=2)
    for ax, metric, title, fmt in [(a, "median_eoq", "Median integer EOQ", lambda x: f"{x:,.1f}"),
                                    (b, "modeled_annual_cycle_relevant_cost", "Modeled annual cycle cost", lambda x: money(x))]:
        matrix = summary.pivot(index="assumed_order_cost", columns="assumed_holding_rate", values=metric).sort_index()
        im = ax.imshow(matrix.values, cmap="Blues", aspect="auto")
        for i in range(matrix.shape[0]):
            for j in range(matrix.shape[1]):
                val = matrix.iloc[i, j]
                ax.text(j, i, fmt(val), ha="center", va="center", fontsize=12,
                        color="white" if im.norm(val) > .58 else NAVY, fontweight="medium")
        ax.set_yticks(range(len(matrix.index)), [f"${x:,.0f}" for x in matrix.index])
        ax.set_xticks(range(len(matrix.columns)), [f"{100*x:.0f}%" for x in matrix.columns])
        ax.set_xlabel("Assumed annual holding rate")
        ax.set_ylabel("Assumed cost per order event")
        ax.set_title(title, loc="left")
    save(fig, "16_eoq_cost_sensitivity.png")


def policy_chart(policies, subtitle):
    fig, (a, b) = figure("How do hypothetical replenishment lot policies compare?", subtitle,
        "Costs use the same annualized sales, fixed cost inputs and safety-stock buffer. Differences are modeled, not actual savings.",
        "16_eoq_policy_comparison.csv", ncols=2)
    order = ["Integer EOQ", "30-day sales lot", "60-day sales lot"]
    summary = policies.groupby("policy").agg(ordering=("annual_ordering_cost", "sum"),
        cycle=("annual_cycle_holding_cost", "sum"), safety=("annual_safety_holding_cost", "sum")).reindex(order)
    x = np.arange(len(order))
    bottom = np.zeros(len(order))
    for col, color, label in [("ordering", NAVY, "Ordering"), ("cycle", TEAL, "Cycle holding"), ("safety", GOLD, "Buffer holding")]:
        a.bar(x, summary[col], bottom=bottom, color=color, label=label, width=.65)
        bottom += summary[col].to_numpy()
    a.set_xticks(x, ["EOQ", "30-day lot", "60-day lot"])
    for i, total in enumerate(bottom):
        a.text(i, total*1.015, money(total), ha="center")
    a.set_ylim(0, max(bottom)*1.12)
    a.yaxis.set_major_formatter(FuncFormatter(money))
    a.set_title("Modeled annual cost components", loc="left")
    a.legend(loc="upper center", bbox_to_anchor=(.5, -.14), ncol=3, fontsize=9, frameon=False)
    grid(a)
    for policy, color in zip(order[1:], [GOLD, CORAL]):
        data = policies[policies.policy.eq(policy)].cycle_cost_difference_pct_vs_eoq
        b.hist(data, bins=14, alpha=.65, color=color, label=policy)
    b.set_title("Product-level cycle cost premium", loc="left")
    b.set_xlabel("Modeled cost above EOQ (%)")
    b.set_ylabel("Products")
    b.legend(frameon=False)
    grid(b)
    save(fig, "16_eoq_policy_comparison.png")


def historical_chart(review, subtitle):
    fig, (a, b) = figure("How much purchasing history is available for EOQ products?", subtitle,
        "Historical PO-line quantities are descriptive. Purchase and sales units may differ; no order-level cost or savings is inferred.",
        "16_eoq_product_review.csv", ncols=2)
    hist = review[review.has_completed_purchase_history.eq(1)]
    n = len(hist)
    a.bar(["Completed PO\nline history", "No completed PO\nline history"], [n, len(review)-n], color=[TEAL, GRAY], width=.6)
    for i, val in enumerate([n, len(review)-n]):
        a.text(i, val+.6, str(val), ha="center", fontweight="bold")
    a.set_ylim(0, len(review)*1.08)
    a.set_title("Eligible products by evidence", loc="left")
    a.set_ylabel("Products")
    grid(a)
    if n:
        x = hist.historical_completed_mean_line_quantity
        y = hist.eoq_integer
        b.scatter(x, y, color=TEAL, s=55, alpha=.8)
        b.set_xscale("log")
        b.set_yscale("log")
        b.set_xlabel("Historical mean ordered PO-line quantity (log)")
        b.set_ylabel("Modeled integer EOQ (log)")
        b.set_title("Descriptive quantity context", loc="left")
        grid(b, "both")
    else:
        b.text(.5, .5, "No matched completed PO history", transform=b.transAxes, ha="center")
        b.set_xticks([])
        b.set_yticks([])
    save(fig, "16_eoq_purchase_history_context.png")


def window_chart(comparison, subtitle):
    matched = comparison[comparison.both_eoq_eligible.eq(1)]
    fig, (a, b) = figure("Does extending the sales window change modeled EOQ?", subtitle,
        "The 12-month window includes June and July 2014. Changes measure coverage sensitivity, not forecast error.",
        "16_eoq_window_sensitivity.csv", ncols=2)
    a.scatter(matched.eoq_integer_10m, matched.eoq_integer_12m, color=TEAL, alpha=.75, s=45)
    lo = min(matched.eoq_integer_10m.min(), matched.eoq_integer_12m.min())*.9
    hi = max(matched.eoq_integer_10m.max(), matched.eoq_integer_12m.max())*1.1
    a.plot([lo, hi], [lo, hi], ls="--", lw=1.5, color=GOLD)
    a.set_xscale("log")
    a.set_yscale("log")
    a.set_xlim(lo, hi)
    a.set_ylim(lo, hi)
    a.set_xlabel("10-month integer EOQ (log)")
    a.set_ylabel("12-month integer EOQ (log)")
    a.set_title("Matched product lot comparison", loc="left")
    grid(a, "both")
    data = matched.eoq_change_12m_minus_10m
    counts = [data.lt(0).sum(), data.eq(0).sum(), data.gt(0).sum()]
    b.bar(["Lower", "Unchanged", "Higher"], counts, color=[TEAL, GRAY, CORAL])
    for i, val in enumerate(counts):
        b.text(i, val+.5, str(val), ha="center")
    b.set_ylim(0, max(counts)*1.15+1)
    b.set_ylabel("Products")
    b.set_title("12-month versus 10-month EOQ", loc="left")
    grid(b)
    save(fig, "16_eoq_window_sensitivity.png")


def main():
    status = read("16_eoq_validation.csv").status
    if not len(status) or not status.eq("PASS").all():
        raise ValueError("Stage 16 validation must pass before plotting.")
    eligibility = read("16_eoq_eligibility.csv")
    review = read("16_eoq_product_review.csv")
    scenarios = read("16_eoq_scenarios.csv")
    base_review = review[review.window.eq(PRIMARY) & review.eoq_eligible.eq(1)]
    order_cost = base_review.assumed_order_cost.iloc[0]
    rate = base_review.assumed_holding_rate.iloc[0]
    base = scenarios[scenarios.window.eq(PRIMARY) & np.isclose(scenarios.assumed_order_cost, order_cost) &
                     np.isclose(scenarios.assumed_holding_rate, rate)]
    subtitle = f"Primary window | {len(base)} products | Assumed ${order_cost:,.0f}/order event, {rate:.0%} annual holding rate"
    summary = read("16_eoq_scenario_summary.csv")
    policies = read("16_eoq_policy_comparison.csv")
    eligibility_chart(eligibility)
    baseline_chart(base, subtitle)
    cost_curves(read("16_eoq_cost_curve.csv"), subtitle)
    sensitivity_chart(summary[summary.window.eq(PRIMARY)])
    policy_chart(policies[policies.window.eq(PRIMARY)], subtitle)
    historical_chart(base_review, subtitle)
    window_chart(read("16_eoq_window_sensitivity.csv"), f"Matched eligible products | Assumed ${order_cost:,.0f}/order event, {rate:.0%} holding rate")


if __name__ == "__main__":
    main()
