"""
Kaldırır mı? – Genişletilmiş parça listesi üretici (v0.2)
Son ~15 yılın tüketici ekran kartları ve işlemcilerini üretir, assets/data/parcalar.json yazar.

Puanlar YAKLAŞIK göreli oyun performansıdır:
  Ekran kartı: masaüstü RTX 3060 = 100     İşlemci: Ryzen 5 5600 = 100
Kullanıcı FPS bildirimleri geldikçe düzeltilecektir.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acilmama  # noqa: E402
import kart_ozellik  # noqa: E402
import parca_no  # noqa: E402
import topluluk_kalibrasyon  # noqa: E402

# =====================================================================  EKRAN KARTLARI
# (ad, puan, vram) — yeniden eskiye
NV_MASAUSTU = [
 ("RTX 5090", 450, 32), ("RTX 5080", 330, 16), ("RTX 5070 Ti", 290, 16), ("RTX 5070", 225, 12),
 ("RTX 5060 Ti 16GB", 162, 16), ("RTX 5060 Ti 8GB", 158, 8), ("RTX 5060", 141, 8), ("RTX 5050", 112, 8),
 ("RTX 4090", 370, 24), ("RTX 4080 Super", 295, 16), ("RTX 4080", 290, 16), ("RTX 4070 Ti Super", 250, 16),
 ("RTX 4070 Ti", 235, 12), ("RTX 4070 Super", 220, 12), ("RTX 4070", 185, 12), ("RTX 4060 Ti 16GB", 142, 16),
 ("RTX 4060 Ti 8GB", 140, 8), ("RTX 4060", 118, 8),
 ("RTX 3090 Ti", 250, 24), ("RTX 3090", 230, 24), ("RTX 3080 Ti", 225, 12), ("RTX 3080 12GB", 212, 12),
 ("RTX 3080 10GB", 205, 10), ("RTX 3070 Ti", 160, 8), ("RTX 3070", 150, 8), ("RTX 3060 Ti", 130, 8),
 ("RTX 3060 12GB", 100, 12), ("RTX 3060 8GB", 90, 8), ("RTX 3050 8GB", 72, 8), ("RTX 3050 6GB", 58, 6),
 ("RTX 2080 Ti", 145, 11), ("RTX 2080 Super", 122, 8), ("RTX 2080", 115, 8), ("RTX 2070 Super", 106, 8),
 ("RTX 2070", 95, 8), ("RTX 2060 Super", 86, 8), ("RTX 2060 12GB", 80, 12), ("RTX 2060 6GB", 76, 6),
 ("GTX 1660 Ti", 66, 6), ("GTX 1660 Super", 64, 6), ("GTX 1660", 58, 6), ("GTX 1650 Super", 50, 4),
 ("GTX 1650", 37, 4), ("GTX 1630", 22, 4),
 ("GTX 1080 Ti", 110, 11), ("GTX 1080", 84, 8), ("GTX 1070 Ti", 77, 8), ("GTX 1070", 70, 8),
 ("GTX 1060 6GB", 50, 6), ("GTX 1060 5GB", 47, 5), ("GTX 1060 3GB", 45, 3), ("GTX 1050 Ti", 31, 4), ("GTX 1050 3GB", 25, 3),
 ("GTX 1050 2GB", 23, 2), ("GT 1030", 12, 2), ("GT 1030 DDR4", 8, 2),
 ("Titan RTX", 150, 24), ("GTX Titan Xp", 112, 12), ("GTX Titan X", 62, 12), ("GTX 980 Ti", 62, 6), ("GTX 980", 50, 4), ("GTX 970", 45, 4), ("GTX 960 4GB", 34, 4), ("GTX 960 2GB", 33, 2),
 ("GTX 950", 27, 2), ("GTX 745", 8, 4), ("GTX 750 Ti 4GB", 18, 4), ("GTX 750 Ti 2GB", 18, 2), ("GTX 750", 15, 1),
 ("GTX 780 Ti", 40, 3), ("GTX 780 6GB", 36, 6), ("GTX 780 3GB", 35, 3), ("GTX 770 4GB", 31, 4), ("GTX 770 2GB", 30, 2), ("GTX 760 4GB", 26, 4), ("GTX 760 2GB", 25, 2), ("GT 740", 9, 2),
 ("GT 730 4GB", 5, 4), ("GT 730 2GB", 5, 2), ("GT 710", 3, 1),
 ("GTX 690", 32, 2), ("GTX 680 4GB", 29, 4), ("GTX 680 2GB", 28, 2), ("GTX 670 4GB", 26, 4), ("GTX 670 2GB", 25, 2), ("GTX 660 Ti", 23, 2), ("GTX 660 3GB", 21, 3), ("GTX 660 2GB", 20, 2),
 ("GTX 650 Ti Boost", 18, 2), ("GTX 650 Ti", 14, 1), ("GTX 650", 10, 1), ("GT 640", 7, 2), ("GT 630", 5, 1),
 ("GTX 590", 20, 1.5), ("GTX 580 3GB", 20, 3), ("GTX 580 1.5GB", 19, 1.5), ("GTX 570", 17, 1.2), ("GTX 560 Ti", 15, 1), ("GTX 560", 13, 1),
 ("GTX 550 Ti", 9, 1), ("GTX 480", 16, 1.5), ("GTX 470", 14, 1.2), ("GTX 460", 12, 1), ("GTS 450", 8, 1),
]
NV_LAPTOP = [  # (ad, puan, vram, tipik watt)
 # RTX 5070 Ti Laptop 175 -> 195 (2026-12): iki ayrı 1440p oyun testi onu düşük buluyor (140 W; 5080 / 4080 175 W).
 #   Notebookcheck 1006203 (8 oyun): 5080 +%22, 4080 -%1. NoobFeed (25 oyun): 5080 +%18, 5070 (115 W) -%26.
 ("RTX 5090 Laptop", 270, 24, 150), ("RTX 5080 Laptop", 230, 16, 150), ("RTX 5070 Ti Laptop", 195, 12, 140),
 ("RTX 5070 Laptop", 135, 8, 115), ("RTX 5060 Laptop", 120, 8, 115), ("RTX 5050 Laptop", 95, 8, 100),
 ("RTX 4090 Laptop", 230, 16, 150), ("RTX 4080 Laptop", 200, 12, 150), ("RTX 4070 Laptop", 125, 8, 115),
 ("RTX 4060 Laptop", 100, 8, 115), ("RTX 4050 Laptop", 82, 6, 100),
 ("RTX 3080 Ti Laptop", 150, 16, 150), ("RTX 3080 Laptop 16GB", 140, 16, 150), ("RTX 3080 Laptop 8GB", 135, 8, 150), ("RTX 3070 Ti Laptop", 125, 8, 125),
 ("RTX 3070 Laptop", 115, 8, 125), ("RTX 3060 Laptop", 88, 6, 115), ("RTX 3050 Ti Laptop", 60, 4, 75),
 ("RTX 3050 Laptop 6GB", 62, 6, 75), ("RTX 3050 Laptop 4GB", 56, 4, 75), ("RTX 2050 Laptop", 35, 4, 45),
 ("RTX 2080 Super Laptop", 100, 8, 150), ("RTX 2080 Laptop", 95, 8, 150), ("RTX 2070 Super Laptop", 88, 8, 115),
 ("RTX 2070 Laptop", 82, 8, 115), ("RTX 2060 Laptop", 66, 6, 90),
 ("GTX 1660 Ti Laptop", 56, 6, 80), ("GTX 1650 Ti Laptop", 38, 4, 50), ("GTX 1650 Laptop", 36, 4, 50),
 ("GTX 1080 Laptop", 75, 8, 150), ("GTX 1070 Laptop", 60, 8, 115), ("GTX 1060 Laptop 6GB", 45, 6, 80), ("GTX 1060 Laptop 3GB", 42, 3, 80),
 ("GTX 1050 Ti Laptop", 26, 4, 75), ("GTX 1050 Laptop 4GB", 20, 4, 75), ("GTX 1050 Laptop 2GB", 19, 2, 75),
 ("GTX 980M", 35, 4, 100), ("GTX 970M", 28, 3, 80), ("GTX 965M", 17, 2, 60), ("GTX 960M 4GB", 15, 4, 60), ("GTX 960M 2GB", 14, 2, 60),
 ("GTX 950M", 11, 2, 50), ("MX570", 22, 2, 25), ("MX550", 20, 2, 25), ("MX450", 18.5, 2, 25),
 ("MX350", 16, 2, 20), ("MX330", 11.5, 2, 25), ("MX250", 11.5, 2, 20), ("MX230", 7, 2, 20), ("MX150", 11, 2, 20),
 ("MX130", 5, 2, 20), ("MX110", 4, 2, 15),
 ("GTX 880M", 20, 4, 120), ("GTX 870M", 16, 3, 100), ("GTX 860M", 14, 2, 60), ("GTX 850M", 11, 2, 45),
 ("940MX", 5, 2, 20), ("940M", 4.5, 2, 30), ("930MX", 4, 2, 20), ("930M", 3.5, 2, 30), ("920MX", 3, 2, 20),
 ("920M", 3, 2, 30), ("840M", 3.5, 2, 30), ("GT 750M", 4, 2, 45), ("GT 740M", 3, 2, 35),
]
# Listedeki watt'ın üstü FPS kazandırmayan laptop kartları: parcalar.json'da isteğe bağlı "wattTavan" = "watt" (uygulama
# 0.12.2+). Notebookcheck, tek laptopta RTX 4050 Laptop, Cyberpunk: 80 W 63, 100 W 65, 115 W 65 FPS. 4080 / 4090 Laptop, 50
# serisi ve öteki kartlar girmez.
WATT_TAVANLI = ("RTX 4050 Laptop", "RTX 4060 Laptop", "RTX 4070 Laptop")
AMD_MASAUSTU = [
 ("RX 9070 XT", 300, 16), ("RX 9070", 270, 16), ("RX 9070 GRE", 230, 12), ("RX 9060 XT 16GB", 160, 16),
 ("RX 9060 XT 8GB", 155, 8), ("RX 9060", 135, 8),
 ("RX 7900 XTX", 320, 24), ("RX 7900 XT", 280, 20), ("RX 7900 GRE", 230, 16), ("RX 7800 XT", 210, 16),
 ("RX 7700 XT", 170, 12), ("RX 7650 GRE", 122, 8), ("RX 7600 XT", 122, 16), ("RX 7600", 116, 8),
 ("RX 6950 XT", 230, 16), ("RX 6900 XT", 220, 16), ("RX 6800 XT", 200, 16), ("RX 6800", 175, 16),
 ("RX 6750 XT", 140, 12), ("RX 6750 GRE 12GB", 128, 12), ("RX 6750 GRE 10GB", 120, 10), ("RX 6700 XT", 132, 12), ("RX 6700", 118, 10), ("RX 6650 XT", 110, 8),
 ("RX 6600 XT", 105, 8), ("RX 6600", 92, 8), ("RX 6500 XT 8GB", 46, 8), ("RX 6500 XT 4GB", 45, 4), ("RX 6400", 35, 4),
 ("RX 5700 XT", 105, 8), ("RX 5700", 92, 8), ("RX 5600 XT", 82, 6), ("RX 5500 XT 8GB", 55, 8), ("RX 5500 XT 4GB", 52, 4), ("RX 5500", 50, 4),
 ("RX 5300", 38, 3),
 ("Radeon VII", 100, 16), ("RX Vega 64", 75, 8), ("RX Vega 56", 68, 8),
 ("RX 590", 55, 8), ("RX 580 8GB", 50, 8), ("RX 580 4GB", 49, 4), ("RX 580 2048SP", 44, 8), ("RX 570 8GB", 44, 8), ("RX 570 4GB", 43, 4),
 ("RX 560 4GB", 24, 4), ("RX 560 2GB", 23, 2), ("RX 550 4GB", 14, 4), ("RX 550 2GB", 14, 2),
 ("RX 480 8GB", 48, 8), ("RX 480 4GB", 47, 4), ("RX 470 8GB", 43, 8), ("RX 470 4GB", 42, 4), ("RX 460 4GB", 22, 4), ("RX 460 2GB", 22, 2),
 ("R9 Fury X", 58, 4), ("R9 Fury", 54, 4), ("R9 Nano", 52, 4), ("R9 390X", 48, 8), ("R9 390", 45, 8),
 ("R9 380X", 36, 4), ("R9 380 4GB", 33, 4), ("R9 380 2GB", 32, 2), ("R9 290X 8GB", 46, 8), ("R9 290X 4GB", 45, 4), ("R9 290", 42, 4), ("R9 285", 31, 2),
 ("R9 280X", 32, 3), ("R9 280", 28, 3), ("R9 270X 4GB", 25, 4), ("R9 270X 2GB", 24, 2), ("R9 270", 22, 2),
 ("R7 370 4GB", 20, 4), ("R7 370 2GB", 20, 2), ("R7 360", 15, 2), ("R7 350", 10, 2), ("R7 265", 19, 2), ("R7 260X", 14, 2), ("R7 260", 12, 1), ("R7 250", 7, 1),
 ("R7 240", 4, 1), ("R5 230", 1.5, 1),
 ("HD 7990", 45, 3), ("HD 7970 6GB", 33, 6), ("HD 7970 3GB", 32, 3), ("HD 7950", 28, 3), ("HD 7870", 22, 2), ("HD 7850 2GB", 18, 2), ("HD 7850 1GB", 17, 1),
 ("HD 7790", 14, 1), ("HD 7770", 11, 1), ("HD 7750", 8, 1),
 ("HD 6990", 25, 2), ("HD 6970", 17, 2), ("HD 6950", 15, 2), ("HD 6870", 13, 1), ("HD 6850", 11, 1),
 ("HD 8570", 3, 1), ("HD 6790", 9, 1), ("HD 6770", 7, 1), ("HD 6670", 5, 1), ("HD 6570", 4, 1), ("HD 6450", 1.5, 1),
 ("HD 5970", 18, 1), ("HD 5870", 13, 1), ("HD 5850", 11, 1), ("HD 5770", 8, 1), ("HD 5750", 7, 1), ("HD 5670", 4, 1), ("HD 5450", 1, 1),
]
AMD_LAPTOP = [
 ("RX 7900M", 180, 16, 180), ("RX 7800M", 150, 12, 180), ("RX 7700S", 115, 8, 100), ("RX 7600M XT", 110, 8, 120),
 ("RX 7600M", 95, 8, 90), ("RX 7600S", 95, 8, 75),
 ("RX 6850M XT", 155, 12, 165), ("RX 6800M", 150, 12, 145), ("RX 6800S", 120, 8, 100), ("RX 6700M", 120, 10, 135),
 ("RX 6700S", 105, 8, 80), ("RX 6650M XT", 105, 8, 120), ("RX 6650M", 100, 8, 120),
 ("RX 6600M", 95, 8, 100), ("RX 6600S", 88, 4, 80), ("RX 6550M", 48, 4, 80), ("RX 6550S", 45, 4, 75), ("RX 6500M", 45, 4, 50),
 ("RX 5700M", 75, 8, 100), ("RX 5600M", 68, 6, 80), ("RX 5500M", 45, 4, 85), ("RX 5300M", 38, 3, 50),
 ("RX 560X", 20, 4, 75), ("RX 640", 10, 2, 50), ("RX 550X", 12, 2, 50), ("RX 540X", 9, 2, 50),
]
DAHILI = [  # dahili (entegre) grafikler — (ad, puan, marka)
 ("Radeon 8060S", 105, "AMD"), ("Radeon 8050S", 85, "AMD"),
 ("Radeon 890M", 35, "AMD"), ("Radeon 860M", 27, "AMD"), ("Radeon 840M", 17, "AMD"), ("Radeon 880M", 33, "AMD"), ("Radeon 780M", 32, "AMD"), ("Radeon 760M", 26, "AMD"),
 ("Radeon 740M", 16, "AMD"), ("Radeon 680M", 27, "AMD"), ("Radeon 660M", 18, "AMD"), ("Radeon 610M", 6, "AMD"),
 ("Steam Deck GPU", 20, "AMD"),
 ("Radeon Vega 11", 14, "AMD"), ("Radeon Vega 10", 13, "AMD"), ("Radeon Vega 8", 11, "AMD"), ("Radeon Vega 7", 10, "AMD"), ("Radeon Vega 6", 8, "AMD"),
 ("Radeon Vega 3", 5, "AMD"),
 ("Arc 140V (Lunar Lake)", 35, "Intel"), ("Arc 130V (Lunar Lake)", 29, "Intel"), ("Arc 140T", 35, "Intel"),
 ("Arc 130T", 29, "Intel"), ("Arc Graphics (Core Ultra)", 28, "Intel"), ("Iris Xe", 12, "Intel"),
 ("Iris Plus", 7, "Intel"), ("UHD 770", 9, "Intel"), ("UHD 750", 7, "Intel"), ("UHD 730", 5, "Intel"),
 ("UHD 630", 5, "Intel"), ("UHD 620", 4, "Intel"), ("UHD 600", 2, "Intel"), ("HD 630", 5, "Intel"),
 ("HD 620", 4, "Intel"), ("HD 530", 4, "Intel"), ("HD 520", 3, "Intel"), ("HD 6000", 3, "Intel"),
 ("HD 5500", 2.5, "Intel"), ("HD 4600", 3, "Intel"), ("HD 4400", 2, "Intel"), ("HD 4000", 2, "Intel"),
 ("HD 3000", 1, "Intel"), ("HD 2500", 1, "Intel"),
]
INTEL_GPU = [("Arc B580", 110, 12), ("Arc B570", 95, 10), ("Arc A770 16GB", 96, 16), ("Arc A770 8GB", 94, 8), ("Arc A750", 88, 8),
             ("Arc A580", 80, 8), ("Arc A380", 35, 6), ("Arc A310", 25, 4)]
INTEL_LAPTOP_GPU = [("Arc A770M", 70, 16, 150), ("Arc A730M", 60, 12, 120), ("Arc A570M", 50, 8, 95),
                    ("Arc A550M", 40, 8, 80), ("Arc A370M", 25, 4, 50), ("Arc A350M", 15, 4, 35)]


ESKI_ADLAR = {
 "RTX 4060 Ti": "RTX 4060 Ti 8GB", "RTX 3080": "RTX 3080 10GB", "RTX 3060": "RTX 3060 12GB", "RTX 3050": "RTX 3050 8GB",
 "RTX 2060": "RTX 2060 6GB", "GTX 1060": "GTX 1060 6GB", "GTX 1050": "GTX 1050 2GB", "GTX 960": "GTX 960 2GB",
 "GTX 750 Ti": "GTX 750 Ti 2GB", "GTX 780": "GTX 780 3GB", "GTX 770": "GTX 770 2GB", "GTX 760": "GTX 760 2GB",
 "GT 730": "GT 730 2GB", "GTX 680": "GTX 680 2GB", "GTX 670": "GTX 670 2GB", "GTX 660": "GTX 660 2GB", "GTX 580": "GTX 580 1.5GB",
 "RTX 3080 Laptop": "RTX 3080 Laptop 8GB", "RTX 3050 Laptop": "RTX 3050 Laptop 4GB", "RTX 3050 6GB Laptop": "RTX 3050 Laptop 6GB",
 "GTX 1060 Laptop": "GTX 1060 Laptop 6GB", "GTX 1050 Laptop": "GTX 1050 Laptop 2GB", "GTX 960M": "GTX 960M 2GB",
 "RX 6500 XT": "RX 6500 XT 4GB", "RX 5500 XT": "RX 5500 XT 8GB", "RX 580": "RX 580 8GB", "RX 570": "RX 570 4GB",
 "RX 560": "RX 560 4GB", "RX 550": "RX 550 2GB", "RX 480": "RX 480 8GB", "RX 470": "RX 470 4GB", "RX 460": "RX 460 2GB",
 "R9 380": "R9 380 4GB", "R9 290X": "R9 290X 4GB", "R9 270X": "R9 270X 2GB", "R7 370": "R7 370 2GB", "HD 7970": "HD 7970 3GB",
 "HD 7850": "HD 7850 2GB", "Arc A770": "Arc A770 16GB",
 "GeForce 210": "GT 210",  # Windows bu kartı "NVIDIA GeForce 210" diye bildirir
}


def _windows_adi(g):
    """Windows'un bildirdiği ad: "NVIDIA GeForce MX450", "AMD Radeon RX 6600M", "Intel(R) Arc(TM) A370M Graphics".
    Bellek sürümü ("2GB") adda geçmez."""
    ad = re.sub(r" [\d.]+GB$", "", g["ad"])
    if g["marka"] == "Intel":
        return f"Intel(R) {ad.replace('Arc ', 'Arc(TM) ')} Graphics"
    return f"NVIDIA GeForce {ad}" if g["marka"] == "NVIDIA" else f"AMD Radeon {ad.removeprefix('Radeon ')}"


def _amd_adlari_oku():
    """data/amd_adlari.json -> {işlemci: [Windows adı]}"""
    yol = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "amd_adlari.json")
    with open(yol, encoding="utf-8") as f:
        t = json.load(f)
    adlar = {ad: list(l) for ad, l in t["tam_ad"].items()}
    for bolum in ("gorulen", "turetilen"):
        for ek, islemciler in t[bolum].items():
            # "w/ Radeon 780M Graphics" ile "w/ Radeon 890M": Windows ikisini de yazabiliyor
            kisa = ek.removesuffix(" Graphics")
            ekler = [ek] if not re.fullmatch(r"w/ Radeon \d+[MS]", kisa) else [kisa, f"{kisa} Graphics"]
            for ad in islemciler:
                adlar.setdefault(ad, []).extend(f"{ad} {e}" for e in ekler)
    return adlar


AMD_ADLARI = _amd_adlari_oku()


def amd_adlari(ad):
    """AMD işlemcinin, uygulamanın kendiliğinden tanıyamadığı Windows adları ("AMD FX-8350 Eight-Core Processor"). Yalnız
    doğrulanmış tablodan (data/amd_adlari.json); tabloda olmayan işlemciye ad uydurulmaz."""
    return AMD_ADLARI.get(ad, [])


def eski_adlar(gpular, cpular=()):
    """Uygulamaya giden "eskiAdlar": ESKI_ADLAR + yeni parçaların "diger_adlar"ı + adında "Laptop" geçmeyen laptop
    kartlarının Windows adı + AMD işlemcilerin Windows adları. Uygulama "Laptop" yazmayan adı masaüstü sayar; bu kartları
    ve "w/ Radeon 780M Graphics", "Eight-Core Processor" gibi ekli işlemcileri yalnız buradan bulur."""
    y = yeni_parcalar()
    eski = {**ESKI_ADLAR, **{d if d != p["ad"] else f"{p['marka']} {d}": p["ad"]
                             for t in ("gpu", "cpu") for p in y.get(t, []) for d in p.get("diger_adlar", [])}}
    surumler = {}
    for g in gpular:
        if g["laptop"] and not g.get("dahili") and "laptop" not in g["ad"].lower():
            surumler.setdefault(_windows_adi(g), []).append(g)
    hedefler = set(eski.values())
    for ad, l in surumler.items():
        if not hedefler & {g["ad"] for g in l}:      # elle ya da "diger_adlar" ile zaten bağlı
            eski[ad] = next((g for g in l if g.get("yaygin")), l[0])["ad"]
    for c in cpular:
        for ad in amd_adlari(c["ad"]):
            eski.setdefault(ad, c["ad"])
    return eski


def yeni_parcalar():
    """data/yeni_parcalar.json (haftalık kontrolün, elle ya da parça isteğiyle eklenenler). Yoksa boş."""
    yol = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "yeni_parcalar.json")
    if not os.path.exists(yol):
        return {"gpu": [], "cpu": []}
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


def _uygulama_kaydi(p, gpu):
    """yeni_parcalar.json'daki bir kaydı uygulamanın parça biçimine çevirir (ek bilgiler atılır)."""
    k = {"ad": p["ad"], "marka": p["marka"], "puan": p["puan"], "laptop": bool(p.get("laptop"))}
    if gpu:
        k["vram"] = p.get("vram", 0)
        if p.get("dahili"):
            k["dahili"] = True
    if p.get("watt"):
        k["watt"] = p["watt"]
    return k


