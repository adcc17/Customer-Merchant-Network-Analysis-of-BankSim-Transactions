"""Dashboard assets for page 4 (Validation): background, dashboard CSVs, measures, preview.

Reads the CSVs written by notebook Part 12 (val7_*.csv) and earlier parts; every number on the page comes from a CSV
through a variable (asserted). Panel A (robustness table) and D (limitations) are drawn in the background;
B (clustered bar) and C (column chart) are Power BI visuals; the real-gap marker of C is drawn in the background.

Words on the page follow the RQ pages: network, shared customers, tie strength, links, communities, Low / Mild / High-A /
High-B. No p, ARI or test names on the face of the page (methods line in small print only).
Run from the repository root:  python powerbi/scripts/make_validation_assets.py
"""
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw

from make_rq1_assets import C, S, font, panel, sc, text, wrap, _meas
from paths import ASSETS, MEASURES, PBI_DATA, TABLES

rd = lambda n: pd.read_csv(TABLES / n, encoding='utf-8-sig')
TH = rd('val7_threshold.csv')
LK = rd('val7_leakage.csv').set_index('item').value
JC = rd('val7_jaccard.csv').set_index('item').value
PD_ = rd('val7_perm_dist.csv')
SD = rd('val7_seeds.csv')
SP = rd('rq3_strata_permutation.csv')
GS = rd('rq3_group_size.csv').set_index('cluster')
TW = rd('rq2_tie_weight_check.csv').set_index('weight')
CT = rd('rq2_centrality_tests.csv')
OUT = rd('rq1_outside_h0.csv')
NODES = rd('nodes.csv')

num = lambda s: float(LK[s])
jnum = lambda s: float(JC[s])
BONF = 0.05 / 3

# =============================================================== facts (all asserted)
MAIN, LOOSE = TH.iloc[0], TH.iloc[-1]
assert MAIN.version.startswith('main') and LOOSE.version == 'uncorrected p < 0.05'
LOOSER_X = LOOSE.alpha / MAIN.alpha                                  # how many times looser
assert round(LOOSER_X) == 6125
assert (LOOSE.n_communities, LOOSE.n_merchants, LOOSE.clean_fraud, LOOSE.clean_n) == (3, 50, 1, 18)
assert bool(LOOSE.high_merged) and LOOSE.n_high_fraud_outside_in_mild == 2
assert abs(LOOSE.fraud_share_in_network - 1) < 1e-12 and round(MAIN.fraud_share_in_network, 2) == 0.89
MID = TH[TH.version == 'uncorrected p < 0.01'].iloc[0]                # in the review and the guide only
assert (MID.n_communities, MID.n_merchants) == (4, 48)

N_FC, N_CLEAN = int(num('n_customers_with_fraud')), int(num('n_customers_clean'))
assert (N_FC, N_CLEAN) == (1483, 2629) and N_FC == 4112 - N_CLEAN
CL = dict(n=int(num('n_merchants')), clean_f=int(num('clean_fraud')), clean_n=int(num('clean_n')),
          oth_f=int(num('others_fraud')), oth_n=int(num('others_n')), drop=int(num('n_dropped_high_fraud')))
assert CL == dict(n=41, clean_f=1, clean_n=16, oth_f=21, oth_n=25, drop=3)
# every merchant in the High-majority communities of the clean network has fraud
CL_COMMS = [c.rsplit(' ', 1) for c in str(LK['communities']).split('; ')]
assert all(f.split('/')[0] == f.split('/')[1] for name, f in CL_COMMS if name.startswith('High'))

N_ID, N_SEEDS = int(SD.identical.sum()), len(SD)
assert (N_ID, N_SEEDS) == (47, 50)

def perm(strata):
    r = SP[(SP.strata == strata) & (SP.statistic == 'share with fraud: outside Low minus Low')].iloc[0]
    return int(r.n_ge), int(r.n_perm)
GE_CAT, NP_CAT = perm('category')
GE_SIZE, NP_SIZE = perm('legit_tx tertile')
_kw = SP[(SP.strata == 'category') & (SP.statistic == 'Kruskal-Wallis fraud rate')].iloc[0]
GE_KW = int(_kw.n_ge)
assert GE_KW == 0 and int(SP[(SP.strata == 'category') & (SP.statistic == 'chi2 has fraud')].n_ge.iloc[0]) == 2
assert abs(PD_.gap.max() - PD_.observed.iloc[0]) < 1e-9                      # the real gap = the largest gap any shuffle produced
assert (GE_CAT, NP_CAT, GE_SIZE, NP_SIZE) == (7, 20000, 0, 20000)
assert int(PD_.n_ge_observed.iloc[0]) == GE_CAT and int(PD_['count'].sum()) == NP_CAT

