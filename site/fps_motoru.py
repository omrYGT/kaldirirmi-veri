"""
Uygulamadaki FPS motorunun (lib/motor/fps_motoru.dart, v0.3) birebir Python kopyası.
Web sitesindeki sayılar uygulamayla aynı çıksın diye sabitler ve adımlar Dart koduyla aynıdır.
Dart tarafında bir sabit değişirse burası da değişmeli (site/test_fps_motoru.py bunu kontrol eder).

Kalibrasyon (yayin/oyunlar.json, isteğe bağlı): "k" ekran kartı tarafını çarpar. Gerçek ölçüm motorun işlemci
tavanını aştığında (motor/topluluk_kalibrasyon.py "kc") oyunda ayrıca "kalibrasyon": {"k", "kc", "guven", "aralik",
["haritalar"]} nesnesi olur; geçerliyse k, kc (işlemci tavanı çarpanı), güven, aralık ve harita katsayıları
ondan alınır (uygulama: Oyun.fromJson). Üst düzey k / guven bu oyunlarda kc'yi okumayan eski sürümler içindir.
k ya da kc varsa tahmin "kalibre" sayılır ve minimum gereksinim tabanı uygulanmaz (FpsMotoru.kaynak).
"""
import math

AYAR = {"dusuk": 1.5, "orta": 1.2, "yuksek": 1.0, "ultra": 0.83}
AYAR_SIRA = ["dusuk", "orta", "yuksek", "ultra"]
_US, _K_IKISI, _K_ONER, _K_MIN, _MAKS_ORAN, _BILGISIZ_GPU = 0.9, 46.0, 59.0, 31.0, 2.5, 4.0
_VRAM_MIN = {"ultra": 0.75, "yuksek": 0.85, "orta": 0.93, "dusuk": 1.0}
_VRAM_REC = {"ultra": 0.88, "yuksek": 0.95, "orta": 1.0, "dusuk": 1.0}


def _coz_carpani(coz):
    return 0.71 if coz == 1440 else 1.0


def _vram_eki(coz):
    return 0.5 if coz == 1440 else 0.0


def pc_olustur(gpu, cpu, ram=16, watt=None):
    """gpu/cpu: parcalar.json kayıtları. Laptop kartında watt verilirse puan (watt/kart watt)^0.33 ile ölçeklenir."""
    puan = gpu["puan"]
    if gpu.get("laptop") and watt and gpu.get("watt"):
        puan = puan * (watt / gpu["watt"]) ** 0.33
    return {"gpu": puan, "cpu": cpu["puan"], "ram": float(ram), "vram": float(gpu.get("vram") or 0)}


def _gereksinim(d):
    d = d or {}
    return {k: (float(d[k]) if d.get(k) is not None else None) for k in ("gpu", "cpu", "ram", "vram")}


def karsilar(pc, r):
    if not r or (r["gpu"] is None and r["cpu"] is None):
        return False
    if r["gpu"] is not None and pc["gpu"] < r["gpu"]:
        return False
    if r["cpu"] is not None and pc["cpu"] < r["cpu"]:
        return False
    if r["ram"] is not None and pc["ram"] < r["ram"]:
        return False
    if pc["vram"] > 0 and r["vram"] is not None and pc["vram"] < r["vram"]:
        return False
    return True


