"""Generate 12 PNG figures and the standalone dashboard after Stage 19 validation."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
T=ROOT/"reports"/"tables"
OUT=ROOT/"assets"/"figures"
NAVY,TEAL,RED,GOLD,GRAY="#17364A","#117C76","#B74B3E","#CF8B29","#617986"
COLORS=[RED,GOLD,GRAY,NAVY,TEAL]
plt.rcParams.update({"font.size":12,"text.color":NAVY,"text.parse_math":False,
    "xtick.color":NAVY,"ytick.color":NAVY,"axes.labelcolor":GRAY,
    "xtick.major.size":0,"ytick.major.size":0,**{"axes.spines."+k:False for k in ["top","right","left","bottom"]}})


def read(key):
    return pd.read_csv(T/f"19_{key}.csv")


def money(x):
    return f"${x/1e6:.2f}M" if x>=1e6 else f"${x:,.0f}"


def page(title,sub):
    f=plt.figure(figsize=(14,7.6))
    f.text(.045,.908,title,fontsize=22,weight="bold")
    f.text(.045,.845,sub,color=GRAY,fontsize=12.5)
    return f


def save(f,name,note):
    f.text(.045,.079,note,fontsize=11,color=GRAY)
    f.text(.045,.034,"ADVENTUREWORKS    /    STAGE 19      •      AUG 2013 – MAY 2014      /      SCENARIO ANALYSIS",fontsize=9,color=GRAY)
    f.savefig(OUT/f"19_inventory_{name}.png",dpi=150)
    plt.close(f)


def bars(f,labels,values,colors,fmt=str,left=.22):
    a=f.add_axes([left,.16,.95-left,.60])
    top=max(max(values),1)
    a.barh(range(len(values)),values,color=colors,height=.58)
    a.set_yticks(range(len(labels)),labels)
    a.tick_params(pad=10)
    a.set_xlim(0,top*1.28)
    a.set_xticks([])
    a.invert_yaxis()
    for i,v in enumerate(values):
        a.text(v+.017*top,i,fmt(v),va="center",weight="bold")


def compare(g,labels,key,title,sub,foot):
    f=page(title,sub)
    a=f.add_axes([.22,.19,.72,.52])
    y=np.arange(len(g))
    top=max(g.excess_value.max(),g.shortfall_value.max(),1)
    for col,name,color,h in [("excess_value","Above target",TEAL,-.17),("shortfall_value","Below target",RED,.17)]:
        a.barh(y+h,g[col],height=.29,color=color,label=name)
        for i,v in enumerate(g[col]):
            a.text(v+.012*top,i+h,money(v),va="center",fontsize=10.5,weight="bold")
    a.set_xlim(0,top*1.20)
    a.set_yticks(y,labels)
    a.tick_params(pad=12)
    a.set_xticks([])
    a.invert_yaxis()
    a.legend(loc="lower left",bbox_to_anchor=(0,1.01),ncol=2,frameon=False)
    save(f,key,foot)


def main():
    valid=read("inventory_validation")
    if valid.empty or not valid.status.eq("PASS").all():
        raise ValueError("Run the analysis and resolve validation failures.")
    OUT.mkdir(exist_ok=True,parents=True)
    b=read("target_inventory")
    s=read("scenario_summary")
    m=read("abc_risk_matrix")
    cat=read("category_risk")
    base=s.iloc[0]
    bands=m.risk.unique()
    note=f"{len(b)} products   |   {int(base.lead_days)} days to replenish   |   {int(base.review_days)} days between reviews"
    f=page("Which products need a closer look?",note)
    bars(f,bands,b.risk.value_counts().reindex(bands,fill_value=0),COLORS)
    save(f,"distribution","The first three groups are below target. Lead-time risk means cover is shorter than the assumed wait.")
    f=page("How large are the baseline gaps?","Standard cost in USD   |   Each product contributes to only one side of the target.")
    bars(f,["Above target","Below target"],[base.excess_value,base.shortfall_value],[TEAL,RED],money)
    save(f,"valuation","Stock on one product cannot remedy a shortage on another. Neither amount measures realized savings.")
    f=page("How many calendar days does stock cover?",f"Median coverage is {b.cover_days.median():.1f} days at the recorded sales rate.")
    counts=pd.cut(b.cover_days,[0,14,30,60,90,180,np.inf],right=False).value_counts(sort=False)
    bars(f,["Under 14","14 to <30","30 to <60","60 to <90","90 to <180","180 or more"],counts,[RED,GOLD,GRAY,NAVY,TEAL,TEAL])
    save(f,"coverage","Coverage equals recorded stock divided by mean daily sales. Zero stock is retained when sales history qualifies.")
    f=page("Where does recorded stock diverge from target?",note)
    a=f.add_axes([.105,.22,.85,.52])
    limit=max(b.stock_quantity.max(),b.target_units.max())*1.08
    a.plot([0,limit],[0,limit],"--",color=GRAY,lw=1.3)
    for label,color in zip(bands,COLORS):
        k=b[b.risk==label]
        a.scatter(k.target_units,k.stock_quantity,color=color,s=52,label=label,alpha=.84,edgecolor="white",linewidth=.4)
    a.set(xlim=(-10,limit),ylim=(-10,limit),xlabel="Modeled target (units)",ylabel="Recorded stock (units)")
    a.legend(ncol=5,fontsize=10,frameon=False,loc="lower center",bbox_to_anchor=(.5,1))
    save(f,"target","The diagonal marks equality. Points below it have less stock than the modeled target.")
    f=page("Which inventory classes carry each risk?","Baseline product counts   |   The zero-stock group has no positive stock value for ABC ranking.")
    a=f.add_axes([.15,.22,.81,.52])
    v=m.products.to_numpy().reshape(4,5)
    a.imshow(v,cmap="GnBu",aspect="auto",vmin=0)
    a.set_xticks(range(5),bands)
    a.set_yticks(range(4),["Class A","Class B","Class C","Zero stock"])
    a.tick_params(pad=10)
    for (i,j),val in np.ndenumerate(v):
        a.text(j,i,str(val),ha="center",va="center",fontsize=17,weight="bold",color="white" if val>v.max()*.65 else NAVY)
    save(f,"matrix","Below target is the residual group with stock at or above the modeled reorder threshold.")
    for key,col,title,sub,color in [
        ("excess","excess_value","Which balances are furthest above target?","Largest baseline amounts above target at standard cost",TEAL),
        ("stockout","lead_gap_value","Which products may run out before replenishment?","Expected lead-time demand above recorded stock, valued at standard cost",RED)]:
        g=b[b[col]>0].nlargest(8,col)
        f=page(title,sub)
        if len(g):
            bars(f,g.product_name,g[col],color,money,.36)
        else:
            f.text(.15,.55,"No positive gaps in this run.")
        save(f,key,"Confirm inbound dates, allocations and physical balances before acting on these estimates.")
    compare(cat,cat.category_name,"categories","How do gaps differ across categories?",note,
            "Only products with enough recorded sales and a known stock balance enter the model.")
    for key,ids,x,title,n in [
        ("demand",[1,0,2],"demand_factor","What changes when demand shifts?","Lead time stays at 14 days. The scenario scales both the average and the buffer."),
        ("lead_time",[0,3,4],"lead_days","What changes when replenishment takes longer?","Daily sales stay at the historical average. Only the assumed wait changes."),
        ("scenarios",list(range(len(s))),"scenario","How do all seven scenarios compare?","The product set and recorded stock remain fixed across cases.")]:
        g=s.iloc[ids]
        labels=[f"{v:.0%} of base" if key=="demand" else f"{v} days" if key=="lead_time" else v for v in g[x]]
        compare(g,labels,key,title,n,"Values use standard cost. Scenarios are alternatives and cannot be summed.")
    f=page("How should planners sequence the review?","Product count by proposed priority across all seven scenarios")
    bars(f,["P1   Immediate check","P2   Supply review","P3   Planning review","Monitor"],
         b.priority19.value_counts().reindex(["P1","P2","P3","Monitor"],fill_value=0),[RED,GOLD,TEAL,GRAY],left=.255)
    save(f,"actions","P1 covers baseline lead-time risk. P2 includes additional stress cases and products below the baseline reorder threshold.")
    template=(ROOT/"scripts"/"19_dashboard.html").read_text(encoding="utf-8")
    fields="scenario product_id product_name category_name abc stock_quantity target_units scenario_cover_days risk excess_value shortfall_value lead_gap_value priority19 owner action".split()
    data=read("scenario_analysis").merge(b[["product_id","priority19","owner","action"]],on="product_id",validate="many_to_one")
    payload=data[fields].to_json(orient="records").replace("<",r"\u003c")
    (T.parent/"19_inventory_risk_dashboard.html").write_text(template.replace("__DATA__",payload),encoding="utf-8")
    print("Saved 12 figures and the offline dashboard.")


if __name__=="__main__":
    main()
