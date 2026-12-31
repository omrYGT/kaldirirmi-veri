"""
Kaldırır mı? – Parça güç tablosu ve gereksinim eşleştirici (v0.1)

PUANLAR: Göreli oyun performansı. Ekran kartında masaüstü RTX 3060 = 100,
işlemcide Ryzen 5 5600 = 100. Değerler, bağımsız testlerin genel eğilimine
göre elle verilmiş YAKLAŞIK değerlerdir; kullanıcı FPS verisiyle düzeltilecek.
"""
import re

# Eşleştirme sırasında tanınmayan ya da formülle tahmin edilen parça adları: [(tür, durum, ad)].
# uygulama_verisi.py her oyundan önce temizler, sonra okur ve günlük rapora (data/rapor/eksik_parcalar.json) yazar.
OLAYLAR = []

# ---------------------------------------------------------------- EKRAN KARTLARI
# anahtar: normalize ad  ->  (puan, VRAM GB)
GPU = {
 # NVIDIA RTX 50 / 40 / 30 / 20 (masaüstü)
 "RTX 5090": (450, 32), "RTX 5080": (330, 16), "RTX 5070 TI": (290, 16), "RTX 5070": (225, 12),
 "RTX 5060 TI": (160, 8), "RTX 5060": (141, 8),
 "RTX 4090": (370, 24), "RTX 4080 SUPER": (295, 16), "RTX 4080": (290, 16), "RTX 4070 TI SUPER": (250, 16),
 "RTX 4070 TI": (235, 12), "RTX 4070 SUPER": (220, 12), "RTX 4070": (185, 12), "RTX 4060 TI": (140, 8), "RTX 4060": (118, 8),
 "RTX 3090 TI": (250, 24), "RTX 3090": (230, 24), "RTX 3080 TI": (225, 12), "RTX 3080": (205, 10), "RTX 3070 TI": (160, 8),
 "RTX 3070": (150, 8), "RTX 3060 TI": (130, 8), "RTX 3060": (100, 12), "RTX 3050": (72, 8),
 "RTX 2080 TI": (145, 11), "RTX 2080 SUPER": (122, 8), "RTX 2080": (115, 8), "RTX 2070 SUPER": (106, 8), "RTX 2070": (95, 8),
 "RTX 2060 SUPER": (86, 8), "RTX 2060": (76, 6),
 # NVIDIA GTX 16 / 10 / 900 / 700 / 600 / 500 / 400
 "GTX 1660 TI": (66, 6), "GTX 1660 SUPER": (64, 6), "GTX 1660": (58, 6), "GTX 1650 SUPER": (50, 4), "GTX 1650": (37, 4),
 "GTX 1080 TI": (110, 11), "GTX 1080": (84, 8), "GTX 1070 TI": (77, 8), "GTX 1070": (70, 8), "GTX 1060": (50, 6),
 "GTX 1050 TI": (31, 4), "GTX 1050": (23, 2), "GT 1030": (12, 2),
 "GTX 980 TI": (62, 6), "GTX 980": (50, 4), "GTX 970": (45, 4), "GTX 960": (33, 2), "GTX 950": (27, 2),
 "GTX 780 TI": (40, 3), "GTX 780": (35, 3), "GTX 770": (30, 2), "GTX 760": (25, 2), "GTX 750 TI": (18, 2), "GTX 750": (15, 1),
 "GTX 690": (32, 2), "GTX 680": (28, 2), "GTX 670": (25, 2), "GTX 660 TI": (23, 2), "GTX 660": (20, 2), "GTX 650 TI": (14, 1),
 "GTX 650": (10, 1), "GT 730": (5, 2), "GT 710": (3, 1),
 "GTX 590": (20, 1.5), "GTX 580": (19, 1.5), "GTX 570": (17, 1.2), "GTX 560 TI": (15, 1), "GTX 560": (13, 1),
 "GTX 550 TI": (9, 1), "GTX 480": (16, 1.5), "GTX 470": (14, 1.2), "GTX 460": (12, 1), "GTS 450": (8, 1), "GTX 285": (8, 1), "GTX 260": (6, 0.9),
 "GT 640": (7, 2), "GT 630": (5, 1), "9800 GT": (4, 0.5), "8800 GT": (4, 0.5),
 # Çok eski kartlar (eski oyunların gereksinimlerinde geçiyor)
 "8800 GTX": (5, 0.75), "8800 GTS": (4, 0.5), "8600 GT": (2, 0.25), "8600 GTS": (2, 0.25), "9600 GT": (3, 0.5),
 "9500 GT": (2, 0.5), "GTX 280": (7, 1), "GTX 275": (7, 0.9), "GT 240": (3, 0.5), "GT 220": (1.5, 0.5),
 "GT 430": (2, 1), "GT 440": (3, 1), "GT 520": (1.5, 1), "GT 610": (1.5, 1), "GT 620": (2, 1),
 "HD 2600": (1.5, 0.25), "HD 3600": (2, 0.25), "HD 3650": (2, 0.25), "HD 3850": (3, 0.5), "HD 3870": (3.5, 0.5),
 "HD 4670": (3, 0.5), "HD 5450": (1, 0.5), "HD 5550": (2, 0.5), "HD 5670": (4, 0.5), "HD 6450": (1.5, 0.5),
 "HD 6570": (3, 1), "HD 6670": (5, 1), "HD 7570": (3, 1), "HD 3000": (1.5, 0), "HD 2000": (1, 0),
 "HD 4400": (2, 0), "HD 4600": (3, 0), "HD 530": (4, 0),
 # AMD RX 9000 / 7000 / 6000 / 5000
 "RX 9070 XT": (300, 16), "RX 9070": (270, 16), "RX 9060 XT": (160, 16), "RX 9060": (135, 8),
 "RX 7900 XTX": (320, 24), "RX 7900 XT": (280, 20), "RX 7900 GRE": (230, 16), "RX 7800 XT": (210, 16), "RX 7700 XT": (170, 12),
 "RX 7600 XT": (122, 16), "RX 7600": (116, 8),
 "RX 6950 XT": (230, 16), "RX 6900 XT": (220, 16), "RX 6800 XT": (200, 16), "RX 6800": (175, 16), "RX 6750 XT": (140, 12),
 "RX 6700 XT": (132, 12), "RX 6700": (118, 10), "RX 6650 XT": (110, 8), "RX 6600 XT": (105, 8), "RX 6600": (92, 8),
 "RX 6500 XT": (45, 4), "RX 6400": (35, 4),
 "RX 5700 XT": (105, 8), "RX 5700": (92, 8), "RX 5600 XT": (82, 6), "RX 5600": (72, 6), "RX 5500 XT": (55, 8), "RX 5500": (50, 4),
 # AMD Polaris / Vega / GCN
 "RX VEGA 64": (75, 8), "RX VEGA 56": (68, 8), "RADEON VII": (100, 16),
 "RX 590": (55, 8), "RX 580": (50, 8), "RX 570": (43, 4), "RX 560": (24, 4), "RX 550": (14, 2),
 "RX 480": (48, 8), "RX 470": (42, 4), "RX 460": (22, 2),
 "R9 FURY X": (58, 4), "R9 FURY": (54, 4), "R9 390X": (48, 8), "R9 390": (45, 8), "R9 380X": (36, 4), "R9 380": (33, 4),
 "R9 290X": (45, 4), "R9 290": (42, 4), "R9 285": (31, 2), "R9 280X": (32, 3), "R9 280": (28, 3), "R9 270X": (24, 2), "R9 270": (22, 2),
 "R7 370": (20, 2), "R7 265": (19, 2), "R7 260X": (14, 2), "R7 260": (12, 1), "R7 250": (7, 1),
 "HD 7970": (32, 3), "HD 7950": (28, 3), "HD 7870": (22, 2), "HD 7850": (18, 2), "HD 7790": (14, 1), "HD 7770": (11, 1),
 "HD 6970": (17, 2), "HD 6950": (15, 2), "HD 6870": (13, 1), "HD 6850": (11, 1), "HD 6770": (7, 1), "HD 5870": (13, 1),
 "HD 5850": (11, 1), "HD 5770": (8, 1), "HD 4870": (6, 0.5), "HD 4850": (5, 0.5),
 # Intel
 "ARC B580": (110, 12), "ARC B570": (95, 10), "ARC A770": (95, 16), "ARC A750": (88, 8), "ARC A580": (80, 8), "ARC A380": (35, 6),
 "IRIS XE": (12, 0), "UHD 770": (9, 0), "UHD 730": (5, 0), "UHD 630": (5, 0), "UHD 620": (4, 0), "UHD 610": (2.5, 0), "HD 620": (4, 0), "HD 520": (3, 0),
 "HD 4000": (2, 0),
 # Dahili AMD
 "RADEON 890M": (35, 0), "RADEON 780M": (32, 0), "RADEON 760M": (26, 0), "RADEON 680M": (27, 0), "RADEON 660M": (18, 0),
 "VEGA 11": (14, 0), "VEGA 8": (11, 0),
 # LAPTOP kartları (anahtar sonu " LAPTOP"; puan tipik güç limiti içindir, watt ile ayarlanır)
 "RTX 4090 LAPTOP": (230, 16), "RTX 4080 LAPTOP": (200, 12), "RTX 4070 LAPTOP": (125, 8), "RTX 4060 LAPTOP": (100, 8),
 "RTX 4050 LAPTOP": (82, 6), "RTX 3080 TI LAPTOP": (150, 16), "RTX 3080 LAPTOP": (135, 8), "RTX 3070 TI LAPTOP": (125, 8),
 "RTX 3070 LAPTOP": (115, 8), "RTX 3060 LAPTOP": (88, 6), "RTX 3050 TI LAPTOP": (60, 4), "RTX 3050 LAPTOP": (56, 4),
 "RTX 2080 LAPTOP": (95, 8), "RTX 2070 LAPTOP": (82, 8), "RTX 2060 LAPTOP": (66, 6),
 "GTX 1660 TI LAPTOP": (56, 6), "GTX 1650 TI LAPTOP": (38, 4), "GTX 1650 LAPTOP": (36, 4), "GTX 1060 LAPTOP": (45, 6),
 "GTX 1050 TI LAPTOP": (26, 4), "GTX 1050 LAPTOP": (19, 2), "MX450": (18.5, 2), "MX350": (16, 2), "MX250": (11.5, 2),
 # Eski / giriş seviyesi dizüstü kartları (gereksinim metinlerinde sık geçiyor)
 "MX150": (11, 2), "MX130": (5, 2), "MX110": (4, 2), "MX550": (20, 2), "MX570": (22, 2),
 "940MX": (5, 2), "940M": (4.5, 2), "930M": (3.5, 2), "920M": (3, 2), "840M": (3.5, 2),
 "GT 740M": (3, 2), "GT 750M": (4, 2), "GTX 850M": (11, 2), "GTX 860M": (14, 2), "GTX 950M": (12, 2),
 "GTX 960M": (14, 2), "GTX 965M": (18, 2), "GTX 970M": (26, 3), "GTX 980M": (33, 4),
 "R7 240": (4, 1), "R5 230": (1.5, 1), "R5 220": (1, 1), "HD 8570D": (2.5, 0), "HD 8570": (3, 1),
 "HD 7750": (9, 1), "HD 7730": (5, 1), "HD 7660D": (3, 0),
 "RX 6800M": (150, 12), "RX 6700M": (120, 10), "RX 6600M": (95, 8), "RX 6500M": (45, 4), "RX 7600S": (95, 8), "RX 7700S": (115, 8),
 # v0.4: gereksinim metinlerinde sık geçen ama tabloda olmayan kartlar
 "GTX 1630": (21, 4), "GT 740": (5, 1), "GTX 465": (13, 1), "GTX 555": (8, 1), "GTX 550": (8, 1), "GTS 250": (4, 0.5),
 "GT 550M": (2.5, 1), "R7 360": (13, 2), "R9 270X": (24, 2), "HD 4830": (4, 0.5), "HD 4890": (6, 1), "HD 5750": (7, 1),
 "HD 5570": (2, 0.5), "HD 5650": (2.5, 0.5), "HD 5970": (16, 1), "HD 3400": (1, 0.25), "HD 3450": (1, 0.25),
 "HD 7510": (3, 1), "HD 8550": (2.5, 0), "HD 6750": (6, 1), "ARC A310": (18, 4),
 "R9 370": (20, 2), "VEGA 56": (68, 8), "VEGA 64": (75, 8), "RX 5300": (40, 3), "HD 6790": (9, 1), "HD 4650": (2.5, 0.5),
 # Intel HD (3 haneli) ve Vega dahili grafikler
 "HD 510": (2, 0), "HD 515": (2.5, 0), "HD 610": (2.5, 0), "HD 615": (3, 0), "HD 630": (5, 0), "HD 5500": (3, 0),
 "HD 6000": (5, 0), "VEGA 3": (5, 0), "VEGA 6": (8, 0), "VEGA 7": (10, 0), "VEGA 10": (11, 0),
 # Seri adları ("GTX 700 series", "Radeon HD 5000 series", "GTX 4xx"): serinin giriş-orta modeli
 "GTX 200": (5, 0.5), "GTX 400": (12, 1), "GTX 500": (11, 1), "GTX 600": (14, 1), "GTX 700": (18, 2), "GTX 900": (27, 2),
 "RX 400": (22, 2), "RX 500": (24, 4), "R9 200": (22, 2), "R7 200": (7, 1), "R9 300": (33, 4),
 "HD 4000": (2, 0), "HD 5000": (4, 0.5), "HD 7000": (11, 1), "HD 4800": (5, 0.5), "HD 5800": (11, 1),
 "HD 6800": (11, 1), "HD 7700": (11, 1), "HD 7800": (18, 2),
 # Çok eski kartlar (eski oyunlar)
 "GF6": (0.5, 0.125), "GF7": (1, 0.25), "GF8": (2, 0.25), "6600 GT": (0.6, 0.125), "6800 GT": (0.8, 0.25),
 "7600 GT": (1, 0.25), "7800 GTX": (1.5, 0.25), "7900 GT": (1.5, 0.25), "7900 GTX": (1.8, 0.5),
 "X1300": (0.4, 0.125), "X1600": (0.7, 0.25), "X1650": (0.8, 0.25), "X1800": (1.1, 0.25), "X1900": (1.4, 0.25),
 "X1950": (1.6, 0.25), "ATI9800PRO": (0.5, 0.125),
 # eksik_parcalar.json raporundan eklenen güncel / eski / dizüstü kartlar
 "RTX 4050": (82, 6), "RX 540": (12, 2), "RX 5000": (50, 4), "RX 5800": (50, 8), "RX 6000": (45, 4), "RX 7000": (116, 8),
 "8500 GT": (1.5, 0.25), "7800 GT": (1.2, 0.25), "9800 GTX": (5, 0.5), "9400 GT": (1.5, 0.5), "9200 GT": (1.5, 0.5),
 "7300 GT": (0.8, 0.25), "7200 GT": (0.6, 0.25), "8000 GT": (2, 0.25), "9000 GT": (2.5, 0.5), "7000 GT": (1, 0.25),
 "GT 320": (2, 1), "GT 420": (2, 1), "GT 450": (8, 1), "GT 335M": (2, 1), "GT 520M": (1.5, 1), "GT 540M": (2.5, 1),
 "GT 650M": (5, 1), "GTX 480M": (8, 2), "GTX 645": (9, 1), "GTX 450": (8, 1), "GTX 860": (14, 2),
 "GT 8800": (4, 0.5), "GTX 1060 TI": (55, 6), "520M": (1.5, 1), "600M": (2, 1),
 "R7 250X": (9, 1), "R5 340X": (3.5, 2), "X1550": (0.6, 0.25),
 "HD 2900": (3, 0.5), "HD 2400": (1, 0.25), "HD 3800": (3, 0.5), "HD 4700": (4, 0.5), "HD 4770": (5, 0.5),
 "HD 4550": (1.5, 0.5), "HD 3200": (1, 0), "HD 4200": (1.2, 0), "HD 2500": (1.5, 0), "HD 500": (2, 0),
 "HD 5600": (4, 0.5), "HD 5700": (7, 1), "HD 6990": (22, 2), "HD 7450": (1.5, 1), "HD 7470": (2, 1),
 "HD 7600": (4, 1), "HD 7670": (4.5, 1), "HD 7900": (28, 3), "HD 8730": (4, 1),
 "HD 8000": (4, 1), "HD 8500": (3, 1), "HD 8600": (4, 1), "HD 8800": (10, 2), "HD 7200": (0.8, 0.25),
 "ATI9000": (0.5, 0.125), "ATI9200": (0.5, 0.125), "ATI9400": (0.5, 0.125), "ATI9500": (0.5, 0.125), "ATI9600": (0.5, 0.125), "ATI9800": (0.5, 0.125),
}

