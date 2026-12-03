from pathlib import Path
import calendar
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter, PercentFormatter
from matplotlib.patches import Patch


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports" / "tables"
FIGURES = ROOT / "assets" / "figures"
FIGURES.mkdir(parents=True, exist_ok=True)

monthly = pd.read_csv(REPORTS / "07_monthly_procurement.csv", parse_dates=["month"])
yearly = pd.read_csv(REPORTS / "07_yearly_procurement.csv")
comparable = pd.read_csv(REPORTS / "07_comparable_years.csv")
season = pd.read_csv(REPORTS / "07_monthly_seasonality.csv")
extremes = pd.read_csv(REPORTS / "07_peak_low_months.csv")

all_months = monthly[monthly["scope"] == "All statuses"].sort_values("month")
complete = monthly[monthly["scope"] == "Completed orders"].sort_values("month")
all_years = yearly[yearly["scope"] == "All statuses"].sort_values("year")
complete_years = yearly[yearly["scope"] == "Completed orders"].sort_values("year")

navy = "#17334A"
teal = "#147D78"
coral = "#C65B4B"
gold = "#D49B37"
muted = "#5E7180"
grid = "#DDE6EB"
pale = "#F2F6F8"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 11,
    "text.color": navy, "axes.labelcolor": muted,
    "xtick.color": muted, "ytick.color": navy,
})


def heading(fig, title, subtitle):
    fig.text(0.055, 0.94, title, fontsize=22, fontweight="bold")
    fig.text(0.055, 0.895, subtitle, fontsize=11, color=muted)


def save(fig, filename, source):
    fig.text(0.055, 0.035, f"ADVENTUREWORKS  /  STAGE 07     |     {source}",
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
        return f"${value / 1e6:,.1f}M"
    if abs(value) >= 1e3:
        return f"${value / 1e3:,.0f}k"
    return f"${value:,.0f}"


def no_data(ax, message):
    ax.set_axis_off()
    ax.text(0.5, 0.5, message, ha="center", va="center",
            transform=ax.transAxes, fontsize=13, color=muted)


def date_axis(ax):
    ax.xaxis.set_major_locator(mdates.AutoDateLocator(minticks=4, maxticks=9))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.tick_params(axis="x", labelrotation=25)


# Monthly values and order counts, with the shared observation window.
fig, axes = plt.subplots(2, 1, figsize=(13, 8), sharex=True, facecolor="white")
heading(fig, "Procurement activity over time",
        "Order-date cohorts  |  Gold shading identifies incomplete boundary months")
fig.subplots_adjust(left=0.12, right=0.95, top=0.79, bottom=0.23, hspace=0.32)
for ax, field, title in [
    (axes[0], "ordered_line_value", "Ordered line value"),
    (axes[1], "order_count", "Purchase order count"),
]:
    ax.plot(all_months["month"], all_months[field], color=navy, lw=1.6,
            alpha=0.75, label="All statuses")
    ax.plot(complete["month"], complete[field], color=teal, lw=2,
            marker="o", markersize=3, label="Completed orders")
    for date in all_months.loc[~all_months["full_calendar_month"], "month"]:
        ax.axvspan(date, date + pd.offsets.MonthBegin(1), color=gold, alpha=0.19)
    ax.set_title(title, fontsize=13, fontweight="bold", loc="left")
    ax.set_ylim(bottom=0)
    style(ax)
axes[0].plot(complete["month"], complete["rolling_3_month_line_value"],
             color=gold, linewidth=2.2, linestyle="--", label="3-month average (complete)")
axes[0].yaxis.set_major_formatter(FuncFormatter(usd))
date_axis(axes[1])
fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center",
           bbox_to_anchor=(0.5, 0.09), ncol=3, frameon=False, fontsize=10)
save(fig, "07_monthly_procurement_trends.png", "07_monthly_procurement.csv")

