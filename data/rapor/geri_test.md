# FPS motoru geri testi

Değerlendirilen: **970 ölçüm, 131 oyun, 613 video** (olcumler.json'da 1288; "kontrol" işaretliler hariç). Kalibrasyon kaynağı: 969 YouTube ölçümü (kullanıcı bildirimi yok). Karar için en az 30 ölçüm ve 10 oyun gerekir.

## Kanallar

Referans dışı kanal, aynı oyun + kart + ayar çakışmalarında (en az 3) referansa medyan uzaklığı %15'in altındaysa "dogrulandi" olur; "kontrol" kanalların ölçümleri k'ya girmez (aşağıdaki tablolarda yine değerlendirilir).

| Kanal | Durum | Ölçüm | Çakışma | Medyan fark |
|---|---|---|---|---|
| Benchmark Blitzz | dogrulandi (elle) | 59 | 0 | — |
| Tech Imperium | dogrulandi | 355 | 3 | %11.6 |
| zWORMz Gaming | dogrulandi (referans) | 858 | — | — |
| Testing Games | kontrol | 16 | 0 | — |

## Kalibrasyonsuz (yok)

| | Ölçüm | Medyan %hata | Ortalama %hata (MAPE) | %20 içinde (%) | Eğilim (medyan, + = fazla tahmin) |
|---|---|---|---|---|---|
| **Tümü** | 970 | 30.8 | 38.4 | 33.6 | -17.4 |
| Çözünürlük: 1080p | 969 | 30.8 | 38.3 | 33.6 | -17.4 |
| Çözünürlük: 1440p | 1 | 53.5 | 53.5 | 0.0 | +53.5 |
| Ayar: dusuk | 310 | 33.8 | 34.8 | 32.9 | -20.1 |
| Ayar: orta | 129 | 23.5 | 33.4 | 39.5 | -2.4 |
| Ayar: ultra | 290 | 36.0 | 44.5 | 26.9 | -22.4 |
| Ayar: yuksek | 241 | 28.0 | 38.2 | 39.4 | -16.7 |
| GPU sınıfı: giriş (puan <100) | 598 | 30.8 | 37.7 | 33.3 | -20.0 |
| GPU sınıfı: orta (100-200) | 282 | 31.4 | 39.9 | 35.5 | -13.0 |
| GPU sınıfı: üst (≥200) | 90 | 30.1 | 38.0 | 30.0 | -13.0 |
| Laptop / masaüstü: laptop | 41 | 27.2 | 49.9 | 39.0 | +0.0 |
| Laptop / masaüstü: masaüstü | 929 | 31.1 | 37.8 | 33.4 | -17.8 |
| Oyun kalibrasyonu: kalibresiz (k yok) | 970 | 30.8 | 38.4 | 33.6 | -17.4 |
| Kanal: Benchmark Blitzz (dogrulandi) | 34 | 21.1 | 52.4 | 41.2 | +0.0 |
| Kanal: Tech Imperium (dogrulandi) | 305 | 41.4 | 41.9 | 22.0 | -34.6 |
| Kanal: zWORMz Gaming (dogrulandi) | 631 | 27.3 | 35.9 | 38.8 | -11.4 |

## Oyun dışarıda (oyun)

| | Ölçüm | Medyan %hata | Ortalama %hata (MAPE) | %20 içinde (%) | Eğilim (medyan, + = fazla tahmin) |
|---|---|---|---|---|---|
| **Tümü** | 970 | 28.0 | 35.8 | 37.5 | -13.2 |
| Çözünürlük: 1080p | 969 | 28.0 | 35.8 | 37.6 | -13.2 |
| Çözünürlük: 1440p | 1 | 53.5 | 53.5 | 0.0 | +53.5 |
| Ayar: dusuk | 310 | 33.2 | 34.3 | 35.2 | -17.5 |
| Ayar: orta | 129 | 23.7 | 31.0 | 40.3 | -2.0 |
| Ayar: ultra | 290 | 27.3 | 39.0 | 39.0 | -10.9 |
| Ayar: yuksek | 241 | 28.6 | 36.6 | 37.3 | -17.2 |
| GPU sınıfı: giriş (puan <100) | 598 | 27.3 | 34.1 | 39.1 | -14.2 |
| GPU sınıfı: orta (100-200) | 282 | 29.3 | 38.3 | 36.9 | -10.7 |
| GPU sınıfı: üst (≥200) | 90 | 32.1 | 39.6 | 28.9 | -12.9 |
| Laptop / masaüstü: laptop | 41 | 21.3 | 49.7 | 41.5 | +7.1 |
| Laptop / masaüstü: masaüstü | 929 | 28.3 | 35.2 | 37.4 | -13.8 |
| Oyun kalibrasyonu: kalibreli (k var) | 448 | 19.3 | 23.0 | 52.7 | -9.4 |
| Oyun kalibrasyonu: kalibresiz (k yok) | 522 | 38.0 | 46.9 | 24.5 | -19.4 |
| Kanal: Benchmark Blitzz (dogrulandi) | 34 | 24.3 | 53.8 | 38.2 | +7.4 |
| Kanal: Tech Imperium (dogrulandi) | 305 | 35.0 | 36.4 | 28.9 | -29.2 |
| Kanal: zWORMz Gaming (dogrulandi) | 631 | 25.0 | 34.6 | 41.7 | -9.2 |

## Video dışarıda (video)

| | Ölçüm | Medyan %hata | Ortalama %hata (MAPE) | %20 içinde (%) | Eğilim (medyan, + = fazla tahmin) |
|---|---|---|---|---|---|
| **Tümü** | 970 | 15.9 | 24.0 | 59.3 | -3.7 |
| Çözünürlük: 1080p | 969 | 16.0 | 24.0 | 59.2 | -3.6 |
| Çözünürlük: 1440p | 1 | 7.9 | 7.9 | 100.0 | -7.9 |
| Ayar: dusuk | 310 | 15.7 | 22.0 | 60.3 | +1.5 |
| Ayar: orta | 129 | 12.5 | 21.4 | 72.9 | -3.4 |
| Ayar: ultra | 290 | 19.5 | 27.4 | 51.0 | -6.8 |
| Ayar: yuksek | 241 | 16.2 | 23.9 | 60.6 | -4.8 |
| GPU sınıfı: giriş (puan <100) | 598 | 15.8 | 23.0 | 60.2 | -6.5 |
| GPU sınıfı: orta (100-200) | 282 | 15.0 | 24.9 | 60.6 | +2.6 |
| GPU sınıfı: üst (≥200) | 90 | 20.3 | 27.7 | 48.9 | +6.4 |
| Laptop / masaüstü: laptop | 41 | 20.7 | 45.5 | 46.3 | +12.9 |
| Laptop / masaüstü: masaüstü | 929 | 15.6 | 23.0 | 59.8 | -4.2 |
| Oyun kalibrasyonu: kalibreli (k var) | 905 | 15.3 | 20.8 | 61.7 | -4.2 |
| Oyun kalibrasyonu: kalibresiz (k yok) | 65 | 37.5 | 67.9 | 26.2 | +10.7 |
| Kanal: Benchmark Blitzz (dogrulandi) | 34 | 21.1 | 51.5 | 41.2 | +14.2 |
| Kanal: Tech Imperium (dogrulandi) | 305 | 14.1 | 18.6 | 66.9 | -4.7 |
| Kanal: zWORMz Gaming (dogrulandi) | 631 | 16.8 | 25.1 | 56.6 | -3.6 |

## Ölçüm ölçüm

| Video | Oyun | Kart | Çöz. | Ayar | Ölçüm | Tahmin (yok) | Hata | Tahmin (video) | k | Hata | Sınır |
|---|---|---|---|---|---|---|---|---|---|---|---|
| -78VwzLzFKM | Resident Evil Requiem | GTX 1660 | 1080 | dusuk | 65 | 58 | -10.8 | 68 | 1.182 | +4.6 | gpu |
| -EMRjwKsOa0 | Hogwarts Legacy | RTX 3050 8GB | 1080 | orta | 67 | 66 | -1.5 | 65 | 0.976 | -3.0 | gpu |
| -EMRjwKsOa0 | Hogwarts Legacy | RTX 3050 8GB | 1080 | yuksek | 50 | 55 | +10.0 | 54 | 0.976 | +8.0 | gpu |
| -Sahcpu13wU | Enlisted | RX 580 8GB | 1080 | ultra | 68 | 60 | -11.8 | 82 | 1.35 | +20.6 | gpu |
| -VSfkCPfmgo | ARC Raiders | GTX 1650 | 1080 | dusuk | 65 | 43 | -33.8 | 37 | 0.864 | -43.1 | gpu |
| -eSxHi0ilDc | Hogwarts Legacy | RTX 3060 12GB | 1080 | orta | 102 | 89 | -12.7 | 86 | 0.969 | -15.7 | gpu |
| -kGJUywxV8E | Ghostwire: Tokyo | RTX 3060 Ti | 1080 | yuksek | 159 | 85 | -46.5 | 120 | 1.414 | -24.5 | gpu |
| -oWuNZLxx2w | Call of Duty: Black Ops  | GTX 1660 Super | 1080 | dusuk | 126 | 109 | -13.5 | 113 | 1.042 | -10.3 | gpu |
| -oWuNZLxx2w | Call of Duty: Black Ops  | GTX 1660 Super | 1080 | yuksek | 91 | 72 | -20.9 | 75 | 1.042 | -17.6 | gpu |
| -rXDGjQKxKU | Avatar: Frontiers of Pan | RTX 3060 12GB | 1080 | yuksek | 41 | 45 | +9.8 | 51 | 1.132 | +24.4 | gpu |
| -rXDGjQKxKU | Avatar: Frontiers of Pan | RTX 3060 12GB | 1080 | orta | 53 | 54 | +1.9 | 61 | 1.132 | +15.1 | gpu |
| -vz01Ts_BC0 | REMNANT II | Arc A770 16GB | 1080 | dusuk | 47 | 103 | +119.1 | 68 | 0.656 | +44.7 | gpu |
| 06zMZdTeN5I | Battlefield 6 | GTX 1080 | 1080 | dusuk | 77 | 58 | -24.7 | 113 | 1.945 | +46.8 | gpu |
| 0FLktUG7o48 | The Witcher 3: Wild Hunt | GTX 1080 Ti | 1080 | yuksek | 71 | 66 | -7.0 | 114 | 1.719 | +60.6 | gpu |
| 0LTDWFivL9o | The Last of Us Part I | GTX 1080 | 1080 | yuksek | 64 | 59 | -7.8 | 54 | 0.918 | -15.6 | gpu |
| 0_vfs3Ru_4g | Indiana Jones and the Gr | RTX 4070 | 1080 | ultra | 114 | 52 | -54.4 | 67 | 1.294 | -41.2 | gpu |
| 0bn7LZiV8o4 | Hogwarts Legacy | RTX 3070 | 1080 | yuksek | 110 | 107 | -2.7 | 104 | 0.973 | -5.5 | gpu |
| 0cTk_xiSyxg | Forza Horizon 6 | GTX 1070 | 1080 | yuksek | 57 | 50 | -12.3 | 56 | 1.137 | -1.8 | gpu |
| 0k34WJ21mzw | STAR WARS Battlefront II | GTX 1660 Super | 1080 | dusuk | 178 | 136 | -23.6 | 184 | 1.35 | +3.4 | gpu |
| 0k34WJ21mzw | STAR WARS Battlefront II | GTX 1660 Super | 1080 | ultra | 102 | 75 | -26.5 | 102 | 1.35 | +0.0 | gpu |
| 0kNTmYeYzFY | The Forest | GTX 1060 6GB | 1080 | yuksek | 89 | 296 | +232.6 | 296 | — | +232.6 | gpu |
| 0mLmIypiPx4 | God of War | GTX 1050 Ti | 1080 | dusuk | 43 | 52 | +20.9 | 36 | 0.698 | -16.3 | gpu |
| 0mLmIypiPx4 | God of War | GTX 1050 Ti | 1080 | orta | 35 | 42 | +20.0 | 29 | 0.698 | -17.1 | gpu |
| 0mLmIypiPx4 | God of War | GTX 1050 Ti | 1080 | yuksek | 28 | 35 | +25.0 | 24 | 0.698 | -14.3 | gpu |
| 0tPx9AcLI_s | Battlefield 2042 | GTX 1650 | 1080 | dusuk | 66 | 60 | -9.1 | 53 | 0.881 | -19.7 | gpu |
| 0u_XYuJiJZ0 | Tom Clancy's Rainbow Six | RTX 2060 6GB | 1080 | dusuk | 268 | 84 | -68.7 | 248 | 2.97 | -7.5 | gpu |
| 0u_XYuJiJZ0 | Tom Clancy's Rainbow Six | RTX 2060 6GB | 1080 | ultra | 177 | 46 | -74.0 | 137 | 2.97 | -22.6 | gpu |
| 1C8jxTHfG54 | Call of Duty: Warzone | GTX 1660 Ti | 1080 | ultra | 90 | 33 | -63.3 | 59 | 1.806 | -34.4 | gpu |
| 1FCaGogRck0 | VALORANT | Iris Xe | 1080 | dusuk | 135 | 240 | +77.8 | 114 | 0.475 | -15.6 | gpu |
| 1FCaGogRck0 | VALORANT | Iris Xe | 1080 | yuksek | 123 | 160 | +30.1 | 76 | 0.475 | -38.2 | gpu |
| 1GBdlB7Qa1Y | Call of Duty: Black Ops  | RTX 3060 12GB | 1080 | ultra | 96 | 54 | -43.8 | 84 | 1.554 | -12.5 | gpu |
| 1N7Cv7l0bjw | Battlefield 6 | RTX 2080 Super | 1080 | dusuk | 214 | 81 | -62.1 | 153 | 1.876 | -28.5 | gpu |
| 1N7Cv7l0bjw | Battlefield 6 | RTX 2080 Super | 1080 | ultra | 155 | 45 | -71.0 | 84 | 1.876 | -45.8 | gpu |
| 1QMuSCxUJIg | Road to Vostok | GTX 750 Ti 4GB | 1080 | dusuk | 48 | 19 | -60.4 | 34 | 1.786 | -29.2 | gpu |
| 1RWmbHMfdPs | Call of Duty: Black Ops  | RTX 3060 12GB | 1080 | ultra | 72 | 62 | -13.9 | 90 | 1.457 | +25.0 | gpu |
| 1V5KPm0q6EI | Battlefield 6 | GTX 1050 Ti | 1080 | dusuk | 30 | 24 | -20.0 | 46 | 1.947 | +53.3 | gpu |
| 1WZcF4vakJk | Borderlands 4 | GTX 1080 Ti | 1080 | dusuk | 39 | 55 | +41.0 | 45 | 0.814 | +15.4 | gpu |
| 1YMS8YjAU8k | DOOM Eternal | RTX 2080 Ti | 1080 | ultra | 256 | 116 | -54.7 | 202 | 1.749 | -21.1 | gpu |
| 1YMS8YjAU8k | DOOM Eternal | RTX 2080 Ti | 1080 | dusuk | 366 | 170 | -53.6 | 312 | 1.749 | -14.8 | cpu |
| 1Z8iXF6-7Fk | Grand Theft Auto V Enhan | RX 570 4GB | 1080 | ultra | 99 | 34 | -65.7 | 69 | 2.036 | -30.3 | gpu |
| 1qhc5nAMsGk | Crimson Desert | GTX 1080 Ti | 1080 | dusuk | 41 | 97 | +136.6 | 80 | 0.825 | +95.1 | gpu |
| 1qhc5nAMsGk | Crimson Desert | GTX 1080 Ti | 1080 | orta | 36 | 78 | +116.7 | 64 | 0.825 | +77.8 | gpu |
| 1qhc5nAMsGk | Crimson Desert | GTX 1080 Ti | 1080 | yuksek | 34 | 65 | +91.2 | 54 | 0.825 | +58.8 | gpu |
| 1ufxJeDgbh0 | Call of Duty: Warzone | RX 6900 XT | 1080 | yuksek | 149 | 132 | -11.4 | 245 | 1.855 | +64.4 | gpu |
| 1ufxJeDgbh0 | Call of Duty: Warzone | RX 6900 XT | 1080 | dusuk | 173 | 191 | +10.4 | 268 | 1.855 | +54.9 | cpu |
| 1xg_JWn85Oc | Battlefield 2042 | GTX 1060 6GB | 1080 | dusuk | 70 | 79 | +12.9 | 72 | 0.911 | +2.9 | gpu |
| 1xg_JWn85Oc | Battlefield 2042 | GTX 1060 6GB | 1080 | orta | 50 | 63 | +26.0 | 57 | 0.911 | +14.0 | gpu |
| 1xg_JWn85Oc | Battlefield 2042 | GTX 1060 6GB | 1080 | yuksek | 43 | 50 | +16.3 | 45 | 0.911 | +4.7 | gpu |
| 1xg_JWn85Oc | Battlefield 2042 | GTX 1060 6GB | 1080 | ultra | 21 | 38 | +81.0 | 35 | 0.911 | +66.7 | gpu |
| 2-ac3CPTlCM | Tom Clancy's Rainbow Six | GTX 1660 Super | 1080 | yuksek | 155 | 48 | -69.0 | 143 | 2.987 | -7.7 | gpu |
| 27PV80o5aIg | Forza Horizon 6 | RTX 3050 8GB | 1080 | yuksek | 68 | 51 | -25.0 | 57 | 1.123 | -16.2 | gpu |
| 2Ny2T4b9vnk | Battlefield 6 | GTX 1650 | 1080 | dusuk | 56 | 28 | -50.0 | 53 | 1.922 | -5.4 | gpu |
| 2RQHr02fPXU | Forza Horizon 6 | GTX 1080 Ti | 1080 | ultra | 58 | 62 | +6.9 | 73 | 1.179 | +25.9 | gpu |
| 2RQHr02fPXU | Forza Horizon 6 | GTX 1080 Ti | 1080 | yuksek | 70 | 74 | +5.7 | 88 | 1.179 | +25.7 | gpu |
| 2SjqahVBg-c | DOOM: The Dark Ages | RTX 2060 6GB | 1080 | dusuk | 43 | 43 | +0.0 | 47 | 1.1 | +9.3 | gpu |
| 2VOou0jiw0U | Counter-Strike 2 | RTX 2080 Super | 1080 | dusuk | 451 | 323 | -28.4 | 431 | 1.164 | -4.4 | cpu |
| 2Vg7vJk8-LI | Battlefield 6 | GTX 980 | 1080 | dusuk | 42 | 36 | -14.3 | 71 | 1.952 | +69.0 | gpu |
| 2YYpNAftaWE | Cyberpunk 2077 | GTX 1660 Ti | 1080 | orta | 68 | 53 | -22.1 | 54 | 1.011 | -20.6 | gpu |
| 2YYpNAftaWE | Cyberpunk 2077 | GTX 1660 Ti | 1080 | yuksek | 61 | 42 | -31.1 | 42 | 1.011 | -31.1 | gpu |
| 2YYpNAftaWE | Cyberpunk 2077 | GTX 1660 Ti | 1080 | ultra | 40 | 32 | -20.0 | 33 | 1.011 | -17.5 | gpu |
| 34LaqU6LYfk | PUBG: BATTLEGROUNDS | GTX 1050 Ti | 1080 | orta | 64 | 48 | -25.0 | 66 | 1.367 | +3.1 | gpu |
| 3BpBWUWeNTw | DOOM | Radeon VII | 1080 | ultra | 185 | 107 | -42.2 | 107 | — | -42.2 | gpu |
| 3BpBWUWeNTw | DOOM | Radeon VII | 1080 | dusuk | 234 | 193 | -17.5 | 193 | — | -17.5 | gpu |
| 3M9xOzHmqns | Dead by Daylight | GTX 1050 Ti | 1080 | yuksek | 58 | 112 | +93.1 | 112 | — | +93.1 | gpu |
| 3M9xOzHmqns | Dead by Daylight | GTX 1050 Ti | 1080 | ultra | 47 | 93 | +97.9 | 93 | — | +97.9 | gpu |
| 3O9yCGJxpa0 | Fortnite | RTX 2060 6GB | 1080 | ultra | 136 | 144 | +5.9 | 105 | 0.726 | -22.8 | gpu |
| 3SPmEwgtxy4 | Far Cry 6 | GTX 1660 Ti | 1080 | yuksek | 79 | 65 | -17.7 | 73 | 1.132 | -7.6 | gpu |
| 3pK85UovsK4 | Tom Clancy's Rainbow Six | RTX 2080 Super | 1080 | dusuk | 282 | 128 | -54.6 | 384 | 3.0 | +36.2 | gpu |
| 3pK85UovsK4 | Tom Clancy's Rainbow Six | RTX 2080 Super | 1080 | ultra | 251 | 71 | -71.7 | 212 | 3.0 | -15.5 | gpu |
| 3tGDbXE2lDA | Cyberpunk 2077 | RX 6600 XT | 1080 | yuksek | 79 | 67 | -15.2 | 69 | 1.021 | -12.7 | gpu |
| 3tGDbXE2lDA | Cyberpunk 2077 | RX 6600 XT | 1080 | ultra | 67 | 56 | -16.4 | 57 | 1.021 | -14.9 | gpu |
| 3yGe_PBuq3w | God of War | RTX 3060 Ti | 1080 | ultra | 84 | 105 | +25.0 | 78 | 0.74 | -7.1 | gpu |
| 43FZw5yUUoo | Apex Legends | RX 5500 XT 8GB | 1080 | yuksek | 86 | 82 | -4.7 | 91 | 1.108 | +5.8 | gpu |
| 43QkKjFZAuE | DOOM Eternal | RX 5700 XT | 1080 | dusuk | 250 | 136 | -45.6 | 277 | 1.771 | +10.8 | gpu |
| 4CjDj8igC1c | Cyberpunk 2077 | RTX 3060 12GB | 1080 | orta | 79 | 77 | -2.5 | 79 | 1.025 | +0.0 | gpu |
| 4CjDj8igC1c | Cyberpunk 2077 | RTX 3060 12GB | 1080 | yuksek | 69 | 64 | -7.2 | 66 | 1.025 | -4.3 | gpu |
| 4CjDj8igC1c | Cyberpunk 2077 | RTX 3060 12GB | 1080 | ultra | 55 | 53 | -3.6 | 55 | 1.025 | +0.0 | gpu |
| 4KEcB2UW-jg | Call of Duty: Black Ops  | RX 6700 XT | 1080 | ultra | 124 | 79 | -36.3 | 110 | 1.387 | -11.3 | gpu |
| 4YBF8nKKn5k | Call of Duty: Warzone | RTX 3060 12GB | 1080 | yuksek | 128 | 65 | -49.2 | 118 | 1.816 | -7.8 | gpu |
| 4YBF8nKKn5k | Call of Duty: Warzone | RTX 3060 12GB | 1080 | dusuk | 172 | 97 | -43.6 | 177 | 1.816 | +2.9 | gpu |
| 4Z_nxqU8ROc | Battlefield V | RX 5700 XT | 1080 | ultra | 149 | 110 | -26.2 | 119 | 1.087 | -20.1 | gpu |
| 4Z_nxqU8ROc | Battlefield V | RX 5700 XT | 1080 | dusuk | 185 | 198 | +7.0 | 216 | 1.087 | +16.8 | gpu |
| 4eC52E5BGF4 | Red Dead Redemption 2 | RX 6900 XT | 1080 | ultra | 108 | 187 | +73.1 | 112 | 0.599 | +3.7 | gpu |
| 4rMxzD_rmS4 | Red Dead Redemption 2 | RX 9070 XT | 1440 | ultra | 114 | 175 | +53.5 | 105 | 0.599 | -7.9 | gpu |
| 4rMxzD_rmS4 | Red Dead Redemption 2 | RX 9070 XT | 1080 | ultra | 143 | 247 | +72.7 | 148 | 0.599 | +3.5 | gpu |
| 4uOW12_jfB8 | Call of Duty: Warzone | RX 580 8GB | 1080 | dusuk | 115 | 46 | -60.0 | 82 | 1.796 | -28.7 | gpu |
| 4uOW12_jfB8 | Call of Duty: Warzone | RX 580 8GB | 1080 | yuksek | 85 | 31 | -63.5 | 55 | 1.796 | -35.3 | gpu |
| 50FrfrmUZA0 | ARK: Survival Evolved | RTX 3050 8GB | 1080 | orta | 83 | 102 | +22.9 | 73 | 0.717 | -12.0 | gpu |
| 50FrfrmUZA0 | ARK: Survival Evolved | RTX 3050 8GB | 1080 | yuksek | 59 | 85 | +44.1 | 61 | 0.717 | +3.4 | gpu |
| 55GvqpyvHLs | Black Myth: Wukong | GTX 1060 6GB | 1080 | dusuk | 31 | 53 | +71.0 | 39 | 0.729 | +25.8 | gpu |
| 5BXPTGRjOy8 | Borderlands 3 | GTX 1080 | 1080 | orta | 157 | 109 | -30.6 | 107 | 0.987 | -31.8 | gpu |
| 5BXPTGRjOy8 | Borderlands 3 | GTX 1080 | 1080 | dusuk | 154 | 136 | -11.7 | 134 | 0.987 | -13.0 | gpu |
| 5QyG-Rjqnbo | A Plague Tale: Requiem | RTX 3050 8GB | 1080 | orta | 39 | 51 | +30.8 | 36 | 0.712 | -7.7 | gpu |
| 5QyG-Rjqnbo | A Plague Tale: Requiem | RTX 3050 8GB | 1080 | dusuk | 39 | 64 | +64.1 | 45 | 0.712 | +15.4 | gpu |
| 5T9a-D0mrsg | The Witcher 3: Wild Hunt | GTX 980 Ti | 1080 | yuksek | 47 | 38 | -19.1 | 64 | 1.697 | +36.2 | gpu |
| 5bJpUNQzVtY | Minecraft: Java Edition | RX 6900 XT | 1080 | yuksek | 442 | 113 | -74.4 | 145 | 1.937 | -67.2 | cpu |
| 5bJpUNQzVtY | Minecraft: Java Edition | RX 6900 XT | 1080 | ultra | 381 | 113 | -70.3 | 145 | 1.937 | -61.9 | cpu |
| 5kjHB7XE-eU | Hogwarts Legacy | RX 6600 XT | 1080 | orta | 119 | 93 | -21.8 | 90 | 0.963 | -24.4 | gpu |
| 5kjHB7XE-eU | Hogwarts Legacy | RX 6600 XT | 1080 | yuksek | 74 | 77 | +4.1 | 75 | 0.963 | +1.4 | gpu |
| 5kjHB7XE-eU | Hogwarts Legacy | RX 6600 XT | 1080 | ultra | 67 | 64 | -4.5 | 62 | 0.963 | -7.5 | gpu |
| 60ACgp1uB5E | Delta Force | GTX 1650 | 1080 | dusuk | 83 | 62 | -25.3 | 69 | 1.108 | -16.9 | gpu |
| 62RdN7TB6cA | Baldur's Gate 3 | GTX 1050 Ti | 1080 | dusuk | 38 | 33 | -13.2 | 43 | 1.295 | +13.2 | gpu |
| 62RdN7TB6cA | Baldur's Gate 3 | GTX 1050 Ti | 1080 | ultra | 25 | 16 | -36.0 | 21 | 1.295 | -16.0 | gpu |
| 62RdN7TB6cA | Baldur's Gate 3 | GTX 1050 Ti | 1080 | orta | 38 | 27 | -28.9 | 34 | 1.295 | -10.5 | gpu |
| 64Iwovk02Hw | Horizon Forbidden West C | GTX 1080 | 1080 | yuksek | 48 | 57 | +18.8 | 44 | 0.76 | -8.3 | gpu |
| 64Iwovk02Hw | Horizon Forbidden West C | GTX 1080 | 1080 | ultra | 46 | 48 | +4.3 | 36 | 0.76 | -21.7 | gpu |
| 68XmmZWEyqQ | DOOM Eternal | GTX 1070 | 1080 | dusuk | 176 | 109 | -38.1 | 192 | 1.77 | +9.1 | gpu |
| 6HAGEIaqjcQ | Hell Let Loose | RTX 4060 | 1080 | ultra | 118 | 98 | -16.9 | 98 | — | -16.9 | gpu |
| 6JdLONjyeC4 | Minecraft: Java Edition | GTX 1060 6GB | 1080 | yuksek | 683 | 58 | -91.5 | 111 | 1.912 | -83.7 | gpu |
| 6JdLONjyeC4 | Minecraft: Java Edition | GTX 1060 6GB | 1080 | ultra | 114 | 48 | -57.9 | 92 | 1.912 | -19.3 | gpu |
| 6PpYe3VT2Tw | Resident Evil Village | GTX 1050 Ti | 1080 | ultra | 28 | 25 | -10.7 | 39 | 1.547 | +39.3 | gpu |
| 6W4rd158bzQ | Call of Duty: Modern War | GTX 1650 | 1080 | dusuk | 61 | 40 | -34.4 | 46 | 1.16 | -24.6 | gpu |
| 6bf_Fb5lbzk | Halo: Campaign Evolved | RTX 3060 12GB | 1080 | orta | 42 | 41 | -2.4 | 51 | 1.251 | +21.4 | gpu |
| 6bf_Fb5lbzk | Halo: Campaign Evolved | RTX 3060 12GB | 1080 | dusuk | 50 | 51 | +2.0 | 64 | 1.251 | +28.0 | gpu |
| 6faJegbKxao | Phantom Blade Zero | GTX 1060 6GB | 1080 | dusuk | 39 | 42 | +7.7 | 42 | — | +7.7 | gpu |
| 6j_mPreKEZo | Cyberpunk 2077 | RTX 3060 Ti | 1080 | ultra | 74 | 68 | -8.1 | 69 | 1.025 | -6.8 | gpu |
| 6l0HpJs12HQ | Battlefield 1 | RTX 3060 Ti | 1080 | ultra | 186 | 143 | -23.1 | 179 | 1.253 | -3.8 | gpu |
| 6l0HpJs12HQ | Battlefield 1 | RTX 3060 Ti | 1080 | dusuk | 263 | 258 | -1.9 | 312 | 1.253 | +18.6 | cpu |
| 6sniPFLWCPU | Battlefield 6 | RTX 2070 Super | 1080 | dusuk | 214 | 72 | -66.4 | 134 | 1.869 | -37.4 | gpu |
| 6sniPFLWCPU | Battlefield 6 | RTX 2070 Super | 1080 | ultra | 138 | 40 | -71.0 | 74 | 1.869 | -46.4 | gpu |
| 723l3DPk5ig | Rocket League | GTX 1060 6GB | 1080 | yuksek | 202 | 66 | -67.3 | 121 | 1.838 | -40.1 | gpu |
| 73wEhFT-K1w | DOOM Eternal | RX 590 | 1080 | ultra | 86 | 48 | -44.2 | 85 | 1.764 | -1.2 | gpu |
| 73wEhFT-K1w | DOOM Eternal | RX 590 | 1080 | dusuk | 154 | 87 | -43.5 | 154 | 1.764 | +0.0 | gpu |
| 77bhsgdwNHI | Bodycam | GTX 1650 | 1080 | dusuk | 11 | 29 | +163.6 | 26 | 0.913 | +136.4 | gpu |
| 7A0BsJgA5D8 | Fortnite | GTX 1660 Super | 1080 | yuksek | 90 | 149 | +65.6 | 108 | 0.73 | +20.0 | gpu |
| 7A0BsJgA5D8 | Fortnite | GTX 1660 Super | 1080 | dusuk | 181 | 223 | +23.2 | 163 | 0.73 | -9.9 | gpu |
| 7EULKJatB4I | Battlefield V | GTX 1660 Ti | 1080 | dusuk | 153 | 131 | -14.4 | 142 | 1.087 | -7.2 | gpu |
| 7HYSSl7pLag | Marvel's Guardians of th | RTX 3060 Ti | 1080 | ultra | 141 | 86 | -39.0 | 101 | 1.174 | -28.4 | gpu |
| 7JVWgsArEwY | The Witcher 3: Wild Hunt | GT 1030 | 1080 | dusuk | 20 | 14 | -30.0 | 23 | 1.673 | +15.0 | gpu |
| 7VxM3ApeodM | Battlefield 2042 | GTX 1050 Ti | 1080 | dusuk | 46 | 51 | +10.9 | 45 | 0.888 | -2.2 | gpu |
| 7_SXW-oyMQs | Apex Legends | RX 5700 XT | 1080 | yuksek | 161 | 146 | -9.3 | 161 | 1.103 | +0.0 | gpu |
| 7_SXW-oyMQs | Apex Legends | RX 5700 XT | 1080 | dusuk | 270 | 158 | -41.5 | 242 | 1.103 | -10.4 | gpu |
| 7dh69AgaP3s | Kingdom Come: Deliveranc | GTX 960 4GB | 1080 | dusuk | 32 | 32 | +0.0 | 40 | 1.244 | +25.0 | gpu |
| 7z7JRQ6HEIY | Fortnite | RX 9070 XT | 1080 | yuksek | 143 | 464 | +224.5 | 444 | 0.744 | +210.5 | gpu |
| 86kQ8Dwyiy8 | Resident Evil Village | RX 570 4GB | 1080 | dusuk | 123 | 69 | -43.9 | 81 | 1.174 | -34.1 | gpu |
| 86kQ8Dwyiy8 | Resident Evil Village | RX 570 4GB | 1080 | orta | 122 | 55 | -54.9 | 65 | 1.174 | -46.7 | gpu |
| 88JOJkglOtU | DOOM Eternal | GTX 1660 | 1080 | dusuk | 139 | 92 | -33.8 | 163 | 1.774 | +17.3 | gpu |
| 8CJ7VOhbr_Y | Call of Duty: Warzone | RTX 3060 Ti | 1080 | ultra | 113 | 68 | -39.8 | 124 | 1.821 | +9.7 | gpu |
| 8MGRrAnShnU | Fortnite | RTX 3060 Ti | 1080 | orta | 281 | 333 | +18.5 | 251 | 0.744 | -10.7 | gpu |
| 8MGRrAnShnU | Fortnite | RTX 3060 Ti | 1080 | ultra | 50 | 233 | +366.0 | 174 | 0.744 | +248.0 | gpu |
| 8_kxbOhiNjI | Halo Infinite | RX 570 4GB | 1080 | dusuk | 62 | 53 | -14.5 | 65 | 1.226 | +4.8 | gpu |
| 8hWkLRT4UF0 | Diablo IV | GTX 1050 Ti | 1080 | dusuk | 83 | 67 | -19.3 | 71 | 1.055 | -14.5 | gpu |
| 8hWkLRT4UF0 | Diablo IV | GTX 1050 Ti | 1080 | orta | 57 | 53 | -7.0 | 56 | 1.055 | -1.8 | gpu |
| 8hWkLRT4UF0 | Diablo IV | GTX 1050 Ti | 1080 | yuksek | 39 | 45 | +15.4 | 47 | 1.055 | +20.5 | gpu |
| 8mfs0D1DqiY | Minecraft: Java Edition  | RX 6600 | 1080 | yuksek | 592 | 69 | -88.3 | 69 | — | -88.3 | gpu |
| 90X5Id2ekPE | WUCHANG: Fallen Feathers | RTX 3050 Laptop 4GB | 1080 | dusuk | 21 | 56 | +166.7 | 56 | — | +166.7 | gpu |
| 987HLI7ue6g | Battlefield V | RTX 3060 Ti | 1080 | ultra | 144 | 133 | -7.6 | 146 | 1.098 | +1.4 | gpu |
| 987HLI7ue6g | Battlefield V | RTX 3060 Ti | 1080 | dusuk | 215 | 234 | +8.8 | 264 | 1.098 | +22.8 | gpu |
| 9AyH-c9hFcA | Call of Duty: Black Ops  | RTX 3060 Ti | 1080 | ultra | 89 | 78 | -12.4 | 114 | 1.462 | +28.1 | gpu |
| 9Bko_htOukA | Battlefield 6 | GTX 1660 Super | 1080 | ultra | 89 | 22 | -75.3 | 42 | 1.886 | -52.8 | gpu |
| 9FAWrL9umd8 | Ghostwire: Tokyo | RX 550 4GB | 1080 | dusuk | 44 | 17 | -61.4 | 22 | 1.306 | -50.0 | gpu |
| 9HYvNmczxsE | Apex Legends | RTX 2070 Super | 1080 | yuksek | 155 | 147 | -5.2 | 163 | 1.108 | +5.2 | gpu |
| 9HYvNmczxsE | Apex Legends | RTX 2070 Super | 1080 | dusuk | 247 | 158 | -36.0 | 245 | 1.108 | -0.8 | gpu |
| 9Ivb1cjDjfg | Fortnite | RX 580 8GB | 1080 | yuksek | 77 | 119 | +54.5 | 87 | 0.731 | +13.0 | gpu |
| 9Ivb1cjDjfg | Fortnite | RX 580 8GB | 1080 | dusuk | 125 | 178 | +42.4 | 130 | 0.731 | +4.0 | gpu |
| 9N7wdtxy7p8 | Sons Of The Forest | RTX 4080 | 1080 | ultra | 126 | 136 | +7.9 | 138 | 1.012 | +9.5 | gpu |
| 9XVdh9noUxQ | Battlefield 6 | GTX 1630 | 1080 | dusuk | 29 | 17 | -41.4 | 34 | 1.932 | +17.2 | gpu |
| 9YyvB5FwcaY | Thief | RTX 3050 Laptop 4GB | 1080 | orta | 55 | 312 | +467.3 | 312 | — | +467.3 | cpu |
| 9aflsx-kc0k | Apex Legends | RTX 3080 12GB | 1080 | yuksek | 256 | 162 | -36.7 | 300 | 1.111 | +17.2 | cpu |
| 9cCKl1knH7I | FINAL FANTASY VII REBIRT | RTX 3050 Laptop 4GB | 1080 | dusuk | 39 | 42 | +7.7 | 42 | — | +7.7 | gpu |
| 9yanQPVlQoo | HELLDIVERS 2 | RTX 3060 Ti | 1080 | ultra | 71 | 80 | +12.7 | 77 | 0.952 | +8.5 | gpu |
| 9yanQPVlQoo | HELLDIVERS 2 | RTX 3060 Ti | 1080 | yuksek | 83 | 97 | +16.9 | 92 | 0.952 | +10.8 | gpu |
| A0XEkQ_QBNE | PUBG: BATTLEGROUNDS | GTX 1660 Ti | 1080 | dusuk | 177 | 120 | -32.2 | 161 | 1.346 | -9.0 | gpu |
| A0XEkQ_QBNE | PUBG: BATTLEGROUNDS | GTX 1660 Ti | 1080 | ultra | 104 | 66 | -36.5 | 89 | 1.346 | -14.4 | gpu |
| ABJHA7WDAj0 | Apex Legends | RTX 3060 Ti | 1080 | yuksek | 196 | 162 | -17.3 | 197 | 1.109 | +0.5 | gpu |
| ABJHA7WDAj0 | Apex Legends | RTX 3060 Ti | 1080 | dusuk | 273 | 162 | -40.7 | 295 | 1.109 | +8.1 | gpu |
| ALyiwO14bwg | Subnautica 2 | RTX 3050 Laptop 4GB | 1080 | dusuk | 22 | 45 | +104.5 | 45 | — | +104.5 | gpu |
| AVNgFB5STjs | Halo: Campaign Evolved | RTX 5090 | 1080 | ultra | 150 | 109 | -27.3 | 126 | 1.16 | -16.0 | gpu |
| AZgsg5j29-w | Road to Vostok | GT 710 | 1080 | ultra | 5 | 2 | -60.0 | 3 | 1.577 | -40.0 | gpu |
| AZgsg5j29-w | Road to Vostok | GT 710 | 1080 | dusuk | 7 | 4 | -42.9 | 6 | 1.577 | -14.3 | gpu |
| AZkcXbnp5dI | Battlefield 2042 | RTX 3080 Ti | 1080 | ultra | 99 | 169 | +70.7 | 152 | 0.901 | +53.5 | gpu |
| A_4kyWSLNqY | Battlefield V | RTX 4070 Super | 1080 | ultra | 290 | 214 | -26.2 | 231 | 1.081 | -20.3 | gpu |
| AgTHv99yVxQ | Enlisted | RX 570 4GB | 1080 | dusuk | 111 | 95 | -14.4 | 101 | 1.061 | -9.0 | gpu |
| AgTHv99yVxQ | Enlisted | RX 570 4GB | 1080 | orta | 102 | 76 | -25.5 | 81 | 1.061 | -20.6 | gpu |
| AgTHv99yVxQ | Enlisted | RX 570 4GB | 1080 | yuksek | 97 | 60 | -38.1 | 64 | 1.061 | -34.0 | gpu |
| AgTHv99yVxQ | Enlisted | RX 570 4GB | 1080 | ultra | 83 | 46 | -44.6 | 49 | 1.061 | -41.0 | gpu |
| Amjgnoxg5Pg | Need for Speed Heat | RTX 3050 8GB | 1080 | yuksek | 83 | 82 | -1.2 | 79 | 0.966 | -4.8 | gpu |
| Av0ERC_wZtI | DOOM Eternal | GTX 1660 Super | 1080 | dusuk | 175 | 100 | -42.9 | 177 | 1.765 | +1.1 | gpu |
| B-TWngdThJk | Need for Speed | RTX 2080 Ti | 1080 | dusuk | 129 | 226 | +75.2 | 226 | — | +75.2 | cpu |
| B-TWngdThJk | Need for Speed | RTX 2080 Ti | 1080 | ultra | 105 | 168 | +60.0 | 168 | — | +60.0 | gpu |
| B24xUMTPhyI | Forza Horizon 6 | GTX 1650 | 1080 | yuksek | 42 | 26 | -38.1 | 30 | 1.12 | -28.6 | gpu |
| B24xUMTPhyI | Forza Horizon 6 | GTX 1650 | 1080 | ultra | 20 | 20 | +0.0 | 23 | 1.12 | +15.0 | gpu |
| B7CbGzziC6U | Red Dead Redemption 2 | RTX 2080 | 1080 | ultra | 37 | 104 | +181.1 | 65 | 0.622 | +75.7 | gpu |
| BPGZXNJtOuo | Cyberpunk 2077 | GTX 1060 3GB | 1080 | dusuk | 43 | 47 | +9.3 | 49 | 1.033 | +14.0 | gpu |
| BPGZXNJtOuo | Cyberpunk 2077 | GTX 1060 3GB | 1080 | orta | 29 | 35 | +20.7 | 36 | 1.033 | +24.1 | gpu |
| BPRYZYP5zPo | Resident Evil Requiem | GTX 1650 | 1080 | dusuk | 57 | 38 | -33.3 | 42 | 1.104 | -26.3 | gpu |
| BRrfkqWI8xY | STAR WARS Jedi: Fallen O | RX 5500 XT 8GB | 1080 | ultra | 55 | 123 | +123.6 | 61 | 0.499 | +10.9 | gpu |
| BRrfkqWI8xY | STAR WARS Jedi: Fallen O | RX 5500 XT 8GB | 1080 | yuksek | 68 | 148 | +117.6 | 74 | 0.499 | +8.8 | gpu |
| BRrfkqWI8xY | STAR WARS Jedi: Fallen O | RX 5500 XT 8GB | 1080 | orta | 89 | 173 | +94.4 | 89 | 0.499 | +0.0 | gpu |
| BSACYA-NlKU | Call of Duty: Black Ops  | RTX 5070 | 1080 | ultra | 160 | 112 | -30.0 | 183 | 1.642 | +14.4 | gpu |
| BdNlh0dv17E | Sons Of The Forest | RTX 2060 6GB | 1080 | yuksek | 63 | 47 | -25.4 | 42 | 0.892 | -33.3 | gpu |
| BeyLzEXD_U8 | Forza Horizon 5 | GTX 1650 Super | 1080 | yuksek | 105 | 42 | -60.0 | 76 | 1.802 | -27.6 | gpu |
| BeyLzEXD_U8 | Forza Horizon 5 | GTX 1650 Super | 1080 | ultra | 54 | 32 | -40.7 | 59 | 1.802 | +9.3 | gpu |
| BlulKZ6DkXc | Forza Horizon 5 | GTX 1660 Ti | 1080 | yuksek | 129 | 54 | -58.1 | 97 | 1.798 | -24.8 | gpu |
| BlulKZ6DkXc | Forza Horizon 5 | GTX 1660 Ti | 1080 | ultra | 81 | 42 | -48.1 | 75 | 1.798 | -7.4 | gpu |
| BmGpc0DmGT0 | Minecraft: Java Edition | GTX 1650 | 1080 | yuksek | 496 | 42 | -91.5 | 83 | 1.963 | -83.3 | gpu |
| C4wWwRACZLU | Palworld | GTX 1060 6GB | 1080 | ultra | 36 | 20 | -44.4 | 20 | — | -44.4 | gpu |
| C4wWwRACZLU | Palworld | GTX 1060 6GB | 1080 | yuksek | 36 | 26 | -27.8 | 26 | — | -27.8 | gpu |
| C4wWwRACZLU | Palworld | GTX 1060 6GB | 1080 | orta | 61 | 32 | -47.5 | 32 | — | -47.5 | gpu |
| C4wWwRACZLU | Palworld | GTX 1060 6GB | 1080 | dusuk | 77 | 41 | -46.8 | 41 | — | -46.8 | gpu |
| CA0MUgK3wXE | Nightingale | RTX 4060 | 1080 | orta | 61 | 90 | +47.5 | 90 | — | +47.5 | gpu |
| CA0MUgK3wXE | Nightingale | RTX 4060 | 1080 | dusuk | 69 | 112 | +62.3 | 112 | — | +62.3 | gpu |
| CA0MUgK3wXE | Nightingale | RTX 4060 | 1080 | yuksek | 57 | 75 | +31.6 | 75 | — | +31.6 | gpu |
| CEvOpcg4E5I | Crimson Desert | RTX 3050 8GB | 1080 | dusuk | 47 | 67 | +42.6 | 48 | 0.716 | +2.1 | gpu |
| CIHTk87WYzo | ARK: Survival Ascended | GTX 1660 Super | 1080 | dusuk | 45 | 37 | -17.8 | 25 | 0.678 | -44.4 | gpu |
| CIe5XoqFvSE | Rocket League | GTX 1650 | 1080 | ultra | 141 | 42 | -70.2 | 73 | 1.75 | -48.2 | gpu |
| CLNbAq-OJps | Battlefield 2042 | GTX 1650 Super | 1080 | dusuk | 90 | 79 | -12.2 | 69 | 0.88 | -23.3 | gpu |
| CPWrKzFXX8w | Cyberpunk 2077 | RX 6800 | 1080 | yuksek | 89 | 106 | +19.1 | 110 | 1.033 | +23.6 | gpu |
| CPWrKzFXX8w | Cyberpunk 2077 | RX 6800 | 1080 | ultra | 78 | 88 | +12.8 | 91 | 1.033 | +16.7 | gpu |
| CUZroF1U4Xg | Call of Duty: Warzone | GTX 1080 Ti | 1080 | yuksek | 131 | 71 | -45.8 | 129 | 1.823 | -1.5 | gpu |
| CUZroF1U4Xg | Call of Duty: Warzone | GTX 1080 Ti | 1080 | dusuk | 160 | 106 | -33.8 | 193 | 1.823 | +20.6 | gpu |
| CafT1Et7a9A | Cyberpunk 2077 | RTX 2060 6GB | 1080 | ultra | 53 | 37 | -30.2 | 37 | 1.012 | -30.2 | gpu |
| CafT1Et7a9A | Cyberpunk 2077 | RTX 2060 6GB | 1080 | yuksek | 63 | 48 | -23.8 | 48 | 1.012 | -23.8 | gpu |
| CafT1Et7a9A | Cyberpunk 2077 | RTX 2060 6GB | 1080 | orta | 70 | 60 | -14.3 | 61 | 1.012 | -12.9 | gpu |
| CcXHL4R5row | Red Dead Redemption 2 | GTX 1660 Super | 1080 | dusuk | 103 | 61 | -40.8 | 36 | 0.597 | -65.0 | ram |
| CcXHL4R5row | Red Dead Redemption 2 | GTX 1660 Super | 1080 | ultra | 35 | 34 | -2.9 | 20 | 0.597 | -42.9 | ram |
| CcxSyhDDESM | Forza Horizon 6 | GT 1030 | 1080 | dusuk | 17 | 15 | -11.8 | 17 | 1.14 | +0.0 | gpu |
| CgA7piBtWl0 | Forza Horizon 5 | RX 550 4GB | 1080 | yuksek | 28 | 13 | -53.6 | 24 | 1.792 | -14.3 | gpu |
| CgA7piBtWl0 | Forza Horizon 5 | RX 550 4GB | 1080 | orta | 43 | 17 | -60.5 | 30 | 1.792 | -30.2 | gpu |
| CgnQIaZIGlg | ARK: Survival Ascended | RTX 4080 | 1080 | ultra | 44 | 81 | +84.1 | 90 | 1.11 | +104.5 | gpu |
| CgnQIaZIGlg | ARK: Survival Ascended | RTX 4080 | 1080 | yuksek | 61 | 98 | +60.7 | 109 | 1.11 | +78.7 | gpu |
| CgnQIaZIGlg | ARK: Survival Ascended | RTX 4080 | 1080 | dusuk | 92 | 147 | +59.8 | 163 | 1.11 | +77.2 | gpu |
| Cl8xNvbMMLg | STAR WARS Jedi: Fallen O | RX 5600 XT | 1080 | orta | 122 | 173 | +41.8 | 125 | 0.493 | +2.5 | gpu |
| CqpH4WiHzTU | Cyberpunk 2077 | RX 6700 XT | 1080 | yuksek | 87 | 83 | -4.6 | 85 | 1.025 | -2.3 | gpu |
| CqpH4WiHzTU | Cyberpunk 2077 | RX 6700 XT | 1080 | ultra | 74 | 69 | -6.8 | 70 | 1.025 | -5.4 | gpu |
| Cv-MNNmBFMg | Kingdom Come: Deliveranc | GTX 1080 Ti | 1080 | yuksek | 88 | 59 | -33.0 | 70 | 1.188 | -20.5 | gpu |
| Cx1--bZhNdM | DayZ | GTX 1060 6GB | 1080 | dusuk | 111 | 95 | -14.4 | 95 | — | -14.4 | gpu |
| Cx1--bZhNdM | DayZ | GTX 1060 6GB | 1080 | orta | 105 | 76 | -27.6 | 76 | — | -27.6 | gpu |
| Cx1--bZhNdM | DayZ | GTX 1060 6GB | 1080 | ultra | 78 | 53 | -32.1 | 53 | — | -32.1 | gpu |
| D6s7XtWJC1E | Fortnite | RTX 2060 6GB | 1080 | dusuk | 257 | 260 | +1.2 | 188 | 0.723 | -26.8 | gpu |
| D6s7XtWJC1E | Fortnite | RTX 2060 6GB | 1080 | orta | 178 | 208 | +16.9 | 150 | 0.723 | -15.7 | gpu |
| DI3hDPgoegg | STAR WARS Battlefront II | GT 1030 | 1080 | dusuk | 47 | 30 | -36.2 | 40 | 1.309 | -14.9 | gpu |
| DI3hDPgoegg | STAR WARS Battlefront II | GT 1030 | 1080 | orta | 32 | 24 | -25.0 | 32 | 1.309 | +0.0 | gpu |
| DIqdXkjMUMU | Battlefield V | RTX 3080 12GB | 1080 | ultra | 181 | 207 | +14.4 | 244 | 1.179 | +34.8 | gpu |
| DIqdXkjMUMU | Battlefield V | RTX 3080 12GB | 1080 | dusuk | 307 | 257 | -16.3 | 257 | 1.179 | -16.3 | cpu |
| DPwaN5TKW6o | Fortnite | GTX 1650 Super | 1080 | yuksek | 93 | 119 | +28.0 | 87 | 0.728 | -6.5 | gpu |
| DStjVjJapMc | Fortnite | RTX 3060 12GB | 1080 | dusuk | 242 | 333 | +37.6 | 243 | 0.729 | +0.4 | gpu |
| DX13q9l4rnU | God of War Ragnarök | GTX 1650 | 1080 | dusuk | 40 | 40 | +0.0 | 37 | 0.938 | -7.5 | gpu |
| D_ZwSzddsWE | S.T.A.L.K.E.R. 2: Heart  | GTX 1650 | 1080 | dusuk | 40 | 35 | -12.5 | 24 | 0.701 | -40.0 | gpu |
| Dd7ogyPt0HE | Red Dead Redemption 2 | RTX 3060 Ti | 1080 | ultra | 74 | 116 | +56.8 | 69 | 0.595 | -6.8 | gpu |
| DgDDmPXrQus | Battlefield 6 | RX 5700 XT | 1080 | ultra | 150 | 39 | -74.0 | 74 | 1.888 | -50.7 | gpu |
| DldEu9ibQ_Q | THE FINALS | GTX 1050 Ti | 1080 | dusuk | 55 | 37 | -32.7 | 53 | 1.442 | -3.6 | gpu |
| DlnyRghg_ww | Days Gone | GTX 1660 Ti | 1080 | yuksek | 82 | 67 | -18.3 | 86 | 1.297 | +4.9 | gpu |
| DlnyRghg_ww | Days Gone | GTX 1660 Ti | 1080 | ultra | 65 | 55 | -15.4 | 72 | 1.297 | +10.8 | gpu |
| DuZRGrL5Cyc | PUBG: BATTLEGROUNDS | GTX 1050 3GB | 1080 | dusuk | 78 | 50 | -35.9 | 68 | 1.354 | -12.8 | gpu |
| E0Ue9Noq9bk | S.T.A.L.K.E.R. 2: Heart  | RTX 3060 12GB | 1080 | yuksek | 44 | 57 | +29.5 | 41 | 0.718 | -6.8 | gpu |
| E0Ue9Noq9bk | S.T.A.L.K.E.R. 2: Heart  | RTX 3060 12GB | 1080 | orta | 47 | 68 | +44.7 | 49 | 0.718 | +4.3 | gpu |
| EJw2T1p3IRM | Tom Clancy's Rainbow Six | RTX 3060 Ti | 1080 | ultra | 283 | 75 | -73.5 | 222 | 2.966 | -21.6 | gpu |
| EJw2T1p3IRM | Tom Clancy's Rainbow Six | RTX 3060 Ti | 1080 | dusuk | 460 | 136 | -70.4 | 402 | 2.966 | -12.6 | gpu |
| EbdQI4iZ9oo | STAR WARS Jedi: Fallen O | RX 5700 XT | 1080 | ultra | 106 | 173 | +63.2 | 109 | 0.496 | +2.8 | gpu |
| EbdQI4iZ9oo | STAR WARS Jedi: Fallen O | RX 5700 XT | 1080 | orta | 144 | 173 | +20.1 | 158 | 0.496 | +9.7 | gpu |
| EbvUfYjzOOA | ELDEN RING | RX 6600 | 1080 | yuksek | 60 | 60 | +0.0 | 60 | 1.357 | +0.0 | gpu |
| EeVJ-mI5lu4 | Rust | RTX 3050 8GB | 1080 | ultra | 61 | 40 | -34.4 | 54 | 1.341 | -11.5 | gpu |
| EeVJ-mI5lu4 | Rust | RTX 3050 8GB | 1080 | dusuk | 90 | 72 | -20.0 | 97 | 1.341 | +7.8 | gpu |
| Ef8D53F8FC4 | Tom Clancy's Rainbow Six | GTX 1650 Super | 1080 | yuksek | 125 | 36 | -71.2 | 108 | 2.977 | -13.6 | gpu |
| Ef8D53F8FC4 | Tom Clancy's Rainbow Six | GTX 1650 Super | 1080 | dusuk | 185 | 57 | -69.2 | 171 | 2.977 | -7.6 | gpu |
| Ej2pqCbdiPw | Marvel’s Spider-Man Rema | RTX 2060 6GB | 1080 | ultra | 76 | 66 | -13.2 | 66 | 0.995 | -13.2 | gpu |
| F26waB7GuwM | Grand Theft Auto V Enhan | GTX 1660 Super | 1080 | ultra | 118 | 48 | -59.3 | 99 | 2.058 | -16.1 | cpu |
| FFuvNpT9LOk | PUBG: BATTLEGROUNDS | RTX 3050 8GB | 1080 | yuksek | 146 | 86 | -41.1 | 116 | 1.348 | -20.5 | gpu |
| FOEK9DlfJd0 | Baldur's Gate 3 | RX 6700 XT | 1080 | ultra | 127 | 68 | -46.5 | 84 | 1.24 | -33.9 | gpu |
| F_n3DuaexKg | Fortnite | GTX 1650 | 1080 | yuksek | 47 | 91 | +93.6 | 66 | 0.728 | +40.4 | gpu |
| F_n3DuaexKg | Fortnite | GTX 1650 | 1080 | orta | 86 | 109 | +26.7 | 79 | 0.728 | -8.1 | gpu |
| F_n3DuaexKg | Fortnite | GTX 1650 | 1080 | dusuk | 137 | 136 | -0.7 | 99 | 0.728 | -27.7 | gpu |
| FgG9rBFzKj4 | Battlefield 2042 | RTX 3060 Ti | 1080 | yuksek | 105 | 124 | +18.1 | 112 | 0.899 | +6.7 | gpu |
| FgG9rBFzKj4 | Battlefield 2042 | RTX 3060 Ti | 1080 | dusuk | 125 | 186 | +48.8 | 167 | 0.899 | +33.6 | gpu |
| G1nvVdrj1ic | The Last of Us Part II R | RX 580 8GB | 1080 | orta | 49 | 43 | -12.2 | 49 | 1.129 | +0.0 | gpu |
| G1nvVdrj1ic | The Last of Us Part II R | RX 580 8GB | 1080 | yuksek | 42 | 36 | -14.3 | 41 | 1.129 | -2.4 | gpu |
| GDTGsMtjoi8 | S.T.A.L.K.E.R. 2: Heart  | RX 6600 | 1080 | dusuk | 41 | 79 | +92.7 | 58 | 0.736 | +41.5 | gpu |
| GDTGsMtjoi8 | S.T.A.L.K.E.R. 2: Heart  | RX 6600 | 1080 | orta | 41 | 63 | +53.7 | 47 | 0.736 | +14.6 | gpu |
| GE6xlwViEM8 | S.T.A.L.K.E.R. 2: Heart  | RX 9070 XT | 1080 | ultra | 102 | 127 | +24.5 | 91 | 0.715 | -10.8 | gpu |
| GGhMwUtoJ2I | Grand Theft Auto V Enhan | RTX 2060 6GB | 1080 | ultra | 118 | 56 | -52.5 | 117 | 2.077 | -0.8 | gpu |
| GI6qwGZ02WY | DOOM: The Dark Ages | RTX 5080 | 1080 | ultra | 139 | 88 | -36.7 | 89 | 1.006 | -36.0 | gpu |
| GTnV_libL9Q | Battlefield V | GTX 1060 6GB | 1080 | dusuk | 111 | 56 | -49.5 | 61 | 1.09 | -45.0 | ram |
| GTnV_libL9Q | Battlefield V | GTX 1060 6GB | 1080 | orta | 81 | 45 | -44.4 | 49 | 1.09 | -39.5 | ram |
| GTnV_libL9Q | Battlefield V | GTX 1060 6GB | 1080 | ultra | 69 | 31 | -55.1 | 34 | 1.09 | -50.7 | ram |
| GVy8d6sstTY | Fortnite | RTX 5070 | 1080 | yuksek | 163 | 461 | +182.8 | 340 | 0.739 | +108.6 | gpu |
| GaWX0DD07tg | NARAKA: BLADEPOINT | RTX 3050 Laptop 4GB | 1080 | dusuk | 115 | 111 | -3.5 | 111 | — | -3.5 | cpu |
| GaWX0DD07tg | NARAKA: BLADEPOINT | RTX 3050 Laptop 4GB | 1080 | orta | 71 | 110 | +54.9 | 110 | — | +54.9 | gpu |
| GaWX0DD07tg | NARAKA: BLADEPOINT | RTX 3050 Laptop 4GB | 1080 | yuksek | 74 | 87 | +17.6 | 87 | — | +17.6 | gpu |
| Gutj9b9OsMU | Avatar: Frontiers of Pan | GTX 1060 6GB | 1080 | dusuk | 39 | 36 | -7.7 | 38 | 1.064 | -2.6 | gpu |
| H-_Yfy1Wkis | Black Myth: Wukong | RTX 3060 12GB | 1080 | orta | 52 | 79 | +51.9 | 57 | 0.717 | +9.6 | gpu |
| H65mXZr8q1M | Forza Horizon 5 | RX 6700 XT | 1080 | ultra | 123 | 88 | -28.5 | 160 | 1.814 | +30.1 | gpu |
| H65mXZr8q1M | Forza Horizon 5 | RX 6700 XT | 1080 | yuksek | 240 | 107 | -55.4 | 193 | 1.814 | -19.6 | gpu |
| H6Rj6u_THdA | Need for Speed Heat | RX 5700 XT | 1080 | ultra | 117 | 95 | -18.8 | 93 | 0.979 | -20.5 | gpu |
| H6Rj6u_THdA | Need for Speed Heat | RX 5700 XT | 1080 | dusuk | 127 | 172 | +35.4 | 169 | 0.979 | +33.1 | gpu |
| HCXxnRxJ9xg | Call of Duty: Warzone | RTX 2080 Ti | 1080 | yuksek | 160 | 91 | -43.1 | 165 | 1.827 | +3.1 | gpu |
| HCXxnRxJ9xg | Call of Duty: Warzone | RTX 2080 Ti | 1080 | dusuk | 192 | 136 | -29.2 | 248 | 1.827 | +29.2 | gpu |
| HHvKIoDgYwA | Overwatch 2 | RTX 3050 8GB | 1080 | ultra | 151 | 123 | -18.5 | 136 | 1.103 | -9.9 | gpu |
| HHvKIoDgYwA | Overwatch 2 | RTX 3050 8GB | 1080 | dusuk | 377 | 145 | -61.5 | 245 | 1.103 | -35.0 | gpu |
| HVWCq2f8cZE | S.T.A.L.K.E.R. 2: Heart  | RTX 5070 | 1080 | yuksek | 112 | 118 | +5.4 | 83 | 0.708 | -25.9 | gpu |
| Hi70b2kXHbs | Battlefield 2042 | RX 5700 XT | 1080 | yuksek | 118 | 102 | -13.6 | 91 | 0.885 | -22.9 | gpu |
| Hi70b2kXHbs | Battlefield 2042 | RX 5700 XT | 1080 | dusuk | 115 | 154 | +33.9 | 136 | 0.885 | +18.3 | gpu |
| HxJTOS5cb1w | BattleBit Remastered | GT 1030 | 1080 | dusuk | 120 | 77 | -35.8 | 89 | 1.151 | -25.8 | gpu |
| I1Kf3c9_Vwo | Resident Evil Requiem | RX 9060 XT 16GB | 1080 | ultra | 91 | 79 | -13.2 | 94 | 1.178 | +3.3 | gpu |
| I40dO8lc1ew | Hogwarts Legacy | RTX 3080 Ti | 1080 | ultra | 107 | 128 | +19.6 | 125 | 0.98 | +16.8 | gpu |
| I7QKyjf2Hms | Black Myth: Wukong | GTX 1050 Ti | 1080 | dusuk | 21 | 35 | +66.7 | 25 | 0.725 | +19.0 | gpu |
| IC-gOrD-Wb0 | Battlefield V | GTX 1660 Ti | 1080 | ultra | 101 | 72 | -28.7 | 78 | 1.08 | -22.8 | gpu |
| IPaTq6Fk2oU | Kingdom Come: Deliveranc | RTX 4050 Laptop | 1080 | yuksek | 56 | 45 | -19.6 | 54 | 1.186 | -3.6 | gpu |
| IPaTq6Fk2oU | Kingdom Come: Deliveranc | RTX 4050 Laptop | 1080 | orta | 83 | 57 | -31.3 | 68 | 1.186 | -18.1 | gpu |
| IWrgHESeYQs | Tom Clancy's Rainbow Six | GTX 1080 | 1080 | dusuk | 266 | 91 | -65.8 | 274 | 2.997 | +3.0 | gpu |
| IWrgHESeYQs | Tom Clancy's Rainbow Six | GTX 1080 | 1080 | ultra | 150 | 51 | -66.0 | 152 | 2.997 | +1.3 | gpu |
| I_mUQyCexIk | Counter-Strike 2 | GTX 1060 6GB | 1080 | yuksek | 218 | 132 | -39.4 | 140 | 1.061 | -35.8 | gpu |
| I_mUQyCexIk | Counter-Strike 2 | GTX 1060 6GB | 1080 | dusuk | 248 | 198 | -20.2 | 210 | 1.061 | -15.3 | gpu |
| IaVt4MdISJw | VALORANT | RTX 3050 Laptop 4GB | 1080 | dusuk | 217 | 279 | +28.6 | 338 | 0.756 | +55.8 | cpu |
| IamEZJlce3M | Hogwarts Legacy | GTX 1060 3GB | 1080 | dusuk | 59 | 54 | -8.5 | 53 | 0.971 | -10.2 | gpu |
| J8YM0oMiF5o | Minecraft: Java Edition | GTX 1050 Ti | 1080 | ultra | 73 | 28 | -61.6 | 49 | 1.774 | -32.9 | gpu |
| J8YM0oMiF5o | Minecraft: Java Edition | GTX 1050 Ti | 1080 | yuksek | 96 | 36 | -62.5 | 64 | 1.774 | -33.3 | gpu |
| Jl2XLsaUNbE | Far Cry 5 | GTX 1660 Ti | 1080 | ultra | 104 | 72 | -30.8 | 65 | 0.899 | -37.5 | gpu |
| Jrglnd_FHk0 | Grand Theft Auto V Enhan | RTX 3070 | 1080 | ultra | 188 | 118 | -37.2 | 212 | 2.111 | +12.8 | cpu |
| K8APSJOh0fI | Need for Speed Heat | RX 5700 | 1080 | ultra | 93 | 85 | -8.6 | 82 | 0.967 | -11.8 | gpu |
| K8APSJOh0fI | Need for Speed Heat | RX 5700 | 1080 | dusuk | 136 | 153 | +12.5 | 148 | 0.967 | +8.8 | gpu |
| K953yiaglaA | Apex Legends | RTX 3060 12GB | 1080 | yuksek | 160 | 140 | -12.5 | 155 | 1.105 | -3.1 | gpu |
| KBsFasYBQJ8 | Mafia: Definitive Editio | RTX 3050 Laptop 4GB | 1080 | dusuk | 78 | 110 | +41.0 | 110 | — | +41.0 | gpu |
| KBsFasYBQJ8 | Mafia: Definitive Editio | RTX 3050 Laptop 4GB | 1080 | orta | 64 | 88 | +37.5 | 88 | — | +37.5 | gpu |
| KBsFasYBQJ8 | Mafia: Definitive Editio | RTX 3050 Laptop 4GB | 1080 | yuksek | 58 | 70 | +20.7 | 70 | — | +20.7 | gpu |
| KDeVSY56tcA | Assassin's Creed Shadows | GTX 1060 6GB | 1080 | dusuk | 53 | 39 | -26.4 | 44 | 1.146 | -17.0 | gpu |
| KDmhwOGs9oA | Borderlands 4 | RTX 2060 6GB | 1080 | orta | 26 | 29 | +11.5 | 23 | 0.773 | -11.5 | gpu |
| KDmhwOGs9oA | Borderlands 4 | RTX 2060 6GB | 1080 | dusuk | 35 | 39 | +11.4 | 30 | 0.773 | -14.3 | gpu |
| KYGUDfvCLL4 | Forza Horizon 5 | GTX 1080 Ti | 1080 | ultra | 92 | 75 | -18.5 | 137 | 1.829 | +48.9 | gpu |
| K_GAg8hK1F0 | Call of Duty: Warzone | RTX 2060 6GB | 1080 | dusuk | 174 | 76 | -56.3 | 137 | 1.803 | -21.3 | gpu |
| K_GAg8hK1F0 | Call of Duty: Warzone | RTX 2060 6GB | 1080 | yuksek | 115 | 48 | -58.3 | 87 | 1.803 | -24.3 | gpu |
| KbNti2_KTWg | Battlefield 1 | RX 5700 XT | 1080 | ultra | 200 | 118 | -41.0 | 139 | 1.181 | -30.5 | gpu |
| KxMHZSJ5kgg | Cyberpunk 2077 | GTX 1080 Ti | 1080 | yuksek | 59 | 70 | +18.6 | 73 | 1.035 | +23.7 | gpu |
| KxMHZSJ5kgg | Cyberpunk 2077 | GTX 1080 Ti | 1080 | orta | 68 | 84 | +23.5 | 87 | 1.035 | +27.9 | gpu |
| L4S5PRy81jA | Tom Clancy's Rainbow Six | RX 5700 XT | 1080 | dusuk | 367 | 112 | -69.5 | 334 | 2.987 | -9.0 | gpu |
| LNVwdvm1pAw | PUBG: BATTLEGROUNDS | RTX 2060 Super | 1080 | dusuk | 190 | 152 | -20.0 | 204 | 1.343 | +7.4 | gpu |
| LNVwdvm1pAw | PUBG: BATTLEGROUNDS | RTX 2060 Super | 1080 | ultra | 161 | 84 | -47.8 | 113 | 1.343 | -29.8 | gpu |
| LPvUR5qSCnY | Call of Duty: Warzone | RX 590 | 1080 | dusuk | 120 | 57 | -52.5 | 102 | 1.805 | -15.0 | gpu |
| LPvUR5qSCnY | Call of Duty: Warzone | RX 590 | 1080 | yuksek | 90 | 38 | -57.8 | 68 | 1.805 | -24.4 | gpu |
| LTxGbhMxJ44 | 007 First Light | RTX 5070 Ti | 1080 | ultra | 112 | 102 | -8.9 | 83 | 0.82 | -25.9 | gpu |
| LVvt6QUE7YE | PUBG: BATTLEGROUNDS | RTX 2070 Super | 1080 | dusuk | 140 | 123 | -12.1 | 166 | 1.412 | +18.6 | cpu |
| LXEIKKOxAh4 | PUBG: BATTLEGROUNDS | RTX 2080 Super | 1080 | dusuk | 273 | 202 | -26.0 | 271 | 1.345 | -0.7 | cpu |
| LXEIKKOxAh4 | PUBG: BATTLEGROUNDS | RTX 2080 Super | 1080 | ultra | 207 | 115 | -44.4 | 155 | 1.345 | -25.1 | gpu |
| LZSeNeJ1XZw | Starfield | RX 6600 XT | 1080 | dusuk | 60 | 65 | +8.3 | 62 | 0.954 | +3.3 | gpu |
| LZSeNeJ1XZw | Starfield | RX 6600 XT | 1080 | orta | 63 | 52 | -17.5 | 49 | 0.954 | -22.2 | gpu |
| LZSeNeJ1XZw | Starfield | RX 6600 XT | 1080 | yuksek | 45 | 43 | -4.4 | 41 | 0.954 | -8.9 | gpu |
| LZSeNeJ1XZw | Starfield | RX 6600 XT | 1080 | ultra | 43 | 36 | -16.3 | 34 | 0.954 | -20.9 | gpu |
| LboNqAe88Yk | Forza Horizon 5 | RTX 2060 6GB | 1080 | ultra | 94 | 47 | -50.0 | 85 | 1.799 | -9.6 | gpu |
| LboNqAe88Yk | Forza Horizon 5 | RTX 2060 6GB | 1080 | yuksek | 140 | 62 | -55.7 | 111 | 1.799 | -20.7 | gpu |
| LcsHebyCIbA | Call of Duty: Warzone | GTX 1660 Super | 1080 | dusuk | 111 | 65 | -41.4 | 118 | 1.816 | +6.3 | gpu |
| LcsHebyCIbA | Call of Duty: Warzone | GTX 1660 Super | 1080 | yuksek | 86 | 41 | -52.3 | 75 | 1.816 | -12.8 | gpu |
| LdB_FQZYZ-0 | Avatar: Frontiers of Pan | RTX 3060 Ti | 1080 | yuksek | 75 | 57 | -24.0 | 56 | 0.991 | -25.3 | gpu |
| LdB_FQZYZ-0 | Avatar: Frontiers of Pan | RTX 3060 Ti | 1080 | orta | 79 | 68 | -13.9 | 68 | 0.991 | -13.9 | gpu |
| LiXBHI-UOTk | Grand Theft Auto V Enhan | GTX 1650 | 1080 | ultra | 81 | 29 | -64.2 | 60 | 2.044 | -25.9 | gpu |
| LnmNTBDG7_U | Black Myth: Wukong | RTX 3050 8GB | 1080 | orta | 47 | 59 | +25.5 | 41 | 0.697 | -12.8 | gpu |
| Lq_v3s8YtjM | Fortnite | RTX 3050 8GB | 1080 | ultra | 79 | 137 | +73.4 | 100 | 0.73 | +26.6 | gpu |
| Lq_v3s8YtjM | Fortnite | RTX 3050 8GB | 1080 | yuksek | 117 | 165 | +41.0 | 121 | 0.73 | +3.4 | gpu |
| Lq_v3s8YtjM | Fortnite | RTX 3050 8GB | 1080 | orta | 182 | 198 | +8.8 | 145 | 0.73 | -20.3 | gpu |
| Ly9M29wmNls | Grand Theft Auto V Enhan | GTX 1070 Ti | 1080 | ultra | 116 | 65 | -44.0 | 136 | 2.096 | +17.2 | gpu |
| LyA1JvNEl3g | Battlefield 6 | RTX 2060 Super | 1080 | dusuk | 161 | 59 | -63.4 | 111 | 1.868 | -31.1 | gpu |
| LyA1JvNEl3g | Battlefield 6 | RTX 2060 Super | 1080 | ultra | 128 | 33 | -74.2 | 61 | 1.868 | -52.3 | gpu |
| M1K7erY14zc | Dying Light: The Beast | RTX 5090 | 1080 | ultra | 125 | 174 | +39.2 | 161 | 0.918 | +28.8 | gpu |
| M4P9kuC9qmA | Cyberpunk 2077 | RX 6900 XT | 1080 | orta | 137 | 80 | -41.6 | 118 | 1.039 | -13.9 | cpu |
| M4P9kuC9qmA | Cyberpunk 2077 | RX 6900 XT | 1080 | yuksek | 112 | 80 | -28.6 | 118 | 1.039 | +5.4 | cpu |
| M4P9kuC9qmA | Cyberpunk 2077 | RX 6900 XT | 1080 | ultra | 72 | 80 | +11.1 | 113 | 1.039 | +56.9 | gpu |
| MA-5t-DnEOE | Forza Horizon 5 | RX 6900 XT | 1080 | ultra | 182 | 140 | -23.1 | 209 | 1.826 | +14.8 | cpu |
| MCQwvd2h0kU | DEATH STRANDING 2: ON TH | RTX 4060 | 1080 | orta | 65 | 71 | +9.2 | 71 | — | +9.2 | gpu |
| MLX1MdbhMB0 | Hollow Knight: Silksong | GTX 750 Ti 4GB | 1080 | ultra | 319 | 38 | -88.1 | 84 | 2.183 | -73.7 | gpu |
| MNwpmRKNL3I | Ghost of Tsushima DIRECT | GTX 1050 Ti | 1080 | dusuk | 27 | 39 | +44.4 | 33 | 0.836 | +22.2 | gpu |
| MX9x3CZdIQE | Hogwarts Legacy | RX 580 8GB | 1080 | orta | 50 | 48 | -4.0 | 47 | 0.981 | -6.0 | gpu |
| MX9x3CZdIQE | Hogwarts Legacy | RX 580 8GB | 1080 | yuksek | 36 | 40 | +11.1 | 39 | 0.981 | +8.3 | gpu |
| MX9x3CZdIQE | Hogwarts Legacy | RX 580 8GB | 1080 | ultra | 27 | 33 | +22.2 | 32 | 0.981 | +18.5 | gpu |
| M_IrGHVHlVE | Forza Horizon 6 | RTX 2060 12GB | 1080 | yuksek | 64 | 56 | -12.5 | 64 | 1.138 | +0.0 | gpu |
| Mem8zHxu_JY | Apex Legends | RTX 2080 Super | 1080 | yuksek | 171 | 146 | -14.6 | 186 | 1.109 | +8.8 | gpu |
| MiPl6yRQbLQ | Cyberpunk 2077 | RX 9070 XT | 1080 | ultra | 151 | 143 | -5.3 | 147 | 1.026 | -2.6 | gpu |
| MiSap5el0CY | Call of Duty: Black Ops  | RX 5700 XT | 1080 | yuksek | 113 | 113 | +0.0 | 128 | 1.134 | +13.3 | gpu |
| MiSap5el0CY | Call of Duty: Black Ops  | RX 5700 XT | 1080 | dusuk | 192 | 170 | -11.5 | 192 | 1.134 | +0.0 | gpu |
| MjM5Q7T_Dqg | Red Dead Redemption 2 | RX 6700 XT | 1080 | ultra | 87 | 118 | +35.6 | 69 | 0.588 | -20.7 | gpu |
| MpPAbvp7VxM | Fallout 4 | RX 6700 XT | 1080 | ultra | 139 | 189 | +36.0 | 189 | — | +36.0 | gpu |
| MsFQl2Xgc5Y | Bodycam | RTX 3070 | 1080 | yuksek | 58 | 68 | +17.2 | 50 | 0.746 | -13.8 | gpu |
| N3M6RDl9ApM | Apex Legends | RTX 2080 Ti | 1080 | yuksek | 229 | 162 | -29.3 | 216 | 1.105 | -5.7 | gpu |
| N3M6RDl9ApM | Apex Legends | RTX 2080 Ti | 1080 | dusuk | 279 | 162 | -41.9 | 300 | 1.105 | +7.5 | cpu |
| N6eoBuPPQx4 | Crimson Desert | RTX 5070 | 1080 | ultra | 97 | 103 | +6.2 | 72 | 0.697 | -25.8 | gpu |
| NEVftVVBPig | Forza Horizon 6 | RTX 4060 | 1080 | ultra | 63 | 66 | +4.8 | 76 | 1.155 | +20.6 | gpu |
| NLDtI9d-0Kk | Marvel Rivals | GTX 980 Ti | 1080 | dusuk | 69 | 65 | -5.8 | 62 | 0.962 | -10.1 | gpu |
| N_XEJYV6dcQ | Apex Legends | RTX 2060 Super | 1080 | dusuk | 226 | 122 | -46.0 | 206 | 1.122 | -8.8 | gpu |
| Nd2lS4VWnuw | Cyberpunk 2077 | GTX 1050 Ti | 1080 | orta | 23 | 25 | +8.7 | 26 | 1.028 | +13.0 | gpu |
| NdjpDKMzyIQ | PUBG: BATTLEGROUNDS | RX 5600 XT | 1080 | dusuk | 182 | 145 | -20.3 | 200 | 1.374 | +9.9 | gpu |
| NdjpDKMzyIQ | PUBG: BATTLEGROUNDS | RX 5600 XT | 1080 | ultra | 108 | 80 | -25.9 | 110 | 1.374 | +1.9 | gpu |
| NijJ5KdPtSQ | Battlefield 4 | RTX 3060 Ti | 1080 | ultra | 198 | 364 | +83.8 | 364 | 0.591 | +83.8 | cpu |
| NijJ5KdPtSQ | Battlefield 4 | RTX 3060 Ti | 1080 | dusuk | 349 | 364 | +4.3 | 364 | 0.591 | +4.3 | cpu |
| NxJK4RK_890 | ARC Raiders | RX 9060 XT 16GB | 1080 | ultra | 34 | 89 | +161.8 | 98 | 1.103 | +188.2 | gpu |
| NxJK4RK_890 | ARC Raiders | RX 9060 XT 16GB | 1080 | yuksek | 108 | 108 | +0.0 | 119 | 1.103 | +10.2 | gpu |
| NylcZUqr4Gg | Forza Horizon 5 | RX 570 4GB | 1080 | yuksek | 69 | 37 | -46.4 | 67 | 1.811 | -2.9 | gpu |
| O1CuIixaSj0 | Call of Duty: Modern War | GTX 970 | 1080 | dusuk | 55 | 47 | -14.5 | 60 | 1.273 | +9.1 | gpu |
| O1KfpPLbg2w | Overwatch 2 | RTX 3080 12GB | 1080 | ultra | 399 | 162 | -59.4 | 394 | 1.212 | -1.3 | gpu |
| O1KfpPLbg2w | Overwatch 2 | RTX 3080 12GB | 1080 | dusuk | 390 | 162 | -58.5 | 485 | 1.212 | +24.4 | cpu |
| O7_tYaWAyOw | VALORANT | RTX 3080 Ti | 1080 | yuksek | 490 | 404 | -17.6 | 404 | 0.559 | -17.6 | cpu |
| O7_tYaWAyOw | VALORANT | RTX 3080 Ti | 1080 | dusuk | 552 | 404 | -26.8 | 404 | 0.559 | -26.8 | cpu |
| OD-bIXHfdBo | STAR WARS Battlefront II | RTX 4060 | 1080 | ultra | 195 | 131 | -32.8 | 173 | 1.324 | -11.3 | gpu |
| OJsnpyDLhcM | Apex Legends | GTX 1660 Super | 1080 | yuksek | 123 | 94 | -23.6 | 103 | 1.097 | -16.3 | gpu |
| OJsnpyDLhcM | Apex Legends | GTX 1660 Super | 1080 | dusuk | 184 | 117 | -36.4 | 154 | 1.097 | -16.3 | gpu |
| OLTzqs4gHlk | Tom Clancy's Rainbow Six | RTX 2070 Super | 1080 | dusuk | 322 | 104 | -67.7 | 337 | 2.984 | +4.7 | gpu |
| OLTzqs4gHlk | Tom Clancy's Rainbow Six | RTX 2070 Super | 1080 | ultra | 222 | 62 | -72.1 | 186 | 2.984 | -16.2 | gpu |
| OYQ4UNryT-0 | Battlefield 6 | RTX 2060 6GB | 1080 | dusuk | 178 | 53 | -70.2 | 99 | 1.856 | -44.4 | gpu |
| OYQ4UNryT-0 | Battlefield 6 | RTX 2060 6GB | 1080 | ultra | 101 | 26 | -74.3 | 48 | 1.856 | -52.5 | gpu |
| P1DEYlsUoJM | Clair Obscur: Expedition | RTX 3050 Laptop 4GB | 1080 | dusuk | 41 | 41 | +0.0 | 41 | — | +0.0 | gpu |
| P1DEYlsUoJM | Clair Obscur: Expedition | RTX 3050 Laptop 4GB | 1080 | orta | 28 | 30 | +7.1 | 30 | — | +7.1 | gpu |
| P1gfKzVGVU0 | DOOM Eternal | GTX 1050 Ti | 1080 | dusuk | 68 | 52 | -23.5 | 93 | 1.785 | +36.8 | gpu |
| P213kb5G3UM | Forza Horizon 5 | GTX 1630 | 1080 | yuksek | 45 | 20 | -55.6 | 36 | 1.789 | -20.0 | gpu |
| P213kb5G3UM | Forza Horizon 5 | GTX 1630 | 1080 | orta | 48 | 25 | -47.9 | 46 | 1.789 | -4.2 | gpu |
| P213kb5G3UM | Forza Horizon 5 | GTX 1630 | 1080 | dusuk | 77 | 32 | -58.4 | 57 | 1.789 | -26.0 | gpu |
| P770hRY1OjI | Battlefield V | RTX 3080 Ti | 1080 | ultra | 220 | 218 | -0.9 | 238 | 1.093 | +8.2 | gpu |
| PInEmJf40Ds | ARK: Survival Evolved | GTX 1080 Ti | 1080 | ultra | 68 | 103 | +51.5 | 76 | 0.735 | +11.8 | gpu |
| PPGYNBpan8E | Apex Legends | RTX 3060 Ti | 1080 | dusuk | 260 | 174 | -33.1 | 295 | 1.11 | +13.5 | gpu |
| PQO58M_q4vI | DOOM Eternal | RTX 2060 6GB | 1080 | dusuk | 224 | 117 | -47.8 | 206 | 1.758 | -8.0 | gpu |
| PQXJUM1RN7U | Battlefield 6 | RX 6700 XT | 1080 | yuksek | 90 | 58 | -35.6 | 113 | 1.946 | +25.6 | gpu |
| PQXJUM1RN7U | Battlefield 6 | RX 6700 XT | 1080 | dusuk | 142 | 87 | -38.7 | 170 | 1.946 | +19.7 | gpu |
| PUqOYlNndmI | Call of Duty: Warzone | RX 5700 XT | 1080 | yuksek | 116 | 68 | -41.4 | 124 | 1.824 | +6.9 | gpu |
| PUqOYlNndmI | Call of Duty: Warzone | RX 5700 XT | 1080 | dusuk | 162 | 102 | -37.0 | 185 | 1.824 | +14.2 | gpu |
| PZQ26b5FzKQ | DOOM Eternal | GTX 1080 | 1080 | ultra | 132 | 71 | -46.2 | 125 | 1.769 | -5.3 | gpu |
| PZQ26b5FzKQ | DOOM Eternal | GTX 1080 | 1080 | dusuk | 199 | 128 | -35.7 | 226 | 1.769 | +13.6 | gpu |
| PaVUb4OX9fg | Overwatch 2 | GTX 1660 Super | 1080 | dusuk | 300 | 100 | -66.7 | 228 | 1.138 | -24.0 | gpu |
| PaVUb4OX9fg | Overwatch 2 | GTX 1660 Super | 1080 | yuksek | 196 | 100 | -49.0 | 152 | 1.138 | -22.4 | gpu |
| PaVUb4OX9fg | Overwatch 2 | GTX 1660 Super | 1080 | ultra | 149 | 100 | -32.9 | 126 | 1.138 | -15.4 | gpu |
| PqkO-dDVKFY | Indiana Jones and the Gr | RTX 4070 Super | 1080 | ultra | 114 | 61 | -46.5 | 78 | 1.294 | -31.6 | gpu |
| PsXngbwouZM | Cyberpunk 2077 | GTX 1630 | 1080 | dusuk | 30 | 25 | -16.7 | 25 | 1.023 | -16.7 | gpu |
| Psw0OgnUYVM | Fortnite | RTX 2080 Super | 1080 | dusuk | 300 | 226 | -24.7 | 290 | 0.728 | -3.3 | gpu |
| Psw0OgnUYVM | Fortnite | RTX 2080 Super | 1080 | ultra | 175 | 220 | +25.7 | 160 | 0.728 | -8.6 | gpu |
| PwzcYoFXISs | A Plague Tale: Innocence | RTX 3050 Laptop 4GB | 1080 | dusuk | 92 | 117 | +27.2 | 117 | — | +27.2 | gpu |
| PwzcYoFXISs | A Plague Tale: Innocence | RTX 3050 Laptop 4GB | 1080 | orta | 84 | 93 | +10.7 | 93 | — | +10.7 | gpu |
| PwzcYoFXISs | A Plague Tale: Innocence | RTX 3050 Laptop 4GB | 1080 | yuksek | 75 | 78 | +4.0 | 78 | — | +4.0 | gpu |
| PwzcYoFXISs | A Plague Tale: Innocence | RTX 3050 Laptop 4GB | 1080 | ultra | 74 | 65 | -12.2 | 65 | — | -12.2 | gpu |
| PzvMI6L1Xkc | S.T.A.L.K.E.R. 2: Heart  | RTX 3060 Ti | 1080 | yuksek | 58 | 72 | +24.1 | 51 | 0.714 | -12.1 | gpu |
| Q-RKrSQ8KGE | Forza Horizon 5 | RX 6600 XT | 1080 | ultra | 141 | 72 | -48.9 | 129 | 1.799 | -8.5 | gpu |
| Q-RKrSQ8KGE | Forza Horizon 5 | RX 6600 XT | 1080 | yuksek | 199 | 87 | -56.3 | 156 | 1.799 | -21.6 | gpu |
| Q4_kCz-vQwM | Cyberpunk 2077 | RTX 3050 8GB | 1080 | dusuk | 76 | 72 | -5.3 | 73 | 1.024 | -3.9 | gpu |
| Q4_kCz-vQwM | Cyberpunk 2077 | RTX 3050 8GB | 1080 | orta | 65 | 57 | -12.3 | 59 | 1.024 | -9.2 | gpu |
| Q4_kCz-vQwM | Cyberpunk 2077 | RTX 3050 8GB | 1080 | yuksek | 52 | 48 | -7.7 | 49 | 1.024 | -5.8 | gpu |
| Q4_kCz-vQwM | Cyberpunk 2077 | RTX 3050 8GB | 1080 | ultra | 38 | 40 | +5.3 | 41 | 1.024 | +7.9 | gpu |
| QA92vv-hdVg | Need for Speed Unbound | GTX 1050 Ti | 1080 | orta | 34 | 32 | -5.9 | 36 | 1.147 | +5.9 | gpu |
| QCHw_C1hKjE | Grand Theft Auto V Enhan | GTX 1070 | 1080 | ultra | 89 | 59 | -33.7 | 126 | 2.118 | +41.6 | gpu |
| QK1fVvGN1y0 | Manor Lords | RTX 4080 Super | 1080 | ultra | 183 | 270 | +47.5 | 270 | — | +47.5 | gpu |
| QKilH19Tv0A | STAR WARS Jedi: Fallen O | GTX 1660 Super | 1080 | ultra | 65 | 141 | +116.9 | 70 | 0.498 | +7.7 | gpu |
| QKilH19Tv0A | STAR WARS Jedi: Fallen O | GTX 1660 Super | 1080 | yuksek | 79 | 170 | +115.2 | 84 | 0.498 | +6.3 | gpu |
| QKilH19Tv0A | STAR WARS Jedi: Fallen O | GTX 1660 Super | 1080 | orta | 99 | 173 | +74.7 | 101 | 0.498 | +2.0 | gpu |
| QMVg_ZzBB4M | Apex Legends | RTX 3070 | 1080 | yuksek | 191 | 162 | -15.2 | 224 | 1.111 | +17.3 | gpu |
| QdHDl-e6J1U | ELDEN RING | GTX 1060 6GB | 1080 | yuksek | 49 | 38 | -22.4 | 50 | 1.316 | +2.0 | gpu |
| QdHDl-e6J1U | ELDEN RING | GTX 1060 6GB | 1080 | ultra | 50 | 29 | -42.0 | 38 | 1.316 | -24.0 | gpu |
| QwqOPbyfR7M | Fortnite | GTX 1660 Ti | 1080 | yuksek | 108 | 153 | +41.7 | 112 | 0.73 | +3.7 | gpu |
| R0fc-C3ZBhc | Hogwarts Legacy | RX 570 4GB | 1080 | dusuk | 56 | 52 | -7.1 | 51 | 0.982 | -8.9 | gpu |
| R0fc-C3ZBhc | Hogwarts Legacy | RX 570 4GB | 1080 | orta | 34 | 42 | +23.5 | 41 | 0.982 | +20.6 | gpu |
| R0fc-C3ZBhc | Hogwarts Legacy | RX 570 4GB | 1080 | yuksek | 28 | 33 | +17.9 | 32 | 0.982 | +14.3 | gpu |
| R4dw0nHc0vs | The Crew 2 | RX 580 8GB | 1080 | ultra | 56 | 59 | +5.4 | 40 | 0.686 | -28.6 | gpu |
| R4dw0nHc0vs | The Crew 2 | RX 580 8GB | 1080 | yuksek | 60 | 71 | +18.3 | 49 | 0.686 | -18.3 | gpu |
| R5oSwGZDBaY | Tom Clancy's Rainbow Six | RTX 2060 Super | 1080 | dusuk | 305 | 93 | -69.5 | 277 | 2.964 | -9.2 | gpu |
| R5oSwGZDBaY | Tom Clancy's Rainbow Six | RTX 2060 Super | 1080 | ultra | 208 | 52 | -75.0 | 153 | 2.964 | -26.4 | gpu |
| R69i1deXcRg | DOOM Eternal | RX 5500 XT 8GB | 1080 | ultra | 89 | 48 | -46.1 | 86 | 1.77 | -3.4 | gpu |
| R69i1deXcRg | DOOM Eternal | RX 5500 XT 8GB | 1080 | dusuk | 135 | 87 | -35.6 | 155 | 1.77 | +14.8 | gpu |
| RLzY778niMQ | Resident Evil 7 Biohazar | GTX 1650 | 1080 | ultra | 107 | 38 | -64.5 | 45 | 1.174 | -57.9 | gpu |
| RZtE_pw-ilA | Apex Legends | GTX 1660 Super | 1080 | orta | 138 | 100 | -27.3 | 124 | 1.104 | -9.8 | gpu |
| RdxC7j4xxtQ | Battlefield 6 | RX 5700 XT | 1080 | yuksek | 103 | 47 | -54.4 | 91 | 1.919 | -11.7 | gpu |
| RdxC7j4xxtQ | Battlefield 6 | RX 5700 XT | 1080 | dusuk | 133 | 71 | -46.6 | 136 | 1.919 | +2.3 | gpu |
| ReuDEX-yxMI | ARC Raiders | GTX 1070 | 1080 | dusuk | 79 | 77 | -2.5 | 70 | 0.915 | -11.4 | gpu |
| ReuDEX-yxMI | ARC Raiders | GTX 1070 | 1080 | orta | 58 | 61 | +5.2 | 56 | 0.915 | -3.4 | gpu |
| RtS3OampeVM | Valheim | GTX 1650 Super | 1080 | ultra | 44 | 43 | -2.3 | 53 | 1.251 | +20.5 | gpu |
| RtS3OampeVM | Valheim | GTX 1650 Super | 1080 | orta | 79 | 70 | -11.4 | 88 | 1.251 | +11.4 | gpu |
| RtS3OampeVM | Valheim | GTX 1650 Super | 1080 | dusuk | 144 | 88 | -38.9 | 110 | 1.251 | -23.6 | gpu |
| RxaLjSw4-wM | Cyberpunk 2077 | RTX 3080 Ti | 1080 | ultra | 127 | 86 | -32.3 | 113 | 1.024 | -11.0 | gpu |
| S1rGn6w0yZs | Forza Horizon 5 | RX 6600 | 1080 | ultra | 104 | 64 | -38.5 | 116 | 1.817 | +11.5 | gpu |
| SVzqHpq-V7E | Fall Guys | Iris Xe | 1080 | dusuk | 66 | 25 | -62.1 | 44 | 1.727 | -33.3 | gpu |
| SVzqHpq-V7E | Fall Guys | Iris Xe | 1080 | orta | 44 | 20 | -54.5 | 35 | 1.727 | -20.5 | gpu |
| SVzqHpq-V7E | Fall Guys | Iris Xe | 1080 | yuksek | 46 | 17 | -63.0 | 29 | 1.727 | -37.0 | gpu |
| SXHUD5lLfjQ | Red Dead Redemption 2 | RTX 3080 Ti | 1080 | ultra | 80 | 191 | +138.8 | 117 | 0.614 | +46.2 | gpu |
| SZB6YHDUsew | Forza Horizon 5 | RTX 3070 | 1080 | ultra | 122 | 99 | -18.9 | 181 | 1.829 | +48.4 | gpu |
| SZWKA6W6cUQ | ARMORED CORE VI FIRES OF | RX 6700 XT | 1080 | ultra | 113 | 97 | -14.2 | 99 | 1.02 | -12.4 | gpu |
| SgoUw8zr6ww | SILENT HILL: Townfall | RTX 4060 | 1080 | yuksek | 73 | 39 | -46.6 | 39 | — | -46.6 | gpu |
| SjBMcMFnjjU | PUBG: BATTLEGROUNDS | RTX 2080 Ti | 1080 | dusuk | 185 | 202 | +9.2 | 273 | 1.414 | +47.6 | cpu |
| SjBMcMFnjjU | PUBG: BATTLEGROUNDS | RTX 2080 Ti | 1080 | ultra | 187 | 134 | -28.3 | 190 | 1.414 | +1.6 | gpu |
| Sjm6MEglsM0 | Battlefield 6 | RTX 3060 12GB | 1080 | yuksek | 71 | 45 | -36.6 | 88 | 1.936 | +23.9 | gpu |
| T2yIperm1E8 | Fortnite | RTX 2070 Super | 1080 | dusuk | 269 | 188 | -30.1 | 256 | 0.728 | -4.8 | gpu |
| T2yIperm1E8 | Fortnite | RTX 2070 Super | 1080 | ultra | 147 | 188 | +27.9 | 141 | 0.728 | -4.1 | gpu |
| T6vKgiXzAAo | Apex Legends | RTX 3080 12GB | 1080 | dusuk | 289 | 174 | -39.8 | 323 | 1.119 | +11.8 | cpu |
| T9LzkzyGpmI | Battlefield 4 | GTX 1050 Ti | 1080 | ultra | 68 | 171 | +151.5 | 97 | 0.564 | +42.6 | gpu |
| T9LzkzyGpmI | Battlefield 4 | GTX 1050 Ti | 1080 | orta | 139 | 248 | +78.4 | 140 | 0.564 | +0.7 | gpu |
| T9LzkzyGpmI | Battlefield 4 | GTX 1050 Ti | 1080 | yuksek | 113 | 206 | +82.3 | 116 | 0.564 | +2.7 | gpu |
| TGJLQUvy8UA | Tom Clancy's Rainbow Six | GTX 1660 Ti | 1080 | dusuk | 221 | 74 | -66.5 | 220 | 2.983 | -0.5 | gpu |
| TGJLQUvy8UA | Tom Clancy's Rainbow Six | GTX 1660 Ti | 1080 | ultra | 139 | 41 | -70.5 | 122 | 2.983 | -12.2 | gpu |
| TRcglDX6-cY | Marvel’s Spider-Man Rema | GTX 1660 Ti | 1080 | ultra | 51 | 59 | +15.7 | 62 | 1.061 | +21.6 | gpu |
| TRcglDX6-cY | Marvel’s Spider-Man Rema | GTX 1660 Ti | 1080 | yuksek | 52 | 71 | +36.5 | 75 | 1.061 | +44.2 | gpu |
| TUuYUUcWCR4 | Anno 117: Pax Romana | RTX 5090 | 1080 | dusuk | 389 | 257 | -33.9 | 257 | — | -33.9 | cpu |
| TX4ppC0zMlI | Dying Light: The Beast | GTX 1060 6GB | 1080 | dusuk | 46 | 44 | -4.3 | 36 | 0.833 | -21.7 | gpu |
| Tfj2NCZzOBU | Apex Legends | GTX 1080 | 1080 | yuksek | 121 | 120 | -0.8 | 133 | 1.109 | +9.9 | gpu |
| TjnEW7N0v_o | Delta Force | GTX 1060 6GB | 1080 | dusuk | 68 | 81 | +19.1 | 102 | 1.247 | +50.0 | gpu |
| TzDkVVa9UVA | Cyberpunk 2077 | RTX 3060 Laptop | 1080 | yuksek | 64 | 54 | -15.6 | 56 | 1.024 | -12.5 | gpu |
| U7b_M-Bdhgk | Battlefield 6 | RTX 3060 Ti | 1080 | yuksek | 55 | 57 | +3.6 | 113 | 1.969 | +105.5 | gpu |
| U7b_M-Bdhgk | Battlefield 6 | RTX 3060 Ti | 1080 | dusuk | 150 | 86 | -42.7 | 170 | 1.969 | +13.3 | gpu |
| UDtXXZhUNt4 | Marvel Rivals | RX 580 8GB | 1080 | dusuk | 57 | 53 | -7.0 | 51 | 0.961 | -10.5 | gpu |
| UEoO3z9piE0 | Stray | RTX 3050 8GB | 1080 | yuksek | 84 | 137 | +63.1 | 137 | — | +63.1 | gpu |
| UK3WpStdU4s | Battlefield V | RTX 3090 | 1080 | ultra | 181 | 222 | +22.7 | 251 | 1.128 | +38.7 | gpu |
| UK3WpStdU4s | Battlefield V | RTX 3090 | 1080 | dusuk | 224 | 245 | +9.4 | 293 | 1.128 | +30.8 | cpu |
| UUqhDD6gL-w | PUBG: BATTLEGROUNDS | RTX 3080 Ti | 1080 | ultra | 292 | 199 | -31.8 | 271 | 1.359 | -7.2 | gpu |
| UaYWhnbkdoE | Tom Clancy's Rainbow Six | RTX 3080 12GB | 1080 | ultra | 381 | 116 | -69.6 | 349 | 3.0 | -8.4 | gpu |
| UaYWhnbkdoE | Tom Clancy's Rainbow Six | RTX 3080 12GB | 1080 | dusuk | 502 | 149 | -70.3 | 596 | 3.0 | +18.7 | cpu |
| UeafmnTW0og | Starfield | RX 6600 | 1080 | yuksek | 31 | 38 | +22.6 | 39 | 1.017 | +25.8 | gpu |
| UnTB3AkNkno | Borderlands 4 | GTX 1060 6GB | 1080 | dusuk | 19 | 27 | +42.1 | 22 | 0.816 | +15.8 | gpu |
| Uoh4A6jHOyI | Indiana Jones and the Gr | RTX 3050 8GB | 1080 | dusuk | 67 | 40 | -40.3 | 40 | — | -40.3 | gpu |
| Ur-OLMWR5_o | The Crew 2 | RTX 4060 | 1080 | ultra | 60 | 127 | +111.7 | 119 | 0.93 | +98.3 | gpu |
| Ut9Iup6Lt7A | S.T.A.L.K.E.R. 2: Heart  | RTX 3070 Laptop | 1080 | dusuk | 54 | 90 | +66.7 | 71 | 0.736 | +31.5 | gpu |
| Ut9Iup6Lt7A | S.T.A.L.K.E.R. 2: Heart  | RTX 3070 Laptop | 1080 | orta | 50 | 77 | +54.0 | 57 | 0.736 | +14.0 | gpu |
| Ut9Iup6Lt7A | S.T.A.L.K.E.R. 2: Heart  | RTX 3070 Laptop | 1080 | yuksek | 44 | 64 | +45.5 | 47 | 0.736 | +6.8 | gpu |
| V5EMmP7SCkE | Forza Horizon 5 | GTX 1050 Ti | 1080 | dusuk | 74 | 43 | -41.9 | 79 | 1.824 | +6.8 | gpu |
| V5EMmP7SCkE | Forza Horizon 5 | GTX 1050 Ti | 1080 | orta | 58 | 35 | -39.7 | 63 | 1.824 | +8.6 | gpu |
| V5EMmP7SCkE | Forza Horizon 5 | GTX 1050 Ti | 1080 | yuksek | 53 | 27 | -49.1 | 50 | 1.824 | -5.7 | gpu |
| V5EMmP7SCkE | Forza Horizon 5 | GTX 1050 Ti | 1080 | ultra | 32 | 21 | -34.4 | 39 | 1.824 | +21.9 | gpu |
| VNxwBbbyqHE | Red Dead Redemption 2 | RTX 3070 | 1080 | ultra | 76 | 132 | +73.7 | 79 | 0.599 | +3.9 | gpu |
| VRGFLhrvVMk | Fortnite | RX 6900 XT | 1080 | ultra | 248 | 245 | -1.2 | 275 | 0.733 | +10.9 | gpu |
| VRGFLhrvVMk | Fortnite | RX 6900 XT | 1080 | dusuk | 427 | 245 | -42.6 | 496 | 0.733 | +16.2 | gpu |
| VVkkMRQKStk | Starfield | RTX 2060 6GB | 1080 | orta | 33 | 36 | +9.1 | 35 | 0.988 | +6.1 | gpu |
| VVkkMRQKStk | Starfield | RTX 2060 6GB | 1080 | yuksek | 33 | 27 | -18.2 | 27 | 0.988 | -18.2 | gpu |
| VWfKChnHzHI | Valheim | GTX 1050 Ti | 1080 | yuksek | 44 | 36 | -18.2 | 42 | 1.176 | -4.5 | gpu |
| VWfKChnHzHI | Valheim | GTX 1050 Ti | 1080 | orta | 58 | 46 | -20.7 | 54 | 1.176 | -6.9 | gpu |
| VWfKChnHzHI | Valheim | GTX 1050 Ti | 1080 | dusuk | 90 | 57 | -36.7 | 67 | 1.176 | -25.6 | gpu |
| VfxHxScybKM | Red Dead Redemption 2 | GTX 1080 | 1080 | ultra | 42 | 79 | +88.1 | 46 | 0.589 | +9.5 | gpu |
| VfxHxScybKM | Red Dead Redemption 2 | GTX 1080 | 1080 | dusuk | 113 | 142 | +25.7 | 84 | 0.589 | -25.7 | gpu |
| Vkia2ihmLck | Battlefield 6 | GTX 1660 Ti | 1080 | dusuk | 72 | 47 | -34.7 | 92 | 1.961 | +27.8 | gpu |
| Vkia2ihmLck | Battlefield 6 | GTX 1660 Ti | 1080 | orta | 47 | 37 | -21.3 | 73 | 1.961 | +55.3 | gpu |
| VosMPuwcqqU | The Blood of Dawnwalker | RTX 4060 | 1080 | orta | 58 | 83 | +43.1 | 83 | — | +43.1 | gpu |
| VosMPuwcqqU | The Blood of Dawnwalker | RTX 4060 | 1080 | dusuk | 60 | 103 | +71.7 | 103 | — | +71.7 | gpu |
| Vw7GOZb8zkk | Hollow Knight: Silksong | GT 710 | 1080 | dusuk | 66 | 14 | -78.8 | 14 | — | -78.8 | gpu |
| W6KhNdAWyvA | Call of Duty: Warzone | GTX 1660 Ti | 1080 | dusuk | 127 | 67 | -47.2 | 121 | 1.811 | -4.7 | gpu |
| W6KhNdAWyvA | Call of Duty: Warzone | GTX 1660 Ti | 1080 | yuksek | 92 | 42 | -54.3 | 77 | 1.811 | -16.3 | gpu |
| WLFwHpKlJU4 | Battlefield 2042 | GTX 1080 Ti | 1080 | yuksek | 101 | 107 | +5.9 | 95 | 0.891 | -5.9 | gpu |
| WLFwHpKlJU4 | Battlefield 2042 | GTX 1080 Ti | 1080 | dusuk | 124 | 160 | +29.0 | 143 | 0.891 | +15.3 | gpu |
| WToWrxuGles | Battlefield 6 | RX 580 8GB | 1080 | dusuk | 56 | 36 | -35.7 | 71 | 1.937 | +26.8 | gpu |
| WYe_ptZvnQ4 | Dead Island 2 | GTX 1650 | 1080 | dusuk | 83 | 35 | -57.8 | 71 | 1.992 | -14.5 | gpu |
| WYe_ptZvnQ4 | Dead Island 2 | GTX 1650 | 1080 | orta | 59 | 26 | -55.9 | 53 | 1.992 | -10.2 | gpu |
| WkSErdPMOK0 | Grand Theft Auto V Enhan | GTX 1050 3GB | 1080 | yuksek | 110 | 24 | -78.2 | 48 | 1.984 | -56.4 | gpu |
| Wnc9pzKYHGs | Call of Duty: Warzone | RTX 3080 Ti | 1080 | ultra | 150 | 112 | -25.3 | 204 | 1.827 | +36.0 | gpu |
| WtPh2WAdcC8 | Hogwarts Legacy | RTX 3060 Ti | 1080 | yuksek | 81 | 94 | +16.0 | 92 | 0.98 | +13.6 | gpu |
| WtPh2WAdcC8 | Hogwarts Legacy | RTX 3060 Ti | 1080 | ultra | 74 | 78 | +5.4 | 76 | 0.98 | +2.7 | gpu |
| WyPIvHGgoYE | Need for Speed Heat | GTX 1650 Super | 1080 | dusuk | 104 | 49 | -52.9 | 47 | 0.972 | -54.8 | ram |
| WyPIvHGgoYE | Need for Speed Heat | GTX 1650 Super | 1080 | ultra | 64 | 24 | -62.5 | 23 | 0.972 | -64.1 | ram |
| Wyk0eDTSWbo | Cyberpunk 2077 | GTX 1060 6GB | 1080 | dusuk | 45 | 52 | +15.6 | 53 | 1.033 | +17.8 | gpu |
| Wyk0eDTSWbo | Cyberpunk 2077 | GTX 1060 6GB | 1080 | orta | 40 | 41 | +2.5 | 43 | 1.033 | +7.5 | gpu |
| Wyk0eDTSWbo | Cyberpunk 2077 | GTX 1060 6GB | 1080 | yuksek | 30 | 33 | +10.0 | 34 | 1.033 | +13.3 | gpu |
| XLtGRhflR3o | Forza Horizon 6 | RTX 3060 12GB | 1080 | ultra | 70 | 57 | -18.6 | 64 | 1.123 | -8.6 | gpu |
| XLtGRhflR3o | Forza Horizon 6 | RTX 3060 12GB | 1080 | yuksek | 83 | 68 | -18.1 | 77 | 1.123 | -7.2 | gpu |
| XoTeGWvp-X4 | Call of Duty: Warzone | RTX 2080 | 1080 | yuksek | 140 | 74 | -47.1 | 134 | 1.822 | -4.3 | gpu |
| XoTeGWvp-X4 | Call of Duty: Warzone | RTX 2080 | 1080 | dusuk | 166 | 110 | -33.7 | 198 | 1.822 | +19.3 | cpu |
| YDtsARV4Q0E | Call of Duty: Warzone | RTX 2060 6GB | 1080 | ultra | 108 | 37 | -65.6 | 67 | 1.804 | -37.7 | gpu |
| YIzBHEbtjLQ | The Last of Us Part I | RTX 3060 12GB | 1080 | yuksek | 71 | 69 | -2.8 | 64 | 0.928 | -9.9 | gpu |
| YKvcBwm2gRY | Grand Theft Auto V Enhan | RTX 3060 12GB | 1080 | ultra | 187 | 82 | -56.1 | 169 | 2.066 | -9.6 | gpu |
| YU5iRGIWAPM | Call of Duty: Warzone | GTX 1660 | 1080 | dusuk | 136 | 60 | -55.9 | 107 | 1.8 | -21.3 | gpu |
| YU5iRGIWAPM | Call of Duty: Warzone | GTX 1660 | 1080 | yuksek | 98 | 38 | -61.2 | 68 | 1.8 | -30.6 | gpu |
| YVDdofcTE3I | Need for Speed Heat | GTX 1660 Ti | 1080 | dusuk | 107 | 113 | +5.6 | 111 | 0.983 | +3.7 | gpu |
| YVDdofcTE3I | Need for Speed Heat | GTX 1660 Ti | 1080 | ultra | 59 | 63 | +6.8 | 62 | 0.983 | +5.1 | gpu |
| YVZQeYhwh3M | 007 First Light | GTX 1660 Super | 1080 | dusuk | 30 | 47 | +56.7 | 43 | 0.915 | +43.3 | gpu |
| YaNLrB7XS4s | Kingdom Come: Deliveranc | GTX 1060 6GB | 1080 | dusuk | 70 | 46 | -34.3 | 58 | 1.28 | -17.1 | gpu |
| YaNLrB7XS4s | Kingdom Come: Deliveranc | GTX 1060 6GB | 1080 | orta | 38 | 37 | -2.6 | 47 | 1.28 | +23.7 | gpu |
| YaNLrB7XS4s | Kingdom Come: Deliveranc | GTX 1060 6GB | 1080 | yuksek | 31 | 29 | -6.5 | 37 | 1.28 | +19.4 | gpu |
| YaNLrB7XS4s | Kingdom Come: Deliveranc | GTX 1060 6GB | 1080 | ultra | 21 | 22 | +4.8 | 28 | 1.28 | +33.3 | gpu |
| YbTrFRQlkkA | Assassin's Creed Valhall | RTX 3070 | 1080 | ultra | 88 | 149 | +69.3 | 70 | 0.468 | -20.5 | gpu |
| YbTrFRQlkkA | Assassin's Creed Valhall | RTX 3070 | 1080 | orta | 112 | 216 | +92.9 | 101 | 0.468 | -9.8 | gpu |
| YrYCmaO7ZJQ | The Witcher 3: Wild Hunt | GTX 1050 Ti | 1080 | dusuk | 44 | 32 | -27.3 | 54 | 1.683 | +22.7 | gpu |
| Z4eJlz1n41c | Call of Duty: Warzone | GTX 1650 Super | 1080 | dusuk | 115 | 52 | -54.8 | 94 | 1.807 | -18.3 | gpu |
| Z4eJlz1n41c | Call of Duty: Warzone | GTX 1650 Super | 1080 | yuksek | 71 | 33 | -53.5 | 60 | 1.807 | -15.5 | gpu |
| ZA6RHB3ySSc | Fortnite | RTX 3060 Ti | 1080 | yuksek | 188 | 281 | +49.5 | 204 | 0.727 | +8.5 | gpu |
| ZA6RHB3ySSc | Fortnite | RTX 3060 Ti | 1080 | dusuk | 412 | 422 | +2.4 | 307 | 0.727 | -25.5 | gpu |
| ZH74CmtLU1M | Fortnite | RTX 3070 | 1080 | yuksek | 95 | 312 | +228.4 | 237 | 0.741 | +149.5 | gpu |
| ZHlUMKdD3eE | Detroit: Become Human | RTX 3050 Laptop 4GB | 1080 | ultra | 45 | 52 | +15.6 | 52 | — | +15.6 | gpu |
| ZMKyTAlfbU8 | PUBG: BATTLEGROUNDS | RTX 2070 Super | 1080 | ultra | 184 | 101 | -45.1 | 136 | 1.342 | -26.1 | gpu |
| ZR6yiqfBH0c | Battlefield 2042 | GTX 1080 | 1080 | dusuk | 111 | 126 | +13.5 | 113 | 0.899 | +1.8 | gpu |
| ZR6yiqfBH0c | Battlefield 2042 | GTX 1080 | 1080 | yuksek | 60 | 84 | +40.0 | 75 | 0.899 | +25.0 | gpu |
| ZR6yiqfBH0c | Battlefield 2042 | GTX 1080 | 1080 | orta | 80 | 101 | +26.2 | 90 | 0.899 | +12.5 | gpu |
| ZYRqFmHmgz0 | S.T.A.L.K.E.R. 2: Heart  | RX 6700 XT | 1080 | yuksek | 50 | 73 | +46.0 | 53 | 0.72 | +6.0 | gpu |
| ZYRqFmHmgz0 | S.T.A.L.K.E.R. 2: Heart  | RX 6700 XT | 1080 | orta | 64 | 88 | +37.5 | 63 | 0.72 | -1.6 | gpu |
| Z_NV9fJYigY | Battlefield 6 | RTX 3080 Ti | 1080 | yuksek | 143 | 94 | -34.3 | 184 | 1.954 | +28.7 | gpu |
| Z_NV9fJYigY | Battlefield 6 | RTX 3080 Ti | 1080 | dusuk | 203 | 141 | -30.5 | 276 | 1.954 | +36.0 | gpu |
| Z_lybus38pg | Days Gone | GTX 1650 | 1080 | dusuk | 75 | 59 | -21.3 | 71 | 1.194 | -5.3 | gpu |
| Z_lybus38pg | Days Gone | GTX 1650 | 1080 | orta | 61 | 47 | -23.0 | 57 | 1.194 | -6.6 | gpu |
| Z_lybus38pg | Days Gone | GTX 1650 | 1080 | yuksek | 57 | 38 | -33.3 | 45 | 1.194 | -21.1 | gpu |
| Z_lybus38pg | Days Gone | GTX 1650 | 1080 | ultra | 43 | 29 | -32.6 | 34 | 1.194 | -20.9 | gpu |
| ZgZJen0d0ys | Cyberpunk 2077 | Arc A770 16GB | 1080 | yuksek | 77 | 62 | -19.5 | 63 | 1.017 | -18.2 | gpu |
| ZgZJen0d0ys | Cyberpunk 2077 | Arc A770 16GB | 1080 | ultra | 69 | 51 | -26.1 | 52 | 1.017 | -24.6 | gpu |
| _QNzEsJ0zws | Apex Legends | GTX 780 Ti | 1080 | orta | 68 | 74 | +8.8 | 82 | 1.112 | +20.6 | gpu |
| _QNzEsJ0zws | Apex Legends | GTX 780 Ti | 1080 | dusuk | 99 | 92 | -7.1 | 102 | 1.112 | +3.0 | gpu |
| _SAku_PNuh0 | Tom Clancy's Rainbow Six | RTX 3060 12GB | 1080 | ultra | 205 | 59 | -71.2 | 176 | 2.969 | -14.1 | gpu |
| _SAku_PNuh0 | Tom Clancy's Rainbow Six | RTX 3060 12GB | 1080 | dusuk | 384 | 107 | -72.1 | 318 | 2.969 | -17.2 | gpu |
| _XwLkQIN59I | HELLDIVERS 2 | GTX 1650 | 1080 | dusuk | 55 | 47 | -14.5 | 43 | 0.907 | -21.8 | gpu |
| _av6qG6Mn0Y | The Outer Worlds 2 | RTX 3050 Laptop 4GB | 1080 | dusuk | 55 | 33 | -40.0 | 40 | 1.196 | -27.3 | gpu |
| _av6qG6Mn0Y | The Outer Worlds 2 | RTX 3050 Laptop 4GB | 1080 | orta | 25 | 25 | +0.0 | 29 | 1.196 | +16.0 | gpu |
| _vVK-T3FYXI | Battlefield 6 | GTX 1070 | 1080 | dusuk | 58 | 49 | -15.5 | 96 | 1.951 | +65.5 | gpu |
| _z2oH5n43Gw | Minecraft: Java Edition | RTX 4060 | 1080 | yuksek | 783 | 126 | -83.9 | 247 | 1.963 | -68.5 | gpu |
| abBZrV39B6Q | Grand Theft Auto V Enhan | RX 550 4GB | 1080 | orta | 105 | 20 | -81.0 | 41 | 2.024 | -61.0 | gpu |
| abBZrV39B6Q | Grand Theft Auto V Enhan | RX 550 4GB | 1080 | yuksek | 52 | 16 | -69.2 | 32 | 2.024 | -38.5 | gpu |
| ahcjrN302w0 | Dying Light: The Beast | RTX 4060 | 1080 | yuksek | 54 | 63 | +16.7 | 57 | 0.908 | +5.6 | gpu |
| ahcjrN302w0 | Dying Light: The Beast | RTX 4060 | 1080 | orta | 60 | 76 | +26.7 | 69 | 0.908 | +15.0 | gpu |
| ahpHUXT1_Bw | Halo: Campaign Evolved | RX 9070 XT | 1080 | ultra | 109 | 76 | -30.3 | 87 | 1.15 | -20.2 | gpu |
| ahpHUXT1_Bw | Halo: Campaign Evolved | RX 9070 XT | 1080 | dusuk | 160 | 137 | -14.4 | 150 | 1.15 | -6.2 | cpu |
| auHbfy_sOxc | REMNANT II | RTX 4070 | 1080 | ultra | 56 | 103 | +83.9 | 65 | 0.628 | +16.1 | gpu |
| bI7PJE7--24 | Assassin's Creed Valhall | RTX 3060 Ti | 1080 | orta | 85 | 190 | +123.5 | 98 | 0.515 | +15.3 | gpu |
| bI7PJE7--24 | Assassin's Creed Valhall | RTX 3060 Ti | 1080 | ultra | 61 | 131 | +114.8 | 68 | 0.515 | +11.5 | gpu |
| bKg1gZohQYk | Call of Duty: Black Ops  | RTX 4060 | 1080 | ultra | 120 | 62 | -48.3 | 95 | 1.526 | -20.8 | gpu |
| bMMLOmEG800 | Call of Duty: Modern War | GTX 1660 Super | 1080 | yuksek | 90 | 73 | -18.9 | 83 | 1.129 | -7.8 | gpu |
| bMMLOmEG800 | Call of Duty: Modern War | GTX 1660 Super | 1080 | orta | 121 | 88 | -27.3 | 99 | 1.129 | -18.2 | gpu |
| bMMLOmEG800 | Call of Duty: Modern War | GTX 1660 Super | 1080 | dusuk | 131 | 110 | -16.0 | 124 | 1.129 | -5.3 | gpu |
| bQbkRtXURPY | Tom Clancy's Rainbow Six | RTX 2080 Ti | 1080 | yuksek | 195 | 100 | -48.7 | 299 | 3.0 | +53.3 | gpu |
| bW1U8UGqI0I | Battlefield V | RX 6900 XT | 1080 | ultra | 181 | 214 | +18.2 | 240 | 1.125 | +32.6 | gpu |
| bW1U8UGqI0I | Battlefield V | RX 6900 XT | 1080 | dusuk | 221 | 234 | +5.9 | 280 | 1.125 | +26.7 | cpu |
| bf2jbanF-qI | Fortnite | RX 5500 XT 8GB | 1080 | ultra | 90 | 108 | +20.0 | 77 | 0.717 | -14.4 | gpu |
| bf2jbanF-qI | Fortnite | RX 5500 XT 8GB | 1080 | dusuk | 321 | 194 | -39.6 | 139 | 0.717 | -56.7 | gpu |
| bkxMvhEbDk4 | Arena Breakout: Infinite | RTX 4090 | 1080 | yuksek | 239 | 205 | -14.2 | 205 | — | -14.2 | cpu |
| bqLOybQnvzc | HELLDIVERS 2 | GTX 1080 Ti | 1080 | yuksek | 61 | 83 | +36.1 | 80 | 0.962 | +31.1 | gpu |
| bqrMerKEVlQ | Diablo IV | RTX 3060 Ti | 1080 | ultra | 210 | 134 | -36.2 | 131 | 0.973 | -37.6 | gpu |
| c5FVyQ1V5HA | Ghostwire: Tokyo | GTX 1060 6GB | 1080 | dusuk | 73 | 54 | -26.0 | 82 | 1.533 | +12.3 | gpu |
| cZZWVrZOJrw | S.T.A.L.K.E.R. 2: Heart  | RTX 2060 6GB | 1080 | dusuk | 42 | 67 | +59.5 | 48 | 0.724 | +14.3 | gpu |
| cmm4i6dwFWA | Marvel’s Spider-Man Rema | GTX 1050 Ti | 1080 | orta | 43 | 43 | +0.0 | 44 | 1.024 | +2.3 | gpu |
| cmm4i6dwFWA | Marvel’s Spider-Man Rema | GTX 1050 Ti | 1080 | dusuk | 47 | 54 | +14.9 | 55 | 1.024 | +17.0 | gpu |
| cmxhaqzRe00 | Forza Horizon 5 | RTX 3050 8GB | 1080 | yuksek | 131 | 62 | -52.7 | 111 | 1.806 | -15.3 | gpu |
| cpDwDjD8KGI | Fortnite | GTX 1050 Ti | 1080 | yuksek | 43 | 77 | +79.1 | 57 | 0.735 | +32.6 | gpu |
| cpDwDjD8KGI | Fortnite | GTX 1050 Ti | 1080 | ultra | 39 | 64 | +64.1 | 47 | 0.735 | +20.5 | gpu |
| cwnBoUbAGdM | Tom Clancy's Rainbow Six | RX 5700 XT | 1080 | ultra | 232 | 62 | -73.3 | 184 | 2.977 | -20.7 | gpu |
| cwucaIv6mOw | Bodycam | RX 580 8GB | 1080 | dusuk | 27 | 38 | +40.7 | 29 | 0.781 | +7.4 | gpu |
| czTh3IvxAUM | S.T.A.L.K.E.R. 2: Heart  | RTX 3070 | 1080 | yuksek | 65 | 82 | +26.2 | 59 | 0.715 | -9.2 | gpu |
| d4vOQmzkXlU | Call of Duty: Warzone | GTX 1050 Ti | 1080 | dusuk | 49 | 34 | -30.6 | 62 | 1.825 | +26.5 | gpu |
| d5SeBG-VU2o | Forza Horizon 6 | RX 6600 | 1080 | yuksek | 87 | 63 | -27.6 | 71 | 1.121 | -18.4 | gpu |
| d8WiInmhMG0 | Crimson Desert | RTX 5070 Ti | 1080 | ultra | 93 | 129 | +38.7 | 92 | 0.715 | -1.1 | gpu |
| dF3y5ZeGY68 | Apex Legends | GTX 1660 Ti | 1080 | dusuk | 221 | 144 | -34.8 | 159 | 1.098 | -28.1 | gpu |
| dF3y5ZeGY68 | Apex Legends | GTX 1660 Ti | 1080 | yuksek | 104 | 96 | -7.7 | 106 | 1.098 | +1.9 | gpu |
| dHrU3bSMgFs | Fortnite | GTX 1660 Super | 1080 | dusuk | 202 | 188 | -6.9 | 162 | 0.726 | -19.8 | gpu |
| dHrU3bSMgFs | Fortnite | GTX 1660 Super | 1080 | ultra | 90 | 123 | +36.7 | 90 | 0.726 | +0.0 | gpu |
| dO-_18N5GvM | Hogwarts Legacy | GTX 1660 Ti | 1080 | orta | 61 | 61 | +0.0 | 60 | 0.974 | -1.6 | gpu |
| dcAnTFFsOCI | Borderlands 4 | RTX 3060 12GB | 1080 | dusuk | 36 | 50 | +38.9 | 41 | 0.814 | +13.9 | gpu |
| dulYOu1ta_0 | Far Cry 6 | GTX 1650 | 1080 | dusuk | 80 | 61 | -23.8 | 68 | 1.112 | -15.0 | gpu |
| dulYOu1ta_0 | Far Cry 6 | GTX 1650 | 1080 | orta | 57 | 49 | -14.0 | 54 | 1.112 | -5.3 | gpu |
| dwREQ2iGteY | Borderlands 3 | RTX 3050 8GB | 1080 | yuksek | 81 | 79 | -2.5 | 85 | 1.078 | +4.9 | gpu |
| dwREQ2iGteY | Borderlands 3 | RTX 3050 8GB | 1080 | orta | 106 | 95 | -10.4 | 102 | 1.078 | -3.8 | gpu |
| eGrGGfWQFJs | Forza Horizon 5 | GTX 1660 Super | 1080 | yuksek | 133 | 53 | -60.2 | 95 | 1.797 | -28.6 | gpu |
| eGrGGfWQFJs | Forza Horizon 5 | GTX 1660 Super | 1080 | ultra | 76 | 41 | -46.1 | 73 | 1.797 | -3.9 | gpu |
| eGyVD605xVA | Tom Clancy's Rainbow Six | RTX 3050 Laptop 4GB | 1080 | dusuk | 142 | 64 | -54.9 | 191 | 3.0 | +34.5 | gpu |
| eGyVD605xVA | Tom Clancy's Rainbow Six | RTX 3050 Laptop 4GB | 1080 | yuksek | 92 | 40 | -56.5 | 121 | 3.0 | +31.5 | gpu |
| eGyVD605xVA | Tom Clancy's Rainbow Six | RTX 3050 Laptop 4GB | 1080 | ultra | 68 | 31 | -54.4 | 93 | 3.0 | +36.8 | gpu |
| eHW2Iru_YjU | Minecraft: Java Edition | RX 570 4GB | 1080 | yuksek | 353 | 48 | -86.4 | 97 | 2.008 | -72.5 | gpu |
| eHW2Iru_YjU | Minecraft: Java Edition | RX 570 4GB | 1080 | ultra | 62 | 37 | -40.3 | 74 | 2.008 | +19.4 | gpu |
| ebWxwuSuYk0 | Call of Duty: Warzone | RTX 3070 | 1080 | yuksek | 162 | 93 | -42.6 | 171 | 1.828 | +5.6 | gpu |
| ebWxwuSuYk0 | Call of Duty: Warzone | RTX 3070 | 1080 | dusuk | 193 | 140 | -27.5 | 256 | 1.828 | +32.6 | gpu |
| edcLMVpfPrs | Overwatch 2 | RTX 3080 Ti | 1080 | ultra | 318 | 215 | -32.4 | 404 | 1.177 | +27.0 | gpu |
| edispDdV0OA | Dead Island 2 | RX 580 8GB | 1080 | dusuk | 83 | 47 | -43.4 | 101 | 2.164 | +21.7 | gpu |
| edispDdV0OA | Dead Island 2 | RX 580 8GB | 1080 | orta | 72 | 37 | -48.6 | 81 | 2.164 | +12.5 | gpu |
| eqMa42sBaK8 | DOOM Eternal | GTX 1060 6GB | 1080 | dusuk | 92 | 80 | -13.0 | 144 | 1.793 | +56.5 | gpu |
| euySIpvnxQ8 | Tom Clancy's Rainbow Six | RX 5600 XT | 1080 | yuksek | 179 | 60 | -66.5 | 179 | 2.993 | +0.0 | gpu |
| fJUrxoGe5lY | Battlefield 2042 | RX 570 4GB | 1080 | dusuk | 63 | 69 | +9.5 | 60 | 0.87 | -4.8 | gpu |
| fJUrxoGe5lY | Battlefield 2042 | RX 570 4GB | 1080 | yuksek | 46 | 44 | -4.3 | 38 | 0.87 | -17.4 | gpu |
| fJUrxoGe5lY | Battlefield 2042 | RX 570 4GB | 1080 | ultra | 42 | 33 | -21.4 | 29 | 0.87 | -31.0 | gpu |
| fLE0QF8wD4g | Fortnite | GTX 1660 | 1080 | ultra | 92 | 113 | +22.8 | 82 | 0.728 | -10.9 | gpu |
| fPVo_Bl40Vs | Resident Evil | RTX 3050 Laptop 4GB | 1080 | orta | 63 | 258 | +309.5 | 258 | — | +309.5 | gpu |
| fR1nMSiFGn4 | Battlefield V | GTX 1080 | 1080 | dusuk | 155 | 162 | +4.5 | 177 | 1.091 | +14.2 | gpu |
| fR1nMSiFGn4 | Battlefield V | GTX 1080 | 1080 | ultra | 109 | 90 | -17.4 | 98 | 1.091 | -10.1 | gpu |
| fVLJXyjFjss | Apex Legends | GTX 1060 6GB | 1080 | dusuk | 132 | 99 | -25.0 | 108 | 1.092 | -18.2 | gpu |
| fVLJXyjFjss | Apex Legends | GTX 1060 6GB | 1080 | yuksek | 98 | 66 | -33.0 | 72 | 1.092 | -26.9 | gpu |
| fYXCf0T-1Co | Call of Duty: Warzone | RX 570 8GB | 1080 | dusuk | 110 | 41 | -62.9 | 73 | 1.796 | -33.9 | gpu |
| fYXCf0T-1Co | Call of Duty: Warzone | RX 570 8GB | 1080 | yuksek | 70 | 27 | -61.4 | 49 | 1.796 | -30.0 | gpu |
| fhTQ6tsuUU0 | DOOM Eternal | RX 5600 XT | 1080 | ultra | 154 | 69 | -55.2 | 121 | 1.747 | -21.4 | gpu |
| fhTQ6tsuUU0 | DOOM Eternal | RX 5600 XT | 1080 | dusuk | 224 | 125 | -44.2 | 219 | 1.747 | -2.2 | gpu |
| flwAXonKsck | Days Gone | RX 560 4GB | 1080 | dusuk | 46 | 40 | -13.0 | 52 | 1.293 | +13.0 | gpu |
| ftqQODcObD0 | Marvel's Spider-Man 2 | RTX 3060 12GB | 1080 | yuksek | 75 | 67 | -10.7 | 65 | 0.973 | -13.3 | gpu |
| ftqQODcObD0 | Marvel's Spider-Man 2 | RTX 3060 12GB | 1080 | orta | 71 | 80 | +12.7 | 78 | 0.973 | +9.9 | gpu |
| gBxV4K6B5ZA | Red Dead Redemption 2 | RX 5600 XT | 1080 | ultra | 40 | 77 | +92.5 | 45 | 0.587 | +12.5 | gpu |
| gBxV4K6B5ZA | Red Dead Redemption 2 | RX 5600 XT | 1080 | dusuk | 117 | 139 | +18.8 | 82 | 0.587 | -29.9 | gpu |
| gHb_VnAlltg | Halo Infinite | RTX 3060 Ti | 1080 | dusuk | 137 | 138 | +0.7 | 138 | 1.225 | +0.7 | cpu |
| gHb_VnAlltg | Halo Infinite | RTX 3060 Ti | 1080 | ultra | 93 | 79 | -15.1 | 97 | 1.225 | +4.3 | gpu |
| gLqxhWuli3Y | Battlefield 6 | GTX 1060 6GB | 1080 | dusuk | 58 | 36 | -37.9 | 70 | 1.935 | +20.7 | gpu |
| gSZ0iVfd8Q0 | Call of Duty: Warzone | GTX 1050 Ti | 1080 | yuksek | 45 | 21 | -53.3 | 39 | 1.814 | -13.3 | gpu |
| gTtH-jAtHrg | S.T.A.L.K.E.R. 2: Heart  | RX 580 8GB | 1080 | dusuk | 22 | 46 | +109.1 | 34 | 0.734 | +54.5 | gpu |
| grjYVFkiaR4 | Battlefield 2042 | GTX 1660 Ti | 1080 | orta | 84 | 81 | -3.6 | 71 | 0.878 | -15.5 | gpu |
| grjYVFkiaR4 | Battlefield 2042 | GTX 1660 Ti | 1080 | yuksek | 63 | 64 | +1.6 | 56 | 0.878 | -11.1 | gpu |
| grjYVFkiaR4 | Battlefield 2042 | GTX 1660 Ti | 1080 | ultra | 46 | 49 | +6.5 | 43 | 0.878 | -6.5 | gpu |
| gwaW8f5vQwU | ELDEN RING | GTX 1050 Ti | 1080 | orta | 43 | 31 | -27.9 | 42 | 1.337 | -2.3 | gpu |
| gwaW8f5vQwU | ELDEN RING | GTX 1050 Ti | 1080 | yuksek | 36 | 25 | -30.6 | 33 | 1.337 | -8.3 | gpu |
| gzCAC4abWJc | Call of Duty: Warzone | RTX 3090 | 1080 | yuksek | 200 | 137 | -31.5 | 252 | 1.833 | +26.0 | gpu |
| gzCAC4abWJc | Call of Duty: Warzone | RTX 3090 | 1080 | dusuk | 284 | 206 | -27.5 | 294 | 1.833 | +3.5 | cpu |
| hAR-CBo4vdo | Ghost of Tsushima DIRECT | RX 580 8GB | 1080 | yuksek | 40 | 40 | +0.0 | 30 | 0.751 | -25.0 | gpu |
| hAR-CBo4vdo | Ghost of Tsushima DIRECT | RX 580 8GB | 1080 | orta | 43 | 48 | +11.6 | 36 | 0.751 | -16.3 | gpu |
| hBBup5KD_vA | DOOM: The Dark Ages | RTX 5070 Ti | 1080 | ultra | 102 | 79 | -22.5 | 82 | 1.046 | -19.6 | gpu |
| hCx17ZsXwYo | Assassin's Creed Shadows | GTX 1650 | 1080 | ultra | 35 | 12 | -65.7 | 11 | 0.897 | -68.6 | gpu |
| hKeu5t8W-vM | Fortnite | RX 5700 XT | 1080 | ultra | 169 | 193 | +14.2 | 140 | 0.726 | -17.2 | gpu |
| hKeu5t8W-vM | Fortnite | RX 5700 XT | 1080 | dusuk | 267 | 250 | -6.4 | 253 | 0.726 | -5.2 | gpu |
| hYqh7WIxkcw | ARK: Survival Evolved | RTX 3080 Ti | 1080 | ultra | 115 | 197 | +71.3 | 147 | 0.748 | +27.8 | gpu |
| hdQzTj3HILU | Call of Duty: Warzone | GTX 1650 | 1080 | yuksek | 60 | 14 | -76.7 | 25 | 1.818 | -58.3 | ram |
| himwwL7c2fc | ELDEN RING | RTX 3060 12GB | 1080 | ultra | 60 | 60 | +0.0 | 60 | 1.357 | +0.0 | gpu |
| hntRJaPux2I | Battlefield 2042 | RX 580 8GB | 1080 | dusuk | 74 | 79 | +6.8 | 70 | 0.886 | -5.4 | gpu |
| hntRJaPux2I | Battlefield 2042 | RX 580 8GB | 1080 | orta | 60 | 63 | +5.0 | 56 | 0.886 | -6.7 | gpu |
| hntRJaPux2I | Battlefield 2042 | RX 580 8GB | 1080 | yuksek | 42 | 53 | +26.2 | 47 | 0.886 | +11.9 | gpu |
| hntRJaPux2I | Battlefield 2042 | RX 580 8GB | 1080 | ultra | 40 | 44 | +10.0 | 39 | 0.886 | -2.5 | gpu |
| hqcqwHJXzqo | Dying Light | GTX 1650 | 1080 | ultra | 42 | 65 | +54.8 | 65 | — | +54.8 | gpu |
| hqjnCPWBqU4 | REMNANT II | RTX 4080 | 1080 | ultra | 98 | 144 | +46.9 | 93 | 0.604 | -5.1 | gpu |
| hrX0AgUUGs8 | Call of Duty: Modern War | RTX 3070 | 1080 | yuksek | 207 | 158 | -23.7 | 188 | 1.192 | -9.2 | gpu |
| hrX0AgUUGs8 | Call of Duty: Modern War | RTX 3070 | 1080 | dusuk | 259 | 237 | -8.5 | 282 | 1.192 | +8.9 | gpu |
| hweZTFPVrP0 | Halo: Campaign Evolved | RTX 5070 Ti | 1080 | ultra | 95 | 73 | -23.2 | 85 | 1.155 | -10.5 | gpu |
| hweZTFPVrP0 | Halo: Campaign Evolved | RTX 5070 Ti | 1080 | yuksek | 112 | 88 | -21.4 | 102 | 1.155 | -8.9 | gpu |
| hyHkspgHgvM | ELDEN RING | RTX 3060 Ti | 1080 | ultra | 60 | 60 | +0.0 | 60 | 1.357 | +0.0 | gpu |
| i0Bh8MjJnyM | Forza Horizon 5 | RTX 3080 Ti | 1080 | ultra | 151 | 143 | -5.3 | 209 | 1.835 | +38.4 | cpu |
| iAJ6FusCwGE | Apex Legends | RX 6900 XT | 1080 | yuksek | 215 | 162 | -24.7 | 300 | 1.117 | +39.5 | cpu |
| iAJ6FusCwGE | Apex Legends | RX 6900 XT | 1080 | dusuk | 277 | 162 | -41.5 | 300 | 1.117 | +8.3 | cpu |
| iGzQ-uanVg0 | Grand Theft Auto V Enhan | RTX 3050 8GB | 1080 | ultra | 107 | 61 | -43.0 | 128 | 2.099 | +19.6 | gpu |
| iWw649qIFNI | Forza Horizon 5 | RTX 3060 12GB | 1080 | ultra | 114 | 69 | -39.5 | 125 | 1.817 | +9.6 | gpu |
| iWw649qIFNI | Forza Horizon 5 | RTX 3060 12GB | 1080 | yuksek | 149 | 83 | -44.3 | 151 | 1.817 | +1.3 | gpu |
| ih1HyoqSQ1k | Marvel’s Spider-Man Rema | GTX 1060 6GB | 1080 | ultra | 45 | 46 | +2.2 | 46 | 1.01 | +2.2 | gpu |
| iqJxIuTgEYM | Delta Force | RX 6700 XT | 1080 | yuksek | 141 | 130 | -7.8 | 152 | 1.168 | +7.8 | gpu |
| iqTfQtvEvZQ | Cyberpunk 2077 | GTX 1050 3GB | 1080 | dusuk | 23 | 28 | +21.7 | 29 | 1.03 | +26.1 | gpu |
| iqseIvOf17k | Apex Legends | RX 5700 | 1080 | orta | 187 | 146 | -21.9 | 172 | 1.104 | -8.0 | gpu |
| j7D3yiZek4A | Forza Horizon 5 | RTX 3050 8GB | 1080 | ultra | 81 | 51 | -37.0 | 93 | 1.818 | +14.8 | gpu |
| jDzJMAq3qNM | Marvel’s Spider-Man Rema | RTX 3060 Ti | 1080 | ultra | 135 | 108 | -20.0 | 106 | 0.986 | -21.5 | gpu |
| jF0nb31jlws | Tom Clancy's Rainbow Six | RTX 3080 Ti | 1080 | ultra | 400 | 123 | -69.2 | 368 | 2.995 | -8.0 | gpu |
| jF0nb31jlws | Tom Clancy's Rainbow Six | RTX 3080 Ti | 1080 | dusuk | 596 | 149 | -75.0 | 505 | 2.995 | -15.3 | cpu |
| jJZNWuHhPMQ | DOOM Eternal | GTX 1660 Ti | 1080 | dusuk | 190 | 103 | -45.8 | 181 | 1.761 | -4.7 | gpu |
| jON2TIKFOB8 | Halo Infinite | RTX 3070 | 1080 | ultra | 126 | 90 | -28.6 | 109 | 1.212 | -13.5 | gpu |
| jON2TIKFOB8 | Halo Infinite | RTX 3070 | 1080 | dusuk | 138 | 138 | +0.0 | 138 | 1.212 | +0.0 | cpu |
| jOq6PtpQU3g | Call of Duty: Modern War | RTX 4060 | 1080 | ultra | 84 | 62 | -26.2 | 76 | 1.212 | -9.5 | gpu |
| jVgHdfksbzw | Forza Horizon 5 | RTX 3070 Laptop | 1080 | ultra | 113 | 78 | -31.0 | 142 | 1.822 | +25.7 | gpu |
| jd2RLxs45hQ | Delta Force | RTX 3060 12GB | 1080 | yuksek | 169 | 101 | -40.2 | 106 | 1.049 | -37.3 | gpu |
| jknmUAP7_G8 | Tom Clancy's Rainbow Six | RX 5700 | 1080 | ultra | 172 | 55 | -68.0 | 164 | 2.991 | -4.7 | gpu |
| jknmUAP7_G8 | Tom Clancy's Rainbow Six | RX 5700 | 1080 | yuksek | 203 | 66 | -67.5 | 198 | 2.991 | -2.5 | gpu |
| jknmUAP7_G8 | Tom Clancy's Rainbow Six | RX 5700 | 1080 | dusuk | 285 | 99 | -65.3 | 297 | 2.991 | +4.2 | gpu |
| jsKmvVOHdas | Apex Legends | GTX 1050 Ti | 1080 | dusuk | 65 | 73 | +12.3 | 81 | 1.113 | +24.6 | gpu |
| jzeN-ERMza8 | Crimson Desert | RTX 3080 Ti | 1080 | ultra | 66 | 103 | +56.1 | 74 | 0.722 | +12.1 | gpu |
| k2of7zuA5NY | Stellar Blade | RTX 3050 Laptop 4GB | 1080 | dusuk | 69 | 57 | -17.4 | 61 | 1.066 | -11.6 | gpu |
| k2of7zuA5NY | Stellar Blade | RTX 3050 Laptop 4GB | 1080 | orta | 64 | 43 | -32.8 | 45 | 1.066 | -29.7 | gpu |
| kC1Fv_rGNgs | Battlefield V | RX 5500 XT 8GB | 1080 | dusuk | 135 | 111 | -17.8 | 119 | 1.076 | -11.9 | gpu |
| kC1Fv_rGNgs | Battlefield V | RX 5500 XT 8GB | 1080 | ultra | 86 | 61 | -29.1 | 66 | 1.076 | -23.3 | gpu |
| kG43CFkTcy4 | Marvel's Guardians of th | GTX 1650 | 1080 | dusuk | 41 | 50 | +22.0 | 75 | 1.481 | +82.9 | gpu |
| kH2Zmt13BVQ | Dead Island 2 | GTX 1080 Ti | 1080 | ultra | 88 | 52 | -40.9 | 112 | 2.145 | +27.3 | gpu |
| kNiwESywbdI | The Last of Us Part I | RTX 3060 Ti | 1080 | yuksek | 89 | 87 | -2.2 | 81 | 0.929 | -9.0 | gpu |
| kUOxSxsEvU0 | Hogwarts Legacy | GTX 1650 | 1080 | dusuk | 58 | 45 | -22.4 | 44 | 0.959 | -24.1 | gpu |
| kUOxSxsEvU0 | Hogwarts Legacy | GTX 1650 | 1080 | orta | 43 | 36 | -16.3 | 35 | 0.959 | -18.6 | gpu |
| kbiY5FzxvSg | The Witcher 3: Wild Hunt | GTX 780 6GB | 1080 | yuksek | 67 | 23 | -65.7 | 36 | 1.582 | -46.3 | gpu |
| kfJ9XWoT36E | Crimson Desert | GTX 1650 | 1080 | dusuk | 30 | 37 | +23.3 | 25 | 0.688 | -16.7 | gpu |
| kfJ9XWoT36E | Crimson Desert | GTX 1650 | 1080 | orta | 27 | 29 | +7.4 | 20 | 0.688 | -25.9 | gpu |
| kg2u9iB9FMI | God of War Ragnarök | GTX 1050 Ti | 1080 | dusuk | 26 | 34 | +30.8 | 34 | 0.99 | +30.8 | gpu |
| kmRFlWIPCeI | Forza Horizon 5 | GTX 1060 6GB | 1080 | yuksek | 76 | 42 | -44.7 | 77 | 1.814 | +1.3 | gpu |
| kmRFlWIPCeI | Forza Horizon 5 | GTX 1060 6GB | 1080 | ultra | 57 | 32 | -43.9 | 59 | 1.814 | +3.5 | gpu |
| kmuBsMs8fsg | ELDEN RING | RTX 3050 8GB | 1080 | ultra | 58 | 46 | -20.7 | 60 | 1.357 | +3.4 | gpu |
| kpw2ekISKgk | Minecraft: Java Edition | RX 580 8GB | 1080 | yuksek | 841 | 58 | -93.1 | 114 | 1.963 | -86.4 | gpu |
| kqV_iGZQFTo | Battlefield 6 | GTX 960 4GB | 1080 | dusuk | 30 | 26 | -13.3 | 50 | 1.952 | +66.7 | gpu |
| l6uex-HKVBo | Chivalry 2 | RTX 3050 Laptop 4GB | 1080 | dusuk | 129 | 110 | -14.7 | 110 | — | -14.7 | gpu |
| l6uex-HKVBo | Chivalry 2 | RTX 3050 Laptop 4GB | 1080 | orta | 111 | 88 | -20.7 | 88 | — | -20.7 | gpu |
| l6uex-HKVBo | Chivalry 2 | RTX 3050 Laptop 4GB | 1080 | yuksek | 89 | 70 | -21.3 | 70 | — | -21.3 | gpu |
| l7-u4ik_C1g | Overwatch 2 | GTX 1080 Ti | 1080 | ultra | 165 | 126 | -23.6 | 212 | 1.178 | +28.5 | gpu |
| l8RPq8ZKPnc | Cyberpunk 2077 | RX 580 8GB | 1080 | dusuk | 58 | 52 | -10.3 | 53 | 1.026 | -8.6 | gpu |
| l8RPq8ZKPnc | Cyberpunk 2077 | RX 580 8GB | 1080 | orta | 43 | 41 | -4.7 | 42 | 1.026 | -2.3 | gpu |
| l8RPq8ZKPnc | Cyberpunk 2077 | RX 580 8GB | 1080 | yuksek | 36 | 34 | -5.6 | 35 | 1.026 | -2.8 | gpu |
| l8RPq8ZKPnc | Cyberpunk 2077 | RX 580 8GB | 1080 | ultra | 26 | 29 | +11.5 | 29 | 1.026 | +11.5 | gpu |
| lQxj1ZWqmlw | Crysis | RTX 3060 Ti | 1080 | ultra | 67 | 665 | +892.5 | 665 | — | +892.5 | cpu |
| lRtebcbdVbM | Resident Evil 7 Biohazar | RTX 5060 | 1080 | ultra | 170 | 123 | -27.6 | 206 | 1.667 | +21.2 | gpu |
| leRLTp83-2c | Battlefield 6 | RX 6600 | 1080 | orta | 92 | 50 | -45.7 | 97 | 1.93 | +5.4 | gpu |
| leRLTp83-2c | Battlefield 6 | RX 6600 | 1080 | dusuk | 116 | 63 | -45.7 | 122 | 1.93 | +5.2 | gpu |
| lexK7pDuKlA | Tom Clancy's Rainbow Six | RX 5600 XT | 1080 | dusuk | 298 | 90 | -69.8 | 266 | 2.971 | -10.7 | gpu |
| lexK7pDuKlA | Tom Clancy's Rainbow Six | RX 5600 XT | 1080 | ultra | 178 | 50 | -71.9 | 147 | 2.971 | -17.4 | gpu |
| lgiIilNcZmU | PUBG: BATTLEGROUNDS | GTX 1660 Super | 1080 | ultra | 102 | 35 | -65.7 | 48 | 1.365 | -52.9 | ram |
| lorU21uUHXQ | Call of Duty: Warzone | GTX 1080 Ti | 1080 | ultra | 89 | 59 | -33.7 | 107 | 1.823 | +20.2 | gpu |
| lqZ5PnxvwU4 | Grand Theft Auto V Enhan | Arc A770 16GB | 1080 | ultra | 187 | 79 | -57.8 | 163 | 2.062 | -12.8 | gpu |
| lsjsCqLsy9A | Cyberpunk 2077 | GTX 1080 | 1080 | dusuk | 71 | 58 | -18.3 | 86 | 1.041 | +21.1 | gpu |
| lsjsCqLsy9A | Cyberpunk 2077 | GTX 1080 | 1080 | orta | 58 | 58 | +0.0 | 69 | 1.041 | +19.0 | gpu |
| lsjsCqLsy9A | Cyberpunk 2077 | GTX 1080 | 1080 | ultra | 31 | 46 | +48.4 | 47 | 1.041 | +51.6 | gpu |
| lwYO8KTcUF8 | Resonance: A Plague Tale | RTX 3060 12GB | 1080 | dusuk | 61 | 82 | +34.4 | 82 | — | +34.4 | gpu |
| m-2v86i4-hs | 007 First Light | RTX 5060 Ti 16GB | 1080 | ultra | 64 | 60 | -6.2 | 50 | 0.826 | -21.9 | gpu |
| mElLbpdjmU4 | DOOM Eternal | RTX 2060 Super | 1080 | ultra | 191 | 72 | -62.3 | 125 | 1.734 | -34.6 | gpu |
| mElLbpdjmU4 | DOOM Eternal | RTX 2060 Super | 1080 | dusuk | 235 | 131 | -44.3 | 227 | 1.734 | -3.4 | gpu |
| mGWvBGQ4rKU | Call of Duty: Warzone | RTX 3080 12GB | 1080 | dusuk | 294 | 191 | -35.0 | 284 | 1.823 | -3.4 | cpu |
| mPvXEUeIzyY | DRAGON BALL: Sparking! Z | RTX 3050 Laptop 4GB | 1080 | yuksek | 80 | 39 | -51.2 | 39 | — | -51.2 | gpu |
| mR9v31UtK-Q | Battlefield V | RTX 4060 | 1080 | ultra | 158 | 122 | -22.8 | 132 | 1.083 | -16.5 | gpu |
| mfexRZfIR9g | God of War Ragnarök | GTX 1060 3GB | 1080 | dusuk | 27 | 47 | +74.1 | 50 | 1.051 | +85.2 | gpu |
| mleLhWPGLbE | Grand Theft Auto V Enhan | RX 6900 XT | 1080 | ultra | 159 | 149 | -6.3 | 171 | 2.078 | +7.5 | cpu |
| n4HPeTtpHSM | Grand Theft Auto V Enhan | GTX 1660 Ti | 1080 | ultra | 77 | 50 | -35.1 | 105 | 2.114 | +36.4 | gpu |
| nCN1VVoOoss | ELDEN RING | GTX 1650 | 1080 | dusuk | 52 | 46 | -11.5 | 60 | 1.339 | +15.4 | gpu |
| nCN1VVoOoss | ELDEN RING | GTX 1650 | 1080 | ultra | 39 | 22 | -43.6 | 30 | 1.339 | -23.1 | gpu |
| nHKnf67D43o | God of War | RX 570 4GB | 1080 | dusuk | 55 | 70 | +27.3 | 52 | 0.743 | -5.5 | gpu |
| nMzCHf3DM14 | Battlefield 6 | RTX 2080 Ti | 1080 | dusuk | 208 | 95 | -54.3 | 180 | 1.893 | -13.5 | gpu |
| nMzCHf3DM14 | Battlefield 6 | RTX 2080 Ti | 1080 | ultra | 159 | 53 | -66.7 | 99 | 1.893 | -37.7 | gpu |
| nNJ7woEhmN8 | Counter-Strike 2 | RTX 3060 12GB | 1080 | ultra | 257 | 204 | -20.6 | 228 | 1.118 | -11.3 | gpu |
| nNJ7woEhmN8 | Counter-Strike 2 | RTX 3060 12GB | 1080 | dusuk | 444 | 369 | -16.9 | 413 | 1.118 | -7.0 | gpu |
| nU9VGyvoLzk | HELLDIVERS 2 | GTX 1050 Ti | 1080 | dusuk | 39 | 40 | +2.6 | 37 | 0.928 | -5.1 | gpu |
| nqw5O85Py8k | Overwatch 2 | RTX 3060 Ti | 1080 | ultra | 264 | 158 | -40.2 | 242 | 1.156 | -8.3 | gpu |
| nqw5O85Py8k | Overwatch 2 | RTX 3060 Ti | 1080 | dusuk | 392 | 158 | -59.7 | 438 | 1.156 | +11.7 | gpu |
| nrnmyrrtZwc | The Witcher 3: Wild Hunt | RTX 3050 Laptop 4GB | 1080 | dusuk | 62 | 54 | -12.9 | 94 | 1.726 | +51.6 | gpu |
| nrnmyrrtZwc | The Witcher 3: Wild Hunt | RTX 3050 Laptop 4GB | 1080 | orta | 62 | 40 | -35.5 | 70 | 1.726 | +12.9 | gpu |
| nuj8qTf5sYI | Marvel Rivals | RTX 4060 | 1080 | yuksek | 64 | 77 | +20.3 | 80 | 1.045 | +25.0 | gpu |
| o0xEknnrE4k | Stellar Blade | RTX 3050 Laptop 4GB | 1080 | dusuk | 65 | 57 | -12.3 | 70 | 1.219 | +7.7 | gpu |
| o5vDLoMNE8Y | Marvel’s Spider-Man Rema | GTX 1650 | 1080 | orta | 51 | 50 | -2.0 | 51 | 1.007 | +0.0 | gpu |
| oIQ8G9j2bRA | Borderlands 4 | RTX 3050 8GB | 1080 | dusuk | 32 | 37 | +15.6 | 30 | 0.793 | -6.2 | gpu |
| oWhevJtlTqA | STAR WARS Battlefront II | GTX 1080 Ti | 1080 | ultra | 179 | 123 | -31.3 | 163 | 1.33 | -8.9 | gpu |
| odLZPJPnigE | Resident Evil Requiem | GTX 1080 Ti | 1080 | dusuk | 118 | 102 | -13.6 | 121 | 1.177 | +2.5 | gpu |
| oiDZZBHSd2I | S.T.A.L.K.E.R. 2: Heart  | GTX 1080 Ti | 1080 | dusuk | 54 | 93 | +70.6 | 68 | 0.727 | +24.8 | gpu |
| ovQxX5--ucU | STAR WARS Jedi: Fallen O | GTX 1660 Ti | 1080 | ultra | 78 | 145 | +85.9 | 70 | 0.487 | -10.3 | gpu |
| ovQxX5--ucU | STAR WARS Jedi: Fallen O | GTX 1660 Ti | 1080 | orta | 109 | 173 | +58.7 | 102 | 0.487 | -6.4 | gpu |
| oz0kSCQ4LIE | Call of Duty: Warzone | GTX 1080 | 1080 | yuksek | 106 | 55 | -48.1 | 101 | 1.821 | -4.7 | gpu |
| oz0kSCQ4LIE | Call of Duty: Warzone | GTX 1080 | 1080 | dusuk | 130 | 83 | -36.2 | 151 | 1.821 | +16.2 | gpu |
| p15DeETln5Q | Hogwarts Legacy | RTX 2060 6GB | 1080 | orta | 76 | 70 | -7.9 | 67 | 0.965 | -11.8 | gpu |
| p15DeETln5Q | Hogwarts Legacy | RTX 2060 6GB | 1080 | yuksek | 62 | 55 | -12.0 | 53 | 0.965 | -15.2 | gpu |
| p7-zkSiPktw | Fortnite | GTX 1060 6GB | 1080 | yuksek | 105 | 119 | +13.3 | 86 | 0.723 | -18.1 | gpu |
| p7-zkSiPktw | Fortnite | GTX 1060 6GB | 1080 | ultra | 53 | 99 | +86.8 | 71 | 0.723 | +34.0 | gpu |
| p7-zkSiPktw | Fortnite | GTX 1060 6GB | 1080 | orta | 131 | 143 | +9.2 | 103 | 0.723 | -21.4 | gpu |
| p7-zkSiPktw | Fortnite | GTX 1060 6GB | 1080 | dusuk | 176 | 178 | +1.1 | 129 | 0.723 | -26.7 | gpu |
| pF3EyWJFkuo | S.T.A.L.K.E.R. 2: Heart  | RTX 3050 8GB | 1080 | orta | 38 | 51 | +34.2 | 36 | 0.717 | -5.3 | gpu |
| paYGx_ahhsE | Call of Duty: Warzone | RX 5700 | 1080 | yuksek | 129 | 60 | -53.5 | 109 | 1.814 | -15.5 | gpu |
| paYGx_ahhsE | Call of Duty: Warzone | RX 5700 | 1080 | dusuk | 159 | 90 | -43.4 | 164 | 1.814 | +3.1 | gpu |
| pePWl44x0zY | Forza Horizon 5 | GTX 1080 | 1080 | ultra | 83 | 59 | -28.9 | 107 | 1.821 | +28.9 | gpu |
| pePWl44x0zY | Forza Horizon 5 | GTX 1080 | 1080 | yuksek | 134 | 71 | -47.0 | 129 | 1.821 | -3.7 | gpu |
| pl11v3ERl2A | Cyberpunk 2077 | RTX 3070 | 1080 | yuksek | 85 | 93 | +9.4 | 95 | 1.03 | +11.8 | gpu |
| pl11v3ERl2A | Cyberpunk 2077 | RTX 3070 | 1080 | ultra | 75 | 77 | +2.7 | 79 | 1.03 | +5.3 | gpu |
| pubg2XJZnpw | Fortnite | RTX 3080 12GB | 1080 | dusuk | 697 | 269 | -61.4 | 468 | 0.726 | -32.9 | cpu |
| q2JWrNlCiUE | STAR WARS Jedi: Fallen O | RX 5700 | 1080 | ultra | 89 | 173 | +94.4 | 97 | 0.498 | +9.0 | gpu |
| q2JWrNlCiUE | STAR WARS Jedi: Fallen O | RX 5700 | 1080 | orta | 130 | 173 | +33.1 | 140 | 0.498 | +7.7 | gpu |
| qMyBYlP5M1I | Battlefield 1 | GTX 1050 Ti | 1080 | dusuk | 141 | 71 | -49.6 | 76 | 1.07 | -46.1 | gpu |
| qMyBYlP5M1I | Battlefield 1 | GTX 1050 Ti | 1080 | orta | 88 | 57 | -35.2 | 61 | 1.07 | -30.7 | gpu |
| qMyBYlP5M1I | Battlefield 1 | GTX 1050 Ti | 1080 | yuksek | 66 | 47 | -28.8 | 51 | 1.07 | -22.7 | gpu |
| qNunVk2golc | Battlefield V | RTX 2080 Ti | 1080 | ultra | 189 | 147 | -22.2 | 160 | 1.092 | -15.3 | gpu |
| qNunVk2golc | Battlefield V | RTX 2080 Ti | 1080 | dusuk | 232 | 239 | +3.0 | 285 | 1.092 | +22.8 | cpu |
| qS_r3uaS1n0 | Black Myth: Wukong | RX 580 8GB | 1080 | dusuk | 31 | 53 | +71.0 | 39 | 0.729 | +25.8 | gpu |
| qcQNRNtk2Cc | 007 First Light | RTX 4060 | 1080 | yuksek | 45 | 54 | +20.0 | 51 | 0.93 | +13.3 | gpu |
| qcQNRNtk2Cc | 007 First Light | RTX 4060 | 1080 | dusuk | 54 | 82 | +51.9 | 76 | 0.93 | +40.7 | gpu |
| qlPC-TZ9TLE | Call of Duty: Warzone | RTX 3080 12GB | 1080 | yuksek | 176 | 128 | -27.3 | 233 | 1.826 | +32.4 | gpu |
| qowdQpHjXxs | High On Life 2 | RTX 5090 | 1080 | ultra | 120 | 129 | +7.5 | 129 | — | +7.5 | cpu |
| qsTHvqNCfOs | Battlefield V | GTX 1660 Super | 1080 | ultra | 97 | 70 | -27.8 | 76 | 1.076 | -21.6 | gpu |
| qsTHvqNCfOs | Battlefield V | GTX 1660 Super | 1080 | yuksek | 94 | 85 | -9.6 | 91 | 1.076 | -3.2 | gpu |
| qsTHvqNCfOs | Battlefield V | GTX 1660 Super | 1080 | orta | 122 | 102 | -16.4 | 109 | 1.076 | -10.7 | gpu |
| qtGQkj-08Dk | Apex Legends | RX 590 | 1080 | yuksek | 76 | 82 | +7.9 | 91 | 1.111 | +19.7 | gpu |
| quOZGO4MzCI | Far Cry 3 | GTX 1050 Ti | 1080 | ultra | 73 | 106 | +45.2 | 106 | — | +45.2 | gpu |
| qwg_Ju468yA | Fall Guys | GTX 750 Ti 4GB | 1080 | dusuk | 52 | 36 | -30.8 | 53 | 2.056 | +1.9 | cpu |
| qwg_Ju468yA | Fall Guys | GTX 750 Ti 4GB | 1080 | yuksek | 64 | 24 | -62.5 | 50 | 2.056 | -21.9 | gpu |
| rEQGPt3JXEg | The Witcher 3: Wild Hunt | GTX 1650 | 1080 | dusuk | 78 | 37 | -52.6 | 61 | 1.626 | -21.8 | gpu |
| rEQGPt3JXEg | The Witcher 3: Wild Hunt | GTX 1650 | 1080 | orta | 45 | 28 | -37.8 | 45 | 1.626 | +0.0 | gpu |
| rPCw6zzYxpw | Starfield | RTX 3070 | 1080 | dusuk | 64 | 89 | +39.1 | 97 | 1.085 | +51.6 | gpu |
| rPCw6zzYxpw | Starfield | RTX 3070 | 1080 | orta | 52 | 71 | +36.5 | 77 | 1.085 | +48.1 | gpu |
| rPCw6zzYxpw | Starfield | RTX 3070 | 1080 | yuksek | 53 | 59 | +11.3 | 64 | 1.085 | +20.8 | gpu |
| rV7w33ZOnns | Need for Speed Unbound | RTX 3050 8GB | 1080 | ultra | 57 | 47 | -17.5 | 52 | 1.123 | -8.8 | gpu |
| r_VbM8L07uk | The Witcher 3: Wild Hunt | RTX 3060 Ti | 1080 | ultra | 130 | 64 | -50.8 | 104 | 1.63 | -20.0 | gpu |
| reNnACLWJ9g | THE FINALS | GTX 1080 Ti | 1080 | ultra | 90 | 64 | -28.9 | 93 | 1.455 | +3.3 | gpu |
| rwBHNatT8wE | Call of Duty: Warzone | RX 5500 XT 8GB | 1080 | dusuk | 105 | 57 | -45.7 | 103 | 1.818 | -1.9 | gpu |
| rwbizblKTcA | Gray Zone Warfare | RX 6600 | 1080 | dusuk | 36 | 48 | +33.3 | 52 | 1.077 | +44.4 | gpu |
| s2SzwJ_C4xA | Counter-Strike 2 | RX 5500 XT 8GB | 1080 | dusuk | 422 | 216 | -48.8 | 229 | 1.061 | -45.7 | gpu |
| sCYxQHOX88g | Tom Clancy's Rainbow Six | GTX 1660 Super | 1080 | dusuk | 223 | 72 | -67.7 | 213 | 2.973 | -4.5 | gpu |
| sCYxQHOX88g | Tom Clancy's Rainbow Six | GTX 1660 Super | 1080 | ultra | 150 | 40 | -73.3 | 118 | 2.973 | -21.3 | gpu |
| sJ8wl1NE8Mw | Fallout 76 | RTX 3060 12GB | 1080 | ultra | 124 | 90 | -27.4 | 90 | — | -27.4 | gpu |
| sSaSSR5NuA8 | Grand Theft Auto V Enhan | RX 6700 XT | 1080 | ultra | 188 | 105 | -44.1 | 198 | 2.096 | +5.3 | cpu |
| sSiKNcLh234 | DOOM Eternal | RX 570 8GB | 1080 | ultra | 85 | 40 | -52.9 | 69 | 1.748 | -18.8 | gpu |
| sSiKNcLh234 | DOOM Eternal | RX 570 8GB | 1080 | dusuk | 130 | 71 | -45.4 | 125 | 1.748 | -3.8 | gpu |
| se-7uYZGHHM | Tom Clancy's Rainbow Six | RTX 2080 Super | 1080 | yuksek | 240 | 85 | -64.6 | 256 | 2.998 | +6.7 | gpu |
| sgWcbEQy_c0 | Black Myth: Wukong | GTX 1650 | 1080 | dusuk | 31 | 41 | +32.3 | 28 | 0.701 | -9.7 | gpu |
| slDaLG_m2Mo | Crimson Desert | RX 9070 XT | 1080 | ultra | 113 | 133 | +17.7 | 94 | 0.704 | -16.8 | gpu |
| smX4F8PXUmk | Call of Duty: Warzone | GTX 1070 | 1080 | yuksek | 90 | 47 | -47.8 | 85 | 1.814 | -5.6 | gpu |
| smX4F8PXUmk | Call of Duty: Warzone | GTX 1070 | 1080 | dusuk | 140 | 71 | -49.3 | 128 | 1.814 | -8.6 | gpu |
| szqPmvlQZQ4 | Call of Duty: Warzone | RTX 2080 Super | 1080 | dusuk | 172 | 116 | -32.6 | 212 | 1.824 | +23.3 | gpu |
| t6Y9hcvdArw | Marvel’s Spider-Man Rema | RTX 3080 Ti | 1080 | ultra | 145 | 177 | +22.1 | 182 | 1.029 | +25.5 | gpu |
| t6ofFkVwh5k | Rust | RTX 4070 | 1080 | ultra | 149 | 93 | -37.6 | 116 | 1.24 | -22.1 | gpu |
| t6ofFkVwh5k | Rust | RTX 4070 | 1080 | yuksek | 170 | 112 | -34.1 | 139 | 1.24 | -18.2 | gpu |
| tBbuPwUHu1A | A Plague Tale: Requiem | RTX 4090 | 1080 | ultra | 151 | 154 | +2.0 | 99 | 0.644 | -34.4 | gpu |
| tMS1g5ML0uI | HELLDIVERS 2 | Arc A770 16GB | 1080 | ultra | 61 | 61 | +0.0 | 57 | 0.924 | -6.6 | gpu |
| tMS1g5ML0uI | HELLDIVERS 2 | Arc A770 16GB | 1080 | yuksek | 69 | 74 | +7.2 | 68 | 0.924 | -1.4 | gpu |
| tWvsvMEzECQ | BattleBit Remastered | GTX 750 Ti 4GB | 1080 | orta | 118 | 89 | -24.6 | 111 | 1.246 | -5.9 | gpu |
| tXqCOu7vHog | S.T.A.L.K.E.R. 2: Heart  | RTX 5080 | 1080 | ultra | 113 | 138 | +22.1 | 99 | 0.714 | -12.4 | gpu |
| teaJfyFfuIY | Apex Legends | RTX 4070 Ti | 1080 | ultra | 285 | 215 | -24.6 | 277 | 1.106 | -2.8 | gpu |
| tnNH3E7vvOU | The Last of Us Part II R | RX 6600 | 1080 | yuksek | 82 | 62 | -24.4 | 68 | 1.097 | -17.1 | gpu |
| tp3u_1Ks_Rs | Fortnite | GTX 1660 Super | 1080 | yuksek | 142 | 149 | +4.9 | 108 | 0.726 | -23.9 | gpu |
| tqZzylhe0Ws | The Last of Us Part I | RTX 3080 Ti | 1080 | ultra | 112 | 119 | +6.2 | 112 | 0.944 | +0.0 | gpu |
| ts-buxzlFnY | Apex Legends | GTX 1080 Ti | 1080 | yuksek | 144 | 152 | +5.6 | 170 | 1.113 | +18.1 | gpu |
| ts-buxzlFnY | Apex Legends | GTX 1080 Ti | 1080 | dusuk | 233 | 158 | -32.2 | 255 | 1.113 | +9.4 | gpu |
| ttqbi3mah8o | Black Myth: Wukong | RX 6600 | 1080 | orta | 57 | 74 | +29.8 | 52 | 0.7 | -8.8 | gpu |
| tuGPFcPmCkk | Apex Legends | GTX 1070 | 1080 | yuksek | 116 | 102 | -12.1 | 112 | 1.106 | -3.4 | gpu |
| tuGPFcPmCkk | Apex Legends | GTX 1070 | 1080 | dusuk | 164 | 117 | -28.7 | 168 | 1.106 | +2.4 | gpu |
| tw7R1GFb5II | The Last of Us Part II R | RTX 2080 | 1080 | yuksek | 83 | 76 | -8.4 | 87 | 1.15 | +4.8 | gpu |
| tyM0_FgDf2k | Call of Duty: Warzone | GTX 1060 6GB | 1080 | dusuk | 91 | 52 | -42.9 | 95 | 1.814 | +4.4 | gpu |
| tyM0_FgDf2k | Call of Duty: Warzone | GTX 1060 6GB | 1080 | yuksek | 72 | 33 | -54.2 | 60 | 1.814 | -16.7 | gpu |
| u1XiXcdtGrE | Resident Evil Village | GTX 1660 Ti | 1080 | yuksek | 139 | 64 | -54.0 | 93 | 1.451 | -33.1 | gpu |
| u28GSoM06oE | ARK: Survival Evolved | RX 6600 XT | 1080 | yuksek | 83 | 119 | +43.4 | 87 | 0.73 | +4.8 | gpu |
| uOgWPKxL00Y | REMNANT II | RTX 3060 12GB | 1080 | orta | 46 | 86 | +87.0 | 54 | 0.63 | +17.4 | gpu |
| ufKwnXPKXLM | ARK: Survival Evolved | RTX 3060 Ti | 1080 | ultra | 70 | 120 | +71.4 | 88 | 0.73 | +25.7 | gpu |
| ufKwnXPKXLM | ARK: Survival Evolved | RTX 3060 Ti | 1080 | yuksek | 125 | 145 | +16.0 | 106 | 0.73 | -15.2 | gpu |
| uitXJej4S2Y | ELDEN RING NIGHTREIGN | RTX 3050 Laptop 4GB | 1080 | yuksek | 53 | 42 | -20.8 | 42 | — | -20.8 | gpu |
| ulZ11OcPah4 | Red Dead Redemption 2 | RTX 2070 | 1080 | ultra | 47 | 88 | +87.2 | 53 | 0.602 | +12.8 | gpu |
| urMgvkbiDKo | Battlefield 6 | GTX 1080 Ti | 1080 | dusuk | 107 | 74 | -30.8 | 144 | 1.94 | +34.6 | gpu |
| v4LZU3ajt7o | 7 Days to Die | RTX 4060 | 1080 | ultra | 83 | 147 | +77.1 | 147 | — | +77.1 | gpu |
| v7ux2qOiet4 | Need for Speed Unbound | GTX 1650 | 1080 | dusuk | 55 | 46 | -16.4 | 51 | 1.1 | -7.3 | gpu |
| v7ux2qOiet4 | Need for Speed Unbound | GTX 1650 | 1080 | orta | 51 | 37 | -27.5 | 41 | 1.1 | -19.6 | gpu |
| v7ux2qOiet4 | Need for Speed Unbound | GTX 1650 | 1080 | yuksek | 30 | 29 | -3.3 | 32 | 1.1 | +6.7 | gpu |
| v9jcFLKYGd8 | Cyberpunk 2077 | GTX 1650 | 1080 | yuksek | 26 | 22 | -15.4 | 23 | 1.02 | -11.5 | gpu |
| v9jcFLKYGd8 | Cyberpunk 2077 | GTX 1650 | 1080 | ultra | 20 | 16 | -20.0 | 17 | 1.02 | -15.0 | gpu |
| vHSinH54plM | God of War Ragnarök | RTX 3060 12GB | 1080 | yuksek | 78 | 65 | -16.7 | 59 | 0.905 | -24.4 | gpu |
| vIZlLql4QOA | DOOM Eternal | RTX 2080 Super | 1080 | dusuk | 299 | 170 | -43.1 | 316 | 1.768 | +5.7 | gpu |
| vNQtDqI6F2w | Forza Horizon 5 | RX 580 8GB | 1080 | yuksek | 100 | 44 | -56.0 | 80 | 1.805 | -20.0 | gpu |
| vNQtDqI6F2w | Forza Horizon 5 | RX 580 8GB | 1080 | ultra | 64 | 37 | -42.2 | 67 | 1.805 | +4.7 | gpu |
| vPEWzYrBo0c | Red Dead Redemption | RTX 2080 Ti | 1080 | ultra | 73 | 152 | +108.2 | 152 | — | +108.2 | cpu |
| vPEWzYrBo0c | Red Dead Redemption | RTX 2080 Ti | 1080 | dusuk | 125 | 152 | +21.6 | 152 | — | +21.6 | cpu |
| vUw19ry59Fw | Battlefield 1 | RTX 3080 12GB | 1080 | ultra | 231 | 222 | -3.9 | 306 | 1.383 | +32.5 | gpu |
| vUw19ry59Fw | Battlefield 1 | RTX 3080 12GB | 1080 | dusuk | 255 | 342 | +34.1 | 342 | 1.383 | +34.1 | cpu |
| vZnn0IaxjaQ | DOOM Eternal | RX 580 8GB | 1080 | ultra | 88 | 44 | -50.0 | 78 | 1.767 | -11.4 | gpu |
| vZnn0IaxjaQ | DOOM Eternal | RX 580 8GB | 1080 | dusuk | 120 | 80 | -33.3 | 142 | 1.767 | +18.3 | gpu |
| v_a2zv4COOw | Apex Legends | GTX 1650 Super | 1080 | yuksek | 83 | 75 | -9.6 | 82 | 1.092 | -1.2 | gpu |
| v_a2zv4COOw | Apex Legends | GTX 1650 Super | 1080 | orta | 122 | 90 | -26.2 | 98 | 1.092 | -19.7 | gpu |
| v_a2zv4COOw | Apex Legends | GTX 1650 Super | 1080 | dusuk | 163 | 100 | -38.7 | 123 | 1.092 | -24.5 | gpu |
| vx6U0D8mBvQ | Fortnite | RTX 2080 Ti | 1080 | orta | 311 | 226 | -27.3 | 271 | 0.727 | -12.9 | gpu |
| w1cnCmjmZQc | Hogwarts Legacy | GTX 1080 | 1080 | orta | 84 | 76 | -9.5 | 75 | 0.982 | -10.7 | gpu |
| w1cnCmjmZQc | Hogwarts Legacy | GTX 1080 | 1080 | yuksek | 53 | 63 | +18.9 | 62 | 0.982 | +17.0 | gpu |
| w1cnCmjmZQc | Hogwarts Legacy | GTX 1080 | 1080 | ultra | 43 | 53 | +23.3 | 52 | 0.982 | +20.9 | gpu |
| w6VEcXODJ2Y | Battlefield V | RX 5700 | 1080 | ultra | 122 | 97 | -20.5 | 104 | 1.067 | -14.8 | gpu |
| w6VEcXODJ2Y | Battlefield V | RX 5700 | 1080 | yuksek | 157 | 117 | -25.5 | 125 | 1.067 | -20.4 | gpu |
| w6VEcXODJ2Y | Battlefield V | RX 5700 | 1080 | orta | 178 | 141 | -20.8 | 150 | 1.067 | -15.7 | gpu |
| w6VEcXODJ2Y | Battlefield V | RX 5700 | 1080 | dusuk | 203 | 176 | -13.3 | 188 | 1.067 | -7.4 | gpu |
| w78lQeoXdbk | Grand Theft Auto V Enhan | RX 6600 XT | 1080 | ultra | 169 | 86 | -49.1 | 178 | 2.084 | +5.3 | gpu |
| wBK5ztNTJF4 | THE FINALS | GTX 1060 6GB | 1080 | dusuk | 61 | 57 | -6.6 | 89 | 1.57 | +45.9 | gpu |
| wBK5ztNTJF4 | THE FINALS | GTX 1060 6GB | 1080 | orta | 64 | 45 | -29.7 | 71 | 1.57 | +10.9 | gpu |
| wBK5ztNTJF4 | THE FINALS | GTX 1060 6GB | 1080 | yuksek | 52 | 36 | -30.8 | 56 | 1.57 | +7.7 | gpu |
| wKq1A7Wf3mA | Gray Zone Warfare | RTX 3060 12GB | 1080 | ultra | 41 | 29 | -29.3 | 24 | 0.836 | -41.5 | gpu |
| wKq1A7Wf3mA | Gray Zone Warfare | RTX 3060 12GB | 1080 | yuksek | 45 | 35 | -22.2 | 29 | 0.836 | -35.6 | gpu |
| wKq1A7Wf3mA | Gray Zone Warfare | RTX 3060 12GB | 1080 | orta | 47 | 42 | -10.6 | 35 | 0.836 | -25.5 | gpu |
| wKq1A7Wf3mA | Gray Zone Warfare | RTX 3060 12GB | 1080 | dusuk | 50 | 52 | +4.0 | 44 | 0.836 | -12.0 | gpu |
| wS14RGbI4Xs | Apex Legends | RX 5600 XT | 1080 | yuksek | 143 | 117 | -18.2 | 129 | 1.104 | -9.8 | gpu |
| wVJgCNf_C2E | Battlefield 3 | GTX 690 | 1080 | ultra | 139 | 176 | +26.6 | 176 | — | +26.6 | gpu |
| weB3FVN3c9c | Fortnite | RX 6600 | 1080 | yuksek | 130 | 206 | +58.5 | 151 | 0.732 | +16.2 | gpu |
| weB3FVN3c9c | Fortnite | RX 6600 | 1080 | orta | 170 | 247 | +45.3 | 181 | 0.732 | +6.5 | gpu |
| wiF9yE8ES3M | The Witcher 3: Wild Hunt | RTX 3080 Ti | 1080 | ultra | 188 | 105 | -44.1 | 145 | 1.647 | -22.9 | cpu |
| wkZsft5JDm4 | Marvel’s Spider-Man Rema | RX 550 4GB | 1080 | dusuk | 43 | 26 | -39.5 | 25 | 0.96 | -41.9 | gpu |
| wqf4tkwa9QQ | Red Dead Redemption 2 | GTX 1650 Super | 1080 | ultra | 36 | 27 | -25.0 | 16 | 0.597 | -55.6 | ram |
| wqf4tkwa9QQ | Red Dead Redemption 2 | GTX 1650 Super | 1080 | dusuk | 80 | 49 | -38.8 | 29 | 0.597 | -63.8 | ram |
| wtCkx2uWPlU | Counter-Strike 2 | GTX 1660 Super | 1080 | yuksek | 281 | 91 | -67.6 | 104 | 1.145 | -63.0 | ram |
| wtCkx2uWPlU | Counter-Strike 2 | GTX 1660 Super | 1080 | dusuk | 424 | 136 | -67.9 | 156 | 1.145 | -63.2 | ram |
| x8GZqWrnjkA | Battlefield V | GTX 1650 Super | 1080 | dusuk | 124 | 102 | -17.7 | 110 | 1.085 | -11.3 | gpu |
| xLyihOFAzqo | Cyberpunk 2077 | GTX 1660 Super | 1080 | dusuk | 61 | 65 | +6.6 | 66 | 1.023 | +8.2 | gpu |
| xLyihOFAzqo | Cyberpunk 2077 | GTX 1660 Super | 1080 | orta | 54 | 52 | -3.7 | 53 | 1.023 | -1.9 | gpu |
| xLyihOFAzqo | Cyberpunk 2077 | GTX 1660 Super | 1080 | yuksek | 41 | 41 | +0.0 | 42 | 1.023 | +2.4 | gpu |
| xLyihOFAzqo | Cyberpunk 2077 | GTX 1660 Super | 1080 | ultra | 41 | 31 | -24.4 | 32 | 1.023 | -22.0 | gpu |
| xMXdS3s3hO8 | Minecraft: Java Edition  | RTX 3070 | 1080 | yuksek | 746 | 108 | -85.5 | 108 | — | -85.5 | gpu |
| xOnPUevjep0 | Tom Clancy's Rainbow Six | GTX 1080 Ti | 1080 | dusuk | 315 | 104 | -67.0 | 349 | 2.997 | +10.8 | gpu |
| xOnPUevjep0 | Tom Clancy's Rainbow Six | GTX 1080 Ti | 1080 | ultra | 204 | 65 | -68.1 | 193 | 2.997 | -5.4 | gpu |
| xPmmFN5770k | Forza Horizon 5 | GTX 1650 | 1080 | dusuk | 103 | 51 | -50.5 | 92 | 1.806 | -10.7 | gpu |
| xPmmFN5770k | Forza Horizon 5 | GTX 1650 | 1080 | orta | 81 | 41 | -49.4 | 73 | 1.806 | -9.9 | gpu |
| xPmmFN5770k | Forza Horizon 5 | GTX 1650 | 1080 | yuksek | 74 | 32 | -56.8 | 58 | 1.806 | -21.6 | gpu |
| xPmmFN5770k | Forza Horizon 5 | GTX 1650 | 1080 | ultra | 33 | 25 | -24.2 | 45 | 1.806 | +36.4 | gpu |
| x_r46CBwjEk | Call of Duty: Black Ops  | GTX 1050 Ti | 1080 | ultra | 52 | 19 | -63.5 | 24 | 1.263 | -53.8 | gpu |
| xfpA0LGPvrU | Fortnite | GTX 1650 Super | 1080 | dusuk | 248 | 155 | -37.5 | 128 | 0.719 | -48.4 | gpu |
| xfpA0LGPvrU | Fortnite | GTX 1650 Super | 1080 | ultra | 80 | 99 | +23.8 | 71 | 0.719 | -11.2 | gpu |
| xvHk8-ASAjo | Hogwarts Legacy | GTX 1060 6GB | 1080 | orta | 48 | 48 | +0.0 | 46 | 0.974 | -4.2 | gpu |
| y5bfozMXNAI | Red Dead Redemption 2 | RTX 3080 12GB | 1080 | ultra | 99 | 181 | +82.8 | 109 | 0.601 | +10.1 | gpu |
| y8oOrfEVzmA | Fortnite | RX 5600 XT | 1080 | dusuk | 243 | 188 | -22.6 | 202 | 0.726 | -16.9 | gpu |
| y8oOrfEVzmA | Fortnite | RX 5600 XT | 1080 | ultra | 117 | 154 | +31.6 | 112 | 0.726 | -4.3 | gpu |
| yFEUYJp5vVU | Fortnite | GTX 1050 Ti | 1080 | orta | 62 | 93 | +50.0 | 69 | 0.748 | +11.3 | gpu |
| yFEUYJp5vVU | Fortnite | GTX 1050 Ti | 1080 | yuksek | 16 | 77 | +381.2 | 58 | 0.748 | +262.5 | gpu |
| yLadNZP7Zvc | Ghost of Tsushima DIRECT | RX 6600 XT | 1080 | yuksek | 88 | 79 | -10.2 | 60 | 0.758 | -31.8 | gpu |
| yRkmdlejp7M | Call of Duty: Warzone | RTX 2070 | 1080 | yuksek | 103 | 62 | -39.8 | 113 | 1.823 | +9.7 | gpu |
| yRkmdlejp7M | Call of Duty: Warzone | RTX 2070 | 1080 | dusuk | 156 | 93 | -40.4 | 169 | 1.823 | +8.3 | gpu |
| yZ1kUL3Rn6Q | Call of Duty: Warzone | RTX 2070 Super | 1080 | yuksek | 130 | 68 | -47.7 | 124 | 1.82 | -4.6 | gpu |
| yZ1kUL3Rn6Q | Call of Duty: Warzone | RTX 2070 Super | 1080 | dusuk | 169 | 102 | -39.6 | 187 | 1.82 | +10.7 | gpu |
| ybJkopQyvq0 | Call of Duty: Warzone | RX 5600 XT | 1080 | yuksek | 114 | 52 | -54.4 | 94 | 1.816 | -17.5 | gpu |
| ybJkopQyvq0 | Call of Duty: Warzone | RX 5600 XT | 1080 | dusuk | 129 | 81 | -37.2 | 148 | 1.816 | +14.7 | gpu |
| ydoNAnJIB_w | Fortnite | GTX 1660 Ti | 1080 | ultra | 122 | 127 | +4.1 | 91 | 0.714 | -25.4 | gpu |
| ydoNAnJIB_w | Fortnite | GTX 1660 Ti | 1080 | dusuk | 389 | 226 | -41.9 | 164 | 0.714 | -57.8 | gpu |
| ydxlZFJsVUY | Gray Zone Warfare | RTX 2060 6GB | 1080 | dusuk | 32 | 41 | +28.1 | 43 | 1.068 | +34.4 | gpu |
| yfWezby2l1g | Grand Theft Auto V Enhan | GTX 1080 | 1080 | ultra | 76 | 70 | -7.9 | 151 | 2.159 | +98.7 | gpu |
| ykMOskaaK6g | PUBG: BATTLEGROUNDS | GTX 1080 Ti | 1080 | ultra | 168 | 105 | -37.5 | 142 | 1.352 | -15.5 | gpu |
| ynXgLszi8rY | Minecraft: Java Edition | GTX 1080 | 1080 | ultra | 145 | 77 | -46.9 | 152 | 1.974 | +4.8 | gpu |
| ysOQh3_PKAI | Hogwarts Legacy | RTX 4060 | 1080 | ultra | 74 | 71 | -4.1 | 69 | 0.971 | -6.8 | gpu |
| ysOQh3_PKAI | Hogwarts Legacy | RTX 4060 | 1080 | yuksek | 88 | 86 | -2.3 | 84 | 0.971 | -4.5 | gpu |
| z10gyZelXfs | DOOM: The Dark Ages | RX 9070 | 1080 | ultra | 141 | 74 | -47.5 | 71 | 0.968 | -49.6 | gpu |
| z2Oi6psuX_A | Far Cry 6 | RX 580 8GB | 1080 | ultra | 53 | 44 | -17.0 | 51 | 1.162 | -3.8 | gpu |
| z2Oi6psuX_A | Far Cry 6 | RX 580 8GB | 1080 | yuksek | 57 | 53 | -7.0 | 62 | 1.162 | +8.8 | gpu |
| z2Oi6psuX_A | Far Cry 6 | RX 580 8GB | 1080 | orta | 68 | 64 | -5.9 | 74 | 1.162 | +8.8 | gpu |
| z3DAWg8etj8 | Crimson Desert | RX 9060 XT 16GB | 1080 | ultra | 67 | 76 | +13.4 | 53 | 0.701 | -20.9 | gpu |
| z4VeH97D-Rg | Marvel's Spider-Man 2 | GTX 1060 6GB | 1080 | dusuk | 51 | 54 | +5.9 | 54 | 0.995 | +5.9 | gpu |
| z8rXsFLZA68 | Battlefield 6 | GTX 1660 Super | 1080 | dusuk | 95 | 45 | -52.6 | 87 | 1.92 | -8.4 | gpu |
| zAEwqPIWdV8 | Call of Duty: Black Ops  | RX 580 8GB | 1080 | ultra | 83 | 33 | -60.2 | 42 | 1.282 | -49.4 | gpu |
| zSZ6v7VdyEg | Horizon Forbidden West C | GTX 1060 6GB | 1080 | dusuk | 43 | 54 | +25.6 | 39 | 0.724 | -9.3 | gpu |
| zSZ6v7VdyEg | Horizon Forbidden West C | GTX 1060 6GB | 1080 | orta | 56 | 43 | -23.2 | 31 | 0.724 | -44.6 | gpu |
| zj9m0ULB8c4 | Horizon Forbidden West C | RTX 2060 6GB | 1080 | orta | 59 | 63 | +6.8 | 49 | 0.776 | -16.9 | gpu |
| zt11NOVtDEU | Call of Duty: Warzone | RTX 2060 Super | 1080 | dusuk | 149 | 85 | -43.0 | 154 | 1.815 | +3.4 | gpu |
| zt11NOVtDEU | Call of Duty: Warzone | RTX 2060 Super | 1080 | yuksek | 120 | 57 | -52.5 | 103 | 1.815 | -14.2 | gpu |
| ztCySu1qjNo | Ghostwire: Tokyo | GTX 1050 Ti | 1080 | dusuk | 40 | 35 | -12.5 | 56 | 1.6 | +40.0 | gpu |
| zwWG9SlR3Fc | Call of Duty: Warzone | RTX 3060 Ti | 1080 | yuksek | 151 | 82 | -45.7 | 150 | 1.823 | -0.7 | gpu |
| zwWG9SlR3Fc | Call of Duty: Warzone | RTX 3060 Ti | 1080 | dusuk | 188 | 123 | -34.6 | 225 | 1.823 | +19.7 | gpu |
| zzdTtMPWo5c | Bodycam | RTX 5070 | 1080 | yuksek | 110 | 97 | -11.8 | 68 | 0.697 | -38.2 | gpu |

Dışlananlar:

- -Sahcpu13wU 1080p orta: durum: kontrol
- -VSfkCPfmgo 1080p orta: durum: kontrol
- -eSxHi0ilDc 1080p yuksek: durum: kontrol
- -eSxHi0ilDc 1080p ultra: durum: kontrol
- -vz01Ts_BC0 1080p ultra: durum: kontrol
- -vz01Ts_BC0 1080p yuksek: durum: kontrol
- -vz01Ts_BC0 1080p orta: durum: kontrol
- 1IwA3Wg3UNY 1080p dusuk: durum: kontrol
- 2IVMxmglnUs 1080p ultra: durum: kontrol
- 2IVMxmglnUs 1080p dusuk: durum: kontrol
- 2VOou0jiw0U 1080p yuksek: durum: kontrol
- 2gTzq9B2mR0 1080p yuksek: durum: kontrol
- 2gTzq9B2mR0 1080p orta: durum: kontrol
- 34LaqU6LYfk 1080p dusuk: durum: kontrol
- 34LaqU6LYfk 1080p yuksek: durum: kontrol
- 34LaqU6LYfk 1080p ultra: durum: kontrol
- 3M9xOzHmqns 1080p dusuk: durum: kontrol
- 3M9xOzHmqns 1080p orta: durum: kontrol
- 3knvfYzk5tM 1080p ultra: durum: kontrol
- 43FZw5yUUoo 1080p dusuk: durum: kontrol
- 43QkKjFZAuE 1080p ultra: durum: kontrol
- 4rMxzD_rmS4 2160p ultra: 2160p: motor sadece 1080p ve 1440p hesaplıyor
- 5Jn7p-9-f68 1080p ultra: durum: kontrol
- 5QyG-Rjqnbo 1080p ultra: durum: kontrol
- 5QyG-Rjqnbo 1080p yuksek: durum: kontrol
- 64Iwovk02Hw 1080p orta: durum: kontrol
- 68XmmZWEyqQ 1080p ultra: durum: kontrol
- 6E02dALoPCw 1080p dusuk: durum: kontrol
- 6E02dALoPCw 1080p orta: durum: kontrol
- 6E02dALoPCw 1080p ultra: durum: kontrol
- 6PpYe3VT2Tw 1080p dusuk: durum: kontrol
- 6PpYe3VT2Tw 1080p orta: durum: kontrol
- 6PpYe3VT2Tw 1080p yuksek: durum: kontrol
- 6gdLVP3iTmQ 1080p dusuk: durum: kontrol
- 6gdLVP3iTmQ 1080p yuksek: durum: kontrol
- 73ECdXO_nJA 1080p yuksek: durum: kontrol
- 73ECdXO_nJA 1080p orta: durum: kontrol
- 7A0BsJgA5D8 1080p ultra: durum: kontrol
- 7NIt7l73OQY 1080p dusuk: durum: kontrol
- 7NIt7l73OQY 1080p yuksek: durum: kontrol
- 7kT3qqUUTjY 1080p ultra: durum: kontrol
- 7kT3qqUUTjY 1080p yuksek: durum: kontrol
- 7mJ7dSLMcPE 1080p dusuk: oyunun FPS sınırına takılı
- 7mJ7dSLMcPE 1080p orta: oyunun FPS sınırına takılı
- 7mJ7dSLMcPE 1080p yuksek: oyunun FPS sınırına takılı
- 7mJ7dSLMcPE 1080p ultra: oyunun FPS sınırına takılı
- 86kKVZAR2Kg 1080p dusuk: durum: kontrol
- 86kKVZAR2Kg 1080p orta: durum: kontrol
- 86kQ8Dwyiy8 1080p yuksek: durum: kontrol
- 86kQ8Dwyiy8 1080p ultra: durum: kontrol
- 8hWkLRT4UF0 1080p ultra: durum: kontrol
- 8mfs0D1DqiY 1080p ultra: durum: kontrol
- 9BhyETu3gU4 1080p dusuk: durum: kontrol
- 9BhyETu3gU4 1080p orta: durum: kontrol
- 9BhyETu3gU4 1080p ultra: durum: kontrol
- 9HDr0TNdVVk 1080p ultra: durum: kontrol
- 9HDr0TNdVVk 1080p yuksek: durum: kontrol
- 9Ivb1cjDjfg 1080p ultra: durum: kontrol
- 9Ivb1cjDjfg 1080p orta: durum: kontrol
- 9UG7A9gNhS4 1080p dusuk: durum: kontrol
- 9YyvB5FwcaY 1080p dusuk: durum: kontrol
- 9YyvB5FwcaY 1080p yuksek: durum: kontrol
- 9vcrjxc7YgI 1080p yuksek: durum: kontrol
- 9yOVOiKVat0 1080p ultra: durum: kontrol
- Amjgnoxg5Pg 1080p ultra: durum: kontrol
- Ats0DyRJprE 1080p ultra: durum: kontrol
- B24xUMTPhyI 1080p dusuk: durum: kontrol
- B24xUMTPhyI 1080p orta: durum: kontrol
- B8I9x7nrL_Q 1080p dusuk: durum: kontrol
- C-VbOOaJpIA 1080p yuksek: durum: kontrol
- C-VbOOaJpIA 1080p dusuk: durum: kontrol
- CA0MUgK3wXE 1080p ultra: durum: kontrol
- CL-bXYrc99c 1080p ultra: durum: kontrol
- CR6llfWkNSo 1080p dusuk: durum: kontrol
- Cl8xNvbMMLg 1080p ultra: durum: kontrol
- Cv-MNNmBFMg 1080p ultra: durum: kontrol
- Cx1--bZhNdM 1080p yuksek: durum: kontrol
- DFoVVRn9ym0 1080p ultra: oyun / ekran kartı / işlemci tanınmadı
- DV2Fajmpa6Q 1080p dusuk: durum: kontrol
- DhAck_gXClE 1080p ultra: oyun / ekran kartı / işlemci tanınmadı
- DhAck_gXClE 1080p dusuk: durum: kontrol
- E-TMWS1_sko 1080p dusuk: durum: kontrol
- EFDxWgFEsUs 1080p ultra: durum: kontrol
- ELwyzvSa5pQ 1080p ultra: durum: kontrol
- EcTHDa7AapM 1080p ultra: durum: kontrol
- Ef8D53F8FC4 1080p ultra: durum: kontrol
- FA47DkE0K_c 1080p yuksek: durum: kontrol
- Gh4xnHB5rNM 1080p ultra: durum: kontrol
- Gh4xnHB5rNM 1080p yuksek: durum: kontrol
- H-PXi5MXdgc 1080p ultra: durum: kontrol
- HQNJcuFGHUo 1080p yuksek: durum: kontrol
- HQNJcuFGHUo 1080p orta: durum: kontrol
- HQNJcuFGHUo 1080p dusuk: durum: kontrol
- HToJ30kc0PE 1080p yuksek: oyun / ekran kartı / işlemci tanınmadı
- HToJ30kc0PE 1080p dusuk: oyun / ekran kartı / işlemci tanınmadı
- HxJTOS5cb1w 1080p ultra: durum: kontrol
- HxJTOS5cb1w 1080p yuksek: durum: kontrol
- HxJTOS5cb1w 1080p orta: durum: kontrol
- IQKuQNWWpBA 1080p dusuk: durum: kontrol
- IfFHNF8Ur1Y 1080p yuksek: durum: kontrol
- IpzQOZgwdeI 1080p yuksek: durum: kontrol
- Ir402GAxJdQ 1080p dusuk: durum: kontrol
- J88buwhnJeg 1080p dusuk: durum: kontrol
- K953yiaglaA 1080p dusuk: durum: kontrol
- Kb-RgjXImNM 1080p dusuk: durum: kontrol
- Kb-RgjXImNM 1080p orta: durum: kontrol
- Kb-RgjXImNM 1080p yuksek: durum: kontrol
- KxMHZSJ5kgg 1080p ultra: durum: kontrol
- L4S5PRy81jA 1080p ultra: durum: kontrol
- L7DqtB-ZOkc 1080p ultra: durum: kontrol
- LJQu-bbQBNE 1080p dusuk: durum: kontrol
- MX9x3CZdIQE 1080p dusuk: durum: kontrol
- M_IrGHVHlVE 1080p yuksek: ölçekleme / FG / RT / DLSS 5 açık
- M_IrGHVHlVE 1440p yuksek: 1440p High / Low Textures: ön ayarı değiştirilmiş eski kayıt
- M_IrGHVHlVE 1440p yuksek: ölçekleme / FG / RT / DLSS 5 açık
- M_IrGHVHlVE 1440p yuksek: ölçekleme / FG / RT / DLSS 5 açık
- M_IrGHVHlVE 1440p yuksek: ölçekleme / FG / RT / DLSS 5 açık
- M_IrGHVHlVE 2160p dusuk: 2160p: motor sadece 1080p ve 1440p hesaplıyor
- M_IrGHVHlVE 2160p dusuk: ölçekleme / FG / RT / DLSS 5 açık
- M_IrGHVHlVE 2160p dusuk: ölçekleme / FG / RT / DLSS 5 açık
- M_IrGHVHlVE 2160p yuksek: ölçekleme / FG / RT / DLSS 5 açık
- Mem8zHxu_JY 1080p dusuk: durum: kontrol
- N8IfYi7lMG8 1080p yuksek: durum: kontrol
- N_XEJYV6dcQ 1080p yuksek: durum: kontrol
- Nd2lS4VWnuw 1080p dusuk: durum: kontrol
- NpfiX2OUyYo 1080p ultra: durum: kontrol
- NylcZUqr4Gg 1080p ultra: durum: kontrol
- OGOPL-XUivg 1080p dusuk: durum: kontrol
- OYYQb4Gts7A 1080p ultra: oyun / ekran kartı / işlemci tanınmadı
- OYYQb4Gts7A 1080p dusuk: oyun / ekran kartı / işlemci tanınmadı
- PAI6JQEdmAA 1080p ultra: durum: kontrol
- PAI6JQEdmAA 1080p yuksek: durum: kontrol
- PInEmJf40Ds 1080p yuksek: durum: kontrol
- PInEmJf40Ds 1080p dusuk: durum: kontrol
- PPGYNBpan8E 1080p yuksek: durum: kontrol
- Piim_AxdHHs 1080p ultra: durum: kontrol
- QA92vv-hdVg 1080p dusuk: durum: kontrol
- QA92vv-hdVg 1080p yuksek: durum: kontrol
- QI_jiZ682Kg 1080p ultra: durum: kontrol
- QMVg_ZzBB4M 1080p dusuk: durum: kontrol
- QdHDl-e6J1U 1080p dusuk: oyunun FPS sınırına takılı
- QdHDl-e6J1U 1080p orta: oyunun FPS sınırına takılı
- Qjh_lD1CUio 1080p dusuk: durum: kontrol
- RxaLjSw4-wM 1080p yuksek: durum: kontrol
- Rz7NDkBKsjU 1080p yuksek: durum: kontrol
- S1rGn6w0yZs 1080p yuksek: durum: kontrol
- S6pAicT38ZI 1080p ultra: durum: kontrol
- SGtTTXvFRJk 1080p ultra: durum: kontrol
- SNw3jHCQ7hs 1080p ultra: durum: kontrol
- T6vKgiXzAAo 1080p yuksek: durum: kontrol
- Tfj2NCZzOBU 1080p dusuk: durum: kontrol
- UeafmnTW0og 1080p dusuk: durum: kontrol
- VVkkMRQKStk 1080p dusuk: durum: kontrol
- VVkkMRQKStk 1080p ultra: durum: kontrol
- Vl15XIfHIjo 1080p dusuk: durum: kontrol
- WYe_ptZvnQ4 1080p yuksek: oyunun FPS sınırına takılı
- WYe_ptZvnQ4 1080p ultra: durum: kontrol
- WZ4TbZxGxBs 1080p dusuk: durum: kontrol
- WtPh2WAdcC8 1080p orta: durum: kontrol
- X2B56qcO8oc 1080p yuksek: durum: kontrol
- XrvQyhRnDYE 1080p yuksek: durum: kontrol
- YrYCmaO7ZJQ 1080p orta: durum: kontrol
- ZHlUMKdD3eE 1080p dusuk: oyunun FPS sınırına takılı
- ZHlUMKdD3eE 1080p orta: oyunun FPS sınırına takılı
- ZHlUMKdD3eE 1080p yuksek: oyunun FPS sınırına takılı
- ZsTk_Dl5KZg 1080p ultra: durum: kontrol
- _QNzEsJ0zws 1080p yuksek: durum: kontrol
- _Qgco80UVsg 1080p ultra: durum: kontrol
- _XwLkQIN59I 1080p orta: durum: kontrol
- acm5xLjD7wU 1080p dusuk: ölçekleme / FG / RT / DLSS 5 açık
- bERBfCb8J1E 1080p ultra: durum: kontrol
- c5FVyQ1V5HA 1080p yuksek: durum: kontrol
- c5FVyQ1V5HA 1080p orta: durum: kontrol
- cZZWVrZOJrw 1080p orta: durum: kontrol
- cmm4i6dwFWA 1080p yuksek: durum: kontrol
- cpDwDjD8KGI 1080p orta: durum: kontrol
- dO-_18N5GvM 1080p yuksek: durum: kontrol
- dX9K2Np6W54 1080p dusuk: oyunun FPS sınırına takılı
- dX9K2Np6W54 1080p orta: oyunun FPS sınırına takılı
- dX9K2Np6W54 1080p yuksek: oyunun FPS sınırına takılı
- dulYOu1ta_0 1080p yuksek: durum: kontrol
- dulYOu1ta_0 1080p ultra: durum: kontrol
- e4PlX4iX8F4 1080p dusuk: durum: kontrol
- eIgbwxco_h8 1080p dusuk: durum: kontrol
- eIgbwxco_h8 1080p yuksek: durum: kontrol
- eQpOy8RjL4g 1080p ultra: durum: kontrol
- edispDdV0OA 1080p yuksek: durum: kontrol
- etgagbLxYw0 1080p yuksek: durum: kontrol
- fJUrxoGe5lY 1080p orta: durum: kontrol
- fLE0QF8wD4g 1080p dusuk: durum: kontrol
- fPVo_Bl40Vs 1080p dusuk: durum: kontrol
- fPVo_Bl40Vs 1080p yuksek: oyunun FPS sınırına takılı
- fVEssWXH3Ak 1080p ultra: durum: kontrol
- fd3B_wpKaKo 1080p yuksek: durum: kontrol
- fgvzilCzcV4 1080p ultra: durum: kontrol
- flwAXonKsck 1080p orta: durum: kontrol
- flwAXonKsck 1080p yuksek: durum: kontrol
- go4NosEWTss 1080p dusuk: durum: kontrol
- grjYVFkiaR4 1080p dusuk: durum: kontrol
- gvGoX0_LCsE 1080p dusuk: durum: kontrol
- gwaW8f5vQwU 1080p dusuk: durum: kontrol
- gz2KqJk-nJI 1080p orta: durum: kontrol
- gz2KqJk-nJI 1080p dusuk: durum: kontrol
- hCx17ZsXwYo 1080p dusuk: durum: kontrol
- hJHnMKjJLMQ 1080p dusuk: durum: kontrol
- hdQzTj3HILU 1080p dusuk: durum: kontrol
- ht4PG9IaQEI 1080p dusuk: durum: kontrol
- i5WZ9sOhG1Q 1080p ultra: durum: kontrol
- i5WZ9sOhG1Q 1080p orta: durum: kontrol
- iNoLPCOTbKk 1080p yuksek: durum: kontrol
- iNoLPCOTbKk 1080p ultra: durum: kontrol
- ih1HyoqSQ1k 1080p yuksek: durum: kontrol
- ih1HyoqSQ1k 1080p orta: durum: kontrol
- inf-ioosA-g 1080p ultra: durum: kontrol
- iqseIvOf17k 1080p yuksek: durum: kontrol
- iqseIvOf17k 1080p dusuk: durum: kontrol
- jsKmvVOHdas 1080p yuksek: durum: kontrol
- kUOxSxsEvU0 1080p ultra: durum: kontrol
- kUOxSxsEvU0 1080p yuksek: durum: kontrol
- kmuBsMs8fsg 1080p yuksek: oyunun FPS sınırına takılı
- kmuBsMs8fsg 1080p orta: oyunun FPS sınırına takılı
- l6uex-HKVBo 1080p ultra: durum: kontrol
- lYWIK4sCDeg 1080p ultra: durum: kontrol
- lgiIilNcZmU 1080p dusuk: durum: kontrol
- lmPnUg8Iitg 1080p ultra: durum: kontrol
- lso5iF9QjGo 1080p ultra: durum: kontrol
- mxEFkokdY14 1080p ultra: durum: kontrol
- nCN1VVoOoss 1080p orta: durum: kontrol
- nCN1VVoOoss 1080p yuksek: durum: kontrol
- nHKnf67D43o 1080p orta: durum: kontrol
- nHKnf67D43o 1080p yuksek: durum: kontrol
- nHKnf67D43o 1080p ultra: durum: kontrol
- nrnmyrrtZwc 1080p yuksek: durum: kontrol
- nrnmyrrtZwc 1080p ultra: durum: kontrol
- nuj8qTf5sYI 1080p ultra: durum: kontrol
- o0xEknnrE4k 1080p orta: durum: kontrol
- o0xEknnrE4k 1080p yuksek: durum: kontrol
- o5vDLoMNE8Y 1080p ultra: durum: kontrol
- o5vDLoMNE8Y 1080p yuksek: durum: kontrol
- olPpB9eaDNo 1080p ultra: durum: kontrol
- pxiGle0iB_w 1080p dusuk: durum: kontrol
- q2mSRj8sO28 1080p dusuk: durum: kontrol
- qMyBYlP5M1I 1080p ultra: durum: kontrol
- qsTHvqNCfOs 1080p dusuk: durum: kontrol
- qtGQkj-08Dk 1080p dusuk: durum: kontrol
- rPCw6zzYxpw 1080p ultra: durum: kontrol
- rPkjPCHlPoI 1080p ultra: durum: kontrol
- rV7w33ZOnns 1080p yuksek: durum: kontrol
- rwBHNatT8wE 1080p yuksek: durum: kontrol
- s2SzwJ_C4xA 1080p yuksek: durum: kontrol
- sT9Xoo25d3Q 1080p yuksek: durum: kontrol
- sVz9UcUjWZ0 1080p ultra: durum: kontrol
- spyMY0Qob2g 1080p ultra: durum: kontrol
- szqPmvlQZQ4 1080p yuksek: durum: kontrol
- tWvsvMEzECQ 1080p ultra: durum: kontrol
- tWvsvMEzECQ 1080p yuksek: durum: kontrol
- tp3u_1Ks_Rs 1080p ultra: durum: kontrol
- tp3u_1Ks_Rs 1080p orta: durum: kontrol
- tp3u_1Ks_Rs 1080p dusuk: durum: kontrol
- uCTmSn4V64c 1080p ultra: durum: kontrol
- uOgWPKxL00Y 1080p dusuk: durum: kontrol
- ueWouAEo25A 1080p ultra: durum: kontrol
- uitXJej4S2Y 1080p dusuk: oyunun FPS sınırına takılı
- uitXJej4S2Y 1080p orta: oyunun FPS sınırına takılı
- uitXJej4S2Y 1080p ultra: durum: kontrol
- uzXZmGFZqic 1080p dusuk: durum: kontrol
- v9jcFLKYGd8 1080p dusuk: durum: kontrol
- v9jcFLKYGd8 1080p orta: durum: kontrol
- vDAKOPQ8NEc 1080p yuksek: CPU karşılaştırma ölçümü
- vDAKOPQ8NEc 1080p yuksek: CPU karşılaştırma ölçümü
- vDAKOPQ8NEc 1080p yuksek: CPU karşılaştırma ölçümü
- vDAKOPQ8NEc 1080p yuksek: CPU karşılaştırma ölçümü
- vDAKOPQ8NEc 1080p yuksek: CPU karşılaştırma ölçümü
- vDAKOPQ8NEc 1080p yuksek: CPU karşılaştırma ölçümü
- vDAKOPQ8NEc 1080p yuksek: CPU karşılaştırma ölçümü
- vDAKOPQ8NEc 1080p yuksek: CPU karşılaştırma ölçümü
- vDAKOPQ8NEc 1080p yuksek: CPU karşılaştırma ölçümü
- vDAKOPQ8NEc 1080p yuksek: CPU karşılaştırma ölçümü
- vDAKOPQ8NEc 1080p yuksek: CPU karşılaştırma ölçümü
- vDAKOPQ8NEc 1080p yuksek: CPU karşılaştırma ölçümü
- vDAKOPQ8NEc 1080p yuksek: CPU karşılaştırma ölçümü
- vDAKOPQ8NEc 1080p yuksek: CPU karşılaştırma ölçümü
- vDAKOPQ8NEc 1080p yuksek: CPU karşılaştırma ölçümü
- vDAKOPQ8NEc 1080p yuksek: CPU karşılaştırma ölçümü
- vHaRX1RhUMU 1080p yuksek: durum: kontrol
- vHaRX1RhUMU 1080p ultra: durum: kontrol
- vIZlLql4QOA 1080p ultra: durum: kontrol
- vOCwU88IP54 1080p ultra: durum: kontrol
- vhP9sLhHRZA 1080p dusuk: durum: kontrol
- vw8Vapx5ALY 1080p yuksek: durum: kontrol
- vw8Vapx5ALY 1080p dusuk: durum: kontrol
- vx6U0D8mBvQ 1080p yuksek: durum: kontrol
- wRt0aKoXkPc 1080p ultra: durum: kontrol
- wS14RGbI4Xs 1080p dusuk: durum: kontrol
- weB3FVN3c9c 1080p ultra: durum: kontrol
- weB3FVN3c9c 1080p dusuk: durum: kontrol
- wtD95QDj6U0 1080p yuksek: durum: kontrol
- wtD95QDj6U0 1080p dusuk: durum: kontrol
- wyRu4cHdox8 1080p ultra: durum: kontrol
- x8GZqWrnjkA 1080p ultra: durum: kontrol
- xMXdS3s3hO8 1080p ultra: durum: kontrol
- xP1nWoaB2P0 1080p yuksek: durum: kontrol
- xXdqbQtEu9c 1080p ultra: durum: kontrol
- xvHk8-ASAjo 1080p dusuk: durum: kontrol
- xvHk8-ASAjo 1080p yuksek: oyunun FPS sınırına takılı
- xvHk8-ASAjo 1080p ultra: oyunun FPS sınırına takılı
- y1Putlt0E-k 1080p yuksek: durum: kontrol
- y1Putlt0E-k 1080p ultra: durum: kontrol
- yAvE8ZkaRHE 1080p ultra: durum: kontrol
- yFEUYJp5vVU 1080p dusuk: durum: kontrol
- yYBlsPshzQM 1080p ultra: durum: kontrol
- ynXgLszi8rY 1080p yuksek: durum: kontrol
- z4VeH97D-Rg 1080p ultra: durum: kontrol
- z4VeH97D-Rg 1080p yuksek: durum: kontrol
- z4VeH97D-Rg 1080p orta: durum: kontrol
- zj9m0ULB8c4 1080p yuksek: durum: kontrol
- ztCySu1qjNo 1080p yuksek: durum: kontrol
- ztCySu1qjNo 1080p orta: durum: kontrol

## Adaylar

Medyan %hata ve parantez içinde değişimi (puan; eksi = iyileşme). Diğer sütunlar "video dışarıda" modunda. %95 aralık: oyunlar yeniden örneklenerek medyan farkın aralığı (video modu).

| Aday | Tahmini değişen ölçüm | Medyan (yok) | Medyan (video) | MAPE farkı | %20 içi farkı | %95 aralık | Karar |
|---|---|---|---|---|---|---|---|
| a) yumuşak CPU tavanı, p=3 | 752 | 32.7 (+1.8) | 16.2 (+0.3) | -0.9 | +0.5 | -0.4 … +1.0 | ret |
| a) yumuşak CPU tavanı, p=4 | 580 | 32.0 (+1.2) | 15.8 (-0.1) | -0.8 | +0.7 | -0.8 … +0.6 | ret |
| a) yumuşak CPU tavanı, p=5 | 440 | 31.2 (+0.4) | 15.9 (-0.0) | -0.6 | +0.8 | -0.6 … +0.4 | ret |
| a) yumuşak CPU tavanı, p=6 | 356 | 31.1 (+0.3) | 15.7 (-0.2) | -0.5 | +0.6 | -0.6 … +0.2 | ret |
| a) yumuşak CPU tavanı, p=7 | 304 | 31.1 (+0.3) | 15.5 (-0.3) | -0.4 | +0.3 | -0.6 … +0.2 | ret |
| a) yumuşak CPU tavanı, p=8 | 262 | 30.9 (+0.1) | 15.6 (-0.3) | -0.3 | +0.3 | -0.5 … +0.1 | ret |
| b) kademeli VRAM cezası, ölçek=0.25 | 179 | 31.2 (+0.4) | 16.0 (+0.1) | -0.0 | +0.5 | -0.4 … +0.4 | ret |
| b) kademeli VRAM cezası, ölçek=0.5 | 240 | 32.1 (+1.3) | 15.9 (-0.0) | +0.2 | -0.5 | -0.6 … +0.6 | ret |
| b) kademeli VRAM cezası, ölçek=0.75 | 264 | 32.9 (+2.0) | 16.2 (+0.3) | +0.7 | -1.0 | -0.5 … +1.3 | ret |
| b) kademeli VRAM cezası, ölçek=1.0 | 266 | 33.9 (+3.1) | 17.0 (+1.1) | +1.4 | -2.8 | -0.0 … +2.4 | ret |
| c) öğrenilen çarpanlar (oyun bazında çapraz doğrulama) | 605 | 31.6 (+0.8) | 16.0 (+0.1) | -0.1 | +0.5 | -0.7 … +0.9 | ret |