def _yenileri_ekle(out, kayitlar, gpu):
    """Yeni parçaları listeye ekler. Aynı adda parça varsa puanını (düzeltme) günceller."""
    sira = {x["ad"]: i for i, x in enumerate(out)}
    for p in kayitlar:
        k = _uygulama_kaydi(p, gpu)
        if k["ad"] in sira:
            out[sira[k["ad"]]].update(k)
        else:
            # Yeniler listenin başına (en güncel parçalar üstte); markasının en zayıfı olan eski parça (ör. GT 210) o
            # markanın aynı türdeki parçalarının sonuna. Parça isteğiyle katalogdan gelen (çoğu eski) parça, aynı türde
            # ondan zayıf olmayan son parçanın arkasına
            ayni = [i for i, x in enumerate(out) if (x["marka"], x["laptop"]) == (k["marka"], k["laptop"])
                    and bool(x.get("dahili")) == bool(p.get("katalog") and k.get("dahili"))]
            if p.get("katalog") and ayni:
                guclu = [i for i in ayni if out[i]["puan"] >= k["puan"]]
                yer = guclu[-1] + 1 if guclu else ayni[0]
            else:
                yer = ayni[-1] + 1 if ayni and k["puan"] < min(out[i]["puan"] for i in ayni) else 0
            out.insert(yer, k)
            sira = {x["ad"]: i for i, x in enumerate(out)}
    return out


