"""Download the BankSim data file into data/raw/ and check that it is the exact file used in the project.

Source: https://github.com/prinz-nussknacker/banksim1 (file bs140513_032310.csv, 594,643 rows, about 48 MB).
Run from the repository root:  python data/download_data.py
"""
import hashlib
import sys
import urllib.request
from pathlib import Path

URL = 'https://raw.githubusercontent.com/prinz-nussknacker/banksim1/master/bs140513_032310.csv'
SHA256 = 'ae8a3ec9d0f5bc3bcb5f579b6c32b04c43c53e3ceb5541156a7756c6a1187daa'
DEST = Path(__file__).resolve().parent / 'raw' / 'bs140513_032310.csv'


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


if __name__ == '__main__':
    if DEST.exists() and sha256(DEST) == SHA256:
        print(f'{DEST} is already present and correct.')
        sys.exit(0)
    DEST.parent.mkdir(parents=True, exist_ok=True)
    print(f'Downloading {URL} ...')
    urllib.request.urlretrieve(URL, DEST)
    got = sha256(DEST)
    if got != SHA256:
        sys.exit(f'SHA-256 mismatch: expected {SHA256}, got {got}. The file at the source may have changed.')
    print(f'Saved {DEST} ({DEST.stat().st_size:,} bytes); SHA-256 matches.')
