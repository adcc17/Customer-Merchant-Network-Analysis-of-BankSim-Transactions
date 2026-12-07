"""Dashboard assets for page 2 (RQ2: central and bridging merchants).

Layout (1280 x 1402):
    [ 3 KPI cards (big value = Power BI card; sub-text in the background)                 ]
    [ A. Map: who is where (img_rq2_map.png)        ][ B. Table: who they are (11 rows)   ]
    [ C. Evidence: number of links | tie strength | betweenness  (3 two-group scatters)  ]

Outcome on the page: whether a merchant has any fraud. Test: partial Spearman controlling for legit_tx,
Bonferroni 0.05/3 (rows y = has_fraud, control = legit_tx of rq2_centrality_tests.csv). Median bars and the bridge
labels of panel C are drawn in the background, positioned for the scatter plot areas measured in Power BI.

Inputs (outputs/tables): rq2_who_table.csv, rq2_merchant_centrality.csv, rq2_centrality_tests.csv,
    rq2_tie_weight_check.csv, dataset_summary.csv, rq1_merchant_concentration.csv (colour scale of the map)
Outputs: powerbi/assets/bg_rq2.png, img_rq2_map.png, preview_rq2.png
         powerbi/data/rq2_cards_dash.csv, rq2_who_dash.csv, rq2_groups_dash.csv
         powerbi/measures/rq2_measures.tmdl
Every number drawn comes from the CSVs; every claim in a title, card or caption is asserted.
Run from the repository root:  python powerbi/scripts/make_rq2_assets.py
"""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
from matplotlib.colors import Normalize
from matplotlib.lines import Line2D
from PIL import Image, ImageDraw

from map_draw import draw_map
from network_layout import h0_layout, nonfraud_graph

from make_rq1_assets import C, CATEGORY_LABELS, S, _meas, font, panel, sc, text, wrap
from paths import ASSETS, MEASURES, PBI_DATA, TABLES

rd = lambda f: pd.read_csv(TABLES / f, encoding='utf-8-sig')
WHO = rd('rq2_who_table.csv')
MC = rd('rq2_merchant_centrality.csv').set_index('merchant')
TESTS = rd('rq2_centrality_tests.csv')
DS = rd('dataset_summary.csv').iloc[0]
TW = rd('rq2_tie_weight_check.csv').set_index('weight')          # notebook cell rq6f_
MAX_RATE = rd('rq1_merchant_concentration.csv').fraud_rate.max()
FRAUD_ALL = int(DS.fraud_transactions)

BONF = 0.05 / 3
BRIDGE_T = 0.1
N = len(MC)
N_ALL = int(DS.merchants)
BLUE, GREY, RED, INK = C['blue'], '#98A2B3', '#D92D20', '#101828'
MC['has_fraud'] = (MC.fraud > 0).astype(int)
HAS, NO = MC[MC.has_fraud == 1], MC[MC.has_fraud == 0]

def test(metric, y='has_fraud', control='legit_tx'):
    r = TESTS[(TESTS.metric == metric) & (TESTS.y == y) & (TESTS.control == control)]
    assert len(r) == 1, (metric, y, control)
    return r.iloc[0]

def VERDICT(metric):
    r = test(metric)
    assert bool(r.significant_bonferroni) == (r.p < BONF) and abs(r.bonferroni_alpha - BONF) < 1e-12
    # fixed labels. Tie strength passes the test but RQ2 does not conclude on it (it does not hold with
    # another tie measure, rq2_tie_weight_check.csv). The RQ2 page does not mention RQ3.
    return 'Hint only' if r.p < BONF else 'No evidence'   # was 'Higher'; the gap holds with lift only

# ---------- facts ----------
TOP = WHO.iloc[:10]
EXTRA = WHO.iloc[10:]
BRIDGES = MC[MC.bridge_rank.notna()].sort_values('bridge_rank')
NEXT_BTW = MC.betweenness[MC.betweenness <= BRIDGE_T].max()
OUT_FRAUD_SHARE = 1 - MC.fraud.sum() / FRAUD_ALL
MED = MC.groupby('has_fraud')[['degree', 'w_degree', 'betweenness']].median()   # index 0 = no fraud, 1 = has fraud
MIN_RATE = HAS.fraud_rate.min()
WITHIN = test('w_degree', 'fraud_rate_within_fraud', 'legit_tx')
N_ZERO_BTW = int((MC.betweenness == 0).sum())
ZERO_BY_GROUP = MC[MC.betweenness == 0].groupby('has_fraud').size()

