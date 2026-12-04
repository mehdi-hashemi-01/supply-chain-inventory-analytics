from pathlib import Path
import pandas as pd
import numpy as np

TABLES = Path(__file__).resolve().parents[1] / 'reports' / 'tables'
m = pd.read_csv(TABLES / '14_monthly_product_activity.csv')
x = pd.read_csv(TABLES / '14_product_xyz.csv')
a = pd.read_csv(TABLES / '13_product_abc.csv')
c = pd.read_csv(TABLES / '14_activity_calendar.csv')
s = pd.read_csv(TABLES / '14_transaction_source.csv')
summary = pd.read_csv(TABLES / '14_xyz_summary.csv')
matrix = pd.read_csv(TABLES / '14_abc_xyz_matrix.csv')
w = pd.read_csv(TABLES / '14_xyz_window_comparison.csv')
rev = pd.read_csv(TABLES / '14_xyz_review.csv')
keys = ['product_id', 'transaction_type']
checks = []

def check(name, passed):
    checks.append({'check': name, 'status': 'PASS' if passed else 'FAIL'})

check('Unique grid keys', not m.duplicated(keys + ['month']).any())
check('39 months per pair', m.groupby(keys).size().eq(39).all())
check('504 products match stage 13', set(m.product_id) == set(a.product_id) and a.product_id.nunique() == 504)
check('Nonnegative monthly quantity and counts', m[['quantity','transaction_count']].ge(0).all().all())
check('Unique product metrics', not x.duplicated(keys+['window']).any())
for col in ['row_count', 'total_quantity', 'first_date', 'last_date']:
    check(f'Source SQL {col}', s[col].eq(s[col+'_sql']).all())
for t in 'SPW':
    for col, src in [('quantity','total_quantity'), ('transaction_count','row_count')]:
        check(f'{t} calendar source {col}', c[c.transaction_type==t][col].sum() == s[s.transaction_type==t][src].sum())
        actual = m[m.transaction_type==t].groupby('month')[col].sum()
        ref = c[(c.transaction_type==t)&(c.interior_month==1)].set_index('month')[col]
        check(f'{t} calendar grid {col}', actual.sort_index().equals(ref.sort_index()))
for win, n in [('Recent 12 months',12),('All interior months',39)]:
    part = m if n==39 else m[m.month>='2013-08']
    g = part.groupby(keys).agg(total_quantity=('quantity','sum'), mean_monthly_quantity=('quantity','mean'), std_monthly_quantity=('quantity',lambda q:q.std(ddof=0)),active_months=('quantity',lambda q:q.gt(0).sum()),transaction_count=('transaction_count','sum'))
    g['zero_months'] = n-g.active_months
    g['zero_month_share_pct'] = g.zero_months/n*100
    g['cv'] = g.std_monthly_quantity/g.mean_monthly_quantity.replace(0,np.nan)
    g['adi'] = n/g.active_months.replace(0,np.nan)
    g['xyz_class'] = np.select([g.mean_monthly_quantity.eq(0),g.cv.le(.5),g.cv.le(1)],['No activity','X','Y'],default='Z')
    r = x[x.window==win].set_index(keys).sort_index()
    g = g.sort_index()
    check(f'{win} keys', g.index.equals(r.index))
    for col in g.columns:
        # The source CSV stores eight decimal places.
        match = g[col].equals(r[col]) if col=='xyz_class' else np.allclose(g[col],r[col],equal_nan=True,rtol=0,atol=5.1e-9)
        check(f'{win} {col} all 1512 pairs', match)
    for col in ['inventory_class','purchase_class']:
        aa = r.reset_index().merge(a[['product_id',col]],on='product_id',suffixes=('','_ref'))
        check(f'{win} {col} from stage 13', aa[col].eq(aa[col+'_ref']).all())
    for t in 'SPW':
        actual = r.reset_index().query('transaction_type==@t').groupby('xyz_class').size()
        ref = summary.query('window==@win and transaction_type==@t').set_index('xyz_class').product_count
        check(f'{win} {t} class counts',actual.sort_index().equals(ref.sort_index()))
r = x[x.window=='Recent 12 months']
for basis,col in [('Inventory value','inventory_class'),('Historical purchase value','purchase_class')]:
    z = matrix[matrix.abc_basis==basis]
    rr = r[r.transaction_type.isin(z.transaction_type.unique())]
    g = rr.groupby(['transaction_type',col,'xyz_class']).size().sort_index()
    ref = z.set_index(['transaction_type','abc_group','xyz_class']).product_count.sort_index()
    check(f'{basis} matrix counts', np.array_equal(g.values,ref.values) and list(g.index)==list(ref.index))
p = x.pivot(index=keys,columns='window',values='xyz_class').sort_index()
w = w.set_index(keys).sort_index()
check('Window labels',p['Recent 12 months'].eq(w.recent_class).all() and p['All interior months'].eq(w.full_class).all())
check('Change flags',p['Recent 12 months'].ne(p['All interior months']).astype(int).eq(w.class_changed).all())
check('Review keys',len(rev)==1512 and not rev.duplicated(keys).any())
check('Review classes',rev.set_index(keys).xyz_class.sort_index().equals(r.set_index(keys).xyz_class.sort_index()))
result = pd.DataFrame(checks)
result.to_csv(TABLES / '14_independent_review.csv',index=False)
print(result.status.value_counts().to_string())
print(result[result.status=='FAIL'].to_string(index=False))
