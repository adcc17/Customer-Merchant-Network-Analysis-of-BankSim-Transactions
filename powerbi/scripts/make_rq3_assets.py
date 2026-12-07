"""Dashboard assets for page 3 (RQ3: communities and fraud).

Layout (1280 x 1423):
    [ 4 KPI cards (big value = Power BI card; sub-text in the background) ]
    [ A. Network image coloured by community ][ B. Dot plot of fraud rate by merchant and community ]
    [ D. Matrix: category x community (60%)  ][ E. Tie strength by community (40%)                 ]

Outputs (powerbi/data): rq3_cards_dash.csv, rq3_dotplot.csv, rq3_matrix_dash.csv, rq3_tiestrength_dash.csv;
        also rq3_coef_plot.csv, rq3_cluster_profile.csv, rq3_cluster_category.csv (reference tables, not on the page)
        (powerbi/assets): img_rq3_network.png, bg_rq3.png, preview_rq3.png
        (powerbi/measures): rq3_measures.tmdl

Every number on the page is read from the project CSVs; every sentence that states a
result is checked with an assert before it is drawn.
Run from the repository root:  python powerbi/scripts/make_rq3_assets.py
"""
import math
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw
from scipy import stats as sps

from make_rq1_assets import C, CATEGORY_LABELS, S, font, panel, sc, text, wrap
from network_layout import h0_layout, nonfraud_graph, rq1_layout
from paths import ASSETS, MEASURES, PBI_DATA, TABLES

CLUSTER_COLORS = {'Low': '#98A2B3', 'Mild': '#C4B5FD', 'High-A': '#8B5CF6', 'High-B': '#3B0764',
                  'Not in backbone': '#D0D5DD'}
TESTED = ['Low', 'Mild', 'High-A', 'High-B']
# the column of the 6 merchants outside the network moved right and the x axis shortened (was 5.5 and 0.5-6.0),
# so the four tested columns are wider apart. The divider is not half-way: the High-B median label needs room on its right.
X_POS = {'Low': 1, 'Mild': 2, 'High-A': 3, 'High-B': 4, 'Not in backbone': 5.1}
X_MIN, X_MAX, JITTER, TIE_TOL = 0.5, 5.45, 0.25, 0.03
DIV_XV = 4.7
SHOW = {'Not in backbone': 'Not in the|network'}   # key kept in the CSV and the DAX colour measure; display text only

def pct(v):
    return f'{v:.2%}' if 0 < v < 0.01 else f'{v:.1%}'

# =============================================================== data
nodes = pd.read_csv(TABLES / 'nodes.csv', encoding='utf-8-sig')
summary = pd.read_csv(TABLES / 'cluster_summary.csv', encoding='utf-8-sig')
coef4 = pd.read_csv(TABLES / 'rq3_coefficients.csv', encoding='utf-8-sig').set_index('term')
coef3 = pd.read_csv(TABLES / 'rq3_three_group.csv', encoding='utf-8-sig').set_index('term')
tests = pd.read_csv(TABLES / 'rq3_tests.csv', encoding='utf-8-sig').set_index('test')
valid = pd.read_csv(TABLES / 'cluster_validation.csv', encoding='utf-8-sig').iloc[0]
ccat = pd.read_csv(TABLES / 'cluster_category.csv', encoding='utf-8-sig')
rob = pd.read_csv(TABLES / 'rq3_robustness.csv', encoding='utf-8-sig')
gsz = pd.read_csv(TABLES / 'rq3_group_size.csv', encoding='utf-8-sig').set_index('cluster')
H0 = nonfraud_graph()
# checks written by the notebook cell rq6f_
STRATA = pd.read_csv(TABLES / 'rq3_strata_permutation.csv', encoding='utf-8-sig')
TWC = pd.read_csv(TABLES / 'rq3_tie_within_community.csv', encoding='utf-8-sig')
MCEN = pd.read_csv(TABLES / 'rq2_merchant_centrality.csv', encoding='utf-8-sig').set_index('merchant')

# --- 3.1 dot plot table with deterministic jitter
def jitter(g):
    """Sort by fraud_rate; merchants whose rates lie within TIE_TOL of the first in a run share a run,
    and each run is spread evenly over [-JITTER, +JITTER]. No random numbers."""
    g = g.sort_values(['fraud_rate', 'merchant']).copy()
    off, run = [], []
    for v in g.fraud_rate:
        if run and v - run[0] > TIE_TOL:
            off += list(np.linspace(-JITTER, JITTER, len(run)) if len(run) > 1 else [0.0]); run = []
        run.append(v)
    off += list(np.linspace(-JITTER, JITTER, len(run)) if len(run) > 1 else [0.0])
    g['x_jitter'] = g.cluster_nonfraud.map(X_POS) + np.array(off)
    return g

dot = (nodes.assign(category=nodes.category.map(CATEGORY_LABELS))
            [['merchant', 'category', 'cluster_nonfraud', 'cluster_order', 'fraud_rate', 'fraud', 'tx']])
dot = pd.concat([jitter(g) for _, g in dot.groupby('cluster_nonfraud')]).sort_values(['cluster_order', 'x_jitter'])
dot['tested'] = dot.cluster_nonfraud.isin(TESTED)
assert len(dot) == 50 and dot.category.notna().all()
assert dot.cluster_nonfraud.value_counts()[TESTED + ['Not in backbone']].tolist() == [17, 9, 9, 9, 6]
assert dot.tested.sum() == 44
assert ((dot.x_jitter - dot.cluster_nonfraud.map(X_POS)).abs() <= JITTER + 1e-9).all()
dot.to_csv(PBI_DATA / 'rq3_dotplot.csv', index=False, encoding='utf-8-sig')

# --- 3.2 coefficient plot table (copied from the notebook outputs, not refitted)
def p_label(p):
    return 'p < 0.001' if p < 0.001 else f'p = {p:.3f}'
rows = [(t, '4 clusters', coef4.loc[t]) for t in ['Mild', 'High-A', 'High-B']] + [('High (pooled)', '3 groups', coef3.loc['High'])]
coef_plot = pd.DataFrame([dict(term=t, model=m, coef=r.coef, ci_low=r.ci_low, ci_high=r.ci_high,
                               coef_pts=100 * r.coef, ci_low_pts=100 * r.ci_low, ci_high_pts=100 * r.ci_high,
                               p=r.p, p_label=p_label(r.p), sort_order=i + 1) for i, (t, m, r) in enumerate(rows)])
assert np.allclose(coef_plot.coef_pts, [4.0, 26.3, 31.2, 28.7], atol=0.1), coef_plot.coef_pts.tolist()
coef_plot.to_csv(PBI_DATA / 'rq3_coef_plot.csv', index=False, encoding='utf-8-sig')
CP = coef_plot.set_index('term')

# --- 3.3 cluster profile
profile = summary[['cluster', 'cluster_order', 'n_merchants', 'median_fraud_rate', 'pooled_fraud_rate']]
profile.to_csv(PBI_DATA / 'rq3_cluster_profile.csv', index=False, encoding='utf-8-sig')
PR = profile.set_index('cluster')

