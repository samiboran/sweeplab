# Görev 4: FVG kuralı düzeltmesi + görsel kural kontrolü

## Düz Türkçe özet

1. **Hata:** Görev 1'de FVG boşluk kuralı ters yazılmıştı. Kod 0.3×ATR'den BÜYÜK/EŞİT boşlukları alıyordu; yazılı kural yalnızca KÜÇÜK olanları istiyor. Hata `engine.py` satır 160'taki `(top - bot) >= FVG_MIN_GAP_ATR * a[i]` ifadesindeydi (sabit satır 29). Artık satır 29 ve 164–165'te `< 0.3×ATR`. Eski kural `gap_rule='ge'` ile hâlâ çalıştırılabiliyor ve Görev 1'in sayılarını birebir veriyor (fark 1e-15, işlem sayıları aynı).
2. **Düzeltilmiş kural ne değiştirdi:** Sinyal sayısı 10654 → 12767. İki küme tamamen ayrık. S0 (1 ATR stop, 3R) isabet %25.6 → %27.7 (adil taban %25). Net, %0.10 komisyonla -0.069R → +0.012R; %0.15 komisyonla yine eksi. Geniş stoplarda (S2–S4, 3R) %0.10 komisyonla +0.05…+0.07R.
3. **Ama bu bir edge değil.** İsabet adil tabanın (%25) üstünde. Aynı stop/hedefle rastgele zamanlarda açılan short'lar da tabanın üstünde (%26.2). Strateji ile rastgele kontrol arasındaki fark gün bazlı düzeltmeyle hiçbir varyantta anlamlı değil: isabet farkı p ≥ 0.09, net R farkı tek yönlü p ≥ 0.058. Aynı gün açılan sinyaller birbirine bağımlı. Bunu hesaba katınca isabet z'si ~7'den ~3.5'e iniyor. Adil tabana karşı isabet testinde 9 yeni testten 2 tanesi Bonferroni'yi geçiyor (p₁ < 0.000224, toplam 223 test). Ancak rastgele kontrol de aynı tabanı geçtiği için bu, kuralın değil, taban varsayımının (yön/oynaklık yapısı) etkisi. Walk-forward: ilk yarı ≈ 0 veya eksi, ikinci yarı artı; tutarlı değil.
4. **Grafik kontrolü (20 rastgele FVG + 10 sınır vakası):** Koddan bağımsız (pandas) yeniden hesaplanan sayısal kontrol 20/20 grafikte 6 maddenin hepsinde kuralla uyumlu. Görsel kontrolde de kodun yazılı kurala uymadığı bir yer bulamadım. Yani düzeltmeden sonra kod–kural çelişkisi yok. Kurala uyan grafiklerin hepsi referans şemaya benzemiyor: genel benzerlik evet 6, kısmen 13, hayır 1. Benzememenin sebebi kod değil, kuralın kendisi. Sinyallerin yüzde 20 kadarında boşluk 0.05×ATR'den küçük, yani gözle görünmüyor; kuralda alt sınır yok. Yüzde 20 kadarında 4h fiyat EMA50'nin altına son 1–3 mum içinde inmiş (tek mumluk 4h koşulu). Bunlar kural değişikliği olur; aşağıda "sonraki test" olarak yazıldı.
5. **Sınır vakaları:** Boşluğu 0.32–0.37×ATR olduğu için reddedilen 5 grafik, kabul edilen 0.25×ATR'lik grafiklerden gözle ayırt edilemiyor. 0.3 eşiği görsel bir ayrım yapmıyor; ama yazılı kural bu, değiştirilmedi. 1h EMA koşulunu kıl payı kaçıran 3 grafiğin üçü de 1h yükseliş trendinde; kural orada doğru eliyor. 4h koşulunu kaçıran 2 grafik karışık.
6. **Fib A kontrolü başlamadı.** Referans ekran görüntülerin gelince başlayacak. 20 Fib A + 10 Fib sınır grafiği sayfada hazır; şimdilik yalnızca sayısal kontrolleri görünüyor.
7. **Kör set anahtarı** (`kor_anahtar.csv`) repodan ve git geçmişinden çıkarıldı. Repoda yalnızca sha256'sı var; `gorev2.py` dosyayı aynı seed'lerle bayt bayt aynı üretiyor (doğrulandı).

