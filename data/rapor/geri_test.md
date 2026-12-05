# FPS motoru geri testi

Değerlendirilen: **9 ölçüm, 6 oyun, 8 video** (olcumler.json'da 26; "kontrol" işaretliler hariç). Kalibrasyon kaynağı: 8 YouTube ölçümü (kullanıcı bildirimi yok). Karar için en az 30 ölçüm ve 10 oyun gerekir.

## Kalibrasyonsuz (yok)

| | Ölçüm | Medyan %hata | Ortalama %hata (MAPE) | %20 içinde (%) | Eğilim (medyan, + = fazla tahmin) |
|---|---|---|---|---|---|
| **Tümü** | 9 | 30.5 | 37.4 | 33.3 | -11.8 |
| Çözünürlük: 1080p | 8 | 28.4 | 35.4 | 37.5 | -12.2 |
| Çözünürlük: 1440p | 1 | 53.5 | 53.5 | 0.0 | +53.5 |
| Ayar: dusuk | 3 | 30.5 | 24.2 | 33.3 | -30.5 |
| Ayar: ultra | 4 | 63.1 | 59.9 | 0.0 | +63.1 |
| Ayar: yuksek | 2 | 12.2 | 12.2 | 100.0 | -12.2 |
| GPU sınıfı: giriş (puan <100) | 4 | 23.5 | 35.5 | 50.0 | -2.4 |
| GPU sınıfı: orta (100-200) | 1 | 26.2 | 26.2 | 0.0 | -26.2 |
| GPU sınıfı: üst (≥200) | 4 | 42.0 | 42.1 | 25.0 | +20.8 |
| Laptop / masaüstü: masaüstü | 9 | 30.5 | 37.4 | 33.3 | -11.8 |
| Oyun kalibrasyonu: kalibresiz (k yok) | 9 | 30.5 | 37.4 | 33.3 | -11.8 |

## Oyun dışarıda (oyun)

| | Ölçüm | Medyan %hata | Ortalama %hata (MAPE) | %20 içinde (%) | Eğilim (medyan, + = fazla tahmin) |
|---|---|---|---|---|---|
| **Tümü** | 9 | 30.5 | 37.4 | 33.3 | -11.8 |
| Çözünürlük: 1080p | 8 | 28.4 | 35.4 | 37.5 | -12.2 |
| Çözünürlük: 1440p | 1 | 53.5 | 53.5 | 0.0 | +53.5 |
| Ayar: dusuk | 3 | 30.5 | 24.2 | 33.3 | -30.5 |
| Ayar: ultra | 4 | 63.1 | 59.9 | 0.0 | +63.1 |
| Ayar: yuksek | 2 | 12.2 | 12.2 | 100.0 | -12.2 |
| GPU sınıfı: giriş (puan <100) | 4 | 23.5 | 35.5 | 50.0 | -2.4 |
| GPU sınıfı: orta (100-200) | 1 | 26.2 | 26.2 | 0.0 | -26.2 |
| GPU sınıfı: üst (≥200) | 4 | 42.0 | 42.1 | 25.0 | +20.8 |
| Laptop / masaüstü: masaüstü | 9 | 30.5 | 37.4 | 33.3 | -11.8 |
| Oyun kalibrasyonu: kalibresiz (k yok) | 9 | 30.5 | 37.4 | 33.3 | -11.8 |

## Video dışarıda (video)

| | Ölçüm | Medyan %hata | Ortalama %hata (MAPE) | %20 içinde (%) | Eğilim (medyan, + = fazla tahmin) |
|---|---|---|---|---|---|
| **Tümü** | 9 | 12.5 | 19.7 | 55.6 | -8.3 |
| Çözünürlük: 1080p | 8 | 18.5 | 20.6 | 50.0 | -10.1 |
| Çözünürlük: 1440p | 1 | 12.3 | 12.3 | 100.0 | +12.3 |
| Ayar: dusuk | 3 | 24.6 | 20.9 | 33.3 | -24.6 |
| Ayar: ultra | 4 | 19.4 | 22.4 | 50.0 | +19.4 |
| Ayar: yuksek | 2 | 12.2 | 12.2 | 100.0 | -12.2 |
| GPU sınıfı: giriş (puan <100) | 4 | 18.5 | 21.8 | 50.0 | -2.4 |
| GPU sınıfı: orta (100-200) | 1 | 8.3 | 8.3 | 100.0 | -8.3 |
| GPU sınıfı: üst (≥200) | 4 | 19.4 | 20.3 | 50.0 | +0.2 |
| Laptop / masaüstü: masaüstü | 9 | 12.5 | 19.7 | 55.6 | -8.3 |
| Oyun kalibrasyonu: kalibreli (k var) | 5 | 24.6 | 22.9 | 40.0 | +12.3 |
| Oyun kalibrasyonu: kalibresiz (k yok) | 4 | 12.2 | 15.6 | 75.0 | -12.2 |

## Ölçüm ölçüm

| Video | Oyun | Kart | Çöz. | Ayar | Ölçüm | Tahmin (yok) | Hata | Tahmin (video) | k | Hata | Sınır |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 4rMxzD_rmS4 | Red Dead Redemption 2 | RX 9070 XT | 1440 | ultra | 114 | 175 | +53.5 | 128 | 0.732 | +12.3 | gpu |
| 4rMxzD_rmS4 | Red Dead Redemption 2 | RX 9070 XT | 1080 | ultra | 143 | 247 | +72.7 | 181 | 0.732 | +26.6 | gpu |
| 6W4rd158bzQ | Call of Duty®: Modern Wa | GTX 1650 | 1080 | dusuk | 61 | 40 | -34.4 | 46 | 1.16 | -24.6 | gpu |
| 6faJegbKxao | Phantom Blade Zero | GTX 1060 6GB | 1080 | dusuk | 39 | 42 | +7.7 | 42 | — | +7.7 | gpu |
| M_IrGHVHlVE | Forza Horizon 6 | RTX 2060 12GB | 1080 | yuksek | 64 | 56 | -12.5 | 56 | — | -12.5 | gpu |
| Z_NV9fJYigY | Battlefield™ 6 | RTX 3080 Ti | 1080 | dusuk | 203 | 141 | -30.5 | 141 | — | -30.5 | gpu |
| jOq6PtpQU3g | Call of Duty®: Modern Wa | RTX 4060 | 1080 | ultra | 84 | 62 | -26.2 | 77 | 1.239 | -8.3 | gpu |
| ulZ11OcPah4 | Red Dead Redemption 2 | RTX 2070 | 1080 | ultra | 47 | 88 | +87.2 | 67 | 0.761 | +42.6 | gpu |
| zzdTtMPWo5c | Bodycam | RTX 5070 | 1080 | yuksek | 110 | 97 | -11.8 | 97 | — | -11.8 | gpu |

Dışlananlar:

- 2Vg7vJk8-LI 1080p dusuk: durum: kontrol
- 4rMxzD_rmS4 2160p ultra: 2160p: motor sadece 1080p ve 1440p hesaplıyor
- M_IrGHVHlVE 1080p yuksek: ölçekleme / FG / RT / DLSS 5 açık
- M_IrGHVHlVE 1440p yuksek: 1440p High / Low Textures: ön ayarı değiştirilmiş eski kayıt
- M_IrGHVHlVE 1440p yuksek: ölçekleme / FG / RT / DLSS 5 açık
- M_IrGHVHlVE 1440p yuksek: ölçekleme / FG / RT / DLSS 5 açık
- M_IrGHVHlVE 1440p yuksek: ölçekleme / FG / RT / DLSS 5 açık
- M_IrGHVHlVE 2160p dusuk: 2160p: motor sadece 1080p ve 1440p hesaplıyor
- M_IrGHVHlVE 2160p dusuk: ölçekleme / FG / RT / DLSS 5 açık
- M_IrGHVHlVE 2160p dusuk: ölçekleme / FG / RT / DLSS 5 açık
- M_IrGHVHlVE 2160p yuksek: ölçekleme / FG / RT / DLSS 5 açık
- O1CuIixaSj0 1080p dusuk: durum: kontrol
- Z_NV9fJYigY 1080p yuksek: durum: kontrol
- acm5xLjD7wU 1080p dusuk: ölçekleme / FG / RT / DLSS 5 açık
- fm_DnWSRPuQ 1080p dusuk: Hell Let Loose: Vietnam ayrı bir oyun; listedeki Hell Let Loose'a (686810) yanlış eşleşmiş
- tV8phil5HvQ 1080p orta: Hell Let Loose: Vietnam ayrı bir oyun; listedeki Hell Let Loose'a (686810) yanlış eşleşmiş
- tV8phil5HvQ 1080p yuksek: Hell Let Loose: Vietnam ayrı bir oyun; listedeki Hell Let Loose'a (686810) yanlış eşleşmiş

## Adaylar

Medyan %hata ve parantez içinde değişimi (puan; eksi = iyileşme). Diğer sütunlar "video dışarıda" modunda. %95 aralık: oyunlar yeniden örneklenerek medyan farkın aralığı (video modu).

| Aday | Tahmini değişen ölçüm | Medyan (yok) | Medyan (video) | MAPE farkı | %20 içi farkı | %95 aralık | Karar |
|---|---|---|---|---|---|---|---|
| a) yumuşak CPU tavanı, p=3 | 7 | 34.4 (+3.9) | 15.6 (+3.1) | +1.3 | +0.0 | -4.2 … +3.1 | karar verilemez: veri az (9 ölçüm / 6 oyun; en az 30 / 10) |
| a) yumuşak CPU tavanı, p=4 | 5 | 33.0 (+2.5) | 14.1 (+1.6) | +0.7 | +0.0 | -2.1 … +1.6 | karar verilemez: veri az (9 ölçüm / 6 oyun; en az 30 / 10) |
| a) yumuşak CPU tavanı, p=5 | 2 | 31.5 (+1.0) | 12.5 (+0.0) | +0.0 | +0.0 | -0.7 … +0.1 | karar verilemez: veri az (9 ölçüm / 6 oyun; en az 30 / 10) |
| a) yumuşak CPU tavanı, p=6 | 2 | 31.0 (+0.5) | 12.5 (+0.0) | -0.0 | +0.0 | -0.7 … +0.0 | karar verilemez: veri az (9 ölçüm / 6 oyun; en az 30 / 10) |
| a) yumuşak CPU tavanı, p=7 | 2 | 31.0 (+0.5) | 12.5 (+0.0) | +0.1 | +0.0 | +0.0 … +0.2 | karar verilemez: veri az (9 ölçüm / 6 oyun; en az 30 / 10) |
| a) yumuşak CPU tavanı, p=8 | 1 | 30.5 (+0.0) | 12.5 (+0.0) | +0.0 | +0.0 | +0.0 … +0.0 | karar verilemez: veri az (9 ölçüm / 6 oyun; en az 30 / 10) |
| b) kademeli VRAM cezası, ölçek=0.25 | 1 | 30.5 (+0.0) | 12.5 (+0.0) | +0.0 | +0.0 | -0.3 … +1.6 | karar verilemez: veri az (9 ölçüm / 6 oyun; en az 30 / 10) |
| b) kademeli VRAM cezası, ölçek=0.5 | 1 | 30.5 (+0.0) | 12.5 (+0.0) | +0.1 | +0.0 | -0.3 … +2.6 | karar verilemez: veri az (9 ölçüm / 6 oyun; en az 30 / 10) |
| b) kademeli VRAM cezası, ölçek=0.75 | 2 | 30.5 (+0.0) | 12.5 (+0.0) | -0.3 | +0.0 | -1.6 … +2.6 | karar verilemez: veri az (9 ölçüm / 6 oyun; en az 30 / 10) |
| b) kademeli VRAM cezası, ölçek=1.0 | 2 | 30.5 (+0.0) | 12.5 (+0.0) | -0.1 | +0.0 | -1.6 … +3.5 | karar verilemez: veri az (9 ölçüm / 6 oyun; en az 30 / 10) |
| c) öğrenilen çarpanlar (oyun bazında çapraz doğrulama) | 0 | 30.5 (+0.0) | 12.5 (+0.0) | +0.0 | +0.0 | +0.0 … +0.0 | karar verilemez: veri az (9 ölçüm / 6 oyun; en az 30 / 10) |

