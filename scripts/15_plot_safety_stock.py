"""Stage 15: visualize the replenishment scenario reports."""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import PercentFormatter, MaxNLocator

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
FIGURES = ROOT / "assets" / "figures"
PRIMARY = "Coverage check 10 months"
BASE_SCENARIO = "Baseline 14d"
BASE_SERVICE = 0.95
NAVY, TEAL, GOLD, CORAL, GRAY = "#173449", "#147D78", "#D59B38", "#BF594A", "#A5B5C0"
MUTED, GRID = "#687985", "#DEE5E7"
CLASS_COLORS = {"X": TEAL, "Y": GOLD, "Z": CORAL, "No activity": GRAY}
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11, "text.color": NAVY,
    "axes.labelcolor": MUTED, "axes.edgecolor": GRID, "xtick.color": MUTED,
    "ytick.color": NAVY, "axes.titleweight": "bold", "axes.titlesize": 14,
    "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
    "axes.spines.bottom": False, "figure.facecolor": "white", "axes.facecolor": "white",
    "savefig.facecolor": "white", "axes.axisbelow": True,
})


def read(name):
    return pd.read_csv(TABLES / name, encoding="utf-8-sig")


def figure(title, subtitle, foot, source, ncols=1, nrows=1, figsize=(13, 7)):
    fig, axes = plt.subplots(nrows, ncols, figsize=figsize, squeeze=False)
    fig.subplots_adjust(left=.12, right=.95, top=.76, bottom=.22, wspace=.34, hspace=.45)
    fig.text(.055, .96, title, fontsize=22, fontweight="bold", va="top")
    fig.text(.055, .895, subtitle, fontsize=11, color=MUTED, va="top")
    fig.text(.055, .09, foot, fontsize=10, color=MUTED, va="top", wrap=True)
    fig.text(.055, .035, "ADVENTUREWORKS  /  STAGE 15     |     " + source,
             fontsize=9, color=MUTED, va="bottom")
    return fig, axes.ravel()


