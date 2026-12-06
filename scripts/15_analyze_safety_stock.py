"""Stage 15: illustrative safety stock and reorder point scenarios."""
from pathlib import Path
from statistics import NormalDist
import math
import re

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
RAW = ROOT / "dataset" / "processed" / "transaction_history.csv"

# Calendar dates, not business days. The recent tail has unequal stream coverage.
WINDOWS = {
    "Coverage check 10 months": ("2013-08-01", "2014-05-31"),
    "Recent 12 months": ("2013-08-01", "2014-07-31"),
}
PRIMARY = "Coverage check 10 months"
BASE_LEAD = 14
SERVICE_LEVELS = (0.90, 0.95, 0.99)
BASE_SERVICE = 0.95
MIN_ACTIVE_DAYS = 30
MIN_ACTIVE_MONTHS = 6
LEAD_SCENARIOS = {"Short hypothetical 7d": 7, "Baseline 14d": BASE_LEAD,
                  "Long hypothetical 21d": 21}
BASE_SCENARIO = "Baseline 14d"
checks = []


def check(name, passed):
    checks.append({"check": name, "status": "PASS" if bool(passed) else "FAIL"})
    return bool(passed)


def require(name, passed):
    if not check(name, passed):
        raise ValueError(f"Validation failed: {name}")


def read_report(name):
    path = TABLES / name
    if not path.exists():
        raise FileNotFoundError(f"Missing {path}. Run the preceding stage first.")
    return pd.read_csv(path, encoding="utf-8-sig")


def save(df, name):
    df.to_csv(TABLES / name, index=False, encoding="utf-8-sig", float_format="%.8f")
    print(f"Saved {name}: {len(df):,} rows")


def load_transactions():
    if not RAW.exists():
        raise FileNotFoundError(f"Missing {RAW}. Run scripts/14_export_transaction_history.py first.")
    raw = pd.read_csv(RAW, encoding="utf-8-sig", low_memory=False)
    # Accept both the exported snake_case aliases and SQL Server names.
    def key(name):
        return re.sub(r"[^a-z0-9]", "", str(name).lower())
    aliases = {
        "transactionid": "transaction_id", "productid": "product_id",
        "transactiondate": "transaction_date", "transactiontype": "transaction_type",
        "quantity": "quantity", "sourcetable": "source_table",
        "source": "source_table", "transactionsourcetable": "source_table",
    }
    raw = raw.rename(columns={c: aliases.get(key(c), c) for c in raw.columns})
    needed = ["transaction_id", "product_id", "transaction_date",
              "transaction_type", "quantity", "source_table"]
    require("Required raw transaction columns", set(needed).issubset(raw.columns))
    raw = raw[needed].copy()
    for col in ["transaction_id", "product_id", "quantity"]:
        raw[col] = pd.to_numeric(raw[col], errors="coerce")
        require(f"Valid integral {col}", raw[col].notna().all() and
                np.isfinite(raw[col]).all() and (raw[col] % 1 == 0).all() and
                (raw[col] > 0).all())
        raw[col] = raw[col].astype("int64")
    raw["transaction_date"] = pd.to_datetime(raw.transaction_date, errors="coerce").dt.normalize()
    require("Valid transaction dates", raw.transaction_date.notna().all())
    raw["transaction_type"] = raw.transaction_type.astype(str).str.strip().str.upper()
    source = raw.source_table.astype(str).str.strip().str.lower()
    raw["source_table"] = np.select(
        [source.str.contains("archive"), source.eq("current") | source.str.contains("transactionhistory")],
        ["Archive", "Current"], default="Unknown")
    require("Known source tables", set(raw.source_table) == {"Archive", "Current"})
    require("Known transaction types", set(raw.transaction_type) == {"P", "S", "W"})
    require("Unique transaction IDs", not raw.transaction_id.duplicated().any())
    return raw