# --- 3.4 cluster x category (clean copy with a row order for the matrix)
assert set(ccat.category) <= set(CATEGORY_LABELS.values()) and 'Hyper' in set(ccat.category)
cat_tot = ccat.groupby('category').n_merchants.sum()
cat_order = cat_tot.reset_index().sort_values(['n_merchants', 'category'], ascending=[False, True])
cat_order['category_order'] = range(1, len(cat_order) + 1)
mat = ccat.merge(cat_order[['category', 'category_order']], on='category')
# the only shading on the matrix = cells of categories found in the Low community and no other tested community
# (the claim of the footnote). Counts are written in the cells; a count gradient said nothing the numbers do not say.
_tested_sets = mat[mat.cluster.isin(['Low', 'Mild', 'High-A', 'High-B'])].groupby('category').cluster.agg(set)
LOW_ONLY_CATS = sorted(_tested_sets.index[_tested_sets.map(lambda x: x == {'Low'})])
assert LOW_ONLY_CATS == ['Contents', 'Food', 'Tech', 'Transportation'], LOW_ONLY_CATS
mat['low_only'] = ((mat.cluster == 'Low') & mat.category.isin(LOW_ONLY_CATS)).astype(int)
assert mat.low_only.sum() == 4 and mat[mat.low_only == 1].n_merchants.sum() == 8
mat.to_csv(PBI_DATA / 'rq3_cluster_category.csv', index=False, encoding='utf-8-sig')   # no longer used by the page (kept)

# matrix of the page: tested communities only (no "Not in backbone" column, so no Leisure row), labels with totals,
# rows ordered from categories found only in Low to categories found only in later communities
_tm = ccat[ccat.cluster.isin(['Low', 'Mild', 'High-A', 'High-B'])].copy()
_ci = {c: i for i, c in enumerate(['Low', 'Mild', 'High-A', 'High-B'])}
_ord = pd.DataFrame({'first': _tm.groupby('category').cluster.agg(lambda x: min(_ci[v] for v in x)),
                     'ncomm': _tm.groupby('category').cluster.nunique(),
                     'tot': _tm.groupby('category').n_merchants.sum()}).reset_index()
_ord = _ord.sort_values(['first', 'ncomm', 'tot', 'category'], ascending=[True, True, False, True]).reset_index(drop=True)
_ord['category_order'] = range(1, len(_ord) + 1)
_ord['category_label'] = _ord.category + ' (' + _ord.tot.astype(str) + ')'
_n_c = _tm.groupby('cluster').n_merchants.sum()
matrix_dash = _tm.merge(_ord[['category', 'category_order', 'category_label']], on='category')
matrix_dash['cluster_order'] = matrix_dash.cluster.map(lambda c: _ci[c] + 1)
matrix_dash['cluster_label'] = matrix_dash.cluster.map(lambda c: f'{c} ({_n_c[c]})')
matrix_dash = matrix_dash[['cluster', 'cluster_order', 'cluster_label', 'category', 'category_order', 'category_label',
                           'n_merchants']].sort_values(['category_order', 'cluster_order']).reset_index(drop=True)
assert len(_ord) == 14 and matrix_dash.n_merchants.sum() == 44 and matrix_dash.n_merchants.max() == 3
assert _n_c.tolist() == [9, 9, 9, 17] or sorted(_n_c.tolist()) == [9, 9, 9, 17]
assert _ord.category.tolist()[:4] == ['Tech', 'Contents', 'Transportation', 'Food']      # Low-only categories on top
matrix_dash.to_csv(PBI_DATA / 'rq3_matrix_dash.csv', index=False, encoding='utf-8-sig')
MATRIX_FILL = {1: '#CDD2DD', 2: '#8E96A8', 3: '#344054'}                                 # more merchants = darker

# =============================================================== claims (asserted)
med = PR.median_fraud_rate
assert med['Low'] < med['Mild'] < med['High-A'] < med['High-B']
top_share = {c: g.fraud.max() / g.fraud.sum() for c, g in nodes.groupby('cluster_nonfraud')}
assert top_share['High-A'] > 0.5 and top_share['High-B'] > 0.5
# "wide spread" holds for the High communities only (Low: almost every merchant is at 0%)
spread = nodes.groupby('cluster_nonfraud').fraud_rate.agg(lambda x: x.max() - x.min())
low_iqr = nodes[nodes.cluster_nonfraud == 'Low'].fraud_rate.quantile([.25, .75]).diff().iloc[-1]
assert spread['High-A'] > 0.5 and spread['High-B'] > 0.5 and low_iqr == 0
lo_pts, hi_pts = CP.coef_pts['High-A'], CP.coef_pts['High-B']
assert 26 <= lo_pts <= 32 and 26 <= hi_pts <= 32
RANGE_TXT = f'{round(lo_pts)}–{round(hi_pts)}'
assert CP.ci_low['Mild'] < 0 < CP.ci_high['Mild']
assert max(tests.p['Freedman-Lane permutation'], tests.p['3-group: Freedman-Lane permutation']) < 0.001
P_PERM = 'p < 0.001 (10,000 permutations)'
# network caption
deg = dict(H0.degree())
pendant_mild = [m for m in H0 if nodes.set_index('merchant').cluster_nonfraud[m] == 'Mild' and deg[m] == 1]
assert pendant_mild == ['M732195782'], pendant_mild
PENDANT_FR = nodes.set_index('merchant').fraud_rate['M732195782']
cl = nodes.set_index('merchant').cluster_nonfraud
e_between = sum(1 for u, v in H0.edges() if {cl[u], cl[v]} == {'High-A', 'High-B'})
e_within = {c: sum(1 for u, v in H0.edges() if cl[u] == cl[v] == c) for c in ['High-A', 'High-B']}
assert e_between >= min(e_within.values())
assert len({cl[m] for m in H0}) == 4
# ---- matrix claims ("mix categories", not "cut across"; Food also sits only in Low)
t = ccat[ccat.cluster.isin(TESTED)]
n_comm = t.groupby('category').cluster.nunique()
N_CAT, N_MULTI = len(n_comm), int((n_comm >= 2).sum())
M_MULTI = int(t[t.category.isin(n_comm[n_comm >= 2].index)].n_merchants.sum())
assert (N_CAT, N_MULTI, M_MULTI, int(t.n_merchants.sum())) == (14, 7, 33, 44)
only_low = sorted(n_comm.index[(n_comm == 1) & n_comm.index.isin(t[t.cluster == 'Low'].category)])
assert only_low == ['Contents', 'Food', 'Tech', 'Transportation'], only_low
M_ONLY_LOW = int(t[t.category.isin(only_low)].n_merchants.sum())
assert M_ONLY_LOW == 8
several = ['Sports & Toys', 'Wellness & Beauty', 'Health', 'Hotel Services']
assert all(n_comm[c] >= 3 for c in several)       # each named category sits in 3 or 4 communities
# exact counts named in the matrix footnote (Home added)
IN_FOUR, IN_THREE = ['Wellness & Beauty', 'Hotel Services'], ['Sports & Toys', 'Health', 'Home']
assert sorted(n_comm.index[n_comm == 4]) == sorted(IN_FOUR) and sorted(n_comm.index[n_comm == 3]) == sorted(IN_THREE)
ARI_CAT = tests.statistic['ARI cluster vs category']
assert -0.01 < ARI_CAT < 0.01

