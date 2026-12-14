"""Görev 9: vaka çalışması (betimleyici). Efe Bulduk'un LIT ve BTC işlemleri + Oslo Bot (BTC).

Girdi: vaka/islemler_elle.csv (ekran görüntülerinden elle çıkarılan liste; site bu oturumdan açılamadı).
Fiyat: Binance USDT-M perp (data/vaka, vaka_data.py). İşlemler Lighter / OKX'te; fark raporlanır.

Adımlar:
  1. Netleştirme: TARİH = çıkış zamanı mı, saat dilimi (5m mumda çıkış fiyatı var mı).
  2. Giriş zamanı tahmini: çıkıştan geriye doğru giriş fiyatına dokunan SON 5m mum (alt sınır süre).
  3. Kaldıraç = PnL% / fiyat hareketi %, marj = PnL$ / PnL%.
  4. Giriş bağlamı (yalnızca kapanmış mumlar), süreç (MAE/MFE), kademeli girişler.
  5. Rastgele 1000 an (coin başına, seed 9090) ile etki büyüklüğü (AUC / oran farkı). p-değeri YOK, test sayacına eklenmez.
  6. Bizim dondurulmuş kurallarla örtüşme (1H FVG, Fib A/B/C, dip tuzağı, trend filtresi); long'lar için ayna veri.
Çıktılar: vaka/*.csv, vaka/*.png, vaka/ozet.json. Rapor: rapor9.md (gorev9 çıktılarından elle yazıldı).
"""
import json
import os

import numpy as np
import pandas as pd

import engine as E
import gorev7 as G7

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "data", "vaka")
OUT = os.path.join(HERE, "vaka")
SEED = 9090
N_RAND = 1000
RAND_FROM, RAND_TO = "2026-10-01", "2026-12-13 23:00"
H = 3_600_000
M5 = 300_000
ROUND_STEP = {"LIT": 0.1, "BTC": 1000.0}
PIV_W = 3
EXIT_TOL = 0.003      # çıkış fiyatı 5m mum aralığının %0.3 yakınında: borsa farkı payı
MATCH_H = 2          # strateji sinyali ile Efe girişi arasında ±2 saat


# ---------------------------------------------------------------- data
def ld(sym, iv, mirror=False):
    df = pd.read_csv(os.path.join(D, f"{sym}USDT_{iv}.csv.gz"))
    d = {"t": df.t.values.astype(np.int64), "o": df.o.values.astype(float), "h": df.h.values.astype(float),
         "l": df.l.values.astype(float), "c": df.c.values.astype(float), "v": df.v.values.astype(float),
         "tf": E.TF_MS[iv], "sym": sym, "iv": iv}
    if mirror:
        d["o"], d["h"], d["l"], d["c"] = -d["o"], -d["l"], -d["h"], -d["c"]
    d["atr"] = E.atr(d["h"], d["l"], d["c"])
    for n in (20, 50, 200):
        e = pd.Series(d["c"]).ewm(span=n, adjust=False).mean().values.copy()
        e[:n - 1] = np.nan
        d[f"ema{n}"] = e
    d["rsi"] = rsi(d["c"])
    return d


def rsi(c, n=14):
    dc = np.diff(c, prepend=np.nan)
    up, dn = np.clip(dc, 0, None), np.clip(-dc, 0, None)
    au = pd.Series(up).ewm(alpha=1 / n, adjust=False, min_periods=n).mean().values
    ad = pd.Series(dn).ewm(alpha=1 / n, adjust=False, min_periods=n).mean().values
    with np.errstate(divide="ignore", invalid="ignore"):
        return 100 - 100 / (1 + au / ad)


DATA = {s: {iv: ld(s, iv) for iv in ("5m", "15m", "1h", "4h")} for s in ("LIT", "BTC")}
FUND = {s: pd.read_csv(os.path.join(D, f"{s}USDT_funding.csv.gz")) for s in ("LIT", "BTC")}
PIV = {s: E.pivots(DATA[s]["1h"]["h"], DATA[s]["1h"]["l"], PIV_W) for s in ("LIT", "BTC")}


def closed(d, T):
    """index of the last bar CLOSED at or before time T (ms)"""
    return int(np.searchsorted(d["t"] + d["tf"], T, side="right") - 1)


