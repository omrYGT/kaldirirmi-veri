"""
Kaldırır mı? – Steam kullanıcı etiketleri (benzer oyun önerileri için)

Kaynak: SteamSpy appdetails (steamspy_istatistik.py'deki erişim: aynı indir() ve User-Agent)
  steamspy.com/api.php?request=appdetails&appid=<n>  ->  "tags": {"FPS": 92915, "Shooter": 66801, ...}
  (oy sayısına göre sıralı; etiketi olmayan oyunda boş liste gelir).
SteamSpy kuralı: saniyede en fazla 1 istek. Günde en fazla 300 oyun sorulur, bir oyun 30 günde bir yenilenir;
önce hiç sorulmamış oyunlar (bugün eklenenler başta), sonra 30 günü geçenler (en eskisi önce).
Önbellek: data/steam_etiket.json -> {"oyunlar": {"730": {"tarih": "2026-12-12", "etiket": ["FPS", ...]}},
"gun": {"tarih", "sayi"}}. Önbellekte ilk 20 etiketin adı durur (oy sayısı yok); kara liste ve ilk 8 seçimi
çıktıda yapılır, böylece kara liste değişince yeniden sormak gerekmez.
Steam dışı oyunlar (eksi numaralı) hiç sorulmaz: etiketleri data/elle_oyunlar.json'da "etiket" alanında elle yazılır.
Çıktı (motor/uygulama_verisi.py ekler): "etiket": ["fps", "shooter", "tactical", ...] (kısa İngilizce anahtarlar)
"""
import datetime
import json
import os
import re
import sys
import time

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ONBELLEK = os.path.join(KOK, "data", "steam_etiket.json")
YENILEME_GUN = 30
BOS_YENILEME_GUN = 7       # SteamSpy'da etiketi boş dönen (çoğu yeni) oyun daha erken yeniden sorulur
GUNLUK_EN_FAZLA = 300
BEKLEME = 1.1             # SteamSpy appdetails: saniyede en fazla 1 istek
SURE_SINIRI = 6 * 60      # günlük işin 30 dakikalık sınırı için bir çalıştırmada en fazla 6 dakika
SAKLANAN = 20             # önbellekte tutulan etiket sayısı
CIKTI_SAYISI = 8          # yayın dosyasına giden etiket sayısı
ADRES = "https://steamspy.com/api.php?request=appdetails&appid={}"

# Benzerlik için anlamsız genel etiketler (Steam'in etiket adlarıyla, büyük/küçük harf önemsiz): kalite övgüsü,
# Steam özellikleri, yaş içeriği, iş modeli ve neredeyse her oyunda olan çok geniş türler. Ayırt edici türler
# (RPG, Racing, FPS, Souls-like, Open World ...) ve hissi anlatanlar (Atmospheric, Horror, Co-op ...) kalır.
KARA_LISTE = {k.lower() for k in (
    "Singleplayer", "Multiplayer", "Great Soundtrack", "Good Soundtrack", "Soundtrack", "Free to Play", "Free",
    "Early Access", "Indie", "Action", "Adventure", "Casual", "Classic", "Cult Classic", "Masterpiece",
    "Addictive", "Beautiful", "Great Graphics", "Epic", "Replay Value", "Moddable", "Controller",
    "Steam Achievements", "Steam Trading Cards", "Steam Workshop", "Remake", "Remaster", "Sequel",
    "Mature", "Nudity", "Sexual Content", "Violent", "Gore", "Blood", "Profile Features Limited",
    "Software", "Utilities", "Benchmark", "Great for Beginners", "Family Friendly", "Short", "3D", "2D",
    "Colorful", "Stylized", "Cartoony",
)}


def anahtar(ad):
    """Steam etiket adından kısa İngilizce anahtar: "Open World" -> "open_world", "Souls-like" -> "souls_like"."""
    s = str(ad).lower().replace("&", " and ").replace("'", "")
    return re.sub(r"[^a-z0-9]+", "_", s).strip("_")


def secilen(etiketler, sayi=CIKTI_SAYISI):
    """Oy sırasındaki etiket adlarından kara listede olmayan ilk `sayi` tanesinin anahtarı (tekrarsız)."""
    sonuc = []
    for ad in etiketler or []:
        if not isinstance(ad, str) or ad.lower() in KARA_LISTE:
            continue
        k = anahtar(ad)
        if k and k not in sonuc:
            sonuc.append(k)
        if len(sonuc) >= sayi:
            break
    return sonuc


def yanit_etiketleri(veri):
    """appdetails yanıtından oy sayısına göre sıralı etiket adları (ilk SAKLANAN). Yanıt okunamazsa None."""
    if not isinstance(veri, dict) or "tags" not in veri:
        return None
    t = veri["tags"]
    if isinstance(t, list):            # etiketi olmayan oyun: []
        return []
    if not isinstance(t, dict):
        return None
    oylar = [(ad, o) for ad, o in t.items() if isinstance(ad, str) and isinstance(o, (int, float))]
    oylar.sort(key=lambda x: -x[1])    # sıralı gelir ama güvenmeyelim (eşitlikte gelen sıra korunur)
    return [ad for ad, _ in oylar[:SAKLANAN]]


