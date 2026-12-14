"""Görev 10 canlı takip (taze veri, 2026-12-15'ten itibaren). Ön kayıt onkayit_efe.md, yorumlar efe-yorumlar.md §16.

Run daily by .github/workflows/efe-b.yml (main branch): checks out the FROZEN code commit, restores the data cache,
runs this script and commits the outputs to the branch `efe-kayit`.

  python3 efe_b.py --veri DIR --cikti DIR [--efe-api]

1. Data: zayif_b.update/assemble (data.binance.vision, every USDT-M perp, 1h from 2026-08 + monthly funding).
2. Universe and signals: efe.build_universe + efe.coin_hours/simulate/one_position, unchanged rules.
   efe_sinyal_kaydi.csv  : every K1/K2 signal (after the one-position rule) whose entry is in the data, appended once.
   efe_sonuc_kaydi.csv   : the outcome row of each of those trades once its 24h window is in the data, appended once.
   Funding is taken as published at that moment (monthly files appear after the month ends): column funding_kesin
   says whether the funding file covered the exit. The evaluation recomputes funding from the data.
3. Efe's trades (--efe-api): ONE GET per run of https://www.winningcircle.io/api/efe-yolda/okx (the public page's own
   data address). The raw response is stored as efe_api/<UTC date>.json; rows found in it are appended to
   efe_kayit.csv if not seen before (key = sha1 of the row). Any failure is recorded in efe_b_meta.json and skipped.
Evaluation per the pre-registration not before 2027-03-15.
"""
import argparse
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import os
import urllib.request

import numpy as np
import pandas as pd

import efe as EF
import zayif_b as ZB

LIVE_START = "2026-12-15"
API = "https://www.winningcircle.io/api/efe-yolda/okx"
H, DAY = EF.H, EF.DAY


def append_new(path, new, key):
    old = pd.read_csv(path) if os.path.exists(path) else pd.DataFrame(columns=new.columns)
    if len(old):
        seen = set(old[key].astype(str).agg("|".join, axis=1))
        new = new[~new[key].astype(str).agg("|".join, axis=1).isin(seen)]
    if len(new):
        pd.concat([old, new], ignore_index=True).to_csv(path, index=False)
    return len(new)


def live_coin(args):
    pair, udays, asm, data_end = args
    d, fund = EF.load(pair, asm)
    X = EF.coin_hours(d)
    t = X["t"]
    entry_t = np.r_[t[1:], np.int64(-1)]
    eday = entry_t // DAY * DAY
    lo = pd.Timestamp(LIVE_START).value // 10**6
    elig = np.isin(eday, udays) & (entry_t >= lo) & X["win_ok"]
    rows = []
    for name, sig, side in (("K1", X["k1"], -1), ("K2", X["k2"], 1)):
        js = np.flatnonzero(sig & elig)
        if not len(js):
            continue
        R = EF.simulate(X, fund, js, side)
        R = R[R.valid].reset_index(drop=True)
        # outcome final once stop/target/24h is reached; "veri_bitti" at the live edge means still open
        # (a delisted coin's last trade is final once 48h have passed without data)
        R["tamam"] = R.cikis.isin(["stop", "hedef", "sure"]) | (R.entry_t + 2 * EF.TIMEOUT * H < data_end)
        R = EF.one_position(R)
        R["kural"], R["coin"] = name, pair
        fmax = fund[0].max() if len(fund[0]) else -1
        R["funding_kesin"] = fmax >= R.exit_t
        rows.append(R)
    return pd.concat(rows, ignore_index=True) if rows else None