# ---------------------------------------------------------------- trades
def load_trades():
    T = pd.read_csv(os.path.join(OUT, "islemler_elle.csv"), dtype={"no": str})
    T["yerel"] = pd.to_datetime(T.tarih, format="%d.%m.%Y %H:%M")
    T["utc_ofs"] = np.where(T["not"].eq("Lighter"), 0, 3)       # bkz. netlestir(): Lighter UTC, diğerleri UTC+3
    T["cikis_utc"] = T.yerel - pd.to_timedelta(T.utc_ofs, unit="h")
    T["dir"] = np.where(T.yon.eq("SHORT"), -1, 1)
    mv = T.dir * (T.cikis / T.giris - 1) * 100
    T["hareket_pct"] = mv
    T["kaldirac"] = T.pnl_pct / mv
    T["marj_usd"] = T.pnl_usd / (T.pnl_pct / 100)
    T["pozisyon_usd"] = T.marj_usd * T.kaldirac
    return T


def netlestir(T):
    """For each LIT/BTC trade with a date: does the 5m bar at (date - offset) contain the exit / entry price?"""
    rows = []
    sub = T[T.ticker.isin(["LIT", "BTC"]) & T.yerel.notna()]
    for ofs in (0, 1, 2, 3):
        for hesap_grp, g in (("Lighter etiketli", sub[sub["not"].eq("Lighter")]),
                             ("diğer Efe", sub[sub.hesap.eq("Efe") & ~sub["not"].eq("Lighter")]),
                             ("Oslo Bot", sub[sub.hesap.eq("Oslo")])):
            ce = ge = cn = gn = 0
            for _, x in g.iterrows():
                d = DATA[x.ticker]["5m"]
                t = int((x.yerel - pd.Timedelta(hours=ofs)).value // 10**6)
                j = np.searchsorted(d["t"], t, side="right") - 1
                lo, hi = d["l"][j - 1:j + 2].min(), d["h"][j - 1:j + 2].max()
                if pd.notna(x.cikis):
                    cn += 1
                    ce += lo <= x.cikis <= hi
                if pd.notna(x.giris):
                    gn += 1
                    ge += lo <= x.giris <= hi
            rows.append(dict(utc_ofset=ofs, grup=hesap_grp, cikis_eslesen=ce, cikis_n=cn, giris_eslesen=ge, giris_n=gn))
    return pd.DataFrame(rows)


def exit_check(x):
    d = DATA[x.ticker]["5m"]
    t = int(x.cikis_utc.value // 10**6)
    j = int(np.searchsorted(d["t"], t, side="right") - 1)
    lo, hi = d["l"][j - 1:j + 2].min(), d["h"][j - 1:j + 2].max()
    inside = lo * (1 - EXIT_TOL) <= x.cikis <= hi * (1 + EXIT_TOL)
    gap = 0.0 if inside else (x.cikis / (hi if x.cikis > hi else lo) - 1) * 100
    return j, inside, gap


def find_entry(x, jx):
    """last 5m bar up to and including the exit bar whose range contains the entry price (tolerance 0 then 0.2%).
    This is a LOWER bound on the holding time; the number of touch episodes in the 48h before exit shows the ambiguity."""
    d = DATA[x.ticker]["5m"]
    lo_lim = max(0, jx - 21 * 288)
    for tol in (0.0, 0.002):
        hit = (d["l"][lo_lim:jx + 1] * (1 - tol) <= x.giris) & (d["h"][lo_lim:jx + 1] * (1 + tol) >= x.giris)
        idx = np.flatnonzero(hit)
        if len(idx):
            je = lo_lim + int(idx[-1])
            # ambiguity: separate touch episodes in the 48h before the exit
            w = hit[max(0, len(hit) - 576):]
            episodes = int(((w[1:] & ~w[:-1]).sum()) + (1 if len(w) and w[0] else 0))
            return je, tol, episodes
    return None, np.nan, 0


def first_touch(x, jx, start, tol):
    """earliest 5m bar after the previous exit of the same account+coin (max 7 days back) touching the entry price:
    an UPPER bound on the holding time (assumes one position per coin at a time)"""
    d = DATA[x.ticker]["5m"]
    lo = jx - 7 * 288
    if start is not None and pd.notna(start):
        lo = max(lo, int(np.searchsorted(d["t"], start.value // 10**6, side="right")))
    hit = (d["l"][lo:jx + 1] * (1 - tol) <= x.giris) & (d["h"][lo:jx + 1] * (1 + tol) >= x.giris)
    return lo + int(np.flatnonzero(hit)[0])


# ---------------------------------------------------------------- context features
def fvg_in(d, k, P, lookback=96):
    """is P inside an open (not completely filled) bearish / bullish FVG formed in the last `lookback` closed bars"""
    h, l = d["h"], d["l"]
    bear = bull = False
    for i in range(max(2, k - lookback + 1), k + 1):
        if l[i - 2] > h[i]:                       # bearish gap [h[i], l[i-2]]
            top, bot = l[i - 2], h[i]
            if (i == k or h[i + 1:k + 1].max() < top) and bot <= P <= top:
                bear = True
        if l[i] > h[i - 2]:                       # bullish gap [h[i-2], l[i]]
            top, bot = l[i], h[i - 2]
            if (i == k or l[i + 1:k + 1].min() > bot) and bot <= P <= top:
                bull = True
    return bear, bull


def swings(sym, k):
    """confirmed pivots (known at bar k): pivot j known at close of j+PIV_W"""
    ph, pl = PIV[sym]
    hi_idx = np.flatnonzero(ph[:max(0, k - PIV_W + 1)])
    lo_idx = np.flatnonzero(pl[:max(0, k - PIV_W + 1)])
    return hi_idx, lo_idx


def feats(sym, te, P):
    """context at time te (ms) for price P, closed bars only"""
    f = {}
    for iv in ("1h", "4h"):
        d = DATA[sym][iv]
        k = closed(d, te)
        a = d["atr"][k]
        for n in (20, 50, 200):
            e = d[f"ema{n}"][k]
            f[f"{iv}_ema{n}_ust"] = bool(P > e)
            f[f"{iv}_ema{n}_uzak_atr"] = (P - e) / a
        f[f"{iv}_ema50_egim_atr"] = (d["ema50"][k] - d["ema50"][k - 5]) / a
        f[f"{iv}_ema20_egim_atr"] = (d["ema20"][k] - d["ema20"][k - 5]) / a
        e20, e50, e200 = d["ema20"][k], d["ema50"][k], d["ema200"][k]
        f[f"{iv}_dizilim"] = "ayı" if e20 < e50 < e200 else "boğa" if e20 > e50 > e200 else "karışık"
    d = DATA[sym]["1h"]
    k = closed(d, te)
    a = d["atr"][k]
    f["atr1h_pct"] = a / P * 100
    for n in (8, 24, 96):
        lo, hi = d["l"][k - n + 1:k + 1].min(), d["h"][k - n + 1:k + 1].max()
        f[f"aralik{n}"] = (P - lo) / (hi - lo) if hi > lo else np.nan
    hi_idx, lo_idx = swings(sym, k)
    f["swing_h_uzak_atr"] = (d["h"][hi_idx[-1]] - P) / a if len(hi_idx) else np.nan
    f["swing_l_uzak_atr"] = (P - d["l"][lo_idx[-1]]) / a if len(lo_idx) else np.nan
    # sweep in the last 3 closed 1h bars: wick beyond the last swing confirmed before that bar, close back inside
    su = sd = False
    for m in range(k - 2, k + 1):
        hi_m, lo_m = swings(sym, m - 1)
        if len(hi_m) and d["h"][m] > d["h"][hi_m[-1]] and d["c"][m] < d["h"][hi_m[-1]]:
            su = True
        if len(lo_m) and d["l"][m] < d["l"][lo_m[-1]] and d["c"][m] > d["l"][lo_m[-1]]:
            sd = True
    f["sweep_yukari"], f["sweep_asagi"] = su, sd
    # retest of a broken level (last 96 bars): broken swing low retested from below / broken swing high from above
    rs = rl = False
    for j in lo_idx[lo_idx >= k - 96]:
        L = d["l"][j]
        if (d["c"][j + PIV_W:k + 1] < L).any() and L - 0.5 * a <= P <= L + 0.25 * a:
            rs = True
    for j in hi_idx[hi_idx >= k - 96]:
        Hh = d["h"][j]
        if (d["c"][j + PIV_W:k + 1] > Hh).any() and Hh - 0.25 * a <= P <= Hh + 0.5 * a:
            rl = True
    f["retest_kirik_destek"], f["retest_kirik_direnc"] = rs, rl
    st = ROUND_STEP[sym]
    f["yuvarlak_uzak_atr"] = abs(P - round(P / st) * st) / a
    f["fvg1h_ayi"], f["fvg1h_boga"] = fvg_in(d, k, P)
    d15 = DATA[sym]["15m"]
    k15 = closed(d15, te)
    f["fvg15_ayi"], f["fvg15_boga"] = fvg_in(d15, k15, P)
    f["rsi15"], f["rsi1h"] = d15["rsi"][k15], d["rsi"][k]
    for hrs in (4, 24):
        kk = closed(d, te - hrs * H)
        f[f"getiri_{hrs}s"] = (P / d["c"][kk] - 1) * 100
    v = d15["v"]
    f["hacim_orani"] = v[k15] / v[k15 - 20:k15].mean()
    hr = pd.Timestamp(te, unit="ms").hour
    f["saat_utc"] = hr
    f["seans"] = "Asya" if hr < 7 else "Avrupa" if hr < 13 else "ABD" if hr < 21 else "gece"
    b1, b4 = DATA["BTC"]["1h"], DATA["BTC"]["4h"]
    k1, k4 = closed(b1, te), closed(b4, te)
    f["btc_1h_ema50_ust"] = bool(b1["c"][k1] > b1["ema50"][k1])
    f["btc_4h_ema50_ust"] = bool(b4["c"][k4] > b4["ema50"][k4])
    f["btc_4h_ema50_egim_atr"] = (b4["ema50"][k4] - b4["ema50"][k4 - 5]) / b4["atr"][k4]
    f["btc_getiri_4s"] = (b1["c"][k1] / b1["c"][closed(b1, te - 4 * H)] - 1) * 100
    fu = FUND[sym]
    fr = fu[fu.t <= te]
    f["funding_pct"] = fr.rate.iloc[-1] * 100 if len(fr) and te - fr.t.iloc[-1] < 9 * H else np.nan
    # our frozen trend-short filter (Görev 2), as for a limit fill inside the 1h bar containing te
    i = int(np.searchsorted(d["t"], te, side="right") - 1)
    f["trend_filtresi_short"] = E.trend_short(d, DATA[sym]["4h"], OK4[sym], i, True)
    return f


OK4 = {s: E.trend4h_ok(DATA[s]["4h"])[0] for s in ("LIT", "BTC")}


def process(x, je, jx):
    d = DATA[x.ticker]["5m"]
    seg = slice(je + 1, jx)                       # bars strictly between entry and exit bars
    a = DATA[x.ticker]["1h"]["atr"][closed(DATA[x.ticker]["1h"], int(d["t"][je]))]
    if jx - je > 1:
        hi, lo = d["h"][seg].max(), d["l"][seg].min()
    else:
        hi = lo = x.giris
    adv = (hi - x.giris) if x.dir < 0 else (x.giris - lo)
    fav = (x.giris - lo) if x.dir < 0 else (hi - x.giris)
    adv, fav = max(adv, 0.0), max(fav, 0.0)
    real = x.dir * (x.cikis - x.giris)
    r = dict(tutma_saat=(d["t"][jx] - d["t"][je]) / H, mae_pct=adv / x.giris * 100, mae_atr=adv / a,
             mfe_pct=fav / x.giris * 100, mfe_atr=fav / a, alinan_mfe=real / fav if fav > 0 else np.nan,
             mae_kaldiracli_pct=adv / x.giris * 100 * x.kaldirac)
    # exit location (closed 1h bars at exit time)
    d1 = DATA[x.ticker]["1h"]
    te = int(x.cikis_utc.value // 10**6)
    k = closed(d1, te)
    a1 = d1["atr"][k]
    hi_idx, lo_idx = swings(x.ticker, k)
    lv = []
    if len(lo_idx):
        lv.append(("swing low", d1["l"][lo_idx[-1]]))
    if len(hi_idx):
        lv.append(("swing high", d1["h"][hi_idx[-1]]))
    for n in (20, 50, 200):
        lv.append((f"EMA{n}", d1[f"ema{n}"][k]))
    st = ROUND_STEP[x.ticker]
    lv.append(("yuvarlak", round(x.cikis / st) * st))
    near = [nm for nm, v in lv if abs(x.cikis - v) <= 0.3 * a1]
    r["cikis_yakin"] = ", ".join(near) if near else "-"
    return r


# ---------------------------------------------------------------- strategy overlap
def strategy_times(sym, mirror):
    d1, d4 = ld(sym, "1h", mirror), ld(sym, "4h", mirror)
    out = {}
    fv = E.gen_fvg(d1, E.htf_bear_mask(d1, d4))
    out["1H FVG"] = [int(d1["t"][s["i"]]) for s in fv]
    fb = E.gen_fib(d1)
    for kind in "ABC":
        out[f"Fib {kind}"] = [int(d1["t"][s["i"]] + (0 if s["limit"] else d1["tf"])) for s in fb if s["kind"] == kind]
    sg, _ = G7.scan(d1, d4)
    out["dip tuzağı"] = [int(d1["t"][s["e"]] + d1["tf"]) for s in sg]
    out["dip tuzağı (filtreli)"] = [int(d1["t"][s["e"]] + d1["tf"]) for s in sg if s["ok4"] and s["ok1"]]
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    T = load_trades()
    NL = netlestir(T)
    NL.to_csv(os.path.join(OUT, "netlestirme_saat.csv"), index=False)
    print(NL.to_string())

    # trades in exit order; the previous exit of the same account+coin bounds the earliest possible entry
    T = T.sort_values("cikis_utc", kind="stable")
    prev_exit, rows = {}, []
    for _, x in T.iterrows():
        r = dict(no=x.no)
        key = (x.hesap, x.ticker)
        if x.ticker in ("LIT", "BTC") and pd.notna(x.yerel):
            jx, inside, gap = exit_check(x)
            r.update(cikis_5m_icinde=inside, cikis_fark_pct=gap, onceki_cikis=prev_exit.get(key))
            if pd.notna(x.giris) and inside:
                je, tol, ep = find_entry(x, jx)
                if je is not None:
                    jf = first_touch(x, jx, prev_exit.get(key), tol)
                    r.update(giris_tol=tol, giris_dokunus_bolum48s=ep)
                    for tag, j in (("", je), ("_ilk", jf)):
                        te = int(DATA[x.ticker]["5m"]["t"][j])
                        r["giris_utc" + tag] = pd.Timestamp(te, unit="ms")
                        r.update({k + tag: v for k, v in process(x, j, jx).items()})
                        # entry inside bar j: features use bars closed by the bar's open
                        r.update({k + tag: v for k, v in feats(x.ticker, te, x.giris).items()})
            if inside:
                prev_exit[key] = x.cikis_utc
        rows.append(r)
    F = T.merge(pd.DataFrame(rows), on="no", how="left")
    F.to_csv(os.path.join(OUT, "islemler_baglam.csv"), index=False)

    # layering check: consecutive same account/coin/direction trades. Could trade i have been open while i-1 was?
    # Only if i's entry price was touched between i-1's earliest possible entry and i-1's exit.
    LAY = []
    G = F[F.giris_utc.notna()].sort_values("cikis_utc")
    for (hs, tk, yn), g in G.groupby(["hesap", "ticker", "yon"]):
        g = g.reset_index(drop=True)
        d = DATA[tk]["5m"]
        for i in range(1, len(g)):
            p_, x = g.iloc[i - 1], g.iloc[i]
            a_ = np.searchsorted(d["t"], p_.giris_utc_ilk.value // 10**6)
            b_ = np.searchsorted(d["t"], p_.cikis_utc.value // 10**6, side="right")
            touched = bool(((d["l"][a_:b_] <= x.giris) & (d["h"][a_:b_] >= x.giris)).any())
            LAY.append(dict(hesap=hs, ticker=tk, yon=yn, onceki=p_.no, sonraki=x.no, onceki_giris=p_.giris, sonraki_giris=x.giris,
                            onceki_cikis_utc=str(p_.cikis_utc), sonraki_giris_fiyati_onceki_acikken_goruldu=touched,
                            ara_saat=(x.giris_utc - p_.cikis_utc).total_seconds() / 3600))
    pd.DataFrame(LAY).to_csv(os.path.join(OUT, "kademeli_kontrol.csv"), index=False)

    # random moments
    rng = np.random.default_rng(SEED)
    R = []
    for sym in ("LIT", "BTC"):
        d = DATA[sym]["5m"]
        ok = np.flatnonzero((d["t"] >= pd.Timestamp(RAND_FROM).value // 10**6) & (d["t"] <= pd.Timestamp(RAND_TO).value // 10**6))
        for j in rng.choice(ok, N_RAND, replace=False):
            f = feats(sym, int(d["t"][j]), d["o"][j])
            f.update(ticker=sym, t=int(d["t"][j]))
            R.append(f)
    R = pd.DataFrame(R)
    R.to_csv(os.path.join(OUT, "rastgele_baglam.csv.gz"), index=False, compression="gzip")

    # effect sizes vs random
    num = ["1h_ema20_uzak_atr", "1h_ema50_uzak_atr", "1h_ema200_uzak_atr", "4h_ema50_uzak_atr", "4h_ema200_uzak_atr",
           "1h_ema50_egim_atr", "4h_ema50_egim_atr", "aralik8", "aralik24", "aralik96", "swing_h_uzak_atr", "swing_l_uzak_atr",
           "yuvarlak_uzak_atr", "rsi15", "rsi1h", "getiri_4s", "getiri_24s", "hacim_orani", "btc_getiri_4s", "funding_pct"]
    boo = ["1h_ema50_ust", "4h_ema50_ust", "4h_ema200_ust", "sweep_yukari", "sweep_asagi", "retest_kirik_destek",
           "retest_kirik_direnc", "fvg1h_ayi", "fvg1h_boga", "fvg15_ayi", "fvg15_boga", "btc_4h_ema50_ust", "trend_filtresi_short"]
    groups = [("LIT SHORT", "LIT", "SHORT", "Efe"), ("LIT LONG", "LIT", "LONG", "Efe"),
              ("BTC Efe", "BTC", None, "Efe"), ("BTC Oslo", "BTC", None, "Oslo")]
    eff = []
    for tag, gname, tk, yon, hes in [(tg,) + g for tg in ("", "_ilk") for g in groups]:
        g = F[(F.ticker == tk) & F.giris_utc.notna() & (F.hesap == hes) & ((F.yon == yon) if yon else True)]
        rr = R[R.ticker == tk]
        for c in num:
            x, y = g[c + tag].dropna().values, rr[c].dropna().values
            if len(x) == 0 or len(y) == 0:
                continue
            auc = ((x[:, None] > y[None, :]).mean() + 0.5 * (x[:, None] == y[None, :]).mean())
            eff.append(dict(giris=tag or "_son", grup=gname, n=len(x), ozellik=c, efe_medyan=np.median(x), rastgele_medyan=np.median(y),
                            efe_q25=np.quantile(x, .25), efe_q75=np.quantile(x, .75), auc=auc))
        for c in boo:
            x, y = g[c + tag].dropna().astype(float), rr[c].dropna().astype(float)
            eff.append(dict(giris=tag or "_son", grup=gname, n=len(x), ozellik=c, efe_oran=x.mean(), rastgele_oran=y.mean(),
                            fark_puan=(x.mean() - y.mean()) * 100))
    EFF = pd.DataFrame(eff)
    EFF.to_csv(os.path.join(OUT, "rastgele_karsilastirma.csv"), index=False)

    # strategy overlap
    ov = []
    st = {(s, m): strategy_times(s, m) for s in ("LIT", "BTC") for m in (False, True)}
    for _, x in F[F.giris_utc.notna()].iterrows():
        t0, t1 = int(x.giris_utc_ilk.value // 10**6), int(x.giris_utc.value // 10**6)
        S = st[(x.ticker, x.dir > 0)]
        hit = [k for k, ts in S.items() if any(t0 - MATCH_H * H <= t <= t1 + MATCH_H * H for t in ts)]
        ov.append(dict(no=x.no, ticker=x.ticker, yon=x.yon, hesap=x.hesap, eslesen=", ".join(hit) if hit else "-",
                       trend_filtresi=x.trend_filtresi_short if x.dir < 0 else None))
    OV = pd.DataFrame(ov)
    OV.to_csv(os.path.join(OUT, "strateji_ortusme.csv"), index=False)
    sig_counts = {f"{s} {'ayna(long)' if m else 'short'}": {k: len(v) for k, v in st[(s, m)].items()}
                  for (s, m) in st}

    # Lighter / OKX vs Binance price difference at exit (matched exits)
    diff = F[F.cikis_5m_icinde.notna()].copy()
    js = json.dumps(dict(sinyal_sayilari=sig_counts,
                         cikis_fark=diff.groupby(diff["not"].eq("Lighter"))["cikis_fark_pct"].describe().to_dict()),
                    ensure_ascii=False, indent=1, default=str)
    open(os.path.join(OUT, "ozet.json"), "w").write(js)
    print(js)


if __name__ == "__main__":
    main()
