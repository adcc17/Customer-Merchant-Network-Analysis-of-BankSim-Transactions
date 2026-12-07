"""Paper figure (RQ1): cumulative share of fraud vs share of payments, for merchants and customers.
Inputs: outputs/tables/rq1_merchant_concentration.csv, rq1_customer_concentration.csv (written by main.ipynb).
Output: outputs/figures/fig_rq1_concentration_paper.png. Run from the project folder."""
import pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

m = pd.read_csv('outputs/tables/rq1_merchant_concentration.csv', encoding='utf-8-sig').sort_values('rank')
c = pd.read_csv('outputs/tables/rq1_customer_concentration.csv', encoding='utf-8-sig').sort_values('n_customers')
mx = [0] + list(m.cum_tx_share * 100); my = [0] + list(m.cum_fraud_share * 100)
cx = list(c.cum_tx_share * 100); cy = list(c.cum_fraud_share * 100)
fig, ax = plt.subplots(figsize=(6.4, 3.8), dpi=300)
ax.plot([0, 100], [0, 100], color='#94A3B8', lw=1, ls='--', label='No concentration')
ax.plot(cx, cy, color='#1D4ED8', lw=2, label='Customers, ranked by fraud')
ax.plot(mx, my, color='#DC3C3C', lw=2, label='Merchants, ranked by fraud')
r5 = m[m['rank'] == 5].iloc[0]
ax.scatter([r5.cum_tx_share * 100], [r5.cum_fraud_share * 100], color='#DC3C3C', zorder=4, s=25)
ax.annotate('Top 5 merchants:\n59.3% of fraud, 1.31% of payments', (r5.cum_tx_share * 100, r5.cum_fraud_share * 100),
            xytext=(14, 44), fontsize=8, color='#0F1F33', arrowprops=dict(arrowstyle='-', color='#52647A', lw=0.7))
t1 = c[c.point == 'top_1pct'].iloc[0]
ax.scatter([t1.cum_tx_share * 100], [t1.cum_fraud_share * 100], color='#1D4ED8', zorder=4, s=25)
ax.annotate('Top 1% of customers:\n33.4% of fraud, 0.84% of payments', (t1.cum_tx_share * 100, t1.cum_fraud_share * 100),
            xytext=(22, 18), fontsize=8, color='#0F1F33', arrowprops=dict(arrowstyle='-', color='#52647A', lw=0.7))
ax.set_xlim(0, 100); ax.set_ylim(0, 102)
ax.set_xlabel('Cumulative share of payments (%)', fontsize=9); ax.set_ylabel('Cumulative share of fraud (%)', fontsize=9)
ax.spines[['top', 'right']].set_visible(False); ax.grid(color='#D3E0EE', lw=0.6); ax.tick_params(labelsize=8)
ax.legend(fontsize=8, frameon=False, loc='lower right')
fig.tight_layout(); fig.savefig('outputs/figures/fig_rq1_concentration_paper.png', dpi=300)
