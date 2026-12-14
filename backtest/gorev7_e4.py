"""Görev 7 POST-HOC variant E4 (asked by the user AFTER the Görev 7 results were seen; exploratory, counted as tests):
same dip / false-break / reclaim / FVG definitions as gorev7.scan, but the short is a LIMIT order at the FVG lower edge:
filled the first time price touches it within 30 bars after the wick-2 bar (no waiting for a rejection close).
Fill price = max(lower edge, bar open). Stop = FVG upper edge + 0.25*ATR, target 2R, timeout 5 days.
On the fill bar only the stop can trigger (engine.simulate limit=True). A low below the wick-2 low before the fill cancels.
Also reports how many setups with an FVG reach it at all."""
import os

import numpy as np
import pandas as pd

import engine as E
import gorev7 as G

OUT = E.HERE + "/results"
SEED = 7272


def scan_e4(d, d4):
    h, l, c, o, a = d["h"], d["l"], d["c"], d["o"], d["atr"]
    n = len(c)
    ph, pl = E.pivots(h, l, G.W_PIV)
    ph_idx = np.flatnonzero(ph)
    out, n_setup, n_fvg = [], 0, 0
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
        n_setup += 1
        W = l[b:r + 1].min()
        wb = b + int(np.argmin(l[b:r + 1]))
        shs = ph_idx[ph_idx < p]
        fvg = G.find_fvg(d, shs[-1], p, r) if len(shs) else None
        if fvg is None:
            continue
        n_fvg += 1
        top, bot, x = fvg
        for k in range(max(wb + 1, r), b + G.REACT + 1):
            if l[k] < W:
                break
            if h[k] >= bot:
                if k <= r:          # the limit can only be placed once the setup is known (reclaim bar closed)
                    break
                Ee = max(bot, o[k])
                S = top + G.STOP_PAD * a[k - 1]
                if S <= Ee:
                    break
                ok4, ok1, _ = G.filters(d, d4, k - 1)     # filters on the last CLOSED bar before the fill
                out.append(dict(p=p, b=b, k=k, E=Ee, S=S, atr=a[k - 1], ok=ok4 and ok1))
                break
    return out, n_setup, n_fvg


def main():
    rng = np.random.default_rng(SEED)
    T, Rd, cnt = [], [], []
    for sym in E.SYMBOLS:
        d, d4 = E.load(sym, "1h"), E.load(sym, "4h")
        fund = E.load_funding(sym)
        sigs, ns, nf = scan_e4(d, d4)
        cnt.append(dict(coin=sym, kurulum=ns, fvg_li=nf, fvg_ye_ulasan=len(sigs), filtreli=sum(s["ok"] for s in sigs)))
        valid = np.flatnonzero(np.isfinite(d["atr"]))
        valid = valid[valid + 5 * 24 + 2 < len(d["c"])]
        seen = set()
        for s in sigs:
            if s["k"] in seen:
                continue
            seen.add(s["k"])
            Tg = s["E"] - G.RR * (s["S"] - s["E"])
            r = E.simulate(d, dict(i=s["k"], limit=True, E=s["E"], atr=s["atr"]), s["S"], Tg, fund, 1.0)
            if r is None:
                continue
            r.update(coin=sym, varyant="E4 limit FVG", filtre=s["ok"], sb_yedek=False, stop_atr=(s["S"] - s["E"]) / s["atr"],
                     igne2_ulasti=np.nan, igne2_mum=np.nan, **{f"win_x{m}": np.nan for m in (1.25, 1.5, 2.0)})
            T.append(r)
            ds, dt = (s["S"] - s["E"]) / s["atr"], (s["E"] - Tg) / s["atr"]
            for kk in rng.choice(valid, G.RANDOM_K):
                ek = d["c"][kk]
                rr = E.simulate(d, dict(i=int(kk), limit=False, E=ek, atr=d["atr"][kk]), ek + ds * d["atr"][kk], ek - dt * d["atr"][kk], fund, 1.0)
                if rr is not None:
                    rr.update(coin=sym, varyant="E4 limit FVG", filtre=s["ok"])
                    Rd.append(rr)
    T, Rd = pd.DataFrame(T), pd.DataFrame(Rd)
    T.to_csv(os.path.join(OUT, "gorev7_e4_islemler.csv.gz"), index=False)
    pd.DataFrame(cnt).to_csv(os.path.join(OUT, "gorev7_e4_sayim.csv"), index=False)
    rows = []
    for filt in (True, False):
        g = T[T.filtre] if filt else T
        rd = Rd[Rd.filtre] if filt else Rd
        for fee in G.FEES:
            rows.append(dict(filtre=filt, varyant="E4 limit FVG (post-hoc)", fee=fee, **G.stat(g, rd, fee)))
    S = pd.DataFrame(rows)
    S.to_csv(os.path.join(OUT, "gorev7_e4_ozet.csv"), index=False)
    print(pd.DataFrame(cnt).sum(numeric_only=True).to_dict())
    print(S[["filtre", "fee", "n", "win", "fair", "z_day", "net", "rnet", "fark", "p_fark1", "p_day1", "wf1", "wf2", "bosuna", "r_bosuna"]].round(3).to_string())
    print(T.outcome.value_counts().to_dict(), T[T.filtre].outcome.value_counts().to_dict())


if __name__ == "__main__":
    main()
