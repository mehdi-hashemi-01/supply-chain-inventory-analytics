from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MaxNLocator, PercentFormatter


ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports" / "tables"
FIGURES = ROOT / "assets" / "figures"
FIGURES.mkdir(parents=True, exist_ok=True)

performance = pd.read_csv(REPORTS / "09_supplier_performance.csv")
status = pd.read_csv(REPORTS / "09_supplier_order_status.csv")
coverage = pd.read_csv(REPORTS / "09_supplier_coverage.csv")
review = pd.read_csv(REPORTS / "09_supplier_review.csv")
complete = performance[performance["scope"].eq("Completed orders") &
                       performance["has_purchase_activity"].eq(1)].sort_values("spend_rank")
top = complete.head(10)
review_top = review.sort_values("spend_rank").head(10)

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
    fig.text(0.055, 0.035, f"ADVENTUREWORKS  /  STAGE 09     |     {source}",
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


def name(value, limit=34):
    value = str(value)
    return value if len(value) <= limit else value[:limit - 1] + "…"


def no_data(ax, message):
    ax.set_axis_off()
    ax.text(0.5, 0.5, message, transform=ax.transAxes,
            ha="center", va="center", fontsize=13, color=muted)


# 1. Rank suppliers by recorded completed-order line value.
fig, ax = plt.subplots(figsize=(13.5, 7.5), facecolor="white")
heading(fig, "Which suppliers account for the most purchasing value?",
        "Completed orders  |  Line totals exclude tax and freight")
fig.subplots_adjust(left=0.34, right=0.94, top=0.80, bottom=0.15)
if top.empty:
    no_data(ax, "No completed supplier activity")
else:
    y = np.arange(len(top))
    bars = ax.barh(y, top["ordered_line_value"], height=0.60, color=teal)
    ax.set_yticks(y, [name(v, 43) for v in top["vendor_name"]])
    labels = [f"{usd(v)}  ({share:.2f}%)" for v, share in
              zip(top["ordered_line_value"], top["spend_share_pct"])]
    ax.bar_label(bars, labels=labels, fontsize=10, padding=5)
    ax.set_xlim(0, max(1, top["ordered_line_value"].max()) * 1.36)
    ax.xaxis.set_major_locator(MaxNLocator(nbins=5))
    ax.xaxis.set_major_formatter(FuncFormatter(usd))
    ax.invert_yaxis()
    style(ax, horizontal=True)
    fig.text(0.34, 0.085, "Percentages use total completed-order line value as the denominator.",
             fontsize=10, color=muted)
save(fig, "09_top_suppliers_by_spend.png", "09_supplier_performance.csv")


# 2. Compare the three mutually exclusive supplier activity groups.
fig, axes = plt.subplots(1, 2, figsize=(14.5, 6.7), facecolor="white")
heading(fig, "Master-data coverage is not the same as purchase activity",
        f"{int(coverage['supplier_count'].sum()):,} suppliers in the master  |  Mutually exclusive activity groups")
fig.subplots_adjust(left=0.22, right=0.94, top=0.77, bottom=0.18, wspace=0.45)
colors = [teal, gold, light]
y = np.arange(len(coverage))
for ax, field, title, formatter in [
    (axes[0], "supplier_count", "Supplier count", lambda v: f"{v:,.0f}"),
    (axes[1], "all_ordered_line_value", "All-status ordered line value", usd),
]:
    data = coverage[field]
    bars = ax.barh(y, data, height=0.55, color=colors)
    ax.bar_label(bars, labels=[formatter(v) for v in data], padding=5, fontsize=10)
    ax.set_yticks(y, coverage["activity_group"] if ax is axes[0] else [""] * len(y))
    ax.set_xlim(0, max(1, data.max()) * 1.27)
    ax.xaxis.set_major_locator(MaxNLocator(nbins=4, integer=(ax is axes[0])))
    if ax is axes[1]:
        ax.xaxis.set_major_formatter(FuncFormatter(usd))
    ax.set_title(title, fontsize=13, fontweight="bold", loc="left")
    ax.invert_yaxis()
    style(ax, horizontal=True)
fig.text(0.055, 0.09, "No recorded orders does not mean inactive in every business process.",
         fontsize=10, color=muted)
save(fig, "09_supplier_activity_coverage.png", "09_supplier_coverage.csv")


# 3. Show order status mix for the highest-spend completed-order suppliers.
fig, ax = plt.subplots(figsize=(13.5, 7.5), facecolor="white")
heading(fig, "Order status varies across major purchasing suppliers",
        "Top suppliers by completed-order line value  |  Share of each supplier's all-status orders")
fig.subplots_adjust(left=0.34, right=0.94, top=0.80, bottom=0.20)
if top.empty:
    no_data(ax, "No completed supplier activity")
else:
    mix = status.pivot(index="vendor_id", columns="status_id", values="order_count")
    mix = mix.reindex(index=top["vendor_id"], columns=[4, 1, 2, 3]).fillna(0)
    shares = mix.div(mix.sum(axis=1), axis=0) * 100
    left = np.zeros(len(top))
    y = np.arange(len(top))
    for sid, label, color in [(4, "Complete", teal), (1, "Pending", light),
                              (2, "Approved", gold), (3, "Rejected", coral)]:
        vals = shares[sid].to_numpy()
        ax.barh(y, vals, left=left, height=0.60, color=color, label=label)
        for i, v in enumerate(vals):
            if v >= 7:
                ax.text(left[i] + v / 2, i, f"{v:.0f}%", ha="center", va="center",
                        fontsize=9, color="white" if sid in [4, 3] else navy)
        left += vals
    ax.set_yticks(y, [name(v, 43) for v in top["vendor_name"]])
    ax.set_xlim(0, 100)
    ax.xaxis.set_major_formatter(PercentFormatter(100))
    ax.invert_yaxis()
    style(ax, horizontal=True)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.07), ncol=4, frameon=False)