# ---- claims used in the cards and captions (all asserted; numbers from CSV)
ns = nodes.set_index('merchant')
tested_nodes = ns[ns.cluster_nonfraud.isin(TESTED)]
N_COMM = len(TESTED)
N_PER = [int(PR.n_merchants[c]) for c in TESTED]
assert N_PER == [17, 9, 9, 9] and int(PR.n_merchants['Not in backbone']) == 6
N_OUT = int(PR.n_merchants['Not in backbone'])
# card 2: "Differ" = at least one community differs (Kruskal-Wallis and Freedman-Lane), not every pair
assert tests.p['Kruskal-Wallis raw fraud_rate'] < 0.001 and tests.p['Freedman-Lane permutation'] < 0.001
fr_ = {c: g.fraud_rate.values for c, g in tested_nodes.groupby('cluster_nonfraud')}
P_HIGH_AB = sps.mannwhitneyu(fr_['High-A'], fr_['High-B']).pvalue
assert P_HIGH_AB > 0.05, P_HIGH_AB                       # the two High groups are NOT clearly different
assert coef4.p['Mild'] > 0.05                            # Mild does not differ from Low after controls
def pm(v):
    return '0%' if v == 0 else f'{v:.1%}'
MEDS_TXT = ', '.join(pm(PR.median_fraud_rate[c]) for c in TESTED[:-1]) + f' and {pm(PR.median_fraud_rate[TESTED[-1]])}'
assert MEDS_TXT == '0%, 2.7%, 17.4% and 37.1%', MEDS_TXT
# subtitle of panel B: extra share of variance
DR2 = tests.statistic['Delta R2']
assert round(100 * DR2) == 25
# overlap footnote of panel B
mild_max = tested_nodes[tested_nodes.cluster_nonfraud == 'Mild'].fraud_rate.max()
higha_min = tested_nodes[tested_nodes.cluster_nonfraud == 'High-A'].fraud_rate.min()
low_zero = int((tested_nodes[tested_nodes.cluster_nonfraud == 'Low'].fraud_rate == 0).sum())
assert (round(mild_max * 100), f'{higha_min:.1%}', low_zero, N_PER[0]) == (85, '1.8%', 16, 17)
# pooled rate without the largest merchant (rq3_group_size.csv, notebook RQ3b.3)
def pw(c):
    return gsz.pooled_fraud_rate[c], gsz.pooled_fraud_rate_without_largest[c]
assert [round(100 * x) for x in pw('High-A')] == [33, 15] and [round(100 * x) for x in pw('High-B')] == [35, 27]
# the clean-size control keeps the conclusion (reported in the review, not on the page)
assert rob.set_index('case').p_permutation.iloc[3] < 0.01

# ---- wording of Low and Mild stated with counts of merchants that have any fraud
has_fr = {c: int((g.fraud_rate > 0).sum()) for c, g in tested_nodes.groupby('cluster_nonfraud')}
assert has_fr == {'Low': 1, 'Mild': 6, 'High-A': 9, 'High-B': 9}, has_fr
assert has_fr['High-A'] + has_fr['High-B'] == N_PER[2] + N_PER[3] == 18          # every High merchant has fraud
mild_vals = np.sort(tested_nodes[tested_nodes.cluster_nonfraud == 'Mild'].fraud_rate.values)
low_vals = np.sort(tested_nodes[tested_nodes.cluster_nonfraud == 'Low'].fraud_rate.values)
mild_rest_max = mild_vals[-2]                                                   # highest Mild merchant after the 85% one
assert round(100 * mild_vals[-1]) == 85 and mild_rest_max < 0.11 and math.ceil(100 * mild_rest_max) == 11
assert low_vals[-1] > 0 and low_vals[-2] == 0 and round(100 * low_vals[-1], 1) == 11.3   # the single Low merchant with fraud
assert (mild_vals == 0).sum() == 3 and mild_vals[-1] > low_vals[-1]            # Mild and Low overlap at 0%; Mild reaches higher
_fisher_p = sps.fisher_exact([[has_fr['Mild'], N_PER[1] - has_fr['Mild']], [has_fr['Low'], N_PER[0] - has_fr['Low']]])[1]
assert _fisher_p < 0.01, _fisher_p                                             # Mild has fraud far more often than Low (p 0.002)
assert sps.mannwhitneyu(fr_['Mild'], fr_['Low']).pvalue < 0.01                 # raw rates differ too (p 0.0024)
# the two High groups overlap in rate (dots, not medians)
_A, _B = fr_['High-A'], fr_['High-B']
assert _B.min() >= _A.min() and _B.max() <= _A.max()                           # High-B range lies inside High-A range
assert (int((_A > np.median(_B)).sum()), int((_B < np.median(_A)).sum())) == (2, 2)
# categories: 10 of 14 have 2+ merchants; 7 of them are split; 3 of them (Tech, Contents, Transportation) lie only in Low
_cat_n = t.groupby('category').n_merchants.sum()
N_MULTI2 = int((_cat_n >= 2).sum())
assert N_MULTI2 == 10 and N_MULTI == 7
assert sorted(_cat_n.index[(_cat_n >= 2) & (n_comm == 1)]) == ['Contents', 'Tech', 'Transportation']
assert _cat_n['Food'] == 1                                                      # Food cannot be split, so it is outside the 10

# ---- card 2 (Low vs outside Low), card 3 (Partly), card 4 (tie strength), shuffle sentence, panel E
N_OUTSIDE_LOW = N_PER[1] + N_PER[2] + N_PER[3]
HAS_OUTSIDE_LOW = has_fr['Mild'] + has_fr['High-A'] + has_fr['High-B']
assert (has_fr['Low'], N_PER[0], HAS_OUTSIDE_LOW, N_OUTSIDE_LOW) == (1, 17, 24, 27)
_tw = TWC.set_index('check')
_mix = _tw.loc['category_mixing_vs_random']
assert int(_mix.value) == N_MULTI == 7 and int(_mix.n) == N_MULTI2 == 10
assert _mix.p < 0.05 and float(_mix.detail.split('=')[1].split(';')[0]) > N_MULTI   # fewer mixed than random: "Partly"
N_HIGH_ABOVE, N_HIGH = int(_tw.loc['high_above_all_outside_high', 'value']), int(_tw.loc['high_above_all_outside_high', 'n'])
assert (N_HIGH_ABOVE, N_HIGH) == (15, 18) and int(_tw.loc['high_all_have_fraud', 'value']) == 18
assert _tw.loc['within_community_permutation', 'p'] > 0.05                       # (kept; the sentence "within a community, ties say nothing more about fraud" was removed from card 4)
_mw = TWC[TWC.check == 'mann_whitney_within'].set_index('community').p
assert (_mw > 0.05).all() and sorted(_mw.index) == ['Low', 'Mild']              # "within Low and Mild ... similar ties"
# panel E data: tie strength = weighted degree of RQ2
tie = tested_nodes[['category', 'cluster_nonfraud', 'cluster_order', 'fraud', 'fraud_rate']].copy()
tie['w_degree'] = MCEN.w_degree.reindex(tie.index)
assert tie.w_degree.notna().all() and np.allclose(tie.w_degree, tested_nodes.w_degree)
tie['has_fraud'] = (tie.fraud > 0).astype(int)
_hi = tie.cluster_nonfraud.str.startswith('High')
assert _hi[tie.w_degree.nlargest(10).index].all()                                # the strongest ties are in the High groups
assert (tie.w_degree[_hi] > tie.w_degree[~_hi].max()).sum() == N_HIGH_ABOVE
TIE_MED = tie.groupby('cluster_nonfraud').w_degree.median()
for c in TESTED:
    assert abs(TIE_MED[c] - TWC[(TWC.check == 'median_tie_strength') & (TWC.community == c) & (TWC.has_fraud == -1)].value.iloc[0]) < 1e-9
