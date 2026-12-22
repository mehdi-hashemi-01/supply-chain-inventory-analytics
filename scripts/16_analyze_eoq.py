"""Stage 16: economic order quantity and illustrative replenishment costs."""
from pathlib import Path
import math

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
PRIMARY = "Coverage check 10 months"
SENSITIVITY = "Recent 12 months"

# Illustrative USD costs, not observed ordering or carrying costs.
ORDER_COSTS = (25.0, 50.0, 100.0)
HOLDING_RATES = (0.10, 0.20, 0.30)
BASE_ORDER_COST = 50.0
BASE_HOLDING_RATE = 0.20
ANNUAL_DAYS = 365
POLICY_DAYS = (30, 60)
checks = []


def require(name, condition):
    passed = bool(condition)
    checks.append({"check": name, "status": "PASS" if passed else "FAIL"})
    if not passed:
        raise ValueError(f"Validation failed: {name}")


def read(name):
    path = TABLES / name
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. Run the preceding stages first.")
    return pd.read_csv(path, encoding="utf-8-sig")


def save(frame, name):
    frame.to_csv(TABLES / name, index=False, encoding="utf-8-sig", float_format="%.8f")
    print(f"Saved {name}: {len(frame):,} rows")


def close(a, b):
    return np.allclose(a, b, rtol=1e-8, atol=1e-6, equal_nan=True)


