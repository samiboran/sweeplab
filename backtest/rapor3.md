# Görev 3: Fib A (3R, S1) kazançları kümeleniyor mu? Zaman, rejim, şekil

_Görselsiz rapor. Küme şekli görselleri şifreli `kumeler_grafik.zip` içinde (şifre raporda yok)._

## Özet (düz Türkçe)

**Sonuç: yapısal benzerlik bulunamadı.** Kazançların zamanda, rejimde ya da grafik şeklinde, ikinci yarıda da tutan ve çoklu test düzeltmesinden sağ çıkan bir düzeni yok.

1. **Kazançlar zamanda rastgeleden fazla kümeleniyor mu? Hayır.**
   - Tüm coinler birlikte sıralanınca kazanç/kayıp dizisi güçlü biçimde kümeleniyor (runs z = −11.1, acf1 = 0.34).
   - Ama aynı anlarda diğer coinlerde açılan kontrol short'ları da birebir aynı kümelenmeyi gösteriyor (z = −11.0, acf1 = 0.35). Bu, aynı saatlerde bütün piyasanın birlikte hareket etmesinden kaynaklanıyor; stratejiye özgü değil.
   - Coin bazında kümelenme yok. Tek istisna BNB'de Ljung–Box p = 0.016; çoklu test düzeltmesinden sonra düşüyor.

2. **Kümeler hangi rejime denk geliyor? İki yarıda farklı rejimlere, yani sabit bir rejim yok.**
   - İkinci yarıda strateji en iyi BTC'nin son 20 günde en çok düştüğü çeyrekte (net +0.51R, kazanma %35) ve en kötü en çok yükseldiği çeyrekte (−0.26R).
   - İlk yarıda bu ilişki yok: aynı düşüş çeyreğinde +0.06R. En iyi sonuç orta-yükseliş çeyreğinde (+0.59R).
   - BTC günlük close < EMA50 < EMA200 tanımıyla düşüş, ilk yarıda en KÖTÜ dönem (−0.22R).

3. **Düşüş döneminde strateji rastgele short'ları ve "short açıp tut"u geçiyor mu? Tutarlı biçimde hayır.**
   - (a) Düşüşte daha çok kazanma yalnızca ikinci yarıda var (+0.51 vs +0.03R, p 0.006). İlk yarıda tersi.
   - (b) Edge sorusu: ikinci yarıda düşüşte strateji, aynı anda diğer coinlerde açılan short'lardan iyi (+0.51 vs +0.14R, p 0.027, tek yönlü 0.013). Ama BH'yi de Bonferroni'yi de geçmiyor. İlk yarıda yok (p 0.31). Aynı coinde sonraki 7 günün rastgele short'larına karşı p 0.061. İkincil düşüş tanımıyla iki yarıda da yok (p 0.99 / 0.14).
   - (c) İkinci yarıda strateji "short açıp 5 gün tut"u geçiyor (−0.33R'ye karşı +0.51R, p 0.002). İlk yarıda geçemiyor (+0.06'ya karşı +0.10R).
   - Ek bulgu: rejim ayrımı olmadan Fib A, aynı anda diğer coinlerde açılan short'lardan iki yarıda da iyi (+0.13 vs −0.02R, p 0.033; +0.14 vs −0.08R, p 0.003). Ama aynı coinde sonraki 7 günde rastgele açılan short'lardan iyi değil (+0.04 / +0.08R, p 0.19 / 0.43). Yani avantaj kurulumun zamanlamasından çok **"az önce sert düşmüş coini short'lamak"**tan geliyor gibi.
   - Not: aynı andaki 10 kontrol birbiriyle ilişkili olduğu için bu karşılaştırmadaki p iyimser.

4. **Bağımsızlık düzeltmesinden sonra Fib A hâlâ anlamlı mı? Hayır.**
   - 1188 işlem 660 ayrı güne düşüyor. 268 günde birden fazla sinyal var; bu günler 796 işlemi kapsıyor.
   - Gün kümeli standart hatayla p 0.006'dan **0.043**'e çıkıyor (etkin n ≈ 653). Hafta kümeli p **0.075** (etkin n ≈ 506).
   - Toplam 214 testte Bonferroni eşiği p < 0.000234; çok uzak. Trend filtreli havuz zaten anlamsız (p 0.57).

5. **İkinci yarıda da tutan bir şekil kümesi var mı? Hayır.**
   - Altı kümelemenin (k-means ve DTW, k = 4/6/8) hiçbirinde ilk yarıda seçilen "iyi küme" şansla açıklanamayacak kadar iyi değil: seçim düzeltmeli p 0.24–0.87.
   - İkinci yarıda bu kümeler ya sıradan ya negatif (+0.16, +0.04, +0.14, −0.05, +0.09, +0.01R; perm. p 0.43–0.72). Tüm sinyallerin ortalaması +0.14R.
   - Kazanan ile kaybeden arasında hiçbir kurulum özelliği ayrışmıyor: düşüş büyüklüğü, tepki derinliği, iğne arası mum, iğne uzunlukları, hacim. Tümünde |d| ≤ 0.11, p ≥ 0.11.