## 0. Hata kaydı

| # | ne | nerede | düzeltme | etkisi |
|---|---|---|---|---|
| 1 | FVG boşluk kuralı tersti: ≥0.3×ATR alınıyordu, yazılı kural <0.3×ATR | `engine.py` eski satır 160 `(top - bot) >= FVG_MIN_GAP_ATR * a[i]`, sabit satır 29 `FVG_MIN_GAP_ATR = 0.3` | satır 29 `FVG_GAP_ATR = 0.3`, satır 164–165 `gap_ok = (top - bot) < FVG_GAP_ATR * a[i]` (`gap_rule='lt'` varsayılan; `'ge'` eski hatalı kuralı yeniden üretir) | sinyal kümesi tamamen değişti (10654 → 12767); sonuç tablosu aşağıda |
| 2 | (görüntü, motor değil) kontrol grafiklerinde fiyatlar 1 baz puana yuvarlanıyordu; çok küçük boşluklar grafikte yanlış genişlikte görünüyordu (ör. 0.106×ATR, 0.125 görünüyordu) | `gorev4.py` `norm()` | 0.1 baz puan hassasiyet; grafiğe tam `gap_atr` eklendi | yalnızca çizim; sonuçlar etkilenmedi |

Görsel kontrolde başka kod–kural çelişkisi bulunmadı (bölüm 3).

## 1. Dondurulmuş 1H FVG short: eski (hatalı) ve yeni (doğru) kural yan yana

Kurallar Görev 1 ile aynı, yalnızca boşluk koşulu düzeltildi: ayı FVG = 1. mum low > 3. mum high; boşluk < 0.3×ATR; 3. mum close < 1h EMA50; son kapanmış 4h close < 4h EMA50; giriş boşluk ortasında limit (24 mum geçerli); stop giriş + k×ATR, hedef giriş − 3×ATR ("own") veya 3R.

Sütunlar: isabet % · adil taban % · z (bağımsız varsayım) · z_gün (gün kümeli) · net R/işlem · rastgele kontrolün net R'si · fark (strateji − rastgele) ve tek yönlü p (gün kümeli) · p_gün (net>0, gün kümeli, iki yönlü) · WF ilk/ikinci yarı net R.

### komisyon %0.10 (gidiş-dönüş)