def gpular():
    out = []
    for ad, p, v in NV_MASAUSTU:
        out.append({"ad": ad, "marka": "NVIDIA", "puan": p, "vram": v, "laptop": False})
    for ad, p, v, w in NV_LAPTOP:
        out.append({"ad": ad, "marka": "NVIDIA", "puan": p, "vram": v, "laptop": True, "watt": w})
    for ad, p, v in AMD_MASAUSTU:
        out.append({"ad": ad, "marka": "AMD", "puan": p, "vram": v, "laptop": False})
    for ad, p, v, w in AMD_LAPTOP:
        out.append({"ad": ad, "marka": "AMD", "puan": p, "vram": v, "laptop": True, "watt": w})
    for ad, p, v in INTEL_GPU:
        out.append({"ad": ad, "marka": "Intel", "puan": p, "vram": v, "laptop": False})
    for ad, p, v, w in INTEL_LAPTOP_GPU:
        out.append({"ad": ad, "marka": "Intel", "puan": p, "vram": v, "laptop": True, "watt": w})
    for ad, p, m in DAHILI:
        out.append({"ad": ad, "marka": m, "puan": p, "vram": 0, "laptop": False, "dahili": True})
    out = _yenileri_ekle(out, yeni_parcalar().get("gpu", []), True)
    for g in out:
        if g["ad"] in WATT_TAVANLI:
            g["wattTavan"] = g["watt"]
    return out