## Kalibrasyon parametreleri (video dışarıda)

Üretimdeki: ön bilgi ağırlığı 3 (elle ölçülmüş k varsa 6), YouTube ölçümü başına ağırlık 3, k sınırları 0.35–3.0, işlemci yakınlığı ölçülen FPS ile. Satırlar tek değişiklik; medyan %hata ve parantez içinde değişimi (eksi = iyileşme).

| Aday | k'si değişen ölçüm | Medyan (video) | MAPE | %20 içi (%) | Eğilim | %95 aralık | Karar |
|---|---|---|---|---|---|---|---|
| üretimdeki (taban) | — | 15.9 | 24.0 | 59.3 | -3.7 | — | — |
| işlemci yakınlığı eski kuralla (katsayısız tahmin; 06.12.2026 öncesi) | 412 | 18.1 (+2.2) | 26.5 (+2.5) | 53.5 | -6.2 | -0.3 … +5.5 | ret |
| ön bilgi ağırlığı 0 | 448 | 15.7 (-0.2) | 24.1 (+0.1) | 59.4 | -3.4 | -0.5 … +0.5 | ret |
| ön bilgi ağırlığı 1 | 448 | 15.7 (-0.1) | 24.0 (-0.0) | 59.6 | -3.5 | -0.4 … +0.5 | ret |
| ön bilgi ağırlığı 2 | 446 | 15.8 (-0.1) | 23.9 (-0.0) | 59.3 | -3.6 | -0.4 … +0.2 | ret |
| ön bilgi ağırlığı 6 | 456 | 16.3 (+0.4) | 24.2 (+0.2) | 59.6 | -3.6 | -0.1 … +0.8 | ret |
| k sınırları 0.5–2.0 | 82 | 16.7 (+0.8) | 24.7 (+0.7) | 57.1 | -4.3 | -0.4 … +3.4 | ret |
| k sınırları 0.25–4.0 | 8 | 15.9 (+0.0) | 24.0 (+0.0) | 59.3 | -3.7 | -0.1 … +0.0 | ret |

