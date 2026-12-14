"""Build rapor.md, PNGs and per-strategy trade CSVs from results/*.csv.gz."""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

import engine as E

RES = os.path.join(E.HERE, "results")
FEES = [0.0010, 0.0015]
LEV = 10
MMR = 0.004            # approx. maintenance margin rate for majors (tier 1)
LIQ_DIST = 1 / LEV - MMR   # isolated 10x short: liq ~ +9.6% above entry
RISK = 0.02
LABELS = os.environ.get("FIB_LABELS")   # path to the scanner's Benziyor/Benzemiyor JSON


def fmt(x, nd=3):
    return "" if pd.isna(x) else f"{x:.{nd}f}"


def ztest(win, rr):
    p0 = 1 / (1 + rr)
    W, mu, var = win.sum(), p0.sum(), (p0 * (1 - p0)).sum()
    z = (W - mu) / np.sqrt(var) if var > 0 else np.nan
    return z, 2 * stats.norm.sf(abs(z)), p0.mean()


def summarize(g, rnd, fee):
    net = g.R_gross + g.funding_R - fee / g.stop_pct
    win = (g.outcome == "target").values
    z, p, fair = ztest(win, g.rr.values)
    tt = stats.ttest_1samp(net, 0.0) if len(net) > 2 else None
    o = g.sort_values("entry_time")
    half = len(o) // 2
    neto = (o.R_gross + o.funding_R - fee / o.stop_pct).values
    stopped = g.outcome == "stop"
    reach = g[g.reach5d]
    out = dict(n=len(g), win=win.mean() * 100, fair=fair * 100, z=z, p=p,
               netR=net.mean(), komR=(fee / g.stop_pct).mean(), totR=net.sum(),
               p_t=tt.pvalue if tt is not None else np.nan,
               wf1=neto[:half].mean() if half else np.nan, wf2=neto[half:].mean() if half else np.nan,
               fundR=g.funding_R.mean(), hold_h=g.hold_h.mean(),
               wasted=(g.wasted[stopped].mean() * 100) if stopped.any() else np.nan,
               mae90_unc=np.nanpercentile(reach.mae_unc_atr, 90) if len(reach) else np.nan)
    if rnd is not None and len(rnd):
        rn = rnd.R_gross + rnd.funding_R - fee / rnd.stop_pct
        out.update(rwin=(rnd.outcome == "target").mean() * 100, rnetR=rn.mean(),
                   rwasted=rnd.wasted[rnd.outcome == "stop"].mean() * 100)
    return out


def equity(g, fee):
    o = g.sort_values("entry_time")
    net = (o.R_gross + o.funding_R - fee / o.stop_pct).clip(lower=-1 / RISK + 1e-9)
    eq = np.cumprod(1 + RISK * net.values)
    peak = np.maximum.accumulate(np.r_[1.0, eq])[1:]
    return pd.to_datetime(o.entry_time.values, unit="ms"), eq, (1 - eq / peak).max() * 100