| kural | stop | hedef | n | isabet | taban | z | z_gün | net R | rastgele net | fark | p₁ fark | p_gün | WF 1/2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ESKİ ≥0.3 | S0 1.0xATR | own | 10654 | 25.6 | 25.0 | 1.40 | 0.75 | -0.069 | -0.044 | -0.025 | 0.7520 | 0.0280 | -0.059 / -0.078 |
| **YENİ <0.3** | S0 1.0xATR | own | 12767 | 27.7 | 25.0 | 6.95 | 3.49 | +0.012 | -0.039 | +0.051 | 0.0779 | 0.7038 | -0.020 / +0.044 |
| ESKİ ≥0.3 | S0 1.0xATR | 3R | 10654 | 25.6 | 25.0 | 1.40 | 0.75 | -0.069 | -0.043 | -0.026 | 0.7566 | 0.0280 | -0.059 / -0.078 |
| **YENİ <0.3** | S0 1.0xATR | 3R | 12767 | 27.7 | 25.0 | 6.95 | 3.49 | +0.012 | -0.040 | +0.052 | 0.0747 | 0.7038 | -0.020 / +0.044 |
| ESKİ ≥0.3 | S1 1.25xATR | own | 10654 | 30.0 | 29.4 | 1.24 | 0.63 | -0.054 | -0.028 | -0.026 | 0.7727 | 0.0689 | -0.059 / -0.049 |
| **YENİ <0.3** | S1 1.25xATR | own | 12767 | 32.3 | 29.4 | 7.23 | 3.49 | +0.024 | -0.022 | +0.047 | 0.0809 | 0.3925 | +0.002 / +0.046 |
| ESKİ ≥0.3 | S1 1.25xATR | 3R | 10654 | 25.7 | 25.0 | 1.78 | 0.88 | -0.040 | -0.007 | -0.033 | 0.7956 | 0.2446 | -0.045 / -0.034 |
| **YENİ <0.3** | S1 1.25xATR | 3R | 12767 | 28.0 | 25.0 | 7.83 | 3.64 | +0.047 | -0.008 | +0.055 | 0.0773 | 0.1523 | +0.016 / +0.078 |
| ESKİ ≥0.3 | S2 1.5xATR | own | 10654 | 33.7 | 33.3 | 0.77 | 0.38 | -0.049 | -0.010 | -0.039 | 0.8813 | 0.0775 | -0.061 / -0.037 |
| **YENİ <0.3** | S2 1.5xATR | own | 12767 | 36.6 | 33.3 | 7.95 | 3.74 | +0.039 | -0.011 | +0.049 | 0.0582 | 0.1436 | +0.017 / +0.061 |
| ESKİ ≥0.3 | S2 1.5xATR | 3R | 10654 | 25.7 | 25.0 | 1.67 | 0.79 | -0.023 | +0.015 | -0.038 | 0.8203 | 0.5161 | -0.046 / +0.000 |
| **YENİ <0.3** | S2 1.5xATR | 3R | 12767 | 27.8 | 25.0 | 7.42 | 3.31 | +0.060 | +0.011 | +0.049 | 0.1130 | 0.0780 | +0.022 / +0.099 |
| ESKİ ≥0.3 | S3 2.0xATR | own | 10654 | 40.6 | 40.0 | 1.19 | 0.56 | -0.028 | +0.004 | -0.031 | 0.8547 | 0.2779 | -0.039 / -0.016 |
| **YENİ <0.3** | S3 2.0xATR | own | 12767 | 42.9 | 40.0 | 6.74 | 3.08 | +0.030 | +0.004 | +0.025 | 0.1828 | 0.2060 | +0.002 / +0.058 |
| ESKİ ≥0.3 | S3 2.0xATR | 3R | 10654 | 25.4 | 25.0 | 1.06 | 0.46 | +0.003 | +0.012 | -0.009 | 0.5799 | 0.9446 | -0.012 / +0.017 |
| **YENİ <0.3** | S3 2.0xATR | 3R | 12767 | 26.6 | 25.0 | 4.28 | 1.83 | +0.050 | +0.017 | +0.033 | 0.2167 | 0.1597 | -0.005 / +0.105 |
| ESKİ ≥0.3 | S4 2.5xATR | own | 10654 | 45.7 | 45.5 | 0.43 | 0.20 | -0.025 | +0.008 | -0.034 | 0.8910 | 0.2803 | -0.032 / -0.018 |
| **YENİ <0.3** | S4 2.5xATR | own | 12767 | 48.1 | 45.5 | 6.06 | 2.72 | +0.027 | +0.008 | +0.019 | 0.2308 | 0.2035 | +0.007 / +0.047 |
| ESKİ ≥0.3 | S4 2.5xATR | 3R | 10654 | 24.4 | 25.0 | -1.38 | -0.58 | +0.013 | +0.027 | -0.014 | 0.6158 | 0.7452 | +0.008 / +0.018 |
| **YENİ <0.3** | S4 2.5xATR | 3R | 12767 | 25.9 | 25.0 | 2.27 | 0.95 | +0.069 | +0.028 | +0.041 | 0.1761 | 0.0601 | +0.044 / +0.095 |

### komisyon %0.15 (gidiş-dönüş)

