"""
Kaldırır mı? – FPS tahmin modeli (v0.1)

Varsayımlar (kullanıcı verisiyle kalibre edilecek):
  * Önerilen sistem  -> 1080p Yüksek ayarda ~60 FPS
  * Minimum sistem   -> 1080p Düşük ayarda ~30 FPS
  * Ayar çarpanları (Yüksek = 1.0): Düşük 1.7, Orta 1.3, Ultra 0.8
  * GPU gücü ile FPS arası ilişki tam doğrusal değil (üs 0.9)
  * İşlemci bir FPS tavanı koyar; önerilen işlemci ~100 FPS tavanı demektir
"""

AYAR = {"Düşük": 1.7, "Orta": 1.3, "Yüksek": 1.0, "Ultra": 0.8}
# DLSS/FSR: sadece ekran kartı tarafını hızlandırır, işlemci tavanını değiştirmez.
# 1080p'de iç çözünürlük çok düştüğü için kazanç, 4K'daki kadar büyük değildir.
OLCEKLEME = {"Kapalı": 1.0, "Kalite": 1.3, "Dengeli": 1.4, "Performans": 1.5, "Ultra Performans": 1.55}
US = 0.9
REC_FPS, MIN_FPS = 60, 30
CPU_TAVAN_ONERILEN = 100


def tahmin(gereksinim_min, gereksinim_oner, pc, ayar="Yüksek", olcekleme="Kapalı", duzeltme=1.0):
    """gereksinim_*: parcalar.gereksinim_cozumle() çıktısı. pc: {'gpu':puan,'cpu':puan,'ram':GB}"""
    G, C, R = pc["gpu"], pc["cpu"], pc["ram"]
    rec, mn = gereksinim_oner or {}, gereksinim_min or {}
    # GPU tarafı: Yüksek ayardaki FPS
    if rec.get("gpu"):
        gpu_fps = REC_FPS * (G / rec["gpu"]) ** US
    elif mn.get("gpu"):
        gpu_fps = MIN_FPS * AYAR["Düşük"] ** -1 * (G / mn["gpu"]) ** US * AYAR["Düşük"] / AYAR["Düşük"]
        gpu_fps = MIN_FPS / AYAR["Düşük"] * (G / mn["gpu"]) ** US
    else:
        gpu_fps = None
    # CPU tavanı
    if rec.get("cpu"):
        cpu_tavan = CPU_TAVAN_ONERILEN * (C / rec["cpu"])
    elif mn.get("cpu"):
        cpu_tavan = CPU_TAVAN_ONERILEN * 0.6 * (C / mn["cpu"])
    else:
        cpu_tavan = None
    if gpu_fps is None:
        return None
    gpu_fps *= duzeltme  # oyuna özel kullanıcı verisinden gelen düzeltme
    fps = gpu_fps * AYAR[ayar] * OLCEKLEME[olcekleme]
    if cpu_tavan:
        fps = min(fps, cpu_tavan)
    # RAM cezası
    hedef_ram = rec.get("ram") or mn.get("ram")
    if hedef_ram and R < hedef_ram:
        fps *= 0.85 if (not mn.get("ram") or R >= mn["ram"]) else 0.55
    sinir = "işlemci" if cpu_tavan and gpu_fps * AYAR[ayar] * OLCEKLEME[olcekleme] > cpu_tavan else "ekran kartı"
    return {"fps": round(fps), "sinirlayan": sinir}


def oyun_duzeltmesi(raporlar, guven=3):
    """Kullanıcıların bildirdiği FPS'lerden oyuna özel düzeltme çarpanı.
    raporlar: [(gercek_fps, modelin_tahmini), ...]
    Az rapor varken 1.0'a yakın kalır (guven = kaç rapordan sonra yarı yarıya güvenileceği)."""
    if not raporlar:
        return 1.0
    oranlar = sorted(g / t for g, t in raporlar if t)
    medyan = oranlar[len(oranlar) // 2]
    n = len(oranlar)
    return 1.0 + (medyan - 1.0) * n / (n + guven)
