"""Dashboard assets for page 1 (RQ1: where fraud is concentrated).

Layout (1280 x 1211):
    [ 6 KPI cards ]
    [ A. Merchant Pareto + transaction baseline ][ B. Category table: share of fraud | fraud rate | share of tx ]
    [ C. Legitimate-transaction backbone H0     ][ D. Customer concentration curve                             ]

Outputs:
  powerbi/assets/bg_rq1.png        canvas background (2x scale); titles, captions and legends are drawn here
  powerbi/assets/img_rq1_h0.png    fig_rq1_legit_backbone.png with the outer white margin trimmed (panel C)
  powerbi/assets/preview_rq1.png   mock-up of the finished page with the real numbers
  powerbi/assets/theme_light.json  report theme
  powerbi/data/rq1_category_dash.csv   rq1_category.csv + display label "Category (n)" + sort order

Every number drawn comes from a project CSV (or the raw BankSim file for the customer count).
The other asset scripts import the design tokens and drawing helpers from this file.
Fonts: Segoe UI from C:/Windows/Fonts (set BANKSIM_FONT_DIR to use another folder).
Run from the repository root:  python powerbi/scripts/make_rq1_assets.py
"""
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

from paths import ASSETS, FIGURES, PBI_DATA, RAW, TABLES
S = 2  # render scale

# ---------- design tokens ----------
C = dict(
    canvas='#F4F6FA', card='#FFFFFF', border='#E4E7EC',
    ink='#101828', muted='#667085', faint='#98A2B3', grid='#EEF0F4',
    blue='#3B6FE0', blue_tint='#E8EFFD', coral='#E5484D', coral_tint='#FDECEC',
    line='#344054', coral_light='#F5B5B7',
)
BASELINE = C['blue']          # dashed transaction-baseline line (A and D)
FONT_DIR = Path(os.environ.get('BANKSIM_FONT_DIR', 'C:/Windows/Fonts'))   # Segoe UI fonts
F = dict(regular='segoeui.ttf', semibold='seguisb.ttf', bold='segoeuib.ttf',
         italic='segoeuii.ttf')

def font(kind, pt):
    return ImageFont.truetype(str(FONT_DIR / F[kind]), round(pt * 4 / 3 * S))

# ---------- facts read from the project CSVs (no hand-typed numbers) ----------
CATEGORY_LABELS = {
    'es_sportsandtoys': 'Sports & Toys', 'es_health': 'Health',
    'es_wellnessandbeauty': 'Wellness & Beauty', 'es_travel': 'Travel',
    'es_hotelservices': 'Hotel Services', 'es_leisure': 'Leisure', 'es_home': 'Home',
    'es_hyper': 'Hyper', 'es_otherservices': 'Other Services', 'es_tech': 'Tech',
    'es_barsandrestaurants': 'Bars & Restaurants', 'es_fashion': 'Fashion',
    'es_contents': 'Contents', 'es_food': 'Food', 'es_transportation': 'Transportation',
}
rd = lambda f: pd.read_csv(TABLES / f, encoding='utf-8-sig')
MER = rd('rq1_merchant_concentration.csv').sort_values('rank').reset_index(drop=True)
CAT = rd('rq1_category.csv')
CUS = rd('rq1_customer_concentration.csv').sort_values('pct_customers').reset_index(drop=True)
SUMM = rd('rq1_concentration_summary.csv').set_index(['level', 'milestone'])
LOC = rd('rq1_network_location_summary.csv').set_index('group')
OUT = rd('rq1_outside_h0.csv')
EDGES_H0 = rd('edges_nonfraud.csv')
DS = rd('dataset_summary.csv').iloc[0]

_raw = pd.read_csv(RAW, quotechar="'", usecols=['customer', 'fraud'])
N_CUST = _raw.customer.nunique()
N_CUST_FRAUD = _raw.loc[_raw.fraud == 1, 'customer'].nunique()

N_MERCH = len(MER)
pct0 = lambda v: f'{v:.0%}'
N_PAIRS = N_MERCH * (N_MERCH - 1) // 2          # 1,225 merchant pairs, computed not typed
m5, m10 = SUMM.loc[('merchant', 'top_5')], SUMM.loc[('merchant', 'top_10')]
TRANSPORT = CAT.set_index('category').loc['es_transportation']
LAST_FRAUD_RANK = int(MER.loc[MER.fraud > 0, 'rank'].max())
CUM_TX_AT_LAST = MER.set_index('rank').loc[LAST_FRAUD_RANK, 'cum_tx_share']

CAT = CAT.sort_values(['fraud_share', 'tx'], ascending=[False, False]).reset_index(drop=True)
CAT['category_name'] = CAT.category.map(CATEGORY_LABELS)
CAT['category_label'] = CAT.category_name + ' (' + CAT.n_merchants.astype(str) + ')'
CAT['sort_order'] = np.arange(1, len(CAT) + 1)
TOP2_SHARE = CAT.iloc[:2]
_by_rate = CAT.sort_values('fraud_rate', ascending=False)
TOP2_RATE = _by_rate.iloc[:2]
LEISURE = CAT.set_index('category').loc['es_leisure']

c_mile = {k: SUMM.loc[('customer', k)] for k in ('top_1pct', 'top_5pct', 'top_10pct')}

IN_H0, OUT_H0 = LOC.loc['in_H0'], LOC.loc['outside_H0']
OUT_FRAUD = OUT[OUT.fraud > 0]
N_WORD = {1: 'One', 2: 'Two', 3: 'Three', 4: 'Four', 5: 'Five', 6: 'Six'}
N_LEISURE_OUT = int((OUT.category == 'es_leisure').sum())
N_LEISURE_ALL = int(LEISURE.n_merchants)
EX = 'M732195782'
EX_ROW = MER.set_index('merchant').loc[EX]
EX_DEG = int(((EDGES_H0.source == EX) | (EDGES_H0.target == EX)).sum())
MAX_RATE_MERCH = MER.loc[MER.fraud_rate.idxmax()]
NOFRAUD = MER[MER['rank'] > LAST_FRAUD_RANK]
TRANSPORT_RANKS = MER.loc[MER.category == 'es_transportation', 'rank'].tolist()

