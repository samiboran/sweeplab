# Görev 10 (Efe tarzı K1/K2): kural yorumları

Ön kayıt `onkayit_efe.md` (commit `13256eb`). Bu dosya ve `efe.py`, **hiçbir işlem sonucu hesaplanmadan önce** commit'lendi. Ön kayıttaki hiçbir kural değiştirilmedi. Belgenin söylemediği yerler aşağıdaki gibi sabitlendi.

1. **Veri:** `data/1h_all/<PAIR>.csv.gz` ve `<PAIR>_funding.csv.gz` (zayıf-coin Test A verisi, data.binance.vision, delist edilenler dahil, 2026-11-30 23:00'e kadar). 1h mumlar; 4h mumlar 1h'lerden UTC 4 saatlik bloklarla kurulur.
2. **Evren:** zayıf-coin tanımının aynısı (`zayif-yorumlar.md` §1–2):
   - 30 günlük ortalama USDT hacmi = [T−30g, T) 1h quote volume toplamı / 30, T = günün 00:00'ı.
   - Stablecoin (ad listesi ya da son 30 gün tüm kapanışlar 0,97–1,03) ve coin olmayan kontratlar (`zayif/coin_olmayan.txt`: hisse, ETF, emtia, endeks) çıkarılır. Sonra o gün ilk 60 alınır. **Majörler dahildir** (Test A'daki gibi çıkarılmaz).
   - Ön kayıtta listelenme şartı yok. Zayıf-coin'deki 90 gün kuralı **uygulanmaz**. Yalnızca 30 günlük hacim ortalaması ve indikatör ısınması için coinin kesintisiz listelenme dönemi T'de en az **30 gün** olmalı (7 günden uzun boşluk yeni dönem başlatır).
   - **LITUSDT tamamen hariç** (2021–2023'teki Litentry dahil, sembol bazında).
   - Bir işlem, **giriş anının UTC günü** için coin o günün evrenindeyse geçerlidir.
3. **Dönem:** giriş zamanı 2021-01-01 00:00 – 2026-11-29 23:00 UTC. Son gün, 24 saatlik zaman aşımının Kasım 2026 verisi içinde kalmasını sağlar.
4. **İndikatörler:** EMA `span=n, adjust=False`, coinin ilk mumundan başlar. RSI(14) Wilder (alpha 1/14). "24 mum önceki kapanış" = `c[j−24]`, yalnızca `t[j] − t[j−24] = 24 saat` ise (veri boşluğu varsa sinyal yok). 24 saatlik getiri = `c[j]/c[j−24] − 1`.
5. **K1 trendi:** 1h sinyal mumu j'nin kapanış anında (t[j]+1h) son kapanmış 4h mum; o mumun kapanışı < 4h EMA50 ve EMA50 < 10 4h mum önceki EMA50.
6. **Sinyal ve giriş:** sinyal j mumunun kapanışında değerlendirilir, giriş j+1 mumunun açılışı (E). "Son 24 adet 1h mum" = j−23 … j (sinyal mumu dahil, girişten önceki 24 kapanmış mum); bu 24 mumda veri boşluğu varsa sinyal yok.
   - K1 stop = max(high[j−23..j]) × 1.005, hedef = E × 0.98. K2 stop = min(low[j−23..j]) × 0.995, hedef = E × 1.02.
   - Giriş açılışı stopun ötesindeyse (short'ta E ≥ stop, long'ta E ≤ stop) işlem **açılmaz** (sayısı raporlanır).
7. **Çıkış (24 saat = j+1 … j+24 mumları):**
   - Her mumda önce stop, sonra hedef kontrol edilir (aynı mumda ikisi → stop).
   - İlk mumdan sonra bir mum stopun ötesinde açılırsa çıkış o açılıştandır. Hedefin ötesinde açılırsa çıkış **hedef fiyatından** (iyimser olmamak için).
   - Hiçbiri olmazsa çıkış j+24 mumunun kapanışı. Bu sürede veri biterse son mevcut kapanış (`veri_bitti`).
   - Stop/hedef çıkışının zamanı o mumun açılış saati kabul edilir (funding sayımı için).
8. **Funding:** giriş < t < çıkış zamanı arasındaki ödemeler. Short pozitif oranı alır, long öder. Net = brüt ± funding − gidiş-dönüş komisyon (%0,10 ve %0,15).
9. **Coin başına tek pozisyon:** her kural kendi içinde, sinyaller zaman sırasıyla. Yeni giriş ancak önceki işlemin çıkış mumundan sonraki bir mumda olabilir (çıkış mumunun kapanışında gelen sinyal, sonraki açılışta girebilir). K1 ve K2 birbirini engellemez.
10. **Rastgele kontrol (ana):**
    - Her K1 işlemi için aynı coin, **aynı giriş günü** içinden, K1 trend koşulunun (§5) sağlandığı ve §6'ya göre açılabilen rastgele bir saat seçilir. Aynı çıkış kuralları uygulanır, tek pozisyon kuralı uygulanmaz. 1.000 tekrar.
    - Aynı gün şartı, kontrolü aynı piyasa koşuluna eşler ve günlük eşleştirilmiş test sağlar.
    - Kontrolün günlük değeri = o günkü işlemler için çekilen rastgele işlemlerin ortalaması, 1.000 tekrarın ortalaması.
    - K2 kontrolü: aynı coin, aynı gün, koşulsuz rastgele saat (long, K2 çıkışları).
11. **Ana test (K1, komisyon %0,15):**
    - Günlük değer = o gün açılan K1 işlemlerinin ortalama net getirisi (giriş gününe göre).
    - Fark = K1 günlük − kontrol günlük. Farklara tek yönlü t-testi (H1: fark > 0).
    - **Kriter:** p < 0,05 **ve** K1 günlük ortalamaların ortalaması > 0. İkisi birlikte sağlanırsa geçti.
    - Bilgi amaçlı: tekrar bazlı ampirik p (kontrolün genel ortalamasının K1'e eşit ya da üstünde olduğu tekrarların oranı) ve Newey-West (gecikme 1) p. Karar bunlara göre verilmez.
12. **Ters yön:**
    - K1 sinyallerinde long: aynı giriş, K2 tipi çıkış (+%2 hedef, 24 mum en düşüğü × 0,995 stop, 24 saat).
    - K2 sinyallerinde short: K1 tipi çıkış.
    - Test: günlük ortalama (kural net − ters net), tek yönlü t-testi. Yalnızca rapor.
13. **Kırılımlar (rapor, p-değeri yok):**
    - yıl;
    - BTC 4h trendi: BTCUSDT için §5 koşulu sinyal anında sağlanıyorsa "aşağı", değilse "yukarı";
    - coinin 30 günlük getirisi `c[j]/c[j−720] − 1`, çeyrek sınırları tüm K1 işlemlerinden;
    - funding aralığı: girişten önceki son iki funding zamanı arasındaki fark (8h / 4h / 1h / diğer);
    - hedef −%1 ve −%3 varyantları (aynı stop ve süre).
14. **Equity:** zayıf-coin ile aynı (`zayif.equity`). Hesap etkisi = %1 × net / stop mesafesi, çıkış gününe yazılır, günler bileşik. En uzun kayıp serisi çıkış sırasına göre.
15. **Test sayacı:** p-değeri hesaplanan 4 test eklenir: K1 ana, K2 vs kontrol, K1 ters yön, K2 ters yön. 451 → 455.
16. **Canlı takip:**
    - `efe_b.py` (testten sonra yazılır, çalıştırılmadan önce sabitlenir) her gün 2026-12-15'ten itibaren aynı fonksiyonlarla (`efe.py`) K1/K2 sinyallerini ve 24 saat sonraki sonuçlarını `efe-kayit` dalına yalnızca satır ekleyerek yazar.
    - Efe'nin işlemleri için günde bir kez `https://www.winningcircle.io/api/efe-yolda/okx` okunur.
    - Değerlendirme en erken 2027-03-15.

## 17. Düzeltme (2026-12-14, ilk çalıştırmadan sonra): rastgele kontrolde ileriye bakma

- İlk çalıştırmada (§10) kontrol saatleri, K1 işleminin **aynı giriş günü** içinden çekildi. Bu ileriye bakıyor: K1 günü tanım gereği +%3'lük bir yükselişin olduğu gün. Aynı günün yükseliş öncesindeki saatlerinde açılan rastgele short'lar, sonradan gelecek yükselişi "bilerek" seçilmiş oluyor. Sonuç olarak kontrol yapay olarak kötüleşiyor: ETH'de K1 günlerinde −%0,95/işlem, tüm dönemde −%0,29. K2'de de aynı sorun var (çöküş günü).
- Ön kayıt metni "aynı gün" demiyor ("aynı coin, aynı trend koşulu sağlanan rastgele saatler"). Hata benim yorumumdaydı.
- **Düzeltilmiş kontrol (`CONTROL_MODE = "donem"`):** her K1 işlemi için aynı coin, coinin evrende olduğu tüm test döneminden, K1 trend koşulunun sağlandığı ve açılabilen rastgele saatler (K2: koşulsuz). Çekilen kontrol işlemi eşleştiği K1 işleminin gününe yazılır; günlük test ve kriter aynen uygulanır.
- İlk sonuç (`efe/ozet_v1_ayni_gun_HATALI.*`) kayıtta tutulur ama **geçersizdir**. Karar düzeltilmiş kontrolle verilir. Bu karar sonuç görüldükten sonra alındığı için raporda açıkça belirtilir; kural, eşik ve çıkışlar değişmedi. Test sayacına düzeltilmiş iki kontrol testi de eklenir (455 → 457).
