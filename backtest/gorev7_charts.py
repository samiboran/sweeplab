"""Görev 7 visual check: 15 random main-filter signals + 5 near misses (exactly one rule missed narrowly).
Charts end at the entry bar (entry = its close), prices in bp from entry, no coin/date/outcome.
Blind-set (Görev 2) coins/times are avoided: no chart of the same coin within ±48h of a blind entry.
Outputs kontrol/dip_grafikler.json, kontrol/dip_sayisal.json, private identity file (hash in kontrol/dip_kimlik.sha256),
review PNGs in $REVIEW_DIR (default /tmp/gorev7_review)."""
import hashlib
import json
import os

import numpy as np
import pandas as pd

import engine as E
import gorev7 as G
import ozel

KDIR = os.path.join(E.HERE, "kontrol")
SEED = 7171
N_SIG, N_MISS = 15, 5
PRE = 70


def norm(x, E0):
    v = (np.asarray(x, float) / E0 - 1) * 10000
    return [None if not np.isfinite(t) else round(float(t), 1) for t in v]


def relaxed(d, d4):
    saved = (G.BREAK_MAX, G.RECLAIM, G.REACT, G.REJ_TOL)
    try:
        G.BREAK_MAX, G.RECLAIM, G.REACT, G.REJ_TOL = 26, 3, 33, 0.10
        sigs, _ = G.scan(d, d4)
    finally:
        G.BREAK_MAX, G.RECLAIM, G.REACT, G.REJ_TOL = saved
    return sigs


def miss_reason(d, s):
    c, a = d["c"], d["atr"]
    mid, _, _ = G.bb(c)
    fails = []
    if s["b"] - s["p"] > 24:
        fails.append(f"2. iğne 1. dipten {s['b']-s['p']} mum sonra (kural 4–24)")
    if s["r"] - s["b"] > 2:
        fails.append(f"geri alım iğneden {s['r']-s['b']} mum sonra (kural ≤2)")
    if s["k"] - s["b"] > 30:
        fails.append(f"dokunma 2. iğneden {s['k']-s['b']} mum sonra (kural ≤30)")
    e = s["e"]
    lev = mid[e] if s["v"] == "E1" else s["fvg"][1] if s["v"] == "E2" else min(mid[e], s["fvg"][1])
    if c[e] >= lev:
        fails.append(f"{s['v']}: ret mumu seviyenin {(c[e]-lev)/a[e]:.2f}×ATR üstünde kapandı")
    return fails


def chart(d, d4, s, sid, why=""):
    p, b, r, e = s["p"], s["b"], s["r"], s["e"]
    a0 = max(0, min(p - 15, e - PRE))
    sl = slice(a0, e + 1)
    E0 = s["E"]
    mid, up, lo = G.bb(d["c"])
    k4 = int(np.searchsorted(d4["t"] + d4["tf"], d["t"][e] + d["tf"], side="right"))
    s4 = slice(max(0, k4 - 40), k4)
    S = s["Sa"]
    wb = b + int(np.argmin(d["l"][b:r + 1]))
    out = dict(id=sid, typ="DIP", o=norm(d["o"][sl], E0), h=norm(d["h"][sl], E0), l=norm(d["l"][sl], E0), c=norm(d["c"][sl], E0),
               e50=norm(d["ema50"][sl], E0), bbm=norm(mid[sl], E0), bbu=norm(up[sl], E0), bbl=norm(lo[sl], E0),
               o4=norm(d4["o"][s4], E0), h4=norm(d4["h"][s4], E0), l4=norm(d4["l"][s4], E0), c4=norm(d4["c"][s4], E0),
               e504=norm(d4["ema50"][s4], E0),
               marks=[dict(x=p - a0, t="1. dip"), dict(x=wb - a0, t="2. iğne")],
               stop=norm([S], E0)[0], tp=norm([E0 - G.RR * (S - E0)], E0)[0], atr=round(s["atr"] / E0 * 10000, 1),
               giris=s["v"], inline=True, extra=why)
    if s["fvg"] is not None:
        top, bot, x = s["fvg"]
        out["box"] = dict(x0=max(x - a0, 0), x1=e - a0, top=norm([top], E0)[0], bot=norm([bot], E0)[0])
        out["stop_b"] = norm([top + G.STOP_PAD * s["atr"]], E0)[0]
    return out


