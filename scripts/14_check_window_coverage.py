from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / 'reports' / 'tables'
FIGURES = ROOT / 'assets' / 'figures'
START_MONTH = '2013-08'
END_MONTH = '2014-05'
CLASSES = ['X', 'Y', 'Z', 'No activity']
STREAMS = {'S': 'Sales', 'P': 'Purchase', 'W': 'Work order'}

monthly = pd.read_csv(TABLES / '14_monthly_product_activity.csv')
results = pd.read_csv(TABLES / '14_product_xyz.csv')
recent = results[results.window.eq('Recent 12 months')].copy()
selected = monthly[monthly.month.between(START_MONTH, END_MONTH)]
keys = ['product_id', 'transaction_type']
n_months = len(pd.period_range(START_MONTH, END_MONTH, freq='M'))
assert not selected.duplicated(keys + ['month']).any()
assert selected.groupby(keys).size().eq(n_months).all()
assert len(selected) == len(recent) * n_months

# Keep the same start date and remove the two questionable tail months.
alt = selected.groupby(keys).quantity.agg(
    mean='mean', std=lambda q: q.std(ddof=0), active_months=lambda q: q.gt(0).sum()
).reset_index()
alt['cv'] = alt['std'] / alt['mean'].replace(0, np.nan)
alt['coverage_window_class'] = np.select(
    [alt['mean'].eq(0), alt.cv.le(.5), alt.cv.le(1)],
    ['No activity', 'X', 'Y'], default='Z')
alt = recent[keys + ['activity', 'xyz_class']].merge(alt, on=keys, validate='one_to_one')
alt = alt.rename(columns={'xyz_class': 'original_class'})
alt['class_changed'] = alt.original_class.ne(alt.coverage_window_class).astype(int)
alt['start_month'] = START_MONTH
alt['end_month'] = END_MONTH
alt.to_csv(TABLES / '14_coverage_window_comparison.csv', index=False)

summary = []
for stream, activity in STREAMS.items():
    part = alt[alt.transaction_type.eq(stream)]
    for window, column in [('Original 12 months', 'original_class'), ('Coverage check 10 months', 'coverage_window_class')]:
        counts = part[column].value_counts().reindex(CLASSES, fill_value=0)
        summary.append({'activity': activity, 'window': window, **counts.to_dict(),
                        'products': len(part), 'changed_products': int(part.class_changed.sum())})
summary = pd.DataFrame(summary)
summary.to_csv(TABLES / '14_coverage_window_summary.csv', index=False)

# Compare active products only; the inactive population is unchanged here.
fig, ax = plt.subplots(figsize=(12, 6.5))
fig.subplots_adjust(left=.23, right=.94, top=.75, bottom=.22)
colors = ['#147D78', '#D49B37', '#C65B4B']
y = np.arange(len(summary))
left = np.zeros(len(summary))
for cls, color in zip(CLASSES[:3], colors):
    values = summary[cls].to_numpy()
    bars = ax.barh(y, values, left=left, color=color, height=.64, label=cls)
    for bar, val in zip(bars, values):
        if val >= 8:
            ax.text(bar.get_x()+bar.get_width()/2, bar.get_y()+bar.get_height()/2, str(val), ha='center', va='center', color='white', weight='bold')
    left += values
labels = [f'{r.activity} — {"12 months" if r.window.startswith("Original") else "10 months"}' for r in summary.itertuples()]
ax.set_yticks(y, labels)
ax.invert_yaxis()
ax.set_xlabel('Products with positive recorded activity')
ax.set_xlim(0, 245)
ax.grid(axis='x', alpha=.18); ax.set_axisbelow(True)
for spine in ax.spines.values(): spine.set_visible(False)
ax.legend(loc='upper center', bbox_to_anchor=(.5,-.15), ncol=3, frameon=False)
fig.text(.055,.94,'How sensitive are XYZ classes to the final two months?',fontsize=20,weight='bold',color='#17334A')
fig.text(.055,.88,'Aug 2013–Jul 2014 versus Aug 2013–May 2014 | Same start date',fontsize=11,color='#60717F')
fig.text(.055,.065,'Coverage sensitivity only; removing tail months does not establish that the shorter window is complete.',fontsize=9,color='#60717F')
fig.text(.055,.03,'ADVENTUREWORKS / STAGE 14',fontsize=9,color='#60717F')
FIGURES.mkdir(parents=True, exist_ok=True)
fig.savefig(FIGURES / '14_xyz_coverage_sensitivity.png', dpi=200, facecolor='white')
plt.close(fig)
print(summary.to_string(index=False))
