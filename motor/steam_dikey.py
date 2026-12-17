"""
Kaldırır Mı? – Dikey kapak (600x900) adresleri

Uygulama dikey kapağı varsayılan adresten alır:
  https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/<id>/library_600x900.jpg
Yeni Steam oyunlarında dosya karma (hash) içeren bir yolda durur; varsayılan adres ya açılmaz ya da Steam'in
boş yer tutucusunu (Battlefield 6'da 1.655 baytlık gri görsel) verir. Bu adım her Steam oyununun gerçek
library_capsule adresini Steam'in herkese açık uç noktasından (anahtar gerekmez, tek istekte 50 oyun) sorar:
  api.steampowered.com/IStoreBrowseService/GetItems/v1/?input_json=...  (data_request.include_assets)
    assets.asset_url_format: "steam/apps/2807960/${FILENAME}?t=1796745552"
    assets.library_capsule:  "5efba891.../library_capsule.jpg"   (varsayılanı kullanan oyunda "library_600x900.jpg")
Önbellek: data/steam_dikey.json -> {"oyunlar": {"2807960": {"tarih": "2026-12-12", "dikey": "https://...",
"steam": "farkli"}}}. "steam": "farkli" (karma yollu adres), "varsayilan" (varsayılan adres doğru) ya da "yok"
(Steam dikey kapak vermiyor: library_capsule yok ya da öğe başarısız; ör. Call of Duty: Black Ops 6). "steam"
alanı olmayan eski kayıt (17.12.2026 öncesi; varsayılanla yok ayırt edilmiyordu) hiç sorulmamış sayılır.
30 günde bir yenilenir, günde en fazla 300 oyun, popüler oyunlar önce (yenilemede de). Steam dışı (eksi
numaralı) oyunlar sorulmaz.
IGDB yedeği: "steam": "yok" olan oyunların dikey kapağı Günlük IGDB adımında (igdb_kapak.py, günde en fazla
IGDB_GUNLUK oyun, 30 günde bir) aranır: "igdb": "https://images.igdb.com/..." | null, "igdb_tarih".
Çıktı (motor/uygulama_verisi.py ekler): "dikey": Steam'in varsayılandan farklı adresi, yoksa IGDB kapağı.
Steam dışı oyunlarda uygulama_verisi kapakUrl'deki IGDB kapağını (dikey biçimli) "dikey" olarak yazar.
"""
import datetime
import json
import os
import time
import urllib.parse

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ONBELLEK = os.path.join(KOK, "data", "steam_dikey.json")
YENILEME_GUN = 30
GUNLUK_EN_FAZLA = 300
PAKET = 50
BEKLEME = 1.5
SURE_SINIRI = 3 * 60
STEAM_URL = "https://api.steampowered.com/IStoreBrowseService/GetItems/v1/?input_json={}"
VARSAYILAN_DOSYA = "library_600x900.jpg"
VARSAYILAN = "https://shared.cloudflare.steamstatic.com/store_item_assets/steam/apps/{}/library_600x900.jpg"
GORSEL_KOK = "https://shared.akamai.steamstatic.com/store_item_assets/"   # kapak düzeltmeleriyle aynı sunucu
IGDB_GUNLUK = 20      # Steam'de dikey kapağı olmayan oyunlardan günde en fazla bu kadarı IGDB'de aranır
IGDB_KAPAK = "https://images.igdb.com/igdb/image/upload/t_cover_big_2x/"


def istek_adresi(appidler):
    istek = {"ids": [{"appid": int(a)} for a in appidler],
             "context": {"language": "english", "country_code": "TR"},
             "data_request": {"include_assets": True}}
    return STEAM_URL.format(urllib.parse.quote(json.dumps(istek, separators=(",", ":"))))


def dikey_adresi(oge):
    """GetItems öğesinden gerçek dikey kapak adresi; varsayılanla aynıysa ya da yoksa None."""
    varliklar = oge.get("assets") if isinstance(oge.get("assets"), dict) else {}
    dosya, bicim = varliklar.get("library_capsule"), varliklar.get("asset_url_format")
    if not isinstance(dosya, str) or not dosya or not isinstance(bicim, str) or "${FILENAME}" not in bicim:
        return None
    if dosya == VARSAYILAN_DOSYA:
        return None
    return GORSEL_KOK + bicim.replace("${FILENAME}", dosya)


def steam_durumu(oge):
    """GetItems öğesi -> "farkli" | "varsayilan" | "yok" (Steam'de dikey kapak yok)."""
    if oge.get("success") != 1:
        return "yok"
    if dikey_adresi(oge):
        return "farkli"
    varliklar = oge.get("assets") if isinstance(oge.get("assets"), dict) else {}
    return "varsayilan" if varliklar.get("library_capsule") == VARSAYILAN_DOSYA else "yok"


def toplu_sor(appidler, indir):
    """{appid: (adres | None, steam_durumu)}; yanıt okunamazsa None. Yanıtta olmayan oyun sonuçta olmaz (sonra
    yeniden sorulur)."""
    veri = indir(istek_adresi(appidler))
    ogeler = ((veri or {}).get("response") or {}).get("store_items") if isinstance(veri, dict) else None
    if not isinstance(ogeler, list):
        return None
    istenen = {int(a) for a in appidler}
    return {o["id"]: ((dikey_adresi(o) if o.get("success") == 1 else None), steam_durumu(o))
            for o in ogeler if isinstance(o, dict) and o.get("id") in istenen}