### Sonraki testler (çalıştırılmadı, yeni veride)
- **"Sert düşmüş coin" etkisi:** son günlerde sert düşen bir coinde basit, kurulumsuz bir short (ör. Fib A'nın tetiklendiği coinde sabit bir gecikmeyle giriş), Fib A ve aynı andaki diğer coinlerle karşılaştırmalı. Bu veride görüldüğü için burada test edilmedi; önceden kayıtlı olarak yeni veride bakılmalı.
- **İkinci yarıdaki "BTC 20g getirisi alt çeyrek" etkisi** ((b) p 0.027): yalnızca yeni veride, aynı eşikle (−5.0%) tek bir test.
- **k-means k=8 küme 0** (ikinci yarı perm. p 0.034): ilk yarıda seçilmemişti. İkinci yarıda tesadüfen iyi görünen bir küme; öne çıkarılmıyor.


## 0. Kapsam ve sabitler

- İşlemler: Görev 2'nin Fib A, 3R, S1 işlemleri (1188 sinyal, 77 trend filtreli). Yeni sinyal yok; kurulum bilgisi aynı deterministik üreticiden okundu ve her sinyalin giriş fiyatı birebir doğrulandı.
- **Kontrol (birincil, "aynı zamanlar"):** her sinyalin dolum anında diğer 10 coinde short (dolum mumunun açılışında kapanan 1h mumun kapanışından), aynı ATR-göreli stop ve hedef → 11574 kontrol işlemi. Aynı an olduğu için BTC/piyasa rejimi birebir aynıdır. Zaman dizisi testlerinde her sinyal için seed'li rastgele tek bir diğer coin kullanıldı (aynı n).
- **Kontrol (ikincil, yalnızca ana soruda):** aynı coin, sinyalden 12–168 saat SONRA rastgele 10 mum → 11880 işlem.
- **Tasarım düzeltmesi (sonuçtan bağımsız):** ilk taslakta kontrol, aynı coinde sinyalin ±7 günü içinden çekiliyordu. Sinyalden ÖNCEKİ mumlar, sinyali tanımlayan sert düşüşü "önceden bilen" short'lar içerdiği için kontrolde ileriye bakma vardı (rastgele net R yapay olarak şişiyordu). Bu yüzden yalnızca giriş anında bilinen bilgiyle seçilen yukarıdaki iki kontrolle değiştirildi.
- Yarılar: tüm sinyallerin medyan giriş zamanı **2023-08-24**; öncesi ilk yarı.
- "Düşüş dönemi" birincil tanım: BTC son 20 gün getirisi, ilk yarıda hesaplanan alt çeyrek eşiğinin altında. İkincil: BTC günlük kapanış < EMA50 < EMA200.
- "Short açıp tut": aynı dolum fiyatından short, 120 saat (5 gün) sonra kapanıştan çıkış, funding ve %0.10 komisyon dahil, aynı R birimi (S1 stop mesafesi).
- Kör paketteki 300 sinyal analizden çıkarılmadı; ayrı istatistikleri verilmedi.

## Ana soru: düşüş dönemleri

Edge sadece **(b)**: düşüş döneminde strateji, aynı dönemdeki rastgele short'lardan anlamlı olarak iyi mi? (a) tek başına edge değildir; (c) stratejiyi aynı girişte "short açıp 5 gün tut" ile karşılaştırır. Onaylayıcı satırlar **yarı = 2** (eşik ilk yarıdan).

| düşüş tanımı | havuz | yarı | n (düşüş) | strateji net R | kazanma% | (a) diğer dönemler net R (n) | p(a) | (b) aynı anda diğer coinlerde short net R (n) | p(b) | (b') aynı coin, sonraki 7 gün rastgele short net R (n) | p(b') | (c) short-aç-tut 5g net R | p(c, eşli) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| BTC 20g getiri ≤ -5.0% (ilk yarı Q1) | tümü | 1 | 148 | 0.064 | 20.9 | 0.157 (446) | 0.552 | -0.080 (1446) | 0.306 | 0.040 (1480) | 0.870 | 0.103 | 0.848 |
| BTC 20g getiri ≤ -5.0% (ilk yarı Q1) | tümü | 2 | 145 | 0.512 | 35.2 | 0.025 (449) | 0.006 | 0.144 (1450) | 0.027 | 0.202 (1450) | 0.061 | -0.334 | 0.002 |
| BTC 20g getiri ≤ -5.0% (ilk yarı Q1) | trend filtreli | 1 | 18 | -0.064 | 11.1 | 0.217 (18) | 0.590 | 0.106 (170) | 0.604 | -0.353 (180) | 0.378 | 0.377 | 0.225 |
| BTC 20g getiri ≤ -5.0% (ilk yarı Q1) | trend filtreli | 2 | 22 | 0.247 | 27.3 | 0.075 (19) | 0.754 | -0.339 (220) | 0.155 | -0.298 (220) | 0.185 | -1.360 | 0.074 |
| BTC 1d close<EMA50<EMA200 | tümü | 1 | 154 | -0.220 | 18.8 | 0.258 (440) | 0.002 | -0.221 (1537) | 0.994 | -0.012 (1540) | 0.124 | -1.324 | 0.059 |
| BTC 1d close<EMA50<EMA200 | tümü | 2 | 133 | 0.151 | 27.8 | 0.141 (461) | 0.955 | -0.093 (1330) | 0.136 | 0.169 (1330) | 0.913 | -0.819 | 0.008 |
| BTC 1d close<EMA50<EMA200 | trend filtreli | 1 | 12 | -0.696 | 8.3 | 0.463 (24) | 0.018 | -0.059 (120) | 0.100 | -0.590 (120) | 0.766 | -1.300 | 0.555 |
| BTC 1d close<EMA50<EMA200 | trend filtreli | 2 | 7 | 0.677 | 42.9 | 0.062 (34) | 0.493 | -0.367 (70) | 0.248 | 0.096 (70) | 0.508 | 0.830 | 0.762 |

### Genel: strateji vs kontroller (rejim ayrımı yok)

| havuz | yarı | strateji n / kazanma% / net R | aynı an diğer coinler n / kazanma% / net R | p | aynı coin sonraki 7 gün n / kazanma% / net R | p |
|---|---|---|---|---|---|---|
| tümü | 1 | 594 / 24.2 / 0.134 | 5634 / 20.9 / -0.024 | 0.033 | 5940 / 21.9 / 0.036 | 0.185 |
| tümü | 2 | 594 / 26.4 / 0.144 | 5940 / 21.2 / -0.082 | 0.003 | 5940 / 25.4 / 0.083 | 0.427 |
| trend filtreli | 1 | 36 / 16.7 / 0.076 | 350 / 17.1 / 0.070 | 0.981 | 360 / 18.3 / -0.141 | 0.420 |
| trend filtreli | 2 | 41 / 24.4 / 0.167 | 410 / 12.0 / -0.396 | 0.050 | 410 / 17.3 / -0.281 | 0.118 |

## 1. Zamanda kümelenme

Kazan(1)/kaybet(0) dizisi giriş zamanına göre sıralı. Wald–Wolfowitz runs testi: z < 0 = beklenenden az geçiş = kazançlar/kayıplar kümeleniyor. Otokorelasyon net R dizisinde, gecikme 1–5; Ljung–Box Q(5) p'si. Kontrol dizisi: her sinyal için aynı anda seed ile seçilmiş TEK bir diğer coindeki short (aynı n), kendi giriş zamanına göre sıralı.

| havuz | dizi | n | kazanma% | runs z | runs p | acf1 | acf2 | acf3 | acf4 | acf5 | LB p |
|---|---|---|---|---|---|---|---|---|---|---|---|
| tümü | hepsi strateji | 1188 | 25.3 | -11.09 | 0.000 | 0.335 | 0.208 | 0.124 | 0.138 | 0.066 | 0.000 |
| tümü | hepsi rastgele | 1150 | 21.4 | -11.04 | 0.000 | 0.349 | 0.202 | 0.118 | 0.094 | 0.053 | 0.000 |
| tümü | BTC strateji | 121 | 18.2 | -1.54 | 0.123 | 0.084 | 0.066 | -0.016 | -0.057 | 0.011 | 0.865 |
| tümü | BTC rastgele | 87 | 17.2 | -0.32 | 0.752 | 0.058 | -0.267 | -0.094 | 0.105 | -0.083 | 0.098 |
| tümü | ETH strateji | 111 | 28.8 | -1.06 | 0.289 | 0.118 | -0.040 | -0.052 | -0.041 | 0.157 | 0.393 |
| tümü | ETH rastgele | 115 | 23.5 | -1.65 | 0.098 | 0.106 | -0.077 | 0.008 | -0.059 | -0.186 | 0.248 |
| tümü | SOL strateji | 88 | 29.5 | -0.42 | 0.673 | 0.081 | -0.058 | 0.040 | 0.062 | -0.088 | 0.828 |
| tümü | SOL rastgele | 101 | 20.8 | 0.53 | 0.597 | -0.028 | -0.050 | -0.047 | -0.033 | -0.046 | 0.968 |
| tümü | AVAX strateji | 86 | 26.7 | 0.64 | 0.523 | -0.120 | -0.068 | -0.099 | 0.108 | -0.118 | 0.419 |
| tümü | AVAX rastgele | 100 | 22.0 | -1.27 | 0.204 | 0.194 | -0.197 | -0.053 | 0.101 | -0.049 | 0.088 |
| tümü | LINK strateji | 102 | 21.6 | 0.74 | 0.462 | -0.118 | 0.007 | -0.067 | 0.012 | 0.112 | 0.650 |
| tümü | LINK rastgele | 96 | 16.7 | 0.12 | 0.901 | -0.081 | 0.017 | -0.157 | -0.095 | -0.138 | 0.298 |
| tümü | DOGE strateji | 126 | 24.6 | -0.91 | 0.365 | 0.064 | 0.049 | -0.041 | -0.020 | -0.032 | 0.940 |
| tümü | DOGE rastgele | 83 | 24.1 | -1.32 | 0.186 | 0.146 | -0.027 | 0.000 | 0.048 | -0.015 | 0.830 |
| tümü | ADA strateji | 115 | 25.2 | -0.59 | 0.554 | 0.118 | 0.020 | -0.126 | -0.056 | 0.093 | 0.411 |
| tümü | ADA rastgele | 120 | 22.5 | -1.81 | 0.071 | 0.051 | 0.079 | -0.040 | 0.029 | 0.036 | 0.906 |
| tümü | XRP strateji | 119 | 26.9 | -0.65 | 0.513 | 0.067 | 0.095 | -0.097 | 0.124 | -0.159 | 0.160 |
| tümü | XRP rastgele | 101 | 20.8 | -2.52 | 0.012 | 0.333 | 0.055 | -0.016 | -0.199 | -0.203 | 0.001 |
| tümü | BNB strateji | 115 | 28.7 | 0.22 | 0.829 | 0.026 | 0.294 | -0.028 | 0.165 | -0.040 | 0.016 |
| tümü | BNB rastgele | 117 | 24.8 | -1.15 | 0.248 | 0.088 | 0.019 | -0.091 | -0.037 | -0.051 | 0.782 |
| tümü | LTC strateji | 114 | 19.3 | -0.76 | 0.446 | 0.097 | 0.066 | -0.078 | -0.212 | -0.135 | 0.076 |
| tümü | LTC rastgele | 132 | 19.7 | 0.90 | 0.368 | -0.085 | -0.034 | -0.059 | 0.188 | -0.090 | 0.179 |
| tümü | DOT strateji | 91 | 31.9 | 1.33 | 0.182 | -0.158 | -0.024 | -0.042 | -0.016 | 0.124 | 0.536 |
| tümü | DOT rastgele | 98 | 22.4 | -1.50 | 0.133 | 0.230 | 0.078 | -0.119 | -0.126 | -0.119 | 0.060 |
| trend filtreli | hepsi strateji | 77 | 20.8 | -1.88 | 0.060 | 0.170 | 0.029 | 0.011 | -0.243 | -0.203 | 0.055 |
| trend filtreli | hepsi rastgele | 75 | 14.7 | 0.11 | 0.915 | -0.061 | -0.030 | 0.028 | -0.015 | -0.066 | 0.977 |

### Ay bazında (tümü; rastgele = 10 çekilişin hepsi)

| ay | strateji n | kazanma% | net R | rastgele n | kazanma% | net R |
|---|---|---|---|---|---|---|
| 2020-01 | 4 | 0.0 | -0.81 | 12 | 0.0 | -0.85 |
| 2020-02 | 12 | 58.3 | 1.81 | 71 | 43.7 | 1.37 |
| 2020-03 | 1 | 100.0 | 2.99 | 6 | 100.0 | 2.99 |
| 2020-04 | 9 | 0.0 | -1.03 | 54 | 7.4 | -0.75 |
| 2020-05 | 14 | 21.4 | 0.09 | 84 | 21.4 | 0.03 |
| 2020-06 | 8 | 12.5 | -0.24 | 48 | 18.8 | 0.23 |
| 2020-07 | 13 | 7.7 | -0.58 | 84 | 1.2 | -0.90 |
| 2020-08 | 8 | 25.0 | 0.03 | 56 | 12.5 | -0.24 |
| 2020-09 | 16 | 25.0 | 0.60 | 135 | 14.1 | 0.03 |
| 2020-10 | 13 | 38.5 | 0.51 | 130 | 19.2 | -0.21 |
| 2020-11 | 7 | 0.0 | -0.50 | 70 | 0.0 | -0.44 |
| 2020-12 | 13 | 23.1 | 0.37 | 130 | 13.1 | -0.21 |
| 2021-01 | 8 | 25.0 | 0.27 | 80 | 10.0 | -0.41 |
| 2021-02 | 17 | 23.5 | 0.17 | 170 | 14.7 | -0.23 |
| 2021-03 | 12 | 16.7 | -0.07 | 120 | 17.5 | -0.16 |
| 2021-04 | 7 | 14.3 | -0.32 | 70 | 5.7 | -0.57 |
| 2021-05 | 9 | 55.6 | 1.23 | 90 | 35.6 | 0.43 |
| 2021-06 | 16 | 75.0 | 1.99 | 160 | 58.1 | 1.45 |
| 2021-07 | 10 | 50.0 | 0.98 | 100 | 24.0 | 0.12 |
| 2021-08 | 8 | 0.0 | -1.01 | 80 | 1.2 | -0.90 |
| 2021-09 | 15 | 20.0 | -0.06 | 150 | 18.0 | -0.07 |
| 2021-10 | 10 | 20.0 | 0.03 | 100 | 7.0 | -0.63 |
| 2021-11 | 13 | 15.4 | 0.06 | 130 | 21.5 | 0.37 |
| 2021-12 | 9 | 33.3 | 0.74 | 90 | 34.4 | 0.41 |
| 2022-01 | 8 | 25.0 | -0.01 | 80 | 15.0 | -0.29 |
| 2022-02 | 12 | 41.7 | 0.63 | 117 | 34.2 | 0.38 |
| 2022-03 | 11 | 18.2 | -0.31 | 110 | 9.1 | -0.67 |
| 2022-04 | 10 | 40.0 | 0.85 | 97 | 40.2 | 0.83 |
| 2022-05 | 13 | 23.1 | 0.25 | 130 | 34.6 | 0.64 |
| 2022-06 | 11 | 36.4 | 0.42 | 110 | 27.3 | 0.17 |
| 2022-07 | 11 | 9.1 | -0.67 | 110 | 15.5 | -0.40 |
| 2022-08 | 14 | 28.6 | 0.11 | 140 | 27.9 | 0.08 |
| 2022-09 | 16 | 0.0 | -0.79 | 160 | 1.2 | -0.74 |
| 2022-10 | 15 | 13.3 | -0.53 | 150 | 17.3 | -0.36 |
| 2022-11 | 17 | 47.1 | 0.95 | 170 | 42.4 | 0.74 |
| 2022-12 | 26 | 23.1 | -0.13 | 260 | 27.7 | 0.08 |
| 2023-01 | 20 | 5.0 | -0.84 | 200 | 2.5 | -0.88 |
| 2023-02 | 24 | 37.5 | 0.62 | 240 | 34.6 | 0.43 |
| 2023-03 | 20 | 35.0 | 0.56 | 200 | 36.5 | 0.57 |
| 2023-04 | 18 | 16.7 | -0.29 | 180 | 17.2 | -0.23 |
| 2023-05 | 21 | 4.8 | -0.73 | 210 | 12.4 | -0.48 |
| 2023-06 | 20 | 30.0 | 0.23 | 200 | 15.5 | -0.39 |
| 2023-07 | 30 | 13.3 | -0.02 | 300 | 16.7 | -0.10 |
| 2023-08 | 28 | 14.3 | 0.03 | 280 | 13.9 | -0.10 |
| 2023-09 | 15 | 26.7 | 0.18 | 150 | 18.0 | -0.30 |
| 2023-10 | 22 | 9.1 | -0.56 | 220 | 10.0 | -0.58 |
| 2023-11 | 14 | 0.0 | -1.02 | 140 | 0.0 | -0.87 |
| 2023-12 | 29 | 10.3 | -0.42 | 290 | 12.1 | -0.28 |
| 2024-01 | 16 | 25.0 | 0.18 | 160 | 25.6 | 0.16 |
| 2024-02 | 11 | 9.1 | -0.62 | 110 | 2.7 | -0.89 |
| 2024-03 | 17 | 11.8 | -0.48 | 170 | 15.9 | -0.32 |
| 2024-04 | 13 | 61.5 | 1.57 | 130 | 66.2 | 1.77 |
| 2024-05 | 16 | 25.0 | -0.02 | 160 | 19.4 | -0.04 |
| 2024-06 | 19 | 42.1 | 1.07 | 190 | 25.8 | 0.34 |
| 2024-07 | 7 | 14.3 | -0.46 | 70 | 14.3 | -0.46 |
| 2024-08 | 25 | 32.0 | 0.28 | 250 | 27.2 | 0.16 |
| 2024-09 | 8 | 37.5 | 0.46 | 80 | 32.5 | 0.27 |
| 2024-10 | 14 | 14.3 | -0.45 | 140 | 7.9 | -0.71 |
| 2024-11 | 7 | 28.6 | 0.12 | 70 | 18.6 | -0.28 |
| 2024-12 | 14 | 28.6 | 0.34 | 140 | 28.6 | 0.21 |
| 2025-01 | 10 | 40.0 | 0.72 | 100 | 26.0 | 0.10 |
| 2025-02 | 12 | 16.7 | -0.13 | 120 | 7.5 | -0.58 |
| 2025-03 | 31 | 35.5 | 0.59 | 310 | 23.2 | 0.02 |
| 2025-04 | 13 | 30.8 | 0.19 | 130 | 23.8 | -0.08 |
| 2025-05 | 11 | 18.2 | -0.30 | 110 | 11.8 | -0.57 |
| 2025-06 | 4 | 25.0 | -0.05 | 40 | 25.0 | -0.04 |
| 2025-07 | 7 | 0.0 | -0.82 | 70 | 4.3 | -0.86 |
| 2025-08 | 9 | 11.1 | -0.34 | 90 | 3.3 | -0.74 |
| 2025-09 | 6 | 0.0 | -1.04 | 60 | 0.0 | -1.03 |
| 2025-10 | 12 | 75.0 | 2.15 | 120 | 68.3 | 1.77 |
| 2025-11 | 16 | 31.2 | 0.61 | 160 | 32.5 | 0.48 |
| 2025-12 | 15 | 33.3 | 0.58 | 150 | 34.0 | 0.57 |
| 2026-01 | 20 | 65.0 | 1.67 | 200 | 54.5 | 1.16 |
| 2026-02 | 11 | 18.2 | -0.31 | 110 | 13.6 | -0.46 |
| 2026-03 | 13 | 7.7 | -0.76 | 130 | 1.5 | -0.99 |
| 2026-04 | 21 | 9.5 | -0.48 | 210 | 4.3 | -0.81 |
| 2026-05 | 33 | 45.5 | 0.89 | 330 | 31.2 | 0.33 |
| 2026-06 | 11 | 9.1 | -0.66 | 110 | 9.1 | -0.66 |
| 2026-07 | 27 | 18.5 | -0.28 | 270 | 11.9 | -0.39 |
| 2026-08 | 10 | 20.0 | -0.26 | 100 | 8.0 | -0.68 |
| 2026-09 | 18 | 0.0 | -1.04 | 180 | 10.0 | -0.59 |
| 2026-10 | 19 | 15.8 | -0.13 | 190 | 7.9 | -0.59 |
| 2026-11 | 15 | 86.7 | 2.43 | 150 | 65.3 | 1.58 |

## 2. Rejim

Çeyrek eşikleri **yalnızca ilk yarının** strateji sinyallerinden (tümü) hesaplandı ve her iki yarıya aynen uygulandı. Rastgele girişler kendi giriş anındaki rejim değerine göre aynı çeyreklere düştü. p = ikinci yarıda strateji ile aynı çeyrekteki rastgele short'ların net R farkı (Welch). Rejim değişkenleri sinyalden önceki son kapanmış 1h mumda, BTC 1d son tamamlanmış günden, 4h son kapanmış mumdan, funding son yayımlanmış orandan okunur.

### BTC 1d kapanış/EMA50 − 1 (`btc_c_ema50`), ilk-yarı kesimleri: -0.0620, -0.0013, 0.0901

| çeyrek | yarı | strateji n | kazanma% | net R | rastgele n | kazanma% | net R | fark | p |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | 1 | 146 | 25.3 | 0.192 | 1423 | 20.3 | -0.007 | 0.199 | 0.181 |
| Q1 | 2 | 111 | 21.6 | -0.022 | 1110 | 15.2 | -0.323 | 0.300 | 0.071 |
| Q2 | 1 | 147 | 16.3 | -0.216 | 1426 | 19.0 | -0.185 | -0.032 | 0.813 |
| Q2 | 2 | 189 | 39.7 | 0.637 | 1890 | 31.6 | 0.319 | 0.318 | 0.031 |
| Q3 | 1 | 146 | 27.4 | 0.242 | 1356 | 27.2 | 0.233 | 0.009 | 0.956 |
| Q3 | 2 | 179 | 21.8 | 0.003 | 1790 | 16.3 | -0.278 | 0.281 | 0.034 |
| Q4 | 1 | 145 | 28.3 | 0.313 | 1382 | 17.7 | -0.137 | 0.450 | 0.004 |
| Q4 | 2 | 115 | 16.5 | -0.289 | 1150 | 17.5 | -0.202 | -0.086 | 0.559 |

### BTC 1d EMA50/EMA200 − 1 (`btc_ema50_200`), ilk-yarı kesimleri: -0.0947, 0.0706, 0.1163

| çeyrek | yarı | strateji n | kazanma% | net R | rastgele n | kazanma% | net R | fark | p |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | 1 | 134 | 19.4 | -0.189 | 1337 | 20.8 | -0.136 | -0.053 | 0.714 |
| Q1 | 2 | 89 | 14.6 | -0.411 | 890 | 8.5 | -0.622 | 0.212 | 0.182 |
| Q2 | 1 | 139 | 33.1 | 0.445 | 1387 | 26.9 | 0.202 | 0.244 | 0.143 |
| Q2 | 2 | 257 | 34.6 | 0.452 | 2570 | 28.2 | 0.169 | 0.283 | 0.023 |
| Q3 | 1 | 129 | 20.9 | 0.025 | 1274 | 18.7 | -0.126 | 0.151 | 0.321 |
| Q3 | 2 | 69 | 20.3 | -0.068 | 690 | 15.2 | -0.357 | 0.289 | 0.160 |
| Q4 | 1 | 134 | 23.9 | 0.244 | 1298 | 17.1 | -0.075 | 0.319 | 0.041 |
| Q4 | 2 | 179 | 22.9 | 0.058 | 1790 | 19.7 | -0.066 | 0.124 | 0.348 |

### BTC son 20 gün getirisi (`btc_ret20`), ilk-yarı kesimleri: -0.0501, 0.0044, 0.0940

| çeyrek | yarı | strateji n | kazanma% | net R | rastgele n | kazanma% | net R | fark | p |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | 1 | 148 | 20.9 | 0.064 | 1446 | 17.9 | -0.080 | 0.144 | 0.306 |
| Q1 | 2 | 145 | 35.2 | 0.512 | 1450 | 27.4 | 0.144 | 0.367 | 0.027 |
| Q2 | 1 | 148 | 16.9 | -0.204 | 1413 | 18.5 | -0.186 | -0.018 | 0.894 |
| Q2 | 2 | 191 | 25.7 | 0.132 | 1910 | 19.2 | -0.144 | 0.276 | 0.038 |
| Q3 | 1 | 148 | 36.5 | 0.592 | 1408 | 33.7 | 0.467 | 0.125 | 0.454 |
| Q3 | 2 | 156 | 26.3 | 0.077 | 1560 | 21.8 | -0.066 | 0.142 | 0.337 |
| Q4 | 1 | 147 | 23.1 | 0.103 | 1359 | 13.7 | -0.300 | 0.403 | 0.006 |
| Q4 | 2 | 102 | 15.7 | -0.256 | 1020 | 15.4 | -0.310 | 0.054 | 0.726 |

### coin 4h ER(20) (`er4h`), ilk-yarı kesimleri: 0.0929, 0.2043, 0.3391

| çeyrek | yarı | strateji n | kazanma% | net R | rastgele n | kazanma% | net R | fark | p |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | 1 | 149 | 27.5 | 0.240 | 1277 | 23.3 | 0.018 | 0.222 | 0.153 |
| Q1 | 2 | 155 | 27.1 | 0.155 | 1385 | 22.0 | -0.043 | 0.198 | 0.189 |
| Q2 | 1 | 148 | 28.4 | 0.235 | 1387 | 20.9 | -0.072 | 0.307 | 0.049 |
| Q2 | 2 | 164 | 31.1 | 0.294 | 1615 | 23.9 | -0.011 | 0.305 | 0.044 |
| Q3 | 1 | 148 | 22.3 | 0.052 | 1468 | 21.5 | 0.008 | 0.043 | 0.769 |
| Q3 | 2 | 138 | 26.1 | 0.150 | 1364 | 21.9 | -0.052 | 0.201 | 0.197 |
| Q4 | 1 | 148 | 18.9 | 0.017 | 1501 | 18.5 | -0.047 | 0.064 | 0.642 |
| Q4 | 2 | 137 | 20.4 | -0.056 | 1576 | 17.1 | -0.215 | 0.159 | 0.285 |

### 11 coin ort. 24s getiri (`mkt_ret24`), ilk-yarı kesimleri: -0.0292, -0.0101, 0.0081

| çeyrek | yarı | strateji n | kazanma% | net R | rastgele n | kazanma% | net R | fark | p |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | 1 | 151 | 19.9 | 0.021 | 1421 | 19.4 | -0.002 | 0.023 | 0.868 |
| Q1 | 2 | 126 | 21.4 | 0.121 | 1260 | 18.0 | -0.134 | 0.255 | 0.106 |
| Q2 | 1 | 146 | 28.8 | 0.272 | 1403 | 23.4 | 0.013 | 0.258 | 0.101 |
| Q2 | 2 | 171 | 34.5 | 0.422 | 1710 | 25.4 | 0.077 | 0.346 | 0.024 |
| Q3 | 1 | 148 | 28.4 | 0.231 | 1367 | 25.2 | 0.082 | 0.149 | 0.346 |
| Q3 | 2 | 192 | 25.5 | 0.008 | 1920 | 21.2 | -0.146 | 0.153 | 0.245 |
| Q4 | 1 | 149 | 20.1 | 0.018 | 1443 | 16.1 | -0.183 | 0.201 | 0.158 |
| Q4 | 2 | 105 | 21.0 | -0.035 | 1050 | 18.2 | -0.160 | 0.125 | 0.456 |

### son 24s'te düşen coin sayısı (`mkt_down`), ilk-yarı kesimleri: 4.2500, 8.0000, 10.0000

| çeyrek | yarı | strateji n | kazanma% | net R | rastgele n | kazanma% | net R | fark | p |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | 1 | 149 | 19.5 | -0.024 | 1406 | 16.0 | -0.185 | 0.161 | 0.254 |
| Q1 | 2 | 143 | 26.6 | 0.142 | 1430 | 21.3 | -0.073 | 0.215 | 0.164 |
| Q2 | 1 | 171 | 30.4 | 0.347 | 1509 | 25.3 | 0.126 | 0.221 | 0.138 |
| Q2 | 2 | 124 | 20.2 | -0.177 | 1240 | 21.1 | -0.099 | -0.078 | 0.611 |
| Q3 | 1 | 142 | 23.9 | 0.140 | 1399 | 21.9 | -0.006 | 0.146 | 0.331 |
| Q3 | 2 | 141 | 27.0 | 0.178 | 1410 | 19.9 | -0.114 | 0.292 | 0.063 |
| Q4 | 1 | 132 | 22.0 | 0.031 | 1320 | 20.2 | -0.043 | 0.074 | 0.628 |
| Q4 | 2 | 186 | 30.1 | 0.332 | 1860 | 22.2 | -0.053 | 0.385 | 0.007 |

### 4h ATR% yüzdeliği (son 500) (`atr4h_rank`), ilk-yarı kesimleri: 0.1720, 0.4480, 0.7490

| çeyrek | yarı | strateji n | kazanma% | net R | rastgele n | kazanma% | net R | fark | p |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | 1 | 141 | 22.7 | -0.067 | 1353 | 23.0 | -0.061 | -0.006 | 0.968 |
| Q1 | 2 | 102 | 26.5 | 0.055 | 997 | 20.1 | -0.208 | 0.264 | 0.153 |
| Q2 | 1 | 141 | 24.8 | 0.130 | 1348 | 25.1 | 0.063 | 0.066 | 0.670 |
| Q2 | 2 | 141 | 36.9 | 0.523 | 1416 | 26.1 | 0.069 | 0.454 | 0.008 |
| Q3 | 1 | 140 | 27.9 | 0.263 | 1344 | 20.5 | -0.033 | 0.295 | 0.065 |
| Q3 | 2 | 181 | 25.4 | 0.098 | 1652 | 21.7 | -0.071 | 0.168 | 0.217 |
| Q4 | 1 | 141 | 19.1 | 0.046 | 1375 | 14.3 | -0.137 | 0.184 | 0.189 |
| Q4 | 2 | 170 | 18.8 | -0.069 | 1875 | 17.8 | -0.138 | 0.069 | 0.592 |

### son funding oranı (`funding`), ilk-yarı kesimleri: 0.0000, 0.0001, 0.0001

| çeyrek | yarı | strateji n | kazanma% | net R | rastgele n | kazanma% | net R | fark | p |
|---|---|---|---|---|---|---|---|---|---|
| Q1 | 1 | 184 | 22.3 | 0.027 | 1665 | 17.2 | -0.210 | 0.237 | 0.067 |
| Q1 | 2 | 230 | 28.7 | 0.233 | 2108 | 21.3 | -0.086 | 0.318 | 0.011 |
| Q2 | 1 | 324 | 23.8 | 0.122 | 3210 | 22.9 | 0.049 | 0.073 | 0.464 |
| Q2 | 2 | 311 | 26.0 | 0.121 | 3270 | 20.6 | -0.118 | 0.238 | 0.023 |
| Q3 | 1 | 0 |  |  | 0 |  |  |  |  |
| Q3 | 2 | 0 |  |  | 0 |  |  |  |  |
| Q4 | 1 | 86 | 30.2 | 0.408 | 759 | 20.7 | 0.077 | 0.331 | 0.113 |
| Q4 | 2 | 53 | 18.9 | -0.108 | 562 | 24.6 | 0.144 | -0.252 | 0.276 |

## 3. Bağımsızlık ve gerçek örneklem

Aynı UTC gününde açılan sinyaller bir küme sayıldı (birincil, görevdeki tanım). İşlemler 10 güne kadar açık kaldığı için haftalık kümeleme duyarlılık olarak eklendi. `n_etkin` = n × (iid SE / kümeli SE)².

| havuz | yöntem | n işlem | küme sayısı | net R ort. | t | p | n_etkin |
|---|---|---|---|---|---|---|---|
| tümü | bağımsız varsayım (iid) | 1188 | 1188 | 0.139 | 2.74 | 0.0062 | 1188 |
| tümü | gün kümeli SE | 1188 | 660 | 0.139 | 2.03 | 0.0427 | 653 |
| tümü | hafta kümeli SE | 1188 | 307 | 0.139 | 1.79 | 0.0747 | 506 |
| tümü | günlük ortalama R t-testi | 1188 | 660 | 0.187 | 2.85 | 0.0045 | 660 |
| tümü | (bilgi) aynı gün >1 sinyal olan gün / içindeki işlem | | 268 | | | | 796 |
| trend filtreli | bağımsız varsayım (iid) | 77 | 77 | 0.125 | 0.67 | 0.5044 | 77 |
| trend filtreli | gün kümeli SE | 77 | 50 | 0.125 | 0.58 | 0.5679 | 57 |
| trend filtreli | hafta kümeli SE | 77 | 42 | 0.125 | 0.61 | 0.5431 | 64 |
| trend filtreli | günlük ortalama R t-testi | 77 | 50 | 0.345 | 1.38 | 0.1748 | 50 |
| trend filtreli | (bilgi) aynı gün >1 sinyal olan gün / içindeki işlem | | 11 | | | | 38 |

## 4. Şekil kümeleri

Yol: girişten önceki son 60 kapanmış 1h kapanış, (kapanış − giriş)/ATR(1h). Kümeleme yalnızca ilk yarıdaki 593 sinyalle (seed 31); ikinci yarıdaki 594 sinyal ve 11574 rastgele giriş en yakın merkeze (k-means: öklid merkez; DTW: küme medoidi, pencere 6) atandı. "İyi küme" = ilk yarıda n ≥ 20 olanlar arasında en yüksek net R; onaylayıcı test yalnızca o kümenin ikinci yarı sonucudur. Permütasyon p (tek yönlü, 10,000 karıştırma): aynı yarıdaki sinyallerden aynı büyüklükte rastgele bir alt kümenin ortalaması ≥ kümeninki olma olasılığı. "Seçim düzeltmeli p": etiketler karıştırıldığında en iyi kümenin bu kadar iyi çıkma olasılığı (ilk yarıdaki seçimin şansını hesaba katar).

### k-means, k=4 — ilk yarıda seçilen iyi küme: **3** (seçim düzeltmeli ilk-yarı p = 0.8729)

| küme | yarı | n | kazanma% | net R | perm. p | rastgele n | rastgele kazanma% | rastgele net R | strateji−rastgele p |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 1 | 75 | 17.3 | -0.001 | 0.7699 | 1035 | 19.9 | -0.008 | 0.969 |
| 0 | 2 | 65 | 24.6 | 0.016 | 0.7257 | 940 | 17.0 | -0.256 | 0.223 |
| 1 | 1 | 191 | 28.8 | 0.180 | 0.3386 | 1528 | 22.5 | -0.021 | 0.149 |
| 1 | 2 | 217 | 30.9 | 0.242 | 0.1486 | 1748 | 25.7 | 0.069 | 0.194 |
| 2 | 1 | 119 | 20.2 | 0.035 | 0.7650 | 568 | 22.2 | -0.014 | 0.771 |
| 2 | 2 | 101 | 20.8 | -0.025 | 0.8537 | 507 | 22.5 | -0.007 | 0.923 |
| 3 ★seçilen | 1 | 208 | 25.0 | 0.203 | 0.2398 | 2503 | 20.1 | -0.035 | 0.055 |
| 3 ★seçilen | 2 | 211 | 25.1 | 0.162 | 0.4147 | 2745 | 19.5 | -0.132 | 0.019 |

### k-means, k=6 — ilk yarıda seçilen iyi küme: **4** (seçim düzeltmeli ilk-yarı p = 0.2621)

| küme | yarı | n | kazanma% | net R | perm. p | rastgele n | rastgele kazanma% | rastgele net R | strateji−rastgele p |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 1 | 141 | 25.5 | 0.075 | 0.6885 | 1167 | 22.6 | -0.018 | 0.552 |
| 0 | 2 | 152 | 28.3 | 0.113 | 0.5895 | 1369 | 25.8 | 0.068 | 0.768 |
| 1 | 1 | 112 | 23.2 | 0.244 | 0.2317 | 1838 | 20.5 | -0.005 | 0.127 |
| 1 | 2 | 122 | 22.1 | 0.102 | 0.6117 | 2055 | 18.5 | -0.168 | 0.092 |
| 2 | 1 | 47 | 14.9 | -0.005 | 0.7155 | 737 | 21.2 | 0.079 | 0.726 |
| 2 | 2 | 39 | 25.6 | 0.036 | 0.6355 | 653 | 16.2 | -0.269 | 0.301 |
| 3 | 1 | 130 | 29.2 | 0.199 | 0.3178 | 1038 | 22.3 | -0.010 | 0.219 |
| 3 | 2 | 150 | 32.7 | 0.340 | 0.0586 | 1080 | 22.3 | -0.069 | 0.012 |
| 4 ★seçilen | 1 | 45 | 28.9 | 0.441 | 0.1080 | 352 | 16.8 | -0.264 | 0.017 |
| 4 ★seçilen | 2 | 41 | 19.5 | 0.039 | 0.6452 | 309 | 24.6 | 0.124 | 0.754 |
| 5 | 1 | 118 | 20.3 | -0.022 | 0.8682 | 502 | 18.5 | -0.120 | 0.557 |
| 5 | 2 | 90 | 22.2 | 0.018 | 0.7679 | 474 | 21.9 | -0.043 | 0.753 |

### k-means, k=8 — ilk yarıda seçilen iyi küme: **4** (seçim düzeltmeli ilk-yarı p = 0.5314)

| küme | yarı | n | kazanma% | net R | perm. p | rastgele n | rastgele kazanma% | rastgele net R | strateji−rastgele p |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 1 | 90 | 35.6 | 0.424 | 0.0467 | 933 | 21.9 | -0.033 | 0.033 |
| 0 | 2 | 124 | 34.7 | 0.404 | 0.0343 | 996 | 23.9 | -0.009 | 0.023 |
| 1 | 1 | 82 | 22.0 | 0.267 | 0.2221 | 1603 | 21.0 | 0.020 | 0.187 |
| 1 | 2 | 84 | 20.2 | 0.029 | 0.7380 | 1810 | 18.2 | -0.182 | 0.260 |
| 2 | 1 | 31 | 16.1 | 0.275 | 0.3120 | 543 | 18.4 | -0.013 | 0.347 |
| 2 | 2 | 23 | 21.7 | -0.083 | 0.7196 | 500 | 16.0 | -0.253 | 0.638 |
| 3 | 1 | 95 | 21.1 | -0.091 | 0.9187 | 394 | 21.6 | -0.089 | 0.988 |
| 3 | 2 | 84 | 28.6 | 0.163 | 0.4496 | 484 | 26.0 | 0.088 | 0.727 |
| 4 ★seçilen | 1 | 39 | 28.2 | 0.425 | 0.1440 | 278 | 21.2 | -0.095 | 0.099 |
| 4 ★seçilen | 2 | 34 | 20.6 | 0.144 | 0.4898 | 215 | 25.6 | 0.181 | 0.905 |
| 5 | 1 | 105 | 23.8 | 0.113 | 0.5596 | 515 | 17.1 | -0.136 | 0.170 |
| 5 | 2 | 84 | 23.8 | 0.124 | 0.5445 | 501 | 20.0 | -0.107 | 0.247 |
| 6 | 1 | 41 | 19.5 | -0.134 | 0.8494 | 369 | 22.8 | 0.072 | 0.454 |
| 6 | 2 | 37 | 27.0 | 0.101 | 0.5421 | 306 | 16.3 | -0.345 | 0.158 |
| 7 | 1 | 110 | 22.7 | -0.019 | 0.8486 | 999 | 22.4 | -0.025 | 0.969 |
| 7 | 2 | 124 | 25.0 | 0.015 | 0.8205 | 1128 | 25.0 | 0.052 | 0.826 |

### DTW, k=4 — ilk yarıda seçilen iyi küme: **0** (seçim düzeltmeli ilk-yarı p = 0.4982)

| küme | yarı | n | kazanma% | net R | perm. p | rastgele n | rastgele kazanma% | rastgele net R | strateji−rastgele p |
|---|---|---|---|---|---|---|---|---|---|
| 0 ★seçilen | 1 | 26 | 15.4 | 0.240 | 0.3701 | 576 | 21.2 | 0.093 | 0.651 |
| 0 ★seçilen | 2 | 30 | 23.3 | -0.045 | 0.7168 | 513 | 15.0 | -0.302 | 0.433 |
| 1 | 1 | 219 | 26.0 | 0.146 | 0.4602 | 1687 | 20.6 | -0.081 | 0.074 |
| 1 | 2 | 212 | 31.1 | 0.276 | 0.0846 | 1710 | 23.3 | -0.020 | 0.028 |
| 2 | 1 | 347 | 23.6 | 0.114 | 0.6432 | 2970 | 20.9 | -0.028 | 0.141 |
| 2 | 2 | 342 | 23.7 | 0.069 | 0.8852 | 3189 | 21.2 | -0.077 | 0.135 |
| 3 | 1 | 1 | 100.0 | 3.007 | 0.0541 | 401 | 22.2 | 0.075 |  |
| 3 | 2 | 10 | 30.0 | 0.461 | 0.2843 | 528 | 20.5 | -0.097 | 0.393 |

### DTW, k=6 — ilk yarıda seçilen iyi küme: **1** (seçim düzeltmeli ilk-yarı p = 0.2373)

| küme | yarı | n | kazanma% | net R | perm. p | rastgele n | rastgele kazanma% | rastgele net R | strateji−rastgele p |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 1 | 4 | 0.0 | -0.602 | 0.7636 | 96 | 18.8 | -0.146 | 0.377 |
| 0 | 2 | 12 | 25.0 | -0.039 | 0.6491 | 84 | 17.9 | -0.312 | 0.628 |
| 1 ★seçilen | 1 | 22 | 18.2 | 0.394 | 0.2346 | 593 | 21.1 | 0.093 | 0.418 |
| 1 ★seçilen | 2 | 23 | 26.1 | 0.090 | 0.5476 | 514 | 15.4 | -0.282 | 0.338 |
| 2 | 1 | 219 | 26.0 | 0.146 | 0.4513 | 1574 | 20.7 | -0.079 | 0.078 |
| 2 | 2 | 207 | 30.9 | 0.268 | 0.1053 | 1625 | 23.4 | -0.011 | 0.040 |
| 3 | 1 | 18 | 16.7 | 0.242 | 0.3837 | 1314 | 20.2 | 0.016 | 0.526 |
| 3 | 2 | 81 | 27.2 | 0.305 | 0.1830 | 1485 | 19.1 | -0.133 | 0.033 |
| 4 | 1 | 329 | 24.0 | 0.107 | 0.6752 | 2019 | 21.4 | -0.044 | 0.137 |
| 4 | 2 | 271 | 22.9 | 0.013 | 0.9524 | 2199 | 22.5 | -0.044 | 0.606 |
| 5 | 1 | 1 | 100.0 | 3.007 | 0.0552 | 38 | 34.2 | 0.435 |  |
| 5 | 2 | 0 |  |  |  | 33 | 18.2 | -0.091 |  |

### DTW, k=8 — ilk yarıda seçilen iyi küme: **1** (seçim düzeltmeli ilk-yarı p = 0.6334)

| küme | yarı | n | kazanma% | net R | perm. p | rastgele n | rastgele kazanma% | rastgele net R | strateji−rastgele p |
|---|---|---|---|---|---|---|---|---|---|
| 0 | 1 | 4 | 0.0 | -0.602 | 0.7647 | 75 | 20.0 | -0.127 | 0.365 |
| 0 | 2 | 11 | 27.3 | 0.050 | 0.5854 | 64 | 17.2 | -0.359 | 0.504 |
| 1 ★seçilen | 1 | 21 | 14.3 | 0.264 | 0.3617 | 533 | 21.8 | 0.110 | 0.672 |
| 1 ★seçilen | 2 | 21 | 23.8 | 0.008 | 0.6247 | 453 | 16.1 | -0.250 | 0.516 |
| 2 | 1 | 1 | 100.0 | 3.114 | 0.0085 | 69 | 14.5 | -0.150 |  |
| 2 | 2 | 2 | 0.0 | -1.032 | 0.7559 | 76 | 10.5 | -0.516 | 0.001 |
| 3 | 1 | 148 | 28.4 | 0.156 | 0.4402 | 1283 | 22.5 | 0.003 | 0.330 |
| 3 | 2 | 178 | 31.5 | 0.279 | 0.1104 | 1373 | 23.5 | -0.029 | 0.037 |
| 4 | 1 | 71 | 21.1 | 0.123 | 0.5207 | 494 | 17.0 | -0.243 | 0.088 |
| 4 | 2 | 64 | 18.8 | -0.045 | 0.8126 | 457 | 24.1 | 0.084 | 0.548 |
| 5 | 1 | 18 | 16.7 | 0.242 | 0.3849 | 1310 | 20.1 | 0.009 | 0.515 |
| 5 | 2 | 81 | 27.2 | 0.305 | 0.1932 | 1481 | 19.1 | -0.133 | 0.033 |
| 6 | 1 | 329 | 24.0 | 0.107 | 0.6742 | 1832 | 21.3 | -0.047 | 0.131 |
| 6 | 2 | 237 | 24.9 | 0.064 | 0.8226 | 2003 | 22.3 | -0.055 | 0.324 |
| 7 | 1 | 1 | 100.0 | 3.007 | 0.0614 | 38 | 34.2 | 0.435 |  |
| 7 | 2 | 0 |  |  |  | 33 | 18.2 | -0.091 |  |

### Onaylayıcı özet: ilk yarıda seçilen küme ikinci yarıda tutuyor mu?

| yöntem | k | küme | ilk yarı n / net R | seçim düzeltmeli p (ilk yarı) | ikinci yarı n / net R | perm. p (H2) | aynı kümedeki rastgele net R (H2) | strateji−rastgele p (H2) |
|---|---|---|---|---|---|---|---|---|
| k-means | 4 | 3 | 208 / 0.203 | 0.8729 | 211 / 0.162 | 0.4281 | -0.132 | 0.019 |
| k-means | 6 | 4 | 45 / 0.441 | 0.2621 | 41 / 0.039 | 0.6499 | 0.124 | 0.754 |
| k-means | 8 | 4 | 39 / 0.425 | 0.5314 | 34 / 0.144 | 0.4948 | 0.181 | 0.905 |
| DTW | 4 | 0 | 26 / 0.240 | 0.4982 | 30 / -0.045 | 0.7167 | -0.302 | 0.433 |
| DTW | 6 | 1 | 22 / 0.394 | 0.2373 | 23 / 0.090 | 0.5386 | -0.282 | 0.338 |
| DTW | 8 | 1 | 21 / 0.264 | 0.6334 | 21 / 0.008 | 0.6178 | -0.250 | 0.516 |

### Sayısal özellikler: kazanan (hedef) vs kaybeden (stop)

Zaman aşımları hariç. d = Cohen's d (kazanan − kaybeden), p = Welch; ★ için oran ve Fisher p. Tüm Fib A S1 sinyalleri (tümü).

| özellik | kazanan ort. (n) | kaybeden ort. (n) | d | p |
|---|---|---|---|---|
| düşüş büyüklüğü (ATR) | 6.722 (301) | 6.781 (791) | -0.03 | 0.692 |
| tepki derinliği (fib seviyesi, girişten önce) | 0.520 (301) | 0.506 (791) | +0.11 | 0.109 |
| iki iğne arası mum | 10.668 (301) | 10.388 (791) | +0.05 | 0.474 |
| 1. iğne alt fitili (ATR) | 0.838 (301) | 0.886 (791) | -0.07 | 0.260 |
| 2. iğne alt fitili (ATR) | 1.223 (301) | 1.301 (791) | -0.09 | 0.214 |
| giriş öncesi hacim / önceki 20 mum ort. | 1.019 (301) | 1.035 (791) | -0.02 | 0.689 |
| ★ var (oran) | 0.0% | 0.0% | | 1.000 |

## 5. Çoklu test

Bu görevde **130** strateji testi yapıldı (rastgele kontrolün kendi testleri sayılmadı). Önceki görevler: 84 (Görev 1: 81, Görev 2: 3; etiket analizi henüz çalışmadı). Toplam **214** test. Bonferroni eşiği p < 0.000234. Benjamini–Hochberg FDR %10 tüm 214 p-değeri üzerinde.

Düzeltme iki şekilde yapıldı. **Asıl karar sütunları tek yönlüdür:** soru "hangi sonuç strateji LEHİNE ayakta kalıyor" olduğu için p, `etki` > 0 yönünde tek yönlü alındı (p₁). İki yönlü testte Görev 1'deki ~50 anlamlı KAYIP (sweep/FVG'nin güvenilir şekilde zarar etmesi) BH eşiğini gevşetip zayıf sonuçları da "keşif" gibi gösteriyordu; iki yönlü sonuçlar bilgi için `results/gorev3_testler.csv`'de (`*_2y` sütunları). `etki` > 0 = strateji lehine (net R testlerinde ortalama net R; karşılaştırmalarda strateji − kontrol; zaman testlerinde kümelenme; özelliklerde Cohen d).

