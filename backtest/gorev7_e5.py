"""Görev 7 POST-HOC variant E5 (user's own trade-management idea, proposed AFTER all Görev 7 results were seen;
exploratory, every row counted in the test total, NOT an edge claim):
same E1/E2/E3 entries as gorev7.scan, but
  - structural stop = high of the last confirmed swing high (w=5) before dip 1 (the "red top"); no pad;
  - targets: (a) the wick-2 low W ("2. dip çizgisi"), R = whatever that distance gives;
             (b) fixed 3R and (c) fixed 4R measured with the structural stop;
  - also the original Sa stop with fixed 3R / 4R ("stop olmayan işlemleri 3R'a çeksek").
Timeout stays 5 days, same bar stop+target -> stop, entry at close -> simulation from next bar.
Position-sizing check (not a test): risk 30% of equity per trade, trades taken one after another in time order."""
import os

import numpy as np
import pandas as pd

import engine as E
import gorev7 as G

OUT = E.HERE + "/results"
SEED = 7373
RISK = 0.30
VARS = [("yapi", "W"), ("yapi", 3.0), ("yapi", 4.0), ("Sa", 3.0), ("Sa", 4.0)]


def main():
    rng = np.random.default_rng(SEED)
    T, Rd = [], []
    for sym in E.SYMBOLS:
        d, d4 = E.load(sym, "1h"), E.load(sym, "4h")
        fund = E.load_funding(sym)
        ph, _ = E.pivots(d["h"], d["l"], G.W_PIV)
        ph_idx = np.flatnonzero(ph)
        sigs, _ = G.scan(d, d4)
        valid = np.flatnonzero(np.isfinite(d["atr"]))
        valid = valid[valid + 5 * 24 + 2 < len(d["c"])]
        seen = set()
        for s in sigs:
            shs = ph_idx[ph_idx < s["p"]]
            if not len(shs):
                continue
            Sy = d["h"][shs[-1]]
            for st, tg in VARS:
                key = (s["v"], st, tg, s["e"])
                if key in seen:
                    continue
                seen.add(key)
                S = Sy if st == "yapi" else s["Sa"]
                if S <= s["E"]:
                    continue
                Tg = s["W"] if tg == "W" else s["E"] - tg * (S - s["E"])
                if Tg >= s["E"]:
                    continue
                sig = dict(i=s["e"], limit=False, E=s["E"], atr=s["atr"])
                r = E.simulate(d, sig, S, Tg, fund, 1.0)
                if r is None:
                    continue
                v = f"{s['v']} {st} {tg if tg == 'W' else str(int(tg)) + 'R'}"
                r.update(coin=sym, varyant=v, filtre=s["ok4"] and s["ok1"], sb_yedek=False, stop_atr=(S - s["E"]) / s["atr"],
                         igne2_ulasti=np.nan, igne2_mum=np.nan, **{f"win_x{m}": np.nan for m in (1.25, 1.5, 2.0)})
                T.append(r)
                ds, dt = (S - s["E"]) / s["atr"], (s["E"] - Tg) / s["atr"]
                for kk in rng.choice(valid, G.RANDOM_K):
                    ek = d["c"][kk]
                    rr = E.simulate(d, dict(i=int(kk), limit=False, E=ek, atr=d["atr"][kk]), ek + ds * d["atr"][kk], ek - dt * d["atr"][kk], fund, 1.0)
                    if rr is not None:
                        rr.update(coin=sym, varyant=v, filtre=s["ok4"] and s["ok1"])
                        Rd.append(rr)
    T, Rd = pd.DataFrame(T), pd.DataFrame(Rd)
    T.to_csv(os.path.join(OUT, "gorev7_e5_islemler.csv.gz"), index=False)
    rows = []
    for v in sorted(T.varyant.unique()):
        for filt in (True, False):
            g = T[(T.varyant == v) & (T.filtre if filt else True)]
            rd = Rd[(Rd.varyant == v) & (Rd.filtre if filt else True)]
            for fee in G.FEES:
                st = G.stat(g, rd, fee)
                net = (g.R_gross + g.funding_R - fee / g.stop_pct).values[np.argsort(g.entry_time.values)]
                eq = np.cumprod(np.maximum(1 + RISK * net, 0))
                los = (net < 0).astype(int)
                streak = max((len(x) for x in "".join(map(str, los)).split("0")), default=0)
                rows.append(dict(varyant=v, filtre=filt, fee=fee, rr_med=g.rr.median(), kaldirac_med=(RISK / g.stop_pct).median(),
                                 stop_pct_med=g.stop_pct.median() * 100, sermaye_son=eq[-1], sermaye_min=eq.min(),
                                 en_uzun_kayip=streak, **st))
    S = pd.DataFrame(rows)
    S.to_csv(os.path.join(OUT, "gorev7_e5_ozet.csv"), index=False)
    pd.set_option("display.width", 250)
    print(S[S.fee == 0.001][["varyant", "filtre", "n", "rr_med", "stop_pct_med", "kaldirac_med", "win", "fair", "net", "rnet", "p_fark1", "wf1", "wf2", "en_uzun_kayip", "sermaye_min", "sermaye_son"]].round(3).to_string())


if __name__ == "__main__":
    main()