def numeric(d, d4, s):
    """Independent recomputation with pandas from the raw 1h/4h CSVs."""
    sym = d["sym"]
    df = pd.read_csv(os.path.join(E.DATA, f"{sym}_1h.csv.gz"))
    f4 = pd.read_csv(os.path.join(E.DATA, f"{sym}_4h.csv.gz"))
    p, b, r, k, e = s["p"], s["b"], s["r"], s["k"], s["e"]
    lw = df.l.values
    piv = lw[p] < lw[p - 5:p].min() and lw[p] <= lw[p + 1:p + 6].min()
    ema1 = df.c.ewm(span=50, adjust=False).mean().values
    ema4 = f4.c.ewm(span=50, adjust=False).mean().values
    j4 = np.flatnonzero(f4.t.values + 14_400_000 <= df.t.values[e] + 3_600_000)[-1]
    mid = df.c.rolling(20).mean().values
    W = lw[b:r + 1].min()
    lev = {"E1": mid[e], "E2": s["fvg"][1] if s["fvg"] else np.nan,
           "E3": min(mid[e], s["fvg"][1]) if s["fvg"] else np.nan}[s["v"]]
    return {
        "1": (bool(piv), f"1. dip: solundaki 5 mumdan kesin düşük, sağındaki 5 mumdan düşük/eşit"),
        "2": (bool(4 <= b - p <= 24 and lw[b] < lw[p]), f"2. iğne 1. dipten {b-p} mum sonra, {(lw[p]-W)/s['atr']:.2f}×ATR altında"),
        "3": (bool(r - b <= 2 and df.c.values[r] > lw[p]), f"geri alım iğneden {r-b} mum sonra"),
        "4": (bool(k - b <= 30 and k > b + int(np.argmin(lw[b:r + 1]))), f"dokunma 2. iğneden {k-b} mum sonra ({s['v']}), iğne mumundan sonra"),
        "5": (bool(df.c.values[e] < lev), f"ret kapanışı seviyenin {(df.c.values[e]-lev)/s['atr']:+.2f}×ATR"),
        "6": (bool(lw[b + 1:e + 1].min() >= W), "tepki sırasında 2. iğnenin altına inilmedi" if lw[b + 1:e + 1].min() >= W else "2. iğnenin altına inildi"),
        "7": (bool(f4.c.values[j4] < ema4[j4] and ema4[j4] < ema4[j4 - 10]),
              f"4h close/EMA50 − 1 = {(f4.c.values[j4]/ema4[j4]-1)*100:+.2f}%, EMA50 eğimi {(ema4[j4]/ema4[j4-10]-1)*100:+.2f}%"),
        "8": (bool(ema1[e] < ema1[e - 10] and df.c.values[e] < ema1[e]),
              f"giriş/1h EMA50 − 1 = {(df.c.values[e]/ema1[e]-1)*100:+.2f}%, eğim {(ema1[e]/ema1[e-10]-1)*100:+.2f}%"),
        "9": (True, f"stop (Sa) = {(s['Sa']-s['E'])/s['atr']:.2f}×ATR üstte, hedef 2R"),
    }