def fetch_efe(out, now):
    meta = dict(adres=API, zaman=now)
    if os.path.exists(os.path.join(out, "efe_api", f"{now[:10]}.json")):      # at most one request per UTC day
        meta["atlandi"] = "bugün zaten okundu"
        return meta
    try:
        req = urllib.request.Request(API, headers={"User-Agent": "sweeplab-kayit/1.0 (gunde bir istek)",
                                                   "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read()
            meta["http"] = r.status
    except Exception as e:                                   # noqa: BLE001 - record and skip
        meta["hata"] = repr(e)[:300]
        return meta
    os.makedirs(os.path.join(out, "efe_api"), exist_ok=True)
    open(os.path.join(out, "efe_api", f"{now[:10]}.json"), "wb").write(body)
    try:
        js = json.loads(body)
    except ValueError as e:
        meta["hata"] = f"json değil: {e}"[:300]
        return meta
    # collect every list of objects in the response (closed trades, open positions, ...), tagged by its path
    found = []

    def walk(x, path):
        if isinstance(x, list) and x and all(isinstance(v, dict) for v in x):
            for v in x:
                found.append((path, v))
        elif isinstance(x, dict):
            for k, v in x.items():
                walk(v, f"{path}.{k}" if path else k)

    walk(js, "")
    rows = []
    for path, v in found:
        flat = pd.json_normalize(v).iloc[0].to_dict()
        key = hashlib.sha1(json.dumps(flat, sort_keys=True, default=str).encode()).hexdigest()
        rows.append(dict(anahtar=key, bolum=path, kayit_zamani=now, veri=json.dumps(flat, ensure_ascii=False, default=str)))
    meta["satir"] = len(rows)
    if rows:
        meta["yeni_satir"] = append_new(os.path.join(out, "efe_kayit.csv"), pd.DataFrame(rows), ["anahtar"])
    return meta


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--veri", required=True)
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--efe-api", action="store_true")
    a = ap.parse_args()
    raw, asm = os.path.join(a.veri, "raw"), os.path.join(a.veri, "birlesik")
    for p in (raw, asm, a.cikti):
        os.makedirs(p, exist_ok=True)
    now = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    meta = dict(calisma=now)
    if a.efe_api:
        meta["efe_api"] = fetch_efe(a.cikti, now)
    P = ZB.perps()
    with cf.ThreadPoolExecutor(24) as ex:
        has = dict(zip(P, ex.map(lambda p: ZB.update(p, raw), P)))
    ends = {}
    for p in P:
        if has[p]:
            r = ZB.assemble(p, raw, asm)
            if r:
                ends[p] = r
    data_end = ends["BTCUSDT"][0] + H
    meta.update(veri_sonu=str(pd.to_datetime(data_end, unit="ms")), sembol=len(ends),
                funding_sonu=str(pd.to_datetime(ends["BTCUSDT"][1], unit="ms")) if ends["BTCUSDT"][1] else None)
    if data_end > pd.Timestamp(LIVE_START).value // 10**6:
        EF.START, EF.END_ENTRY = LIVE_START, str(pd.to_datetime(data_end - H, unit="ms"))
        U = EF.build_universe(asm)
        U = U[~U.coin.isin(EF.EXCLUDE)]
        U.assign(kayit_zamani=now).pipe(lambda u: append_new(os.path.join(a.cikti, "efe_evren_kaydi.csv"), u, ["day", "coin"]))
        jobs = [(c, g.day.values, asm, data_end) for c, g in U.groupby("coin")]
        parts = []
        with cf.ProcessPoolExecutor(4) as ex:
            for R in ex.map(live_coin, jobs, chunksize=4):
                if R is not None:
                    parts.append(R)
        if parts:
            R = pd.concat(parts, ignore_index=True)
            R["giris_utc"] = pd.to_datetime(R.entry_t, unit="ms").dt.strftime("%Y-%m-%d %H:%M")
            R["kayit_zamani"] = now
            sig = R[["kural", "coin", "giris_utc", "entry_t", "E", "S", "Tg", "kayit_zamani"]]
            meta["yeni_sinyal"] = append_new(os.path.join(a.cikti, "efe_sinyal_kaydi.csv"), sig, ["kural", "coin", "entry_t"])
            res = R[R.tamam][["kural", "coin", "giris_utc", "entry_t", "E", "S", "Tg", "cikis", "exit_px", "exit_t", "gross",
                              "funding", "funding_kesin", "stop_dist", "kayit_zamani"]]
            meta["yeni_sonuc"] = append_new(os.path.join(a.cikti, "efe_sonuc_kaydi.csv"), res, ["kural", "coin", "entry_t"])
    json.dump(meta, open(os.path.join(a.cikti, "efe_b_meta.json"), "w"), indent=1, default=str, ensure_ascii=False)
    print(json.dumps(meta, indent=1, default=str, ensure_ascii=False))


if __name__ == "__main__":
    main()
