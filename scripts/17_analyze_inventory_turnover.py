"""Stage 17 | Inventory turnover and inventory efficiency."""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
LEDGER = ROOT / "dataset" / "processed" / "17_accounting_input.csv"
PRIMARY = "Coverage check 10 months"
LONG = "Recent 12 months"
DAYS = {PRIMARY: 304, LONG: 365}
KEY = ["window", "product_id"]
checks = []
outputs = {}


def check(name, condition):
    ok = bool(condition)
    checks.append({"check": name, "status": "PASS" if ok else "FAIL"})
    if not ok:
        raise ValueError("Stage 17 validation failed: " + name)


def same(a, b):
    return np.allclose(a, b, equal_nan=True, atol=1e-6, rtol=1e-9)


def load(filename):
    path = TABLES / filename
    if not path.is_file():
        raise FileNotFoundError(f"Missing {path}. Run scripts/16_analyze_eoq.py first.")
    return pd.read_csv(path, encoding="utf-8-sig")


def ratio(a, b):
    return a / b if b > 0 else np.nan


def prepare_products():
    upstream = load("16_eoq_validation.csv")
    check("Stage 16 validation", len(upstream) >= 1 and upstream.status.eq("PASS").all())
    source = load("16_eoq_product_review.csv")
    columns = KEY + ["start_date", "end_date", "calendar_days", "product_name", "category_name",
                     "supply_type", "goods_type", "inventory_class", "window_sales_xyz",
                     "has_inventory_record", "stock_quantity", "standard_cost", "estimated_inventory_value",
                     "total_recorded_sales", "positive_days", "positive_months", "scenario_eligible",
                     "eoq_eligible", "below_calculated_reorder_point"]
    d = source[columns].copy()
    check("Two 504-product windows", set(d.window) == set(DAYS) and len(d) == 1008
          and d.product_id.nunique() == 504 and d.groupby("window").size().eq(504).all())
    check("Unique complete product-window keys", not d.duplicated(KEY).any() and d[KEY].notna().all().all())
    check("Stable product attributes and snapshot", d.groupby("product_id")[
        ["product_name", "category_name", "inventory_class", "standard_cost", "stock_quantity",
         "has_inventory_record", "goods_type", "supply_type"]].nunique(dropna=False).eq(1).all().all())
    check("Complete classification fields", d[["product_name", "category_name", "inventory_class",
                                               "window_sales_xyz", "goods_type"]].notna().all().all())
    dates = (pd.to_datetime(d.end_date) - pd.to_datetime(d.start_date)).dt.days + 1
    check("Calendar day counts", dates.eq(d.calendar_days).all() and dates.eq(d.window.map(DAYS)).all())
    check("Aligned start and end dates", d.start_date.eq("2013-08-01").all()
          and d.end_date.eq(d.window.map({PRIMARY: "2014-05-31", LONG: "2014-07-31"})).all())
    quantity = d.stock_quantity
    cost = d.standard_cost
    sales = d.total_recorded_sales
    known = d.has_inventory_record.eq(1)
    check("Inventory availability and missing balances", d.has_inventory_record.isin([0, 1]).all()
          and quantity.notna().eq(known).all() and quantity[known].ge(0).all()
          and np.isfinite(quantity[known]).all())
    check("Valid sales and unit costs", np.isfinite([sales, cost]).all() and sales.ge(0).all() and cost.ge(0).all())
    check("Snapshot value agrees with source", same(quantity * cost, d.estimated_inventory_value))
    check("Sales history counts", d.positive_days.between(0, d.calendar_days).all()
          and d.positive_months.between(0, d.window.map({PRIMARY: 10, LONG: 12})).all()
          and d.positive_days.gt(0).eq(sales.gt(0)).all() and d.positive_months.gt(0).eq(sales.gt(0)).all())
    history = d.positive_days.ge(30) & d.positive_months.ge(6)
    check("Stage 15 activity screen", d.scenario_eligible.eq(history.astype(int)).all())
    check("Stage 16 eligibility", d.eoq_eligible.eq((history & cost.gt(0) & d.supply_type.eq("Purchased")).astype(int)).all())
    d["annual_sales_units"] = sales * 365 / d.calendar_days
    check("Annualized sales agree with stage 16", same(d.annual_sales_units, source.annualized_recorded_sales))
    d["history"] = np.select([sales.eq(0), history], ["No recorded sales", "Screened"], default="Sparse")
    valued = quantity.gt(0) & cost.gt(0)
    active = valued & sales.gt(0)
    d["stock_status"] = np.select([~known, quantity.eq(0), cost.eq(0)],
                                  ["Missing record", "Zero stock", "Zero cost"], default="Valued")
    d["coverage_group"] = d.stock_status.where(~valued, d.history)
    d["annual_sales_at_standard_cost"] = (d.annual_sales_units * cost).where(valued)
    d["snapshot_turns_proxy"] = d.annual_sales_units.div(quantity.where(valued))
    d["snapshot_cover_days"] = quantity.mul(d.calendar_days).div(sales.where(active))
    d["velocity_band"] = np.select(
        [~valued, sales.eq(0), d.snapshot_turns_proxy.lt(1), d.snapshot_turns_proxy.lt(4),
         d.snapshot_turns_proxy.lt(12)], ["Outside scope", "No recorded sales", "Below 1", "1 to <4", "4 to <12"],
        default="12 or more")
    check("No undefined denominator reported as turns", d.snapshot_turns_proxy.notna().eq(valued).all())
    check("Days calculated only on active valued stock", d.snapshot_cover_days.notna().eq(active).all())
    check("Turns times cover days", same((d.snapshot_turns_proxy * d.snapshot_cover_days)[active], 365))
    check("Consistency with upstream cover days", same(d.snapshot_cover_days[active],
                                                      source.days_of_recorded_sales_coverage[active]))
    check("Cost-weighted and quantity ratios agree per product",
          same(d.snapshot_turns_proxy[valued], d.annual_sales_at_standard_cost[valued] /
               d.estimated_inventory_value[valued]))
    check("Zero recorded sales have zero flow only on valued stock", d.loc[valued & sales.eq(0),
                                                                          "snapshot_turns_proxy"].eq(0).all())
    return d.sort_values(KEY).reset_index(drop=True)


