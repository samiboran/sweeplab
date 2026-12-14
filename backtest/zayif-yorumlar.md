# Zayıf coin short: kural yorumları

Ön kayıt `zayif-coin-onkayit.md` (commit `c7aa841`). Bu dosya, kuralı koda çevirirken gereken yorumları içerir. **Hiçbir işlem sonucu hesaplanmadan önce** commit'lendi. Ön kayıttaki hiçbir kural değiştirilmedi. Belgenin söylemediği yerler aşağıdaki gibi sabitlendi.

1. **Evren:**
   - Kaynak data.binance.vision. Sembol adı `XXXUSDT` olan tüm USDT-M perpetual kontratlar alınır. Vadeliler (`_YYMMDD`) ve `SETTLED` kontratlar alınmaz. Sonradan delist edilenler dahildir.
   - **Stablecoin'ler** iki yolla çıkarılır:
     - ad listesi (USDC, BUSD, TUSD, USDP, FDUSD, DAI, USDE, USD1, PYUSD, EUR, USDBRL, USDEX);
     - o güne kadarki 30 günün tüm 1h kapanışları 0,97–1,03 arasındaysa o gün stabil sayılır.
   - **Coin olmayan kontratlar** (endeks, emtia, hisse, ETF, halka arz öncesi) "coin" değildir, çıkarılır. Liste `zayif/coin_olmayan.txt` dosyasındadır (210 sembol) ve işlem sonucu hesaplanmadan önce yazıldı:
     - (a) objektif kural: ilk mumu 2025-12-01 veya sonrası olan **ve** hafta sonu hacim payı %10'un altında kalan semboller (hisse ve ETF'ler hafta sonu neredeyse hiç işlem görmez; kripto coinlerde bu pay yaklaşık %20–30). 172 sembol;
     - (b) isimden: emtia (XAU, XAG, XPT, XPD, PAXG, XAUT, COPPER, NATGAS, CL, BZ), endeks (DEFI, FOOTBALL, BLUEBIRD, BTCDOM), döviz (USDBRL) ve kuralın sınırında kalan bilinen hisse/ETF adları. 38 sembol.
   - Önce bu çıkarmalar yapılır, sonra ilk 60 alınır. Test A'da 11 majör bu ilk 60'tan çıkarılır, yani günde yaklaşık 49–50 coin kalır.
