"""Stage 22 — monthly recorded-sales forecasts and inventory planning."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
REF = ROOT / "reference" / "22_inputs"
MODE = "auto"  # auto, project, reference
CUTOFF = "2014-05"
SELECT_MONTHS = pd.period_range("2013-10", "2014-01", freq="M")
TEST_MONTHS = pd.period_range("2014-02", CUTOFF, freq="M")
FUTURE = pd.period_range("2014-06", periods=3, freq="M")
MODELS = ["Naive", "MA3", "SES", "Seasonal naive", "Holt-Winters",
          "SARIMA(1,0,0)(0,1,0)[12]", "Croston", "SBA"]
SCENARIOS = {"Baseline": (1, 14), "Low demand": (.8, 14),
             "High demand": (1.2, 14), "Supply delay": (1, 21),
             "Severe delay": (1, 28), "Combined stress": (1.2, 28)}
REVIEW_DAYS = 7
BUFFER_MULTIPLIER = 1.645  # illustrative, not a calibrated service level
FILES = ["14_monthly_product_activity", "14_activity_calendar",
         "14_xyz_validation", "19_inventory_risk", "19_target_inventory",
         "19_inventory_validation"]
checks = []


def save(name, data):
    data.to_csv(TABLES / ("22_" + name + ".csv"), index=False,
                encoding="utf-8-sig", float_format="%.8f")


def check(name, condition):
    checks.append({"check": name, "status": "PASS" if condition else "FAIL"})
    save("validation", pd.DataFrame(checks))
    if not condition:
        raise ValueError(name)


def trim(y):
    positive = np.flatnonzero(y > 0)
    return y[positive[0]:] if len(positive) else np.array([])


def forecast(y, model, h=1):
    # Fixed parameters avoid optimizing hyperparameters on a tiny sample.
    y = trim(np.asarray(y, dtype=float))
    n = len(y)
    if n < 4:
        return None
    if model == "Naive":
        f = np.repeat(y[-1], h)
    elif model == "MA3":
        f = np.repeat(y[-3:].mean(), h)
    elif model == "SES":
        level = y[0]
        for value in y[1:]:
            level = .3 * value + .7 * level
        f = np.repeat(level, h)
    elif model == "Seasonal naive":
        if n < 12:
            return None
        f = np.resize(y[-12:], h)
    elif model == "Holt-Winters":
        if n < 24:
            return None
        # Additive seasonality, initialized from two complete cycles.
        level = y[:12].mean()
        trend = (y[12:24].mean() - level) / 12
        season = list(y[:12] - level)
        for i in range(12, n):
            old = level
            s = season[i % 12]
            level = .3 * (y[i] - s) + .7 * (level + trend)
            trend = .1 * (level - old) + .9 * trend
            season[i % 12] = .2 * (y[i] - level) + .8 * s
        f = np.array([level + (j + 1) * trend + season[(n + j) % 12]
                      for j in range(h)])
    elif model.startswith("SARIMA"):
        if n < 26:
            return None
        # Conditional least squares for AR(1) on 12-month differences.
        d = y[12:] - y[:-12]
        x, target = d[:-1], d[1:]
        denom = np.sum((x - x.mean()) ** 2)
        phi = np.clip(np.sum((x - x.mean()) * (target - target.mean())) / denom,
                      -.95, .95) if denom > 0 else 0.
        intercept = target.mean() - phi * x.mean()
        last = d[-1]
        hist = list(y)
        f = []
        for _ in range(h):
            last = intercept + phi * last
            prediction = max(0., hist[-12] + last)
            f.append(prediction)
            hist.append(prediction)
    elif model in ("Croston", "SBA"):
        pos = np.flatnonzero(y > 0)
        if len(pos) < 2 or not np.any(y == 0):
            return None
        size = y[pos[0]]
        interval = float(pos[1] - pos[0])
        for j in range(1, len(pos)):
            size = .2 * y[pos[j]] + .8 * size
            interval = .2 * (pos[j] - pos[j - 1]) + .8 * interval
        f = np.repeat(size / interval * (.9 if model == "SBA" else 1.), h)
    else:
        raise ValueError(model)
    return np.maximum(0., np.asarray(f, dtype=float))


def metrics(d):
    if d.empty:
        return {}
    e = d.predicted - d.actual
    denom = d.actual.sum()
    return {"observations": len(d), "products": d.product_id.nunique(),
            "actual_units": denom, "forecast_units": d.predicted.sum(),
            "mae": e.abs().mean(), "rmse": np.sqrt((e ** 2).mean()),
            "wape_pct": 100 * e.abs().sum() / denom if denom > 0 else np.nan,
            "bias_pct": 100 * e.sum() / denom if denom > 0 else np.nan,
            "mase": (e.abs() / d.scale.where(d.scale > 0)).mean(),
            "mase_defined": int(d.scale.gt(0).sum())}


def horizon_demand(f, days):
    total = 0.
    for month, value in zip(FUTURE, f):
        taken = min(days, month.days_in_month)
        total += value * taken / month.days_in_month
        days -= taken
        if days <= 0:
            return total
    raise ValueError("Protection period exceeds forecast horizon")


def compare_windows(bt):
    # Match each candidate to MA3 on exactly the same product-months.
    data = bt[bt.scope.eq("Modeled")]
    windows = []
    for split, part in data.groupby("split", sort=False):
        anchor = part[part.model.eq("MA3")]
        for name, group in part.groupby("model"):
            paired = anchor.merge(group[["product_id", "month"]], on=["product_id", "month"],
                                  validate="one_to_one")
            m, ref = metrics(group), metrics(paired)
            windows.append({"split": split, "model": name, **m,
                            "coverage_pct": 100 * len(group) / len(anchor),
                            "matched_observations": len(paired),
                            "ma3_same_rows_wape_pct": ref["wape_pct"],
                            "difference_pp": m["wape_pct"] - ref["wape_pct"]})
    return pd.DataFrame(windows)


def extra_reports(bt, selected, inv, base, p, pattern):
    comp = compare_windows(bt)
    check("MA3 comparator matches all candidate keys", comp.observations.eq(comp.matched_observations).all())
    check("All methods covered in both windows", comp.groupby("split").model.nunique().eq(len(MODELS)).all())
    save("matched_models", comp)
    anchor = bt[bt.model.eq("MA3") & bt.scope.eq("Modeled")]
    monthly = []
    for label, group in [("MA3", anchor), ("Selected", selected[selected.scope.eq("Modeled")])]:
        for (split, month), g in group.groupby(["split", "month"]):
            monthly.append({"strategy": label, "split": split, "month": month, **metrics(g)})
    monthly = pd.DataFrame(monthly).sort_values(["strategy", "month"])
    check("All monthly planning scores cover 102 products", len(monthly) == 12 and monthly.products.eq(102).all())
    save("monthly_accuracy", monthly)

    # Model alternatives and operational stress cases are compared separately.
    a = inv[inv.strategy.eq("MA3")]
    matrix = a.groupby(["inventory_class", "scenario"], sort=False).agg(
        products=("product_id", "size"), above_count=("excess_units", lambda x: x.gt(0).sum()),
        excess_units=("excess_units", "sum"), excess_value=("excess_value", "sum")).reset_index()
    check("Class excess totals agree for all scenarios",
          np.allclose(matrix.groupby("scenario").excess_value.sum(), a.groupby("scenario").excess_value.sum())
          and matrix.groupby("scenario").products.sum().eq(102).all())
    save("excess_matrix", matrix)

    queue = base[["product_id", "product_name", "category_name", "inventory_class", "priority",
                  "risk", "stock_quantity", "lead_demand", "forecast_safety_stock", "master_reorder",
                  "stage19_reorder", "forecast_reorder", "forecast_target", "lead_gap_value",
                  "shortfall_value", "excess_value", "min_excess_value", "recommendation"]].copy()
    queue = queue.join(p[["supply_type", "safety_stock_level"]], on="product_id")
    queue = queue.join(pattern[["pattern"]], on="product_id")
    queue["change_vs_master"] = queue.forecast_reorder - queue.master_reorder
    queue["change_vs_stage19"] = queue.forecast_reorder - queue.stage19_reorder
    queue["lead_gap_whole_units"] = np.ceil((queue.lead_demand - queue.stock_quantity).clip(lower=0)).astype(int)
    queue["target_gap_units"] = (queue.forecast_target - queue.stock_quantity).clip(lower=0).astype(int)
    queue["min_excess_units_ma3"] = queue.product_id.map(a.groupby("product_id").excess_units.min()).astype(int)
    queue["min_excess_units_both"] = queue.product_id.map(inv.groupby("product_id").excess_units.min()).astype(int)
    queue["min_excess_value_both"] = queue.product_id.map(inv.groupby("product_id").excess_value.min())
    queue["cases_with_lead_risk"] = queue.product_id.map(inv.risk.eq("Lead-time risk").groupby(inv.product_id).sum())
    queue["owner"] = np.where(queue.supply_type.eq("Purchased"), "Procurement", "Production planning")
    queue["sequence"] = queue.priority.map({"P1":1, "P2":2, "P3":3, "Monitor":4})
    queue = queue.sort_values(["sequence", "lead_gap_value", "shortfall_value", "min_excess_value_both", "product_id"],
                              ascending=[True,False,False,False,True]).reset_index(drop=True)
    queue["sequence"] = np.arange(1, len(queue)+1)
    queue = queue[["sequence"] + [c for c in queue if c != "sequence"]]
    check("Queue covers every planned SKU once", len(queue) == 102 and queue.product_id.is_unique)
    check("Persistent excess uses minima per product",
          queue.min_excess_units_both.le(queue.min_excess_units_ma3).all()
          and queue.min_excess_value.le(queue.excess_value + 1e-8).all())
    check("Immediate flags match uncovered lead demand", queue.priority.eq("P1").equals(queue.lead_gap_whole_units.gt(0)))
    save("review_queue", queue)

    # Vary the monthly error multiplier while holding demand and lead time fixed.
    outcomes = []
    for k in (0., 1., BUFFER_MULTIPLIER, 2.):
        safety = np.ceil(k * base.holdout_rmse * base.lead_days / 30)
        reorder = np.ceil(base.lead_demand + safety)
        target = np.ceil(base.protection_demand + np.ceil(k * base.holdout_rmse *
                                                       (base.lead_days + base.review_days) / 30))
        delta = base.stock_quantity - target
        outcomes.append({"multiplier": k, "products": len(base),
                         "lead_flags": int((base.stock_quantity < base.lead_demand).sum()),
                         "below_reorder": int((base.stock_quantity < reorder).sum()),
                         "below_target": int(delta.lt(0).sum()), "above_target": int(delta.gt(0).sum()),
                         "excess_value": (delta.clip(lower=0)*base.standard_cost).sum(),
                         "shortfall_value": ((-delta).clip(lower=0)*base.standard_cost).sum()})
    sensitivity = pd.DataFrame(outcomes).sort_values("multiplier")
    ref = sensitivity[sensitivity.multiplier.eq(BUFFER_MULTIPLIER)].iloc[0]
    check("Buffer baseline matches MA3 plan", np.isclose(ref.shortfall_value, base.shortfall_value.sum())
          and np.isclose(ref.excess_value, base.excess_value.sum()))
    check("Buffers preserve lead flags and increase targets monotonically",
          sensitivity.lead_flags.nunique()==1 and sensitivity.shortfall_value.is_monotonic_increasing
          and sensitivity.excess_value.is_monotonic_decreasing)
    save("buffer_sensitivity", sensitivity)


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    checks.clear()
    check("Valid mode", MODE in ("auto", "project", "reference"))
    paths = [TABLES / (n + ".csv") for n in FILES]
    live = MODE == "project" or (MODE == "auto" and any(p.exists() for p in paths))
    if live and not all(p.exists() for p in paths):
        raise FileNotFoundError("Incomplete project inputs; finish stages 14 and 19 or select reference.")
    source = TABLES if live else REF
    monthly, calendar, v14, p, baseline, v19 = [
        pd.read_csv(source / (n + ".csv")) for n in FILES]
    check("Previous checks passed", all(len(v) and v.status.eq("PASS").all() for v in (v14, v19)))
    monthly = monthly[monthly.transaction_type.eq("S")].copy()
    calendar = calendar[calendar.transaction_type.eq("S")].copy()
    check("Unique source keys and catalog", not monthly.duplicated(["product_id", "month"]).any()
          and p.product_id.nunique() == len(p) == 504
          and set(monthly.product_id) == set(p.product_id))
    check("Nonnegative finite sales", np.isfinite(monthly.quantity).all() and monthly.quantity.ge(0).all())
    all_sales = monthly.pivot(index="product_id", columns="month", values="quantity").sort_index(axis=1)
    check("Complete 39-month source grid", all_sales.shape == (504, 39) and all_sales.notna().all().all()
          and list(all_sales.columns) == list(pd.period_range("2011-05", "2014-07", freq="M").astype(str)))
    check("Monthly calendar reconciliation", np.allclose(all_sales.sum(),
          calendar.set_index("month").loc[all_sales.columns, "quantity"]))
    sales = all_sales.loc[:, :CUTOFF]
    sales.columns = pd.PeriodIndex(sales.columns, freq="M")
    p = p.set_index("product_id").sort_index()
    check("37 usable months", sales.shape == (504, 37) and sales.columns[-1] == pd.Period(CUTOFF, freq="M"))
    check("Stage 19 comparable sales totals", np.allclose(sales.iloc[:, -10:].sum(axis=1), p.total_recorded_sales))
    check("Stage 19 window", p.end_date.eq("2014-05-31").all() and p.calendar_days.eq(304).all())
    planning = p.scope.eq("Modeled")
    candidate = p.scope.isin(["Modeled", "Sparse sales"])
    check("Planning cohort", planning.sum() == 102 and candidate.sum() == 118
          and p.loc[planning, "stock_quantity"].ge(0).all()
          and p.loc[planning, "standard_cost"].gt(0).all())
    baseline = baseline[baseline.scenario.eq("Baseline")].set_index("product_id")
    check("Baseline matches 102 IDs", baseline.index.is_unique and set(baseline.index) == set(p.index[planning]))
    calendar = calendar[calendar.month.isin(all_sales.columns)].copy()
    calendar = calendar.assign(used_for_training=calendar.month.between("2011-05", CUTOFF))
    save("calendar", calendar)
    hist = sales.stack().rename("actual_units").reset_index()
    hist.columns = ["product_id", "month", "actual_units"]
    hist = hist.merge(p[["category_name", "scope"]], left_on="product_id", right_index=True)
    save("monthly_demand", hist)

    patterns = []
    for pid, row in sales.iterrows():
        y = trim(row.to_numpy())
        recent = y[-12:]
        nonzero = recent[recent > 0]
        adi = len(recent) / len(nonzero) if len(nonzero) else np.nan
        cv2 = (nonzero.std() / nonzero.mean()) ** 2 if len(nonzero) else np.nan
        pattern = ("No history" if not len(y) else "No recent activity" if not len(nonzero) else
                   "Insufficient events" if len(nonzero) < 2 else
                   "Smooth" if adi < 1.32 and cv2 < .49 else
                   "Erratic" if adi < 1.32 else
                   "Intermittent" if cv2 < .49 else "Lumpy")
        patterns.append({"product_id": pid, "history_months": len(y),
                         "recent_months": len(recent), "positive_recent_months": len(nonzero),
                         "adi": adi, "cv2": cv2, "pattern": pattern,
                         "first_positive_month": str(row.index[np.flatnonzero(row.to_numpy() > 0)[0]]) if len(y) else ""})
    pattern = pd.DataFrame(patterns).set_index("product_id").join(p[["product_name", "category_name", "scope"]])
    save("demand_patterns", pattern.reset_index())

    # Validation months select the method; holdout months never choose it.
    rows, choices, future_rows = [], [], []
    for pid in p.index[candidate]:
        series = sales.loc[pid]
        local = []
        for split, months in (("Selection", SELECT_MONTHS), ("Holdout", TEST_MONTHS)):
            for month in months:
                train = trim(series.loc[series.index < month].to_numpy())
                scale = np.abs(np.diff(train)).mean() if len(train) > 1 else np.nan
                for model in MODELS:
                    f = forecast(train, model)
                    if f is not None:
                        local.append({"product_id": pid, "split": split, "month": str(month),
                                      "model": model, "actual": series.loc[month],
                                      "predicted": f[0], "scale": scale, "train_months": len(train),
                                      "last_train_month": str(month - 1)})
        d = pd.DataFrame(local)
        val = d[d.split.eq("Selection")]
        # Compare only candidates with predictions on every available MA3 selection month.
        n = len(val[val.model.eq("MA3")])
        scores = []
        for model, g in val.groupby("model"):
            if len(g) == n and n >= 3:
                scores.append((float((g.predicted - g.actual).abs().mean()), MODELS.index(model), model))
        winner = min(scores)[2] if scores else "MA3"
        # If history is very short, explicitly mark a fallback rather than a validated winner.
        h = forecast(series.to_numpy(), winner, len(FUTURE))
        choices.append({"product_id": pid, "selected_model": winner, "selection_origins": n,
                        "selection_mae": min(scores)[0] if scores else np.nan,
                        "selection_status": "Selected" if scores else "Fallback: insufficient origins",
                        "forecast_status": "Forecast" if h is not None else "Insufficient history"})
        if h is not None:
            for month, value in zip(FUTURE, h):
                future_rows.append({"product_id": pid, "month": str(month), "model": winner,
                                    "forecast_units": value})
        rows.extend(local)
    bt = pd.DataFrame(rows).merge(p[["category_name", "scope"]], left_on="product_id", right_index=True)
    choices = pd.DataFrame(choices).set_index("product_id").join(pattern[["pattern", "product_name", "category_name", "scope"]])
    future = pd.DataFrame(future_rows).merge(p[["product_name", "category_name", "scope"]], left_on="product_id", right_index=True)
    check("No look-ahead in rolling origin", bt.train_months.gt(0).all() and bt.last_train_month.lt(bt.month).all()
          and bt.loc[bt.split.eq("Selection"), "month"].max() < bt.loc[bt.split.eq("Holdout"), "month"].min())
    check("Unique forecast keys", not bt.duplicated(["product_id", "month", "model"]).any()
          and not future.duplicated(["product_id", "month"]).any())
    check("Forecasts finite and nonnegative", np.isfinite(bt.predicted).all() and bt.predicted.ge(0).all()
          and np.isfinite(future.forecast_units).all() and future.forecast_units.ge(0).all())
    check("Planning products forecast all three months", len(future[future.scope.eq("Modeled")]) == 306)
    save("backtest", bt)
    save("model_selection", choices.reset_index())
    save("future_forecast", future)

    test = bt[bt.split.eq("Holdout")].copy()
    selected = test.merge(choices[["selected_model"]], left_on="product_id", right_index=True)
    selected = selected[selected.model.eq(selected.selected_model)].copy()
    check("Planning holdout 4 months each", len(selected[selected.scope.eq("Modeled")]) == 408)
    # Pair each candidate with the frozen selected method on precisely the same SKU/month keys.
    pairs = []
    for model, group in test[test.scope.eq("Modeled")].groupby("model"):
        paired = selected.merge(group[["product_id", "month"]], on=["product_id", "month"], validate="one_to_one")
        candidate_stats = metrics(group)
        paired_stats = metrics(paired)
        pairs.append({"model": model, **candidate_stats,
                      "selected_wape_same_rows_pct": paired_stats["wape_pct"],
                      "selected_mae_same_rows": paired_stats["mae"],
                      "coverage_pct": 100 * len(group) / 408})
    pairs.append({"model": "Selected strategy", **metrics(selected[selected.scope.eq("Modeled")]),
                  "selected_wape_same_rows_pct": metrics(selected[selected.scope.eq("Modeled")])["wape_pct"],
                  "selected_mae_same_rows": metrics(selected[selected.scope.eq("Modeled")])["mae"], "coverage_pct": 100.})
    save("model_accuracy", pd.DataFrame(pairs))
    sparse = test[test.scope.eq("Sparse sales")]
    sparse_pairs = []
    for model, group in sparse.groupby("model"):
        paired = sparse[sparse.model.eq("MA3")].merge(
            group[["product_id", "month"]], on=["product_id", "month"], validate="one_to_one")
        sparse_pairs.append({"model": model, **metrics(group),
                             "ma3_wape_same_rows_pct": metrics(paired).get("wape_pct", np.nan),
                             "ma3_mae_same_rows": metrics(paired).get("mae", np.nan),
                             "coverage_pct": 100 * len(group) / 64})
    save("sparse_model_accuracy", pd.DataFrame(sparse_pairs))
    summary = []
    for strategy, data in (("Selected", selected), ("MA3", test[test.model.eq("MA3")])):
        for scope, group in data.groupby("scope"):
            summary.append({"strategy": strategy, "scope": scope, "category_name": "All", **metrics(group)})
            for category, g in group.groupby("category_name"):
                summary.append({"strategy": strategy, "scope": scope, "category_name": category, **metrics(g)})
    save("category_accuracy", pd.DataFrame(summary))
    sku = []
    for pid, group in selected.groupby("product_id"):
        sku.append({"product_id": pid, **metrics(group)})
    sku = pd.DataFrame(sku).set_index("product_id").join(choices)
    save("product_accuracy", sku.reset_index())
    save("selected_holdout", selected)

    # Test three-month forecasts separately; origins overlap, so aggregate by horizon.
    multi, anchor_future = [], []
    for pid in p.index[candidate]:
        series = sales.loc[pid]
        winner = choices.loc[pid, "selected_model"]
        for label, model in (("MA3", "MA3"), ("Selected", winner)):
            for origin in pd.period_range("2014-02", "2014-03", freq="M"):
                f = forecast(series.loc[series.index < origin].to_numpy(), model, 3)
                if f is not None:
                    for j, value in enumerate(f):
                        month = origin + j
                        multi.append({"product_id": pid, "scope": p.loc[pid, "scope"],
                                      "strategy": label, "origin": str(origin), "month": str(month),
                                      "horizon": j + 1, "actual": series.loc[month], "predicted": value})
        f = forecast(series.to_numpy(), "MA3", 3)
        if f is not None:
            for month, value in zip(FUTURE, f):
                anchor_future.append({"product_id": pid, "month": str(month),
                                      "model": "MA3", "forecast_units": value,
                                      "scope": p.loc[pid, "scope"], "category_name": p.loc[pid, "category_name"]})
    multi = pd.DataFrame(multi)
    save("multihorizon_backtest", multi)
    mh = []
    for (scope_name, model, h), group in multi.groupby(["scope", "strategy", "horizon"]):
        e = group.predicted - group.actual
        mh.append({"scope": scope_name, "strategy": model, "horizon": h, "observations": len(group),
                   "wape_pct": 100*e.abs().sum()/group.actual.sum() if group.actual.sum() else np.nan,
                   "mae": e.abs().mean(), "bias_pct": 100*e.sum()/group.actual.sum() if group.actual.sum() else np.nan})
    save("multihorizon_accuracy", pd.DataFrame(mh))
    anchor_future = pd.DataFrame(anchor_future)
    save("ma3_forecast", anchor_future)
    check("Three-month holdout horizons complete", len(multi[multi.scope.eq("Modeled")]) == 102*2*3*2)
    check("Anchor forecast complete", len(anchor_future[anchor_future.scope.eq("Modeled")]) == 306)
    ma3_rows = test[test.model.eq("MA3")].copy()
    ma3_rows["squared_error"] = (ma3_rows.predicted - ma3_rows.actual)**2
    ma3_error = np.sqrt(ma3_rows.groupby("product_id").squared_error.mean())

    # Forecast is demand PROXY. Monthly error cannot be turned into daily variance.
    # Scale monthly RMSE linearly by protection days / 30 as an explicit scenario.
    inv = []
    # MA3 is the predeclared simple planning anchor; the selected strategy remains a challenger.
    for strategy, forecast_table, errors in (("MA3", anchor_future, ma3_error), ("Selected", future, sku.rmse)):
        for pid in p.index[planning]:
            r = p.loc[pid]
            f = forecast_table[forecast_table.product_id.eq(pid)].sort_values("month").forecast_units.to_numpy()
            error = errors.loc[pid]
            old = baseline.loc[pid]
            for name, (factor, lead) in SCENARIOS.items():
                lead_demand = horizon_demand(f * factor, lead)
                protected = horizon_demand(f * factor, lead + REVIEW_DAYS)
                buffer = int(np.ceil(BUFFER_MULTIPLIER * error * factor * lead / 30))
                target_buffer = int(np.ceil(BUFFER_MULTIPLIER * error * factor * (lead + REVIEW_DAYS) / 30))
                reorder = int(np.ceil(lead_demand + buffer))
                target = int(np.ceil(protected + target_buffer))
                q, cost = r.stock_quantity, r.standard_cost
                risk = ("Lead-time risk" if q < lead_demand else "Buffer risk" if q < reorder else
                        "Below target" if q < target else "At target" if q == target else "Above target")
                inv.append({"product_id": pid, "product_name": r.product_name,
                            "category_name": r.category_name, "inventory_class": r.inventory_class,
                            "scenario": name, "demand_factor": factor, "lead_days": lead, "review_days": REVIEW_DAYS,
                            "strategy": strategy, "selected_model": choices.loc[pid, "selected_model"] if strategy == "Selected" else "MA3", "holdout_rmse": error,
                            "forecast_month1": f[0] * factor, "lead_demand": lead_demand,
                            "forecast_safety_stock": buffer, "forecast_reorder": reorder,
                            "protection_demand": protected, "target_buffer": target_buffer, "forecast_target": target,
                            "stock_quantity": q, "standard_cost": cost, "risk": risk,
                            "stage19_reorder": old.modeled_reorder, "stage19_target": old.target_units,
                            "stage19_risk": old.risk, "master_reorder": r.reorder_point,
                            "excess_units": max(q-target, 0), "shortfall_units": max(target-q, 0),
                            "excess_value": max(q-target, 0)*cost, "shortfall_value": max(target-q, 0)*cost,
                            "lead_gap_units": max(lead_demand-q, 0), "lead_gap_value": max(lead_demand-q, 0)*cost})
    inv = pd.DataFrame(inv)
    check("Scenario completeness", len(inv) == 102 * len(SCENARIOS) * 2
          and not inv.duplicated(["product_id", "scenario", "strategy"]).any())
    check("Nonnegative nested targets", inv.forecast_target.ge(inv.forecast_reorder).all()
          and inv.forecast_reorder.ge(inv.forecast_safety_stock).all())
    check("Stock identity", np.allclose(inv.stock_quantity - inv.forecast_target,
                                        inv.excess_units - inv.shortfall_units))
    check("Dollar identity", np.allclose((inv.stock_quantity-inv.forecast_target)*inv.standard_cost,
                                         inv.excess_value-inv.shortfall_value))
    check("Mutually exclusive gaps", ((inv.excess_units * inv.shortfall_units) == 0).all())
    check("Lead gap subset", inv.lead_gap_units.le(inv.shortfall_units + 1e-8).all())
    save("inventory_strategy_scenarios", inv)
    comp = inv.groupby(["strategy", "scenario"], sort=False).agg(
        products=("product_id","size"), lead_risk=("risk",lambda x:x.eq("Lead-time risk").sum()),
        excess_value=("excess_value","sum"),shortfall_value=("shortfall_value","sum")).reset_index()
    save("inventory_strategy_comparison", comp)
    all_cases = inv
    inv = inv[inv.strategy.eq("MA3")].copy()
    save("inventory_scenarios", inv)
    base = inv[inv.scenario.eq("Baseline")].copy()
    base["reorder_change"] = base.forecast_reorder - base.stage19_reorder
    base["target_change"] = base.forecast_target - base.stage19_target
    stress = inv.groupby("product_id").agg(lead_risk_cases=("risk", lambda x: x.eq("Lead-time risk").sum()),
                                           min_excess_value=("excess_value", "min"),
                                           max_shortfall_value=("shortfall_value", "max")).reset_index()
    base = base.merge(stress, on="product_id", validate="one_to_one")
    base["priority"] = np.select([base.risk.eq("Lead-time risk"),
                                  base.lead_risk_cases.gt(0) | base.risk.eq("Buffer risk"),
                                  base.risk.eq("Below target") | base.min_excess_value.gt(0)],
                                 ["P1", "P2", "P3"], default="Monitor")
    base["recommendation"] = np.select([base.priority.eq("P1"), base.priority.eq("P2"),
                                       base.risk.eq("Below target"), base.min_excess_value.gt(0)],
                                      ["Verify physical stock and incoming orders immediately",
                                       "Review supply timing and allocations",
                                       "Review target and replenishment plan",
                                       "Validate persistent above-target stock before deferring orders"],
                                      default="Monitor; do not reduce without further review")
    save("inventory_plan", base)
    matrix = base.groupby(["inventory_class", "risk"]).agg(products=("product_id", "size"),
                    excess_value=("excess_value", "sum"), shortfall_value=("shortfall_value", "sum")).reset_index()
    save("risk_matrix", matrix)
    scenario_summary = inv.groupby("scenario", sort=False).agg(products=("product_id", "size"),
            lead_risk=("risk", lambda x: x.eq("Lead-time risk").sum()),
            below_target=("shortfall_units", lambda x: x.gt(0).sum()),
            above_target=("excess_units", lambda x: x.gt(0).sum()),
            excess_value=("excess_value", "sum"), shortfall_value=("shortfall_value", "sum"),
            lead_gap_value=("lead_gap_value", "sum")).reset_index()
    save("scenario_summary", scenario_summary)
    cat = base.groupby("category_name").agg(products=("product_id", "size"),
         lead_risk=("risk", lambda x: x.eq("Lead-time risk").sum()),
         excess_value=("excess_value", "sum"), shortfall_value=("shortfall_value", "sum"),
         forecast_target_units=("forecast_target", "sum"), stage19_target_units=("stage19_target", "sum")).reset_index()
    save("inventory_categories", cat)
    scope = p.reset_index()[["product_id", "product_name", "category_name", "scope", "stock_quantity", "standard_cost"]]
    scope = scope.merge(choices.reset_index()[["product_id", "selected_model", "forecast_status"]], on="product_id", how="left")
    scope["planning_eligible"] = scope.scope.eq("Modeled")
    save("scope", scope)
    check("All catalog rows preserved", len(scope) == 504 and scope.product_id.is_unique)
    check("Risk matrix reconciles", matrix.products.sum() == 102
          and np.isclose(matrix.excess_value.sum(), base.excess_value.sum())
          and np.isclose(matrix.shortfall_value.sum(), base.shortfall_value.sum()))
    check("Category reconciliation", cat.products.sum() == 102
          and np.isclose(cat.excess_value.sum(), base.excess_value.sum())
          and np.isclose(cat.shortfall_value.sum(), base.shortfall_value.sum()))
    extra_reports(bt, selected, all_cases, base, p, pattern)
    print("Mode:", "project" if live else "reference")
    print(pd.DataFrame(summary).to_string(index=False))
    print(scenario_summary.to_string(index=False))
    print(f"{len(checks)} validation checks passed.")


if __name__ == "__main__":
    main()
