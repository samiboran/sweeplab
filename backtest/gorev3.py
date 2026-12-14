"""Görev 3: do Fib A (3R, S1) wins cluster in time, regime or shape?

No new signals and no parameter changes: uses results/fibA_3R_trend.csv.gz (Görev 2)
and re-reads setup metadata from the same deterministic generator (checked equal).
Every comparison is winners vs losers and strategy vs random control.
Writes backtest/rapor3.md (no images). Cluster-shape images go into an AES-encrypted
zip (kumeler_grafik.zip); the password is written OUTSIDE the repo.

Fixed before looking at results:
  control (main) : the other 10 coins at the SAME moment (close of their 1h bar that
                   ends at the fill-bar open), same ATR-relative stop/target
  control (2nd)  : same coin, 10 random 1h bars 12..168 h AFTER the signal
  (a first draft drew same-coin bars within +-7 days; bars BEFORE the signal
   'know' the drop that defines the signal -> look-ahead in the control; replaced)
  halves         : split at the median entry time of all Fib A S1 signals
  'düşüş' regime : BTC 20-day return in the lowest quartile (cutoff from first half);
                   secondary: BTC daily close < EMA50 and EMA50 < EMA200
  hold baseline  : short at the same entry, exit at the close 5 days (120 1h bars) later
  shape          : last 60 closed 1h closes, (close - entry)/ATR(1h); k-means k=4,6,8
                   and DTW (Sakoe-Chiba window 6) average-linkage, k=4,6,8; seed 31
  good cluster   : highest first-half mean net R among clusters with n>=20
"""
import os
import secrets
import sys

import numpy as np
import pandas as pd
from scipy import stats
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

import engine as E

FEE = 0.0010
K_RAND = 10
WIN_LO, WIN_HI = 12, 168
SEED = 31
N_PERM = 10_000
PATH_N = 60
DTW_WIN = 6
KS = (4, 6, 8)
MIN_CLUSTER = 20
HOLD_BARS = 120
OUT = os.path.join(E.HERE, "results")
FIGDIR = os.path.join(E.HERE, "kumeler_grafik")
PW_FILE = os.environ.get("ZIP_PW_FILE", "/tmp/kumeler_zip_sifre.txt")

TESTS = []   # (section, label, p) -- every strategy test of this task, for multiplicity


def T(section, label, p, eff=np.nan):
    """eff = signed effect in the direction 'strategy better' (> 0 good for the strategy)"""
    TESTS.append((section, label, float(p) if p is not None and np.isfinite(p) else np.nan,
                  float(eff) if eff is not None and np.isfinite(eff) else np.nan))
    return p


def f(x, nd=3):
    if x is None or (isinstance(x, (float, np.floating)) and not np.isfinite(x)):
        return ""
    return f"{x:.{nd}f}"


# ---------------------------------------------------------------- data + features
def load_all():
    tr = pd.read_csv(os.path.join(OUT, "fibA_3R_trend.csv.gz"))
    tr = tr[tr.variant == "S1"].copy()
    tr["net"] = tr.R_gross + tr.funding_R - FEE / tr.stop_pct
    tr["win"] = tr.outcome.eq("target")
    D = {}
    for s in E.SYMBOLS:
        d1, d4 = E.load(s, "1h"), E.load(s, "4h")
        _, ex4 = E.trend4h_ok(d4)
        D[s] = dict(d1=d1, d4=d4, er4=ex4["er"], fund=E.load_funding(s))
    return tr, D


def btc_daily(d1):
    df = pd.DataFrame(dict(t=d1["t"], c=d1["c"]))
    df["day"] = df.t // E.DAY_MS
    g = df.groupby("day").agg(c=("c", "last"), n=("c", "size"))
    g = g[g.n == 24]
    close_t = (g.index.values + 1) * E.DAY_MS
    c = g.c.values
    e50 = pd.Series(c).ewm(span=50, adjust=False).mean().values.copy()
    e200 = pd.Series(c).ewm(span=200, adjust=False).mean().values.copy()
    e50[:49] = np.nan
    e200[:199] = np.nan
    ret20 = c / np.r_[np.full(20, np.nan), c[:-20]] - 1
    return close_t, dict(btc_c_ema50=c / e50 - 1, btc_ema50_200=e50 / e200 - 1, btc_ret20=ret20,
                         btc_down=(c < e50) & (e50 < e200))


def feature_table(D):
    """Per coin, per 1h bar j: regime features known at the close of bar j."""
    btc_t, btc = btc_daily(D["BTC"]["d1"])
    # market: 24h return of every coin on a common hourly grid
    closes = {s: pd.Series(D[s]["d1"]["c"], index=D[s]["d1"]["t"]) for s in E.SYMBOLS}
    grid = pd.DataFrame(closes).sort_index()
    ret24 = grid / grid.shift(24) - 1
    mkt_ret = ret24.mean(axis=1)
    mkt_down = (ret24 < 0).sum(axis=1).where(ret24.notna().any(axis=1))
    F = {}
    for s in E.SYMBOLS:
        d1, d4 = D[s]["d1"], D[s]["d4"]
        t_close = d1["t"] + d1["tf"]
        kb = np.searchsorted(btc_t, t_close, side="right") - 1
        k4 = np.searchsorted(d4["t"] + d4["tf"], t_close, side="right") - 1
        atrp = d4["atr"] / d4["c"]
        win = np.lib.stride_tricks.sliding_window_view(np.r_[np.full(499, np.nan), atrp], 500)
        with np.errstate(invalid="ignore"):
            rank = (win <= atrp[:, None]).sum(1) / np.isfinite(win).sum(1)
        rank[np.isfinite(win).sum(1) < 500] = np.nan
        ft, _ = D[s]["fund"]
        raw = pd.read_csv(os.path.join(E.DATA, f"{s}_funding.csv.gz"))
        kf = np.searchsorted(ft, t_close, side="right") - 1
        row = dict(
            btc_c_ema50=np.where(kb >= 0, btc["btc_c_ema50"][kb], np.nan),
            btc_ema50_200=np.where(kb >= 0, btc["btc_ema50_200"][kb], np.nan),
            btc_ret20=np.where(kb >= 0, btc["btc_ret20"][kb], np.nan),
            btc_down=np.where(kb >= 0, btc["btc_down"][kb], False),
            er4h=np.where(k4 >= 0, D[s]["er4"][k4], np.nan),
            mkt_ret24=mkt_ret.reindex(d1["t"]).values,
            mkt_down=mkt_down.reindex(d1["t"]).values,
            atr4h_rank=np.where(k4 >= 0, rank[k4], np.nan),
            funding=np.where(kf >= 0, raw.rate.values[np.clip(kf, 0, None)], np.nan),
        )
        F[s] = pd.DataFrame(row)
    return F