# MERCHANTS card subtitle: the mean (11,893) is pulled up by 2 transportation merchants
# MEDIAN: 603.5 -> '#,0' formatting rounds half away from zero in DAX (604); Python's f-string
# rounds half to even, and 604 is even, so both give 604 here (asserted below)
# conclusion line. Network merchants = the nodes of the H0 edge list (no community labels used)
H0_MERCH = set(EDGES_H0.source) | set(EDGES_H0.target)
NET_NOFRAUD = MER[MER.merchant.isin(H0_MERCH) & (MER.fraud == 0)]
c1 = c_mile['top_1pct']
CONCLUSION = (f'Fraud is highly concentrated: the top {int(m5.n)} merchants hold {pct0(m5.fraud_share)} of fraud on '
              f'{m5.tx_share:.1%} of transactions, and the top 1% of customers hold {pct0(c1.fraud_share)} of fraud on '
              f'{c1.tx_share:.1%} of transactions. {len(NET_NOFRAUD)} of the {len(H0_MERCH)} merchants on the network have '
              f'no fraud and hold {pct0(NET_NOFRAUD.tx_share.sum())} of transactions; {int(LOC.loc["outside_H0"].n_merchants)} '
              f'merchants ({pct0(LOC.loc["outside_H0"].fraud_share)} of fraud) cannot be placed on the network.')

MERCH_SUB = f'min {int(MER.tx.min()):,} · median {MER.tx.median():,.0f} · max {int(MER.tx.max()):,}'

# ---------- checks against the expected numbers ----------
def close(a, b, tol):
    return abs(a - b) <= tol

CHECKS = [
    ('Top 5 merchants: fraud share 59.3%', close(m5.fraud_share, 0.593, 5e-4)),
    ('Top 5 merchants: tx share 1.31%', close(m5.tx_share, 0.0131, 5e-5)),
    ('Top 10 merchants: 74.9% / 2.67%', close(m10.fraud_share, 0.749, 5e-4) and close(m10.tx_share, 0.0267, 5e-5)),
    ('Fraud reaches 100% at rank 30', LAST_FRAUD_RANK == 30 and close(MER.cum_fraud_share.iloc[29], 1, 1e-12)),
    ('cum_tx_share at rank 30 = 6.2%', close(CUM_TX_AT_LAST, 0.062, 5e-4)),
    ('Rank 31 is transportation', MER.loc[30, 'category'] == 'es_transportation'),
    ('Sports & toys + health = 51.1% of fraud',
     list(TOP2_SHARE.category) == ['es_sportsandtoys', 'es_health'] and close(TOP2_SHARE.fraud_share.sum(), 0.511, 5e-4)),
    ('Highest rates: leisure, travel', list(TOP2_RATE.category) == ['es_leisure', 'es_travel']),
    ('Leisure 95.0%, 2 merchants, 499 tx',
     close(LEISURE.fraud_rate, 0.950, 5e-4) and LEISURE.n_merchants == 2 and LEISURE.tx == 499),
    ('Transportation 84.9% tx, 0 fraud', close(TRANSPORT.tx_share, 0.849, 5e-4) and TRANSPORT.fraud == 0),
    ('Customers top 1/5/10%: fraud 33.4/55.7/70.0%',
     all(close(c_mile[k].fraud_share, v, 5e-4) for k, v in
         (('top_1pct', .334), ('top_5pct', .557), ('top_10pct', .700)))),
    ('Customers top 1/5/10%: tx 0.84/3.71/7.96%',
     all(close(c_mile[k].tx_share, v, 5e-5) for k, v in
         (('top_1pct', .0084), ('top_5pct', .0371), ('top_10pct', .0796)))),
    ('Customers with fraud 1,483 / 4,112', N_CUST_FRAUD == 1483 and N_CUST == 4112),
    ('Customer CSV milestones = summary CSV',
     all(close(CUS.set_index('point').loc[k, 'cum_fraud_share'], c_mile[k].fraud_share, 1e-12) for k in c_mile)),
    ('In H0: 44 merchants, 89.0% fraud', IN_H0.n_merchants == 44 and close(IN_H0.fraud_share, 0.890, 5e-4)),
    ('Outside H0: 6 merchants, 11.0% fraud, 0.15% tx',
     OUT_H0.n_merchants == 6 == len(OUT) and close(OUT_H0.fraud_share, 0.110, 5e-4)
     and close(OUT_H0.tx_share, 0.0015, 5e-5)),
    ('Outside H0 includes both leisure merchants', N_LEISURE_OUT == N_LEISURE_ALL == 2),
    ('M732195782: 90 legitimate tx, degree 1 in H0', EX_ROW.tx - EX_ROW.fraud == 90 and EX_DEG == 1),
    ('Highest fraud rate (0.963) is outside H0',
     MAX_RATE_MERCH.merchant in set(OUT.merchant) and close(MAX_RATE_MERCH.fraud_rate, 0.963, 5e-4)),
    ('H0 edge list: 205 edges', len(EDGES_H0) == 205),
    ('Merchants in the network: 44 of 50; pairs = 1,225', IN_H0.n_merchants == 44 and N_MERCH == 50 and N_PAIRS == 1225),
    ('Merchants card: min 3, median 603.5 (shown 604), max 299,693',
     MER.tx.min() == 3 and MER.tx.median() == 603.5 and MER.tx.max() == 299693
     and MERCH_SUB == 'min 3 · median 604 · max 299,693'),
    ('Max-tx merchant is transportation; mean 11,893',
     MER.loc[MER.tx.idxmax(), 'category'] == 'es_transportation' and round(MER.tx.mean()) == 11893),
    ('Outside H0: 5 with fraud, 75-96%; 6th has 3 tx and no fraud',
     len(OUT_FRAUD) == 5 and round(OUT_FRAUD.fraud_rate.min() * 100) == 75
     and round(OUT_FRAUD.fraud_rate.max() * 100) == 96
     and (OUT.legit_tx.min(), OUT.legit_tx.max()) == (3, 34)
     and OUT.loc[OUT.fraud == 0, ['tx', 'fraud']].values.tolist() == [[3, 0]]),
    ('Ranks 31-50: 20 merchants, 0 fraud, 93.8% tx',
     len(NOFRAUD) == 20 and NOFRAUD.fraud.sum() == 0 and close(NOFRAUD.tx_share.sum(), 0.938, 5e-4)),
    ('Transportation = ranks 31-32', TRANSPORT_RANKS == [31, 32]),
    ('Conclusion: 19 of 44 network merchants have no fraud and hold 94% of transactions',
     len(H0_MERCH) == 44 and len(NET_NOFRAUD) == 19 and round(100 * NET_NOFRAUD.tx_share.sum()) == 94),
    ('Conclusion: top 5 59% / 1.3%; top 1% customers 33% / 0.8%; 6 outside (11%)',
     CONCLUSION == 'Fraud is highly concentrated: the top 5 merchants hold 59% of fraud on 1.3% of transactions, and the '
                   'top 1% of customers hold 33% of fraud on 0.8% of transactions. 19 of the 44 merchants on the network '
                   'have no fraud and hold 94% of transactions; 6 merchants (11% of fraud) cannot be placed on the network.'),
]