# Laptop kartlarında tipik güç limiti (watt). Kullanıcının watt'ı farklıysa puan ölçeklenir.
LAPTOP_TIPIK_WATT = {"RTX 3050 LAPTOP": 75, "RTX 3050 TI LAPTOP": 75, "RTX 3060 LAPTOP": 115, "RTX 3070 LAPTOP": 125,
                     "RTX 4050 LAPTOP": 100, "RTX 4060 LAPTOP": 115, "RTX 4070 LAPTOP": 115, "RTX 2060 LAPTOP": 90,
                     "GTX 1650 LAPTOP": 50, "GTX 1660 TI LAPTOP": 80}

WATT_USSU = 0.44   # performans watt ile doğrusal değil (site/fps_motoru.py ve uygulamayla aynı)


def laptop_gpu_puani(ad, watt=None):
    puan = GPU[ad][0]
    tipik = LAPTOP_TIPIK_WATT.get(ad)
    if watt and tipik:
        puan *= (watt / tipik) ** WATT_USSU
    return round(puan)


# ---------------------------------------------------------------- İŞLEMCİLER
# Bilinen modeller (Ryzen 5 5600 = 100, oyun performansı)
CPU = {
 "RYZEN 7 9800X3D": 195, "RYZEN 7 7800X3D": 175, "RYZEN 7 5800X3D": 140, "RYZEN 5 9600X": 150, "RYZEN 5 7600X": 138, "RYZEN 5 7600": 135,
 "RYZEN 7 7700X": 142, "RYZEN 9 7950X": 150, "RYZEN 7 5800X": 110, "RYZEN 7 5700X": 105, "RYZEN 5 5600X": 103, "RYZEN 5 5600": 100,
 "RYZEN 5 5500": 85, "RYZEN 5 3600X": 80, "RYZEN 5 3600": 78, "RYZEN 7 3700X": 82, "RYZEN 5 3500": 66, "RYZEN 3 3300X": 72,
 "RYZEN 3 3100": 62, "RYZEN 7 2700X": 68, "RYZEN 5 2600X": 64, "RYZEN 5 2600": 62, "RYZEN 5 2400G": 50, "RYZEN 3 3200G": 50,
 "RYZEN 5 3400G": 55, "RYZEN 7 1700": 56, "RYZEN 5 1600": 55, "RYZEN 5 1500X": 50, "RYZEN 3 1300X": 44, "RYZEN 3 1200": 42,
 # Laptop Ryzen
 "RYZEN 5 7535HS": 86, "RYZEN 7 7735HS": 95, "RYZEN 5 6600H": 85, "RYZEN 7 6800H": 94, "RYZEN 5 5600H": 82, "RYZEN 7 5800H": 90,
 "RYZEN 5 4600H": 70, "RYZEN 7 4800H": 76, "RYZEN 7 7840HS": 115, "RYZEN 5 7640HS": 108, "RYZEN 9 7940HS": 120,
 # Intel masaüstü
 "I9-14900K": 165, "I7-14700K": 155, "I5-14600K": 145, "I5-14400F": 115, "I9-13900K": 160, "I7-13700K": 150, "I5-13600K": 140,
 "I5-13400F": 112, "I5-13400": 112, "I7-12700K": 135, "I5-12600K": 125, "I5-12400F": 105, "I5-12400": 105, "I3-12100F": 92, "I3-12100": 92,
 "I7-11700K": 105, "I5-11600K": 100, "I5-11400F": 92, "I5-11400": 92, "I7-10700K": 95, "I5-10600K": 88, "I5-10400F": 78, "I5-10400": 78,
 "I3-10100F": 70, "I3-10100": 70, "I9-9900K": 95, "I7-9700K": 88, "I5-9600K": 76, "I5-9400F": 68, "I5-9400": 68,
 "I7-8700K": 84, "I7-8700": 80, "I5-8600K": 72, "I5-8600": 70, "I5-8400": 66, "I3-8100": 52,
 "I7-7700K": 60, "I5-7600K": 54, "I5-7500": 52, "I5-7400": 49, "I7-6700K": 56, "I7-6700": 54, "I5-6600K": 50, "I5-6600": 48,
 "I5-6500": 46, "I5-6400": 43, "I7-4790K": 52, "I7-4790": 48, "I7-4770K": 48, "I7-4770": 46, "I5-4690K": 44, "I5-4670K": 42,
 "I5-4590": 40, "I5-4460": 38, "I5-4440": 36, "I7-3770K": 42, "I7-3770": 40, "I5-3570K": 37, "I5-3470": 34, "I5-3330": 32,
 "I7-2600K": 36, "I7-2600": 34, "I5-2500K": 33, "I5-2400": 30, "I3-2100": 20, "I3-4130": 26, "I3-6100": 32,
 "I7-920": 22, "I7-860": 22, "I5-760": 20, "I5-750": 19,
 # Intel laptop
 "I7-13700H": 120, "I5-13500H": 105, "I5-12500H": 95, "I5-12450H": 85, "I7-12700H": 108, "I7-11800H": 88, "I5-11400H": 76,
 "I7-10750H": 68, "I5-10300H": 58, "I7-9750H": 62,
 # AMD FX / Phenom
 "FX-9590": 36, "FX-8370": 34, "FX-8350": 33, "FX-8320": 30, "FX-6350": 27, "FX-6300": 26, "FX-4350": 22, "FX-4300": 20, "FX-4100": 17,
 "PHENOM II X6": 22, "PHENOM II X4": 17, "ATHLON II X4": 14,
}

