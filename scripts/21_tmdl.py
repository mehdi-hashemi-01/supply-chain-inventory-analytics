"""Write portable TMDL definitions and model recovery files."""
from pathlib import Path
import base64
import json
import re
import uuid


def tag(*parts):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'SupplyChain/' + '/'.join(parts)))


def quote(name):
    if re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*', name):
        return name
    return "'" + name.replace("'", "''") + "'"


def table_definition(table):
    name = table['name']
    lines = ['table ' + quote(name), '\tlineageTag: ' + tag(name)]
    for measure in table['measures']:
        lines.extend(['', '\tmeasure ' + quote(measure['name']) + ' = ' + measure['expression'],
                      '\t\tformatString: ' + measure['formatString'],
                      '\t\tlineageTag: ' + tag(name, 'Measure', measure['name'])])
    for col in table['columns']:
        lines.extend(['', '\tcolumn ' + quote(col['name']), '\t\tdataType: ' + col['dataType'],
                      '\t\tlineageTag: ' + tag(name, 'Column', col['name']),
                      '\t\tsummarizeBy: ' + col['summarizeBy'], '\t\tsourceColumn: ' + col['sourceColumn']])
    part = table['partitions'][0]
    lines.extend(['', '\tpartition ' + quote(part['name']) + ' = m', '\t\tmode: import', '\t\tsource ='])
    expr = '\n'.join(part['source']['expression']).replace('" & "', '" &\n        "')
    lines.extend('\t\t\t\t' + line for line in expr.splitlines())
    lines.extend(['', '\tannotation PBI_ResultType = Table', ''])
    return '\n'.join(lines)


def write_tmdl(model, out):
    out = Path(out)
    tables = model['model']['tables']
    definition = out / 'SupplyChain.SemanticModel' / 'definition'
    table_dir = definition / 'tables'
    table_dir.mkdir(parents=True, exist_ok=True)
    (definition / 'database.tmdl').write_text('database\n\tcompatibilityLevel: 1604\n', encoding='utf-8')
    lines = ['model Model', '\tculture: en-US', '\tdefaultPowerBIDataSourceVersion: powerBI_V3',
             '\tsourceQueryCulture: en-US', '\tdataAccessOptions', '\t\tlegacyRedirects', '\t\treturnErrorValuesAsNull',
             '', 'annotation PBI_QueryOrder = ' + json.dumps([t['name'] for t in tables]),
             '', 'annotation __PBI_TimeIntelligenceEnabled = 0', '']
    lines.extend('ref table ' + quote(t['name']) for t in tables)
    (definition / 'model.tmdl').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    recovery = out / 'Recovery'
    (recovery / 'CSV').mkdir(parents=True, exist_ok=True)
    script = ['createOrReplace', '']
    for table in tables:
        body = table_definition(table)
        (table_dir / (table['name'] + '.tmdl')).write_text(body, encoding='utf-8')
        script.extend('\t' + line if line else '' for line in body.splitlines())
        script.append('')
        expr = table['partitions'][0]['source']['expression'][1]
        payload = re.search(r'Binary.FromText\((.*), BinaryEncoding.Base64\)', expr).group(1)
        raw = base64.b64decode(''.join(re.findall(r'"([^"]*)"', payload)))
        (recovery / 'CSV' / (table['name'] + '.csv')).write_bytes(raw)
    (recovery / 'RestoreModel.tmdl').write_text('\n'.join(script) + '\n', encoding='utf-8')
    props = {'$schema': 'https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json', 'version': '4.2', 'settings': {}}
    (definition.parent / 'definition.pbism').write_text(json.dumps(props, indent=2)+'\n', encoding='utf-8')
