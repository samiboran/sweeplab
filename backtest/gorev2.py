"""Görev 2: trend filter on Fib A (3R), blind-labeling package, review package.

Outputs
  backtest/rapor2.md                      trend-filter tables (+ label section filled by etiket_analiz.py)
  ~/.sweeplab_private/kor_anahtar.csv     answer key for the blind set (id -> coin, time, outcome)  [NOT in git; hash in etiket/kor_anahtar.sha256]
  backtest/etiket/secim.json              sampling seed and recipe
  etiketle.html  (repo root, GitHub Pages) blind labeling page: pre-entry charts only
  inceleme.html  (repo root, GitHub Pages) review page: outcomes visible
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

import engine as E
import run as RUN

ROOT = os.path.dirname(E.HERE)                 # repo root (GitHub Pages)
ETI = os.path.join(E.HERE, "etiket")
FEES = (0.0010, 0.0015)
VARS = [("S0", 0.0), ("S1", 0.25), ("S2", 0.5)]
RANDOM_K = 5
SEED_RANDOM = 777
SEED_BLIND = 20261214      # blind-sample selection seed (recorded in etiket/secim.json)
SEED_IDS = 99173
SEED_REVIEW = 4242
N_BLIND = 300
PRE_PAD = 25               # 1h bars shown before the drop top
MAX_PRE = 200              # cap on 1h bars in a chart
N4H = 60                   # 4h context bars


def simulate_fib_a():
    trades, rand, charts = [], [], {}
    for sym in E.SYMBOLS:
        rng = np.random.default_rng(SEED_RANDOM + E.SYMBOLS.index(sym))
        fund = E.load_funding(sym)
        d1, d4 = E.load(sym, "1h"), E.load(sym, "4h")
        ok4, extra4 = E.trend4h_ok(d4)
        e200 = pd.Series(d1["c"]).ewm(span=200, adjust=False).mean().values.copy()
        e200[:199] = np.nan
        n = len(d1["h"])
        H = E.MAX_HOLD_DAYS * E.DAY_MS // d1["tf"]
        valid = np.flatnonzero(np.isfinite(d1["atr"]) & (np.arange(n) + H + 1 < n))
        tmask = np.array([E.trend_short(d1, d4, ok4, k, False) for k in valid])
        valid_tr = valid[tmask]
        for sg in E.gen_fib(d1):
            if sg["kind"] != "A" or not (sg["S0"] > sg["E"] > sg["T0"]) or not np.isfinite(sg["atr"]):
                continue
            trend = E.trend_short(d1, d4, ok4, sg["i"], sg["limit"])
            sid = f"{sym}_{int(d1['t'][sg['i']])}"
            for var, b in VARS:
                S = sg["S0"] + b * sg["atr"]
                T = sg["E"] - 3 * (S - sg["E"])
                r = E.simulate(d1, sg, S, T, fund, 1.0)
                if r is None:
                    continue
                xi = int(np.searchsorted(d1["t"], r["exit_time"] - d1["tf"]))
                rec = dict(sid=sid, coin=sym, variant=var, trend=trend, i=sg["i"], E=sg["E"], S=S, T=T,
                           H=sg["H"], L=sg["L"], top_t=sg["top_t"], atr=sg["atr"], exit_i=xi)
                rec.update(r)
                trades.append(rec)
                ds, dt = (S - sg["E"]) / sg["atr"], (sg["E"] - T) / sg["atr"]
                for pool, tag in ((valid, False), (valid_tr, True)):
                    if not len(pool):
                        continue
                    for k in rng.choice(pool, RANDOM_K):
                        e = d1["c"][k]
                        rr = E.simulate(d1, dict(i=int(k), limit=False, E=e, atr=d1["atr"][k]),
                                        e + ds * d1["atr"][k], e - dt * d1["atr"][k], fund, 1.0)
                        if rr is not None:
                            rand.append(dict(sid=sid, variant=var, trend_pool=tag, outcome=rr["outcome"],
                                             R_gross=rr["R_gross"], rr=rr["rr"], stop_pct=rr["stop_pct"],
                                             funding_R=rr["funding_R"]))
        charts[sym] = (d1, d4, e200)
        print(sym, "done", flush=True)
    return pd.DataFrame(trades), pd.DataFrame(rand), charts


# ------------------------------------------------------------------ statistics
def stats_row(g, rnd, fee=FEES[0]):
    net = g.R_gross + g.funding_R - fee / g.stop_pct
    net15 = g.R_gross + g.funding_R - FEES[1] / g.stop_pct
    win = (g.outcome == "target").values
    p0 = 1 / (1 + g.rr.values)
    z = (win.sum() - p0.sum()) / np.sqrt((p0 * (1 - p0)).sum()) if len(g) else np.nan
    o = g.sort_values("entry_time")
    no = (o.R_gross + o.funding_R - fee / o.stop_pct).values
    h = len(no) // 2
    r = dict(n=len(g), win=win.mean() * 100, fair=p0.mean() * 100, z=z, p=2 * stats.norm.sf(abs(z)),
             net=net.mean(), net15=net15.mean(), p_t=stats.ttest_1samp(net, 0).pvalue if len(g) > 2 else np.nan,
             wf1=no[:h].mean() if h else np.nan, wf2=no[h:].mean() if h else np.nan,
             c_target=np.where(g.outcome == "target", g.R_gross, 0).mean(),
             c_stop=np.where(g.outcome == "stop", g.R_gross, 0).mean(),
             c_timeout=np.where(g.outcome == "timeout", g.R_gross, 0).mean(),
             c_fund=g.funding_R.mean(), c_fee=-(fee / g.stop_pct).mean(),
             n_timeout=int((g.outcome == "timeout").sum()))
    if rnd is not None and len(rnd):
        rn = rnd.R_gross + rnd.funding_R - fee / rnd.stop_pct
        r.update(rwin=(rnd.outcome == "target").mean() * 100, rnet=rn.mean())
    return r


def f(x, nd=3):
    return "" if x is None or (isinstance(x, float) and np.isnan(x)) else f"{x:.{nd}f}"


def write_report(tr, rd, n_blind_info):
    L = []
    w = L.append
    w("# Görev 2: Fib A (3R) trend filtresi + kör etiketleme\n")
    w("- **Kör etiketleme sayfası:** https://samiboran.github.io/sweeplab/etiketle.html")
    w("- **İnceleme sayfası (sonuçlar görünür, etiketlemeyi BİTİRMEDEN açma):** https://samiboran.github.io/sweeplab/inceleme.html\n")
    w("Önceki çalışma (`rapor.md`, 81 test) bu klasöre taşındı. Veri: `download_data.py` ile yeniden indirildi ve "
      "`verify_data.py` ile `data/MANIFEST_snapshot.csv`'deki sha256'larla birebir doğrulandı (bkz. `results/verify.log`).\n")
    w("## 1. Trend filtresi tanımı (sonuçtan ÖNCE sabitlendi, `engine.py` sabitleri)\n")
    w("Bir short sinyali \"trend short\" sayılır, ancak sinyal anında (sadece kapanmış mumlarla) HEPSİ doğruysa:")
    w(f"1. Son kapanmış 4h mumun close'u < 4h EMA50 **ve** 4h EMA50 < 4h EMA200")
    w(f"2. 4h EMA50 şimdi < {E.TREND_SLOPE_N} mum önceki 4h EMA50")
    w("3. 1h close < 1h EMA50")
    w(f"4. 4h Kaufman ER({E.TREND_ER_N}) ≥ {E.TREND_ER_MIN} **ve** son {E.TREND_RANGE_N} 4h mumun high−low aralığı ≥ {E.TREND_RANGE_ATR}×ATR(14, 4h)\n")
    w("Fib A mum içinde limitle dolduğu için dolum mumu henüz kapanmamıştır: 1h koşulu dolumdan önceki kapanmış 1h mumdan, "
      "4h koşulları dolum mumunun AÇILIŞINDA kapanmış son 4h mumdan okunur. Rastgele kontrol (filtreli satırlar) yalnızca "
      "aynı filtreden geçen (kapanış anında değerlendirilen) 1h mumlarından seçildi; filtresiz satırların rastgele kontrolü "
      f"tüm geçerli mumlardan. Her işlem için {RANDOM_K} rastgele giriş, aynı ATR-göreli stop ve hedef.\n")

    w("## 2. Fib A, 3R hedef: filtresiz / filtreli / elenen\n")
    w("Kâr ayrıştırması sütunları işlem başına ortalama R katkısıdır ve toplamları net R'yi verir: "
      "`hedef` + `stop` + `zaman aşımı` + `funding` + `komisyon` = net R (%0.10).\n")
    heads = ["stop", "grup", "n", "kazanma%", "adil baz%", "z", "p", "net R %0.10", "net R %0.15", "p(t)", "WF 1/2",
             "rastgele kazanma% / net R", "hedef", "stop", "zaman aşımı (n)", "funding", "komisyon"]
    w("| " + " | ".join(heads) + " |\n|" + "---|" * len(heads))
    rows = []
    for var, _ in VARS:
        g = tr[tr.variant == var]
        r_all = rd[(rd.variant == var) & ~rd.trend_pool]
        r_tr = rd[(rd.variant == var) & rd.trend_pool]
        pass_ids = set(g.sid[g.trend])
        for name, sub, rnd in [("filtresiz (tümü)", g, r_all),
                               ("filtreli (trend short)", g[g.trend], r_tr[r_tr.sid.isin(pass_ids)]),
                               ("elenen", g[~g.trend], r_all[~r_all.sid.isin(pass_ids)])]:
            s = stats_row(sub, rnd)
            s.update(var=var, grp=name)
            rows.append(s)
            w(f"| {var} | {name} | {s['n']} | {f(s['win'],1)} | {f(s['fair'],1)} | {f(s['z'],2)} | {f(s['p'])} | "
              f"{f(s['net'])} | {f(s['net15'])} | {f(s['p_t'])} | {f(s['wf1'])} / {f(s['wf2'])} | "
              f"{f(s.get('rwin'),1)} / {f(s.get('rnet'))} | {f(s['c_target'])} | {f(s['c_stop'])} | "
              f"{f(s['c_timeout'])} ({s['n_timeout']}) | {f(s['c_fund'])} | {f(s['c_fee'])} |")
    R = pd.DataFrame(rows)
    w("")
    w("**Filtre gerçekten kötüleri mi atıyor?** Filtreli ile elenen grubun net R farkı (Welch t-testi, %0.10):\n")
    w("| stop | filtreli net R | elenen net R | fark | p (Welch) |\n|---|---|---|---|---|")
    for var, _ in VARS:
        g = tr[tr.variant == var]
        net = g.R_gross + g.funding_R - FEES[0] / g.stop_pct
        a, b = net[g.trend], net[~g.trend]
        p = stats.ttest_ind(a, b, equal_var=False).pvalue
        w(f"| {var} | {a.mean():.3f} | {b.mean():.3f} | {a.mean()-b.mean():+.3f} | {p:.3f} |")
    n_prev, n_new = 81, 3
    nt = n_prev + n_new
    w("\n## 3. Çoklu karşılaştırma (güncel)\n")
    w(f"Önceki {n_prev} benzersiz test + bu görevde **{n_new}** yeni hipotez testi (filtreli Fib A 3R, S0/S1/S2) = **{nt} test**. "
      f"Bonferroni eşiği: **p < {0.05/nt:.5f}**. \"Elenen\" satırları ve filtreli−elenen farkı teşhis amaçlıdır; "
      f"onlar da sayılırsa {nt+6} test → p < {0.05/(nt+6):.5f}. Etiket analizindeki testler (örtüşme, permütasyon, neden bazlı) ayrıca sayılmalı.\n")

    w("## 4. Kör etiketleme paketi\n")
    w(n_blind_info)
    w("\n## 5. Etiket analizi\n")
    w("<!-- ETIKET_BASLA -->\n_Etiket JSON'u henüz yok. Gelince: `python3 etiket_analiz.py /yol/etiketler.json`._\n<!-- ETIKET_BITIR -->\n")
    oz = os.path.join(E.HERE, "ozet2.md")
    if os.path.exists(oz):
        w(open(oz).read())
    open(os.path.join(E.HERE, "rapor2.md"), "w").write("\n".join(L))
    R.to_csv(os.path.join(E.HERE, "results", "trend_filtre_ozet.csv"), index=False)
    return R


# ------------------------------------------------------------------ chart payloads
def norm(x, E0):
    """basis points relative to entry price; NaN -> None (JSON null)"""
    v = (np.asarray(x, float) / E0 - 1) * 10000
    return [None if not np.isfinite(t) else int(round(t)) for t in v]


def pre_chart(d1, d4, e200_1h, sg):
    i, E0 = sg["i"], sg["E"]
    top_i = int(np.searchsorted(d1["t"], sg["top_t"]))
    a = max(0, top_i - PRE_PAD, i - MAX_PRE)
    sl = slice(a, i)                          # bars a .. i-1 : entry bar NOT shown
    k = int(np.searchsorted(d4["t"] + d4["tf"], d1["t"][i], side="right"))   # 4h bars closed by fill-bar open
    s4 = slice(max(0, k - N4H), k)
    e200_4 = pd.Series(d4["c"]).ewm(span=200, adjust=False).mean().values
    D = sg["H"] - sg["L"]
    lv = {str(x): sg["L"] + x * D for x in (0, 0.382, 0.5, 0.618, 0.886, 1)}
    return dict(
        o=norm(d1["o"][sl], E0), h=norm(d1["h"][sl], E0), l=norm(d1["l"][sl], E0), c=norm(d1["c"][sl], E0),
        e50=norm(d1["ema50"][sl], E0), e200=norm(e200_1h[sl], E0),
        o4=norm(d4["o"][s4], E0), h4=norm(d4["h"][s4], E0), l4=norm(d4["l"][s4], E0), c4=norm(d4["c"][s4], E0),
        e504=norm(d4["ema50"][s4], E0), e2004=norm(e200_4[s4], E0),
        fib={k2: norm([v], E0)[0] for k2, v in lv.items()},
        stop=norm([sg["S"]], E0)[0], tp=norm([sg["T"]], E0)[0])


def post_chart(d1, sg, last_i):
    E0 = sg["E"]
    sl = slice(sg["i"], min(len(d1["h"]), last_i + 11))
    return dict(o=norm(d1["o"][sl], E0), h=norm(d1["h"][sl], E0), l=norm(d1["l"][sl], E0),
                c=norm(d1["c"][sl], E0), e50=norm(d1["ema50"][sl], E0))


def balanced_pick(df, n, rng):
    """Round-robin over coin x year cells so coins and years are spread evenly."""
    cells = {k: list(rng.permutation(g.index.values)) for k, g in df.groupby(["coin", "year"])}
    keys = list(cells.keys())
    out = []
    while len(out) < n and any(cells.values()):
        for k in rng.permutation(len(keys)):
            lst = cells[keys[k]]
            if lst and len(out) < n:
                out.append(lst.pop())
    return df.loc[out]


def build_pages(tr, charts):
    os.makedirs(ETI, exist_ok=True)
    s1 = tr[tr.variant == "S1"].copy()
    s1["year"] = pd.to_datetime(s1.entry_time, unit="ms").dt.year
    rng = np.random.default_rng(SEED_BLIND)
    n_pass = int(s1.trend.sum())
    q_pass = min(n_pass, N_BLIND // 2)
    pick = pd.concat([balanced_pick(s1[s1.trend], q_pass, rng),
                      balanced_pick(s1[~s1.trend], N_BLIND - q_pass, rng)])
    pick = pick.loc[rng.permutation(pick.index.values)]      # random order, not by group/time
    idr = np.random.default_rng(SEED_IDS)
    ids = []
    while len(ids) < len(pick):
        x = idr.bytes(6).hex()
        if x not in ids:
            ids.append(x)
    pick["sinyal_id"] = ids
    items, key = [], []
    for sid_rand, (_, r) in zip(ids, pick.iterrows()):
        d1, d4, e200 = charts[r.coin]
        sg = dict(i=int(r.i), E=r.E, S=r.S, T=r["T"], H=r.H, L=r.L, top_t=r.top_t)
        ch = pre_chart(d1, d4, e200, sg)
        ch["id"] = sid_rand
        items.append(ch)
        allv = tr[tr.sid == r.sid].set_index("variant")
        rec = dict(sinyal_id=sid_rand, sid=r.sid, coin=r.coin,
                   giris_zamani=pd.to_datetime(r.entry_time, unit="ms"), trend=bool(r.trend))
        for v in ("S0", "S1", "S2"):
            if v in allv.index:
                x = allv.loc[v]
                rec[f"{v}_sonuc"] = x.outcome
                rec[f"{v}_R"] = x.R_gross
                rec[f"{v}_net"] = x.R_gross + x.funding_R - FEES[0] / x.stop_pct
        key.append(rec)
    import ozel
    ozel.write_key(pd.DataFrame(key))   # private path, only the hash goes into git (Görev 4)
    json.dump(dict(seed=SEED_BLIND, id_seed=SEED_IDS, n=len(pick), trend_pass=int(pick.trend.sum()),
                   havuz=f"Fib A, 3R, S1; tüm {len(s1)} sinyal ({n_pass} trend filtresinden geçen)",
                   yontem="trend geçen/geçmeyen iki havuzdan (en fazla yarısı geçen), her havuzda coin×yıl hücreleri "
                          "arasında sırayla rastgele seçim; sonra tüm liste rastgele karıştırıldı. sinyal_id = seed'li rastgele 12 hex."),
              open(os.path.join(ETI, "secim.json"), "w"), ensure_ascii=False, indent=1)
    payload = json.dumps(items, separators=(",", ":"))
    tpl = open(os.path.join(E.HERE, "pages", "etiketle_template.html")).read()
    open(os.path.join(ROOT, "etiketle.html"), "w").write(tpl.replace("__DATA__", payload))

    # ---- review page: net-positive Fib A 3R (S0/S1/S2) + same number of random losers
    tr = tr.copy()
    tr["net"] = tr.R_gross + tr.funding_R - FEES[0] / tr.stop_pct
    by = tr.groupby("sid")
    pos_ids = by.net.max()[lambda s: s > 0].index
    loser_pool = by.net.max()[lambda s: s <= 0].index
    lr = np.random.default_rng(SEED_REVIEW)
    los_ids = lr.choice(np.array(loser_pool), min(len(pos_ids), len(loser_pool)), replace=False)
    rev = []
    for sec, idset in (("pos", pos_ids), ("neg", los_ids)):
        for sid in idset:
            g = tr[tr.sid == sid].set_index("variant")
            r = g.iloc[0]
            d1, d4, e200 = charts[r.coin]
            sg = dict(i=int(r.i), E=r.E, S=g.loc["S1"].S if "S1" in g.index else r.S,
                      T=g.loc["S1"]["T"] if "S1" in g.index else r["T"], H=r.H, L=r.L, top_t=r.top_t)
            pre = pre_chart(d1, d4, e200, sg)
            last = int(g.exit_i.max())
            post = post_chart(d1, sg, last)
            vs = []
            for v in ("S0", "S1", "S2"):
                if v not in g.index:
                    continue
                x = g.loc[v]
                vs.append(dict(v=v, sonuc=x.outcome, R=round(x.R_gross, 3), fund=round(x.funding_R, 3),
                               fee=round(FEES[0] / x.stop_pct, 3), net=round(x.net, 3),
                               stop=norm([x.S], r.E)[0], tp=norm([x["T"]], r.E)[0],
                               exit=int(x.exit_i - r.i), hold=round(x.hold_h, 1)))
            to_pos = any(v["sonuc"] == "timeout" and v["net"] > 0 for v in vs)
            section = "timeout" if (sec == "pos" and to_pos) else ("hedef" if sec == "pos" else "kayip")
            rev.append(dict(sec=section, coin=r.coin, t=str(pd.to_datetime(r.entry_time, unit="ms"))[:16],
                            trend=bool(r.trend), pre=dict(o=pre["o"], h=pre["h"], l=pre["l"], c=pre["c"],
                                                          e50=pre["e50"], e200=pre["e200"], fib=pre["fib"]),
                            post=post, vs=vs))
    order = {"timeout": 0, "hedef": 1, "kayip": 2}
    rev.sort(key=lambda x: (order[x["sec"]], x["t"]))
    tpl = open(os.path.join(E.HERE, "pages", "inceleme_template.html")).read()
    open(os.path.join(ROOT, "inceleme.html"), "w").write(tpl.replace("__DATA__", json.dumps(rev, separators=(",", ":"))))
    cnt = pd.Series([x["sec"] for x in rev]).value_counts().to_dict()
    info = (f"- Havuz: Fib A, 3R, S1 stop; {len(s1)} sinyal, {n_pass} tanesi trend filtresinden geçiyor.\n"
            f"- Seçim: {len(pick)} sinyal ({int(pick.trend.sum())} filtreli, {int((~pick.trend).sum())} filtresiz), "
            f"coin×yıl dengeli, seed `{SEED_BLIND}` (`etiket/secim.json`).\n"
            f"- Coin dağılımı: " + ", ".join(f"{k} {v}" for k, v in pick.coin.value_counts().sort_index().items()) + "\n"
            f"- Yıl dağılımı: " + ", ".join(f"{k} {v}" for k, v in pick.year.value_counts().sort_index().items()) + "\n"
            "- Grafik: dolum mumundan ÖNCEKİ son kapanmış 1h muma kadar (dolum mumu ve sonrası yok), üstte 1h, altta 4h bağlam "
            "(dolum anında kapanmış son 60 mum). Fiyat ekseni girişe göre %, zaman ekseni yok, coin/tarih yok. "
            "Sayfada sonuç, coin, tarih, trend bayrağı yok; cevap anahtarı yalnızca repo dışındaki özel `kor_anahtar.csv`'de (repoda sadece sha256'sı).\n"
            f"- İnceleme sayfası: {cnt.get('timeout',0)} zaman aşımıyla kârda, {cnt.get('hedef',0)} diğer net pozitif, "
            f"{cnt.get('kayip',0)} rastgele kaybeden (seed `{SEED_REVIEW}`). Net pozitif = S0/S1/S2 3R'den en az birinde net R > 0 (%0.10).\n")
    return info, pick


def leak_check(pick, charts):
    """The blind page must not contain outcomes, coins, dates or the entry bar."""
    html = open(os.path.join(ROOT, "etiketle.html")).read()
    data = json.loads(html.split("const DATA = ")[1].split(";\n")[0])
    issues = []
    for s in E.SYMBOLS:
        if s in html.replace("BTC/USDT", ""):     # no coin names at all
            issues.append("coin name " + s)
    for bad in ("target", "timeout", "sonuc", "outcome", "2020-", "2021-", "2022-", "2023-", "2024-", "2025-", "2026-"):
        if bad in html:
            issues.append("token " + bad)
    for item, (_, r) in zip(data, pick.iterrows()):
        d1 = charts[r.coin][0]
        n = len(item["c"])
        if norm([d1["c"][int(r.i) - 1]], r.E)[0] != item["c"][-1]:
            issues.append("last bar is not i-1 for " + item["id"])
        if set(item) - {"o", "h", "l", "c", "e50", "e200", "o4", "h4", "l4", "c4", "e504", "e2004", "fib", "stop", "tp", "id"}:
            issues.append("unexpected field")
        assert n <= MAX_PRE
    return issues


def main():
    os.makedirs(os.path.join(E.HERE, "results"), exist_ok=True)
    tr, rd, charts = simulate_fib_a()
    tr.drop(columns=[]).to_csv(os.path.join(E.HERE, "results", "fibA_3R_trend.csv.gz"), index=False, compression="gzip")
    info, pick = build_pages(tr, charts)
    R = write_report(tr, rd, info)
    issues = leak_check(pick, charts)
    print("leak check:", "OK" if not issues else issues[:10])
    print(R[["var", "grp", "n", "win", "fair", "z", "net", "net15", "p_t", "wf1", "wf2", "rwin", "rnet"]].round(3).to_string())
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