assert [round(TIE_MED[c], 1) for c in TESTED] == [15.1, 11.1, 39.7, 27.9]
TIE_YMAX, TIE_STEP = 70, 10
assert tie.w_degree.max() <= 0.95 * TIE_YMAX
# shuffle sentence (panel B footnote): community labels shuffled within category / size tertile, 20,000 times each
_st = STRATA[STRATA.strata.isin(['category', 'legit_tx tertile'])]
assert len(_st) == 6 and (_st.n_perm == 20000).all()
SHUF_MAX = (_st.n_ge / _st.n_perm).max()
assert SHUF_MAX < 0.001, SHUF_MAX                                                # "fewer than 1 in 1,000 shuffles"
BIG_TIES = 'By community'       # 'Follows community' is 282.5 px at 24 pt, the card value box 281.5 px

# =============================================================== content & layout
TITLE = 'Communities & Fraud'
SUBTITLE = ('Do communities of merchants detected from shared-customer patterns differ in their fraud levels '
            'and transaction category profiles?')
SOURCE = 'Source: BankSim synthetic data (bs140513_032310.csv)'
CARDS = [  # key, label, accent, big, sub (sub-text is drawn in the background)
    ('communities', 'COMMUNITIES FOUND', 'line', f'{N_COMM}',
     f'Groups of {N_PER[0]}, {N_PER[1]}, {N_PER[2]} and {N_PER[3]} merchants, found from shared customers '
     f'({N_OUT} merchants outside the network)'),
    ('fraud', 'FRAUD BY COMMUNITY', 'blue', 'Differ',
     f'Low: {has_fr["Low"]} of {N_PER[0]} merchants has fraud; outside Low: {HAS_OUTSIDE_LOW} of {N_OUTSIDE_LOW}. '
     'The two High groups overlap.'),
    ('category', 'CATEGORY', 'line', 'Partly',
     f'Tech, Contents, Transportation and Food appear only in Low; {N_MULTI} of the {N_MULTI2} categories with 2+ '
     'merchants appear in more than one community.'),
    ('ties', 'TIE STRENGTH (RQ2)', 'blue', BIG_TIES,
     f'{N_HIGH_ABOVE} of the {N_HIGH} High merchants have stronger ties than any merchant outside High.'),
]

PAGE_W, M, GAP, PAD = 1280, 32, 16, 12
CONTENT_W = PAGE_W - 2 * M
CARD_Y, CARD_H, CARD_GAP = 88, 136, 14                      # CARD_H was 120; cards 2 and 3 now need three lines
CARD_W = (CONTENT_W - CARD_GAP * (len(CARDS) - 1)) / len(CARDS)
ROW3_Y = CARD_Y + CARD_H + GAP
LEFT_W = 540                                                # was 480; frame A wider so the network is larger
RIGHT_X, RIGHT_W = M + LEFT_W + GAP, CONTENT_W - LEFT_W - GAP

NET_SUB = f'Network of {H0.number_of_nodes()} merchants  ·  colour = community'
NET_CAP = ('Positions come from a layout that places strongly linked merchants close together. The communities were '
           'found by Louvain from shared customers only, without any fraud data; group names are given afterwards, '
           'by median fraud rate.')
DOT_SUB = 'Each dot is a merchant; black bar = median.'
DOT_CAP = (f'Communities overlap: one Mild merchant has {mild_max:.0%}, the lowest High-A merchant {higha_min:.1%}, '
           f'and {low_zero} of {N_PER[0]} Low merchants have 0%. The {N_OUT} merchants outside the network belong to no '
           f'community and are not tested. Without its largest merchant, the group fraud rate falls from {pw("High-A")[0]:.0%} '
           f'to {pw("High-A")[1]:.0%} (High-A) and from {pw("High-B")[0]:.0%} to {pw("High-B")[1]:.0%} (High-B). '
           'Shuffling community labels among merchants of the same category or the same size reproduces this separation '
           'in fewer than 1 in 1,000 shuffles (Validation).')
MAT_CAP = (f'Darker = more merchants. {N_MULTI} of the {N_MULTI2} categories with 2+ merchants appear in more than one '
           f'community (Wellness & Beauty and Hotel Services appear in all four; Sports & Toys, Health and Home in three). '
           f'Tech, Contents, Transportation and Food ({M_ONLY_LOW} merchants) lie entirely in the Low community. '
           f'The {N_OUT} merchants outside the network are not shown.')

F_CAP_ITALIC, F_SUBT = font('italic', 8.5), font('regular', 9)

def _lines(txt, fnt, w):
    return wrap(txt, fnt, w)

def head_h(sub_lines, legend=False):
    return (108 if legend else 64) + 14 * (sub_lines - 1)      # legend=True: two rows (community colours, node size)

F_TITLE_P = font('semibold', 12)
DOT_TITLE = 'Communities found without fraud data separate clean merchants from merchants with fraud'
dot_title_n = len(_lines(DOT_TITLE, F_TITLE_P, RIGHT_W - 40))       # the title wraps to 2 lines
net_cap_n = len(_lines(NET_CAP, F_CAP_ITALIC, LEFT_W - 40))
dot_sub_n = len(_lines(DOT_SUB, F_SUBT, RIGHT_W - 40))
dot_cap_n = len(_lines(DOT_CAP, F_CAP_ITALIC, RIGHT_W - 40))
CAP_LINE = 14
NET_IMG_H = 330                                             # was 252; frames A and B taller
DOT_LABEL_H = 70                                            # column names + n / median / group fraud rate under the plot
DOT_AREA_MIN = 330                                          # px of plot area (without the 58 px of column labels)
ROW3_H = max(head_h(1, True) + NET_IMG_H + PAD + net_cap_n * CAP_LINE + 8,
             head_h(dot_sub_n) + 19 * (dot_title_n - 1) + DOT_AREA_MIN + DOT_LABEL_H + PAD + dot_cap_n * CAP_LINE + 8)
ROW4_Y = ROW3_Y + ROW3_H + GAP
MAT_ROWS, MAT_ROW_H = 15, 30                                # header + 14 categories
MAT_W = round(0.6 * CONTENT_W)                              # matrix 60%, tie strength panel 40%
TIE_X, TIE_W = M + MAT_W + GAP, CONTENT_W - MAT_W - GAP
TIE_TITLE = 'Tie strength follows the community'
TIE_SUB = 'Each dot is a merchant; red = has fraud. Same tie strength as RQ2.'
TIE_CAP = ('The merchants with the strongest ties are the High communities, where every merchant has fraud. '
           'Within Low and Mild, merchants with and without fraud have similar ties.')
