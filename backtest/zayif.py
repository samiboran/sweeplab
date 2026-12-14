"""Zayıf coin short — implementation of the pre-registration zayif-coin-onkayit.md (commit c7aa841).
The rules are in that file; the interpretations needed to turn them into code are in zayif-yorumlar.md
(committed BEFORE any trade result was computed). Nothing here may change after Test A has been run.

  python3 zayif.py evren          # Test A: daily universe membership only (no prices after 00:00 are used)
  python3 zayif.py A              # Test A: trades, controls, statistics -> zayif/A_*.csv, zayif/A_ozet.json
  python3 zayif.py B [--veri DIR] # Test B: same code, full universe, signals from 2026-12-15 (used by the Actions job)
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "zayif")
H = 3_600_000
DAY = 24 * H
H4 = 4 * H

TOP_N = 60
VOL_DAYS = 30
MIN_LIST_DAYS = 90
LOOKBACK_D = 7
PICK = 5
EMA_N, SLOPE_N = 50, 10
ATR_N, STOP_ATR = 14, 3.0
HOLD_H = 72
RISK = 0.01
FEES = (0.0010, 0.0015)
MAIN_FEE = 0.0015
K1_REPS = 1000
SEED = 20261214
RELIST_GAP = 7 * DAY        # a gap longer than this starts a new listing run (ticker re-use / relisting)
MAJORS = ["BTC", "ETH", "SOL", "AVAX", "LINK", "DOGE", "ADA", "XRP", "BNB", "LTC", "DOT"]
TEST = {
    "A": dict(start="2021-01-01", end="2026-11-27", drop_majors=True),
    "B": dict(start="2026-12-15", end=None, drop_majors=False),
}
NONCOIN = os.path.join(HERE, "zayif", "coin_olmayan.txt")   # index / commodity / equity contracts (zayif-yorumlar.md §1)


def noncoin():
    if not os.path.exists(NONCOIN):
        return set()
    return {l.split("#")[0].strip() for l in open(NONCOIN) if l.split("#")[0].strip()}


# ---------------------------------------------------------------- per-coin features (one row per signal day)
def load(path):
    d = pd.read_csv(path)
    return {k: d[k].values for k in d.columns}


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().values


def coin_days(pair, d, fund, days):
    """Everything the strategy needs about one coin at each signal time T (00:00 UTC), plus the outcome of a
    short opened at T. Features use only bars that closed at or before T; the outcome uses bars from T on."""
    t, o, h, l, c, qv = d["t"], d["o"], d["h"], d["l"], d["c"], d["qv"]
    n = len(t)
    if n == 0:
        return None
    # listing runs
    gap = np.r_[True, np.diff(t) > RELIST_GAP]
    run_start = t[np.flatnonzero(gap)][np.cumsum(gap) - 1]
    # 4h bars built from 1h bars, labelled by their open time
    g = t // H4
    G = pd.DataFrame({"g": g, "h": h, "l": l, "c": c}).groupby("g").agg(h=("h", "max"), l=("l", "min"), c=("c", "last"))
    g4, h4, l4, c4 = G.index.values, G.h.values, G.l.values, G.c.values
    e4 = ema(c4, EMA_N)
    pc = np.r_[np.nan, c4[:-1]]
    tr = np.nanmax(np.c_[h4 - l4, np.abs(h4 - pc), np.abs(l4 - pc)], axis=1)
    atr4 = pd.Series(tr).ewm(alpha=1 / ATR_N, adjust=False).mean().values
    e4_prev = np.r_[np.full(SLOPE_N, np.nan), e4[:-SLOPE_N]]
    cq = np.r_[0, np.cumsum(qv)]
    fr_t, fr_r = (fund["t"], fund["rate"]) if fund is not None and len(fund["t"]) else (np.array([], "int64"), np.array([]))

    def close_at(T):
        """close of the last 1h bar that ended at or before T (stale by at most one day)"""
        j = np.searchsorted(t, T - H, side="right") - 1
        return c[j] if j >= 0 and t[j] >= T - DAY else np.nan

    rows = []
    for T in days:
        i = np.searchsorted(t, T)
        if i >= n or t[i] != T:                     # no 00:00 bar -> not tradable that day
            continue
        rs = run_start[i]
        a0 = np.searchsorted(t, T - VOL_DAYS * DAY)
        qv30 = (cq[i] - cq[a0]) / VOL_DAYS
        c_now, c_7 = close_at(T), close_at(T - LOOKBACK_D * DAY)
        k = np.searchsorted(g4, T // H4 - 1)        # last CLOSED 4h bar = the one that opened at T-4h
        if k < len(g4) and g4[k] == T // H4 - 1:
            trend = bool(c4[k] < e4[k] and e4[k] < e4_prev[k])
            atr = atr4[k]
            n4 = k + 1
        else:
            trend, atr, n4 = False, np.nan, 0
        row = dict(day=T, coin=pair, qv30=qv30, listed_days=(T - rs) / DAY, ret7=c_now / c_7 - 1, trend=trend, atr=atr, n4=n4,
                   last_c=c_now)
        # ---- outcome of a short opened at the open of the 00:00 bar
        E = o[i]
        if np.isfinite(atr) and atr > 0:
            S = E + STOP_ATR * atr
            j1 = np.searchsorted(t, T + HOLD_H * H)            # bars T .. T+71h
            seg = slice(i, j1)
            hs, os_ = h[seg], o[seg]
            hit = np.flatnonzero(hs >= S)
            if len(hit):
                x = i + hit[0]
                px = max(S, o[x]) if hit[0] > 0 else S        # gap through the stop after the first bar -> open
                exit_t, why = t[x], "stop"
            else:
                x = j1 - 1
                px = c[x]
                exit_t = t[x] + H
                why = "sure" if t[x] == T + (HOLD_H - 1) * H else "veri_bitti"   # delisted / data ended inside the hold
            m = (fr_t > T) & (fr_t < exit_t)
            row.update(E=E, S=S, exit=px, exit_t=exit_t, cikis=why, gross=(E - px) / E, funding=fr_r[m].sum(),
                       stop_dist=(S - E) / E, hold_h=(exit_t - T) / H)
        rows.append(row)
    return pd.DataFrame(rows)


# ---------------------------------------------------------------- universe and selections
def universe(F, test, nc):
    """Daily top-60 by 30-day average quote volume among eligible perps; Test A then removes the 11 majors."""
    base = F[(F.listed_days >= MIN_LIST_DAYS) & np.isfinite(F.ret7) & (F.qv30 > 0)]
    base = base[~base.coin.str[:-4].isin(nc)]
    st = base.coin.str[:-4].isin(STABLE_NAMES) | base.stable_like
    base = base[~st]
    base = base.sort_values(["day", "qv30"], ascending=[True, False])
    U = base.groupby("day").head(TOP_N).copy()
    if TEST[test]["drop_majors"]:
        U = U[~U.coin.str[:-4].isin(MAJORS)]
    return U


STABLE_NAMES = {"USDC", "BUSD", "TUSD", "USDP", "FDUSD", "DAI", "USDE", "USD1", "PYUSD", "USDT", "EUR", "USDBRL", "USDEX"}


def pick_book(day_groups, choose, use_trend, fee):
    """Walk the days in order; per day take choose(group) (ordered list of rows), drop those failing the trend
    (if use_trend) and those with an open position in the same book; no replacement. Returns the trade rows."""
    open_until = {}
    out = []
    for T, grp in day_groups:
        for _, r in choose(grp).iterrows():
            if use_trend and not r.trend:
                continue
            if open_until.get(r.coin, -1) > T:
                continue
            if not np.isfinite(r.get("gross", np.nan)):
                continue
            open_until[r.coin] = r.exit_t
            out.append(r)
    X = pd.DataFrame(out)
    if len(X):
        X["net"] = X.gross + X.funding - fee
    return X


def daily(X):
    return X.groupby("day").net.mean() if len(X) else pd.Series(dtype=float)


def k1(U, fee, rng):
    """K1: 5 random coins of the same day's universe, same trend rule and overlap rule, K1_REPS independent books.
    Returns the per-day mean over the books that opened at least one trade that day."""
    days = sorted(U.day.unique())
    codes = {c: i for i, c in enumerate(sorted(U.coin.unique()))}
    by = []
    for T, g in U.groupby("day"):
        by.append((T, g.coin.map(codes).values, g.trend.values.astype(bool), (g.gross + g.funding).values, g.exit_t.values))
    tot = np.zeros(len(days))
    cnt = np.zeros(len(days), int)
    for _ in range(K1_REPS):
        open_until = np.full(len(codes), -1.0)
        for di, (T, cc, tr, nt, ex) in enumerate(by):
            idx = rng.choice(len(cc), min(PICK, len(cc)), replace=False)
            v = []
            for j in idx:
                if not tr[j] or open_until[cc[j]] > T or not np.isfinite(nt[j]):
                    continue
                open_until[cc[j]] = ex[j]
                v.append(nt[j] - fee)
            if v:
                tot[di] += sum(v) / len(v)
                cnt[di] += 1
    s = pd.Series(np.where(cnt > 0, tot / np.maximum(cnt, 1), np.nan), index=days)
    return s.dropna(), cnt


# ---------------------------------------------------------------- reporting helpers
def equity(X):
    """1% risk per trade (account change = RISK * net / stop_dist), booked at exit, compounded day by day."""
    if not len(X):
        return pd.Series(dtype=float), np.nan, 0
    acc = RISK * X.net / X.stop_dist
    dd = pd.Series(acc.values, index=pd.to_datetime(X.exit_t.values, unit="ms").floor("D")).groupby(level=0).sum()
    eq = (1 + dd).cumprod()
    mdd = float((eq / eq.cummax() - 1).min())
    s = (X.sort_values("exit_t").net < 0).astype(int).values
    streak = max((len(z) for z in "".join(map(str, s)).split("0")), default=0)
    return eq, mdd, streak


def summary(X, fee):
    if not len(X):
        return dict(n=0)
    eq, mdd, streak = equity(X)
    return dict(n=len(X), gun=X.day.nunique(), net_ort=X.net.mean() * 100, kazanma=(X.net > 0).mean() * 100,
                tutma_h=X.hold_h.mean(), stop_pct=(X.cikis == "stop").mean() * 100, veri_bitti=int((X.cikis == "veri_bitti").sum()),
                funding_ort=X.funding.mean() * 100, brut_ort=X.gross.mean() * 100, komisyon=fee * 100,
                equity_son=float(eq.iloc[-1]), mdd=mdd * 100, en_uzun_kayip=streak)


def build_features(test, data_dir, days):
    nc = noncoin()
    rows = []
    files = sorted(f for f in os.listdir(data_dir) if f.endswith("USDT.csv.gz"))
    for f in files:
        pair = f[:-7]
        d = load(os.path.join(data_dir, f))
        fp = os.path.join(data_dir, f"{pair}_funding.csv.gz")
        fund = load(fp) if os.path.exists(fp) and os.path.getsize(fp) > 40 else None
        X = coin_days(pair, d, fund, days)
        if X is not None and len(X):
            # stable-like at T: the last 30 days of closes all within 3% of 1.0 (zayif-yorumlar.md §1)
            t = d["t"]
            ce = pd.Series(d["c"], index=t)
            lo = ce.rolling(30 * 24, min_periods=24).min().values
            hi = ce.rolling(30 * 24, min_periods=24).max().values
            j = np.searchsorted(t, X.day.values) - 1
            X["stable_like"] = (j >= 0) & (lo[np.maximum(j, 0)] > 0.97) & (hi[np.maximum(j, 0)] < 1.03)
            rows.append(X)
    F = pd.concat(rows, ignore_index=True)
    btc = F[F.coin == "BTCUSDT"].set_index("day").ret7
    F["zayiflik"] = F.ret7 - F.day.map(btc)
    F = F[np.isfinite(F.zayiflik)]
    return F, nc


def signal_days(test, last_day=None):
    s = TEST[test]["start"]
    e = TEST[test]["end"] or last_day
    return pd.date_range(s, e, freq="D", tz=None).as_unit("ms").asi8


def run_evren(data_dir):
    days = signal_days("A")
    F, nc = build_features("A", data_dir, days)
    U = universe(F, "A", nc)
    os.makedirs(OUT, exist_ok=True)
    m = U.groupby("coin").size().sort_values(ascending=False)
    m.to_csv(os.path.join(OUT, "A_evren_uyelik.csv"), header=["gun"])
    print(len(m), "coins ever in the Test A universe;", U.groupby("day").size().describe().round(1).to_dict())


def run(test, data_dir, last_day=None):
    days = signal_days(test, last_day)
    F, nc = build_features(test, data_dir, days)
    U = universe(F, test, nc)
    os.makedirs(OUT, exist_ok=True)
    U.to_csv(os.path.join(OUT, f"{test}_evren.csv.gz"), index=False)
    groups = list(U.groupby("day"))
    weak = lambda g: g.nsmallest(PICK, "zayiflik")
    strong = lambda g: g.nlargest(PICK, "zayiflik")
    res, tables = {}, {}
    for fee in FEES:
        Z = pick_book(groups, weak, True, fee)
        K2 = pick_book(groups, strong, True, fee)
        K4 = pick_book(groups, weak, False, fee)
        # K3: BTC short opened on every day the main book opened at least one trade (same exit rules, no trend rule)
        B = F[(F.coin == "BTCUSDT") & F.day.isin(Z.day.unique())].copy() if len(Z) else F.iloc[:0].copy()
        B["net"] = B.gross + B.funding - fee
        rng = np.random.default_rng(SEED)
        K1d, K1cnt = k1(U, fee, rng)
        zd = daily(Z)
        common = zd.index.intersection(K1d.index)
        diff = zd[common] - K1d[common]
        tt = stats.ttest_1samp(diff.values, 0, alternative="greater") if len(diff) > 2 else None
        r = dict(fee=fee, zayif5=summary(Z, fee), K2_guclu5=summary(K2, fee), K3_btc=summary(B, fee), K4_trendsiz=summary(K4, fee),
                 K1_gunluk_ort=float(K1d[common].mean() * 100) if len(common) else np.nan,
                 zayif5_gunluk_ort=float(zd[common].mean() * 100) if len(common) else np.nan,
                 fark_gunluk_ort=float(diff.mean() * 100) if len(diff) else np.nan, fark_gun=int(len(diff)),
                 t=float(tt.statistic) if tt else np.nan, p_tek=float(tt.pvalue) if tt else np.nan,
                 # information only: overlapping 72h holds make neighbouring days dependent -> Newey-West (lag 3) p
                 p_tek_nw3=nw_p(diff.values, 3))
        for name, X, ref in (("K2", K2, None), ("K3", B, None), ("K4", K4, None)):
            xd = daily(X)
            cm = zd.index.intersection(xd.index)
            dd = zd[cm] - xd[cm]
            r[f"zayif5_eksi_{name}"] = float(dd.mean() * 100) if len(dd) else np.nan
            r[f"p_tek_{name}"] = float(stats.ttest_1samp(dd.values, 0, alternative="greater").pvalue) if len(dd) > 2 else np.nan
        res[str(fee)] = r
        tables[fee] = (Z, K2, B, K4, zd, K1d, diff)
    main = res[str(MAIN_FEE)]
    main["KRITER_gecti"] = bool(main["p_tek"] < 0.05 and main["zayif5_gunluk_ort"] > 0)   # zayif-yorumlar.md §12
    Z, K2, B, K4, zd, K1d, diff = tables[MAIN_FEE]
    for name, X in (("zayif5", Z), ("K2", K2), ("K3", B), ("K4", K4)):
        X.to_csv(os.path.join(OUT, f"{test}_islemler_{name}.csv.gz"), index=False)
    pd.DataFrame({"zayif5": zd, "K1": K1d, "fark": diff}).to_csv(os.path.join(OUT, f"{test}_gunluk.csv"))
    # yearly table (by entry day), main fee
    yrs = []
    for y, g in Z.groupby(pd.to_datetime(Z.day, unit="ms").dt.year):
        dy = diff[diff.index.isin(g.day.unique())]
        yrs.append(dict(yil=y, islem=len(g), gun=g.day.nunique(), net_ort=g.net.mean() * 100, kazanma=(g.net > 0).mean() * 100,
                        stop_pct=(g.cikis == "stop").mean() * 100, fark_K1=dy.mean() * 100,
                        p_tek=stats.ttest_1samp(dy.values, 0, alternative="greater").pvalue if len(dy) > 2 else np.nan,
                        hesap_getiri=(1 + (RISK * g.net / g.stop_dist)).prod() - 1))
    pd.DataFrame(yrs).to_csv(os.path.join(OUT, f"{test}_yillar.csv"), index=False)
    json.dump(res, open(os.path.join(OUT, f"{test}_ozet.json"), "w"), indent=1, default=float)
    print(json.dumps(res, indent=1, default=float))
    return res


def nw_p(x, lag):
    x = np.asarray(x, float)
    n = len(x)
    if n < 10:
        return np.nan
    e = x - x.mean()
    s = (e @ e) / n
    for k in range(1, lag + 1):
        s += 2 * (1 - k / (lag + 1)) * (e[k:] @ e[:-k]) / n
    return float(stats.norm.sf(x.mean() / np.sqrt(s / n)))


if __name__ == "__main__":
    arg = sys.argv[1]
    ddir = os.path.join(HERE, "data", "1h_all")
    if "--veri" in sys.argv:
        ddir = sys.argv[sys.argv.index("--veri") + 1]
    if arg == "evren":
        run_evren(ddir)
    else:
        last = sys.argv[sys.argv.index("--son") + 1] if "--son" in sys.argv else None
        run(arg, ddir, last)
