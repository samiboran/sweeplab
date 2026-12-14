"""Görev 8 (EXPLORATORY, on the already-used Test A data): why is the weak-5 short worse than random?

Selection, trend rule and universe are exactly those of the pre-registration (c7aa841) and its interpretations (8a0f08e):
the weak-5 trades are read from zayif/A_islemler_zayif5.csv.gz, the random-5 books are built with the same procedure as
K1 (5 random coins of the day's universe, same trend rule, same 72h overlap rule), RAND_BOOKS independent books.

  python3 gorev8.py yon      # Part 1 (decomposition) + Part 2 (symmetric barrier test) -> g8/
  python3 gorev8.py hizli    # Part 3 (fast variant on 15m, closed before the next funding) -> g8/
  python3 gorev8.py ornek    # Part 4 (20 example charts) -> g8/ornekler/
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

import zayif as Z

HERE = Z.HERE
OUT = os.path.join(HERE, "g8")
D1 = os.path.join(HERE, "data", "1h_all")
D15 = os.path.join(HERE, "data", "15m")
H, DAY, M15 = Z.H, Z.DAY, 15 * 60_000
RAND_BOOKS = 20
RAND_MOMENTS = 20000
SEED = 8080
BARRIERS = [("1ATR", "atr", 1.0), ("2ATR", "atr", 2.0), ("2%", "pct", 0.02), ("5%", "pct", 0.05)]
HORIZONS = (24, 72)
FEES = Z.FEES
CLASSES = ("once_asagi", "once_yukari", "hicbiri", "belirsiz")


# ------------------------------------------------------------------ shared helpers
def universe():
    return pd.read_csv(os.path.join(HERE, "zayif", "A_evren.csv.gz"))


def random_books(U, n_books, seed):
    """K1 procedure, but the trades are kept: list of DataFrames (one per book)."""
    rng = np.random.default_rng(seed)
    days = sorted(U.day.unique())
    by = {T: g.reset_index(drop=True) for T, g in U.groupby("day")}
    books = []
    for b in range(n_books):
        open_until, rows = {}, []
        for T in days:
            g = by[T]
            for j in rng.choice(len(g), min(Z.PICK, len(g)), replace=False):
                r = g.iloc[j]
                if not r.trend or open_until.get(r.coin, -1) > T or not np.isfinite(r.gross):
                    continue
                open_until[r.coin] = r.exit_t
                rows.append(r)
        B = pd.DataFrame(rows)
        B["kitap"] = b
        books.append(B)
    return books


def atr1h(d):
    pc = np.r_[np.nan, d["c"][:-1]]
    tr = np.nanmax(np.c_[d["h"] - d["l"], np.abs(d["h"] - pc), np.abs(d["l"] - pc)], axis=1)
    return pd.Series(tr).ewm(alpha=1 / 14, adjust=False).mean().values


def funding_interval(ft, T):
    """hours between the last settlement at/before T (+1 min tolerance) and the next one after it"""
    j = np.searchsorted(ft, T + 60_000, side="right")
    if j == 0 or j >= len(ft):
        return np.nan
    return round((ft[j] - ft[j - 1]) / H, 2)


def day_p(a, b):
    """a, b: Series indexed by day (per-day mean of a 0/1 or numeric measure). Paired t-test over common days."""
    cm = a.index.intersection(b.index)
    d = (a[cm] - b[cm]).values
    if len(d) < 3:
        return np.nan, np.nan, 0
    t = stats.ttest_1samp(d, 0)
    return float(d.mean()), float(t.pvalue), len(d)


# ------------------------------------------------------------------ Part 1 + 2
def per_trade_measures(T, cache):
    """For each trade row (day, coin, E): 72h close path (short direction, no costs), barrier classes, ATR(1h),
    funding interval at entry."""
    out_paths = np.full((len(T), Z.HOLD_H), np.nan)
    recs = []
    for idx, r in enumerate(T.itertuples()):
        d, a, ft = cache(r.coin)
        t = d["t"]
        i = np.searchsorted(t, r.day)
        if i >= len(t) or t[i] != r.day:
            recs.append({})
            continue
        E = d["o"][i]
        j1 = min(i + Z.HOLD_H, len(t))
        seg_t = t[i:j1]
        k = ((seg_t - r.day) // H).astype(int)
        ok = k < Z.HOLD_H
        out_paths[idx, k[ok]] = (E - d["c"][i:j1][ok]) / E
        atr = a[i - 1] if i > 0 else np.nan
        rec = dict(atr_pct=atr / E, fund_aralik=funding_interval(ft, r.day))
        for name, kind, x in BARRIERS:
            up = E + x * atr if kind == "atr" else E * (1 + x)
            dn = E - x * atr if kind == "atr" else E * (1 - x)
            for hz in HORIZONS:
                m = (seg_t < r.day + hz * H)
                hs, ls = d["h"][i:j1][m], d["l"][i:j1][m]
                u, w = hs >= up, ls <= dn
                fu = np.argmax(u) if u.any() else 10**9
                fd = np.argmax(w) if w.any() else 10**9
                if not np.isfinite(atr) and kind == "atr":
                    c = np.nan
                elif fu == fd == 10**9:
                    c = "hicbiri"
                elif fu == fd:
                    c = "belirsiz"
                elif fd < fu:
                    c = "once_asagi"
                else:
                    c = "once_yukari"
                rec[f"{name}_{hz}"] = c
                rec[f"{name}_{hz}_bar"] = min(fu, fd) if min(fu, fd) < 10**9 else np.nan
        recs.append(rec)
    return out_paths, pd.DataFrame(recs, index=T.index)


def make_cache():
    store = {}

    def get(coin):
        if coin not in store:
            d = Z.load(os.path.join(D1, f"{coin}.csv.gz"))
            fp = os.path.join(D1, f"{coin}_funding.csv.gz")
            f = pd.read_csv(fp) if os.path.exists(fp) and os.path.getsize(fp) > 40 else pd.DataFrame({"t": []})
            store[coin] = (d, atr1h(d), np.sort(f.t.values.astype("int64")))
        return store[coin]
    return get


def path_stats(P):
    q = np.nanquantile(P, [0.1, 0.5, 0.9], axis=0)
    return pd.DataFrame({"ort": np.nanmean(P, 0), "p10": q[0], "ortanca": q[1], "p90": q[2], "n": np.isfinite(P).sum(0)},
                        index=np.arange(1, Z.HOLD_H + 1))


def run_yon():
    os.makedirs(OUT, exist_ok=True)
    U = universe()
    W = pd.read_csv(os.path.join(HERE, "zayif", "A_islemler_zayif5.csv.gz"))
    W["grup"] = "zayif5"
    R = pd.concat(random_books(U, RAND_BOOKS, SEED), ignore_index=True)
    R["grup"] = "rastgele5"
    # random moments: any coin of the day's universe at a random hour of that day
    rng = np.random.default_rng(SEED + 1)
    pick = U.iloc[rng.integers(0, len(U), RAND_MOMENTS)][["day", "coin"]].copy()
    pick["day"] = pick.day + rng.integers(0, 24, RAND_MOMENTS) * H
    pick["gun"] = (pick.day // DAY) * DAY
    pick["grup"] = "rastgele_an"
    cache = make_cache()
    res = {}
    for name, T in (("zayif5", W), ("rastgele5", R), ("rastgele_an", pick)):
        T = T.reset_index(drop=True)
        P, M = per_trade_measures(T, cache)
        T = pd.concat([T, M], axis=1)
        if "gun" not in T:
            T["gun"] = T.day
        res[name] = (T, P)
        np.save(os.path.join(OUT, f"yol_{name}.npy"), P.astype("float32"))
        T.to_csv(os.path.join(OUT, f"yon_{name}.csv.gz"), index=False)
        print(name, len(T), flush=True)
    summarize_yon(res)


def summarize_yon(res):
    W, PW = res["zayif5"]
    R, PR = res["rastgele5"]
    A, PA = res["rastgele_an"]
    o = {}
    # ---- Part 1: paths
    sw, sr, sa = path_stats(PW), path_stats(PR), path_stats(PA)
    pd.concat({"zayif5": sw, "rastgele5": sr, "rastgele_an": sa}, axis=1).to_csv(os.path.join(OUT, "yol_ozet.csv"))
    for nm, s in (("zayif5", sw), ("rastgele5", sr)):
        o[f"yol_{nm}"] = dict(en_dusuk_ort=float(s.ort.min() * 100), en_dusuk_saat=int(s.ort.idxmin()),
                              h1=float(s.ort[1] * 100), h6=float(s.ort[6] * 100), h24=float(s.ort[24] * 100), h72=float(s.ort[72] * 100),
                              ortanca72=float(s.ortanca[72] * 100), p10_72=float(s.p10[72] * 100), p90_72=float(s.p90[72] * 100))
    # day-clustered difference of the path at selected hours
    for hh in (1, 3, 6, 12, 24, 48, 72):
        a = pd.Series(PW[:, hh - 1], index=W.day).groupby(level=0).mean().dropna()
        b = pd.Series(PR[:, hh - 1], index=R.day).groupby(level=0).mean().dropna()
        m, p, n = day_p(a, b)
        o[f"yol_fark_h{hh}"] = dict(fark=m * 100, p=p, gun=n)
    # trimmed means (are a few squeezes driving the mean?)
    for nm, T in (("zayif5", W), ("rastgele5", R)):
        g = T.gross.values
        lo, hi = np.quantile(g, [0.01, 0.99])
        o[f"brut_{nm}"] = dict(ort=g.mean() * 100, ortanca=np.median(g) * 100, kirpik_1_99=g[(g >= lo) & (g <= hi)].mean() * 100,
                               en_kotu_1pct_payi=float(g[g < lo].sum() / g.sum()) if g.sum() != 0 else np.nan,
                               en_kotu_1pct_ort=float(g[g < lo].mean() * 100))
        st = T[T.cikis == "stop"]
        o[f"stop_{nm}"] = dict(stop_pct=len(st) / len(T) * 100, ilk6s_stop_payi=float((st.hold_h < 6).mean() * 100),
                               ilk6s_tum_islem_pct=float((st.hold_h < 6).sum() / len(T) * 100))
        f = T.funding.values * 100
        o[f"funding_{nm}"] = dict(ort=f.mean(), ortanca=np.median(f), p10=np.quantile(f, 0.1), p90=np.quantile(f, 0.9),
                                  p1=np.quantile(f, 0.01), aralik_dagilim={str(k): int(v) for k, v in T.fund_aralik.value_counts().items()},
                                  kisa_aralik_pct=float((T.fund_aralik < 8).mean() * 100),
                                  funding_kisa_aralik_ort=float(T.funding[T.fund_aralik < 8].mean() * 100) if (T.fund_aralik < 8).any() else np.nan,
                                  funding_8s_ort=float(T.funding[T.fund_aralik >= 8].mean() * 100))
        o[f"ayristirma_{nm}"] = {str(fee): dict(brut=T.gross.mean() * 100, funding=T.funding.mean() * 100, komisyon=-fee * 100,
                                               net=(T.gross + T.funding - fee).mean() * 100) for fee in FEES}
    # ---- Part 2: barrier classes
    rows = []
    for name, _, _ in BARRIERS:
        for hz in HORIZONS:
            col = f"{name}_{hz}"
            for c in CLASSES:
                share = lambda T: (T[col] == c)[T[col].notna()]
                sw_, sr_, sa_ = share(W), share(R), share(A)
                a = sw_.groupby(W.day[sw_.index]).mean()
                b = sr_.groupby(R.day[sr_.index]).mean()
                m, p, n = day_p(a, b)
                a2 = sa_.groupby(A.gun[sa_.index]).mean()
                m2, p2, _ = day_p(a, a2)
                rows.append(dict(bariyer=name, sure_h=hz, sinif=c, zayif5=sw_.mean() * 100, rastgele5=sr_.mean() * 100,
                                 rastgele_an=sa_.mean() * 100, fark_r5=m * 100, p_r5=p, gun=n, fark_an=m2 * 100, p_an=p2))
    Y = pd.DataFrame(rows)
    Y.to_csv(os.path.join(OUT, "yon_tablo.csv"), index=False)
    json.dump(o, open(os.path.join(OUT, "yon_ozet.json"), "w"), indent=1, default=float)
    print(json.dumps(o, indent=1, default=float)[:4000])
    print(Y.round(3).to_string())


# ------------------------------------------------------------------ Part 3
def load15(coin):
    p = os.path.join(D15, f"{coin}.csv.gz")
    if not os.path.exists(p):
        return None
    return Z.load(p)


def atr_series(d):
    return atr1h(d)


def fast_trade(d15, a15, a1h_at, ft, T, variant):
    """Short at the open of the first 15m bar at/after T (= the 00:00 bar). Exit before the next funding (>= 5 min
    before; with 15m bars the last usable exit is the open of the last 15m bar that starts at or before next-5min...
    i.e. the close of the last bar that ENDS at or before next_funding - 5 min). Returns dict or None."""
    t = d15["t"]
    i = np.searchsorted(t, T)
    if i >= len(t) or t[i] - T >= M15:
        return None
    E, t0 = d15["o"][i], t[i]
    j = np.searchsorted(ft, t0 + 60_000, side="right")          # settlements within 1 min of entry count as before it
    if j >= len(ft):
        return None
    nxt = ft[j]
    if nxt - t0 < 30 * 60_000:
        return dict(skip="funding<30dk")
    deadline = nxt - 5 * 60_000                                   # must be flat by then
    hold_end = {"H1": t0 + H, "H2": t0 + 4 * H}.get(variant, np.inf)
    end_t = min(deadline, hold_end)                               # exit time = end of the last bar ending <= end_t
    last = np.searchsorted(t, end_t - M15, side="right") - 1      # last bar with t + 15m <= end_t
    if last < i:
        return None
    if variant in ("H3", "H4"):
        Rd = a15[i - 1] if variant == "H3" else a1h_at
        if not np.isfinite(Rd) or Rd <= 0:
            return None
        S, Tg = E + Rd, E - 2 * Rd
        hs, ls = d15["h"][i:last + 1], d15["l"][i:last + 1]
        sh, th = hs >= S, ls <= Tg
        si = np.argmax(sh) if sh.any() else 10**9
        ti = np.argmax(th) if th.any() else 10**9
        if si <= ti and si < 10**9:
            x = i + si
            px = S if si == 0 else max(S, d15["o"][x])
            why, ex_t = "stop", t[x] + M15
        elif ti < 10**9:
            x = i + ti
            px, why, ex_t = Tg, "hedef", t[x] + M15
        else:
            px, why, ex_t = d15["c"][last], "sure", t[last] + M15
        risk = Rd / E
    else:
        px, why, ex_t = d15["c"][last], "sure", t[last] + M15
        risk = np.nan
    nf = int(((ft > t0 + 60_000) & (ft < ex_t)).sum())           # funding settlements while in the trade (must be 0)
    return dict(E=E, exit=px, cikis=why, gross=(E - px) / E, risk=risk, hold_min=(ex_t - t0) / 60_000,
                next_funding_min=(nxt - t0) / 60_000, funding_say=nf)


def run_hizli():
    os.makedirs(OUT, exist_ok=True)
    U = universe()
    W = U.sort_values("zayiflik").groupby("day").head(Z.PICK)
    W = W[W.trend.astype(bool)][["day", "coin"]].assign(grup="zayif5", kitap=-1)
    # random-5 with the same trend rule (positions are closed the same day, so the 72h overlap rule never binds)
    rng = np.random.default_rng(SEED + 2)
    Rr = []
    for b in range(RAND_BOOKS):
        for T, g in U.groupby("day"):
            s = g.iloc[rng.choice(len(g), min(Z.PICK, len(g)), replace=False)]
            s = s[s.trend.astype(bool)]
            Rr.append(s[["day", "coin"]].assign(grup="rastgele5", kitap=b))
    S = pd.concat([W, pd.concat(Rr)], ignore_index=True)
    cache1 = make_cache()
    rows = []
    for coin, g in S.groupby("coin"):
        d15 = load15(coin)
        if d15 is None:
            continue
        a15 = atr1h(d15)
        d1, a1, ft = cache1(coin)
        for r in g.itertuples():
            i1 = np.searchsorted(d1["t"], r.day)
            a1h = a1[i1 - 1] if 0 < i1 <= len(a1) else np.nan
            for v in ("H1", "H2", "H3", "H4"):
                x = fast_trade(d15, a15, a1h, ft, r.day, v)
                if x is None:
                    continue
                rows.append(dict(day=r.day, coin=coin, grup=r.grup, kitap=r.kitap, varyant=v, **x))
    X = pd.DataFrame(rows)
    X.to_csv(os.path.join(OUT, "hizli_islemler.csv.gz"), index=False)
    summarize_hizli(X)


MIN_RISK = 0.0005   # data guard: ATR below 0.05% of price = frozen / halted price (e.g. FTT, SRM, COCOS before delisting)


def summarize_hizli(X):
    X = X[X.get("skip").isna()] if "skip" in X else X
    bad = X.varyant.isin(["H3", "H4"]) & ~(X.risk >= MIN_RISK)
    json.dump({"atilan_donmus_fiyat": {f"{v}_{g}": int(n) for (v, g), n in X[bad].groupby(["varyant", "grup"]).size().items()},
               "atlanan_funding_30dk": int(X.get("skip", pd.Series(dtype=object)).notna().sum()) if "skip" in X else 0},
              open(os.path.join(OUT, "hizli_atilan.json"), "w"), indent=1)
    X = X[~bad]
    rows = []
    split = np.median(X.day.unique())
    for v in ("H1", "H2", "H3", "H4"):
        for fee in FEES:
            g = X[X.varyant == v]
            w, r = g[g.grup == "zayif5"], g[g.grup == "rastgele5"]
            wn, rn = w.gross - fee, r.gross - fee
            a = wn.groupby(w.day).mean()
            b = rn.groupby(r.day).mean()
            m, p, n = day_p(a, b)
            pt = stats.ttest_1samp(a.values, 0).pvalue
            row = dict(varyant=v, komisyon=fee * 100, n=len(w), gun=w.day.nunique(), kazanma=(wn > 0).mean() * 100 if v in ("H1", "H2") else (w.cikis == "hedef").mean() * 100,
                       net_pct=wn.mean() * 100, rastgele_net_pct=rn.mean() * 100, fark_gunluk=m * 100, p_fark=p, p_net0=pt,
                       funding_say=int(w.funding_say.sum() + r.funding_say.sum()), tutma_dk=w.hold_min.mean(),
                       ilk_yari=(wn[w.day < split]).mean() * 100, ikinci_yari=(wn[w.day >= split]).mean() * 100)
            if v in ("H3", "H4"):
                wr, rr = wn / w.risk, rn / r.risk
                ar = wr.groupby(w.day).mean()
                br = rr.groupby(r.day).mean()
                mR, pR, _ = day_p(ar, br)
                row.update(net_R=wr.mean(), rastgele_net_R=rr.mean(), fark_R=mR, p_fark_R=pR, komisyon_R=(fee / w.risk).mean(),
                           basa_bas=100 / 3, hedef_pct=(w.cikis == "hedef").mean() * 100, stop_pct=(w.cikis == "stop").mean() * 100,
                           sure_pct=(w.cikis == "sure").mean() * 100, risk_pct_ort=w.risk.mean() * 100,
                           ilk_yari_R=wr[w.day < split].mean(), ikinci_yari_R=wr[w.day >= split].mean())
            rows.append(row)
    Y = pd.DataFrame(rows)
    Y.to_csv(os.path.join(OUT, "hizli_tablo.csv"), index=False)
    pd.set_option("display.width", 250)
    print(Y.round(3).to_string())


# ------------------------------------------------------------------ Part 4
def run_ornek():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import ozel
    od = os.path.join(OUT, "ornekler")
    os.makedirs(od, exist_ok=True)
    T = pd.read_csv(os.path.join(OUT, "yon_zayif5.csv.gz"))
    # blind-label set: 300 signals of the 11 majors (Görev 2). Test A has no majors, but check explicitly.
    try:
        K = ozel.read_key()
        blind = set(K.coin.astype(str).str.upper()) if "coin" in K else set()
    except Exception as e:
        blind = set()
        print("kör anahtar okunamadı:", e)
    T = T[~T.coin.str[:-4].isin({b.replace("USDT", "") for b in blind})]
    rng = np.random.default_rng(SEED + 3)
    cache1 = make_cache()
    secim = []
    for c in CLASSES:
        g = T[T["1ATR_24"] == c]
        secim.append(g.iloc[rng.choice(len(g), min(5, len(g)), replace=False)])
    S = pd.concat(secim)
    for k, r in enumerate(S.itertuples()):
        d = load15(r.coin)
        d1, a1, ft = cache1(r.coin)
        i1 = np.searchsorted(d1["t"], r.day)
        atr = a1[i1 - 1]
        t = d["t"]
        m = (t >= r.day - 12 * H) & (t < r.day + 24 * H)
        tt = pd.to_datetime(t[m], unit="ms")
        E = d["o"][np.searchsorted(t, r.day)]
        fig, ax = plt.subplots(figsize=(11, 4.6), dpi=110)
        w = 0.008
        for x, o_, h_, l_, c_ in zip(tt, d["o"][m], d["h"][m], d["l"][m], d["c"][m]):
            col = "#26a69a" if c_ >= o_ else "#ef5350"
            ax.vlines(x, l_, h_, color=col, lw=0.7, zorder=3)
            ax.vlines(x, min(o_, c_), max(o_, c_), color=col, lw=2.4, zorder=3)
        for kk, ls in ((1, "--"), (2, ":")):
            ax.axhline(E + kk * atr, color="#ef5350", ls=ls, lw=1, label=f"+{kk} ATR(1h)")
            ax.axhline(E - kk * atr, color="#26a69a", ls=ls, lw=1, label=f"−{kk} ATR(1h)")
        ax.axhline(E, color="k", lw=0.8, label="giriş")
        x0 = pd.to_datetime(r.day, unit="ms")
        ax.axvline(x0, color="k", lw=0.6, alpha=0.5, zorder=1)
        ax.axvline(x0 + pd.Timedelta(hours=24), color="#555", lw=0.8, ls="-.", zorder=1)
        for f in ft[(ft > r.day - 12 * H) & (ft < r.day + 24 * H)]:
            ax.axvline(pd.to_datetime(f, unit="ms"), color="#8e44ad", lw=0.9, alpha=0.45, zorder=0)
        ax.set_title(f"{r.coin}  {x0:%Y-%m-%d}  sınıf (±1 ATR, 24s): {S['1ATR_24'].iloc[k]}  | zayıflık {r.zayiflik*100:.1f}%"
                     f"  | mor: funding zamanları, kesikli dikey: 24s sınırı (sınıf 1h mumlarla)", fontsize=9)
        ax.legend(fontsize=7, ncol=3, loc="upper left", frameon=False)
        fig.autofmt_xdate()
        fig.tight_layout()
        fig.savefig(os.path.join(od, f"{k+1:02d}_{S['1ATR_24'].iloc[k]}_{r.coin}_{x0:%Y%m%d}.png"))
        plt.close(fig)
    print(len(S), "grafik; kör set çakışma kontrolü:", len(blind), "kör coin")


if __name__ == "__main__":
    {"yon": run_yon, "hizli": run_hizli, "ornek": run_ornek}[sys.argv[1]]()
