"""Görev 10: Efe tarzı kurallar K1 (düşüş trendinde tepki short'u, ana test) ve K2 (sert düşüş sonrası dip long'u).

Ön kayıt: onkayit_efe.md (commit 13256eb). Yorumlar: efe-yorumlar.md. Bu dosya sonuçlar hesaplanmadan önce commit'lendi.
Kullanım: python3 efe.py              -> efe/ klasörüne sonuçlar
          (efe_b.py canlı takip için coin_hours / simulate fonksiyonlarını kullanır)
"""
import json
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from scipy import stats

import zayif as Z

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data", "1h_all")
OUT = os.path.join(HERE, "efe")
H = 3_600_000
H4 = 4 * H
DAY = 24 * H

# ---- frozen rule constants (onkayit_efe.md)
EMA4_N, SLOPE_N = 50, 10
K1_EMA, K1_RET = 50, 0.03
K2_EMA, K2_RET, K2_RSI = 20, -0.07, 35.0
LOOK = 24
K1_STOP_MULT, K2_STOP_MULT = 1.005, 0.995
TARGET = 0.02
TIMEOUT = 24
FEES = (0.0010, 0.0015)
MAIN_FEE = 0.0015
# ---- interpretation constants (efe-yorumlar.md)
TOP_N = 60
VOL_DAYS = 30
MIN_RUN_DAYS = 30
RELIST_GAP = 7 * DAY
START = "2021-01-01"
END_ENTRY = "2026-11-29 23:00"
EXCLUDE = {"LITUSDT"}
N_REP = 1000
SEED = 20261215
TARGET_VARIANTS = (0.01, 0.03)
RISK = 0.01
# Düzeltme (efe-yorumlar.md §17, sonuç görüldükten sonra, kural değil kontrol tasarımı): "aynı gün" havuzu ileriye bakıyordu.
# "donem": aynı coin, coinin evrende olduğu tüm dönemden, aynı trend koşulu (K1) / koşulsuz (K2) saatler.
CONTROL_MODE = "donem"


def ema(x, n):
    return pd.Series(x).ewm(span=n, adjust=False).mean().values


def rsi(c, n=14):
    dc = np.diff(c, prepend=np.nan)
    up, dn = np.clip(dc, 0, None), np.clip(-dc, 0, None)
    au = pd.Series(up).ewm(alpha=1 / n, adjust=False, min_periods=n).mean().values
    ad = pd.Series(dn).ewm(alpha=1 / n, adjust=False, min_periods=n).mean().values
    with np.errstate(divide="ignore", invalid="ignore"):
        return 100 - 100 / (1 + au / ad)


def load(pair, data_dir=DATA):
    d = pd.read_csv(os.path.join(data_dir, f"{pair}.csv.gz"))
    d = {k: d[k].values for k in d.columns}
    fp = os.path.join(data_dir, f"{pair}_funding.csv.gz")
    if os.path.exists(fp) and os.path.getsize(fp) > 40:
        f = pd.read_csv(fp)
        fund = (f.t.values.astype(np.int64), f.rate.values.astype(float))
    else:
        fund = (np.array([], np.int64), np.array([]))
    return d, fund