pw = lambda c: (GS.pooled_fraud_rate[c], GS.pooled_fraud_rate_without_largest[c])
assert [round(100 * x) for x in pw('High-A')] == [33, 15] and [round(100 * x) for x in pw('High-B')] == [35, 27]
LOW_WO = pw('Low')[1]
assert f'{100 * LOW_WO:.2f}' == '0.06'                                 # Low also loses its largest merchant

JS = dict(k=int(jnum('n_communities')), clean_f=int(jnum('clean_fraud')), clean_n=int(jnum('clean_n')),
          oth_f=int(jnum('others_fraud')), oth_n=int(jnum('others_n')))
assert JS == dict(k=3, clean_f=1, clean_n=16, oth_f=24, oth_n=28)
J_COMMS = [c.rsplit(' ', 1) for c in str(JC['communities']).split('; ')]
assert all(f.split('/')[0] == f.split('/')[1] for name, f in J_COMMS if name.startswith('High'))

# RQ2 in the clean network: more links (main network: no evidence), larger tie strength gap
DEG_MAIN = CT[(CT.metric == 'degree') & (CT.y == 'has_fraud') & (CT.control == 'legit_tx')].iloc[0]
assert DEG_MAIN.p >= BONF and num('degree_rho') > 0 and num('degree_p') < BONF
T_CL = (num('tie_lift_median_without'), num('tie_lift_median_with'))
T_MAIN = (TW.median_without['lift'], TW.median_with['lift'])
assert T_CL[1] - T_CL[0] > T_MAIN[1] - T_MAIN[0] and num('tie_lift_p') < BONF
# RQ2 with other link weights: the gap disappears
assert not TW.significant['jaccard'] and not TW.significant['nlp']
JAC = (TW.median_without['jaccard'], TW.median_with['jaccard'])
assert (round(JAC[0], 2), round(JAC[1], 2)) == (1.46, 1.55)

# limitations
N_ALL = NODES.merchant.nunique()
N_NET = int((NODES.cluster_nonfraud != 'Not in backbone').sum())
SIZES = NODES[NODES.cluster_nonfraud != 'Not in backbone'].cluster_nonfraud.value_counts()
OUT_SHARE = OUT.fraud.sum() / NODES.fraud.sum()
assert (N_ALL, N_NET, len(OUT), SIZES.min(), SIZES.max()) == (50, 44, 6, 9, 17) and round(100 * OUT_SHARE) == 11
assert abs(MAIN.fraud_share_in_network + OUT_SHARE - 1) < 1e-9

pct0 = lambda v: f'{100 * v:.0f}%'
of = lambda f, n: f'{f} of {n}'

