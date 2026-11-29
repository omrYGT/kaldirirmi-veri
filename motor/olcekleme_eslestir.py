"""Ölçekleme (DLSS / FSR / XeSS) destek listelerini uygulamadaki oyunlarla eşleştirir.

Girdi:
  data/olcekleme/amd_fsr.txt        AMD'nin resmî FSR listesi (ada göre)
  data/olcekleme/steamdb_dlss.txt   SteamDB'deki DLSS SDK listesi (appid'ye göre)
  data/olcekleme/elle.json          Elle doğrulanmış ekler / düzeltmeler (appid'ye göre)
Çıktı:
  data/olcekleme/destek.json        {appid: ["dlss", "fsr", "xess"]}
  Ekrana: eşleşmeyen adlar ve benzer aday oyunlar (elle kontrol için)

Kullanım:  python motor/olcekleme_eslestir.py
"""
import difflib
import json
import os
import re
import unicodedata

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KLASOR = os.path.join(KOK, "data", "olcekleme")

EK_SONLAR = [
    "remastered", "remaster", "enhanced edition", "enhanced", "complete edition", "definitive edition",
    "directors cut", "game of the year edition", "goty edition", "goty", "deluxe edition", "reloaded edition",
    "ultimate edition", "standard edition", "anniversary edition",
]


def normal(ad: str) -> str:
    s = re.sub(r"[™®©]", "", ad)  # NFKD'den önce: yoksa "™" -> "TM" olur
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower()
    s = s.replace("&", " and ")
    s = re.sub(r"['`’]", "", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def kok_ad(ad: str) -> str:
    """Sürüm eklerini atılmış normal ad (ör. 'directors cut', 'remastered')."""
    s = normal(ad)
    degisti = True
    while degisti:
        degisti = False
        for ek in EK_SONLAR:
            if s.endswith(" " + ek):
                s = s[: -len(ek) - 1].strip()
                degisti = True
    return s


def amd_oku():
    bolumler, bolum = {}, None
    for satir in open(os.path.join(KLASOR, "amd_fsr.txt"), encoding="utf-8"):
        satir = satir.strip()
        if not satir or satir.startswith("# "):
            continue
        if satir.startswith("## "):
            bolum = satir[3:].strip()
            bolumler[bolum] = []
            continue
        bolumler[bolum] += [a.strip() for a in satir.split(" ; ") if a.strip()]
    return bolumler


def steamdb_oku(dosya):
    sonuc = {}
    yol = os.path.join(KLASOR, dosya)
    if not os.path.exists(yol):
        return sonuc
    for satir in open(yol, encoding="utf-8"):
        if satir.startswith("#") or "|" not in satir:
            continue
        appid, ad = satir.split("|", 1)
        sonuc[int(appid.strip())] = ad.strip()
    return sonuc


def main(oyunlar_yolu=None, ayrinti=True):
    """oyunlar_yolu: eşleştirilecek uygulama listesi (varsayılan: flutter/assets/data/oyunlar.json).
    ayrinti: eşleşmeyen adlar için benzer adayları yazdır (günlük işte kapalı)."""
    oyunlar_yolu = oyunlar_yolu or os.path.join(KOK, "flutter", "assets", "data", "oyunlar.json")
    oyunlar = json.load(open(oyunlar_yolu, encoding="utf-8"))
    tam, kok = {}, {}
    for o in oyunlar:
        adlar = [o["ad"]] + list(o.get("takma") or [])
        for a in adlar:
            tam.setdefault(normal(a), o["id"])
            kok.setdefault(kok_ad(a), o["id"])
    ad_by_id = {o["id"]: o["ad"] for o in oyunlar}

    destek = {}  # appid -> set

    def ekle(appid, teknoloji):
        destek.setdefault(appid, set()).add(teknoloji)

    # 1) AMD FSR (ada göre)
    eslesmeyen = []
    for bolum, adlar in amd_oku().items():
        for a in adlar:
            appid = tam.get(normal(a)) or kok.get(kok_ad(a))
            if appid:
                ekle(appid, "fsr")
            else:
                eslesmeyen.append((bolum, a))

    # 2) SteamDB DLSS (appid'ye göre)
    for appid in steamdb_oku("steamdb_dlss.txt"):
        if appid in ad_by_id:
            ekle(appid, "dlss")

    # 3) Elle doğrulanmış ekler ve düzeltmeler
    elle_yol = os.path.join(KLASOR, "elle.json")
    if os.path.exists(elle_yol):
        elle = json.load(open(elle_yol, encoding="utf-8"))
        for anahtar, teknolojiler in elle.get("ekle", {}).items():
            appid = int(anahtar)
            if appid not in ad_by_id:
                print("UYARI: elle.json'daki oyun listede yok:", anahtar)
                continue
            for t in teknolojiler:
                ekle(appid, t)
        for anahtar, teknolojiler in elle.get("cikar", {}).items():
            for t in teknolojiler:
                destek.get(int(anahtar), set()).discard(t)

    sira = {"dlss": 0, "fsr": 1, "xess": 2}
    cikti = {str(k): sorted(v, key=sira.get) for k, v in sorted(destek.items()) if v}
    json.dump(cikti, open(os.path.join(KLASOR, "destek.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)

    say = {t: sum(1 for v in cikti.values() if t in v) for t in sira}
    print(f"Destek bilgisi olan oyun: {len(cikti)} / {len(oyunlar)}  ({say})")
    print(f"AMD listesinde olup eşleşmeyen ad: {len(eslesmeyen)}")
    if not ayrinti:
        return
    adlar_normal = list(tam.keys())
    for bolum, a in eslesmeyen:
        aday = difflib.get_close_matches(normal(a), adlar_normal, n=1, cutoff=0.8)
        if aday:
            print(f"  BENZER [{bolum}] {a!r} ~ {ad_by_id[tam[aday[0]]]!r} (id {tam[aday[0]]})")


if __name__ == "__main__":
    main()
