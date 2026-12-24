"""Generate PNG figures from validated Stage 20 tables."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np

root=Path(__file__).resolve().parents[1]
out=root/"assets"/"figures"
out.mkdir(exist_ok=True,parents=True)
def read(name):
    return pd.read_csv(root/"reports"/"tables"/f"20_{name}.csv")

if not read("validation").status.eq("PASS").all():
    raise ValueError("Check Stage 20 validation")
p,c,s,h,r=[read(key) for key in ["policies","categories","stress","holding_cost","pilot"]]
navy,teal,red,gray="#163549","#10776f","#b44f40","#546c78"
plt.rcParams.update({"font.size":12,"text.color":navy,"ytick.color":navy,"axes.edgecolor":"white"})
def money(v):
    return f'{"−" if v<0 else ""}${abs(v):,.0f}'
def canvas(title,sub):
    fig=plt.figure(figsize=(14,7.5))
    fig.text(.045,.90,title,fontsize=21,weight="bold")
    fig.text(.045,.835,sub,color=gray)
    return fig
def finish(fig,key,note):
    fig.text(.045,.085,note,color=gray,fontsize=11)
    fig.text(.045,.033,"ADVENTUREWORKS     /     STAGE 20       •       STANDARD COST, USD       /       "+key.upper(),fontsize=9,color=gray)
    fig.savefig(out/f"20_{key}.png",dpi=150)
    plt.close(fig)
def bars(key,title,sub,labels,values,note):
    f=canvas(title,sub)
    ax=f.add_axes([.29,.17,.66,.58])
    v=np.asarray(values)
    span=max(v.max(),0)-min(v.min(),0) or 1
    ax.barh(range(len(v)),v,height=.56,color=[teal if n>=0 else red for n in v])
    ax.set_yticks(range(len(v)),labels)
    ax.invert_yaxis()
    ax.set_xticks([])
    ax.tick_params(length=0,pad=12)
    ax.axvline(0,color=gray,lw=.8)
    ax.set_xlim(min(v.min(),0)-.16*span,max(v.max(),0)+.16*span)
    for i,n in enumerate(v):
        ax.text(n+(.012 if n>=0 else -.012)*span,i,money(n),ha="left" if n>=0 else "right",va="center",weight="bold",fontsize=11)
    finish(f,key,note)
bars("policies","How much inventory value could the plan free up?",
     "Each plan fills all baseline gaps. The percentage applies only to units above every tested target.",
     [f"{i}% reduction" for i in p.percent],p.net_release,"Negative values require additional inventory investment. Reductions round down to whole units per product.")
bars("categories","Which categories need more inventory investment?",
     "Net reduction at the full tested limit after restoring baseline targets.",c.category_name,c.net_release,
     "A positive category total can include shortages on individual products. Check each product before changing orders.")
bars("funding","How much inventory would each service threshold require?",
     "Each bar starts from recorded stock. Replenishment uses whole units.",
     ["Lead-time demand","Reorder threshold","Weekly review target"],c[["lead_funding","reorder_funding","funding"]].sum(),
     "These are alternative funding levels. The weekly target includes the two lower levels.")
g=s[s.percent==100]
bars("stress","When does the plan require additional investment?",
     "Full reduction followed by baseline replenishment and any additional units needed for each scenario.",
     g.scenario,g.net_after_extra_fill,"Negative values indicate investment above the original balance. Each row represents a separate demand and lead-time case.")
a=r.head(7)
bars("products","Which products offer the largest reductions?",
     "Value above the highest modeled target for each product.",a.product_name,a.potential,
     "Confirm production schedules, reservations and future orders before deferring a lot.")
m=h.pivot(index="percent",columns="annual_rate",values="annual_cost_reduction")
f=canvas("How sensitive is annual carrying cost to the assumed rate?","Annual cost reduction if the new balances persist for a full year. Negative amounts indicate higher costs.")
ax=f.add_axes([.18,.18,.76,.53])
ax.imshow(m,cmap="BrBG",vmin=-abs(m.values).max(),vmax=abs(m.values).max(),aspect="auto")
ax.set_xticks(range(len(m.columns)),[f"{i:.0%} rate" for i in m.columns])
ax.xaxis.tick_top()
ax.set_yticks(range(len(m)),[f"{i}% reduction" for i in m.index])
ax.tick_params(length=0,pad=10)
for (i,j),v in np.ndenumerate(m.values):
    ax.text(j,i,money(v),ha="center",va="center",color="white" if abs(v)>abs(m.values).max()*.55 else navy,weight="bold")
finish(f,"holding","Rates are illustrative. Annual costs and one-time changes in inventory value are reported separately.")
print(out)