def _uygulama_tablosunu_ekle():
    """Uygulamanın kullandığı genişletilmiş işlemci tablosunu (parca_uret.py) eşleştiriciye ekler,
    böylece oyun gereksinimleri ve kullanıcının işlemcisi aynı puan ölçeğiyle karşılaştırılır."""
    try:
        import parca_uret
    except ImportError:
        return
    istekle = {c["ad"] for c in parca_uret.yeni_parcalar().get("cpu", []) if c.get("katalog")}   # bkz. _yeni_parcalari_ekle
    for c in parca_uret.cpular():
        ad = c["ad"]
        if ad in istekle:
            continue
        if ad.startswith("Intel Core i"):
            CPU[ad.replace("Intel Core ", "").upper()] = c["puan"]
        elif ad.startswith("Intel Core Ultra"):
            CPU[ad.replace("Intel Core ", "").upper()] = c["puan"]
        elif ad.startswith("AMD Ryzen") and " AI " not in ad:
            CPU[ad.replace("AMD ", "").upper()] = c["puan"]
        elif ad.startswith("AMD FX"):
            CPU[ad.replace("AMD ", "").upper()] = c["puan"]


# Model listede yoksa nesil + seviyeden tahmin
_INTEL_NESIL = {1: 20, 2: 30, 3: 35, 4: 40, 5: 43, 6: 46, 7: 50, 8: 66, 9: 70, 10: 76, 11: 90, 12: 104, 13: 115, 14: 120}
_INTEL_SEVIYE = {3: 0.72, 5: 1.0, 7: 1.15, 9: 1.25}
_RYZEN_NESIL = {1: 50, 2: 62, 3: 76, 4: 72, 5: 98, 6: 88, 7: 130, 8: 120, 9: 145}
_RYZEN_SEVIYE = {3: 0.82, 5: 1.0, 7: 1.06, 9: 1.1}