def _sayi(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _kal(o):
    """Geçerli "kalibrasyon" nesnesi ya da None. Dart Oyun.fromJson ile aynı kural: sözlük, k > 0 sayı ve
    1 <= kc <= 10 sayı; biri bozuksa nesnenin tamamı yok sayılır (üst düzey alanlar kullanılır)."""
    kal = o.get("kalibrasyon")
    if not isinstance(kal, dict):
        return None
    k, kc = kal.get("k"), kal.get("kc")
    if not (_sayi(k) and k > 0 and _sayi(kc) and 1 <= kc <= 10):
        return None
    return kal


def _k_degeri(o):
    kal = _kal(o)
    return float(kal["k"]) if kal else o.get("k")


def _kc_degeri(o):
    kal = _kal(o)
    return float(kal["kc"]) if kal else None


def guven(o):
    """Rozetin okuduğu güven sözlüğü (uygulama: Oyun.dogrulama): geçerli kalibrasyon nesnesindeki, yoksa üst düzey."""
    kal = _kal(o)
    if kal and isinstance(kal.get("guven"), dict):
        return kal["guven"]
    return o.get("guven")


def kaynak(o):
    """'kalibre' (gerçek ölçümden k ya da kc var) | 'gereksinim' (yalnızca sistem gereksinimlerinden)."""
    return "kalibre" if _k_degeri(o) is not None or _kc_degeri(o) is not None else "gereksinim"


def _ham(o, pc, ayar, coz):
    g, c, r = pc["gpu"], pc["cpu"], pc["ram"]
    mn = _gereksinim(o.get("min"))
    rec = _gereksinim(o.get("oner")) if o.get("oner") else None
    ek = o.get("ek") or {}
    ek_gpu, ek_tum = float(ek.get("gpu", 1.0)), float(ek.get("tum", 1.0))

    rec_gpu = rec["gpu"] if rec and (rec["gpu"] or 0) > 0 else None
    min_gpu = mn["gpu"] if (mn["gpu"] or 0) > 0 else None
    if rec_gpu is not None and min_gpu is not None:
        rec_s = min(rec_gpu, min_gpu * _MAKS_ORAN)
        gpu_fps = _K_IKISI * (g / rec_s) ** (_US / 2) * (g / min_gpu) ** (_US / 2)
    elif rec_gpu is not None:
        gpu_fps = _K_ONER * (g / rec_gpu) ** _US
    elif min_gpu is not None:
        gpu_fps = _K_MIN * (g / min_gpu) ** _US
    else:
        gpu_fps = _K_MIN * (g / _BILGISIZ_GPU) ** _US
    k = _k_degeri(o)
    gpu_fps *= (k if k is not None else 1.0) * ek_gpu * _coz_carpani(coz)

    cpu_tavan = None
    if rec and rec["cpu"] is not None and rec["cpu"] > 0:
        cpu_tavan = 100 * c / rec["cpu"]
    elif mn["cpu"] is not None and mn["cpu"] > 0:
        cpu_tavan = 60 * c / mn["cpu"]
    if cpu_tavan is not None:   # oyunun işlemci tavanı katsayısı (gerçek ölçüm tavanı aştıysa)
        cpu_tavan *= _kc_degeri(o) or 1.0

    fps = gpu_fps * AYAR[ayar]   # ölçekleme kapalı
    sinir = "gpu"
    if cpu_tavan is not None and fps > cpu_tavan:
        fps, sinir = cpu_tavan, "cpu"
    fps *= ek_tum

    hedef_ram = rec["ram"] if rec and rec["ram"] is not None else mn["ram"]
    if hedef_ram is not None and r < hedef_ram:
        if mn["ram"] is not None and r < mn["ram"]:
            fps *= 0.55
            sinir = "ram"
        else:
            fps *= 0.97 if r >= 16 else 0.88

    vram_az = False
    v = pc["vram"] - _vram_eki(coz)
    if pc["vram"] > 0:
        min_v, rec_v = mn["vram"], (rec["vram"] if rec else None)
        if min_v is not None and v < min_v:
            fps *= _VRAM_MIN[ayar]
            vram_az = ayar != "dusuk"
        elif rec_v is not None and v < rec_v:
            fps *= _VRAM_REC[ayar]
            vram_az = ayar in ("ultra", "yuksek")
    return fps, sinir, vram_az


def _kilit_degeri(o):
    kilit = o.get("fpsKilidi")
    if isinstance(kilit, (int, float)) and not isinstance(kilit, bool) and kilit > 0:
        return int(kilit)
    return None


def etkin_hedef(o, hedef=60):
    kilit = _kilit_degeri(o)
    return kilit if kilit is not None and kilit < hedef else hedef


def tahmin(o, pc, ayar="yuksek", coz=1080):
    """Uygulamadaki FpsMotoru.tahmin ile aynı (ölçekleme kapalı, kullanıcı düzeltmesi yok). -> (fps, sınırlayan)"""
    taban = 1.0
    if kaynak(o) == "gereksinim" and karsilar(pc, _gereksinim(o.get("min"))):
        dusuk = _ham(o, pc, "dusuk", 1080)[0]
        if 0 < dusuk < 30:
            taban = 30 / dusuk
    fps, sinir, _ = _ham(o, pc, ayar, coz)
    # Dart: (h.fps * carpan).round() — Dart round() yarıyı sıfırdan uzağa yuvarlar
    sonuc = max(1, min(999, int(math.floor(fps * taban + 0.5))))
    kilit = _kilit_degeri(o)
    if kilit is not None and sonuc > kilit:
        sonuc = kilit
    return sonuc, sinir


def rahat_esigi(hedef=60):
    return hedef * 55 / 60


def seviye(o, pc, hedef=60):
    """'ultra' | 'yuksek' | 'orta' | 'dusuk' | 'kaldirmaz' (uygulamadaki Seviye)"""
    h = etkin_hedef(o, hedef)
    f = {a: tahmin(o, pc, a)[0] for a in AYAR_SIRA}
    if f["ultra"] >= rahat_esigi(h):
        return "ultra"
    if f["yuksek"] >= rahat_esigi(h):
        return "yuksek"
    if f["orta"] >= h * 50 / 60:
        return "orta"
    if f["dusuk"] >= 28:
        return "dusuk"
    return "kaldirmaz"