# Show annual totals separately from equal-calendar-month comparisons.
fig, axes = plt.subplots(1, 2, figsize=(13.5, 6.7), facecolor="white")
heading(fig, "Annual totals need comparable coverage",
        "Recorded order subtotals  |  Hatched bars mark incomplete calendar years")
fig.subplots_adjust(left=0.10, right=0.96, top=0.76, bottom=0.20, wspace=0.32)
x = np.arange(len(all_years))
for offset, subset, color, label in [
    (-0.19, all_years, navy, "All statuses"),
    (0.19, complete_years, teal, "Completed orders"),
]:
    bars = axes[0].bar(x + offset, subset["ordered_line_value"] / 1e6,
                       width=0.35, color=color, label=label)
    for bar, full in zip(bars, subset["full_calendar_year"]):
        if not full:
            bar.set_hatch("///")
            bar.set_edgecolor("#FFFFFF")
axes[0].set_title("Recorded annual totals", loc="left", fontweight="bold", fontsize=13)
axes[0].set_xticks(x, all_years["year"])
axes[0].set_ylabel("USD millions")
style(axes[0])

if comparable.empty:
    no_data(axes[1], "No common full calendar months")
else:
    comp = comparable[comparable["scope"] == "Completed orders"].sort_values("year")
    all_comp = comparable[comparable["scope"] == "All statuses"].sort_values("year")
    x = np.arange(len(comp))
    axes[1].bar(x - 0.19, all_comp["ordered_line_value"] / 1e6, width=0.35, color=navy)
    bars = axes[1].bar(x + 0.19, comp["ordered_line_value"] / 1e6, width=0.35, color=teal)
    axes[1].bar_label(bars, labels=[f"{value:.2f}" for value in comp["ordered_line_value"] / 1e6],
                      padding=4, fontsize=9, color=teal)
    month_list = [calendar.month_abbr[int(m)] for m in str(comp.iloc[0]["comparable_months"]).split("|")]
    label = month_list[0] if len(month_list) == 1 else f"{month_list[0]}–{month_list[-1]}"
    axes[1].set_title(f"Matched calendar months: {label}", loc="left", fontweight="bold", fontsize=13)
    # Keep labels above bars inside the axes.
    axes[1].set_ylim(0, max(1, all_comp["ordered_line_value"].max() / 1e6 * 1.15))
    axes[1].set_xticks(x, comp["year"])
    axes[1].set_ylabel("USD millions")
    style(axes[1])
fig.legend(handles=[Patch(color=navy, label="All statuses"),
                    Patch(color=teal, label="Completed orders")],
           loc="lower center", bbox_to_anchor=(0.5, 0.10), ncol=2, frameon=False)
save(fig, "07_yearly_procurement_comparison.png", "07_yearly_procurement.csv / 07_comparable_years.csv")

# Leave growth undefined for partial months and an empty or zero baseline.
fig, axes = plt.subplots(2, 1, figsize=(13, 7.8), sharex=True, facecolor="white")
growth_cols = ["mom_ordered_line_value_pct", "yoy_ordered_line_value_pct"]
use_symlog = complete[growth_cols].abs().max().max() > 500
scale_note = "  |  Symmetric log scale outside ±100%" if use_symlog else ""
heading(fig, "How quickly is purchasing changing?",
        "Completed orders  |  Gaps indicate unavailable growth rates" + scale_note)
fig.subplots_adjust(left=0.12, right=0.95, top=0.79, bottom=0.19, hspace=0.38)
for ax, field, title in [
    (axes[0], "mom_ordered_line_value_pct", "Month-over-month change"),
    (axes[1], "yoy_ordered_line_value_pct", "Year-over-year change"),
]:
    valid = complete.dropna(subset=[field])
    if not valid.empty:
        values = valid[field]
        ax.bar(valid["month"], values, width=21, color=np.where(values >= 0, teal, coral))
    else:
        ax.text(0.5, 0.5, "No comparable periods", transform=ax.transAxes,
                ha="center", va="center", fontsize=12, color=muted)
    ax.axhline(0, color=muted, linewidth=0.8)
    ax.set_title(title, fontsize=13, fontweight="bold", loc="left")
    if use_symlog and not valid.empty:
        # Keep ordinary percentage changes visible alongside very large growth rates.
        ax.set_yscale("symlog", linthresh=100)
        ticks = [-100, 0, 100] + [n for n in [300, 1000, 3000, 10000, 30000]
                                  if n <= max(100, values.max()) * 1.15]
        ax.set_yticks(ticks)
    ax.yaxis.set_major_formatter(PercentFormatter(100, decimals=0))
    style(ax)
