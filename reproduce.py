"""Rebuild every result of the project and compare it with the committed files.

    python reproduce.py            # download data (if needed), run everything, then compare with checksums.sha256
    python reproduce.py --check    # only compare the files on disk with checksums.sha256
    python reproduce.py --write-checksums   # (maintainers) record the current files in checksums.sha256

Steps: data/download_data.py -> main.ipynb (PYTHONHASHSEED=0) -> powerbi/scripts/make_*_assets.py ->
powerbi/scripts/make_pbip.py -> paper/make_fig_*.py. Run from the repository root; about 5 minutes.
"""
import hashlib
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SUMS = ROOT / 'checksums.sha256'
TRACKED = ['outputs/tables', 'outputs/figures', 'powerbi/assets', 'powerbi/data', 'powerbi/measures',
           'powerbi/pbip/BankSim.SemanticModel', 'powerbi/pbip/BankSim.Report/StaticResources']
STEPS = [
    [sys.executable, 'data/download_data.py'],
    [sys.executable, '-m', 'jupyter', 'nbconvert', '--to', 'notebook', '--execute', '--inplace', 'main.ipynb'],
    [sys.executable, 'powerbi/scripts/make_rq1_assets.py'],
    [sys.executable, 'powerbi/scripts/make_rq2_assets.py'],
    [sys.executable, 'powerbi/scripts/make_rq3_assets.py'],
    [sys.executable, 'powerbi/scripts/make_validation_assets.py'],
    [sys.executable, 'powerbi/scripts/make_pbip.py'],
    [sys.executable, 'paper/make_fig_rq1_concentration.py'],
    [sys.executable, 'paper/make_fig_rq3_communities.py'],
]


def files():
    for d in TRACKED:
        for p in sorted((ROOT / d).rglob('*')):
            if p.is_file() and '__pycache__' not in p.parts and '.pbi' not in p.parts:
                yield p.relative_to(ROOT).as_posix()


def digest(rel):
    data = (ROOT / rel).read_bytes()
    if rel.endswith(('.csv', '.tmdl', '.json', '.pbism', '.md')):
        data = data.replace(b'\r\n', b'\n')            # same text whatever the line endings of the checkout
    return hashlib.sha256(data).hexdigest()


def check():
    expected = dict(line.split('  ', 1)[::-1] for line in SUMS.read_text(encoding='utf-8').splitlines() if line)
    expected = {k.strip(): v for k, v in expected.items()}
    same, diff, missing = [], [], []
    for rel, h in expected.items():
        if not (ROOT / rel).exists():
            missing.append(rel)
        elif digest(rel) == h:
            same.append(rel)
        else:
            diff.append(rel)
    print(f'{len(same)} of {len(expected)} files identical to the committed results.')
    for name, lst in (('differ', diff), ('missing', missing)):
        for rel in lst:
            print(f'  {name}: {rel}')
    if diff:
        print('Tables (.csv) must match. Images (.png) can differ by a few pixels with other matplotlib, Pillow or font '
              'versions; compare them by eye.')
    return not [r for r in diff + missing if r.endswith('.csv')]


if __name__ == '__main__':
    os.chdir(ROOT)
    if '--write-checksums' in sys.argv:
        SUMS.write_text(''.join(f'{digest(r)}  {r}\n' for r in files()), encoding='utf-8', newline='\n')
        print(f'wrote {SUMS.name}')
        sys.exit(0)
    if '--check' not in sys.argv:
        env = dict(os.environ, PYTHONHASHSEED='0', PYTHONIOENCODING='utf-8')
        for cmd in STEPS:
            print('>', ' '.join(Path(c).name if i == 0 else c for i, c in enumerate(cmd)), flush=True)
            subprocess.run(cmd, check=True, env=env)
    sys.exit(0 if check() else 1)
