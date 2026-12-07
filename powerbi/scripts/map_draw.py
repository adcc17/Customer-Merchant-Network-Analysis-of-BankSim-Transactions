"""RQ2 map: the H0 network in the RQ1 colour style, plus rings for "10 most-connected" (blue) and "bridge" (black).

One drawing function, used by the dashboard asset (make_rq2_assets.py, small canvas) and by the notebook figure
fig_rq2_map.png (cell rq2c_, 8 x 7 in), so both look the same.

Encodings
  colour : fraud rate of the merchant (all transactions). 0% = grey; above 0% = light orange -> red -> dark red,
           normalised 0 -> max_rate (0.963, the highest merchant rate, same as the RQ1 figure)
  size   : circle AREA = K x degree (number of links), so the legend circles use exactly the same formula
  rings  : blue = 10 most-connected (area x 1.9), black = bridge (area x 3.2)
Legend : one horizontal row under the map: circle size | blue ring | black ring.
"""
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
from matplotlib.cm import ScalarMappable
from matplotlib.colors import LinearSegmentedColormap, Normalize, to_rgba
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter

GREY = '#98A2B3'
BLUE = '#3B6FE0'
INK = '#101828'
CMAP = LinearSegmentedColormap.from_list('fraud', ['#FDBA74', '#E5484D', '#912018'])
TOP_AREA, BRIDGE_AREA = 1.9, 3.2          # ring area relative to the node it surrounds
SIZE_LEGEND = (3, 9, 15)                  # numbers of links shown in the legend


def draw_map(path, figsize, dpi, H0, pos, mc, top_ids, bridge_ids, bridge_label, max_rate, K, fs, u):
    """mc: DataFrame indexed by merchant with columns degree, fraud_rate.
    K = area per link (pt^2), fs = base font size (pt), u = line-width scale (1 = notebook figure)."""
    nodes = list(H0.nodes())
    xy = np.array([pos[n] for n in nodes])
    deg = mc.degree.reindex(nodes).values.astype(float)
    rate = mc.fraud_rate.reindex(nodes).values
    norm = Normalize(0, max_rate)
    zero = rate == 0
    face = np.where(zero[:, None], np.array(to_rgba(GREY))[None, :], CMAP(norm(rate)))

    fig = plt.figure(figsize=figsize, layout='constrained')
    gs = fig.add_gridspec(2, 1, height_ratios=[1, 0.085])
    ax, lg = fig.add_subplot(gs[0]), fig.add_subplot(gs[1])

    nx.draw_networkx_edges(H0, pos, ax=ax, edgelist=list(H0.edges()), alpha=0.35, width=0.7 * u, edge_color='#98A2B3')
    ax.scatter(xy[:, 0], xy[:, 1], s=K * deg, c=face, edgecolors='black', linewidths=0.5 * u, zorder=3)
    txy = np.array([pos[n] for n in top_ids])
    ax.scatter(txy[:, 0], txy[:, 1], s=K * mc.degree.reindex(top_ids).values * TOP_AREA, facecolors='none',
               edgecolors=BLUE, linewidths=1.6 * u, zorder=4)
    bxy = np.array([pos[n] for n in bridge_ids])
    ax.scatter(bxy[:, 0], bxy[:, 1], s=K * mc.degree.reindex(bridge_ids).values * BRIDGE_AREA, facecolors='none',
               edgecolors=INK, linewidths=2.2 * u, zorder=5)
    for m in bridge_ids:
        ax.annotate(bridge_label(m), pos[m], xytext=(16, 4) if u > 0.8 else (7, 2),
                    textcoords='offset points', fontsize=fs, zorder=6,
                    bbox=dict(boxstyle='round,pad=0.25', fc='white', ec='#999999', lw=0.5 * u))
    cb = fig.colorbar(ScalarMappable(norm=norm, cmap=CMAP), ax=ax, shrink=0.7, pad=0.01, aspect=25)
    cb.set_label('Merchant fraud rate (merchants above 0%)', fontsize=fs)
    cb.set_ticks([0, 0.2, 0.4, 0.6, 0.8])
    cb.ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f'{v:.0%}'))
    cb.ax.tick_params(labelsize=fs - 0.5, width=0.4, length=2)
    cb.outline.set_linewidth(0.4)
    ax.legend(handles=[Line2D([], [], ls='', marker='o', markersize=np.sqrt(K * 6) * 1.2, markerfacecolor=GREY,
                              markeredgecolor='black', markeredgewidth=0.5 * u, label='0% fraud')],
              loc='lower right', frameon=False, fontsize=fs)
    ax.set_axis_off()

    # ---- legend row: circle size | blue ring | black ring (laid out left to right with measured text widths)
    lg.set_axis_off()
    fig.canvas.draw()
    rend = fig.canvas.get_renderer()
    box = lg.get_window_extent(rend)
    px_per_pt = fig.dpi / 72
    cur = [0.0]                                        # cursor, in pixels from the left edge of the legend axes

    def frac(x_px):
        return x_px / box.width

    def put_text(s, weight='normal', color='#344054'):
        t = lg.text(frac(cur[0]), 0.5, s, transform=lg.transAxes, va='center', ha='left', fontsize=fs,
                    fontweight=weight, color=color)
        cur[0] += t.get_window_extent(rend).width + 6 * px_per_pt

    def put_marker(area, **kw):
        d = np.sqrt(area) * px_per_pt
        lg.plot([frac(cur[0] + d / 2)], [0.5], marker='o', ls='', markersize=np.sqrt(area), transform=lg.transAxes,
                clip_on=False, **kw)
        return d

    put_text('Links (circle size)', 'bold')
    for k in SIZE_LEGEND:
        d = put_marker(K * k, markerfacecolor='#F2F4F7', markeredgecolor='black', markeredgewidth=0.5 * u)
        cur[0] += d + 3 * px_per_pt
        put_text(str(k))
    cur[0] += 10 * px_per_pt
    for label, ring_area, color, lw in (('10 most-connected', TOP_AREA, BLUE, 1.6 * u), ('Bridge', BRIDGE_AREA, INK, 2.2 * u)):
        a0 = K * 6                                     # a small node (6 links) with the ring around it
        dr = put_marker(a0 * ring_area, markerfacecolor='none', markeredgecolor=color, markeredgewidth=lw)
        lg.plot([frac(cur[0] + dr / 2)], [0.5], marker='o', ls='', markersize=np.sqrt(a0), transform=lg.transAxes,
                markerfacecolor=GREY, markeredgecolor='black', markeredgewidth=0.5 * u, clip_on=False)
        cur[0] += dr + 3 * px_per_pt
        put_text(label)
        cur[0] += 10 * px_per_pt
    assert cur[0] <= box.width, f'legend row too wide: {cur[0]:.0f} > {box.width:.0f} px'

    fig.savefig(path, dpi=dpi, facecolor='white')
    plt.close(fig)
    return dict(n_nodes=len(nodes), n_grey=int(zero.sum()), n_edges=H0.number_of_edges(),
                legend_px=cur[0], legend_width_px=box.width)