| kural | stop | hedef | n | isabet | taban | z | z_gün | net R | rastgele net | fark | p₁ fark | p_gün | WF 1/2 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| ESKİ ≥0.3 | S0 1.0xATR | own | 10654 | 25.6 | 25.0 | 1.40 | 0.75 | -0.117 | -0.093 | -0.024 | 0.7435 | 0.0002 | -0.102 / -0.131 |
| **YENİ <0.3** | S0 1.0xATR | own | 12767 | 27.7 | 25.0 | 6.95 | 3.49 | -0.038 | -0.088 | +0.050 | 0.0823 | 0.2096 | -0.065 / -0.011 |
| ESKİ ≥0.3 | S0 1.0xATR | 3R | 10654 | 25.6 | 25.0 | 1.40 | 0.75 | -0.117 | -0.092 | -0.024 | 0.7443 | 0.0002 | -0.102 / -0.131 |
| **YENİ <0.3** | S0 1.0xATR | 3R | 12767 | 27.7 | 25.0 | 6.95 | 3.49 | -0.038 | -0.089 | +0.051 | 0.0771 | 0.2096 | -0.065 / -0.011 |
| ESKİ ≥0.3 | S1 1.25xATR | own | 10654 | 30.0 | 29.4 | 1.24 | 0.63 | -0.092 | -0.067 | -0.025 | 0.7636 | 0.0019 | -0.093 / -0.091 |
| **YENİ <0.3** | S1 1.25xATR | own | 12767 | 32.3 | 29.4 | 7.23 | 3.49 | -0.016 | -0.062 | +0.046 | 0.0832 | 0.5785 | -0.033 / +0.002 |
| ESKİ ≥0.3 | S1 1.25xATR | 3R | 10654 | 25.7 | 25.0 | 1.78 | 0.88 | -0.078 | -0.046 | -0.032 | 0.7873 | 0.0219 | -0.079 / -0.077 |
| **YENİ <0.3** | S1 1.25xATR | 3R | 12767 | 28.0 | 25.0 | 7.83 | 3.64 | +0.007 | -0.047 | +0.055 | 0.0791 | 0.8249 | -0.019 / +0.034 |
| ESKİ ≥0.3 | S2 1.5xATR | own | 10654 | 33.7 | 33.3 | 0.77 | 0.38 | -0.081 | -0.043 | -0.038 | 0.8768 | 0.0036 | -0.090 / -0.072 |
| **YENİ <0.3** | S2 1.5xATR | own | 12767 | 36.6 | 33.3 | 7.95 | 3.74 | +0.006 | -0.043 | +0.049 | 0.0604 | 0.8344 | -0.013 / +0.024 |
| ESKİ ≥0.3 | S2 1.5xATR | 3R | 10654 | 25.7 | 25.0 | 1.67 | 0.79 | -0.055 | -0.018 | -0.037 | 0.8150 | 0.1204 | -0.075 / -0.035 |
| **YENİ <0.3** | S2 1.5xATR | 3R | 12767 | 27.8 | 25.0 | 7.42 | 3.31 | +0.027 | -0.021 | +0.049 | 0.1154 | 0.4258 | -0.008 / +0.062 |
| ESKİ ≥0.3 | S3 2.0xATR | own | 10654 | 40.6 | 40.0 | 1.19 | 0.56 | -0.052 | -0.021 | -0.031 | 0.8499 | 0.0424 | -0.060 / -0.043 |
| **YENİ <0.3** | S3 2.0xATR | own | 12767 | 42.9 | 40.0 | 6.74 | 3.08 | +0.005 | -0.020 | +0.025 | 0.1861 | 0.8324 | -0.020 / +0.030 |
| ESKİ ≥0.3 | S3 2.0xATR | 3R | 10654 | 25.4 | 25.0 | 1.06 | 0.46 | -0.021 | -0.013 | -0.008 | 0.5747 | 0.5781 | -0.033 / -0.009 |
| **YENİ <0.3** | S3 2.0xATR | 3R | 12767 | 26.6 | 25.0 | 4.28 | 1.83 | +0.025 | -0.008 | +0.033 | 0.2192 | 0.4779 | -0.027 / +0.078 |
| ESKİ ≥0.3 | S4 2.5xATR | own | 10654 | 45.7 | 45.5 | 0.43 | 0.20 | -0.044 | -0.011 | -0.033 | 0.8878 | 0.0572 | -0.049 / -0.039 |
| **YENİ <0.3** | S4 2.5xATR | own | 12767 | 48.1 | 45.5 | 6.06 | 2.72 | +0.007 | -0.011 | +0.019 | 0.2348 | 0.7305 | -0.010 / +0.025 |
| ESKİ ≥0.3 | S4 2.5xATR | 3R | 10654 | 24.4 | 25.0 | -1.38 | -0.58 | -0.006 | +0.007 | -0.013 | 0.6118 | 0.8762 | -0.010 / -0.003 |
| **YENİ <0.3** | S4 2.5xATR | 3R | 12767 | 25.9 | 25.0 | 2.27 | 0.95 | +0.049 | +0.009 | +0.041 | 0.1775 | 0.1798 | +0.026 / +0.073 |

