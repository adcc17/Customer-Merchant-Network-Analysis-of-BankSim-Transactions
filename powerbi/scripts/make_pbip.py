"""Power BI project (PBIP) of the dashboard: powerbi/pbip/BankSim.pbip.

The PBIP is the text form of the dashboard: the report (pages, visuals, formatting) in BankSim.Report/ and the
semantic model (tables, Power Query, relationships, measures) in BankSim.SemanticModel/ as TMDL. Open BankSim.pbip in
Power BI Desktop, set the parameter ProjectFolder to the repository folder and refresh.

What this script does:
  1. (only with --from-pbix FILE) imports the report definition from a .pbix saved in the enhanced report format (PBIR),
     removes one leftover visual filter on a table that is not in the model, and names the pages RQ1 / RQ2 / RQ3 /
     Validation;
  2. writes the semantic model from the dashboard CSVs (column names and types) and the measure files in
     powerbi/measures/ (the same files you paste into TMDL view when you build the report by hand);
  3. copies the current images of powerbi/assets/ into the report, so the PBIP always shows the latest backgrounds;
  4. checks that every table, column and measure used by a visual exists in the model.

Run from the repository root after the asset scripts:  python powerbi/scripts/make_pbip.py
"""
import argparse
import json
import re
import shutil
import uuid
import zipfile
from pathlib import Path

import pandas as pd

from paths import ASSETS, MEASURES, PBI_DATA, ROOT, TABLES

PBIP = ROOT / 'powerbi' / 'pbip'
NAME = 'BankSim'
REPORT, MODEL = PBIP / f'{NAME}.Report', PBIP / f'{NAME}.SemanticModel'
TAB = '\t'

# ---------- the model: tables used by the four pages ----------
# folder of the CSV, relative to the repository root
TABLES_SPEC = {
    'dataset_summary': 'outputs/tables',
    'rq1_merchant_concentration': 'outputs/tables',
    'rq1_customer_concentration': 'outputs/tables',
    'rq1_category_dash': 'powerbi/data',
    'rq2_cards_dash': 'powerbi/data',
    'rq2_who_dash': 'powerbi/data',
    'rq2_groups_dash': 'powerbi/data',
    'rq3_cards_dash': 'powerbi/data',
    'rq3_dotplot': 'powerbi/data',
    'rq3_matrix_dash': 'powerbi/data',
    'rq3_tiestrength_dash': 'powerbi/data',
    'val_clean_dash': 'powerbi/data',
    'val_perm_dash': 'powerbi/data',
}
TYPE_OVERRIDE = {('val_perm_dash', 'gap_label'): 'string',       # category axis, sorted by gap_order
                 ('rq2_who_dash', 'rank_label'): 'string'}         # '1' ... '10', '–'
FORMATS = {
    ('rq1_merchant_concentration', 'fraud_rate'): '0.0%', ('rq1_merchant_concentration', 'tx'): '#,0',
    ('rq1_customer_concentration', 'pct_customers'): '0%',
    ('rq2_who_dash', 'fraud_rate'): '0.0%', ('rq2_who_dash', 'tie_strength'): '0.0', ('rq2_who_dash', 'bridge_score'): '0.00',
    ('rq2_groups_dash', 'fraud_rate'): '0.0%',
    ('rq3_dotplot', 'fraud_rate'): '0.0%', ('rq3_dotplot', 'tx'): '#,0', ('rq3_dotplot', 'fraud'): '#,0',
    ('rq3_tiestrength_dash', 'fraud_rate'): '0.0%', ('rq3_tiestrength_dash', 'w_degree'): '0.0',
    ('val_clean_dash', 'share'): '0%',
}
SORT_BY = {
    ('rq1_category_dash', 'category_label'): 'sort_order',
    ('rq2_who_dash', 'rank_label'): 'row_order',
    ('rq2_groups_dash', 'group'): 'group_order',
    ('rq3_dotplot', 'cluster_nonfraud'): 'cluster_order',
    ('rq3_matrix_dash', 'category_label'): 'category_order',
    ('rq3_matrix_dash', 'cluster_label'): 'cluster_order',
    ('rq3_tiestrength_dash', 'community'): 'community_order',
    ('val_clean_dash', 'version'): 'version_order',
    ('val_clean_dash', 'series'): 'series_order',
    ('val_perm_dash', 'gap_label'): 'gap_order',
}
# Clicking a category row of the RQ1 table filters the Pareto chart (one direction). The merchant table carries the
# raw codes (es_health); Power Query turns them into the names used by the category table (Health).
RELATIONSHIPS = [('rq1_merchant_concentration', 'category', 'rq1_category_dash', 'Category Name')]
MEASURE_FILES = ['rq1_measures.tmdl', 'rq2_measures.tmdl', 'rq3_measures.tmdl', 'validation_measures.tmdl']
PAGE_NAMES = ['RQ1', 'RQ2', 'RQ3', 'Validation']
PARAM = 'ProjectFolder'
PARAM_DEFAULT = 'C:\\path\\to\\banksim-fraud-network\\'