_uygulama_tablosunu_ekle()


def _yeni_parcalari_ekle():
    """data/yeni_parcalar.json: sonradan eklenen parçalar (haftalık kontrol ya da elle).
    Her parçanın "eslesme" listesi, gereksinim metinlerinde nasıl geçtiğidir (büyük harfle, ör. "RTX 5050").
    Parça isteğiyle kendiliğinden eklenenler ("katalog": true) burada kullanılmaz: tek bir istek, o parçayı gereksiniminde
    anan oyunların tahminini herkes için değiştirmesin."""
    try:
        from parca_uret import yeni_parcalar
    except ImportError:
        return
    veri = {t: [p for p in liste if not p.get("katalog")] for t, liste in yeni_parcalar().items() if t in ("gpu", "cpu")}
    for g in veri.get("gpu", []):
        for e in g.get("eslesme") or [g["ad"].upper()]:
            GPU[e.upper()] = (g["puan"], g.get("vram", 0))
    for c in veri.get("cpu", []):
        for e in c.get("eslesme") or []:
            CPU[e.upper()] = c["puan"]


_yeni_parcalari_ekle()


def _norm(metin):
    t = metin.upper()
    t = re.sub(r"[®™()]|\(R\)|\(TM\)", " ", t)
    # NVIDIA dizüstü kartları ("GeForce 940M", "GeForce 940MX") Radeon 680M gibi adlarla karışmasın
    t = re.sub(r"\bGEFORCE\s+(\d{3})(MX|M)\b", r"NVM\1\2", t)
    t = re.sub(r"\b(NVIDIA|GEFORCE|AMD|RADEON(?! (VII|\d{3}M))|INTEL|CORE|GRAPHICS|SERIES)\b", " ", t)
    t = re.sub(r"\s+", " ", t)
    # "HD2600/3600", "GTX 1060/1070" gibi bölü işaretli listeleri aç
    def _ac(m):
        on, ilk, digerleri = m.group(1), m.group(2), m.group(3)
        parcalar = [x.strip() for x in digerleri.strip("/").split("/")]
        # "Radeon 7950/280/470" gibi 4 haneli HD'den 3 haneli R9/RX'e geçerken HD önekini 3 hanelilere taşıma
        if on == "HD" and len(ilk) == 4 and any(len(x) == 3 for x in parcalar):
            return " / ".join([f"{on} {ilk}"] + [x if len(x) == 3 else f"{on} {x}" for x in parcalar])
        return " / ".join([f"{on} {ilk}"] + [f"{on} {x}" for x in parcalar])
    t = re.sub(r"\b(HD|RX|GTX|GT|R9|R7)\s?(\d{3,4})((?:\s?/\s?\d{3,4}(?!\s?(?:GTX|GTS|GT))\b)+)", lambda m: _ac(m).replace("  ", " "), t)
    t = re.sub(r"/ (\d{3,4})\b", r"/ \1", t)
    return t