def load_profiles():
    profile = read("15_daily_demand_profile.csv")
    stock = read("12_product_stock.csv")
    prior = read("15_replenishment_scenarios.csv")
    spend = read("08_product_spend.csv")
    require("Stage 15 product-window keys unique", not profile.duplicated(["product_id", "window"]).any())
    require("Two complete 504-product windows", set(profile.window) == {PRIMARY, SENSITIVITY}
            and profile.groupby("window").product_id.nunique().eq(504).all() and len(profile) == 1008)
    require("Stock master product keys", len(stock) == 504 and stock.product_id.is_unique
            and set(stock.product_id) == set(profile.product_id))
    require("Valid quantities and costs", profile.total_recorded_sales.ge(0).all()
            and profile.total_recorded_sales.mod(1).eq(0).all()
            and profile.standard_cost.ge(0).all() and profile.calendar_days.gt(0).all()
            and np.isfinite(profile[["total_recorded_sales", "standard_cost", "calendar_days"]]).all().all())
    require("Window calendar lengths", profile.calendar_days.eq(profile.window.map({PRIMARY: 304, SENSITIVITY: 365})).all())
    require("Calendar day count matches dates", profile.calendar_days.eq(
        (pd.to_datetime(profile.end_date) - pd.to_datetime(profile.start_date)).dt.days + 1).all())
    require("Daily mean agrees with sales total", close(profile.mean_daily_sales, profile.total_recorded_sales / profile.calendar_days))
    require("Stage 15 history screen", profile.scenario_eligible.eq(
        (profile.positive_days.ge(30) & profile.positive_months.ge(6)).astype(int)).all())
    require("Valid supply types", profile.supply_type.isin(["Manufactured", "Purchased"]).all())
    require("Valid inventory coverage", profile.has_inventory_record.isin([0, 1]).all()
            and profile.loc[profile.has_inventory_record.eq(1), "stock_quantity"].ge(0).all()
            and profile.loc[profile.has_inventory_record.eq(0), "stock_quantity"].isna().all())
    merged = profile.merge(stock, on="product_id", suffixes=("", "_source"), validate="many_to_one")
    for col in ["standard_cost", "stock_quantity", "has_inventory_record", "safety_stock_level", "reorder_point"]:
        require(f"Stage 12 matches stage 15: {col}", close(merged[col], merged[f"{col}_source"]))
    for col in ["product_name", "supply_type", "goods_type"]:
        require(f"Stage 12 matches stage 15: {col}", merged[col].eq(merged[f"{col}_source"]).all())

    baseline = prior[(prior.lead_scenario == "Baseline 14d") &
                     np.isclose(prior.nominal_cycle_service_level, 0.95)].copy()
    require("Stage 15 baseline keys unique", not baseline.duplicated(["product_id", "window"]).any())
    require("Baseline matches eligible pairs", set(zip(baseline.product_id, baseline.window)) ==
            set(zip(profile.loc[profile.scenario_eligible.eq(1), "product_id"],
                    profile.loc[profile.scenario_eligible.eq(1), "window"])))
    require("Baseline lead and service assumptions", baseline.lead_days.eq(14).all())
    cols = ["product_id", "window", "calculated_safety_stock", "calculated_reorder_point",
            "below_calculated_reorder_point"]
    profile = profile.merge(baseline[cols], on=["product_id", "window"], how="left", validate="one_to_one")
    require("Scenario thresholds valid", profile.loc[profile.scenario_eligible.eq(1),
            "calculated_safety_stock"].ge(0).all() and profile.loc[profile.scenario_eligible.eq(1),
            "calculated_reorder_point"].ge(profile.loc[profile.scenario_eligible.eq(1),
            "calculated_safety_stock"]).all())
    require("Baseline thresholds undefined outside screen", profile.loc[profile.scenario_eligible.eq(0),
            ["calculated_safety_stock", "calculated_reorder_point"]].isna().all().all())
    require("Baseline stock flags reconcile", profile.loc[profile.scenario_eligible.eq(1) & profile.has_inventory_record.eq(1),
            "below_calculated_reorder_point"].eq(profile.loc[profile.scenario_eligible.eq(1) &
            profile.has_inventory_record.eq(1), "stock_quantity"].lt(profile.loc[profile.scenario_eligible.eq(1) &
            profile.has_inventory_record.eq(1), "calculated_reorder_point"]).astype(int)).all())

    # Historical completed PO line quantities are context, not comparable order policy costs.
    completed = spend[spend.scope.eq("Completed orders")].copy()
    require("Completed spend product keys unique", completed.product_id.is_unique
            and completed.product_id.isin(stock.product_id).all() and len(completed) == 211)
    require("Completed spend positive line counts and quantities", completed.line_count.gt(0).all()
            and completed.ordered_quantity.gt(0).all() and completed.order_count.gt(0).all())
    completed = completed[["product_id", "line_count", "order_count", "ordered_quantity", "ordered_line_value"]]
    completed = completed.rename(columns={c: "historical_completed_" + c for c in completed if c != "product_id"})
    profile = profile.merge(completed, on="product_id", how="left", validate="many_to_one")
    profile["historical_completed_mean_line_quantity"] = (
        profile.historical_completed_ordered_quantity / profile.historical_completed_line_count)
    profile["has_completed_purchase_history"] = profile.historical_completed_line_count.notna().astype(int)
    require("Completed historical line value agrees with stage 15", close(
        profile.historical_completed_ordered_line_value.fillna(0), profile.historical_purchase_value))

    profile["annualized_recorded_sales"] = profile.total_recorded_sales / profile.calendar_days * ANNUAL_DAYS
    profile["positive_standard_cost"] = profile.standard_cost.gt(0).astype(int)
    profile["eoq_status"] = np.select(
        [profile.supply_type.ne("Purchased"), profile.total_recorded_sales.eq(0),
         profile.scenario_eligible.ne(1), profile.standard_cost.le(0)],
        ["Manufactured: separate production model", "Purchased: no recorded sales",
         "Purchased: sparse sales history", "Purchased: nonpositive standard cost"],
        default="EOQ eligible")
    profile["eoq_eligible"] = profile.eoq_status.eq("EOQ eligible").astype(int)
    require("Eligible products have positive annual sales and unit cost",
            profile.loc[profile.eoq_eligible.eq(1), ["annualized_recorded_sales", "standard_cost"]].gt(0).all().all())
    require("EOQ eligibility precisely matches all gates", profile.eoq_eligible.eq(
        (profile.supply_type.eq("Purchased") & profile.scenario_eligible.eq(1) &
         profile.total_recorded_sales.gt(0) & profile.standard_cost.gt(0)).astype(int)).all())
    return profile.sort_values(["window", "product_id"]).reset_index(drop=True)


def relevant_cost(demand, order_cost, holding_cost, q):
    return demand / q * order_cost + q / 2 * holding_cost


def integer_eoq(demand, order_cost, holding_cost):
    continuous = math.sqrt(2 * demand * order_cost / holding_cost)
    low, high = max(1, math.floor(continuous)), max(1, math.ceil(continuous))
    q = min((low, high), key=lambda x: (relevant_cost(demand, order_cost, holding_cost, x), x))
    return continuous, q


def costs(demand, order_cost, holding_cost, quantity, safety_stock):
    ordering = demand / quantity * order_cost
    cycle = quantity / 2 * holding_cost
    safety = safety_stock * holding_cost
    return {
        "annual_order_equivalents": demand / quantity,
        "cycle_days": ANNUAL_DAYS * quantity / demand,
        "average_cycle_stock": quantity / 2,
        "average_stock_with_buffer": quantity / 2 + safety_stock,
        "annual_ordering_cost": ordering,
        "annual_cycle_holding_cost": cycle,
        "annual_safety_holding_cost": safety,
        "annual_cycle_relevant_cost": ordering + cycle,
        "annual_relevant_cost_with_buffer": ordering + cycle + safety,
    }


