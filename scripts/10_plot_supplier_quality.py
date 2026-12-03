from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.ticker import FuncFormatter, MaxNLocator, PercentFormatter


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports" / "tables"
FIGURES = ROOT / "assets" / "figures"
FIGURES.mkdir(parents=True, exist_ok=True)

summary = pd.read_csv(REPORTS / "10_quality_summary.csv").set_index("scope")
suppliers = pd.read_csv(REPORTS / "10_supplier_quality.csv")
products = pd.read_csv(REPORTS / "10_product_quality.csv")
pairs = pd.read_csv(REPORTS / "10_supplier_product_quality.csv")
monthly = pd.read_csv(REPORTS / "10_monthly_quality.csv", parse_dates=["month"])
concentration = pd.read_csv(REPORTS / "10_rejection_concentration.csv")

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
    fig.text(0.055, 0.035, f"ADVENTUREWORKS  /  STAGE 10     |     {source}",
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
        return f"${value / 1e3:,.1f}k"
    return f"${value:,.0f}"


def qty(value, position=None):
    return f"{value:,.0f}"


def name(value, limit=32):
    value = str(value)
    return value if len(value) <= limit else value[:limit - 1] + "…"


def no_data(ax, message):
    ax.set_axis_off()
    ax.text(0.5, 0.5, message, transform=ax.transAxes,
            ha="center", va="center", fontsize=12, color=muted)


def bar_panel(ax, data, field, labels, formatter, color):
    if data.empty:
        no_data(ax, "No positive values to rank")
        return
    y = np.arange(len(data))
    values = data[field].to_numpy(dtype=float)
    bars = ax.barh(y, values, height=0.62, color=color)
    ax.bar_label(bars, labels=[formatter(v) for v in values], padding=5, fontsize=10)
    ax.set_yticks(y, labels)
    ax.set_xlim(0, max(1, values.max()) * 1.30)
    ax.xaxis.set_major_locator(MaxNLocator(nbins=4))
    ax.xaxis.set_major_formatter(FuncFormatter(formatter))
    ax.invert_yaxis()
    style(ax, horizontal=True)


# 1. Compare quantity and estimated value across disjoint order statuses.
fig, ax = plt.subplots(figsize=(12.5, 6.6), facecolor="white")
heading(fig, "Order status changes the observed rejection picture",
        "Share of all recorded rejected quantities and estimated rejected value")
fig.subplots_adjust(left=0.20, right=0.94, top=0.76, bottom=0.20)
status = summary.loc[["Completed orders", "Rejected", "Pending", "Approved"]]
y = np.arange(len(status))
for field, offset, color, label in [
    ("share_of_all_rejected_quantity_pct", -0.18, navy, "Share of rejected quantity"),
    ("share_of_all_rejected_value_pct", 0.18, gold, "Share of estimated rejected value"),
]:
    values = status[field].fillna(0)
    bars = ax.barh(y + offset, values, height=0.31, color=color, label=label)
    ax.bar_label(bars, labels=[f"{v:.2f}%" if pd.notna(v) else "n/a" for v in status[field]],
                 fontsize=10, padding=4)
ax.set_yticks(y, ["Complete", "Rejected", "Pending", "Approved"])
ax.invert_yaxis()
ax.set_xlim(0, 115)
ax.set_xticks(np.arange(0, 101, 20))
ax.xaxis.set_major_formatter(PercentFormatter(100))
style(ax, horizontal=True)
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=2, frameon=False)
fig.text(0.055, 0.08, "Estimated value uses the recorded line unit price; it is not a confirmed financial loss.",
         fontsize=10, color=muted)
save(fig, "10_rejection_by_status.png", "10_quality_summary.csv")