def reconcile(raw, product, grid, source):
    require("All raw products in master", raw.product_id.isin(product.product_id).all())
    actual = raw.groupby(["source_table", "transaction_type"]).agg(
        row_count=("quantity", "size"), total_quantity=("quantity", "sum"),
        first_date=("transaction_date", "min"), last_date=("transaction_date", "max")
    ).reset_index()
    keys = ["source_table", "transaction_type"]
    require("Unique source control keys", not source.duplicated(keys).any())
    joined = actual.merge(source, on=keys, suffixes=("_raw", "_reported"), how="outer", indicator=True)
    require("Source/type groups match stage 14", joined._merge.eq("both").all())
    for col in ["row_count", "total_quantity", "first_date", "last_date"]:
        a = joined[f"{col}_raw"]
        b = joined[f"{col}_reported"]
        c = joined[f"{col}_sql"]
        if col.endswith("date"):
            b, c = pd.to_datetime(b), pd.to_datetime(c)
        require(f"Raw vs stage 14 and SQL: {col}", a.eq(b).all() and a.eq(c).all())
    raw["month"] = raw.transaction_date.dt.strftime("%Y-%m")
    keys = ["product_id", "transaction_type", "month"]
    require("Unique monthly grid keys", not grid.duplicated(keys).any())
    months = sorted(grid.month.unique())
    require("Monthly grid covers every product/type/month", len(grid) == len(product) * 3 * len(months)
            and set(grid.product_id) == set(product.product_id) and set(grid.transaction_type) == {"P", "S", "W"}
            and months == pd.period_range("2011-05", "2014-07", freq="M").astype(str).tolist())
    grouped = raw[raw.month.isin(months)].groupby(keys).quantity.agg(
        raw_quantity="sum", raw_count="size").reset_index()
    matched = grid.merge(grouped, on=keys, how="outer", indicator=True)
    require("No unexpected raw monthly keys", not matched._merge.eq("right_only").any())
    require("Monthly quantities reconcile", matched.quantity.eq(matched.raw_quantity.fillna(0)).all())
    require("Monthly transaction counts reconcile", matched.transaction_count.eq(matched.raw_count.fillna(0)).all())


def get_product_data(xyz, coverage):
    cols = ["product_id", "product_name", "category_name", "supply_type", "goods_type",
            "inventory_class", "purchase_class", "abc_xyz", "xyz_class", "stock_quantity",
            "has_inventory_record", "safety_stock_level", "reorder_point", "standard_cost",
            "estimated_inventory_value", "historical_purchase_value", "below_safety_stock",
            "below_reorder_point"]
    product = xyz.loc[(xyz.window == "Recent 12 months") & (xyz.transaction_type == "S"), cols].copy()
    require("504 unique products in sales master", len(product) == 504 and product.product_id.is_unique)
    product = product.rename(columns={"abc_xyz": "recent_abc_xyz", "xyz_class": "recent_sales_xyz"})
    short = coverage[coverage.transaction_type == "S"][["product_id", "coverage_window_class"]]
    require("Coverage sensitivity sales keys", short.product_id.is_unique and
            set(short.product_id) == set(product.product_id))
    product = product.merge(short.rename(columns={"coverage_window_class": "coverage_sales_xyz"}),
                            on="product_id", validate="one_to_one")
    has = product.has_inventory_record.eq(1)
    require("Inventory coverage flags are binary", product.has_inventory_record.isin([0, 1]).all())
    require("Known quantities nonnegative; missing stock remains missing",
            product.loc[has, "stock_quantity"].notna().all() and
            product.loc[has, "stock_quantity"].ge(0).all() and
            product.loc[~has, "stock_quantity"].isna().all())
    require("Stock thresholds valid", product[["safety_stock_level", "reorder_point"]].notna().all().all()
            and product[["safety_stock_level", "reorder_point"]].ge(0).all().all())
    require("Supply types recognized", product.supply_type.isin(["Purchased", "Manufactured"]).all())
    return product.sort_values("product_id").reset_index(drop=True)


def reconcile_inventory(product, inventory):
    fields = ["stock_quantity", "has_inventory_record", "safety_stock_level", "reorder_point",
              "standard_cost", "estimated_inventory_value", "below_safety_stock", "below_reorder_point"]
    require("Stage 12 product keys match stage 14", inventory.product_id.is_unique and
            set(inventory.product_id) == set(product.product_id))
    a = product.set_index("product_id")[fields].sort_index()
    b = inventory.set_index("product_id")[fields].sort_index()
    for col in fields:
        require(f"Stage 12 vs 14: {col}", np.allclose(a[col], b[col], equal_nan=True,
                rtol=0, atol=1e-6))