assert N == 44 and N_ALL - N == 6 and len(WHO) == 11 and len(TOP) == 10 and len(BRIDGES) == 3
assert (len(NO), len(HAS)) == (19, 25)
assert [VERDICT(m) for m in ('degree', 'w_degree', 'betweenness')] == ['No evidence', 'Hint only', 'No evidence']
# footnote 3: with Jaccard as the tie measure the gap is gone; lift row = the page's tie strength
assert abs(TW.p['lift'] - test('w_degree').p) < 1e-9 and abs(TW.median_with['lift'] - MED.loc[1, 'w_degree']) < 1e-9
assert TW.p['jaccard'] > 0.05 and not TW.significant['jaccard']
assert abs(TW.median_with['jaccard'] - TW.median_without['jaccard']) < 0.15 * TW.median_without['jaccard']
CHANCE = lambda p: 'unlikely by chance' if p < BONF else 'could be chance'
assert test('degree').p >= BONF and test('w_degree').p < BONF and test('betweenness').p >= BONF
for m in ('degree', 'w_degree', 'betweenness'):               # "both tests give the same conclusion"
    old = test(m, 'fraud_rate', 'legit_tx')
    assert (old.p < BONF) == (test(m).p < BONF), m
assert MED.loc[0, 'degree'] == MED.loc[1, 'degree'] == 9                    # card 1: "same median (9 and 9)"
assert MED.loc[1, 'w_degree'] > MED.loc[0, 'w_degree']                     # card 2: "stronger ties"
BR_RATES = sorted(BRIDGES.fraud_rate)
assert BR_RATES[0] == 0 and BR_RATES[-1] > 0.1                            # card 3: "no common pattern"
assert TOP.is_bridge.sum() == 2 and EXTRA.is_bridge.all()
assert ((MC.fraud_rate > 0) & (MC.fraud_rate < MIN_RATE)).sum() == 0 and round(100 * MIN_RATE, 1) == 1.8
assert WITHIN.p > 0.05 and round(WITHIN.rho, 2) == -0.08 and round(WITHIN.p, 2) == 0.72
assert N_ZERO_BTW == 20 and ZERO_BY_GROUP.tolist() == [10, 10]
assert round(OUT_FRAUD_SHARE, 2) == 0.11
# footnote: fraud merchants at the low end of the links panel are merchants with few legitimate transactions
LOW_LINK = HAS[HAS.degree <= 6]
assert len(LOW_LINK) >= 3 and LOW_LINK.legit_tx.max() < 150

f1 = lambda v: f'{v:.1f}'
fr = lambda v: f'{v:.0%}' if v == 0 else f'{v:.1%}'
fp = lambda p: f'{p:.3f}' if p < 0.01 else f'{p:.2f}'
FMT = {'degree': lambda v: f'{v:.0f}', 'w_degree': f1, 'betweenness': lambda v: f'{v:.3f}'}

# ---------- content ----------
TITLE = 'Central & Bridging Merchants'
SUBTITLE = ('Which merchants occupy central or bridging positions in the network, '
            'and are these merchants more likely to have fraud?')
