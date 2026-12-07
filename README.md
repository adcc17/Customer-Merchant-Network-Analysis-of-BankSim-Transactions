# Mapping digital payment fraud through merchant network analysis (BankSim)

*Tiếng Việt: [README.vi.md](README.vi.md)*

Fraud is usually studied one transaction at a time. This project asks whether merchants that **share customers** show where fraud concentrates. From 594,643 simulated card payments (BankSim), it builds a network of 50 merchants linked by the customers they share in legitimate transactions, measures each merchant's position in that network, finds communities of merchants with the Louvain method, and compares fraud across positions, communities and categories. The results are presented in a four-page Power BI dashboard.

Final individual project, *Research Through Data Visualisation* (FDA, National Economics University). Technique: social and network analytics (community detection with Louvain, supported by centrality measures and network visualisation).

## Research questions and answers

| | Question | Answer in one line |
|---|---|---|
| **RQ1** | How concentrated is fraud across merchants, customers and categories, and where does it fall on the network of merchants linked by customers they share in legitimate transactions? | Highly concentrated: the top 5 merchants hold 59% of fraud on 1.3% of transactions, and the top 1% of customers hold 33% of fraud on 0.8% of transactions. 19 of the 44 merchants on the network have no fraud and hold 94% of transactions; 6 merchants (11% of fraud) have too few legitimate customers to be placed on the network. |
| **RQ2** | Which merchants occupy central or bridging positions in the network, and are these merchants more likely to have fraud? | Number of links and bridging position: no evidence. Tie strength (sum of the lifts of a merchant's links): only a hint, because the gap disappears with another measure of link strength. |
| **RQ3** | Do communities of merchants detected from shared-customer patterns differ in their fraud levels and transaction category profiles? | Yes. Louvain, which never sees fraud data, finds 4 communities: in the Low community 1 of 17 merchants has fraud, outside it 24 of 27. Shuffling community labels among merchants of the same category reaches this gap in only 7 of 20,000 shuffles. Communities only partly follow categories. |
| Validation | Do the results hold when the network is built or measured differently? | 8 checks: 5 held, 1 weaker, 1 changed, 1 lost (the two RQ2 checks). |

Limitations: the data are simulated; the network shows where fraud sits, not why; 6 of 50 merchants (11% of fraud) are outside the network; communities are small (9–17 merchants); a customer with fraud may be a victim or a fraudster.

## The dashboard

| RQ1 | RQ2 |
|---|---|
| ![RQ1](powerbi/assets/preview_rq1.png) | ![RQ2](powerbi/assets/preview_rq2.png) |
| **RQ3** | **Validation** |
| ![RQ3](powerbi/assets/preview_rq3.png) | ![Validation](powerbi/assets/preview_validation.png) |

These are mock-ups drawn by the asset scripts with the real numbers; the Power BI pages match them. See [powerbi/README.md](powerbi/README.md) to open or rebuild the dashboard.

## Method in brief

1. **Data.** BankSim file `bs140513_032310.csv`: 594,643 payments, 4,112 customers, 50 merchants in 15 categories, 7,200 fraud (1.21%). Each merchant has exactly one category. Used columns: customer, merchant, category, amount, fraud.
2. **Network.** Customers and merchants form a two-sided network; projecting it onto merchants links two merchants when they share customers. The raw projection is almost complete (96% of merchant pairs share a customer).
3. **Backbone.** A pair is kept only if it shares significantly more customers than chance: one-sided hypergeometric test with Bonferroni correction (α = 0.01 / 1,225 pairs), lift > 1, edge weight = lift.
4. **No leakage.** The network used for every result (`H0`, 44 merchants, 205 links) is built from **legitimate transactions only**. Built from all transactions, 143 of 344 links (42%) disappear once fraud is removed, so using that network to explain fraud would be circular.
5. **RQ2.** Degree, weighted degree (tie strength) and betweenness on `H0`; outcome = whether a merchant has any fraud; partial rank correlation controlling for legitimate transactions; Bonferroni 0.05/3; permutation p-values.
6. **RQ3.** Louvain (seed 0) on `H0`; communities named afterwards by median fraud rate (Low, Mild, High-A, High-B); regression with size and amount controls, Freedman–Lane permutation, label shuffles within category and within size bands; agreement with category.
7. **Validation.** Looser link thresholds, a network from customers with no fraud only, other link weights (Jaccard, −log p), 50 random starts, removal of each community's largest merchant.

Every key number in the notebook is checked with an `assert`, so a run stops if a result changes.

## Repository structure

```
├── README.md, README.vi.md
├── requirements.txt            Python packages (pinned versions used for the results)
├── reproduce.py                runs the whole pipeline and compares the results with checksums.sha256
├── checksums.sha256            SHA-256 of every result file
├── main.ipynb                  the full analysis (Parts 0–12), English
├── data/
│   ├── download_data.py        downloads the BankSim file and checks its SHA-256
│   └── raw/                    bs140513_032310.csv (not in git; about 48 MB)
├── outputs/
│   ├── tables/                 every CSV written by the notebook
│   └── figures/                every PNG written by the notebook and the paper scripts
├── powerbi/
│   ├── README.md, README.vi.md how to open or rebuild the dashboard
│   ├── BankSim_dashboard.pbix  the dashboard as built
│   ├── pbip/                   the same dashboard as a Power BI project (text)
│   ├── scripts/                asset scripts (backgrounds, images, dashboard CSVs, measures) and make_pbip.py
│   ├── assets/  data/  measures/
└── paper/
    └── make_fig_*.py           figures of the paper (written to outputs/figures/)
```

The notebook's table of contents (first cell) lists which part writes which file.

## Reproduce the results

Requirements: Python 3.14 (3.11+ should work), about 5 minutes, and an internet connection for the data download. The dashboard asset scripts use the Segoe UI fonts of Windows; on another system set `BANKSIM_FONT_DIR` to a folder containing `segoeui.ttf`, `seguisb.ttf`, `segoeuib.ttf` and `segoeuii.ttf`.

```bash
git clone https://github.com/adcc17/Customer-Merchant-Network-Analysis-of-BankSim-Transactions
cd <repository folder>
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python reproduce.py
```

`reproduce.py` downloads the data (and checks its SHA-256), runs the notebook, the four dashboard asset scripts, the Power BI project script and the paper figure scripts, then compares every result file with `checksums.sha256` and prints the files that differ.

To run the steps yourself:

```bash
python data/download_data.py
PYTHONHASHSEED=0 jupyter nbconvert --to notebook --execute --inplace main.ipynb    # PowerShell: $env:PYTHONHASHSEED=0
python powerbi/scripts/make_rq1_assets.py
python powerbi/scripts/make_rq2_assets.py
python powerbi/scripts/make_rq3_assets.py
python powerbi/scripts/make_validation_assets.py
python powerbi/scripts/make_pbip.py
python paper/make_fig_rq1_concentration.py
python paper/make_fig_rq3_communities.py
```

**About exact reproduction**
- All random steps use fixed seeds (Louvain, layouts, bootstraps, permutations).
- `PYTHONHASHSEED=0` fixes the iteration order of Python sets. One file depends on it: `cluster_validation.csv`, whose null-model mean differs in the 15th–16th digit with another hash seed.
- With other versions of networkx, the Louvain partition or the spring layouts can change; `requirements.txt` pins the versions used.
- Images can differ by a few pixels with other matplotlib, Pillow or font versions; the tables should match exactly.

## Data source

BankSim synthetic payment data, file `bs140513_032310.csv` from <https://github.com/prinz-nussknacker/banksim1> (SHA-256 `ae8a3ec9…1187daa`, checked by the notebook). BankSim is described in: E. A. Lopez-Rojas and S. Axelsson, "BankSim: A bank payments simulator for fraud detection research," *26th European Modeling and Simulation Symposium (EMSS)*, 2014.

Because the data are simulated, the results show what the method finds in BankSim; they do not prove how fraud behaves in real payments.

## Paper and slides
The paper (IEEE format) and the presentation slides will be added to this repository.