- S0 "own" hedef = 3×ATR = 3R; S0 3R satırı aynı test (sayılmadı).
- Rastgele kontrol: her sinyal ve varyant için aynı coinde rastgele 3 mum, kapanışta short, aynı ATR katlarıyla stop/hedef (Görev 1 yöntemi).
- Gün bazlı bağımsızlık: ortalamanın standart hatası giriş gününe göre kümelenmiş (cluster-robust). Yeni kuralda 1913 farklı gün, etkin örneklem n_eff ≈ 2261–3472 (n≈12767).
- Eski kural satırları Görev 1 `rapor.md` FVG1h tablosuyla birebir aynı (kontrol: `gorev4.py fvg` çıktısı).

### Çoklu karşılaştırma

Bu görevde **9** yeni strateji testi var: yeni kural, S0–S4 × own/3R, S0 3R = S0 own. Eski kural satırları Görev 1'de zaten sayılmıştı. Önceki toplam 214 (Görev 1: 81, Görev 2: 3, Görev 3: 130). **Yeni toplam 223, Bonferroni eşiği p < 0.000224.** Görev 3'teki gibi tek yönlü (strateji lehine) p kullanıldı.

| stop | hedef | isabet z_gün | p₁ (adil tabana karşı) | Bonferroni | net fark (rastgeleye karşı) p₁ | Bonferroni |
|---|---|---|---|---|---|---|
| S0 1.0xATR | own | 3.49 | 0.0002 | – | 0.0779 | – |
| S1 1.25xATR | own | 3.49 | 0.0002 | – | 0.0809 | – |
| S1 1.25xATR | 3R | 3.64 | 0.0001 | geçer | 0.0773 | – |
| S2 1.5xATR | own | 3.74 | <0.0001 | geçer | 0.0582 | – |
| S2 1.5xATR | 3R | 3.31 | 0.0005 | – | 0.1130 | – |
| S3 2.0xATR | own | 3.08 | 0.0010 | – | 0.1828 | – |
| S3 2.0xATR | 3R | 1.83 | 0.0334 | – | 0.2167 | – |
| S4 2.5xATR | own | 2.72 | 0.0033 | – | 0.2308 | – |
| S4 2.5xATR | 3R | 0.95 | 0.1722 | – | 0.1761 | – |

Adil tabana karşı isabet testinde 2/9 Bonferroni'yi geçiyor; rastgele kontrole karşı net R testinde 0/9. Adil taban 1/(1+RR) komisyonsuz, sürüklenmesiz rastgele yürüyüş varsayımı. Aynı stop/hedefle rastgele short'lar da %24.5–47 aralığında tabandan −0.5 ile +1.8 puan arasında (çoğu üstünde). Bu yüzden asıl karşılaştırma rastgele kontrol, o da anlamlı değil. **Sonuç: edge bulunmadı.** Yeni kuralın eskisinden iyi görünmesi (+0.06…0.08R) rastgele kontrolden ayırt edilemiyor; üstelik iki kural da aynı görev içinde birbirine karşı bakılarak seçilmedi (yeni kural yazılı kural, değiştirilmedi).

## 2. Grafik seti

- Seed 4040. Doğru kuralla tüm FVG sinyallerinden 20 rastgele; tüm Fib A (short) sinyallerinden 20 rastgele. Kör etiketleme setindeki 300 sinyal Fib havuzundan çıkarıldı (anahtar repo dışından okunuyor).
- Sınır vakaları (reddedilmiş, TEK koşulu kıl payı kaçıran): FVG 10 tane (boşluk 0.30–0.40×ATR: 5; 3. mum 1h EMA50'nin ≤0.1×ATR üstünde: 3; son 4h kapanışı 4h EMA50'nin ≤0.25×ATR(4h) üstünde: 2). Fib 10 tane (gevşetilmiş eşiklerle bulunup tam bir koşulu kaçıranlar, nedene göre dengeli).
- Grafikler giriş mumundan ÖNCEKİ son kapanmış mumda kesiliyor. Sonuç yok; coin ve tarih yok (fiyat girişe göre %, zaman ekseni yok); yalnızca rastgele `sinyal_id`. FVG kutusu (1–2–3 mumları), 1h EMA50, giriş/stop/hedef, 1 ATR cetveli ve küçük 4h bağlam grafiği (4h EMA50) çiziliyor. Fib'de tepe, iğne1, iğne2 ve 0/0.382/0.5/0.618/0.886/1 seviyeleri var.
- coin/zaman eşleşmesi (`gorev4_kimlik.csv`) repoda değil; özel klasörde, repoda yalnızca sha256'sı var (`kontrol/kimlik.sha256`). Sayfadan sonuca ulaşılamasın diye.
- Referans şema: `referans/fvg_short.png` (sentetik mumlar, tüm parçalar etiketli).

