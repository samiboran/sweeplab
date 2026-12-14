"""Görev 6: BTC drops -> which coins follow, does volume lead, does an automatic follower short pay.

  python3 gorev6.py a        # Part A on the FIRST half only -> g6/a_*.csv, g6/takipciler.json (frozen)
  python3 gorev6.py b        # Part B on the SECOND half (refuses to run unless takipciler.json is committed unchanged)
  python3 gorev6.py grafik   # 3 example events (PNG)
  python3 gorev6.py rapor    # rapor6.md

Causality: a trigger at minute i uses closes up to and including minute i; the trade enters at the OPEN of minute i+1.
Part A loads arrays truncated at the split, so no second-half price can enter it.
1-minute bars: if stop and target are both inside one bar, the stop is taken first.
"""
import hashlib
import json
import os
import subprocess
import sys

import numpy as np
import pandas as pd
from scipy import stats

import gorev6_data as GD

HERE = os.path.dirname(os.path.abspath(__file__))
G6 = os.path.join(HERE, "g6")
MS = 60_000
T0 = int(pd.Timestamp("2023-12-01", tz="UTC").value // 10**6)
T_END = int(pd.Timestamp("2026-12-01", tz="UTC").value // 10**6)
T_SPLIT = int(pd.Timestamp("2025-06-01", tz="UTC").value // 10**6)   # chronological halves: 18 + 18 months
M = (T_END - T0) // MS
SPLIT = (T_SPLIT - T0) // MS

# ---- frozen design (written before any result was computed) ----
GRID = [(15, 0.015), (15, 0.03), (60, 0.015), (60, 0.03)]   # (N minutes, T drop)
GAP = 6 * 60                 # min minutes between events
DAYM = 1440
VOL_WINS = (5, 15, 60)
SPIKE = 3.0                  # volume spike = window volume >= 3x the 24h average of same-length windows
SPIKE_WIN_B = 15             # window used for the Part-B volume condition (frozen here, in Part A)
SPIKE_GAP = 60               # min minutes between counted spikes ("all moments" de-clustered by the 1h outcome window)
RANK_H = 60                  # follower ranking: mean extra drop entry(open i+1) -> close i+60, averaged over the 4 cells
N_PICK = 5
FEES = (0.0015, 0.0030)      # round-trip taker fee + slippage scenarios
V1 = dict(tp=0.05, sl=0.025, H=1440)
V2_H = 1440
V3_H = (60, 240)
RAND_K = 5
SEED = 6060
LAGS = range(-10, 11)


# ======================================================================= data
def load_all(upto=None):
    ev = json.load(open(os.path.join(G6, "evren.json")))
    pairs = [ev["btc"]] + ev["takipci_adaylari"]
    D = {}
    n = M if upto is None else upto
    for p in pairs:
        z = GD.load(p)
        idx = (z["t"] - T0) // MS
        ok = (idx >= 0) & (idx < n)
        a = {}
        for k in ("o", "h", "l", "c"):
            x = np.full(n, np.nan)
            x[idx[ok]] = z[k][ok]
            a[k] = x
        for k in ("v", "tbv"):
            x = np.zeros(n, np.float64)
            x[idx[ok]] = z[k][ok]
            a[k] = x
        a["miss"] = int(n - ok.sum())
        D[p] = a
    return pairs, D


def funding_cum(pair, n):
    """cumulative funding rate paid to a SHORT, indexed by minute (short receives +rate)."""
    f = pd.read_csv(os.path.join(GD.D1, f"{pair}_funding.csv.gz"))
    idx = ((f.t.values - T0) // MS).astype(int)
    ok = (idx >= 0) & (idx < n)
    x = np.zeros(n)
    np.add.at(x, idx[ok], f.rate.values[ok])
    return np.cumsum(x)


# ======================================================================= events
def find_events(c, N, T, lo, hi):
    r = np.full(len(c), np.nan)
    r[N:] = c[N:] / c[:-N] - 1
    cond = r <= -T
    edge = cond & ~np.r_[False, cond[:-1]]
    out, last = [], -10**9
    for i in np.flatnonzero(edge):
        if i < lo or i >= hi:
            continue
        if i - last >= GAP:
            out.append(int(i))
            last = i
    return np.array(out, int), r


def vol_ratio(v, i, w, shift=0):
    """volume in the w minutes ending at i-shift / average w-minute volume over the 24h before that window."""
    e = i - shift
    cs = np.r_[0.0, np.cumsum(v)]
    cur = cs[e + 1] - cs[e + 1 - w]
    base = (cs[e + 1 - w] - cs[e + 1 - w - DAYM]) / (DAYM / w)
    with np.errstate(divide="ignore", invalid="ignore"):
        return cur / base


def first_hit(c0, h, l, i, H, up, dn):
    """from close of minute i, over minutes i+1..i+H: which is hit first, +up or -dn (same minute -> 'iki')."""
    n = len(h)
    res = np.full(len(i), "yok", dtype=object)
    done = np.zeros(len(i), bool)
    for k in range(1, H + 1):
        j = np.minimum(i + k, n - 1)
        u = (h[j] >= c0 * (1 + up)) & ~done
        d = (l[j] <= c0 * (1 - dn)) & ~done
        res[u & d] = "iki"
        res[u & ~d] = "yukselis"
        res[d & ~u] = "dusus"
        done |= u | d
    return res


# ======================================================================= Part A
def part_a():
    pairs, D = load_all(upto=SPLIT)                      # FIRST HALF ONLY
    btc = D["BTCUSDT"]
    lo, hi = DAYM + 120, SPLIT - DAYM - 2                 # room for 24h volume baseline and 24h outcome
    alts = pairs[1:]
    ev_rows, coin_rows, xc_rows = [], [], []
    rb = np.diff(np.log(btc["c"]), prepend=np.nan)
    for N, T in GRID:
        ev, rbtc = find_events(btc["c"], N, T, lo, hi)
        cell = f"N{N}_T{T*100:g}"
        for i in ev:
            row = dict(cell=cell, N=N, T=T, i=i, t=T0 + i * MS, btc_drop=rbtc[i])
            for w in VOL_WINS:
                row[f"vol{w}"] = vol_ratio(btc["v"], i, w)
                row[f"vol{w}_once"] = vol_ratio(btc["v"], i, w, shift=N)     # window ending when the drop window starts
            seg = slice(i - N + 1, i + 1)
            vv = btc["v"][seg].sum()
            row["sell_share"] = 1 - btc["tbv"][seg].sum() / vv if vv > 0 else np.nan
            ev_rows.append(row)
        for p in pairs:
            d = D[p]
            for i in ev:
                E = d["o"][i + 1]
                if not np.isfinite(E) or not np.isfinite(d["c"][i - N]):
                    continue
                r = dict(cell=cell, coin=p, i=i, pre=d["c"][i] / d["c"][i - N] - 1, btc_pre=btc["c"][i] / btc["c"][i - N] - 1,
                         gap_entry=E / d["c"][i] - 1)
                for Hm, tag in ((60, "1h"), (240, "4h"), (1440, "24h")):
                    seg = slice(i + 1, i + 1 + Hm)
                    r[f"ret{tag}"] = d["c"][i + Hm] / E - 1
                    r[f"mfe{tag}"] = 1 - np.nanmin(d["l"][seg]) / E
                    r[f"mae{tag}"] = np.nanmax(d["h"][seg]) / E - 1
                    r[f"post{tag}"] = d["c"][i + Hm] / d["c"][i] - 1
                    r[f"btcpost{tag}"] = btc["c"][i + Hm] / btc["c"][i] - 1
                for k in (1, 2, 3, 5, 10, 15, 30):
                    r[f"path{k}"] = d["c"][i + k] / E - 1
                coin_rows.append(r)
        # lagged cross-correlation of 1-minute log returns in windows [i-N-60, i+60]
        for p in alts:
            rc = np.diff(np.log(D[p]["c"]), prepend=np.nan)
            for k in LAGS:
                xs, ys = [], []
                for i in ev:
                    a0, a1 = i - N - 60, i + 60
                    xs.append(rb[a0:a1])
                    ys.append(rc[a0 + k:a1 + k])
                x, y = np.concatenate(xs), np.concatenate(ys)
                m = np.isfinite(x) & np.isfinite(y)
                xc_rows.append(dict(cell=cell, coin=p, lag=k, corr=np.corrcoef(x[m], y[m])[0, 1], n=int(m.sum())))
    EV = pd.DataFrame(ev_rows)
    CR = pd.DataFrame(coin_rows)
    XC = pd.DataFrame(xc_rows)
    # whole first half cross-correlation (context, not event-specific)
    for p in alts:
        rc = np.diff(np.log(D[p]["c"]), prepend=np.nan)
        for k in LAGS:
            x, y = rb[20:SPLIT - 20], rc[20 + k:SPLIT - 20 + k]
            m = np.isfinite(x) & np.isfinite(y)
            XC.loc[len(XC)] = dict(cell="tum", coin=p, lag=k, corr=np.corrcoef(x[m], y[m])[0, 1], n=int(m.sum()))
    EV.to_csv(os.path.join(G6, "a_olaylar.csv"), index=False)
    CR.to_csv(os.path.join(G6, "a_coin_olay.csv.gz"), index=False)
    XC.to_csv(os.path.join(G6, "a_gecikme.csv"), index=False)

    # ---- follower profile
    prof = []
    for p in alts:
        g = CR[CR.coin == p]
        x = dict(coin=p)
        x["beta_olay"] = np.median(g.pre / g.btc_pre)
        for tag in ("1h", "4h", "24h"):
            ok = g[f"btcpost{tag}"].abs() > 1e-4
            x[f"beta_{tag}"] = np.median(g[f"post{tag}"][ok] / g[f"btcpost{tag}"][ok])
            x[f"beta_{tag}_reg"] = (g[f"post{tag}"] * g[f"btcpost{tag}"]).sum() / (g[f"btcpost{tag}"] ** 2).sum()
        x["tetikte_dusmus"] = g.pre.mean()
        x["giris_bosluk"] = g.gap_entry.mean()
        for tag in ("1h", "4h", "24h"):
            x[f"ek_dusus_{tag}"] = -g[f"ret{tag}"].mean()
            x[f"mfe_{tag}"] = g[f"mfe{tag}"].mean()
            x[f"mae_{tag}"] = g[f"mae{tag}"].mean()
        # ranking metric: per cell mean of the 1h extra drop, then equal-weight average over the 4 cells
        x["sira_metrik"] = np.mean([-g[g.cell == f"N{N}_T{T*100:g}"].ret1h.mean() for N, T in GRID])
        xe = XC[(XC.coin == p) & (XC.cell != "tum")].groupby("lag")["corr"].mean()
        x["gecikme_en_iyi"] = int(xe.idxmax())
        x["corr0"] = xe.loc[0]
        x["corr_fark"] = xe.max() - xe.loc[0]
        xa = XC[(XC.coin == p) & (XC.cell == "tum")].set_index("lag")["corr"]
        x["gecikme_tum"] = int(xa.idxmax())
        x["corr0_tum"] = xa.loc[0]
        x["n_olay"] = len(g)
        x["eksik_dk"] = D[p]["miss"]
        prof.append(x)
    P = pd.DataFrame(prof).sort_values("sira_metrik", ascending=False).reset_index(drop=True)
    P["sira"] = range(1, len(P) + 1)
    P.to_csv(os.path.join(G6, "a_takipci_profil.csv"), index=False)

    # ---- A3 reverse direction: ALL volume spikes in the first half and what follows in 1h
    spikes = []
    c, h, l, v, o = btc["c"], btc["h"], btc["l"], btc["v"], btc["o"]
    cs = np.r_[0.0, np.cumsum(v)]
    idx = np.arange(DAYM + 120, SPLIT - 70)
    base_rows = []
    for w in VOL_WINS:
        cur = cs[idx + 1] - cs[idx + 1 - w]
        base = (cs[idx + 1 - w] - cs[idx + 1 - w - DAYM]) / (DAYM / w)
        ratio = cur / base
        hit = ratio >= SPIKE
        sel, last = [], -10**9
        for j in idx[hit]:
            if j - last >= SPIKE_GAP:
                sel.append(j)
                last = j
        sel = np.array(sel)
        # direction of the spike window
        dn_vol, sell = [], []
        for j in sel:
            seg = slice(j - w + 1, j + 1)
            vv = v[seg].sum()
            dn_vol.append(v[seg][c[seg] < o[seg]].sum() / vv if vv > 0 else np.nan)
            sell.append(1 - btc["tbv"][seg].sum() / vv if vv > 0 else np.nan)
        for T in (0.015, 0.03):
            res = first_hit(c[sel], h, l, sel, 60, T, T)
            for j, rr, dv, ss, ra in zip(sel, res, dn_vol, sell, ratio[np.searchsorted(idx, sel)]):
                spikes.append(dict(w=w, T=T, i=int(j), sonuc=rr, dusen_mum_hacmi=dv, satis_payi=ss, oran=ra,
                                   pencere_getiri=c[j] / c[j - w] - 1))
            # baseline: every 15th minute of the first half (same 1h first-hit rule)
            bi = idx[::15]
            bres = first_hit(c[bi], h, l, bi, 60, T, T)
            vc = pd.Series(bres).value_counts(normalize=True)
            base_rows.append(dict(w=w, T=T, n=len(bi), **{f"taban_{k}": vc.get(k, 0.0) for k in ("dusus", "yukselis", "iki", "yok")}))
        # baseline direction measures at random minutes
        rnd = idx[::97]
        segs = [slice(j - w + 1, j + 1) for j in rnd]
        tv = np.array([v[s].sum() for s in segs])
        base_rows[-1]["taban_satis_payi"] = np.nanmean([1 - btc["tbv"][s].sum() / t for s, t in zip(segs, tv) if t > 0])
        base_rows[-1]["taban_dusen_mum_hacmi"] = np.nanmean([v[s][c[s] < o[s]].sum() / t for s, t in zip(segs, tv) if t > 0])
        base_rows[-2]["taban_satis_payi"] = base_rows[-1]["taban_satis_payi"]
        base_rows[-2]["taban_dusen_mum_hacmi"] = base_rows[-1]["taban_dusen_mum_hacmi"]
        # baseline distribution of the volume ratio itself (for "drops come with volume")
        for q in (0.5, 0.9, 0.99):
            base_rows[-1][f"oran_q{int(q*100)}"] = float(np.nanquantile(ratio, q))
            base_rows[-2][f"oran_q{int(q*100)}"] = base_rows[-1][f"oran_q{int(q*100)}"]
        base_rows[-1]["spike_payi_dk"] = float(np.mean(hit))
        base_rows[-2]["spike_payi_dk"] = base_rows[-1]["spike_payi_dk"]
    SP = pd.DataFrame(spikes)
    SP.to_csv(os.path.join(G6, "a_hacim_patlamalari.csv"), index=False)
    pd.DataFrame(base_rows).to_csv(os.path.join(G6, "a_hacim_taban.csv"), index=False)

    # ---- freeze
    best = P.head(N_PICK).coin.tolist()
    worst = P.tail(N_PICK).coin.tolist()
    beta = {p: float(P.set_index("coin").loc[p, "beta_olay"]) for p in best + worst}
    beta["BTCUSDT"] = 1.0
    fr = dict(
        olusturma="Görev 6 Bölüm A, yalnızca ilk yarı (2023-12-01 .. 2025-05-31 UTC)",
        en_iyi_5=best, en_kotu_5=worst, beta_olay=beta,
        siralama=f"tetikten sonraki ek düşüş: giriş (i+1 açılış) → i+{RANK_H} kapanış, 4 tetik hücresinin ortalamaları eşit ağırlıkla",
        tetik_izgara=[dict(N=N, T=T) for N, T in GRID], olaylar_arasi_dk=GAP,
        hacim_sarti=dict(pencere_dk=SPIKE_WIN_B, esik=SPIKE, tanim="tetikten önceki 15 dk BTC hacmi / önceki 24 saatin 15 dk ortalaması ≥ 3"),
        cikis=dict(V1=V1, V2=dict(hedef="beta_olay × |BTC'nin N dk düşüşü|", stop="hedefin yarısı", H=V2_H), V3_H=list(V3_H)),
        komisyon_kayma=list(FEES), rastgele_k=RAND_K, seed=SEED, ikinci_yari_baslangic="2025-06-01",
    )
    path = os.path.join(G6, "takipciler.json")
    json.dump(fr, open(path, "w"), ensure_ascii=False, indent=1)
    print("best", best, "worst", worst)
    print("sha256", hashlib.sha256(open(path, "rb").read()).hexdigest())
    print(EV.groupby("cell").size())


# ======================================================================= Part B
def frozen():
    path = os.path.join(G6, "takipciler.json")
    blob = open(path, "rb").read()
    rec = os.path.join(G6, "takipciler.sha256")
    want = open(rec).read().split()[0]
    if hashlib.sha256(blob).hexdigest() != want:
        raise SystemExit("takipciler.json changed after freezing")
    commit = open(rec).read().split()[1] if len(open(rec).read().split()) > 1 else ""
    # the freezing commit must contain this exact file
    shown = subprocess.run(["git", "-C", HERE, "show", f"{commit}:backtest/g6/takipciler.json"], capture_output=True).stdout
    if shown != blob:
        raise SystemExit("takipciler.json is not the committed frozen version")
    return json.loads(blob), commit


def sim_short(d, fc, j, tp, sl, H):
    """short at open of minute j. tp/sl as fractions of entry (sl=None: no stop, tp=None: no target).
    Returns (gross return, outcome, exit minute). Same bar stop+target -> stop. Gap through stop -> exit at open."""
    E = d["o"][j]
    n = len(d["c"])
    end = min(j + H, n) - 1
    S = E * (1 + sl) if sl is not None else np.inf
    Tg = E * (1 - tp) if tp is not None else -np.inf
    h, l, o = d["h"][j:end + 1], d["l"][j:end + 1], d["o"][j:end + 1]
    hs = np.flatnonzero(h >= S)
    ts = np.flatnonzero(l <= Tg)
    ks = hs[0] if len(hs) else 10**9
    kt = ts[0] if len(ts) else 10**9
    if ks == 10**9 and kt == 10**9:
        k = end - j
        X, out = d["c"][end], "sure"
    elif ks <= kt:
        k = ks
        X, out = (max(o[k], S) if k > 0 else S), "stop"
    else:
        k = kt
        X, out = Tg, "hedef"
    fund = fc[j + k] - fc[j]       # funding times strictly after entry minute open .. exit minute
    return (E - X) / E, out, j + k, fund


def part_b():
    fr, commit = frozen()
    pairs, D = load_all()
    btc = D["BTCUSDT"]
    FC = {p: funding_cum(p, M) for p in pairs}
    rng = np.random.default_rng(SEED)
    lo, hi = SPLIT, M - DAYM - 2
    groups = dict(en_iyi=fr["en_iyi_5"], en_kotu=fr["en_kotu_5"], btc=["BTCUSDT"])
    rows, rrows = [], []
    valid_rand = np.arange(SPLIT + 1, M - DAYM - 2)
    for N, T in GRID:
        cell = f"N{N}_T{T*100:g}"
        ev, rb = find_events(btc["c"], N, T, lo, hi)
        for i in ev:
            vr = vol_ratio(btc["v"], i, SPIKE_WIN_B)
            for gname, coins in groups.items():
                for p in coins:
                    d = D[p]
                    j = i + 1
                    if not np.isfinite(d["o"][j]):
                        continue
                    b = fr["beta_olay"][p]
                    tp2 = abs(b * rb[i])
                    specs = [("V1", V1["tp"], V1["sl"], V1["H"]), ("V2", tp2, tp2 / 2, V2_H)] + \
                            [(f"V3_{H // 60}h", None, None, H) for H in V3_H]
                    for var, tp, sl, H in specs:
                        g, out, x, fund = sim_short(d, FC[p], j, tp, sl, H)
                        base = dict(cell=cell, grup=gname, coin=p, olay=int(i), t=T0 + i * MS, var=var, gross=g, sonuc=out,
                                    fund=fund, R_birim=sl if sl else np.nan, hacim_orani=vr, hacimli=bool(vr >= fr["hacim_sarti"]["esik"]),
                                    tutma_dk=x - j + 1)
                        rows.append(base)
                        if gname == "btc":
                            continue
                        for k in rng.choice(valid_rand, RAND_K):
                            if not np.isfinite(d["o"][k]):
                                continue
                            g2, out2, x2, f2 = sim_short(d, FC[p], int(k), tp, sl, H)
                            rrows.append(dict(cell=cell, grup=gname, coin=p, olay=int(i), r_t=T0 + int(k) * MS, var=var, gross=g2,
                                              sonuc=out2, fund=f2, R_birim=sl if sl else np.nan))
        print(cell, len(ev), flush=True)
    B = pd.DataFrame(rows)
    R = pd.DataFrame(rrows)
    B.to_csv(os.path.join(G6, "b_islemler.csv.gz"), index=False)
    R.to_csv(os.path.join(G6, "b_rastgele.csv.gz"), index=False)
    json.dump(dict(dondurma_commit=commit), open(os.path.join(G6, "b_meta.json"), "w"))


# ======================================================================= stats for Part B
def cl_mean(x, cl):
    """mean, cluster-robust SE, number of clusters"""
    x = np.asarray(x, float)
    m = x.mean()
    s = pd.Series(x - m).groupby(np.asarray(cl)).sum().values
    G = len(s)
    se = np.sqrt(G / (G - 1) * (s ** 2).sum()) / len(x) if G > 1 else np.nan
    return m, se, G


def mdd(event_net):
    eq = np.cumsum(event_net)
    return float((np.maximum.accumulate(np.r_[0, eq]) - np.r_[0, eq]).max())


def b_stats():
    B = pd.read_csv(os.path.join(G6, "b_islemler.csv.gz"))
    R = pd.read_csv(os.path.join(G6, "b_rastgele.csv.gz"))
    nb, nr = B.gross.isna().sum(), R.gross.isna().sum()     # random entries that run into a data gap
    B, R = B.dropna(subset=["gross"]).copy(), R.dropna(subset=["gross"]).copy()
    json.dump(dict(atilan_islem=int(nb), atilan_rastgele=int(nr)), open(os.path.join(G6, "b_atilan.json"), "w"))
    out, cmp_rows = [], []
    for fee in FEES:
        B["net"] = B.gross + B.fund - fee
        R["net"] = R.gross + R.fund - fee
        for (cell, var), g in B.groupby(["cell", "var"]):
            for gname, sub in (("en_iyi", g[g.grup == "en_iyi"]), ("en_kotu", g[g.grup == "en_kotu"]), ("btc", g[g.grup == "btc"]),
                               ("en_iyi_hacimli", g[(g.grup == "en_iyi") & g.hacimli])):
                if sub.empty:
                    continue
                m, se, G = cl_mean(sub.net, sub.olay)
                win = (sub.sonuc == "hedef").mean() if not var.startswith("V3") else (sub.gross > 0).mean()
                Rn = (sub.net / sub.R_birim).mean() if not var.startswith("V3") else np.nan
                evnet = sub.groupby("olay").net.mean().sort_index()
                t = m / se if se and se > 0 else np.nan
                out.append(dict(fee=fee, cell=cell, var=var, grup=gname, n_olay=sub.olay.nunique(), n_islem=len(sub), kazanma=win * 100,
                                netR=Rn, net_pct=m * 100, coin_getiri_pct=sub.gross.mean() * 100, mdd_pct=mdd(evnet.values) * 100,
                                t=t, p=2 * stats.t.sf(abs(t), G - 1) if G > 1 else np.nan, p1=stats.t.sf(t, G - 1) if G > 1 else np.nan))
            # comparisons (event level)
            best = g[g.grup == "en_iyi"]
            eb = best.groupby("olay").net.mean()
            rr = R[(R.cell == cell) & (R["var"] == var) & (R.grup == "en_iyi")]
            mb, seb, _ = cl_mean(best.net, best.olay)
            mr, ser, _ = cl_mean(rr.net, (rr.r_t // (DAYM * MS)))
            z = (mb - mr) / np.hypot(seb, ser)
            cmp_rows.append(dict(fee=fee, cell=cell, var=var, kars="rastgele", fark_pct=(mb - mr) * 100, n=len(eb),
                                 p=2 * stats.norm.sf(abs(z)), p1=stats.norm.sf(z)))
            for other in ("btc", "en_kotu"):
                eo = g[g.grup == other].groupby("olay").net.mean()
                j = eb.index.intersection(eo.index)
                dlt = (eb.loc[j] - eo.loc[j]).values
                tt = stats.ttest_1samp(dlt, 0) if len(dlt) > 2 else None
                cmp_rows.append(dict(fee=fee, cell=cell, var=var, kars=other, fark_pct=dlt.mean() * 100, n=len(dlt),
                                     p=tt.pvalue if tt else np.nan, p1=(tt.pvalue / 2 if tt.statistic > 0 else 1 - tt.pvalue / 2) if tt else np.nan))
            hb = best[best.hacimli]
            if len(hb):
                rh = rr[rr.olay.isin(hb.olay.unique())]
                mh, seh, _ = cl_mean(hb.net, hb.olay)
                mr2, ser2, _ = cl_mean(rh.net, rh.r_t // (DAYM * MS)) if len(rh) > 2 else (np.nan, np.nan, 0)
                z2 = (mh - mr2) / np.hypot(seh, ser2) if np.isfinite(seh) else np.nan
                cmp_rows.append(dict(fee=fee, cell=cell, var=var, kars="hacimli_vs_rastgele", fark_pct=(mh - mr2) * 100,
                                     n=hb.olay.nunique(), p=2 * stats.norm.sf(abs(z2)) if np.isfinite(z2) else np.nan,
                                     p1=stats.norm.sf(z2) if np.isfinite(z2) else np.nan))
        rs = []
        for (cell, var, gname), rr in R.groupby(["cell", "var", "grup"]):
            rs.append(dict(fee=fee, cell=cell, var=var, grup=gname, r_net_pct=rr.net.mean() * 100,
                           r_kazanma=((rr.sonuc == "hedef").mean() if not var.startswith("V3") else (rr.gross > 0).mean()) * 100,
                           r_n=len(rr)))
        out_r = pd.DataFrame(rs)
        if fee == FEES[0]:
            RS = out_r
        else:
            RS = pd.concat([RS, out_r])
    S = pd.DataFrame(out)
    C = pd.DataFrame(cmp_rows)
    S.to_csv(os.path.join(G6, "b_ozet.csv"), index=False)
    C.to_csv(os.path.join(G6, "b_karsilastirma.csv"), index=False)
    RS.to_csv(os.path.join(G6, "b_rastgele_ozet.csv"), index=False)
    return S, C, RS


if __name__ == "__main__":
    step = sys.argv[1]
    if step == "a":
        part_a()
    elif step == "b":
        part_b()
        b_stats()
    elif step == "bstat":
        b_stats()
    elif step == "grafik":
        import gorev6_rapor
        gorev6_rapor.grafik()
    elif step == "rapor":
        import gorev6_rapor
        gorev6_rapor.rapor()