def summarize(g):
    value = g.estimated_inventory_value.sum(min_count=1)
    flow = g.annual_sales_at_standard_cost.sum(min_count=1)
    return {"products": len(g), "snapshot_value": value, "annual_sales_at_standard_cost": flow,
            "weighted_turns_proxy": ratio(flow, value), "aggregate_cover_days": ratio(365 * value, flow),
            "median_product_turns_proxy": g.snapshot_turns_proxy.median() if len(g) else np.nan,
            "products_without_sales": int(g.total_recorded_sales.eq(0).sum())}


def rollups(d):
    coverage, summary, segments = [], [], []
    for window, group in d.groupby("window"):
        stock = group[group.stock_status.eq("Valued")]
        total = stock.estimated_inventory_value.sum()
        check(window + " | positive snapshot value", total > 0)
        parts = []
        for label, g in group.groupby("coverage_group"):
            value = g.estimated_inventory_value.sum(min_count=1)
            parts.append({"window": window, "coverage_group": label, "products": len(g),
                          "products_with_sales": int(g.total_recorded_sales.gt(0).sum()),
                          "snapshot_value": value, "pct_of_valued_stock": 100 * value / total})
        check(window + " | coverage reconciles", sum(x["products"] for x in parts) == len(group)
              and same(np.nansum([x["snapshot_value"] for x in parts]), total))
        coverage.extend(parts)
        scopes = {"All valued": stock, "Active": stock[stock.total_recorded_sales.gt(0)],
                  "Screened": stock[stock.history.eq("Screened")], "Sparse": stock[stock.history.eq("Sparse")],
                  "No recorded sales": stock[stock.history.eq("No recorded sales")]}
        split = [scopes[k] for k in ("Screened", "Sparse", "No recorded sales")]
        check(window + " | activity groups reconcile", sum(map(len, split)) == len(stock) and
              same(sum(g.estimated_inventory_value.sum() for g in split), total))
        for name, g in scopes.items():
            row = summarize(g)
            summary.append({"window": window, "scope": name, **row, "pct_of_valued_stock": 100 * row["snapshot_value"] / total})
            if name not in ("All valued", "Active", "Screened"):
                continue
            check(window + " | populated scope " + name, len(g) > 0)
            check(window + " | weighted ratio " + name, same(row["weighted_turns_proxy"],
                  np.average(g.snapshot_turns_proxy, weights=g.estimated_inventory_value)))
            for dim in ["category_name", "inventory_class", "window_sales_xyz", "supply_type", "velocity_band"]:
                rows = []
                for label, sub in g.groupby(dim):
                    result = summarize(sub)
                    rows.append({"window": window, "scope": name, "dimension": dim, "segment": label, **result,
                                 "pct_of_scope_value": 100 * result["snapshot_value"] / row["snapshot_value"]})
                check(f"{window} | {name} by {dim}", sum(t["products"] for t in rows) == len(g)
                      and same(sum(t["snapshot_value"] for t in rows), row["snapshot_value"])
                      and same(sum(t["annual_sales_at_standard_cost"] for t in rows), row["annual_sales_at_standard_cost"]))
                segments.extend(rows)
    outputs["coverage"] = pd.DataFrame(coverage)
    outputs["summary"] = pd.DataFrame(summary)
    outputs["segments"] = pd.DataFrame(segments)


