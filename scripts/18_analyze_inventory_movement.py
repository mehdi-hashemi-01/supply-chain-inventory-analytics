"""AdventureWorks Stage 18. No network access."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
REF = ROOT / "reference" / "18_inputs"
LOCAL = ROOT / "dataset" / "processed"
# "auto" prefers a complete project. "reference" always reproduces the packaged run.
INPUT_MODE = "auto"  # auto, reference, project
START, END = "2013-08-01", "2014-05-31"
AS_OF = pd.Timestamp(END)
MONTHS = pd.period_range("2011-05", END, freq="M").astype(str)
CLASSES = ["Fast", "Moderate", "Slow", "Very slow", "Non-moving candidate", "No history"]
PRIORITIES = ["P1", "P2", "P3", "Monitor"]
SCENARIOS = {
    # Limits for recent, moderate, slow and very slow (days), then minimum annual ratio
    "Narrow": (45, 120, 240, 540, 0.5),
    "Base": (30, 90, 180, 365, 1.0),
    "Wide": (15, 60, 120, 270, 2.0),
    "Ratio 0.5": (30, 90, 180, 365, 0.5),
    "Ratio 2": (30, 90, 180, 365, 2.0),
    "Gap 60": (30, 60, 180, 365, 1.0),
    "Gap 120": (30, 120, 180, 365, 1.0),
}
CHECKS = []


def check(label, condition):
    status = "PASS" if bool(condition) else "FAIL"
    CHECKS.append(dict(check=label, status=status))
    if status == "FAIL":
        raise ValueError("Stage 18 failed: " + label)


def read(path):
    return pd.read_csv(path, encoding="utf-8-sig")


def load():
    names = ["14_monthly_product_activity.csv", "16_eoq_product_review.csv",
             "17_turnover_products.csv", "17_turnover_validation.csv"]
    paths = [TABLES / n for n in names]
    check("Valid input mode", INPUT_MODE in ["auto", "project", "reference"])
    use_project = INPUT_MODE == "project" or (INPUT_MODE == "auto" and any(p.exists() for p in paths))
    if use_project:
        missing = [p.name for p in paths if not p.exists()]
        if missing:
            raise FileNotFoundError(f"Missing project inputs {missing}. Complete the earlier stages "
                                    "or set INPUT_MODE to 'reference' for the frozen example.")
        monthly, dates, products, checks = map(read, paths)
        check("Stage 17 validation", not checks.empty and checks.status.eq("PASS").all())
        products = products[products.end_date == END].copy()
        dates = dates.loc[dates.end_date == END, ["product_id", "last_sale_in_window"]]
        products = products[read(REF / "snapshot.csv").columns]
        monthly = monthly[monthly.month.isin(MONTHS)]
    else:
        monthly, dates, products = [read(REF / f) for f in ("monthly.csv.gz", "dates.csv", "snapshot.csv")]
    ids = set(products.product_id)
    check("One row per catalog product", len(products) == len(ids) == 504 and products.product_id.notna().all())
    check("Dates cover the same catalog", set(dates.product_id) == ids and len(dates) == len(ids))
    check("Primary window", products.start_date.eq(START).all() and products.end_date.eq(END).all())
    p = products.merge(dates, on="product_id", validate="one_to_one").set_index("product_id").sort_index()
    p["input_source"] = "Project" if use_project else "Reference"
    p["last_sale_in_window"] = pd.to_datetime(p.last_sale_in_window)
    k = ["product_id", "transaction_type", "month"]
    check("Complete unique monthly grid", set(monthly.product_id) == ids and
          set(monthly.transaction_type) == set("SPW") and set(monthly.month) == set(MONTHS)
          and monthly[k].notna().all().all() and not monthly.duplicated(k).any()
          and len(monthly) == 504 * 3 * len(MONTHS))
    check("Nonnegative quantities and counts", (monthly[["quantity", "transaction_count"]] >= 0).all().all()
          and np.isfinite(monthly[["quantity", "transaction_count"]]).all().all()
          and not (monthly.quantity.gt(0) & monthly.transaction_count.eq(0)).any())
    check("Stock and cost", p.standard_cost.ge(0).all() and p.stock_quantity.dropna().ge(0).all()
          and np.isfinite(p.standard_cost).all() and np.isfinite(p.stock_quantity.dropna()).all())
    check("Stock groups", np.array_equal(p.stock_status, np.select(
        [p.stock_quantity.isna(), p.stock_quantity.eq(0), p.standard_cost.eq(0)],
        ["Missing record", "Zero stock", "Zero cost"], default="Valued")))
    check("Snapshot value at standard cost", np.allclose(p.stock_quantity * p.standard_cost,
          p.estimated_inventory_value, equal_nan=True, atol=.0001, rtol=1e-9))
    valid = p.stock_status.eq("Valued")
    check("ABC only on valued products", valid.eq(p.inventory_class.isin(list("ABC"))).all() and valid.any())
    for stream, label in [("S", "sale"), ("P", "purchase"), ("W", "work_order")]:
        m = monthly[(monthly.transaction_type == stream) & monthly.quantity.gt(0)]
        recent = m[m.month >= START[:7]].groupby("product_id")
        group = m.groupby("product_id")
        p["first_" + label + "_month"] = group.month.min()
        p["last_" + label + "_month"] = group.month.max()
        p[label + "_months_37m"] = group.size().reindex(p.index, fill_value=0)
        p[label + "_months_10m"] = recent.size().reindex(p.index, fill_value=0)
        p[label + "_units_10m"] = recent.quantity.sum().reindex(p.index, fill_value=0)
    check("Sales units reconcile to Stage 17", p.sale_units_10m.eq(p.total_recorded_sales).all())
    check("Active months reconcile", p.sale_months_10m.eq(p.positive_months).all())
    active = p.total_recorded_sales.gt(0)
    check("Sales days", p.positive_days.between(p.positive_months, 304).all()
          and p.positive_days.gt(0).eq(active).all())
    check("History screen", np.array_equal(p.history, np.select(
        [~active, p.positive_days.ge(30) & p.positive_months.ge(6)],
        ["No recorded sales", "Screened"], default="Sparse")))
    check("Annualized ratio reconciles", np.allclose(p.total_recorded_sales * 365 / 304 /
          p.stock_quantity.where(valid), p.snapshot_turns_proxy, equal_nan=True, atol=1e-7))
    exact = p.last_sale_in_window
    check("Stage 16 dates match the monthly grid", exact.notna().eq(active).all()
          and exact[active].between(START, END).all()
          and exact[active].dt.strftime("%Y-%m").eq(p.loc[active, "last_sale_month"]).all())
    # Optional SQL extract adds older day-level dates and master-data lifecycle fields.
    extra = LOCAL / "18_product_context.csv"
    p["lifecycle"] = "Dates unavailable"
    if use_project and extra.exists():
        c = read(extra).set_index("product_id")
        check("SQL product context keys", c.index.is_unique and set(c.index) == ids and c.as_of.eq(END).all())
        for col in ["last_sale_date", "sell_start", "sell_end", "discontinued"]:
            p[col] = pd.to_datetime(c[col])
        sold = p.last_sale_month.notna()
        check("Exact dates reconcile to all sale months", sold.eq(p.last_sale_date.notna()).all()
              and p.last_sale_date[sold].dt.strftime("%Y-%m").eq(p.last_sale_month[sold]).all()
              and p.last_sale_date[active].eq(exact[active]).all())
        check("Lifecycle dates ordered", not (p.sell_end < p.sell_start).any())
        p["lifecycle"] = np.select([p.discontinued.le(END), p.sell_start.gt(END), p.sell_end.le(END)],
                                   ["Discontinued by cutoff", "Starts after cutoff", "Selling ended by cutoff"],
                                   default="No end recorded by cutoff")
    else:
        p["last_sale_date"] = exact
    lo = pd.to_datetime(p.last_sale_month, format="%Y-%m")
    hi = lo + pd.offsets.MonthEnd(0)
    p["days_min"] = (AS_OF - p.last_sale_date.fillna(hi)).dt.days.astype("Int64")
    p["days_max"] = (AS_OF - p.last_sale_date.fillna(lo)).dt.days.astype("Int64")
    p["precision"] = np.select([p.last_sale_date.notna(), lo.notna()], ["Day", "Month"], default="No sale")
    check("Valid recency bounds", p.days_min.dropna().ge(0).all() and
          (p.days_max - p.days_min).dropna().between(0, 30).all()
          and p.days_min.isna().eq(lo.isna()).all())
    p["sales_pattern"] = np.select([active, lo.notna()], ["Recent", "Earlier only"], default="No history")
    p["recent_context"] = np.select(
        [p.purchase_months_10m.gt(0) & p.work_order_months_10m.gt(0), p.work_order_months_10m.gt(0),
         p.purchase_months_10m.gt(0)], ["Both", "Work order", "Purchase"], default="Neither")
    return p


def classify(p, bounds):
    fast, moderate, slow, very_slow, floor = bounds
    limits = [fast, moderate, slow, very_slow]
    # Classify using the shortest possible gap. Mark any threshold crossed by the date interval.
    lower = p.days_min.fillna(-1).to_numpy(dtype=int)
    upper = p.days_max.fillna(-1).to_numpy(dtype=int)
    idx = np.searchsorted(limits, lower, side="left")
    cross = idx != np.searchsorted(limits, upper, side="left")
    idx[lower < 0] = 5
    r = pd.DataFrame(index=p.index)
    r["recency_band"] = np.array(CLASSES)[idx]
    r["boundary_uncertain"] = cross
    low = p.total_recorded_sales.gt(0) & p.snapshot_turns_proxy.lt(floor)
    sparse = p.history.eq("Sparse")
    idx = np.maximum(idx, np.where(low, 2, np.where(sparse, 1, 0)))
    r["movement"] = np.array(CLASSES)[idx]
    r["review_flag"] = idx >= 2
    a, b = p.inventory_class.eq("A"), p.inventory_class.eq("B")
    silent = p.total_recorded_sales.eq(0)
    r["priority"] = np.select([a & silent, (a & r.review_flag) | (b & silent), r.review_flag],
                              PRIORITIES[:3], default="Monitor")
    r["reason"] = np.select([p.last_sale_month.isna(), silent, lower > moderate, low, sparse],
                            ["No sales in 37 months", "Sales before primary window only",
                             f"Sales gap over {moderate} days", f"Annual ratio below {floor:g}x",
                             "Sparse sales history"], default="Within screen")
    return r


def routing(d):
    internal = d.goods_type.eq("Not salable") | d.category_name.eq("Components")
    inactive = d.total_recorded_sales.eq(0)
    ended = d.lifecycle.isin(["Selling ended by cutoff", "Discontinued by cutoff"])
    d["review_route"] = np.select([~d.review_flag, internal, ended, inactive],
        ["Monitor", "Production planning", "Product lifecycle", "Sales operations"],
        default="Inventory planning")
    d["next_action"] = np.select(
        [~d.review_flag, internal, ended, inactive, d.history.eq("Sparse")],
        ["Monitor sales and stock at next review",
         "Check BOM usage, material issues and open production needs",
         "Check residual orders, service obligations and replacement models",
         "Verify selling dates, channel coverage and successor models",
         "Verify intermittent orders and unit consistency before changing lots"],
        default="Review lot size and stock cover against confirmed demand")
    d["context_check"] = d.recent_context.map({
        "Both": "Trace purchase and work orders", "Work order": "Trace work orders and material issues",
        "Purchase": "Check receipts and outstanding purchase orders", "Neither": "Confirm transaction coverage"})
    return d


def summarize(d, keys, levels=None):
    g = d.groupby(keys, observed=True).agg(products=("product_name", "size"),
        stock_value=("estimated_inventory_value", "sum"), review_products=("review_flag", "sum"),
        review_value=("flagged_value", "sum"))
    if levels is not None:
        g = g.reindex(levels, fill_value=0)
    g["share_of_valued_pct"] = g.stock_value * 100 / d.estimated_inventory_value.sum()
    g["review_within_group_pct"] = g.review_value * 100 / g.stock_value.where(g.stock_value > 0)
    return g.reset_index()


def analyze(p):
    valued = p[p.stock_status == "Valued"].copy()
    d = routing(valued.join(classify(valued, SCENARIOS["Base"])))
    d["flagged_value"] = d.estimated_inventory_value.where(d.review_flag, 0)
    check("Movement classes exhaustive", d.movement.isin(CLASSES).all())
    check("No history kept separate", d.movement.eq("No history").eq(d.last_sale_month.isna()).all())
    check("Non-moving candidates strictly beyond 365 days",
          d.movement.eq(CLASSES[4]).eq(d.days_min.gt(365).fillna(False)).all())
    check("No recent sales always reviewed", d.review_flag[d.total_recorded_sales.eq(0)].all())
    check("Priorities match review population", d.review_flag.eq(d.priority.ne("Monitor")).all())
    check("No sparse product rated fast", not (d.history.eq("Sparse") & d.movement.eq("Fast")).any())
    check("Every active ratio below one reviewed",
          d.review_flag[d.total_recorded_sales.gt(0) & d.snapshot_turns_proxy.lt(1)].all())
    check("P1 contains all silent A items only",
          d.priority.eq("P1").eq(d.inventory_class.eq("A") & d.total_recorded_sales.eq(0)).all())
    # Independent pure value ranking and operational order. Use product ID for ties.
    flagged = d[d.review_flag].reset_index().sort_values(
        ["estimated_inventory_value", "product_id"], ascending=[False, True]).copy()
    check("Positive review pool", flagged.estimated_inventory_value.sum() > 0)
    flagged["value_rank"] = np.arange(1, len(flagged) + 1)
    flagged["share_pct"] = flagged.estimated_inventory_value * 100 / flagged.estimated_inventory_value.sum()
    flagged["cumulative_pct"] = flagged.share_pct.cumsum()
    flagged["first_80_pct"] = flagged.cumulative_pct.shift(fill_value=0) < 80 - 1e-10
    first = flagged[flagged.first_80_pct]
    check("Pareto sorted and reconciled", flagged.estimated_inventory_value.is_monotonic_decreasing
          and np.isclose(flagged.cumulative_pct.iloc[-1], 100)
          and np.isclose(flagged.estimated_inventory_value.sum(), d.flagged_value.sum()))
    check("Smallest prefix reaching 80 percent", first.share_pct.sum() >= 80 - 1e-10
          and first.share_pct.iloc[:-1].sum() < 80)
    ranking = flagged.set_index("product_id")[["value_rank", "cumulative_pct", "first_80_pct"]]
    d = d.join(ranking)
    q = d[d.review_flag].reset_index().sort_values(
        ["priority", "estimated_inventory_value", "product_id"], ascending=[True, False, True])
    q.insert(0, "review_rank", np.arange(1, len(q) + 1))
    check("Unique queue", q.product_id.is_unique and set(q.product_id) == set(flagged.product_id))
    order = ["review_rank", "product_id", "product_name", "priority", "estimated_inventory_value",
             "inventory_class", "movement", "reason", "review_route", "next_action", "context_check",
             "value_rank", "first_80_pct", "cumulative_pct", "category_name", "goods_type", "supply_type",
             "stock_quantity", "standard_cost", "last_sale_month", "last_sale_date", "precision", "days_min",
             "days_max", "boundary_uncertain", "total_recorded_sales", "positive_days", "positive_months",
             "snapshot_turns_proxy", "history", "sales_pattern", "recent_context", "lifecycle"]
    q = q[order]
    check("P1 to P3 without missing actions", q.next_action.notna().all() and q.priority.is_monotonic_increasing)
    activity = p.join(d[[c for c in d if c not in p.columns]])
    activity["movement"] = activity.movement.fillna("Outside scope")
    activity["priority"] = activity.priority.fillna("Data review")
    activity["next_action"] = activity.next_action.fillna(activity.stock_status.map(
        {"Zero cost": "Verify standard cost", "Missing record": "Check inventory record coverage",
         "Zero stock": "Verify zero balance and availability"}))
    check("Outside scope receives no exposure", activity.loc[activity.stock_status != "Valued",
          "flagged_value"].isna().all() and activity.next_action.notna().all())
    summary = summarize(d, "movement", pd.Index(CLASSES, name="movement"))
    abc = summarize(d, ["inventory_class", "movement"],
                    pd.MultiIndex.from_product([list("ABC"), CLASSES], names=["inventory_class", "movement"]))
    exposure = []
    for key in ["category_name", "priority", "sales_pattern", "review_route", "history", "recent_context",
                "lifecycle", "supply_type", "goods_type"]:
        g = summarize(d, key).rename(columns={key: "segment"})
        g.insert(0, "dimension", key)
        exposure.append(g)
    for name, g in [("Movement", summary), ("ABC", abc)] + [(e.dimension.iloc[0], e) for e in exposure]:
        check(name + " rollup", g.products.sum() == len(d) and g.review_products.sum() == len(q)
              and np.isclose(g.stock_value.sum(), d.estimated_inventory_value.sum(), rtol=1e-10)
              and np.isclose(g.review_value.sum(), d.flagged_value.sum(), rtol=1e-10))
    check("ABC matrix complete", len(abc) == 18 and not abc.duplicated(["inventory_class", "movement"]).any())
    cases, details = [], []
    for scenario, limits in SCENARIOS.items():
        sim = classify(valued, limits)
        mask = sim.review_flag
        row = dict(zip(["fast_days", "moderate_days", "slow_days", "very_slow_days", "ratio_floor"], limits))
        cases.append(dict(scenario=scenario, **row, reviewed=int(mask.sum()),
            review_value=d.estimated_inventory_value[mask].sum(), changed_class=(d.movement != sim.movement).sum(),
            added=(mask & ~d.review_flag).sum(), removed=(~mask & d.review_flag).sum(),
            non_moving=sim.movement.eq(CLASSES[4]).sum(), ambiguous_dates=sim.boundary_uncertain.sum()))
        details.append(sim.assign(scenario=scenario).reset_index())
        check(scenario + " partition", len(sim) == len(d) and sim.movement.isin(CLASSES).all()
              and mask.sum() == len(q) + cases[-1]["added"] - cases[-1]["removed"])
    sens = pd.DataFrame(cases).set_index("scenario")
    check("Sensitivity baseline", sens.loc["Base", "reviewed"] == len(q)
          and sens.loc["Base", "changed_class"] == 0 and np.isclose(sens.loc["Base", "review_value"],
          d.flagged_value.sum()))
    check("Nested combined screens", sens.loc["Narrow", "added"] == sens.loc["Wide", "removed"] == 0)
    slow = q[q.total_recorded_sales.gt(0)]
    silent = q[q.total_recorded_sales.eq(0)].copy()
    silent["confirmed_gap_over_365"] = silent.days_min.gt(365)
    check("Recent slow and silent queues partition review", len(slow) + len(silent) == len(q)
          and len(silent) == d.total_recorded_sales.eq(0).sum())
    recency = ["product_name", "stock_status", "sales_pattern", "first_sale_month", "last_sale_month",
               "last_sale_date", "precision", "days_min", "days_max", "recency_band", "boundary_uncertain",
               "sale_months_37m", "positive_days", "positive_months", "total_recorded_sales",
               "recent_context", "last_purchase_month", "last_work_order_month", "lifecycle"]
    return {"inventory_movement": activity.reset_index(), "sales_recency": activity[recency].reset_index(),
            "movement_summary": summary, "abc_movement_matrix": abc, "inventory_exposure": pd.concat(exposure),
            "inventory_pareto": flagged[["value_rank", "product_id", "product_name", "inventory_class",
                "movement", "category_name", "estimated_inventory_value", "share_pct", "cumulative_pct",
                "first_80_pct", "priority"]], "review_priorities": q, "slow_moving_products": slow,
            "no_recent_sales": silent, "non_moving_products": silent[silent.movement.eq(CLASSES[4])],
             "movement_sensitivity": sens.reset_index(),
            "sensitivity_products": pd.concat(details)}


def main():
    CHECKS.clear()
    TABLES.mkdir(parents=True, exist_ok=True)
    validation = TABLES / "18_movement_validation.csv"
    validation.unlink(missing_ok=True)
    try:
        reports = analyze(load())
        for name, frame in reports.items():
            frame.to_csv(TABLES / f"18_{name}.csv", index=False, encoding="utf-8-sig", float_format="%.8f")
    except Exception as error:
        CHECKS.append(dict(check=str(error), status="FAIL"))
        raise
    finally:
        pd.DataFrame(CHECKS).to_csv(validation, index=False, encoding="utf-8-sig")
    print("Source:", reports["inventory_movement"].input_source.iloc[0])
    print(reports["movement_summary"].to_string(index=False))
    print(f"{len(CHECKS)} checks passed. Output: {TABLES}")


if __name__ == "__main__":
    main()