fig.text(0.055, 0.075, "Rejected order status is not the same as the received-unit rejection rate.",
         fontsize=10, color=muted)
save(fig, "09_supplier_order_status_mix.png", "09_supplier_order_status.csv")


# 4. Compare receipt and quality rates for the same top suppliers.
fig, axes = plt.subplots(1, 2, figsize=(15.5, 7.5), facecolor="white")
heading(fig, "How do major suppliers compare with portfolio benchmarks?",
        "Completed orders  |  Top suppliers by spend  |  Quantity-weighted rates")
fig.subplots_adjust(left=0.30, right=0.94, top=0.79, bottom=0.17, wspace=0.40)
if review_top.empty:
    for ax in axes:
        no_data(ax, "No completed supplier activity")
else:
    y = np.arange(len(review_top))
    for i, (field, benchmark_field, title, direction) in enumerate([
        ("receipt_fulfillment_rate_pct", "receipt_benchmark_pct", "Receipt fulfillment", "low"),
        ("rejected_unit_rate_pct", "rejection_benchmark_pct", "Received-unit rejection", "high"),
    ]):
        ax = axes[i]
        benchmark = review_top[benchmark_field].iloc[0]
        vals = review_top[field].to_numpy(dtype=float)
        eligible = review_top["eligible_for_review"].eq(1).to_numpy()
        bad = ((review_top["below_receipt_benchmark"].eq(1) if direction == "low"
                else review_top["above_rejection_benchmark"].eq(1)).to_numpy())
        color = np.where(~eligible, light, np.where(bad, coral, teal))
        finite = np.isfinite(vals)
        ax.scatter(vals[finite], y[finite], color=color[finite], s=70, zorder=3)
        if pd.notna(benchmark):
            ax.axvline(benchmark, color=gold, ls="--", linewidth=1.6)
            ax.text(0.02, 1.015, f"Portfolio: {benchmark:.2f}%", transform=ax.transAxes,
                    fontsize=10, color=muted)
        for j, v in enumerate(vals):
            if not np.isfinite(v):
                ax.text(0.02, j, "n/a", transform=ax.get_yaxis_transform(), va="center", color=muted)
            else:
                ax.annotate(f"{v:.2f}%", (v, j), xytext=(6, 0), textcoords="offset points",
                            va="center", fontsize=9)
        valid = [v for v in vals if np.isfinite(v)] + ([benchmark] if pd.notna(benchmark) else [])
        lo = min(valid, default=0)
        hi = max(valid, default=1)
        spread = max(hi - lo, 0.5)
        ax.set_xlim(max(0, lo - spread * 0.18) if direction == "low" else 0,
                    hi + spread * 0.38)
        ax.set_ylim(len(y) - 0.5, -0.5)
        ax.set_yticks(y, [name(v, 40) for v in review_top["vendor_name"]] if i == 0 else [""] * len(y))
        ax.xaxis.set_major_locator(MaxNLocator(nbins=4))
        ax.xaxis.set_major_formatter(PercentFormatter(100, decimals=1))
        ax.set_title(title, fontsize=13, fontweight="bold", loc="left", pad=23)
        style(ax, horizontal=True)