# =====================================================================  İŞLEMCİLER
INTEL_NESIL = {  # nesil: modeller (masaüstü)
 2: "i3-2100 i3-2120 i3-2130 i5-2300 i5-2310 i5-2320 i5-2400 i5-2500 i5-2500K i7-2600 i7-2600K i7-2700K",
 3: "i3-3220 i3-3240 i5-3330 i5-3340 i5-3350P i5-3450 i5-3470 i5-3570 i5-3570K i7-3770 i7-3770K",
 4: "i3-4130 i3-4150 i3-4160 i3-4170 i3-4330 i5-4430 i5-4440 i5-4460 i5-4570 i5-4590 i5-4670 i5-4670K i5-4690 i5-4690K i7-4770 i7-4770K i7-4790 i7-4790K",
 5: "i5-5675C i7-5775C",
 6: "i3-6100 i3-6300 i5-6400 i5-6500 i5-6600 i5-6600K i7-6700 i7-6700K",
 7: "i3-7100 i3-7300 i3-7350K i5-7400 i5-7500 i5-7600 i5-7600K i7-7700 i7-7700K",
 8: "i3-8100 i3-8300 i3-8350K i5-8400 i5-8500 i5-8600 i5-8600K i7-8700 i7-8700K i7-8086K",
 9: "i3-9100 i3-9100F i5-9400 i5-9400F i5-9500 i5-9600 i5-9600K i5-9600KF i7-9700 i7-9700F i7-9700K i7-9700KF i9-9900 i9-9900K i9-9900KF i9-9900KS",
 10: "i3-10100 i3-10100F i3-10105F i3-10300 i3-10320 i5-10400 i5-10400F i5-10500 i5-10600 i5-10600K i5-10600KF i7-10700 i7-10700F i7-10700K i7-10700KF i9-10850K i9-10900 i9-10900F i9-10900K i9-10900KF",
 11: "i5-11400 i5-11400F i5-11500 i5-11600 i5-11600K i5-11600KF i7-11700 i7-11700F i7-11700K i7-11700KF i9-11900 i9-11900K i9-11900KF",
 12: "i3-12100 i3-12100F i3-12300 i5-12400 i5-12400F i5-12490F i5-12500 i5-12600 i5-12600K i5-12600KF i7-12700 i7-12700F i7-12700K i7-12700KF i9-12900 i9-12900F i9-12900K i9-12900KF i9-12900KS",
 13: "i3-13100 i3-13100F i5-13400 i5-13400F i5-13490F i5-13500 i5-13600 i5-13600K i5-13600KF i7-13700 i7-13700F i7-13700K i7-13700KF i7-13790F i9-13900 i9-13900F i9-13900K i9-13900KF i9-13900KS",
 14: "i3-14100 i3-14100F i5-14400 i5-14400F i5-14490F i5-14500 i5-14600 i5-14600K i5-14600KF i7-14700 i7-14700F i7-14700K i7-14700KF i7-14790F i9-14900 i9-14900F i9-14900K i9-14900KF i9-14900KS",
}
INTEL_LAPTOP = ("i7-4700HQ i7-4710HQ i7-4720HQ i5-6300HQ i7-6700HQ i5-6200U i7-6500U i5-7200U i7-7500U "
                "i5-8250U i7-8550U i5-8265U i7-8565U i5-1035G1 i7-1065G7 i3-1115G4 i5-1155G7 i7-1185G7 "
                "i5-11300H i5-11320H i7-11370H i7-11600H i7-10875H i5-9300HF i7-9750HF "
                "i3-1215U i5-1240P i7-1260P i5-12450HX i7-12800H i7-12800HX i3-1315U i5-1340P i7-1360P "
                "i5-13500HX i7-13800H i9-13950HX i5-14500HX "
                "i5-7300HQ i7-7700HQ i5-8300H i7-8750H i5-9300H i7-9750H i9-9880H "
                "i5-10300H i5-10500H i7-10750H i7-10870H i9-10885H i5-10210U i7-10510U "
                "i5-11260H i5-11400H i7-11800H i9-11900H i5-1135G7 i7-1165G7 "
                "i5-12450H i5-12500H i7-12650H i7-12700H i9-12900H i9-12900HX i5-1235U i7-1255U "
                "i5-13420H i5-13450HX i5-13500H i7-13620H i7-13650HX i7-13700H i9-13900H i9-13900HX i9-13980HX i5-1335U i7-1355U "
                "i5-14450HX i7-14650HX i7-14700HX i9-14900HX")
