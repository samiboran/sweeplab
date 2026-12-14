"""Analyse the blind labels exported from etiketle.html.

usage: python3 etiket_analiz.py etiketler.json
Joins labels to the private answer key (~/.sweeplab_private/kor_anahtar.csv or $KOR_ANAHTAR;
not in git, sha256-checked against etiket/kor_anahtar.sha256),
writes etiket/etiket_analiz.md and fills the label section of rapor2.md.
Works with fewer than 300 labels and reports statistical power for the n it has.
"""
import json
import os
import sys

import numpy as np
import pandas as pd
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
ETI = os.path.join(HERE, "etiket")
REASONS = ["düşüş zayıf", "iğneler dağınık", "trend ters/yatay", "sıkışık/konsolidasyon",
           "tepki fazla derin", "tepki yetersiz", "stop çok yakın", "diğer"]
N_PERM = 10_000
SEED_PERM = 1
SEED_SPLIT = 2027
MIN_REASON_N = 5


def perm_test(x, grp, rng, n=N_PERM):
    x, grp = np.asarray(x, float), np.asarray(grp, bool)
    if grp.sum() < 2 or (~grp).sum() < 2:
        return np.nan, np.nan
    obs = x[grp].mean() - x[~grp].mean()
    cnt = 0
    for _ in range(n):
        p = rng.permutation(grp)
        cnt += abs(x[p].mean() - x[~p].mean()) >= abs(obs) - 1e-12
    return obs, (cnt + 1) / (n + 1)


def mde(sd, n1, n2):
    """minimum detectable difference, two-sided alpha .05, power .80"""
    return 2.80 * sd * np.sqrt(1 / n1 + 1 / n2) if n1 and n2 else np.nan


def grp_line(name, g):
    if not len(g):
        return f"| {name} | 0 | | | |"
    return (f"| {name} | {len(g)} | {(g.S1_sonuc == 'target').mean()*100:.1f} | {g.S1_net.mean():.3f} | "
            f"{g.S0_net.mean():.3f} / {g.S2_net.mean():.3f} |")


