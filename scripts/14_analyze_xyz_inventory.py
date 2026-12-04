from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'dataset' / 'processed'
TABLES = ROOT / 'reports' / 'tables'
X_LIMIT = 0.50
Y_LIMIT = 1.00
RECENT_MONTHS = 12
EXPECTED_ROWS = {'Archive': 89253, 'Current': 113443}
EXPECTED_DATES = {'Archive': ('2011-04-16', '2013-07-30'),
                  'Current': ('2013-07-31', '2014-08-03')}
EXPECTED_PRODUCTS = 504
STREAMS = {'S': 'Sales', 'P': 'Purchase', 'W': 'Work order'}
XYZ = ['X', 'Y', 'Z', 'No activity']
INVENTORY = ['A', 'B', 'C', 'Zero standard cost', 'Zero stock', 'No inventory record']
PURCHASE = ['A', 'B', 'C', 'No positive purchase value']


def classify(cv, mean):
    return np.select([mean.eq(0), cv.le(X_LIMIT), cv.le(Y_LIMIT)],
                     ['No activity', 'X', 'Y'], default='Z')


def metrics(monthly, months, window, first_seen):
    selected = monthly[monthly['month'].isin(months)].copy()
    result = selected.groupby(['product_id', 'transaction_type']).agg(
        total_quantity=('quantity', 'sum'),
        mean_monthly_quantity=('quantity', 'mean'),
        std_monthly_quantity=('quantity', lambda x: x.std(ddof=0)),
        active_months=('quantity', lambda x: x.gt(0).sum()),
        transaction_count=('transaction_count', 'sum'),
    ).reset_index()
    result['window'] = window
    result['start_month'] = str(months[0])
    result['end_month'] = str(months[-1])
    result['month_count'] = len(months)
    result['zero_months'] = len(months) - result['active_months']
    result['zero_month_share_pct'] = result['zero_months'] / len(months) * 100
    result['cv'] = result['std_monthly_quantity'] / result['mean_monthly_quantity'].replace(0, np.nan)
    result['adi'] = len(months) / result['active_months'].replace(0, np.nan)
    result['xyz_class'] = classify(result['cv'], result['mean_monthly_quantity'])
    result = result.merge(first_seen, on=['product_id', 'transaction_type'], how='left', validate='one_to_one')
    result['first_seen_in_window'] = result['first_seen'].between(months[0].start_time, months[-1].end_time).astype(int)
    result['intermittent_activity'] = (result['active_months'].gt(0) & result['zero_months'].gt(0)).astype(int)
    return result


def summarize(data, keys):
    # Keep missing inventory values and threshold flags unknown.
    return data.groupby(keys, dropna=False).agg(
        product_count=('product_id', 'size'),
        estimated_inventory_value=('estimated_inventory_value', lambda x: x.sum(min_count=1)),
        historical_purchase_value=('historical_purchase_value', 'sum'),
        covered_products=('has_inventory_record', 'sum'),
        below_safety_products=('below_safety_stock', lambda x: x.sum(min_count=1)),
        below_reorder_products=('below_reorder_point', lambda x: x.sum(min_count=1)),
        intermittent_products=('intermittent_activity', 'sum'),
        first_seen_in_window=('first_seen_in_window', 'sum'),
    ).reset_index()