2. **30 günlük ortalama USDT hacmi:** [T−30g, T) aralığındaki 1h quote volume toplamının 30'a bölümü.
3. **En az 90 gündür listeli:** T − (şu anki kesintisiz listelenme döneminin başı) ≥ 90 gün. 7 günden uzun veri boşluğu yeni bir dönem başlatır (ticker'ın yeniden kullanılması ya da yeniden listeleme durumu).
4. **7 günlük getiri:**
   - T'de ya da T'den önce kapanan son 1h mumun kapanışı, T−7 günün aynı şekilde alınan kapanışıyla karşılaştırılır.
   - Kapanış en fazla 1 gün eski olabilir. Daha eskiyse coin o gün evrene girmez.
   - BTC'nin getirisi BTCUSDT'den alınır. Majör verisi yalnızca bu referans için ve K3 için kullanılır. Test A'da majörlerde işlem açılmaz.
5. **Trend:**
   - 4h mumlar 1h mumlardan UTC 4 saatlik bloklarla kurulur.
   - EMA50: `span=50, adjust=False`, coinin ilk mumundan başlar.
   - Son kapanmış 4h mum, T−4h'te açılan mumdur.
   - Eğim: bu mumdaki EMA, 10 mum önceki EMA'dan düşükse negatif.
6. **ATR(14, 4h):** Wilder yöntemi (alpha = 1/14), son kapanmış 4h mumdaki değer.
7. **Giriş:** 00:00'da açılan 1h mumun açılış fiyatı (sinyal zamanından sonraki ilk mum). O gün 00:00 mumu yoksa coin o gün evrende değildir.
8. **Çıkış:**
   - T'den T+71h'e kadar olan mumlar kontrol edilir. Bir mumun high'ı stopa değerse çıkış stop fiyatındandır.
   - İlk mumdan sonraki bir mum stopun üstünde açılırsa çıkış o mumun açılışındandır.
   - Stop olmazsa çıkış, T+71h'te açılan mumun kapanışıdır (T+72h).
   - Son mumda önce stop kontrol edilir.
   - Tutma süresi içinde veri biterse (delist), çıkış son mevcut kapanıştır ve `veri_bitti` olarak işaretlenir.
9. **Funding:**
   - T < t < çıkış zamanı aralığındaki ödemeler sayılır. Stop çıkışında çıkış zamanı, stop mumunun açılış saati kabul edilir.
   - Short, pozitif funding oranını alır.
10. **Net getiri:** brüt + funding − gidiş-dönüş komisyon (%0,10 ya da %0,15).
11. **Üst üste binme:**
    - Her defter kendi içinde kontrol edilir: ana defter, K1'in 1.000 tekrarının her biri, K2 ve K4.
    - Aynı defterde pozisyonu hâlâ açık olan coin (çıkış zamanı > T) o gün atlanır ve yerine başkası alınmaz.
12. **Ana test:**
    - Günlük portföy getirisi = o gün açılan işlemlerin ortalama net getirisi.
    - Test, ana defterin en az 1 işlem açtığı günlerde yapılır.
    - K1'in günlük değeri: o gün en az 1 işlem açan tekrarların günlük getirilerinin ortalaması.
    - Günlük farklara (zayıf-5 − K1) tek yönlü t-testi uygulanır, komisyon %0,15.
    - "%0,15 komisyonla ortalama net > 0" şartı, aynı günlerdeki **günlük** ortalamaya bakar (bağımsızlık birimi gün). İşlem başına ortalama da raporlanır.
    - Ek bilgi olarak Newey-West (gecikme 3) p değeri de raporlanır, çünkü 72 saatlik pozisyonlar komşu günleri birbirine bağlar. Karar bu p'ye göre verilmez.
13. **Karşılaştırmalar:**
    - K2: en güçlü 5 coin, aynı trend ve üst üste binme kuralıyla.
    - K3: ana defterin işlem açtığı her gün BTC short. Stop ve tutma süresi aynı, trend şartı yok, üst üste binme kuralı yok (ölçüt olarak kullanılır).
    - K4: zayıf 5 coin, trend şartı yok, üst üste binme kuralı var.
14. **Equity:**
    - Her işlemin hesaba etkisi = %1 × net / stop mesafesi. Çıkış gününe yazılır ve günler bileşik toplanır.
    - En uzun kayıp serisi, çıkış zamanı sırasına göre sayılır.
15. **Test A sinyal günleri:** 2021-01-01 – 2026-11-27. Son gün, 72 saatlik pozisyonun Kasım 2026 verisi içinde kapandığı son gündür.
16. **Test B:**
    - Aynı kod (`zayif.py`, çalıştırıcı `zayif_b.py`), tam evren (majörler dahil, BTC de evrende kalır; BTC'nin zayıflığı tanım gereği 0), sinyal günleri 2026-12-15'ten itibaren.
    - data.binance.vision günlük dosyaları gün bittikten yaklaşık 1–2 gün sonra yayınlar. Bu yüzden bir günün sinyali en erken o zaman kaydedilir. Sinyal yalnızca 00:00'dan önceki veriyi kullanır, bu gecikme sonucu etkilemez.
    - `B_sinyal_kaydi.csv` dosyasına yalnızca satır eklenir. Git geçmişi ileriye dönük kaydın kanıtıdır.
    - Sonuçlar her gün yeniden hesaplanır. Funding, aylık dosya yayınlanana kadar 0 sayılır. Değerlendirme gerçek funding ile yapılır.
    - GitHub Actions görevi kodu sabitlenmiş bir commit'ten çalıştırır. Bu commit, Test A'dan önce yapılan commit'tir.
17. **Seed:** K1 tohumu 20261214.