M_TYPE = {'int64': 'Int64.Type', 'double': 'type number', 'string': 'type text', 'boolean': 'type logical'}


def tag(*parts):
    """Stable lineage tag, so that regenerating the model gives the same files."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, 'banksim-pbip/' + '/'.join(parts)))


def q(name):
    """TMDL object name, quoted when needed."""
    return name if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]*', name) else "'" + name.replace("'", "''") + "'"


def column_types(table, path):
    df = pd.read_csv(path, encoding='utf-8-sig')
    out = {}
    for c in df.columns:
        s = df[c]
        if (table, c) in TYPE_OVERRIDE:
            t = TYPE_OVERRIDE[(table, c)]
        elif s.dtype == bool:
            t = 'boolean'
        elif pd.api.types.is_integer_dtype(s):
            t = 'int64'
        elif pd.api.types.is_float_dtype(s) and s.notna().any():
            t = 'double'
        else:
            t = 'string'
        out[c] = t
    return out


def category_names():
    cat = pd.read_csv(PBI_DATA / 'rq1_category_dash.csv', encoding='utf-8-sig')
    return {r.category: r.category_label.rsplit(' (', 1)[0] for r in cat.itertuples()}


def measure_blocks():
    """{table: [lines]} from the measure files (the 'ref table' blocks, one tab less)."""
    blocks = {}
    for fn in MEASURE_FILES:
        cur = None
        for line in (MEASURES / fn).read_text(encoding='utf-8').replace('\r\n', '\n').split('\n'):
            m = re.match(r'^\tref table (.+)$', line)
            if m:
                cur = m.group(1).strip().strip("'")
                blocks.setdefault(cur, [])
                continue
            if cur is None or line.strip() == 'createOrReplace':
                continue
            blocks[cur].append(line[1:] if line.startswith(TAB) else line)
    return blocks


def object_blocks(lines, table):
    """Split the lines of one table into measure / calculated-column objects and add lineage tags."""
    objs, cur = [], []
    for line in lines:
        if re.match(r'^\t(///|measure |column )', line) and cur and not cur[-1].startswith('\t///'):
            objs.append(cur); cur = []
        if line.strip() or cur:
            cur.append(line)
    if cur:
        objs.append(cur)
    out = []
    for o in objs:
        while o and not o[-1].strip():
            o.pop()
        head = next(l for l in o if re.match(r'^\t(measure|column) ', l))
        kind, name = re.match(r"^\t(measure|column) ('(?:[^']|'')+'|\S+)", head).groups()
        name = name.strip("'").replace("''", "'")
        o = o + [f'\t\tlineageTag: {tag(table, kind, name)}']
        if kind == 'column':
            o += ['\t\tdataType: string', '\t\tsummarizeBy: none', '', '\t\tannotation SummarizationSetBy = Automatic']
        out.append((kind, name, o))
    return out


def m_query(table, folder, types):
    rel = folder.replace('/', '\\') + '\\' + table + '.csv'
    cols = ', '.join(f'{{"{c}", {M_TYPE[t]}}}' for c, t in types.items())
    steps = [f'Source = Csv.Document(File.Contents({PARAM} & "{rel}"), [Delimiter = ",", Columns = {len(types)}, '
             f'Encoding = 65001, QuoteStyle = QuoteStyle.Csv])',
             '#"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars = true])',
             f'#"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers", {{{cols}}}, "en-US")']
    last = '#"Changed Type"'
    if table == 'rq1_merchant_concentration':
        rec = ', '.join(f'{k} = "{v}"' for k, v in category_names().items())
        steps.append(f'CategoryNames = [{rec}]')
        steps.append('#"Category names" = Table.TransformColumns(#"Changed Type", '
                     '{{"category", each Record.FieldOrDefault(CategoryNames, _, _), type text}})')
        last = '#"Category names"'
    body = ',\n'.join(f'{TAB * 4}    {s}' for s in steps)
    return f'{TAB * 4}let\n{body}\n{TAB * 4}in\n{TAB * 4}    {last}'


def write_model():
    defn = MODEL / 'definition'
    if defn.exists():
        shutil.rmtree(defn)
    (defn / 'tables').mkdir(parents=True)
    blocks = measure_blocks()
    assert set(blocks) <= set(TABLES_SPEC), set(blocks) - set(TABLES_SPEC)
    names = {}
    for table, folder in TABLES_SPEC.items():
        types = column_types(table, ROOT / folder / f'{table}.csv')
        objs = object_blocks(blocks.get(table, []), table)
        names[table] = set(types) | {n for _, n, _ in objs}
        L = [f'table {q(table)}', f'\tlineageTag: {tag(table)}', '']
        for kind, name, o in objs:
            L += o + ['']
        for c, t in types.items():
            L += [f'\tcolumn {q(c)}', f'\t\tdataType: {t}']
            if (table, c) in FORMATS:
                L.append(f'\t\tformatString: {FORMATS[(table, c)]}')
            elif t == 'int64':
                L.append('\t\tformatString: 0')
            L += [f'\t\tlineageTag: {tag(table, "column", c)}', '\t\tsummarizeBy: none', f'\t\tsourceColumn: {c}']
            if (table, c) in SORT_BY:
                L.append(f'\t\tsortByColumn: {q(SORT_BY[(table, c)])}')
            L += ['', '\t\tannotation SummarizationSetBy = Automatic', '']
        L += [f'\tpartition {q(table)} = m', '\t\tmode: import', '\t\tsource =', m_query(table, folder, types), '',
              '\tannotation PBI_ResultType = Table', '']
        (defn / 'tables' / f'{table}.tmdl').write_text('\n'.join(L), encoding='utf-8', newline='\n')
    rel = []
    for ft, fc, tt, tc in RELATIONSHIPS:
        assert fc in names[ft] and tc in names[tt], (ft, fc, tt, tc)
        rel += [f'relationship {tag("rel", ft, fc, tt, tc)}', f'\tfromColumn: {q(ft)}.{q(fc)}',
                f'\ttoColumn: {q(tt)}.{q(tc)}', '']
    (defn / 'relationships.tmdl').write_text('\n'.join(rel), encoding='utf-8', newline='\n')
    (defn / 'expressions.tmdl').write_text(
        f'/// Folder of the cloned repository, ending with a backslash, e.g. C:\\Users\\me\\banksim-fraud-network\\\n'
        f'expression {PARAM} = "{PARAM_DEFAULT}" meta [IsParameterQuery = true, Type = "Text", IsParameterQueryRequired = true]\n'
        f'\tlineageTag: {tag("param", PARAM)}\n\n\tannotation PBI_ResultType = Text\n', encoding='utf-8', newline='\n')
    order = json.dumps([PARAM] + list(TABLES_SPEC))
    (defn / 'model.tmdl').write_text('\n'.join(
        ['model Model', '\tculture: en-US', '\tdefaultPowerBIDataSourceVersion: powerBI_V3',
         '\tsourceQueryCulture: en-US', '\tdataAccessOptions', '\t\tlegacyRedirects', '\t\treturnErrorValuesAsNull', '',
         f'annotation PBI_QueryOrder = {order}', '', 'annotation __PBI_TimeIntelligenceEnabled = 0', '']
        + [f'ref table {q(t)}' for t in TABLES_SPEC] + ['']), encoding='utf-8', newline='\n')
    (defn / 'database.tmdl').write_text('database\n\tcompatibilityLevel: 1567\n', encoding='utf-8', newline='\n')
    (MODEL / 'definition.pbism').write_text(json.dumps({
        '$schema': 'https://developer.microsoft.com/json-schemas/fabric/item/semanticModel/definitionProperties/1.0.0/schema.json',
        'version': '4.0', 'settings': {}}, indent=2) + '\n', encoding='utf-8', newline='\n')
    platform(MODEL, 'SemanticModel')
    return names


def platform(folder, kind):
    (folder / '.platform').write_text(json.dumps({
        '$schema': 'https://developer.microsoft.com/json-schemas/fabric/gitIntegration/platformProperties/2.0.0/schema.json',
        'metadata': {'type': kind, 'displayName': NAME},
        'config': {'version': '2.0', 'logicalId': tag('platform', kind)}}, indent=2) + '\n', encoding='utf-8', newline='\n')


def import_report(pbix):
    """Copy Report/definition and Report/StaticResources out of a PBIR-format .pbix."""
    if REPORT.exists():
        shutil.rmtree(REPORT)
    with zipfile.ZipFile(pbix) as z:
        for n in z.namelist():
            if n.startswith(('Report/definition/', 'Report/StaticResources/')):
                dest = REPORT / n[len('Report/'):]
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(z.read(n))
    rd = lambda p: json.loads(p.read_text(encoding='utf-8-sig'))
    wr = lambda p, o: p.write_text(json.dumps(o, indent=2, ensure_ascii=False) + '\n', encoding='utf-8', newline='\n')
    pages_dir = REPORT / 'definition' / 'pages'
    meta = rd(pages_dir / 'pages.json')
    assert len(meta['pageOrder']) == len(PAGE_NAMES)
    for pid, name in zip(meta['pageOrder'], PAGE_NAMES):
        p = rd(pages_dir / pid / 'page.json'); p['displayName'] = name; wr(pages_dir / pid / 'page.json', p)
    meta['activePageName'] = meta['pageOrder'][0]; wr(pages_dir / 'pages.json', meta)
    # leftover visual-level filter on a table ('nodes') that the model of the dashboard does not contain
    for f in pages_dir.glob('*/visuals/*/visual.json'):
        v = rd(f)
        flt = v.get('filterConfig', {}).get('filters', [])
        keep = [x for x in flt if 'nodes' not in json.dumps(x.get('field', {}))]
        if len(keep) != len(flt):
            v['filterConfig']['filters'] = keep
            if not keep:
                del v['filterConfig']
            wr(f, v)


def write_report_shell():
    (REPORT / 'definition.pbir').write_text(json.dumps({
        '$schema': 'https://developer.microsoft.com/json-schemas/fabric/item/report/definitionProperties/2.0.0/schema.json',
        'version': '4.0', 'datasetReference': {'byPath': {'path': f'../{NAME}.SemanticModel'}}}, indent=2) + '\n',
        encoding='utf-8', newline='\n')
    platform(REPORT, 'Report')
    (PBIP / f'{NAME}.pbip').write_text(json.dumps({
        '$schema': 'https://developer.microsoft.com/json-schemas/fabric/pbip/pbipProperties/1.0.0/schema.json',
        'version': '1.0', 'artifacts': [{'report': {'path': f'{NAME}.Report'}}],
        'settings': {'enableAutoRecovery': True}}, indent=2) + '\n', encoding='utf-8', newline='\n')


def sync_images():
    """Registered images in the report get a numeric suffix (bg_rq1123....png); refresh them from powerbi/assets."""
    res = REPORT / 'StaticResources' / 'RegisteredResources'
    n = 0
    stems = [p.stem for p in ASSETS.glob('*.png')]
    for f in res.glob('*.png'):
        # longest asset name that the registered name starts with, followed only by digits
        match = [s for s in stems if f.stem.startswith(s) and f.stem[len(s):].isdigit()]
        assert match, f.name
        shutil.copyfile(ASSETS / f'{max(match, key=len)}.png', f); n += 1
    return n


def check_data():
    """Sort-by columns must be one-to-one with their labels, and every merchant category must reach the category table."""
    for (t, c), s in SORT_BY.items():
        df = pd.read_csv(ROOT / TABLES_SPEC[t] / f'{t}.csv', encoding='utf-8-sig')
        assert (df.groupby(c)[s].nunique() == 1).all() and (df.groupby(s)[c].nunique() == 1).all(), (t, c, s)
    mer = pd.read_csv(TABLES / 'rq1_merchant_concentration.csv', encoding='utf-8-sig')
    names = category_names()
    assert set(mer.category) <= set(names) and len(set(names.values())) == len(names)


def check_fields(names):
    used = set()
    def walk(o):
        if isinstance(o, dict):
            for k in ('Column', 'Measure'):
                if k in o and isinstance(o[k], dict) and 'Property' in o[k]:
                    ent = o[k].get('Expression', {}).get('SourceRef', {}).get('Entity')
                    if ent:
                        used.add((ent, o[k]['Property']))
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
    for f in (REPORT / 'definition' / 'pages').glob('*/visuals/*/visual.json'):
        walk(json.loads(f.read_text(encoding='utf-8-sig')))
    missing = sorted((t, c) for t, c in used if t not in names or c not in names[t])
    assert not missing, f'visual fields not in the model: {missing}'
    return len(used)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--from-pbix', type=Path, help='import the report definition from this PBIR-format .pbix')
    a = ap.parse_args()
    if a.from_pbix:
        import_report(a.from_pbix)
    assert (REPORT / 'definition').exists(), 'no report definition: run once with --from-pbix'
    check_data()
    write_report_shell()
    names = write_model()
    n_img = sync_images()
    n_fields = check_fields(names)
    print(f'{PBIP / (NAME + ".pbip")}: {len(names)} tables, {sum(len(v) for v in names.values())} columns + measures, '
          f'{len(RELATIONSHIPS)} relationship, {n_img} images synced, {n_fields} visual fields checked')
