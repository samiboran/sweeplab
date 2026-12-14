# Görev 2: Fib A (3R) trend filtresi + kör etiketleme

- **Kör etiketleme sayfası:** https://samiboran.github.io/sweeplab/etiketle.html
- **İnceleme sayfası (sonuçlar görünür, etiketlemeyi BİTİRMEDEN açma):** https://samiboran.github.io/sweeplab/inceleme.html

Önceki çalışma (`rapor.md`, 81 test) bu klasöre taşındı. Veri: `download_data.py` ile yeniden indirildi ve `verify_data.py` ile `data/MANIFEST_snapshot.csv`'deki sha256'larla birebir doğrulandı (bkz. `results/verify.log`).

## 1. Trend filtresi tanımı (sonuçtan ÖNCE sabitlendi, `engine.py` sabitleri)

Bir short sinyali "trend short" sayılır, ancak sinyal anında (sadece kapanmış mumlarla) HEPSİ doğruysa:
1. Son kapanmış 4h mumun close'u < 4h EMA50 **ve** 4h EMA50 < 4h EMA200
2. 4h EMA50 şimdi < 10 mum önceki 4h EMA50
3. 1h close < 1h EMA50
4. 4h Kaufman ER(20) ≥ 0.3 **ve** son 20 4h mumun high−low aralığı ≥ 6.0×ATR(14, 4h)

Fib A mum içinde limitle dolduğu için dolum mumu henüz kapanmamıştır: 1h koşulu dolumdan önceki kapanmış 1h mumdan, 4h koşulları dolum mumunun AÇILIŞINDA kapanmış son 4h mumdan okunur. Rastgele kontrol (filtreli satırlar) yalnızca aynı filtreden geçen (kapanış anında değerlendirilen) 1h mumlarından seçildi; filtresiz satırların rastgele kontrolü tüm geçerli mumlardan. Her işlem için 5 rastgele giriş, aynı ATR-göreli stop ve hedef.

## 2. Fib A, 3R hedef: filtresiz / filtreli / elenen

Kâr ayrıştırması sütunları işlem başına ortalama R katkısıdır ve toplamları net R'yi verir: `hedef` + `stop` + `zaman aşımı` + `funding` + `komisyon` = net R (%0.10).

| stop | grup | n | kazanma% | adil baz% | z | p | net R %0.10 | net R %0.15 | p(t) | WF 1/2 | rastgele kazanma% / net R | hedef | stop | zaman aşımı (n) | funding | komisyon |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| S0 | filtresiz (tümü) | 1188 | 26.7 | 25.0 | 1.34 | 0.180 | 0.124 | 0.091 | 0.026 | 0.131 / 0.116 | 24.2 / -0.030 | 0.801 | -0.674 | 0.048 (70) | 0.015 | -0.065 |
| S0 | filtreli (trend short) | 77 | 23.4 | 25.0 | -0.33 | 0.742 | 0.142 | 0.126 | 0.462 | 0.205 / 0.080 | 21.8 / -0.027 | 0.701 | -0.610 | 0.080 (12) | 0.003 | -0.032 |
| S0 | elenen | 1111 | 26.9 | 25.0 | 1.47 | 0.141 | 0.123 | 0.089 | 0.034 | 0.124 / 0.121 | 24.4 / -0.030 | 0.807 | -0.679 | 0.046 (58) | 0.016 | -0.068 |
| S1 | filtresiz (tümü) | 1188 | 25.3 | 25.0 | 0.27 | 0.789 | 0.139 | 0.119 | 0.006 | 0.134 / 0.144 | 22.9 / 0.013 | 0.760 | -0.666 | 0.068 (96) | 0.017 | -0.040 |
| S1 | filtreli (trend short) | 77 | 20.8 | 25.0 | -0.86 | 0.392 | 0.125 | 0.111 | 0.504 | 0.093 / 0.156 | 26.8 / 0.239 | 0.623 | -0.597 | 0.124 (15) | 0.003 | -0.028 |
| S1 | elenen | 1111 | 25.7 | 25.0 | 0.50 | 0.615 | 0.140 | 0.119 | 0.008 | 0.134 / 0.145 | 22.6 / -0.004 | 0.770 | -0.671 | 0.064 (81) | 0.018 | -0.041 |
| S2 | filtresiz (tümü) | 1188 | 23.7 | 25.0 | -1.01 | 0.315 | 0.106 | 0.088 | 0.032 | 0.102 / 0.111 | 21.3 / -0.007 | 0.712 | -0.664 | 0.077 (117) | 0.017 | -0.036 |
| S2 | filtreli (trend short) | 77 | 18.2 | 25.0 | -1.38 | 0.167 | 0.035 | 0.022 | 0.844 | 0.090 / -0.018 | 21.3 / 0.055 | 0.545 | -0.597 | 0.109 (17) | 0.004 | -0.025 |
| S2 | elenen | 1111 | 24.1 | 25.0 | -0.68 | 0.499 | 0.111 | 0.093 | 0.031 | 0.107 / 0.116 | 21.6 / -0.003 | 0.724 | -0.669 | 0.075 (100) | 0.018 | -0.037 |

