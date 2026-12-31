"""Stage 23. Run directly in PyCharm. All settings are near the top."""
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'reports' / 'tables'
MODE = 'auto'  # auto, reference, project
SEED = 23017
DAYS, LEAD, HISTORY = 365, 14, 45
TRAIN, TEST = 96, 256
FEE, RATE = 50., .20
TARGET, SCREEN = .95, .96
FACTORS = (.5, 1., 1.5, 2., 3.)
PERIODS = (3, 7, 14)
BUFFERS = (0., .5, 1., 1.645, 2., 2.5, 3., 4.)
SCENARIOS = {
    'Baseline': (1., 14, 1.), 'Low demand': (.8, 14, 1.),
    'High demand': (1.2, 14, 1.), '21-day lead': (1., 21, 1.),
    '28-day lead': (1., 28, 1.), 'Combined stress': (1.2, 28, 1.),
    'Half volatility': (1., 14, .5)
}
NAMES = ['Master + EOQ', 'Stage 22 + EOQ', 'Stage 22 weekly', 'Tuned Q', 'Tuned periodic', 'Selected']


def load_inputs():
    names = ['22_inventory_plan', '22_review_queue', '22_ma3_forecast', '22_validation']
    assert MODE in ['auto', 'reference', 'project']
    live = MODE == 'project' or (MODE == 'auto' and any((OUT / (n+'.csv')).exists() for n in names))
    base = OUT if live else ROOT / 'reference' / '23_inputs'
    print('Reading', base, flush=True)
    p, q, f, checks = [pd.read_csv(base / (n+'.csv')) for n in names]
    assert len(checks) and checks.status.eq('PASS').all()
    assert p.strategy.eq('MA3').all() and p.scenario.eq('Baseline').all()
    assert p.lead_days.eq(LEAD).all() and p.review_days.eq(7).all()
    cols = ['product_id','product_name','category_name','stock_quantity','forecast_reorder','forecast_target']
    p = p.merge(q[cols+['supply_type','owner']], on=cols, validate='1:1')
    assert len(p)==len(q)==102
    p = p.sort_values('product_id').reset_index(drop=True)
    u = f[f.scope=='Modeled'].pivot(index='product_id',columns='month',values='forecast_units')
    assert list(u.columns)==['2014-06','2014-07','2014-08'] and list(u.index)==list(p.product_id)
    assert np.allclose(u.values,p.forecast_month1.values[:,None])
    assert (p.standard_cost>0).all() and (p.forecast_month1>0).all() and (p.holdout_rmse>=0).all()
    for c in ['stock_quantity','forecast_reorder','forecast_target','master_reorder']:
        assert (p[c]>=0).all() and (p[c]%1==0).all()
    p['daily'] = p.forecast_month1/30
    p['annual_demand'] = DAYS*p.daily
    p['rate_cv'] = np.sqrt(np.maximum(0,p.holdout_rmse**2-p.forecast_month1))/p.forecast_month1
    p['raw_eoq'] = np.sqrt(2*FEE*p.annual_demand/(p.standard_cost*RATE))
    p['eoq'] = [integer_eoq(d,c) for d,c in zip(p.annual_demand,p.standard_cost)]
    return p


def integer_eoq(d,c,fee=FEE,rate=RATE):
    x = np.sqrt(2*fee*d/(rate*c))
    return min({max(1,int(x)),int(x)+1}, key=lambda q:(fee*d/q+rate*c*q/2,q))


def candidates(row):
    # For 14 + 7 days, the 1.645 weekly target reproduces Stage 22.
    plans = []
    for group, values in [('Q',FACTORS),('Periodic',PERIODS)]:
        for v in values:
            period = int(v) if group=='Periodic' else 0
            h = LEAD+period
            lot = max(1,int(np.floor(row.eoq*v+.5))) if not period else 0
            for k in BUFFERS:
                level = int(np.ceil(row.daily*h-1e-8)+np.ceil(k*row.holdout_rmse*h/30-1e-8))
                if k==1.645 and period in (0,7):
                    level=int(row.forecast_reorder if not period else row.forecast_target)
                plans.append((group,lot,period,k,level,v if not period else 0))
    plans.append(('Q',int(row.eoq),0,-1.,int(row.master_reorder),1.))
    return pd.DataFrame(plans,columns=['policy','lot','review_days','k','level','eoq_multiple'])