def _amd_cipli(m):
    """'AMD 5700 XT', 'Radeon 290x', 'Radeon 7970', 'ATI 1300XT' gibi seri harfi yazılmamış AMD kartlarını adlandırır."""
    no, ek = m.group(1), (m.group(2) or "").strip()
    if len(no) == 4:
        if 1300 <= int(no) <= 1950:
            return f" X{no} "
        if 9000 <= int(no) <= 9800:
            return f" ATI{no} "
        if ek in ("XT", "XTX") or (no.endswith("00") and no[0] in "567"):
            return f" RX {no} {ek} "
        return f" HD {no} "
    if no[0] in "45":
        return f" RX {no} "
    if no[0] in "23":
        seri = "R7" if no in ("240", "250", "260", "265", "360", "370") else "R9"
        return f" {seri} {no}{'X' if ek == 'X' else ''} "
    return m.group(0)


def _nvidia_cipli(m):
    """'NVIDIA 970', 'Nvidia 1050 Ti' gibi GTX yazılmamış kartlar."""
    no, ek = m.group(1), (m.group(2) or "")
    if len(no) == 4 and no[0] in "6789" and no.endswith("00"):
        return f" {no} GT "
    for seri in ("GTX", "GTS", "GT"):
        ad = f"{seri} {no}{' TI' if ek else ''}"
        if ad in GPU:
            return f" {ad} "
    return m.group(0)


def _gpu_norm(metin):
    """Ekran kartı metnine özel ön düzeltmeler (üretici adları silinmeden önce yapılmalı)."""
    t = metin.upper().replace("–", "-")
    t = re.sub(r"[®™]|\(R\)|\(TM\)", " ", t)
    # GT 210 kartı eklendi (25.12.2026): "NVIDIA 210 MB", "NVIDIA 210.40 driver", "210 W" kart adı değildir
    t = re.sub(r"\b210(?=\s?(?:MB|GB|MHZ|W|WATT|FPS)\b|\.\d)", " ", t)
    t = re.sub(r"\bHD\s+GRAPHICS\b", "HD", t)
    t = re.sub(r"\b(R[579])-(\d)", r"\1 \2", t)
    t = re.sub(r"\bGEFORCE\s+([678])\s+SERIES\b", r" GF\1 ", t)                      # GeForce 6 series
    t = re.sub(r"\bGEFORCE\s+([2-9])00\s+SERIES\b", r" GTX \g<1>00 ", t)               # GeForce 500 series
    t = re.sub(r"\bRADEON\s+(?:HD\s?)?([4-8])000\s+SERIES\b", r" HD \g<1>000 ", t)       # Radeon 6000 series
    t = re.sub(r"\bGEFORCE\s+([6-9]\d00)\b(?!\s?(?:GTX|GTS|GT|ULTRA)\b)", r" \1 GT ", t) # GeForce 6600
    t = re.sub(r"\b9800\s?PRO\b", " ATI9800PRO ", t)
    t = re.sub(r"\b(GTX|GT|RX)\s?(\d)XX\b", r" \1 \g<2>00 ", t)                         # GTX 4xx
    t = re.sub(r"\bHD\s?(\d)XXX\b", r" HD \g<1>000 ", t)                                # HD 5xxx
    t = re.sub(r"\b(?:RADEON\s+)?(?:HD\s?)?([5-8]\d)XX\b", r" HD \g<1>00 ", t)          # Radeon 77xx
    t = re.sub(r"\b(?:NVIDIA|GEFORCE)\s+(\d{3,4})(?:\s?(TI))?\b(?!\s?(?:M|MX|GTX|GTS|GT)\b)", _nvidia_cipli, t)
    def _amd_slash(m):
        return " / ".join(_amd_cipli(re.match(r"(\d{3,4})\s?(XTX|XT|X)?", x.strip())) for x in m.group(1).split("/"))
    t = re.sub(r"\b(?:AMD|ATI|RADEON)\s+(\d{3,4}(?:\s?/\s?\d{3,4})+)\b", _amd_slash, t)
    t = re.sub(r"\b(?:AMD|ATI|RADEON)\s+(\d{3,4})\s?(XTX|XT|X)?\b(?!\s?M\b)", _amd_cipli, t)
    t = re.sub(r"\b(\d{3})\s?(GTX|GTS)\b", r" \2 \1 ", t)                               # 450 GTS -> GTS 450
    t = re.sub(r"\(\s*(?:256|512|768)\s?MB\s*\)", " ", t)
    t = re.sub(r"\b([6-9]\d00\s?(?:GTX|GTS|GT)|GTX\s?\d{3,4})\s+(?:256|512|768)\b(?:\s?MB)?", r"\1", t)
    t = re.sub(r"\bGTX\s?([234]0[5-9]0)\b", r" RTX \1 ", t)                             # GTX 2070 (yazım hatası)
    t = re.sub(r"(?<=[A-Z])-(?=\d)", " ", t)                                             # Vega-56, R7-260X
    return _norm(t)