INTEL_ULTRA = [  # (ad, puan, laptop)
 ("Intel Core Ultra 9 285K", 152, False), ("Intel Core Ultra 9 285", 145, False),
 ("Intel Core Ultra 7 265K", 145, False), ("Intel Core Ultra 7 265KF", 145, False), ("Intel Core Ultra 7 265", 138, False),
 ("Intel Core Ultra 7 265F", 138, False), ("Intel Core Ultra 5 245K", 135, False), ("Intel Core Ultra 5 245KF", 135, False),
 ("Intel Core Ultra 5 235", 120, False), ("Intel Core Ultra 5 225", 115, False), ("Intel Core Ultra 5 225F", 115, False),
 ("Intel Core Ultra 9 275HX", 145, True), ("Intel Core Ultra 7 255HX", 135, True), ("Intel Core Ultra 7 255H", 112, True),
 ("Intel Core Ultra 5 225H", 100, True), ("Intel Core Ultra 9 185H", 110, True), ("Intel Core Ultra 7 155H", 105, True),
 ("Intel Core Ultra 5 125H", 95, True), ("Intel Core Ultra 7 258V", 95, True), ("Intel Core Ultra 5 226V", 85, True),
 ("Intel Core Ultra 9 285HX", 148, True), ("Intel Core Ultra 7 265HX", 138, True), ("Intel Core Ultra 5 245HX", 125, True),
 ("Intel Core Ultra 5 235HX", 120, True), ("Intel Core Ultra 9 285H", 118, True), ("Intel Core Ultra 7 265H", 114, True),
 ("Intel Core Ultra 5 235H", 103, True), ("Intel Core Ultra 7 165H", 108, True), ("Intel Core Ultra 5 135H", 97, True),
 ("Intel Core Ultra 7 165U", 76, True), ("Intel Core Ultra 7 155U", 75, True), ("Intel Core Ultra 5 135U", 72, True),
 ("Intel Core Ultra 5 125U", 70, True), ("Intel Core Ultra 9 288V", 98, True), ("Intel Core Ultra 7 268V", 96, True),
 ("Intel Core Ultra 7 266V", 94, True), ("Intel Core Ultra 7 256V", 92, True), ("Intel Core Ultra 5 236V", 86, True),
 ("Intel Core Ultra 5 228V", 84, True),
]
# Formüle uymayan diğer işlemciler — (ad, puan, laptop). Puan ölçeği: Ryzen 5 5600 = 100
EK_CPU = [
 # Intel "Core 5/7/9" (2025 sonrası laptoplar, Ultra olmayan)
 ("Intel Core 9 270H", 125, True), ("Intel Core 7 250H", 118, True), ("Intel Core 7 240H", 115, True),
 ("Intel Core 5 220H", 100, True), ("Intel Core 5 210H", 96, True), ("Intel Core 7 150U", 75, True), ("Intel Core 5 120U", 70, True),
 # Intel HEDT
 ("Intel Core i9-10900X", 80, False), ("Intel Core i9-7900X", 72, False), ("Intel Core i7-7820X", 68, False),
 ("Intel Core i7-6850K", 57, False), ("Intel Core i7-6800K", 55, False), ("Intel Core i7-5960X", 55, False),
 ("Intel Core i7-5820K", 52, False),
 # Intel Xeon (Türkiye'de yaygın X79/X99 kasaları dahil)
 ("Intel Xeon E5-2690 v4", 49, False), ("Intel Xeon E5-2680 v4", 47, False), ("Intel Xeon E5-2666 v3", 47, False),
 ("Intel Xeon E5-2678 v3", 45, False), ("Intel Xeon E5-2670 v3", 45, False), ("Intel Xeon E5-2697 v2", 38, False),
 ("Intel Xeon E5-2680 v2", 36, False), ("Intel Xeon E5-2650 v2", 34, False), ("Intel Xeon E3-1230 v5", 48, False),
 ("Intel Xeon E3-1245 v3", 43, False), ("Intel Xeon E3-1240 v3", 43, False), ("Intel Xeon E3-1231 v3", 42, False),
 ("Intel Xeon E3-1230 v3", 42, False), ("Intel Xeon E3-1240 v2", 36, False), ("Intel Xeon E3-1230 v2", 35, False),
 # Intel Pentium / Celeron
 ("Intel Pentium Gold G7400", 52, False), ("Intel Pentium Gold G6400", 42, False), ("Intel Pentium Gold G5400", 36, False),
 ("Intel Pentium G4560", 32, False), ("Intel Pentium G4400", 26, False), ("Intel Pentium G3258", 22, False),
 ("Intel Celeron G5905", 22, False), ("Intel Celeron G4900", 22, False),
 # Çok eski (oyun gereksinimlerinde sık geçenler)
 ("Intel Core i7-920", 22, False), ("Intel Core i5-750", 18, False), ("Intel Core 2 Quad Q9550", 16, False),
 ("Intel Core 2 Quad Q6600", 12, False), ("Intel Core 2 Duo E8400", 10, False),
 ("AMD Phenom II X6 1090T", 20, False), ("AMD Phenom II X4 965", 16, False), ("AMD Athlon II X4 640", 13, False),
 # AMD masaüstü (formül dışı)
 ("AMD Ryzen 7 9850X3D", 200, False), ("AMD Ryzen 5 7600X3D", 165, False), ("AMD Ryzen 5 7400F", 128, False),
 ("AMD Ryzen 7 8700F", 120, False), ("AMD Ryzen 5 8400F", 110, False), ("AMD Ryzen 9 5900XT", 113, False),
 ("AMD Ryzen 5 5500X3D", 120, False), ("AMD Ryzen 7 5800", 108, False), ("AMD Ryzen 5 5600XT", 104, False),
 ("AMD Ryzen 5 5600T", 102, False), ("AMD Ryzen 3 4100", 60, False), ("AMD Ryzen 5 2500X", 55, False),
 ("AMD Athlon 3000G", 27, False), ("AMD Athlon 200GE", 25, False), ("AMD A10-9700", 18, False),
 ("AMD A10-7850K", 17, False), ("AMD Athlon X4 860K", 17, False), ("AMD A8-7600", 14, False), ("AMD A6-7400K", 10, False),
 # AMD laptop
 ("AMD Ryzen 9 9955HX3D", 160, True), ("AMD Ryzen 9 9955HX", 150, True), ("AMD Ryzen 9 9850HX", 140, True),
 ("AMD Ryzen 9 8945HX", 142, True), ("AMD Ryzen 9 8940HX", 140, True), ("AMD Ryzen 7 7845HX", 135, True),
 ("AMD Ryzen 5 7745HX", 125, True), ("AMD Ryzen 9 8945HS", 110, True), ("AMD Ryzen 5 8640HS", 100, True),
 ("AMD Ryzen 7 8840U", 92, True), ("AMD Ryzen 5 8640U", 85, True), ("AMD Ryzen 5 8540U", 75, True),
 ("AMD Ryzen 7 7840U", 90, True), ("AMD Ryzen 5 7640U", 82, True), ("AMD Ryzen 7 7435HS", 80, True),
 ("AMD Ryzen 5 7235HS", 70, True), ("AMD Ryzen 7 7735U", 74, True), ("AMD Ryzen 5 7535U", 70, True),
 ("AMD Ryzen 5 7430U", 62, True), ("AMD Ryzen 3 7330U", 52, True),
 ("AMD Ryzen 9 6900HS", 88, True), ("AMD Ryzen 7 6800HS", 86, True), ("AMD Ryzen 7 6800U", 72, True), ("AMD Ryzen 5 6600U", 68, True),
 ("AMD Ryzen 9 5980HX", 88, True), ("AMD Ryzen 9 5900HS", 84, True), ("AMD Ryzen 7 5800HS", 80, True),
 ("AMD Ryzen 7 5800U", 70, True), ("AMD Ryzen 5 5625U", 66, True), ("AMD Ryzen 5 5600U", 66, True),
 ("AMD Ryzen 7 4800HS", 66, True), ("AMD Ryzen 7 4700U", 55, True), ("AMD Ryzen 5 4500U", 50, True),
 ("AMD Ryzen 7 3700U", 36, True), ("AMD Ryzen 5 3500U", 34, True),
 ("AMD Ryzen AI Max+ 395", 140, True), ("AMD Ryzen AI Max 390", 132, True), ("AMD Ryzen AI Max 385", 125, True),
 ("AMD Ryzen AI 9 HX 375", 126, True), ("AMD Ryzen AI 5 330", 85, True),
 # El konsolları
 ("AMD Ryzen Z2 Extreme", 105, True), ("AMD Ryzen Z1 Extreme", 100, True), ("AMD Ryzen Z2", 100, True),
 ("AMD Ryzen Z1", 70, True), ("AMD Ryzen Z2 Go", 70, True), ("Steam Deck APU", 45, True),
]
_I_BAZ = {2: 30, 3: 33, 4: 38, 5: 40, 6: 45, 7: 50, 8: 66, 9: 68, 10: 78, 11: 92, 12: 105, 13: 112, 14: 115}
_I_TABAN_SKU = {3: 100, 5: 400, 7: 700, 9: 900}
INTEL_OZEL = {"i7-8086K": 83}  # formülden sapan: model numarası (086) küçük diye 8700K'nın altında kalıyordu