axes[1].set_xlim(all_months["month"].min() - pd.Timedelta(days=15),
                 all_months["month"].max() + pd.Timedelta(days=25))
date_axis(axes[1])
fig.text(0.12, 0.085, "Positive change", color=teal, fontsize=10)
fig.text(0.28, 0.085, "Negative change", color=coral, fontsize=10)
save(fig, "07_procurement_growth.png", "07_monthly_procurement.csv")

# Equal year coverage for each calendar month.
fig, ax = plt.subplots(figsize=(12, 6), facecolor="white")
heading(fig, "Calendar-month purchasing profile",
        "Completed orders  |  Average across full calendar years only")
fig.subplots_adjust(left=0.12, right=0.94, top=0.76, bottom=0.22)
season_complete = season[season["scope"] == "Completed orders"].sort_values("month_number")
if season_complete["full_year_count"].max() == 0:
    no_data(ax, "No full calendar year is available")
else:
    values = season_complete["average_monthly_line_value"]
    bars = ax.bar(season_complete["month_number"], values, color=teal, width=0.65)
    bars[values.to_numpy().argmax()].set_color(gold)
    ax.set_xticks(range(1, 13), calendar.month_abbr[1:])
    ax.yaxis.set_major_formatter(FuncFormatter(usd))
    ax.set_ylabel("Average ordered line value")
    ax.axhline(values.mean(), color=navy, linestyle="--", lw=1.2)
    style(ax)
    years_used = str(season_complete.iloc[0]["years_used"]).replace("|", ", ")
    fig.text(0.12, 0.13, f"Years used: {years_used}   |   Dashed line: mean across calendar months",
             fontsize=10, color=muted)
    fig.text(0.12, 0.09, "Descriptive profile; a short history is not proof of recurring seasonality.",
             fontsize=10, color=muted)
save(fig, "07_procurement_seasonality.png", "07_monthly_seasonality.csv")

# Rank only months with complete calendar windows.
fig, axes = plt.subplots(1, 2, figsize=(13, 6), facecolor="white")
heading(fig, "Highest and lowest purchasing months",
        "Completed orders  |  Incomplete boundary months are excluded")
fig.subplots_adjust(left=0.13, right=0.91, top=0.75, bottom=0.17, wspace=0.45)
for ax, group, color in [(axes[0], "Highest", teal), (axes[1], "Lowest", coral)]:
    data = extremes[(extremes["scope"] == "Completed orders") &
                    (extremes["group"] == group)].sort_values("rank")
    if data.empty:
        no_data(ax, "No full months")
        continue
    labels = pd.to_datetime(data["month"]).dt.strftime("%b %Y")
    values = data["ordered_line_value"]
    bars = ax.barh(labels, values, height=0.55, color=color)
    ax.bar_label(bars, labels=[usd(value) for value in values], padding=5, fontsize=10)
    ax.set_xlim(0, max(1, values.max() * 1.28))
    ax.set_title(f"{group} recorded values", loc="left", fontweight="bold", fontsize=13)
    ax.xaxis.set_major_formatter(FuncFormatter(usd))
    style(ax, horizontal=True)
    if values.max() == 0:
        ax.set_xticks([0])
        ax.text(0.53, 0.5, "Tied at zero recorded value", transform=ax.transAxes,
                ha="center", va="center", color=muted, fontsize=11)
    ax.invert_yaxis()
save(fig, "07_peak_low_months.png", "07_peak_low_months.csv")

print("Procurement trend charts completed.")