# =============================================================== panel A rows
RESULT_STYLE = {  # text colour, fill
    'Held': ('#067647', '#DCFAE6'), 'Weaker': ('#93370D', '#FEF0C7'),
    'Changed': ('#B93815', '#FFE6D5'), 'Lost': ('#B42318', '#FEE4E2'),
}
ROWS = [  # check, RQ, what we changed, result, numbers
    ('Much looser link threshold (all 50 merchants enter)', 'RQ1, RQ3',
     f'Links kept at a cut-off about {round(LOOSER_X, -3):,.0f} times looser than in the main network.',
     'Held',      # was Weaker; by the page's rule the conclusion stands (clean 1 of 18, merged High 21 of 21)
     f'{LOOSE.n_communities} communities instead of 4 (High-A and High-B merge); '
     f'clean community {of(LOOSE.clean_fraud, LOOSE.clean_n)} with fraud. '
     f'All {LOOSE.n_merchants} merchants placed ({pct0(LOOSE.fraud_share_in_network)} of fraud; main network '
     f'{pct0(MAIN.fraud_share_in_network)}).'),
    ('Network from customers with no fraud only', 'RQ3',
     f'The network rebuilt without the {N_FC:,} customers who had any fraud (from the other {N_CLEAN:,}).',
     'Held',
     f'{CL["n"]} merchants; clean community {of(CL["clean_f"], CL["clean_n"])} with fraud; '
     f'all other communities {of(CL["oth_f"], CL["oth_n"])}; every merchant of the High communities has fraud.'),
    ('Different random starts', 'RQ3',
     f'Communities searched again from {N_SEEDS} different random starts.',
     'Held',
     f'{N_ID} of {N_SEEDS} runs give exactly the same four communities; the other {N_SEEDS - N_ID} merge or shift '
     'High-A and High-B.'),
    ('Shuffle communities within the same category / size', 'RQ3',
     f'Community labels shuffled among merchants of the same category, or of the same size band '
     f'({NP_CAT:,} times each).',
     'Held',
     f'Shuffles reach the real gap in merchants with fraud {GE_CAT} of {NP_CAT:,} times (same category) and '
     f'{GE_SIZE} of {NP_SIZE:,} (same size).'),
    ("Group fraud rate without each community's largest merchant", 'RQ3',
     "The largest merchant of every community removed; group fraud rate recomputed.",
     'Weaker',
     f'High-A {pct0(pw("High-A")[0])} → {pct0(pw("High-A")[1])}, High-B {pct0(pw("High-B")[0])} → '
     f'{pct0(pw("High-B")[1])}; still far above Low ({100 * LOW_WO:.2f}% without its largest merchant).'),
    ('Other link weight (Jaccard)', 'RQ3',
     'Communities found with Jaccard similarity as the link weight instead of lift.',
     'Held',
     f'{JS["k"]} communities (High-A and High-B merge); clean community {of(JS["clean_f"], JS["clean_n"])} with '
     f'fraud; every merchant of the High community has fraud.'),
    ('Network from customers with no fraud only', 'RQ2',
     'Links and tie strength measured again in the network without customers who had any fraud.',
     'Changed',
     f'Merchants with fraud have more links (main network: no evidence); tie strength gap is larger '
     f'(median {T_CL[1]:.1f} with fraud vs {T_CL[0]:.1f} without; main network {T_MAIN[1]:.1f} vs {T_MAIN[0]:.1f}); {CL["drop"]} high-fraud '
     'merchants drop out of this network. Position depends on how the network is built.'),
    ('Other link weights (Jaccard, −log p)', 'RQ2',
     'Tie strength measured with two other link weights instead of lift.',
     'Lost',
     f'Tie strength gap disappears in the main network with two other link weights (Jaccard: median {JAC[1]:.2f} with fraud vs '
     f'{JAC[0]:.2f} without).'),
]
assert [r[3] for r in ROWS] == ['Held', 'Held', 'Held', 'Held', 'Weaker', 'Held', 'Changed', 'Lost']
assert LOOSE.clean_fraud <= 1 and 'High-A 21/21' in LOOSE.communities                      # row 1: Held by the rule
assert set(SD[~SD.identical].k) <= {3, 4} and round(float(LOOSE.ARI_vs_main), 2) == 0.80     # ARI on the 44 main merchants

# =============================================================== panel B / C data
VERSIONS = [('Main network', MAIN.clean_fraud, MAIN.clean_n, MAIN.others_fraud, MAIN.others_n),
            ('Much looser threshold', LOOSE.clean_fraud, LOOSE.clean_n, LOOSE.others_fraud, LOOSE.others_n),
            ('Customers with no fraud only', CL['clean_f'], CL['clean_n'], CL['oth_f'], CL['oth_n']),
            ('Jaccard link weight', JS['clean_f'], JS['clean_n'], JS['oth_f'], JS['oth_n'])]
assert [tuple(int(x) for x in v[1:]) for v in VERSIONS] == [(1, 17, 24, 27), (1, 18, 29, 32), (1, 16, 21, 25), (1, 16, 24, 28)]

def clean_dash():
    rows = []
    for i, (v, cf, cn, of_, on) in enumerate(VERSIONS, 1):
        for j, (s, f, n) in enumerate((('Clean community', cf, cn), ('All other communities', of_, on)), 1):
            rows.append(dict(version=v, version_order=i, series=s, series_order=j, n_fraud=int(f), n=int(n),
                             share=f / n, label=f'{int(f)} of {int(n)}'))
    return pd.DataFrame(rows)

def perm_dash():
    d = PD_.sort_values('gap').reset_index(drop=True)
    obs = d.observed.iloc[0]
    out = pd.DataFrame(dict(gap=d.gap, gap_order=range(1, len(d) + 1), gap_label=[f'{100 * g:.0f}' for g in d.gap],
                            count=d['count'], is_real=np.isclose(d.gap, obs).astype(int)))
    assert out.is_real.sum() == 1 and out.is_real.iloc[-1] == 1                    # the real gap is the right-most value
    assert int(out['count'].iloc[-1]) == GE_CAT
    return out