SOURCE = 'Source: BankSim synthetic data (bs140513_032310.csv)'
CARDS = [  # key, label, accent, big, sub (sub-text is drawn in the background)
    ('links', 'CENTRAL: NUMBER OF LINKS', 'line', VERDICT('degree'),
     f"Merchants with and without fraud have the same median number of links: "
     f"with fraud {MED.loc[1, 'degree']:.0f}, without {MED.loc[0, 'degree']:.0f}"),
    ('ties', 'CENTRAL: TIE STRENGTH', 'line', VERDICT('w_degree'),
     f"Merchants with fraud have stronger ties (median with fraud {f1(MED.loc[1, 'w_degree'])}, "
     f"without {f1(MED.loc[0, 'w_degree'])}), but only when ties are measured with lift."),
    ('bridging', 'BRIDGING: BETWEENNESS', 'line', VERDICT('betweenness'),
     f'{len(BRIDGES)} bridges: {fr(BR_RATES[0])}, {fr(BR_RATES[1])} and {fr(BR_RATES[2])} fraud, no common pattern'),
]
TITLES = {
    'A': f'Central and bridging merchants in the network of {N} merchants',
    'B': f'Who they are: 10 most-connected merchants and the {len(BRIDGES)} bridges',
    'C': 'Links and bridging: no evidence. Tie strength: hint only. Do these merchants form a group?',
}
SUBS = {
    'A': (f'Each circle is a merchant ({N}). Link = the two merchants share significantly more customers than chance '
          '(legitimate transactions only).'),
    'B': ('Links = number of links (degree). Tie strength = sum of the strengths of its links (weighted degree). '
          'Bridge score = share of shortest paths between other merchants that pass through it (betweenness); '
          f'above {BRIDGE_T} = bridge (next highest {NEXT_BTW:.3f}).'),
    'C': ('Each dot is a merchant; black bar = median (raw). The question: among merchants with a similar number of '
          'legitimate transactions, do those with fraud (red) rank higher or lower than those without? '
          'Partial rank correlation; p = chance of a gap this large if position were unrelated to fraud; '
          f'three tests, so p < {BONF:.4f} (0.05 / 3) counts.'),
}
NOTE_B = (f'(bridge) marks the {len(BRIDGES)} bridges ({int(TOP.is_bridge.sum())} of the {len(BRIDGES)} bridges are also '
          f'among the 10 most-connected). Of all {N} merchants, {len(HAS)} ({len(HAS) / N:.0%}) have fraud.')
FOOT_C = [
    (f'Among the {len(HAS)} merchants with fraud, tie strength is not related to how much fraud '
     f'(rank correlation {WITHIN.rho:.2f}, p = {WITHIN.p:.2f}).').replace('-0.', '−0.'),
    f'The {N_ALL - N} merchants outside the network are not included ({OUT_FRAUD_SHARE:.0%} of fraud).',
    'Tie strength is measured with lift; with another measure (Jaccard) the gap disappears (Validation).',
]
# key, title, metric, y max, y step
DOTS = [
    ('degree', 'Central: number of links (degree)', 'degree', 20, 5),
    ('w_degree', 'Central: tie strength (weighted degree)', 'w_degree', 70, 10),
    ('betweenness', 'Bridging: betweenness', 'betweenness', 0.6, 0.1),
]
for key, _, metric, ymax, _ in DOTS:
    assert MC[metric].max() <= 0.95 * ymax and MC[metric].min() >= 0, key        # no dot touches the top edge
GROUPS = [('No fraud', 1, NO), ('Has fraud', 2, HAS)]
BAR_HALF = 0.45                             # half length of the median bars, x units (group centres 1 apart)

# ---------- layout (logical px; the same numbers go into Power BI) ----------
PAGE_W, M, GAP, PAD = 1280, 32, 16, 12
CONTENT_W = PAGE_W - 2 * M
CARD_Y, CARD_H, CARD_GAP = 88, 120, 14
CARD_W = (CONTENT_W - CARD_GAP * (len(CARDS) - 1)) / len(CARDS)
ROW2_Y, ROW2_H = CARD_Y + CARD_H + GAP, 580
ROW3_Y = ROW2_Y + ROW2_H + GAP
A_W = 640                                   # map panel (widened); table panel gets the rest
TABLE_H = 400                               # table visual height (11 rows + header); the note follows right below
F_TITLE, F_SUB, F_CAP = font('semibold', 12), font('regular', 9), font('italic', 8.5)
DOT_H = 300                                 # plot height of each scatter
SUB_HEAD_H, LABEL_H = 62, 40                # sub-panel title + median/p + verdict; group labels below

def header_lines(key, w):
    return wrap(TITLES[key], F_TITLE, w - 40), wrap(SUBS[key], F_SUB, w - 40)

def header_height(key, w):
    tl, sl = header_lines(key, w)
    return 24 + 19 * (len(tl) - 1) + 20 + 15 * (len(sl) - 1) + 22

FOOT_C_LINES = [l for para in FOOT_C for l in wrap(para, F_CAP, CONTENT_W - 40)]
ROW3_H = header_height('C', CONTENT_W) + SUB_HEAD_H + DOT_H + LABEL_H + 15 * len(FOOT_C_LINES) + 10 + PAD
PAGE_H = int(np.ceil(ROW3_Y + ROW3_H + M))
PANELS = {
    'A': dict(x=M, y=ROW2_Y, w=A_W, h=ROW2_H),
    'B': dict(x=M + A_W + GAP, y=ROW2_Y, w=CONTENT_W - A_W - GAP, h=ROW2_H),
    'C': dict(x=M, y=ROW3_Y, w=CONTENT_W, h=ROW3_H),
}

