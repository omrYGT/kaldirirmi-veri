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
Önbellek: data/steam_dikey.json -> {"oyunlar": {"2807960": {"tarih": "2026-12-12", "dikey": "https://..."}}}
("dikey": null -> varsayılan adres doğru ya da Steam dikey kapak vermiyor). 30 günde bir yenilenir, günde en fazla
300 oyun, popüler oyunlar önce. Steam dışı (eksi numaralı) oyunlar sorulmaz.
Çıktı (motor/uygulama_verisi.py ekler): yalnızca varsayılan adresten farklıysa "dikey": "https://..."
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


def toplu_sor(appidler, indir):
    """{appid: adres | None}; yanıt okunamazsa None. Yanıtta olmayan oyun sonuçta olmaz (sonra yeniden sorulur)."""
    veri = indir(istek_adresi(appidler))
    ogeler = ((veri or {}).get("response") or {}).get("store_items") if isinstance(veri, dict) else None
    if not isinstance(ogeler, list):
        return None
    istenen = {int(a) for a in appidler}
    return {o["id"]: (dikey_adresi(o) if o.get("success") == 1 else None)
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
    """Önce hiç sorulmamışlar (verilen sırayla: popüler önce), sonra 30 günü geçenler (en eskisi önce)."""
    yeni, eski = [], []
    for a in dict.fromkeys(appidler):
        if not isinstance(a, int) or isinstance(a, bool) or a <= 0:
            continue
        kayit = onbellek["oyunlar"].get(str(a))
        yas = _yas(kayit, bugun) if isinstance(kayit, dict) else None
        if yas is None:
            yeni.append(a)
        elif yas >= YENILEME_GUN:
            eski.append((kayit["tarih"], a))
    return yeni + [a for _, a in sorted(eski)]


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
            veri["oyunlar"][str(a)] = {"tarih": bugun, "dikey": gelen[a]}
            sonuc["yeni"] += 1
    sonuc["bekleyen"] -= sonuc["yeni"]
    sonuc["farkli"] = sum(1 for k in veri["oyunlar"].values() if isinstance(k, dict) and k.get("dikey"))
    yaz(veri, yol)
    return sonuc


def adresler(yol=ONBELLEK):
    """uygulama_verisi.py için: {"appid": "https://..."} (yalnız varsayılandan farklı olanlar)."""
    sonuc = {}
    for a, k in oku(yol)["oyunlar"].items():
        if isinstance(k, dict) and isinstance(k.get("dikey"), str) and k["dikey"].startswith("https://") \
                and k["dikey"] != VARSAYILAN.format(a):
            sonuc[a] = k["dikey"]
    return sonuc
