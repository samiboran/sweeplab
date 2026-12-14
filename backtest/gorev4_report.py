"""Görev 4 step D: rapor4.md from results/gorev4_fvg.csv, kontrol/*.json and a fresh descriptive scan
of the corrected FVG signal set (no outcomes used in the descriptive part)."""
import json
import os

import numpy as np
import pandas as pd
from scipy import stats

import engine as E
import gorev4 as G

HERE = E.HERE
PRIOR_TESTS = 214          # Görev 1: 81, Görev 2: 3, Görev 3: 130
NEW_TESTS = 9              # corrected-rule FVG: S0..S4 × own/3R, minus S0 3R == S0 own
N_ALL = PRIOR_TESTS + NEW_TESTS
BONF = 0.05 / N_ALL


def fvg_desc():
    rows = []
    for sym in E.SYMBOLS:
        d, d4 = E.load(sym, "1h"), E.load(sym, "4h")
        k4 = np.searchsorted(d4["t"] + d4["tf"], d["t"] + d["tf"], side="right") - 1
        below = d4["c"] < d4["ema50"]
        run = np.zeros(len(below), int)
        for j in range(len(below)):
            run[j] = (run[j - 1] + 1 if j else 1) if below[j] else 0
        for r in G.fvg_scan(d, d4):
            if r["okgap"] and r["ok1"] and r["ok4"]:
                i, k = r["i"], r["k"]
                rows.append(dict(gap=r["gap_atr"], wait=i - k, run4=run[k4[k]], above=d["c"][i - 1] > d["ema50"][i - 1]))
    return pd.DataFrame(rows)


def f(x, n=3):
    return "" if pd.isna(x) else f"{x:.{n}f}"


def pf(p):
    return "<0.0001" if p < 1e-4 else f"{p:.4f}"