PERM = perm_dash()
OBS_LABEL = PERM.gap_label.iloc[-1]
PERM_MED = np.repeat(PD_.gap.values, PD_['count'].values)
PERM_MED = float(np.median(PERM_MED))

# =============================================================== text
TITLE = 'Validation'
SUBTITLE = 'Do the results hold when we change how the network is built and measured?'
SOURCE = 'Source: BankSim synthetic data (bs140513_032310.csv)'
A_TITLE = 'Robustness checks'
A_SUB = ("Held = the RQ's conclusion stands; Weaker = same direction, but something breaks; "
         'Changed = the conclusion changes; Lost = the signal disappears.')
B_TITLE = 'The clean community holds in all four versions'
B_SUB = ('Share of merchants with fraud. Without fraud data, the same merchants group together in every version, '
         'and that community stays clean (it holds most of the original Low merchants).')   # 7b: 2 lines, visuals stay at Y 691
C_TITLE = 'The real result vs shuffles'
C_SUB = (f'Community labels shuffled {NP_CAT:,} times among merchants of the same category; '
         'bars = how often each gap appears.')
C_AXIS = 'Gap in share of merchants with fraud, points (communities outside Low minus Low)'
C_CAP = (f'The real gap is the largest any shuffle within categories produced (reached {GE_CAT} of {NP_CAT:,} times). '
         f'Comparisons that do not single out Low give the same result (fraud rate across communities: '
         f'{GE_KW} of {NP_CAT:,}). Shuffles already give a gap (typically {100 * PERM_MED:.0f} points) because category relates to fraud.')
D_TITLE = 'Limitations'
LIMITS = [
    'Simulated data (BankSim): the patterns may not carry over to real payments.',
    'Patterns, not causes: the network shows where fraud sits, not why.',
    f'The network covers {N_NET} of {N_ALL} merchants ({pct0(MAIN.fraud_share_in_network)} of fraud); '
    f'{len(OUT)} merchants with {pct0(OUT_SHARE)} of fraud have too few legitimate customers to be placed.',
    f'Communities are small ({SIZES.min()}–{SIZES.max()} merchants), so a single merchant can move a community\'s numbers.',
    'We do not know whether a customer with fraud is a victim or a fraudster.',
]
METHODS = ('Methods (details in the report): community detection on the network of shared customers; label shuffles '
           'within category or size band; partial rank correlation controlling for legitimate transactions.')

# =============================================================== layout
PAGE_W, M, GAP, PAD = 1280, 32, 16, 12
CONTENT_W = PAGE_W - 2 * M
F_TITLE, F_SUB, F_CAP = font('semibold', 12), font('regular', 9), font('italic', 8.5)
F_CHECK, F_CELL, F_NUM, F_HEAD = font('semibold', 9), font('regular', 9), font('regular', 8.5), font('semibold', 8)
F_RES = font('semibold', 9)
tw = lambda s, f: _meas.textlength(s, font=f) / S

def head_h(title, sub, w):
    return 24 + 20 + 15 * (len(wrap(sub, F_SUB, w - 40)) - 1) + 22, wrap(sub, F_SUB, w - 40)

# panel A columns (x offsets inside the panel) and row heights
A_Y = 88
COL_CHECK, COL_RQ, COL_WHAT, COL_RES = 20, 300, 370, CONTENT_W - 20 - 96
W_CHECK, W_WHAT, W_RES = COL_RQ - COL_CHECK - 16, COL_RES - COL_WHAT - 24, 96
A_HEAD_H, A_SUB_L = head_h(A_TITLE, A_SUB, CONTENT_W)
TABLE_HEAD = 26
def row_lines(r):
    return wrap(r[0], F_CHECK, W_CHECK), wrap(r[2], F_CELL, W_WHAT), wrap(r[4], F_NUM, W_WHAT)
ROW_H = []
for r in ROWS:
    ck, wh, nm = row_lines(r)
    ROW_H.append(max(14 * len(ck), 14 * len(wh) + 4 + 13 * len(nm)) + 16)
