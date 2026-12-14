"""Görev 7: dip-trap short (false break of a confirmed 1h swing low -> BB mid / bearish FVG rejection -> 2R).

  python3 gorev7.py run      # signals, simulations, random control, diagnostics -> results/gorev7_*.csv
  python3 gorev7.py charts   # 15 random signals + 5 near misses for kontrol.html (no outcome, no coin/date)

Interpretations fixed BEFORE any result was seen (also listed in rapor7.md):
 - "2. iğne": the FIRST bar b in [p+4, p+24] whose low is strictly below the dip low l[p]; reclaim = first bar r in
   [b, b+2] closing above l[p] (none -> no setup). Wick-2 low W = min low of bars b..r.
 - Reaction bars k in [max(b+1, r), b+30]. A bar with low < W cancels the setup (checked before the touch on that bar).
 - One attempt per variant: the FIRST touch of the variant's level; entry if that bar or the next one closes below the
   level (E3: below both levels); otherwise the setup is dropped for that variant.
 - BB(20,2) mid = 20-bar SMA of closes incl. the current bar. FVG: bearish 3-bar gaps with all three bars in
   [last swing high (w=5) before p, p], gap >= 0.05*ATR, not filled (no high >= upper edge) up to the reclaim bar;
   "nearest to the dip" = lowest lower edge. Touch = high >= lower edge; reject = close < lower edge.
 - Sa = max(high of touch bar, high of entry bar) + 0.25*ATR. Sb = FVG upper edge + 0.25*ATR; if there is no FVG
   (E1) or Sb <= entry, Sa is used.
 - 2R target, timeout 5 days, close entry -> simulation from next bar, same bar stop+target -> stop (engine.simulate).
 - Main filter at the entry bar's close: last closed 4h close < 4h EMA50 and 4h EMA50 < its value 10 4h bars earlier;
   1h EMA50 < its value 10 bars earlier and entry < 1h EMA50.
 - Duplicate entries (same coin, variant, bar) from different dips are counted once.
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

import engine as E

E.MAX_HOLD_DAYS = 5          # Görev 7 timeout
OUT = os.path.join(E.HERE, "results")
W_PIV = 5
BREAK_MIN, BREAK_MAX = 4, 24
RECLAIM = 2
REACT = 30
BB_N, BB_K = 20, 2.0
FVG_MIN = 0.05
STOP_PAD = 0.25
RR = 2.0
SLOPE_N = 10
REJ_TOL = 0.0          # only the near-miss search sets this > 0 temporarily
FEES = (0.0010, 0.0015)
RANDOM_K = 3
SEED = 7070
VARIANTS = [(e, s) for e in ("E1", "E2", "E3") for s in ("Sa", "Sb")]


def bb(c):
    s = pd.Series(c)
    m = s.rolling(BB_N).mean().values
    sd = s.rolling(BB_N).std(ddof=0).values
    return m, m + BB_K * sd, m - BB_K * sd


def find_fvg(d, sh, p, r):
    h, l, a = d["h"], d["l"], d["atr"]
    best = None
    for x in range(max(sh, 0), p - 1):
        top, bot = l[x], h[x + 2]
        if top <= bot or not np.isfinite(a[x + 2]) or top - bot < FVG_MIN * a[x + 2]:
            continue
        if h[x + 3:r + 1].max(initial=-np.inf) >= top:
            continue
        if best is None or bot < best[1]:
            best = (top, bot, x)
    return best


def filters(d, d4, e):
    """4h and 1h short conditions at the close of bar e (closed bars only)."""
    T = d["t"][e] + d["tf"]
    k = np.searchsorted(d4["t"] + d4["tf"], T, side="right") - 1
    e4 = d4["ema50"]
    ok4 = k >= SLOPE_N and d4["c"][k] < e4[k] and e4[k] < e4[k - SLOPE_N]
    e1 = d["ema50"]
    ok1 = e >= SLOPE_N and e1[e] < e1[e - SLOPE_N] and d["c"][e] < e1[e]
    return bool(ok4), bool(ok1), k


def scan(d, d4, near=False):
    """All setups. near=True also returns near-miss records (exactly one rule missed by a small margin)."""
    h, l, c, a = d["h"], d["l"], d["c"], d["atr"]
    n = len(c)
    mid, up, lo = bb(c)
    ph, pl = E.pivots(h, l, W_PIV)
    ph_idx = np.flatnonzero(ph)
    sigs, misses = [], []
    for p in np.flatnonzero(pl):
        if p + BREAK_MAX + RECLAIM + REACT + 3 >= n or not np.isfinite(a[p]):
            continue
        brk = [b for b in range(p + BREAK_MIN, p + BREAK_MAX + 1) if l[b] < l[p]]
        if not brk:
            if near:
                late = [b for b in range(p + BREAK_MAX + 1, p + BREAK_MAX + 3) if l[b] < l[p]]
                if late:
                    misses.append(dict(p=p, b=late[0], neden=f"2. iğne 1. dipten {late[0]-p} mum sonra (kural 4–24)"))
            continue
        b = brk[0]
        rec = [r for r in range(b, b + RECLAIM + 1) if c[r] > l[p]]
        if not rec:
            if near and c[b + RECLAIM + 1] > l[p]:
                misses.append(dict(p=p, b=b, neden="geri alım 3. mumda (kural: iğne mumu veya sonraki 2 mum)"))
            continue
        r = rec[0]
        W = l[b:r + 1].min()
        shs = ph_idx[ph_idx < p]
        fvg = find_fvg(d, shs[-1], p, r) if len(shs) else None
        state = {v: None for v in ("E1", "E2", "E3")}
        cancelled = False
        wb = b + int(np.argmin(l[b:r + 1]))     # bar that set the wick-2 low
        # Görev 7 fix (visual check): the reaction must come AFTER the wick-2 bar ("2. iğneden sonra");
        # before the fix k started at max(b+1, r), so the bar that set W could also be the touch/entry bar.
        for k in range(max(wb + 1, r), b + REACT + 1):
            if l[k] < W:
                cancelled = True
                break
            t_bb = h[k] >= mid[k]
            t_fv = fvg is not None and h[k] >= fvg[1]
            for v, touch in (("E1", t_bb), ("E2", t_fv), ("E3", t_bb and t_fv)):
                if state[v] is not None or not touch:
                    continue
                lev = lambda j: (mid[j] if v == "E1" else fvg[1] if v == "E2" else min(mid[j], fvg[1]))
                if c[k] < lev(k) + REJ_TOL * a[k]:
                    state[v] = (k, k)
                elif k + 1 < n and l[k + 1] >= W and c[k + 1] < lev(k + 1) + REJ_TOL * a[k + 1]:
                    state[v] = (k, k + 1)
                else:
                    state[v] = "dropped"
                    if near:
                        gapc = (c[k] - lev(k)) / a[k]
                        if gapc <= 0.10:
                            misses.append(dict(p=p, b=b, r=r, W=W, k=k, v=v, fvg=fvg,
                                               neden=f"{v}: dokunan mum seviyenin {gapc:.2f}×ATR üstünde kapandı, sonraki mum da altında kapanmadı"))
            if all(s is not None for s in state.values()):
                break
        if near and not cancelled and state["E1"] is None:
            late = [k for k in range(b + REACT + 1, b + REACT + 4) if k < n and h[k] >= mid[k] and l[b + 1:k + 1].min() >= W]
            if late:
                misses.append(dict(p=p, b=b, r=r, W=W, k=late[0], v="E1", fvg=fvg,
                                   neden=f"BB ortaya dokunma 2. iğneden {late[0]-b} mum sonra (kural ≤30)"))
        for v, s in state.items():
            if s is None or s == "dropped":
                continue
            k, e = s
            Ee = c[e]
            if not np.isfinite(a[e]):
                continue
            Sa = max(h[k], h[e]) + STOP_PAD * a[e]
            Sb = fvg[0] + STOP_PAD * a[e] if fvg is not None else np.nan
            ok4, ok1, k4 = filters(d, d4, e)
            sigs.append(dict(v=v, p=p, b=b, r=r, k=k, e=e, W=W, E=Ee, Sa=Sa, Sb=Sb, fvg=fvg, atr=a[e],
                             ok4=ok4, ok1=ok1, k4=k4, bars_pb=b - p, depth_atr=(l[p] - W) / a[b]))
    return sigs, misses


def btc_trend4h():
    d4 = E.load("BTC", "4h")
    e = d4["ema50"]
    down = (d4["c"] < e) & (e < np.r_[np.full(SLOPE_N, np.nan), e[:-SLOPE_N]])
    return d4["t"] + d4["tf"], np.nan_to_num(down).astype(bool)


def run():
    rng = np.random.default_rng(SEED)
    bt_t, bt_down = btc_trend4h()
    trades, rand = [], []
    for sym in E.SYMBOLS:
        d, d4 = E.load(sym, "1h"), E.load(sym, "4h")
        fund = E.load_funding(sym)
        sigs, _ = scan(d, d4)
        seen = set()
        valid = np.flatnonzero(np.isfinite(d["atr"]))
        valid = valid[valid + 5 * 24 + 2 < len(d["c"])]
        for s in sigs:
            for stop in ("Sa", "Sb"):
                key = (s["v"], stop, s["e"])
                if key in seen:
                    continue
                seen.add(key)
                S = s["Sb"] if stop == "Sb" and np.isfinite(s["Sb"]) and s["Sb"] > s["E"] else s["Sa"]
                fell_back = stop == "Sb" and S == s["Sa"]
                Tg = s["E"] - RR * (S - s["E"])
                sig = dict(i=s["e"], limit=False, E=s["E"], atr=s["atr"])
                r = E.simulate(d, sig, S, Tg, fund, 1.0)
                if r is None:
                    continue
                # measurement: does price reach the wick-2 low within 5 days (ignoring the stop), and when
                e = s["e"]
                seg = d["l"][e + 1:e + 1 + 5 * 24]
                hit = np.flatnonzero(seg <= s["W"])
                kb = int(np.searchsorted(bt_t, d["t"][e] + d["tf"], side="right") - 1)
                r.update(coin=sym, giris=s["v"], stop=stop, varyant=f"{s['v']} {stop}", sb_yedek=fell_back,
                         filtre=s["ok4"] and s["ok1"], ok4=s["ok4"], ok1=s["ok1"], btc_dusus=bool(bt_down[kb]) if kb >= 0 else False,
                         bars_pb=s["bars_pb"], depth_atr=s["depth_atr"], igne2_ulasti=bool(len(hit)), igne2_mum=int(hit[0]) + 1 if len(hit) else np.nan,
                         stop_atr=(S - s["E"]) / s["atr"], e=e)
                # stop-width diagnostic (not a test): wider stop, same target price
                for mult in (1.25, 1.5, 2.0):
                    S2 = s["E"] + mult * (S - s["E"])
                    r2 = E.simulate(d, sig, S2, Tg, fund, 1.0)
                    r[f"win_x{mult}"] = r2["outcome"] == "target"
                trades.append(r)
                ds, dt = (S - s["E"]) / s["atr"], (s["E"] - Tg) / s["atr"]
                for k in rng.choice(valid, RANDOM_K):
                    ek = d["c"][k]
                    rr = E.simulate(d, dict(i=int(k), limit=False, E=ek, atr=d["atr"][k]), ek + ds * d["atr"][k],
                                    ek - dt * d["atr"][k], fund, 1.0)
                    if rr is not None:
                        rr.update(coin=sym, varyant=f"{s['v']} {stop}", filtre=s["ok4"] and s["ok1"])
                        rand.append(rr)
        print(sym, len(sigs), flush=True)
    T = pd.DataFrame(trades)
    Rd = pd.DataFrame(rand)
    T.to_csv(os.path.join(OUT, "gorev7_islemler.csv.gz"), index=False)
    Rd.to_csv(os.path.join(OUT, "gorev7_rastgele.csv.gz"), index=False)
    return T, Rd


def cl(x, t):
    x = np.asarray(x, float)
    m = x.mean()
    s = pd.Series(x - m).groupby(np.asarray(t) // E.DAY_MS).sum().values
    G = len(s)
    return m, (np.sqrt(G / (G - 1) * (s ** 2).sum()) / len(x) if G > 1 else np.nan), G


def stat(g, rd, fee):
    net = (g.R_gross + g.funding_R - fee / g.stop_pct).values
    win = (g.outcome == "target").values
    p0 = 1 / (1 + g.rr.values)
    z = (win.sum() - p0.sum()) / np.sqrt((p0 * (1 - p0)).sum())
    dev = win - p0
    md, sed, G = cl(dev, g.entry_time.values)
    zd = md / sed
    m, se, G = cl(net, g.entry_time.values)
    o = np.argsort(g.entry_time.values)
    h = len(o) // 2
    rnet = (rd.R_gross + rd.funding_R - fee / rd.stop_pct).values
    mr, ser, _ = cl(rnet, rd.entry_time.values)
    zr = (m - mr) / np.hypot(se, ser)
    return dict(n=len(g), gun=G, win=win.mean() * 100, fair=p0.mean() * 100, z=z, z_day=zd, p_zday1=stats.norm.sf(zd),
                net=m, p_day=2 * stats.t.sf(abs(m / se), G - 1), p_day1=stats.t.sf(m / se, G - 1),
                wf1=net[o[:h]].mean(), wf2=net[o[h:]].mean(), wf1_win=win[o[:h]].mean() * 100, wf2_win=win[o[h:]].mean() * 100,
                rwin=(rd.outcome == "target").mean() * 100, rnet=mr, fark=m - mr, p_fark1=stats.norm.sf(zr), p_fark=2 * stats.norm.sf(abs(zr)),
                bosuna=g.wasted.mean() * 100, r_bosuna=rd.wasted.mean() * 100,
                mae_p90_kazanan=float(np.nanquantile(g.mae_R[win], 0.9)) if win.any() else np.nan,
                stop_atr_med=g.stop_atr.median(), igne2=g.igne2_ulasti.mean() * 100, igne2_mum_med=g.igne2_mum.median(),
                kom_R=(fee / g.stop_pct).mean(), sb_yedek=g.sb_yedek.mean() * 100,
                **{f"win_x{m_}": g[f"win_x{m_}"].mean() * 100 for m_ in (1.25, 1.5, 2.0)})


def summarize(T, Rd):
    rows = []
    for filt in (True, False):
        for v in [f"{e} {s}" for e, s in VARIANTS]:
            g = T[(T.varyant == v) & (T.filtre if filt else True)]
            rd = Rd[(Rd.varyant == v) & (Rd.filtre if filt else True)]
            if len(g) < 3:
                continue
            for fee in FEES:
                rows.append(dict(filtre=filt, varyant=v, fee=fee, **stat(g, rd, fee)))
    S = pd.DataFrame(rows)
    S.to_csv(os.path.join(OUT, "gorev7_ozet.csv"), index=False)
    return S


if __name__ == "__main__":
    step = sys.argv[1]
    if step == "run":
        T, Rd = run()
        summarize(T, Rd)
    elif step == "stat":
        summarize(pd.read_csv(os.path.join(OUT, "gorev7_islemler.csv.gz")), pd.read_csv(os.path.join(OUT, "gorev7_rastgele.csv.gz")))
    elif step == "charts":
        import gorev7_charts
        gorev7_charts.main()