fig.text(0.055, 0.082, "Coral = outside benchmark  |  Teal = meets benchmark  |  Gray = insufficient volume  |  Gold = portfolio",
         fontsize=10, color=muted)
save(fig, "09_supplier_receipt_quality.png", "09_supplier_review.csv")


# 5. Highlight financial exposure together with observed quality outcomes.
fig, ax = plt.subplots(figsize=(13, 7.5), facecolor="white")
heading(fig, "Which suppliers combine financial exposure and quality concerns?",
        "Completed orders  |  Reference-based screening, not an absolute supplier score")
fig.subplots_adjust(left=0.12, right=0.91, top=0.79, bottom=0.17)
points = review[review["ordered_line_value"].gt(0) & review["rejected_unit_rate_pct"].notna()].copy()
if points.empty:
    no_data(ax, "No positive-spend suppliers with a defined rejection rate")
else:
    groups = [
        ("Meets both benchmarks", teal), ("Receipt benchmark", gold),
        ("Quality benchmark", coral), ("Both benchmarks", navy),
        ("Insufficient volume", light),
    ]
    for group, color in groups:
        data = points[points["review_group"].eq(group)]
        if not data.empty:
            ax.scatter(data["ordered_line_value"], data["rejected_unit_rate_pct"],
                       s=46, c=color, alpha=0.86, edgecolors="white", linewidths=0.5, label=group)
    benchmark = points["rejection_benchmark_pct"].iloc[0]
    if pd.notna(benchmark):
        ax.axhline(benchmark, color=gold, ls="--", lw=1.5)
        ax.text(0.02, 0.98, f"Portfolio rejection: {benchmark:.2f}%",
                transform=ax.transAxes, ha="left", va="top", fontsize=10, color=muted)
    # Label at most five high-spend eligible suppliers above the quality benchmark.
    labels = points[points["above_rejection_benchmark"].eq(1)].sort_values("spend_rank").head(5)
    for _, row in labels.iterrows():
        ax.annotate(f"#{int(row['spend_rank'])}", (row["ordered_line_value"], row["rejected_unit_rate_pct"]),
                    xytext=(5, 5), textcoords="offset points", fontsize=9, fontweight="bold")
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(FuncFormatter(usd))
    ax.yaxis.set_major_formatter(PercentFormatter(100))
    ax.set_xlabel("Ordered line value (log scale)")
    # Keep small rejection rates visible when a high outlier is present.
    if pd.notna(benchmark) and benchmark > 0 and points["rejected_unit_rate_pct"].max() > 10 * benchmark:
        ax.set_yscale("symlog", linthresh=max(0.1, benchmark))
        ax.set_ylabel("Rejected / received quantity (symlog scale)")
    else:
        ax.set_ylabel("Rejected / received quantity")
    style(ax)
    ax.legend(loc="upper right", frameon=False, fontsize=9)
    fig.text(0.12, 0.085, "Labels identify spend ranks. The CSV retains names, counts and both benchmark flags.",
             fontsize=10, color=muted)
save(fig, "09_supplier_spend_vs_rejection.png", "09_supplier_review.csv")

print("Supplier performance charts completed.")