# 2 and 3. Compare rankings by rejected units and estimated rejected value.
for frame, label_field, title, filename, source in [
    (suppliers, "vendor_name", "Which suppliers account for the most rejected material?",
     "10_supplier_rejection_ranking.png", "10_supplier_quality.csv"),
    (products, "product_name", "Which products account for the most rejected material?",
     "10_product_rejection_ranking.png", "10_product_quality.csv"),
]:
    data = frame[frame["scope"].eq("Completed orders")]
    fig, axes = plt.subplots(1, 2, figsize=(16, 7.7), facecolor="white")
    heading(fig, title, "Completed orders  |  Quantity and estimated financial value are different ranking criteria")
    fig.subplots_adjust(left=0.24, right=0.95, top=0.78, bottom=0.17, wspace=0.93)
    for ax, field, rank, panel_title, formatter, color in [
        (axes[0], "rejected_quantity", "rejected_quantity_rank", "Top 8 by rejected quantity", qty, navy),
        (axes[1], "estimated_rejected_value", "rejected_value_rank", "Top 8 by estimated rejected value", usd, coral),
    ]:
        top = data[data[rank].notna()].sort_values(rank).head(8)
        ax.set_title(panel_title, loc="left", fontsize=13, fontweight="bold")
        bar_panel(ax, top, field, [name(v, 28) for v in top[label_field]], formatter, color)
    fig.text(0.055, 0.09, "Raw recorded quantities may mix units of measure. Rejected value is a line-price estimate.",
             fontsize=10, color=muted)
    save(fig, filename, source)


# 4. Compare the highest-value pairs and same-product peer differences.
complete_pairs = pairs[pairs["scope"].eq("Completed orders")].copy()
fig, axes = plt.subplots(1, 2, figsize=(17, 7.8), facecolor="white")
heading(fig, "Quality priorities at the supplier–product level",
        "Completed orders  |  Estimated rejected value and same-product peer comparison")
fig.subplots_adjust(left=0.24, right=0.95, top=0.77, bottom=0.20, wspace=0.90)
top = complete_pairs[complete_pairs["rejected_value_rank"].notna()].sort_values("rejected_value_rank").head(7)
axes[0].set_title("Highest estimated rejected value", loc="left", fontsize=13, fontweight="bold")
labels = [f"{name(v, 25)}\n{name(p, 26)}" for v, p in zip(top["vendor_name"], top["product_name"])]
bar_panel(axes[0], top, "estimated_rejected_value", labels, usd, coral)
flagged = complete_pairs[complete_pairs["above_peer_rejection_rate"].eq(1)].sort_values(
    "rejection_rate_gap_pp", ascending=False).head(7)
axes[1].set_title("Largest positive peer gaps", loc="left", fontsize=13, fontweight="bold")
labels = [f"{name(v, 25)}\n{name(p, 26)}" for v, p in zip(flagged["vendor_name"], flagged["product_name"])]
bar_panel(axes[1], flagged, "rejection_rate_gap_pp", labels, lambda v, pos=None: f"{v:.2f} pp", gold)
fig.text(0.055, 0.11, "Peer gap = pair rejection rate minus rate for all other suppliers of that product. Both groups require minimum volume.",
         fontsize=10, color=muted)
fig.text(0.055, 0.08, "Peer comparisons are descriptive and do not adjust for time, batch or other quality differences.",
         fontsize=10, color=muted)
save(fig, "10_supplier_product_quality.png", "10_supplier_product_quality.csv")


# 5. Month of order is a cohort label, not a confirmed receipt or rejection date.
fig, axes = plt.subplots(2, 1, figsize=(13.5, 8.0), sharex=True, facecolor="white")
heading(fig, "How does recorded rejection vary over order cohorts?",
        "Order-date cohorts  |  Gold shading marks partial boundary months")
fig.subplots_adjust(left=0.12, right=0.95, top=0.79, bottom=0.19, hspace=0.34)
for scope, color in [("All statuses", navy), ("Completed orders", teal)]:
    data = monthly[monthly["scope"].eq(scope)].sort_values("month")
    axes[0].plot(data["month"], data["rejected_unit_rate_pct"], color=color, marker="o",
                 ms=3, lw=1.6, label=scope)
    axes[1].plot(data["month"], data["estimated_rejected_value"], color=color, lw=1.8,
                 marker="o", ms=3, label=scope)
    if scope == "Completed orders":
        axes[0].plot(data["month"], data["rolling_3_month_rejection_rate_pct"], color=gold,
                     lw=2, ls="--", label="3-month weighted rate (complete)")