def lead_assumptions(product, supplier, timing_summary):
    interval = timing_summary[(timing_summary.scope == "Completed orders") &
                              (timing_summary.metric == "planned_due_days")]
    require("Stage 11 completed planned receipt median is 14 days",
            len(interval) == 1 and interval.median_days.eq(BASE_LEAD).all()
            and interval.min_days.eq(BASE_LEAD).all() and interval.max_days.eq(BASE_LEAD).all())
    completed = supplier[supplier.scope == "Completed orders"].copy()
    require("Completed supplier/product keys unique", not completed.duplicated(["vendor_id", "product_id"]).any())
    eligible = completed[(completed.reference_lead_days > 0) &
                         completed.valid_gap_lines.gt(0)].copy()
    require("Completed reference products known", eligible.product_id.isin(product.product_id).all())
    require("Valid positive integer reference lead times", eligible.reference_lead_days.notna().all() and
            eligible.reference_lead_days.mod(1).eq(0).all())
    stats = eligible.groupby("product_id").reference_lead_days.agg(
        reference_pairs="size", reference_min_days="min",
        reference_median_days="median", reference_max_days="max").reset_index()
    lead = product[["product_id", "product_name", "supply_type"]].merge(stats, on="product_id", how="left")
    lead["reference_pairs"] = lead.reference_pairs.fillna(0).astype(int)
    lead["reference_median_rounded_days"] = np.ceil(lead.reference_median_days)
    lead["baseline_lead_days"] = BASE_LEAD
    lead["baseline_basis"] = np.where(lead.supply_type.eq("Purchased"),
        "Portfolio planned receipt interval; not actual lead time",
        "Hypothetical manufactured replenishment interval")
    lead["reference_scenario_available"] = (
        lead.supply_type.eq("Purchased") & lead.reference_pairs.gt(0)).astype(int)
    lead["reference_basis"] = np.where(lead.reference_scenario_available.eq(1),
        "Unweighted references across observed completed-order supplier-product pairs",
        "No applicable supplier reference scenario")
    return lead