def intel_puan(model):
    m = re.match(r"i([3579])-(\d{4,5})([A-Z0-9]*)", model)
    seviye, no, ek = int(m.group(1)), m.group(2), m.group(3)
    if len(no) == 5:
        nesil, sku = int(no[:2]), int(no[-3:])
    elif no[0] == "1":  # ince laptop serisi: i5-1135G7, i7-1255U
        nesil, sku = int(no[:2]), _I_TABAN_SKU[seviye]
    else:
        nesil, sku = int(no[0]), int(no[-3:])
    yeni = nesil >= 12
    carpan = {3: 0.82 if nesil >= 8 else 0.72, 5: 1.0, 7: 1.25 if yeni else 1.15, 9: 1.35 if yeni else 1.25}[seviye]
    p = _I_BAZ[nesil] * carpan
    p *= 1 + max(-0.08, min(0.12, (sku - _I_TABAN_SKU[seviye]) / 100 * 0.04))
    if "KS" in ek:
        p *= 1.12
    elif "K" in ek:
        p *= 1.08
    if ek.startswith("HX"):
        p *= 0.95
    elif ek.startswith("H"):
        p *= 0.85
    elif ek.startswith("P") and len(no) == 4 and no[0] == "1":  # i5-1240P gibi ince laptop serisi
        p *= 0.75
    elif ek.startswith("U") or ek.startswith("G"):
        p *= 0.6
    return round(p)


AMD_MASAUSTU_CPU = {
 1: "3 1200 3 1300X 5 1400 5 1500X 5 1600 5 1600X 7 1700 7 1700X 7 1800X",
 2: "3 2200G 5 2400G 5 2600 5 2600X 7 2700 7 2700X 5 1600AF",
 3: "3 3100 3 3200G 3 3300X 5 3400G 5 3500 5 3500X 5 3600 5 3600X 5 3600XT 7 3700X 7 3800X 7 3800XT 9 3900X 9 3950X",
 4: "5 4500 5 4600G 7 4700G",
 5: "5 5500 5 5600 5 5600X 5 5600G 5 5600GT 5 5600X3D 7 5700 7 5700G 7 5700X 7 5700X3D 7 5800X 7 5800X3D 9 5900X 9 5950X",
 7: "5 7500F 5 7600 5 7600X 7 7700 7 7700X 7 7800X3D 9 7900 9 7900X 9 7900X3D 9 7950X 9 7950X3D",
 8: "5 8500G 5 8600G 7 8700G",
 9: "5 9600 5 9600X 7 9700X 7 9800X3D 9 9900X 9 9900X3D 9 9950X 9 9950X3D",
}
AMD_LAPTOP_CPU = ("5 3550H 7 3750H 5 4600H 7 4800H 9 4900H 5 5500U 7 5700U 5 5600H 7 5800H 9 5900HX "
                  "5 6600H 7 6800H 9 6900HX 5 7520U 5 7530U 7 7730U 5 7535HS 7 7735HS 5 7640HS 7 7840HS 9 7940HS "
                  "9 7945HX 5 8645HS 7 8845HS")
