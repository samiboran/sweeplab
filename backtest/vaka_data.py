"""Görev 9 data: LITUSDT and BTCUSDT USDT-M perp klines (5m, 15m, 1h, 4h) + funding from data.binance.vision.
Monthly files 2026-07..2026-11 (Jul/Aug = indicator warm-up), daily files 2026-12-01.. as far as published.
Output data/vaka/<PAIR>_<iv>.csv.gz (t,o,h,l,c,v,qv) and <PAIR>_funding.csv.gz (gitignored);
data/MANIFEST_vaka.csv (committed) has row counts + sha256."""
import gzip
import hashlib
import io
import os

import pandas as pd

import zayif_data as ZD
import gorev6_universe as U

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "data", "vaka")
PAIRS = ["LITUSDT", "BTCUSDT"]
IVS = ["5m", "15m", "1h", "4h"]
MONTHS = ["2026-07", "2026-08", "2026-09", "2026-10", "2026-11"]
DAYS = [d.strftime("%Y-%m-%d") for d in pd.date_range("2026-12-01", "2026-12-14")]


def klines(pair, iv):
    rows, miss = [], []
    urls = [f"{ZD.BASE}data/futures/um/monthly/klines/{pair}/{iv}/{pair}-{iv}-{m}.zip" for m in MONTHS]
    urls += [f"{ZD.BASE}data/futures/um/daily/klines/{pair}/{iv}/{pair}-{iv}-{d}.zip" for d in DAYS]
    for u in urls:
        b = U.get(u)
        if b is None:
            miss.append(u.rsplit("-", 3 if "daily" in u else 2)[-3 if "daily" in u else -2:])
            continue
        rows += [(int(r[0]), r[1], r[2], r[3], r[4], r[5], r[7]) for r in ZD.zrows(b)]
    df = pd.DataFrame(rows, columns=["t", "o", "h", "l", "c", "v", "qv"])
    df.loc[df.t > 10**14, "t"] //= 1000
    df = df.astype({k: float for k in "o h l c v qv".split()}).drop_duplicates("t").sort_values("t")
    return df, miss


def funding(pair):
    rows = []
    for m in MONTHS:
        b = U.get(f"{ZD.BASE}data/futures/um/monthly/fundingRate/{pair}/{pair}-fundingRate-{m}.zip")
        if b is not None:
            rows += [(int(r[0]), float(r[2])) for r in ZD.zrows(b)]
    return pd.DataFrame(rows, columns=["t", "rate"]).drop_duplicates("t").sort_values("t")


def main():
    os.makedirs(D, exist_ok=True)
    for p in PAIRS:
        for iv in IVS:
            df, miss = klines(p, iv)
            df.to_csv(os.path.join(D, f"{p}_{iv}.csv.gz"), index=False, compression="gzip")
            print(p, iv, len(df), pd.to_datetime(df.t.min(), unit="ms"), pd.to_datetime(df.t.max(), unit="ms"), "eksik:", len(miss))
        f = funding(p)
        f.to_csv(os.path.join(D, f"{p}_funding.csv.gz"), index=False, compression="gzip")
        print(p, "funding", len(f), pd.to_datetime(f.t.max(), unit="ms") if len(f) else None)
    man = []
    for f in sorted(os.listdir(D)):
        raw = gzip.open(os.path.join(D, f)).read()
        man.append((f, raw.count(b"\n") - 1, hashlib.sha256(raw).hexdigest()))
    pd.DataFrame(man, columns=["file", "rows", "sha256_uncompressed"]).to_csv(os.path.join(HERE, "data", "MANIFEST_vaka.csv"), index=False)


if __name__ == "__main__":
    main()