def build_scenarios(profile):
    rows = []
    for p in profile[profile.eoq_eligible.eq(1)].itertuples(index=False):
        for order_cost in ORDER_COSTS:
            for rate in HOLDING_RATES:
                d, c, ss = p.annualized_recorded_sales, p.standard_cost, p.calculated_safety_stock
                h = c * rate
                continuous, q = integer_eoq(d, order_cost, h)
                rows.append({
                    "product_id": p.product_id, "product_name": p.product_name, "window": p.window,
                    "category_name": p.category_name, "inventory_class": p.inventory_class,
                    "window_sales_xyz": p.window_sales_xyz, "annualized_recorded_sales": d,
                    "total_recorded_sales": p.total_recorded_sales, "calendar_days": p.calendar_days,
                    "standard_cost": c, "assumed_order_cost": order_cost, "assumed_holding_rate": rate,
                    "annual_holding_cost_per_unit": h, "eoq_continuous": continuous,
                    "eoq_integer": q, "continuous_min_cycle_cost": math.sqrt(2 * d * order_cost * h),
                    "modeled_safety_stock": ss, "modeled_reorder_point": p.calculated_reorder_point,
                    "stock_quantity": p.stock_quantity, "below_modeled_reorder_point": p.below_calculated_reorder_point,
                    **costs(d, order_cost, h, q, ss),
                })
    return pd.DataFrame(rows)


def baseline_rows(scenarios):
    return scenarios[np.isclose(scenarios.assumed_order_cost, BASE_ORDER_COST) &
                     np.isclose(scenarios.assumed_holding_rate, BASE_HOLDING_RATE)].copy()


def scenario_summary(scenarios):
    return scenarios.groupby(["window", "assumed_order_cost", "assumed_holding_rate"], as_index=False).agg(
        eligible_products=("product_id", "size"), median_eoq=("eoq_integer", "median"),
        median_annual_order_equivalents=("annual_order_equivalents", "median"),
        median_cycle_days=("cycle_days", "median"),
        modeled_annual_ordering_cost=("annual_ordering_cost", "sum"),
        modeled_annual_cycle_holding_cost=("annual_cycle_holding_cost", "sum"),
        modeled_annual_safety_holding_cost=("annual_safety_holding_cost", "sum"),
        modeled_annual_cycle_relevant_cost=("annual_cycle_relevant_cost", "sum"),
        modeled_annual_relevant_cost_with_buffer=("annual_relevant_cost_with_buffer", "sum"))