for ax in axes:
    boundary = monthly[(monthly["scope"].eq("All statuses")) & ~monthly["full_calendar_month"].astype(str).str.lower().eq("true")]
    for month in boundary["month"]:
        ax.axvspan(month, month + pd.offsets.MonthBegin(1), color=gold, alpha=0.13)
    style(ax)
axes[0].set_title("Rejected / received quantity", loc="left", fontsize=13, fontweight="bold")
axes[0].yaxis.set_major_formatter(PercentFormatter(100))
axes[1].set_title("Estimated rejected value", loc="left", fontsize=13, fontweight="bold")
axes[1].yaxis.set_major_formatter(FuncFormatter(usd))
axes[1].xaxis.set_major_locator(mdates.MonthLocator(interval=6))
axes[1].xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
plt.setp(axes[1].get_xticklabels(), rotation=25, ha="right")
axes[0].legend(loc="upper center", bbox_to_anchor=(0.5, -0.03), ncol=3, frameon=False, fontsize=9)
fig.text(0.055, 0.085, "Undefined rates remain gaps. The rolling rate uses summed rejected and received quantities across three full calendar months.",
         fontsize=9.5, color=muted)
save(fig, "10_monthly_rejection_trends.png", "10_monthly_quality.csv")


# 6. Concentration of rejected quantities and estimated value within each grain.
fig, axes = plt.subplots(1, 2, figsize=(14, 6.7), facecolor="white")
heading(fig, "How concentrated is recorded rejection?",
        "Completed orders  |  Each curve uses all observed groups at its own grain")
fig.subplots_adjust(left=0.095, right=0.95, top=0.77, bottom=0.20, wspace=0.28)
for ax, field, prefix, title in [
    (axes[0], "rejected_quantity", "rejected_quantity", "Rejected quantity"),
    (axes[1], "estimated_rejected_value", "rejected_value", "Estimated rejected value"),
]:
    for grain, frame, color, label in [
        ("supplier", suppliers, navy, "Suppliers"),
        ("product", products, teal, "Products"),
        ("supplier_product", pairs, coral, "Supplier–product pairs"),
    ]:
        data = frame[frame["scope"].eq("Completed orders")]
        positive = data[data[prefix + "_rank"].notna()].sort_values(prefix + "_rank")
        if positive.empty:
            continue
        x = positive[prefix + "_rank"] / len(data) * 100
        y = positive[prefix + "_cumulative_share_pct"]
        ax.plot([0, *x, 100], [0, *y, 100], color=color, lw=2, label=label)
        row = concentration[(concentration["scope"].eq("Completed orders")) &
                            concentration["grain"].eq(grain) & concentration["measure"].eq(field)].iloc[0]
        if pd.notna(row["groups_to_80_pct"]):
            ax.scatter(row["observed_group_share_to_80_pct"], row["cumulative_share_at_threshold_pct"],
                       color=color, s=45, zorder=4)
    ax.axhline(80, color=gold, ls="--", lw=1.3)
    ax.plot([0, 100], [0, 100], color=grid, ls=":", lw=1.2)
    ax.set(xlim=(0, 100), ylim=(0, 104), xlabel="Share of observed groups")
    ax.xaxis.set_major_formatter(PercentFormatter(100))
    ax.yaxis.set_major_formatter(PercentFormatter(100))
    ax.set_title(title, fontsize=13, fontweight="bold", loc="left")
    style(ax)
    if ax.get_legend_handles_labels()[0]:
        ax.legend(loc="lower right", fontsize=9, frameon=False)
axes[0].set_ylabel("Cumulative share of rejection")
fig.text(0.095, 0.09, "Dots mark the minimum number of groups reaching 80%; zero-rejection groups remain in the denominator.",
         fontsize=10, color=muted)
save(fig, "10_rejection_pareto.png", "10_rejection_concentration.csv")

print("Supplier quality charts completed.")
