"""
Kaldırır Mı? - Topluluk kalibrasyonu
------------------------------------
Kullanıcıların "anonim olarak paylaş" açıkken gönderdiği FPS bildirimlerinden oyun katsayısı
(oyunlar.json'daki "k") üretir. Böylece bir kişinin telefondan ya da bilgisayardan bildirdiği FPS,
aynı oyunun herkesteki (her ekran kartı, her platform) tahminini düzeltir.

Nasıl çalışır:
  1. Supabase'deki "kalibrasyon_ozeti" fonksiyonu SADECE toplu veri verir: bir oyun + ekran kartı +
     ayar için en az 3 farklı cihazdan bildirim varsa, o grubun ortanca FPS'i, en sık işlemcisi,
     ortanca RAM'i ve watt'ı. Tek tek bildirimler ve cihaz kimlikleri buraya hiç gelmez.
  2. Her grup için uygulamanın FPS motorunun (Dart: lib/motor/fps_motoru.dart) Python kopyasıyla,
     oyun katsayısı OLMADAN 1080p tahmin hesaplanır. Ölçülen / tahmin = o grubun önerdiği katsayı.
     Sadece ekran kartının sınırladığı gruplar kullanılır (işlemci sınırlıysa katsayı anlamsız).
  3. Oyunun katsayısı, elle ölçülmüş katsayı (data/oyun_katsayilari.json) ön bilgi kabul edilerek
     cihaz sayısıyla ağırlıklı ortalanır. Az bildirim varken katsayı fazla oynamaz; bildirim arttıkça
     topluluğun ölçümü ağır basar. Sınırlar: 0.35 – 3.0.
Çıktı: data/topluluk_katsayilari.json  {"appid": {"k": 1.23, "cihaz": 7, "grup": 2}}
uygulama_verisi.py bu dosyadaki katsayıyı elle ölçülmüş olanın yerine kullanır.
"""
import json
import math
import os

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CIKTI = os.path.join(KOK, "data", "topluluk_katsayilari.json")
ELLE = os.path.join(KOK, "data", "oyun_katsayilari.json")

SINIR = (0.35, 3.0)
ORAN_SINIRI = (0.2, 5.0)     # bundan uç oranlar bozuk/şakadan bildirim sayılır, grup atlanır
ON_AGIRLIK_ELLE = 6          # elle ölçülmüş katsayı = 6 cihazlık bilgi
ON_AGIRLIK_YOK = 3           # ölçüm yoksa ön bilgi 1.0 = 3 cihazlık bilgi

# --- FPS motoru (fps_motoru.dart ile aynı; 1080p, ölçekleme kapalı) -----------------------------
AYAR = {"dusuk": 1.5, "orta": 1.2, "yuksek": 1.0, "ultra": 0.83}
VMIN = {"ultra": .75, "yuksek": .85, "orta": .93, "dusuk": 1.0}
VREC = {"ultra": .88, "yuksek": .95, "orta": 1.0, "dusuk": 1.0}
K_IKISI, K_ONER, K_MIN, BILGISIZ_GPU, US, MAKS_ORAN = 46.0, 59.0, 31.0, 4, 0.9, 2.5


def pc_olustur(gpu, cpu, ram, watt):
    g_puan = gpu["puan"]
    if gpu.get("laptop") and watt and gpu.get("watt"):
        g_puan = gpu["puan"] * (watt / gpu["watt"]) ** 0.33
    return {"g": g_puan, "c": cpu["puan"], "r": float(ram), "v": gpu.get("vram", 0) or 0}


def ham_tahmin(o, p, ayar):
    """Katsayısız tahmin ve sınırlayan ("GPU", "CPU", "RAM")."""
    rec = o.get("oner") or {}
    mn = o.get("min") or {}
    g = p["g"]
    rg = rec.get("gpu") if (rec.get("gpu") or 0) > 0 else None
    mg = mn.get("gpu") if (mn.get("gpu") or 0) > 0 else None
    if rg and mg:
        rs = min(rg, mg * MAKS_ORAN)
        gf = K_IKISI * (g / rs) ** (US / 2) * (g / mg) ** (US / 2)
    elif rg:
        gf = K_ONER * (g / rg) ** US
    elif mg:
        gf = K_MIN * (g / mg) ** US
    else:
        gf = K_MIN * (g / BILGISIZ_GPU) ** US
    ek = o.get("ek") or {}
    gf *= ek.get("gpu", 1.0)
    tavan = None
    if (rec.get("cpu") or 0) > 0:
        tavan = 100 * p["c"] / rec["cpu"]
    elif (mn.get("cpu") or 0) > 0:
        tavan = 60 * p["c"] / mn["cpu"]
    f = gf * AYAR[ayar]
    sin = "GPU"
    if tavan is not None and f > tavan:
        f, sin = tavan, "CPU"
    f *= ek.get("tum", 1.0)
    hedef = rec.get("ram") or mn.get("ram")
    if hedef and p["r"] < hedef:
        if mn.get("ram") and p["r"] < mn["ram"]:
            f *= 0.55
            sin = "RAM"
        else:
            f *= 0.97 if p["r"] >= 16 else 0.88
    v = p["v"]
    if v > 0:
        if mn.get("vram") and v < mn["vram"]:
            f *= VMIN[ayar]
        elif rec.get("vram") and v < rec["vram"]:
            f *= VREC[ayar]
    return f, sin