**Filtre gerçekten kötüleri mi atıyor?** Filtreli ile elenen grubun net R farkı (Welch t-testi, %0.10):

| stop | filtreli net R | elenen net R | fark | p (Welch) |
|---|---|---|---|---|
| S0 | 0.142 | 0.123 | +0.019 | 0.924 |
| S1 | 0.125 | 0.140 | -0.015 | 0.939 |
| S2 | 0.035 | 0.111 | -0.076 | 0.682 |

## 3. Çoklu karşılaştırma (güncel)

Önceki 81 benzersiz test + bu görevde **3** yeni hipotez testi (filtreli Fib A 3R, S0/S1/S2) = **84 test**. Bonferroni eşiği: **p < 0.00060**. "Elenen" satırları ve filtreli−elenen farkı teşhis amaçlıdır; onlar da sayılırsa 90 test → p < 0.00056. Etiket analizindeki testler (örtüşme, permütasyon, neden bazlı) ayrıca sayılmalı.

## 4. Kör etiketleme paketi

- Havuz: Fib A, 3R, S1 stop; 1188 sinyal, 77 tanesi trend filtresinden geçiyor.
- Seçim: 300 sinyal (77 filtreli, 223 filtresiz), coin×yıl dengeli, seed `20261214` (`etiket/secim.json`).
- Coin dağılımı: ADA 31, AVAX 25, BNB 27, BTC 28, DOGE 33, DOT 29, ETH 27, LINK 26, LTC 26, SOL 24, XRP 24
- Yıl dağılımı: 2020 34, 2021 37, 2022 43, 2023 53, 2024 43, 2025 47, 2026 43
- Grafik: dolum mumundan ÖNCEKİ son kapanmış 1h muma kadar (dolum mumu ve sonrası yok), üstte 1h, altta 4h bağlam (dolum anında kapanmış son 60 mum). Fiyat ekseni girişe göre %, zaman ekseni yok, coin/tarih yok. Sayfada sonuç, coin, tarih, trend bayrağı yok; cevap anahtarı yalnızca repo dışındaki özel `kor_anahtar.csv`'de (repoda sadece sha256'sı).
- İnceleme sayfası: 95 zaman aşımıyla kârda, 314 diğer net pozitif, 409 rastgele kaybeden (seed `4242`). Net pozitif = S0/S1/S2 3R'den en az birinde net R > 0 (%0.10).


## 5. Etiket analizi

<!-- ETIKET_BASLA -->
Etiket dosyası: `etiketler.json`; 300 etiket, 300 tanesi cevap anahtarıyla eşleşti. Hedef 300. Sonuç ölçüsü: S1 stop, 3R hedef, net R (%0.10).

> Not: "girerdim" kararları **kör** verildi (grafik dolum mumundan önce kesik, coin/tarih/sonuç gizli). Yine de bu analizdeki her p-değeri ek bir testtir; rapor2'deki toplam test sayısına eklenmeli.

### 1. Örtüşme: kodun sinyallerinin kaçına "girerdim"

| grup | n | girerdim % |
|---|---|---|
| tümü | 300 | 46.7 |
| trend filtreli | 77 | 45.5 |
| filtresiz (geçmeyen) | 223 | 47.1 |

Trend filtresi ile "girerdim" ilişkisi: Fisher exact p = 0.8947

### 2. Girerdim vs Girmezdim (sonuç farkı)

| grup | n | kazanma % (S1) | net R S1 | net R S0 / S2 |
|---|---|---|---|---|
| girerdim | 140 | 20.7 | -0.028 | 0.026 / -0.056 |
| girmezdim | 160 | 20.0 | -0.011 | -0.201 / -0.088 |

Fark (girerdim − girmezdim): net R -0.017 (permütasyon p = 0.9316), kazanma +0.7 puan (p = 0.8897); 10,000 karıştırma.
- trend filtreli: n=77, girerdim 35, fark net R -0.116 (p = 0.7617)
- filtresiz: n=223, girerdim 105, fark net R +0.021 (p = 0.9308)

