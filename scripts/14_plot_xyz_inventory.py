from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / 'reports' / 'tables'
FIGURES = ROOT / 'assets' / 'figures'
FIGURES.mkdir(parents=True, exist_ok=True)
NAVY, TEAL, GOLD, CORAL, GRAY = '#17334A', '#147D78', '#D49B37', '#C65B4B', '#A5B6C2'
CLASSES = ['X', 'Y', 'Z', 'No activity']
COLORS = [TEAL, GOLD, CORAL, GRAY]
STREAMS = ['Sales', 'Purchase', 'Work order']
INVENTORY = ['A', 'B', 'C', 'Zero standard cost', 'Zero stock', 'No inventory record']
plt.rcParams.update({'font.size': 11, 'text.color': NAVY, 'axes.labelcolor': NAVY,
                     'xtick.color': NAVY, 'ytick.color': NAVY, 'axes.axisbelow': True,
                     'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.spines.left': False, 'axes.spines.bottom': False})


def start(title, subtitle, n=1):
    fig, axes = plt.subplots(1, n, figsize=(13, 7), squeeze=False)
    fig.subplots_adjust(left=.18, right=.95, top=.75, bottom=.22, wspace=.4)
    fig.text(.055, .94, title, fontsize=22, weight='bold')
    fig.text(.055, .88, subtitle, color='#60717F', fontsize=11)
    return fig, axes[0]


def save(fig, filename, note):
    fig.text(.055, .075, note, fontsize=9, color='#60717F')
    fig.text(.055, .035, 'ADVENTUREWORKS / STAGE 14', fontsize=9, color='#60717F')
    fig.savefig(FIGURES / filename, dpi=200, facecolor='white')
    plt.close(fig)


def heatmap(ax, frame, xlabel, ylabel):
    values = frame.to_numpy()
    ax.imshow(values, cmap='Blues', aspect='auto')
    ax.set_xticks(range(len(frame.columns)), [x.replace('No activity', 'No\nactivity') for x in frame.columns])
    ax.set_yticks(range(len(frame.index)), frame.index)
    ax.set(xlabel=xlabel, ylabel=ylabel)
    for i in range(len(frame.index)):
        for j in range(len(frame.columns)):
            v = values[i, j]
            ax.text(j, i, str(int(v)), ha='center', va='center', weight='medium',
                    color='white' if v > values.max() * .55 else NAVY)


