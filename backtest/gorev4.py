"""Görev 4: FVG gap-rule fix + visual verification package.

  python3 gorev4.py fvg      # A: frozen 1H FVG short, old (inverted) vs corrected gap rule
  python3 gorev4.py charts   # B: reference schema, sampled + near-miss signals, numeric checks, PNGs for review
  python3 gorev4.py page     # C: kontrol.html (needs kontrol/claude_kontrol.json written after the review)
  python3 gorev4.py report   # D: rapor4.md

Blind-set signals (Görev 2) are excluded from every sample here. No chart shows an outcome:
charts end at the last closed bar before the entry, prices are % from entry, no coin/date.
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

import engine as E
import run as RUN

OUT = os.path.join(E.HERE, "results")
KDIR = os.path.join(E.HERE, "kontrol")
ROOT = os.path.dirname(E.HERE)
FEES = (0.0010, 0.0015)
RANDOM_K = 3
SEED = 4040
N_SAMPLE = 20
N_EDGE = 10
PRE = 60      # 1h bars shown before the entry
N4H = 40
PRIVATE_KEY = os.environ.get("KOR_ANAHTAR", os.path.expanduser("~/.sweeplab_private/kor_anahtar.csv"))
PRIVATE_KIMLIK = os.path.join(os.path.dirname(PRIVATE_KEY), "gorev4_kimlik.csv")


# ======================================================================= A: FVG rerun
def run_fvg(rule):
    trades, rand = [], []
    for sym in E.SYMBOLS:
        rng = np.random.default_rng(RUN.SEED + E.SYMBOLS.index(sym))
        fund = E.load_funding(sym)
        d, d4 = E.load(sym, "1h"), E.load(sym, "4h")
        sigs = E.gen_fvg(d, E.htf_bear_mask(d, d4), gap_rule=rule)
        n = len(d["h"])
        H = E.MAX_HOLD_DAYS * E.DAY_MS // d["tf"]
        valid = np.flatnonzero(np.isfinite(d["atr"]) & (np.arange(n) + H + 1 < n))
        for sg in sigs:
            if not (sg["S0"] > sg["E"] > sg["T0"]) or not np.isfinite(sg["atr"]):
                continue
            for var, tmode, S, T in RUN.variants("FVG1h", sg):
                r = E.simulate(d, sg, S, T, fund, 1.0)
                if r is None:
                    continue
                r.update(coin=sym, variant=var, target=tmode, rule=rule)
                trades.append(r)
                ds, dt = (S - sg["E"]) / sg["atr"], (sg["E"] - T) / sg["atr"]
                for k in rng.choice(valid, RANDOM_K):
                    e = d["c"][k]
                    rr = E.simulate(d, dict(i=int(k), limit=False, E=e, atr=d["atr"][k]),
                                    e + ds * d["atr"][k], e - dt * d["atr"][k], fund, 1.0)
                    if rr is not None:
                        rr.update(variant=var, target=tmode, rule=rule)
                        rand.append(rr)
    return pd.DataFrame(trades), pd.DataFrame(rand)


def stat_row(g, rd, fee):
    net = g.R_gross + g.funding_R - fee / g.stop_pct
    win = g.outcome.eq("target").values
    p0 = 1 / (1 + g.rr.values)
    z = (win.sum() - p0.sum()) / np.sqrt((p0 * (1 - p0)).sum())
    o = g.assign(net=net).sort_values("entry_time")
    h = len(o) // 2
    # day-clustered SE
    x = net.values
    m = x.mean()
    s = pd.Series(x - m).groupby((g.entry_time // E.DAY_MS).values).sum().values
    G = len(s)
    se = np.sqrt(G / (G - 1) * (s ** 2).sum()) / len(x)
    tcl = m / se
    rnet = rd.R_gross + rd.funding_R - fee / rd.stop_pct
    # Görev 4 day correction for the hit-rate test too: (win - fair) summed per entry day
    dev = pd.Series(win - p0).groupby((g.entry_time // E.DAY_MS).values).sum().values
    z_day = (win - p0).sum() / np.sqrt(G / (G - 1) * ((dev - (win - p0).sum() / G) ** 2).sum())
    # strategy vs random control: difference in hit rate and in net R, both day-clustered
    def cl_se(v, t):
        v = np.asarray(v, float)
        q = pd.Series(v - v.mean()).groupby((np.asarray(t) // E.DAY_MS)).sum().values
        return np.sqrt(len(q) / (len(q) - 1) * (q ** 2).sum()) / len(v)
    rwin_v = rd.outcome.eq("target").values.astype(float)
    dw = win.mean() - rwin_v.mean()
    se_w = np.hypot(cl_se(win.astype(float), g.entry_time.values), cl_se(rwin_v, rd.entry_time.values))
    dn = m - rnet.mean()
    se_n = np.hypot(se, cl_se(rnet.values, rd.entry_time.values))
    return dict(z_day=z_day, p_zday=2 * stats.norm.sf(abs(z_day)), p_zday1=stats.norm.sf(z_day),
                d_win=dw * 100, p_dwin=2 * stats.norm.sf(abs(dw / se_w)), d_net=dn, p_dnet=2 * stats.norm.sf(abs(dn / se_n)),
                p_dnet1=stats.norm.sf(dn / se_n),
                n_rand=len(rd),n=len(g), win=win.mean() * 100, fair=p0.mean() * 100, z=z, p=2 * stats.norm.sf(abs(z)),
                net=m, komR=(fee / g.stop_pct).mean(), tot=net.sum(), p_t=stats.ttest_1samp(x, 0).pvalue,
                wf1=o.net.values[:h].mean(), wf2=o.net.values[h:].mean(), days=G,
                p_day=2 * stats.t.sf(abs(tcl), G - 1), p_day1=stats.t.sf(tcl, G - 1),
                rwin=rd.outcome.eq("target").mean() * 100, rnet=rnet.mean(),
                n_eff=len(x) * (x.std(ddof=1) / np.sqrt(len(x)) / se) ** 2)


def part_fvg():
    rows = []
    for rule in ("ge", "lt"):
        tr, rd = run_fvg(rule)
        for (var, tgt), g in tr.groupby(["variant", "target"], sort=False):
            r = rd[(rd.variant == var) & (rd.target == tgt)]
            for fee in FEES:
                s = stat_row(g, r, fee)
                s.update(rule=rule, variant=var, target=tgt, fee=fee)
                rows.append(s)
        print(rule, len(tr), flush=True)
        if rule == "lt":
            tr.to_csv(os.path.join(OUT, "islemler_FVG1h_lt.csv.gz"), index=False)
    S = pd.DataFrame(rows)
    S.to_csv(os.path.join(OUT, "gorev4_fvg.csv"), index=False)
    # sanity: the 'ge' run must reproduce Görev 1's FVG numbers
    old = pd.read_csv(os.path.join(OUT, "summary.csv"))
    old = old[old.config == "FVG1h"]
    m = S[S.rule == "ge"].merge(old, on=["variant", "target", "fee"], suffixes=("", "_g1"))
    print("max |netR - Görev1| =", float((m.net - m.netR).abs().max()), " n equal:", bool((m.n == m.n_g1).all()))


# ======================================================================= B: charts
def bl_key():
    if not os.path.exists(PRIVATE_KEY):
        raise SystemExit(f"blind key not found at {PRIVATE_KEY} (run gorev2.py, it writes it there)")
    import ozel
    return set(ozel.read_key().sid)


def norm(x, E0):
    v = (np.asarray(x, float) / E0 - 1) * 10000
    return [None if not np.isfinite(t) else round(float(t), 1) for t in v]


def fvg_scan(d, d4):
    """Same walk as engine.gen_fvg, but records every formed bearish gap with all conditions,
    so near misses can be found. Must reproduce gen_fvg exactly for the strict rule."""
    h, l, o, c, a, e = d["h"], d["l"], d["o"], d["c"], d["atr"], d["ema50"]
    bear4h = E.htf_bear_mask(d, d4)
    close_t = d["t"] + d["tf"]
    k4 = np.searchsorted(d4["t"] + d4["tf"], close_t, side="right") - 1
    pending, recs = [], []
    for i in range(2, len(h)):
        keep = []
        for rec in pending:
            k = rec["k"]
            if i > k + E.FVG_EXPIRY:
                continue
            if h[i] >= rec["mid"]:
                rec["i"] = i
                rec["E"] = max(rec["mid"], o[i])
                recs.append(rec)
            else:
                keep.append(rec)
        pending = keep
        top, bot = l[i - 2], h[i]
        if top > bot and np.isfinite(a[i]):
            kk = k4[i]
            pending.append(dict(k=i, top=top, bot=bot, mid=(top + bot) / 2, atr=a[i], gap_atr=(top - bot) / a[i],
                                c1=c[i], ema1=e[i], ok1=bool(c[i] < e[i]),
                                c4=d4["c"][kk] if kk >= 0 else np.nan, ema4=d4["ema50"][kk] if kk >= 0 else np.nan,
                                atr4=d4["atr"][kk] if kk >= 0 else np.nan, ok4=bool(bear4h[i]),
                                okgap=bool((top - bot) < E.FVG_GAP_ATR * a[i])))
    return recs


def fib_near_misses(d, strict_keys):
    """Run the Fib generator with slightly relaxed thresholds; keep Fib A entries that the strict
    rule rejects because exactly ONE condition misses narrowly. Constants restored afterwards."""
    saved = (E.FIB_WICK2_TOL, E.FIB_MIN_DROP_ATR, E.FIB_GAP_MIN, E.FIB_GAP_MAX, E.FIB_REBOUND_ATR, E.FIB_MAX_DROP_BARS)
    try:
        E.FIB_WICK2_TOL, E.FIB_MIN_DROP_ATR, E.FIB_GAP_MIN, E.FIB_GAP_MAX, E.FIB_REBOUND_ATR, E.FIB_MAX_DROP_BARS = \
            0.001, 4.5, 3, 26, 0.8, 80
        relaxed = [s for s in E.gen_fib(d) if s["kind"] == "A"]
    finally:
        (E.FIB_WICK2_TOL, E.FIB_MIN_DROP_ATR, E.FIB_GAP_MIN, E.FIB_GAP_MAX, E.FIB_REBOUND_ATR, E.FIB_MAX_DROP_BARS) = saved
    l, h, a = d["l"], d["h"], d["atr"]
    out = []
    strict_b = {k[1] for k in strict_keys}
    for s in relaxed:
        if s["b"] in strict_b:
            continue
        a1, b, ht = s["a1"], s["b"], s["ht"]
        gapb = b - a1 - 1
        fails = []
        if not l[b] < l[a1]:
            fails.append(f"2. iğne 1.'nin altına inmiyor (fark %{(l[b]/l[a1]-1)*100:+.3f})")
        drop = (s["H"] - s["L"]) / a[b]
        if drop < E.FIB_MIN_DROP_ATR:
            fails.append(f"düşüş {drop:.2f}×ATR < {E.FIB_MIN_DROP_ATR}")
        if not (E.FIB_GAP_MIN <= gapb <= E.FIB_GAP_MAX):
            fails.append(f"iğneler arası {gapb} mum (kural {E.FIB_GAP_MIN}–{E.FIB_GAP_MAX})")
        reb = (h[a1 + 1:b].max() - l[a1]) / a[b]
        if reb < E.FIB_REBOUND_ATR:
            fails.append(f"iğneler arası tepki {reb:.2f}×ATR < {E.FIB_REBOUND_ATR}")
        if a1 - ht > E.FIB_MAX_DROP_BARS:
            fails.append(f"tepe→1. iğne {a1-ht} mum > {E.FIB_MAX_DROP_BARS}")
        if len(fails) == 1:
            s["neden"] = fails[0]
            out.append(s)
    return out


def chart_fvg(d, d4, r, sid, extra=None):
    i, k, E0 = r["i"], r["k"], r["E"]
    a = max(0, i - PRE)
    sl = slice(a, i)
    k4 = int(np.searchsorted(d4["t"] + d4["tf"], d["t"][i], side="right"))
    s4 = slice(max(0, k4 - N4H), k4)
    return dict(id=sid, typ="FVG", o=norm(d["o"][sl], E0), h=norm(d["h"][sl], E0), l=norm(d["l"][sl], E0),
                c=norm(d["c"][sl], E0), e50=norm(d["ema50"][sl], E0),
                o4=norm(d4["o"][s4], E0), h4=norm(d4["h"][s4], E0), l4=norm(d4["l"][s4], E0), c4=norm(d4["c"][s4], E0),
                e504=norm(d4["ema50"][s4], E0),
                box=dict(x0=k - 2 - a, x1=i - a, top=norm([r["top"]], E0)[0], bot=norm([r["bot"]], E0)[0]),
                marks=[dict(x=k - 2 - a, t="1"), dict(x=k - 1 - a, t="2"), dict(x=k - a, t="3")],
                stop=norm([E0 + r["atr"]], E0)[0], tp=norm([E0 - 3 * r["atr"]], E0)[0],
                atr=round(r["atr"] / E0 * 10000, 1), gap_atr=round(r["gap_atr"], 3), lines=[], extra=extra or "")


def chart_fib(d, d4, s, sid, extra=None):
    i, E0 = s["i"], s["E"]
    a = max(0, min(s["ht"] - 15, i - 160))
    sl = slice(a, i)
    k4 = int(np.searchsorted(d4["t"] + d4["tf"], d["t"][i], side="right"))
    s4 = slice(max(0, k4 - N4H), k4)
    D = s["H"] - s["L"]
    S1 = s["S0"] + 0.25 * s["atr"]
    return dict(id=sid, typ="FIB", o=norm(d["o"][sl], E0), h=norm(d["h"][sl], E0), l=norm(d["l"][sl], E0),
                c=norm(d["c"][sl], E0), e50=norm(d["ema50"][sl], E0),
                o4=norm(d4["o"][s4], E0), h4=norm(d4["h"][s4], E0), l4=norm(d4["l"][s4], E0), c4=norm(d4["c"][s4], E0),
                e504=norm(d4["ema50"][s4], E0),
                fib={str(x): norm([s["L"] + x * D], E0)[0] for x in (0, 0.382, 0.5, 0.618, 0.886, 1)},
                marks=[dict(x=s["ht"] - a, t="tepe"), dict(x=s["a1"] - a, t="iğne1"), dict(x=s["b"] - a, t="iğne2")],
                stop=norm([S1], E0)[0], tp=norm([E0 - 3 * (S1 - E0)], E0)[0],
                atr=round(s["atr"] / E0 * 10000, 1), extra=extra or "")


def numeric_fvg(sym, r):
    """Independent recomputation from the raw CSVs (pandas, not engine code)."""
    df = pd.read_csv(os.path.join(E.DATA, f"{sym}_1h.csv.gz"))
    d4 = pd.read_csv(os.path.join(E.DATA, f"{sym}_4h.csv.gz"))
    k, i = r["k"], r["i"]
    tr = pd.concat([df.h - df.l, (df.h - df.c.shift()).abs(), (df.l - df.c.shift()).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / 14, adjust=False).mean()          # Wilder (EMA seed differs; converges)
    ema1 = df.c.ewm(span=50, adjust=False).mean()
    ema4 = d4.c.ewm(span=50, adjust=False).mean()
    close_k = df.t[k] + 3_600_000
    j4 = (d4.t + 14_400_000 <= close_k).values.nonzero()[0][-1]
    gap = df.l[k - 2] - df.h[k]
    mid = (df.l[k - 2] + df.h[k]) / 2
    return {
        "1": (bool(d4.c[j4] < ema4[j4]), f"son kapanmış 4h close/EMA50 − 1 = {(d4.c[j4]/ema4[j4]-1)*100:+.2f}%"),
        "2": (bool(df.c[k] < ema1[k]), f"3. mum close/EMA50 − 1 = {(df.c[k]/ema1[k]-1)*100:+.2f}%"),
        "3": (bool(gap > 0), f"1. low − 3. high = {gap/atr[k]:+.3f}×ATR"),
        "4": (bool(gap < 0.3 * atr[k]), f"boşluk = {gap/atr[k]:.3f}×ATR"),
        "5": (bool(abs(r["E"] - max(mid, df.o[i])) < 1e-9 * mid and df.h[i] >= mid and i - k <= E.FVG_EXPIRY),
              f"giriş/orta − 1 = {(r['E']/mid-1)*100:+.3f}%, dolum {i-k} mum sonra"),
        "6": (bool(abs((r["atr"] - atr[k]) / atr[k]) < 0.01), f"stop {1:.2f}×ATR, hedef {3:.2f}×ATR (ATR kod/bağımsız = {r['atr']/atr[k]:.4f})"),
    }


def numeric_fib(d, s):
    l, h, a = d["l"], d["h"], d["atr"]
    D = s["H"] - s["L"]
    return {
        "düşüş": (bool((s["H"] - s["L"]) / a[s["b"]] >= E.FIB_MIN_DROP_ATR), f"{(s['H']-s['L'])/a[s['b']]:.2f}×ATR, tepe→iğne1 {s['a1']-s['ht']} mum"),
        "iki iğne": (bool(l[s["b"]] < l[s["a1"]]) and E.FIB_GAP_MIN <= s["b"] - s["a1"] - 1 <= E.FIB_GAP_MAX,
                     f"iğne2/iğne1 − 1 = {(l[s['b']]/l[s['a1']]-1)*100:+.3f}%, arada {s['b']-s['a1']-1} mum"),
        "tepki 0.5–0.886": (bool(h[s["b"] + 1:s["i"] + 1].max() >= s["L"] + 0.5 * D),
                            f"girişe kadar en yüksek = {(h[s['b']+1:s['i']+1].max()-s['L'])/D:.3f} fib"),
        "giriş 0.5": (bool(abs(s["E"] - (s["L"] + 0.5 * D)) < 1e-9 * s["E"] or s["E"] > s["L"] + 0.5 * D),
                      f"giriş = {(s['E']-s['L'])/D:.3f} fib"),
        "stop/hedef": (True, f"S1 = 0.886 + 0.25×ATR; hedef 3R (kendi hedefi 0 = {((s['E']-s['L'])/(s['S0']+0.25*s['atr']-s['E'])):.2f}R)"),
    }


def part_charts():
    import matplotlib
    matplotlib.use("Agg")
    rng = np.random.default_rng(SEED)
    blind = bl_key()
    os.makedirs(KDIR, exist_ok=True)
    fvg_all, fvg_edge, fib_all, fib_edge = [], [], [], []
    for sym in E.SYMBOLS:
        d, d4 = E.load(sym, "1h"), E.load(sym, "4h")
        recs = fvg_scan(d, d4)
        strict = [r for r in recs if r["okgap"] and r["ok1"] and r["ok4"]]
        eng = E.gen_fvg(d, E.htf_bear_mask(d, d4))
        assert [(s["i"], round(s["E"], 10)) for s in eng] == [(r["i"], round(r["E"], 10)) for r in strict], sym
        for r in strict:
            fvg_all.append((sym, r))
        for r in recs:
            reasons = []
            if not r["okgap"]:
                reasons.append(("gap", r["gap_atr"] < 0.40, f"boşluk {r['gap_atr']:.3f}×ATR (kural < 0.3)"))
            if not r["ok1"]:
                reasons.append(("1h", (r["c1"] - r["ema1"]) <= 0.1 * r["atr"], f"3. mum 1h EMA50'nin {(r['c1']-r['ema1'])/r['atr']:.3f}×ATR üstünde kapandı"))
            if not r["ok4"]:
                reasons.append(("4h", np.isfinite(r["c4"]) and (r["c4"] - r["ema4"]) <= 0.25 * r["atr4"],
                                f"son kapanmış 4h close, 4h EMA50'nin {(r['c4']-r['ema4'])/r['atr4'] if np.isfinite(r['c4']) else np.nan:.3f}×ATR(4h) üstünde"))
            if len(reasons) == 1 and reasons[0][1]:
                fvg_edge.append((sym, r, reasons[0][0], reasons[0][2]))
        fib = [s for s in E.gen_fib(d) if s["kind"] == "A" and s["S0"] > s["E"]]
        for s in fib:
            if f"{sym}_{int(d['t'][s['i']])}" not in blind:
                fib_all.append((sym, s))
        for s in fib_near_misses(d, {(sym, s["b"]) for s in E.gen_fib(d)}):
            fib_edge.append((sym, s))
        print(sym, len(strict), len(fib), flush=True)
    pick = lambda lst, n: [lst[j] for j in rng.choice(len(lst), min(n, len(lst)), replace=False)]
    fvg_s = pick(fvg_all, N_SAMPLE)
    fib_s = pick(fib_all, N_SAMPLE)
    # near misses: spread over the reasons
    edge_f = []
    for kind in ("gap", "1h", "4h"):
        pool = [x for x in fvg_edge if x[2] == kind]
        edge_f += pick(pool, {"gap": 5, "1h": 3, "4h": 2}[kind])
    reasons = sorted({s["neden"].split(" ")[0] for _, s in fib_edge})
    edge_b = []
    by = {}
    for x in fib_edge:
        by.setdefault(x[1]["neden"].split(" ")[0], []).append(x)
    while len(edge_b) < N_EDGE and any(by.values()):
        for key in list(by):
            if by[key] and len(edge_b) < N_EDGE:
                edge_b.append(by[key].pop(int(rng.integers(len(by[key])))))
    ids = set()

    def nid():
        while True:
            x = rng.bytes(5).hex()
            if x not in ids:
                ids.add(x)
                return x
    items, checks = [], []
    cache = {}
    for group, lst in (("FVG örnek", fvg_s), ("FVG sınır", edge_f), ("Fib A örnek", fib_s), ("Fib sınır", edge_b)):
        for x in lst:
            sym = x[0]
            if sym not in cache:
                cache[sym] = (E.load(sym, "1h"), E.load(sym, "4h"))
            d, d4 = cache[sym]
            sid = nid()
            if group.startswith("FVG"):
                r = x[1]
                why = x[3] if group == "FVG sınır" else ""
                ch = chart_fvg(d, d4, r, sid, why)
                num = numeric_fvg(sym, r)
            else:
                s = x[1]
                why = s.get("neden", "") if group == "Fib sınır" else ""
                ch = chart_fib(d, d4, s, sid, why)
                num = numeric_fib(d, s)
            ch["grup"] = group
            items.append(ch)
            checks.append(dict(id=sid, grup=group, coin=sym, t=int(d["t"][x[1]["i"]]), neden=why,
                               sayisal={k: dict(ok=v[0], deger=v[1]) for k, v in num.items()}))
    json.dump(items, open(os.path.join(KDIR, "grafikler.json"), "w"), separators=(",", ":"))
    # coin + time would let anyone look the outcome up: kept OUT of the repo (private path), only its hash is committed
    os.makedirs(os.path.dirname(PRIVATE_KIMLIK), exist_ok=True)
    pd.DataFrame([{k: v for k, v in c.items() if k != "sayisal"} for c in checks]).to_csv(PRIVATE_KIMLIK, index=False)
    import hashlib
    with open(os.path.join(KDIR, "kimlik.sha256"), "w") as f:
        f.write(hashlib.sha256(open(PRIVATE_KIMLIK, "rb").read()).hexdigest() + "  kimlik.csv (private; regenerate: python3 gorev4.py charts)\n")
    json.dump({c["id"]: dict(grup=c["grup"], neden=c["neden"], sayisal=c["sayisal"]) for c in checks},
              open(os.path.join(KDIR, "sayisal_kontrol.json"), "w"), ensure_ascii=False, indent=1)
    render_pngs(items)
    print("charts:", len(items), "fvg edge pool", len(fvg_edge), "fib edge pool", len(fib_edge))


def draw(ax, ch, ax4=None):
    o, h, l, c = (np.array([np.nan if v is None else v for v in ch[k]], float) / 100 for k in "ohlc")
    n = len(c)
    for j in range(n):
        col = "#2a9d6a" if c[j] >= o[j] else "#d0453f"
        ax.plot([j, j], [l[j], h[j]], color=col, lw=0.8)
        ax.add_patch(__import__("matplotlib").patches.Rectangle((j - 0.3, min(o[j], c[j])), 0.6, abs(c[j] - o[j]) or 0.01, color=col))
    e = np.array([np.nan if v is None else v for v in ch["e50"]], float) / 100
    ax.plot(range(n), e, color="#e89a2c", lw=1.2, label="EMA50 1h")
    if "box" in ch:
        b = ch["box"]
        ax.add_patch(__import__("matplotlib").patches.Rectangle((b["x0"], b["bot"] / 100), b["x1"] - b["x0"], (b["top"] - b["bot"]) / 100,
                                                                 color="#6a5acd", alpha=0.25, label="FVG"))
    if "fib" in ch:
        for k, v in ch["fib"].items():
            ax.axhline(v / 100, color="gray", ls=":", lw=0.8)
            ax.text(0, v / 100, k, fontsize=7, color="gray", va="bottom")
    for m in ch["marks"]:
        if 0 <= m["x"] < n:
            ax.annotate(m["t"], (m["x"], l[m["x"]] if m["t"] != "tepe" else h[m["x"]]), fontsize=7,
                        xytext=(0, -12 if m["t"] != "tepe" else 6), textcoords="offset points", ha="center")
    ax.axhline(0, color="#3b7ddd", lw=1.2, label="giriş")
    ax.axhline(ch["stop"] / 100, color="#d0453f", lw=1.2, label="stop")
    ax.axhline(ch["tp"] / 100, color="#2a9d6a", lw=1.2, label="hedef")
    ax.plot([n + 1, n + 1], [0, ch["atr"] / 100], color="k", lw=3)
    ax.text(n + 1.5, ch["atr"] / 200, "1 ATR", fontsize=7)
    ax.set_xlim(-1, n + 6)
    ax.set_title(f"{ch['grup']} {ch['id']}  {ch['extra']}", fontsize=8)
    ax.tick_params(labelsize=7)
    if ax4 is not None:
        o4, h4, l4, c4 = (np.array([np.nan if v is None else v for v in ch[k + "4"]], float) / 100 for k in "ohlc")
        for j in range(len(c4)):
            col = "#2a9d6a" if c4[j] >= o4[j] else "#d0453f"
            ax4.plot([j, j], [l4[j], h4[j]], color=col, lw=0.8)
            ax4.add_patch(__import__("matplotlib").patches.Rectangle((j - 0.3, min(o4[j], c4[j])), 0.6, abs(c4[j] - o4[j]) or 0.01, color=col))
        ax4.plot(np.array([np.nan if v is None else v for v in ch["e504"]], float) / 100, color="#e89a2c", lw=1.2)
        ax4.axhline(0, color="#3b7ddd", lw=1)
        ax4.set_title("4h (son = son kapanmış)", fontsize=7)
        ax4.tick_params(labelsize=6)


def render_pngs(items, outdir=None):
    import matplotlib.pyplot as plt
    outdir = outdir or os.environ.get("REVIEW_DIR", "/tmp/gorev4_review")
    os.makedirs(outdir, exist_ok=True)
    for g in range(0, len(items), 4):
        fig = plt.figure(figsize=(16, 11))
        gs = fig.add_gridspec(4, 2, height_ratios=[3, 1, 3, 1])
        for q, ch in enumerate(items[g:g + 4]):
            r0, c0 = (q // 2) * 2, q % 2
            draw(fig.add_subplot(gs[r0, c0]), ch, fig.add_subplot(gs[r0 + 1, c0]))
        fig.tight_layout()
        fig.savefig(os.path.join(outdir, f"grid_{g//4:02d}.png"), dpi=80)
        plt.close(fig)


def part_schema():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    os.makedirs(os.path.join(ROOT, "referans"), exist_ok=True)
    fig, (ax, ax4) = plt.subplots(1, 2, figsize=(14, 6.5), gridspec_kw=dict(width_ratios=[3, 1]))
    # synthetic, illustrative bars (not market data)
    bars = [(100, 100.6, 99.7, 100.3), (100.3, 100.5, 99.6, 99.8), (99.8, 100.0, 99.2, 99.4), (99.4, 99.6, 98.9, 99.1),
            (99.1, 99.25, 98.95, 99.05),   # candle 1 (low 98.95)
            (99.05, 99.1, 97.9, 98.05),    # candle 2: strong bearish
            (98.05, 98.85, 97.7, 97.85),   # candle 3 (high 98.85) -> gap 98.85..98.95
            (97.85, 98.0, 97.3, 97.5), (97.5, 97.9, 97.2, 97.7), (97.7, 98.3, 97.6, 98.2), (98.2, 98.95, 98.1, 98.5)]
    for j, (o, h, l, c) in enumerate(bars):
        col = "#2a9d6a" if c >= o else "#d0453f"
        ax.plot([j, j], [l, h], color=col)
        ax.add_patch(Rectangle((j - 0.3, min(o, c)), 0.6, abs(c - o), color=col))
    top, bot, atr = 98.95, 98.85, 0.6
    ax.add_patch(Rectangle((4, bot), 6.6, top - bot, color="#6a5acd", alpha=0.3))
    ax.annotate("Ayı FVG: 1. mumun low'u > 3. mumun high'ı\nboşluk = 0.10 < 0.3×ATR (0.18)", (6.5, top), xytext=(6.8, 100.3),
                arrowprops=dict(arrowstyle="->"), fontsize=9)
    for j, t in ((4, "1"), (5, "2"), (6, "3")):
        ax.text(j, bars[j][2] - 0.25, t, ha="center", fontsize=11, weight="bold")
    mid = (top + bot) / 2
    ax.plot(range(len(bars)), np.linspace(100.9, 99.2, len(bars)), color="#e89a2c", label="1h EMA50 (fiyat altında)")
    ax.axhline(mid, color="#3b7ddd", lw=1.5)
    ax.text(10.8, mid, "  giriş = boşluğun ortası (limit)", va="center", fontsize=9, color="#3b7ddd")
    ax.axhline(mid + atr, color="#d0453f", lw=1.5)
    ax.text(10.8, mid + atr, "  stop = giriş + 1×ATR", va="center", fontsize=9, color="#d0453f")
    ax.axhline(mid - 3 * atr, color="#2a9d6a", lw=1.5)
    ax.text(10.8, mid - 3 * atr, "  hedef = giriş − 3×ATR", va="center", fontsize=9, color="#2a9d6a")
    ax.annotate("retest: fiyat boşluğa geri gelir,\nlimit dolar (24 mum içinde)", (10, 98.9), xytext=(7.2, 99.9),
                arrowprops=dict(arrowstyle="->"), fontsize=9)
    ax.plot([11.6, 11.6], [97.4, 97.4 + atr], color="k", lw=4)
    ax.text(11.8, 97.6, "1 ATR(1h)", fontsize=8)
    ax.set_xlim(-0.5, 16)
    ax.set_ylim(96.6, 101.2)
    ax.legend(loc="lower left", fontsize=9)
    ax.set_title("Dondurulmuş 1H FVG short — referans şema (sentetik mumlar)")
    ax.set_xticks([])
    c4 = [104, 103.2, 102.6, 101.5, 100.9, 100.1, 99.4, 98.6]
    for j, c in enumerate(c4):
        o = c + 0.8
        ax4.add_patch(Rectangle((j - 0.3, c), 0.6, 0.8, color="#d0453f"))
        ax4.plot([j, j], [c - 0.2, o + 0.2], color="#d0453f")
    ax4.plot(range(len(c4)), np.linspace(106, 101, len(c4)), color="#e89a2c", label="4h EMA50")
    ax4.annotate("son KAPANMIŞ 4h mum\nEMA50 altında", (7, 98.6), xytext=(1.5, 97.5), arrowprops=dict(arrowstyle="->"), fontsize=9)
    ax4.set_title("4h bağlam")
    ax4.legend(fontsize=8)
    ax4.set_xticks([])
    fig.tight_layout()
    fig.savefig(os.path.join(ROOT, "referans", "fvg_short.png"), dpi=110)


if __name__ == "__main__":
    step = sys.argv[1]
    if step == "fvg":
        part_fvg()
    elif step == "charts":
        part_schema()
        part_charts()
    elif step == "page":
        import gorev4_page
        gorev4_page.build()
    elif step == "report":
        import gorev4_report
        gorev4_report.build()
