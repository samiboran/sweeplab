"""Görev 6 universe: BTC + 30 most liquid USDT-M perps by 24h quote volume.

24h volume = quote volume of the latest complete daily kline on data.binance.vision (DAY below).
Eligibility: USDT-margined perp, not a stablecoin/index, and 1-minute history covering the
whole test window (START_MONTH..END_MONTH) so both halves exist for every coin.
Note (bias): ranking by TODAY's volume is a hindsight choice (survivors that are liquid now);
it only fixes WHICH coins are studied, not any signal.
Writes g6/evren.csv (all ranked candidates) and g6/evren.json (chosen list)."""
import concurrent.futures as cf
import io
import json
import os
import re
import urllib.request
import zipfile

import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "g6")
DAY = "2026-12-12"
START_MONTH, END_MONTH = "2023-12", "2026-11"
LIST = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix=data/futures/um/daily/klines/"
STABLE = {"USDC", "FDUSD", "TUSD", "BUSD", "USDP", "DAI", "USDE", "EUR", "BTCDOM", "DEFI", "XAU", "XAG", "PAXG", "XAUT"}


def get(url):
    for _ in range(4):
        try:
            with urllib.request.urlopen(url, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
        except Exception:
            pass
    return None


def symbols():
    out, marker = [], ""
    while True:
        x = get(LIST + (f"&marker={marker}" if marker else "")).decode()
        out += re.findall(r"<Prefix>data/futures/um/daily/klines/([^/]+)/</Prefix>", x)
        m = re.search(r"<NextMarker>data/futures/um/daily/klines/([^<]+)</NextMarker>", x)
        if "<IsTruncated>true" not in x or not m:
            return out
        marker = "data/futures/um/daily/klines/" + m.group(1)


def qvol(pair):
    b = get(f"https://data.binance.vision/data/futures/um/daily/klines/{pair}/1d/{pair}-1d-{DAY}.zip")
    if b is None:
        return None
    z = zipfile.ZipFile(io.BytesIO(b))
    rows = [l.split(",") for l in z.read(z.namelist()[0]).decode().splitlines() if l[:1].isdigit()]
    return float(rows[0][7]) if rows else None


def has(pair, month):
    req = urllib.request.Request(f"https://data.binance.vision/data/futures/um/monthly/klines/{pair}/1m/{pair}-1m-{month}.zip", method="HEAD")
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return r.status == 200
    except Exception:
        return False


def main():
    os.makedirs(OUT, exist_ok=True)
    pairs = [p for p in symbols() if p.endswith("USDT") and "_" not in p]
    with cf.ThreadPoolExecutor(16) as ex:
        vols = list(ex.map(qvol, pairs))
    df = pd.DataFrame(dict(pair=pairs, qvol=vols)).dropna().sort_values("qvol", ascending=False)
    df["base"] = df.pair.str[:-4]
    df = df[~df.base.isin(STABLE)].reset_index(drop=True)
    top = df.head(200).copy()
    months = [str(m) for m in pd.period_range(START_MONTH, END_MONTH, freq="M")]
    with cf.ThreadPoolExecutor(32) as ex:   # every month must exist (no delist/relist gap, e.g. ticker reuse)
        got = list(ex.map(lambda pm: has(*pm), [(p, m) for p in top.pair for m in months]))
    top["ay_sayisi"] = [sum(got[i * len(months):(i + 1) * len(months)]) for i in range(len(top))]
    top["uygun"] = top.ay_sayisi == len(months)
    top["sira"] = range(1, len(top) + 1)
    top.to_csv(os.path.join(OUT, "evren.csv"), index=False)
    alts = [p for p in top[top.uygun].pair if p != "BTCUSDT"][:30]
    skipped = top[(~top.uygun) & (top.sira <= top[top.pair.isin(alts)].sira.max())]
    json.dump(dict(gun=DAY, pencere=[START_MONTH, END_MONTH], btc="BTCUSDT", takipci_adaylari=alts,
                   elenen_kisa_gecmis=skipped.pair.tolist()), open(os.path.join(OUT, "evren.json"), "w"), indent=1)
    print(len(pairs), "pairs;", alts, "\nskipped:", skipped.pair.tolist())


if __name__ == "__main__":
    main()