def compare_policies(baseline):
    rows = []
    for p in baseline.itertuples(index=False):
        options = {"Integer EOQ": p.eoq_integer}
        for days in POLICY_DAYS:
            options[f"{days}-day sales lot"] = max(1, (int(p.total_recorded_sales) * days + int(p.calendar_days) - 1) // int(p.calendar_days))
        for policy, quantity in options.items():
            result = costs(p.annualized_recorded_sales, p.assumed_order_cost,
                           p.annual_holding_cost_per_unit, quantity, p.modeled_safety_stock)
            rows.append({
                "product_id": p.product_id, "product_name": p.product_name, "window": p.window,
                "policy": policy, "lot_quantity": quantity,
                "annualized_recorded_sales": p.annualized_recorded_sales,
                "assumed_order_cost": p.assumed_order_cost, "annual_holding_cost_per_unit": p.annual_holding_cost_per_unit,
                "modeled_safety_stock": p.modeled_safety_stock, **result,
                "cycle_cost_difference_vs_eoq": result["annual_cycle_relevant_cost"] - p.annual_cycle_relevant_cost,
                "cycle_cost_difference_pct_vs_eoq": 100 * (result["annual_cycle_relevant_cost"] /
                                                           p.annual_cycle_relevant_cost - 1),
            })
    return pd.DataFrame(rows)


def build_review(profile, baseline):
    fields = ["product_id", "window", "assumed_order_cost", "assumed_holding_rate", "eoq_continuous", "eoq_integer", "annual_order_equivalents",
              "cycle_days", "annual_ordering_cost", "annual_cycle_holding_cost", "annual_safety_holding_cost",
              "annual_cycle_relevant_cost", "annual_relevant_cost_with_buffer"]
    return profile.merge(baseline[fields], on=["product_id", "window"], how="left", validate="one_to_one")


def compare_windows(review):
    cols = ["product_id", "eoq_status", "eoq_eligible", "annualized_recorded_sales", "eoq_integer",
            "annual_cycle_relevant_cost", "annual_relevant_cost_with_buffer", "calculated_reorder_point"]
    left = review[review.window.eq(PRIMARY)][cols].set_index("product_id").add_suffix("_10m")
    right = review[review.window.eq(SENSITIVITY)][cols].set_index("product_id").add_suffix("_12m")
    comparison = left.join(right, how="outer").reset_index()
    matched = comparison.eoq_eligible_10m.eq(1) & comparison.eoq_eligible_12m.eq(1)
    comparison["both_eoq_eligible"] = matched.astype(int)
    comparison["eoq_change_12m_minus_10m"] = (comparison.eoq_integer_12m - comparison.eoq_integer_10m).where(matched)
    comparison["eoq_change_pct"] = (100 * comparison.eoq_change_12m_minus_10m / comparison.eoq_integer_10m).where(matched)
    comparison["cycle_cost_change_12m_minus_10m"] = (comparison.annual_cycle_relevant_cost_12m -
                                                    comparison.annual_cycle_relevant_cost_10m).where(matched)
    return comparison


def build_curves(baseline):
    # Three highest annualized sales quantities make the selection reproducible.
    examples = baseline[baseline.window.eq(PRIMARY)].sort_values(
        ["annualized_recorded_sales", "product_id"], ascending=[False, True]).head(3)
    rows = []
    for p in examples.itertuples(index=False):
        lots = sorted(set([max(1, int(round(p.eoq_integer * f))) for f in np.linspace(.20, 3.0, 57)] + [p.eoq_integer]))
        for q in lots:
            result = costs(p.annualized_recorded_sales, p.assumed_order_cost,
                           p.annual_holding_cost_per_unit, q, p.modeled_safety_stock)
            rows.append({"product_id": p.product_id, "product_name": p.product_name, "lot_quantity": q,
                         "eoq_integer": p.eoq_integer, "lot_to_eoq_ratio": q / p.eoq_integer,
                         "is_eoq": int(q == p.eoq_integer), **result})
    return pd.DataFrame(rows)


def validate(profile, s, summary, policies, review, comparison, curves):
    keys = ["product_id", "window", "assumed_order_cost", "assumed_holding_rate"]
    require("Scenario grain unique", not s.duplicated(keys).any())
    require("Exact scenario population", len(s) == profile.eoq_eligible.sum() * len(ORDER_COSTS) * len(HOLDING_RATES))
    require("All and only eligible products modeled", set(zip(s.product_id, s.window)) ==
            set(zip(profile.loc[profile.eoq_eligible.eq(1), "product_id"], profile.loc[profile.eoq_eligible.eq(1), "window"])))
    require("EOQ integer positive", s.eoq_integer.ge(1).all() and s.eoq_integer.mod(1).eq(0).all())
    require("Annual holding cost formula", close(s.annual_holding_cost_per_unit, s.standard_cost * s.assumed_holding_rate))
    require("Continuous EOQ formula", close(s.eoq_continuous, np.sqrt(2 * s.annualized_recorded_sales *
                                                                     s.assumed_order_cost / s.annual_holding_cost_per_unit)))
    require("Continuous optimum cost formula", close(s.continuous_min_cycle_cost,
            np.sqrt(2 * s.annualized_recorded_sales * s.assumed_order_cost * s.annual_holding_cost_per_unit)))
    require("Order equivalence formula", close(s.annual_order_equivalents, s.annualized_recorded_sales / s.eoq_integer))
    require("Order cost formula", close(s.annual_ordering_cost, s.annual_order_equivalents * s.assumed_order_cost))
    require("Cycle holding cost formula", close(s.annual_cycle_holding_cost, s.eoq_integer / 2 * s.annual_holding_cost_per_unit))
    require("Buffer cost formula", close(s.annual_safety_holding_cost, s.modeled_safety_stock * s.annual_holding_cost_per_unit))
    require("Total cost reconciles", close(s.annual_relevant_cost_with_buffer,
            s.annual_ordering_cost + s.annual_cycle_holding_cost + s.annual_safety_holding_cost))
    require("Integer cost not below continuous bound", s.annual_cycle_relevant_cost.ge(s.continuous_min_cycle_cost - 1e-7).all())
    for delta in [-1, 1]:
        q = (s.eoq_integer + delta).clip(lower=1)
        neighbor = relevant_cost(s.annualized_recorded_sales, s.assumed_order_cost, s.annual_holding_cost_per_unit, q)
        require(f"Integer optimum vs neighbor {delta:+d}", s.annual_cycle_relevant_cost.le(neighbor + 1e-7).all())
    require("Order-cost sensitivity monotonic",
            s.sort_values("assumed_order_cost").groupby(["product_id", "window", "assumed_holding_rate"]).eoq_continuous.diff().dropna().ge(0).all())
    require("Holding-rate sensitivity monotonic",
            s.sort_values("assumed_holding_rate").groupby(["product_id", "window", "assumed_order_cost"]).eoq_continuous.diff().dropna().le(0).all())
    require("Summary grain and count", len(summary) == 2 * len(ORDER_COSTS) * len(HOLDING_RATES)
            and summary.eligible_products.sum() == len(s))
    require("Summary portfolio costs reconcile", close(summary.modeled_annual_relevant_cost_with_buffer.sum(),
            s.annual_relevant_cost_with_buffer.sum()))
    require("Policy comparison grain", not policies.duplicated(["product_id", "window", "policy"]).any()
            and len(policies) == len(baseline_rows(s)) * (1 + len(POLICY_DAYS)))
    require("EOQ no more costly than fixed-day lots under same assumptions",
            policies.cycle_cost_difference_vs_eoq.ge(-1e-7).all())
    require("Full product review", len(review) == 1008 and not review.duplicated(["product_id", "window"]).any())
    require("Ineligible model quantities and costs stay missing", review.loc[review.eoq_eligible.eq(0),
            ["eoq_integer", "annual_cycle_relevant_cost", "annual_relevant_cost_with_buffer"]].isna().all().all())
    require("Window comparison retains 504 products", len(comparison) == 504 and comparison.product_id.is_unique)
    require("Unmatched window differences stay missing", comparison.loc[comparison.both_eoq_eligible.eq(0),
            "eoq_change_12m_minus_10m"].isna().all())
    require("Cost curves contain exact integer optimum", curves.groupby("product_id").is_eoq.sum().eq(1).all())


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    require("Positive scenario assumptions", all(x > 0 for x in ORDER_COSTS + HOLDING_RATES))
    require("Unique configured scenarios", len(set(ORDER_COSTS)) == len(ORDER_COSTS) and len(set(HOLDING_RATES)) == len(HOLDING_RATES))
    require("Baseline belongs to grid", BASE_ORDER_COST in ORDER_COSTS and BASE_HOLDING_RATE in HOLDING_RATES)
    for name in ["08_spend_validation.csv", "12_inventory_validation.csv", "15_validation.csv"]:
        status = read(name).status.astype(str).str.upper()
        require(f"{name}: all checks pass", len(status) > 0 and status.eq("PASS").all())
    profile = load_profiles()
    require("At least one eligible product per window", profile.groupby("window").eoq_eligible.sum().gt(0).all())
    scenarios = build_scenarios(profile)
    baseline = baseline_rows(scenarios)
    summary = scenario_summary(scenarios)
    policies = compare_policies(baseline)
    review = build_review(profile, baseline)
    comparison = compare_windows(review)
    curves = build_curves(baseline)
    validate(profile, scenarios, summary, policies, review, comparison, curves)
    eligibility = profile.groupby(["window", "eoq_status"], as_index=False).product_id.nunique().rename(columns={"product_id": "products"})
    for frame, name in [(eligibility, "16_eoq_eligibility.csv"), (review, "16_eoq_product_review.csv"),
                        (scenarios, "16_eoq_scenarios.csv"), (summary, "16_eoq_scenario_summary.csv"),
                        (policies, "16_eoq_policy_comparison.csv"), (comparison, "16_eoq_window_sensitivity.csv"),
                        (curves, "16_eoq_cost_curve.csv")]:
        save(frame, name)
    save(pd.DataFrame(checks), "16_eoq_validation.csv")
    print(f"Validation: {len(checks)}/{len(checks)} PASS")
    print(eligibility.to_string(index=False))
    print("All costs are hypothetical; no real savings or order recommendations are established.")


if __name__ == "__main__":
    try:
        main()
    except Exception:
        TABLES.mkdir(parents=True, exist_ok=True)
        if checks and checks[-1]["status"] != "FAIL":
            checks.append({"check": "Analysis completed successfully", "status": "FAIL"})
        save(pd.DataFrame(checks), "16_eoq_validation.csv")
        raise
