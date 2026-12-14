"""Download a fixed snapshot of Binance USDT-M futures klines + funding rates.

Source: https://data.binance.vision (Binance's official public data dump of the
same USDT-M klines that fapi.binance.com/fapi/v1/klines serves; fapi itself is
geo-blocked from the machine this was run on).

Snapshot: every complete month from listing up to END_MONTH (inclusive).
Output: data/<SYMBOL>_<interval>.csv.gz  (open_time_ms,open,high,low,close,volume)
        data/<SYMBOL>_funding.csv.gz      (funding_time_ms,funding_rate)
        data/MANIFEST.csv                 (file, rows, first, last, sha256)
Re-running skips files that already exist, so the same snapshot is reused.
"""
import concurrent.futures as cf
import gzip
import hashlib
import io
import os
import sys
import time
import urllib.request
import zipfile

import pandas as pd

SYMBOLS = ["BTC", "ETH", "SOL", "AVAX", "LINK", "DOGE", "ADA", "XRP", "BNB", "LTC", "DOT"]
INTERVALS = ["5m", "15m", "1h", "4h"]
START_MONTH = "2019-09"
END_MONTH = "2026-11"  # fixed snapshot end (last complete month at run time)
BASE = "https://data.binance.vision/data/futures/um/monthly"
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")


def months():
    p = pd.period_range(START_MONTH, END_MONTH, freq="M")
    return [str(x) for x in p]


def fetch(url, tries=4):
    for i in range(tries):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            time.sleep(2 ** i)
        except Exception:
            time.sleep(2 ** i)
    raise RuntimeError("failed " + url)


def read_zip(blob, ncols):
    z = zipfile.ZipFile(io.BytesIO(blob))
    raw = z.read(z.namelist()[0]).decode()
    lines = [l for l in raw.splitlines() if l and l[0].isdigit()]  # drop header if present
    rows = [l.split(",")[:ncols] for l in lines]
    return rows


def get_klines(sym, iv):
    out = os.path.join(DATA, f"{sym}_{iv}.csv.gz")
    if os.path.exists(out):
        return out
    pair = sym + "USDT"
    urls = [f"{BASE}/klines/{pair}/{iv}/{pair}-{iv}-{m}.zip" for m in months()]
    with cf.ThreadPoolExecutor(8) as ex:
        blobs = list(ex.map(fetch, urls))
    rows = []
    for b in blobs:
        if b is not None:
            rows += read_zip(b, 6)
    df = pd.DataFrame(rows, columns=["t", "o", "h", "l", "c", "v"])
    df["t"] = df["t"].astype("int64")
    df.loc[df.t > 10**14, "t"] //= 1000  # some newer dumps use microseconds
    df = df.drop_duplicates("t").sort_values("t")
    df.to_csv(out, index=False, compression="gzip")
    return out


def get_funding(sym):
    out = os.path.join(DATA, f"{sym}_funding.csv.gz")
    if os.path.exists(out):
        return out
    pair = sym + "USDT"
    urls = [f"{BASE}/fundingRate/{pair}/{pair}-fundingRate-{m}.zip" for m in months()]
    with cf.ThreadPoolExecutor(8) as ex:
        blobs = list(ex.map(fetch, urls))
    rows = []
    for b in blobs:
        if b is not None:
            for r in read_zip(b, 3):
                rows.append((r[0], r[2]))  # calc_time, last_funding_rate
    df = pd.DataFrame(rows, columns=["t", "rate"]).astype({"t": "int64", "rate": float})
    df = df.drop_duplicates("t").sort_values("t")
    df.to_csv(out, index=False, compression="gzip")
    return out


def main():
    os.makedirs(DATA, exist_ok=True)
    files = []
    for s in SYMBOLS:
        for iv in INTERVALS:
            files.append(get_klines(s, iv))
            print("ok", s, iv, flush=True)
        files.append(get_funding(s))
        print("ok", s, "funding", flush=True)
    man = []
    for f in sorted(files):
        d = pd.read_csv(f)
        h = hashlib.sha256(gzip.open(f).read()).hexdigest()
        man.append((os.path.basename(f), len(d), pd.to_datetime(d.t.iloc[0], unit="ms"),
                    pd.to_datetime(d.t.iloc[-1], unit="ms"), h))
    pd.DataFrame(man, columns=["file", "rows", "first", "last", "sha256_uncompressed"]).to_csv(
        os.path.join(DATA, "MANIFEST.csv"), index=False)


if __name__ == "__main__":
    sys.exit(main())