def main():
    TABLES.mkdir(parents=True, exist_ok=True)
    validation_path = TABLES / '14_xyz_validation.csv'
    pd.DataFrame([{'check': 'Analysis not finished', 'status': 'RUNNING'}]).to_csv(validation_path, index=False)
    abc = pd.read_csv(TABLES / '13_product_abc.csv')
    baseline = pd.read_csv(TABLES / '13_abc_summary.csv')
    tx = pd.read_csv(DATA / 'transaction_history.csv', parse_dates=['transaction_date'])
    controls = pd.read_csv(DATA / 'transaction_history_controls.csv', parse_dates=['first_date', 'last_date'])
    previous = pd.read_csv(TABLES / '13_abc_validation.csv')
    checks = []

    def check(name, expected, actual, tolerance=0):
        passed = abs(expected - actual) <= tolerance
        checks.append([name, expected, actual, actual - expected, 'PASS' if passed else 'FAIL'])

    def save_checks(final=False):
        validation = pd.DataFrame(checks, columns=['check', 'expected', 'actual', 'difference', 'status'])
        passed = validation.status.eq('PASS').all()
        if final or not passed:
            validation.to_csv(validation_path, index=False, encoding='utf-8-sig')
            print(f'Validation: {validation.status.eq("PASS").sum()}/{len(validation)} PASS')
        if not passed:
            raise ValueError('Validation failed. See 14_xyz_validation.csv.')

    if tx.empty or abc.empty or controls.empty:
        raise ValueError('An input file is empty.')
    check('Stage 13 failed or missing checks', 0, int(previous.empty) + previous.status.ne('PASS').sum())
    check('Product master count', EXPECTED_PRODUCTS, len(abc))
    check('Duplicate product IDs', 0, abc.product_id.duplicated().sum())
    check('Missing product IDs', 0, abc.product_id.isna().sum())
    check('Unknown inventory groups', 0, (~abc.inventory_class.isin(INVENTORY)).sum())
    check('Unknown purchase groups', 0, (~abc.purchase_class.isin(PURCHASE)).sum())
    check('Duplicate transaction IDs across both tables', 0, tx.transaction_id.duplicated().sum())
    check('Missing transaction IDs', 0, tx.transaction_id.isna().sum())
    check('Unknown transaction products', 0, (~tx.product_id.isin(abc.product_id)).sum())
    check('Unknown transaction types', 0, (~tx.transaction_type.isin(STREAMS)).sum())
    check('Unknown source tables', 0, (~tx.source_table.isin(EXPECTED_ROWS)).sum())
    tx['transaction_date'] = pd.to_datetime(tx['transaction_date'], errors='coerce')
    tx['quantity'] = pd.to_numeric(tx['quantity'], errors='coerce')
    check('Invalid transaction dates', 0, tx.transaction_date.isna().sum())
    check('Invalid or non-positive quantities', 0, (~np.isfinite(tx.quantity) | tx.quantity.le(0) | tx.quantity.mod(1).ne(0)).sum())
    for source, count in EXPECTED_ROWS.items():
        check(f'{source} source rows from stage 01', count, tx.source_table.eq(source).sum())
    for source, (first, last) in EXPECTED_DATES.items():
        dates = tx.loc[tx.source_table.eq(source), 'transaction_date']
        check(f'{source} first date from stage 01', 1, int(dates.min().normalize() == pd.Timestamp(first)))
        check(f'{source} last date from stage 01', 1, int(dates.max().normalize() == pd.Timestamp(last)))
    check('Duplicate SQL control groups', 0, controls.duplicated(['source_table', 'transaction_type']).sum())
    save_checks()
    tx['quantity'] = tx.quantity.astype('int64')
    source = tx.groupby(['source_table', 'transaction_type']).agg(
        row_count=('transaction_id', 'size'), total_quantity=('quantity', 'sum'),
        first_date=('transaction_date', 'min'), last_date=('transaction_date', 'max')).reset_index()
    source = source.merge(controls, on=['source_table', 'transaction_type'], how='outer',
                          suffixes=('', '_sql'), indicator=True, validate='one_to_one')
    check('SQL control groups matched', len(source), source['_merge'].eq('both').sum())
    for row in source.itertuples(index=False):
        label = f'{row.source_table}/{row.transaction_type}'
        for col in ['row_count', 'total_quantity']:
            check(f'{label} {col}', getattr(row, col + '_sql'), getattr(row, col))
        for col in ['first_date', 'last_date']:
            check(f'{label} {col} matches SQL', 1, int(getattr(row, col) == getattr(row, col + '_sql')))
    archive_end = tx.loc[tx.source_table.eq('Archive'), 'transaction_date'].max().normalize()
    current_start = tx.loc[tx.source_table.eq('Current'), 'transaction_date'].min().normalize()
    check('Archive/current date gap in days', 1, (current_start - archive_end).days)
    for group in INVENTORY:
        expected = baseline[baseline.inventory_class.eq(group)]
        actual = abc[abc.inventory_class.eq(group)]
        check(f'{group} ABC count', expected.product_count.sum(), len(actual))
        check(f'{group} ABC value', expected.estimated_inventory_value.sum(), actual.estimated_inventory_value.sum(), .01)
    save_checks()

    start, end = tx.transaction_date.min(), tx.transaction_date.max()
    # Drop both edge months conservatively; the last transaction is not an extract timestamp.
    months = pd.period_range(start.to_period('M') + 1, end.to_period('M') - 1, freq='M')
    if len(months) < RECENT_MONTHS:
        raise ValueError('Not enough interior months for the recent analysis window.')
    recent = months[-RECENT_MONTHS:]
    print(f'Full interior months: {months[0]} to {months[-1]} ({len(months)})')
    print(f'Recent window: {recent[0]} to {recent[-1]}')
    tx['month'] = tx.transaction_date.dt.to_period('M')
    first_seen = tx.groupby(['product_id', 'transaction_type']).transaction_date.min().rename('first_seen').reset_index()
    observed = tx[tx.month.isin(months)]
    grouped = observed.groupby(['product_id', 'transaction_type', 'month']).agg(
        quantity=('quantity', 'sum'), transaction_count=('transaction_id', 'size'))
    grid = pd.MultiIndex.from_product([abc.product_id.sort_values(), list(STREAMS), months],
                                      names=['product_id', 'transaction_type', 'month'])
    monthly = grouped.reindex(grid, fill_value=0).reset_index()
    monthly['activity'] = monthly.transaction_type.map(STREAMS)
    coverage = tx.groupby(['transaction_type', 'month']).agg(
        transaction_count=('transaction_id', 'size'), quantity=('quantity', 'sum'),
        observed_products=('product_id', 'nunique')).reset_index()
    calendar = pd.MultiIndex.from_product([list(STREAMS), pd.period_range(start, end, freq='M')],
                                          names=['transaction_type', 'month'])
    coverage = coverage.set_index(['transaction_type', 'month']).reindex(calendar, fill_value=0).reset_index()
    coverage['interior_month'] = coverage.month.isin(months).astype(int)
    coverage['recent_month'] = coverage.month.isin(recent).astype(int)
    coverage['activity'] = coverage.transaction_type.map(STREAMS)

    result = pd.concat([metrics(monthly, recent, 'Recent 12 months', first_seen),
                        metrics(monthly, months, 'All interior months', first_seen)], ignore_index=True)
    result['activity'] = result.transaction_type.map(STREAMS)
    result = result.merge(abc, on='product_id', how='left', validate='many_to_one')
    result['abc_xyz'] = np.where(result.inventory_class.isin(['A', 'B', 'C']) & result.xyz_class.isin(['X', 'Y', 'Z']),
                                 result.inventory_class + result.xyz_class, 'Outside ABC-XYZ grid')
    summary = summarize(result, ['window', 'transaction_type', 'activity', 'xyz_class'])
    summary['product_share_pct'] = summary.product_count / len(abc) * 100
    main_rows = result[result.window.eq('Recent 12 months')].copy()
    matrix = summarize(main_rows, ['transaction_type', 'activity', 'inventory_class', 'xyz_class'])
    matrix = matrix.rename(columns={'inventory_class': 'abc_group'})
    matrix['abc_basis'] = 'Inventory value'
    purchase_matrix = summarize(main_rows[main_rows.transaction_type.eq('P')], ['transaction_type', 'activity', 'purchase_class', 'xyz_class'])
    purchase_matrix = purchase_matrix.rename(columns={'purchase_class': 'abc_group'})
    purchase_matrix['abc_basis'] = 'Historical purchase value'
    matrix = pd.concat([matrix, purchase_matrix], ignore_index=True)
    # Compare classifications over the same two fixed windows, not a forecast test.
    transition = result.pivot(index=['product_id', 'transaction_type'], columns='window', values='xyz_class').reset_index()
    transition = transition.rename(columns={'Recent 12 months': 'recent_class', 'All interior months': 'full_class'})
    transition['activity'] = transition.transaction_type.map(STREAMS)
    transition['class_changed'] = transition.recent_class.ne(transition.full_class).astype(int)
    main_rows = main_rows.merge(transition[['product_id', 'transaction_type', 'full_class', 'class_changed']],
                                on=['product_id', 'transaction_type'], validate='one_to_one')
    main_rows['activity_review'] = np.select([
        main_rows.xyz_class.eq('No activity'), main_rows.intermittent_activity.eq(1),
        main_rows.xyz_class.eq('Z'), main_rows.xyz_class.eq('Y')],
        ['Check activity applicability and product lifecycle', 'Review intermittent activity',
         'Review high variability', 'Monitor variable activity'], default='Monitor stable activity')
    main_rows['financial_review'] = np.where(main_rows.inventory_class.eq('A'), 'High inventory value',
                                     np.where(main_rows.purchase_class.eq('A'), 'High historical purchase value', ''))
    review_cols = ['product_id', 'product_name', 'supply_type', 'goods_type', 'category_name', 'transaction_type', 'activity',
                   'inventory_class', 'purchase_class', 'xyz_class', 'abc_xyz', 'full_class', 'class_changed', 'cv', 'adi',
                   'active_months', 'zero_months', 'first_seen_in_window', 'stock_quantity', 'estimated_inventory_value',
                   'below_safety_stock', 'below_reorder_point', 'review_reason', 'activity_review', 'financial_review']
    review = main_rows[review_cols].copy()

    check('Monthly grid rows', len(abc) * len(STREAMS) * len(months), len(monthly))
    check('Monthly duplicate keys', 0, monthly.duplicated(['product_id', 'transaction_type', 'month']).sum())
    check('Product-window-stream rows', len(abc) * len(STREAMS) * 2, len(result))
    check('Duplicate product-window-stream keys', 0, result.duplicated(['product_id', 'transaction_type', 'window']).sum())
    check('All calendar transaction rows', len(tx), coverage.transaction_count.sum())
    check('XYZ class rule mismatches', 0, (result.xyz_class != classify(result.cv, result.mean_monthly_quantity)).sum())
    check('Missing or invalid XYZ class', 0, (~result.xyz_class.isin(XYZ)).sum())
    check('Zero mean with defined CV', 0, (result.mean_monthly_quantity.eq(0) & result.cv.notna()).sum())
    check('Positive mean with undefined CV', 0, (result.mean_monthly_quantity.gt(0) & ~np.isfinite(result.cv)).sum())
    check('Incorrect activity-month totals', 0, result.active_months.add(result.zero_months).ne(result.month_count).sum())
    check('No activity classification mismatches', 0, result.xyz_class.eq('No activity').ne(result.total_quantity.eq(0)).sum())
    check('Review and transition population', len(abc) * len(STREAMS), len(review))
    check('Transition population', len(review), len(transition))
    for stream in STREAMS:
        for window, periods in [('Recent 12 months', recent), ('All interior months', months)]:
            raw = tx[tx.transaction_type.eq(stream) & tx.month.isin(periods)]
            rows = result[result.transaction_type.eq(stream) & result.window.eq(window)]
            totals = summary[summary.transaction_type.eq(stream) & summary.window.eq(window)]
            label = f'{stream}/{window}'
            check(f'{label} product count', len(abc), len(rows))
            check(f'{label} transaction count', len(raw), rows.transaction_count.sum())
            check(f'{label} quantity', raw.quantity.sum(), rows.total_quantity.sum())
            check(f'{label} summary population', len(abc), totals.product_count.sum())
            expected = raw.groupby('product_id').quantity.sum().reindex(abc.product_id, fill_value=0)
            actual = rows.set_index('product_id').total_quantity.reindex(abc.product_id)
            check(f'{label} product quantity mismatches', 0, expected.ne(actual).sum())
            check(f'{label} estimated inventory value', abc.estimated_inventory_value.sum(), rows.estimated_inventory_value.sum(), .01)
        m = matrix[matrix.transaction_type.eq(stream) & matrix.abc_basis.eq('Inventory value')]
        check(f'{stream} matrix product count', len(abc), m.product_count.sum())
        check(f'{stream} matrix value', abc.estimated_inventory_value.sum(), m.estimated_inventory_value.sum(), .01)
        check(f'{stream} matrix below-safety flags', abc.below_safety_stock.sum(), m.below_safety_products.sum())
        check(f'{stream} matrix below-reorder flags', abc.below_reorder_point.sum(), m.below_reorder_products.sum())
        check(f'{stream} calendar quantity', tx.loc[tx.transaction_type.eq(stream), 'quantity'].sum(), coverage.loc[coverage.transaction_type.eq(stream), 'quantity'].sum())
        check(f'{stream} monthly row count', tx[tx.transaction_type.eq(stream) & tx.month.isin(months)].shape[0], monthly[monthly.transaction_type.eq(stream)].transaction_count.sum())
    check('Purchase-value matrix population', len(abc), matrix.loc[matrix.abc_basis.eq('Historical purchase value'), 'product_count'].sum())
    check('Purchase-value matrix value', abc.historical_purchase_value.sum(), matrix.loc[matrix.abc_basis.eq('Historical purchase value'), 'historical_purchase_value'].sum(), .01)
    save_checks()
    for name, frame in [('transaction_source', source.drop(columns='_merge')), ('activity_calendar', coverage),
                        ('monthly_product_activity', monthly), ('product_xyz', result), ('xyz_summary', summary),
                        ('abc_xyz_matrix', matrix), ('xyz_window_comparison', transition), ('xyz_review', review)]:
        frame.to_csv(TABLES / f'14_{name}.csv', index=False, encoding='utf-8-sig', float_format='%.8f')
    save_checks(final=True)
    print('Recent XYZ counts:')
    print(main_rows.groupby(['activity', 'xyz_class']).size().unstack(fill_value=0).to_string())
    print('Stage 14 analysis completed.')


if __name__ == '__main__':
    main()
