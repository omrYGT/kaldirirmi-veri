# FPS motoru geri testi

Değerlendirilen: **25 ölçüm, 11 oyun, 23 video** (olcumler.json'da 43; "kontrol" işaretliler hariç). Kalibrasyon kaynağı: 24 YouTube ölçümü (kullanıcı bildirimi yok). Karar için en az 30 ölçüm ve 10 oyun gerekir.

## Kalibrasyonsuz (yok)

| | Ölçüm | Medyan %hata | Ortalama %hata (MAPE) | %20 içinde (%) | Eğilim (medyan, + = fazla tahmin) |
|---|---|---|---|---|---|
| **Tümü** | 25 | 26.2 | 30.6 | 44.0 | -11.8 |
| Çözünürlük: 1080p | 24 | 25.6 | 29.6 | 45.8 | -11.8 |
| Çözünürlük: 1440p | 1 | 53.5 | 53.5 | 0.0 | +53.5 |
| Ayar: dusuk | 12 | 32.5 | 30.1 | 41.7 | -12.5 |
| Ayar: orta | 1 | 43.1 | 43.1 | 0.0 | +43.1 |
| Ayar: ultra | 6 | 39.8 | 41.9 | 33.3 | +24.1 |
| Ayar: yuksek | 6 | 16.2 | 18.2 | 66.7 | -12.4 |
| GPU sınıfı: giriş (puan <100) | 15 | 25.0 | 28.2 | 46.7 | -12.5 |
| GPU sınıfı: orta (100-200) | 5 | 26.2 | 33.4 | 40.0 | +20.0 |
| GPU sınıfı: üst (≥200) | 5 | 30.5 | 34.8 | 40.0 | -5.3 |
| Laptop / masaüstü: masaüstü | 25 | 26.2 | 30.6 | 44.0 | -11.8 |
| Oyun kalibrasyonu: kalibresiz (k yok) | 25 | 26.2 | 30.6 | 44.0 | -11.8 |

## Oyun dışarıda (oyun)

| | Ölçüm | Medyan %hata | Ortalama %hata (MAPE) | %20 içinde (%) | Eğilim (medyan, + = fazla tahmin) |
|---|---|---|---|---|---|
| **Tümü** | 25 | 27.6 | 31.8 | 40.0 | -11.8 |
| Çözünürlük: 1080p | 24 | 26.9 | 30.9 | 41.7 | -11.8 |
| Çözünürlük: 1440p | 1 | 53.5 | 53.5 | 0.0 | +53.5 |
| Ayar: dusuk | 12 | 32.5 | 32.4 | 33.3 | -12.5 |
| Ayar: orta | 1 | 43.1 | 43.1 | 0.0 | +43.1 |
| Ayar: ultra | 6 | 39.8 | 42.3 | 33.3 | +23.6 |
| Ayar: yuksek | 6 | 16.2 | 18.2 | 66.7 | -12.4 |
| GPU sınıfı: giriş (puan <100) | 15 | 27.6 | 30.1 | 40.0 | -12.5 |
| GPU sınıfı: orta (100-200) | 5 | 26.2 | 33.4 | 40.0 | +20.0 |
| GPU sınıfı: üst (≥200) | 5 | 30.5 | 35.3 | 40.0 | -7.9 |
| Laptop / masaüstü: masaüstü | 25 | 27.6 | 31.8 | 40.0 | -11.8 |
| Oyun kalibrasyonu: kalibreli (k var) | 2 | 18.0 | 18.0 | 50.0 | +10.1 |
| Oyun kalibrasyonu: kalibresiz (k yok) | 23 | 27.6 | 33.0 | 39.1 | -11.8 |

## Video dışarıda (video)

| | Ölçüm | Medyan %hata | Ortalama %hata (MAPE) | %20 içinde (%) | Eğilim (medyan, + = fazla tahmin) |
|---|---|---|---|---|---|
| **Tümü** | 25 | 16.1 | 21.4 | 60.0 | +5.9 |
| Çözünürlük: 1080p | 24 | 16.4 | 21.7 | 58.3 | +4.7 |
| Çözünürlük: 1440p | 1 | 12.3 | 12.3 | 100.0 | +12.3 |
| Ayar: dusuk | 12 | 21.0 | 26.2 | 50.0 | +10.7 |
| Ayar: orta | 1 | 43.1 | 43.1 | 0.0 | +43.1 |
| Ayar: ultra | 6 | 17.9 | 20.2 | 50.0 | +2.2 |
| Ayar: yuksek | 6 | 9.2 | 9.3 | 100.0 | -4.3 |
| GPU sınıfı: giriş (puan <100) | 15 | 16.7 | 20.8 | 60.0 | +5.9 |
| GPU sınıfı: orta (100-200) | 5 | 23.4 | 30.6 | 40.0 | +6.7 |
| GPU sınıfı: üst (≥200) | 5 | 11.8 | 13.9 | 80.0 | -7.9 |
| Laptop / masaüstü: masaüstü | 25 | 16.1 | 21.4 | 60.0 | +5.9 |
| Oyun kalibrasyonu: kalibreli (k var) | 20 | 15.4 | 17.9 | 65.0 | +3.3 |
| Oyun kalibrasyonu: kalibresiz (k yok) | 5 | 42.6 | 35.4 | 40.0 | +42.6 |

## Ölçüm ölçüm

| Video | Oyun | Kart | Çöz. | Ayar | Ölçüm | Tahmin (yok) | Hata | Tahmin (video) | k | Hata | Sınır |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 0cTk_xiSyxg | Forza Horizon 6 | GTX 1070 | 1080 | yuksek | 57 | 50 | -12.3 | 59 | 1.187 | +3.5 | gpu |
| 27PV80o5aIg | Forza Horizon 6 | RTX 3050 8GB | 1080 | yuksek | 68 | 51 | -25.0 | 58 | 1.152 | -14.7 | gpu |
| 4rMxzD_rmS4 | Red Dead Redemption 2 | RX 9070 XT | 1440 | ultra | 114 | 175 | +53.5 | 128 | 0.732 | +12.3 | gpu |
| 4rMxzD_rmS4 | Red Dead Redemption 2 | RX 9070 XT | 1080 | ultra | 143 | 247 | +72.7 | 181 | 0.732 | +26.6 | gpu |
| 6W4rd158bzQ | Call of Duty®: Modern Wa | GTX 1650 | 1080 | dusuk | 61 | 40 | -34.4 | 46 | 1.16 | -24.6 | gpu |
| 6faJegbKxao | Phantom Blade Zero | GTX 1060 6GB | 1080 | dusuk | 39 | 42 | +7.7 | 42 | — | +7.7 | gpu |
| 7dh69AgaP3s | Kingdom Come: Deliveranc | GTX 960 4GB | 1080 | dusuk | 32 | 32 | +0.0 | 41 | 1.281 | +28.1 | gpu |
| 9XVdh9noUxQ | Battlefield™ 6 | GTX 1630 | 1080 | dusuk | 29 | 17 | -41.4 | 22 | 1.248 | -24.1 | gpu |
| CEvOpcg4E5I | Crimson Desert | RTX 3050 8GB | 1080 | dusuk | 47 | 67 | +42.6 | 67 | — | +42.6 | gpu |
| CcxSyhDDESM | Forza Horizon 6 | GT 1030 | 1080 | dusuk | 17 | 15 | -11.8 | 18 | 1.194 | +5.9 | gpu |
| M_IrGHVHlVE | Forza Horizon 6 | RTX 2060 12GB | 1080 | yuksek | 64 | 56 | -12.5 | 66 | 1.189 | +3.1 | gpu |
| MiPl6yRQbLQ | Cyberpunk 2077 | RX 9070 XT | 1080 | ultra | 151 | 143 | -5.3 | 139 | 0.967 | -7.9 | gpu |
| VosMPuwcqqU | The Blood of Dawnwalker | RTX 4060 | 1080 | orta | 58 | 83 | +43.1 | 83 | — | +43.1 | gpu |
| VosMPuwcqqU | The Blood of Dawnwalker | RTX 4060 | 1080 | dusuk | 60 | 103 | +71.7 | 103 | — | +71.7 | gpu |
| WToWrxuGles | Battlefield™ 6 | RX 580 8GB | 1080 | dusuk | 56 | 36 | -35.7 | 46 | 1.269 | -17.9 | gpu |
| YVZQeYhwh3M | 007 First Light | GTX 1660 Super | 1080 | dusuk | 30 | 47 | +56.7 | 45 | 0.958 | +50.0 | gpu |
| Z_NV9fJYigY | Battlefield™ 6 | RTX 3080 Ti | 1080 | dusuk | 203 | 141 | -30.5 | 181 | 1.286 | -10.8 | gpu |
| _vVK-T3FYXI | Battlefield™ 6 | GTX 1070 | 1080 | dusuk | 58 | 49 | -15.5 | 66 | 1.338 | +13.8 | gpu |
| d5SeBG-VU2o | Forza Horizon 6 | RX 6600 | 1080 | yuksek | 87 | 63 | -27.6 | 73 | 1.146 | -16.1 | gpu |
| jOq6PtpQU3g | Call of Duty®: Modern Wa | RTX 4060 | 1080 | ultra | 84 | 62 | -26.2 | 77 | 1.239 | -8.3 | gpu |
| kqV_iGZQFTo | Battlefield™ 6 | GTX 960 4GB | 1080 | dusuk | 30 | 26 | -13.3 | 35 | 1.341 | +16.7 | gpu |
| m-2v86i4-hs | 007 First Light | RTX 5060 Ti 16GB | 1080 | ultra | 64 | 60 | -6.2 | 49 | 0.807 | -23.4 | gpu |
| qcQNRNtk2Cc | 007 First Light | RTX 4060 | 1080 | yuksek | 45 | 54 | +20.0 | 48 | 0.878 | +6.7 | gpu |
| ulZ11OcPah4 | Red Dead Redemption 2 | RTX 2070 | 1080 | ultra | 47 | 88 | +87.2 | 67 | 0.761 | +42.6 | gpu |
| zzdTtMPWo5c | Bodycam | RTX 5070 | 1080 | yuksek | 110 | 97 | -11.8 | 97 | — | -11.8 | gpu |

Dışlananlar:

- 06zMZdTeN5I 1080p dusuk: durum: kontrol
- 2Vg7vJk8-LI 1080p dusuk: durum: kontrol
- 4rMxzD_rmS4 2160p ultra: 2160p: motor sadece 1080p ve 1440p hesaplıyor
- EcTHDa7AapM 1080p ultra: durum: kontrol
- LTxGbhMxJ44 1080p ultra: durum: kontrol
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
- qcQNRNtk2Cc 1080p dusuk: durum: kontrol

## Adaylar

Medyan %hata ve parantez içinde değişimi (puan; eksi = iyileşme). Diğer sütunlar "video dışarıda" modunda. %95 aralık: oyunlar yeniden örneklenerek medyan farkın aralığı (video modu).

| Aday | Tahmini değişen ölçüm | Medyan (yok) | Medyan (video) | MAPE farkı | %20 içi farkı | %95 aralık | Karar |
|---|---|---|---|---|---|---|---|
| a) yumuşak CPU tavanı, p=3 | 17 | 27.4 (+1.2) | 21.2 (+5.1) | -1.4 | -12.0 | -2.1 … +9.1 | karar verilemez: veri az (25 ölçüm / 11 oyun; en az 30 / 10) |
| a) yumuşak CPU tavanı, p=4 | 11 | 26.5 (+0.3) | 17.9 (+1.8) | -0.7 | +0.0 | -1.4 … +6.2 | karar verilemez: veri az (25 ölçüm / 11 oyun; en az 30 / 10) |
| a) yumuşak CPU tavanı, p=5 | 7 | 26.2 (+0.0) | 17.2 (+1.1) | -0.4 | +0.0 | -0.7 … +4.8 | karar verilemez: veri az (25 ölçüm / 11 oyun; en az 30 / 10) |
| a) yumuşak CPU tavanı, p=6 | 7 | 26.2 (+0.0) | 16.7 (+0.6) | -0.3 | +0.0 | -0.7 … +3.4 | karar verilemez: veri az (25 ölçüm / 11 oyun; en az 30 / 10) |
| a) yumuşak CPU tavanı, p=7 | 6 | 26.2 (+0.0) | 16.7 (+0.6) | -0.3 | +0.0 | +0.0 … +2.1 | karar verilemez: veri az (25 ölçüm / 11 oyun; en az 30 / 10) |
| a) yumuşak CPU tavanı, p=8 | 5 | 26.2 (+0.0) | 16.7 (+0.6) | -0.2 | +0.0 | +0.0 … +1.4 | karar verilemez: veri az (25 ölçüm / 11 oyun; en az 30 / 10) |
| b) kademeli VRAM cezası, ölçek=0.25 | 3 | 26.2 (+0.0) | 15.5 (-0.6) | -0.1 | +0.0 | -1.8 … +0.9 | karar verilemez: veri az (25 ölçüm / 11 oyun; en az 30 / 10) |
| b) kademeli VRAM cezası, ölçek=0.5 | 5 | 26.2 (+0.0) | 15.5 (-0.6) | -0.8 | +0.0 | -2.9 … +1.2 | karar verilemez: veri az (25 ölçüm / 11 oyun; en az 30 / 10) |
| b) kademeli VRAM cezası, ölçek=0.75 | 7 | 26.2 (+0.0) | 14.9 (-1.1) | -1.0 | +4.0 | -5.4 … +1.2 | karar verilemez: veri az (25 ölçüm / 11 oyun; en az 30 / 10) |
| b) kademeli VRAM cezası, ölçek=1.0 | 7 | 26.2 (+0.0) | 14.3 (-1.8) | -1.0 | +4.0 | -8.4 … +2.0 | karar verilemez: veri az (25 ölçüm / 11 oyun; en az 30 / 10) |
| c) öğrenilen çarpanlar (oyun bazında çapraz doğrulama) | 10 | 26.2 (+0.0) | 13.3 (-2.8) | -1.4 | +0.0 | -3.3 … +0.6 | karar verilemez: veri az (25 ölçüm / 11 oyun; en az 30 / 10) |