def oku(yol=ONBELLEK):
    try:
        with open(yol, encoding="utf-8") as f:
            veri = json.load(f)
    except (OSError, ValueError):
        veri = {}
    if not isinstance(veri, dict):
        veri = {}
    if not isinstance(veri.get("oyunlar"), dict):
        veri["oyunlar"] = {}
    if not isinstance(veri.get("gun"), dict):
        veri["gun"] = {}
    return veri


def yaz(veri, yol=ONBELLEK):
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=1, sort_keys=True)


def _yas(kayit, bugun):
    try:
        return (datetime.date.fromisoformat(bugun) - datetime.date.fromisoformat(kayit["tarih"])).days
    except (KeyError, TypeError, ValueError):
        return None


def sorulacaklar(appidler, onbellek, bugun):
    """Önce hiç sorulmamışlar (verilen sırayla: çağıran yeni oyunları başa koyar), sonra 30 günü (etiketi boşsa 7 günü)
    geçenler (en eskisi önce). Steam dışı (eksi / sıfır numaralı) oyunlar atlanır."""
    yeni, eski = [], []
    for a in dict.fromkeys(appidler):
        if not isinstance(a, int) or isinstance(a, bool) or a <= 0:
            continue
        kayit = onbellek["oyunlar"].get(str(a))
        yas = _yas(kayit, bugun) if isinstance(kayit, dict) else None
        if yas is None:
            yeni.append(a)
        elif yas >= (YENILEME_GUN if kayit.get("etiket") else BOS_YENILEME_GUN):
            eski.append((kayit["tarih"], a))
    return yeni + [a for _, a in sorted(eski)]


def _steamspy_indir(url):
    """steamspy_istatistik.py'deki erişim (aynı User-Agent); tek deneme: hata olursa oyun yarın yeniden sorulur."""
    sys.path.insert(0, KOK)
    import steamspy_istatistik  # noqa: E402 - kökteki elle çalıştırılan betik
    return steamspy_istatistik.indir(url, deneme=1)


def guncelle(appidler, bugun, indir=None, yol=ONBELLEK, bekle=time.sleep, saat=time.monotonic,
             en_fazla=GUNLUK_EN_FAZLA, sure_siniri=SURE_SINIRI):
    """Önbelleği günceller; her istek arasında BEKLEME saniye. Günlük sayaç önbellekte (iş günde iki kez çalışır).
    Döndürür: {"sorulan": n, "yeni": n, "hata": n, "bekleyen": n} (bekleyen: bu çalıştırmadan sonra kalan)."""
    indir = indir or _steamspy_indir
    veri = oku(yol)
    if veri["gun"].get("tarih") != bugun:
        veri["gun"] = {"tarih": bugun, "sayi": 0}
    liste = sorulacaklar(appidler, veri, bugun)
    sonuc = {"sorulan": 0, "yeni": 0, "hata": 0, "bekleyen": len(liste)}
    hak = max(0, en_fazla - veri["gun"].get("sayi", 0))
    basla = saat()
    for i, appid in enumerate(liste[:hak]):
        if saat() - basla > sure_siniri:
            break
        if i:
            bekle(BEKLEME)
        try:
            etiketler = yanit_etiketleri(indir(ADRES.format(appid)))
        except Exception:  # noqa: BLE001 - tek oyunun hatası diğerlerini durdurmamalı
            etiketler = None
        sonuc["sorulan"] += 1
        veri["gun"]["sayi"] = veri["gun"].get("sayi", 0) + 1
        if etiketler is None:
            sonuc["hata"] += 1          # önbelleğe yazılmaz: sonraki çalıştırmada yeniden sorulur
            continue
        veri["oyunlar"][str(appid)] = {"tarih": bugun, "etiket": etiketler}
        sonuc["yeni"] += 1
    sonuc["bekleyen"] -= sonuc["yeni"]
    yaz(veri, yol)
    return sonuc


def tum_anahtarlar(yol=ONBELLEK):
    """rekabetci.py için: {"appid": {önbellekteki ilk SAKLANAN etiketin anahtarı}} (kara liste uygulanmaz:
    "competitive", "e_sports" de sayılır)."""
    sonuc = {}
    for a, k in oku(yol)["oyunlar"].items():
        if isinstance(k, dict) and isinstance(k.get("etiket"), list):
            s = {anahtar(x) for x in k["etiket"][:SAKLANAN] if isinstance(x, str)}
            s.discard("")
            if s:
                sonuc[a] = s
    return sonuc


def etiketler(yol=ONBELLEK):
    """uygulama_verisi.py için: {"appid": ["fps", "shooter", ...]} (boş olanlar yazılmaz)."""
    sonuc = {}
    for a, k in oku(yol)["oyunlar"].items():
        if isinstance(k, dict):
            s = secilen(k.get("etiket"))
            if s:
                sonuc[a] = s
    return sonuc