TIE_LABEL_H = 44                                            # community name + n + median under the plot
mat_cap_n = len(_lines(MAT_CAP, F_CAP_ITALIC, MAT_W - 40))
tie_cap_n = len(_lines(TIE_CAP, F_CAP_ITALIC, TIE_W - 40))
assert len(_lines(TIE_SUB, F_SUBT, TIE_W - 40)) == 1
ROW4_H = head_h(1) + MAT_ROWS * MAT_ROW_H + PAD + max(mat_cap_n, tie_cap_n) * CAP_LINE + 8
PAGE_H = int(np.ceil(ROW4_Y + ROW4_H + M))

PANELS = {
    'net': dict(x=M, y=ROW3_Y, w=LEFT_W, h=ROW3_H, head=head_h(1, True),
                title='Four communities emerge from shared customers', sub=NET_SUB, caption=NET_CAP),
    'dot': dict(x=RIGHT_X, y=ROW3_Y, w=RIGHT_W, h=ROW3_H, head=head_h(dot_sub_n) + 19 * (dot_title_n - 1),
                title=DOT_TITLE,
                sub=DOT_SUB, caption=DOT_CAP),
    'mat': dict(x=M, y=ROW4_Y, w=MAT_W, h=ROW4_H, head=head_h(1),
                title='Communities partly follow categories',
                sub='Number of merchants per category and community (category total in brackets)', caption=MAT_CAP),
    'tie': dict(x=TIE_X, y=ROW4_Y, w=TIE_W, h=ROW4_H, head=head_h(1), title=TIE_TITLE, sub=TIE_SUB, caption=TIE_CAP),
}

def card_box(i):
    return M + i * (CARD_W + CARD_GAP), CARD_Y, CARD_W, CARD_H

def cap_lines(name):
    p = PANELS[name]
    return _lines(p['caption'], F_CAP_ITALIC, p['w'] - 40) if 'caption' in p else []

def sub_lines_of(name):
    p = PANELS[name]
    return _lines(p['sub'], F_SUBT, p['w'] - 40)

def inner(name):
    p = PANELS[name]
    foot = len(cap_lines(name)) * CAP_LINE + (8 if 'caption' in p else 0)
    return p['x'] + PAD, p['y'] + p['head'], p['w'] - 2 * PAD, p['h'] - p['head'] - PAD - foot

assert inner('net')[3] >= NET_IMG_H - 1e-9

# dot plot: visual geometry and the plot-area estimate used to align the background labels
_dx, _dy, _dw, _dh = inner('dot')
DOT_VIS = (_dx + 16, _dy, _dw - 16, _dh - DOT_LABEL_H)   # 16 px on the left for the rotated y title
assert DOT_VIS[3] >= DOT_AREA_MIN - 1e-9
DOT_PAD_L, DOT_PAD_R = 49, 12          # measured from a Power BI screenshot
def dot_x(v):
    x, y, w, h = DOT_VIS
    return x + DOT_PAD_L + (v - X_MIN) / (X_MAX - X_MIN) * (w - DOT_PAD_L - DOT_PAD_R)

# Y axis of the Power BI scatter: Minimum -0.1 (so dots at 0% are not cut), Maximum 1.
# Plot-area padding measured on a Power BI screenshot: 100% line 23 px below the visual top,
# the -0.1 level 17 px above the visual bottom. The median bars are drawn in the background with these numbers.
Y_MIN, Y_MAX = -0.1, 1.0
DOT_PLOT_T, DOT_PLOT_B = 23, 17
BAR_HALF_X, BAR_PX = 0.32, 1                               # half width in x units; thickness in px (2 -> 1; all median bars 1 px)
COL_PITCH = [None]
def dot_y(v):
    x, y, w, h = DOT_VIS
    top, bot = y + DOT_PLOT_T, y + h - DOT_PLOT_B
    return bot - (bot - top) * (v - Y_MIN) / (Y_MAX - Y_MIN)

NET_W, NET_H = inner('net')[2], inner('net')[3]

# panel E: scatter like RQ2 panel C. Plot-area padding = the values calibrated for the RQ2 scatters
# (left 39, right 16, top 22, bottom 25 px); re-measure on a Power BI screenshot after the build.
_tx, _ty, _tw_, _th = inner('tie')
TIE_VIS = (_tx, _ty, _tw_, _th - TIE_LABEL_H)
TIE_X_POS = {c: i + 1 for i, c in enumerate(TESTED)}
TIE_X_LO, TIE_X_HI = 0.4, 4.6
# top/bottom re-measured on a Power BI screenshot (zoom 250%): with 22/25 the median bars sat ~0.3 units
# (~1.5-2 px) above the dots at every level, so the plot area is ~2 px lower: 24/24.
TIE_PAD_L, TIE_PAD_R, TIE_PAD_T, TIE_PAD_B = 39, 16, 24, 24
def tie_x(v):
    x, y, w, h = TIE_VIS
    return x + TIE_PAD_L + (v - TIE_X_LO) / (TIE_X_HI - TIE_X_LO) * (w - TIE_PAD_L - TIE_PAD_R)
def tie_y(v):
    x, y, w, h = TIE_VIS
    top, bot = y + TIE_PAD_T, y + h - TIE_PAD_B
    return bot - (bot - top) * v / TIE_YMAX

def tie_jitter(values, centre, bin_w=TIE_YMAX / 50):
    """Same deterministic spreading as rq2_groups_dash (make_rq2_assets.jitter)."""
    v = np.asarray(values); order = np.argsort(v, kind='stable')
    xs = np.full(len(v), float(centre)); bins = np.floor(v / bin_w).astype(int)
    for b in np.unique(bins):
        idx = [i for i in order if bins[i] == b]; n = len(idx); step = min(0.06, 0.7 / max(n, 1))
        for j, i in enumerate(idx):
            xs[i] = centre + (j - (n - 1) / 2) * step
    return xs

def tie_dash():
    rows = []
    for c in TESTED:
        part = tie[tie.cluster_nonfraud == c].sort_index()
        for (m, r), xv in zip(part.iterrows(), tie_jitter(part.w_degree.values, TIE_X_POS[c])):
            rows.append(dict(merchant=m, community=c, community_order=TIE_X_POS[c], has_fraud=int(r.has_fraud),
                             group='Has fraud' if r.has_fraud else 'No fraud', w_degree=r.w_degree, x=xv,
                             fraud_rate=r.fraud_rate, category_label=CATEGORY_LABELS[r.category]))
    out = pd.DataFrame(rows)
    assert len(out) == 44 and (out.x - out.community_order).abs().max() < 0.4
    return out

def layout_table():
    rows = []
    for i, (_, label, _, _, _) in enumerate(CARDS):
        x, y, w, h = card_box(i)
        rows.append((f'Card value: {label}', x + 6, y + 34, w - 12, 50))
    x, y, w, h = inner('net'); rows.append(('Image: network', x, y, w, h))
    rows.append(('Dot plot (scatter)', *DOT_VIS))
    rows.append(('Matrix', *inner('mat')))
    rows.append(('Tie strength (scatter)', *TIE_VIS))
    return [(n, round(x), round(y), round(w), round(h)) for n, x, y, w, h in rows]

# =============================================================== network image
def node_area(tx):
    """Marker area in pt^2: the RQ1 formula (06/12, step 6c): 40 * (ln(tx) - 2)."""
    return 40 * (np.log(tx) - 2)

NET_PX_PER_IN = 50                      # figure is w_px / 50 inches wide, so 1 inch = 50 dashboard px
def node_diam_px(tx):
    """Visible diameter of a node in dashboard px: sqrt(area) pt minus the 0.8 pt white edge, 72 pt per inch."""
    return (math.sqrt(node_area(tx)) - 0.8) / 72 * NET_PX_PER_IN

