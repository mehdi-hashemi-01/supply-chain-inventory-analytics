from pathlib import Path
from textwrap import fill
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import MaxNLocator, PercentFormatter


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports" / "tables"
FIGURES = ROOT / "assets" / "figures"
FIGURES.mkdir(parents=True, exist_ok=True)

summary = pd.read_csv(REPORTS / "11_lead_time_summary.csv")
distribution = pd.read_csv(REPORTS / "11_lead_time_distribution.csv")
suppliers = pd.read_csv(REPORTS / "11_supplier_lead_time.csv")
pairs = pd.read_csv(REPORTS / "11_supplier_product_lead_time.csv")
monthly = pd.read_csv(REPORTS / "11_monthly_lead_time.csv", parse_dates=["month"])
exceptions = pd.read_csv(REPORTS / "11_lead_time_exceptions.csv")

navy = "#17334A"
teal = "#147D78"
gold = "#D49B37"
coral = "#C65B4B"
muted = "#5E7180"
light = "#A5B6C2"
grid = "#DDE6EB"

ALL = "All statuses"
COMPLETE = "Completed orders"
SHIP = "estimated_ship_days"
DUE = "planned_due_days"
GAP = "planned_reference_gap_days"
TRANSIT = "scheduled_ship_to_due_days"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11,
    "text.color": navy, "axes.labelcolor": muted,
    "xtick.color": muted, "ytick.color": navy,
})


def heading(fig, title, subtitle):
    fig.text(0.055, 0.94, title, fontsize=22, fontweight="bold")
    fig.text(0.055, 0.895, subtitle, fontsize=11, color=muted)


def save(fig, filename, source):
    fig.text(0.055, 0.035, f"ADVENTUREWORKS  /  STAGE 11     |     {source}",
             fontsize=9, color=muted)
    fig.savefig(FIGURES / filename, dpi=200, facecolor="white")
    plt.close(fig)
    print(f"Saved {filename}")


def style(ax, horizontal=False):
    ax.set_axisbelow(True)
    (ax.xaxis if horizontal else ax.yaxis).grid(True, color=grid, linewidth=0.8)
    ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
    ax.tick_params(axis="both", length=0, pad=6)


def no_data(ax, label):
    ax.set_axis_off()
    ax.text(0.5, 0.5, label, ha="center", va="center", transform=ax.transAxes,
            color=muted, fontsize=11)


# 1. Compare exact-day distributions, with distinct denominators.
fig, axes = plt.subplots(1, 3, figsize=(16, 6.4), facecolor="white")
heading(fig, "What timing is recorded in purchase orders?",
        "Calendar-day intervals | Estimated shipment and expected receipt, not actual delivery")
fig.subplots_adjust(left=0.075, right=0.96, top=0.75, bottom=0.24, wspace=0.34)
for ax, metric, title in zip(axes, [SHIP, DUE, TRANSIT],
                             ["Order to estimated shipment", "Order to expected receipt",
                              "Estimated shipment to due date"]):
    data = distribution[distribution.metric.eq(metric) & distribution.scope.isin([ALL, COMPLETE])]
    if data.empty:
        no_data(ax, "No valid observations")
        ax.set_title(title, fontsize=12, fontweight="bold")
        continue
    for scope, color, offset in [(ALL, navy, -0.19), (COMPLETE, teal, 0.19)]:
        part = data[data.scope.eq(scope)]
        ax.bar(part.days + offset, part.share_pct, width=0.37, color=color, label=scope)
    if metric == TRANSIT:
        ax.axvline(0, color=muted, lw=1, ls="--")
    ax.set_title(title, fontsize=12, fontweight="bold", loc="left")
    ax.set_xlabel("Calendar days")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=5))
    ax.yaxis.set_major_formatter(PercentFormatter(100))
    ax.set_ylim(0, 105)
    style(ax)
axes[0].set_ylabel("Share of valid observations")
handles, labels = axes[0].get_legend_handles_labels()
if handles:
    fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, 0.11), ncol=2, frameon=False)
fig.text(0.055, 0.085, "Order-to-ship uses one observation per order; the other intervals use one per valid purchase line.",
         fontsize=10, color=muted)
save(fig, "11_interval_distributions.png", "11_lead_time_distribution.csv")


# 2. Compare median and upper-tail intervals for major suppliers.
fig, axes = plt.subplots(1, 2, figsize=(16, 7.8), facecolor="white")
heading(fig, "How do major suppliers differ in planned timing?",
        "Completed orders | Highest-value suppliers with at least 10 valid observations for both intervals")