def main():
    S = pd.read_csv(os.path.join(HERE, "results", "gorev4_fvg.csv"))
    rows = json.load(open(os.path.join(HERE, "kontrol", "claude_kontrol.json")))
    num = json.load(open(os.path.join(HERE, "kontrol", "sayisal_kontrol.json")))
    C = pd.DataFrame(rows)
    D = fvg_desc()
    L = []
    w = L.append
    lt = S[(S.rule == "lt") & ~((S.variant.str.startswith("S0")) & (S.target == "3R"))]
    lt1 = lt[lt.fee == 0.001]
    n_bonf = int((lt1.p_zday1 < BONF).sum())
    n_bonf_rand = int((lt1.p_dnet1 < BONF).sum())
    w("# Görev 4: FVG kuralı düzeltmesi + görsel kural kontrolü\n")
    w("## Düz Türkçe özet\n")
    s0 = S[(S.rule == "lt") & (S.variant.str.startswith("S0")) & (S.target == "own") & (S.fee == 0.001)].iloc[0]
    s0o = S[(S.rule == "ge") & (S.variant.str.startswith("S0")) & (S.target == "own") & (S.fee == 0.001)].iloc[0]
    w(f"1. **Hata:** Görev 1'de FVG boşluk kuralı ters yazılmıştı. Kod 0.3×ATR'den BÜYÜK/EŞİT boşlukları alıyordu; yazılı kural yalnızca KÜÇÜK olanları istiyor. "
      f"Hata `engine.py` satır 160'taki `(top - bot) >= FVG_MIN_GAP_ATR * a[i]` ifadesindeydi (sabit satır 29). Artık satır 29 ve 164–165'te `< 0.3×ATR`. "
      f"Eski kural `gap_rule='ge'` ile hâlâ çalıştırılabiliyor ve Görev 1'in sayılarını birebir veriyor (fark 1e-15, işlem sayıları aynı).")
    w(f"2. **Düzeltilmiş kural ne değiştirdi:** Sinyal sayısı {int(s0o.n)} → {int(s0.n)}. İki küme tamamen ayrık. "
      f"S0 (1 ATR stop, 3R) isabet %{s0o.win:.1f} → %{s0.win:.1f} (adil taban %25). Net, %0.10 komisyonla {s0o.net:+.3f}R → {s0.net:+.3f}R; %0.15 komisyonla yine eksi. "
      f"Geniş stoplarda (S2–S4, 3R) %0.10 komisyonla +0.05…+0.07R.")
    w(f"3. **Ama bu bir edge değil.** İsabet adil tabanın (%25) üstünde. Aynı stop/hedefle rastgele zamanlarda açılan short'lar da tabanın üstünde (%{s0.rwin:.1f}). "
      f"Strateji ile rastgele kontrol arasındaki fark gün bazlı düzeltmeyle hiçbir varyantta anlamlı değil: isabet farkı p ≥ {lt1.p_dwin.min():.2f}, net R farkı tek yönlü p ≥ {lt1.p_dnet1.min():.3f}. "
      f"Aynı gün açılan sinyaller birbirine bağımlı. Bunu hesaba katınca isabet z'si ~7'den ~3.5'e iniyor. Adil tabana karşı isabet testinde 9 yeni testten {n_bonf} tanesi Bonferroni'yi geçiyor "
      f"(p₁ < {BONF:.6f}, toplam {N_ALL} test). Ancak rastgele kontrol de aynı tabanı geçtiği için bu, kuralın değil, taban varsayımının (yön/oynaklık yapısı) etkisi. "
      f"Walk-forward: ilk yarı ≈ 0 veya eksi, ikinci yarı artı; tutarlı değil.")
    nf = C[C.grup == "FVG örnek"]
    gen = nf[nf.madde.str.startswith("7")].claude.value_counts()
    w(f"4. **Grafik kontrolü (20 rastgele FVG + 10 sınır vakası):** Koddan bağımsız (pandas) yeniden hesaplanan sayısal kontrol 20/20 grafikte 6 maddenin hepsinde kuralla uyumlu. "
      f"Görsel kontrolde de kodun yazılı kurala uymadığı bir yer bulamadım. Yani düzeltmeden sonra kod–kural çelişkisi yok. "
      f"Kurala uyan grafiklerin hepsi referans şemaya benzemiyor: genel benzerlik evet {gen.get('evet',0)}, kısmen {gen.get('kısmen',0)}, hayır {gen.get('hayır',0)}. "
      f"Benzememenin sebebi kod değil, kuralın kendisi. Sinyallerin yüzde {(D.gap<0.05).mean()*100:.0f} kadarında boşluk 0.05×ATR'den küçük, yani gözle görünmüyor; kuralda alt sınır yok. "
      f"Yüzde {(D.run4<=3).mean()*100:.0f} kadarında 4h fiyat EMA50'nin altına son 1–3 mum içinde inmiş (tek mumluk 4h koşulu). Bunlar kural değişikliği olur; aşağıda \"sonraki test\" olarak yazıldı.")
    w("5. **Sınır vakaları:** Boşluğu 0.32–0.37×ATR olduğu için reddedilen 5 grafik, kabul edilen 0.25×ATR'lik grafiklerden gözle ayırt edilemiyor. "
      "0.3 eşiği görsel bir ayrım yapmıyor; ama yazılı kural bu, değiştirilmedi. 1h EMA koşulunu kıl payı kaçıran 3 grafiğin üçü de 1h yükseliş trendinde; kural orada doğru eliyor. "
      "4h koşulunu kaçıran 2 grafik karışık.")
    w("6. **Fib A kontrolü başlamadı.** Referans ekran görüntülerin gelince başlayacak. 20 Fib A + 10 Fib sınır grafiği sayfada hazır; şimdilik yalnızca sayısal kontrolleri görünüyor.")
    w("7. **Kör set anahtarı** (`kor_anahtar.csv`) repodan ve git geçmişinden çıkarıldı. Repoda yalnızca sha256'sı var; `gorev2.py` dosyayı aynı seed'lerle bayt bayt aynı üretiyor (doğrulandı).\n")

    w("## 0. Hata kaydı\n")
    w("| # | ne | nerede | düzeltme | etkisi |\n|---|---|---|---|---|")
    w(f"| 1 | FVG boşluk kuralı tersti: ≥0.3×ATR alınıyordu, yazılı kural <0.3×ATR | `engine.py` eski satır 160 `(top - bot) >= FVG_MIN_GAP_ATR * a[i]`, sabit satır 29 `FVG_MIN_GAP_ATR = 0.3` | satır 29 `FVG_GAP_ATR = 0.3`, satır 164–165 `gap_ok = (top - bot) < FVG_GAP_ATR * a[i]` (`gap_rule='lt'` varsayılan; `'ge'` eski hatalı kuralı yeniden üretir) | sinyal kümesi tamamen değişti ({int(s0o.n)} → {int(s0.n)}); sonuç tablosu aşağıda |")
    w("| 2 | (görüntü, motor değil) kontrol grafiklerinde fiyatlar 1 baz puana yuvarlanıyordu; çok küçük boşluklar grafikte yanlış genişlikte görünüyordu (ör. 0.106×ATR, 0.125 görünüyordu) | `gorev4.py` `norm()` | 0.1 baz puan hassasiyet; grafiğe tam `gap_atr` eklendi | yalnızca çizim; sonuçlar etkilenmedi |")
    w("\nGörsel kontrolde başka kod–kural çelişkisi bulunmadı (bölüm 3).\n")

    w("## 1. Dondurulmuş 1H FVG short: eski (hatalı) ve yeni (doğru) kural yan yana\n")
    w("Kurallar Görev 1 ile aynı, yalnızca boşluk koşulu düzeltildi: ayı FVG = 1. mum low > 3. mum high; boşluk < 0.3×ATR; 3. mum close < 1h EMA50; son kapanmış 4h close < 4h EMA50; "
      "giriş boşluk ortasında limit (24 mum geçerli); stop giriş + k×ATR, hedef giriş − 3×ATR (\"own\") veya 3R.\n")
    w("Sütunlar: isabet % · adil taban % · z (bağımsız varsayım) · z_gün (gün kümeli) · net R/işlem · rastgele kontrolün net R'si · fark (strateji − rastgele) ve tek yönlü p (gün kümeli) · p_gün (net>0, gün kümeli, iki yönlü) · WF ilk/ikinci yarı net R.\n")
    for fee in G.FEES:
        w(f"### komisyon %{fee*100:.2f} (gidiş-dönüş)\n")
        w("| kural | stop | hedef | n | isabet | taban | z | z_gün | net R | rastgele net | fark | p₁ fark | p_gün | WF 1/2 |\n|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
        for var in S.variant.unique():
            for tgt in ("own", "3R"):
                for rule in ("ge", "lt"):
                    r = S[(S.rule == rule) & (S.variant == var) & (S.target == tgt) & (S.fee == fee)]
                    if r.empty:
                        continue
                    r = r.iloc[0]
                    w(f"| {'ESKİ ≥0.3' if rule=='ge' else '**YENİ <0.3**'} | {var} | {tgt} | {int(r.n)} | {r.win:.1f} | {r.fair:.1f} | {r.z:.2f} | {r.z_day:.2f} | {r.net:+.3f} | {r.rnet:+.3f} | {r.d_net:+.3f} | {pf(r.p_dnet1)} | {pf(r.p_day)} | {r.wf1:+.3f} / {r.wf2:+.3f} |")
        w("")
    w("- S0 \"own\" hedef = 3×ATR = 3R; S0 3R satırı aynı test (sayılmadı).")
    w(f"- Rastgele kontrol: her sinyal ve varyant için aynı coinde rastgele {G.RANDOM_K} mum, kapanışta short, aynı ATR katlarıyla stop/hedef (Görev 1 yöntemi).")
    w(f"- Gün bazlı bağımsızlık: ortalamanın standart hatası giriş gününe göre kümelenmiş (cluster-robust). Yeni kuralda {int(S[S.rule=='lt'].days.iloc[0])} farklı gün, etkin örneklem n_eff ≈ {S[(S.rule=='lt')&(S.fee==0.001)].n_eff.min():.0f}–{S[(S.rule=='lt')&(S.fee==0.001)].n_eff.max():.0f} (n≈{int(s0.n)}).")
    w("- Eski kural satırları Görev 1 `rapor.md` FVG1h tablosuyla birebir aynı (kontrol: `gorev4.py fvg` çıktısı).\n")

    w("### Çoklu karşılaştırma\n")
    w(f"Bu görevde **{NEW_TESTS}** yeni strateji testi var: yeni kural, S0–S4 × own/3R, S0 3R = S0 own. Eski kural satırları Görev 1'de zaten sayılmıştı. "
      f"Önceki toplam {PRIOR_TESTS} (Görev 1: 81, Görev 2: 3, Görev 3: 130). **Yeni toplam {N_ALL}, Bonferroni eşiği p < {BONF:.6f}.** Görev 3'teki gibi tek yönlü (strateji lehine) p kullanıldı.\n")
    w("| stop | hedef | isabet z_gün | p₁ (adil tabana karşı) | Bonferroni | net fark (rastgeleye karşı) p₁ | Bonferroni |\n|---|---|---|---|---|---|---|")
    for _, r in lt1.iterrows():
        w(f"| {r.variant} | {r.target} | {r.z_day:.2f} | {pf(r.p_zday1)} | {'geçer' if r.p_zday1 < BONF else '–'} | {pf(r.p_dnet1)} | {'geçer' if r.p_dnet1 < BONF else '–'} |")
    w(f"\nAdil tabana karşı isabet testinde {n_bonf}/9 Bonferroni'yi geçiyor; rastgele kontrole karşı net R testinde {n_bonf_rand}/9. "
      "Adil taban 1/(1+RR) komisyonsuz, sürüklenmesiz rastgele yürüyüş varsayımı. Aynı stop/hedefle rastgele short'lar da %24.5–47 aralığında tabandan −0.5 ile +1.8 puan arasında (çoğu üstünde). "
      "Bu yüzden asıl karşılaştırma rastgele kontrol, o da anlamlı değil. **Sonuç: edge bulunmadı.** Yeni kuralın eskisinden iyi görünmesi (+0.06…0.08R) rastgele kontrolden ayırt edilemiyor; "
      "üstelik iki kural da aynı görev içinde birbirine karşı bakılarak seçilmedi (yeni kural yazılı kural, değiştirilmedi).\n")

    w("## 2. Grafik seti\n")
    w(f"- Seed {G.SEED}. Doğru kuralla tüm FVG sinyallerinden 20 rastgele; tüm Fib A (short) sinyallerinden 20 rastgele. Kör etiketleme setindeki 300 sinyal Fib havuzundan çıkarıldı (anahtar repo dışından okunuyor).")
    w("- Sınır vakaları (reddedilmiş, TEK koşulu kıl payı kaçıran): FVG 10 tane (boşluk 0.30–0.40×ATR: 5; 3. mum 1h EMA50'nin ≤0.1×ATR üstünde: 3; son 4h kapanışı 4h EMA50'nin ≤0.25×ATR(4h) üstünde: 2). "
      "Fib 10 tane (gevşetilmiş eşiklerle bulunup tam bir koşulu kaçıranlar, nedene göre dengeli).")
    w("- Grafikler giriş mumundan ÖNCEKİ son kapanmış mumda kesiliyor. Sonuç yok; coin ve tarih yok (fiyat girişe göre %, zaman ekseni yok); yalnızca rastgele `sinyal_id`. "
      "FVG kutusu (1–2–3 mumları), 1h EMA50, giriş/stop/hedef, 1 ATR cetveli ve küçük 4h bağlam grafiği (4h EMA50) çiziliyor. Fib'de tepe, iğne1, iğne2 ve 0/0.382/0.5/0.618/0.886/1 seviyeleri var.")
    w("- coin/zaman eşleşmesi (`gorev4_kimlik.csv`) repoda değil; özel klasörde, repoda yalnızca sha256'sı var (`kontrol/kimlik.sha256`). Sayfadan sonuca ulaşılamasın diye.")
    w("- Referans şema: `referans/fvg_short.png` (sentetik mumlar, tüm parçalar etiketli).\n")

    w("## 3. Kontrol listesi: FVG (Claude, görsel)\n")
    w("Önce grafiklere baktım, sonra koddan bağımsız sayısal kontrolle karşılaştırdım (`kontrol/sayisal_kontrol.json`: ham CSV'den pandas ile ATR/EMA, `engine.py` kullanılmadan). "
      "Tam tablo `kontrol/claude_kontrol.json` (sinyal_id | madde | uyuyor/uymuyor | not); sayfada her grafiğin altında da var.\n")
    w("### Madde bazında özet (20 rastgele FVG)\n")
    w("| madde | Claude görsel: uyuyor | uymuyor | notlu (uyuyor ama zayıf) | sayısal uyuyor | görsel ≠ sayısal |\n|---|---|---|---|---|---|")
    for m, g in nf.groupby("madde", sort=False):
        if m.startswith("7"):
            continue
        dis = int(((g.claude == "uyuyor") != (g.sayisal == "uyuyor")).sum())
        w(f"| {m} | {(g.claude=='uyuyor').sum()} | {(g.claude=='uymuyor').sum()} | {(g.not_.fillna('')!='').sum()} | {(g.sayisal=='uyuyor').sum()} | {dis} |")
    w(f"| 7. genel benzerlik | evet {gen.get('evet',0)} · kısmen {gen.get('kısmen',0)} · hayır {gen.get('hayır',0)} | | | – | – |")
    w("\n### Tek tek (20 rastgele FVG)\n")
    w("| sinyal_id | genel | neden |\n|---|---|---|")
    for _, r in nf[nf.madde.str.startswith("7")].iterrows():
        w(f"| {r.sinyal_id} | {r.claude} | {r.not_} |")
    w("\n### Kod–grafik çelişkileri (hata adayları)\n")
    w("- Görsel ↔ sayısal: 20 grafik × 6 maddede çelişki **0**. Sayısal (bağımsız) ↔ motor: 20/20 uyumlu. ATR oranı kod/bağımsız = 1.0000. Giriş = boşluk ortası, %0.000 sapma.")
    w("- Sınır vakalarında da reddetme nedeni hem grafikte hem bağımsız hesapta doğrulandı: 10/10 doğru madde \"uymuyor\", diğerleri \"uyuyor\".")
    w("- `fvg_scan` (kontrol için yeniden yazılmış tarama) her coinde `engine.gen_fvg` ile birebir aynı sinyalleri veriyor (assert).")
    w("- **Düzeltmeden sonra yeni hata bulunmadı.** Görsel uyumsuzlukların hepsi kuralın kendisinden geliyor (aşağıda).\n")
    w("### Kurala uyan ama şemaya benzemeyen durumlar (sinyal kümesinin tamamında, sonuç kullanılmadan)\n")
    w(f"Doğru kuralla {len(D)} FVG sinyali:\n")
    w(f"- Boşluk < 0.05×ATR (gözle görünmez): **%{(D.gap<0.05).mean()*100:.0f}**; < 0.02×ATR: %{(D.gap<0.02).mean()*100:.0f}. Boşluk dağılımı (×ATR) %10/25/50/75/90: "
      + " / ".join(f"{q:.3f}" for q in D.gap.quantile([.1, .25, .5, .75, .9])) + ". Kuralda alt sınır yok.")
    w(f"- 4h koşulu tek mum: son kapanmış 4h, EMA50'nin altındaki ilk mum: %{(D.run4==1).mean()*100:.0f}; ilk 1–3 mum: %{(D.run4<=3).mean()*100:.0f}. Bu grafiklerin çoğunda 4h görünüm yükseliş trendinden yeni dönüş.")
    w(f"- Retest beklemesi: ertesi mum %{(D.wait==1).mean()*100:.0f}; medyan {D.wait.median():.0f} mum; 12 mumdan uzun %{(D.wait>12).mean()*100:.0f}.")
    w(f"- Girişten önceki 1h kapanış EMA50'nin üstünde (oluşumdan sonra EMA'ya geri dönmüş): %{D.above.mean()*100:.1f}.\n")

    w("## 4. Sınır vakaları: kural gereksiz katı mı?\n")
    edge = C[(C.grup == "FVG sınır") & C.madde.str.startswith("7")]
    w("| sinyal_id | reddetme nedeni | Claude genel | not |\n|---|---|---|---|")
    for _, r in edge.iterrows():
        w(f"| {r.sinyal_id} | {num[r.sinyal_id]['neden']} | {r.claude} | {r.not_} |")
    w("\n- **Boşluk 0.30–0.40×ATR (5):** 3'ü şemaya tam benziyor, 2'si kısmen. Kabul edilen 0.20–0.26×ATR'lik grafiklerden ayırt edilemiyor. "
      "Görsel olarak 0.3 eşiği bir şey ayırmıyor; asıl görsel sorun ÜST sınır değil, alt sınırın olmaması.")
    w("- **1h EMA (3):** üçü de 1h yükseliş trendinde. Kural doğru eliyor, gereksiz katı değil.")
    w("- **4h EMA (2):** biri 4h yatay (doğru eleme), biri 4h düşen EMA ile fiyatın hemen üstünde (tartışmalı). Kabul edilenlerde de \"EMA'nın altına yeni inmiş\" 4h görüntüsü çok. "
      "Tek mumluk 4h koşulu iki yönde de gürültülü.")
    w("- Sonuç: sayılar eşiğin kıl payı dışında kalanların görsel olarak farklı olmadığını gösteriyor (boşluk); bu, eşiğin keyfi olduğunu söyler, gereksiz katı olduğunu değil. Kural değiştirilmedi.\n")

    w("## 5. Fib A\n")
    w("Referans ekran görüntüleri (5–10 adet, ZEN vb.) bekleniyor; gelmeden Fib görsel kontrolü başlatılmadı. 20 Fib A + 10 Fib sınır grafiği `kontrol.html`'de hazır. "
      "Claude kararı yerine \"referans bekleniyor\" yazıyor; yalnızca sayısal kontrol görünüyor. Sayısal kontrol 20/20 Fib A örneğinde tüm maddelerde uyumlu.")
    fe = pd.Series([v["neden"].split(" ")[0] for v in num.values() if v["grup"] == "Fib sınır"]).value_counts()
    w("Fib sınır vakalarının nedenleri: " + ", ".join(f"{k} {v}" for k, v in fe.items()) + ".\n")

    w("## 6. Kontrol sayfası\n")
    w("`kontrol.html` (samiboran.github.io/sweeplab/kontrol.html): 60 grafik, önce 30 FVG (20 örnek + 10 sınır, karışık sıra), sonra 30 Fib. "
      "Önce sen karar veriyorsun (Uyuyor / Uymuyor + not). \"Claude'un kararını göster\" yalnızca karar verildikten sonra açılıyor; açınca karar kilitleniyor. "
      "Kararlar localStorage'da; \"Dışa aktar\" `kontrol_kararlar.json` veriyor. Sayfada sonuç, coin, tarih yok. "
      "Not: Claude'un kararları teknik olarak sayfa kaynağında duruyor; gizleme bir arayüz düzeni, şifreleme değil.\n")

    w("## 7. Sonraki test (bu görevde ÇALIŞTIRILMADI; kural değişikliği)\n")
    for t in [
        "FVG boşluğa alt sınır (ör. ≥0.05×ATR): sinyallerin ~%20'si gözle görünmeyen boşluk. Önceden dondurulmuş eşik + yeni veride.",
        "4h bağlam: tek mum yerine Görev 2 trend-short filtresi veya 'son N 4h kapanışı EMA altında / EMA eğimi negatif'.",
        "Giriş anında 1h koşulu: dolumdan önceki kapanış hâlâ 1h EMA50 altında mı (şu an yalnızca oluşum mumunda bakılıyor; ~%3'ünde değil).",
        "Limit ömrü 24 mum yerine daha kısa (12) — retest ne kadar geç gelirse şemadan o kadar uzaklaşıyor.",
        "Boşluk üst sınırı duyarlılığı (0.3 / 0.4 / sınırsız): sınır vakaları görsel olarak aynı; ancak yalnızca dondurulmuş, önceden yazılmış bir ızgarayla ve çoklu test düzeltmesiyle.",
    ]:
        w(f"- {t}")
    w("\n## 8. Yeniden üretim\n")
    w("```\npython3 gorev4.py fvg       # eski/yeni FVG tablosu → results/gorev4_fvg.csv (+ Görev 1 eşitlik kontrolü)\n"
      "python3 gorev4.py charts    # referans/fvg_short.png, kontrol/grafikler.json, sayisal_kontrol.json, özel kimlik dosyası, inceleme PNG'leri (/tmp)\n"
      "python3 gorev4_page.py      # ../kontrol.html, kontrol/claude_kontrol.json (Claude notları: kontrol/claude_fvg_notlar.py)\n"
      "python3 gorev4_report.py    # bu rapor\n```")
    w("Kör anahtar ve kimlik dosyası `~/.sweeplab_private/` altında (veya `KOR_ANAHTAR=`). İkisi de deterministik yeniden üretilir; sha256'ları repoda.")
    open(os.path.join(HERE, "rapor4.md"), "w").write("\n".join(L) + "\n")
    print("rapor4.md written;", "bonf hits", n_bonf, n_bonf_rand)


if __name__ == "__main__":
    main()
