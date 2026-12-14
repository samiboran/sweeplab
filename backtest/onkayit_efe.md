1. Ön kayıt (önce commit, sonra test)
Bu bölümü `onkayit_efe.md` olarak değiştirmeden commit'le, hash'i raporla. Test ondan sonra çalışır.
Kural K1: Düşüş trendinde tepki short'u (ana test)

* Trend: son kapanmış 4h mum 4h EMA50 altında ve 4h EMA50 şu an 10 mum öncekinden düşük.
* Tepki: 1h kapanış 1h EMA50'nin üstünde ve 1h kapanış, 24 mum önceki kapanıştan en az +%3 yukarıda.
* Giriş: sonraki 1h mumun açılışında short.
* Hedef: girişten −%2. Stop: son 24 adet 1h mumun en yükseği × 1.005. Zaman aşımı: 24 saat. Aynı mumda stop ve hedef değerse önce stop.
* Coin başına aynı anda tek pozisyon.

Kural K2: Sert düşüş sonrası dip long'u (ikincil test)

* 1h kapanış 1h EMA20'nin altında ve 24 saatlik getiri ≤ −%7 ve RSI(14, 1h) ≤ 35.
* Giriş: sonraki 1h açılışta long. Hedef: +%2. Stop: son 24 adet 1h mumun en düşüğü × 0.995. Zaman aşımı: 24 saat.

Evren ve dönem

* Binance USDT-M perp, her gün o güne kadarki 30 günlük ortalama hacme göre ilk 60 coin. Stablecoin, hisse, ETF ve emtia kontratları hariç. Delist edilen coinler dahil. Ocak 2021 – Kasım 2026, 1h veri (Görev zayıf-coin A'daki veri tekrar kullanılabilir).
* LIT bu testte hariç. Kurallar LIT işlemlerinden türetildi.

Maliyet

* Gidiş-dönüş %0.10 ve %0.15, artı gerçek funding geçmişi.

Kontroller

* Rastgele kontrol (ana): aynı coin, aynı trend koşulu sağlanan rastgele saatler (K1 için 4h trend aşağıyken, K2 için koşulsuz), aynı çıkış kuralları, 1.000 tekrar.
* Aynı sinyal anlarında ters yön (K1 sinyalinde long): kural gerçekten yön bilgisi taşıyor mu?

Başarı kriteri (tek ana test, K1)

* Gün bazında ortalama net getiri (o gün açılan K1 işlemlerinin ortalaması): K1 eksi rastgele kontrol, tek yönlü t-testi, p < 0.05, ve K1 ortalama net getirisi %0.15 komisyonla > 0.
* K2 ve diğer kırılımlar sadece raporlanır.

Raporlanacak kırılımlar (karar vermez)

* Yıllar, BTC 4h trendi (aşağı/yukarı), coinin 30 günlük getiri çeyreği (zayıf coin mi?), funding aralığı (8h/4h/1h).
* Hedef varyantları −%1 ve −%3 (sadece rapor).
* %1 risk ile bileşik equity eğrisi, max drawdown, en uzun kayıp serisi.
* Toplam test sayacını güncelle.
