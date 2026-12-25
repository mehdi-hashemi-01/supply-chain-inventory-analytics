"""Regenerate the embedded model. Close Desktop before running."""
from pathlib import Path
import json, base64
import pandas as pd
from importlib import import_module
write_tmdl = import_module("21_tmdl").write_tmdl

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'powerbi'
REF=ROOT/'reference'/'21_inputs'
MODE='reference'  # Change to project for refreshed reports.
if MODE not in ('project','reference'):
    raise ValueError('Select reference or project')
src=REF if MODE=='reference' else ROOT/'reports'/'tables'
def read(key):
    return pd.read_csv(src/(key+'.csv'))
def completed(key):
    return read(key).query("scope=='Completed orders' and order_count>0").copy()
m=read('07_monthly_procurement').query("scope=='Completed orders'").copy()
v=completed('09_supplier_performance')
i=read('18_inventory_movement').query("movement!='Outside scope'").copy()
a=read('19_inventory_actions')
p=read('20_products')
h=read('20_holding_cost')
s=read('20_stress')
f=read('20_policies')
def check(ok,msg):
    if not ok:
        raise ValueError(msg)
check(m.month.is_unique and v.vendor_id.is_unique,'Duplicate reporting keys')
for k in ['order_count','ordered_line_value','received_quantity','rejected_quantity','ordered_quantity']:
    check(abs(m[k].sum()-v[k].sum())<0.01,k)