# ---------- content ----------
pct = lambda v, d=0: f'{v:.{d}%}'
TITLE = 'Network Structure & Fraud Concentration'
SUBTITLE = ('How concentrated is fraud across merchants, customers and categories, and where does it fall on the '
            'network of merchants linked by customers they share in legitimate transactions?')
SOURCE = 'Source: BankSim synthetic data (bs140513_032310.csv)'
CARDS = [  # label, accent
    ('TRANSACTIONS', 'blue'), ('FRAUD TRANSACTIONS', 'coral'), ('FRAUD RATE', 'coral'),
    ('CUSTOMERS', 'blue'), ('MERCHANTS', 'blue'), ('FRAUD MERCHANTS', 'coral'),
]
LEG_FRAUD, LEG_TX = 'cumulative share of fraud', 'cumulative share of transactions (baseline)'

TITLES = {
    'A': (f'{int(m5.n)} of {N_MERCH} merchants hold {pct(m5.fraud_share)} of fraud '
          f'but only {pct(m5.tx_share, 1)} of transactions'),
    'B': (f'{TOP2_SHARE.category_name.iloc[0].capitalize()} and {TOP2_SHARE.category_name.iloc[1].lower()} hold '
          f'{pct(TOP2_SHARE.fraud_share.sum())} of fraud on {pct(TOP2_SHARE.tx_share.sum(), 1)} of transactions; '
          f'{TOP2_RATE.category_name.iloc[0].lower()} and {TOP2_RATE.category_name.iloc[1].lower()} '
          'have the highest rates'),
    'C': (f'The network places {int(IN_H0.n_merchants)} of {N_MERCH} merchants, holding '
          f'{pct(IN_H0.fraud_share)} of fraud and {pct(IN_H0.tx_share, 1)} of transactions'),
    'D': (f'{pct(c_mile["top_1pct"].pct_of_units)} of customers hold {pct(c_mile["top_1pct"].fraud_share)} '
          f'of fraud but only {pct(c_mile["top_1pct"].tx_share, 1)} of transactions'),
}
SUBS = {
    'A': f'All {N_MERCH} merchants ranked by fraud count  ·  bars = fraud transactions',
    'B': (f'Merchant count in brackets. Read rates with it: {LEISURE.category_name}\'s {pct(LEISURE.fraud_rate)} '
          f'comes from {int(LEISURE.n_merchants)} merchants and only {pct(LEISURE.tx_share, 2)} of transactions.'),
    'C': ('Built from customer–merchant data: two merchants are linked if they share significantly more '
          'customers than chance (hypergeometric test, Bonferroni '
          f'α = 0.01 / {N_PAIRS:,} pairs), using legitimate transactions only  ·  '
          f'{int(IN_H0.n_merchants)} merchants, {len(EDGES_H0)} edges  ·  '
          'Colour, node size and the shares in the title use all transactions'),
    'D': (f'Customers ranked by fraud count  ·  {N_CUST_FRAUD:,} of {N_CUST:,} customers '
          f'({pct(N_CUST_FRAUD / N_CUST)}) have any fraud. '
          'The data do not say whether a customer with fraud is a victim or the fraudster.'),
}
LEGEND_PANELS = ('A', 'D')
B_COLS = [  # header, field, width (logical px), bar scale max (None = text only)
    ('Category (merchants)', 'category_label', 136, None),
    ('% of all fraud', 'fraud_share', 104, 'max'),
    ('Fraud rate', 'fraud_rate', 100, 1.0),
    ('% of transactions', 'tx_share', 116, None),
]
A_STRIP = (f'Top {int(m5.n)}: {pct(m5.fraud_share, 1)} of fraud, {pct(m5.tx_share, 2)} of transactions'
           f'  ·  Top {int(m10.n)}: {pct(m10.fraud_share, 1)} of fraud, {pct(m10.tx_share, 2)} of transactions'
           f'  ·  Top {LAST_FRAUD_RANK}: 100% of fraud, {pct(CUM_TX_AT_LAST, 1)} of transactions')
