"""Private (out-of-repo) files: the blind-set answer key and Görev 4 chart identities.
Only their sha256 is committed. Default folder ~/.sweeplab_private (override with KOR_ANAHTAR=<path to key csv>).
Both files are regenerated deterministically: gorev2.py (key), gorev4.py charts (identities)."""
import hashlib
import os

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
KEY = os.environ.get("KOR_ANAHTAR", os.path.expanduser("~/.sweeplab_private/kor_anahtar.csv"))
KEY_HASH = os.path.join(HERE, "etiket", "kor_anahtar.sha256")


def sha(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def write_key(df):
    os.makedirs(os.path.dirname(KEY), exist_ok=True)
    df.to_csv(KEY, index=False)
    with open(KEY_HASH, "w") as f:
        f.write(f"{sha(KEY)}  kor_anahtar.csv (private, not in git; regenerate: python3 gorev2.py)\n")


def read_key():
    if not os.path.exists(KEY):
        raise SystemExit(f"answer key not found at {KEY}: run python3 gorev2.py (deterministic) or set KOR_ANAHTAR")
    want = open(KEY_HASH).read().split()[0]
    got = sha(KEY)
    if got != want:
        raise SystemExit(f"answer key hash mismatch: {got} != committed {want}")
    return pd.read_csv(KEY)