## 3. Kontrol listesi: FVG (Claude, görsel)

Önce grafiklere baktım, sonra koddan bağımsız sayısal kontrolle karşılaştırdım (`kontrol/sayisal_kontrol.json`: ham CSV'den pandas ile ATR/EMA, `engine.py` kullanılmadan). Tam tablo `kontrol/claude_kontrol.json` (sinyal_id | madde | uyuyor/uymuyor | not); sayfada her grafiğin altında da var.

### Madde bazında özet (20 rastgele FVG)

| madde | Claude görsel: uyuyor | uymuyor | notlu (uyuyor ama zayıf) | sayısal uyuyor | görsel ≠ sayısal |
|---|---|---|---|---|---|
| 1. 4h bağlam: son kapanmış 4h close < 4h EMA50 | 20 | 0 | 9 | 20 | 0 |
| 2. 1h: 3. mum close < 1h EMA50 | 20 | 0 | 4 | 20 | 0 |
| 3. gerçek boşluk: 1. mum low > 3. mum high | 20 | 0 | 7 | 20 | 0 |
| 4. boşluk < 0.3×ATR | 20 | 0 | 0 | 20 | 0 |
| 5. giriş boşluk ortasında, retest oldu | 20 | 0 | 3 | 20 | 0 |
| 6. stop +1 ATR, hedef −3 ATR | 20 | 0 | 0 | 20 | 0 |
| 7. genel benzerlik | evet 6 · kısmen 13 · hayır 1 | | | – | – |

### Tek tek (20 rastgele FVG)

| sinyal_id | genel | neden |
|---|---|---|
| da7b9015da | kısmen | boşluk görünmeyecek kadar küçük; geri kalanı şemaya uyuyor |
| 56f8e03e85 | kısmen | 1h: önceki ~10 mum EMA50'nin üstündeydi, 3. mum ancak hemen altında kapandı; boşluk çok küçük |
| 0d94df13da | kısmen | giriş, boşluktan 24 mum sonra (limit süresinin son mumu); girişten önceki mum 1h EMA50'nin üstünde kapanmış |
| ccba096357 | evet | 4h EMA50 yatay, 4h fiyat EMA etrafında; diğer her şey şemaya uyuyor |
| 723b16a636 | kısmen | boşluk çok küçük; 4h son kapanış EMA'nın hemen altında, 4h bağlam karışık |
| 6d76fddc9f | kısmen | 4h: pencerenin çoğunda fiyat EMA50 üstünde, son mumlarda yeni altına inmiş |
| fbc8c628de | evet | 4h ve 1h net düşüşte, görünür boşluk, hemen retest |
| 6ada671c6d | hayır | 4h güçlü yükseliş trendinde, son mum EMA'nın hemen altında; boşluk görünmüyor |
| 955cbd39d3 | kısmen | 4h EMA50 dikçe yükseliyor, son 4h kapanışı EMA'nın biraz altında |
| 97175168b9 | kısmen | 4h yükseliş trendinin içinde son mum EMA'nın hemen altında; 1h'de öncesi EMA üstü |
| 07f9d33147 | kısmen | 4h ve 1h düşüşte ama boşluk görünmüyor |
| 2e60c36c7a | evet | 4h net düşüş, 1h EMA altı, görünür boşluk, ertesi mum retest |
| b10e806eb8 | kısmen | 4h EMA50 yükseliyor, fiyat EMA'nın altına yeni inmiş |
| 7a98c7402a | kısmen | boşluk küçük; retest 23 mum sonra geliyor |
| a1ae62ecaf | evet | 4h ve 1h düşüşte, görünür boşluk, 8 mum sonra retest |
| bc7c268d9e | kısmen | retest 20 mum sonra; girişe gelindiğinde fiyat 1h EMA50'ye geri dönmüş |
| a655e3816d | evet | 4h ve 1h net düşüş, görünür boşluk |
| 77eb51c58a | kısmen | 4h yükseliş trendinde, yalnızca son 4h mumu EMA'nın altına sarktı |
| 5d7678a3b1 | evet | 4h EMA yatay ama fiyat altında; 1h düşüş; boşluk görünür |
| cbc49be2ca | kısmen | 4h yükselişten sert düşüşle EMA altına geçmiş; boşluk çok küçük |

### Kod–grafik çelişkileri (hata adayları)

- Görsel ↔ sayısal: 20 grafik × 6 maddede çelişki **0**. Sayısal (bağımsız) ↔ motor: 20/20 uyumlu. ATR oranı kod/bağımsız = 1.0000. Giriş = boşluk ortası, %0.000 sapma.
- Sınır vakalarında da reddetme nedeni hem grafikte hem bağımsız hesapta doğrulandı: 10/10 doğru madde "uymuyor", diğerleri "uyuyor".
- `fvg_scan` (kontrol için yeniden yazılmış tarama) her coinde `engine.gen_fvg` ile birebir aynı sinyalleri veriyor (assert).
- **Düzeltmeden sonra yeni hata bulunmadı.** Görsel uyumsuzlukların hepsi kuralın kendisinden geliyor (aşağıda).

### Kurala uyan ama şemaya benzemeyen durumlar (sinyal kümesinin tamamında, sonuç kullanılmadan)

Doğru kuralla 12859 FVG sinyali:

- Boşluk < 0.05×ATR (gözle görünmez): **%20**; < 0.02×ATR: %7. Boşluk dağılımı (×ATR) %10/25/50/75/90: 0.026 / 0.062 / 0.125 / 0.201 / 0.258. Kuralda alt sınır yok.
- 4h koşulu tek mum: son kapanmış 4h, EMA50'nin altındaki ilk mum: %10; ilk 1–3 mum: %20. Bu grafiklerin çoğunda 4h görünüm yükseliş trendinden yeni dönüş.
- Retest beklemesi: ertesi mum %45; medyan 2 mum; 12 mumdan uzun %8.
- Girişten önceki 1h kapanış EMA50'nin üstünde (oluşumdan sonra EMA'ya geri dönmüş): %3.1.