def inner(key):
    p = PANELS[key]
    hh = header_height(key, p['w'])
    return p['x'] + PAD, p['y'] + hh, p['w'] - 2 * PAD, p['h'] - hh - PAD

NOTE_B_LINES = wrap(NOTE_B, F_CAP, PANELS['B']['w'] - 40)
SUB_W = (inner('C')[2] - 2 * GAP) / 3
DOT_Y0 = inner('C')[1] + SUB_HEAD_H
X_LO, X_HI = 0.4, 2.6                      # scatter x range in Power BI; group centres at 1 and 2
# Calibrated on a Power BI screenshot (zoom 110%, scatter 387 x 300): gridline 0.6 / 20 sits 22 px below the
# visual's top edge, the 0 line 25 px above its bottom edge; plot area starts 39 px from the left and ends 16 px before the right edge.
Y_AXIS_W, X_PAD_R = 39, 16
PLOT_PAD_T, PLOT_PAD_B = 22, 25
MAP_RATIO = 1.18                           # same frame ratio as img_rq1_h0.png / fig_rq2_map.png

def a_image():
    x, y, w, h = inner('A')
    ih = min(h, w / MAP_RATIO)
    iw = ih * MAP_RATIO
    return x + (w - iw) / 2, y, iw, ih

def boxes():
    b = {'A image': a_image()}
    x, y, w, h = inner('B')
    assert TABLE_H + 15 * len(NOTE_B_LINES) + 8 <= h, 'table + note do not fit in panel B'
    b['B table'] = (x, y, w, TABLE_H)
    x0 = inner('C')[0]
    for k, d in enumerate(DOTS):
        b[f'C {d[0]}'] = (x0 + k * (SUB_W + GAP), DOT_Y0, SUB_W, DOT_H)
    return b

BOX = boxes()

def card_box(i):
    return M + i * (CARD_W + CARD_GAP), CARD_Y, CARD_W, CARD_H

def px_x(box, xv):
    x, y, w, h = box
    left, right = x + Y_AXIS_W, x + w - X_PAD_R
    return left + (right - left) * (xv - X_LO) / (X_HI - X_LO)

def px_y(box, yv, ymax):
    x, y, w, h = box
    top, bottom = y + PLOT_PAD_T, y + h - PLOT_PAD_B
    return bottom - (bottom - top) * yv / ymax

def layout_table():
    rows = []
    for i, c in enumerate(CARDS):
        x, y, w, h = card_box(i)
        rows.append((f'Card value: {c[1]}', x + 6, y + 34, w - 12, 46))
    rows += [('A. Image img_rq2_map.png', *BOX['A image']), ('B. Table (who they are)', *BOX['B table'])]
    rows += [(f'C. Scatter {d[0]}', *BOX[f'C {d[0]}']) for d in DOTS]
    return [(n, round(x), round(y), round(w), round(h)) for n, x, y, w, h in rows]

# ---------- dashboard CSVs ----------
def who_dash():
    out = WHO.copy()
    out['category_display'] = [CATEGORY_LABELS[c] + (' (bridge)' if b else '') for c, b in zip(out.category, out.is_bridge)]
    out['is_bridge'] = out.is_bridge.astype(int)
    out = out.rename(columns={'degree': 'links', 'w_degree': 'tie_strength', 'betweenness': 'bridge_score'})
    assert (out.tie_strength.values == MC.w_degree.reindex(out.merchant).values).all()
    return out[['row_order', 'rank_label', 'merchant', 'category_display', 'is_bridge', 'links', 'tie_strength',
                'bridge_score', 'fraud_rate']]

def jitter(values, centre, bin_w=0.015):
    """Spread dots with (almost) the same value sideways, deterministically (bin_w = value range of one row)."""
    v = np.asarray(values)
    order = np.argsort(v, kind='stable')
    xs = np.full(len(v), float(centre))
    bins = np.floor(v / bin_w).astype(int)
    for bval in np.unique(bins):
        idx = [i for i in order if bins[i] == bval]
        n = len(idx)
        step = min(0.06, 0.7 / max(n, 1))
        for j, i in enumerate(idx):
            xs[i] = centre + (j - (n - 1) / 2) * step
    return xs

