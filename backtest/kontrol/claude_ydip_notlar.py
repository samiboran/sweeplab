"""Claude's visual checklist for the Görev 7 E6 "yavaş dip" charts (10 slowest-quartile + 5 sharpest-quartile signals).
Written from the review PNGs (chart ends at the last closed bar before the limit fill, no outcome), then compared with
ydip_sayisal.json. Question asked of each chart: is this a light double bottom at the end of a SLOW decline, price coming
back up into the bearish FVG above? id: (overall, why, {item: (verdict, note)}); unlisted items 1–9 = 'uyuyor'.
Items: 1 1. dip fractal w=5 | 2 2. iğne 4–24 mum, kesin altında | 3 geri alım ≤2 mum | 4 FVG dolmamış, ≥0.05×ATR |
       5 FVG'ye ilk dokunuş, iğneden ≤30 mum | 6 iğnenin altına inilmedi | 7 4h+1h short | 8 düşüş hızı (yavaş mı?) |
       9 en büyük tek mum | 10 genel: kastedilen "yavaş düşüş + hafif çift dip" mi?"""
V = {
 # ---- slowest quartile (Q1)
 "f59e5f846e": ("kısmen", "önce yavaş düşüş, sonra 2 mumluk sert çöküş; iki dip uzun ve dar bir yatay bantta",
                {"8": ("kısmen", "ortalama hız düşük ama düşüşün içinde sert bir çöküş var")}),
 "28d55268b7": ("kısmen", "tepeden sonra 4 mumluk sert düşüş, ardından yavaş sürünme; dipler bu sürünmenin içinde",
                {"8": ("kısmen", "sert başlangıç + yavaş devam")}),
 "c3121bc594": ("kısmen", "düşüş kademeli ama 2. iğne büyük bir çöküş mumu, 'hafif' değil; dolum için sonraki mumda FVG'ye kadar sert sıçrama gerekiyor",
                {"2": ("uyuyor", "iğne derin ve sert")}),
 "f80581262e": ("evet", "küçük bir tepeden kademeli düşüş, 1. dip, biraz altında 2. iğne, üstte ince bir FVG", {}),
 "c7f171fc8e": ("kısmen", "düşüş genelde kademeli ama tek büyük kırmızı mumla hızlanıyor; iki dip belirgin",
                {"9": ("uyuyor", "tek büyük mum düşüşü taşıyor")}),
 "097da2fe87": ("evet", "uzun ve kademeli düşüş, 1. dip, altında 2. iğne; FVG çok ince ve giriş fiyatın hemen üstünde", {}),
 "ad7f8b3809": ("hayır", "aslında tek dev kırmızı mumla sert çöküş; ATR çöküşle şiştiği için ölçü 'yavaş' diyor",
                {"8": ("uymuyor", "ölçüt hatası: ATR 1. dipte ölçülüyor, çöküş mumları ATR'yi büyütüp hızı küçük gösteriyor")}),
 "327401369f": ("kısmen", "kademeli düşüş, ama 1. dip tek büyük kırmızı mumun dibi; iki dip yatay bantta",
                {"9": ("uyuyor", "dip mumu büyük")}),
 "d0bf8bb0d6": ("kısmen", "tepeden sonra sert düşüş, sonra uzun yatay sürünme; çift dip sığ ve yatayın içinde",
                {"8": ("kısmen", "sert başlangıç + yatay")}),
 "dd0d3458df": ("evet", "kademeli düşüş, 1. dip, 8 mum sonra biraz daha derin iğne, belirgin tepki ve FVG'ye dönüş", {}),
 # ---- sharpest quartile (Q4)
 "e74652685b": ("hayır", "tepeden hemen sonra 5–6 mumluk sert çöküş; klasik sert düşüş, kastedilen bu değil", {}),
 "3c140bd23c": ("hayır", "tepe sonrası 3 mumluk sert düşüş, ardından yatay; sert düşüş grubu doğru", {}),
 "7f6c505001": ("kısmen", "düşüş birkaç kırmızı mumla ama genliği küçük; gözle orta hızda", {}),
 "37405b5761": ("kısmen", "tepeden 5 mumluk istikrarlı düşüş; 2. iğne çok uzun tek bir fitil", {}),
 "18b07c7090": ("hayır", "tepe sonrası büyük mumlarla sert düşüş; kastedilen bu değil", {}),
}
