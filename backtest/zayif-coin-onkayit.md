# Ön kayıt: Zayıf coin short (göreceli zayıflık + düşüş trendi)

Bu belge sonuçlar görülmeden önce yazılır ve commit'lenir. Commit hash'i ve tarihi kanıt olarak kalır. Testten sonra hiçbir kural, eşik ya da parametre değiştirilmez. Yeni fikirler en alttaki "sonraki test" listesine yazılır.

## Hipotez
Son 7 günde BTC'ye göre en çok düşmüş ve kendi düşüş trendi süren coinleri short'lamak, aynı anda rastgele seçilen coinleri short'lamaktan, komisyon ve funding sonrasında daha iyi sonuç verir.

Kaynak: Görev 3'teki yan bulgu. Fib A, aynı anda başka coinlerde açılan short'ları iki yarıda da geçti, ama aynı coinde sonraki haftaki rastgele short'ları geçemedi. Yani avantaj kurulumdan değil, sert düşmüş coini seçmekten geliyor olabilir. Bu fikir o veride görüldüğü için o veri (11 majör, 2020–2026/11) bu testte **kullanılmaz**.

## Kural (dondurulmuş)
- **Evren:** Binance USDT-M perpetual. Her gün, o güne kadarki son 30 günlük ortalama USDT hacmine göre ilk 60 coin. Stablecoin'ler ve en az 90 gündür listelenmemiş coinler hariç. **Sonradan delist edilmiş coinler dahil** (hayatta kalma yanılgısı olmasın).
- **Sinyal zamanı:** Her gün 00:00 UTC.
- **Zayıflık:** Coinin son 7 günlük getirisi eksi BTC'nin son 7 günlük getirisi. En düşük olan **5 coin** seçilir.
- **Trend şartı (lehimize yön):** Son kapanmış 4h mum 4h EMA50'nin altında **ve** 4h EMA50'nin eğimi negatif (şimdiki değer 10 mum önceki değerden düşük). Şartı sağlamayan coin atlanır ve yerine sıradaki geçmez. O gün 5'ten az işlem olabilir.
- **Giriş:** 00:00 UTC'den sonraki ilk 1h mumun açılışında market short.
- **Çıkış:** 72 saat tut. Koruma stop'u giriş + 3×ATR(14, 4h). Aynı mumda stop ve çıkış zamanı çakışırsa önce stop.
- **Üst üste binme:** Bir coinde açık pozisyon varken aynı coine yeni giriş yok.
- **Pozisyon büyüklüğü:** Stop'a değerse hesabın **%1'i** gidecek şekilde.
- **Maliyet:** Gidiş-dönüş %0.10 ve %0.15 (iki senaryo) + gerçek funding geçmişi.

## Karşılaştırmalar (aynı günlerde, aynı çıkış kuralları)
- **K1 (ana kontrol):** Aynı günün evreninden rastgele seçilen 5 coin, aynı trend şartıyla. 1.000 tekrar, ortalaması.
- **K2:** En GÜÇLÜ 5 coin, short (zayıflık sırası bir şey ifade ediyor mu?).
- **K3:** Aynı anda BTC short.
- **K4:** Zayıf 5 coin, trend şartı OLMADAN (trend şartı bir şey katıyor mu?).

## Başarı kriteri (tek ana test)
- Günlük portföy getirisi (o gün açılan işlemlerin ortalama net %'si) üzerinden: **zayıf-5 eksi K1**, tek yönlü t-testi, **p < 0.05**, **ve** zayıf-5'in ortalama net getirisi %0.15 komisyonla **> 0**.
- Bağımsızlık birimi gün. Aynı günün işlemleri tek gözlem sayılır.
- K2, K3, K4 sadece raporlanır, karar vermez.

## İki aşamalı test
- **Test A, hemen (bağımsız coinler, geçmiş veri):** Evrenden **11 majör çıkarılır** (BTC, ETH, SOL, AVAX, LINK, DOGE, ADA, XRP, BNB, LTC, DOT). Kalan coinlerle Ocak 2021 – Kasım 2026. Fikir bu coinlerde hiç görülmedi.
- **Test B, taze veri:** Tam evren (majörler dahil), **15 Aralık 2026'dan itibaren**. Değerlendirme en erken **15 Mart 2027**'de (yaklaşık 90 gün). Kod Test A'dan sonra değişmeden bir GitHub Actions görevinde her gün sinyalleri ve sonuçları kaydeder (sadece kayıt, gerçek işlem yok).
- **Karar:**
  - A geçer, B geçer → edge adayı doğrulandı. Küçük gerçek para ile, %1 riskle başlanabilir.
  - A geçer, B bekliyor → sadece paper trade.
  - A geçmez → fikir kapanır. B yine de kayıt için çalışır, ama karar A'ya göre verilir.

## Raporlanacaklar
- n (işlem ve gün), ortalama net getiri, kazanma %, ortalama tutma süresi, stop olan %, funding'in payı.
- Ana test p değeri. K1–K4 ile karşılaştırma tablosu.
- Equity eğrisi (%1 risk, bileşik) ve max drawdown. En uzun kayıp serisi.
- Yıllara göre tablo (her yıl ayrı).
- Düz Türkçe tek paragraf: kriter geçti mi, geçmedi mi?

## Sonraki test listesi (bu testte DENENMEZ)
- (boş, test sırasında gelen fikirler buraya)