def groups_dash():
    rows = []
    for p_order, (key, title, metric, ymax, _) in enumerate(DOTS, 1):
        for g_order, (grp, centre, part) in enumerate(GROUPS, 1):
            part = part.sort_index()
            for (m, r), xv in zip(part.iterrows(), jitter(part[metric].values, centre, bin_w=ymax / 50)):
                label = (f'{CATEGORY_LABELS[r.category]} (bridge): {fr(r.fraud_rate)}'
                         if pd.notna(r.bridge_rank) and key == 'betweenness' else '')
                rows.append(dict(panel=key, panel_order=p_order, merchant=m, category_label=CATEGORY_LABELS[r.category],
                                 group=grp, group_order=g_order, x=xv, y=r[metric], fraud_rate=r.fraud_rate, label=label))
            assert part[metric].median() == MED.loc[int(grp == 'Has fraud'), metric]   # the median bar is drawn in the background
    out = pd.DataFrame(rows)
    out.insert(0, 'point_id', range(1, len(out) + 1))
    assert out.groupby('panel').size().tolist() == [N, N, N]
    assert (out.label != '').sum() == 3
    return out

def cards_dash():
    return pd.DataFrame([dict(card=k, card_order=i, big=big, sub=sub)
                         for i, (k, _, _, big, sub) in enumerate(CARDS, 1)])

# ---------- map image (unchanged design) ----------
def render_map(path, w, h):
    """Dashboard version of fig_rq2_map.png (notebook cell rq2c_): same drawing function (map_draw.py), drawn on a small
    canvas (w/100 x h/100 inches, 400 dpi) so labels stay readable at panel size."""
    H0 = nonfraud_graph(notebook_order=True)
    info = draw_map(path, (w / 100, h / 100), 400, H0, h0_layout(), MC, TOP.merchant.tolist(), BRIDGES.index.tolist(),
                    lambda m: f'{CATEGORY_LABELS[BRIDGES.loc[m, "category"]]} (bridge)',
                    MAX_RATE, K=6.0, fs=7, u=0.57)
    assert (info['n_nodes'], info['n_edges'], info['n_grey']) == (44, 205, 19) and len(NO) == 19
    return info

# ---------- bridge labels (drawn in the background, with leader lines) ----------
F_LBL = font('regular', 8)
tw = lambda s, f=F_LBL: _meas.textlength(s, font=f) / S

def bridge_labels():
    """Return [(label, dot_xy, text_anchor_xy, anchor)] in page px for the betweenness panel; asserts no overlap."""
    box = BOX['C betweenness']
    gd = groups_dash()
    pts = gd[(gd.panel == 'betweenness') & (gd.label != '')].set_index('merchant')
    ymax = 0.6
    right = box[0] + box[2] - 10
    place = {  # merchant -> (label y value, side)
        'M151143676': (0.575, 'right'),     # Bars & Restaurants (has fraud, 0.498): above the dots
        'M1198415165': (0.35, 'right'),     # Wellness & Beauty (has fraud, 0.489): below, right-aligned
        'M348934600': (0.55, 'axis'),       # Transportation (no fraud, 0.478): above its dot, text from the plot's left
        # edge: 'dot - 14 px' would overlap the Bars & Restaurants label; the dot lies under the text
        # label heights sit half-way between the 0.1 gridlines, so Power BI gridlines do not strike through them
    }
    out, rects = [], []
    for m, (ly, side) in place.items():
        r = pts.loc[m]
        dot = (px_x(box, r.x), px_y(box, r.y, ymax))
        ty = px_y(box, ly, ymax)
        w = tw(r.label)
        if side == 'right':
            tx = right; x0, x1 = tx - w, tx
        elif side == 'axis':
            tx = box[0] + Y_AXIS_W + 2; x0, x1 = tx, tx + w
            assert x0 + 6 <= dot[0] <= x1 - 6 and ty < dot[1] - 15, ('leader not vertical / label not above', m)
        else:
            tx = dot[0] - 14; x0, x1 = tx, tx + w
        assert box[0] + Y_AXIS_W + 2 <= x0 and x1 <= box[0] + box[2], (m, x0, x1)
        rects.append((x0, ty - 7, x1, ty + 7))
        out.append((r.label, dot, (tx, ty), 'rm' if side == 'right' else 'lm'))
    # no label over another label, and no label over any dot
    for i in range(len(rects)):
        for j in range(i + 1, len(rects)):
            a, b = rects[i], rects[j]
            assert a[2] < b[0] or b[2] < a[0] or a[3] < b[1] or b[3] < a[1], 'bridge labels overlap'
    for _, r in gd[(gd.panel == 'betweenness') & (gd.group != 'Median')].iterrows():
        cx, cy = px_x(box, r.x), px_y(box, r.y, ymax)
        for x0, y0, x1, y1 in rects:
            assert not (x0 - 3 <= cx <= x1 + 3 and y0 - 3 <= cy <= y1 + 3), ('label over a dot', r.merchant)
    return out

