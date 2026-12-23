"""Stage 19. Run directly in PyCharm. All horizons use calendar days."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
T = ROOT / "reports" / "tables"
REF = ROOT / "reference" / "19_inputs"
MODE = "auto"  # auto, project or reference
REVIEW = 7
CASES = {"Baseline": (1,14), "Low demand": (.8,14), "High demand": (1.2,14),
         "Supply delay": (1,21), "Severe supply delay": (1,28),
         "Combined stress": (1.2,28), "Demand shock": (1.5,21)}
BANDS = ["Lead-time risk","Buffer risk","Below target","At target","Above target"]
checks = []


def check(label, test):
    checks.append((label, "PASS" if test else "FAIL"))
    if not test:
        raise ValueError(label)


def load():
    paths = [T / name for name in ("16_eoq_product_review.csv", "18_inventory_movement.csv",
                                    "16_eoq_validation.csv", "18_movement_validation.csv")]
    check("Input mode and review horizon", MODE in ("auto","project","reference") and REVIEW > 0)
    live = MODE == "project" or (MODE == "auto" and any(p.exists() for p in paths))
    if live:
        for path in paths:
            if not path.exists():
                raise FileNotFoundError(f"Missing {path}. Complete stages 16 and 18 or choose reference mode.")
        for path in paths[2:]:
            status = pd.read_csv(path).status
            check(path.name, len(status)>0 and status.eq("PASS").all())
        p = pd.read_csv(paths[0]).query("calendar_days == 304")
        p = p[pd.read_csv(REF/"products.csv", nrows=0).columns]
        m = pd.read_csv(paths[1])[pd.read_csv(REF/"movement.csv", nrows=0).columns]
    else:
        p,m = [pd.read_csv(REF/name) for name in ("products.csv","movement.csv")]
    print("Using", "project" if live else "reference", "inputs")
    check("Catalog and matching IDs", len(p)==len(m)==p.product_id.nunique()==504
          and set(p.product_id)==set(m.product_id))
    check("Window", p.end_date.eq("2014-05-31").all() and p.calendar_days.eq(304).all())
    p = p.set_index("product_id").sort_index()
    m = m.set_index("product_id").sort_index()
    for col in ["total_recorded_sales","stock_quantity","standard_cost"]:
        check("Consistent "+col, np.allclose(p[col],m[col],equal_nan=True,rtol=0,atol=1e-7))
    p = p.join(m[["movement","priority","stock_status"]].rename(columns={"priority":"stage18_priority"}))
    q = p.stock_quantity
    cost = p.standard_cost
    sold = p.total_recorded_sales
    check("Valid values", q.dropna().ge(0).all() and np.isfinite(q.dropna()).all()
          and np.isfinite([cost,sold,p.std_daily_sales,p.safety_stock_level,p.reorder_point]).all()
          and p[["standard_cost","total_recorded_sales","std_daily_sales","safety_stock_level","reorder_point"]].ge(0).all().all())
    check("Separate missing, zero and unvalued", np.array_equal(p.stock_status,np.select(
        [q.isna(),q.eq(0),cost.eq(0)],["Missing record","Zero stock","Zero cost"],default="Valued")))
    check("Sales frequency", p.positive_days.between(0,304).all() and p.positive_months.between(0,10).all()
          and p.positive_days.gt(0).eq(sold.gt(0)).all() and p.positive_months.gt(0).eq(sold.gt(0)).all())
    p["stock_value"] = q*cost
    p["daily_sales"] = sold/304
    p["cover_days"] = q/p.daily_sales.where(sold.gt(0))
    p["master_safety_gap"] = (p.safety_stock_level-q).clip(lower=0)
    p["master_reorder_gap"] = (p.reorder_point-q).clip(lower=0)
    p["scope"] = np.select([q.isna(),cost.eq(0),p.goods_type.ne("Salable") | p.category_name.eq("Components"),
                            sold.eq(0),p.positive_days.lt(30) | p.positive_months.lt(6)],
                           ["Missing stock","Zero cost","Check internal use","No recent sales","Sparse sales"],
                           default="Modeled")
    z = p[p.scope.eq("Modeled")]
    check("Modeled inputs complete", len(z)>0 and np.isfinite(z.calculated_safety_stock).all()
          and z.calculated_safety_stock.ge(0).all() and z.daily_sales.gt(0).all())
    check("ABC and zero stock", z.inventory_class.isin(["A","B","C","Zero stock"]).all()
          and z.stock_quantity.eq(0).eq(z.inventory_class.eq("Zero stock")).all())
    check("No zero demand assigned coverage", p.cover_days[sold.eq(0)].isna().all())
    return p.reset_index()


def scenario(z,name,mult,lead):
    d = z.copy()
    d["scenario"],d["demand_factor"],d["lead_days"],d["review_days"] = name,mult,lead,REVIEW
    rate = d.daily_sales*mult
    q = d.stock_quantity
    # Preserve the Stage 16 rounded 14-day buffer as the scaling anchor.
    def buffer(days):
        return np.ceil(d.calculated_safety_stock*mult*np.sqrt(days/14)-1e-10)
    d["daily_rate"] = rate
    d["scenario_cover_days"] = q/rate
    d["lead_demand"] = rate*lead
    d["lead_buffer"] = buffer(lead)
    d["modeled_reorder"] = np.ceil(d.lead_demand+d.lead_buffer-1e-10)
    d["target_buffer"] = buffer(lead+REVIEW)
    d["target_units"] = np.ceil(rate*(lead+REVIEW)+d.target_buffer-1e-10)
    d["risk"] = np.select([q<d.lead_demand,q<d.modeled_reorder,q<d.target_units,q==d.target_units],BANDS[:4],default=BANDS[4])
    d["abc"] = d.inventory_class
    for kind,gap in {"excess":q-d.target_units,"shortfall":d.target_units-q,
                     "lead_gap":d.lead_demand-q,"buffer_gap":d.lead_buffer-q,
                     "reorder_gap":d.modeled_reorder-q}.items():
        d[kind+"_units"] = gap.clip(lower=0)
        d[kind+"_value"] = d[kind+"_units"]*d.standard_cost
    d["target_value"] = d.target_units*d.standard_cost
    d["lead_risk"] = d.lead_gap_units.gt(0)
    d["above"] = d.excess_units.gt(0)
    d["below"] = d.shortfall_units.gt(0)
    check(name+" target exceeds or equals reorder", d.target_units.ge(d.modeled_reorder).all())
    check(name+" unit balance", (q+d.shortfall_units-d.excess_units).eq(d.target_units).all())
    check(name+" dollar balance", np.allclose(d.stock_value+d.shortfall_value-d.excess_value,d.target_value,atol=.00001,rtol=0))
    check(name+" mutually exclusive", not (d.above & d.below).any() and d.risk.eq(BANDS[4]).eq(d.above).all())
    check(name+" coverage flag", d.lead_risk.eq(d.scenario_cover_days.lt(lead-1e-10)).all())
    check(name+" nested gaps", d.shortfall_units.ge(d.reorder_gap_units).all() and
          d.reorder_gap_units.ge(d.lead_gap_units).all())
    return d


def rollup(d,keys):
    return d.groupby(keys,sort=False).agg(products=("product_id","size"),stock_value=("stock_value","sum"),
        target_value=("target_value","sum"),above_target=("above","sum"),below_target=("below","sum"),
        lead_risk_products=("lead_risk","sum"),excess_value=("excess_value","sum"),
        shortfall_value=("shortfall_value","sum"),lead_gap_value=("lead_gap_value","sum")).reset_index()


def analyze():
    p = load()
    z = p[p.scope.eq("Modeled")]
    all_rows = pd.concat([scenario(z,k,*v) for k,v in CASES.items()],ignore_index=True)
    b = all_rows[all_rows.scenario.eq("Baseline")].copy()
    check("Unique product and scenario", not all_rows.duplicated(["product_id","scenario"]).any()
          and len(all_rows)==len(z)*len(CASES))
    targets = all_rows.pivot(index="product_id",columns="scenario",values="target_units")
    for chain in [["Low demand","Baseline","High demand","Demand shock"],
                  ["Baseline","Supply delay","Severe supply delay","Combined stress"]]:
        check("Monotone targets "+chain[0],targets[chain].diff(axis=1).iloc[:,1:].ge(0).all().all())
    stable = all_rows.groupby("product_id").agg(lead_risk_cases=("lead_risk","sum"),
        below_cases=("below","sum"),above_cases=("above","sum"),min_excess_value=("excess_value","min"),
        max_shortfall_value=("shortfall_value","max"),min_cover_days=("scenario_cover_days","min"))
    b = b.join(stable,on="product_id")
    b["priority19"] = np.select([b.lead_risk,b.lead_risk_cases.gt(0)|b.risk.eq("Buffer risk"),
                                 b.below|b.above_cases.eq(len(CASES))],["P1","P2","P3"],default="Monitor")
    b["action"] = np.select([b.lead_risk,b.lead_risk_cases.gt(0),b.risk.eq("Buffer risk"),b.below,
                             b.above_cases.eq(len(CASES))],
        ["Verify available stock, allocations and inbound dates","Stress-test supply timing and backup sources",
         "Check lead-time buffer and replenishment schedule","Review next cycle and open orders",
         "Check commitments and lot sizes before reducing stock"],default="Monitor scenario changes")
    b["owner"] = np.where(b.supply_type.eq("Purchased"),"Procurement","Production planning")
    ac = b.assign(priority_order=b.priority19.map({"P1":1,"P2":2,"P3":3,"Monitor":4})).sort_values(["priority_order","lead_gap_value","max_shortfall_value","min_excess_value","product_id"],
                       ascending=[True,False,False,False,True]).copy()
    ac.insert(0,"review_rank",range(1,len(ac)+1))
    cols = "review_rank product_id product_name category_name supply_type abc movement stage18_priority priority19 owner action risk stock_quantity target_units cover_days lead_risk_cases below_cases above_cases excess_value min_excess_value shortfall_value max_shortfall_value lead_gap_value".split()
    master = p.merge(b[["product_id","risk","priority19","target_units","excess_value","shortfall_value","lead_risk_cases","action"]],
                     how="left",on="product_id",validate="one_to_one")
    master["action"] = master.action.fillna(master.scope.map({"Missing stock":"Verify missing inventory record",
        "Zero cost":"Validate unit cost and usage","Check internal use":"Trace material issues and BOM",
        "No recent sales":"Check lifecycle and sales coverage","Sparse sales":"Validate intermittent demand"}))
    check("All products have a route",master.action.notna().all())
    check("No targets on exclusions",master.target_units.isna().eq(master.scope.ne("Modeled")).all())
    matrix = rollup(b,["abc","risk"]).set_index(["abc","risk"]).reindex(
        pd.MultiIndex.from_product([["A","B","C","Zero stock"],BANDS],names=["abc","risk"]),fill_value=0).reset_index()
    cat = rollup(b,["category_name"])
    summary = rollup(all_rows,["scenario","demand_factor","lead_days","review_days"])
    for name,g in [("ABC",matrix),("Category",cat)]:
        check(name+" totals",g.products.sum()==len(b) and all(np.isclose(g[c].sum(),b[c].sum())
             for c in ["stock_value","excess_value","shortfall_value","lead_gap_value"]))
    check("Same stock in every scenario",np.allclose(summary.stock_value,b.stock_value.sum()))
    check("Stable excess bounded by baseline",b.min_excess_value.le(b.excess_value).all())
    return {"inventory_risk":master,"inventory_coverage":p,"target_inventory":b,
        "excess_inventory":b[b.above].sort_values("excess_value",ascending=False),
        "inventory_shortfall":b[b.below].sort_values("shortfall_value",ascending=False),
        "stockout_risk":b[b.lead_risk_cases.gt(0)].sort_values(["lead_risk_cases","lead_gap_value"],ascending=False),
        "abc_risk_matrix":matrix,"category_risk":cat,"scenario_analysis":all_rows,"scenario_summary":summary,
        "inventory_actions":ac[cols]}


def main():
    checks.clear()
    T.mkdir(parents=True,exist_ok=True)
    try:
        for key,d in analyze().items():
            d.to_csv(T/f"19_{key}.csv",index=False,encoding="utf-8-sig",float_format="%.8f")
    except Exception as error:
        checks.append((str(error),"FAIL"))
        raise
    finally:
        pd.DataFrame(checks,columns=["check","status"]).to_csv(T/"19_inventory_validation.csv",index=False)
    print(len(checks),"checks passed.",T)


if __name__=="__main__":
    main()
