"""Claude's visual checklist for the Görev 7 dip-trap charts (after the k > wick-2 bar fix).
Written from the review PNGs (chart ends at the entry bar, no outcome), then compared with dip_sayisal.json.
id: (overall, why, {item: (verdict, note)}); unlisted items 1–9 = 'uyuyor'.
Items: 1 1. dip fractal w=5 | 2 sahte kırılım 4–24 mum, kesin altında | 3 geri alım ≤2 mum | 4 tepki ≤30 mum, iğneden sonra dokunma |
       5 ret kapanışı seviyenin altında | 6 2. iğnenin altına inilmedi | 7 4h short | 8 1h short | 9 stop/hedef | 10 genel benzerlik."""
V = {
 "20f1741f9d": ("evet", "düşüş sonrası sıkışmada dip, daha aşağı iğne, BB ortaya tepki ve belirgin kırmızı ret mumu", {}),
 "59d101bfce": ("kısmen", "2. iğne dibin ancak 0.11×ATR altında; tepki tek mum, uzun yatay bölgenin içinde",
                {"2": ("uyuyor", "kırılım çok sığ")}),
 "cca37ca32f": ("kısmen", "giriş mumu güçlü yeşil, FVG alt kenarının yalnızca 0.02×ATR altında kapanıyor; gözle bir ret yok",
                {"5": ("uyuyor", "kapanış seviyenin hemen altında, ret görünmüyor")}),
 "c462355272": ("kısmen", "tek mumluk sert iğne + sert yükseliş + sert ret; stop çok geniş (%5.5)",
                {"9": ("uyuyor", "stop ret mumunun tepesi + 0.25×ATR; oynak mum yüzünden çok geniş")}),
 "0deebfffdc": ("evet", "net dip, 22 mum sonra daha derin iğne, BB ortaya tepki ve ret; 4h EMA yeni dönmüş",
                {"7": ("uyuyor", "4h EMA50 eğimi yeni negatife dönmüş")}),
 "00c2438e77": ("evet", "düşüş trendinde dip, iğne, BB ortaya dokunup altında kapanış", {}),
 "b7111e141a": ("kısmen", "görünür bir tepki yok: fiyat yatay giderken BB orta bant fiyatın üstüne indi",
                {"4": ("uyuyor", "dokunma, fiyatın yükselmesinden değil bandın inmesinden")}),
 "db396ada4a": ("kısmen", "uzun iğne ve geri alım güzel; ret kapanışı orta bandın yalnızca 0.02×ATR altında",
                {"5": ("uyuyor", "çok zayıf ret")}),
 "a5b64ecebc": ("evet", "sert düşüş sonrası dip, daha aşağı iğne, BB ortaya kadar tepki, altında kapanış", {}),
 "939287c2e3": ("kısmen", "1h şekil uygun; 4h bağlamda EMA50 uzun süre yükselmiş, eğim yeni negatif",
                {"7": ("uyuyor", "4h düşüş bağlamı zayıf")}),
 "cfba2aed2c": ("evet", "iğne, güçlü yeşil tepki mumu orta banda, ardından kırmızı ret", {}),
 "21fcc6aa5e": ("evet", "dip, iğne, orta banda tepki ve büyük kırmızı ret (−1.1×ATR)", {}),
 "d54783ec82": ("kısmen", "tepki çok küçük: orta bant fiyatın üstüne indi, giriş mumu yeşil ve bandın hemen altında",
                {"4": ("uyuyor", "zayıf tepki"), "5": ("uyuyor", "zayıf ret")}),
 "e25436cfdb": ("kısmen", "2. iğne dibin yalnızca 0.05×ATR altında; ret kapanışı 0.06×ATR",
                {"2": ("uyuyor", "kırılım çok sığ"), "5": ("uyuyor", "zayıf ret")}),
 "a9313c1193": ("kısmen", "1h fiyat uzun süredir EMA50 çevresinde yatay; düşüş trendi içindeki bir dip gibi görünmüyor",
                {"8": ("uyuyor", "kural sağlanıyor ama 1h görünüm yatay")}),
 # ---- near misses
 "afb0455f24": ("kısmen", "şekil kabul edilenlerle aynı; yalnızca giriş 1h EMA50'nin 0.03×ATR üstünde",
                {"8": ("uymuyor", "giriş 1h EMA50'nin hemen üstünde")}),
 "fd9e314afd": ("evet", "gözle en temiz dip tuzağı örneklerinden; yalnızca iğne 26 mum sonra geldi",
                {"2": ("uymuyor", "iğne 1. dipten 26 mum sonra (kural ≤24)")}),
 "b5cde099ec": ("hayır", "giriş mumu orta bandın üstünde kapanıyor; ret yok, kural doğru eliyor",
                {"5": ("uymuyor", "kapanış orta bandın 0.10×ATR üstünde")}),
 "31f15f2a66": ("hayır", "fiyat FVG'nin içine yeşil mumla giriyor; ret yok, kural doğru eliyor",
                {"5": ("uymuyor", "kapanış FVG alt kenarının 0.04×ATR üstünde")}),
 "80ecdb8bda": ("hayır", "orta bant/FVG bölgesinde kapanış; ret yok",
                {"5": ("uymuyor", "kapanış seviyenin 0.08×ATR üstünde")}),
}