ZERO_NOTE = f'{N_ZERO_BTW} merchants at 0 ({ZERO_BY_GROUP.iloc[0]} in each group)'

# ---------- background ----------
def draw_background():
    img = Image.new('RGBA', (PAGE_W * S, PAGE_H * S), C['canvas'])
    d = ImageDraw.Draw(img)
    pill_f = font('bold', 9)
    pw = d.textlength('RQ2', font=pill_f) / S + 16
    d.rounded_rectangle(sc(M, 26, M + pw, 48), 11 * S, fill=C['blue_tint'])
    text(d, (M + pw / 2, 37), 'RQ2', pill_f, C['blue'], 'mm')
    text(d, (M + pw + 12, 37), TITLE, font('semibold', 18), C['ink'], 'lm')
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
        assert len(lines) <= 2, (label, lines)
        for k, line in enumerate(lines):
            text(d, (x + w / 2, y + 90 + 15 * k), line, sf, C['muted'], 'mm')

    for key, p in PANELS.items():
        panel(img, p['x'], p['y'], p['w'], p['h'])
        d = ImageDraw.Draw(img)
        tl, sl = header_lines(key, p['w'])
        yy = p['y'] + 24
        for k, line in enumerate(tl):
            text(d, (p['x'] + 20, yy), line, F_TITLE, C['ink'], 'lm')
            yy += 19 if k < len(tl) - 1 else 0
        yy += 20
        for k, line in enumerate(sl):
            text(d, (p['x'] + 20, yy), line, F_SUB, C['muted'], 'lm')
            yy += 15 if k < len(sl) - 1 else 0

    # B: note under the table
    x, y, w, h = BOX['B table']
    for k, line in enumerate(NOTE_B_LINES):
        text(d, (PANELS['B']['x'] + 20, y + h + 12 + 15 * k), line, F_CAP, C['muted'], 'lm')
    assert y + h + 12 + 15 * len(NOTE_B_LINES) < PANELS['B']['y'] + PANELS['B']['h']

    # C: sub-panel titles, median / p line, verdict, group labels, bridge labels, footnote
    for key, title, metric, ymax, _ in DOTS:
        box = BOX[f'C {key}']
        bx, by, bw, bh = box
        hy = by - SUB_HEAD_H
        text(d, (bx + 8, hy + 10), title, font('semibold', 10), C['ink'], 'lm')
        r = test(metric)
        stat = (f"Median without {FMT[metric](MED.loc[0, metric])}, with {FMT[metric](MED.loc[1, metric])}  ·  "
                f"{CHANCE(r.p)} (p = {fp(r.p)})")
        text(d, (bx + 8, hy + 30), stat, font('regular', 9), C['muted'], 'lm')
        v = VERDICT(metric)
        text(d, (bx + 8, hy + 47), f'→ {v}', font('semibold', 9.5), C['ink'], 'lm')
        assert tw(stat, font('regular', 9)) < bw - 16 and tw(title, font('semibold', 10)) < bw - 16
        for grp, centre, part in GROUPS:
            cx = px_x(box, centre)
            text(d, (cx, by + bh + 12), grp, font('regular', 8.5), C['ink'], 'mm')
            text(d, (cx, by + bh + 27), f'({len(part)} merchants)', font('regular', 8.5), C['muted'], 'mm')
    # gridlines of the betweenness scatter drawn here, under the median bars (Power BI gridlines Off for that visual):
    # the 'No fraud' median (0.000) lies on the 0 line, and a Power BI gridline is drawn over the background
    bb_ = BOX['C betweenness']
    for tv in np.arange(0, 0.6 + 1e-9, 0.1):
        d.line(sc(bb_[0] + Y_AXIS_W, px_y(bb_, tv, 0.6), bb_[0] + bb_[2] - X_PAD_R, px_y(bb_, tv, 0.6)), fill=C['grid'], width=S)
    for key, _, metric, ymax, _ in DOTS:                         # median bars: behind the dots, so no dot is hidden
        box = BOX[f'C {key}']
        for grp, centre, part in GROUPS:
            med = part[metric].median()
            assert med == MED.loc[int(grp == 'Has fraud'), metric]
            yy = px_y(box, med, ymax)
            # half length 0.3 -> 0.45: the row of dots at 0 in the betweenness panel spans +-0.33 and hid the bar
            assert part[metric].sub(med).abs().lt(ymax / 50).sum() == 0 or BAR_HALF > 0.33 + 0.05
            d.rectangle(sc(px_x(box, centre - BAR_HALF), yy - 0.5, px_x(box, centre + BAR_HALF), yy + 0.5), fill=INK)   # 1 px
    bb = BOX['C betweenness']
    for label, (dx, dy), (tx, ty), anchor in bridge_labels():
        x0 = tx if anchor == 'lm' else tx - tw(label)              # leader line ends on the text box edge nearest the dot
        x1 = x0 + tw(label) + (4 if anchor == 'lm' else 0)
        ex = min(max(dx, x0 + 6), x1 - 6)
        ey = ty + 8 if dy > ty else ty - 8
        ln = np.hypot(ex - dx, ey - dy)                            # stop 5 px before the dot centre
        d.line(sc(dx + 5 * (ex - dx) / ln, dy + 5 * (ey - dy) / ln, ex, ey), fill=C['line'], width=S)
        text(d, (tx + 4 if anchor == 'lm' else tx, ty), label, F_LBL, C['ink'], anchor)
    zx, zy = px_x(bb, 1.5), px_y(bb, 0.15, 0.6)
    text(d, (zx, zy), ZERO_NOTE, font('italic', 8), C['muted'], 'mm')
    assert tw(ZERO_NOTE, font('italic', 8)) < bb[2] - Y_AXIS_W - 16
    fy = PANELS['C']['y'] + PANELS['C']['h'] - PAD - 15 * len(FOOT_C_LINES) + 4
    assert fy - 8 > BOX['C degree'][1] + DOT_H + LABEL_H - 6
    for k, line in enumerate(FOOT_C_LINES):
        text(d, (PANELS['C']['x'] + 20, fy + 15 * k), line, F_CAP, C['muted'], 'lm')
    return img