def gpu_bul(metin):
    """Metinde geçen ekran kartlarını [(ad, puan)] olarak döndürür."""
    t = _gpu_norm(metin)
    bulunan = []
    desenler = [
        r"\b(RTX|GTX|GTS|GT)\s?(\d{3,4})\s?(TI SUPER|TI|SUPER)?\b",
        r"\bRX\s?(\d{3,4})\s?(XTX|XT|GRE|M|S)?\b",
        r"\bRX\s?VEGA\s?(56|64)\b", r"\bR([579])\s?(\d{3})\s?(X)?\b", r"\bFURY X?\b",
        r"\bHD\s?(\d{4})D?\b", r"\b(GTX|GT)\s?(\d{3})M\b", r"\bNVM(\d{3})(MX|M)\b", r"\bARC\s?([AB]\d{3})\b",
        r"\bUHD\s?(\d{3})\b", r"\bIRIS XE\b", r"\bRADEON\s?(\d{3})M\b", r"\b(940MX|940M|930M|920M|840M|600M|520M)\b",
        r"\bVEGA\s?(\d{1,2})\b",
        r"\bMX\s?(\d{3})\b",
        r"\b([89]\d00)\s?(GTX|GTS|GT)?\b", r"\b([67]\d00)\s?(GTX|GTS|GT)\b",
        r"\bHD\s?(\d{3})\b", r"\bGF([678])\b", r"\bX(1[3-9][05]0)\b", r"\bATI(9[0-8]00|9800PRO)\b",
    ]
    for d in desenler:
        for m in re.finditer(d, t):
            ham = re.sub(r"\s+", " ", m.group(0)).strip()
            ad = re.sub(r"(\d)(TI|SUPER|XTX|XT|GRE)\b", r"\1 \2", ham)
            ad = re.sub(r"^(RTX|GTX|GTS|GT)(\d)", r"\1 \2", ad)
            ad = re.sub(r"^RX(\d)", r"RX \1", ad)
            ad = re.sub(r"^R([579])(\d)", r"R\1 \2", ad)
            ad = re.sub(r"^VEGA(\d)", r"VEGA \1", ad)
            nvidia_dizustu = ad.startswith("NVM")
            ad = re.sub(r"^NVM", "", ad)
            ad = re.sub(r"^(GTX|GT)(\d{3}M)$", r"\1 \2", ad)
            ad = re.sub(r"^R([79]) (\d{3})X$", r"R\1 \2X", ad)
            ad = re.sub(r"^HD(\d)", r"HD \1", ad).replace("ARC", "ARC ").replace("  ", " ")
            ad = re.sub(r"^MX (\d)", r"MX\1", ad)
            ad = re.sub(r"^RADEON\s?(\d{3}M)$", r"RADEON \1", ad)
            if re.fullmatch(r"GTX [234]0[5-9]0", ad):
                ad = "RTX " + ad[4:]
            m8 = re.fullmatch(r"([6-9]\d00)\s?(GTX|GTS|GT)?", ad)
            if m8:
                ad = f"{m8.group(1)} {m8.group(2) or 'GT'}"
            if ad.startswith("FURY"):
                ad = "R9 " + ad
            if re.fullmatch(r"\d{3}M", ad) and not nvidia_dizustu and ad not in GPU:
                ad = "RADEON " + ad
            if re.fullmatch(r"VEGA \d+", ad) and "RX" not in ad:
                pass
            if ad not in GPU:
                takas = re.sub(r"^GT ", "GTX ", ad) if ad.startswith("GT ") else re.sub(r"^GTX ", "GT ", ad)
                if takas in GPU:
                    ad = takas
            if ad in GPU and ad not in [b[0] for b in bulunan]:
                bulunan.append((ad, GPU[ad][0]))
            elif ad not in GPU:
                OLAYLAR.append(("gpu", "taninmadi", ad))
    return bulunan


