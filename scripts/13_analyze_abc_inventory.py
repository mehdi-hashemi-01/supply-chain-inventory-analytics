from pathlib import Path
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / 'reports' / 'tables'
A_LIMIT = 80
B_LIMIT = 95


def classify(data, value_column, prefix):
    # Use four decimal places and keep equal-value products together.
    ranked = data[['product_id', value_column]].copy()
    ranked['amount'] = (ranked[value_column] * 10000).round().astype('int64')
    ranked = ranked[ranked['amount'] > 0].sort_values(
        ['amount', 'product_id'], ascending=[False, True])
    total = int(ranked['amount'].sum())
    ranked[prefix + '_rank'] = range(1, len(ranked) + 1)
    ranked['cumulative'] = ranked['amount'].cumsum()
    before = ranked.groupby('amount')['cumulative'].transform('min') - ranked['amount']
    ranked[prefix + '_class'] = np.select(
        [before * 100 < total * A_LIMIT, before * 100 < total * B_LIMIT],
        ['A', 'B'], default='C')
    ranked[prefix + '_share_pct'] = ranked['amount'] / total * 100 if total else np.nan
    ranked[prefix + '_cumulative_pct'] = ranked['cumulative'] / total * 100 if total else np.nan
    return ranked.drop(columns=[value_column, 'amount', 'cumulative'])


def summarize(data, keys):
    result = data.groupby(keys, dropna=False).agg(
        product_count=('product_id', 'size'),
        covered_products=('has_inventory_record', 'sum'),
        recorded_quantity=('stock_quantity', lambda x: x.sum(min_count=1)),
        estimated_inventory_value=('estimated_inventory_value', lambda x: x.sum(min_count=1)),
        historical_purchase_value=('historical_purchase_value', 'sum'),
        below_safety_products=('below_safety_stock', lambda x: x.sum(min_count=1)),
        below_reorder_products=('below_reorder_point', lambda x: x.sum(min_count=1)),
    ).reset_index()
    result['product_share_pct'] = result['product_count'] / len(data) * 100
    total = data['estimated_inventory_value'].sum()
    result['inventory_value_share_pct'] = result['estimated_inventory_value'] / total * 100 if total else np.nan
    result['below_safety_pct_covered'] = result['below_safety_products'] / result['covered_products'].replace(0, np.nan) * 100
    return result