def render_cluster_network(out=ASSETS / 'img_rq3_network.png', layout='h0', legend=False,
                           size_px=None):
    w_px, h_px = size_px or (NET_W, NET_H)
    info = nodes.set_index('merchant')
    pos = h0_layout() if layout == 'h0' else rq1_layout()
    nn = sorted(H0.nodes(), key=lambda n: -info.tx[n])          # big nodes first, small on top
    xy = np.array([pos[n] for n in nn])
    fig, ax = plt.subplots(figsize=(w_px / 50, h_px / 50), layout='constrained')
    nx.draw_networkx_edges(H0, pos, ax=ax, alpha=0.35, width=0.7, edge_color='#98A2B3')
    ax.scatter(xy[:, 0], xy[:, 1], s=node_area(info.tx[nn].values),
               c=[CLUSTER_COLORS[info.cluster_nonfraud[n]] for n in nn],
               edgecolors='white', linewidths=0.8, zorder=3)
    if legend:
        from matplotlib.lines import Line2D
        counts = info.cluster_nonfraud[nn].value_counts()
        ax.legend(handles=[Line2D([], [], marker='o', ls='', markersize=9, markerfacecolor=CLUSTER_COLORS[k],
                                  markeredgecolor='white', label=f'{k} ({counts[k]})') for k in TESTED],
                  loc='upper right', frameon=False, fontsize=12, borderaxespad=0)
    pad = 0.06
    ax.set_xlim(xy[:, 0].min() - pad, xy[:, 0].max() + pad)
    ax.set_ylim(xy[:, 1].min() - pad, xy[:, 1].max() + pad)
    ax.set_axis_off()
    fig.savefig(out, dpi=200, facecolor='white')
    plt.close(fig)
    return out

# =============================================================== background
def legend_row(d, x, y, items):
    f = font('regular', 8.5)
    for label, color in items:
        d.ellipse(sc(x, y - 5, x + 10, y + 5), fill=color)
        text(d, (x + 15, y), label, f, C['muted'], 'lm')
        x += 15 + d.textlength(label, font=f) / S + 18

MEDIAN_LABEL_POS = {}