fig.subplots_adjust(left=0.25, right=0.95, top=0.78, bottom=0.18, wspace=0.52)
complete = suppliers[suppliers.scope.eq(COMPLETE)]
ship = complete[complete.metric.eq(SHIP) & complete.volume_eligible.eq(1)]
due = complete[complete.metric.eq(DUE) & complete.volume_eligible.eq(1)]
eligible = ship[ship.vendor_id.isin(due.vendor_id)].sort_values(
    ["ordered_line_value", "vendor_id"], ascending=[False, True]).head(10)
for ax, source, title in [(axes[0], ship, "Order to estimated shipment"),
                          (axes[1], due, "Order to expected receipt")]:
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold")
    if eligible.empty:
        no_data(ax, "No suppliers meet the volume rule")
        continue
    part = source.set_index("vendor_id").loc[eligible.vendor_id]
    y = np.arange(len(part))
    ax.hlines(y, part.median_days, part.p90_days, color=light, linewidth=3)
    ax.scatter(part.median_days, y, color=teal, label="Median", s=63, zorder=3)
    ax.scatter(part.p90_days, y, marker="D", color=gold, label="P90", s=43, zorder=4)
    for i, (med, p90) in enumerate(zip(part.median_days, part.p90_days)):
        ax.annotate(f"{med:g}", (med, i), xytext=(0, 8), textcoords="offset points",
                    fontsize=9, ha="center", color=teal)
        if p90 != med:
            ax.annotate(f"{p90:g}", (p90, i), xytext=(0, -13), textcoords="offset points",
                        fontsize=9, ha="center", color="#A66D1A")
    ax.set_yticks(y, [fill(v, 28) for v in part.vendor_name] if ax is axes[0] else [""] * len(y))
    ax.set_xlim(0, max(1, part.p90_days.max()) * 1.2 + 1)
    ax.set_ylim(len(y)-0.4, -0.7)
    ax.set_xlabel("Calendar days")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=5))
    style(ax, horizontal=True)
handles, labels = axes[0].get_legend_handles_labels()
if handles:
    fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, 0.09), ncol=2, frameon=False)
fig.text(0.055, 0.075, "P90 is the 90th percentile; these differences do not measure actual supplier delays.",
         fontsize=10, color=muted)
save(fig, "11_supplier_timing.png", "11_supplier_lead_time.csv")


# 3. Compare planned receipt intervals against the recorded pair reference.
fig, axes = plt.subplots(1, 2, figsize=(14.5, 7.5), facecolor="white")
heading(fig, "Are planned receipt dates aligned with lead-time references?",
        "Completed orders | Same supplier-product pair | Reference values are master-data attributes")
fig.subplots_adjust(left=0.10, right=0.95, top=0.77, bottom=0.21, wspace=0.33)
data = pairs[pairs.scope.eq(COMPLETE)].dropna(subset=["reference_lead_days", "median_planned_days"])
ax = axes[0]
if data.empty:
    no_data(ax, "No valid pair comparisons")
else:
    # Bubble area represents the number of comparable purchase lines.
    for eligible, color, label in [(0, light, "Fewer than 10 valid lines"), (1, teal, "10+ valid lines")]:
        group = data[data.gap_volume_eligible.eq(eligible)]
        ax.scatter(group.reference_lead_days, group.median_planned_days,
                   s=20 + 15 * np.sqrt(group.valid_gap_lines), color=color,
                   alpha=0.68, edgecolors="white", linewidths=0.5, label=label)
    limit = max(data.reference_lead_days.max(), data.median_planned_days.max()) * 1.12 + 1
    ax.plot([0, limit], [0, limit], color=gold, ls="--", lw=1.5, label="Equal intervals")
    ax.set(xlim=(0, limit), ylim=(0, limit), xlabel="Reference average lead time (days)",
           ylabel="Median planned receipt interval (days)")
    ax.legend(loc="upper left", frameon=False, fontsize=9)
    style(ax)
ax.set_title("Observed supplier-product pairs", loc="left", fontsize=13, fontweight="bold")
ax = axes[1]
gap = distribution[distribution.scope.eq(COMPLETE) & distribution.metric.eq(GAP)]
if gap.empty:
    no_data(ax, "No valid line-level reference gaps")
else:
    ax.bar(gap.days, gap.share_pct, width=0.75,
           color=[coral if day < 0 else gold if day == 0 else teal for day in gap.days])
    ax.axvline(0, ls="--", lw=1.3, color=muted)
    ax.set_xlabel("Planned receipt interval minus reference (days)")
    ax.set_ylabel("Share of valid purchase lines")
    ax.yaxis.set_major_formatter(PercentFormatter(100))
    ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=6))
    style(ax)
