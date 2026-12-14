# Görev 9: Vaka çalışması: Efe Bulduk'un LIT ve BTC işlemleri. Neye göre giriyor?

**Statü:** Betimleyici vaka çalışması, edge testi değil. n küçük: LIT 24, BTC Efe 3, Oslo Bot 5 işlemde giriş tahmin edilebildi. Rastgeleyle karşılaştırmada p-değeri hesaplanmadı; yalnızca etki büyüklüğü verildi. Test sayacı değişmedi (451). Buradaki her kural **bu veriden türetildi**, yani yalnızca hipotez.

Kod: `vaka_data.py` (veri), `gorev9.py` (analiz), `gorev9_charts.py` (grafikler). Çıktılar `vaka/` klasöründe.

## 1. Netleştirmeler

- **Kaynak liste.** `winningcircle.io` bu oturumun ağ izinlerinde kapalı (proxy 403). Sayfa hiç açılmadı, siteye istek gitmedi. Görevde verilen elle çıkarılmış liste kullanıldı (`vaka/islemler_elle.csv`). Bu yüzden şunlar okunamadı: "işlem daha" ile gelen kartlar, bakiye sütunu, "Profili aç" hedefi, hesap özetlerinin canlı hali.
- **TARİH = çıkış zamanı.** Her işlem için o dakikadaki 5m mumun (±1 mum) çıkış fiyatını içerip içermediğine bakıldı (`vaka/netlestirme_saat.csv`):

  | grup | doğru saat dilimi | çıkış fiyatı mumda | giriş fiyatı mumda |
  |---|---|---|---|
  | "Lighter" etiketli (#1–7) | **UTC** | 6/7 | 3/4 |
  | diğer Efe işlemleri | **UTC+3 (İstanbul)** | 23/25 (%0.3 toleransla 24/25) | 4/25 |
  | Oslo Bot | **UTC+3** | 5/5 | 1/5 |

  Diğer saat dilimlerinde çıkış eşleşmesi 0–9 arasında kalıyor. Giriş fiyatı o anda neredeyse hiç yok, yani tarih giriş zamanı değil.
- **Uyuşmayan iki işlem.**
  - **#2** (LIT long, çıkış 3.837): o saatte Binance 3.65–3.66'da işlem görüyor (%4 fark). Muhtemelen elle okuma hatası ya da farklı bir saat.
  - **#43** (BTC long, "Kısmi kapanış", çıkış 64,344): yazılı saatte BTC 41–45k aralığında. 64,344 en son 18–23 Kasım'da görülmüş. Kart muhtemelen daha önceki bir kısmi kapanışı, son güncelleme tarihiyle gösteriyor.
  - İkisi de bağlam analizinden çıkarıldı.
- **Borsa ve fiyat verisi.**
  - Fiyat verisi Binance USDT-M perp'ten (LITUSDT, BTCUSDT; 5m/15m/1h/4h, 2026-07-01 → 2026-12-13; funding Kasım sonuna kadar). OKX ve Lighter bu oturumdan erişilebilir değil.
  - Eşleşen çıkışların ortancası Binance mum aralığının içinde, fark 0. Tek istisna #25: %0.29 dışarıda, borsa farkı düzeyinde. Lighter dönemi için ayrı bir fark görülmedi (#2 hariç).
- **Giriş zamanı yok, iki sınırla tahmin edildi.**
  - *Son dokunuş:* çıkıştan geriye bakınca giriş fiyatına dokunan son 5m mum. Bu en kısa tutma süresini verir. Bağlam özelliklerinde ana sürüm budur.
  - *İlk dokunuş:* aynı hesap/coin'in bir önceki çıkışından (en fazla 7 gün geri) sonra giriş fiyatına ilk dokunan mum. Bu en uzun tutma süresini verir ve aynı coin'de tek pozisyon varsayar.
  - Fiyat girişe çoğunlukla 48 saat içinde birçok kez dokunmuş (ortanca 9 ayrı dokunuş). Giriş anı belirsiz, sonuçlar iki sınırla birlikte verildi.
  - **Önemli:** "Son dokunuş"ta MAE tanım gereği 0 çıkar (fiyat giriş seviyesine bir daha dönmemiştir). Bu yüzden MAE yalnızca "ilk dokunuş" sınırında anlamlı ve o da üst sınırdır.
- **Kaldıraç** = PnL% / fiyat hareketi%. **Marj** = PnL$ / PnL%. Dönemler net ayrılıyor:

  | dönem | işlemler | kaldıraç | marj |
  |---|---|---|---|
  | Lighter (6–11 Eki) | #1–5 | ≈1x (#5: 4.7x) | 7.6k–15k $ |
  | 20 Eki – 9 Kas | #8–24 | ≈3x (2.83–2.99) | 1.7k–12.6k $ |
  | 11 Kas – 1 Ara | #25, 30, 31, 37, 40–42 | ≈10x (8.8–10.0) | 250–2.25k $ |
  | istisnalar | #26 BTC long 71x (marj 50$, "deneme"), #27/#36 BTC ≈3x, #43 ≈5x, #44 LIT ≈3x, açık BTC long ≈1x | | |
  | Oslo Bot | 5 işlem | 32–43x | ≈750 $ sabit (O5: 619 $) |

  Kaldıraçların tam sayılara (3x, 10x) bu kadar yakın çıkması, PnL%'nin marj üzerinden hesaplandığını gösteriyor. Komisyon yüzünden değerler biraz aşağı kayıyor (2.99 gibi).
- **Bakiye sütunu.** Elle çıkarılan listede yok, tutarlılığı kontrol edilemedi. Özet satırı: Efe toplam değer 38,603 $ (+8,603 $, +%28.7); Oslo Bot 10,363 $ (+%3.6).

## 2. İşlem tablosu ve bağlam

Tam tablo `vaka/islemler_baglam.csv` dosyasında (her özellik `_ilk` ekiyle ikinci sınırda da var). Özet:

| hesap | coin | yön | n | kaldıraç (ort.) | hareket % (ort.) | tutma sa (son–ilk) | MAE ATR (ilk, üst sınır) | MFE ATR | alınan / MFE |
|---|---|---|---|---|---|---|---|---|---|
| Efe | LIT | SHORT | 15 | 3.0 | 2.18 | 1.0 – 9.3 | 0.78 | 1.15 | 0.84 |
| Efe | LIT | LONG | 9 | 3.0 | 0.83 | 0.0 – 2.8 | 0.64 | 0.00 | 0.86 |
| Efe | BTC | LONG | 2 | (2.8 / 71) | 0.58 | 1.7 – 45.7 | 7.4 | 0.81 | 0.37 |
| Efe | BTC | SHORT | 1 | 2.9 | 1.37 | 7.6 – 9.1 | 0.49 | 2.34 | 0.93 |
| Oslo | BTC | LONG | 3 | 31.9 | 0.15 | 1.6 – 14.8 | 2.70 | 0.00 | 0.37 |
| Oslo | BTC | SHORT | 2 | 39.5 | 0.76 | 2.4 – 76.9 | 4.51 | 2.48 | 0.83 |

- **Kademeli giriş yok** (`vaka/kademeli_kontrol.csv`). 5–7 Kasım short'ları (#17 3.36 → #18 3.42 → #19 3.48 → #20 3.48 → #21 3.52) ardışık, her biri kârla kapanmış. Bir sonrakinin giriş fiyatı önceki açıkken görülmüş olsa da kayıtlarda her işlem ayrı bir kâr olarak duruyor; ortalama maliyet düşürme izi yok. Bunlar yükselen fiyatta her yeni tepeye açılan **ayrı tepki short'ları**. Aynı örüntü 9 Kasım long'larında da var (#22–24, 3.01–3.045).
- **Çıkışlar.** Fiyat hareketi küçük ve tutarlı: LIT short ortanca %2.2, LIT long %0.8. Çıkışların çoğu yuvarlak bir seviye (0.1 adımı), 1h EMA20/50 ya da son swing low'un 0.3 ATR yakınında. Sabit bir yüzde yok. MFE'nin ortanca %84–86'sını alıyor, yani tepkinin ucuna yakın çıkıyor.
- **Stop izi.** En kötü durumda bile LIT'te kaldıraçlı MAE çoğunlukla marjın %3–40'ı. Hiçbir işlem stop'la kapanmamış (Efe'nin listedeki tek zararı #43). Bu, stop'un ya geniş ya da hiç olmadığını düşündürüyor; listeden kesin söylenemez.
- **Funding** giriş anlarında pratikte 0 (LIT ±%0.005). Bir rol oynamıyor.

## 3. LIT tarzı, BTC tarzı ve farkları

**LIT (24 işlem):**
- **Tepki işlemcisi (mean reversion), iki yönlü.** Short'lar yükselişlerin tepesinde, long'lar sert düşüşlerin dibinde açılıyor. Dönem boyunca LIT 3.8'den 1.8'e düşerken short'ların neredeyse tamamı düşüş trendi içindeki yukarı tepkilere açılmış. Long'lar da sert düşüş sonrası dipte.
- **Bizim trend filtremizle ters.** Short'larının **hiçbiri** trend-short filtresinden geçmiyor (0/15). Short anında fiyat 1h EMA50'nin üstünde: son dokunuşta 15/15, ilk dokunuşta 12/15.
- Kısa tutuyor (saatler), küçük hareket alıyor (%1–3), kaldıracı dönemlere göre basamaklı artırmış (1x → 3x → 10x).
- Seans olarak belirgin bir tercih yok: ABD 11, gece 6, Asya 4, Avrupa 3 (rastgeleye yakın).

**BTC (Efe, 3 işlem; #43 ve açık pozisyon hariç):**
- Davranış daha dağınık ve tutarsız:
  - #26: 71x'lik 50 $'lık deneme long.
  - #27: 3x short.
  - #36: 3x long.
  - #43: 5x büyük long. Sert düşüşte (69.6k → 64.3k kısmi kapanış) −2,006 $ zarar; listedeki en büyük zarar ve tek stop/kapanış izi.
  - Açık long: 55.5k'dan yaklaşık 1x, şu an −%14.8.
- **Fark:** BTC'de trend tersine, düşen piyasada long'da kalma eğilimi var (iki büyük long da düşüş trendinde). LIT'teki "küçük al, çık" disiplini BTC'de görülmüyor. n=3 ile bu yalnızca izlenim.

**Efe ve Oslo Bot karşılaştırması:**
- **Bot sabit kurallı görünüyor:** her işlemde marj yaklaşık 750 $, kaldıraç 32–43x.
- **Davranış:** Ekim'in ilk yarısında yalnızca BTC işlemiş. Long'lar düşüşten sonra (1h RSI 33–50), short'lar küçük tepkilerde. Hareketler çok küçük (%0.15–0.8).
- **Efe'yle ortaklıklar:** O da bir tür tepki işlemcisi, ama Efe'den çok daha yüksek kaldıraç ve çok daha küçük hedeflerle çalışıyor.
- **Bot'un tek zararı O2:** −%0.74 fiyat hareketi, marjın %32'si. MAE üst sınırı marjın %59–117'si; bu, stop'un çok uzak ya da hiç olmadığını düşündürüyor.
- **Sonuç:** Bot ile insan aynı kuralları uyguluyor görünmüyor. Ortak olan tek şey "hareket sonrası tersine giriş".

## 4. Rastgeleye göre belirgin farklar

Karşılaştırma `vaka/rastgele_karsilastirma.csv` dosyasında. Aynı coin için 1 Ekim – 13 Aralık arasından rastgele 1000 an seçildi (seed 9090).
- **AUC:** Efe'nin değerinin rastgele bir andan büyük olma olasılığı. 0.5 fark yok demek; 0.75 üstü ve 0.25 altı "belirgin" sayıldı.
- Aşağıdakilerin hepsi **her iki giriş sınırında da** aynı yönde.

| grup | özellik | Efe ortanca (son / ilk) | rastgele | AUC (son / ilk) |
|---|---|---|---|---|
| LIT SHORT (15) | fiyat − 4h EMA200 (ATR) | 0.16 / 0.17 | −3.36 | 0.88 / 0.86 |
| | fiyat − 4h EMA50 (ATR) | 1.44 / 1.59 | −1.29 | 0.87 / 0.84 |
| | fiyat − 1h EMA200 (ATR) | 2.42 / 2.96 | −2.67 | 0.86 / 0.85 |
| | 96 mumluk aralıktaki konum | 0.74 / 0.75 | 0.33 | 0.85 / 0.81 |
| | 4h EMA50 eğimi (ATR) | 0.26 / 0.16 | −0.26 | 0.84 / 0.82 |
| | 1h EMA50 üstünde | %100 / %80 | %36 | — |
| | 4h EMA200 üstünde | %60 / %60 | %6 | — |
| | son 24 saat getirisi | +%3.4 / +%4.2 | −%0.95 | 0.76 / 0.69 |
| LIT LONG (9) | fiyat − 1h EMA50 (ATR) | −2.80 / −4.20 | −0.73 | 0.22 / 0.13 |
| | 24 mumluk aralıktaki konum | 0.14 / −0.08 | 0.41 | 0.22 / 0.12 |
| | son 24 saat getirisi | −%7.1 / −%8.3 | −%0.95 | 0.19 / 0.15 |
| | RSI 1h | 34 / 32 | 47 | 0.20 / 0.23 |
| | son swing high'a uzaklık (ATR) | 2.9 / 4.0 | 1.7 | 0.75 / 0.79 |
| | 4h EMA50 üstünde | %0 / %0 | %25 | — |

**Fark çıkmayanlar:**
- FVG içinde olma (LIT short'larda 1h ayı FVG %0–7, rastgele %6)
- swing süpürmesi (iki sınırda tutarsız)
- yuvarlak seviyeye yakınlık
- hacim oranı
- funding
- BTC'nin 4 saatlik getirisi

BTC grupları (n 3 ve 5) çok küçük; tabloda yok, CSV'de var.

**Bizim dondurulmuş kurallarla örtüşme** (`vaka/strateji_ortusme.csv`; sinyal, giriş aralığının ±2 saati içinde; long'lar için aynalanmış veri):

| kural | LIT short (15) | LIT long (9) | BTC Efe (3) | Oslo (5) |
|---|---|---|---|---|
| 1H FVG | 3 (#14, #30, #31) | 2 (#1, #5) | 0 | 3 |
| Fib A / B / C | 0 | 1 (#44, üçü birden) | 0 | 0 |
| dip tuzağı | 3 (#14, #15, #18; filtreli yalnızca #14) | 1 (#44) | 1 (#26) | 0 |
| trend-short filtresi | **0** | — | 0 | 0 |
| hiçbiri | 9 | 6 | 2 | 2 |

Girişlerin çoğu (19/32) bizim hiçbir kuralımıza uymuyor. Kuralların bu dönemdeki sinyal sayısı `vaka/ozet.json` dosyasında; örneğin LIT'te 106 1H FVG sinyali var, yani rastgele çakışma oranı da yüksek. Trend filtresi ise tam tersini istiyor.

## 5. "Neye göre giriyor?" en iyi tahmin (bu veriden türetildi, doğrulanmadı)

| # | kural taslağı | açıkladığı (son / ilk dokunuş) | rastgele anlarda sağlanma |
|---|---|---|---|
| K1 | **Short:** fiyat 1h EMA50'nin üstünde VE son 24 mumluk aralığın üst yarısında (düşüş trendi içindeki tepkiyi sat) | LIT 11/15 / 10/15; BTC 1/1 | %31 |
| K2 | **Long:** fiyat 1h EMA20'nin altında VE son 24 saat getirisi < −%3 (sert düşüşün dibini al) | LIT 8/9 / 8/9; BTC 0/2 | %35 |
| K3 | **Çıkış:** küçük hedef (%1–3), en yakın yuvarlak seviye / 1h EMA / önceki swing low; tepkinin ~%85'i alınıyor; saatler içinde kapanış | LIT'te 24 işlemin 17'si bu seviyelerin 0.3 ATR yakınında | — |
| K4 | **Boyut:** coin başına tek pozisyon; ortalama maliyet düşürme yok; kaldıraç dönem dönem sabit (3x, sonra 10x) | 24/24 LIT işleminde tek pozisyon varsayımıyla çelişki yok | — |
| K5 | **BTC'de farklı:** düşen piyasada büyük, uzun tutulan long (stop yok gibi) | 2/3 (#43, açık pozisyon; #36 küçük) | — |

Uyarı: K1 ve K2 rastgele anların da üçte birinde sağlanıyor. Yani bunlar Efe'nin girişlerini **ayırt etmiyor**, sadece **içeriyor**. Asıl giriş kararı muhtemelen bu kaba koşulların içinde göze dayalı (15m mum yapısı, ani hareketin sönmesi) ve elimizdeki verilerle tanımlanamıyor. Sonuçlarda hayatta kalan seçimi de var: liste bir "kazanan" vitrin sayfasından ve neredeyse tamamı kârlı işlem (zararlı tek kapanış #43).

## 6. Sonraki test hipotezleri (burada test edilmedi; ön kayıtla, başka coinlerde ve taze veride)

1. **Düşüş trendinde tepki short'u (K1):** 4h EMA200 altındaki coinlerde fiyat 1h EMA50 üstüne çıkıp 24 mumluk aralığın üst %25'ine ulaşınca short. Hedef en yakın 1h EMA50 / %2, süre ≤ 24 saat. Bizim trend filtresinin **tersi**; ikisi aynı veride karşılaştırılmalı.
2. **Sert düşüş sonrası dip long'u (K2):** 24 saatte < −%5 ve 1h RSI < 35 iken long, hedef %1, süre ≤ 6 saat. Görev 8'deki "zayıf coin sıkışması" ile çakışma kontrol edilmeli.
3. **Küçük hedef + geniş stop profili:** K1 için 1×ATR hedef ile 3×ATR ve 5×ATR stop arasında kazanma oranı ile beklenen değer karşılaştırması. Vitrindeki %95 kazanma oranının ardında büyük ama seyrek zararlar olup olmadığı görülür.
4. **Funding'siz kısa tutma:** K1/K2 işlemlerini bir sonraki funding'den önce kapatmak (Görev 8 H-varyantlarıyla aynı kural).
5. Sitenin tam listesi (bakiye ve "işlem daha" kartları) erişilebilir olursa: zarar eden işlemlerin oranı ve büyüklüğü. Hayatta kalan seçiminin ölçüsü budur.

## Grafikler

- `vaka/LIT_1h.png`, `vaka/BTC_1h.png`: tüm dönem, EMA20/50/200. Long ▲ yeşil, short ▼ kırmızı, ok girişten çıkışa; Oslo Bot kare ve kesik ok.
- `vaka/islem_<no>.png`: her işlem için 15m yakın plan, girişten 48 mum önce ile çıkıştan 24 mum sonrası arası. Kırmızı/yeşil dikey çizgi son dokunuş girişi, gri kesik çizgi en erken olası giriş (pencerenin içindeyse).

## Gerçek saatlerle (Görev 10 / adım 0)

**Kaynak.**
- Ekteki `efe_islemler_okx.csv` bu oturuma ulaşmadı (ek klasörü boş).
- Aynı veri, herkese açık sayfanın kendi veri adresinden (`/api/efe-yolda/okx`) alındı. Okuma, `efe-b` görevinin GitHub Actions'taki ilk çalıştırmasında yapıldı (2026-12-14 14:18 UTC, tek istek). Ham yanıt `vaka/okx/efe_api_2026-12-14.json` ve `efe-kayit` dalında.
- `history` alanında 50 kapanmış işlem var: 44 manuel + 6 bot. Her `id` = `hesap:posId:açılış ms:kapanış ms` (UTC), kaldıraç ve `partial` alanlarıyla. Tablo: `vaka/okx/efe_islemler_okx.csv`.
- **Lighter işlemleri** (7 kayıt, sitede elle girilmiş, `source: manual`): açılış saati yok, ayrı tutuldu. Sitedeki kapanış saatleri UTC+3 varsayımıyla kaydedilmiş. Fiyat verisi ise (yukarıdaki netleştirme) bu saatlerin UTC olduğunu gösteriyordu; o tespit geçerli.
- OKX işlemlerinin kapanış saatleri, yukarıdaki UTC+3 tespitiyle birebir aynı.
- Kod: `gorev9_okx.py`. Çıktılar `vaka/okx/` altında (`okx_baglam.csv`, `okx_rastgele_karsilastirma.csv`, `okx_taslak_kurallar.csv`).

**En önemli düzeltme: Efe kademeli giriyor (ortalama maliyet).**
- `avgPx` pozisyonun ortalama fiyatı. Açılış anındaki piyasa fiyatıyla karşılaştırınca fark büyük:
  - LIT short'larının 12/15'inde ortalama, açılış fiyatının %0,5'ten fazla üstünde (ortanca +%1,3; 20 Ekim short'unda +%13,6: piyasa 3,21'de açıldı, ortalama 3,64).
  - LIT long'larının 4/6'sında ortalama altta (−%0,6 ortanca, en fazla −%3,0).
  - BTC long'larında −%5,1 ve −%5,4.
- Yani Efe ilk girişten sonra fiyat aleyhine gittikçe **ekliyor**.
- Görev 9'daki "kademeli giriş yok" sonucu yanlıştı. "Son dokunuş" yöntemi tek bir giriş fiyatı varsaydığı için bunu göremiyordu.

**LIT, gerçek açılış saatleriyle** (bağlam açılış anındaki piyasa fiyatıyla; MAE/MFE ortalama fiyata göre, açılıştan kapanışa 5m mumlarla):

| | short (15) | long (6) |
|---|---|---|
| tutma süresi (ortanca) | 8,2 sa | 1,7 sa |
| fiyat hareketi (ortanca) | %2,2 | %2,2 |
| MAE (ortanca) | %1,8 (marjın %6'sı) | %1,4 (marjın %5'i) |
| en kötü MAE | %9,4 (20 Eki, 3x: marjın %28'i) | %3,1 (21 Kas, 10x: marjın %30'u) |
| alınan / MFE | 0,77 | 0,65 |

**Rastgele anlara göre** (aynı 1000 rastgele an, AUC):

- **Short'lar:**
  - fiyat 1h EMA50 üstünde %93 (rastgele %36), 4h EMA50 üstünde %67 (%25);
  - 96 mumluk aralıkta 0,72 (0,33; AUC 0,82);
  - RSI 1h 58 (47; AUC 0,75);
  - son 4 saat +%1,8 (AUC 0,73).
  - Görev 9'daki tablo gerçek saatlerle de doğrulandı: **düşüş trendindeki tepkiye short**.
- **Long'lar, öncekinden daha net:**
  - 1h EMA50'nin 3,5 ATR altında (AUC 0,08);
  - 24 mumluk aralığın dibinde (−0,03; AUC 0,07);
  - RSI 15m 30 (AUC 0,07);
  - son 4 saat −%4,2, son 24 saat −%7,9;
  - hacim 2,0x (AUC 0,79).
  - **Sert düşüşte, hacimli dipte long.**

**Taslak kurallar (rapor9 §5), gerçek saatlerle:** taslak K1 LIT short'larının 11/15'ini, taslak K2 LIT long'larının **6/6**'sını içeriyor. BTC'de taslak K2 0/3.

**Görev 10'un dondurulmuş K1/K2'si Efe'nin LIT girişlerinde** (betimsel; LIT test dışı):

| kural | aynı yönde sinyal, açılıştan önceki 3 saatte | 24 saatte |
|---|---|---|
| K1 (short) | 1/15 | 4/15 |
| K2 (long) | **4/6** | 5/6 |

K2, Efe'nin LIT long zamanlamasını yakalıyor. K1 ise short'larının çoğunu kaçırıyor: Efe'nin short'ları çoğunlukla 24 saatte +%3 şartını sağlamayan, daha küçük tepkilerde.

**BTC long (69.662, 5x, kısmi kapanış).**
- Gerçek açılış **2026-11-12 09:12 UTC**. O anda piyasa 73.420'de. 69.662 bir ortalama: düşüşte eklenmiş.
- Kapanış kaydı 2026-12-05 10:33 UTC, ortalama kapanış 64.344. O anda piyasa ≈ 43–44k, yani kısmi kapanışların çoğu daha önce yapılmış; 64.344 bunların ortalaması.
- **En kötü gerçekleşmemiş zarar** (açılış–kapanış arası en düşük 41.689,5; 4 Ara 23:05 UTC): ortalamaya göre fiyat **−%40,2**; 5x ile marjın **−%201**'i.
  - Tüm 37,45 kontrat (0,3745 BTC, ≈ 26.090 $) o anda açıksa zarar ≈ **−10.480 $**. Bu, manuel hesabın 30.000 $'lık başlangıcının **≈ %35**'i (toplam 40.000 $ başlangıcın %26'sı).
  - Pozisyonun ne kadarının o anda açık olduğu kayıtta yok, bu yüzden bu bir üst sınır.
- 5x izole marjla bu pozisyon −%20'de (≈ 55.730) tasfiye olurdu; o seviye ilk kez 21 Kasım 04:05 UTC'de görüldü. Pozisyonun 5 Aralık'a kadar yaşaması **çapraz marj** gösteriyor.
- Hâlâ açık ikinci bir BTC long var: ortalama 55.460, 5x, 8,57 kontrat; okuma anında −739 $.

**Oslo Bot (6 işlem; listede olmayan 19 Ekim short'u dahil):**
- 40x kaldıraç, açılışta piyasa fiyatından sapma yok (±%0,03). Bot ekleme yapmıyor.
- Tutma 0,1–74 saat, MAE marjın %8–117'si. Yüksek kaldıraçlı, stop'u uzak ya da hiç olmayan bir bot.

**Değişen sonuçlar:**
- (1) Kademeli giriş var. Bu, Görev 9 §2 ve K4'ü düzeltiyor.
- (2) Tutma süreleri "son dokunuş" alt sınırından uzun (LIT short ortanca 8 sa).
- (3) Long'ların "sert düşüşte dip" profili daha belirgin.
- Görev 10'un dondurulmuş K1/K2'si değişmedi. **Ortalama maliyetle ekleme**, sonraki test listesine yeni bir aday olarak yazıldı (rapor10 §6).