**İstatistiksel güç** (α=0.05 iki yönlü, güç %80, mevcut n=140/160): yakalanabilecek en küçük fark ≈ **0.53 R** net R'de (işlem başı sd 1.63R) ve **13.0 puan** kazanma oranında. Bundan küçük gerçek farklar bu örneklemle görünmez.

### 3. "Girmezdim" nedenleri

Her neden için o nedenin işaretlendiği işlemlerin sonucu (bir işlem birden çok nedene girebilir). Karşılaştırma: aynı nedenin işaretlenmediği TÜM işlemler.

| neden | n | kazanma % | net R | diğerleri net R | fark | p (perm.) |
|---|---|---|---|---|---|---|
| düşüş zayıf | 0 | | | | | |
| iğneler dağınık | 12 | 16.7 | -0.245 | -0.009 | -0.236 | 0.6348 |
| trend ters/yatay | 17 | 17.6 | -0.071 | -0.016 | -0.055 | 0.8954 |
| sıkışık/konsolidasyon | 7 | 57.1 | 1.674 | -0.059 | +1.733 | 0.0056 |
| tepki fazla derin | 0 | | | | | |
| tepki yetersiz | 10 | 20.0 | -0.221 | -0.012 | -0.209 | 0.6938 |
| stop çok yakın | 0 | | | | | |
| diğer | 0 | | | | | |

### 4. Gözüm kuralla aynı şeyi mi görüyor? ("trend ters/yatay" ↔ trend filtresi)

```
filtre: trend short    False  True 
göz: trend ters/yatay              
False                    209     74
True                      14      3
```
Uyum (göz "ters/yatay" ⇔ filtre geçmedi): %29.3, Cohen κ = 0.01, Fisher p = 0.5739

### 5. Holdout: nedenlerden kural türetme

Etiketler seed `2027` ile rastgele ikiye bölündü (A=150, B=150). Kural **yalnızca A'da** türetildi: A'da en az 5 kez işaretlenen ve ortalama net R'si A ortalamasının (0.117) altında kalan nedenler → bu nedenlerden biri varsa işlemi atla. Türetilen nedenler: **trend ters/yatay, tepki yetersiz**.

| yarı | kural | n tutulan | net R tutulan | n atılan | net R atılan | fark | p (perm.) |
|---|---|---|---|---|---|---|---|
| A (türetme) | türetilen nedenler | 134 | 0.174 | 16 | -0.364 | +0.538 | 0.2402 |
| A (türetme) | sadece girerdim | 63 | 0.330 | 87 | -0.037 | +0.367 | 0.1858 |
| B (test) | türetilen nedenler | 140 | -0.190 | 10 | 0.347 | -0.537 | 0.2505 |
| B (test) | sadece girerdim | 77 | -0.320 | 73 | 0.020 | -0.341 | 0.1872 |

Geçerli sayılacak olan **B (test)** satırlarıdır; A satırları türetildiği veride ölçüldüğü için iyimserdir.

<!-- ETIKET_BITIR -->

### 5b. Etiket analizi: düz Türkçe özet ve notlar (etiketler 2026-12-14'te geldi)

- **Gözün seçtiği işlemler, seçmediklerinden iyi değil.** "Girerdim" 140 işlem: net −0.028R, kazanma %20.7. "Girmezdim" 160 işlem: net −0.011R, kazanma %20.0. Fark −0.017R, p 0.93. Örneklem ancak ≈0.53R'lik bir farkı yakalayabilir; daha küçük bir gerçek fark görünmez.
- **Göz ile trend filtresi aynı şeye bakmıyor.** Cohen κ 0.01. "Girerdim" oranı filtreden geçen sinyallerde %45.5, geçmeyenlerde %47.1.
- **Nedenler.** "Sıkışık/konsolidasyon" diye elenen 7 işlem aslında iyi sonuçlandı: 4'ü hedefe ulaştı, net +1.67R, p 0.006. Ters yönde, n çok küçük ve Bonferroni eşiğinden (≈0.0001) çok uzak, bu yüzden bulgu değil. Diğer nedenlerde fark yok.
- **Holdout.** A yarısından türetilen kural ("trend ters/yatay" ya da "tepki yetersiz" varsa atla) B yarısında tersine döndü: −0.54R, p 0.25. "Sadece girerdim" de B'de kötü: −0.34R, p 0.19. Nedenlerden kural çıkmıyor.
- **Etiketleme süreci (betimsel, test değil).** 300 etiket yaklaşık 18 dakikada verildi; ortanca süre ilk 100'de 4.0 sn, sonra 2.0 sn ve 1.7 sn. Neden işaretleme oranı ilk 100'de %36, sonraki 200'de neredeyse %0. Bu yüzden nedenler bölümü fiilen ilk ~100 etikete dayanıyor. Hızlı (<2 sn) ve yavaş kararlar arasında anlamlı bir örüntü görmedim.
- **Test sayısı.** Bu bölümde 14 p-değeri var: örtüşme Fisher 1, ana fark 2, filtreli/filtresiz 2, neden 4, göz–kural Fisher 1, holdout 4. Kümülatif sayaç 437 → **451**, Bonferroni p < 0.000111. Hiçbiri eşiği geçmiyor.
- Etiket dosyası `etiket/etiketler.json` adıyla commit'lendi; `ts` alanları kısaltıldı, `sure_ms` korundu. Birleşik dosya `etiket/etiket_birlesik.csv` sonuçları içeriyor (artık kör değil).

