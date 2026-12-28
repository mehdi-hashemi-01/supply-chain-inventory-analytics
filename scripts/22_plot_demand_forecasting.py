"""Stage 22 figures. Run after the analysis script."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
from matplotlib.colors import TwoSlopeNorm

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "reports" / "tables"
OUT = ROOT / "assets" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, GRAY, RED, GOLD = "#173649", "#137C78", "#718994", "#B34D3F", "#D59B35"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 12,
                     "text.color": NAVY, "axes.labelcolor": NAVY, "xtick.color": NAVY,
                     "ytick.color": NAVY, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "axes.spines.bottom": False,
                     "axes.titlesize": 15, "axes.titleweight": "bold",
                     "figure.facecolor": "white", "axes.facecolor": "white"})


def read(name):
    return pd.read_csv(TABLES / ("22_" + name + ".csv"))


def figure(title, subtitle, note, n=1):
    f, ax = plt.subplots(1, n, figsize=(13.5, 7.4), squeeze=False)
    f.subplots_adjust(left=.12, right=.92, top=.75, bottom=.17, wspace=.36)
    f.text(.055, .925, title, fontsize=24, fontweight="bold", color=NAVY)
    f.text(.055, .858, subtitle, fontsize=13, color=GRAY)
    f.text(.055, .068, note, fontsize=10.5, color=GRAY)
    f.text(.055, .031, "ADVENTUREWORKS   /   STAGE 22   •   RECORDED SALES THROUGH MAY 2014",
           fontsize=9.5, color=GRAY)
    for a in ax.flat:
        a.tick_params(length=0)
        a.set_axisbelow(True)
    return f, ax.ravel()


def finish(f, name):
    f.savefig(OUT / ("22_" + name + ".png"), dpi=180, facecolor="white")
    plt.close(f)


def money(x, _=None):
    return f"${x/1e6:.1f}M" if abs(x) >= 1e6 else f"${x/1e3:.0f}k"


def label_h(a, values, y, fmt, color=NAVY):
    for v, pos in zip(values, y):
        a.text(v + max(values)*.018, pos, fmt(v), va="center", color=color, fontsize=10, fontweight="bold")


def decision_charts():
    excess = read("excess_matrix")
    order = ["Low demand","Baseline","High demand","Supply delay","Severe delay","Combined stress"]
    classes = ["A","B","C","Zero stock"]
    f,(a,) = figure("Which classes retain excess under stress?",
        "Value above the MA3 target at standard cost, with the number of products above target",
        "Each column uses the same stock snapshot. Values represent separate scenarios. The shading follows dollar value.")
    f.subplots_adjust(left=.14,right=.96,bottom=.2)
    values = excess.pivot(index="inventory_class", columns="scenario", values="excess_value").loc[classes, order]
    counts = excess.pivot(index="inventory_class", columns="scenario", values="above_count").loc[classes, order]
    a.imshow(values,cmap="GnBu",aspect="auto",vmin=0)
    a.set_xticks(range(6),["Low demand","Baseline","High demand","21-day lead","28-day lead","Combined\nstress"])
    a.set_yticks(range(4),["Class A","Class B","Class C","Zero stock"])
    for i, row in enumerate(values.to_numpy()):
        for j,v in enumerate(row):
            ink = "white" if v > .64*values.to_numpy().max() else NAVY
            a.text(j,i-.09,f"${v:,.0f}",ha="center",va="center",weight="bold",fontsize=12,color=ink)
            a.text(j,i+.16,f"{counts.iloc[i,j]} SKUs",ha="center",va="center",fontsize=10,color=ink)
    for j in range(5):
        a.axvline(j+.5,color="white",lw=2)
    for i in range(3):
        a.axhline(i+.5,color="white",lw=2)
    finish(f,"excess_matrix")

    queue = read("review_queue")
    f,axes = figure("How many reorder points would change?",
        "Number of products by direction of change to the MA3 reorder point",
        "The product master contains recorded settings. Stage 19 used a historical average and a different buffer rule.",2)
    f.subplots_adjust(left=.14,right=.96,wspace=.22,top=.72,bottom=.22)
    for ax,col,title in zip(axes,["change_vs_master","change_vs_stage19"],["Against product master","Against Stage 19"]):
        counts = pd.crosstab(queue.category_name,np.sign(queue[col])).reindex(columns=[-1,0,1],fill_value=0)
        y = np.arange(3)
        left = np.zeros(3)
        for j,(c,label) in enumerate([(TEAL,"Lower"),(GRAY,"Equal"),(GOLD,"Higher")]):
            v = counts.iloc[:,j].to_numpy()
            ax.barh(y,v,left=left,height=.49,color=c,label=label)
            for i,num in enumerate(v):
                if num > 0:
                    ax.text(left[i]+num/2,i,str(num),ha="center",va="center",fontsize=10,weight="bold",
                            color=NAVY if j==2 else "white")
            left += v
        ax.set_yticks(y,counts.index if ax is axes[0] else [])
        ax.set_xlim(0,62)
        ax.invert_yaxis()
        ax.set_title(title,loc="left",pad=14)
        ax.grid(axis="x",alpha=.15)
    axes[0].legend(frameon=False,ncol=3,loc="upper left",bbox_to_anchor=(0,-.05),fontsize=10)
    finish(f,"master_reorder")

    m = read("monthly_accuracy").query("strategy == 'MA3'").sort_values("month")
    f,(a,) = figure("When did forecast error increase?",
        "MA3 absolute error as a percentage of recorded units across 102 products",
        "February and April had low recorded volume. Compare errors with the unit totals in the holdout chart.")
    x = np.arange(len(m))
    for split,color in [("Selection",GRAY),("Holdout",TEAL)]:
        keep = m.split.eq(split).to_numpy()
        a.bar(x[keep],m.wape_pct[keep],width=.66,color=color,label=split)
    a.set_xticks(x,m.month)
    a.set_ylabel("WAPE (%)")
    a.set_ylim(0,150)
    a.axvline(3.5,ls="--",lw=1,color=GRAY)
    for j,v in enumerate(m.wape_pct):
        a.text(j,v+3,f"{v:.1f}%",ha="center",weight="bold",fontsize=11)
    a.legend(frameon=False,loc="upper left")
    a.grid(axis="y",alpha=.15)
    finish(f,"monthly_error")

    sens = read("buffer_sensitivity")
    f,(a,b) = figure("How much does the error buffer matter?",
        "14 days to replenish, weekly review and fixed MA3 demand across four buffer assumptions",
        "The chosen multiplier of 1.645 is illustrative. All four settings leave nine products short of lead-time demand.",2)
    f.subplots_adjust(left=.17,right=.96,wspace=.28)
    y = np.arange(len(sens))
    for ax,col,title in [(a,"below_target","Products below target"),(b,"shortfall_value","Below-target value at cost")]:
        v = sens[col].to_numpy()
        ax.barh(y,v,height=.56,color=np.where(sens.multiplier.eq(1.645),TEAL,GRAY))
        ax.set_yticks(y,[f"{k:g}× RMSE" for k in sens.multiplier] if ax is a else [])
        ax.set_xlim(0,v.max()*1.37)
        ax.invert_yaxis()
        ax.set_title(title,loc="left")
        ax.set_xticks([])
        label_h(ax,v,y,lambda z: str(z) if ax is a else f"${z:,.0f}")
    finish(f,"buffer_sensitivity")


def main():
    validation = read("validation")
    if len(validation) != 36 or not validation.status.eq("PASS").all():
        raise ValueError("Run the analysis and resolve any failed checks before plotting.")
    cal = read("calendar").query("month >= '2011-05' and month <= '2014-07'")
    f, (a,) = figure("Why exclude the final two months?",
          "Monthly sales records across the full product catalog",
          "June and July 2014 are excluded from training and testing; the records do not establish zero demand.")
    x = np.arange(len(cal))
    a.bar(x, cal.quantity, color=np.where(cal.used_for_training, TEAL, RED), width=.8)
    f.subplots_adjust(bottom=.22)
    a.set_xticks(x[::4], cal.month.iloc[::4], rotation=35, ha="right")
    a.set_ylabel("Recorded units")
    a.grid(axis="y", alpha=.18)
    a.set_ylim(0,26000)
    a.annotate("Coverage thins", xy=(37, cal.quantity.iloc[37]), xytext=(15, 23500),
               arrowprops=dict(arrowstyle="->", color=RED), color=RED, weight="bold")
    finish(f, "sales_coverage")

    hist = read("monthly_demand").query("scope == 'Modeled'").groupby("month").actual_units.sum()
    pred = read("future_forecast").query("scope == 'Modeled'").groupby("month").forecast_units.sum()
    ma = read("ma3_forecast").query("scope == 'Modeled'").groupby("month").forecast_units.sum()
    f, (a,) = figure("What does the next quarter look like?",
          "102 planning products  |  Monthly recorded units and two alternative projections",
          "June–August 2014 are hypothetical forecasts, not observed future sales. The stage 19 product set is fixed.")
    x = np.arange(len(hist))
    a.plot(x, hist, color=NAVY, linewidth=2.4, label="Recorded")
    xf = np.arange(len(hist)-1, len(hist)+3)
    a.plot(xf, [hist.iloc[-1], *ma], "--o", color=TEAL, label="MA3 planning anchor")
    a.plot(xf, [hist.iloc[-1], *pred], "--o", color=GOLD, label="Selected models")
    a.axvspan(len(hist)-.5, len(hist)+2.6, color=TEAL, alpha=.08)
    f.subplots_adjust(bottom=.22)
    a.set_xticks(np.arange(0, len(hist)+3, 4), [*hist.index, *pred.index][::4], rotation=35, ha="right")
    a.set_ylabel("Recorded / projected units")
    a.legend(loc="upper left", frameon=False, ncol=3)
    a.grid(axis="y", alpha=.18)
    finish(f, "future_forecast")

    # Calendar-month profile, with sample counts and a short history warning.
    h = hist.rename("units").reset_index()
    h["calendar_month"] = pd.to_datetime(h.month).dt.month
    seasonal = h.groupby("calendar_month").units.agg(["median", "min", "max", "count"])
    f, (a,) = figure("Is there a repeatable calendar pattern?",
          "102 planning products  |  Median and range by calendar month, May 2011–May 2014",
          "Only three or four observations per month; the changing sales mix and coverage prevent a strong seasonality claim.")
    xx = np.arange(12)
    a.vlines(xx, seasonal["min"], seasonal["max"], color=GRAY, linewidth=3, alpha=.7)
    a.scatter(xx, seasonal["median"], color=TEAL, s=72, zorder=3, label="Median")
    a.set_xticks(xx, "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split())
    a.set_ylabel("Recorded units")
    a.grid(axis="y", alpha=.18)
    a.legend(frameon=False)
    finish(f, "seasonal_profile")

    patterns = read("demand_patterns")
    order = ["Smooth", "Erratic", "Intermittent", "Lumpy", "Insufficient events", "No recent activity", "No history"]
    count = pd.crosstab(patterns.pattern, patterns.scope).reindex(order, fill_value=0)
    f, (a,) = figure("Which demand histories support planning?",
          "504 catalog products  |  ADI and squared CV on up to 12 post-first-sale months",
          "Sparse or absent recorded sales do not establish zero internal demand; only the screened group gets automatic targets.")
    f.subplots_adjust(left=.19)
    colors = [TEAL, GOLD, GRAY]
    count = pd.DataFrame({"Planning": count.get("Modeled", 0),
                          "Sparse review": count.get("Sparse sales", 0),
                          "Other exclusions": count.drop(columns=["Modeled", "Sparse sales"], errors="ignore").sum(axis=1)})
    left = np.zeros(len(count))
    for label, color in zip(count, colors):
        vals = count[label].to_numpy()
        a.barh(np.arange(len(count)), vals, left=left, color=color, label=label, height=.66)
        left += vals
    a.set_yticks(np.arange(len(count)), count.index)
    a.invert_yaxis()
    label_h(a, left, np.arange(len(count)), lambda v: f"{v:.0f}")
    a.set_xlim(0, left.max()*1.16)
    a.legend(loc="upper right", frameon=False)
    finish(f, "demand_patterns")

    m = read("model_accuracy").sort_values("coverage_pct", ascending=False)
    names = m.model.str.replace("SARIMA(1,0,0)(0,1,0)[12]", "Seasonal AR(1)", regex=False)
    f, (a,b) = figure("Does model complexity improve accuracy?",
          "One-month rolling holdout, February–May 2014  |  102 planning products",
          "Partial-coverage models are compared against the selected strategy on identical rows; do not rank all bars directly.", 2)
    f.subplots_adjust(left=.19, right=.94, wspace=.39)
    y = np.arange(len(m))
    a.barh(y, m.wape_pct, color=TEAL, height=.33, label="Candidate")
    a.barh(y+.35, m.selected_wape_same_rows_pct, color=GRAY, height=.33, label="Selected, same rows")
    f.subplots_adjust(bottom=.23)
    a.set_yticks(y+.17, names)
    a.invert_yaxis()
    a.set_title("Holdout WAPE (%)", loc="left")
    a.legend(frameon=False, fontsize=9, loc="lower left", bbox_to_anchor=(0,-.17), ncol=2)
    b.barh(y+.17, m.coverage_pct, color=GOLD, height=.55)
    b.set_yticks(y+.17, [])
    b.invert_yaxis()
    b.set_title("Holdout coverage (%)", loc="left")
    b.set_xlim(0, 123)
    label_h(b, m.coverage_pct.to_numpy(), y+.17, lambda v: f"{v:.0f}%")
    a.grid(axis="x", alpha=.15); b.grid(axis="x", alpha=.15)
    finish(f, "model_accuracy")

    sparse = read("sparse_model_accuracy")
    sparse = sparse[sparse.coverage_pct.eq(100)].sort_values("mae")
    f,(a,)=figure("Can intermittent models handle sparse sales?",
          "16 sparse-sales review products  |  64 matched holdout observations and only 35 recorded units",
          "MAE is used here because the denominator for WAPE is tiny. These SKUs remain outside automatic replenishment planning.")
    f.subplots_adjust(left=.21)
    y=np.arange(len(sparse))
    a.barh(y,sparse.mae,color=[TEAL if x=="MA3" else GRAY for x in sparse.model],height=.66)
    a.set_yticks(y,sparse.model); a.invert_yaxis()
    label_h(a,sparse.mae.to_numpy(),y,lambda v:f"{v:.2f}")
    a.set_xlim(0,sparse.mae.max()*1.18); a.set_xlabel("Mean absolute error (units)")
    a.grid(axis="x",alpha=.15)
    finish(f,"sparse_demand_accuracy")

    ca = read("category_accuracy").query("scope == 'Modeled'")
    piv = ca.pivot(index="category_name", columns="strategy", values="wape_pct").reindex(["All","Accessories","Bikes","Clothing"])
    f, (a,) = figure("Where is forecast error highest?",
          "WAPE across all four holdout months  |  Same 102 products",
          "WAPE measures absolute error relative to recorded sales; it can exceed 100%. Forecasts remain planning proxies.")
    y = np.arange(len(piv))
    for j, (name,color) in enumerate([("MA3",TEAL),("Selected",GRAY)]):
        vals=piv[name].to_numpy()
        a.barh(y+j*.33, vals, height=.3, color=color, label=name)
        label_h(a, vals, y+j*.33, lambda v:f"{v:.1f}%")
    a.set_yticks(y+.16,piv.index); a.invert_yaxis()
    a.set_xlim(0,piv.max().max()*1.25)
    a.legend(loc="upper right",frameon=False)
    finish(f, "category_accuracy")

    bt = read("backtest").query("scope == 'Modeled' and split == 'Holdout' and model == 'MA3'")
    selected = read("selected_holdout").query("scope == 'Modeled'")
    actual = bt.groupby("month").actual.sum()
    a_ma = bt.groupby("month").predicted.sum()
    a_sel = selected.groupby("month").predicted.sum()
    f, (a,) = figure("How closely did forecasts track recorded sales?",
          "Four rolling one-month forecasts  |  Portfolio totals can hide errors at SKU level",
          "Training expands through the month before each prediction; model choices were frozen by January 2014.")
    x=np.arange(4)
    a.plot(x,actual,"-o",color=NAVY,label="Recorded",linewidth=2.5,markersize=8)
    a.plot(x,a_ma,"--o",color=TEAL,label="MA3",linewidth=2)
    a.plot(x,a_sel,"--o",color=GOLD,label="Selected",linewidth=2)
    a.set_xticks(x,actual.index); a.set_ylabel("Recorded / predicted units")
    a.legend(frameon=False,ncol=3,loc="upper right")
    a.set_ylim(0,max(actual)*1.12)
    a.grid(axis="y",alpha=.18)
    finish(f,"holdout_forecasts")

    f, axes = figure("Where did the forecasts over- or under-estimate?",
          "Signed aggregate forecast error by category and holdout month  |  % of recorded units",
          "Negative values underestimate sales. Positive and negative errors can cancel; bias is not an accuracy measure.",2)
    f.subplots_adjust(left=.14,right=.9,wspace=.4,bottom=.23)
    grids=[]
    for data in [bt,selected]:
        g=data.groupby(["category_name","month"])[["predicted","actual"]].sum()
        grids.append((100*(g.predicted-g.actual)/g.actual.replace(0,np.nan)).unstack())
    lim=max(abs(g.to_numpy()).max() for g in grids)
    for a,g,title in zip(axes,grids,["MA3","Selected strategy"]):
        im=a.imshow(g,cmap="RdBu",norm=TwoSlopeNorm(vmin=-lim,vcenter=0,vmax=lim),aspect="auto")
        a.set_xticks(range(4),g.columns,rotation=35,ha="right")
        a.set_yticks(range(3),g.index)
        a.set_title(title,loc="left")
        for i in range(3):
            for j in range(4):
                v=g.iloc[i,j]; a.text(j,i,f"{v:+.0f}%",ha="center",va="center",weight="bold",
                                       color="white" if abs(v)>.58*lim else NAVY,fontsize=10)
    f.colorbar(im,ax=list(axes),fraction=.025,pad=.035)
    finish(f,"forecast_bias")

    mh=read("multihorizon_accuracy").query("scope == 'Modeled'")
    f,(a,)=figure("Does accuracy hold over three months?",
          "Two fixed origins: February and March 2014  |  204 product forecasts per method and horizon",
          "The two windows overlap; these horizon-specific errors are descriptive, not independent statistical tests.")
    for name,c in [("MA3",TEAL),("Selected",GOLD)]:
        g=mh[mh.strategy.eq(name)]
        a.plot(g.horizon,g.wape_pct,"-o",label=name,color=c,linewidth=2.5)
        for x,v in zip(g.horizon,g.wape_pct):
            above = (name == "MA3") == (x == 2)
            a.text(x, v + (3 if above else -6), f"{v:.1f}%", ha="center", color=c, weight="bold")
    a.set_xticks([1,2,3],["Month 1","Month 2","Month 3"])
    a.set_ylim(0,90); a.set_xlim(.85,3.15); a.set_ylabel("WAPE (%)")
    a.legend(frameon=False,loc="lower left",ncol=2); a.grid(axis="y",alpha=.18)
    finish(f,"multihorizon_accuracy")

    plan=read("inventory_plan")
    risks=["Lead-time risk","Buffer risk","Below target","At target","Above target"]
    mat=pd.crosstab(plan.inventory_class,plan.risk).reindex(index=["A","B","C","Zero stock"],columns=risks,fill_value=0)
    f,(a,)=figure("Which inventory classes carry each risk?",
          "MA3 planning anchor  |  14 calendar days to replenish + 7 days between reviews",
          "Counts compare the recorded stock snapshot with a modeled target, not observed future stockouts.")
    f.subplots_adjust(left=.14,right=.94)
    a.imshow(mat,cmap="GnBu",aspect="auto")
    a.set_xticks(range(5),["Lead-time\nrisk","Buffer\nrisk","Below\ntarget","At\ntarget","Above\ntarget"])
    a.set_yticks(range(4),["Class A","Class B","Class C","Zero stock"])
    for i in range(4):
        for j in range(5):
            z=mat.iloc[i,j]; a.text(j,i,str(z),ha="center",va="center",fontsize=17,
                                   fontweight="bold",color="white" if z>mat.to_numpy().max()*.6 else NAVY)
    finish(f,"stockout_matrix")

    cat=read("inventory_categories").sort_values("excess_value",ascending=False)
    f, (a,b)=figure("Where are modeled inventory gaps concentrated?",
          "MA3 baseline  |  At standard cost in USD",
          "Above-target and below-target balances are different SKU-level gaps; neither is realized cash.",2)
    f.subplots_adjust(left=.17,right=.9,wspace=.46)
    y=np.arange(len(cat))
    for ax,col,c,title in [(a,"excess_value",TEAL,"Above target"),(b,"shortfall_value",RED,"Below target")]:
        vals=cat[col].to_numpy(); ax.barh(y,vals,color=c,height=.65)
        ax.set_yticks(y,cat.category_name if ax is a else []); ax.invert_yaxis()
        ax.set_xlim(0,max(vals)*1.32); label_h(ax,vals,y,lambda v:f"${v:,.0f}")
        ax.set_xticks([]); ax.set_title(title,loc="left")
    finish(f,"excess_inventory")

    f,(a,)=figure("How does the reorder threshold change?",
          "Historical-average Stage 19 threshold versus forecast-based MA3 threshold",
          "A change can arise from both the forecast and the error buffer; per-product thresholds require operational review.")
    m=max(plan.forecast_reorder.max(),plan.stage19_reorder.max())*1.08
    a.plot([0,m],[0,m],"--",color=GRAY,lw=1.5)
    for c,g in plan.groupby("category_name"):
        a.scatter(g.stage19_reorder,g.forecast_reorder,label=c,s=40,alpha=.8)
    a.set(xlim=(0,m),ylim=(0,m),xlabel="Stage 19 reorder units",ylabel="Stage 22 reorder units")
    a.legend(frameon=False,ncol=3); a.grid(alpha=.15)
    finish(f,"reorder_comparison")

    sc=read("scenario_summary")
    f,(a,b)=figure("How sensitive is the forecast-based plan?",
          "MA3 forecast anchor  |  Demand and supply timing alternatives",
          "These scenarios cannot be added. They are modeled exposure at standard cost, not savings or realized losses.",2)
    f.subplots_adjust(left=.19,right=.94,wspace=.32)
    y=np.arange(len(sc))
    a.barh(y,sc.excess_value,color=TEAL,height=.32,label="Above")
    a.barh(y+.35,sc.shortfall_value,color=RED,height=.32,label="Below")
    a.set_yticks(y+.17,sc.scenario); a.invert_yaxis()
    a.xaxis.set_major_formatter(FuncFormatter(money)); a.set_title("Value gaps",loc="left"); a.legend(frameon=False)
    b.barh(y+.17,sc.lead_risk,color=GOLD,height=.58)
    b.set_yticks(y+.17,[]); b.invert_yaxis(); b.set_xlim(0,sc.lead_risk.max()*1.18)
    b.set_title("Lead-time flags",loc="left")
    label_h(b,sc.lead_risk.to_numpy(),y+.17,lambda v:str(v))
    finish(f,"risk_scenarios")

    f,(a,)=figure("Which products should planners review first?",
          "MA3 baseline lead-time risk  |  Expected lead-time sales above recorded stock, valued at standard cost",
          "Confirm physical balances, reservations and in-transit replenishment before taking action.")
    f.subplots_adjust(left=.35,right=.91)
    top=plan[plan.risk.eq("Lead-time risk")].sort_values("lead_gap_value",ascending=False)
    y=np.arange(len(top)); a.barh(y,top.lead_gap_value,color=RED,height=.65)
    a.set_yticks(y,top.product_name); a.invert_yaxis(); a.set_xlim(0,top.lead_gap_value.max()*1.22)
    label_h(a,top.lead_gap_value.to_numpy(),y,lambda v:f"${v:,.0f}"); a.set_xticks([])
    finish(f,"review_priorities")
    decision_charts()
    print("Stage 22 figures:",len(list(OUT.glob("22_*.png"))))


if __name__ == "__main__":
    main()