def main(path):
    raw = json.load(open(path))
    lab = pd.DataFrame(raw["etiketler"] if isinstance(raw, dict) else raw)
    import ozel
    key = ozel.read_key()
    df = lab.merge(key, on="sinyal_id", how="inner")
    unknown = len(lab) - len(df)
    df["gir"] = df.karar.eq("girerdim")
    df["nedenler"] = df.nedenler.apply(lambda v: v if isinstance(v, list) else [])
    rng = np.random.default_rng(SEED_PERM)
    L = []
    w = L.append
    n = len(df)
    w(f"Etiket dosyası: `{os.path.basename(path)}`; {len(lab)} etiket, {n} tanesi cevap anahtarıyla eşleşti"
      + (f" ({unknown} eşleşmedi!)" if unknown else "") + f". Hedef 300. Sonuç ölçüsü: S1 stop, 3R hedef, net R (%0.10).\n")
    w("> Not: \"girerdim\" kararları **kör** verildi (grafik dolum mumundan önce kesik, coin/tarih/sonuç gizli). "
      "Yine de bu analizdeki her p-değeri ek bir testtir; rapor2'deki toplam test sayısına eklenmeli.\n")

    # 1. overlap
    w("### 1. Örtüşme: kodun sinyallerinin kaçına \"girerdim\"\n")
    w("| grup | n | girerdim % |\n|---|---|---|")
    for name, g in [("tümü", df), ("trend filtreli", df[df.trend]), ("filtresiz (geçmeyen)", df[~df.trend])]:
        w(f"| {name} | {len(g)} | {g.gir.mean()*100 if len(g) else np.nan:.1f} |")
    if df.trend.any() and (~df.trend).any():
        tab = pd.crosstab(df.trend, df.gir)
        if tab.shape == (2, 2):
            w(f"\nTrend filtresi ile \"girerdim\" ilişkisi: Fisher exact p = {stats.fisher_exact(tab.values)[1]:.4f}\n")

    # 2. difference
    w("### 2. Girerdim vs Girmezdim (sonuç farkı)\n")
    w("| grup | n | kazanma % (S1) | net R S1 | net R S0 / S2 |\n|---|---|---|---|---|")
    w(grp_line("girerdim", df[df.gir]))
    w(grp_line("girmezdim", df[~df.gir]))
    d_net, p_net = perm_test(df.S1_net, df.gir, rng)
    d_win, p_win = perm_test(df.S1_sonuc.eq("target"), df.gir, rng)
    w(f"\nFark (girerdim − girmezdim): net R {d_net:+.3f} (permütasyon p = {p_net:.4f}), "
      f"kazanma {d_win*100:+.1f} puan (p = {p_win:.4f}); {N_PERM:,} karıştırma.")
    for name, sub in [("trend filtreli", df[df.trend]), ("filtresiz", df[~df.trend])]:
        dd, pp = perm_test(sub.S1_net, sub.gir, rng)
        w(f"- {name}: n={len(sub)}, girerdim {int(sub.gir.sum())}, fark net R {dd:+.3f} (p = {pp:.4f})")
    n1, n2 = int(df.gir.sum()), int((~df.gir).sum())
    sd = df.S1_net.std()
    pw = (df.S1_sonuc == "target").mean()
    w(f"\n**İstatistiksel güç** (α=0.05 iki yönlü, güç %80, mevcut n={n1}/{n2}): yakalanabilecek en küçük fark ≈ "
      f"**{mde(sd, n1, n2):.2f} R** net R'de (işlem başı sd {sd:.2f}R) ve **{mde(np.sqrt(pw*(1-pw)), n1, n2)*100:.1f} puan** "
      "kazanma oranında. Bundan küçük gerçek farklar bu örneklemle görünmez.\n")

    # 3. reasons
    w("### 3. \"Girmezdim\" nedenleri\n")
    w("Her neden için o nedenin işaretlendiği işlemlerin sonucu (bir işlem birden çok nedene girebilir). "
      "Karşılaştırma: aynı nedenin işaretlenmediği TÜM işlemler.\n")
    w("| neden | n | kazanma % | net R | diğerleri net R | fark | p (perm.) |\n|---|---|---|---|---|---|---|")
    for r in REASONS:
        m = df.nedenler.apply(lambda v: r in v)
        if not m.any():
            w(f"| {r} | 0 | | | | | |")
            continue
        dd, pp = perm_test(df.S1_net, m, rng)
        g = df[m]
        w(f"| {r} | {len(g)} | {(g.S1_sonuc=='target').mean()*100:.1f} | {g.S1_net.mean():.3f} | "
          f"{df[~m].S1_net.mean():.3f} | {dd:+.3f} | {pp:.4f} |")
    notes = df[df["not"].fillna("").str.len() > 0]
    if len(notes):
        w(f"\nNotlu etiket sayısı: {len(notes)} (notlar `etiket/` altındaki birleşik CSV'de).")

    # 4. eye vs rule
    w("\n### 4. Gözüm kuralla aynı şeyi mi görüyor? (\"trend ters/yatay\" ↔ trend filtresi)\n")
    eye = df.nedenler.apply(lambda v: "trend ters/yatay" in v)
    tab = pd.crosstab(eye.rename("göz: trend ters/yatay"), df.trend.rename("filtre: trend short"))
    w("```\n" + tab.to_string() + "\n```")
    if tab.shape == (2, 2):
        a = tab.values
        po = (a[0, 1] + a[1, 0]) / a.sum()     # agreement: eye says bad trend <-> filter fails
        pe = ((a[0].sum() * a[:, 1].sum()) + (a[1].sum() * a[:, 0].sum())) / a.sum() ** 2
        kappa = (po - pe) / (1 - pe) if pe < 1 else np.nan
        w(f"Uyum (göz \"ters/yatay\" ⇔ filtre geçmedi): %{po*100:.1f}, Cohen κ = {kappa:.2f}, "
          f"Fisher p = {stats.fisher_exact(a)[1]:.4f}")

    # 5. holdout
    w("\n### 5. Holdout: nedenlerden kural türetme\n")
    sp = np.random.default_rng(SEED_SPLIT).permutation(len(df))
    A, B = df.iloc[sp[: len(df) // 2]], df.iloc[sp[len(df) // 2:]]
    base = A.S1_net.mean()
    bad = [r for r in REASONS
           if A.nedenler.apply(lambda v: r in v).sum() >= MIN_REASON_N
           and A[A.nedenler.apply(lambda v: r in v)].S1_net.mean() < base]
    w(f"Etiketler seed `{SEED_SPLIT}` ile rastgele ikiye bölündü (A={len(A)}, B={len(B)}). "
      f"Kural **yalnızca A'da** türetildi: A'da en az {MIN_REASON_N} kez işaretlenen ve ortalama net R'si A ortalamasının "
      f"({base:.3f}) altında kalan nedenler → bu nedenlerden biri varsa işlemi atla. "
      f"Türetilen nedenler: **{', '.join(bad) if bad else '(yok)'}**.\n")
    w("| yarı | kural | n tutulan | net R tutulan | n atılan | net R atılan | fark | p (perm.) |\n|---|---|---|---|---|---|---|---|")
    for half_name, H in (("A (türetme)", A), ("B (test)", B)):
        for rule_name, drop in (("türetilen nedenler", H.nedenler.apply(lambda v: any(r in v for r in bad))),
                                ("sadece girerdim", ~H.gir)):
            keep = ~drop
            dd, pp = perm_test(H.S1_net, keep, rng)
            w(f"| {half_name} | {rule_name} | {int(keep.sum())} | {H.S1_net[keep].mean():.3f} | {int(drop.sum())} | "
              f"{H.S1_net[drop].mean() if drop.any() else np.nan:.3f} | {dd:+.3f} | {pp:.4f} |")
    w("\nGeçerli sayılacak olan **B (test)** satırlarıdır; A satırları türetildiği veride ölçüldüğü için iyimserdir.\n")

    df.to_csv(os.path.join(ETI, "etiket_birlesik.csv"), index=False)
    body = "\n".join(L)
    open(os.path.join(ETI, "etiket_analiz.md"), "w").write("## Etiket analizi\n\n" + body + "\n")
    rp = os.path.join(HERE, "rapor2.md")
    s = open(rp).read()
    a, b = s.index("<!-- ETIKET_BASLA -->"), s.index("<!-- ETIKET_BITIR -->")
    open(rp, "w").write(s[:a] + "<!-- ETIKET_BASLA -->\n" + body + "\n" + s[b:])
    print(body)


if __name__ == "__main__":
    main(sys.argv[1])