def draws(row,n,split,factor=1.,vol=1.):
    # Market shocks and block boundaries are shared by all items in each path.
    market = np.random.default_rng([SEED, split, 0])
    local = np.random.default_rng([SEED, split, 1, row.product_id])
    phase = np.random.default_rng([SEED, split, 2, row.product_id]).random((n,1))
    size = HISTORY + DAYS
    idx = (np.arange(size)[None,:]+market.integers(30,size=(n,1)))//30
    shape = (n,size//30+2)
    z = (market.standard_normal(shape)+local.standard_normal(shape))/np.sqrt(2)
    sigma = np.sqrt(np.log1p((vol*row.rate_cv)**2))
    multiplier = np.exp(sigma*z-.5*sigma**2)
    mean = factor*row.daily*np.take_along_axis(multiplier,idx,axis=1)
    demand = local.poisson(mean).astype(np.int32)
    return demand,phase


def cycle_counts(after,receipt):
    # A cycle runs from a positive receipt through the day before the next.
    # Exclude first and last partial intervals in each replication.
    n,t=after.shape
    starts = np.flatnonzero(receipt)
    if len(starts)<2:
        return np.zeros(n,int),np.zeros(n,int)
    path=starts//t
    full = path[:-1]==path[1:]
    mins = np.minimum.reduceat(after.ravel(),starts)[:-1]
    return (np.bincount(path[:-1][full],minlength=n),
            np.bincount(path[:-1][full & (mins>=0)],minlength=n))


def history(demand,lead):
    # prefix[:,t] excludes day t. Orders precede demand, receipts precede orders.
    prefix=np.empty((len(demand),demand.shape[1]+1),np.int32)
    prefix[:,0]=0
    np.cumsum(demand,axis=1,out=prefix[:,1:])
    t=np.arange(HISTORY,demand.shape[1])
    return prefix,t,t-lead


def base_trace(hist,phase,lot,review):
    # Post-order inventory position at dawn u, minus demand between u and today.
    prefix,t,u=hist
    if lot:
        res=(np.floor(phase*lot).astype(np.int32)-prefix[:,u])%lot
        start=1+res-(prefix[:,t]-prefix[:,u])
        # Multiple lots on the same day incur one product order event.
        receipt=(res+(prefix[:,u]-prefix[:,u-1]))>=lot
    else:
        offset=np.floor(phase*review).astype(np.int32)
        last=u-(u-offset)%review
        prev=np.take_along_axis(prefix,last,axis=1)
        start=prev-prefix[:,t]
        receipt=(last==u)&(prev>np.take_along_axis(prefix,last-review,axis=1))
    return start,receipt


def evaluate(demand,phase,lead,plans,cost):
    hist=history(demand,lead)
    today=demand[:,HISTORY:]
    units=today.sum(axis=1)
    result={}
    for (lot,review),block in plans.groupby(['lot','review_days']):
        start,receipt=base_trace(hist,phase,lot,review)
        orders=receipt.sum(axis=1)
        for i,v in block.iterrows():
            level=int(v.level)
            after=start+level-today
            onhand=np.maximum(after,0).mean(axis=1)
            back=np.maximum(-after,0).mean(axis=1)
            lost=np.minimum(np.maximum(-after,0),today).sum(axis=1)
            cycles,ok=cycle_counts(after,receipt)
            result[i]=dict(demand=units,unfilled=lost,orders=orders,
                           average_units=onhand,average_backlog=back,cycles=cycles,clean=ok,
                           shortage_days=(after<0).sum(axis=1),
                           holding_cost=onhand*cost*RATE,ordering_cost=orders*FEE,
                           annual_cost=onhand*cost*RATE+orders*FEE)
    return result


def summarize(data,interval=False):
    a={k:x.mean() for k,x in data.items()}
    a['fill_pct']=100*(1-a['unfilled']/a['demand']) if a['demand'] else np.nan
    a['cycle_service_pct']=100*a['clean']/a['cycles'] if a['cycles'] else np.nan
    if interval:
        n=len(data['demand'])
        # Ratio-of-totals standard error over independent annual replications.
        err=data['unfilled']-a['unfilled']/a['demand']*data['demand']
        se=100*err.std(ddof=1)/np.sqrt(n)/a['demand']
        a['fill_low']=max(0,a['fill_pct']-1.96*se)
        a['fill_high']=min(100,a['fill_pct']+1.96*se)
        width=1.96*data['annual_cost'].std(ddof=1)/np.sqrt(n)
        a['cost_low']=a['annual_cost']-width
        a['cost_high']=a['annual_cost']+width
    return a


def pick(grid,goal=SCREEN,policy=None,fee=FEE,rate=RATE):
    valid=(grid.fill_pct.values>=100*goal)
    eligible=np.ones(len(grid),bool) if not policy else grid.policy.values==policy
    cost=grid.holding_cost.values*rate/RATE+grid.orders.values*fee
    mask=valid & eligible
    if not mask.any():
        mask=eligible & (grid.fill_pct.values==grid.fill_pct.values[eligible].max())
    return grid.index[np.where(mask,cost,np.inf).argmin()]


def summary_paths(totals):
    rows=[]
    for (scenario,name),data in totals.items():
        a=summarize(data,True)
        diff=totals[scenario,'Stage 22 weekly']['annual_cost']-data['annual_cost']
        width=1.96*diff.std(ddof=1)/np.sqrt(len(diff))
        rows.append(dict(scenario=scenario,plan=name,**a,weekly_minus_plan=diff.mean(),
                         delta_low=diff.mean()-width,delta_high=diff.mean()+width))
    return pd.DataFrame(rows)


def run(p):
    grids,results,exposure,sensitivity,front=[],[],[],[],[]
    totals={}
    for j,row in enumerate(p.itertuples()):
        pid=row.product_id
        plans=candidates(row)
        simulation=evaluate(*draws(row,TRAIN,0),LEAD,plans,row.standard_cost)
        grid=plans.join(pd.DataFrame.from_dict({i:summarize(a) for i,a in simulation.items()},orient='index'))
        grid['product_id']=pid
        grid['candidate']=grid.index
        grid['eligible']=grid.fill_pct>=100*SCREEN
        choice=pick(grid)
        grid['selected']=grid.index==choice
        grids.append(grid)
        base_q=grid.index[(grid.k==1.645)&(grid.eoq_multiple==1)][0]
        weekly=grid.index[(grid.k==1.645)&(grid.review_days==7)][0]
        keys=[grid.index[-1],base_q,weekly,pick(grid,policy='Q'),pick(grid,policy='Periodic'),choice]
        for goal in [.90,.95,.96,.98,.99]:
            best=grid.loc[pick(grid,goal)]
            front.append(dict(product_id=pid,goal_pct=goal*100,candidate=best.candidate,
                              cost=best.annual_cost,fill_pct=best.fill_pct,met=best.fill_pct>=100*goal,
                              policy=best.policy))
        for fee in [25.,50.,100.]:
            for rate in [.10,.20,.30]:
                opt=grid.loc[pick(grid,fee=fee,rate=rate)]
                sensitivity.append(dict(product_id=pid,order_fee=fee,annual_rate=rate,policy=opt.policy,
                    candidate=opt.candidate,changed=opt.candidate!=choice,lot=opt.lot,review_days=opt.review_days,
                    eoq_at_costs=integer_eoq(row.annual_demand,row.standard_cost,fee,rate),
                    cost=opt.average_units*rate*row.standard_cost+opt.orders*fee,eligible=opt.eligible))
        for scenario,(factor,lead,vol) in SCENARIOS.items():
            demand,phase=draws(row,TEST,1,factor,vol)
            lead_units=demand[:,HISTORY:HISTORY+lead].sum(axis=1)
            gap=np.maximum(lead_units-row.stock_quantity,0)
            exposure.append(dict(product_id=pid,scenario=scenario,lead_days=lead,
                        stock=row.stock_quantity,mean_demand=lead_units.mean(),gap_probability_pct=100*(gap>0).mean(),
                        mean_gap=gap.mean(),p95_gap=np.percentile(gap,95,method='higher'),
                        mean_gap_value=gap.mean()*row.standard_cost))
            # The same frozen rules face each stress case, without reoptimization.
            scores=evaluate(demand,phase,lead,plans.loc[sorted(set(keys))],row.standard_cost)
            for name,key in zip(NAMES,keys):
                a=scores[key]
                info=plans.loc[key].to_dict()
                results.append(dict(product_id=pid,scenario=scenario,plan=name,candidate=key,
                                    **info,**summarize(a,True),train_fill=grid.at[key,'fill_pct'],
                                    train_cost=grid.at[key,'annual_cost']))
                if (scenario,name) not in totals:
                    totals[scenario,name]={k:np.zeros(TEST) for k in a}
                for k,v in a.items():
                    totals[scenario,name][k]+=v
        if j%10==0 or j+1==len(p):
            print(f'Completed {j+1}/{len(p)} products',flush=True)
    return (pd.concat(grids,ignore_index=True),pd.DataFrame(results),pd.DataFrame(exposure),
            pd.DataFrame(sensitivity),pd.DataFrame(front),summary_paths(totals),totals)


def save(name,df):
    df.to_csv(OUT/('23_'+name+'.csv'),encoding='utf-8-sig',float_format='%.8f',index=False)


def main():
    OUT.mkdir(exist_ok=True,parents=True)
    p=load_inputs()
    grid,detail,exposure,sens,front,portfolio,totals=run(p)
    ids=['product_id','product_name','category_name','supply_type','owner','inventory_class']
    selected=detail.query("scenario=='Baseline' and plan=='Selected'").copy()
    selected['decision']=np.select([selected.train_fill<SCREEN*100,selected.fill_pct<TARGET*100,
                      selected.fill_low<TARGET*100],['No feasible rule','Below target','Retest'],default='Pilot review')
    chosen=p[ids+['standard_cost','daily','eoq','master_reorder','forecast_reorder','forecast_target']].merge(selected,on='product_id')
    chosen=chosen.merge(detail.query("scenario=='Combined stress' and plan=='Selected'")[['product_id','fill_pct']].rename(columns={'fill_pct':'stress_fill'}),on='product_id')
    chosen=chosen.merge(exposure.query("scenario=='Baseline'")[['product_id','stock','gap_probability_pct','mean_gap_value']],on='product_id')
    chosen=chosen.sort_values(['fill_pct','annual_cost'],ascending=[True,False])
    flags=detail.assign(below_floor=(detail.fill_pct<TARGET*100),uncertain=(detail.fill_low<TARGET*100))
    portfolio=portfolio.merge(flags.groupby(['scenario','plan'],as_index=False)[['below_floor','uncertain']].sum(),on=['scenario','plan'])
    cats=chosen.groupby(['category_name','supply_type'],as_index=False).agg(products=('product_id','size'),
        fixed_lot=('policy',lambda s:(s=='Q').sum()),demand=('demand','sum'),unfilled=('unfilled','sum'),
        orders=('orders','sum'),annual_cost=('annual_cost','sum'),holding_cost=('holding_cost','sum'),
        below_floor=('fill_pct',lambda s:(s<TARGET*100).sum()))
    cats['fill_pct']=100*(1-cats.unfilled/cats.demand)
    groups=chosen.groupby(['policy','review_days','eoq_multiple'],as_index=False).agg(products=('product_id','size'),annual_cost=('annual_cost','sum'),orders=('orders','sum'))
    checks=[]
    def check(name,value):
        checks.append((name,'PASS' if value else 'FAIL'))
    check('Full grid per product',grid.groupby('product_id').size().eq(1+(len(FACTORS)+len(PERIODS))*len(BUFFERS)).all())
    check('One selected rule per product',grid.groupby('product_id').selected.sum().eq(1).all())
    check('All frozen rules and cases',len(detail)==len(p)*len(SCENARIOS)*len(NAMES))
    check('No duplicate simulations',not detail.duplicated(['product_id','scenario','plan']).any())
    check('Frozen candidate ids',detail.groupby(['product_id','plan']).candidate.nunique().eq(1).all())
    check('Same demand per comparison',detail.groupby(['product_id','scenario']).demand.nunique().eq(1).all())
    check('Fill range',detail.fill_pct.between(0,100).all())
    check('Cycle service range',detail.cycle_service_pct.dropna().between(0,100).all())
    check('Nonnegative components',detail[['unfilled','average_units','average_backlog','orders','annual_cost']].ge(0).all().all())
    check('Annual cost identity',np.allclose(detail.annual_cost,detail.holding_cost+detail.ordering_cost))
    check('Order value identity',np.allclose(detail.orders*FEE,detail.ordering_cost))
    check('Eligible or flagged fallback',((chosen.train_fill>=100*SCREEN)|(chosen.decision=='No feasible rule')).all())
    low=grid[grid.eligible].groupby('product_id').annual_cost.min()
    check('Least cost on feasible set',np.allclose(low,chosen.set_index('product_id').loc[low.index,'train_cost']))
    check('Category reconciliation',np.isclose(cats.annual_cost.sum(),chosen.annual_cost.sum()))
    check('Portfolio costs',np.allclose(portfolio.annual_cost,detail.groupby(['scenario','plan']).annual_cost.sum().reindex(pd.MultiIndex.from_frame(portfolio[['scenario','plan']]))))
    check('Exposure rates',exposure.gap_probability_pct.between(0,100).all())
    check('All stock scenarios',len(exposure)==len(p)*len(SCENARIOS))
    check('Holding cost sensitivity',len(sens)==9*len(p))
    check('Baseline rescore',not sens.query('order_fee==50 and annual_rate==0.20').changed.any())
    check('Screen sensitivity',len(front)==5*len(p))
    check('MA3 to daily',np.allclose(30*p.daily,p.forecast_month1))
    check('Stage 22 weekly target preserved',np.array_equal(detail.query("scenario=='Baseline' and plan=='Stage 22 weekly'").level,p.forecast_target))
    check('Stage 22 reorder preserved',np.array_equal(detail.query("scenario=='Baseline' and plan=='Stage 22 + EOQ'").level,p.forecast_reorder))
    check('Different search and test sample sizes',TRAIN!=TEST)
    check('Classified owners',chosen.owner.notna().all())
    save('validation',pd.DataFrame(checks,columns=['check','status']))
    if any(v!='PASS' for k,v in checks):
        raise ValueError([k for k,v in checks if v!='PASS'])
    save('inputs',p[ids+['stock_quantity','standard_cost','forecast_month1','holdout_rmse','daily','annual_demand','rate_cv','raw_eoq','eoq','master_reorder','forecast_reorder','forecast_target']])
    save('search',grid)
    save('policy_detail',detail)
    save('portfolio',portfolio)
    save('recommendations',chosen)
    save('exposure',exposure.merge(p[ids],on='product_id'))
    save('cost_sensitivity',sens)
    save('service_frontier',front)
    save('categories',cats)
    save('policy_mix',groups)
    save('paths',pd.concat([pd.DataFrame(a).assign(scenario=sc,plan=pl,path=np.arange(1,TEST+1)) for (sc,pl),a in totals.items()]))
    save('scenarios',pd.DataFrame([(sc,*v,SEED,TRAIN,TEST,DAYS,FEE,RATE,TARGET,SCREEN) for sc,v in SCENARIOS.items()],
        columns=['scenario','factor','lead','volatility_factor','seed','search_paths','test_paths','days','fee','rate','service_target','search_floor']))
    print(portfolio.iloc[:6][['plan','annual_cost','fill_pct','cycle_service_pct','below_floor']].to_string(index=False))
    print(len(checks),'checks passed.')


if __name__=='__main__':
    main()