def cpu_bul(metin):
    """Metinde geçen işlemcileri [(ad, puan, tahmin_mi)] olarak döndürür."""
    t = _norm(metin)
    bulunan = []
    for m in re.finditer(r"\bI([3579])[\s-]?(\d{3,5})([A-Z]{0,2})\b", t):
        seviye, no, ek = int(m.group(1)), m.group(2), m.group(3)
        ad = f"I{seviye}-{no}{ek}"
        if ad in CPU:
            bulunan.append((ad, CPU[ad], False)); continue
        if f"I{seviye}-{no}" in CPU:
            bulunan.append((f"I{seviye}-{no}", CPU[f"I{seviye}-{no}"], False)); continue
        nesil = 1 if len(no) == 3 else (int(no[:2]) if len(no) == 5 else int(no[0]))
        if nesil in _INTEL_NESIL:
            puan = _INTEL_NESIL[nesil] * _INTEL_SEVIYE[seviye] * (1.08 if "K" in ek else 1) * (0.85 if "H" in ek or "U" in ek else 1)
            bulunan.append((ad, round(puan), True))
            OLAYLAR.append(("cpu", "tahmin", ad))
        else:
            OLAYLAR.append(("cpu", "taninmadi", ad))
    for m in re.finditer(r"\bRYZEN\s?([3579])\s?(\d{4})\s?([A-Z0-9]{0,3})\b", t):
        seviye, no, ek = int(m.group(1)), m.group(2), m.group(3).replace(" ", "")
        ad = f"RYZEN {seviye} {no}{ek}"
        if ad in CPU:
            bulunan.append((ad, CPU[ad], False)); continue
        if f"RYZEN {seviye} {no}" in CPU:
            bulunan.append((f"RYZEN {seviye} {no}", CPU[f"RYZEN {seviye} {no}"], False)); continue
        nesil = int(no[0])
        if nesil in _RYZEN_NESIL:
            puan = _RYZEN_NESIL[nesil] * _RYZEN_SEVIYE[seviye] * (1.25 if "X3D" in ek else 1)
            bulunan.append((ad, round(puan), True))
            OLAYLAR.append(("cpu", "tahmin", ad))
        else:
            OLAYLAR.append(("cpu", "taninmadi", ad))
    for m in re.finditer(r"\bULTRA\s?([579])\s?(\d{3})([A-Z]{0,2})\b", t):
        ad = f"ULTRA {m.group(1)} {m.group(2)}{m.group(3)}"
        if ad in CPU:
            bulunan.append((ad, CPU[ad], False))
        else:
            OLAYLAR.append(("cpu", "taninmadi", ad))
    for m in re.finditer(r"\bFX[\s-]?(\d{4})\b", t):
        ad = f"FX-{m.group(1)}"
        bulunan.append((ad, CPU.get(ad, 25), ad not in CPU))
    for ad in ("PHENOM II X6", "PHENOM II X4", "ATHLON II X4"):
        if ad in t:
            bulunan.append((ad, CPU[ad], False))
    if not bulunan:  # sadece GHz / çekirdek yazıyorsa çok kaba tahmin
        ghz = re.search(r"(\d+(?:[.,]\d+)?)\s?GHZ", t)
        cekirdek = 4 if re.search(r"QUAD|4[ -]?CORE|4 HARDWARE CPU THREADS", t) else (2 if re.search(r"DUAL|2[ -]?CORE", t) else 0)
        if ghz:
            g = float(ghz.group(1).replace(",", "."))
            if 0.5 <= g <= 6:
                bulunan.append((f"{g} GHz genel", round(min(40, g * 6 + cekirdek * 2)), True))
    if not bulunan:  # model numarası olmadan yalnız seri/aile ("Intel Core i3", "AMD Ryzen 3", "Celeron")
        seri = [
            (r"\bRYZEN\s?9\b", "RYZEN 9", 110), (r"\bRYZEN\s?7\b", "RYZEN 7", 85),
            (r"\bRYZEN\s?5\b", "RYZEN 5", 65), (r"\bRYZEN\s?3\b", "RYZEN 3", 45),
            (r"\bI9\b", "I9", 100), (r"\bI7\b", "I7", 70), (r"\bI5\b", "I5", 55), (r"\bI3\b", "I3", 40),
            (r"\bPHENOM\b", "PHENOM", 20), (r"\bCELERON\b", "CELERON", 18),
            (r"\bPENTIUM\b", "PENTIUM", 18), (r"\bATHLON\b", "ATHLON", 18),
        ]
        for rx, ad, puan in seri:
            if re.search(rx, t):
                bulunan.append((ad, puan, True))
    return bulunan


def ram_bul(metin):
    m = re.search(r"(\d+(?:[.,]\d+)?)\s?(GB|MB)", metin.upper())
    if not m:
        return None
    v = float(m.group(1).replace(",", "."))
    return v / 1024 if m.group(2) == "MB" else v


def vram_bul(metin):
    """Kart adı yoksa '2 GB VRAM' / 'DirectX 11' gibi ifadelerden kaba puan."""
    t = metin.upper()
    m = re.search(r"(\d+(?:\.\d+)?)\s?GB", t)
    if m:
        v = float(m.group(1))
        return {0.5: 6, 1: 10, 2: 20, 3: 28, 4: 35, 6: 50, 8: 75}.get(v, min(75, v * 9))
    m = re.search(r"(\d+)\s?MB", t)
    if m:
        return max(3, int(m.group(1)) / 1024 * 10)
    # Kart adı yazılmamış genel ifadeler ("DX10 destekli kart", "Integrated graphics", "dedicated GPU")
    kurallar = [
        (r"\bDX\s?12|DIRECT\s?X\s?12", 15),
        (r"\bDX\s?11|DIRECT\s?X\s?11|SHADER MODEL 5|PIXEL SHADER 5|\bSM\s?5|VULKAN", 10),
        (r"\bDX\s?10|DIRECT\s?X\s?10|SHADER MODEL 4|\bSM\s?4|OPEN\s?GL\s?4", 6),
        (r"DEDICATED|DISCRETE|DISCREET", 6),
        (r"OPEN\s?GL\s?3", 4),
        (r"\bDX\s?9|DIRECT\s?X\s?9|SHADER MODEL [23]|PIXEL SHADER [23]|\bSM\s?3|OPEN\s?GL\s?2|INTEGRATED|ONBOARD", 3),
        (r"1024\s?X\s?768|HIGH COLOR|LOW BUDGET", 2),
        (r"DIRECT\s?X|OPEN\s?GL|3D", 5),
    ]
    for desen, puan in kurallar:
        if re.search(desen, t):
            return puan
    return None


def vram_gb(metin, gpular):
    """Gereken ekran belleği (GB). Önce metinde açıkça yazanı ('GTX 960 (4 GB)', '2 GB VRAM'),
    yoksa eşleşen kartların bilinen VRAM'inin en düşüğünü alır."""
    if not metin:
        return None
    acik = [float(x.replace(",", ".")) for x in re.findall(r"(\d+(?:[.,]\d+)?)\s?GB", metin.upper())]
    acik = [x for x in acik if 0.5 <= x <= 24]
    acik += [round(int(x) / 1024, 2) for x in re.findall(r"(\d{3,4})\s?MB", metin.upper())]
    # Alternatiflerden ('GTX 1660 / RX 5500 XT 8GB') hangisi yetiyorsa o: en düşük değer
    bilinen = [GPU[a][1] for a, _ in gpular if GPU[a][1]]
    adaylar = acik + bilinen
    return min(adaylar) if adaylar else None