A_H = A_HEAD_H + TABLE_HEAD + sum(ROW_H) + PAD
ROW2_Y = A_Y + A_H + GAP
B_W = 560
C_X, C_W = M + B_W + GAP, CONTENT_W - B_W - GAP
B_HEAD_H, B_SUB_L = head_h(B_TITLE, B_SUB, B_W)
C_HEAD_H, C_SUB_L = head_h(C_TITLE, C_SUB, C_W)
HEAD2 = max(B_HEAD_H, C_HEAD_H)
VIS_H = 270
C_AXIS_H = 22
C_CAP_L = wrap(C_CAP, F_CAP, C_W - 40)
ROW2_H = HEAD2 + VIS_H + C_AXIS_H + 14 * len(C_CAP_L) + 8 + PAD
ROW3_Y = ROW2_Y + ROW2_H + GAP
LIM_L = [wrap(t, F_CELL, CONTENT_W - 60) for t in LIMITS]
METHODS_L = wrap(METHODS, F_CAP, CONTENT_W - 40)
D_H = 24 + 22 + sum(15 * len(l) + 4 for l in LIM_L) + 6 + 14 * len(METHODS_L) + PAD
PAGE_H = int(np.ceil(ROW3_Y + D_H + M))
PANELS = {'A': (M, A_Y, CONTENT_W, A_H), 'B': (M, ROW2_Y, B_W, ROW2_H), 'C': (C_X, ROW2_Y, C_W, ROW2_H),
          'D': (M, ROW3_Y, CONTENT_W, D_H)}
B_VIS = (M + PAD, ROW2_Y + HEAD2, B_W - 2 * PAD, VIS_H)
C_VIS = (C_X + PAD, ROW2_Y + HEAD2, C_W - 2 * PAD, VIS_H)
# Power BI column chart plot area (estimate, as for the RQ scatters; re-measure on a screenshot after the build):
# y-axis labels on the left, category labels below.
# re-measured on a Power BI screenshot (zoom ~114%): plot spans ~45 px from the left edge to ~25 px before the right
# edge; the 0 line sits ~40 px above the visual bottom (the estimate 40 / 10 / 28 put the real-gap line ~15 px right of its column)
C_PAD_L, C_PAD_R, C_PAD_T, C_PAD_B = 45, 25, 14, 40

def c_col_x(i):
    x, y, w, h = C_VIS
    left, right = x + C_PAD_L, x + w - C_PAD_R
    return left + (i + 0.5) * (right - left) / len(PERM)

# =============================================================== background
def draw_header(img, key, title, sub_lines):
    x, y, w, h = PANELS[key]
    panel(img, x, y, w, h)
    d = ImageDraw.Draw(img)
    text(d, (x + 20, y + 24), title, F_TITLE, C['ink'], 'lm')
    for k, line in enumerate(sub_lines):
        text(d, (x + 20, y + 44 + 15 * k), line, F_SUB, C['muted'], 'lm')
    return d

