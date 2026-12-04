from pathlib import Path
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter, FuncFormatter

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / 'reports' / 'tables'
FIGURES = ROOT / 'assets' / 'figures'
FIGURES.mkdir(parents=True, exist_ok=True)

NAVY = '#17334A'
TEAL = '#147D78'
GOLD = '#D49B37'
GRAY = '#A5B6C2'
CORAL = '#C65B4B'
CLASSES = ['A', 'B', 'C', 'Zero standard cost', 'Zero stock', 'No inventory record']
COLORS = [TEAL, GOLD, NAVY, '#B89C65', CORAL, GRAY]
plt.rcParams.update({'font.size': 11, 'text.color': NAVY, 'axes.labelcolor': NAVY,
                     'xtick.color': NAVY, 'ytick.color': NAVY, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.spines.left': False,
                     'axes.spines.bottom': False, 'axes.axisbelow': True})


def start(title, subtitle):
    fig, ax = plt.subplots(figsize=(12, 6.7))
    fig.subplots_adjust(left=.24, right=.9, bottom=.17, top=.76)
    fig.text(.055, .94, title, fontsize=22, weight='bold')
    fig.text(.055, .88, subtitle, color='#60717F', fontsize=11)
    return fig, ax


def save(fig, filename, note):
    fig.text(.055, .075, note, fontsize=9, color='#60717F')
    fig.text(.055, .035, 'ADVENTUREWORKS / STAGE 13', fontsize=9, color='#60717F')
    fig.savefig(FIGURES / filename, dpi=200, facecolor='white')
    plt.close(fig)


stock = pd.read_csv(TABLES / '13_product_abc.csv')
summary = pd.read_csv(TABLES / '13_abc_summary.csv').set_index('inventory_class').reindex(CLASSES)
comparison = pd.read_csv(TABLES / '13_abc_purchase_comparison.csv')
validation = pd.read_csv(TABLES / '13_abc_validation.csv')
if validation.empty or not validation['status'].eq('PASS').all():
    raise ValueError('Run the analysis and resolve validation failures first.')

# Cumulative inventory value among eligible products.
fig, ax = start('How concentrated is recorded inventory value?', 'Positive recorded stock and positive standard cost only')
ranked = stock[stock['inventory_class'].isin(['A', 'B', 'C'])].sort_values('inventory_rank')
if not ranked.empty:
    x = ranked['inventory_rank'] / len(ranked) * 100
    ax.plot([0, *x], [0, *ranked['inventory_cumulative_pct']], color=TEAL, lw=2.7)
    for cls, color in zip(['A', 'B'], [TEAL, GOLD]):
        rows = ranked[ranked['inventory_class'].eq(cls)]
        if not rows.empty:
            last = rows.iloc[-1]
            xx = last['inventory_rank'] / len(ranked) * 100
            yy = last['inventory_cumulative_pct']
            ax.scatter(xx, yy, color=color, s=60, zorder=3)
            ax.annotate(f'{cls} boundary: {int(last["inventory_rank"])} products', (xx, yy),
                        xytext=(0, -22), textcoords='offset points', ha='center', color=NAVY)
    for threshold in [80, 95]:
        ax.axhline(threshold, color=GRAY, ls='--', lw=1)
else:
    ax.text(.5, .5, 'No eligible products', transform=ax.transAxes, ha='center')
ax.set(xlim=(0, 100), ylim=(0, 104), xlabel='Share of eligible products', ylabel='Cumulative value share')
ax.xaxis.set_major_formatter(PercentFormatter(100)); ax.yaxis.set_major_formatter(PercentFormatter(100))
ax.grid(axis='y', alpha=.2)
save(fig, '13_inventory_abc_pareto.png', 'Equal-value products stay in the same class. Threshold-crossing products remain in the earlier class.')