def alternatif_ortalamasi(puanlar):
    """'GTX 1060 / RX 580 / Arc A750' gibi EKRAN KARTI alternatiflerinin ortak seviyesi.
    Yayıncıların eşleştirmeleri dengesiz olabildiği için en zayıfı değil, geometrik ortalamayı alırız.
    En zayıfın 2.5 katından güçlü olanlar büyük ihtimalle başka bir seviyeye aittir (4K, VR vb.), atılır."""
    if not puanlar:
        return None
    en_az = min(puanlar)
    secilen = [p for p in puanlar if p <= en_az * 2.5]
    carpim = 1.0
    for p in secilen:
        carpim *= p
    return round(carpim ** (1 / len(secilen)), 1)


def islemci_alternatifi(puanlar):
    """'Core i7-12700 or Ryzen 7 7800X3D' gibi İŞLEMCİ alternatiflerinden EN ZAYIFI: yayıncı her birinin yettiğini
    söylüyor. Geometrik ortalama güçlü alternatifi (ör. 7800X3D) referansa katıp CPU tavanını gereğinden
    düşük gösteriyordu (Cyberpunk 2077'de Ryzen 5 3600 için ~50 FPS)."""
    return min(puanlar) if puanlar else None


def vr_ayikla(metin):
    """'... VR: GeForce GTX 970' gibi VR'a özel kısmı keser (VRAM'e dokunmaz)."""
    if not metin:
        return metin
    return re.split(r"[\s.;,(]+VR\s*(?:[:\-]|mode|için|requires|users)", metin, maxsplit=1, flags=re.I)[0]


# Üretici adı ya da model: "HD 4600" gibi numaralar Intel'de de AMD'de de var, sahibi metinde en son geçen üreticidir
_DAHILI = re.compile(r"\b(?:(?P<intel>INTEL)|(?P<amd>AMD|ATI|RADEON)|(?P<nvidia>NVIDIA|GEFORCE)|UHD ?(?P<uhd>\d{3})"
                     r"|HD ?(?P<hd>\d{3,4})|(?P<iris>IRIS XE)|VEGA ?(?P<vega>\d{1,2})|(?P<apu>\d{3})M)\b")


def dahili_grafik(metin):
    """Metinde adı geçen en güçlü dahili grafiğin puanı (GPU tablosunda belleği 0 olan Intel HD / UHD / Iris Xe, Vega,
    Radeon 680M...), yoksa None. gereksinim_cozumle'nin seçimini değiştirmez (uygulama_verisi.dahili_ekle kullanır).
    "Radeon HD 4000 Series", "AMD HD 4600" Intel HD sayılmaz."""
    t = re.sub(r"[®™]|\((?:R|TM)\)|\bGRAPHICS?\b", " ", (vr_ayikla(metin) or "").upper())
    t = re.sub(r"\s+", " ", re.sub(r"(?<=[A-Z])-(?=\d)", " ", t))
    uretici, puanlar = None, []
    for m in _DAHILI.finditer(t):
        tur, no = m.lastgroup, m[m.lastgroup]
        if tur in ("intel", "amd", "nvidia"):
            uretici = tur
            continue
        if tur == "hd" and uretici != "intel" or tur == "apu" and uretici != "amd":
            continue
        puan, bellek = GPU.get({"uhd": f"UHD {no}", "hd": f"HD {no}", "iris": no, "vega": f"VEGA {no}",
                                "apu": f"RADEON {no}M"}[tur], (0, 1))
        if bellek == 0:
            puanlar.append(puan)
    return max(puanlar, default=None)


def gereksinim_cozumle(alanlar):
    """Bir gereksinim bloğunu (min veya önerilen) puanlara çevirir."""
    gpu_m, cpu_m = vr_ayikla(alanlar.get("ekran_karti", "") or ""), alanlar.get("islemci", "") or ""
    gpular, cpular = gpu_bul(gpu_m), cpu_bul(cpu_m)
    sonuc = {"gpu": None, "cpu": None, "ram": ram_bul(alanlar.get("ram", "") or ""), "vram": vram_gb(gpu_m, gpular), "kaynak": {}}
    if gpular:
        # Intel Arc kartları sürücü nedeniyle gereksinimlerde genelde fazla güçlü yazılır; başka seçenek varsa sayma
        arcsiz = [(a, p) for a, p in gpular if not a.startswith("ARC")] or gpular
        # Dahili grafikler (Intel HD/UHD, Vega 8...) listede genelde 720p/düşük ayar içindir: ayrı bir kart
        # seçeneği varsa sayılmaz; sadece dahili grafik yazıyorsa en güçlüsü alınır.
        ayri = [(a, p) for a, p in arcsiz if GPU[a][1] > 0]
        if ayri:
            sonuc["gpu"] = alternatif_ortalamasi([p for _, p in ayri])
        else:
            sonuc["gpu"] = max(p for _, p in arcsiz)
            sonuc["dahili"] = True
        sonuc["kaynak"]["gpu"] = [a for a, _ in gpular]
    elif gpu_m:
        v = vram_bul(gpu_m)
        if v:
            sonuc["gpu"] = v; sonuc["kaynak"]["gpu"] = "genel ifade"
            if re.search(r"INTEGRATED|ONBOARD", gpu_m.upper()):
                sonuc["dahili"] = True
    # Çok eski kartlar (GeForce 6, Radeon X1300...) motorda aşırı yüksek FPS'e yol açmasın:
    # Intel HD 4000'den zayıf her gereksinim, HD 4000 seviyesinde sayılır.
    if sonuc["gpu"] is not None:
        sonuc["gpu"] = max(sonuc["gpu"], 2)
    if cpular:
        sonuc["cpu"] = islemci_alternatifi([p for _, p, _ in cpular]); sonuc["kaynak"]["cpu"] = [a for a, _, _ in cpular]
    return sonuc
