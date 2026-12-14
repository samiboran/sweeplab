"""Verify a fresh download against the committed snapshot hashes.

download_data.py writes data/MANIFEST.csv for whatever it downloaded;
data/MANIFEST_snapshot.csv is the committed record of the snapshot the
reports were produced from. Every file must match rows, first/last bar and sha256.
"""
import os
import sys

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
snap = pd.read_csv(os.path.join(HERE, "data", "MANIFEST_snapshot.csv")).set_index("file")
new = pd.read_csv(os.path.join(HERE, "data", "MANIFEST.csv")).set_index("file")
bad = 0
for f, r in snap.iterrows():
    if f not in new.index:
        print("MISSING", f); bad += 1; continue
    n = new.loc[f]
    for col in ("rows", "first", "last", "sha256_uncompressed"):
        if str(n[col]) != str(r[col]):
            print("DIFF", f, col, r[col], "->", n[col]); bad += 1
print(f"{len(snap)} files checked, {bad} differences")
sys.exit(1 if bad else 0)
