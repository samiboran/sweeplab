"""Görev 7 ek E6 (EXPLORATORY, asked AFTER Görev 7 / E4 / E5 results were seen; 6 tests counted):
slow-decline light double bottom + FVG short.

Setup = E4 exactly (gorev7_e4.scan_e4): dip 1 (fractal w=5), wick 2 in 4-24 bars + reclaim within 2 bars, nearest
unfilled bearish FVG between the last swing high and dip 1, LIMIT short at the FVG lower edge on the first touch after
the reclaim bar within 30 bars of wick 2, cancel below the wick-2 low, 4h+1h short filter at bar k-1, 5-day timeout.
Two exits:
  2R : stop = FVG upper edge + 0.25*ATR, target 2R (E4)
  3R : structural stop = last swing high before dip 1 (E5's "yapı" stop) + 0.25*ATR, target 3R
Decline measures (known at entry: they use bars sh..p only, all before the entry bar):
  hiz       = (high[sh] - low[p]) / ATR(14,1h)[p] / (p - sh)        ATRs per bar
  en_buyuk  = max |close-open| over bars sh..p / ATR(14,1h)[p]
Quartile edges: from the FILTERED 2R signals of the first chronological half (by entry time), applied unchanged to
the second half. Random control: 3 random 1h entries per trade, same stop/target distances in ATR (as E4).
"""
import os

import numpy as np
import pandas as pd
from scipy import stats

import engine as E
import gorev7 as G

OUT = E.HERE + "/results"
SEED = 7474
PAD = G.STOP_PAD


def scan_e6(d, d4):
    h, l, c, o, a = d["h"], d["l"], d["c"], d["o"], d["atr"]
    n = len(c)
    ph, pl = E.pivots(h, l, G.W_PIV)
    ph_idx = np.flatnonzero(ph)
    out = []
    for p in np.flatnonzero(pl):
        if p + G.BREAK_MAX + G.RECLAIM + G.REACT + 3 >= n or not np.isfinite(a[p]):
            continue
        brk = [b for b in range(p + G.BREAK_MIN, p + G.BREAK_MAX + 1) if l[b] < l[p]]
        if not brk:
            continue
        b = brk[0]
        rec = [r for r in range(b, b + G.RECLAIM + 1) if c[r] > l[p]]
        if not rec:
            continue
        r = rec[0]
        W = l[b:r + 1].min()
        wb = b + int(np.argmin(l[b:r + 1]))
        shs = ph_idx[ph_idx < p]
        if not len(shs):
            continue
        sh = shs[-1]
        fvg = G.find_fvg(d, sh, p, r)
        if fvg is None:
            continue
        top, bot, x = fvg
        hiz = (h[sh] - l[p]) / a[p] / max(p - sh, 1)
        body = np.abs(c[sh:p + 1] - o[sh:p + 1]).max() / a[p]
        for k in range(max(wb + 1, r), b + G.REACT + 1):
            if l[k] < W:
                break
            if h[k] >= bot:
                if k <= r:
                    break
                Ee = max(bot, o[k])
                ok4, ok1, _ = G.filters(d, d4, k - 1)
                out.append(dict(p=p, sh=sh, b=b, k=k, E=Ee, S2=top + PAD * a[k - 1], S3=h[sh] + PAD * a[k - 1],
                                atr=a[k - 1], ok=ok4 and ok1, hiz=hiz, en_buyuk=body, dusus_mum=p - sh))
                break
    return out


def main():
    rng = np.random.default_rng(SEED)
    T, Rd = [], []
    for sym in E.SYMBOLS:
        d, d4 = E.load(sym, "1h"), E.load(sym, "4h")
        fund = E.load_funding(sym)
        valid = np.flatnonzero(np.isfinite(d["atr"]))
        valid = valid[valid + 5 * 24 + 2 < len(d["c"])]
        seen = set()
        for s in scan_e6(d, d4):
            if s["k"] in seen:
                continue
            seen.add(s["k"])
            for cik, S, rr in (("2R", s["S2"], 2.0), ("3R", s["S3"], 3.0)):
                if S <= s["E"]:
                    continue
                Tg = s["E"] - rr * (S - s["E"])
                r = E.simulate(d, dict(i=s["k"], limit=True, E=s["E"], atr=s["atr"]), S, Tg, fund, 1.0)
                if r is None:
                    continue
                key = len(T)
                r.update(coin=sym, cikis=cik, filtre=s["ok"], hiz=s["hiz"], en_buyuk=s["en_buyuk"], dusus_mum=s["dusus_mum"],
                         sb_yedek=False, stop_atr=(S - s["E"]) / s["atr"], igne2_ulasti=np.nan, igne2_mum=np.nan, anahtar=key,
                         **{f"win_x{m}": np.nan for m in (1.25, 1.5, 2.0)})
                T.append(r)
                ds, dt = (S - s["E"]) / s["atr"], (s["E"] - Tg) / s["atr"]
                for kk in rng.choice(valid, G.RANDOM_K):
                    ek = d["c"][kk]
                    q = E.simulate(d, dict(i=int(kk), limit=False, E=ek, atr=d["atr"][kk]), ek + ds * d["atr"][kk], ek - dt * d["atr"][kk], fund, 1.0)
                    if q is not None:
                        q.update(anahtar=key)
                        Rd.append(q)
    T, Rd = pd.DataFrame(T), pd.DataFrame(Rd)
    T.to_csv(os.path.join(OUT, "gorev7_e6_islemler.csv.gz"), index=False)
    Rd.to_csv(os.path.join(OUT, "gorev7_e6_rastgele.csv.gz"), index=False)
    summarize(T, Rd)