# ---------------------------------------------------------------- universe (zayif-yorumlar.md §1-2, majors kept)
def coin_universe_rows(pair, data_dir=DATA):
    """per signal day T: 30-day avg quote volume, run length, stable-like flag"""
    d, _ = load(pair, data_dir)
    t, c, qv = d["t"].astype(np.int64), d["c"], d["qv"]
    if not len(t):
        return None
    gap = np.r_[True, np.diff(t) > RELIST_GAP]
    run_start = t[np.flatnonzero(gap)][np.cumsum(gap) - 1]
    cq = np.r_[0, np.cumsum(qv)]
    ce = pd.Series(c)
    lo = ce.rolling(30 * 24, min_periods=24).min().values
    hi = ce.rolling(30 * 24, min_periods=24).max().values
    d0 = max(pd.Timestamp(START).value // 10**6, (t[0] // DAY + 1) * DAY)
    days = np.arange(d0, t[-1] + 1, DAY)
    days = days[days <= pd.Timestamp(END_ENTRY).value // 10**6]
    i = np.searchsorted(t, days)                       # first bar at/after T
    ok = i < len(t)
    days, i = days[ok], i[ok]
    i_prev = i - 1
    good = i_prev >= 0
    days, i, i_prev = days[good], i[good], i_prev[good]
    a0 = np.searchsorted(t, days - VOL_DAYS * DAY)
    qv30 = (cq[i] - cq[a0]) / VOL_DAYS
    rs = run_start[i_prev]
    alive = t[i_prev] >= days - DAY                    # coin traded within the last day before T
    stable = (lo[i_prev] > 0.97) & (hi[i_prev] < 1.03)
    return pd.DataFrame(dict(day=days, coin=pair, qv30=qv30, run_days=(days - rs) / DAY, alive=alive, stable_like=stable))


def build_universe(data_dir=DATA, workers=4):
    nc = Z.noncoin()
    pairs = sorted(f[:-7] for f in os.listdir(data_dir) if f.endswith("USDT.csv.gz"))
    with ProcessPoolExecutor(workers) as ex:
        parts = [p for p in ex.map(coin_universe_rows, pairs, [data_dir] * len(pairs), chunksize=8) if p is not None]
    F = pd.concat(parts, ignore_index=True)
    F = F[F.alive & (F.qv30 > 0) & (F.run_days >= MIN_RUN_DAYS) & ~F.stable_like]
    F = F[~F.coin.str[:-4].isin(nc) & ~F.coin.str[:-4].isin(Z.STABLE_NAMES)]
    F = F.sort_values(["day", "qv30"], ascending=[True, False])
    U = F.groupby("day").head(TOP_N)
    return U[["day", "coin", "qv30"]].reset_index(drop=True)


# ---------------------------------------------------------------- per-coin hourly signals and outcomes
def coin_hours(d):
    """indicator arrays per 1h bar j (all evaluated at the close of bar j)"""
    t = d["t"].astype(np.int64)
    o, h, l, c = (d[k].astype(float) for k in "ohlc")
    n = len(t)
    e50, e20, r14 = ema(c, K1_EMA), ema(c, K2_EMA), rsi(c)
    ok24 = np.zeros(n, bool)
    ok24[LOOK:] = (t[LOOK:] - t[:-LOOK]) == LOOK * H
    ret24 = np.full(n, np.nan)
    ret24[LOOK:] = c[LOOK:] / c[:-LOOK] - 1
    ret24[~ok24] = np.nan
    # last 24 bars j-23..j contiguous
    win_ok = np.zeros(n, bool)
    win_ok[LOOK - 1:] = (t[LOOK - 1:] - t[:n - LOOK + 1]) == (LOOK - 1) * H
    hi24 = pd.Series(h).rolling(LOOK).max().values
    lo24 = pd.Series(l).rolling(LOOK).min().values
    # 4h bars from 1h, labelled by block; last CLOSED 4h block at time t[j]+H is block (t[j]+H)//H4 - 1
    g = t // H4
    G = pd.DataFrame({"g": g, "c": c}).groupby("g").c.last()
    g4, c4 = G.index.values, G.values
    e4 = ema(c4, EMA4_N)
    e4p = np.r_[np.full(SLOPE_N, np.nan), e4[:-SLOPE_N]]
    want = (t + H) // H4 - 1
    k = np.searchsorted(g4, want)
    found = (k < len(g4)) & (g4[np.minimum(k, len(g4) - 1)] == want)
    kk = np.minimum(k, len(g4) - 1)
    with np.errstate(invalid="ignore"):
        trend = found & (c4[kk] < e4[kk]) & (e4[kk] < e4p[kk]) & (kk >= EMA4_N)
        k1 = trend & (c > e50) & (ret24 >= K1_RET) & win_ok
        k2 = (c < e20) & (ret24 <= K2_RET) & (r14 <= K2_RSI) & win_ok
    ret720 = np.full(n, np.nan)
    ret720[720:] = c[720:] / c[:-720] - 1
    return dict(t=t, o=o, h=h, l=l, c=c, trend=trend, k1=k1, k2=k2, hi24=hi24, lo24=lo24, win_ok=win_ok, ret720=ret720)


def simulate(X, fund, js, side, target=TARGET):
    """Outcome of entering at the open of bar j+1 for each signal bar j in js.
    side -1 = short (stop = hi24*1.005, K1 exits), +1 = long (stop = lo24*0.995, K2 exits).
    Returns a DataFrame (one row per j, invalid entries flagged)."""
    t, o, h, l, c = X["t"], X["o"], X["h"], X["l"], X["c"]
    n = len(t)
    js = np.asarray(js, np.int64)
    js = js[js + 1 < n]
    e = js + 1
    E = o[e]
    if side < 0:
        S = X["hi24"][js] * K1_STOP_MULT
        Tg = E * (1 - target)
        valid = E < S
    else:
        S = X["lo24"][js] * K2_STOP_MULT
        Tg = E * (1 + target)
        valid = E > S
    m = len(js)
    xi = np.full(m, -1, np.int64)
    px = np.full(m, np.nan)
    xt = np.zeros(m, np.int64)
    why = np.empty(m, object)
    full = (e + TIMEOUT - 1 < n)
    full[full] = (t[e[full] + TIMEOUT - 1] - t[e[full]]) == (TIMEOUT - 1) * H
    # vectorised path: 24 contiguous bars available
    fv = np.flatnonzero(full & valid)
    if len(fv):
        idx = e[fv][:, None] + np.arange(TIMEOUT)[None, :]
        Wh, Wl, Wo = h[idx], l[idx], o[idx]
        s_, tg = S[fv][:, None], Tg[fv][:, None]
        stop_hit = (Wh >= s_) if side < 0 else (Wl <= s_)
        tgt_hit = (Wl <= tg) if side < 0 else (Wh >= tg)
        ks = np.where(stop_hit.any(1), stop_hit.argmax(1), TIMEOUT)
        kt = np.where(tgt_hit.any(1), tgt_hit.argmax(1), TIMEOUT)
        is_stop = (ks < TIMEOUT) & (ks <= kt)
        is_tgt = (kt < TIMEOUT) & ~is_stop
        r = np.arange(len(fv))
        op_s = Wo[r, np.minimum(ks, TIMEOUT - 1)]
        gap_s = (ks > 0) & ((op_s >= S[fv]) if side < 0 else (op_s <= S[fv]))
        p_stop = np.where(gap_s, op_s, S[fv])
        k_exit = np.where(is_stop, ks, np.where(is_tgt, kt, TIMEOUT - 1))
        xi[fv] = e[fv] + k_exit
        px[fv] = np.where(is_stop, p_stop, np.where(is_tgt, Tg[fv], c[e[fv] + TIMEOUT - 1]))
        xt[fv] = np.where(is_stop | is_tgt, t[xi[fv]], t[xi[fv]] + H)
        why[fv] = np.where(is_stop, "stop", np.where(is_tgt, "hedef", "sure"))
    # slow path: data gap or data end inside the 24h window
    for q in np.flatnonzero(~full & valid):
        e0 = e[q]
        k = e0
        res = None
        while k < n and t[k] <= t[e0] + (TIMEOUT - 1) * H:
            sh = h[k] >= S[q] if side < 0 else l[k] <= S[q]
            th = l[k] <= Tg[q] if side < 0 else h[k] >= Tg[q]
            if sh:
                gp = k > e0 and ((o[k] >= S[q]) if side < 0 else (o[k] <= S[q]))
                res = (k, o[k] if gp else S[q], t[k], "stop")
                break
            if th:
                res = (k, Tg[q], t[k], "hedef")
                break
            k += 1
        if res is None:
            k = k - 1
            done = t[k] == t[e0] + (TIMEOUT - 1) * H
            res = (k, c[k], t[k] + H, "sure" if done else "veri_bitti")
        xi[q], px[q], xt[q], why[q] = res
    gross = side * (px - E) / E
    ft, fr = fund
    cr = np.r_[0.0, np.cumsum(fr)]
    te = t[e]
    fsum = cr[np.searchsorted(ft, xt, "left")] - cr[np.searchsorted(ft, te, "right")]
    fsum = np.where(valid, fsum, np.nan)
    return pd.DataFrame(dict(j=js, entry_t=te, E=E, S=S, Tg=Tg, valid=valid, exit_i=xi, exit_px=px, exit_t=xt, cikis=why,
                             gross=gross, funding=-side * fsum, stop_dist=np.abs(S - E) / E))


def one_position(R):
    """keep trades in time order; a new entry only after the previous exit bar"""
    keep, last = [], -1
    for q, (j, x) in enumerate(zip(R.j.values, R.exit_i.values)):
        if j + 1 > last:
            keep.append(q)
            last = x
    return R.iloc[keep]


def funding_interval(ft, te):
    k = np.searchsorted(ft, te, "right")
    out = np.full(len(te), "yok", object)
    ok = k >= 2
    gap = np.zeros(len(te))
    gap[ok] = (ft[k[ok] - 1] - ft[k[ok] - 2]) / H
    out[ok] = np.where(np.isclose(gap[ok], 8, atol=0.1), "8h", np.where(np.isclose(gap[ok], 4, atol=0.1), "4h",
                       np.where(np.isclose(gap[ok], 1, atol=0.1), "1h", "diğer")))
    return out


def run_coin(args):
    pair, udays, btc_trend_t, btc_trend_v = args
    d, fund = load(pair)
    X = coin_hours(d)
    t = X["t"]
    entry_t = np.r_[t[1:], np.int64(-1)]
    eday = entry_t // DAY * DAY
    lo_t, hi_t = pd.Timestamp(START).value // 10**6, pd.Timestamp(END_ENTRY).value // 10**6
    elig = np.isin(eday, udays) & (entry_t >= lo_t) & (entry_t <= hi_t) & X["win_ok"]
    out = {}
    for name, sig, side in (("K1", X["k1"], -1), ("K2", X["k2"], 1)):
        js = np.flatnonzero(sig & elig)
        R = simulate(X, fund, js, side)
        n_invalid = int((~R.valid).sum())
        R = one_position(R[R.valid].reset_index(drop=True))
        R["coin"], R["day"] = pair, R.entry_t // DAY * DAY
        R["ret30"] = X["ret720"][R.j.values]
        R["funding_araligi"] = funding_interval(fund[0], R.entry_t.values)
        kb = np.searchsorted(btc_trend_t, R.entry_t.values, "right") - 1
        R["btc_trend"] = np.where((kb >= 0) & btc_trend_v[np.maximum(kb, 0)], "aşağı", "yukarı")
        # reverse direction at the same entries
        Rv = simulate(X, fund, R.j.values, -side)
        R["ters_gross"], R["ters_funding"], R["ters_valid"] = Rv.gross.values, Rv.funding.values, Rv.valid.values
        R["ters_cikis"] = Rv.cikis.values
        # target variants (rule direction, same stop and timeout)
        for tv in TARGET_VARIANTS:
            Vv = simulate(X, fund, R.j.values, side, tv)
            R[f"gross_t{int(tv*100)}"], R[f"funding_t{int(tv*100)}"] = Vv.gross.values, Vv.funding.values
        # random-control pools: same coin, same entry day (K1: trend hours; K2: any hour)
        pool_sig = (X["trend"] & elig) if name == "K1" else elig
        pj = np.flatnonzero(pool_sig)
        P = simulate(X, fund, pj, side)
        P = P[P.valid]
        P["day"] = P.entry_t // DAY * DAY
        out[name] = (R, P[["day", "gross", "funding"]].assign(coin=pair), n_invalid)
    return pair, out


def btc_trend():
    d, _ = load("BTCUSDT")
    X = coin_hours(d)
    return X["t"] + H, X["trend"]          # trend known at bar close


def ttest_greater(x):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    if len(x) < 3:
        return np.nan, np.nan
    r = stats.ttest_1samp(x, 0, alternative="greater")
    return float(r.statistic), float(r.pvalue)


def daily_mean(day, val):
    s = pd.Series(val, index=day)
    return s.groupby(level=0).mean()


def control_draws(R, P, fee, rng, mode=None):
    """for each trade draw N_REP random pool trades -> (n_trades, N_REP) net returns.
    mode "gun" (v1, biased: same coin + same entry day) or "donem" (same coin, whole in-universe period)"""
    mode = mode or CONTROL_MODE
    P = P.assign(net=P.gross + P.funding - fee)
    M = np.empty((len(R), N_REP), np.float32)
    if mode == "gun":
        groups = {k: g.net.values for k, g in P.groupby(["coin", "day"])}
        keys = zip(R.coin.values, R.day.values)
    else:
        groups = {k: g.net.values for k, g in P.groupby("coin")}
        keys = R.coin.values
    for q, key in enumerate(keys):
        v = groups[key]
        M[q] = v[rng.integers(0, len(v), N_REP)]
    return M


def analyse(name, R, P, fee, rng):
    R = R.assign(net=R.gross + R.funding - fee)
    M = control_draws(R, P, fee, rng)
    days = R.day.values
    kd = daily_mean(days, R.net.values)
    # control daily mean per rep, then mean over reps
    df = pd.DataFrame(M, index=days)
    rep_daily = df.groupby(level=0).mean()                 # (ndays, N_REP)
    cd = rep_daily.mean(axis=1)
    diff = kd - cd
    t_, p_ = ttest_greater(diff.values)
    rep_overall = rep_daily.mean(axis=0).values
    p_emp = float(((rep_overall >= kd.mean()).sum() + 1) / (N_REP + 1))
    rv = R.ters_gross + R.ters_funding - fee
    td = daily_mean(days, (R.net - rv).values)
    t2, p2 = ttest_greater(td.values)
    return R, dict(kural=name, komisyon=fee * 100, islem=len(R), gun=int(len(kd)),
                   net_islem_ort=R.net.mean() * 100, brut_islem_ort=R.gross.mean() * 100, funding_islem_ort=R.funding.mean() * 100,
                   kazanma=(R.net > 0).mean() * 100, hedef_pct=(R.cikis == "hedef").mean() * 100,
                   stop_pct=(R.cikis == "stop").mean() * 100, sure_pct=(R.cikis.isin(["sure", "veri_bitti"])).mean() * 100,
                   gunluk_ort=kd.mean() * 100, kontrol_gunluk_ort=cd.mean() * 100, fark_gunluk_ort=diff.mean() * 100,
                   t=t_, p_tek=p_, p_tek_nw1=Z.nw_p(diff.values, 1), p_ampirik_tekrar=p_emp,
                   ters_net_islem_ort=rv.mean() * 100, ters_brut_islem_ort=R.ters_gross.mean() * 100,
                   kural_eksi_ters_gunluk=td.mean() * 100, t_ters=t2, p_tek_ters=p2), \
        pd.DataFrame({"kural": kd, "kontrol": cd, "fark": diff})


def breakdowns(R, fee, q_edges):
    R = R.assign(net=R.gross + R.funding - fee, yil=pd.to_datetime(R.day, unit="ms").dt.year)
    R["ret30_ceyrek"] = pd.cut(R.ret30, [-np.inf, *q_edges, np.inf], labels=["Q1 (en zayıf)", "Q2", "Q3", "Q4 (en güçlü)"])
    rows = []
    for col in ("yil", "btc_trend", "ret30_ceyrek", "funding_araligi"):
        for k, g in R.groupby(col, observed=True):
            rows.append(dict(kirilim=col, deger=str(k), islem=len(g), gun=g.day.nunique(), net_ort=g.net.mean() * 100,
                             brut_ort=g.gross.mean() * 100, funding_ort=g.funding.mean() * 100, kazanma=(g.net > 0).mean() * 100,
                             gunluk_ort=daily_mean(g.day.values, g.net.values).mean() * 100))
    for tv in TARGET_VARIANTS:
        nt = R[f"gross_t{int(tv*100)}"] + R[f"funding_t{int(tv*100)}"] - fee
        rows.append(dict(kirilim="hedef", deger=f"{tv*100:.0f}%", islem=len(R), gun=R.day.nunique(), net_ort=nt.mean() * 100,
                         brut_ort=R[f"gross_t{int(tv*100)}"].mean() * 100, kazanma=(nt > 0).mean() * 100,
                         gunluk_ort=daily_mean(R.day.values, nt.values).mean() * 100))
    return pd.DataFrame(rows)


def main():
    os.makedirs(OUT, exist_ok=True)
    U = build_universe()
    U.to_csv(os.path.join(OUT, "evren.csv.gz"), index=False, compression="gzip")
    U = U[~U.coin.isin(EXCLUDE)]
    print("evren:", U.coin.nunique(), "coin,", U.day.nunique(), "gün", flush=True)
    bt, bv = btc_trend()
    jobs = [(c, g.day.values, bt, bv) for c, g in U.groupby("coin")]
    res = {"K1": [], "K2": []}
    pools = {"K1": [], "K2": []}
    invalid = {"K1": 0, "K2": 0}
    with ProcessPoolExecutor(4) as ex:
        for i, (pair, out) in enumerate(ex.map(run_coin, jobs, chunksize=4)):
            for k in ("K1", "K2"):
                R, P, ni = out[k]
                res[k].append(R)
                pools[k].append(P)
                invalid[k] += ni
            if i % 50 == 0:
                print(i, pair, flush=True)
    summ, tabs = [], {}
    for k in ("K1", "K2"):
        R = pd.concat(res[k], ignore_index=True).sort_values("entry_t").reset_index(drop=True)
        P = pd.concat(pools[k], ignore_index=True)
        for fee in FEES:
            rng = np.random.default_rng(SEED + (0 if k == "K1" else 1))
            Rf, s, dd = analyse(k, R, P, fee, rng)
            s["acilamayan_sinyal"] = invalid[k]
            eq, mdd, streak = Z.equity(Rf.assign(day=Rf.day))
            s.update(equity_son=float(eq.iloc[-1]) if len(eq) else np.nan, mdd=mdd * 100, en_uzun_kayip=streak)
            summ.append(s)
            if fee == MAIN_FEE:
                tabs[k] = (Rf, dd, eq)
        Rf, dd, eq = tabs[k]
        Rf.to_csv(os.path.join(OUT, f"islemler_{k}.csv.gz"), index=False, compression="gzip")
        dd.to_csv(os.path.join(OUT, f"gunluk_{k}.csv"))
        eq.to_csv(os.path.join(OUT, f"equity_{k}.csv"), header=["equity"])
        q_edges = list(np.nanquantile(R.ret30, [0.25, 0.5, 0.75]))
        breakdowns(R, MAIN_FEE, q_edges).assign(ceyrek_sinirlari=str(np.round(q_edges, 4))).to_csv(
            os.path.join(OUT, f"kirilimlar_{k}.csv"), index=False)
    S = pd.DataFrame(summ)
    k1m = S[(S.kural == "K1") & np.isclose(S.komisyon, MAIN_FEE * 100)].iloc[0]
    verdict = dict(KRITER_gecti=bool(k1m.p_tek < 0.05 and k1m.gunluk_ort > 0), p_tek=float(k1m.p_tek),
                   K1_gunluk_ort=float(k1m.gunluk_ort))
    S.to_csv(os.path.join(OUT, "ozet.csv"), index=False)
    json.dump(dict(ozet=summ, karar=verdict), open(os.path.join(OUT, "ozet.json"), "w"), indent=1, default=float,
              ensure_ascii=False)
    print(S.round(4).T.to_string())
    print(verdict)


if __name__ == "__main__":
    main()
