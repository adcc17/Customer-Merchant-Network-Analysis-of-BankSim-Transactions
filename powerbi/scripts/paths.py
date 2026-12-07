"""Project folders used by the Power BI asset scripts.

    data/raw/            BankSim source file
    outputs/tables/      CSV written by main.ipynb
    outputs/figures/     PNG written by main.ipynb
    powerbi/assets/      dashboard images (bg_*, img_*, preview_*) and theme
    powerbi/data/        CSV made only for the dashboard
    powerbi/measures/    TMDL measure files
"""
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
POWERBI = SCRIPTS.parent
ROOT = POWERBI.parent
RAW = ROOT / 'data' / 'raw' / 'bs140513_032310.csv'
TABLES = ROOT / 'outputs' / 'tables'
FIGURES = ROOT / 'outputs' / 'figures'
ASSETS = POWERBI / 'assets'
PBI_DATA = POWERBI / 'data'
MEASURES = POWERBI / 'measures'