## 4. Sınır vakaları: kural gereksiz katı mı?

| sinyal_id | reddetme nedeni | Claude genel | not |
|---|---|---|---|
| 546949b9b3 | boşluk 0.363×ATR (kural < 0.3) | evet | görünüş olarak kabul edilen örneklerden ayırt edilemiyor; tek fark boşluk 0.36×ATR |
| d86b31f991 | boşluk 0.373×ATR (kural < 0.3) | evet | 4h ve 1h düşüş, görünür boşluk; yalnızca boşluk 0.37×ATR |
| ae958e5d53 | boşluk 0.337×ATR (kural < 0.3) | kısmen | 1h'de fiyat dipten yeni EMA civarına çıkmış; boşluk 0.34×ATR |
| 027c222647 | boşluk 0.319×ATR (kural < 0.3) | evet | 1h ve 4h uygun, görünür boşluk; yalnızca boşluk 0.32×ATR |
| 8a7cc6466f | boşluk 0.327×ATR (kural < 0.3) | kısmen | 4h EMA civarında yatay; boşluk 0.33×ATR |
| d269c54b18 | 3. mum 1h EMA50'nin 0.080×ATR üstünde kapandı | hayır | 1h yükseliş trendinde (EMA50 yükseliyor, fiyat üstünde); boşluk görünmüyor |
| 814bed031e | 3. mum 1h EMA50'nin 0.097×ATR üstünde kapandı | hayır | 1h yükseliş sonrası ilk düşüş; fiyat EMA50'nin üstünde |
| ef5ff117b6 | 3. mum 1h EMA50'nin 0.058×ATR üstünde kapandı | hayır | 1h fiyat EMA50 üstünde, yükselen EMA |
| 4fd42d1049 | son kapanmış 4h close, 4h EMA50'nin 0.035×ATR(4h) üstünde | kısmen | 4h EMA civarında yatay/yükseliş; 1h düşüşte |
| d1a25a34c9 | son kapanmış 4h close, 4h EMA50'nin 0.143×ATR(4h) üstünde | kısmen | 4h EMA50 düşüyor ama fiyat son mumlarda EMA'nın biraz üstünde; 1h fiyat EMA civarında |

