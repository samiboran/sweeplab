"""Görev 6 data: 1-minute USDT-M klines (with taker-buy volume) + funding for BTC and the 30 coins in g6/evren.json,
months START..END from data.binance.vision. Output data/1m/<PAIR>_1m.csv.gz (t,o,h,l,c,v,tbv) and
data/1m/<PAIR>_funding.csv.gz (t,rate); rows are appended to data/MANIFEST.csv (sha256 of the uncompressed file),
and the same rows to data/MANIFEST_snapshot.csv the first time (the committed record).
A .npz cache next to each csv (not committed) makes loading fast."""
import concurrent.futures as cf
import gzip
import hashlib
import json
import os
import sys

import numpy as np
import pandas as pd

import download_data as DD

HERE = os.path.dirname(os.path.abspath(__file__))
D1 = os.path.join(HERE, "data", "1m")
EV = json.load(open(os.path.join(HERE, "g6", "evren.json")))
PAIRS = [EV["btc"]] + EV["takipci_adaylari"]
MONTHS = [str(m) for m in pd.period_range(EV["pencere"][0], EV["pencere"][1], freq="M")]


def klines(pair):
    out = os.path.join(D1, f"{pair}_1m.csv.gz")
    if os.path.exists(out):
        return out
    urls = [f"{DD.BASE}/klines/{pair}/1m/{pair}-1m-{m}.zip" for m in MONTHS]
    with cf.ThreadPoolExecutor(6) as ex:
        blobs = list(ex.map(DD.fetch, urls))
    miss = [m for m, b in zip(MONTHS, blobs) if b is None]
    if miss:
        raise RuntimeError(f"{pair} missing months {miss}")
    parts = []
    for b in blobs:
        rows = DD.read_zip(b, 10)
        a = np.array(rows, dtype=object)
        parts.append(pd.DataFrame({"t": a[:, 0].astype("int64"), "o": a[:, 1].astype(float), "h": a[:, 2].astype(float),
                                   "l": a[:, 3].astype(float), "c": a[:, 4].astype(float), "v": a[:, 5].astype(float),
                                   "tbv": a[:, 9].astype(float)}))
    df = pd.concat(parts)
    df.loc[df.t > 10**14, "t"] //= 1000
    df = df.drop_duplicates("t").sort_values("t")
    df.to_csv(out, index=False, compression="gzip")
    return out


def funding(pair):
    out = os.path.join(D1, f"{pair}_funding.csv.gz")
    if os.path.exists(out):
        return out
    urls = [f"{DD.BASE}/fundingRate/{pair}/{pair}-fundingRate-{m}.zip" for m in MONTHS]
    with cf.ThreadPoolExecutor(6) as ex:
        blobs = list(ex.map(DD.fetch, urls))
    rows = [(r[0], r[2]) for b in blobs if b is not None for r in DD.read_zip(b, 3)]
    df = pd.DataFrame(rows, columns=["t", "rate"]).astype({"t": "int64", "rate": float}).drop_duplicates("t").sort_values("t")
    df.to_csv(out, index=False, compression="gzip")
    return out


def one(pair):
    f1, f2 = klines(pair), funding(pair)
    print("ok", pair, flush=True)
    return [f1, f2]


def main():
    os.makedirs(D1, exist_ok=True)
    with cf.ThreadPoolExecutor(4) as ex:
        files = sum(ex.map(one, PAIRS), [])
    man = []
    for f in sorted(files):
        d = pd.read_csv(f)
        h = hashlib.sha256(gzip.open(f).read()).hexdigest()
        man.append(("1m/" + os.path.basename(f), len(d), pd.to_datetime(d.t.iloc[0], unit="ms"),
                    pd.to_datetime(d.t.iloc[-1], unit="ms"), h))
    new = pd.DataFrame(man, columns=["file", "rows", "first", "last", "sha256_uncompressed"])
    for name, first_only in (("MANIFEST.csv", False), ("MANIFEST_snapshot.csv", True)):
        p = os.path.join(HERE, "data", name)
        old = pd.read_csv(p) if os.path.exists(p) else new.iloc[:0]
        if first_only and old.file.str.startswith("1m/").any():
            continue
        pd.concat([old[~old.file.isin(new.file)], new]).sort_values("file").to_csv(p, index=False)
    print("manifest rows added:", len(new))


def load(pair):
    """Fast loader with npz cache. Returns dict of numpy arrays."""
    cache = os.path.join(D1, f"{pair}_1m.npz")
    if not os.path.exists(cache):
        d = pd.read_csv(os.path.join(D1, f"{pair}_1m.csv.gz"))
        np.savez(cache, **{k: d[k].values for k in d.columns})
    z = np.load(cache)
    return {k: z[k] for k in z.files}


if __name__ == "__main__":
    sys.exit(main())