def build_profiles(raw, product):
    profiles, calendars, daily = [], [], {}
    for window, (start, end) in WINDOWS.items():
        dates = pd.date_range(start, end)
        within = raw[raw.transaction_date.between(start, end)]
        for t in ["S", "P", "W"]:
            stream = within[within.transaction_type.eq(t)]
            full_stream = raw[raw.transaction_type.eq(t)]
            calendars.append({
                "window": window, "transaction_type": t, "start_date": start, "end_date": end,
                "calendar_days": len(dates), "transaction_rows": len(stream),
                "active_products": stream.product_id.nunique(),
                "days_with_any_record": stream.transaction_date.nunique(),
                "zero_record_calendar_days": len(dates)-stream.transaction_date.nunique(),
                "source_first_date": full_stream.transaction_date.min(),
                "source_last_date": full_stream.transaction_date.max(),
                "last_date_before_window_end": int(full_stream.transaction_date.max() < dates[-1]),
            })
        # Only S represents the recorded sales-demand proxy. Do not mix P/W.
        sales = within[within.transaction_type.eq("S")]
        pivot = sales.groupby(["product_id", "transaction_date"]).quantity.sum().unstack()
        pivot = pivot.reindex(index=product.product_id, columns=dates).fillna(0).astype("int64")
        require(f"{window}: daily total matches sales source", pivot.to_numpy().sum() == sales.quantity.sum())
        require(f"{window}: daily activity grid shape", pivot.shape == (len(product), len(dates)))
        daily[window] = pivot
        active_days = pivot.gt(0).sum(axis=1)
        month_totals = pivot.T.groupby(dates.to_period("M")).sum().T
        active_months = month_totals.gt(0).sum(axis=1)
        mean = pivot.mean(axis=1)
        std = pivot.std(axis=1, ddof=0)
        first = sales.groupby("product_id").transaction_date.min()
        last = sales.groupby("product_id").transaction_date.max()
        frame = pd.DataFrame({
            "product_id": pivot.index, "window": window, "start_date": start, "end_date": end,
            "calendar_days": len(dates), "total_recorded_sales": pivot.sum(axis=1).to_numpy(),
            "positive_days": active_days.to_numpy(), "zero_days": (len(dates)-active_days).to_numpy(),
            "positive_months": active_months.to_numpy(), "mean_daily_sales": mean.to_numpy(),
            "std_daily_sales": std.to_numpy(),
            "daily_cv": (std / mean.replace(0, np.nan)).to_numpy(),
            "daily_adi": (len(dates) / active_days.replace(0, np.nan)).to_numpy(),
            "first_sale_in_window": first.reindex(pivot.index).to_numpy(),
            "last_sale_in_window": last.reindex(pivot.index).to_numpy(),
        })
        frame = frame.merge(product, on="product_id", validate="one_to_one")
        frame["zero_day_share_pct"] = 100 * frame.zero_days / frame.calendar_days
        frame["sales_history_status"] = np.select(
            [frame.total_recorded_sales.eq(0),
             frame.positive_days.lt(MIN_ACTIVE_DAYS) | frame.positive_months.lt(MIN_ACTIVE_MONTHS)],
            ["No recorded sales", "Sparse history"], default="Scenario eligible")
        frame["scenario_eligible"] = frame.sales_history_status.eq("Scenario eligible").astype(int)
        frame["intermittent_daily_activity"] = np.where(
            frame.total_recorded_sales.gt(0), frame.zero_day_share_pct.gt(50).astype(int), np.nan)
        frame["days_of_recorded_sales_coverage"] = (
            frame.stock_quantity / frame.mean_daily_sales.replace(0, np.nan))
        frame["window_sales_xyz"] = (frame.coverage_sales_xyz if window == PRIMARY else frame.recent_sales_xyz)
        monthly_mean = month_totals.mean(axis=1)
        monthly_cv = month_totals.std(axis=1, ddof=0) / monthly_mean.replace(0, np.nan)
        recalculated = np.select([monthly_mean.eq(0), monthly_cv.le(.5), monthly_cv.le(1)],
                                 ["No activity", "X", "Y"], default="Z")
        require(f"{window}: daily-to-monthly sales XYZ reconciles", np.array_equal(
            recalculated, frame.window_sales_xyz.to_numpy()))
        frame["window_abc_xyz"] = np.where(
            frame.inventory_class.isin(["A", "B", "C"]) & frame.window_sales_xyz.isin(["X", "Y", "Z"]),
            frame.inventory_class + frame.window_sales_xyz, "Outside ABC-XYZ grid")
        profiles.append(frame)
    return pd.concat(profiles, ignore_index=True), pd.DataFrame(calendars), daily