def load_labels(path):
    """Accepts either a dict {key: label} or a list of objects. A key/object must
    carry a symbol and a time (ms or ISO). Matched to Fib setups by coin and the
    setup (2nd wick) bar time, else the entry bar time, within +-3h."""
    raw = json.load(open(path))
    items = raw.items() if isinstance(raw, dict) else [(None, x) for x in raw]
    rows = []
    for k, v in items:
        obj = v if isinstance(v, dict) else {"label": v}
        txt = json.dumps(obj) + " " + str(k)
        sym = next((s for s in E.SYMBOLS if s in txt.upper()), None)
        t = None
        for key in ("time", "t", "ts", "setup_time", "entry_time", "date", "zaman"):
            if key in obj:
                t = obj[key]
                break
        if t is None and k is not None:
            t = [x for x in str(k).replace("|", "_").split("_") if x.isdigit()]
            t = t[-1] if t else None
        lab = obj.get("label") or obj.get("etiket") or obj.get("tag") or v
        if sym is None or t is None:
            continue
        t = int(t) if str(t).isdigit() else int(pd.Timestamp(t).value // 10**6)
        if t < 10**11:
            t *= 1000
        rows.append((sym, t, str(lab)))
    return pd.DataFrame(rows, columns=["coin", "t", "label"])


def main():
    tr = pd.read_csv(os.path.join(RES, "trades.csv.gz"))
    rd = pd.read_csv(os.path.join(RES, "random.csv.gz"))
    tr["label"] = ""
    if LABELS:
        lab = load_labels(LABELS)
        fib = tr.strategy == "Fib"
        for idx in tr.index[fib]:
            r = tr.loc[idx]
            m = lab[(lab.coin == r.coin) & ((lab.t - r.setup_time).abs() <= 3 * 3_600_000)]
            if not len(m):
                m = lab[(lab.coin == r.coin) & ((lab.t - r.signal_bar_time).abs() <= 3 * 3_600_000)]
            if len(m):
                tr.at[idx, "label"] = m.label.iloc[0]
    sh = tr[tr.side == "short"].copy()
    configs = list(dict.fromkeys(sh.config))
    md = []
    w = md.append

    # ---------------------------------------------------------------- summary
    rows = []
    for (cfg, var, tgt), g in sh.groupby(["config", "variant", "target"], sort=False):
        rg = rd[(rd.config == cfg) & (rd.variant == var) & (rd.target == tgt)]
        for fee in FEES:
            s = summarize(g, rg, fee)
            s.update(config=cfg, variant=var, target=tgt, fee=fee)
            rows.append(s)
    S = pd.DataFrame(rows)
    # unique hypotheses: FVG "S0 own" == "S0 3R" (3*ATR target == 3R at 1*ATR stop)
    dup = (S.config == "FVG1h") & (S.variant.str.startswith("S0")) & (S.target == "3R")
    n_tests = int((~dup & (S.fee == FEES[0])).sum())
    S.to_csv(os.path.join(RES, "summary.csv"), index=False)

    def table(df, cols, heads):
        out = ["| " + " | ".join(heads) + " |", "|" + "---|" * len(heads)]
        for _, r in df.iterrows():
            out.append("| " + " | ".join(c(r) if callable(c) else str(r[c]) for c in cols) + " |")
        return "\n".join(out)

    sumcols = ["config", "variant", "target", lambda r: f"{r.fee*100:.2f}%", lambda r: str(r.n),
               lambda r: fmt(r.win, 1), lambda r: fmt(r.fair, 1), lambda r: fmt(r.z, 2), lambda r: fmt(r.p, 3),
               lambda r: fmt(r.netR), lambda r: fmt(r.komR), lambda r: fmt(r.totR, 0), lambda r: fmt(r.p_t, 3),
               lambda r: f"{fmt(r.wf1)} / {fmt(r.wf2)}", lambda r: f"{fmt(r.rwin,1)} / {fmt(r.rnetR)}",
               lambda r: f"{fmt(r.wasted,1)} ({fmt(r.rwasted,1)})", lambda r: fmt(r.mae90_unc, 2),
               lambda r: fmt(r.fundR), lambda r: fmt(r.hold_h, 1)]
    sumheads = ["strateji", "stop", "hedef", "komisyon", "n", "kazanma%", "adil baz%", "z", "p",
                "net ort. R", "komisyon_R", "toplam R", "p(t, net R)", "WF 1/2 (net R)",
                "rastgele kazanma% / net R", "boşuna stop% (rastgele)", "kazanan MAE p90 (ATR)",
                "funding_R", "ort. tutma (saat)"]

    # ---------------------------------------------------------------- stop diagnostics
    diag = []
    for (cfg, var, tgt), g in sh.groupby(["config", "variant", "target"], sort=False):
        wn = g[g.outcome == "target"]
        ls = g[g.outcome == "stop"]
        reach = g[g.reach5d]
        gap = LIQ_DIST - g.stop_pct
        net = g.R_gross + g.funding_R - FEES[0] / g.stop_pct
        rg = rd[(rd.config == cfg) & (rd.variant == var) & (rd.target == tgt)]
        q = lambda s, p: np.nanpercentile(s, p) if len(s) else np.nan
        diag.append(dict(config=cfg, variant=var, target=tgt, n=len(g),
                         win=(g.outcome == "target").mean() * 100, netR=net.mean(),
                         komR=(FEES[0] / g.stop_pct).mean(), totR=net.sum(),
                         wasted=ls.wasted.mean() * 100 if len(ls) else np.nan,
                         rwasted=rg.wasted[rg.outcome == "stop"].mean() * 100 if len(rg) else np.nan,
                         mae_w=(q(wn.mae_atr, 50), q(wn.mae_atr, 75), q(wn.mae_atr, 90)),
                         mae_wR=(q(wn.mae_R, 50), q(wn.mae_R, 75), q(wn.mae_R, 90)),
                         mae_unc=(q(reach.mae_unc_atr, 50), q(reach.mae_unc_atr, 75), q(reach.mae_unc_atr, 90)),
                         mfe_l=(q(ls.mfe_R, 50), q(ls.mfe_R, 75), q(ls.mfe_R, 90)),
                         stop_atr=q((g.stop - g.entry) / g.atr, 50), stop_pct=q(g.stop_pct, 50) * 100,
                         liqgap=q(gap, 50) * 100, liq_lt1=(gap < 0.01).mean() * 100))
    D = pd.DataFrame(diag)
    t3 = lambda x: " / ".join(fmt(v, 2) for v in x)

    # ---------------------------------------------------------------- write report
    man = pd.read_csv(os.path.join(E.DATA, "MANIFEST.csv"))
    w("# SHORT-only stop mesafesi testi: Fib, Sweep, 1H FVG\n")
    w("_Otomatik üretildi: `python3 download_data.py && python3 audit.py && python3 run.py && python3 report.py`_\n")
    w("## 0. Veri, yöntem ve varsayımlar\n")
    w(f"- **Veri:** Binance USDT-M perpetual klines + funding, `data.binance.vision` aylık arşivlerinden "
      f"(fapi.binance.com bu makineden coğrafi engel verdi; aynı borsa verisinin resmi dökümü). "
      f"Anlık görüntü: listelenmeden **{E.SYMBOLS[0]}..{E.SYMBOLS[-1]} için 2026-11 sonuna kadar**. "
      f"`data/MANIFEST.csv` her dosyanın satır sayısını, ilk/son mumunu ve sha256'sını tutar.")
    rng_ = man[man.file.str.contains("_1h")][["file", "rows", "first", "last"]]
    w("\n" + table(rng_, ["file", lambda r: str(r.rows), "first", "last"], ["dosya", "satır", "ilk", "son"]) + "\n")
    w("- **Nedensellik:** sinyal yalnızca kapanmış mumlardan; pivot/fractal sağ tarafı (w mum) kapandıktan sonra kullanılır; "
      "4h filtre, kapanış zamanı sinyal mumunun kapanışından önce/eşit olan son 4h mumdan okunur. "
      "Kapanışta giriş → simülasyon bir sonraki mumdan başlar. Limit dolum (FVG, Fib A) → dolum mumunda yalnızca stop "
      "tetiklenebilir (mum içi sıra bilinmez), hedef sonraki mumdan itibaren. Aynı mumda stop+hedef → stop. "
      "Stop'ta mum stop'un üstünde açılırsa çıkış açılıştan (gap).")
    w("- **Denetim (`audit.py`):** her strateji/zaman dilimi için 3 coinde 25'er rastgele sinyal, veri sinyal mumunda kesilip, "
      "limit dolum mumunun low/close'u ve henüz kapanmamış 4h mumun close'u bozularak yeniden üretildi; "
      "**hepsi birebir aynı çıktı (0 uyumsuzluk)**. Kasıtlı sızıntı enjekte edilen sürümde (açık 4h mumu okuyan filtre) "
      "25 sinyalden 20'si uyumsuz çıktı → denetim sızıntıyı yakalayabiliyor.")
    w(f"- **Çıkış:** stop, hedef ya da {E.MAX_HOLD_DAYS} gün sonra kapanıştan zaman aşımı (zaman aşımı kazanç sayılmaz, R'si net R'ye girer). "
      "Her sinyal bağımsız işlem sayılır (aynı coinde üst üste binen işlemler serbest).")
    w("- **Maliyet:** net R = brüt R + funding_R − komisyon/stop%. Funding gerçek Binance geçmişinden "
      "(short pozitif oranda alır). `komisyon_R` = komisyon/stop% ortalaması.")
    w(f"- **Rastgele kontrol:** her işlem için aynı coin ve zaman diliminde rastgele {3} mum, kapanışta short, aynı ATR-göreli stop ve hedef.")
    w("- **Anlamlılık:** z = (kazanç − Σ 1/(1+RR_i)) / √Σ p_i(1−p_i), iki yönlü p. Zaman aşımı = kazanmadı. "
      "z komisyondan bağımsızdır (brüt isabet testi); net R için ayrıca t-testi p'si verildi.")
    w("- **Walk-forward:** işlemler giriş zamanına göre sıralanıp iki eşit yarıya bölündü; her yarının net ort. R'si.")
    w(f"- **Likidasyon:** 10x izole short, bakım marjı ≈ %{MMR*100:.1f} → likidasyon girişin ≈ %{LIQ_DIST*100:.1f} üstünde. "
      "Fark = likidasyon% − stop%.")
    w("\n### Stratejiye özel varsayımlar (veriye bakmadan sabitlendi)\n")
    w("`trend-tarayici.html` bu depoda (hiçbir dalda) yok; Fib senin yazılı tanımından kodlandı. Belirsiz noktalar:")
    w(f"- **Fib:** 1h; pivotlar w={E.FIB_W}. 2. iğne = pivot low; 1. iğne = ondan {E.FIB_GAP_MIN}–{E.FIB_GAP_MAX} mum önceki pivot low, "
      f"low'u KESİN daha yüksek, aradaki mumlar 1.'nin altına inmiyor, aradaki tepki ≥ {E.FIB_REBOUND_ATR}×ATR. "
      f"Düşüş tepesi = 1. iğneden önceki en yakın pivot high (≤ {E.FIB_MAX_DROP_BARS} mum önce); tepe→süpürülen dip ≥ {E.FIB_MIN_DROP_ATR}×ATR (\"sert\"). "
      f"Kurulum 2. iğne pivotu onaylandığında (w mum sonra) silahlanır, {E.FIB_EXPIRY} mum geçerli; yeni dip ya da 1.0 aşılırsa iptal. "
      "Her giriş tipi kurulum başına en fazla 1 kez.")
    w("  - **A:** 0.5'te limit short (fiyat zaten üstündeyse açılıştan dolar). Dolum anında tepki tepesi bilinmediği için **S0 = 0.886 seviyesi** (varsayım).")
    w("  - **B:** 0.5–1.0 arasında onaylanmış bir tepki pivot high'ının üstüne iğne atıp altında kapanan mum; S0 = o mumun high'ı.")
    w("  - **C:** bölgeye (≥0.5) dokunduktan sonra 0.382 altında 1h kapanış, sonra high ≥ 0.382 ve kırmızı kapanış; S0 = tepki tepesi (2. iğneden girişe kadar en yüksek high).")
    w("  - Hedef (kendi) = süpürülen dip (2. iğnenin low'u).")
    w("  - **★ (nedensel):** girişe kadar, bir tepki pivot high'ı iğneyle süpürülüp altında kapanmış mı. B tanımı gereği hep ★. "
      "Tarayıcıdaki ★ büyük olasılıkla grafiğe sonradan bakılarak konuyor; burada yalnızca giriş anında bilinen hali kullanıldı.")
    w(f"- **Sweep:** fractal w={E.SWEEP_W} (sol katı büyük, sağ ≥); seviye ancak sağ 5 mum kapanınca aktif; bir mum seviyeyi aşınca seviye tüketilir "
      f"(aşan mumlardan en yüksek seviyenin altında kapanış + üst iğne > %{E.SWEEP_WICK_BODY*100:.0f}×gövde → sinyal). Stop = iğne tepesi, hedef 2R.")
    w(f"- **FVG1h:** ayı FVG = low[i-2] > high[i]. \"gap < 0.3×ATR\" **0.3×ATR'den küçük boşluklar elenir** diye yorumlandı (varsayım). "
      f"Bias: kapanış < 1h EMA50 ve son kapanmış 4h close < 4h EMA50. Giriş: boşluk ortasında limit, {E.FVG_EXPIRY} mum geçerli (varsayım). "
      "Stop/hedef ATR'si boşluğun oluştuğu mumun ATR'si. S0 = 1×ATR, hedef 3×ATR (S0'da kendi hedef = 3R, aynı test). "
      f"Kalite: dolum mumundan önceki {E.FVG_LOOKBACK} mumun aralığında girişin konumu (1 = tepe).")
    w(f"\n**Çoklu karşılaştırma:** {n_tests} benzersiz short testi (strateji×giriş×stop×hedef; FVG S0 3R = S0 kendi hedef sayılmadı) "
      f"× 2 komisyon senaryosu. z komisyondan bağımsız olduğu için isabet testi sayısı {n_tests}. "
      f"Bonferroni eşiği: p < {0.05/n_tests:.5f}. Rastgele beklenen: %5 eşiğinde ~{n_tests*0.05:.1f} yanlış pozitif.\n")

    w("## 1. Özet tablo (SHORT)\n")
    w("Sütun notları: `WF 1/2` = kronolojik ilk/ikinci yarı net ort. R. `boşuna stop%` = stoplananlardan, stop olmasaydı 5 gün içinde "
      "o varyantın hedefine ulaşanların oranı; parantezde aynı ölçü rastgele girişlerde. `kazanan MAE p90` = stop yok sayıldığında "
      "5 gün içinde hedefe ulaşan sinyallerin, hedefe kadar en fazla ters gidişinin %90'lık dilimi (ATR) → bu sinyallerin %90'ını "
      "içeride tutmak için gereken stop mesafesi.\n")
    for cfg in configs:
        w(f"### {cfg}\n")
        w(table(S[S.config == cfg], sumcols, sumheads) + "\n")

    # star split
    w("### Fib ★ ayrımı (komisyon %0.10)\n")
    rows = []
    fibsh = sh[sh.strategy == "Fib"]
    for (cfg, var, tgt, st), g in fibsh.groupby(["config", "variant", "target", "star"], sort=False):
        s = summarize(g, None, FEES[0])
        s.update(config=f"{cfg} {'★' if st else 'yok'}", variant=var, target=tgt, fee=FEES[0])
        rows.append(s)
    st = pd.DataFrame(rows).sort_values(["config", "target", "variant"])
    w(table(st, sumcols[:14] + [lambda r: fmt(r.wasted, 1)], sumheads[:14] + ["boşuna stop%"]) + "\n")

    # labels
    w("### Fib etiketli alt küme (Benziyor / Benzemiyor)\n")
    if not LABELS:
        w("**Bekliyor:** tarayıcıdan dışa aktarılan etiket JSON'u bu çalıştırmada yoktu. Dosya verildiğinde "
          "`FIB_LABELS=/yol/etiketler.json python3 report.py` bu bölümü doldurur (eşleme: coin + 2. iğne zamanı ±3 saat, "
          "yoksa giriş mumu zamanı ±3 saat). Permütasyon testi kodu hazır.\n")
    else:
        w("> **Uyarı:** etiketleme sırasında grafikte sonrası (sonuç) görünüyorsa \"Benziyor\" grubu seçim yanlılığı taşır; "
          "aşağıdaki fark gerçek bir öngörü gücü kanıtı değildir.\n")
        rows = []
        lab_tr = fibsh[fibsh.variant == "S0"]
        for (cfg, tgt), g in lab_tr.groupby(["config", "target"]):
            for name, sub in [("tümü", g), ("Benziyor", g[g.label.str.contains("Benziyor", na=False)]),
                              ("Benzemiyor", g[g.label.str.contains("Benzemiyor", na=False)])]:
                if len(sub) < 2:
                    continue
                s = summarize(sub, None, FEES[0])
                s.update(config=f"{cfg} {name}", variant="S0", target=tgt, fee=FEES[0])
                rows.append(s)
            a = g[g.label.str.contains("Benziyor", na=False)]
            b = g[g.label.str.contains("Benzemiyor", na=False)]
            if len(a) > 1 and len(b) > 1:
                x = (g.R_gross + g.funding_R - FEES[0] / g.stop_pct)
                m = g.label.str.contains("Benziyor", na=False) | g.label.str.contains("Benzemiyor", na=False)
                xv, lv = x[m].values, g.label[m].str.contains("Benziyor").values
                obs = xv[lv].mean() - xv[~lv].mean()
                rr = np.random.default_rng(0)
                perm = np.array([(lambda p: xv[p].mean() - xv[~p].mean())(rr.permutation(lv)) for _ in range(10000)])
                w(f"- {cfg} S0 {tgt}: Benziyor−Benzemiyor net R farkı = {obs:.3f}, permütasyon p = "
                  f"{(np.abs(perm) >= abs(obs)).mean():.4f} (10.000 karıştırma, n={len(a)}/{len(b)})")
        if rows:
            w("\n" + table(pd.DataFrame(rows), sumcols[:14], sumheads[:14]) + "\n")
        w(f"\nEşleşen etiketli işlem: {(fibsh.label != '').sum()} / {len(fibsh)}\n")

    # FVG quality
    w("### FVG1h kalite metriği (LOOKBACK=8, filtre değil, sadece log)\n")
    fv = sh[sh.config == "FVG1h"]
    out = []
    for (var, tgt), g in fv.groupby(["variant", "target"], sort=False):
        net = g.R_gross + g.funding_R - FEES[0] / g.stop_pct
        ok = g.quality.notna()
        r, p = stats.pearsonr(g.quality[ok], net[ok])
        rs, ps = stats.spearmanr(g.quality[ok], net[ok])
        out.append(f"| {var} | {tgt} | {ok.sum()} | {r:.3f} | {p:.3f} | {rs:.3f} | {ps:.3f} |")
    w("| stop | hedef | n | Pearson r (kalite, net R) | p | Spearman ρ | p |\n|---|---|---|---|---|---|---|\n" + "\n".join(out) + "\n")

    # ---------------------------------------------------------------- stop diagnostics
    w("## 2. Stop teşhisi (komisyon %0.10)\n")
    w("MAE/MFE üçlüleri medyan / p75 / p90. `kazanan MAE` = gerçekten hedefe ulaşan işlemler (stop içinde kaldıkları için stop ile sınırlı). "
      "`hedefe ulaşan MAE (stopsuz)` = stop yok sayıldığında 5 gün içinde hedefe değen sinyaller (sınırsız; doğru stop ihtiyacını bu gösterir). "
      "`kaybeden MFE` = stoplananların stop'tan önce lehe gidişi (R). `liq<%1` = stop'u likidasyona %1'den yakın olan işlemlerin oranı (10x).\n")
    dcols = ["config", "variant", "target", lambda r: str(r.n), lambda r: fmt(r.win, 1), lambda r: fmt(r.netR),
             lambda r: fmt(r.komR), lambda r: fmt(r.totR, 0), lambda r: f"{fmt(r.wasted,1)} ({fmt(r.rwasted,1)})",
             lambda r: t3(r.mae_w), lambda r: t3(r.mae_wR), lambda r: t3(r.mae_unc), lambda r: t3(r.mfe_l),
             lambda r: fmt(r.stop_atr, 2), lambda r: fmt(r.stop_pct, 2), lambda r: fmt(r.liqgap, 2), lambda r: fmt(r.liq_lt1, 2)]
    dheads = ["strateji", "stop", "hedef", "n", "kazanma%", "net ort. R", "komisyon_R", "toplam R", "boşuna% (rastgele)",
              "kazanan MAE (ATR)", "kazanan MAE (stop=1)", "hedefe ulaşan MAE stopsuz (ATR)", "kaybeden MFE (R)",
              "medyan stop (ATR)", "medyan stop %", "medyan liq farkı %", "liq<%1 %"]
    for cfg in configs:
        w(f"### {cfg}\n")
        w(table(D[D.config == cfg], dcols, dheads) + "\n")

    # ---------------------------------------------------------------- long / both
    w("## 3. Karşılaştırma: long ve iki yön (sadece S0 + kendi hedef, komisyon %0.10)\n")
    rows = []
    for cfg in configs:
        for side, g in [("short", sh[(sh.config == cfg)]),
                        ("long", tr[(tr.side == "long") & (tr.config == cfg)]),
                        ("ikisi", tr[tr.config == cfg])]:
            g = g[g.variant.str.startswith("S0") & (g.target == "own")]
            if len(g) < 2:
                continue
            s = summarize(g, None, FEES[0])
            s.update(config=cfg, variant=side, target="own", fee=FEES[0])
            rows.append(s)
    w(table(pd.DataFrame(rows), sumcols[:14], ["strateji", "yön"] + sumheads[2:14]) + "\n")

    # ---------------------------------------------------------------- per coin
    w("## 4. Coin bazında kırılım (en iyi ve en kötü stop varyantı, komisyon %0.10)\n")
    w("En iyi/en kötü = o stratejinin stop×hedef varyantları arasında net ort. R'si en yüksek/düşük olan (seçim değil, sadece kırılım için). "
      "Hücre: n / kazanma% / net ort. R.\n")
    s10 = S[(S.fee == FEES[0]) & ~dup]
    coin_rows = []
    for cfg in configs:
        sub = s10[s10.config == cfg]
        for tag, r in [("en iyi", sub.loc[sub.netR.idxmax()]), ("en kötü", sub.loc[sub.netR.idxmin()])]:
            g = sh[(sh.config == cfg) & (sh.variant == r.variant) & (sh.target == r.target)]
            cells = []
            for c in E.SYMBOLS:
                x = g[g.coin == c]
                net = x.R_gross + x.funding_R - FEES[0] / x.stop_pct
                cells.append(f"{len(x)} / {((x.outcome=='target').mean()*100) if len(x) else 0:.0f} / {net.mean() if len(x) else np.nan:.2f}")
            coin_rows.append(f"| {cfg} | {tag}: {r.variant} {r.target} | " + " | ".join(cells) + " |")
    w("| strateji | varyant | " + " | ".join(E.SYMBOLS) + " |\n|" + "---|" * (len(E.SYMBOLS) + 2) + "\n" + "\n".join(coin_rows) + "\n")

    # ---------------------------------------------------------------- equity
    w(f"## 5. Bileşik equity (%{RISK*100:.0f} risk/işlem), sadece net ort. R > 0 olan varyantlar\n")
    pos = S[(S.netR > 0) & ~dup]
    if not len(pos):
        w("**Hiçbir short varyantı komisyon sonrası net pozitif değil → equity eğrisi çizilecek varyant yok.** "
          "Karşılaştırma için `equity_curves.png` her stratejinin en az kötü varyantını (komisyon %0.10) gösterir.\n")
        plot = s10.loc[s10.groupby("config").netR.idxmax()]
    else:
        plot = pos
    eqrows = []
    fig, ax = plt.subplots(figsize=(11, 6))
    for _, r in plot.iterrows():
        g = sh[(sh.config == r.config) & (sh.variant == r.variant) & (sh.target == r.target)]
        t, eq, dd = equity(g, r.fee)
        ax.plot(t, eq, lw=1, label=f"{r.config} {r.variant} {r.target} fee {r.fee*100:.2f}%")
        eqrows.append(f"| {r.config} | {r.variant} | {r.target} | {r.fee*100:.2f}% | {r.n} | {eq[-1]:.3g} | {dd:.1f} |")
    ax.set_yscale("log")
    ax.axhline(1, color="k", lw=0.5)
    ax.set_ylabel(f"equity (başlangıç 1, %{RISK*100:.0f} risk, log)")
    ax.set_title("SHORT equity: " + ("net pozitif varyantlar" if len(pos) else "her stratejinin en az kötü varyantı (hiçbiri net pozitif değil)"))
    ax.legend(fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(E.HERE, "equity_curves.png"), dpi=110)
    w("| strateji | stop | hedef | komisyon | n | son equity | max DD % |\n|---|---|---|---|---|---|---|\n" + "\n".join(eqrows))
    w("\nNot: işlemler giriş sırasına göre ardışık bileşiklendi; eşzamanlı açık pozisyonlar yok sayıldı (gerçekte risk üst üste biner).\n")
    w("![equity](equity_curves.png)\n")

    # ---------------------------------------------------------------- MAE histogram
    fig, axs = plt.subplots(3, 4, figsize=(16, 10))
    for ax, cfg in zip(axs.flat, configs):
        g = sh[(sh.config == cfg) & sh.variant.str.startswith("S0") & (sh.target == "own")]
        reach = g[g.reach5d].mae_unc_atr.clip(upper=6)
        ax.hist(reach, bins=60, color="#4a7ab8")
        s0 = np.nanmedian((g.stop - g.entry) / g.atr)
        ax.axvline(s0, color="r", lw=1, label=f"medyan S0 stop {s0:.2f} ATR")
        ax.axvline(np.nanpercentile(reach, 90), color="k", ls="--", lw=1, label="p90")
        ax.set_title(f"{cfg} (n hedefe ulaşan={len(reach)})", fontsize=9)
        ax.legend(fontsize=7)
    for ax in axs.flat[len(configs):]:
        ax.axis("off")
    fig.suptitle("Stopsuz 5 gün içinde kendi hedefine ulaşan short sinyallerin MAE'si (ATR, 6'da kırpıldı)")
    fig.tight_layout()
    fig.savefig(os.path.join(E.HERE, "mae_histogram.png"), dpi=100)
    w("## 6. MAE histogramı\n\n![mae](mae_histogram.png)\n")

    # ---------------------------------------------------------------- trades CSV
    tr["net_R_fee010"] = tr.R_gross + tr.funding_R - 0.0010 / tr.stop_pct
    tr["net_R_fee015"] = tr.R_gross + tr.funding_R - 0.0015 / tr.stop_pct
    tr["entry_time_utc"] = pd.to_datetime(tr.entry_time, unit="ms")
    tr["komisyon_R_010"] = 0.0010 / tr.stop_pct
    cols = ["entry_time_utc", "coin", "strategy", "config", "side", "variant", "target", "entry", "stop", "tp",
            "outcome", "R_gross", "funding_R", "komisyon_R_010", "net_R_fee010", "net_R_fee015", "rr", "stop_pct",
            "hold_h", "mae_atr", "mae_R", "mfe_R", "mae_unc_atr", "reach5d", "wasted", "star", "quality", "label"]
    rename = {"entry_time_utc": "giris_zamani", "strategy": "strateji", "variant": "varyant", "target": "hedef_tipi",
              "entry": "giris", "tp": "hedef", "outcome": "sonuc", "wasted": "bosuna_stop", "label": "etiket"}
    files = []
    for slug, m in [("Fib", tr.strategy == "Fib"), ("FVG1h", tr.strategy == "FVG1h")] + \
            [(f"Sweep_{tf}", tr.config.str.startswith(f"Sweep {tf}")) for tf in ["5m", "15m", "1h"]]:
        f = os.path.join(RES, f"islemler_{slug}.csv.gz")
        tr.loc[m, cols].rename(columns=rename).round(6).to_csv(f, index=False, compression="gzip")
        files.append(os.path.basename(f))
    w("## 7. Dosyalar\n")
    w("- Tüm işlemler (short tüm varyantlar + long karşılaştırma): " + ", ".join(f"`results/{f}`" for f in files))
    w("- Özet sayılar: `results/summary.csv`; rastgele kontrol işlemleri: `results/random.csv.gz`")
    w("- Grafikler: `equity_curves.png`, `mae_histogram.png`\n")

    # ---------------------------------------------------------------- verdict scaffold
    s15 = S[(S.fee == FEES[1]) & ~dup].set_index(["config", "variant", "target"])
    cand = []
    for _, r in s10.iterrows():
        r15 = s15.loc[(r.config, r.variant, r.target)]
        flags = dict(net010=r.netR > 0, net015=r15.netR > 0, sig=r.p_t < 0.05, bonf=r.p_t < 0.05 / n_tests,
                     wf=(r.wf1 > 0) and (r.wf2 > 0), zpos=r.z > 0)
        cand.append(dict(config=r.config, variant=r.variant, target=r.target, **flags, netR=r.netR, netR15=r15.netR,
                         p_t=r.p_t, wf1=r.wf1, wf2=r.wf2, z=r.z, p=r.p))
    C = pd.DataFrame(cand)
    C.to_csv(os.path.join(RES, "verdict_flags.csv"), index=False)
    w("## 8. Karar kriterleri\n")
    w("Bir varyant \"edge\" sayılmak için: net ort. R > 0 (iki komisyonda da), net R t-testi p < 0.05 "
      f"(çoklu karşılaştırmaya göre Bonferroni p < {0.05/n_tests:.5f}), walk-forward her iki yarıda net R > 0.\n")
    w(f"- %0.10'da net pozitif: {int(C.net010.sum())} / {len(C)}; %0.15'te: {int(C.net015.sum())}")
    w(f"- Net pozitif + p<0.05: {int((C.net010 & C.sig).sum())}; + Bonferroni: {int((C.net010 & C.bonf).sum())}")
    w(f"- Net pozitif (iki komisyon) + p<0.05 + WF tutarlı: {int((C.net010 & C.net015 & C.sig & C.wf).sum())}")
    w(f"- Brüt isabet z > 0 ve p < 0.05 olanlar: {int(((C.z > 0) & (C.p < 0.05)).sum())}; z < 0 ve p < 0.05: {int(((C.z < 0) & (C.p < 0.05)).sum())}\n")
    ok = C[C.net010 & C.net015 & C.sig & C.wf]
    if len(ok):
        w(table(ok, ["config", "variant", "target", lambda r: fmt(r.netR), lambda r: fmt(r.netR15), lambda r: fmt(r.p_t, 4),
                     lambda r: f"{fmt(r.wf1)} / {fmt(r.wf2)}"],
                ["strateji", "stop", "hedef", "net R %0.10", "net R %0.15", "p(t)", "WF 1/2"]) + "\n")
    oz = os.path.join(E.HERE, "ozet.md")
    if os.path.exists(oz):
        w(open(oz).read())
    open(os.path.join(E.HERE, "rapor.md"), "w").write("\n".join(md))
    print("rapor.md written;", n_tests, "tests")


if __name__ == "__main__":
    sys.exit(main())