A_NOTE = [f'Ranks {LAST_FRAUD_RANK + 1}–{N_MERCH}: no fraud,',
          f'but {pct(NOFRAUD.tx_share.sum(), 1)} of transactions',
          f'(of which {len(TRANSPORT_RANKS)} transportation',
          f'merchants: {pct(TRANSPORT.tx_share, 1)})']
D_NOTE = ['All fraud is reached at',
          f'{pct(N_CUST_FRAUD / N_CUST)} of customers',
          f'({N_CUST_FRAUD:,} with any fraud)']
D_TABLE = [(f'Top {pct(c_mile[k].pct_of_units)} ({int(c_mile[k].n):,} customers)',
            pct(c_mile[k].fraud_share, 1), pct(c_mile[k].tx_share, 2)) for k in c_mile]
CAPTION_C = [
    (f'Not shown: {int(OUT_H0.n_merchants)} merchants',
     f'with only {int(OUT.legit_tx.min())}–{int(OUT.legit_tx.max())} legitimate transactions each. '
     f'{N_WORD[len(OUT_FRAUD)]} of them are {round(OUT_FRAUD.fraud_rate.min() * 100)}–{pct(OUT_FRAUD.fraud_rate.max())} fraud, '
     'so a network built from legitimate transactions cannot place them. '
     f'They hold {pct(OUT_H0.fraud_share, 1)} of fraud and {pct(OUT_H0.tx_share, 2)} of transactions, '
     f'and include both {LEISURE.category_name} merchants, so {LEISURE.category_name} has no node here.'),

    ('Position on the outskirts partly reflects data size.',
     'Positions come from a spring layout: links pull merchants together, so densely linked merchants sit close. '
     'A merchant with few legitimate transactions has few customers, so few of its pairs pass '
     f'the test and it sits on the outskirts partly for that reason. Example: {EX} ({pct(EX_ROW.fraud_rate)} fraud) keeps '
     f'{int(EX_ROW.tx - EX_ROW.fraud)} legitimate transactions and {EX_DEG} link.'),
    ('Colour scale',
     f'Grey: no fraud. Orange to dark red: above 0%, up to {pct(MAX_RATE_MERCH.fraud_rate)} '
     '(highest merchant rate, outside this network).'),
]

# ---------- text helpers ----------
_meas = ImageDraw.Draw(Image.new('RGB', (10, 10)))

def wrap(*args):
    """wrap(s, fnt, width); the older call wrap(d, s, fnt, width) used by make_rq2/rq3 also works."""
    s, fnt, width = args[-3:]
    lines, cur = [], ''
    for word in s.split():
        t = (cur + ' ' + word).strip()
        if _meas.textlength(t, font=fnt) / S <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = word
    return lines + [cur]

def text(d, xy, s, fnt, fill, anchor='la', spacing=0):
    x, y = xy
    if spacing:
        total = sum(d.textlength(ch, font=fnt) for ch in s) / S + spacing * (len(s) - 1)
        if anchor[0] == 'm':
            x -= total / 2
        cx = x * S
        for ch in s:
            d.text((cx, y * S), ch, font=fnt, fill=fill, anchor='l' + anchor[1])
            cx += d.textlength(ch, font=fnt) + spacing * S
        return
    d.text((x * S, y * S), s, font=fnt, fill=fill, anchor=anchor)

F_TITLE, F_SUB = font('semibold', 12), font('regular', 9)
TITLE_LH, SUB_LH, LEG_LH = 19, 15, 18

def header_lines(key, w):
    return wrap(TITLES[key], F_TITLE, w - 40), wrap(SUBS[key], F_SUB, w - 40)

def header_height(key, w):
    t, s = header_lines(key, w)
    h = 24 + TITLE_LH * (len(t) - 1) + 20 + SUB_LH * (len(s) - 1)
    if key in LEGEND_PANELS:
        h += LEG_LH
    return h + 22

# ---------- layout (logical px; the same numbers go into Power BI) ----------
PAGE_W, M, GAP, PAD = 1280, 32, 16, 12
CONTENT_W = PAGE_W - 2 * M
CARD_Y, CARD_H, CARD_GAP = 88, 120, 14
CARD_W = (CONTENT_W - CARD_GAP * (len(CARDS) - 1)) / len(CARDS)
LEFT_W = 720
RIGHT_X, RIGHT_W = M + LEFT_W + GAP, CONTENT_W - LEFT_W - GAP

F_CONCL, CONCL_LH = font('regular', 10), 16              # conclusion line under the 6 cards
CONCL_LINES = wrap(CONCLUSION, F_CONCL, CONTENT_W - 8)
CONCL_Y = CARD_Y + CARD_H + 14
CONCL_H = CONCL_LH * len(CONCL_LINES) + 6
ROW2_Y = CARD_Y + CARD_H + GAP + CONCL_H
HEAD2 = 115   # fixed: panel A is already placed in Power BI; B's table uses any spare header room
assert HEAD2 >= max(header_height('A', LEFT_W), header_height('B', RIGHT_W))
CHART2_H, STRIP_H = 236, 28
ROW2_H = HEAD2 + CHART2_H + STRIP_H + PAD

ROW3_Y = ROW2_Y + ROW2_H + GAP
HEAD3 = 103   # fixed: panel C is already placed in Power BI
HEAD3 = max(HEAD3, header_height('C', LEFT_W), header_height('D', RIGHT_W))   # D subtitle +1 line
assert HEAD3 >= max(header_height('C', LEFT_W), header_height('D', RIGHT_W)), 'row-3 header grew'
IMG_H = 380                                   # network image height on the page
D_TABLE_H = 18 + 16 * len(D_TABLE) + 8
CHART3_H = IMG_H - D_TABLE_H - 8
ROW3_H = HEAD3 + IMG_H + PAD
PAGE_H = ROW3_Y + ROW3_H + M

