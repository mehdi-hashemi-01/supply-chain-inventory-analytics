"""All values use USD standard cost."""
from pathlib import Path
import numpy as np
import pandas as pd

MODE = "auto"  # auto, reference or project
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports" / "tables"
OUT.mkdir(parents=True, exist_ok=True)
files = ["19_scenario_analysis.csv", "19_scenario_summary.csv", "19_inventory_validation.csv"]
present = [(OUT / f).exists() for f in files]
if MODE not in ("auto", "project", "reference"):
    raise ValueError("Invalid MODE")
if MODE == "auto" and any(present) and not all(present):
    raise ValueError("Incomplete Stage 19 reports. Run Stage 19 or select reference mode.")
project = MODE == "project" or (MODE == "auto" and all(present))
src = OUT if project else ROOT / "reference" / "20_inputs"
x, summary, checks = [pd.read_csv(src / f) for f in files]
log = []

def check(label, condition):
    if not condition:
        raise ValueError(label)
    log.append(dict(check=label, status="PASS", source="project" if project else "reference"))

def close(a, b):
    return np.allclose(a, b, atol=0.005, rtol=0)

check("Upstream checks", len(checks)>0 and checks.status.eq("PASS").all())
check("Seven unique cases", len(summary)==summary.scenario.nunique()==7 and set(summary.scenario)==set(x.scenario) and "Baseline" in set(x.scenario))
check("Complete product grid", not x.duplicated(["scenario","product_id"]).any() and x.groupby("product_id").size().eq(7).all() and x.product_id.notna().all())
check("Fixed costs and balances", x.groupby("product_id")[["stock_quantity","standard_cost","category_name"]].nunique().eq(1).all().all())
check("Positive cost", x.standard_cost.gt(0).all() and np.isfinite(x.standard_cost).all())
units=x[["stock_quantity","target_units","modeled_reorder"]]
check("Whole nonnegative units", (units.ge(0) & units.mod(1).eq(0)).all().all())
check("Threshold order", (x.target_units.ge(x.modeled_reorder)&x.modeled_reorder.ge(x.lead_demand)).all())
check("Stock valuation", close(x.stock_quantity*x.standard_cost,x.stock_value))
check("Excess valuation", close((x.stock_quantity-x.target_units).clip(lower=0)*x.standard_cost,x.excess_value))
check("Gap valuation", close((x.target_units-x.stock_quantity).clip(lower=0)*x.standard_cost,x.shortfall_value))
for col in ["stock_value","excess_value","shortfall_value","target_value"]:
    check("Reconcile "+col, close(x.groupby("scenario")[col].sum(),summary.set_index("scenario")[col].sort_index()))
b=x[x.scenario=="Baseline"].set_index("product_id").copy()
b["peak_target"]=x.groupby("product_id").target_units.max()
b["eligible_units"]=(b.stock_quantity-b.peak_target).clip(lower=0).astype(int)
b["potential"]=b.eligible_units*b.standard_cost
check("Per-product minimum",close(b.potential,x.groupby("product_id").excess_value.min()))
b["restore_units"]=(b.target_units-b.stock_quantity).clip(lower=0)
b["funding"]=b.restore_units*b.standard_cost
b["lead_funding"]=(np.ceil(b.lead_demand)-b.stock_quantity).clip(lower=0)*b.standard_cost
b["reorder_funding"]=(b.modeled_reorder-b.stock_quantity).clip(lower=0)*b.standard_cost
check("No overlap", (b.potential*b.funding==0).all())
b["action"]=np.select([b.funding.gt(0),b.potential.gt(0)],["Check inbound supply","Review future lots"],default="Hold")
b["owner"]=b.supply_type.map({"Purchased":"Procurement","Manufactured":"Production planning"})
check("Owners assigned",b.owner.notna().all())
total=b.stock_value.sum()
policies=[]
stress=[]
for pct in [0,25,50,75,100]:
    cut=b.eligible_units*pct//100
    gross=(cut*b.standard_cost).sum()
    after=b.stock_quantity-cut+b.restore_units
    net=gross-b.funding.sum()
    check(f"Baseline targets {pct}",after.ge(b.target_units).all())
    check(f"Value bridge {pct}",close((after*b.standard_cost).sum(),total-net))
    policies.append(dict(percent=pct,products_cut=int((cut>0).sum()),gross_reduction=gross,baseline_funding=b.funding.sum(),
                         net_release=net,ending_value=total-net,release_pct=100*net/total))
    for name in summary.scenario:
        g=x[x.scenario==name].set_index("product_id").loc[b.index]
        gap=(g.target_units-after).clip(lower=0)
        check(f"No new shortfall {pct} {name}",gap.le((g.target_units-b.stock_quantity).clip(lower=0)).all())
        stress.append(dict(percent=pct,scenario=name,initial_gap=g.shortfall_value.sum(),remaining_gap=(gap*b.standard_cost).sum(),
                           below_target=(gap>0).sum(),lead_risks=(after<g.lead_demand).sum(),
                           net_after_extra_fill=net-(gap*b.standard_cost).sum()))