## Deney: motor önseli (motor dosyaları değişmedi)

"Oyun dışarıda" modunda k'si olmayan ölçüme oyununun motor ailesinin (PCGamingWiki, data/pcgw.json) medyan k'sı uygulanır. Medyan, en az 3 k'li oyunu olan motorlar için, değerlendirilen oyun hiç görülmeden (onun YouTube ölçümleri çıkarılıp yeniden hesaplanan k'lar + elle ölçülmüş k'lar) bulunur. Karar: en az 30 etkilenen ölçüm ve 10 oyun; tüm ölçümlerde medyan hata en az 2.0 puan düşmeli ve oyunlar yeniden örneklenerek bulunan %95 aralığın üst ucu 0'ın altında olmalı.

Oyun dışarıda modunda k'siz ölçüm: 522; motoru bilinen: 450; motor medyanı uygulanabilen (etkilenen): **298 ölçüm, 40 oyun**.

| | Ölçüm | Medyan %hata (önce) | Medyan %hata (sonra) | Fark (puan) | %20 içi (önce → sonra) |
|---|---|---|---|---|---|
| Tümü | 970 | 28.0 | 27.2 | -0.8 | 37.5 → 38.8 |
| Etkilenenler | 298 | 36.7 | 33.4 | -3.3 | 23.2 → 27.2 |

