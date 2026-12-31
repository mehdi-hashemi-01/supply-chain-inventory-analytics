"""Build the offline policy explorer. Open 23_policy_dashboard.html locally."""
from pathlib import Path
import pandas as pd

base = Path(__file__).resolve().parents[1]
folder = base/'reports'/'tables'
plan = pd.read_csv(folder/'23_final_plan.csv')
details = pd.read_csv(folder/'23_final_detail.csv')
d = details.merge(plan[['product_id','product_name','category_name','review','owner']], on='product_id')
fields=['product_id','product_name','category_name','review','owner','plan','scenario','lot','level',
        'review_days','orders','holding_cost','cycles','clean','demand','unfilled','fill_pct','fill_low']
payload=d[fields].to_json(orient='records',double_precision=8).replace('<',r'\u003c')
page="""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Inventory policy review | AdventureWorks</title>
<style>
*{box-sizing:border-box}body{margin:0;color:#173546;background:#f3f6f6;font:15px/1.5 system-ui,sans-serif;font-variant-numeric:tabular-nums}
main,header>div{max-width:1250px;margin:auto;padding:26px 4%}header{color:white;background:#143445;border-bottom:5px solid #148479}
h1{font-size:clamp(25px,3vw,36px);margin:7px 0}header p{margin:0;color:#c1d9dd}small,header b{font-size:12px;letter-spacing:1.6px;font-weight:650}header b{color:#7ee1cd}h2{font-size:19px;margin:20px 0 9px}
section{background:white;border:1px solid #dbe5e6;border-radius:10px;padding:17px 20px;margin-bottom:15px}
.row{display:flex;gap:14px;align-items:end;flex-wrap:wrap}label{flex:1;min-width:135px;font-size:13px;font-weight:650}
input,select,button{display:block;color:#193947;font:inherit;width:100%;margin-top:5px;padding:9px;border-radius:6px;border:1px solid #bccfd2;background:white}
button{color:white;background:#126f68;cursor:pointer;width:auto;font-size:13px}button:hover{background:#145454}
#stats{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin-bottom:14px}
#stats div{padding:14px;background:white;border-radius:9px;border:1px solid #dbe5e6}#stats strong{font-size:clamp(19px,2.1vw,28px);display:block;margin-top:3px}#stats span{font-size:13px;color:#516c78}
table{width:100%;border-collapse:collapse;font-size:14px;white-space:nowrap}td,th{padding:10px;text-align:right;border-bottom:1px solid #e2e9e9}
th{background:#ebf1f2;color:#435e69;font-size:12px}td:first-child,th:first-child{text-align:left}tbody tr:hover{background:#f3f7f8}
tr.primary{background:#e2f5ef;font-weight:650}.ok{color:#08685f}.bad{color:#ac402c}.sub{color:#526f79;font-size:13px;margin:12px 0 0}.scroll{overflow:auto}
#items{max-height:430px}#items th{position:sticky;top:0}.tag{color:#12766d;font-weight:650}summary{cursor:pointer;font-weight:650}a{color:#12766d}
@media(max-width:720px){#stats{grid-template-columns:repeat(2,1fr)}section{padding:12px}main{padding:15px}header>div{padding:18px}}
</style>
<header><div><b>ADVENTUREWORKS &nbsp; / &nbsp; 23</b><h1>Inventory policy review</h1>
<p>102 products · 1,024 paired simulated years · Stage 22 sales forecasts</p></div></header>
<main><section class="row">
<label>Scenario<select id="sc"></select></label><label>Category<select id="cat"></select></label>
<label>Cost per event (USD)<input id="fee" type="number" min="0" max="2000" step="1" value="50"></label>
<label>Holding rate (%)<input id="rate" type="number" min="0" max="100" step="1" value="20"></label>
<button id="reset">Reset</button></section>
<div id="stats"></div>
<section><small class="tag">ANNUAL COMPARISON</small><div class="scroll"><table><thead><tr><th>Plan</th><th>Holding</th><th>Ordering</th><th>Total cost</th><th>Unit fill</th><th>Cycle service</th><th>Below 95%</th></tr></thead><tbody id="pol"></tbody></table></div><p id="hint" class="sub"></p></section>
<h2>Product decisions</h2>
<section><div class="row">
<label>Plan<select id="plan"></select></label>
<label>Find product<input type="search" id="query" placeholder="Product name or ID"></label>
<label>Service check<select id="status"><option>All products</option><option>Below 95%</option><option>Retest</option><option>Meets screen</option></select></label>
<button id="export">Export rows</button></div>
<p class="sub" id="count"></p>
<div class="scroll" id="items"><table><thead><tr><th>Product</th><th>Policy</th><th>Level</th><th>Lot</th><th>Unit fill</th><th>Lower bound</th><th>Cost</th><th>Check</th></tr></thead><tbody id="sku"></tbody></table></div></section>
<section><details><summary>How to read this simulation</summary>
<p>Daily (r,Q) orders multiples of the fixed lot when inventory position reaches the reorder point. Periodic (P,S) orders up to the displayed level on the scheduled review day. Stock already on order counts toward both.</p>
<p>The service check uses unit fill and its approximate 95% simulation interval. Retest indicates a point estimate at or above 95% with a lower limit below 95%. Cycle service counts complete receipt cycles with no end-of-day backlog.</p>
<p>Each cost change reprices the same settings. The model omits lost sales, expediting, production constraints and the costs of waiting. Search filters only affect the product table. Recheck source data and capacity before ordering.</p></details></section>
<p class="sub">Hypothetical operating scenarios based on sales through May 2014. Costs in USD. Runs offline.</p></main>
<script>
const data=DATASET, el=id=>document.getElementById(id), money=x=>x.toLocaleString('en-US',{style:'currency',currency:'USD',maximumFractionDigits:0}), pct=x=>x.toFixed(2)+'%';
const unique=k=>[...new Set(data.map(r=>r[k]))], plans=unique('plan');
function options(id,values){values.forEach(v=>el(id).add(new Option(v,v)))}
options('sc',unique('scenario'));options('cat',['All categories',...unique('category_name')]);options('plan',plans);
const statusOf=r=>r.fill_pct<95?'Below 95%':r.fill_low<95?'Retest':'Meets screen';
let visible=[];
function update(){
const fee=Math.max(0,Math.min(2000,+el('fee').value)),rate=Math.max(0,Math.min(100,+el('rate').value));
const scope=data.filter(r=>r.scenario===el('sc').value&&(el('cat').selectedIndex===0||el('cat').value===r.category_name));
const totals=plans.map(name=>{const a=scope.filter(r=>r.plan===name),sum=k=>a.reduce((n,r)=>n+r[k],0);
const h=sum('holding_cost')*rate/20,o=sum('orders')*fee;
return {name,h,o,cost:h+o,fill:100*(1-sum('unfilled')/sum('demand')),cycle:100*sum('clean')/sum('cycles'),n:a.filter(r=>r.fill_pct<95).length,size:a.length}});
const [x,w]=totals,diff=x.cost-w.cost;
el('stats').innerHTML=[['Refined annual cost',money(x.cost)],['Refined unit fill',pct(x.fill)],['Products below target',x.n+' / '+x.size],['Cost vs weekly',(diff>0?'+':'')+money(diff)]].map(([k,v])=>'<div><span>'+k+'</span><strong>'+v+'</strong></div>').join('');
el('pol').innerHTML=totals.map(t=>'<tr class="'+(t.name==='Refined'?'primary':'')+'">'+[t.name,money(t.h),money(t.o),money(t.cost),pct(t.fill),pct(t.cycle),t.n].map(v=>'<td>'+v+'</td>').join('')+'</tr>').join('');
el('hint').textContent='Prices apply to fixed policy settings. The refined plan changes unit fill by '+(x.fill-w.fill).toFixed(2)+' percentage points and cycle service by '+(x.cycle-w.cycle).toFixed(2)+' points versus weekly review.';
const q=el('query').value.toLowerCase();
visible=scope.filter(r=>r.plan===el('plan').value&&(el('status').selectedIndex===0||statusOf(r)===el('status').value)&&(r.product_name.toLowerCase().includes(q)||String(r.product_id).includes(q))).sort((a,b)=>a.fill_low-b.fill_low);
const body=el('sku');body.replaceChildren();
visible.forEach(r=>{let tr=body.insertRow();[r.product_name,r.review_days?r.review_days+' days':'Daily',r.level,r.lot||'—',pct(r.fill_pct),pct(r.fill_low),money(r.holding_cost*rate/20+r.orders*fee),statusOf(r)].forEach(v=>{tr.insertCell().textContent=v});tr.lastChild.className=statusOf(r)==='Meets screen'?'ok':'bad'});
el('count').textContent=visible.length+' products · Lowest confidence limits first · Daily level = reorder point, periodic level = order-up-to target.';
}
document.querySelectorAll('input,select').forEach(e=>e.oninput=update);
el('reset').onclick=()=>{document.querySelectorAll('select').forEach(e=>e.selectedIndex=0);el('fee').value=50;el('rate').value=20;el('query').value='';update()};
el('export').onclick=()=>{const cols=['product_id','product_name','owner','plan','scenario','review_days','level','lot','fill_pct','fill_low'];
const rows=visible.map(r=>[...cols.map(c=>r[c]),(r.holding_cost*Math.max(0,Math.min(100,+el('rate').value))/20+r.orders*Math.max(0,Math.min(2000,+el('fee').value))).toFixed(2),statusOf(r)]);
const csv=[[...cols,'annual_cost_usd','service_check'],...rows].map(row=>row.map(v=>'"'+String(v).replaceAll('"','""')+'"').join(',')).join('\\r\\n');
let a=document.createElement('a');a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));a.download='23_filtered_products.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000)};
update();
</script></html>"""
(base/'23_policy_dashboard.html').write_text(page.replace('DATASET',payload),encoding='utf-8')
