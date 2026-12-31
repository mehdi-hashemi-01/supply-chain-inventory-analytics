"""Generate the Stage 23 figures from the two simulation runs."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets'/'figures'
OUT.mkdir(exist_ok=True,parents=True)
ink,teal,slate,gold,red='#183747','#127974','#708792','#CB8E2D','#AF4B3B'
plt.rcParams.update({'font.size':12,'text.color':ink,'axes.labelcolor':ink,'xtick.color':ink,
                     'ytick.color':ink,'axes.spines.top':False,'axes.spines.bottom':False,
                     'axes.spines.left':False,'axes.spines.right':False,'axes.titleweight':'bold',
                     'axes.titlelocation':'left','axes.titlepad':14,'axes.titlecolor':ink,
                     'xtick.major.size':0,'ytick.major.size':0,'axes.axisbelow':True})

def read(name):
    return pd.read_csv(ROOT/'reports'/'tables'/('23_'+name+'.csv'))

def frame(title,sub,n=1,left=.17,right=.91,bottom=.245,top=.725,gap=.30):
    fig,ax=plt.subplots(1,n,figsize=(14,7.7))
    fig.subplots_adjust(left=left,right=right,top=top,bottom=bottom,wspace=gap)
    fig.text(.05,.897,title,fontsize=22,weight='bold')
    fig.text(.05,.834,sub,fontsize=13,color='#516D77')
    return fig,ax

def finish(fig,name,note):
    fig.text(.05,.087,note,color='#516D77',size=11)
    fig.text(.05,.042,'ADVENTUREWORKS     /     STAGE 23      •      INVENTORY POLICY SIMULATION',size=9,color=slate)
    fig.savefig(OUT/('23_'+name+'.png'),dpi=155)
    plt.close(fig)

def bars(ax,labels,values,title,formatter,colors=teal,limit=None):
    y=np.arange(len(values))
    ax.set_title(title)
    ax.barh(y,values,color=colors,height=.58)
    ax.set_yticks(y,labels)
    ax.set_xlim(0,limit or max(values)*1.22)
    ax.set_xticks([])
    ax.invert_yaxis()
    for i,x in enumerate(values):
        ax.annotate(formatter(x),(x,i),xytext=(7,0),textcoords='offset points',va='center',weight='bold',size=11)

def cash(x):return f'${x:,.0f}'
def pct(x):return f'{x:.2f}%'
def millions(x,pos):return f'${x/1e6:.2f}M'

base=read('portfolio').query("scenario=='Baseline'")
rules=read('final_plan')
sc=read('final_scenarios')
final=sc[sc.plan=='Refined'].reset_index(drop=True)
week=sc[sc.plan=='Stage 22 weekly'].reset_index(drop=True)
names=base.plan.tolist()
colors=[slate,slate,gold,slate,slate,teal]
fig,(a,b)=frame('What did the first policy search deliver?',
    'First pass   /   256 independent test years per product   /   14 days to replenish',2,left=.19,right=.95,gap=.21)
bars(a,names,base.annual_cost.to_numpy(),'Annual holding and order cost',cash,colors,1.66e6)
bars(b,['']*6,base.fill_pct.to_numpy(),'Immediate unit fill',pct,colors,120)
b.axvline(95,color=red,lw=1,ls='--',ymin=0,ymax=1)
finish(fig,'first_pass','The fixed-lot comparison includes one fallback. Eight products in the selected mix miss the 95% test target.')

fig,(a,b)=frame('How does a stricter service target affect cost?',
    'Refined search   /   Minimum integer thresholds for eight designs per product   /   512 simulated years',2,left=.09,right=.94,gap=.3)
fr=read('final_frontier')
a.plot(fr.goal_pct,fr.annual_cost,color=teal,marker='o',ms=8,lw=2.8)
a.set_title('Portfolio cost at each fill requirement')
a.grid(axis='y',alpha=.25)
a.yaxis.set_major_formatter(FuncFormatter(millions))
a.set_xlabel('Minimum simulated fill per product (%)',labelpad=10)
a.set_ylim(fr.annual_cost.min()*.86,fr.annual_cost.max()*1.14)
a.scatter([96.5],fr.loc[fr.goal_pct==96.5,'annual_cost'],s=100,color=gold,zorder=4)
a.set_xticks([90,92,94,96,98,99])
bars(b,[f'{g:g}%' for g in fr.goal_pct],fr.annual_cost.to_numpy(),'Annual cost in the search sample',cash,[teal if v==96.5 else slate for v in fr.goal_pct],max(fr.annual_cost)*1.35)
finish(fig,'frontier','The 96.5% search threshold leaves room for sampling error. Independent test results follow separately.')

fig,(a,b)=frame('What changes under the refined policy?',
    'Independent test   /   1,024 paired years   /   Annual USD at standard cost and a 14-day lead time',2,left=.18,right=.93,gap=.30,top=.71,bottom=.285)
for ax,metric,title in [(a,'ordering_cost','Order and setup cost'),(b,'holding_cost','Inventory holding cost')]:
    bars(ax,['Weekly','Refined'] if ax==a else ['',''],[week.loc[0,metric],final.loc[0,metric]],title,cash,[slate,teal],max(week.loc[0,metric],final.loc[0,metric])*1.34)
finish(fig,'cost_components','One charge per positive product receipt. This comparison excludes backlog, capacity, expediting and lost-margin costs.')

fig,(a,b)=frame('Does delivery timing change the service outcome?',
    'Frozen policies   /   1,024 paired test years   /   Same demand paths for both policies within a scenario',2,left=.18,right=.95,gap=.23)
for ax,metric,title,fmt,xlim in [(a,'fill_pct','Immediate unit fill',pct,123),(b,'below_floor','Products below 95% fill',lambda x:f'{x:.0f}',119)]:
    y=np.arange(len(final))
    for delta,t,c,lab in [(-.175,week,slate,'Stage 22 weekly'),(.175,final,teal,'Refined')]:
        ax.barh(y+delta,t[metric],height=.31,color=c,label=lab)
        for i,v in enumerate(t[metric]):
            ax.text(v+1.5,i+delta,fmt(v),va='center',size=9.7,weight='bold',color=c)
    ax.set_yticks(y,final.scenario if ax==a else ['']*len(y))
    ax.set_xticks([])
    ax.set_xlim(0,xlim)
    ax.set_title(title)
    ax.invert_yaxis()
a.legend(loc='upper left',bbox_to_anchor=(0,-.015),ncol=2,frameon=False,fontsize=10)
finish(fig,'stress','Combined stress assumes a 28-day lead time and 20% higher demand. Each row is a separate alternative.')

fig,ax=frame('Where is service most uncertain?',
    'Ten lowest confidence limits for immediate fill   /   Refined baseline   /   1,024 simulated years',left=.31,right=.93,bottom=.22,top=.763)
weak=rules.nsmallest(10,'fill_low')
for i,r in enumerate(weak.itertuples()):
    c=red if r.fill_pct<95 else gold if r.fill_low<95 else teal
    ax.plot([r.fill_low,r.fill_high],[i,i],color=c,lw=2.3)
    ax.scatter(r.fill_pct,i,color=c,s=62,zorder=4)
    ax.text(r.fill_high+.06,i,pct(r.fill_pct),va='center',size=10,weight='bold')
ax.set_yticks(range(10),weak.product_name)
ax.invert_yaxis()
ax.set_xlim(min(94.8,weak.fill_low.min()-.2),weak.fill_high.max()+.62)
ax.axvline(95,ls='--',c=red)
ax.grid(axis='x',alpha=.18)
ax.xaxis.set_major_formatter(FuncFormatter(lambda x,pos:f'{x:g}%'))
finish(fig,'uncertainty','Intervals show approximate 95% Monte Carlo uncertainty for each product. They exclude errors in the demand model.')

fig,(a,b)=frame('How often is demand filled before a shortage?',
    'Refined plan   /   Immediate service by unit and by complete replenishment cycle',2,left=.18,right=.94,gap=.24)
cc=[teal if x>=95 else red for x in final.fill_pct]
bars(a,final.scenario,final.fill_pct.to_numpy(),'Units supplied immediately',pct,cc,123)
bars(b,['']*len(final),final.cycle_service_pct.to_numpy(),'Cycles without a backlog',pct,slate,123)
finish(fig,'service','A long replenishment cycle can contain a shortage even if most units are supplied immediately.')

fig,(a,b)=frame('How far do the selected settings move from EOQ?',
    'Refined plan   /   Fixed-lot items only   /   Both axes use units per product',2,left=.095,right=.94,gap=.27,bottom=.255)
fixed=rules.query("policy=='Q'")
for ax,old,new,title,xlabel,ylabel in [(a,'eoq','lot','Lot quantity','Integer EOQ','Selected lot'),(b,'forecast_reorder','level','Order threshold','Stage 22 reorder point','Refined reorder point')]:
    top=max(fixed[old].max(),fixed[new].max())*1.1
    ax.plot([1,top],[1,top],ls='--',color=slate,lw=1.3)
    for (name,t),col in zip(fixed.groupby('category_name'),[gold,teal,ink]):
        ax.scatter(t[old],t[new],s=39,label=name,color=col,alpha=.8,edgecolor='white',linewidth=.45)
    ax.set(xscale='log',yscale='log',xlabel=xlabel,ylabel=ylabel)
    ax.set_title(title)
    ax.set_xlim(min(fixed[old].min(),fixed[new].min())*.8,top)
    ax.set_ylim(min(fixed[old].min(),fixed[new].min())*.8,top)
    ax.grid(alpha=.22)
    for x in (ax.xaxis,ax.yaxis):
        x.set_major_formatter(FuncFormatter(lambda x,pos:f'{x:,.0f}'))
fig.legend(*a.get_legend_handles_labels(),loc='center',bbox_to_anchor=(.5,.161),ncol=3,frameon=False,fontsize=10)
finish(fig,'settings','Dashed lines mark equal quantities. Log scales keep low-volume and high-volume products visible.')

e=read('exposure').query("scenario=='Baseline'").nlargest(8,'mean_gap_value')
fig,(a,b)=frame('Which balances need a physical check?',
    'Current stock only   /   First 14 days   /   No open orders assumed   /   256 simulated demand paths',2,left=.33,right=.955,gap=.22)
bars(a,e.product_name,e.mean_gap_value.to_numpy(),'Mean shortfall at cost',cash,red,e.mean_gap_value.max()*1.38)
bars(b,['']*8,e.gap_probability_pct.to_numpy(),'Paths with any shortfall',lambda x:f'{x:.1f}%',slate,129)
finish(fig,'snapshot','The initial stock check is separate from ongoing replenishment. A small probability can still carry a large dollar exposure.')

s=read('cost_sensitivity')
mat=s.pivot_table(index='order_fee',columns='annual_rate',values='changed',aggfunc='sum')
fig,ax=frame('How much do assumed costs affect the choice?',
    'First-pass grid   /   Count of products switching rules from the $50 and 20% baseline',left=.23,right=.88,top=.71,bottom=.235)
ax.imshow(mat.to_numpy(),aspect='auto',cmap='GnBu',vmin=0,vmax=mat.values.max())
ax.set_yticks(range(3),[cash(x)+' per event' for x in mat.index])
ax.set_xticks(range(3),[f'{100*x:g}% holding rate' for x in mat.columns])
ax.tick_params(pad=11)
ax.xaxis.tick_top()
for (i,j),v in np.ndenumerate(mat.values):
    ax.text(j,i,str(int(v)),ha='center',va='center',weight='bold',size=18,color='white' if v>=45 else ink)
finish(fig,'sensitivity','Each cell reprices the same grid of candidate lots and thresholds. Recalculated EOQs are included in the CSV for comparison.')

paths=read('final_paths').query("scenario=='Baseline'").pivot(index='path',columns='plan',values='annual_cost')
delta=paths.Refined-paths['Stage 22 weekly']
fig,ax=frame('How consistent is the annual cost difference?',
    'Refined minus Stage 22 weekly   /   Each pair uses the same simulated demand',left=.105,right=.93,bottom=.24,top=.73)
ax.hist(delta,bins=32,color=teal,edgecolor='white')
ax.axvline(delta.mean(),color=ink,ls='--',lw=2,label='Mean difference  '+cash(delta.mean()))
ax.legend(frameon=False,loc='upper right',fontsize=11)
ax.xaxis.set_major_formatter(FuncFormatter(lambda x,pos:f'${x/1000:,.0f}k'))
ax.set(xlabel='Annual cost difference (USD)',ylabel='Simulated years')
ax.grid(axis='y',alpha=.22)
finish(fig,'paired_cost','Positive values mean the refined policy cost more. The spread covers simulated outcomes under the assumed demand process.')
print('Created 10 PNG figures in',OUT)

# Compare all policies on the same independent paths.
comparison=sc.query("scenario=='Baseline'").set_index('plan').loc[['Stage 22 weekly','Refined periodic','Refined']]
fig=plt.figure(figsize=(14,7.7))
fig.text(.05,.902,'Which inventory policy is worth testing?',fontsize=23,weight='bold')
fig.text(.05,.836,'102 products   /   1,024 paired simulated years   /   14-day lead time   /   95% unit fill target',fontsize=13,color='#516D77')
for i,(label,col) in enumerate([('Annual cost','annual_cost'),('Unit fill','fill_pct'),('Cycle service','cycle_service_pct'),('Below target','below_floor')]):
    x=[.46,.63,.79,.94][i]
    fig.text(x,.703,label,weight='bold',ha='right',size=13,color=slate)
    for j,value in enumerate(comparison[col]):
        display=cash(value) if not i else f'{int(value)} SKUs' if i==3 else pct(value)
        fig.text(x,.58-j*.145,display,ha='right',weight='bold',fontsize=16,color=teal if j==2 else ink)
for j,label in enumerate(['Stage 22 weekly','Optimized periodic','Daily fixed lot']):
    fig.text(.055,.58-j*.145,label,weight='bold',fontsize=16,color=teal if j==2 else ink)
for y in [.66,.525,.38,.236]:
    fig.add_artist(plt.Line2D([.05,.95],[y,y],transform=fig.transFigure,lw=1,color='#D6E4E6'))
fig.text(.055,.164,'Unit fill measures immediate supply. Cycle service counts complete receipt cycles without a backlog.',size=12)
finish(fig,'policy_review','Annual costs include holding and order events. Fixed-lot policies use daily reviews as an approximation to continuous review.')
print('Created the executive comparison.')