## Kalibrasyon parametreleri (video dışarıda)

Üretimdeki: ön bilgi ağırlığı 3 (elle ölçülmüş k varsa 6), YouTube ölçümü başına ağırlık 3, k sınırları 0.35–3.0, işlemci yakınlığı ölçülen FPS ile. Satırlar tek değişiklik; medyan %hata ve parantez içinde değişimi (eksi = iyileşme).

| Aday | k'si değişen ölçüm | Medyan (video) | MAPE | %20 içi (%) | Eğilim | %95 aralık | Karar |
|---|---|---|---|---|---|---|---|
| üretimdeki (taban) | — | 16.1 | 21.4 | 60.0 | +5.9 | — | — |
| işlemci yakınlığı eski kuralla (katsayısız tahmin; 06.12.2026 öncesi) | 0 | 16.1 (+0.0) | 21.4 (+0.0) | 60.0 | +5.9 | +0.0 … +0.0 | karar verilemez: veri az (25 ölçüm / 11 oyun; en az 30 / 10) |
| ön bilgi ağırlığı 0 | 18 | 13.1 (-3.0) | 19.5 (-1.9) | 64.0 | +7.0 | -11.9 … +4.0 | karar verilemez: veri az (25 ölçüm / 11 oyun; en az 30 / 10) |
| ön bilgi ağırlığı 1 | 18 | 14.3 (-1.8) | 19.3 (-2.0) | 68.0 | +5.3 | -11.6 … +3.4 | karar verilemez: veri az (25 ölçüm / 11 oyun; en az 30 / 10) |
| ön bilgi ağırlığı 2 | 18 | 16.1 (-0.0) | 20.2 (-1.1) | 64.0 | +5.3 | -5.7 … +1.7 | karar verilemez: veri az (25 ölçüm / 11 oyun; en az 30 / 10) |
| ön bilgi ağırlığı 6 | 18 | 18.4 (+2.3) | 23.2 (+1.9) | 52.0 | +5.9 | -2.6 … +9.2 | karar verilemez: veri az (25 ölçüm / 11 oyun; en az 30 / 10) |
| k sınırları 0.5–2.0 | 0 | 16.1 (+0.0) | 21.4 (+0.0) | 60.0 | +5.9 | +0.0 … +0.0 | karar verilemez: veri az (25 ölçüm / 11 oyun; en az 30 / 10) |
| k sınırları 0.25–4.0 | 0 | 16.1 (+0.0) | 21.4 (+0.0) | 60.0 | +5.9 | +0.0 … +0.0 | karar verilemez: veri az (25 ölçüm / 11 oyun; en az 30 / 10) |