VARS = [("btc_c_ema50", "BTC 1d kapanış/EMA50 − 1"), ("btc_ema50_200", "BTC 1d EMA50/EMA200 − 1"),
        ("btc_ret20", "BTC son 20 gün getirisi"), ("er4h", "coin 4h ER(20)"),
        ("mkt_ret24", "11 coin ort. 24s getiri"), ("mkt_down", "son 24s'te düşen coin sayısı"),
        ("atr4h_rank", "4h ATR% yüzdeliği (son 500)"), ("funding", "son funding oranı")]


def path_of(d1, j, E0, atr):
    c = d1["c"][j - PATH_N + 1:j + 1]
    return (c - E0) / atr if len(c) == PATH_N and np.isfinite(atr) and atr > 0 else None


def build(tr, D, F):
    rng = np.random.default_rng(SEED)
    # setup metadata from the same generator (no new signals: must match Görev 2 exactly)
    meta = {}
    for s in E.SYMBOLS:
        for sg in E.gen_fib(D[s]["d1"]):
            if sg["kind"] == "A":
                meta[(s, sg["i"])] = sg
    rows, rnd = [], []
    for _, r in tr.iterrows():
        s, i = r.coin, int(r.i)
        d1 = D[s]["d1"]
        sg = meta[(s, i)]
        assert abs(sg["E"] - r.E) < 1e-9 * abs(r.E), "signal mismatch"
        j = i - 1                                   # last closed bar before the intrabar fill
        atr_j = d1["atr"][j]
        o, c, l, v = d1["o"], d1["c"], d1["l"], d1["v"]
        Dd = sg["H"] - sg["L"]
        a1, b = sg["a1"], sg["b"]
        x = dict(sid=r.sid, coin=s, i=i, entry_time=r.entry_time, net=r.net, win=r.win, outcome=r.outcome,
                 trend=r.trend, star=bool(sg["star"]),
                 drop_atr=Dd / atr_j, depth=(d1["h"][b + 1:i].max() - sg["L"]) / Dd if i > b + 1 else np.nan,
                 gap_bars=b - a1 - 1, wick1=(min(o[a1], c[a1]) - l[a1]) / atr_j,
                 wick2=(min(o[b], c[b]) - l[b]) / atr_j,
                 vol_ratio=v[j] / v[j - 20:j].mean() if v[j - 20:j].mean() > 0 else np.nan)
        x.update({k: F[s][k].values[j] for k, _ in VARS})
        x["btc_down"] = bool(F[s]["btc_down"].values[j])
        # 5-day hold baseline from the same fill, same R unit (S1 stop distance)
        risk = r.S - r.E
        ex = min(i + HOLD_BARS - 1, len(c) - 1)
        ft, cum = D[s]["fund"]
        fund = cum[np.searchsorted(ft, d1["t"][ex] + d1["tf"], "right")] - cum[np.searchsorted(ft, d1["t"][i], "right")]
        x["hold_net"] = (r.E - c[ex]) / risk + fund / r.stop_pct - FEE / r.stop_pct
        x["path"] = path_of(d1, j, r.E, atr_j)
        rows.append(x)
        # controls, causal (only information available at the fill):
        #  xs  = the other coins at the same moment (entry at the close of their bar that ends at the fill-bar open)
        #  fwd = same coin, 10 random bars 12..168 h AFTER the signal
        ds, dt = (r.S - r.E) / r.atr, (r.E - r["T"]) / r.atr
        Hh = E.MAX_HOLD_DAYS * E.DAY_MS // d1["tf"]
        t_ref = d1["t"][i] - d1["tf"]
        others = [o2 for o2 in E.SYMBOLS if o2 != s]
        order = rng.permutation(len(others))
        cands = []
        for q, oi in enumerate(order):
            s2 = others[oi]
            d2 = D[s2]["d1"]
            k = int(np.searchsorted(d2["t"], t_ref))
            if k < len(d2["t"]) and d2["t"][k] == t_ref:
                cands.append(("xs", q, s2, d2, k))
        n = len(c)
        ks = np.arange(i + WIN_LO, i + WIN_HI + 1)
        ks = ks[(ks + Hh + 1 < n) & np.isfinite(d1["atr"][np.clip(ks, 0, n - 1)])]
        for q, k in enumerate(rng.choice(ks, min(K_RAND, len(ks)), replace=False) if len(ks) else []):
            cands.append(("fwd", q, s, d1, int(k)))
        for ctl, q, s2, d2, k in cands:
            a2 = d2["atr"][k]
            if not np.isfinite(a2) or k < PATH_N or k + Hh + 1 >= len(d2["c"]):
                continue
            e = d2["c"][k]
            rr = E.simulate(d2, dict(i=int(k), limit=False, E=e, atr=a2), e + ds * a2, e - dt * a2, D[s2]["fund"], 1.0)
            if rr is None:
                continue
            y = dict(sid=r.sid, ctl=ctl, draw=q, coin=s2, k=int(k), entry_time=rr["entry_time"], trend=r.trend,
                     net=rr["R_gross"] + rr["funding_R"] - FEE / rr["stop_pct"], win=rr["outcome"] == "target",
                     path=path_of(d2, k, e, a2))
            y.update({kk: F[s2][kk].values[k] for kk, _ in VARS})
            y["btc_down"] = bool(F[s2]["btc_down"].values[k])
            rnd.append(y)
    S, R = pd.DataFrame(rows), pd.DataFrame(rnd)
    tmid = S.entry_time.median()
    S["half"] = np.where(S.entry_time < tmid, 1, 2)
    R["half"] = np.where(R.entry_time < tmid, 1, 2)
    return S, R, tmid