AMD_OZEL = {  # formülden sapan bilinen modeller
 "AMD Ryzen 7 9800X3D": 195, "AMD Ryzen 9 9950X3D": 197, "AMD Ryzen 9 9900X3D": 185, "AMD Ryzen 7 7800X3D": 175,
 "AMD Ryzen 9 7950X3D": 178, "AMD Ryzen 9 7900X3D": 165, "AMD Ryzen 7 5800X3D": 140, "AMD Ryzen 7 5700X3D": 132,
 "AMD Ryzen 5 5600X3D": 130, "AMD Ryzen 5 1600AF": 62, "AMD Ryzen 9 7945HX": 140,
 "AMD Ryzen 5 7535HS": 86, "AMD Ryzen 7 7735HS": 95,
 # Ryzen 7000 laptop adlandırması: 7x20 = Zen 2, 7x30 = Zen 3 (formül hepsini Zen 4 sanıyordu)
 "AMD Ryzen 5 7520U": 40, "AMD Ryzen 5 7530U": 66, "AMD Ryzen 7 7730U": 70,
}
AMD_FX = [("AMD FX-9590", 36), ("AMD FX-9370", 35), ("AMD FX-8370", 34), ("AMD FX-8350", 33), ("AMD FX-8320", 30),
          ("AMD FX-8320E", 29), ("AMD FX-8150", 27), ("AMD FX-8120", 25), ("AMD FX-6350", 27), ("AMD FX-6300", 26),
          ("AMD FX-6100", 22), ("AMD FX-4350", 22), ("AMD FX-4300", 20), ("AMD FX-4100", 17)]
AMD_AI = [("AMD Ryzen AI 9 HX 370", 125), ("AMD Ryzen AI 9 365", 115), ("AMD Ryzen AI 7 350", 110), ("AMD Ryzen AI 5 340", 98)]
_R_BAZ = {1: 52, 2: 60, 3: 76, 4: 70, 5: 100, 6: 90, 7: 135, 8: 115, 9: 148}


def ryzen_puan(seviye, no, ek, laptop):
    nesil = int(no[0])
    p = _R_BAZ[nesil] * {3: 0.82, 5: 1.0, 7: 1.05, 9: 1.1}[seviye]
    if ek == "X":
        p *= 1.03
    elif ek == "XT":
        p *= 1.04
    elif ek.startswith("G") and nesil in (2, 3, 4, 5):
        p *= 0.9
    if laptop:
        p *= 0.65 if ek.startswith("U") else 0.86
    return round(p)


def cpular():
    out = []
    # Intel masaüstü (yeniden eskiye)
    for nesil in sorted(INTEL_NESIL, reverse=True):
        for m in INTEL_NESIL[nesil].split():
            out.append({"ad": f"Intel Core {m}", "marka": "Intel", "puan": INTEL_OZEL.get(m, intel_puan(m)), "laptop": False})
    masaustu_ultra = [{"ad": ad, "marka": "Intel", "puan": p, "laptop": False} for ad, p, lap in INTEL_ULTRA if not lap]
    out = masaustu_ultra + out
    out += [{"ad": ad, "marka": "Intel", "puan": p, "laptop": True} for ad, p, lap in INTEL_ULTRA if lap]
    for m in INTEL_LAPTOP.split():
        out.append({"ad": f"Intel Core {m}", "marka": "Intel", "puan": intel_puan(m), "laptop": True})
    # AMD
    for nesil in sorted(AMD_MASAUSTU_CPU, reverse=True):
        t = AMD_MASAUSTU_CPU[nesil].split()
        for s, model in zip(t[::2], t[1::2]):
            no, ek = re.match(r"(\d{4})(.*)", model).groups()
            ad = f"AMD Ryzen {s} {model}"
            out.append({"ad": ad, "marka": "AMD", "puan": AMD_OZEL.get(ad, ryzen_puan(int(s), no, ek, False)), "laptop": False})
    for ad, p in AMD_AI:
        out.append({"ad": ad, "marka": "AMD", "puan": p, "laptop": True})
    t = AMD_LAPTOP_CPU.split()
    for s, model in zip(t[::2], t[1::2]):
        no, ek = re.match(r"(\d{4})(.*)", model).groups()
        ad = f"AMD Ryzen {s} {model}"
        out.append({"ad": ad, "marka": "AMD", "puan": AMD_OZEL.get(ad, ryzen_puan(int(s), no, ek, True)), "laptop": True})
    for ad, p in AMD_FX:
        out.append({"ad": ad, "marka": "AMD", "puan": p, "laptop": False})
    for ad, p, lap in EK_CPU:
        out.append({"ad": ad, "marka": "AMD" if ad.startswith(("AMD", "Steam")) else "Intel", "puan": p, "laptop": lap})
    # Aynı ad iki kez eklenmesin
    gorulen, tekil = set(), []
    for c in out:
        if c["ad"] not in gorulen:
            gorulen.add(c["ad"])
            tekil.append(c)
    return _yenileri_ekle(tekil, yeni_parcalar().get("cpu", []), False)


# Ölçümle düzeltilen işlemci puanları (01.01.2027): 18 oyunda 137 satırlık işlemci testi (PurePC, ComputerBase, GamersNexus;
# RTX 4090 / 5090). Yalnız kullanıcının seçtiği işlemcinin puanıdır (olcum_puani_yaz). Oyun gereksinimlerindeki puan (cpular(),
# motor/parcalar.py onu okur) bilerek eski kalır: değişseydi bu işlemcileri anan oyunların tahmini herkes için kayardı.
ISLEMCI_OLCUM = {
 "AMD Ryzen 5 5500": 90,            # 6 oyunda 6 kez %7-14 düşük; çip 5600G ile aynı (16 MB L3, puanı 90)
 "Intel Core i5-14600K": 142, "Intel Core i5-14600KF": 142,   # 14 oyunun 13'ünde yüksek, ortanca +%13; testler DDR5-7200: farkın yarısı
 "Intel Core i5-13600K": 138, "Intel Core i5-13600KF": 138,   # ölçüm değil: 14600K ile neredeyse aynı çip, aradaki fark korundu
 "AMD Ryzen 5 3600": 79, "AMD Ryzen 5 3600X": 80, "AMD Ryzen 5 3600XT": 81,   # 3600: 8 oyunun 7'sinde yüksek, ortanca +%9
}


def olcum_puani_yaz(cpu_listesi):
    """Uygulamaya giden işlemci listesine ISLEMCI_OLCUM puanlarını yazar (kayıtlar yerinde değişir)."""
    eksik = set(ISLEMCI_OLCUM) - {c["ad"] for c in cpu_listesi}
    assert not eksik, f"Listede olmayan işlemci: {eksik}"
    for c in cpu_listesi:
        c["puan"] = ISLEMCI_OLCUM.get(c["ad"], c["puan"])