def draw_background():
    img = Image.new('RGBA', (PAGE_W * S, PAGE_H * S), C['canvas'])
    d = ImageDraw.Draw(img)
    pill_f = font('bold', 9)
    pw_ = d.textlength('VALIDATION', font=pill_f) / S + 16
    d.rounded_rectangle(sc(M, 26, M + pw_, 48), 11 * S, fill=C['blue_tint'])
    text(d, (M + pw_ / 2, 37), 'VALIDATION', pill_f, C['blue'], 'mm')
    text(d, (M + pw_ + 12, 37), 'Robustness of the results', font('semibold', 18), C['ink'], 'lm')
    text(d, (M, 65), SUBTITLE, font('regular', 10.5), '#344054', 'lm')
    text(d, (PAGE_W - M, 37), SOURCE, font('regular', 8.5), C['faint'], 'rm')

    # ---- A: table
    d = draw_header(img, 'A', A_TITLE, A_SUB_L)
    x0, y0, w0, _ = PANELS['A']
    ty = y0 + A_HEAD_H
    for cx, lab in ((COL_CHECK, 'CHECK'), (COL_RQ, 'RQ'), (COL_WHAT, 'WHAT WE CHANGED  ·  WHAT HAPPENED'),
                    (COL_RES, 'RESULT')):
        text(d, (x0 + cx, ty + 9), lab, F_HEAD, C['muted'], 'lm', spacing=0.8)
    d.line(sc(x0 + 20, ty + TABLE_HEAD - 4, x0 + w0 - 20, ty + TABLE_HEAD - 4), fill=C['border'], width=S)
    yy = ty + TABLE_HEAD
    for r, rh in zip(ROWS, ROW_H):
        ck, wh, nm = row_lines(r)
        for k, line in enumerate(ck):
            text(d, (x0 + COL_CHECK, yy + 8 + 14 * k), line, F_CHECK, C['ink'], 'la')
        text(d, (x0 + COL_RQ, yy + 8), r[1], F_CELL, '#344054', 'la')
        for k, line in enumerate(wh):
            text(d, (x0 + COL_WHAT, yy + 8 + 14 * k), line, F_CELL, '#344054', 'la')
        for k, line in enumerate(nm):
            text(d, (x0 + COL_WHAT, yy + 8 + 14 * len(wh) + 4 + 13 * k), line, F_NUM, C['muted'], 'la')
        fg, bg = RESULT_STYLE[r[3]]
        rw = tw(r[3], F_RES) + 22
        assert rw <= W_RES
        d.rounded_rectangle(sc(x0 + COL_RES, yy + 6, x0 + COL_RES + rw, yy + 26), 10 * S, fill=bg)
        text(d, (x0 + COL_RES + rw / 2, yy + 16), r[3], F_RES, fg, 'mm')
        yy += rh
        d.line(sc(x0 + 20, yy, x0 + w0 - 20, yy), fill=C['grid'], width=S)
        for line in ck: assert tw(line, F_CHECK) <= W_CHECK
        for line in wh: assert tw(line, F_CELL) <= W_WHAT
        for line in nm: assert tw(line, F_NUM) <= W_WHAT
        assert tw(r[1], F_CELL) <= COL_WHAT - COL_RQ - 8
    assert yy <= y0 + A_H - PAD + 1e-9

    # ---- B
    d = draw_header(img, 'B', B_TITLE, B_SUB_L)
    # ---- C: header, real-gap marker over the right-most column, x-axis title, caption
    d = draw_header(img, 'C', C_TITLE, C_SUB_L)
    x, y, w, h = C_VIS
    # line at the right edge of the column (Power BI bar ~0.46 of the column pitch), so the data label "7" is not struck
    mx = c_col_x(len(PERM) - 1) + 0.21 * (C_VIS[2] - C_PAD_L - C_PAD_R) / len(PERM)
    top, base = y + C_PAD_T, y + h - C_PAD_B
    for yy_ in np.arange(top + 22, base, 7):                          # dashed vertical line
        d.line(sc(mx, yy_, mx, min(yy_ + 4, base)), fill='#D92D20', width=S)
    lab = f'Real gap: {OBS_LABEL} points'
    text(d, (mx - 6, top + 6), lab, font('semibold', 8.5), '#D92D20', 'rm')
    text(d, (mx - 6, top + 19), f'{GE_CAT} of {NP_CAT:,} shuffles reach it', font('regular', 8), '#D92D20', 'rm')
    assert mx - 6 - tw(lab, font('semibold', 8.5)) > c_col_x(len(PERM) - 3)   # label clear of the tall columns? (left of it)
    text(d, (x + w / 2, y + h + 10), C_AXIS, font('regular', 8.5), C['muted'], 'mm')
    assert tw(C_AXIS, font('regular', 8.5)) <= w
    cx0, cy0, cw0, ch0 = PANELS['C']
    for k, line in enumerate(C_CAP_L):
        text(d, (cx0 + 20, cy0 + ch0 - PAD - (len(C_CAP_L) - k - 0.5) * 14), line, F_CAP, C['muted'], 'lm')

    # ---- D
    x, y, w, h = PANELS['D']
    panel(img, x, y, w, h)
    d = ImageDraw.Draw(img)
    text(d, (x + 20, y + 24), D_TITLE, F_TITLE, C['ink'], 'lm')
    yy = y + 46
    for lines in LIM_L:
        d.ellipse(sc(x + 24, yy - 2, x + 28, yy + 2), fill=C['muted'])
        for k, line in enumerate(lines):
            text(d, (x + 38, yy + 15 * k), line, F_CELL, '#344054', 'lm')
        yy += 15 * len(lines) + 4
    yy += 6
    for k, line in enumerate(METHODS_L):
        text(d, (x + 20, yy + 14 * k), line, F_CAP, C['faint'], 'lm')
    assert yy + 14 * len(METHODS_L) <= y + h
    return img

# =============================================================== preview (simulated Power BI visuals)
CLEAN_COL, OTHER_COL = '#98A2B3', '#D92D20'