def main():
    validation = pd.read_csv(TABLES / '14_xyz_validation.csv')
    if validation.empty or not validation.status.eq('PASS').all():
        raise ValueError('Run analysis and resolve validation failures first.')
    summary = pd.read_csv(TABLES / '14_xyz_summary.csv')
    result = pd.read_csv(TABLES / '14_product_xyz.csv')
    monthly = pd.read_csv(TABLES / '14_monthly_product_activity.csv')
    matrix = pd.read_csv(TABLES / '14_abc_xyz_matrix.csv')
    comparison = pd.read_csv(TABLES / '14_xyz_window_comparison.csv')
    calendar = pd.read_csv(TABLES / '14_activity_calendar.csv')
    recent = result[result.window.eq('Recent 12 months')]
    period = f'{recent.start_month.iloc[0]} to {recent.end_month.iloc[0]}'

    fig, (ax,) = start('How stable is recorded activity across products?', f'{period} | Each transaction stream uses the full product master')
    counts = summary[summary.window.eq('Recent 12 months')].pivot(index='activity', columns='xyz_class', values='product_count').reindex(index=STREAMS, columns=CLASSES).fillna(0)
    left = np.zeros(len(counts))
    for cls, color in zip(CLASSES, COLORS):
        bars = ax.barh(counts.index, counts[cls], left=left, color=color, label=cls)
        for bar, v in zip(bars, counts[cls]):
            if v >= counts.sum(axis=1).max() * .045:
                ax.text(bar.get_x()+bar.get_width()/2, bar.get_y()+bar.get_height()/2, str(int(v)), ha='center', va='center', color='white', weight='bold')
        left += counts[cls].to_numpy()
    ax.invert_yaxis(); ax.set_xlabel('Product count'); ax.grid(axis='x', alpha=.2)
    ax.legend(loc='upper center', bbox_to_anchor=(.5, -.14), ncol=4, frameon=False)
    save(fig, '14_xyz_population.png', 'No activity means no recorded transactions in the window, not zero actual demand.')

    fig, axes = start('How variable is activity when zero months are retained?', f'{period} | Positive-activity products only', 3)
    for ax, stream in zip(axes, STREAMS):
        rows = recent[recent.activity.eq(stream) & recent.cv.notna()]
        for cls, color in zip(CLASSES[:3], COLORS[:3]):
            subset = rows[rows.xyz_class.eq(cls)]
            ax.scatter(subset.zero_month_share_pct, subset.cv, color=color, alpha=.7, s=22, label=cls)
        ax.axhline(.5, color=GRAY, ls='--'); ax.axhline(1, color=GRAY, ls='--')
        ax.set(title=stream, xlabel='Zero months (%)', xlim=(-4,104), ylim=(0, max(3.5, rows.cv.max()*1.08) if len(rows) else 3.5))
        ax.grid(alpha=.15)
    axes[0].set_ylabel('Coefficient of variation')
    axes[0].legend(loc='upper left', frameon=False)
    save(fig, '14_cv_intermittency.png', 'CV uses population standard deviation; zero months refer only to recorded activity.')

    fig, (ax,) = start('How does inventory value align with sales variability?', f'{period} | Inventory ABC and recorded sales XYZ')
    selected = matrix[matrix.abc_basis.eq('Inventory value') & matrix.activity.eq('Sales')]
    grid = selected.pivot(index='abc_group', columns='xyz_class', values='product_count').reindex(index=INVENTORY, columns=CLASSES).fillna(0)
    heatmap(ax, grid, 'Sales activity class', 'Inventory group')
    save(fig, '14_abc_xyz_matrix.png', 'All products are retained, including zero-cost stock, zero stock and missing stock records.')

    fig, (ax,) = start('Does purchase importance align with purchase variability?', f'{period} | Historical purchase ABC and purchase activity XYZ')
    selected = matrix[matrix.abc_basis.eq('Historical purchase value')]
    groups = ['A', 'B', 'C', 'No positive purchase value']
    grid = selected.pivot(index='abc_group', columns='xyz_class', values='product_count').reindex(index=groups, columns=CLASSES).fillna(0)
    grid.index = ['A', 'B', 'C', 'No positive\npurchase value']
    heatmap(ax, grid, 'Purchase activity class', 'Historical purchase group')
    save(fig, '14_purchase_abc_xyz_matrix.png', 'Purchase activity is a replenishment proxy, not customer demand or actual material consumption.')

    fig, (ax,) = start('Does the analysis window change the classification?', 'Recent 12 months compared with all interior months | Same product and activity stream')
    changed = comparison.groupby('activity').class_changed.agg(['sum','count']).reindex(STREAMS)
    percent = changed['sum'] / changed['count'] * 100
    bars = ax.barh(STREAMS, percent, color=GOLD)
    ax.bar_label(bars, labels=[f'{p:.1f}% ({int(n)}/{int(t)})' for p,n,t in zip(percent,changed['sum'],changed['count'])], padding=5)
    ax.set(xlim=(0,120), xlabel='Products changing class (%)'); ax.invert_yaxis(); ax.grid(axis='x', alpha=.2)
    ax.set_xticks([0,20,40,60,80,100])
    save(fig, '14_xyz_window_sensitivity.png', 'Changes can reflect lifecycle, growth, intermittency or a different window; this is not forecast validation.')

    fig, (ax,) = start('What activity is recorded across the historical calendar?', 'Transaction counts by month | Boundary months excluded from XYZ')
    for stream, color in zip(STREAMS, [TEAL, GOLD, NAVY]):
        rows = calendar[calendar.activity.eq(stream)].sort_values('month')
        ax.plot(pd.to_datetime(rows.month), rows.transaction_count, label=stream, color=color, lw=2)
    edge = calendar[calendar.interior_month.eq(0)].month.unique()
    for month in edge:
        date = pd.Period(month, freq='M')
        ax.axvspan(date.start_time, date.end_time, color=GOLD, alpha=.16)
    ax.set_ylabel('Transaction rows'); ax.grid(axis='y', alpha=.2)
    ax.legend(loc='upper center', bbox_to_anchor=(.5,-.14), ncol=3, frameon=False)
    save(fig, '14_transaction_activity_calendar.png', 'Transaction counts are comparable as record counts; quantities across activity streams are not pooled.')
    print('Stage 14: six PNG figures saved.')


if __name__ == '__main__':
    main()