def oku(yol=ONBELLEK):
    try:
        with open(yol, encoding="utf-8") as f:
            veri = json.load(f)
    except (OSError, ValueError):
        veri = {}
    if not isinstance(veri, dict):
        veri = {}
    for alan in ("oyunlar", "gun"):
        if not isinstance(veri.get(alan), dict):
            veri[alan] = {}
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
    """Önce hiç sorulmamışlar ("steam" alanı olmayan eski kayıtlar dahil), sonra 30 günü geçenler; ikisinde de
    verilen sırayla (popüler önce)."""
    yeni, eski = [], []
    for a in dict.fromkeys(appidler):
        if not isinstance(a, int) or isinstance(a, bool) or a <= 0:
            continue
        kayit = onbellek["oyunlar"].get(str(a))
        yas = _yas(kayit, bugun) if isinstance(kayit, dict) and kayit.get("steam") else None
        if yas is None:
            yeni.append(a)
        elif yas >= YENILEME_GUN:
            eski.append(a)
    return yeni + eski


def guncelle(appidler, bugun, indir, yol=ONBELLEK, bekle=time.sleep, saat=time.monotonic,
             en_fazla=GUNLUK_EN_FAZLA, sure_siniri=SURE_SINIRI):
    """Döndürür: {"sorulan", "yeni", "hata", "bekleyen", "farkli"} (farkli: önbellekte varsayılandan farklı adresi
    olan oyun sayısı). Günlük sayaç önbellekte (iş günde iki kez çalışır)."""
    veri = oku(yol)
    if veri["gun"].get("tarih") != bugun:
        veri["gun"] = {"tarih": bugun, "sayi": 0}
    liste = sorulacaklar(appidler, veri, bugun)
    sonuc = {"sorulan": 0, "yeni": 0, "hata": 0, "bekleyen": len(liste)}
    liste = liste[:max(0, en_fazla - veri["gun"].get("sayi", 0))]
    basla = saat()
    for i in range(0, len(liste), PAKET):
        if saat() - basla > sure_siniri:
            break
        if i:
            bekle(BEKLEME)
        paket = liste[i:i + PAKET]
        try:
            gelen = toplu_sor(paket, indir) or {}
        except Exception:  # noqa: BLE001 - bir paketin hatası diğerlerini durdurmamalı
            gelen = {}
        sonuc["sorulan"] += len(paket)
        veri["gun"]["sayi"] = veri["gun"].get("sayi", 0) + len(paket)
        for a in paket:
            if a not in gelen:
                sonuc["hata"] += 1
                continue
            adres, durum = gelen[a]
            kayit = veri["oyunlar"].get(str(a)) if isinstance(veri["oyunlar"].get(str(a)), dict) else {}
            yeni_kayit = {"tarih": bugun, "dikey": adres, "steam": durum}
            if durum == "yok":   # IGDB yedeği (igdb_kapak.py) korunur
                yeni_kayit.update({k: kayit[k] for k in ("igdb", "igdb_tarih") if k in kayit})
            veri["oyunlar"][str(a)] = yeni_kayit
            sonuc["yeni"] += 1
    sonuc["bekleyen"] -= sonuc["yeni"]
    sonuc["farkli"] = sum(1 for k in veri["oyunlar"].values() if isinstance(k, dict) and k.get("dikey"))
    sonuc["yok"] = sum(1 for k in veri["oyunlar"].values() if isinstance(k, dict) and k.get("steam") == "yok")
    sonuc["igdb"] = sum(1 for k in veri["oyunlar"].values() if isinstance(k, dict) and k.get("igdb"))
    yaz(veri, yol)
    return sonuc


def igdb_aranacaklar(oyunlar, bugun, yol=ONBELLEK, en_fazla=IGDB_GUNLUK):
    """IGDB'de dikey kapağı aranacak Steam oyunları {appid: ad}: Steam'de dikey kapak yok ("steam": "yok"), IGDB'de
    hiç aranmamış ya da 30 günü geçmiş. oyunlar: [(appid, ad)] popülerlik sırasıyla; en fazla en_fazla oyun."""
    onbellek = oku(yol)["oyunlar"]
    sonuc = {}
    for a, ad in oyunlar:
        k = onbellek.get(str(a))
        if not (isinstance(k, dict) and k.get("steam") == "yok" and ad):
            continue
        yas = _yas({"tarih": k.get("igdb_tarih")}, bugun) if k.get("igdb_tarih") else None
        if yas is None or yas >= YENILEME_GUN:
            sonuc[a] = ad
        if len(sonuc) >= en_fazla:
            break
    return sonuc


def igdb_yaz(bulunan, aranan, bugun, yol=ONBELLEK):
    """IGDB arama sonucunu önbelleğe yazar. bulunan: {"appid": {"kapak": adres}}; aranan: {appid: ad}."""
    veri = oku(yol)
    for a in aranan:
        k = veri["oyunlar"].get(str(a))
        if not isinstance(k, dict):
            continue
        adres = (bulunan.get(str(a)) or {}).get("kapak")
        k["igdb"] = adres if isinstance(adres, str) and adres.startswith(IGDB_KAPAK) else None
        k["igdb_tarih"] = bugun
    yaz(veri, yol)


def adresler(yol=ONBELLEK):
    """uygulama_verisi.py için: {"appid": "https://..."}: Steam'in varsayılandan farklı adresi, yoksa (Steam'de
    dikey kapak yoksa) IGDB kapağı."""
    sonuc = {}
    for a, k in oku(yol)["oyunlar"].items():
        if not isinstance(k, dict):
            continue
        if isinstance(k.get("dikey"), str) and k["dikey"].startswith("https://") and k["dikey"] != VARSAYILAN.format(a):
            sonuc[a] = k["dikey"]
        elif k.get("steam") == "yok" and isinstance(k.get("igdb"), str) and k["igdb"].startswith(IGDB_KAPAK):
            sonuc[a] = k["igdb"]
    return sonuc