# --- Katsayı hesabı -----------------------------------------------------------------------------
def katsayilari_hesapla(gruplar, oyunlar, parcalar, elle):
    """gruplar: kalibrasyon_ozeti satırları. Dönüş: {appid: {"k", "cihaz", "grup"}}"""
    gpu = {g["ad"]: g for g in parcalar.get("gpu", [])}
    cpu = {c["ad"]: c for c in parcalar.get("cpu", [])}
    eski = parcalar.get("eskiAdlar", {}) or {}
    oyun = {o["id"]: o for o in oyunlar}
    toplam = {}  # appid -> [(log oran, cihaz)]
    for s in gruplar:
        try:
            o = oyun.get(int(s["oyun_id"]))
            g = gpu.get(eski.get(s["gpu"], s["gpu"]))
            c = cpu.get(eski.get(s["cpu"], s["cpu"]))
            ayar, fps, n = s["ayar"], float(s["fps"]), int(s["cihaz_sayisi"])
            ram = float(s.get("ram") or 16)
        except (KeyError, TypeError, ValueError):
            continue
        if not o or not g or not c or ayar not in AYAR or fps <= 0 or n < 3:
            continue
        tahmin, sin = ham_tahmin(o, pc_olustur(g, c, ram, s.get("gpu_watt")), ayar)
        if sin != "GPU" or tahmin <= 0:
            continue
        oran = fps / tahmin
        if not ORAN_SINIRI[0] <= oran <= ORAN_SINIRI[1]:
            continue
        toplam.setdefault(o["id"], []).append((math.log(oran), n))
    sonuc = {}
    for appid, liste in toplam.items():
        k0 = elle.get(str(appid))
        w0 = ON_AGIRLIK_ELLE if k0 else ON_AGIRLIK_YOK
        pay = w0 * math.log(k0 or 1.0) + sum(l * n for l, n in liste)
        cihaz = sum(n for _, n in liste)
        k = math.exp(pay / (w0 + cihaz))
        sonuc[str(appid)] = {"k": round(min(SINIR[1], max(SINIR[0], k)), 3), "cihaz": cihaz, "grup": len(liste)}
    return sonuc


def calistir(ozet_getir, yayin_klasoru, cikti=CIKTI):
    """ozet_getir(): Supabase'den grupları döndürür (olmazsa None). Özet sözlüğü döndürür."""
    gruplar = ozet_getir()
    if gruplar is None:
        return {"durum": "Supabase'e ulaşılamadı, eski katsayılar kullanıldı", "oyun": None}
    with open(os.path.join(yayin_klasoru, "oyunlar.json"), encoding="utf-8") as f:
        oyunlar = json.load(f)
    with open(os.path.join(yayin_klasoru, "parcalar.json"), encoding="utf-8") as f:
        parcalar = json.load(f)
    elle = json.load(open(ELLE, encoding="utf-8")) if os.path.exists(ELLE) else {}
    sonuc = katsayilari_hesapla(gruplar, oyunlar, parcalar, elle)
    eski = json.load(open(cikti, encoding="utf-8")) if os.path.exists(cikti) else None
    if sonuc != eski:
        with open(cikti, "w", encoding="utf-8") as f:
            json.dump(sonuc, f, indent=1, sort_keys=True)
    return {"durum": "tamam", "oyun": len(sonuc), "grup": len(gruplar)}


def katsayilar(yol=CIKTI):
    """uygulama_verisi.py için: {"appid": k}"""
    if not os.path.exists(yol):
        return {}
    try:
        return {a: v["k"] for a, v in json.load(open(yol, encoding="utf-8")).items()}
    except (OSError, ValueError, KeyError, TypeError):
        return {}
