"""Görev 8 data: 15m USDT-M klines (data.binance.vision, delisted included) for every coin of the Test A universe,
only for the months it is in the universe plus the month before (indicator warm-up).
Output data/15m/<PAIR>.csv.gz (t,o,h,l,c). Big data -> gitignored; data/MANIFEST_gorev8.csv (committed) has sha256."""
import concurrent.futures as cf
import gzip
import hashlib
import os

import pandas as pd

import zayif_data as ZD
import gorev6_universe as U

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "data", "15m")


def months_needed():
    E = pd.read_csv(os.path.join(HERE, "zayif", "A_evren.csv.gz"), usecols=["day", "coin"])
    E["m"] = pd.to_datetime(E.day, unit="ms").dt.to_period("M")
    need = {}
    for c, g in E.groupby("coin"):
        ms = set(g.m) | {m - 1 for m in g.m}
        need[c] = sorted(str(m) for m in ms)
    return need


def one(item):
    pair, months = item
    out = os.path.join(D, f"{pair}.csv.gz")
    if os.path.exists(out):
        return pair, "var"
    rows, miss = [], []
    for m in months:
        b = U.get(f"{ZD.BASE}data/futures/um/monthly/klines/{pair}/15m/{pair}-15m-{m}.zip")
        if b is None:
            miss.append(m)
            continue
        rows += [(int(r[0]), r[1], r[2], r[3], r[4]) for r in ZD.zrows(b)]
    df = pd.DataFrame(rows, columns=["t", "o", "h", "l", "c"])
    df.loc[df.t > 10**14, "t"] //= 1000
    df.astype({"o": float, "h": float, "l": float, "c": float}).drop_duplicates("t").sort_values("t").to_csv(out, index=False, compression="gzip")
    return pair, f"{len(months)} ay, eksik {miss}" if miss else f"{len(months)} ay"


def main():
    os.makedirs(D, exist_ok=True)
    need = months_needed()
    with cf.ThreadPoolExecutor(32) as ex:
        for i, (p, s) in enumerate(ex.map(one, need.items())):
            print(i, p, s, flush=True)
    man = []
    for f in sorted(os.listdir(D)):
        raw = gzip.open(os.path.join(D, f)).read()
        man.append((f, raw.count(b"\n") - 1, hashlib.sha256(raw).hexdigest()))
    pd.DataFrame(man, columns=["file", "rows", "sha256_uncompressed"]).to_csv(os.path.join(HERE, "data", "MANIFEST_gorev8.csv"), index=False)
    print("manifest", len(man))


if __name__ == "__main__":
    main()