%95 aralık (tüm ölçümler, oyunlar yeniden örneklenerek): -3.7 … +0.8 · **Karar: ret**

| Oyun | Motor | Motor k (oyun sayısı) | Kart | Ayar | Ölçüm | Tahmin önce → sonra | Hata önce → sonra |
|---|---|---|---|---|---|---|---|
| Ghostwire: Tokyo | Unreal Engine 4 | 1.051 (18) | RTX 3060 Ti | yuksek 1080p | 159 | 85 → 89 | -46.5 → -44.0 |
| Call of Duty: Black Ops Cold | IW engine | 1.244 (3) | GTX 1660 Super | dusuk 1080p | 126 | 109 → 135 | -13.5 → +7.1 |
| Call of Duty: Black Ops Cold | IW engine | 1.244 (3) | GTX 1660 Super | yuksek 1080p | 91 | 72 → 90 | -20.9 → -1.1 |
| Battlefield 6 | Frostbite | 0.972 (7) | GTX 1080 | dusuk 1080p | 77 | 58 → 56 | -24.7 → -27.3 |
| The Forest | Unity | 1.315 (8) | GTX 1060 6GB | yuksek 1080p | 89 | 296 → 377 | +232.6 → +323.6 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | GTX 1660 Ti | ultra 1080p | 90 | 33 → 39 | -63.3 → -56.7 |
| VALORANT | Unreal Engine 4 | 1.087 (18) | Iris Xe | dusuk 1080p | 135 | 240 → 261 | +77.8 → +93.3 |
| VALORANT | Unreal Engine 4 | 1.087 (18) | Iris Xe | yuksek 1080p | 123 | 160 → 174 | +30.1 → +41.5 |
| Battlefield 6 | Frostbite | 0.972 (7) | RTX 2080 Super | dusuk 1080p | 214 | 81 → 79 | -62.1 → -63.1 |
| Battlefield 6 | Frostbite | 0.972 (7) | RTX 2080 Super | ultra 1080p | 155 | 45 → 44 | -71.0 → -71.6 |
| Battlefield 6 | Frostbite | 0.972 (7) | GTX 1050 Ti | dusuk 1080p | 30 | 24 → 23 | -20.0 → -23.3 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RX 6900 XT | yuksek 1080p | 149 | 132 → 157 | -11.4 → +5.4 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RX 6900 XT | dusuk 1080p | 173 | 191 → 191 | +10.4 → +10.4 |
| Battlefield 6 | Frostbite | 0.972 (7) | GTX 1650 | dusuk 1080p | 56 | 28 → 27 | -50.0 → -51.8 |
| Battlefield 6 | Frostbite | 0.972 (7) | GTX 980 | dusuk 1080p | 42 | 36 → 35 | -14.3 → -16.7 |
| Dead by Daylight | Unreal Engine 5 | 0.868 (18) | GTX 1050 Ti | yuksek 1080p | 58 | 112 → 97 | +93.1 → +67.2 |
| Dead by Daylight | Unreal Engine 5 | 0.868 (18) | GTX 1050 Ti | ultra 1080p | 47 | 93 → 81 | +97.9 → +72.3 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RTX 2060 6GB | ultra 1080p | 136 | 144 → 156 | +5.9 → +14.7 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 3060 12GB | yuksek 1080p | 128 | 65 → 77 | -49.2 → -39.8 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 3060 12GB | dusuk 1080p | 172 | 97 → 116 | -43.6 → -32.6 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RX 580 8GB | dusuk 1080p | 115 | 46 → 55 | -60.0 → -52.2 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RX 580 8GB | yuksek 1080p | 85 | 31 → 37 | -63.5 → -56.5 |
| ARK: Survival Evolved | Unreal Engine 4 | 1.087 (18) | RTX 3050 8GB | orta 1080p | 83 | 102 → 111 | +22.9 → +33.7 |
| ARK: Survival Evolved | Unreal Engine 4 | 1.087 (18) | RTX 3050 8GB | yuksek 1080p | 59 | 85 → 92 | +44.1 → +55.9 |
| Black Myth: Wukong | Unreal Engine 5 | 0.868 (18) | GTX 1060 6GB | dusuk 1080p | 31 | 53 → 46 | +71.0 → +48.4 |
| Hell Let Loose | Unreal Engine 4 | 1.051 (18) | RTX 4060 | ultra 1080p | 118 | 98 → 103 | -16.9 → -12.7 |
| Call of Duty: Modern Warfare | IW engine | 1.194 (3) | GTX 1650 | dusuk 1080p | 61 | 40 → 47 | -34.4 → -23.0 |
| Halo: Campaign Evolved | Unreal Engine 5 | 0.784 (18) | RTX 3060 12GB | orta 1080p | 42 | 41 → 32 | -2.4 → -23.8 |
| Halo: Campaign Evolved | Unreal Engine 5 | 0.784 (18) | RTX 3060 12GB | dusuk 1080p | 50 | 51 → 40 | +2.0 → -20.0 |
| Phantom Blade Zero | Unreal Engine 5 | 0.784 (18) | GTX 1060 6GB | dusuk 1080p | 39 | 42 → 33 | +7.7 → -15.4 |
| Battlefield 1 | Frostbite | 0.972 (7) | RTX 3060 Ti | ultra 1080p | 186 | 143 → 139 | -23.1 → -25.3 |
| Battlefield 1 | Frostbite | 0.972 (7) | RTX 3060 Ti | dusuk 1080p | 263 | 258 → 251 | -1.9 → -4.6 |
| Battlefield 6 | Frostbite | 0.972 (7) | RTX 2070 Super | dusuk 1080p | 214 | 72 → 70 | -66.4 → -67.3 |
| Battlefield 6 | Frostbite | 0.972 (7) | RTX 2070 Super | ultra 1080p | 138 | 40 → 39 | -71.0 → -71.7 |
| Bodycam | Unreal Engine 5 | 0.868 (18) | GTX 1650 | dusuk 1080p | 11 | 29 → 25 | +163.6 → +127.3 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1660 Super | yuksek 1080p | 90 | 149 → 162 | +65.6 → +80.0 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1660 Super | dusuk 1080p | 181 | 223 → 224 | +23.2 → +23.8 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RX 9070 XT | yuksek 1080p | 143 | 464 → 464 | +224.5 → +224.5 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 3060 Ti | ultra 1080p | 113 | 68 → 81 | -39.8 → -28.3 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RTX 3060 Ti | orta 1080p | 281 | 333 → 333 | +18.5 → +18.5 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RTX 3060 Ti | ultra 1080p | 50 | 233 → 254 | +366.0 → +408.0 |
| Battlefield 6 | Frostbite | 0.972 (7) | GTX 1660 Super | ultra 1080p | 89 | 22 → 22 | -75.3 → -75.3 |
| Ghostwire: Tokyo | Unreal Engine 4 | 1.051 (18) | RX 550 4GB | dusuk 1080p | 44 | 17 → 18 | -61.4 → -59.1 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RX 580 8GB | yuksek 1080p | 77 | 119 → 129 | +54.5 → +67.5 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RX 580 8GB | dusuk 1080p | 125 | 178 → 186 | +42.4 → +48.8 |
| Battlefield 6 | Frostbite | 0.972 (7) | GTX 1630 | dusuk 1080p | 29 | 17 → 17 | -41.4 → -41.4 |
| Subnautica 2 | Unreal Engine 5 | 0.868 (18) | RTX 3050 Laptop 4GB | dusuk 1080p | 22 | 45 → 39 | +104.5 → +77.3 |
| Halo: Campaign Evolved | Unreal Engine 5 | 0.784 (18) | RTX 5090 | ultra 1080p | 150 | 109 → 85 | -27.3 → -43.3 |
| Need for Speed Heat | Frostbite | 1.09 (7) | RTX 3050 8GB | yuksek 1080p | 83 | 82 → 89 | -1.2 → +7.2 |
| Palworld | Unreal Engine 5 | 0.784 (18) | GTX 1060 6GB | ultra 1080p | 36 | 20 → 15 | -44.4 → -58.3 |
| Palworld | Unreal Engine 5 | 0.784 (18) | GTX 1060 6GB | yuksek 1080p | 36 | 26 → 20 | -27.8 → -44.4 |
| Palworld | Unreal Engine 5 | 0.784 (18) | GTX 1060 6GB | orta 1080p | 61 | 32 → 25 | -47.5 → -59.0 |
| Palworld | Unreal Engine 5 | 0.784 (18) | GTX 1060 6GB | dusuk 1080p | 77 | 41 → 32 | -46.8 → -58.4 |
| Nightingale | Unreal Engine 5 | 0.868 (18) | RTX 4060 | orta 1080p | 61 | 90 → 78 | +47.5 → +27.9 |
| Nightingale | Unreal Engine 5 | 0.868 (18) | RTX 4060 | dusuk 1080p | 69 | 112 → 97 | +62.3 → +40.6 |
| Nightingale | Unreal Engine 5 | 0.868 (18) | RTX 4060 | yuksek 1080p | 57 | 75 → 65 | +31.6 → +14.0 |
| ARK: Survival Ascended | Unreal Engine 5 | 0.868 (18) | GTX 1660 Super | dusuk 1080p | 45 | 37 → 32 | -17.8 → -28.9 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | GTX 1080 Ti | yuksek 1080p | 131 | 71 → 84 | -45.8 → -35.9 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | GTX 1080 Ti | dusuk 1080p | 160 | 106 → 127 | -33.8 → -20.6 |
| ARK: Survival Ascended | Unreal Engine 5 | 0.868 (18) | RTX 4080 | ultra 1080p | 44 | 81 → 70 | +84.1 → +59.1 |
| ARK: Survival Ascended | Unreal Engine 5 | 0.868 (18) | RTX 4080 | yuksek 1080p | 61 | 98 → 85 | +60.7 → +39.3 |
| ARK: Survival Ascended | Unreal Engine 5 | 0.868 (18) | RTX 4080 | dusuk 1080p | 92 | 147 → 127 | +59.8 → +38.0 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RTX 2060 6GB | dusuk 1080p | 257 | 260 → 283 | +1.2 → +10.1 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RTX 2060 6GB | orta 1080p | 178 | 208 → 226 | +16.9 → +27.0 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1650 Super | yuksek 1080p | 93 | 119 → 129 | +28.0 → +38.7 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RTX 3060 12GB | dusuk 1080p | 242 | 333 → 362 | +37.6 → +49.6 |
| S.T.A.L.K.E.R. 2: Heart of C | Unreal Engine 5 | 0.868 (18) | GTX 1650 | dusuk 1080p | 40 | 35 → 30 | -12.5 → -25.0 |
| Battlefield 6 | Frostbite | 0.972 (7) | RX 5700 XT | ultra 1080p | 150 | 39 → 38 | -74.0 → -74.7 |
| S.T.A.L.K.E.R. 2: Heart of C | Unreal Engine 5 | 0.868 (18) | RTX 3060 12GB | yuksek 1080p | 44 | 57 → 49 | +29.5 → +11.4 |
| S.T.A.L.K.E.R. 2: Heart of C | Unreal Engine 5 | 0.868 (18) | RTX 3060 12GB | orta 1080p | 47 | 68 → 59 | +44.7 → +25.5 |
| Rust | Unity | 1.26 (8) | RTX 3050 8GB | ultra 1080p | 61 | 40 → 50 | -34.4 → -18.0 |
| Rust | Unity | 1.26 (8) | RTX 3050 8GB | dusuk 1080p | 90 | 72 → 91 | -20.0 → +1.1 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1650 | yuksek 1080p | 47 | 91 → 99 | +93.6 → +110.6 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1650 | orta 1080p | 86 | 109 → 118 | +26.7 → +37.2 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1650 | dusuk 1080p | 137 | 136 → 148 | -0.7 → +8.0 |
| S.T.A.L.K.E.R. 2: Heart of C | Unreal Engine 5 | 0.868 (18) | RX 6600 | dusuk 1080p | 41 | 79 → 69 | +92.7 → +68.3 |
| S.T.A.L.K.E.R. 2: Heart of C | Unreal Engine 5 | 0.868 (18) | RX 6600 | orta 1080p | 41 | 63 → 55 | +53.7 → +34.1 |
| S.T.A.L.K.E.R. 2: Heart of C | Unreal Engine 5 | 0.868 (18) | RX 9070 XT | ultra 1080p | 102 | 127 → 110 | +24.5 → +7.8 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RTX 5070 | yuksek 1080p | 163 | 461 → 464 | +182.8 → +184.7 |
| NARAKA: BLADEPOINT | Unity | 1.315 (8) | RTX 3050 Laptop 4GB | dusuk 1080p | 115 | 111 → 111 | -3.5 → -3.5 |
| NARAKA: BLADEPOINT | Unity | 1.315 (8) | RTX 3050 Laptop 4GB | orta 1080p | 71 | 110 → 111 | +54.9 → +56.3 |
| NARAKA: BLADEPOINT | Unity | 1.315 (8) | RTX 3050 Laptop 4GB | yuksek 1080p | 74 | 87 → 106 | +17.6 → +43.2 |
| Black Myth: Wukong | Unreal Engine 5 | 0.868 (18) | RTX 3060 12GB | orta 1080p | 52 | 79 → 69 | +51.9 → +32.7 |
| Need for Speed Heat | Frostbite | 1.09 (7) | RX 5700 XT | ultra 1080p | 117 | 95 → 104 | -18.8 → -11.1 |
| Need for Speed Heat | Frostbite | 1.09 (7) | RX 5700 XT | dusuk 1080p | 127 | 172 → 188 | +35.4 → +48.0 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 2080 Ti | yuksek 1080p | 160 | 91 → 108 | -43.1 → -32.5 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 2080 Ti | dusuk 1080p | 192 | 136 → 162 | -29.2 → -15.6 |
| S.T.A.L.K.E.R. 2: Heart of C | Unreal Engine 5 | 0.868 (18) | RTX 5070 | yuksek 1080p | 112 | 118 → 102 | +5.4 → -8.9 |
| BattleBit Remastered | Unity | 1.302 (8) | GT 1030 | dusuk 1080p | 120 | 77 → 89 | -35.8 → -25.8 |
| Black Myth: Wukong | Unreal Engine 5 | 0.868 (18) | GTX 1050 Ti | dusuk 1080p | 21 | 35 → 30 | +66.7 → +42.9 |
| VALORANT | Unreal Engine 4 | 1.087 (18) | RTX 3050 Laptop 4GB | dusuk 1080p | 217 | 279 → 279 | +28.6 → +28.6 |
| Need for Speed Heat | Frostbite | 1.09 (7) | RX 5700 | ultra 1080p | 93 | 85 → 92 | -8.6 → -1.1 |
| Need for Speed Heat | Frostbite | 1.09 (7) | RX 5700 | dusuk 1080p | 136 | 153 → 167 | +12.5 → +22.8 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 2060 6GB | dusuk 1080p | 174 | 76 → 91 | -56.3 → -47.7 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 2060 6GB | yuksek 1080p | 115 | 48 → 57 | -58.3 → -50.4 |
| Battlefield 1 | Frostbite | 0.972 (7) | RX 5700 XT | ultra 1080p | 200 | 118 → 114 | -41.0 → -43.0 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RX 590 | dusuk 1080p | 120 | 57 → 68 | -52.5 → -43.3 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RX 590 | yuksek 1080p | 90 | 38 → 45 | -57.8 → -50.0 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | GTX 1660 Super | dusuk 1080p | 111 | 65 → 78 | -41.4 → -29.7 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | GTX 1660 Super | yuksek 1080p | 86 | 41 → 49 | -52.3 → -43.0 |
| Black Myth: Wukong | Unreal Engine 5 | 0.868 (18) | RTX 3050 8GB | orta 1080p | 47 | 59 → 51 | +25.5 → +8.5 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RTX 3050 8GB | ultra 1080p | 79 | 137 → 149 | +73.4 → +88.6 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RTX 3050 8GB | yuksek 1080p | 117 | 165 → 180 | +41.0 → +53.8 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RTX 3050 8GB | orta 1080p | 182 | 198 → 215 | +8.8 → +18.1 |
| Battlefield 6 | Frostbite | 0.972 (7) | RTX 2060 Super | dusuk 1080p | 161 | 59 → 58 | -63.4 → -64.0 |
| Battlefield 6 | Frostbite | 0.972 (7) | RTX 2060 Super | ultra 1080p | 128 | 33 → 32 | -74.2 → -75.0 |
| Hollow Knight: Silksong | Unity | 1.26 (8) | GTX 750 Ti 4GB | ultra 1080p | 319 | 38 → 48 | -88.1 → -85.0 |
| Call of Duty: Black Ops Cold | IW engine | 1.244 (3) | RX 5700 XT | yuksek 1080p | 113 | 113 → 141 | +0.0 → +24.8 |
| Call of Duty: Black Ops Cold | IW engine | 1.244 (3) | RX 5700 XT | dusuk 1080p | 192 | 170 → 211 | -11.5 → +9.9 |
| Bodycam | Unreal Engine 5 | 0.868 (18) | RTX 3070 | yuksek 1080p | 58 | 68 → 59 | +17.2 → +1.7 |
| Marvel Rivals | Unreal Engine 5 | 0.784 (18) | GTX 980 Ti | dusuk 1080p | 69 | 65 → 51 | -5.8 → -26.1 |
| Battlefield 4 | Frostbite | 1.09 (7) | RTX 3060 Ti | ultra 1080p | 198 | 364 → 364 | +83.8 → +83.8 |
| Battlefield 4 | Frostbite | 1.09 (7) | RTX 3060 Ti | dusuk 1080p | 349 | 364 → 364 | +4.3 → +4.3 |
| Call of Duty: Modern Warfare | IW engine | 1.194 (3) | GTX 970 | dusuk 1080p | 55 | 47 → 57 | -14.5 → +3.6 |
| VALORANT | Unreal Engine 4 | 1.087 (18) | RTX 3080 Ti | yuksek 1080p | 490 | 404 → 404 | -17.6 → -17.6 |
| VALORANT | Unreal Engine 4 | 1.087 (18) | RTX 3080 Ti | dusuk 1080p | 552 | 404 → 404 | -26.8 → -26.8 |
| Battlefield 6 | Frostbite | 0.972 (7) | RTX 2060 6GB | dusuk 1080p | 178 | 53 → 52 | -70.2 → -70.8 |
| Battlefield 6 | Frostbite | 0.972 (7) | RTX 2060 6GB | ultra 1080p | 101 | 26 → 25 | -74.3 → -75.2 |
| Clair Obscur: Expedition 33 | Unreal Engine 5 | 0.784 (18) | RTX 3050 Laptop 4GB | dusuk 1080p | 41 | 41 → 32 | +0.0 → -22.0 |
| Clair Obscur: Expedition 33 | Unreal Engine 5 | 0.784 (18) | RTX 3050 Laptop 4GB | orta 1080p | 28 | 30 → 24 | +7.1 → -14.3 |
| ARK: Survival Evolved | Unreal Engine 4 | 1.087 (18) | GTX 1080 Ti | ultra 1080p | 68 | 103 → 112 | +51.5 → +64.7 |
| Battlefield 6 | Frostbite | 0.972 (7) | RX 6700 XT | yuksek 1080p | 90 | 58 → 57 | -35.6 → -36.7 |
| Battlefield 6 | Frostbite | 0.972 (7) | RX 6700 XT | dusuk 1080p | 142 | 87 → 85 | -38.7 → -40.1 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RX 5700 XT | yuksek 1080p | 116 | 68 → 81 | -41.4 → -30.2 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RX 5700 XT | dusuk 1080p | 162 | 102 → 121 | -37.0 → -25.3 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RTX 2080 Super | dusuk 1080p | 300 | 226 → 226 | -24.7 → -24.7 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RTX 2080 Super | ultra 1080p | 175 | 220 → 226 | +25.7 → +29.1 |
| S.T.A.L.K.E.R. 2: Heart of C | Unreal Engine 5 | 0.868 (18) | RTX 3060 Ti | yuksek 1080p | 58 | 72 → 62 | +24.1 → +6.9 |
| Manor Lords | Unreal Engine 4 | 1.087 (18) | RTX 4080 Super | ultra 1080p | 183 | 270 → 294 | +47.5 → +60.7 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1660 Ti | yuksek 1080p | 108 | 153 → 166 | +41.7 → +53.7 |
| Battlefield 6 | Frostbite | 0.972 (7) | RX 5700 XT | yuksek 1080p | 103 | 47 → 46 | -54.4 → -55.3 |
| Battlefield 6 | Frostbite | 0.972 (7) | RX 5700 XT | dusuk 1080p | 133 | 71 → 69 | -46.6 → -48.1 |
| Valheim | Unity | 1.315 (8) | GTX 1650 Super | ultra 1080p | 44 | 43 → 56 | -2.3 → +27.3 |
| Valheim | Unity | 1.315 (8) | GTX 1650 Super | orta 1080p | 79 | 70 → 92 | -11.4 → +16.5 |
| Valheim | Unity | 1.315 (8) | GTX 1650 Super | dusuk 1080p | 144 | 88 → 115 | -38.9 → -20.1 |
| Battlefield 6 | Frostbite | 0.972 (7) | RTX 3060 12GB | yuksek 1080p | 71 | 45 → 44 | -36.6 → -38.0 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RTX 2070 Super | dusuk 1080p | 269 | 188 → 188 | -30.1 → -30.1 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RTX 2070 Super | ultra 1080p | 147 | 188 → 188 | +27.9 → +27.9 |
| Battlefield 4 | Frostbite | 1.09 (7) | GTX 1050 Ti | ultra 1080p | 68 | 171 → 187 | +151.5 → +175.0 |
| Battlefield 4 | Frostbite | 1.09 (7) | GTX 1050 Ti | orta 1080p | 139 | 248 → 270 | +78.4 → +94.2 |
| Battlefield 4 | Frostbite | 1.09 (7) | GTX 1050 Ti | yuksek 1080p | 113 | 206 → 225 | +82.3 → +99.1 |
| Battlefield 6 | Frostbite | 0.972 (7) | RTX 3060 Ti | yuksek 1080p | 55 | 57 → 56 | +3.6 → +1.8 |
| Battlefield 6 | Frostbite | 0.972 (7) | RTX 3060 Ti | dusuk 1080p | 150 | 86 → 84 | -42.7 → -44.0 |
| Marvel Rivals | Unreal Engine 5 | 0.784 (18) | RX 580 8GB | dusuk 1080p | 57 | 53 → 42 | -7.0 → -26.3 |
| Stray | Unreal Engine 4 | 1.087 (18) | RTX 3050 8GB | yuksek 1080p | 84 | 137 → 149 | +63.1 → +77.4 |
| S.T.A.L.K.E.R. 2: Heart of C | Unreal Engine 5 | 0.868 (18) | RTX 3070 Laptop | dusuk 1080p | 54 | 90 → 84 | +66.7 → +55.6 |
| S.T.A.L.K.E.R. 2: Heart of C | Unreal Engine 5 | 0.868 (18) | RTX 3070 Laptop | orta 1080p | 50 | 77 → 67 | +54.0 → +34.0 |
| S.T.A.L.K.E.R. 2: Heart of C | Unreal Engine 5 | 0.868 (18) | RTX 3070 Laptop | yuksek 1080p | 44 | 64 → 56 | +45.5 → +27.3 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RX 6900 XT | ultra 1080p | 248 | 245 → 245 | -1.2 → -1.2 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RX 6900 XT | dusuk 1080p | 427 | 245 → 245 | -42.6 → -42.6 |
| Valheim | Unity | 1.315 (8) | GTX 1050 Ti | yuksek 1080p | 44 | 36 → 47 | -18.2 → +6.8 |
| Valheim | Unity | 1.315 (8) | GTX 1050 Ti | orta 1080p | 58 | 46 → 60 | -20.7 → +3.4 |
| Valheim | Unity | 1.315 (8) | GTX 1050 Ti | dusuk 1080p | 90 | 57 → 75 | -36.7 → -16.7 |
| Battlefield 6 | Frostbite | 0.972 (7) | GTX 1660 Ti | dusuk 1080p | 72 | 47 → 45 | -34.7 → -37.5 |
| Battlefield 6 | Frostbite | 0.972 (7) | GTX 1660 Ti | orta 1080p | 47 | 37 → 36 | -21.3 → -23.4 |
| The Blood of Dawnwalker | Unreal Engine 5 | 0.868 (18) | RTX 4060 | orta 1080p | 58 | 83 → 72 | +43.1 → +24.1 |
| The Blood of Dawnwalker | Unreal Engine 5 | 0.868 (18) | RTX 4060 | dusuk 1080p | 60 | 103 → 90 | +71.7 → +50.0 |
| Hollow Knight: Silksong | Unity | 1.26 (8) | GT 710 | dusuk 1080p | 66 | 14 → 17 | -78.8 → -74.2 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | GTX 1660 Ti | dusuk 1080p | 127 | 67 → 80 | -47.2 → -37.0 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | GTX 1660 Ti | yuksek 1080p | 92 | 42 → 51 | -54.3 → -44.6 |
| Battlefield 6 | Frostbite | 0.972 (7) | RX 580 8GB | dusuk 1080p | 56 | 36 → 35 | -35.7 → -37.5 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 3080 Ti | ultra 1080p | 150 | 112 → 133 | -25.3 → -11.3 |
| Need for Speed Heat | Frostbite | 1.09 (7) | GTX 1650 Super | dusuk 1080p | 104 | 49 → 53 | -52.9 → -49.0 |
| Need for Speed Heat | Frostbite | 1.09 (7) | GTX 1650 Super | ultra 1080p | 64 | 24 → 26 | -62.5 → -59.4 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 2080 | yuksek 1080p | 140 | 74 → 88 | -47.1 → -37.1 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 2080 | dusuk 1080p | 166 | 110 → 132 | -33.7 → -20.5 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 2060 6GB | ultra 1080p | 108 | 37 → 44 | -65.6 → -59.1 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | GTX 1660 | dusuk 1080p | 136 | 60 → 71 | -55.9 → -47.8 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | GTX 1660 | yuksek 1080p | 98 | 38 → 45 | -61.2 → -54.1 |
| Need for Speed Heat | Frostbite | 1.09 (7) | GTX 1660 Ti | dusuk 1080p | 107 | 113 → 124 | +5.6 → +15.9 |
| Need for Speed Heat | Frostbite | 1.09 (7) | GTX 1660 Ti | ultra 1080p | 59 | 63 → 68 | +6.8 → +15.3 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | GTX 1650 Super | dusuk 1080p | 115 | 52 → 62 | -54.8 → -46.1 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | GTX 1650 Super | yuksek 1080p | 71 | 33 → 39 | -53.5 → -45.1 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RTX 3060 Ti | yuksek 1080p | 188 | 281 → 306 | +49.5 → +62.8 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RTX 3060 Ti | dusuk 1080p | 412 | 422 → 424 | +2.4 → +2.9 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RTX 3070 | yuksek 1080p | 95 | 312 → 312 | +228.4 → +228.4 |
| S.T.A.L.K.E.R. 2: Heart of C | Unreal Engine 5 | 0.868 (18) | RX 6700 XT | yuksek 1080p | 50 | 73 → 63 | +46.0 → +26.0 |
| S.T.A.L.K.E.R. 2: Heart of C | Unreal Engine 5 | 0.868 (18) | RX 6700 XT | orta 1080p | 64 | 88 → 76 | +37.5 → +18.8 |
| Battlefield 6 | Frostbite | 0.972 (7) | RTX 3080 Ti | yuksek 1080p | 143 | 94 → 91 | -34.3 → -36.4 |
| Battlefield 6 | Frostbite | 0.972 (7) | RTX 3080 Ti | dusuk 1080p | 203 | 141 → 137 | -30.5 → -32.5 |
| Battlefield 6 | Frostbite | 0.972 (7) | GTX 1070 | dusuk 1080p | 58 | 49 → 48 | -15.5 → -17.2 |
| Halo: Campaign Evolved | Unreal Engine 5 | 0.784 (18) | RX 9070 XT | ultra 1080p | 109 | 76 → 59 | -30.3 → -45.9 |
| Halo: Campaign Evolved | Unreal Engine 5 | 0.784 (18) | RX 9070 XT | dusuk 1080p | 160 | 137 → 107 | -14.4 → -33.1 |
| Call of Duty: Modern Warfare | IW engine | 1.244 (3) | GTX 1660 Super | yuksek 1080p | 90 | 73 → 91 | -18.9 → +1.1 |
| Call of Duty: Modern Warfare | IW engine | 1.244 (3) | GTX 1660 Super | orta 1080p | 121 | 88 → 109 | -27.3 → -9.9 |
| Call of Duty: Modern Warfare | IW engine | 1.244 (3) | GTX 1660 Super | dusuk 1080p | 131 | 110 → 137 | -16.0 → +4.6 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RX 5500 XT 8GB | ultra 1080p | 90 | 108 → 117 | +20.0 → +30.0 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RX 5500 XT 8GB | dusuk 1080p | 321 | 194 → 211 | -39.6 → -34.3 |
| Arena Breakout: Infinite | Unreal Engine 4 | 1.087 (18) | RTX 4090 | yuksek 1080p | 239 | 205 → 205 | -14.2 → -14.2 |
| Ghostwire: Tokyo | Unreal Engine 4 | 1.051 (18) | GTX 1060 6GB | dusuk 1080p | 73 | 54 → 57 | -26.0 → -21.9 |
| S.T.A.L.K.E.R. 2: Heart of C | Unreal Engine 5 | 0.868 (18) | RTX 2060 6GB | dusuk 1080p | 42 | 67 → 58 | +59.5 → +38.1 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1050 Ti | yuksek 1080p | 43 | 77 → 84 | +79.1 → +95.3 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1050 Ti | ultra 1080p | 39 | 64 → 70 | +64.1 → +79.5 |
| Bodycam | Unreal Engine 5 | 0.868 (18) | RX 580 8GB | dusuk 1080p | 27 | 38 → 33 | +40.7 → +22.2 |
| S.T.A.L.K.E.R. 2: Heart of C | Unreal Engine 5 | 0.868 (18) | RTX 3070 | yuksek 1080p | 65 | 82 → 71 | +26.2 → +9.2 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | GTX 1050 Ti | dusuk 1080p | 49 | 34 → 40 | -30.6 → -18.4 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1660 Super | dusuk 1080p | 202 | 188 → 188 | -6.9 → -6.9 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1660 Super | ultra 1080p | 90 | 123 → 134 | +36.7 → +48.9 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 3070 | yuksek 1080p | 162 | 93 → 112 | -42.6 → -30.9 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 3070 | dusuk 1080p | 193 | 140 → 167 | -27.5 → -13.5 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1660 | ultra 1080p | 92 | 113 → 123 | +22.8 → +33.7 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RX 570 8GB | dusuk 1080p | 110 | 41 → 49 | -62.9 → -55.7 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RX 570 8GB | yuksek 1080p | 70 | 27 → 33 | -61.4 → -52.9 |
| Battlefield 6 | Frostbite | 0.972 (7) | GTX 1060 6GB | dusuk 1080p | 58 | 36 → 35 | -37.9 → -39.7 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | GTX 1050 Ti | yuksek 1080p | 45 | 21 → 26 | -53.3 → -42.2 |
| S.T.A.L.K.E.R. 2: Heart of C | Unreal Engine 5 | 0.868 (18) | RX 580 8GB | dusuk 1080p | 22 | 46 → 40 | +109.1 → +81.8 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 3090 | yuksek 1080p | 200 | 137 → 164 | -31.5 → -18.0 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 3090 | dusuk 1080p | 284 | 206 → 209 | -27.5 → -26.4 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RX 5700 XT | ultra 1080p | 169 | 193 → 209 | +14.2 → +23.7 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RX 5700 XT | dusuk 1080p | 267 | 250 → 250 | -6.4 → -6.4 |
| ARK: Survival Evolved | Unreal Engine 4 | 1.087 (18) | RTX 3080 Ti | ultra 1080p | 115 | 197 → 214 | +71.3 → +86.1 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | GTX 1650 | yuksek 1080p | 60 | 14 → 17 | -76.7 → -71.7 |
| Call of Duty: Modern Warfare | IW engine | 1.244 (3) | RTX 3070 | yuksek 1080p | 207 | 158 → 196 | -23.7 → -5.3 |
| Call of Duty: Modern Warfare | IW engine | 1.244 (3) | RTX 3070 | dusuk 1080p | 259 | 237 → 294 | -8.5 → +13.5 |
| Halo: Campaign Evolved | Unreal Engine 5 | 0.784 (18) | RTX 5070 Ti | ultra 1080p | 95 | 73 → 57 | -23.2 → -40.0 |
| Halo: Campaign Evolved | Unreal Engine 5 | 0.784 (18) | RTX 5070 Ti | yuksek 1080p | 112 | 88 → 69 | -21.4 → -38.4 |
| Call of Duty: Modern Warfare | IW engine | 1.194 (3) | RTX 4060 | ultra 1080p | 84 | 62 → 75 | -26.2 → -10.7 |
| Stellar Blade | Unreal Engine 4 | 1.051 (18) | RTX 3050 Laptop 4GB | dusuk 1080p | 69 | 57 → 60 | -17.4 → -13.0 |
| Stellar Blade | Unreal Engine 4 | 1.051 (18) | RTX 3050 Laptop 4GB | orta 1080p | 64 | 43 → 45 | -32.8 → -29.7 |
| Battlefield 6 | Frostbite | 0.972 (7) | GTX 960 4GB | dusuk 1080p | 30 | 26 → 25 | -13.3 → -16.7 |
| Chivalry 2 | Unreal Engine 4 | 1.051 (18) | RTX 3050 Laptop 4GB | dusuk 1080p | 129 | 110 → 116 | -14.7 → -10.1 |
| Chivalry 2 | Unreal Engine 4 | 1.051 (18) | RTX 3050 Laptop 4GB | orta 1080p | 111 | 88 → 93 | -20.7 → -16.2 |
| Chivalry 2 | Unreal Engine 4 | 1.051 (18) | RTX 3050 Laptop 4GB | yuksek 1080p | 89 | 70 → 74 | -21.3 → -16.9 |
| Battlefield 6 | Frostbite | 0.972 (7) | RX 6600 | orta 1080p | 92 | 50 → 49 | -45.7 → -46.7 |
| Battlefield 6 | Frostbite | 0.972 (7) | RX 6600 | dusuk 1080p | 116 | 63 → 61 | -45.7 → -47.4 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | GTX 1080 Ti | ultra 1080p | 89 | 59 → 70 | -33.7 → -21.3 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 3080 12GB | dusuk 1080p | 294 | 191 → 209 | -35.0 → -28.9 |
| Battlefield 6 | Frostbite | 0.972 (7) | RTX 2080 Ti | dusuk 1080p | 208 | 95 → 92 | -54.3 → -55.8 |
| Battlefield 6 | Frostbite | 0.972 (7) | RTX 2080 Ti | ultra 1080p | 159 | 53 → 51 | -66.7 → -67.9 |
| Marvel Rivals | Unreal Engine 5 | 0.784 (18) | RTX 4060 | yuksek 1080p | 64 | 77 → 60 | +20.3 → -6.2 |
| Stellar Blade | Unreal Engine 4 | 1.051 (18) | RTX 3050 Laptop 4GB | dusuk 1080p | 65 | 57 → 60 | -12.3 → -7.7 |
| S.T.A.L.K.E.R. 2: Heart of C | Unreal Engine 5 | 0.868 (18) | GTX 1080 Ti | dusuk 1080p | 54 | 93 → 81 | +70.6 → +48.6 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | GTX 1080 | yuksek 1080p | 106 | 55 → 66 | -48.1 → -37.7 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | GTX 1080 | dusuk 1080p | 130 | 83 → 99 | -36.2 → -23.8 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1060 6GB | yuksek 1080p | 105 | 119 → 129 | +13.3 → +22.9 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1060 6GB | ultra 1080p | 53 | 99 → 107 | +86.8 → +101.9 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1060 6GB | orta 1080p | 131 | 143 → 155 | +9.2 → +18.3 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1060 6GB | dusuk 1080p | 176 | 178 → 186 | +1.1 → +5.7 |
| S.T.A.L.K.E.R. 2: Heart of C | Unreal Engine 5 | 0.868 (18) | RTX 3050 8GB | orta 1080p | 38 | 51 → 44 | +34.2 → +15.8 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RX 5700 | yuksek 1080p | 129 | 60 → 72 | -53.5 → -44.2 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RX 5700 | dusuk 1080p | 159 | 90 → 108 | -43.4 → -32.1 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RTX 3080 12GB | dusuk 1080p | 697 | 269 → 269 | -61.4 → -61.4 |
| Battlefield 1 | Frostbite | 0.972 (7) | GTX 1050 Ti | dusuk 1080p | 141 | 71 → 69 | -49.6 → -51.1 |
| Battlefield 1 | Frostbite | 0.972 (7) | GTX 1050 Ti | orta 1080p | 88 | 57 → 55 | -35.2 → -37.5 |
| Battlefield 1 | Frostbite | 0.972 (7) | GTX 1050 Ti | yuksek 1080p | 66 | 47 → 46 | -28.8 → -30.3 |
| Black Myth: Wukong | Unreal Engine 5 | 0.868 (18) | RX 580 8GB | dusuk 1080p | 31 | 53 → 46 | +71.0 → +48.4 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 3080 12GB | yuksek 1080p | 176 | 128 → 152 | -27.3 → -13.6 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RX 5500 XT 8GB | dusuk 1080p | 105 | 57 → 68 | -45.7 → -35.2 |
| Gray Zone Warfare | Unreal Engine 5 | 0.784 (18) | RX 6600 | dusuk 1080p | 36 | 48 → 38 | +33.3 → +5.6 |
| Black Myth: Wukong | Unreal Engine 5 | 0.868 (18) | GTX 1650 | dusuk 1080p | 31 | 41 → 35 | +32.3 → +12.9 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | GTX 1070 | yuksek 1080p | 90 | 47 → 56 | -47.8 → -37.8 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | GTX 1070 | dusuk 1080p | 140 | 71 → 84 | -49.3 → -40.0 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 2080 Super | dusuk 1080p | 172 | 116 → 139 | -32.6 → -19.2 |
| Rust | Unity | 1.26 (8) | RTX 4070 | ultra 1080p | 149 | 93 → 118 | -37.6 → -20.8 |
| Rust | Unity | 1.26 (8) | RTX 4070 | yuksek 1080p | 170 | 112 → 142 | -34.1 → -16.5 |
| BattleBit Remastered | Unity | 1.302 (8) | GTX 750 Ti 4GB | orta 1080p | 118 | 89 → 89 | -24.6 → -24.6 |
| S.T.A.L.K.E.R. 2: Heart of C | Unreal Engine 5 | 0.868 (18) | RTX 5080 | ultra 1080p | 113 | 138 → 120 | +22.1 → +6.2 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1660 Super | yuksek 1080p | 142 | 149 → 162 | +4.9 → +14.1 |
| Black Myth: Wukong | Unreal Engine 5 | 0.868 (18) | RX 6600 | orta 1080p | 57 | 74 → 64 | +29.8 → +12.3 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | GTX 1060 6GB | dusuk 1080p | 91 | 52 → 62 | -42.9 → -31.9 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | GTX 1060 6GB | yuksek 1080p | 72 | 33 → 39 | -54.2 → -45.8 |
| ARK: Survival Evolved | Unreal Engine 4 | 1.087 (18) | RX 6600 XT | yuksek 1080p | 83 | 119 → 130 | +43.4 → +56.6 |
| ARK: Survival Evolved | Unreal Engine 4 | 1.087 (18) | RTX 3060 Ti | ultra 1080p | 70 | 120 → 130 | +71.4 → +85.7 |
| ARK: Survival Evolved | Unreal Engine 4 | 1.087 (18) | RTX 3060 Ti | yuksek 1080p | 125 | 145 → 157 | +16.0 → +25.6 |
| Battlefield 6 | Frostbite | 0.972 (7) | GTX 1080 Ti | dusuk 1080p | 107 | 74 → 72 | -30.8 → -32.7 |
| 7 Days to Die | Unity | 1.315 (8) | RTX 4060 | ultra 1080p | 83 | 147 → 193 | +77.1 → +132.5 |
| Battlefield 1 | Frostbite | 0.972 (7) | RTX 3080 12GB | ultra 1080p | 231 | 222 → 215 | -3.9 → -6.9 |
| Battlefield 1 | Frostbite | 0.972 (7) | RTX 3080 12GB | dusuk 1080p | 255 | 342 → 342 | +34.1 → +34.1 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RTX 2080 Ti | orta 1080p | 311 | 226 → 226 | -27.3 → -27.3 |
| Gray Zone Warfare | Unreal Engine 5 | 0.784 (18) | RTX 3060 12GB | ultra 1080p | 41 | 29 → 23 | -29.3 → -43.9 |
| Gray Zone Warfare | Unreal Engine 5 | 0.784 (18) | RTX 3060 12GB | yuksek 1080p | 45 | 35 → 27 | -22.2 → -40.0 |
| Gray Zone Warfare | Unreal Engine 5 | 0.784 (18) | RTX 3060 12GB | orta 1080p | 47 | 42 → 33 | -10.6 → -29.8 |
| Gray Zone Warfare | Unreal Engine 5 | 0.784 (18) | RTX 3060 12GB | dusuk 1080p | 50 | 52 → 41 | +4.0 → -18.0 |
| Battlefield 3 | Frostbite | 1.09 (7) | GTX 690 | ultra 1080p | 139 | 176 → 192 | +26.6 → +38.1 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RX 6600 | yuksek 1080p | 130 | 206 → 224 | +58.5 → +72.3 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RX 6600 | orta 1080p | 170 | 247 → 269 | +45.3 → +58.2 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1650 Super | dusuk 1080p | 248 | 155 → 155 | -37.5 → -37.5 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1650 Super | ultra 1080p | 80 | 99 → 107 | +23.8 → +33.8 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RX 5600 XT | dusuk 1080p | 243 | 188 → 188 | -22.6 → -22.6 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | RX 5600 XT | ultra 1080p | 117 | 154 → 168 | +31.6 → +43.6 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1050 Ti | orta 1080p | 62 | 93 → 101 | +50.0 → +62.9 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1050 Ti | yuksek 1080p | 16 | 77 → 84 | +381.2 → +425.0 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 2070 | yuksek 1080p | 103 | 62 → 74 | -39.8 → -28.2 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 2070 | dusuk 1080p | 156 | 93 → 111 | -40.4 → -28.8 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 2070 Super | yuksek 1080p | 130 | 68 → 82 | -47.7 → -36.9 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 2070 Super | dusuk 1080p | 169 | 102 → 122 | -39.6 → -27.8 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RX 5600 XT | yuksek 1080p | 114 | 52 → 62 | -54.4 → -45.6 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RX 5600 XT | dusuk 1080p | 129 | 81 → 97 | -37.2 → -24.8 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1660 Ti | ultra 1080p | 122 | 127 → 138 | +4.1 → +13.1 |
| Fortnite | Unreal Engine 4 | 1.087 (18) | GTX 1660 Ti | dusuk 1080p | 389 | 226 → 226 | -41.9 → -41.9 |
| Gray Zone Warfare | Unreal Engine 5 | 0.784 (18) | RTX 2060 6GB | dusuk 1080p | 32 | 41 → 32 | +28.1 → +0.0 |
| Battlefield 6 | Frostbite | 0.972 (7) | GTX 1660 Super | dusuk 1080p | 95 | 45 → 44 | -52.6 → -53.7 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 2060 Super | dusuk 1080p | 149 | 85 → 101 | -43.0 → -32.2 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 2060 Super | yuksek 1080p | 120 | 57 → 68 | -52.5 → -43.3 |
| Ghostwire: Tokyo | Unreal Engine 4 | 1.051 (18) | GTX 1050 Ti | dusuk 1080p | 40 | 35 → 37 | -12.5 → -7.5 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 3060 Ti | yuksek 1080p | 151 | 82 → 98 | -45.7 → -35.1 |
| Call of Duty: Warzone | IW engine | 1.194 (3) | RTX 3060 Ti | dusuk 1080p | 188 | 123 → 147 | -34.6 → -21.8 |
| Bodycam | Unreal Engine 5 | 0.868 (18) | RTX 5070 | yuksek 1080p | 110 | 97 → 84 | -11.8 → -23.6 |