## 6. Sonraki testler (çalıştırılmadı)

- Trend filtresi, Fib A'nın yapısıyla çakışıyor. Fib A, tepkinin 0.5'e çıkmasını bekliyor. Bu anda 1h kapanış çoğu zaman 1h EMA50'nin üstüne çıkıyor ve 4h ER bozuluyor. O yüzden sinyallerin yalnızca %6.5'i (77/1188) filtreden geçiyor. Daha gevşek bir trend tanımı (ör. sadece 4h koşulları, 1h koşulu olmadan) ancak **yeni veride** önceden kayıtlı ayrı bir test olarak denenebilir. Bu veride eşik değiştirmek yasak ve yapılmadı.
- Fib A'nın asıl adayı hâlâ filtresiz S1 3R (net +0.139R, p 0.006). Bu, yeni veride (2026-12 sonrası) tek ve önceden kayıtlı bir test olarak izlenmeli.

## 7. Düz Türkçe özet

**Trend filtresi Fib A'yı istatistiksel olarak değiştirdi mi? Hayır.**
- Filtreden yalnızca 77 sinyal geçiyor (1188'in %6.5'i).
- Filtreli grubun net R'si S0/S1/S2 için +0.142 / +0.125 / +0.035. Filtresiz grubunki +0.124 / +0.139 / +0.106. Hiçbir filtreli satır anlamlı değil (p 0.46 / 0.50 / 0.84).
- Filtreli ile elenen gruplar arasında fark yok (fark +0.02 / −0.02 / −0.08R, p 0.92 / 0.94 / 0.68). Yani filtre kötü işlemleri ayıklamıyor; sinyalleri neredeyse rastgele eliyor.
- 77 işlemle yakalanabilecek en küçük etki ≈ 0.57R. Gerçek bir iyileşme olsa bile bu örneklem onu göremez.
- Filtreli kazanma oranı adil bazın altında: %23.4 / %20.8 / %18.2'ye karşı %25.

**Kârın kaynağı.** Bu, önceki raporu düzeltiyor. Filtresiz Fib A S0'da işlem başına katkılar şöyle: hedef +0.80R, stop −0.67R, zaman aşımı +0.05R, funding +0.015R, komisyon −0.065R. Toplam net +0.12R. Sıfır edge'li bir sonuçla (kazanma tam %25) karşılaştırınca brüt fazlalık kabaca eşit üçe bölünüyor:
- biraz fazla hedef isabeti (≈ +0.05R),
- zaman aşımında kârla kapananlar (≈ +0.05R),
- funding (≈ +0.015R).

Önceki rapordaki "kâr çoğunlukla zaman aşımından" ifadesi abartılıydı; doğrusu yarı yarıya. Asıl karşılaştırma, adil baz değil rastgele kontrol olmalı: zaman aşımları adil baz hesabında kayıp sayılıyor ama −1R değiller. Rastgele kontrolde aynı stop ve hedefle net R ≈ −0.03 ile +0.01 arası çıkıyor; Fib A filtresiz S1'de +0.14.

**Hâlâ "sonraki test, yeni veri" mi? Evet.**
- Toplam test sayısı 84 (Bonferroni p < 0.00060). Fib A'nın en iyi satırı bile (p 0.006) bu eşiğin çok uzağında.
- Trend filtresi tabloya bir şey eklemedi.
- Kör etiket sonuçları geldi (bölüm 5b): gözün seçtikleri daha iyi değil (fark −0.017R, p 0.93), nedenlerden türetilen kural holdout yarısında tersine döndü. Kurala dönüştürülecek bir şey çıkmadı.