def draw_preview(bg):
    img = bg.copy()
    d = ImageDraw.Draw(img)
    small = font('regular', 8)
    # B: clustered bar, one group per version
    x, y, w, h = B_VIS
    lx = x + 8
    d.rectangle(sc(lx, y + 4, lx + 10, y + 14), fill=CLEAN_COL); text(d, (lx + 14, y + 9), 'Clean community', small, C['muted'], 'lm')
    lx += 14 + tw('Clean community', small) + 16
    d.rectangle(sc(lx, y + 4, lx + 10, y + 14), fill=OTHER_COL); text(d, (lx + 14, y + 9), 'All other communities', small, C['muted'], 'lm')
    left, right, top = x + 150, x + w - 70, y + 26
    gh = (y + h - top) / len(VERSIONS)
    cd = clean_dash()
    for i, (v, *_rest) in enumerate(VERSIONS):
        gy = top + gh * i
        text(d, (x + 142, gy + gh / 2), v, small, C['ink'], 'rm')
        for j, r in enumerate(cd[cd.version == v].itertuples()):
            by = gy + 8 + j * 20
            d.rectangle(sc(left, by, left + max((right - left) * r.share, 1.5), by + 15), fill=CLEAN_COL if j == 0 else OTHER_COL)
            text(d, (left + (right - left) * r.share + 5, by + 7.5), f'{r.label} ({r.share:.0%})', small, C['ink'], 'lm')
    # C: column chart
    x, y, w, h = C_VIS
    top, base = y + C_PAD_T, y + h - C_PAD_B
    ymax = 7000
    for tv in range(0, ymax + 1, 1000):
        yy = base - (base - top) * tv / ymax
        d.line(sc(x + C_PAD_L, yy, x + w - C_PAD_R, yy), fill=C['grid'], width=S)
        text(d, (x + C_PAD_L - 6, yy), f'{tv / 1000:.0f}K' if tv else '0', small, C['faint'], 'rm')
    colw = (w - C_PAD_L - C_PAD_R) / len(PERM) * 0.7
    for i, r in PERM.iterrows():
        cx = c_col_x(i)
        yy = base - (base - top) * r['count'] / ymax
        d.rectangle(sc(cx - colw / 2, yy, cx + colw / 2, base), fill='#D92D20' if r.is_real else '#98A2B3')
        text(d, (cx, base + 10), r.gap_label, small, C['muted'], 'mm')
    return img

# =============================================================== TMDL
def tmdl():
    T = '\t'
    cd, pd_ = 'val_clean_dash', 'val_perm_dash'
    return (f'createOrReplace\n\n{T}ref table {cd}\n\n'
            f"{T*2}measure 'Val B Label' = SELECTEDVALUE ( {cd}[label] ) & \"  (\" & FORMAT ( SUM ( {cd}[share] ), \"0%\" ) & \")\"\n\n"
            f'{T}ref table {pd_}\n\n'
            f"{T*2}measure 'Val C Color' = IF ( MAX ( {pd_}[is_real] ) = 1, \"#D92D20\", \"#98A2B3\" )\n")

def layout_table():
    return [('B. Clustered bar', *B_VIS), ('C. Column chart', *C_VIS)]

if __name__ == '__main__':
    rows = pd.DataFrame([dict(row=i, check=r[0], rq=r[1], what=r[2], result=r[3], numbers=r[4]) for i, r in enumerate(ROWS, 1)])
    rows.to_csv(PBI_DATA / 'val_rows_dash.csv', index=False, encoding='utf-8-sig')      # text of panel A (drawn in the bg)
    clean_dash().to_csv(PBI_DATA / 'val_clean_dash.csv', index=False, encoding='utf-8-sig')
    PERM.to_csv(PBI_DATA / 'val_perm_dash.csv', index=False, encoding='utf-8-sig')
    bg = draw_background()
    bg.convert('RGB').save(ASSETS / 'bg_validation.png', optimize=True)
    draw_preview(bg).convert('RGB').save(ASSETS / 'preview_validation.png', optimize=True)
    (MEASURES / 'validation_measures.tmdl').write_text(tmdl(), encoding='utf-8', newline='\n')
    print(f'Page size: {PAGE_W} x {PAGE_H}')
    for name, x, y, w, h in layout_table():
        print(f'  {name:24s} X={round(x):5d} Y={round(y):5d} W={round(w):5d} H={round(h):4d}')
