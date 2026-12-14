## 9. Sonraki testler (çalıştırılmadı)

- Fib A 3R'nin pozitifliği zaman aşımı (10 gün) çıkışlarından geliyor (≈70 işlem, ort. +0.8R) ve isabet oranı adil baza yakın. Bunun gerçek olup olmadığı, **yeni (2026-12 sonrası) veride, hiçbir parametre değiştirilmeden** tek bir önceden kayıtlı test olarak bakılmalı.
- Fib'in gerçek tarayıcı kodu (`trend-tarayici.html`) ile birebir aynı sinyalleri üretip üretmediği: dosya gelince kurulum tanımı karşılaştırılmalı. Bu rapordaki Fib, yazılı tanımın benim yorumum.
- Etiket JSON'u gelince Benziyor/Benzemiyor ayrımı ve permütasyon testi (kod hazır).
- 5m/15m sweep'te brüt isabet adil bazın hafifçe üstünde, ama **rastgele girişler de aynı fazlalığı veriyor** (ör. Sweep 5m S1 3R: %25.86, rastgele %25.78). Bu stratejiye değil, veri/çıkış mekaniğine ait bir özellik. Ayrı incelenebilir, edge sayılmamalı.

## 10. Düz Türkçe özet

**Stop'lar gereksiz yere yakın mı?** Kısmen evet, ama sorunu çözen şey stop'u genişletmek değil. "Boşuna stop" oranları yüksek: Fib %25–50, FVG %40–55, sweep 1h %60–75, 5m %90'a kadar. Ama **aynı ATR-göreli stop/hedefle rastgele zamanda açılan short'larda da neredeyse birebir aynı** (ör. FVG S0 %51.8'e karşı rastgele %56.0, Sweep 5m %92.4'e karşı %92.5). Yani stoplanan işlemin sonra hedefe gitmesi bu kurulumlara özgü değil; fiyatın normal gürültüsü. Stop yok sayıldığında hedefe ulaşan sinyallerin %90'ını içeride tutmak için gereken stop ≈ **4.4–5.4 ATR** (Fib/FVG/1h sweep), 5m sweep'te **~9 ATR**. Bu genişlikte stop RR'yi yok eder.

**Stop büyüdükçe ne oluyor?** Kazanma oranı tam olarak adil bazın yükseldiği kadar yükseliyor (ör. FVG kendi hedef: 1.0×ATR %25.6/25.0 → 2.5×ATR %45.7/45.5; Sweep 15m S0 %33.3/33.3 → S3 %55.4/55.3). Brüt beklenti her stop'ta ≈ 0 kalıyor. Değişen tek şey **komisyon_R**: stop büyüdükçe düşüyor (Sweep 5m 0.68R → 0.24R, FVG 0.096R → 0.038R). Net R bu yüzden "daha az negatif" oluyor ama sıfırı geçmiyor. Geniş stop kaybı azaltıyor, edge yaratmıyor. 5m ve 15m sweep, stop'lar fiyatın ~%0.2–0.4'ü olduğu için komisyonla matematiksel olarak ölü: işlem başına −0.12 ile −0.71R.

**Hangisi komisyon sonrası pozitif, anlamlı ve walk-forward'da tutarlı?** 81 benzersiz testten 16'sı %0.10'da net pozitif (%0.15'te 10). Ayrı p < 0.05 + her iki WF yarısı pozitif + iki komisyonda da pozitif ölçütünü sadece **Fib A, sabit 3R hedef, S0/S1/S2** geçiyor (net +0.11…+0.14R, p(t) 0.006–0.03). Ama:
- Hiçbiri Bonferroni eşiğini (p < 0.00062) geçmiyor. 81 testte şans eseri ~4 tane p < 0.05 beklenir; 3 tane bulundu.
- Brüt isabet adil bazdan anlamlı farklı değil (z 1.34 / 0.27 / −1.01). Kâr, kurulumun hedefi vurmasından değil, 10 günlük zaman aşımında kâra kapanan bir avuç işlemden ve funding'den geliyor. Bu da, test edilen dönemde short tutmanın genel sonucu olabilir.
- 2023'te negatif. BTC ve LTC'de negatif.
- Fib A'nın stop'u (0.886) benim varsayımım; tarayıcıdaki tanım farklı olabilir.

Sweep (tüm zaman dilimleri, filtreli/filtresiz) ve dondurulmuş 1H FVG'de hiçbir stop varyantı net pozitif ve tutarlı değil. FVG'nin kalite metriği (8 mumun tepesine yakın giriş) beklenenin **tersi** yönde, çok zayıf bir korelasyon gösteriyor (r ≈ −0.02). Long ve iki yön birlikte sonuçları da short'tan iyi değil.

**Equity notu:** FVG S3/S4 + 3R ortalamada çok az pozitif (+0.003 / +0.013R, p 0.88 / 0.44). Ama %2 risk ile bileşiklenince 10.6 bin işlemde equity ~10⁻⁵'e çöküyor: oynaklık sürüklemesi (≈ ½·0.02²·Var(R) işlem başına), bu kadar küçük bir ortalamayı tamamen yutuyor. Ortalama R'nin sıfırın biraz üstünde olması büyüme demek değil. Fib varyantlarının equity eğrileri ise 2021–2022 ve 2025–2026'daki birkaç sert düşüş döneminde kazanıp aradaki yıllarda geri veriyor (`equity_curves.png`).

**Sonuç: Bu üç strateji için, test edilen hiçbir stop/hedef kombinasyonunda çoklu karşılaştırmaya dayanıklı bir edge yok.** Fib A + 3R yalnızca "yeni veride önceden kayıtlı tek test" olarak izlenmeye aday; şu haliyle bulunmuş bir edge değil.