def main():
    stock = pd.read_csv(TABLES / '12_product_stock.csv')
    spend = pd.read_csv(TABLES / '08_product_spend.csv')
    summary = pd.read_csv(TABLES / '12_inventory_summary.csv').iloc[0]
    spend = spend[spend['scope'] == 'Completed orders'].copy()
    if stock.empty or stock['product_id'].duplicated().any() or spend['product_id'].duplicated().any():
        raise ValueError('Expected one row per product in each input.')
    if not spend['product_id'].isin(stock['product_id']).all():
        raise ValueError('Purchase report contains unknown product IDs.')
    covered = stock['has_inventory_record'].eq(1)
    if not stock['has_inventory_record'].isin([0, 1]).all():
        raise ValueError('Invalid inventory coverage flag.')
    for col in ['standard_cost', 'stock_quantity', 'estimated_inventory_value']:
        values = stock[col] if col == 'standard_cost' else stock.loc[covered, col]
        if values.isna().any() or not np.isfinite(values).all() or (values < 0).any():
            raise ValueError(f'Invalid {col}.')
    if stock.loc[~covered, ['stock_quantity', 'estimated_inventory_value']].notna().any().any():
        raise ValueError('Missing inventory must not be filled with zero.')
    if not np.allclose(stock.loc[covered, 'estimated_inventory_value'],
                       stock.loc[covered, 'stock_quantity'] * stock.loc[covered, 'standard_cost'], rtol=0, atol=0.00005):
        raise ValueError('Inventory valuation does not reconcile.')
    if spend['ordered_line_value'].isna().any() or not np.isfinite(spend['ordered_line_value']).all() or (spend['ordered_line_value'] < 0).any():
        raise ValueError('Invalid historical purchase value.')

    stock = stock.merge(spend[['product_id', 'ordered_line_value']].rename(
        columns={'ordered_line_value': 'historical_purchase_value'}), on='product_id', how='left', validate='one_to_one')
    stock['has_completed_purchase'] = stock['historical_purchase_value'].notna().astype(int)
    stock['historical_purchase_value'] = stock['historical_purchase_value'].fillna(0)
    eligible = stock['stock_quantity'].gt(0) & stock['standard_cost'].gt(0) & stock['has_inventory_record'].eq(1)
    inventory = classify(stock.loc[eligible], 'estimated_inventory_value', 'inventory')
    purchase = classify(stock, 'historical_purchase_value', 'purchase')
    stock = stock.merge(inventory, on='product_id', how='left', validate='one_to_one')
    stock = stock.merge(purchase, on='product_id', how='left', validate='one_to_one')
    stock.loc[stock['has_inventory_record'].eq(0), 'inventory_class'] = 'No inventory record'
    stock.loc[stock['stock_quantity'].eq(0), 'inventory_class'] = 'Zero stock'
    stock.loc[stock['stock_quantity'].gt(0) & stock['standard_cost'].eq(0), 'inventory_class'] = 'Zero standard cost'
    stock['purchase_class'] = stock['purchase_class'].fillna('No positive purchase value')
    stock['review_reason'] = np.select([
        stock['has_inventory_record'].eq(0), stock['stock_quantity'].eq(0),
        stock['below_reorder_point'].eq(1), stock['below_safety_stock'].eq(1),
        stock['inventory_class'].eq('Zero standard cost')],
        ['Missing inventory', 'Zero stock', 'Below reorder point', 'Below safety stock', 'Review standard cost'],
        default='No threshold or valuation flag')
    classes = summarize(stock, ['inventory_class'])
    categories = summarize(stock, ['category_name', 'inventory_class'])
    comparison = summarize(stock, ['inventory_class', 'purchase_class'])
    purchase_summary = summarize(stock, ['purchase_class'])
    review = stock[stock['review_reason'] != 'No threshold or valuation flag'].copy()
    review = review.sort_values(['below_reorder_point', 'below_safety_stock', 'historical_purchase_value'], ascending=False)

    checks = []
    def check(name, expected, actual, tolerance=0):
        passed = abs(expected - actual) <= tolerance
        checks.append([name, expected, actual, actual - expected, 'PASS' if passed else 'FAIL'])

    check('Product master count', summary['product_count'], len(stock))
    check('Unique products', len(stock), stock['product_id'].nunique())
    check('Covered products', summary['covered_products'], stock['has_inventory_record'].sum())
    check('Missing inventory', summary['missing_products'], stock['inventory_class'].eq('No inventory record').sum())
    check('Zero stock', summary['zero_stock_products'], stock['inventory_class'].eq('Zero stock').sum())
    check('Positive stock population', summary['positive_stock_products'], stock['inventory_class'].isin(['A', 'B', 'C', 'Zero standard cost']).sum())
    check('ABC eligibility', eligible.sum(), stock['inventory_class'].isin(['A', 'B', 'C']).sum())
    check('Unassigned inventory class', 0, stock['inventory_class'].isna().sum())
    check('Recorded quantity', summary['recorded_stock_quantity'], stock['stock_quantity'].sum())
    check('Inventory value', summary['estimated_inventory_value'], stock['estimated_inventory_value'].sum(), 0.0001)
    check('Below safety stock', summary['below_safety_products'], stock['below_safety_stock'].sum())
    check('Below reorder point', summary['below_reorder_products'], stock['below_reorder_point'].sum())
    check('Historical purchase value', spend['ordered_line_value'].sum(), stock['historical_purchase_value'].sum(), 0.0001)
    check('Purchased products', len(spend), stock['has_completed_purchase'].sum())
    for name, table in [('Class', classes), ('Category', categories), ('Comparison', comparison), ('Purchase class', purchase_summary)]:
        check(name + ' product count', len(stock), table['product_count'].sum())
        check(name + ' inventory value', stock['estimated_inventory_value'].sum(), table['estimated_inventory_value'].sum(), 0.0001)
        check(name + ' historical purchase value', stock['historical_purchase_value'].sum(), table['historical_purchase_value'].sum(), 0.0001)
    for prefix, value in [('inventory', 'estimated_inventory_value'), ('purchase', 'historical_purchase_value')]:
        ranked = stock[stock[prefix + '_class'].isin(['A', 'B', 'C'])]
        if not ranked.empty:
            total = ranked[value].sum()
            check(prefix + ' A reaches threshold', 1, int(ranked.loc[ranked[prefix + '_class'].eq('A'), value].sum() / total >= A_LIMIT / 100 - 1e-10))
            check(prefix + ' A+B reaches threshold', 1, int(ranked.loc[ranked[prefix + '_class'].isin(['A', 'B']), value].sum() / total >= B_LIMIT / 100 - 1e-10))
            check(prefix + ' equal values share class', 0, (ranked.groupby(value)[prefix + '_class'].nunique() > 1).sum())
    validation = pd.DataFrame(checks, columns=['check', 'expected', 'actual', 'difference', 'status'])
    validation.to_csv(TABLES / '13_abc_validation.csv', index=False, encoding='utf-8-sig')
    if not validation['status'].eq('PASS').all():
        raise ValueError('ABC validation failed. See 13_abc_validation.csv.')
    outputs = {'product_abc': stock, 'abc_summary': classes, 'abc_by_category': categories,
               'abc_purchase_comparison': comparison, 'purchase_abc_summary': purchase_summary, 'abc_stock_review': review}
    for name, table in outputs.items():
        table.to_csv(TABLES / f'13_{name}.csv', index=False, encoding='utf-8-sig', float_format='%.4f')
    print(classes[['inventory_class', 'product_count', 'estimated_inventory_value', 'inventory_value_share_pct']].to_string(index=False))
    print(f"ABC validation: {len(validation)} of {len(validation)} PASS")
    print(f'Reports saved to {TABLES}')


if __name__ == '__main__':
    main()
