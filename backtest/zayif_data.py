"""Zayıf coin short (ön kayıt c7aa841): data for Test A.
All USDT-margined PERPETUAL symbols ever listed on data.binance.vision (delisted ones included), 1h monthly klines
2020-07..2026-11 (warm-up from mid-2020 for the 90-day listing rule, 30-day volume and 4h EMA50) and monthly funding.
Output data/1h_all/<PAIR>.csv.gz (t,o,h,l,c,qv) and data/1h_all/<PAIR>_funding.csv.gz (t,rate). Big data -> gitignored;
data/MANIFEST_zayif.csv (committed) holds rows and sha256 of every file."""
import concurrent.futures as cf
import gzip
import hashlib
import io
import os
import re
import sys
import zipfile

import pandas as pd

import gorev6_universe as U

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "data", "1h_all")
S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix="
BASE = "https://data.binance.vision/"
M0, M1 = "2020-07", "2026-11"


def listing(prefix, pat):
    out, marker = [], ""
    while True:
        x = U.get(S3 + prefix + (f"&marker={marker}" if marker else "")).decode()
        out += re.findall(pat, x)
        m = re.search(r"<NextMarker>([^<]+)</NextMarker>", x)
        if "<IsTruncated>true" not in x or not m:
            return out
        marker = m.group(1)


def perps():
    s = listing("data/futures/um/monthly/klines/", r"<Prefix>data/futures/um/monthly/klines/([^/]+)/</Prefix>")
    return sorted(x for x in s if re.fullmatch(r"[0-9A-Z]+USDT", x))   # perpetual USDT-M only (no _YYMMDD, no SETTLED)


def zrows(b):
    z = zipfile.ZipFile(io.BytesIO(b))
    return [l.split(",") for l in z.read(z.namelist()[0]).decode().splitlines() if l[:1].isdigit()]


def one(pair):
    out = os.path.join(D, f"{pair}.csv.gz")
    fo = os.path.join(D, f"{pair}_funding.csv.gz")
    if os.path.exists(out) and os.path.exists(fo):
        return pair, "var"
    keys = listing(f"data/futures/um/monthly/klines/{pair}/1h/", r"<Key>(data/futures/um/monthly/klines/[^<]+\.zip)</Key>")
    keys = [k for k in keys if M0 <= k[-11:-4] <= M1]
    rows = []
    for k in keys:
        b = U.get(BASE + k)
        if b is None:
            return pair, f"eksik {k}"
        rows += [(int(r[0]), r[1], r[2], r[3], r[4], r[7]) for r in zrows(b)]
    if not rows:
        return pair, "veri yok"
    df = pd.DataFrame(rows, columns=["t", "o", "h", "l", "c", "qv"])
    df.loc[df.t > 10**14, "t"] //= 1000
    df = df.astype({"o": float, "h": float, "l": float, "c": float, "qv": float}).drop_duplicates("t").sort_values("t")
    df.to_csv(out, index=False, compression="gzip")
    fk = listing(f"data/futures/um/monthly/fundingRate/{pair}/", r"<Key>(data/futures/um/monthly/fundingRate/[^<]+\.zip)</Key>")
    fr = []
    for k in fk:
        if M0 <= k[-11:-4] <= M1:
            b = U.get(BASE + k)
            fr += [(int(r[0]), float(r[2])) for r in zrows(b)] if b else []
    pd.DataFrame(fr, columns=["t", "rate"]).drop_duplicates("t").sort_values("t").to_csv(fo, index=False, compression="gzip")
    return pair, f"{len(keys)} ay"


def main():
    os.makedirs(D, exist_ok=True)
    P = perps()
    print(len(P), "perpetual USDT symbols", flush=True)
    with cf.ThreadPoolExecutor(24) as ex:
        for i, (p, s) in enumerate(ex.map(one, P)):
            if i % 50 == 0 or not s.endswith("ay"):
                print(i, p, s, flush=True)
    man = []
    for f in sorted(os.listdir(D)):
        if f.endswith(".csv.gz"):
            raw = gzip.open(os.path.join(D, f)).read()
            man.append((f, raw.count(b"\n") - 1, hashlib.sha256(raw).hexdigest()))
    pd.DataFrame(man, columns=["file", "rows", "sha256_uncompressed"]).to_csv(os.path.join(HERE, "data", "MANIFEST_zayif.csv"), index=False)
    print("manifest", len(man))


if __name__ == "__main__":
    sys.exit(main())