ax.set_title("Signed gap distribution", loc="left", fontsize=13, fontweight="bold")
fig.text(0.055, 0.11, "Coral = shorter than reference | Gold = equal | Teal = longer. A shorter plan is not evidence of late delivery.",
         fontsize=10, color=muted)
fig.text(0.055, 0.08, "Reference values are counted once per observed pair; the gap distribution is weighted by purchase-line frequency.",
         fontsize=10, color=muted)
save(fig, "11_reference_lead_time.png", "11_supplier_product_lead_time.csv / 11_lead_time_distribution.csv")


# 4. Track time intervals over order cohorts, including empty months.
fig, axes = plt.subplots(2, 1, figsize=(13.5, 8.0), sharex=True, facecolor="white")
heading(fig, "How did planned timing vary across order cohorts?",
        "Order-date cohorts | Gold shading marks partial boundary months")
fig.subplots_adjust(left=0.11, right=0.95, top=0.79, bottom=0.20, hspace=0.38)
for ax, metric, title in [(axes[0], SHIP, "Order to estimated shipment (order grain)"),
                          (axes[1], DUE, "Order to expected receipt (line grain)")]:
    for scope, color in [(ALL, navy), (COMPLETE, teal)]:
        part = monthly[monthly.scope.eq(scope) & monthly.metric.eq(metric)].sort_values("month")
        ax.plot(part.month, part.median_days, color=color, lw=1.8, marker="o", ms=3, label=scope + " median")
        if scope == COMPLETE:
            ax.plot(part.month, part.p90_days, color=gold, lw=1.8, ls="--", label="Completed orders P90")
    boundary = monthly[monthly.scope.eq(ALL) & monthly.metric.eq(metric) &
                       ~monthly.full_calendar_month.astype(str).str.lower().eq("true")]
    for month in boundary.month:
        ax.axvspan(month, month + pd.offsets.MonthBegin(1), color=gold, alpha=0.13)
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold")
    ax.set_ylabel("Days")
    ax.set_ylim(bottom=0)
    style(ax)
axes[1].xaxis.set_major_locator(mdates.MonthLocator(interval=6))
axes[1].xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
plt.setp(axes[1].get_xticklabels(), rotation=25, ha="right")
handles, labels = axes[0].get_legend_handles_labels()
fig.legend(handles, labels, loc="lower center", bbox_to_anchor=(0.5, 0.09), ncol=3, frameon=False)
fig.text(0.055, 0.075, "No valid observations remain gaps. Months reflect order dates rather than actual receipt dates.",
         fontsize=10, color=muted)
save(fig, "11_monthly_timing.png", "11_monthly_lead_time.csv")


# 5. Show the data issues without mixing order and line denominators.
fig, axes = plt.subplots(1, 2, figsize=(15, 6.6), facecolor="white")
heading(fig, "Which scheduling records require review?",
        "All recorded statuses | Counts shown at their native grain | A record may carry multiple flags")
fig.subplots_adjust(left=0.26, right=0.95, top=0.75, bottom=0.20, wspace=0.95)
for ax, grain, title, rules in [
    (axes[0], "order", "Order-level issues", [
        "Missing estimated shipment date", "Estimated shipment before order"]),
    (axes[1], "line", "Line-level issues", [
        "Missing expected receipt date", "Expected receipt before order",
        "Expected receipt before estimated shipment", "Missing or invalid lead-time reference"]),
]:
    values = exceptions[exceptions.grain.eq(grain)].issue.value_counts().reindex(rules, fill_value=0)
    y = np.arange(len(rules))
    ax.set_title(title, loc="left", fontsize=13, fontweight="bold")
    bars = ax.barh(y, values, height=0.58, color=coral)
    ax.bar_label(bars, labels=[f"{n:,}" for n in values], padding=5, fontsize=11)
    ax.set_yticks(y, [fill(label, 27) for label in rules])
    ax.set_xlim(0, max(1, values.max()) * 1.35)
    ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=4))
    ax.invert_yaxis()
    style(ax, horizontal=True)
fig.text(0.055, 0.085, "Negative shipment-to-due intervals flag inconsistent scheduled dates; invalid order-to-date intervals are excluded.",
         fontsize=10, color=muted)
save(fig, "11_scheduling_exceptions.png", "11_lead_time_exceptions.csv")

print("Lead-time charts completed.")