def scenarios(profile, lead, daily):
    result = []
    lead = lead.set_index("product_id")
    for row in profile[profile.scenario_eligible.eq(1)].itertuples(index=False):
        ref = lead.loc[row.product_id]
        options = dict(LEAD_SCENARIOS)
        if ref.reference_scenario_available:
            options.update({"Reference minimum": int(ref.reference_min_days),
                            "Reference median rounded up": int(ref.reference_median_rounded_days),
                            "Reference maximum": int(ref.reference_max_days)})
        y = daily[row.window].loc[row.product_id].to_numpy(dtype=float)
        for scenario, days in options.items():
            rolling = np.convolve(y, np.ones(days), mode="valid")
            expected = row.mean_daily_sales * days
            lead_sd = row.std_daily_sales * math.sqrt(days)
            for service in SERVICE_LEVELS:
                z = NormalDist().inv_cdf(service)
                raw_ss = z * lead_sd
                ss = math.ceil(raw_ss)
                rop = math.ceil(expected + raw_ss)
                # Empirical nearest-rank quantile of overlapping observed L-day totals.
                empirical = int(np.sort(rolling)[math.ceil(service * len(rolling)) - 1])
                stock = row.stock_quantity
                known = pd.notna(stock)
                result.append({
                    "product_id": row.product_id, "product_name": row.product_name,
                    "window": row.window, "supply_type": row.supply_type,
                    "inventory_class": row.inventory_class, "window_sales_xyz": row.window_sales_xyz,
                    "window_abc_xyz": row.window_abc_xyz, "lead_scenario": scenario,
                    "lead_days": days, "nominal_cycle_service_level": service, "z_value": z,
                    "mean_daily_sales": row.mean_daily_sales, "std_daily_sales": row.std_daily_sales,
                    "positive_days": row.positive_days, "positive_months": row.positive_months,
                    "intermittent_daily_activity": row.intermittent_daily_activity,
                    "expected_lead_sales": expected, "lead_sales_std_iid": lead_sd,
                    "safety_stock_raw": raw_ss, "calculated_safety_stock": ss,
                    "calculated_reorder_point": rop,
                    "empirical_lead_quantity_quantile": empirical,
                    "rolling_windows": len(rolling),
                    "normal_minus_empirical_rop": rop - empirical,
                    "historical_rolling_share_at_or_below_rop": (rolling <= rop).mean(),
                    "recorded_safety_stock": row.safety_stock_level,
                    "recorded_reorder_point": row.reorder_point,
                    "safety_stock_difference": ss - row.safety_stock_level,
                    "reorder_point_difference": rop - row.reorder_point,
                    "stock_quantity": stock, "has_inventory_record": row.has_inventory_record,
                    "days_of_recorded_sales_coverage": row.days_of_recorded_sales_coverage,
                    "below_calculated_safety_stock": int(stock < ss) if known else np.nan,
                    "below_calculated_reorder_point": int(stock < rop) if known else np.nan,
                    "on_hand_gap_to_calculated_rop": max(rop - stock, 0) if known else np.nan,
                })
    # Explicit schema keeps empty scenarios usable even in a sparse source.
    if not result:
        raise ValueError("No products satisfy the configured scenario eligibility criteria.")
    return pd.DataFrame(result)


def summary(scen):
    out = []
    for keys, sub in scen.groupby(["window", "lead_scenario", "nominal_cycle_service_level"], sort=False):
        covered = sub.has_inventory_record.eq(1)
        below = sub.below_calculated_reorder_point.sum(min_count=1)
        n = int(covered.sum())
        out.append({
            "window": keys[0], "lead_scenario": keys[1], "nominal_cycle_service_level": keys[2],
            "scenario_products": len(sub), "covered_products": n, "missing_stock_products": len(sub)-n,
            "below_calculated_safety_products": sub.below_calculated_safety_stock.sum(min_count=1),
            "below_calculated_reorder_products": below,
            "below_calculated_reorder_pct": 100 * below/n if n else np.nan,
            "calculated_rop_above_recorded_products": sub.reorder_point_difference.gt(0).sum(),
            "median_days_of_sales_coverage": sub.days_of_recorded_sales_coverage.median(),
            "median_historical_rolling_share_at_or_below_rop": sub.historical_rolling_share_at_or_below_rop.median(),
        })
    return pd.DataFrame(out)


def baseline(scen):
    return scen[(scen.lead_scenario == BASE_SCENARIO) &
                np.isclose(scen.nominal_cycle_service_level, BASE_SERVICE)].copy()


def stock_review(profile, scen):
    p = profile[profile.window == PRIMARY].copy()
    b = baseline(scen)
    b = b[b.window == PRIMARY]
    cols = ["product_id", "lead_days", "nominal_cycle_service_level", "calculated_safety_stock",
            "calculated_reorder_point", "empirical_lead_quantity_quantile", "safety_stock_difference",
            "reorder_point_difference", "below_calculated_safety_stock",
            "below_calculated_reorder_point", "on_hand_gap_to_calculated_rop"]
    p = p.merge(b[cols], on="product_id", how="left", validate="one_to_one")
    p["review_focus"] = np.select(
        [p.has_inventory_record.eq(0), p.stock_quantity.eq(0),
         p.sales_history_status.eq("No recorded sales"), p.sales_history_status.eq("Sparse history"),
         p.below_calculated_reorder_point.eq(1), p.below_safety_stock.eq(1),
         p.reorder_point_difference.gt(0)],
        ["Missing inventory record", "Recorded zero stock", "No recorded sales",
         "Sparse sales history", "On-hand below scenario ROP", "Below recorded safety stock",
         "Scenario ROP above recorded threshold"], default="No primary review flag")
    p["policy_review"] = np.select(
        [p.sales_history_status.eq("No recorded sales"),
         p.sales_history_status.eq("Sparse history"),
         p.has_inventory_record.eq(0),
         p.window_sales_xyz.eq("Z") | p.intermittent_daily_activity.eq(1),
         p.window_sales_xyz.eq("Y")],
        ["Investigate lifecycle or other activity; no sales-based threshold",
         "Collect more sales history before threshold modeling",
         "Resolve inventory coverage before stock comparison",
         "Review intermittent or variable activity and alternative demand models",
         "Review variable activity and sensitivity assumptions"],
        default="Review fixed-lead scenario against recorded thresholds")
    p["financial_review"] = np.select(
        [p.inventory_class.eq("A"), p.inventory_class.eq("Zero standard cost"),
         p.inventory_class.eq("No inventory record")],
        ["High estimated inventory value", "Review cost master data", "Inventory value unknown"],
        default="Retain separate financial and operational priorities")
    return p