- İki yönlü: Bonferroni 49, BH 78 — bunların 47 / 55 tanesi strateji ALEYHİNE (kayıp).
- **Tek yönlü (strateji lehine): Bonferroni p₁ < 0.000234 geçen 2 (bu görevden 2); BH FDR %10 geçen 10 (bu görevden 9).**

Strateji lehine p₁ < 0.05 olan ya da BH'yi geçen bütün testler:

| bölüm | test | etki | p (iki yönlü) | p₁ (lehine) | Bonferroni | BH FDR %10 |
|---|---|---|---|---|---|---|
| 1 zaman | Ljung-Box tümü hepsi (acf1) | 0.335 | 5.255e-48 | 2.627e-48 | ✔ | ✔ |
| 1 zaman | runs tümü hepsi (z<0 = kümelenme) | 11.086 | 1.46e-28 | 7.299e-29 | ✔ | ✔ |
| 2 ana soru | (c) BTC 20g getiri ≤ -5.0% (ilk yarı Q1) tümü | 0.846 | 0.001685 | 0.0008426 | ✘ | ✔ |
| 0 genel | tümü H2 strateji vs aynı an diğer coinler | 0.225 | 0.003008 | 0.001504 | ✘ | ✔ |
| 3 bağımsızlık | tümü günlük ortalama t-testi | 0.187 | 0.004543 | 0.002271 | ✘ | ✔ |
| Görev 1 | Fib A S1 3R (net R) | 0.139 | 0.006249 | 0.003124 | ✘ | ✔ |
| 2 ana soru | (a) BTC 20g getiri ≤ -5.0% (ilk yarı Q1) tümü | 0.487 | 0.006441 | 0.003221 | ✘ | ✔ |
| 2 rejim | mkt_down Q4 H2 strateji vs rastgele | 0.385 | 0.006994 | 0.003497 | ✘ | ✔ |
| 2 ana soru | (c) BTC 1d close<EMA50<EMA200 tümü | 0.970 | 0.007762 | 0.003881 | ✘ | ✔ |
| 2 rejim | atr4h_rank Q2 H2 strateji vs rastgele | 0.454 | 0.008222 | 0.004111 | ✘ | ✔ |
| 2 rejim | funding Q1 H2 strateji vs rastgele | 0.318 | 0.01126 | 0.00563 | ✘ | ✘ |
| 1 zaman | Ljung-Box tümü BNB (acf1) | 0.026 | 0.01572 | 0.007861 | ✘ | ✘ |
| 4 şekil (onaylayıcı) | k-means k=4 seçilen küme H2 vs rastgele | 0.294 | 0.01936 | 0.009678 | ✘ | ✘ |
| 2 rejim | funding Q2 H2 strateji vs rastgele | 0.238 | 0.02269 | 0.01134 | ✘ | ✘ |
| 2 rejim | btc_ema50_200 Q2 H2 strateji vs rastgele | 0.283 | 0.02307 | 0.01154 | ✘ | ✘ |
| 2 rejim | mkt_ret24 Q2 H2 strateji vs rastgele | 0.346 | 0.02368 | 0.01184 | ✘ | ✘ |
| Görev 1 | Fib A S0 3R (net R) | 0.124 | 0.02584 | 0.01292 | ✘ | ✘ |
| 2 ana soru | (b) BTC 20g getiri ≤ -5.0% (ilk yarı Q1) tümü | 0.367 | 0.02668 | 0.01334 | ✘ | ✘ |
| 2 rejim | btc_ret20 Q1 H2 strateji vs rastgele | 0.367 | 0.02668 | 0.01334 | ✘ | ✘ |
| 2 rejim | btc_c_ema50 Q2 H2 strateji vs rastgele | 0.318 | 0.03125 | 0.01562 | ✘ | ✘ |
| Görev 1 | Fib A S2 3R (net R) | 0.106 | 0.03224 | 0.01612 | ✘ | ✘ |
| 4 şekil | k-means k=8 küme 0 H2 perm | 0.260 | 0.0343 | 0.01715 | ✘ | ✘ |
| 2 rejim | btc_c_ema50 Q3 H2 strateji vs rastgele | 0.281 | 0.03435 | 0.01718 | ✘ | ✘ |
| 2 rejim | btc_ret20 Q2 H2 strateji vs rastgele | 0.276 | 0.03831 | 0.01915 | ✘ | ✘ |
| 3 bağımsızlık | tümü gün kümeli SE | 0.139 | 0.04268 | 0.02134 | ✘ | ✘ |
| 2 rejim | er4h Q2 H2 strateji vs rastgele | 0.305 | 0.0444 | 0.0222 | ✘ | ✘ |
| 0 genel | trend filtreli H2 strateji vs aynı an diğer coinler | 0.564 | 0.04963 | 0.02482 | ✘ | ✘ |
| 1 zaman | Ljung-Box trend filtreli hepsi (acf1) | 0.170 | 0.0553 | 0.02765 | ✘ | ✘ |
| 4 şekil | k-means k=6 küme 3 H2 perm | 0.196 | 0.05859 | 0.0293 | ✘ | ✘ |
| 1 zaman | runs trend filtreli hepsi (z<0 = kümelenme) | 1.877 | 0.06046 | 0.03023 | ✘ | ✘ |
| 2 ana soru | (b') BTC 20g getiri ≤ -5.0% (ilk yarı Q1) tümü (aynı coin, sonraki 7 gün) | 0.310 | 0.06133 | 0.03067 | ✘ | ✘ |
| 2 rejim | mkt_down Q3 H2 strateji vs rastgele | 0.292 | 0.06267 | 0.03134 | ✘ | ✘ |
| 2 rejim | btc_c_ema50 Q1 H2 strateji vs rastgele | 0.300 | 0.07144 | 0.03572 | ✘ | ✘ |
| 2 ana soru | (c) BTC 20g getiri ≤ -5.0% (ilk yarı Q1) trend filtreli | 1.608 | 0.07437 | 0.03719 | ✘ | ✘ |
| 3 bağımsızlık | tümü hafta kümeli SE | 0.139 | 0.07472 | 0.03736 | ✘ | ✘ |
| 1 zaman | Ljung-Box tümü LTC (acf1) | 0.097 | 0.07646 | 0.03823 | ✘ | ✘ |
| 4 şekil | DTW k=4 küme 1 H2 perm | 0.133 | 0.08459 | 0.0423 | ✘ | ✘ |