policy=pd.DataFrame(policies)
stress=pd.DataFrame(stress)
check("Monotone reductions",policy.gross_reduction.is_monotonic_increasing)
check("Residual gaps independent of cuts",stress.groupby("scenario").remaining_gap.nunique().eq(1).all())
rates=policy.merge(pd.DataFrame({"annual_rate":[.10,.15,.20,.25,.30]}),how="cross")
rates["current_cost"]=total*rates.annual_rate
rates["new_cost"]=rates.ending_value*rates.annual_rate
rates["annual_cost_reduction"]=rates.net_release*rates.annual_rate
check("Annual cost bridge",close(rates.current_cost-rates.new_cost,rates.annual_cost_reduction))
cols=["stock_value","excess_value","potential","lead_funding","reorder_funding","funding"]
cat=b.groupby("category_name")[cols].sum()
cat["net_release"]=cat.potential-cat.funding
check("Category reconciliation",close(cat.net_release.sum(),policy.net_release.iloc[-1]))
# Fewest distinct products needed to match the modeled baseline investment.
rank=b[b.potential>0].reset_index().sort_values(["potential","product_id"],ascending=[False,True]).copy()
rank["cumulative"]=rank.potential.cumsum()
need=b.funding.sum()
remaining=(need-rank.cumulative.shift(fill_value=0)).clip(lower=0)
rank["pilot_units"]=np.minimum(rank.eligible_units,np.ceil(remaining/rank.standard_cost)).astype(int)
rank["pilot_value"]=rank.pilot_units*rank.standard_cost
k=int((rank.pilot_units>0).sum())
check("Pilot reaches feasible amount",rank.pilot_value.sum()+.005>=min(need,b.potential.sum()))
check("Minimum product count",k==0 or rank.potential.head(k-1).sum()<need)
check("Pilot respects limits",rank.pilot_units.le(rank.eligible_units).all())
fields=["product_name","category_name","supply_type","owner","risk","stock_quantity","standard_cost","target_units","peak_target","eligible_units","restore_units","action"]+cols
outputs={"products":b[fields].reset_index(),"categories":cat.reset_index(),"policies":policy,"stress":stress,
         "holding_cost":rates,"pilot":rank[["product_id","product_name","eligible_units","potential","cumulative","pilot_units","pilot_value"]],
         "funding":b[b.funding>0][fields].sort_values(["lead_funding","reorder_funding","funding"],ascending=False).reset_index(),
         "validation":pd.DataFrame(log)}
for name, frame in outputs.items():
    frame.to_csv(OUT/f"20_{name}.csv",index=False,encoding="utf-8-sig",float_format="%.8f")
print(src, len(log),"checks passed")
print(policy.round(2).to_string(index=False))
print(cat.round(2).to_string(),k,rank.pilot_value.sum())