def main():
    rng = np.random.default_rng(SEED)
    blind = ozel.read_key()
    bl = {}
    for _, x in blind.iterrows():
        bl.setdefault(x.coin, []).append(int(x.giris_zamani) if str(x.giris_zamani).isdigit() else int(pd.Timestamp(x.giris_zamani).value // 10**6))
    def clash(sym, t):
        return any(abs(t - u) <= 48 * 3_600_000 for u in bl.get(sym, []))
    pool, misses = [], []
    for sym in E.SYMBOLS:
        d, d4 = E.load(sym, "1h"), E.load(sym, "4h")
        sigs, _ = G.scan(d, d4)
        strict = {(s["p"], s["v"]) for s in sigs}
        seen = set()
        for s in sigs:
            if s["ok4"] and s["ok1"] and s["e"] not in seen and not clash(sym, int(d["t"][s["e"]])):
                seen.add(s["e"])
                pool.append((sym, s))
        for s in relaxed(d, d4):
            if (s["p"], s["v"]) in strict or not (s["ok4"] and s["ok1"]) or clash(sym, int(d["t"][s["e"]])):
                continue
            f = miss_reason(d, s)
            if len(f) == 1:
                misses.append((sym, s, f[0]))
        # filter near miss: strict setup, 4h ok, 1h fails only by a hair (entry <= 0.1 ATR above EMA50, slope negative)
        for s in sigs:
            e = s["e"]
            if s["ok4"] and not s["ok1"] and d["ema50"][e] < d["ema50"][e - 10] and 0 <= d["c"][e] - d["ema50"][e] <= 0.1 * s["atr"] \
                    and not clash(sym, int(d["t"][e])):
                misses.append((sym, s, f"1h filtresi: giriş 1h EMA50'nin {(d['c'][e]-d['ema50'][e])/s['atr']:.2f}×ATR üstünde"))
    pick = [pool[j] for j in rng.choice(len(pool), N_SIG, replace=False)]
    by = {}
    for x in misses:
        by.setdefault(x[2].split(" ")[0], []).append(x)
    mp = []
    keys = sorted(by)
    while len(mp) < N_MISS and any(by.values()):
        for kk in keys:
            if by[kk] and len(mp) < N_MISS:
                mp.append(by[kk].pop(int(rng.integers(len(by[kk])))))
    ids = set()
    def nid():
        while True:
            x = rng.bytes(5).hex()
            if x not in ids:
                ids.add(x)
                return x
    items, nums, kim = [], {}, []
    cache = {}
    for grp, lst in (("Dip örnek", [(a, b, "") for a, b in pick]), ("Dip sınır", mp)):
        for sym, s, why in lst:
            if sym not in cache:
                cache[sym] = (E.load(sym, "1h"), E.load(sym, "4h"))
            d, d4 = cache[sym]
            sid = nid()
            ch = chart(d, d4, s, sid, why)
            ch["grup"] = grp
            items.append(ch)
            num = numeric(d, d4, s)
            nums[sid] = dict(grup=grp, neden=why, giris=s["v"], sayisal={k: dict(ok=v[0], deger=v[1]) for k, v in num.items()})
            kim.append(dict(id=sid, grup=grp, coin=sym, t=int(d["t"][s["e"]])))
    json.dump(items, open(os.path.join(KDIR, "dip_grafikler.json"), "w"), separators=(",", ":"), default=lambda o: o.item())
    json.dump(nums, open(os.path.join(KDIR, "dip_sayisal.json"), "w"), ensure_ascii=False, indent=1)
    path = os.path.join(os.path.dirname(ozel.KEY), "gorev7_kimlik.csv")
    pd.DataFrame(kim).to_csv(path, index=False)
    open(os.path.join(KDIR, "dip_kimlik.sha256"), "w").write(
        hashlib.sha256(open(path, "rb").read()).hexdigest() + "  gorev7_kimlik.csv (private; regenerate: python3 gorev7.py charts)\n")
    render(items)
    print("pool", len(pool), "misses", len(misses), {k: len(v) for k, v in by.items()})


def render(items):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    outdir = os.environ.get("REVIEW_DIR", "/tmp/gorev7_review")
    os.makedirs(outdir, exist_ok=True)
    arr = lambda v: np.array([np.nan if x is None else x for x in v], float) / 100
    for g in range(0, len(items), 2):
        fig = plt.figure(figsize=(17, 11))
        gs = fig.add_gridspec(2, 2, width_ratios=[3.2, 1])
        for q, ch in enumerate(items[g:g + 2]):
            ax = fig.add_subplot(gs[q, 0])
            o, h, l, c = (arr(ch[k]) for k in "ohlc")
            n = len(c)
            for j in range(n):
                col = "#2a9d6a" if c[j] >= o[j] else "#d0453f"
                ax.plot([j, j], [l[j], h[j]], color=col, lw=0.8)
                ax.add_patch(Rectangle((j - 0.3, min(o[j], c[j])), 0.6, abs(c[j] - o[j]) or 0.005, color=col))
            ax.plot(arr(ch["e50"]), color="#e89a2c", lw=1.2)
            ax.plot(arr(ch["bbm"]), color="#7a5cff", lw=1.0)
            ax.plot(arr(ch["bbu"]), color="#7a5cff", lw=0.6, ls="--")
            ax.plot(arr(ch["bbl"]), color="#7a5cff", lw=0.6, ls="--")
            if "box" in ch:
                b = ch["box"]
                ax.add_patch(Rectangle((b["x0"] - 0.5, b["bot"] / 100), b["x1"] - b["x0"] + 1, (b["top"] - b["bot"]) / 100, color="#6a5acd", alpha=0.25))
            for m in ch["marks"]:
                ax.annotate(m["t"], (m["x"], l[m["x"]]), xytext=(0, -14), textcoords="offset points", ha="center", fontsize=8)
            ax.axhline(0, color="#3b7ddd")
            ax.axhline(ch["stop"] / 100, color="#d0453f")
            ax.axhline(ch["tp"] / 100, color="#2a9d6a")
            ax.set_title(f"{ch['grup']} {ch['id']} giriş={ch['giris']} {ch['extra']}", fontsize=9)
            ax4 = fig.add_subplot(gs[q, 1])
            o4, h4, l4, c4 = (arr(ch[k + "4"]) for k in "ohlc")
            for j in range(len(c4)):
                col = "#2a9d6a" if c4[j] >= o4[j] else "#d0453f"
                ax4.plot([j, j], [l4[j], h4[j]], color=col, lw=0.8)
                ax4.add_patch(Rectangle((j - 0.3, min(o4[j], c4[j])), 0.6, abs(c4[j] - o4[j]) or 0.005, color=col))
            ax4.plot(arr(ch["e504"]), color="#e89a2c")
            ax4.axhline(0, color="#3b7ddd")
        fig.tight_layout()
        fig.savefig(os.path.join(outdir, f"dip_{g//2:02d}.png"), dpi=70)
        plt.close(fig)


if __name__ == "__main__":
    main()