# Seçim listesinde en üstte gösterilen yaygın modeller (genel pazar bilgisine dayalı, yaklaşık)
YAYGIN_GPU = {
 "RTX 3060 12GB", "RTX 4060", "GTX 1650", "RTX 3050 8GB", "GTX 1660 Super", "RTX 2060 6GB", "RTX 3060 Ti",
 "RTX 4060 Ti 8GB", "RTX 3070", "RTX 4070", "RTX 4070 Super", "RTX 5060", "RTX 5070", "RX 6600", "RX 580 8GB",
 "RX 7600", "GTX 1060 6GB",
 "RTX 3050 Laptop 4GB", "RTX 4060 Laptop", "RTX 3060 Laptop", "RTX 4050 Laptop", "GTX 1650 Laptop",
 "RTX 2050 Laptop", "RTX 4070 Laptop", "RTX 5060 Laptop", "RTX 5070 Laptop",
 "Iris Xe", "UHD 620", "Radeon 780M", "Radeon 680M", "Radeon Vega 8",
}
YAYGIN_CPU = {
 "AMD Ryzen 5 5600", "AMD Ryzen 5 5600X", "AMD Ryzen 5 3600", "AMD Ryzen 5 7600", "AMD Ryzen 7 5700X",
 "AMD Ryzen 7 5800X3D", "AMD Ryzen 7 7800X3D", "AMD Ryzen 7 9800X3D", "Intel Core i5-12400F", "Intel Core i5-13400F",
 "Intel Core i5-10400F", "Intel Core i5-9400F", "Intel Core i5-14600K", "Intel Core i7-12700K", "Intel Core i3-12100F",
 "AMD Ryzen 5 7535HS", "AMD Ryzen 7 7735HS", "AMD Ryzen 5 5600H", "AMD Ryzen 7 5800H", "AMD Ryzen 7 8845HS",
 "Intel Core i5-12450H", "Intel Core i5-12500H", "Intel Core i7-12700H", "Intel Core i7-13620H",
 "Intel Core i5-11400H", "Intel Core i7-10750H", "Intel Core i5-1235U", "Intel Core i7-1255U",
}
# Yükseltme önerisinde kullanılan, yeni olarak satın alınabilecek masaüstü kartlar. 11 kart (RTX 4070 /
# 4070 Super, RX 7600 XT ve üstü, RX 6650 / 6750 XT, Arc A750) 22.12.2026'da önerilerden çıkarıldı; listeden seçilebilirler.
GUNCEL_GPU = {
 "RTX 5050", "RTX 5060", "RTX 5060 Ti 8GB", "RTX 5060 Ti 16GB", "RTX 5070", "RTX 5070 Ti", "RTX 5080", "RTX 5090",
 "RTX 4060", "RTX 4060 Ti 8GB", "RTX 3050 8GB", "RTX 3060 12GB",
 "RX 9060 XT 8GB", "RX 9060 XT 16GB", "RX 9070 GRE", "RX 9070", "RX 9070 XT", "RX 7600", "RX 6600",
 "Arc B570", "Arc B580",
}


def isaretle(gpu_listesi, cpu_listesi):
    for g in gpu_listesi:
        if g["ad"] in YAYGIN_GPU:
            g["yaygin"] = True
        if g["ad"] in GUNCEL_GPU:
            g["guncel"] = True
    for c in cpu_listesi:
        if c["ad"] in YAYGIN_CPU:
            c["yaygin"] = True
    eksik = (YAYGIN_GPU | GUNCEL_GPU) - {g["ad"] for g in gpu_listesi} | (YAYGIN_CPU - {c["ad"] for c in cpu_listesi})
    assert not eksik, f"Listede olmayan işaretli parça: {eksik}"


def dlss5_ekle(gpular):
    """RTX 50 serisi kartlara "dlss5Ms": DLSS 5'in 4K'daki kare başı maliyeti (ms). data/dlss5.json'dan;
    tabloda yoksa (laptoplar) puandan formülle. Uygulama: FPS = 1000 / (1000/FPS + ms x piksel/4K piksel)."""
    yol = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "dlss5.json")
    try:
        d = json.load(open(yol, encoding="utf-8"))
    except (OSError, ValueError):
        return
    tablo, f = d.get("ms_4k", {}), d.get("formul", {"a": 20515.3, "b": -1.381})
    for k in gpular:
        if k.get("marka") == "NVIDIA" and re.match(r"RTX 50\d0", k["ad"]):
            ms = tablo.get(k["ad"]) or f["a"] * k["puan"] ** f["b"]
            k["dlss5Ms"] = round(ms, 1)


def referans_sistem(cpu_adlari, yol=None):
    """Uygulamanın "Hangi kartla oynarım? > Yeni PC kuracağım" hesabındaki referans işlemciler ve RAM.
    data/site.json'dan (sitedeki kart sayfalarıyla aynı sistem). Dosya yoksa ya da işlemci listede yoksa None."""
    yol = yol or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "site.json")
    try:
        s = json.load(open(yol, encoding="utf-8"))
    except (OSError, ValueError):
        return None
    r = {"masaustu": s.get("islemci_masaustu"), "laptop": s.get("islemci_laptop")}
    if s.get("islemci_ust") and s.get("ust_kart_puani"):
        r["ust"], r["ustKartPuani"] = s["islemci_ust"], s["ust_kart_puani"]
    if isinstance(s.get("ram"), int):
        r["ram"] = s["ram"]
    eksik = [a for k, a in r.items() if k in ("masaustu", "laptop", "ust") and a not in cpu_adlari]
    if eksik:
        print(f"uyarı: site.json'daki referans işlemci parça listesinde yok: {eksik}")
        return None
    return r


def fk_ekle(gpular, fk):
    """25.12.2026+: isteğe bağlı "fk" (karma modelin kart düzeltmesi; motor/karma_model.py). Eski sürümler okumaz;
    puan ve gereksinim karşılaştırması değişmez. fk: {kart adı: çarpan} (data/karma_katsayilari.json "kart")."""
    for g in gpular:
        if g["ad"] in fk:
            g["fk"] = fk[g["ad"]]


def yaz(klasor=None, no_yol=None):
    """parcalar.json'u yazar (varsayılan: flutter/assets/data). Yazılan dosyanın yolunu döndürür.
    0.10.0+: her parçaya data/parca_no.json'dan kalıcı "no" eklenir (motor/parca_no.py)."""
    g, c = gpular(), cpular()
    olcum_puani_yaz(c)
    isaretle(g, c)
    for liste, tur in ((g, "GPU"), (c, "CPU")):
        adlar = [x["ad"] for x in liste]
        tekrar = {a for a in adlar if adlar.count(a) > 1}
        assert not tekrar, f"Tekrarlanan {tur}: {tekrar}"
    eski = eski_adlar(g, c)
    adlar = {x["ad"] for x in g + c}
    assert all(v in adlar for v in eski.values()), [v for v in eski.values() if v not in adlar]
    klasor = klasor or os.path.join(os.path.dirname(__file__), "..", "flutter", "assets", "data")
    os.makedirs(klasor, exist_ok=True)
    hedef = os.path.join(klasor, "parcalar.json")
    dlss5_ekle(g)
    fk_ekle(g, topluluk_kalibrasyon.karma_oku()["kart"])
    acilmama.parcalara_ekle(g, c)   # isteğe bağlı "nesil" ve "komut" (uygulama 0.12.3+)
    kart_ozellik.ekle(g)   # isteğe bağlı tdp / psu / pcie / surucu / teknoloji / fiyat (0.12.3+)
    yeni_no = parca_no.numarala(g, c, eski, no_yol or parca_no.DOSYA)
    if yeni_no:
        print(f"{yeni_no} parçaya yeni kalıcı numara verildi")
    with open(hedef, "w", encoding="utf-8") as f:
        veri = {"gpu": g, "cpu": c, "eskiAdlar": eski}
        ref = referans_sistem({x["ad"] for x in c})
        if ref:
            veri["referans"] = ref  # uygulama 0.10.0+ (eski sürümler bu alanı yok sayar)
        json.dump(veri, f, ensure_ascii=False, separators=(",", ":"))
    print(f"{len(g)} ekran kartı, {len(c)} işlemci yazıldı -> {os.path.abspath(hedef)}")
    return hedef


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(description="Uygulamanın parça listesini (parcalar.json) üretir")
    ap.add_argument("--cikti", help="parcalar.json bu klasöre yazılır (varsayılan: flutter/assets/data)")
    yaz(ap.parse_args().cikti)