def window_comparison(profile, scen):
    cols = ["product_id", "sales_history_status", "mean_daily_sales", "std_daily_sales", "window_sales_xyz",
            "days_of_recorded_sales_coverage", "scenario_eligible"]
    b = baseline(scen)[["product_id", "window", "calculated_reorder_point", "calculated_safety_stock"]]
    p = profile.merge(b, on=["product_id", "window"], how="left", validate="one_to_one")
    cols += ["calculated_reorder_point", "calculated_safety_stock"]
    a = p[p.window.eq(PRIMARY)][cols].set_index("product_id").add_suffix("_10m")
    t = p[p.window.ne(PRIMARY)][cols].set_index("product_id").add_suffix("_12m")
    out = a.join(t, how="outer").reset_index()
    out["both_scenario_eligible"] = (out.scenario_eligible_10m.eq(1) & out.scenario_eligible_12m.eq(1)).astype(int)
    out["xyz_class_changed"] = out.window_sales_xyz_10m.ne(out.window_sales_xyz_12m).astype(int)
    out["daily_mean_change_12m_minus_10m"] = out.mean_daily_sales_12m - out.mean_daily_sales_10m
    out["rop_change_12m_minus_10m"] = out.calculated_reorder_point_12m - out.calculated_reorder_point_10m
    out["safety_change_12m_minus_10m"] = out.calculated_safety_stock_12m - out.calculated_safety_stock_10m
    return out