def cl_mean(x, t):
    m, se, g = G.cl(x, t)
    return m, se


def summarize(T, Rd):
    F = T[T.filtre].copy()
    # quartile edges from the first chronological half of the filtered 2R signals
    f2 = F[F.cikis == "2R"].sort_values("entry_time")
    first = f2.iloc[: len(f2) // 2]
    split_t = f2.entry_time.iloc[len(f2) // 2]
    edges = {m: np.quantile(first[m], [0.25, 0.5, 0.75]).tolist() for m in ("hiz", "en_buyuk")}
    rows, comp = [], []
    for m in ("hiz", "en_buyuk"):
        F[f"{m}_q"] = 1 + np.searchsorted(edges[m], F[m].values, side="right")
        for cik in ("2R", "3R"):
            for fee in G.FEES:
                groups = {"Q1": [1], "Q2": [2], "Q3": [3], "Q4": [4], "Q1+Q2": [1, 2], "Q3+Q4": [3, 4], "hepsi": [1, 2, 3, 4]}
                nets = {}
                for gname, qs in groups.items():
                    g = F[(F.cikis == cik) & F[f"{m}_q"].isin(qs)]
                    rd = Rd[Rd.anahtar.isin(g.anahtar)].copy()
                    rd = rd.assign(filtre=True)
                    if len(g) < 5:
                        continue
                    st = G.stat(g, rd, fee)
                    net = (g.R_gross + g.funding_R - fee / g.stop_pct).values
                    nets[gname] = (net, g.entry_time.values)
                    h1 = g.entry_time < split_t
                    rows.append(dict(olcut=m, cikis=cik, komisyon=fee, grup=gname, n=st["n"], gun=st["gun"], kazanma=st["win"], basa_bas=st["fair"],
                                     net_R=st["net"], rastgele_R=st["rnet"], fark=st["fark"], p_fark1=st["p_fark1"], p_net1=st["p_day1"],
                                     ilk_yari_R=net[h1.values].mean() if h1.any() else np.nan, ikinci_yari_R=net[~h1.values].mean() if (~h1).any() else np.nan,
                                     ilk_yari_n=int(h1.sum()), ikinci_yari_n=int((~h1).sum())))
                for a_, b_ in (("Q1", "Q3+Q4"), ("Q1+Q2", "Q3+Q4")):
                    if a_ in nets and b_ in nets:
                        ma, sa = cl_mean(*nets[a_])
                        mb, sb = cl_mean(*nets[b_])
                        z = (ma - mb) / np.hypot(sa, sb)
                        comp.append(dict(olcut=m, cikis=cik, komisyon=fee, karsilastirma=f"{a_} − {b_}", fark=ma - mb, z=z, p1=stats.norm.sf(z)))
    S = pd.DataFrame(rows)
    C = pd.DataFrame(comp)
    S.to_csv(os.path.join(OUT, "gorev7_e6_ozet.csv"), index=False)
    C.to_csv(os.path.join(OUT, "gorev7_e6_karsilastirma.csv"), index=False)
    pd.Series({"sinirlar": edges, "ikinci_yari_baslangic": str(pd.to_datetime(split_t, unit="ms"))}).to_json(os.path.join(OUT, "gorev7_e6_sinirlar.json"))
    pd.set_option("display.width", 250)
    print(edges, pd.to_datetime(split_t, unit="ms"))
    print(S[S.komisyon == 0.001].round(3).to_string())
    print(C.round(3).to_string())


if __name__ == "__main__":
    main()