- **Boşluk 0.30–0.40×ATR (5):** 3'ü şemaya tam benziyor, 2'si kısmen. Kabul edilen 0.20–0.26×ATR'lik grafiklerden ayırt edilemiyor. Görsel olarak 0.3 eşiği bir şey ayırmıyor; asıl görsel sorun ÜST sınır değil, alt sınırın olmaması.
- **1h EMA (3):** üçü de 1h yükseliş trendinde. Kural doğru eliyor, gereksiz katı değil.
- **4h EMA (2):** biri 4h yatay (doğru eleme), biri 4h düşen EMA ile fiyatın hemen üstünde (tartışmalı). Kabul edilenlerde de "EMA'nın altına yeni inmiş" 4h görüntüsü çok. Tek mumluk 4h koşulu iki yönde de gürültülü.
- Sonuç: sayılar eşiğin kıl payı dışında kalanların görsel olarak farklı olmadığını gösteriyor (boşluk); bu, eşiğin keyfi olduğunu söyler, gereksiz katı olduğunu değil. Kural değiştirilmedi.

## 5. Fib A

Referans ekran görüntüleri (5–10 adet, ZEN vb.) bekleniyor; gelmeden Fib görsel kontrolü başlatılmadı. 20 Fib A + 10 Fib sınır grafiği `kontrol.html`'de hazır. Claude kararı yerine "referans bekleniyor" yazıyor; yalnızca sayısal kontrol görünüyor. Sayısal kontrol 20/20 Fib A örneğinde tüm maddelerde uyumlu.
Fib sınır vakalarının nedenleri: düşüş 4, iğneler 3, 2. 3.

## 6. Kontrol sayfası

`kontrol.html` (samiboran.github.io/sweeplab/kontrol.html): 60 grafik, önce 30 FVG (20 örnek + 10 sınır, karışık sıra), sonra 30 Fib. Önce sen karar veriyorsun (Uyuyor / Uymuyor + not). "Claude'un kararını göster" yalnızca karar verildikten sonra açılıyor; açınca karar kilitleniyor. Kararlar localStorage'da; "Dışa aktar" `kontrol_kararlar.json` veriyor. Sayfada sonuç, coin, tarih yok. Not: Claude'un kararları teknik olarak sayfa kaynağında duruyor; gizleme bir arayüz düzeni, şifreleme değil.

## 7. Sonraki test (bu görevde ÇALIŞTIRILMADI; kural değişikliği)

- FVG boşluğa alt sınır (ör. ≥0.05×ATR): sinyallerin ~%20'si gözle görünmeyen boşluk. Önceden dondurulmuş eşik + yeni veride.
- 4h bağlam: tek mum yerine Görev 2 trend-short filtresi veya 'son N 4h kapanışı EMA altında / EMA eğimi negatif'.
- Giriş anında 1h koşulu: dolumdan önceki kapanış hâlâ 1h EMA50 altında mı (şu an yalnızca oluşum mumunda bakılıyor; ~%3'ünde değil).
- Limit ömrü 24 mum yerine daha kısa (12) — retest ne kadar geç gelirse şemadan o kadar uzaklaşıyor.
- Boşluk üst sınırı duyarlılığı (0.3 / 0.4 / sınırsız): sınır vakaları görsel olarak aynı; ancak yalnızca dondurulmuş, önceden yazılmış bir ızgarayla ve çoklu test düzeltmesiyle.

## 8. Yeniden üretim

```
python3 gorev4.py fvg       # eski/yeni FVG tablosu → results/gorev4_fvg.csv (+ Görev 1 eşitlik kontrolü)
python3 gorev4.py charts    # referans/fvg_short.png, kontrol/grafikler.json, sayisal_kontrol.json, özel kimlik dosyası, inceleme PNG'leri (/tmp)
python3 gorev4_page.py      # ../kontrol.html, kontrol/claude_kontrol.json (Claude notları: kontrol/claude_fvg_notlar.py)
python3 gorev4_report.py    # bu rapor
```
Kör anahtar ve kimlik dosyası `~/.sweeplab_private/` altında (veya `KOR_ANAHTAR=`). İkisi de deterministik yeniden üretilir; sha256'ları repoda.