### c) Çarpanlar: mevcut ve bütün veriyle öğrenilen

| Çarpan | Mevcut | Öğrenilen | Destekleyen video (aynı videoda karşılaştırma) |
|---|---|---|---|
| ayar dusuk | 1.5 | 1.5 | 0 |
| ayar orta | 1.2 | 1.2 | 0 |
| ayar ultra | 0.83 | 0.83 | 0 |
| coz 1440 | 0.71 | 0.738 | 1 |

Oyun bazında çapraz doğrulamada her katman:

- Red Dead Redemption 2 dışarıda: ayar dusuk = 1.5, ayar orta = 1.2, ayar ultra = 0.83, coz 1440 = 0.71
- Bodycam dışarıda: ayar dusuk = 1.5, ayar orta = 1.2, ayar ultra = 0.83, coz 1440 = 0.738
- Forza Horizon 6 dışarıda: ayar dusuk = 1.5, ayar orta = 1.2, ayar ultra = 0.83, coz 1440 = 0.738
- Battlefield™ 6 dışarıda: ayar dusuk = 1.5, ayar orta = 1.2, ayar ultra = 0.83, coz 1440 = 0.738
- Phantom Blade Zero dışarıda: ayar dusuk = 1.5, ayar orta = 1.2, ayar ultra = 0.83, coz 1440 = 0.738
- Call of Duty®: Modern Warfare® dışarıda: ayar dusuk = 1.5, ayar orta = 1.2, ayar ultra = 0.83, coz 1440 = 0.738
