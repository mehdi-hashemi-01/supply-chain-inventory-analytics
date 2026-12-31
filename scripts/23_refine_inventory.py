"""Refine the threshold one unit at a time and validate on independent paths."""
from pathlib import Path
import importlib.util
import numpy as np
import pandas as pd

spec=importlib.util.spec_from_file_location('sim',Path(__file__).with_name('23_simulate_inventory.py'))
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

SEARCH, HOLDOUT = 512, 1024
FLOOR = .965
SCREENS = [.90,.95,.96,.965,.98,.99]


def minimum_levels(start,today,targets):
    # A unit j in today's demand needs level >= j - start.
    # Count these consecutive integers with a difference array per day.
    a=1-start.ravel()
    b=a+today.ravel()
    offset=min(int(a.min()),0)
    size=int(b.max())-offset+2
    diff=np.bincount(a-offset,minlength=size)-np.bincount(b-offset,minlength=size)
    filled=np.cumsum(np.cumsum(diff))
    assert filled[-1]==today.sum() and (np.diff(filled)>=0).all()
    levels=np.maximum(0,np.searchsorted(filled,np.array(targets)*filled[-1])+offset)
    return levels,filled,offset


def refine(row):
    d,phase=m.draws(row,SEARCH,2)
    hist=m.history(d,m.LEAD)
    today=d[:,m.HISTORY:]
    out=[]
    blocks=m.candidates(row).query('k==0')
    for v in blocks.itertuples():
        start,receipt=m.base_trace(hist,phase,v.lot,v.review_days)
        levels,filled,offset=minimum_levels(start,today,SCREENS)
        events=receipt.sum()/SEARCH
        for goal,level in zip(SCREENS,levels):
            immediate=filled[level-offset]/today.sum()
            previous=filled[level-offset-1]/today.sum() if level else 0
            assert previous<goal<=immediate
            stock=np.maximum(0,start+level-today).mean()
            cost=stock*row.standard_cost*m.RATE+events*m.FEE
            out.append(dict(product_id=row.product_id,goal_pct=100*goal,policy=v.policy,
                        lot=v.lot,review_days=v.review_days,eoq_multiple=v.eoq_multiple,
                        level=level,fill_pct=100*immediate,previous_fill=100*previous,
                        average_units=stock,orders=events,annual_cost=cost))
    grid=pd.DataFrame(out)
    grid['best']=False
    grid.loc[grid.groupby('goal_pct').annual_cost.idxmin(),'best']=True
    return grid