def compare_windows(d):
    keys = ["product_id", "product_name", "stock_status", "estimated_inventory_value"]
    fields = ["history", "annual_sales_units", "snapshot_turns_proxy", "snapshot_cover_days", "velocity_band"]
    a, b = [d[d.window.eq(w)].set_index("product_id") for w in DAYS]
    out = a[keys[1:] + fields].join(b[fields], lsuffix="_10m", rsuffix="_12m", validate="one_to_one")
    t0, t1 = out.snapshot_turns_proxy_10m, out.snapshot_turns_proxy_12m
    out["change_turns"] = t1 - t0
    out["change_pct"] = 100 * (t1 - t0) / t0.where(t0.gt(0))
    out["matched_screened"] = (out.history_10m.eq("Screened") & out.history_12m.eq("Screened")
                               & out.stock_status.eq("Valued")).astype(int)
    out["direction"] = np.select([t0.isna() | t1.isna(), np.isclose(t0, t1), t1.lt(t0)],
                                 ["Outside scope", "Unchanged", "Lower"], default="Higher")
    check("Matched product comparison", len(out) == 504 and out.index.is_unique)
    check("No percentage change from zero or missing base", out.change_pct.notna().eq(t0.gt(0)).all())
    check("Shared stock denominator across windows", same(out.change_pct,
          100 * (out.annual_sales_units_12m / out.annual_sales_units_10m.where(t0.gt(0)) - 1)))
    outputs["window_sensitivity"] = out.reset_index()


def review(d):
    p = d[d.window.eq(PRIMARY)].copy()
    p["review_reason"] = np.select(
        [p.stock_status.eq("Missing record"), p.stock_status.eq("Zero stock") & p.total_recorded_sales.gt(0),
         p.stock_status.eq("Zero stock"), p.stock_status.eq("Zero cost"), p.history.eq("No recorded sales"),
         p.history.eq("Sparse"), p.snapshot_turns_proxy.lt(1), p.below_calculated_reorder_point.eq(1),
         p.snapshot_turns_proxy.ge(12)],
        ["Check missing balance", "Check zero balance with sales", "Check zero balance",
         "Verify standard cost", "Review lifecycle and internal use", "Check sparse sales history",
         "Review low sales relative to stock", "Check modeled reorder flag", "Check high sales relative to stock"],
        default="Monitor")
    p = p.sort_values(["review_reason", "estimated_inventory_value", "product_id"], ascending=[True, False, True])
    p["value_rank_in_reason"] = p.groupby("review_reason").estimated_inventory_value.rank(method="min", ascending=False)
    p.loc[~p.stock_status.eq("Valued"), "value_rank_in_reason"] = np.nan
    check("Primary review retains all products", len(p) == 504 and p.product_id.is_unique)
    outputs["review"] = p[["product_id", "product_name", "category_name", "supply_type", "goods_type",
                          "inventory_class", "window_sales_xyz", "stock_status", "history", "stock_quantity",
                          "estimated_inventory_value", "total_recorded_sales", "snapshot_turns_proxy",
                          "snapshot_cover_days", "below_calculated_reorder_point", "review_reason", "value_rank_in_reason"]]


def policy_analysis(d):
    p = load("16_eoq_policy_comparison.csv")
    names = ["Integer EOQ", "30-day sales lot", "60-day sales lot"]
    eligible = d[d.eoq_eligible.eq(1)]
    check("Three policies per eligible product-window", set(p.policy) == set(names)
          and not p.duplicated(KEY + ["policy"]).any() and len(p) == 3 * len(eligible)
          and set(map(tuple, p[KEY].values)) == set(map(tuple, eligible[KEY].values)))
    p = p.merge(eligible[KEY + ["standard_cost", "annual_sales_units", "product_name"]],
                on=KEY, how="left", validate="many_to_one", suffixes=("", "_master"))
    check("Policy sales and product identities", same(p.annualized_recorded_sales, p.annual_sales_units)
          and p.product_name.eq(p.product_name_master).all())
    check("Positive lots and constant buffers", p.lot_quantity.gt(0).all() and p.modeled_safety_stock.ge(0).all()
          and p.groupby(KEY)[["modeled_safety_stock", "assumed_order_cost", "annual_holding_cost_per_unit"]]
          .nunique(dropna=False).eq(1).all().all())
    avg = p.lot_quantity / 2 + p.modeled_safety_stock
    check("Modeled average stock", same(avg, p.average_stock_with_buffer))
    check("Relevant cost agrees with average stock", same(p.annual_relevant_cost_with_buffer,
          avg * p.annual_holding_cost_per_unit + p.annual_sales_units * p.assumed_order_cost / p.lot_quantity))
    p["modeled_average_value"] = avg * p.standard_cost
    p["annual_sales_at_standard_cost"] = p.annual_sales_units * p.standard_cost
    p["modeled_turns"] = p.annual_sales_units / avg
    p["modeled_days"] = 365 / p.modeled_turns
    rows = []
    for (window, policy), g in p.groupby(["window", "policy"]):
        value = g.modeled_average_value.sum()
        flow = g.annual_sales_at_standard_cost.sum()
        rows.append({"window": window, "policy": policy, "products": len(g), "modeled_average_value": value,
                     "annual_sales_at_standard_cost": flow, "modeled_turns": flow / value,
                     "modeled_days": 365 * value / flow, "annual_relevant_cost": g.annual_relevant_cost_with_buffer.sum()})
    s = pd.DataFrame(rows)
    check("Same annual flow for each policy within window", all(same(g.annual_sales_at_standard_cost,
          g.annual_sales_at_standard_cost.iloc[0]) for _, g in s.groupby("window")))
    check("Modeled days identity", same(s.modeled_turns * s.modeled_days, 365))
    outputs["policy_products"] = p[KEY + ["product_name", "policy", "lot_quantity", "modeled_safety_stock",
                                          "average_stock_with_buffer", "standard_cost", "modeled_average_value",
                                          "annual_sales_at_standard_cost", "modeled_turns", "modeled_days",
                                          "annual_relevant_cost_with_buffer"]]
    outputs["policy_summary"] = s


