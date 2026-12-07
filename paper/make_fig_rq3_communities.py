"""Fig. 3 of the paper: fraud rate of each merchant by Louvain community.
Input: outputs/tables/nodes.csv (written by main.ipynb). Output: outputs/figures/fig_rq3_communities_paper.png
Run from the project folder: python paper/make_fig_rq3_communities.py"""
import numpy as np, pandas as pd, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

n = pd.read_csv('outputs/tables/nodes.csv', encoding='utf-8-sig')
n = n[n.in_nonfraud_backbone]
order = ['Low', 'Mild', 'High-A', 'High-B']
fig, ax = plt.subplots(figsize=(6.4, 3.6), dpi=300)
rng = np.random.default_rng(0)                      # horizontal jitter only
for i, c in enumerate(order):
    g = n[n.cluster_nonfraud == c]
    x = i + rng.uniform(-0.18, 0.18, len(g))
    col = np.where(g.fraud > 0, '#DC3C3C', '#94A3B8')
    ax.scatter(x, g.fraud_rate * 100, s=28 * np.log10(g.tx), c=col, edgecolor='#0F1F33',
               linewidth=0.5, alpha=0.9, zorder=3)
    ax.hlines(g.fraud.sum() / g.tx.sum() * 100, i - 0.32, i + 0.32, color='#0F1F33', lw=2, zorder=4)
    ax.text(i, -12, f'{(g.fraud > 0).sum()} of {len(g)} with fraud', ha='center', va='top',
            fontsize=8, color='#52647A')
ax.set_xticks(range(4)); ax.set_xticklabels(order, fontsize=10)
ax.set_ylabel('Merchant fraud rate (%)', fontsize=9)
ax.set_ylim(-20, 100); ax.set_yticks([0, 20, 40, 60, 80, 100])
ax.spines[['top', 'right']].set_visible(False)
ax.grid(axis='y', color='#D3E0EE', lw=0.6, zorder=0); ax.tick_params(labelsize=8)
fig.tight_layout(); fig.savefig('outputs/figures/fig_rq3_communities_paper.png', dpi=300)