def main():
    m.OUT.mkdir(exist_ok=True,parents=True)
    p=m.load_inputs()
    grids,records,totals=[],[],{}
    for j,row in enumerate(p.itertuples()):
        grid=refine(row)
        grids.append(grid)
        best=grid[grid.best & grid.goal_pct.eq(100*FLOOR)].iloc[0]
        weekly=dict(policy='Periodic',lot=0,review_days=7,level=int(row.forecast_target))
        periodic=grid[(grid.policy=='Periodic') & grid.goal_pct.eq(100*FLOOR)]
        best_periodic=periodic.loc[periodic.annual_cost.idxmin()]
        plans=pd.DataFrame([best.to_dict(),weekly,best_periodic.to_dict()])
        for sc,(factor,lead,vol) in m.SCENARIOS.items():
            samples=m.draws(row,HOLDOUT,3,factor,vol)
            metrics=m.evaluate(*samples,lead,plans,row.standard_cost)
            for i,name in enumerate(['Refined','Stage 22 weekly','Refined periodic']):
                a=metrics[i]
                records.append(dict(product_id=row.product_id,scenario=sc,plan=name,policy=plans.at[i,'policy'],
                    lot=plans.at[i,'lot'],review_days=plans.at[i,'review_days'],level=plans.at[i,'level'],**m.summarize(a,True)))
                if (sc,name) not in totals:
                    totals[sc,name]={k:np.zeros(HOLDOUT) for k in a}
                for k,v in a.items():
                    totals[sc,name][k]+=v
        if j%10==0 or j+1==len(p):
            print(f'Refined {j+1}/{len(p)}',flush=True)
    all_rules=pd.concat(grids,ignore_index=True)
    data=pd.DataFrame(records)
    selected=all_rules[all_rules.best & all_rules.goal_pct.eq(100*FLOOR)]
    ids=['product_id','product_name','category_name','supply_type','owner','eoq','master_reorder',
         'forecast_reorder','forecast_target','stock_quantity','standard_cost']
    chosen=p[ids].merge(selected[['product_id','policy','lot','review_days','eoq_multiple','level','fill_pct','previous_fill']].rename(columns={'fill_pct':'search_fill'}),on='product_id')
    a=data.query("plan=='Refined'")
    chosen=chosen.merge(a.query("scenario=='Baseline'").drop(columns=['plan','scenario','policy','lot','review_days','level']),on='product_id')
    chosen=chosen.merge(a.pivot(index='product_id',columns='scenario',values='fill_pct')[['21-day lead','Combined stress']].rename(columns={'21-day lead':'delay_fill','Combined stress':'stress_fill'}),on='product_id')
    chosen['review']=np.select([chosen.fill_pct<m.TARGET*100,chosen.fill_low<m.TARGET*100],
                            ['Below target','Retest'],default='Pilot review')
    chosen['rule']=np.where(chosen.policy=='Q','Daily (r,Q)','Periodic (P,S)')
    chosen['reorder_point']=chosen.level.where(chosen.policy=='Q').astype('Int64')
    chosen['order_up_to']=chosen.level.where(chosen.policy=='Periodic').astype('Int64')
    chosen['change_vs_stage22']=np.where(chosen.policy=='Q',chosen.level-chosen.forecast_reorder,chosen.level-chosen.forecast_target)
    chosen=chosen.sort_values('fill_low')
    front=all_rules[all_rules.best].groupby('goal_pct',as_index=False).agg(annual_cost=('annual_cost','sum'),
        orders=('orders','sum'),fixed_lot=('policy',lambda s:(s=='Q').sum()),products=('product_id','size'))
    summary=m.summary_paths(totals)
    flags=data.assign(below_floor=data.fill_pct<m.TARGET*100,uncertain=data.fill_low<m.TARGET*100)
    summary=summary.merge(flags.groupby(['scenario','plan'],as_index=False)[['below_floor','uncertain']].sum(),on=['scenario','plan'])
    summary['search_paths']=SEARCH
    summary['test_paths']=HOLDOUT
    summary['search_floor']=FLOOR
    # Reprice the same operational settings without changing service or order frequency.
    base = summary.query("scenario=='Baseline'").set_index('plan')
    weekly=base.loc['Stage 22 weekly']
    rows=[]
    for name in ['Refined','Refined periodic']:
        rule=base.loc[name]
        for rate in [.10,.20,.30]:
            extra=(rule.holding_cost-weekly.holding_cost)*rate/m.RATE
            fewer=weekly.orders-rule.orders
            for fee in [25.,50.,100.]:
                rows.append(dict(plan=name,fee=fee,rate=rate,extra_holding=extra,
                            order_cost_avoided=fee*fewer,weekly_minus_plan=fee*fewer-extra,
                            break_even_fee=extra/fewer if fewer>0 else np.nan))
    pricing=pd.DataFrame(rows)
    checks={
        'Repricing identity':np.isclose(pricing.iloc[4].weekly_minus_plan,summary.iloc[0].weekly_minus_plan),
        'Matched periodic rule':data.query("plan=='Refined periodic'").review_days.isin(m.PERIODS).all(),
        'No policy changes in stress':(data.groupby(['product_id','plan'])[['lot','review_days','level']].nunique()==1).all().all(),
        'All products and design families':len(all_rules)==len(p)*len(SCREENS)*(len(m.FACTORS)+len(m.PERIODS)),
        'Every level meets screen':(all_rules.fill_pct>=all_rules.goal_pct).all(),
        'Previous integer fails screen':(all_rules.previous_fill<all_rules.goal_pct).all(),
        'One winner per item and floor':all_rules.groupby(['product_id','goal_pct']).best.sum().eq(1).all(),
        'Winning costs are group minima':np.allclose(all_rules.loc[all_rules.best,'annual_cost'],all_rules.groupby(['product_id','goal_pct']).annual_cost.transform('min')[all_rules.best]),
        'Frontier nondecreasing':front.annual_cost.is_monotonic_increasing,
        'All test cases':len(data)==3*len(p)*len(m.SCENARIOS),
        'Matched demands':data.groupby(['scenario','product_id']).demand.nunique().eq(1).all(),
        'Unique final decisions':chosen.product_id.nunique()==len(chosen)==len(p),
        'Cost rollup':np.isclose(chosen.annual_cost.sum(),summary.iloc[0].annual_cost),
        'Fill rate rollup':np.isclose(100*(1-chosen.unfilled.sum()/chosen.demand.sum()),summary.iloc[0].fill_pct),
        'Uncertainty bounds':((data.fill_pct>=data.fill_low)&(data.fill_pct<=data.fill_high)).all(),
        'Cycle counts':(data.cycles>=data.clean).all(),
        'Exactly one threshold type':(chosen.reorder_point.isna()!=chosen.order_up_to.isna()).all()
    }
    m.save('refined_validation',pd.DataFrame([(k,'PASS' if v else 'FAIL') for k,v in checks.items()],columns=['check','status']))
    if not all(checks.values()):
        raise ValueError([k for k,v in checks.items() if not v])
    m.save('final_prices',pricing)
    m.save('integer_search',all_rules)
    m.save('final_frontier',front)
    m.save('final_plan',chosen)
    m.save('final_scenarios',summary)
    m.save('final_detail',data)
    m.save('final_paths',pd.concat([pd.DataFrame(a).assign(scenario=sc,plan=pl,path=np.arange(1,HOLDOUT+1)) for (sc,pl),a in totals.items()]))
    print(summary[['scenario','plan','annual_cost','fill_pct','below_floor']].to_string(index=False))
    print(len(checks),'refinement checks passed.')


if __name__=='__main__':
    main()