PANELS = {
    'A': dict(x=M, y=ROW2_Y, w=LEFT_W, h=ROW2_H, head=HEAD2),
    'B': dict(x=RIGHT_X, y=ROW2_Y, w=RIGHT_W, h=ROW2_H, head=HEAD2),
    'C': dict(x=M, y=ROW3_Y, w=LEFT_W, h=ROW3_H, head=HEAD3),
    'D': dict(x=RIGHT_X, y=ROW3_Y, w=RIGHT_W, h=ROW3_H, head=HEAD3),
}

def inner(key):
    p = PANELS[key]
    return p['x'] + PAD, p['y'] + p['head'], p['w'] - 2 * PAD, p['h'] - p['head'] - PAD

# H0 image: trim the outer white margin of the notebook figure (it has no title, so the
# old crop_title() would cut off the size legend instead)
def trim_white(src, dst, margin=24):
    im = Image.open(FIGURES / src).convert('RGB')
    a = np.asarray(im)
    ink = (a < 245).any(axis=2)
    ys, xs = np.where(ink)
    box = (max(xs.min() - margin, 0), max(ys.min() - margin, 0),
           min(xs.max() + margin + 1, im.width), min(ys.max() + margin + 1, im.height))
    im = im.crop(box)
    im.save(ASSETS / dst, optimize=True)
    return im

IMG_H0 = trim_white('fig_rq1_legit_backbone.png', 'img_rq1_h0.png')
IMG_W = round(IMG_H * IMG_H0.width / IMG_H0.height)

def boxes():
    """Visual boxes (x, y, w, h) shared by the preview and the Power BI coordinate table."""
    b = {}
    x, y, w, h = inner('A')
    extra = HEAD2 - header_height('A', LEFT_W)        # A's header is shorter than B's: chart moves up
    b['A chart'] = (x, y - extra, w, CHART2_H + extra)
    x, y, w, h = inner('B')
    spare = HEAD2 - header_height('B', RIGHT_W)       # B's subtitle is shorter now: table moves up
    b['B table'] = (x, y - spare, w, CHART2_H + STRIP_H + spare)   # one table: rows always line up
    assert sum(c[2] for c in B_COLS) == w
    x, y, w, h = inner('C')
    b['C image'] = (x + w - IMG_W, y, IMG_W, IMG_H)          # image on the right,
    b['C caption'] = (x, y, w - IMG_W - 16, IMG_H)           # caption on the left
    x, y, w, h = inner('D')
    b['D chart'] = (x, y, w, CHART3_H)
    b['D table'] = (x, y + CHART3_H + 8, w, D_TABLE_H)
    return b

BOX = boxes()

def card_box(i):
    return M + i * (CARD_W + CARD_GAP), CARD_Y, CARD_W, CARD_H

def layout_table():
    rows = []
    for i, (label, _) in enumerate(CARDS):
        x, y, w, h = card_box(i)
        rows.append((f'Card value: {label}', x + 6, y + 34, w - 12, 50))
        rows.append((f'Card subtitle: {label}', x + 6, y + 84, w - 12, 28))
    rows += [('A. Pareto (line and clustered column)', *BOX['A chart']),
             ('B. Table with data bars', *BOX['B table']),
             ('C. Image img_rq1_h0.png', *BOX['C image']),
             ('D. Line chart: customers', *BOX['D chart'])]
    return [(n, round(x), round(y), round(w), round(h)) for n, x, y, w, h in rows]

# ---------- drawing helpers ----------
def sc(*v):
    return [round(a * S) for a in v]