Bütün veriyle motor medyanları (bilgi): Unreal Engine 4 1.08 (19 oyun), Unreal Engine 5 0.80 (19 oyun), Unity 1.27 (9 oyun), Frostbite 1.03 (8 oyun), IW engine 1.22 (4 oyun), Zouna 0.86 (3 oyun), RE Engine 1.17 (3 oyun), Creation Engine 1.00 (3 oyun), Dunia 1.05 (3 oyun), RAGE 0.60 (3 oyun)

### c) Çarpanlar: mevcut ve bütün veriyle öğrenilen

| Çarpan | Mevcut | Öğrenilen | Destekleyen video (aynı videoda karşılaştırma) |
|---|---|---|---|
| ayar dusuk | 1.5 | 1.3837 | 151 |
| ayar orta | 1.2 | 1.185 | 99 |
| ayar ultra | 0.83 | 0.7939 | 115 |
| coz 1440 | 0.71 | 0.738 | 1 |

Oyun bazında çapraz doğrulamada her katman:

- Minecraft: Java Edition + Shad dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Minecraft: Java Edition dışarıda: ayar dusuk = 1.4002, ayar orta = 1.1963, ayar ultra = 0.8176, coz 1440 = 0.738
- Fortnite dışarıda: ayar dusuk = 1.3463, ayar orta = 1.1527, ayar ultra = 0.7932, coz 1440 = 0.738
- VALORANT dışarıda: ayar dusuk = 1.3864, ayar orta = 1.1861, ayar ultra = 0.7947, coz 1440 = 0.738
- Counter-Strike 2 dışarıda: ayar dusuk = 1.386, ayar orta = 1.1859, ayar ultra = 0.7945, coz 1440 = 0.738
- Crysis dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Far Cry 3 dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- DayZ dışarıda: ayar dusuk = 1.3849, ayar orta = 1.1852, ayar ultra = 0.793, coz 1440 = 0.738
- Dying Light dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Thief dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- The Forest dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- 7 Days to Die dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Rust dışarıda: ayar dusuk = 1.3842, ayar orta = 1.1848, ayar ultra = 0.7924, coz 1440 = 0.738
- Rocket League dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- The Witcher 3: Wild Hunt — Rem dışarıda: ayar dusuk = 1.3831, ayar orta = 1.1858, ayar ultra = 0.7939, coz 1440 = 0.738
- Resident Evil dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- ARK: Survival Evolved dışarıda: ayar dusuk = 1.3847, ayar orta = 1.1842, ayar ultra = 0.7962, coz 1440 = 0.738
- Tom Clancy's Rainbow Six Siege dışarıda: ayar dusuk = 1.3891, ayar orta = 1.1855, ayar ultra = 0.7885, coz 1440 = 0.738
- Fallout 4 dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- DOOM dışarıda: ayar dusuk = 1.3856, ayar orta = 1.1853, ayar ultra = 0.7925, coz 1440 = 0.738
- Dead by Daylight dışarıda: ayar dusuk = 1.3836, ayar orta = 1.1849, ayar ultra = 0.7938, coz 1440 = 0.738
- Borderlands 3 dışarıda: ayar dusuk = 1.3842, ayar orta = 1.1824, ayar ultra = 0.7938, coz 1440 = 0.738
- Resident Evil 7 Biohazard dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Far Cry 5 dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- HELLDIVERS 2 dışarıda: ayar dusuk = 1.3827, ayar orta = 1.1843, ayar ultra = 0.7925, coz 1440 = 0.738
- PUBG: BATTLEGROUNDS dışarıda: ayar dusuk = 1.3865, ayar orta = 1.1854, ayar ultra = 0.7918, coz 1440 = 0.738
- The Crew 2 dışarıda: ayar dusuk = 1.3828, ayar orta = 1.1844, ayar ultra = 0.7927, coz 1440 = 0.738
- BattleBit Remastered dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Hell Let Loose dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- A Plague Tale: Innocence dışarıda: ayar dusuk = 1.3852, ayar orta = 1.1864, ayar ultra = 0.7919, coz 1440 = 0.738
- DOOM Eternal dışarıda: ayar dusuk = 1.3912, ayar orta = 1.1862, ayar ultra = 0.7882, coz 1440 = 0.738
- Valheim dışarıda: ayar dusuk = 1.3759, ayar orta = 1.1867, ayar ultra = 0.7946, coz 1440 = 0.738
- Dead Island 2 dışarıda: ayar dusuk = 1.3831, ayar orta = 1.1858, ayar ultra = 0.7939, coz 1440 = 0.738
- Hogwarts Legacy dışarıda: ayar dusuk = 1.3742, ayar orta = 1.1742, ayar ultra = 0.7917, coz 1440 = 0.738
- Hollow Knight: Silksong dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Mafia: Definitive Edition dışarıda: ayar dusuk = 1.3846, ayar orta = 1.1865, ayar ultra = 0.7943, coz 1440 = 0.738
- Baldur's Gate 3 dışarıda: ayar dusuk = 1.3854, ayar orta = 1.185, ayar ultra = 0.7928, coz 1440 = 0.738
- Marvel's Guardians of the Gala dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Cyberpunk 2077 dışarıda: ayar dusuk = 1.3773, ayar orta = 1.1867, ayar ultra = 0.7872, coz 1440 = 0.738
- Fall Guys dışarıda: ayar dusuk = 1.3894, ayar orta = 1.1905, ayar ultra = 0.7958, coz 1440 = 0.738
- Fallout 76 dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- STAR WARS Jedi: Fallen Order dışarıda: ayar dusuk = 1.3834, ayar orta = 1.1848, ayar ultra = 0.7935, coz 1440 = 0.738
- Apex Legends dışarıda: ayar dusuk = 1.3766, ayar orta = 1.1821, ayar ultra = 0.792, coz 1440 = 0.738
- Red Dead Redemption 2 dışarıda: ayar dusuk = 1.3779, ayar orta = 1.1841, ayar ultra = 0.7984, coz 1440 = 0.71
- A Plague Tale: Requiem dışarıda: ayar dusuk = 1.3846, ayar orta = 1.1838, ayar ultra = 0.794, coz 1440 = 0.738
- Resident Evil Village dışarıda: ayar dusuk = 1.3846, ayar orta = 1.1839, ayar ultra = 0.794, coz 1440 = 0.738
- NARAKA: BLADEPOINT dışarıda: ayar dusuk = 1.3851, ayar orta = 1.1883, ayar ultra = 0.7946, coz 1440 = 0.738
- Detroit: Become Human dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Need for Speed Heat dışarıda: ayar dusuk = 1.3875, ayar orta = 1.1856, ayar ultra = 0.7911, coz 1440 = 0.738
- STAR WARS Battlefront II dışarıda: ayar dusuk = 1.3823, ayar orta = 1.1868, ayar ultra = 0.7938, coz 1440 = 0.738
- Battlefield V dışarıda: ayar dusuk = 1.3873, ayar orta = 1.1858, ayar ultra = 0.7887, coz 1440 = 0.738
- Battlefield 3 dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Battlefield 1 dışarıda: ayar dusuk = 1.3799, ayar orta = 1.1845, ayar ultra = 0.7918, coz 1440 = 0.738
- Battlefield 4 dışarıda: ayar dusuk = 1.3846, ayar orta = 1.1835, ayar ultra = 0.7964, coz 1440 = 0.738
- Halo Infinite dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- ELDEN RING dışarıda: ayar dusuk = 1.3846, ayar orta = 1.1847, ayar ultra = 0.7897, coz 1440 = 0.738
- Days Gone dışarıda: ayar dusuk = 1.3849, ayar orta = 1.1872, ayar ultra = 0.7934, coz 1440 = 0.738
- Need for Speed dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- REMNANT II dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Borderlands 4 dışarıda: ayar dusuk = 1.3833, ayar orta = 1.1855, ayar ultra = 0.7939, coz 1440 = 0.738
- Sons Of The Forest dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Stray dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Manor Lords dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- The Outer Worlds 2 dışarıda: ayar dusuk = 1.3803, ayar orta = 1.1894, ayar ultra = 0.7936, coz 1440 = 0.738
- Ghostwire: Tokyo dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Battlefield 2042 dışarıda: ayar dusuk = 1.3839, ayar orta = 1.1837, ayar ultra = 0.7958, coz 1440 = 0.738
- Forza Horizon 5 dışarıda: ayar dusuk = 1.3933, ayar orta = 1.1948, ayar ultra = 0.8163, coz 1440 = 0.738
- God of War dışarıda: ayar dusuk = 1.3825, ayar orta = 1.1845, ayar ultra = 0.7936, coz 1440 = 0.738
- Palworld dışarıda: ayar dusuk = 1.3794, ayar orta = 1.1819, ayar ultra = 0.7919, coz 1440 = 0.738
- SILENT HILL: Townfall dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- S.T.A.L.K.E.R. 2: Heart of Cho dışarıda: ayar dusuk = 1.385, ayar orta = 1.1846, ayar ultra = 0.7942, coz 1440 = 0.738
- Starfield dışarıda: ayar dusuk = 1.3872, ayar orta = 1.1887, ayar ultra = 0.7938, coz 1440 = 0.738
- Kingdom Come: Deliverance II dışarıda: ayar dusuk = 1.3776, ayar orta = 1.1833, ayar ultra = 0.7944, coz 1440 = 0.738
- DRAGON BALL: Sparking! ZERO dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- ARC Raiders dışarıda: ayar dusuk = 1.3878, ayar orta = 1.1897, ayar ultra = 0.801, coz 1440 = 0.738
- Marvel’s Spider-Man Remastered dışarıda: ayar dusuk = 1.3829, ayar orta = 1.1837, ayar ultra = 0.7923, coz 1440 = 0.738
- Chivalry 2 dışarıda: ayar dusuk = 1.3838, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Need for Speed Unbound dışarıda: ayar dusuk = 1.3811, ayar orta = 1.1813, ayar ultra = 0.793, coz 1440 = 0.738
- ARMORED CORE VI FIRES OF RUBIC dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- The Last of Us Part I dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Clair Obscur: Expedition 33 dışarıda: ayar dusuk = 1.3828, ayar orta = 1.1862, ayar ultra = 0.7938, coz 1440 = 0.738
- Nightingale dışarıda: ayar dusuk = 1.3852, ayar orta = 1.1861, ayar ultra = 0.7944, coz 1440 = 0.738
- Call of Duty: Warzone dışarıda: ayar dusuk = 1.4019, ayar orta = 1.1924, ayar ultra = 0.7988, coz 1440 = 0.738
- Subnautica 2 dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Road to Vostok dışarıda: ayar dusuk = 1.3868, ayar orta = 1.1855, ayar ultra = 0.7916, coz 1440 = 0.738
- Call of Duty: Black Ops Cold W dışarıda: ayar dusuk = 1.3813, ayar orta = 1.184, ayar ultra = 0.7933, coz 1440 = 0.738
- Call of Duty: Modern Warfare dışarıda: ayar dusuk = 1.3843, ayar orta = 1.1839, ayar ultra = 0.794, coz 1440 = 0.738
- Enlisted dışarıda: ayar dusuk = 1.3866, ayar orta = 1.1877, ayar ultra = 0.7922, coz 1440 = 0.738
- High On Life 2 dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Arena Breakout: Infinite dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- THE FINALS dışarıda: ayar dusuk = 1.3862, ayar orta = 1.1847, ayar ultra = 0.7945, coz 1440 = 0.738
- Assassin's Creed Valhalla dışarıda: ayar dusuk = 1.3837, ayar orta = 1.187, ayar ultra = 0.7927, coz 1440 = 0.738
- Ghost of Tsushima DIRECTOR'S C dışarıda: ayar dusuk = 1.3842, ayar orta = 1.1862, ayar ultra = 0.7942, coz 1440 = 0.738
- WUCHANG: Fallen Feathers dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- God of War Ragnarök dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Diablo IV dışarıda: ayar dusuk = 1.3788, ayar orta = 1.1831, ayar ultra = 0.7926, coz 1440 = 0.738
- Overwatch 2 dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Black Myth: Wukong dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Far Cry 6 dışarıda: ayar dusuk = 1.382, ayar orta = 1.1869, ayar ultra = 0.7925, coz 1440 = 0.738
- ARK: Survival Ascended dışarıda: ayar dusuk = 1.3827, ayar orta = 1.1849, ayar ultra = 0.7948, coz 1440 = 0.738
- Bodycam dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Horizon Forbidden West Complet dışarıda: ayar dusuk = 1.3852, ayar orta = 1.181, ayar ultra = 0.7927, coz 1440 = 0.738
- Gray Zone Warfare dışarıda: ayar dusuk = 1.3863, ayar orta = 1.187, ayar ultra = 0.7924, coz 1440 = 0.738
- Forza Horizon 6 dışarıda: ayar dusuk = 1.3855, ayar orta = 1.1863, ayar ultra = 0.7966, coz 1440 = 0.738
- Delta Force dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- The Last of Us Part II Remaste dışarıda: ayar dusuk = 1.3838, ayar orta = 1.1852, ayar ultra = 0.794, coz 1440 = 0.738
- ELDEN RING NIGHTREIGN dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Marvel's Spider-Man 2 dışarıda: ayar dusuk = 1.3849, ayar orta = 1.1878, ayar ultra = 0.7945, coz 1440 = 0.738
- Red Dead Redemption dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Indiana Jones and the Great Ci dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Resonance: A Plague Tale Legac dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Marvel Rivals dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Halo: Campaign Evolved dışarıda: ayar dusuk = 1.3843, ayar orta = 1.1851, ayar ultra = 0.7926, coz 1440 = 0.738
- Battlefield 6 dışarıda: ayar dusuk = 1.3794, ayar orta = 1.1852, ayar ultra = 0.7863, coz 1440 = 0.738
- Avatar: Frontiers of Pandora dışarıda: ayar dusuk = 1.3839, ayar orta = 1.1854, ayar ultra = 0.794, coz 1440 = 0.738
- FINAL FANTASY VII REBIRTH dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Call of Duty: Black Ops 6 dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Dying Light: The Beast dışarıda: ayar dusuk = 1.3841, ayar orta = 1.1858, ayar ultra = 0.7941, coz 1440 = 0.738
- DOOM: The Dark Ages dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Assassin's Creed Shadows dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Grand Theft Auto V Enhanced dışarıda: ayar dusuk = 1.3811, ayar orta = 1.179, ayar ultra = 0.7927, coz 1440 = 0.738
- Anno 117: Pax Romana dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- DEATH STRANDING 2: ON THE BEAC dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Crimson Desert dışarıda: ayar dusuk = 1.3856, ayar orta = 1.1858, ayar ultra = 0.7944, coz 1440 = 0.738
- Stellar Blade dışarıda: ayar dusuk = 1.3846, ayar orta = 1.1838, ayar ultra = 0.794, coz 1440 = 0.738
- Call of Duty: Black Ops 7 dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- The Blood of Dawnwalker dışarıda: ayar dusuk = 1.3844, ayar orta = 1.1841, ayar ultra = 0.794, coz 1440 = 0.738
- Resident Evil Requiem dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- 007 First Light dışarıda: ayar dusuk = 1.3853, ayar orta = 1.1857, ayar ultra = 0.7944, coz 1440 = 0.738
- Phantom Blade Zero dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
- Call of Duty: Modern Warfare 4 dışarıda: ayar dusuk = 1.3837, ayar orta = 1.185, ayar ultra = 0.7939, coz 1440 = 0.738