eligible=(v.order_count>=10)&(v.received_quantity>=1000)
bad=(v.received_quantity/v.ordered_quantity<v.received_quantity.sum()/v.ordered_quantity.sum())|(v.rejected_quantity/v.received_quantity>v.rejected_quantity.sum()/v.received_quantity.sum())
v['review']='Below minimum volume'
v.loc[eligible,'review']='Within benchmarks'
v.loc[eligible&bad,'review']='Review'
v['flag']= (eligible&bad).astype(int)
m['period']=m.year.astype(str)
i['flag']=i.review_flag.astype(int)
check(set(p.product_id)==set(a.product_id) and i.product_id.is_unique,'Inconsistent product keys')
p=p.merge(a[['product_id','priority19','lead_gap_value','cover_days','excess_value','shortfall_value']],on='product_id',validate='one_to_one',suffixes=('','_prior'))
check((p.excess_value-p.excess_value_prior).abs().max()<.01 and (p.funding-p.shortfall_value).abs().max()<.01,'Stage 19 and 20 disagree')
p['net']=p.potential-p.funding
p['urgent']=p.priority19.eq('P1').astype(int)
p['candidate']=p.eligible_units.gt(0).astype(int)
check(f.percent.is_unique and set(f.percent)=={0,25,50,75,100},'Policy keys')
for t in f.itertuples():
    net=((p.eligible_units*t.percent//100)*p.standard_cost-p.funding).sum()
    check(abs(net-t.net_release)<.01,'Plan value')
check(len(s)==35 and not s.duplicated(['scenario','percent']).any() and len(h)==25 and not h.duplicated(['annual_rate','percent']).any(),'Incomplete scenario grid')
for d in [s,f,h]:
    d['plan']=d.percent.astype(int)
s=s[s.percent==100].copy()
h['rate']=h.annual_rate.map(lambda n:f'{n:.0%}')
check(abs(s.loc[s.scenario=='Baseline','net_after_extra_fill'].item()-p.net.sum())<.01,'Stress baseline')
check((h.net_release*h.annual_rate-h.annual_cost_reduction).abs().max()<.01,'Rate calculation')
if MODE=='reference':
    check([len(v),int(eligible.sum()),int(v.flag.sum()),len(i),int(i.flag.sum()),len(p),int(p.urgent.sum()),int(p.candidate.sum())]==[79,51,38,228,126,102,6,42],'Reference cohorts')
    check(round(p.net.sum())==749839 and m.order_count.sum()==3689,'Reference totals')

def save(path,data):
    path.parent.mkdir(exist_ok=True,parents=True)
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
tables=[]
def table(name,frame,cols):
    df=frame[cols.split()].copy()
    check(not df.isna().any().any(),name+' missing fields')
    columns=[]
    casts=[]
    for col in df:
        typ='string' if not pd.api.types.is_numeric_dtype(df[col]) else ('int64' if pd.api.types.is_integer_dtype(df[col]) else 'double')
        columns.append(dict(name=col,dataType=typ,sourceColumn=col,summarizeBy='none'))
        casts.append('{"'+col+'", '+dict(string='type text',int64='Int64.Type',double='type number')[typ]+'}')
    # Keep data embedded in M. The project has no machine-specific paths.
    raw=base64.b64encode(df.to_csv(index=False,lineterminator='\n').encode()).decode()
    chunks=' & '.join('"'+raw[j:j+8000]+'"' for j in range(0,len(raw),8000))
    expr=['let','    Raw = Binary.FromText('+chunks+', BinaryEncoding.Base64),',
          '    Rows = Csv.Document(Raw, [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
          '    Headers = Table.PromoteHeaders(Rows, [PromoteAllScalars=true]),',
          '    Typed = Table.TransformColumnTypes(Headers, {'+', '.join(casts)+'}, "en-US")','in','    Typed']
    tables.append(dict(name=name,columns=columns,measures=[],partitions=[dict(name=name,mode='import',source=dict(type='m',expression=expr))]))
table('Buying',m,'month period order_count line_count ordered_line_value total_due ordered_quantity received_quantity rejected_quantity')
table('Vendors',v,'vendor_id vendor_name review flag order_count ordered_line_value received_quantity ordered_quantity rejected_quantity')
table('Inventory',i,'product_id product_name category_name movement priority flag estimated_inventory_value flagged_value')
table('Planning',p,'product_id product_name category_name supply_type priority19 risk owner action stock_value potential funding net urgent candidate lead_gap_value cover_days excess_value')
table('Policies',f,'plan gross_reduction net_release ending_value')
table('Stress',s,'scenario remaining_gap lead_risks net_after_extra_fill')
table('Rates',h,'plan rate annual_cost_reduction')
usd='"$"#,0;("$"#,0);"$"0'
num='#,0'
pct='0.00%'
def measure(t,name,dax,fmt=usd):
    obj=next(x for x in tables if x['name']==t)
    obj['measures'].append(dict(name=name,expression=dax,formatString=fmt))
for t,k,label,fmt in [
 ('Buying','order_count','Orders',num),('Buying','ordered_line_value','Order value',usd),('Buying','total_due','Total due',usd),
 ('Vendors','flag','Flagged vendors',num),('Vendors','ordered_line_value','Supplier value',usd),
 ('Inventory','estimated_inventory_value','Stock value',usd),('Inventory','flagged_value','Review value',usd),('Inventory','flag','Review count',num),
 ('Planning','urgent','Urgent cases',num),('Planning','candidate','Candidates',num),('Planning','excess_value','Base excess',usd),
 ('Planning','potential','Eligible reduction',usd),('Planning','funding','Funding required',usd),('Planning','stock_value','Modeled stock',usd),
 ('Planning','lead_gap_value','Lead gap',usd),('Policies','gross_reduction','Gross cut',usd),('Policies','net_release','Policy impact',usd),
 ('Stress','net_after_extra_fill','Stress impact',usd),('Stress','remaining_gap','Extra funding',usd),('Stress','lead_risks','Residual risks',num),
 ('Rates','annual_cost_reduction','Annual change',usd)]:
    expr=f"SUM('{t}'[{k}])"
    if t in ['Policies','Rates','Stress']:
        expr=f"IF(COUNTROWS('{t}') = 1, {expr})"
    measure(t,label,expr,fmt)
for t,label in [('Inventory','Valued items'),('Vendors','Suppliers'),('Planning','Modeled items')]:
    measure(t,label,f"COUNTROWS('{t}')",num)
for t,label in [('Buying','Rejection rate'),('Vendors','Reject share')]:
    measure(t,label,f"DIVIDE(SUM('{t}'[rejected_quantity]), SUM('{t}'[received_quantity]))",pct)
measure('Buying','Mean order','DIVIDE([Order value], [Orders])')
measure('Vendors','Fulfillment',"DIVIDE(SUM('Vendors'[received_quantity]), SUM('Vendors'[ordered_quantity]))",pct)
measure('Inventory','Review share','DIVIDE([Review value], [Stock value])',pct)
measure('Planning','Net reduction','[Eligible reduction] - [Funding required]')
measure('Planning','Net percent','DIVIDE([Net reduction], [Modeled stock])',pct)
measure('Planning','Annual at 20%','[Net reduction] * 0.2')
measure('Planning','Median cover (days)',"MEDIAN('Planning'[cover_days])",'0.0')
model=dict(name='SupplyChain',compatibilityLevel=1567,model=dict(culture='en-US',defaultPowerBIDataSourceVersion='powerBI_V3',sourceQueryCulture='en-US',tables=tables))
write_tmdl(model, OUT)
print(MODE,'validated',len(tables),'tables',sum(len(t['measures']) for t in tables),'measures')