# ---------- preview (approximates the Power BI visuals) ----------
def draw_preview(bg, map_img):
    img = bg.copy()
    d = ImageDraw.Draw(img)
    for i, c in enumerate(CARDS):
        x, y, w, h = card_box(i)
        text(d, (x + w / 2, y + 57), c[3], font('semibold', 24), C['ink'], 'mm')
    x, y, w, h = BOX['A image']
    img.paste(map_img.resize(sc(w, h), Image.LANCZOS), tuple(sc(x, y)))

    # B: table
    wd = who_dash()
    x0, y0, w0, h0 = BOX['B table']
    cols = [('#', 18, 'rm'), ('Category', 30, 'lm'), ('Links', 0.45 * w0, 'rm'), ('Tie strength', 0.58 * w0, 'rm'),
            ('Bridge score', 0.71 * w0, 'rm'), ('Fraud rate', 0.75 * w0, 'lm')]
    hf, cf = font('semibold', 8), font('regular', 8.5)
    for hname, cx, a in cols:
        text(d, (x0 + cx, y0 + 14), hname, hf, C['muted'], a)
    d.line(sc(x0, y0 + 28, x0 + w0, y0 + 28), fill=C['border'], width=S)
    rh = (h0 - 32) / len(wd)
    for k, r in wd.iterrows():
        cy = y0 + 32 + rh * (k + 0.5)
        vals = [r.rank_label, r.category_display, f'{r.links}', f'{r.tie_strength:.1f}', f'{r.bridge_score:.2f}', None]
        for (hname, cx, a), v in zip(cols, vals):
            if hname == 'Fraud rate':
                bwid = 0.22 * w0 * r.fraud_rate
                d.rectangle(sc(x0 + cx, cy - 6, x0 + cx + max(bwid, 1.5), cy + 6), fill=C['coral_light'])
                text(d, (x0 + cx + max(bwid, 1.5) + 4, cy), f'{r.fraud_rate:.1%}', cf, C['ink'], 'lm')
                continue
            color = INK if (hname != 'Category' or r.is_bridge) else '#344054'
            text(d, (x0 + cx, cy), v, font('semibold', 8.5) if (hname == 'Category' and r.is_bridge) else cf, color, a)
        d.line(sc(x0, cy + rh / 2, x0 + w0, cy + rh / 2), fill=C['grid'], width=S)

    # C: two-group scatters
    gd = groups_dash()
    small = font('regular', 8)
    for key, _, metric, ymax, step in DOTS:
        box = BOX[f'C {key}']
        bx, by, bw, bh = box
        for tv in np.arange(0, ymax + 1e-9, step):
            yy = px_y(box, tv, ymax)
            d.line(sc(bx + Y_AXIS_W, yy, bx + bw - X_PAD_R, yy), fill=C['grid'], width=S)
            text(d, (bx + Y_AXIS_W - 6, yy), f'{tv:.1f}' if ymax < 1 else f'{tv:.0f}', small, C['faint'], 'rm')
        for _, r in gd[gd.panel == key].iterrows():
            cx, cy = px_x(box, r.x), px_y(box, r.y, ymax)
            d.ellipse(sc(cx - 3, cy - 3, cx + 3, cy + 3), fill=RED if r.group == 'Has fraud' else GREY)
    return img

