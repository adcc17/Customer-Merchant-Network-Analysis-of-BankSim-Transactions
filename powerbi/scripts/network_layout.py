"""Shared network layout for dashboard figures.

Rebuilds exactly what main.ipynb does: pair table on all transactions -> full backbone
(lift > 1, hypergeometric p < 0.01 / 1225) -> spring_layout(seed=0). The non-fraud
backbone is read from edges_nonfraud.csv. h0_layout() gives the node positions of every network figure and dashboard image.
"""
import itertools
from pathlib import Path

import networkx as nx
import numpy as np
import pandas as pd
from scipy.stats import hypergeom

# Paths written out here (not imported from paths.py) because main.ipynb loads this file by path.
ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / 'data' / 'raw' / 'bs140513_032310.csv'
TABLES = ROOT / 'outputs' / 'tables'

def rq1_layout():
    df = pd.read_csv(RAW, quotechar="'")
    cm = df[['customer', 'merchant']].drop_duplicates()
    X = pd.crosstab(cm.merchant, cm.customer).clip(upper=1)
    A = X.values.astype(np.int64); mer = list(X.index); N = A.shape[1]
    deg = A.sum(1); C = A @ A.T
    rows = []
    for i, j in itertools.combinations(range(len(mer)), 2):
        c = C[i, j]
        rows.append((mer[i], mer[j], c * N / (deg[i] * deg[j]), hypergeom.sf(c - 1, N, deg[i], deg[j])))
    E = pd.DataFrame(rows, columns=['u', 'v', 'lift', 'p'])
    E_sig = E[(E.lift > 1) & (E.p < 0.01 / len(E))]
    H_main = nx.Graph(); H_main.add_weighted_edges_from(E_sig[['u', 'v', 'lift']].values)
    assert H_main.number_of_edges() == 344
    return nx.spring_layout(H_main, seed=0)

def nonfraud_graph(notebook_order=False):
    """Non-fraud backbone from edges_nonfraud.csv (weight = lift).
    notebook_order=True adds edges in the order main.ipynb builds H0 (merchant pairs in sorted
    order, as itertools.combinations over the sorted crosstab index), so that a seeded
    spring_layout on this graph equals spring_layout(H0, seed) in the notebook. The CSV itself
    is sorted by lift, which would give a different node order and a different layout."""
    en = pd.read_csv(TABLES / 'edges_nonfraud.csv', encoding='utf-8-sig')
    if notebook_order:
        assert (en.source < en.target).all()
        en = en.sort_values(['source', 'target'])
    H0 = nx.Graph(); H0.add_weighted_edges_from(en[['source', 'target', 'lift']].values)
    assert H0.number_of_nodes() == 44 and H0.number_of_edges() == 205
    return H0

def h0_layout():
    """spring_layout(seed=0) computed on the non-fraud backbone itself."""
    return nx.spring_layout(nonfraud_graph(notebook_order=True), seed=0)