# Counts include the three exception groups.
fig, ax = start('How are products distributed across ABC groups?', 'All products, including records outside the valuation population')
counts = summary['product_count'].fillna(0)
bars = ax.barh(CLASSES, counts, color=COLORS)
ax.invert_yaxis(); ax.bar_label(bars, padding=5, labels=[f'{int(n)} ({n/len(stock):.1%})' for n in counts])
ax.set_xlim(0, max(counts.max()*1.25, 1)); ax.set_xlabel('Product count'); ax.grid(axis='x', alpha=.2)
save(fig, '13_inventory_abc_population.png', 'A, B and C describe financial value, not operational criticality. Missing records are not zero stock.')

fig, ax = start('Which ABC groups contain the most inventory value?', 'Estimated value at recorded standard cost')
values = summary.loc[['A', 'B', 'C'], 'estimated_inventory_value'].fillna(0)
shares = summary.loc[['A', 'B', 'C'], 'inventory_value_share_pct'].fillna(0)
bars = ax.barh(['A', 'B', 'C'], values/1e6, color=COLORS[:3])
ax.bar_label(bars, labels=[f'${v/1e6:.2f}M ({s:.1f}%)' for v,s in zip(values,shares)], padding=6)
ax.invert_yaxis(); ax.set_xlim(0, max(values.max()/1e6*1.30,1)); ax.set_xlabel('USD millions'); ax.grid(axis='x', alpha=.2)
save(fig, '13_inventory_abc_value.png', 'Estimated value excludes unrecorded stock and is not an accounting inventory balance.')

# Compare historical purchasing importance with current inventory groups.
fig, ax = start('Does purchase importance match inventory value?', 'Product counts by inventory group and historical completed-order purchase ABC')
fig.subplots_adjust(left=.24, right=.93, bottom=.22, top=.76)
purchase_classes = ['A', 'B', 'C', 'No positive purchase value']
matrix = comparison.pivot(index='inventory_class', columns='purchase_class', values='product_count').reindex(index=CLASSES, columns=purchase_classes).fillna(0)
ax.imshow(matrix, cmap='Blues', aspect='auto')
ax.set_xticks(range(len(purchase_classes)), ['A', 'B', 'C', 'No positive\npurchase value']); ax.set_yticks(range(len(CLASSES)), CLASSES)
for i in range(len(CLASSES)):
    for j in range(len(purchase_classes)):
        v = matrix.iloc[i,j]
        ax.text(j,i,str(int(v)),ha='center',va='center', color='white' if v > matrix.to_numpy().max()*.55 else NAVY, weight='medium')
ax.set_xlabel('Historical purchase class'); ax.set_ylabel('Inventory class')
save(fig, '13_inventory_purchase_abc_matrix.png', 'Purchase ABC uses the full observed purchase history, not annual usage or current inventory value.')

fig, ax = start('Which inventory groups need threshold review?', 'Counts below safety stock and reorder point; flags can overlap')
labels = CLASSES[:-1]
y = np.arange(len(labels))
safety = summary.loc[labels, 'below_safety_products'].fillna(0)
reorder = summary.loc[labels, 'below_reorder_products'].fillna(0)
b1 = ax.barh(y-.18, safety, height=.32, color=CORAL, label='Below safety stock')
b2 = ax.barh(y+.18, reorder, height=.32, color=GOLD, label='Below reorder point')
ax.bar_label(b1, padding=3, fmt='%.0f'); ax.bar_label(b2, padding=3, fmt='%.0f')
ax.set_yticks(y, labels); ax.invert_yaxis(); ax.set_xlim(0,max(safety.max(),reorder.max(),1)*1.25); ax.grid(axis='x', alpha=.2)
ax.legend(loc='lower right', frameon=False); ax.set_xlabel('Product count')
save(fig, '13_abc_threshold_review.png', 'Missing stock is excluded from threshold comparisons. Low value does not imply low operational risk.')
print(f'Five charts saved to {FIGURES}')