### c) Çarpanlar: mevcut ve bütün veriyle öğrenilen

| Çarpan | Mevcut | Öğrenilen | Destekleyen video (aynı videoda karşılaştırma) |
|---|---|---|---|
| ayar dusuk | 1.5 | 1.4307 | 1 |
| ayar orta | 1.2 | 1.2581 | 1 |
| ayar ultra | 0.83 | 0.83 | 0 |
| coz 1440 | 0.71 | 0.738 | 1 |

Oyun bazında çapraz doğrulamada her katman:

- Cyberpunk 2077 dışarıda: ayar dusuk = 1.4307, ayar orta = 1.2581, ayar ultra = 0.83, coz 1440 = 0.738
- Red Dead Redemption 2 dışarıda: ayar dusuk = 1.4307, ayar orta = 1.2581, ayar ultra = 0.83, coz 1440 = 0.71
- Kingdom Come: Deliverance II dışarıda: ayar dusuk = 1.4307, ayar orta = 1.2581, ayar ultra = 0.83, coz 1440 = 0.738
- Bodycam dışarıda: ayar dusuk = 1.4307, ayar orta = 1.2581, ayar ultra = 0.83, coz 1440 = 0.738
- Forza Horizon 6 dışarıda: ayar dusuk = 1.4307, ayar orta = 1.2581, ayar ultra = 0.83, coz 1440 = 0.738
- Battlefield™ 6 dışarıda: ayar dusuk = 1.4307, ayar orta = 1.2581, ayar ultra = 0.83, coz 1440 = 0.738
- Crimson Desert dışarıda: ayar dusuk = 1.4307, ayar orta = 1.2581, ayar ultra = 0.83, coz 1440 = 0.738
- The Blood of Dawnwalker dışarıda: ayar dusuk = 1.5, ayar orta = 1.2, ayar ultra = 0.83, coz 1440 = 0.738
- 007 First Light dışarıda: ayar dusuk = 1.4307, ayar orta = 1.2581, ayar ultra = 0.83, coz 1440 = 0.738
- Phantom Blade Zero dışarıda: ayar dusuk = 1.4307, ayar orta = 1.2581, ayar ultra = 0.83, coz 1440 = 0.738
- Call of Duty®: Modern Warfare® dışarıda: ayar dusuk = 1.4307, ayar orta = 1.2581, ayar ultra = 0.83, coz 1440 = 0.738
