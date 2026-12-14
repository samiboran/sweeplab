"""Zayıf coin short — Test B runner (fresh data from 2026-12-15). Written BEFORE Test A was run; uses zayif.py unchanged.

Run daily by .github/workflows/zayif-b.yml (main branch), which checks out the frozen code commit, restores the data
cache, runs this script and commits the outputs to the branch `zayif-b-kayit`.

  python3 zayif_b.py --veri DIR --cikti DIR

1. Data: for every USDT-M perpetual on data.binance.vision, 1h klines from 2026-08 (monthly files where published,
   daily files after that) and monthly funding files. Existing files in --veri are kept (cache), only new ones fetched.
   Daily files appear on data.binance.vision about 1-2 days after the day ends; monthly funding after the month ends.
2. Signal log (B_sinyal_kaydi.csv): for every signal day whose 00:00 bar is in the data and that is not yet in the log,
   the day's universe rank, weakness, trend flag and whether it is in the weak 5 are appended with the UTC time of
   this run. Rows are never rewritten: the git history of this file is the forward record.
3. Results: zayif.run("B") on every signal day whose 72h hold is fully inside the data (deterministic recomputation).
   Funding is zero for months whose funding file is not published yet (B_meta.json says up to when funding is real).
   Evaluation per the pre-registration not before 2027-03-15.
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import io
import json
import os
import re
import urllib.request
import zipfile

import numpy as np
import pandas as pd

import zayif as Z

S3 = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?delimiter=/&prefix="
BASE = "https://data.binance.vision/"
FIRST_MONTH = "2026-08"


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


def listing(prefix, pat, start_after=""):
    out, marker = [], start_after
    while True:
        b = get(S3 + prefix + (f"&marker={marker}" if marker else ""))
        if b is None:
            return out
        x = b.decode()
        out += re.findall(pat, x)
        m = re.search(r"<NextMarker>([^<]+)</NextMarker>", x)
        if "<IsTruncated>true" not in x or not m:
            return out
        marker = m.group(1)


def zrows(b):
    z = zipfile.ZipFile(io.BytesIO(b))
    return [l.split(",") for l in z.read(z.namelist()[0]).decode().splitlines() if l[:1].isdigit()]


def perps():
    s = set()
    for kind in ("monthly", "daily"):
        s |= set(listing(f"data/futures/um/{kind}/klines/", rf"<Prefix>data/futures/um/{kind}/klines/([^/]+)/</Prefix>"))
    return sorted(x for x in s if re.fullmatch(r"[0-9A-Z]+USDT", x))


def update(pair, raw):
    """Fetch missing monthly/daily 1h kline zips and monthly funding zips into raw/<pair>/; returns True if any data."""
    d = os.path.join(raw, pair)
    os.makedirs(d, exist_ok=True)
    mk = listing(f"data/futures/um/monthly/klines/{pair}/1h/", r"<Key>(data/futures/um/monthly/klines/[^<]+\.zip)</Key>",
                 f"data/futures/um/monthly/klines/{pair}/1h/{pair}-1h-{FIRST_MONTH}")
    mk = [k for k in mk if k[-11:-4] >= FIRST_MONTH]
    months = {k[-11:-4] for k in mk}
    dk = listing(f"data/futures/um/daily/klines/{pair}/1h/", r"<Key>(data/futures/um/daily/klines/[^<]+\.zip)</Key>",
                 f"data/futures/um/daily/klines/{pair}/1h/{pair}-1h-{FIRST_MONTH}")
    dk = [k for k in dk if k[-14:-7] >= FIRST_MONTH and k[-14:-7] not in months]
    fk = listing(f"data/futures/um/monthly/fundingRate/{pair}/", r"<Key>(data/futures/um/monthly/fundingRate/[^<]+\.zip)</Key>",
                 f"data/futures/um/monthly/fundingRate/{pair}/{pair}-fundingRate-{FIRST_MONTH}")
    fk = [k for k in fk if k[-11:-4] >= FIRST_MONTH]
    for k in mk + dk + fk:
        p = os.path.join(d, os.path.basename(k))
        if not os.path.exists(p):
            b = get(BASE + k)
            if b is not None:
                open(p, "wb").write(b)
    # a daily file whose month now has a monthly file is superseded
    for f in os.listdir(d):
        m = re.fullmatch(rf"{pair}-1h-(\d{{4}}-\d{{2}})-\d{{2}}\.zip", f)
        if m and m.group(1) in months:
            os.remove(os.path.join(d, f))
    return bool(mk or dk)


def assemble(pair, raw, out):
    d = os.path.join(raw, pair)
    rows, fr = [], []
    for f in sorted(os.listdir(d)):
        b = open(os.path.join(d, f), "rb").read()
        if "-1h-" in f:
            rows += [(int(r[0]), r[1], r[2], r[3], r[4], r[7]) for r in zrows(b)]
        elif "fundingRate" in f:
            fr += [(int(r[0]), float(r[2])) for r in zrows(b)]
    if not rows:
        return None
    k = pd.DataFrame(rows, columns=["t", "o", "h", "l", "c", "qv"])
    k.loc[k.t > 10**14, "t"] //= 1000
    k = k.astype({"o": float, "h": float, "l": float, "c": float, "qv": float}).drop_duplicates("t").sort_values("t")
    k.to_csv(os.path.join(out, f"{pair}.csv.gz"), index=False, compression="gzip")
    f = pd.DataFrame(fr, columns=["t", "rate"]).drop_duplicates("t").sort_values("t")
    f.to_csv(os.path.join(out, f"{pair}_funding.csv.gz"), index=False, compression="gzip")
    return int(k.t.max()), int(f.t.max()) if len(f) else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--veri", required=True)
    ap.add_argument("--cikti", required=True)
    a = ap.parse_args()
    raw = os.path.join(a.veri, "raw")
    asm = os.path.join(a.veri, "birlesik")
    os.makedirs(raw, exist_ok=True)
    os.makedirs(asm, exist_ok=True)
    os.makedirs(a.cikti, exist_ok=True)
    Z.OUT = a.cikti
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    P = perps()
    with cf.ThreadPoolExecutor(24) as ex:
        has = dict(zip(P, ex.map(lambda p: update(p, raw), P)))
    ends = {}
    for p in P:
        if has[p]:
            r = assemble(p, raw, asm)
            if r:
                ends[p] = r
    data_end = ends["BTCUSDT"][0] + Z.H                      # end of the last BTC 1h bar in the data
    fund_end = ends["BTCUSDT"][1]
    last_sig = (data_end // Z.DAY) * Z.DAY                    # latest 00:00 whose bar exists (if data_end passed it)
    if data_end - last_sig < Z.H:
        last_sig -= Z.DAY
    start = pd.Timestamp(Z.TEST["B"]["start"]).value // 10**6
    meta = dict(calisma=now, veri_sonu=str(pd.to_datetime(data_end, unit="ms")),
                funding_sonu=str(pd.to_datetime(fund_end, unit="ms")) if fund_end else None, sembol=len(ends))
    # ---- 2. signal log (append-only)
    log_p = os.path.join(a.cikti, "B_sinyal_kaydi.csv")
    log = pd.read_csv(log_p) if os.path.exists(log_p) else pd.DataFrame(columns=["day"])
    if last_sig >= start:
        days = pd.date_range(Z.TEST["B"]["start"], pd.to_datetime(last_sig, unit="ms"), freq="D").as_unit("ms").asi8
        days = [d for d in days if d not in set(log.day.astype("int64"))]
        if days:
            F, nc = Z.build_features("B", asm, np.array(days))
            U = Z.universe(F, "B", nc)
            U["sira"] = U.groupby("day").zayiflik.rank(method="first").astype(int)
            U["zayif5"] = U.sira <= Z.PICK
            new = U[["day", "coin", "qv30", "ret7", "zayiflik", "trend", "sira", "zayif5"]].copy()
            new["tarih"] = pd.to_datetime(new.day, unit="ms").dt.strftime("%Y-%m-%d")
            new["kayit_zamani"] = now
            pd.concat([log, new], ignore_index=True).to_csv(log_p, index=False)
            meta["yeni_sinyal_gunu"] = [str(pd.to_datetime(d, unit="ms").date()) for d in days]
    # ---- 3. results on days whose 72h hold is complete
    last_full = ((data_end - Z.HOLD_H * Z.H) // Z.DAY) * Z.DAY
    if last_full >= start:
        meta["sonuc_son_gun"] = str(pd.to_datetime(last_full, unit="ms").date())
        meta["sonuc"] = Z.run("B", asm, str(pd.to_datetime(last_full, unit="ms").date()))[str(Z.MAIN_FEE)]
    json.dump(meta, open(os.path.join(a.cikti, "B_meta.json"), "w"), indent=1, default=float)
    print(json.dumps({k: v for k, v in meta.items() if k != "sonuc"}, indent=1))


if __name__ == "__main__":
    main()