def save(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    path = FIGURES / name
    fig.savefig(path, dpi=180, bbox_inches="tight", pad_inches=.18)
    plt.close(fig)
    print(f"Saved {name}")


def grid(ax, axis="y"):
    ax.grid(axis=axis, color=GRID, linewidth=.8)
    ax.tick_params(length=0)


def empty(ax, message):
    ax.text(.5, .5, message, transform=ax.transAxes, ha="center", va="center", color=MUTED)
    ax.set_xticks([])
    ax.set_yticks([])


def coverage(profile, activity):
    fig, (a, b) = figure("Do recorded sales support replenishment scenarios?",
        "Primary coverage-check window: Aug 2013–May 2014  |  All 504 products",
        "No recorded sales does not establish zero demand. Eligibility is a screening rule, not forecast validation.",
        "15_daily_demand_profile.csv / 15_activity_coverage.csv", ncols=2, figsize=(14, 7))
    states = ["Scenario eligible", "Sparse history", "No recorded sales"]
    colors = [TEAL, GOLD, GRAY]
    for i, window in enumerate([PRIMARY, "Recent 12 months"]):
        counts = profile[profile.window == window].sales_history_status.value_counts()
        left = 0
        for state, color in zip(states, colors):
            n = int(counts.get(state, 0))
            a.barh(i, n, left=left, color=color, height=.5, label=state if i == 0 else None)
            if n >= 17:
                a.text(left+n/2, i, str(n), ha="center", va="center", color="white", fontweight="bold")
            left += n
    a.set_yticks([0, 1], ["10 months", "12 months"])
    a.invert_yaxis()
    a.set_xlim(0, 504)
    a.set_title("Sales-history eligibility", loc="left")
    a.set_xlabel("Products")
    a.legend(loc="upper center", bbox_to_anchor=(.5, -0.12), frameon=False, fontsize=8, ncol=3)
    grid(a, "x")
    data = activity[activity.window == PRIMARY].set_index("transaction_type").reindex(["S", "P", "W"])
    b.bar(["Sales", "Purchase", "Work order"], data.days_with_any_record, color=[TEAL, GOLD, NAVY])
    b.axhline(data.calendar_days.iloc[0], ls="--", color=GRAY, label="Calendar days")
    for j, v in enumerate(data.days_with_any_record):
        b.text(j, v+3, f"{int(v)}", ha="center")
    b.set_ylim(0, data.calendar_days.iloc[0]*1.12)
    b.set_title("Days with at least one source record", loc="left")
    b.set_ylabel("Calendar days")
    b.legend(loc="upper center", bbox_to_anchor=(.5, -0.12), frameon=False, fontsize=9)
    grid(b)
    save(fig, "15_sales_history_coverage.png")


def variability(profile):
    p = profile[(profile.window == PRIMARY) & profile.total_recorded_sales.gt(0)]
    fig, (a, b) = figure("How variable is daily recorded sales activity?",
        "Positive-sales products  |  Zero-activity calendar days retained",
        "Monthly XYZ is a separate classification. Daily intermittency and CV describe the recorded demand proxy only.",
        "15_daily_demand_profile.csv", ncols=2, figsize=(14, 7))
    for label, c in CLASS_COLORS.items():
        d = p[p.window_sales_xyz.eq(label)]
        a.scatter(d.zero_day_share_pct, d.daily_cv, s=22, color=c, alpha=.72, label=label)
    a.set_xlabel("Zero-activity days (%)")
    a.set_ylabel("Daily coefficient of variation")
    a.set_title("Intermittency and daily variability", loc="left")
    if len(p):
        a.legend(frameon=False, loc="upper left")
    grid(a)
    for label, c in CLASS_COLORS.items():
        d = p[p.window_sales_xyz.eq(label) & p.days_of_recorded_sales_coverage.notna()]
        b.scatter(d.mean_daily_sales, d.days_of_recorded_sales_coverage, s=22, color=c, alpha=.72)
    b.set_xscale("log")
    b.set_yscale("symlog", linthresh=1)
    b.set_ylim(bottom=0)
    b.set_xlabel("Average daily recorded sales (log)")
    b.set_ylabel("Days of recorded sales coverage")
    b.set_title("Recorded stock relative to sales", loc="left")
    grid(b)
    save(fig, "15_daily_sales_variability.png")


def service_levels(scen, summary):
    fig, (a, b) = figure("How does the nominal service level affect stock thresholds?",
        "Primary window  |  Fixed 14-calendar-day baseline assumption",
        "Only eligible sales products are modeled. On-hand stock is not inventory position; nominal service is not achieved service.",
        "15_replenishment_scenarios.csv / 15_scenario_summary.csv", ncols=2, figsize=(14, 7))
    d = summary[(summary.window == PRIMARY) & (summary.lead_scenario == BASE_SCENARIO)].sort_values("nominal_cycle_service_level")
    svc = d.nominal_cycle_service_level.tolist()
    labels = [f"{v:.0%}" for v in svc]
    vals = d.below_calculated_reorder_products.fillna(0)
    a.bar(labels, vals, color=[TEAL, GOLD, CORAL][:len(vals)])
    for i, (n, covered) in enumerate(zip(vals, d.covered_products)):
        a.text(i, n, f"{int(n)}/{int(covered)}", ha="center", va="bottom")
    a.set_ylim(0, max(1, d.covered_products.max())*1.12)
    a.set_title("Known stock below modeled ROP", loc="left")
    a.set_ylabel("Products")
    a.yaxis.set_major_locator(MaxNLocator(integer=True))
    grid(a)
    x = scen[(scen.window == PRIMARY) & (scen.lead_scenario == BASE_SCENARIO)]
    medians = x.groupby("nominal_cycle_service_level").historical_rolling_share_at_or_below_rop.median()
    b.bar(labels, medians.reindex(svc), color=[TEAL, GOLD, CORAL][:len(vals)])
    b.plot(labels, svc, marker="o", color=NAVY, ls="--", label="Nominal service level")
    b.set_ylim(0, 1.06)
    b.yaxis.set_major_formatter(PercentFormatter(1))
    b.set_title("Median in-window share at/below ROP", loc="left")
    b.set_ylabel("Historical rolling-window share")
    b.legend(frameon=False, loc="lower right")
    grid(b)
    save(fig, "15_service_level_sensitivity.png")


def thresholds(scen):
    d = scen[(scen.window == PRIMARY) & (scen.lead_scenario == BASE_SCENARIO) &
             np.isclose(scen.nominal_cycle_service_level, BASE_SERVICE)]
    fig, (a, b) = figure("How do modeled thresholds compare with recorded settings?",
        "Eligible products  |  14-day, nominal 95% baseline scenario",
        "Log1p scales retain zeros. Differences reflect assumptions, not validated parameter corrections or recommended quantities.",
        "15_replenishment_scenarios.csv", ncols=2, figsize=(14, 7))
    for ax, rec, calc, name in [(a, "recorded_safety_stock", "calculated_safety_stock", "Safety stock"),
                                 (b, "recorded_reorder_point", "calculated_reorder_point", "Reorder point")]:
        if d.empty:
            empty(ax, "No eligible baseline products")
            continue
        x, y = np.log1p(d[rec]), np.log1p(d[calc])
        lim = max(x.max(), y.max(), 1)
        ax.plot([0, lim], [0, lim], ls="--", color=GOLD, label="Equal thresholds")
        for group, color in CLASS_COLORS.items():
            m = d.window_sales_xyz.eq(group)
            ax.scatter(x[m], y[m], color=color, s=25, alpha=.75, label=group)
        ax.set_xlim(0, lim*1.06)
        ax.set_ylim(0, lim*1.06)
        ax.set_xlabel("Recorded threshold (log1p units)")
        ax.set_ylabel("Calculated threshold (log1p units)")
        ax.set_title(name, loc="left")
        grid(ax)
    a.legend(frameon=False, loc="upper left", fontsize=9)
    save(fig, "15_recorded_vs_calculated_thresholds.png")


def lead_sensitivity(scen):
    d = scen[(scen.window == PRIMARY) & np.isclose(scen.nominal_cycle_service_level, BASE_SERVICE)]
    fig, (a, b) = figure("How sensitive are scenario flags to fixed lead times?",
        "Primary window  |  Nominal 95% cycle service level",
        "Supplier references are recorded master-data values from observed completed-order pairs, not actual delivery times.",
        "15_replenishment_scenarios.csv", ncols=2, figsize=(14, 7))
    blocks = [
        (a, ["Short hypothetical 7d", BASE_SCENARIO, "Long hypothetical 21d"],
         ["7 days", "14 days", "21 days"], "Common fixed-day scenarios"),
        (b, ["Reference minimum", "Reference median rounded up", "Reference maximum"],
         ["Min", "Median*", "Max"], "Purchased products with references"),
    ]
    for ax, options, labels, title in blocks:
        sub = d[d.lead_scenario.isin(options) & d.has_inventory_record.eq(1)]
        groups = [set(sub[sub.lead_scenario.eq(k)].product_id) for k in options]
        matched = set.intersection(*groups)
        sub = sub[sub.product_id.isin(matched)]
        if not matched:
            ax.set_title(title, loc="left")
            empty(ax, "No matched covered products")
            continue
        counts = sub.groupby("lead_scenario").below_calculated_reorder_point.sum().reindex(options)
        rates = counts / len(matched)
        ax.bar(labels, rates, color=[TEAL, GOLD, CORAL])
        for j, (n, v) in enumerate(zip(counts, rates)):
            ax.text(j, v+.02, f"{int(n)}/{len(matched)}", ha="center")
        ax.set_title(title, loc="left")
        ax.set_ylim(0, 1.12)
        ax.yaxis.set_major_formatter(PercentFormatter(1))
        ax.set_ylabel("Share of matched covered products below ROP")
        grid(ax)
    b.set_xlabel("*Median reference rounded up to a whole day")
    save(fig, "15_lead_time_sensitivity.png")


def window_sensitivity(comparison):
    c = comparison[comparison.both_scenario_eligible.eq(1)].copy()
    fig, (a, b) = figure("Does the choice of activity window change modeled ROP?",
        "Same products eligible in both windows  |  14-day, nominal 95% scenario",
        "The 12-month window includes June and July 2014; differences are coverage sensitivity, not forecast error.",
        "15_window_sensitivity.csv", ncols=2, figsize=(14, 7))
    if c.empty:
        empty(a, "No jointly eligible products")
        empty(b, "No jointly eligible products")
    else:
        x = np.log1p(c.calculated_reorder_point_10m)
        y = np.log1p(c.calculated_reorder_point_12m)
        lim = max(x.max(), y.max(), 1)
        a.plot([0, lim], [0, lim], color=GOLD, ls="--")
        a.scatter(x, y, color=TEAL, alpha=.7, s=23)
        a.set(xlim=(0, lim*1.06), ylim=(0, lim*1.06),
              xlabel="10-month ROP (log1p units)", ylabel="12-month ROP (log1p units)")
        a.set_title("Matched threshold comparison", loc="left")
        grid(a)
        delta = c.rop_change_12m_minus_10m
        counts = [delta.lt(0).sum(), delta.eq(0).sum(), delta.gt(0).sum()]
        b.bar(["Lower", "Unchanged", "Higher"], counts, color=[TEAL, GRAY, CORAL])
        for j, n in enumerate(counts):
            b.text(j, n, str(n), ha="center", va="bottom")
        b.set_ylim(0, len(c)*1.12)
        b.set_title("12-month scenario vs. 10-month scenario", loc="left")
        b.set_ylabel("Products")
        grid(b)
    save(fig, "15_window_sensitivity.png")


def abc_review(review):
    fig, (a, b) = figure("Which inventory groups need closer policy review?",
        "All 504 products  |  10-month sales XYZ and nominal 95%, 14-day baseline",
        "Scenario eligibility, missing stock and threshold flags are separate; ABC reflects estimated stock value.",
        "15_stock_threshold_review.csv", ncols=2, figsize=(15, 7.5))
    groups = ["A", "B", "C", "Zero standard cost", "Zero stock", "No inventory record"]
    states = ["Scenario eligible", "Sparse history", "No recorded sales"]
    counts = pd.crosstab(review.inventory_class, review.sales_history_status).reindex(
        index=groups, columns=states, fill_value=0)
    values = counts.to_numpy()
    im = a.imshow(values, cmap="Blues", aspect="auto", vmin=0)
    a.set_xticks(range(len(states)), ["Eligible", "Sparse", "No sales"], rotation=15, ha="right")
    a.set_yticks(range(len(groups)), groups)
    a.set_title("Evidence coverage by inventory group", loc="left")
    for i in range(len(groups)):
        for j in range(len(states)):
            v = values[i, j]
            a.text(j, i, str(v), ha="center", va="center", color="white" if v > values.max()*.55 else NAVY)
    d = review[review.has_inventory_record.eq(1) & review.scenario_eligible.eq(1)]
    cross = d[d.inventory_class.isin(["A","B","C"]) & d.window_sales_xyz.isin(["X","Y","Z"])].copy()
    all_counts = cross.groupby(["inventory_class","window_sales_xyz"]).size()
    low_counts = cross.groupby(["inventory_class","window_sales_xyz"]).below_calculated_reorder_point.sum(min_count=1)
    mat = np.full((3, 3), np.nan)
    for i, g in enumerate(["A", "B", "C"]):
        for j, x in enumerate(["X", "Y", "Z"]):
            n = int(all_counts.get((g, x), 0))
            if n:
                mat[i, j] = low_counts.get((g, x), 0)/n
    b.imshow(np.ma.masked_invalid(mat), cmap="OrRd", vmin=0, vmax=1, aspect="auto")
    b.set_xticks(range(3), ["X", "Y", "Z"])
    b.set_yticks(range(3), ["A", "B", "C"])
    b.set_title("Known stock below scenario ROP", loc="left")
    for i, g in enumerate(["A", "B", "C"]):
        for j, x in enumerate(["X", "Y", "Z"]):
            n = int(all_counts.get((g, x), 0))
            val = int(low_counts.get((g, x), 0)) if n else 0
            b.text(j, i, f"{val}/{n}" if n else "—", ha="center", va="center",
                   color="white" if n and mat[i, j]>.65 else NAVY)
    save(fig, "15_abc_xyz_stock_review.png")


def main():
    status = read("15_validation.csv").status
    if status.empty or not status.eq("PASS").all():
        raise RuntimeError("Stage 15 checks failed; inspect 15_validation.csv before plotting.")
    p = read("15_daily_demand_profile.csv")
    s = read("15_replenishment_scenarios.csv")
    coverage(p, read("15_activity_coverage.csv"))
    variability(p)
    service_levels(s, read("15_scenario_summary.csv"))
    thresholds(s)
    lead_sensitivity(s)
    window_sensitivity(read("15_window_sensitivity.csv"))
    abc_review(read("15_stock_threshold_review.csv"))


if __name__ == "__main__":
    main()