def validate(product, profile, lead, scen, review, comparison):
    require("Profile keys and full product coverage", len(profile) == 2*len(product)
            and not profile.duplicated(["product_id", "window"]).any())
    require("Daily positive/zero days reconcile", (profile.positive_days+profile.zero_days).eq(profile.calendar_days).all())
    require("Mean daily sales reconciles to total", np.allclose(
        profile.mean_daily_sales*profile.calendar_days, profile.total_recorded_sales))
    require("Nonnegative daily standard deviations", profile.std_daily_sales.ge(0).all())
    require("No-sales CV/ADI/coverage undefined", profile.loc[profile.total_recorded_sales.eq(0),
            ["daily_cv", "daily_adi", "days_of_recorded_sales_coverage"]].isna().all().all())
    require("Missing stock coverage undefined", profile.loc[profile.has_inventory_record.eq(0),
            "days_of_recorded_sales_coverage"].isna().all())
    require("Scenario keys unique", not scen.duplicated(
        ["product_id", "window", "lead_scenario", "nominal_cycle_service_level"]).any())
    expected = profile[profile.scenario_eligible.eq(1)].merge(
        lead[["product_id", "reference_scenario_available"]], on="product_id")
    n = int(((3+3*expected.reference_scenario_available)*len(SERVICE_LEVELS)).sum())
    require("Expected scenario row count", len(scen) == n)
    require("Only eligible sales products modeled", set(zip(scen.product_id, scen.window)) ==
            set(zip(expected.product_id, expected.window)))
    require("Nonnegative whole-unit scenario thresholds", scen[["calculated_safety_stock",
            "calculated_reorder_point", "empirical_lead_quantity_quantile"]].ge(0).all().all()
            and scen[["calculated_safety_stock", "calculated_reorder_point"]].mod(1).eq(0).all().all())
    require("Reorder point includes safety stock", scen.calculated_reorder_point.ge(scen.calculated_safety_stock).all())
    require("Safety stock formula", np.allclose(scen.safety_stock_raw, scen.z_value *
            scen.std_daily_sales*np.sqrt(scen.lead_days)))
    require("Whole-unit rounding formulas", np.ceil(scen.safety_stock_raw).eq(scen.calculated_safety_stock).all()
            and np.ceil(scen.expected_lead_sales+scen.safety_stock_raw).eq(scen.calculated_reorder_point).all())
    monotonic = scen.sort_values("nominal_cycle_service_level").groupby(["product_id", "window", "lead_scenario"])
    require("Higher nominal service level cannot lower normal ROP", monotonic.calculated_reorder_point.diff().dropna().ge(0).all())
    require("Higher nominal service level cannot lower empirical quantile", monotonic.empirical_lead_quantity_quantile.diff().dropna().ge(0).all())
    ordered = scen.sort_values("lead_days").groupby(["product_id", "window", "nominal_cycle_service_level"])
    require("Longer fixed lead time cannot lower normal ROP", ordered.calculated_reorder_point.diff().dropna().ge(0).all())
    require("Missing stock never classified below scenario threshold",
            scen.loc[scen.has_inventory_record.eq(0), ["below_calculated_safety_stock",
                 "below_calculated_reorder_point", "on_hand_gap_to_calculated_rop"]].isna().all().all())
    has = scen.has_inventory_record.eq(1)
    require("Strict below-ROP flag", scen.loc[has, "below_calculated_reorder_point"].eq(
            scen.loc[has, "stock_quantity"].lt(scen.loc[has, "calculated_reorder_point"]).astype(int)).all())
    require("Review retains all products", len(review) == len(product) and review.product_id.is_unique)
    require("Ineligible ROP undefined", review.loc[review.scenario_eligible.eq(0), "calculated_reorder_point"].isna().all())
    require("Window comparison population", len(comparison) == len(product) and comparison.product_id.is_unique)
    require("Window-matched model differences only", comparison.loc[comparison.both_scenario_eligible.eq(0),
            "rop_change_12m_minus_10m"].isna().all())


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    for earlier in ["11_lead_time_validation.csv", "12_inventory_validation.csv",
                    "13_abc_validation.csv", "14_xyz_validation.csv", "14_independent_review.csv"]:
        status = read_report(earlier).status.astype(str).str.upper()
        require(f"{earlier}: all prior checks passed", len(status) > 0 and status.eq("PASS").all())
    xyz = read_report("14_product_xyz.csv")
    grid = read_report("14_monthly_product_activity.csv")
    product = get_product_data(xyz, read_report("14_coverage_window_comparison.csv"))
    reconcile_inventory(product, read_report("12_product_stock.csv"))
    raw = load_transactions()
    reconcile(raw, product, grid, read_report("14_transaction_source.csv"))
    supplier = read_report("11_supplier_product_lead_time.csv")
    lead = lead_assumptions(product, supplier, read_report("11_lead_time_summary.csv"))
    profile, calendar, daily = build_profiles(raw, product)
    scen = scenarios(profile, lead, daily)
    review = stock_review(profile, scen)
    comparison = window_comparison(profile, scen)
    validate(product, profile, lead, scen, review, comparison)
    save(calendar, "15_activity_coverage.csv")
    save(profile, "15_daily_demand_profile.csv")
    save(lead, "15_lead_time_assumptions.csv")
    save(scen, "15_replenishment_scenarios.csv")
    save(summary(scen), "15_scenario_summary.csv")
    save(review, "15_stock_threshold_review.csv")
    save(comparison, "15_window_sensitivity.csv")
    print("\nPrimary window sales-history coverage:")
    print(review.sales_history_status.value_counts().to_string())
    print("\nBaseline 14 days, nominal 95% cycle service level:")
    print(summary(scen).query("window == @PRIMARY and lead_scenario == @BASE_SCENARIO and nominal_cycle_service_level == @BASE_SERVICE").to_string(index=False))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        check(f"Stage execution completed: {type(error).__name__}: {error}", False)
        raise
    finally:
        if checks:
            TABLES.mkdir(parents=True, exist_ok=True)
            save(pd.DataFrame(checks), "15_validation.csv")