def panel(img, x, y, w, h, radius=12, accent=None):
    shadow = Image.new('RGBA', img.size, (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle(sc(x, y + 2, x + w, y + h + 2), radius * S,
                                              fill=(16, 24, 40, 22))
    img.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(6 * S)))
    ImageDraw.Draw(img).rounded_rectangle(sc(x, y, x + w, y + h), radius * S, fill=C['card'],
                                          outline=C['border'], width=S)
    if accent:  # 4px strip along the top edge, clipped to the rounded corners
        mask = Image.new('L', img.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle(sc(x, y, x + w, y + h), radius * S, fill=255)
        strip = Image.new('L', img.size, 0)
        ImageDraw.Draw(strip).rectangle(sc(x, y, x + w, y + 4), fill=255)
        img.paste(Image.new('RGBA', img.size, C[accent]), (0, 0), ImageChops.darker(mask, strip))

def dashed(d, x0, y0, x1, y1, color, width=2, dash=6, gap=4):
    """Dashed polyline segment (logical coords)."""
    L = float(np.hypot(x1 - x0, y1 - y0))
    if L == 0:
        return
    t = 0.0
    while t < L:
        t2 = min(t + dash, L)
        a, b = t / L, t2 / L
        d.line(sc(x0 + (x1 - x0) * a, y0 + (y1 - y0) * a, x0 + (x1 - x0) * b, y0 + (y1 - y0) * b),
               fill=color, width=width * S)
        t = t2 + gap

def dashed_poly(d, pts, color, width=2):
    # keep the dash pattern continuous along the polyline
    seg = [(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    for (x0, y0), (x1, y1) in seg:
        dashed(d, x0, y0, x1, y1, color, width)

def draw_legend(d, x, y):
    f = font('regular', 8.5)
    d.line(sc(x, y, x + 22, y), fill=C['line'], width=2 * S)
    text(d, (x + 28, y), LEG_FRAUD, f, C['muted'], 'lm')
    x2 = x + 28 + d.textlength(LEG_FRAUD, font=f) / S + 22
    dashed(d, x2, y, x2 + 22, y, BASELINE, dash=5, gap=3)
    text(d, (x2 + 28, y), LEG_TX, f, C['muted'], 'lm')

def draw_background():
    img = Image.new('RGBA', (PAGE_W * S, PAGE_H * S), C['canvas'])
    d = ImageDraw.Draw(img)
    pill_f = font('bold', 9)
    pw = d.textlength('RQ1', font=pill_f) / S + 16
    d.rounded_rectangle(sc(M, 26, M + pw, 48), 11 * S, fill=C['blue_tint'])
    text(d, (M + pw / 2, 37), 'RQ1', pill_f, C['blue'], 'mm')
    text(d, (M + pw + 12, 37), TITLE, font('semibold', 18), C['ink'], 'lm')
    text(d, (M, 65), SUBTITLE, font('regular', 10.5), '#344054', 'lm')
    text(d, (PAGE_W - M, 37), SOURCE, font('regular', 8.5), C['faint'], 'rm')

    lf = font('semibold', 8)
    for i, (label, accent) in enumerate(CARDS):
        x, y, w, h = card_box(i)
        panel(img, x, y, w, h, accent=accent)
        d = ImageDraw.Draw(img)
        tw = sum(d.textlength(ch, font=lf) for ch in label) / S + 1.2 * (len(label) - 1)
        lx = x + w / 2 - (tw + 12) / 2
        d.ellipse(sc(lx, y + 19, lx + 6, y + 25), fill=C[accent])
        text(d, (lx + 12, y + 22), label, lf, C['muted'], 'lm', spacing=1.2)
    for k, line in enumerate(CONCL_LINES):                    # conclusion line
        text(d, (M + 4, CONCL_Y + CONCL_LH * (k + 0.5)), line, F_CONCL, C['ink'], 'lm')

    for key, p in PANELS.items():
        panel(img, p['x'], p['y'], p['w'], p['h'])
        d = ImageDraw.Draw(img)
        tl, sl = header_lines(key, p['w'])
        yy = p['y'] + 24
        for k, line in enumerate(tl):
            text(d, (p['x'] + 20, yy), line, F_TITLE, C['ink'], 'lm')
            yy += TITLE_LH if k < len(tl) - 1 else 0
        yy += 20
        for k, line in enumerate(sl):
            text(d, (p['x'] + 20, yy), line, F_SUB, C['muted'], 'lm')
            yy += SUB_LH if k < len(sl) - 1 else 0
        if key in LEGEND_PANELS:
            draw_legend(d, p['x'] + 20, yy + LEG_LH)

    # A: milestone strip under the chart
    x, y, w, h = BOX['A chart']
    sf = font('regular', 8)
    assert d.textlength(A_STRIP, font=sf) / S <= w - 16, 'A strip overflows'
    text(d, (x + 8, y + h + STRIP_H / 2 + 2), A_STRIP, sf, C['line'], 'lm')
    # note for the jump of the baseline (empty area right of rank ~33, mid height)
    # position measured on a Power BI screenshot: rank 33 ~ x + 438,
    # 4 lines ~ y + 91 .. y + 145, between the 1,500 and 500 gridlines; no data line passes there
    nf = font('regular', 8)
    nx, ny = x + 438, y + 97      # the 1,000 gridline (~y + 118) falls between lines 2 and 3
    for k, line in enumerate(A_NOTE):
        assert d.textlength(line, font=nf) / S <= 170, 'A note too wide'
        text(d, (nx, ny + k * 14), line, nf, BASELINE if k < 2 else C['muted'], 'lm')

    # C: caption column to the right of the image
    x, y, w, h = BOX['C caption']
    cy = y + 14
    bf, cf = font('semibold', 8.5), font('regular', 8.5)
    for k, (head, body) in enumerate(CAPTION_C):
        if k:
            d.line(sc(x, cy - 6, x + w, cy - 6), fill=C['grid'], width=S)
            cy += 6
        for line in wrap(head, bf, w):
            text(d, (x, cy), line, bf, C['ink'], 'lm'); cy += 15
        for line in wrap(body, cf, w):
            text(d, (x, cy), line, cf, C['muted'], 'lm'); cy += 15
        cy += 10
    assert cy < y + h, f'caption C overflows by {cy - y - h:.0f}px'

    # D: note at the knee of the fraud curve. Position measured on a Power BI
    # screenshot: plot x 0%..100% ~ chart x + 56 .. x + 418; y 100% ~ chart y + 22,
    # 0% ~ chart y + 255. Note sits right of the knee (x ~38%), y ~92%..81%: no line there.
    x, y, w, h = BOX['D chart']
    nf = font('regular', 8)
    for k, line in enumerate(D_NOTE):
        assert d.textlength(line, font=nf) / S <= 130, 'D note too wide'
        text(d, (x + 56 + 0.38 * 362, y + 40 + k * 13), line, nf, C['line'] if k < 2 else C['muted'], 'lm')

    # D: milestone table under the chart
    x, y, w, h = BOX['D table']
    cols = [(x + 8, 'lm'), (x + w * 0.70, 'rm'), (x + w - 8, 'rm')]
    for (cx, a), head in zip(cols, ('Customers ranked by fraud', 'Share of fraud', 'Share of transactions')):
        text(d, (cx, y + 9), head, font('semibold', 8), C['muted'], a)
    d.line(sc(x, y + 18, x + w, y + 18), fill=C['border'], width=S)
    for r, row in enumerate(D_TABLE):
        ry = y + 18 + 8 + r * 16
        for (cx, a), v in zip(cols, row):
            text(d, (cx, ry), v, font('regular', 8.5), C['ink'], a)
    return img

def draw_preview(bg):
    img = bg.copy()
    d = ImageDraw.Draw(img)
    s = DS
    values = [
        (f"{s.transactions:,.0f}", f"Across {s.categories:.0f} categories"),
        (f"{s.fraud_transactions:,.0f}", f"At {s.merchants_with_fraud:.0f} merchants"),
        (f"{s.fraud_rate:.2%}", "Of all transactions"),
        (f"{s.customers:,.0f}", f"~{s.transactions / s.customers:,.0f} transactions each"),
        (f"{s.merchants:,.0f}", MERCH_SUB),
        (f"{s.merchants_with_fraud:,.0f}", f"{s.merchants_with_fraud / s.merchants:.0%} of all merchants"),
    ]
    for i, (v, sub) in enumerate(values):
        x, y, w, h = card_box(i)
        text(d, (x + w / 2, y + 59), v, font('semibold', 24), C['ink'], 'mm')
        text(d, (x + w / 2, y + 97), sub, font('regular', 9), C['muted'], 'mm')

    small, small_b = font('regular', 8), font('semibold', 8)

    def milestone(qx, qy, lab, color, above=True):
        d.ellipse(sc(qx - 4.5, qy - 4.5, qx + 4.5, qy + 4.5), fill=C['card'], outline=color, width=2 * S)
        lf = font('semibold', 9)
        tw = d.textlength(lab, font=lf) / S
        oy = -19 if above else 19
        d.rounded_rectangle(sc(qx - tw / 2 - 6, qy + oy - 8, qx + tw / 2 + 6, qy + oy + 8), 4 * S, fill=color)
        text(d, (qx, qy + oy), lab, lf, '#FFFFFF', 'mm')

    # ---- A. Pareto: 50 columns + cumulative fraud (solid) + cumulative transactions (dashed)
    x0, y0, w0, h0 = BOX['A chart']
    left, right, bottom, top = x0 + 40, x0 + w0 - 40, y0 + h0 - 22, y0 + 14
    fmax = 1800
    for t in range(0, fmax + 1, 450):
        yy = bottom - (bottom - top) * t / fmax
        d.line(sc(left, yy, right, yy), fill=C['grid'], width=S)
        text(d, (left - 6, yy), f'{t:,}', small, C['faint'], 'rm')
        text(d, (right + 6, yy), f'{t / fmax:.0%}', small, C['faint'], 'lm')
    step = (right - left) / N_MERCH
    pf, pt = [], []
    for k, r in MER.iterrows():
        cx = left + step * (k + 0.5)
        if r.fraud > 0:
            d.rectangle(sc(cx - step * 0.34, bottom - (bottom - top) * r.fraud / fmax, cx + step * 0.34, bottom),
                        fill=C['coral'] if r['rank'] <= 5 else C['coral_light'])
        if r['rank'] in (1, 10, 20, 30, 40, 50) or r['rank'] % 5 == 0:
            text(d, (cx, bottom + 10), f"{r['rank']}", small, C['faint'], 'mm')
        pf.append((cx, bottom - (bottom - top) * r.cum_fraud_share))
        pt.append((cx, bottom - (bottom - top) * r.cum_tx_share))
    dashed_poly(d, pt, BASELINE)
    d.line([tuple(sc(*q)) for q in pf], fill=C['line'], width=2 * S, joint='curve')
    for k in (4, 9):
        milestone(*pf[k], pct(MER.cum_fraud_share.iloc[k]), C['line'])

    # ---- B. table: category | share of fraud (data bar) | fraud rate (data bar, 0-100%) | share of tx
    x0, y0, w0, h0 = BOX['B table']
    head_h = 22
    row_h = (h0 - head_h) / len(CAT)
    hf = font('semibold', 8)
    cx = x0
    for head, col, cw, scale in B_COLS:
        right = col != 'category_label'
        text(d, (cx + cw - 6 if right else cx + 6, y0 + head_h / 2), head, hf, C['muted'], 'rm' if right else 'lm')
        vmax = CAT[col].max() if scale == 'max' else scale
        for k, r in CAT.iterrows():
            cy = y0 + head_h + row_h * (k + 0.5)
            if scale is not None and r[col] > 0:
                d.rectangle(sc(cx + 4, cy - row_h * 0.36, cx + 4 + (cw - 8) * r[col] / vmax, cy + row_h * 0.36),
                            fill=C['coral_light'])
            if col == 'category_label':
                text(d, (cx + 6, cy), r[col], small, C['ink'], 'lm')
            else:
                v = f'{r[col]:.2%}' if col == 'tx_share' else f'{r[col]:.1%}'
                text(d, (cx + cw - 6, cy), v, small, C['ink'], 'rm')
        cx += cw
    d.line(sc(x0, y0 + head_h, x0 + w0, y0 + head_h), fill=C['border'], width=S)
    for k in range(1, len(CAT)):
        yy = y0 + head_h + row_h * k
        d.line(sc(x0, yy, x0 + w0, yy), fill=C['grid'], width=S)

    # ---- C. network image
    x, y, w, h = BOX['C image']
    img.paste(IMG_H0.resize(sc(w, h), Image.LANCZOS), tuple(sc(x, y)))

    # ---- D. customer concentration curve
    x0, y0, w0, h0 = BOX['D chart']
    left, right, bottom, top = x0 + 36, x0 + w0 - 10, y0 + h0 - 22, y0 + 28
    for t in (0, .25, .5, .75, 1):
        yy = bottom - (bottom - top) * t
        d.line(sc(left, yy, right, yy), fill=C['grid'], width=S)
        text(d, (left - 6, yy), f'{t:.0%}', small, C['faint'], 'rm')
        xx = left + (right - left) * t
        text(d, (xx, bottom + 10), f'{t:.0%}', small, C['faint'], 'mm')
    X = lambda v: left + (right - left) * v
    Y = lambda v: bottom - (bottom - top) * v
    dashed_poly(d, [(X(a), Y(b)) for a, b in zip(CUS.pct_customers, CUS.cum_tx_share)], BASELINE)
    d.line([tuple(sc(X(a), Y(b))) for a, b in zip(CUS.pct_customers, CUS.cum_fraud_share)],
           fill=C['line'], width=2 * S, joint='curve')
    for k in c_mile:
        r = CUS.set_index('point').loc[k]
        milestone(X(r.pct_customers), Y(r.cum_fraud_share), pct(r.cum_fraud_share), C['line'])
    return img

def theme():
    solid = lambda c: {'solid': {'color': c}}
    return {
        'name': 'BankSim Light',
        'dataColors': [C['blue'], C['coral'], '#12B5A6', '#F5A524', '#7C5CE0',
                       '#5B6B82', '#E87BB0', '#4FB0E8', '#9BC25B', '#C2864A'],
        'background': C['card'], 'foreground': C['ink'], 'tableAccent': C['blue'],
        'good': '#12B76A', 'neutral': '#F5A524', 'bad': C['coral'],
        'maximum': C['coral'], 'center': '#FAD7D8', 'minimum': '#FFFFFF',
        'textClasses': {
            'callout': {'fontSize': 24, 'fontFace': 'Segoe UI Semibold', 'color': C['ink']},
            'title': {'fontSize': 12, 'fontFace': 'Segoe UI Semibold', 'color': C['ink']},
            'header': {'fontSize': 10, 'fontFace': 'Segoe UI Semibold', 'color': C['ink']},
            'label': {'fontSize': 9, 'fontFace': 'Segoe UI', 'color': C['muted']},
        },
        'visualStyles': {
            '*': {'*': {
                # visuals float on the panels drawn in the background image
                'background': [{'show': False}],
                'border': [{'show': False}],
                'dropShadow': [{'show': False}],
                'title': [{'show': False}],
                'categoryAxis': [{'showAxisTitle': False, 'gridlineShow': False,
                                  'labelColor': solid(C['muted']), 'fontSize': 8}],
                'valueAxis': [{'show': False, 'showAxisTitle': False, 'gridlineShow': False}],
                'legend': [{'show': False}],
                'labels': [{'show': True, 'color': solid(C['ink']), 'fontSize': 8}],
            }},
            'page': {'*': {
                'background': [{'color': solid(C['canvas']), 'transparency': 0}],
                'outspace': [{'color': solid(C['canvas']), 'transparency': 0}],
            }},
            'card': {'*': {
                'labels': [{'color': solid(C['ink']), 'fontSize': 24,
                            'fontFamily': 'Segoe UI Semibold'}],
                'categoryLabels': [{'show': False}],
                'wordWrap': [{'show': False}],
            }},
            'clusteredBarChart': {'*': {
                'labels': [{'show': True, 'color': solid(C['ink']), 'fontSize': 8,
                            'labelPosition': 'OutsideEnd'}],
            }},
            'lineClusteredColumnComboChart': {'*': {
                'labels': [{'show': False}],
                'valueAxis': [{'show': True, 'secShow': True, 'showAxisTitle': False,
                               'secShowAxisTitle': False, 'gridlineShow': True,
                               'gridlineColor': solid(C['grid']),
                               'labelColor': solid(C['faint']), 'fontSize': 8,
                               'secLabelColor': solid(C['faint']), 'secFontSize': 8}],
            }},
            'scatterChart': {'*': {
                'categoryAxis': [{'show': True, 'showAxisTitle': True, 'gridlineShow': True,
                                  'gridlineColor': solid(C['grid']), 'labelColor': solid(C['faint']),
                                  'fontSize': 8, 'titleColor': solid(C['muted']), 'titleFontSize': 8}],
                'valueAxis': [{'show': True, 'showAxisTitle': False, 'gridlineShow': True,
                               'gridlineColor': solid(C['grid']), 'labelColor': solid(C['faint']),
                               'fontSize': 8}],
                'labels': [{'show': False}],
                'bubbles': [{'bubbleSize': -10}],
            }},
            'tableEx': {'*': {
                'grid': [{'gridHorizontal': True, 'gridHorizontalColor': solid(C['grid']),
                          'gridVertical': False, 'outlineColor': solid(C['border']),
                          'rowPadding': 6, 'textSize': 10}],
                'columnHeaders': [{'fontColor': solid(C['muted']), 'backColor': solid(C['card']),
                                   'fontFamily': 'Segoe UI Semibold'}],
                'values': [{'fontColorPrimary': solid(C['ink']), 'backColorPrimary': solid(C['card']),
                            'fontColorSecondary': solid(C['ink']), 'backColorSecondary': solid(C['card'])}],
                'total': [{'totals': False}],
            }},
        },
    }

if __name__ == '__main__':
    for name, ok in CHECKS:
        print(f'  [{"OK" if ok else "FAIL"}] {name}')
    assert all(ok for _, ok in CHECKS), 'expected numbers do not match the CSVs'

    cat_out = CAT[['category', 'category_label', 'sort_order', 'n_merchants', 'tx', 'fraud',
                   'fraud_rate', 'fraud_share', 'tx_share']]
    src = rd('rq1_category.csv').set_index('category')
    chk = cat_out.set_index('category')[src.columns.drop('small_n')]
    assert chk.sort_index().equals(src.drop(columns='small_n').sort_index()), 'category values changed'
    cat_out.to_csv(PBI_DATA / 'rq1_category_dash.csv', index=False, encoding='utf-8-sig')

    bg = draw_background()
    bg.convert('RGB').save(ASSETS / 'bg_rq1.png', optimize=True)
    draw_preview(bg).convert('RGB').save(ASSETS / 'preview_rq1.png', optimize=True)
    (ASSETS / 'theme_light.json').write_text(json.dumps(theme(), indent=2), encoding='utf-8')
    print(f'Page size: {PAGE_W} x {PAGE_H}   (image H0: {IMG_W} x {IMG_H})')
    for name, x, y, w, h in layout_table():
        print(f'  {name:40s} X={x:5d} Y={y:5d} W={w:5d} H={h:4d}')