def accounting(d):
    # Optional ledger values are isolated from the standard-cost proxy.
    cols = ["product_id", "period_start", "period_end", "cogs", "opening_inventory", "closing_inventory"]
    result = ["product_id", "product_name", "period_start", "period_end", "period_days",
              "cogs", "opening_inventory", "closing_inventory", "average_inventory",
              "period_turnover", "annualized_turnover", "inventory_days", "status"]
    if not LEDGER.is_file():
        print("Accounting input absent. The accounting report will contain headers only.")
        outputs["accounting"] = pd.DataFrame(columns=result)
        return
    a = pd.read_csv(LEDGER, encoding="utf-8-sig")
    if not set(cols).issubset(a.columns) or a.empty:
        raise ValueError(f"Supply complete accounting data using {cols}, or remove the optional input.")
    a = a[cols].copy()
    a["period_start"] = pd.to_datetime(a.period_start, format="%Y-%m-%d", errors="raise")
    a["period_end"] = pd.to_datetime(a.period_end, format="%Y-%m-%d", errors="raise")
    a["period_days"] = (a.period_end - a.period_start).dt.days + 1
    check("Ledger contains one valid common period", a.period_days.gt(0).all()
          and a.period_start.nunique() == a.period_end.nunique() == 1)
    check("Ledger keys are unique and known", a.product_id.is_unique and a.product_id.isin(d.product_id).all())
    values = a[cols[3:]].apply(pd.to_numeric, errors="raise")
    check("Ledger amounts are finite and nonnegative", np.isfinite(values).all().all() and values.ge(0).all().all())
    a[cols[3:]] = values
    a["product_name"] = a.product_id.map(d[d.window.eq(PRIMARY)].set_index("product_id").product_name)
    avg = (a.opening_inventory + a.closing_inventory) / 2
    a["average_inventory"] = avg
    a["period_turnover"] = a.cogs / avg.where(avg.gt(0))
    a["annualized_turnover"] = a.period_turnover * 365 / a.period_days
    a["inventory_days"] = a.period_days / a.period_turnover.where(a.period_turnover.gt(0))
    a["status"] = np.select([avg.eq(0), a.cogs.eq(0)], ["Zero average inventory", "Zero COGS"], default="Calculated")
    ok = a.status.eq("Calculated")
    check("Ledger days identity", same((a.inventory_days * a.period_turnover)[ok], a.period_days[ok]))
    outputs["accounting"] = a[result]


def main():
    validation = TABLES / "17_turnover_validation.csv"
    # A failed rerun must never leave a passing status for stale reports.
    validation.unlink(missing_ok=True)
    try:
        d = prepare_products()
        outputs["products"] = d
        rollups(d)
        compare_windows(d)
        review(d)
        policy_analysis(d)
        accounting(d)
        for label, frame in outputs.items():
            check("Finite or blank output " + label, not np.isinf(frame.select_dtypes(include="number")).any().any())
        for label, frame in outputs.items():
            target = TABLES / f"17_turnover_{label}.csv"
            frame.to_csv(target, index=False, encoding="utf-8-sig", float_format="%.8f")
            print(f"{target.name}  {len(frame):,} rows")
    except Exception:
        checks.append({"check": "Stage execution completed", "status": "FAIL"})
        raise
    finally:
        pd.DataFrame(checks).to_csv(validation, index=False, encoding="utf-8-sig")
    print(f"Stage 17 complete. {len(checks)} checks passed.")
    print(outputs["summary"].round(3).to_string(index=False))


if __name__ == "__main__":
    main()