# ---------------------------------------------------------------- tests
def runs_test(x):
    x = np.asarray(x, bool)
    n1, n2 = x.sum(), (~x).sum()
    n = n1 + n2
    if n1 == 0 or n2 == 0:
        return np.nan, np.nan, np.nan
    runs = 1 + (x[1:] != x[:-1]).sum()
    mu = 2 * n1 * n2 / n + 1
    var = 2 * n1 * n2 * (2 * n1 * n2 - n) / (n ** 2 * (n - 1))
    z = (runs - mu) / np.sqrt(var)
    return runs, z, 2 * stats.norm.sf(abs(z))


def acf_lb(x, L=5):
    x = np.asarray(x, float) - np.mean(x)
    n = len(x)
    den = (x ** 2).sum()
    ac = np.array([(x[k:] * x[:-k]).sum() / den for k in range(1, L + 1)]) if n > L + 1 else np.full(L, np.nan)
    Q = n * (n + 2) * np.sum(ac ** 2 / (n - np.arange(1, L + 1))) if n > L + 1 else np.nan
    return ac, stats.chi2.sf(Q, L) if np.isfinite(Q) else np.nan


def welch(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if len(a) < 2 or len(b) < 2:
        return np.nan
    return stats.ttest_ind(a, b, equal_var=False).pvalue


def grp(df):
    return (len(df), df.win.mean() * 100 if len(df) else np.nan, df.net.mean() if len(df) else np.nan)


def cluster_t(x, groups):
    """mean of x with cluster-robust SE (clusters = groups); returns t, p, G, n_eff"""
    x = np.asarray(x, float)
    n = len(x)
    m = x.mean()
    se_iid = x.std(ddof=1) / np.sqrt(n)
    s = pd.Series(x - m).groupby(np.asarray(groups)).sum().values
    G = len(s)
    se_cl = np.sqrt(G / (G - 1) * (s ** 2).sum()) / n
    t = m / se_cl
    return t, 2 * stats.t.sf(abs(t), G - 1), G, n * (se_iid / se_cl) ** 2


def perm_cluster(x, mask, rng, n=N_PERM):
    """one-sided: P(mean of a random subset of the same size >= observed cluster mean)"""
    x = np.asarray(x, float)
    m = int(mask.sum())
    if m == 0:
        return np.nan
    obs = x[mask].mean()
    sims = np.array([x[rng.permutation(len(x))[:m]].mean() for _ in range(n)])
    return (np.sum(sims >= obs - 1e-12) + 1) / (n + 1)


def perm_best(x, labels, obs_best, rng, n=N_PERM):
    """selection-adjusted: P(best cluster mean >= observed best) when labels are shuffled"""
    x = np.asarray(x, float)
    labs = np.asarray(labels)
    ok = [c for c in np.unique(labs) if (labs == c).sum() >= MIN_CLUSTER]
    cnt = 0
    for _ in range(n):
        p = x[rng.permutation(len(x))]
        cnt += max(p[labs == c].mean() for c in ok) >= obs_best - 1e-12
    return (cnt + 1) / (n + 1)


# ---------------------------------------------------------------- report sections
def sec_time(S, R, w):
    w("## 1. Zamanda kümelenme\n")
    w("Kazan(1)/kaybet(0) dizisi giriş zamanına göre sıralı. Wald–Wolfowitz runs testi: z < 0 = beklenenden az geçiş = "
      "kazançlar/kayıplar kümeleniyor. Otokorelasyon net R dizisinde, gecikme 1–5; Ljung–Box Q(5) p'si. "
      "Kontrol dizisi: her sinyal için aynı anda seed ile seçilmiş TEK bir diğer coindeki short (aynı n), kendi giriş zamanına göre sıralı.\n")
    heads = ["havuz", "dizi", "n", "kazanma%", "runs z", "runs p", "acf1", "acf2", "acf3", "acf4", "acf5", "LB p"]
    w("| " + " | ".join(heads) + " |\n|" + "---|" * len(heads))
    R0 = R[R.draw == 0]
    for pool, sm, rm in [("tümü", S, R0), ("trend filtreli", S[S.trend], R0[R0.trend])]:
        for scope in ["hepsi"] + E.SYMBOLS:
            if pool == "trend filtreli" and scope != "hepsi":
                continue
            for name, df in (("strateji", sm), ("rastgele", rm)):
                d = df if scope == "hepsi" else df[df.coin == scope]
                d = d.sort_values("entry_time")
                _, z, p = runs_test(d.win.values)
                ac, lb = acf_lb(d.net.values)
                if name == "strateji":
                    T("1 zaman", f"runs {pool} {scope} (z<0 = kümelenme)", p, -z if np.isfinite(z) else np.nan)
                    T("1 zaman", f"Ljung-Box {pool} {scope} (acf1)", lb, ac[0])
                w(f"| {pool} | {scope} {name} | {len(d)} | {d.win.mean()*100:.1f} | {f(z,2)} | {f(p)} | "
                  + " | ".join(f(a, 3) for a in ac) + f" | {f(lb)} |")
    w("\n### Ay bazında (tümü; rastgele = 10 çekilişin hepsi)\n")
    w("| ay | strateji n | kazanma% | net R | rastgele n | kazanma% | net R |\n|---|---|---|---|---|---|---|")
    S2 = S.assign(m=pd.to_datetime(S.entry_time, unit="ms").dt.strftime("%Y-%m"))
    R2 = R.assign(m=pd.to_datetime(R.entry_time, unit="ms").dt.strftime("%Y-%m"))
    for m in sorted(set(S2.m) | set(R2.m)):
        a, b = grp(S2[S2.m == m]), grp(R2[R2.m == m])
        w(f"| {m} | {a[0]} | {f(a[1],1)} | {f(a[2],2)} | {b[0]} | {f(b[1],1)} | {f(b[2],2)} |")
    w("")


def sec_regime(S, R, w, out, RF):
    w("## 2. Rejim\n")
    w("Çeyrek eşikleri **yalnızca ilk yarının** strateji sinyallerinden (tümü) hesaplandı ve her iki yarıya aynen uygulandı. "
      "Rastgele girişler kendi giriş anındaki rejim değerine göre aynı çeyreklere düştü. p = ikinci yarıda strateji ile "
      "aynı çeyrekteki rastgele short'ların net R farkı (Welch). Rejim değişkenleri sinyalden önceki son kapanmış 1h mumda, "
      "BTC 1d son tamamlanmış günden, 4h son kapanmış mumdan, funding son yayımlanmış orandan okunur.\n")
    h1 = S[S.half == 1]
    for var, title in VARS:
        cuts = np.nanquantile(h1[var].values.astype(float), [0.25, 0.5, 0.75])
        w(f"### {title} (`{var}`), ilk-yarı kesimleri: {', '.join(f(c, 4) for c in cuts)}\n")
        w("| çeyrek | yarı | strateji n | kazanma% | net R | rastgele n | kazanma% | net R | fark | p |\n|---|---|---|---|---|---|---|---|---|---|")

        def q(df):
            x = df[var].values.astype(float)
            return np.where(np.isfinite(x), np.searchsorted(cuts, x, side="left"), -1)
        Sq, Rq = q(S), q(R)
        for qq in range(4):
            for half in (1, 2):
                a = S[(Sq == qq) & (S.half == half)]
                b = R[(Rq == qq) & (R.half == half)]
                p = welch(a.net, b.net)
                if half == 2:
                    T("2 rejim", f"{var} Q{qq+1} H2 strateji vs rastgele", p,
                      a.net.mean() - b.net.mean() if len(a) and len(b) else np.nan)
                A, B = grp(a), grp(b)
                w(f"| Q{qq+1} | {half} | {A[0]} | {f(A[1],1)} | {f(A[2])} | {B[0]} | {f(B[1],1)} | {f(B[2])} | "
                  f"{f(A[2]-B[2] if A[0] and B[0] else np.nan)} | {f(p)} |")
        w("")
    # main questions
    cut_ret = np.nanquantile(h1.btc_ret20.values.astype(float), 0.25)
    res = []
    for defname, sd, rd in [
            (f"BTC 20g getiri ≤ {cut_ret*100:.1f}% (ilk yarı Q1)", S.btc_ret20 <= cut_ret, R.btc_ret20 <= cut_ret),
            ("BTC 1d close<EMA50<EMA200", S.btc_down, R.btc_down)]:
        for pool, pm, rm in [("tümü", np.ones(len(S), bool), np.ones(len(R), bool)), ("trend filtreli", S.trend.values, R.trend.values)]:
            for half in (1, 2):
                hs, hr = (S.half == half).values & pm, (R.half == half).values & rm
                a, na = S[hs & sd.values], S[hs & ~sd.values]
                b = R[hr & rd.values]
                fsel = RF.sid.isin(a.sid)
                bf = RF[fsel]
                pa, pb = welch(a.net, na.net), welch(a.net, b.net)
                pbf = welch(a.net, bf.net)
                pc = stats.ttest_rel(a.net, a.hold_net).pvalue if len(a) > 2 else np.nan
                if half == 2:
                    T("2 ana soru", f"(a) {defname} {pool}", pa, a.net.mean() - na.net.mean())
                    T("2 ana soru", f"(b) {defname} {pool}", pb, a.net.mean() - b.net.mean())
                    T("2 ana soru", f"(c) {defname} {pool}", pc, a.net.mean() - a.hold_net.mean())
                    T("2 ana soru", f"(b') {defname} {pool} (aynı coin, sonraki 7 gün)", pbf, a.net.mean() - bf.net.mean())
                res.append(dict(defn=defname, pool=pool, half=half, n=len(a), net=a.net.mean(), win=a.win.mean() * 100,
                                n_other=len(na), net_other=na.net.mean(), pa=pa, rn=len(b), rnet=b.net.mean(),
                                rwin=b.win.mean() * 100, pb=pb, hold=a.hold_net.mean(), pc=pc,
                                fn=len(bf), fnet=bf.net.mean(), pbf=pbf))
    out["main"] = pd.DataFrame(res)
    return cut_ret


def main_table(M, w):
    w("| düşüş tanımı | havuz | yarı | n (düşüş) | strateji net R | kazanma% | (a) diğer dönemler net R (n) | p(a) | "
      "(b) aynı anda diğer coinlerde short net R (n) | p(b) | (b') aynı coin, sonraki 7 gün rastgele short net R (n) | p(b') | "
      "(c) short-aç-tut 5g net R | p(c, eşli) |\n|" + "---|" * 14)
    for _, r in M.iterrows():
        w(f"| {r.defn} | {r.pool} | {r.half} | {r.n} | {f(r.net)} | {f(r.win,1)} | {f(r.net_other)} ({r.n_other}) | {f(r.pa)} | "
          f"{f(r.rnet)} ({r.rn}) | {f(r.pb)} | {f(r.fnet)} ({r.fn}) | {f(r.pbf)} | {f(r.hold)} | {f(r.pc)} |")


def sec_indep(S, w):
    w("## 3. Bağımsızlık ve gerçek örneklem\n")
    w("Aynı UTC gününde açılan sinyaller bir küme sayıldı (birincil, görevdeki tanım). İşlemler 10 güne kadar açık kaldığı için "
      "haftalık kümeleme duyarlılık olarak eklendi. `n_etkin` = n × (iid SE / kümeli SE)².\n")
    w("| havuz | yöntem | n işlem | küme sayısı | net R ort. | t | p | n_etkin |\n|---|---|---|---|---|---|---|---|")
    for pool, d in (("tümü", S), ("trend filtreli", S[S.trend])):
        x = d.net.values
        t0 = stats.ttest_1samp(x, 0)
        w(f"| {pool} | bağımsız varsayım (iid) | {len(x)} | {len(x)} | {x.mean():.3f} | {t0.statistic:.2f} | {t0.pvalue:.4f} | {len(x)} |")
        day = (d.entry_time // E.DAY_MS).values
        week = (d.entry_time // (7 * E.DAY_MS)).values
        for name, g in (("gün kümeli SE", day), ("hafta kümeli SE", week)):
            t, p, G, ne = cluster_t(x, g)
            T("3 bağımsızlık", f"{pool} {name}", p, x.mean())
            w(f"| {pool} | {name} | {len(x)} | {G} | {x.mean():.3f} | {t:.2f} | {p:.4f} | {ne:.0f} |")
        daily = pd.Series(x).groupby(day).mean()
        td = stats.ttest_1samp(daily.values, 0)
        T("3 bağımsızlık", f"{pool} günlük ortalama t-testi", td.pvalue, daily.mean())
        w(f"| {pool} | günlük ortalama R t-testi | {len(x)} | {len(daily)} | {daily.mean():.3f} | {td.statistic:.2f} | {td.pvalue:.4f} | {len(daily)} |")
        multi = pd.Series(day).value_counts()
        w(f"| {pool} | (bilgi) aynı gün >1 sinyal olan gün / içindeki işlem | | {int((multi>1).sum())} | | | | {int(multi[multi>1].sum())} |")
    w("")


def sec_shapes(S, R, w, rng):
    from sklearn.cluster import KMeans
    from dtaidistance import dtw
    w("## 4. Şekil kümeleri\n")
    S = S[S.path.notna()].reset_index(drop=True)
    R = R[R.path.notna()].reset_index(drop=True)
    X = np.vstack(S.path.values)
    XR = np.vstack(R.path.values)
    h1 = (S.half == 1).values
    w(f"Yol: girişten önceki son {PATH_N} kapanmış 1h kapanış, (kapanış − giriş)/ATR(1h). Kümeleme yalnızca ilk yarıdaki "
      f"{h1.sum()} sinyalle (seed {SEED}); ikinci yarıdaki {(~h1).sum()} sinyal ve {len(R)} rastgele giriş en yakın merkeze "
      f"(k-means: öklid merkez; DTW: küme medoidi, pencere {DTW_WIN}) atandı. \"İyi küme\" = ilk yarıda n ≥ {MIN_CLUSTER} "
      "olanlar arasında en yüksek net R; onaylayıcı test yalnızca o kümenin ikinci yarı sonucudur. "
      f"Permütasyon p (tek yönlü, {N_PERM:,} karıştırma): aynı yarıdaki sinyallerden aynı büyüklükte rastgele bir alt kümenin "
      "ortalaması ≥ kümeninki olma olasılığı. \"Seçim düzeltmeli p\": etiketler karıştırıldığında en iyi kümenin bu kadar iyi "
      "çıkma olasılığı (ilk yarıdaki seçimin şansını hesaba katar).\n")
    labels_out = {}
    Dm = dtw.distance_matrix_fast(X[h1].astype(np.double), window=DTW_WIN, compact=True)
    Z = linkage(Dm, method="average")
    Dsq = squareform(Dm)
    summary = []
    for method in ("k-means", "DTW"):
        for k in KS:
            if method == "k-means":
                km = KMeans(n_clusters=k, n_init=20, random_state=SEED).fit(X[h1])
                centers = km.cluster_centers_
                lab_all = km.predict(X)
                lab_r = km.predict(XR)
            else:
                lab1 = fcluster(Z, k, criterion="maxclust") - 1
                meds = []
                for c in range(lab1.max() + 1):
                    idx = np.flatnonzero(lab1 == c)
                    meds.append(idx[np.argmin(Dsq[np.ix_(idx, idx)].sum(1))])
                centers = X[h1][meds]

                def assign(Y):
                    dd = np.array([[dtw.distance_fast(y.astype(np.double), m.astype(np.double), window=DTW_WIN)
                                    for m in centers] for y in Y])
                    return dd.argmin(1)
                lab_all = np.empty(len(X), int)
                lab_all[h1] = lab1
                lab_all[~h1] = assign(X[~h1])
                lab_r = assign(XR)
            labels_out[(method, k)] = (lab_all, lab_r, centers)
            S1n, S2n = S.net.values[h1], S.net.values[~h1]
            l1, l2 = lab_all[h1], lab_all[~h1]
            means1 = {c: S1n[l1 == c].mean() for c in range(len(centers)) if (l1 == c).sum() >= MIN_CLUSTER}
            best = max(means1, key=means1.get) if means1 else None
            p_sel = perm_best(S1n, l1, means1[best], rng) if best is not None else np.nan
            w(f"### {method}, k={k}" + (f" — ilk yarıda seçilen iyi küme: **{best}** (seçim düzeltmeli ilk-yarı p = {p_sel:.4f})" if best is not None else "") + "\n")
            w("| küme | yarı | n | kazanma% | net R | perm. p | rastgele n | rastgele kazanma% | rastgele net R | strateji−rastgele p |\n|---|---|---|---|---|---|---|---|---|---|")
            for c in range(len(centers)):
                for half, nets, labs, hm in ((1, S1n, l1, h1), (2, S2n, l2, ~h1)):
                    m = labs == c
                    d = S[hm][m]
                    rr = R[(lab_r == c) & (R.half == half).values]
                    pp = perm_cluster(nets, m, rng)
                    pw = welch(d.net, rr.net)
                    if half == 2:
                        T("4 şekil", f"{method} k={k} küme {c} H2 perm", pp,
                          d.net.mean() - nets.mean() if len(d) else np.nan)
                    w(f"| {c}{' ★seçilen' if c == best else ''} | {half} | {m.sum()} | {f(d.win.mean()*100 if len(d) else np.nan,1)} | "
                      f"{f(d.net.mean() if len(d) else np.nan)} | {f(pp,4)} | {len(rr)} | {f(rr.win.mean()*100 if len(rr) else np.nan,1)} | "
                      f"{f(rr.net.mean() if len(rr) else np.nan)} | {f(pw)} |")
            if best is not None:
                m2 = l2 == best
                d2 = S[~h1][m2]
                r2 = R[(lab_r == best) & (R.half == 2).values]
                p2 = perm_cluster(S2n, m2, rng)
                pw2 = welch(d2.net, r2.net)
                T("4 şekil (onaylayıcı)", f"{method} k={k} seçilen küme H2 vs rastgele", pw2,
                  (d2.net.mean() - r2.net.mean()) if len(d2) and len(r2) else np.nan)
                summary.append(dict(method=method, k=k, best=best, n1=int((l1 == best).sum()), net1=means1[best], p_sel=p_sel,
                                    n2=int(m2.sum()), net2=d2.net.mean() if len(d2) else np.nan, p2=p2,
                                    rnet2=r2.net.mean() if len(r2) else np.nan, pw2=pw2))
            w("")
    w("### Onaylayıcı özet: ilk yarıda seçilen küme ikinci yarıda tutuyor mu?\n")
    w("| yöntem | k | küme | ilk yarı n / net R | seçim düzeltmeli p (ilk yarı) | ikinci yarı n / net R | perm. p (H2) | aynı kümedeki rastgele net R (H2) | strateji−rastgele p (H2) |\n|---|---|---|---|---|---|---|---|---|")
    for r in summary:
        w(f"| {r['method']} | {r['k']} | {r['best']} | {r['n1']} / {f(r['net1'])} | {f(r['p_sel'],4)} | {r['n2']} / {f(r['net2'])} | "
          f"{f(r['p2'],4)} | {f(r['rnet2'])} | {f(r['pw2'])} |")
    w("")
    return S, R, labels_out, summary


def sec_features(S, w):
    w("### Sayısal özellikler: kazanan (hedef) vs kaybeden (stop)\n")
    w("Zaman aşımları hariç. d = Cohen's d (kazanan − kaybeden), p = Welch; ★ için oran ve Fisher p. Tüm Fib A S1 sinyalleri (tümü).\n")
    w("| özellik | kazanan ort. (n) | kaybeden ort. (n) | d | p |\n|---|---|---|---|---|")
    wn, ls = S[S.outcome == "target"], S[S.outcome == "stop"]
    for col, name in [("drop_atr", "düşüş büyüklüğü (ATR)"), ("depth", "tepki derinliği (fib seviyesi, girişten önce)"),
                      ("gap_bars", "iki iğne arası mum"), ("wick1", "1. iğne alt fitili (ATR)"),
                      ("wick2", "2. iğne alt fitili (ATR)"), ("vol_ratio", "giriş öncesi hacim / önceki 20 mum ort.")]:
        a, b = wn[col].dropna(), ls[col].dropna()
        sp = np.sqrt(((len(a) - 1) * a.var() + (len(b) - 1) * b.var()) / (len(a) + len(b) - 2))
        p = welch(a, b)
        T("4 özellik", f"{col} kazanan vs kaybeden (d)", p, (a.mean() - b.mean()) / sp)
        w(f"| {name} | {a.mean():.3f} ({len(a)}) | {b.mean():.3f} ({len(b)}) | {(a.mean()-b.mean())/sp:+.2f} | {f(p)} |")
    tab = [[int(wn.star.sum()), int((~wn.star).sum())], [int(ls.star.sum()), int((~ls.star).sum())]]
    p = stats.fisher_exact(tab)[1] if min(sum(tab[0]), sum(tab[1])) else np.nan
    T("4 özellik", "★ kazanan vs kaybeden", p, wn.star.mean() - ls.star.mean())
    w(f"| ★ var (oran) | {wn.star.mean()*100:.1f}% | {ls.star.mean()*100:.1f}% | | {f(p)} |\n")


def figures_zip(S, R, labels_out):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import pyzipper
    os.makedirs(FIGDIR, exist_ok=True)
    X = np.vstack(S.path.values)
    h1 = (S.half == 1).values
    files = []
    for (method, k), (lab, _, centers) in labels_out.items():
        fig, axs = plt.subplots(2, (k + 1) // 2, figsize=(4 * ((k + 1) // 2), 7), squeeze=False)
        for c, ax in zip(range(k), axs.flat):
            for half, col in ((1, "#4a7ab8"), (2, "#c77d2e")):
                m = (lab == c) & ((S.half == half).values)
                for y in X[m][:80]:
                    ax.plot(y, color=col, alpha=0.08, lw=0.7)
            ax.plot(centers[c], color="k", lw=2)
            n1, n2 = ((lab == c) & h1).sum(), ((lab == c) & ~h1).sum()
            ax.set_title(f"küme {c}: ilk yarı n={n1}, ikinci yarı n={n2}", fontsize=9)
            ax.axhline(0, color="gray", lw=0.5)
        fig.suptitle(f"{method} k={k}: girişten önceki 60 saat, (kapanış−giriş)/ATR; mavi=ilk yarı, turuncu=ikinci yarı")
        fig.tight_layout()
        p = os.path.join(FIGDIR, f"{method.replace('-', '')}_k{k}.png")
        fig.savefig(p, dpi=90)
        plt.close(fig)
        files.append(p)
    pw = secrets.token_urlsafe(12)
    zp = os.path.join(E.HERE, "kumeler_grafik.zip")
    with pyzipper.AESZipFile(zp, "w", compression=pyzipper.ZIP_DEFLATED, encryption=pyzipper.WZ_AES) as z:
        z.setpassword(pw.encode())
        for p in files:
            z.write(p, "kumeler_grafik/" + os.path.basename(p))
    with open(PW_FILE, "w") as fh:
        fh.write(pw + "\n")
    for p in files:
        os.remove(p)
    os.rmdir(FIGDIR)
    return zp


def multiplicity(w):
    prev = pd.read_csv(os.path.join(OUT, "summary.csv"))
    prev = prev[(prev.fee == 0.001) & ~((prev.config == "FVG1h") & prev.variant.str.startswith("S0") & (prev.target == "3R"))]
    trend = pd.read_csv(os.path.join(OUT, "trend_filtre_ozet.csv"))
    trend = trend[trend.grp.str.startswith("filtreli")]
    old = [("Görev 1", f"{r.config} {r.variant} {r.target} (net R)", r.p_t, r.netR) for _, r in prev.iterrows()] + \
          [("Görev 2", f"Fib A filtreli {r['var']} (net R)", r.p_t, r.net) for _, r in trend.iterrows()]
    allt = pd.DataFrame(old + TESTS, columns=["bolum", "test", "p", "etki"])
    allt = allt[allt.p.notna()].reset_index(drop=True)
    N = len(allt)

    def bh(p, q=0.10):
        order = np.argsort(p)
        out = np.zeros(len(p), bool)
        ok = p[order] <= np.arange(1, len(p) + 1) / len(p) * q
        if ok.any():
            out[order[: np.max(np.flatnonzero(ok)) + 1]] = True
        return out
    # one-sided p in the 'strategy is better' direction: a significant LOSS is not a discovery
    allt["p1"] = np.where(allt.etki.isna(), allt.p, np.where(allt.etki > 0, allt.p / 2, 1 - allt.p / 2))
    allt["bonferroni_2y"] = allt.p < 0.05 / N
    allt["bh_fdr10_2y"] = bh(allt.p.values)
    allt["bonferroni"] = allt.p1 < 0.05 / N
    allt["bh_fdr10"] = bh(allt.p1.values)
    new = allt[~allt.bolum.str.startswith("Görev")]
    w("## 5. Çoklu test\n")
    w(f"Bu görevde **{len(new)}** strateji testi yapıldı (rastgele kontrolün kendi testleri sayılmadı). Önceki görevler: "
      f"{len(old)} (Görev 1: {len(prev)}, Görev 2: {len(trend)}; etiket analizi henüz çalışmadı). Toplam **{N}** test. "
      f"Bonferroni eşiği p < {0.05/N:.6f}. Benjamini–Hochberg FDR %10 tüm {N} p-değeri üzerinde.\n")
    w("Düzeltme iki şekilde yapıldı. **Asıl karar sütunları tek yönlüdür:** soru \"hangi sonuç strateji LEHİNE ayakta kalıyor\" "
      "olduğu için p, `etki` > 0 yönünde tek yönlü alındı (p₁). İki yönlü testte Görev 1'deki ~50 anlamlı KAYIP "
      "(sweep/FVG'nin güvenilir şekilde zarar etmesi) BH eşiğini gevşetip zayıf sonuçları da \"keşif\" gibi gösteriyordu; "
      "iki yönlü sonuçlar bilgi için `results/gorev3_testler.csv`'de (`*_2y` sütunları). `etki` > 0 = strateji lehine "
      "(net R testlerinde ortalama net R; karşılaştırmalarda strateji − kontrol; zaman testlerinde kümelenme; özelliklerde Cohen d).\n")
    w(f"- İki yönlü: Bonferroni {int(allt.bonferroni_2y.sum())}, BH {int(allt.bh_fdr10_2y.sum())} — "
      f"bunların {int((allt.bonferroni_2y & (allt.etki < 0)).sum())} / {int((allt.bh_fdr10_2y & (allt.etki < 0)).sum())} tanesi strateji ALEYHİNE (kayıp).")
    w(f"- **Tek yönlü (strateji lehine): Bonferroni p₁ < {0.05/N:.6f} geçen {int(allt.bonferroni.sum())} "
      f"(bu görevden {int(new.bonferroni.sum())}); BH FDR %10 geçen {int(allt.bh_fdr10.sum())} (bu görevden {int(new.bh_fdr10.sum())}).**\n")
    show = allt[(allt.p1 < 0.05) | allt.bh_fdr10]
    w("Strateji lehine p₁ < 0.05 olan ya da BH'yi geçen bütün testler:\n")
    w("| bölüm | test | etki | p (iki yönlü) | p₁ (lehine) | Bonferroni | BH FDR %10 |\n|---|---|---|---|---|---|---|")
    for _, r in show.sort_values("p1").iterrows():
        w(f"| {r.bolum} | {r.test} | {f(r.etki)} | {r.p:.4g} | {r.p1:.4g} | {'✔' if r.bonferroni else '✘'} | {'✔' if r.bh_fdr10 else '✘'} |")
    allt.to_csv(os.path.join(OUT, "gorev3_testler.csv"), index=False)
    w("")
    return allt


def main():
    rng = np.random.default_rng(SEED)
    tr, D = load_all()
    F = feature_table(D)
    S, RA, tmid = build(tr, D, F)
    R = RA[RA.ctl == "xs"].reset_index(drop=True)
    RF = RA[RA.ctl == "fwd"].reset_index(drop=True)
    L = []
    w = L.append
    body = []
    b = body.append
    sec_time(S, R, b)
    out = {}
    sec_regime(S, R, b, out, RF)
    sec_indep(S, b)
    S2, R2, labs, summ = sec_shapes(S, R, b, rng)
    sec_features(S, b)
    figures_zip(S2, R2, labs)
    # header
    w("# Görev 3: Fib A (3R, S1) kazançları kümeleniyor mu? Zaman, rejim, şekil\n")
    w("_Görselsiz rapor. Küme şekli görselleri şifreli `kumeler_grafik.zip` içinde (şifre raporda yok)._\n")
    w("<!-- OZET3 -->\n")
    w("## 0. Kapsam ve sabitler\n")
    w(f"- İşlemler: Görev 2'nin Fib A, 3R, S1 işlemleri ({len(S)} sinyal, {int(S.trend.sum())} trend filtreli). Yeni sinyal yok; "
      "kurulum bilgisi aynı deterministik üreticiden okundu ve her sinyalin giriş fiyatı birebir doğrulandı.")
    w(f"- **Kontrol (birincil, \"aynı zamanlar\"):** her sinyalin dolum anında diğer 10 coinde short (dolum mumunun açılışında "
      f"kapanan 1h mumun kapanışından), aynı ATR-göreli stop ve hedef → {len(R)} kontrol işlemi. Aynı an olduğu için BTC/piyasa "
      "rejimi birebir aynıdır. Zaman dizisi testlerinde her sinyal için seed'li rastgele tek bir diğer coin kullanıldı (aynı n).")
    w(f"- **Kontrol (ikincil, yalnızca ana soruda):** aynı coin, sinyalden 12–168 saat SONRA rastgele {K_RAND} mum → {len(RF)} işlem.")
    w("- **Tasarım düzeltmesi (sonuçtan bağımsız):** ilk taslakta kontrol, aynı coinde sinyalin ±7 günü içinden çekiliyordu. Sinyalden "
      "ÖNCEKİ mumlar, sinyali tanımlayan sert düşüşü \"önceden bilen\" short'lar içerdiği için kontrolde ileriye bakma vardı "
      "(rastgele net R yapay olarak şişiyordu). Bu yüzden yalnızca giriş anında bilinen bilgiyle seçilen yukarıdaki iki kontrolle değiştirildi.")
    w(f"- Yarılar: tüm sinyallerin medyan giriş zamanı **{pd.to_datetime(tmid, unit='ms'):%Y-%m-%d}**; öncesi ilk yarı.")
    w("- \"Düşüş dönemi\" birincil tanım: BTC son 20 gün getirisi, ilk yarıda hesaplanan alt çeyrek eşiğinin altında. "
      "İkincil: BTC günlük kapanış < EMA50 < EMA200.")
    w(f"- \"Short açıp tut\": aynı dolum fiyatından short, {HOLD_BARS} saat (5 gün) sonra kapanıştan çıkış, funding ve %0.10 komisyon dahil, "
      "aynı R birimi (S1 stop mesafesi).")
    w("- Kör paketteki 300 sinyal analizden çıkarılmadı; ayrı istatistikleri verilmedi.\n")
    w("## Ana soru: düşüş dönemleri\n")
    w("Edge sadece **(b)**: düşüş döneminde strateji, aynı dönemdeki rastgele short'lardan anlamlı olarak iyi mi? "
      "(a) tek başına edge değildir; (c) stratejiyi aynı girişte \"short açıp 5 gün tut\" ile karşılaştırır. "
      "Onaylayıcı satırlar **yarı = 2** (eşik ilk yarıdan).\n")
    main_table(out["main"], w)
    w("\n### Genel: strateji vs kontroller (rejim ayrımı yok)\n")
    w("| havuz | yarı | strateji n / kazanma% / net R | aynı an diğer coinler n / kazanma% / net R | p | aynı coin sonraki 7 gün n / kazanma% / net R | p |\n|---|---|---|---|---|---|---|")
    for pool, pm in (("tümü", np.ones(len(S), bool)), ("trend filtreli", S.trend.values)):
        for half in (1, 2):
            a_ = S[pm & (S.half == half).values]
            bx = R[R.sid.isin(a_.sid)]
            bf = RF[RF.sid.isin(a_.sid)]
            px, pf = welch(a_.net, bx.net), welch(a_.net, bf.net)
            if half == 2:
                T("0 genel", f"{pool} H2 strateji vs aynı an diğer coinler", px, a_.net.mean() - bx.net.mean())
                T("0 genel", f"{pool} H2 strateji vs aynı coin sonraki 7 gün", pf, a_.net.mean() - bf.net.mean())
            A, X, Fw = grp(a_), grp(bx), grp(bf)
            w(f"| {pool} | {half} | {A[0]} / {f(A[1],1)} / {f(A[2])} | {X[0]} / {f(X[1],1)} / {f(X[2])} | {f(px)} | "
              f"{Fw[0]} / {f(Fw[1],1)} / {f(Fw[2])} | {f(pf)} |")
    w("")
    mult = []
    allt = multiplicity(mult.append)
    rep = "\n".join(L + body + mult)
    oz = os.path.join(E.HERE, "ozet3.md")
    if os.path.exists(oz):
        rep = rep.replace("<!-- OZET3 -->", open(oz).read())
    open(os.path.join(E.HERE, "rapor3.md"), "w").write(rep)
    S.drop(columns=["path"]).to_csv(os.path.join(OUT, "gorev3_sinyaller.csv.gz"), index=False, compression="gzip")
    print("rapor3.md written;", len(TESTS), "tests this task;", int(allt.bonferroni.sum()), "bonferroni;", int(allt.bh_fdr10.sum()), "BH")
    print(out["main"].round(3).to_string())
    print(pd.DataFrame(summ).round(3).to_string())


if __name__ == "__main__":
    sys.exit(main())