# ---------- TMDL ----------
def tmdl():
    T = '\t'
    def item(name, expr, fmt=None):
        lines = expr.strip('\n').split('\n')
        out = ([f"{T*2}measure '{name}' = {lines[0]}"] if len(lines) == 1 else
               [f"{T*2}measure '{name}' = ```"] + [T * 4 + l for l in lines] + [T * 4 + '```'])
        if fmt:
            out.append(f'{T*3}formatString: {fmt}')
        return '\n'.join(out) + '\n'
    cd, wd = 'rq2_cards_dash', 'rq2_who_dash'
    cards = [item(f'RQ2 Big {name}', f'CALCULATE ( MAX ( {cd}[big] ), REMOVEFILTERS ( {cd} ), {cd}[card] = "{key}" )')
             for key, name in (('links', 'Links'), ('ties', 'Ties'), ('bridging', 'Bridging'))]
    who = [item('RQ2 Who Category Color', f'IF ( MAX ( {wd}[is_bridge] ) = 1, "{INK}", "#344054" )')]
    return (f'createOrReplace\n\n{T}ref table {cd}\n\n' + '\n'.join(cards)
            + f'\n{T}ref table {wd}\n\n' + '\n'.join(who))

if __name__ == '__main__':
    who_dash().to_csv(PBI_DATA / 'rq2_who_dash.csv', index=False, encoding='utf-8-sig')
    groups_dash().to_csv(PBI_DATA / 'rq2_groups_dash.csv', index=False, encoding='utf-8-sig')
    cards_dash().to_csv(PBI_DATA / 'rq2_cards_dash.csv', index=False, encoding='utf-8-sig')
    x, y, w, h = BOX['A image']
    map_info = render_map(ASSETS / 'img_rq2_map.png', w, h)
    print(f'Map legend row: {map_info["legend_px"]:.0f} of {map_info["legend_width_px"]:.0f} px used')
    map_img = Image.open(ASSETS / 'img_rq2_map.png').convert('RGB')
    bg = draw_background()
    bg.convert('RGB').save(ASSETS / 'bg_rq2.png', optimize=True)
    draw_preview(bg, map_img).convert('RGB').save(ASSETS / 'preview_rq2.png', optimize=True)
    (MEASURES / 'rq2_measures.tmdl').write_text(tmdl(), encoding='utf-8', newline='\n')
    print(f'Page size: {PAGE_W} x {PAGE_H}')
    for name, x, y, w, h in layout_table():
        print(f'  {name:46s} X={x:5d} Y={y:5d} W={w:5d} H={h:4d}')