def draw_background():
    img = Image.new('RGBA', (PAGE_W * S, PAGE_H * S), C['canvas'])
    d = ImageDraw.Draw(img)
    pill_f = font('bold', 9)
    pw_ = d.textlength('RQ3', font=pill_f) / S + 16
    d.rounded_rectangle(sc(M, 26, M + pw_, 48), 11 * S, fill=C['blue_tint'])
    text(d, (M + pw_ / 2, 37), 'RQ3', pill_f, C['blue'], 'mm')
    text(d, (M + pw_ + 12, 37), TITLE, font('semibold', 18), C['ink'], 'lm')
    text(d, (M, 65), SUBTITLE, font('regular', 10.5), '#344054', 'lm')
    text(d, (PAGE_W - M, 37), SOURCE, font('regular', 8.5), C['faint'], 'rm')

    lf, sf = font('semibold', 8), font('regular', 9)
    for i, (_, label, accent, big, sub) in enumerate(CARDS):
        x, y, w, h = card_box(i)
        panel(img, x, y, w, h, accent=accent)
        d = ImageDraw.Draw(img)
        tl = sum(d.textlength(ch, font=lf) for ch in label) / S + 1.2 * (len(label) - 1)
        lx = x + w / 2 - (tl + 12) / 2
        d.ellipse(sc(lx, y + 19, lx + 6, y + 25), fill=C[accent])
        text(d, (lx + 12, y + 22), label, lf, C['muted'], 'lm', spacing=1.2)
        lines = wrap(sub, sf, w - 24)
        assert len(lines) <= 3, (label, lines)
        for k, line in enumerate(lines):
            text(d, (x + w / 2, y + 90 + 14 * k), line, sf, C['muted'], 'mm')
        assert y + 90 + 14 * (len(lines) - 1) + 8 <= y + h, (label, len(lines))

    cf = font('italic', 8.5)
    for name, p in PANELS.items():
        panel(img, p['x'], p['y'], p['w'], p['h'])
        d = ImageDraw.Draw(img)
        tls = _lines(p['title'], F_TITLE_P, p['w'] - 40)
        assert len(tls) == 1 or name == 'dot', (name, tls)
        for k, line in enumerate(tls):
            text(d, (p['x'] + 20, p['y'] + 24 + 19 * k), line, F_TITLE_P, C['ink'], 'lm')
        for k, line in enumerate(sub_lines_of(name)):
            text(d, (p['x'] + 20, p['y'] + 44 + 19 * (len(tls) - 1) + 14 * k), line, F_SUBT, C['muted'], 'lm')
        lines = cap_lines(name)
        for k, line in enumerate(lines):
            text(d, (p['x'] + 20, p['y'] + p['h'] - PAD - (len(lines) - k - 0.5) * CAP_LINE), line, cf, C['muted'], 'lm')

    legend_row(d, PANELS['net']['x'] + 20, PANELS['net']['y'] + 68, [(k, CLUSTER_COLORS[k]) for k in TESTED])
    # node-size legend: same circles as the nodes, RQ1 formula, four reference sizes
    lg_f, lg_x, lg_y = font('regular', 8.5), PANELS['net']['x'] + 20, PANELS['net']['y'] + 91
    text(d, (lg_x, lg_y), 'Merchant transactions', lg_f, C['muted'], 'lm')
    lg_x += d.textlength('Merchant transactions', font=lg_f) / S + 14
    for ref in (100, 1000, 10000, 100000):
        dm = node_diam_px(ref)
        d.ellipse(sc(lg_x, lg_y - dm / 2, lg_x + dm, lg_y + dm / 2), fill='#98A2B3')
        lab = f'{ref:,}'
        text(d, (lg_x + dm + 4, lg_y), lab, lg_f, C['muted'], 'lm')
        lg_x += dm + 4 + d.textlength(lab, font=lg_f) / S + 16
    assert lg_x - 16 <= PANELS['net']['x'] + PANELS['net']['w'] - 20, ('size legend too wide', lg_x)

    # dot plot: rotated y title, column labels with n / median / group fraud rate, "not tested" divider
    x, y, w, h = DOT_VIS
    yt = Image.new('RGBA', (int(140 * S), int(16 * S)), (0, 0, 0, 0))
    ImageDraw.Draw(yt).text((70 * S, 8 * S), 'Merchant fraud rate', font=font('regular', 8.5), fill=C['muted'], anchor='mm')
    yt = yt.rotate(90, expand=True)
    img.alpha_composite(yt, (int((x - 12) * S - yt.width / 2), int((y + h / 2) * S - yt.height / 2)))
    d = ImageDraw.Draw(img)
    div_x = dot_x(DIV_XV)
    d.line(sc(div_x, y + 6, div_x, y + h + DOT_LABEL_H - 4), fill=C['border'], width=S)
    text(d, (div_x + 6, y + 10), 'not tested', font('italic', 8), C['faint'], 'lm')
    for c, xv in X_POS.items():
        cx = dot_x(xv)
        r = PR.loc[c]
        for k_, part_ in enumerate(SHOW.get(c, c).split('|')):      # two lines outside the network
            text(d, (cx, y + h + 12 + 13 * k_), part_, font('semibold', 8.5), '#344054' if c in TESTED else C['faint'], 'mm')
        if c in TESTED:
            text(d, (cx, y + h + 27), f'n = {int(r.n_merchants)}  ·  median {pct(r.median_fraud_rate)}',
                 font('regular', 7.5), C['muted'], 'mm')
            # 'group fraud rate 0.03%' is 101 px wide, the column pitch is 102 px: two lines
            assert d.textlength('group fraud rate', font=font('regular', 7.5)) / S <= dot_x(2) - dot_x(1) - 4
            text(d, (cx, y + h + 40), 'group fraud rate', font('regular', 7.5), C['muted'], 'mm')
            text(d, (cx, y + h + 52), pct(r.pooled_fraud_rate), font('regular', 7.5), C['muted'], 'mm')
        if c in TESTED:   # median bar, behind the dots (drawn in the background, like RQ2)
            med_ = tested_nodes[tested_nodes.cluster_nonfraud == c].fraud_rate.median()
            assert abs(med_ - r.median_fraud_rate) < 1e-12
            d.rectangle(sc(dot_x(xv - BAR_HALF_X), dot_y(med_) - BAR_PX / 2, dot_x(xv + BAR_HALF_X), dot_y(med_) + BAR_PX / 2),
                        fill='#101828')
        if c not in TESTED:   # no rate in words for the 6 merchants outside the network (the grey dots show them)
            text(d, (cx, y + h + 40), f'n = {int(r.n_merchants)}', font('regular', 7.5), C['faint'], 'mm')
            # the line 'not in the network' dropped, the column name now says it
    # labels under the columns do not overlap (text width < distance between column centres) nor the divider
    _cols = list(X_POS)
    _lab = {c: [(t_, font('semibold', 8.5)) for t_ in SHOW.get(c, c).split('|')] + ([(f'n = {int(PR.loc[c].n_merchants)}  ·  median {pct(PR.loc[c].median_fraud_rate)}', font('regular', 7.5)),
             ('group fraud rate', font('regular', 7.5)), (pct(PR.loc[c].pooled_fraud_rate), font('regular', 7.5))] if c in TESTED
             else [(f'n = {int(PR.loc[c].n_merchants)}', font('regular', 7.5))]) for c in _cols}
    _half = {c: max(d.textlength(t, font=f) / S for t, f in _lab[c]) / 2 for c in _cols}
    for a_, b_ in zip(_cols, _cols[1:]):
        lim = div_x if b_ not in TESTED else dot_x(X_POS[b_]) - _half[b_]
        assert dot_x(X_POS[a_]) + _half[a_] + 4 < lim, ('column labels overlap', a_, b_)
    assert dot_x(X_POS['Not in backbone']) - _half['Not in backbone'] > div_x + 4
    assert dot_x(X_POS['Not in backbone']) + _half['Not in backbone'] <= DOT_VIS[0] + DOT_VIS[2]
    assert dot_x(X_POS['High-B']) + JITTER * (dot_x(1) - dot_x(0)) < div_x - 4 < div_x + 4 < dot_x(X_POS['Not in backbone'] - JITTER)
    COL_PITCH[0] = dot_x(2) - dot_x(1)
    # value of each median bar, to the right of the bar end (like the mock); position chosen so that it touches no dot
    dots_px = [(dot_x(r_.x_jitter), dot_y(r_.fraud_rate)) for r_ in dot.itertuples()]
    lf_ = font('semibold', 8)
    placed = []
    for c in TESTED:
        med_ = PR.median_fraud_rate[c]
        label = pm(med_)                                    # value only: the column label already says "median"
        w_ = d.textlength(label, font=lf_) / S
        x0 = dot_x(X_POS[c] + BAR_HALF_X) + 6
        for dy_ in (0, -8, 8, -12, 12, -16, 16):            # same level as the bar first, then above / below
            yy = dot_y(med_) + dy_
            rect = (x0 - 2, yy - 7, x0 + w_ + 2, yy + 7)
            clash = any(rect[0] - 5 <= px <= rect[2] + 5 and rect[1] - 5 <= py <= rect[3] + 5 for px, py in dots_px)
            clash |= any(not (rect[2] < q[0] or q[2] < rect[0] or rect[3] < q[1] or q[3] < rect[1]) for q in placed)
            clash |= rect[2] > DOT_VIS[0] + DOT_VIS[2] - DOT_PAD_R
            clash |= rect[2] > div_x - 3                         # not across the 'not tested' divider
            clash |= any(abs(yy - dot_y(g_)) < 6 for g_ in (0, .5, 1))   # not on a Power BI gridline (it would strike the text)
            if not clash:
                break
        assert not clash, ('no free place for the median label', c)
        placed.append(rect)
        text(d, (x0, yy), label, lf_, '#101828', 'lm')
        MEDIAN_LABEL_POS[c] = (round(x0), round(yy), dy_)

    # panel E: rotated y title, column labels, median bars (behind the dots)
    x, y, w, h = TIE_VIS
    yt = Image.new('RGBA', (int(140 * S), int(16 * S)), (0, 0, 0, 0))
    ImageDraw.Draw(yt).text((70 * S, 8 * S), 'Tie strength', font=font('regular', 8.5), fill=C['muted'], anchor='mm')
    yt = yt.rotate(90, expand=True)
    img.alpha_composite(yt, (int((x + 4) * S - yt.width / 2), int((y + h / 2) * S - yt.height / 2)))
    d = ImageDraw.Draw(img)
    # gridlines drawn here, under the median bars; Power BI gridlines Off for this scatter (the High-A median 39.7
    # sits on the 40 line, and a Power BI gridline is drawn over the background and split the bar)
    for tv in range(0, TIE_YMAX + 1, TIE_STEP):
        d.line(sc(x + TIE_PAD_L, tie_y(tv), x + w - TIE_PAD_R, tie_y(tv)), fill=C['grid'], width=S)
    pitch = tie_x(2) - tie_x(1)
    for c in TESTED:
        cx = tie_x(TIE_X_POS[c])
        med_ = tie[tie.cluster_nonfraud == c].w_degree.median()
        for k, (lab, f_) in enumerate(((c, font('semibold', 8.5)), (f'n = {N_PER[TESTED.index(c)]}', font('regular', 7.5)),
                                       (f'median {med_:.1f}', font('regular', 7.5)))):
            assert d.textlength(lab, font=f_) / S <= pitch - 4, ('tie label too wide', lab)
            text(d, (cx, y + h + 10 + 13 * k), lab, f_, '#344054' if k == 0 else C['muted'], 'mm')
        d.rectangle(sc(tie_x(TIE_X_POS[c] - 0.3), tie_y(med_) - 0.5, tie_x(TIE_X_POS[c] + 0.3), tie_y(med_) + 0.5), fill='#101828')
    return img

# =============================================================== preview (simulated visuals)
def draw_preview(bg):
    img = bg.copy()
    d = ImageDraw.Draw(img)
    small, small_b = font('regular', 8), font('semibold', 8)
    for i, (_, _, _, big, _) in enumerate(CARDS):
        x, y, w, h = card_box(i)
        assert d.textlength(big, font=font('semibold', 24)) / S <= w - 12, ('card value too wide', big)
        text(d, (x + w / 2, y + 59), big, font('semibold', 24), C['blue'] if big in ('Differ', BIG_TIES) else C['ink'], 'mm')

    # network
    x, y, w, h = inner('net')
    net = Image.open(ASSETS / 'img_rq3_network.png').convert('RGB')
    img.paste(net.resize(sc(w, h), Image.LANCZOS), tuple(sc(x, y)))

    # dot plot
    x, y, w, h = DOT_VIS
    for tv in [0, .5, 1]:   # Power BI draws 0%, 50%, 100% only
        d.line(sc(x + DOT_PAD_L, dot_y(tv), x + w - DOT_PAD_R, dot_y(tv)), fill=C['grid'], width=S)
        text(d, (x + DOT_PAD_L - 6, dot_y(tv)), f'{tv:.0%}', small, C['faint'], 'rm')
    for r in dot.itertuples():
        cx, cy = dot_x(r.x_jitter), dot_y(r.fraud_rate)
        d.ellipse(sc(cx - 4, cy - 4, cx + 4, cy + 4), fill=CLUSTER_COLORS[r.cluster_nonfraud],
                  outline='#FFFFFF', width=S)

    # panel E: gridlines and dots
    x, y, w, h = TIE_VIS
    for tv in range(0, TIE_YMAX + 1, TIE_STEP):
        d.line(sc(x + TIE_PAD_L, tie_y(tv), x + w - TIE_PAD_R, tie_y(tv)), fill=C['grid'], width=S)
        text(d, (x + TIE_PAD_L - 6, tie_y(tv)), f'{tv}', small, C['faint'], 'rm')
    for r in tie_dash().itertuples():
        cx, cy = tie_x(r.x), tie_y(r.w_degree)
        d.ellipse(sc(cx - 3, cy - 3, cx + 3, cy + 3), fill='#D92D20' if r.has_fraud else '#98A2B3')

    # matrix: rows = category (ordered as in rq3_matrix_dash.csv), columns = the four tested communities
    x, y, w, h = inner('mat')
    cols = TESTED
    row_h = h / (len(_ord) + 1)
    lab_w = 200
    col_w = (w - lab_w) / len(cols)
    for j, c in enumerate(cols):
        text(d, (x + lab_w + col_w * (j + 0.5), y + row_h / 2), f'{c} ({_n_c[c]})', small_b, '#344054', 'mm')
    d.line(sc(x, y + row_h, x + w, y + row_h), fill=C['border'], width=S)
    lookup = matrix_dash.set_index(['category', 'cluster']).n_merchants
    for i, r_ in enumerate(_ord.itertuples()):
        cy = y + row_h * (i + 1.5)
        text(d, (x + lab_w - 10, cy), r_.category_label, small, C['ink'], 'rm')
        for j, c in enumerate(cols):
            v = lookup.get((r_.category, c), 0)
            if v:
                cx0 = x + lab_w + col_w * j
                d.rectangle(sc(cx0 + 1, cy - row_h / 2 + 1, cx0 + col_w - 1, cy + row_h / 2 - 1), fill=MATRIX_FILL[v])
                text(d, (cx0 + col_w / 2, cy), str(v), small, '#FFFFFF' if v >= 2 else C['ink'], 'mm')
    return img

# =============================================================== TMDL
def cards_dash():
    return pd.DataFrame([dict(card=k, card_order=i, big=big, sub=sub) for i, (k, _, _, big, sub) in enumerate(CARDS, 1)])

def tmdl():
    T = '\t'
    def item(name, expr, fmt=None):
        lines = expr.strip('\n').split('\n')
        out = ([f"{T*2}measure '{name}' = {lines[0]}"] if len(lines) == 1 else
               [f"{T*2}measure '{name}' = ```"] + [T * 4 + l for l in lines] + [T * 4 + '```'])
        if fmt:
            out.append(f'{T*3}formatString: {fmt}')
        return '\n'.join(out) + '\n'
    cd, mt = 'rq3_cards_dash', 'rq3_matrix_dash'
    cards = [item(f'RQ3 Big {name}', f'CALCULATE ( MAX ( {cd}[big] ), REMOVEFILTERS ( {cd} ), {cd}[card] = "{key}" )')
             for key, name in (('communities', 'Communities'), ('fraud', 'Fraud'), ('category', 'Category'), ('ties', 'Ties'))]
    f1, f2, f3 = MATRIX_FILL[1], MATRIX_FILL[2], MATRIX_FILL[3]
    mat = [item('RQ3 Matrix Cell Color', f'SWITCH ( TRUE (), MAX ( {mt}[n_merchants] ) >= 3, "{f3}", MAX ( {mt}[n_merchants] ) = 2, "{f2}", MAX ( {mt}[n_merchants] ) = 1, "{f1}", "#FFFFFF" )'),
           item('RQ3 Matrix Font Color', f'IF ( MAX ( {mt}[n_merchants] ) >= 2, "#FFFFFF", "#101828" )')]
    dt = 'rq3_dotplot'
    dotc = [item('RQ3 Dot Color', 'SWITCH ( SELECTEDVALUE ( ' + dt + '[cluster_nonfraud] ), ' +
                 ', '.join(f'"{k}", "{CLUSTER_COLORS[k]}"' for k in ['Low', 'Mild', 'High-A', 'High-B', 'Not in backbone']) +
                 ', "#98A2B3" )')]
    tt = 'rq3_tiestrength_dash'
    tiec = [item('RQ3 Tie Dot Color', f'IF ( MAX ( {tt}[has_fraud] ) = 1, "#D92D20", "#98A2B3" )')]
    return (f'createOrReplace\n\n{T}ref table {cd}\n\n' + '\n'.join(cards)
            + f'\n{T}ref table {mt}\n\n' + '\n'.join(mat)
            + f'\n{T}ref table {dt}\n\n' + '\n'.join(dotc)
            + f'\n{T}ref table {tt}\n\n' + '\n'.join(tiec))

if __name__ == '__main__':
    cards_dash().to_csv(PBI_DATA / 'rq3_cards_dash.csv', index=False, encoding='utf-8-sig')
    tie_dash().to_csv(PBI_DATA / 'rq3_tiestrength_dash.csv', index=False, encoding='utf-8-sig')
    render_cluster_network()
    bg = draw_background()
    bg.convert('RGB').save(ASSETS / 'bg_rq3.png', optimize=True)
    draw_preview(bg).convert('RGB').save(ASSETS / 'preview_rq3.png', optimize=True)
    (MEASURES / 'rq3_measures.tmdl').write_text(tmdl(), encoding='utf-8', newline='\n')
    print('Claims checked. Titles:')
    for k, p in PANELS.items():
        print(f'  [{k}] {p["title"]}')
    print(f'Page size: {PAGE_W} x {PAGE_H}')
    print(f'Dot plot x mapping (ESTIMATE): pad_left={DOT_PAD_L}, pad_right={DOT_PAD_R}')
    for name, x, y, w, h in layout_table():
        print(f'  {name:36s} X={x:5d} Y={y:5d} W={w:5d} H={h:4d}')
    print('Median labels (x, y, offset):', MEDIAN_LABEL_POS)
    print(f'Dot plot column pitch: {COL_PITCH[0]:.1f} px; x axis {X_MIN} - {X_MAX}')
