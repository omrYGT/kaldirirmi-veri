"""Ölçekleme (DLSS / FSR / XeSS) destek listelerini uygulamadaki oyunlarla eşleştirir.

Girdi:
  data/olcekleme/amd_fsr.txt        AMD'nin resmî FSR listesi (ada göre)
  data/olcekleme/steamdb_dlss.txt   SteamDB'deki DLSS SDK listesi (appid'ye göre)
  data/olcekleme/elle.json          Elle doğrulanmış ekler / düzeltmeler (appid'ye göre)
  data/youtube/olcekleme.json       YouTube benchmark bölüm adlarında görülen teknolojiler (arac/youtube_fps.py):
                                    {appid: {"dlss": video, ...}}. SADECE eksik olan eklenir; elle.json'daki
                                    "cikar" her zaman geçerlidir (elle girilen veri ezilmez).
Çıktı:
  data/olcekleme/destek.json        {appid: ["dlss", "fsr", "xess"]}
  data/olcekleme/youtube.json       destek.json'a sadece YouTube'dan gelen teknolojiler (kaynak "youtube"):
                                    {appid: {"dlss": {"kaynak": "youtube", "video": "..."}}}
  Ekrana: eşleşmeyen adlar ve benzer aday oyunlar (elle kontrol için)

Kullanım:  python motor/olcekleme_eslestir.py
"""
import difflib
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcgw  # noqa: E402

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KLASOR = os.path.join(KOK, "data", "olcekleme")
YT_DESTEK = os.path.join(KOK, "data", "youtube", "olcekleme.json")
PCGW_DOSYA = pcgw.DOSYA
TEKNOLOJILER = ("dlss", "fsr", "xess")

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


def youtube_ekle(destek, cikar, ad_by_id, yt_destek):
    """YouTube'da görülen teknolojileri destek'e (appid -> set) ekler: sadece listede olan oyunlara, sadece eksik
    olanları, elle çıkarılmış (cikar) olanlar hariç. -> {appid: {teknoloji: {"kaynak": "youtube", "video"}}}"""
    eklenen = {}
    for anahtar, teknik in sorted(yt_destek.items()):
        try:
            appid = int(anahtar)
        except ValueError:
            continue
        if appid not in ad_by_id or not isinstance(teknik, dict):
            continue
        for t, video in sorted(teknik.items()):
            if t not in TEKNOLOJILER or t in destek.get(appid, set()) or t in cikar.get(appid, set()):
                continue
            destek.setdefault(appid, set()).add(t)
            eklenen.setdefault(str(appid), {})[t] = {"kaynak": "youtube", "video": video}
    return eklenen


def pcgw_ekle(destek, cikar, ad_by_id, pcgw_destek):
    """PCGamingWiki'de görülen teknolojileri destek'e (appid -> set) ekler: sadece listede olan oyunlara,
    sadece eksik olanları, elle çıkarılmış (cikar) olanlar hariç."""
    eklenen = 0
    for anahtar, teknikler in sorted((pcgw_destek or {}).items()):
        try:
            appid = int(anahtar)
        except ValueError:
            continue
        if appid not in ad_by_id or not isinstance(teknikler, (list, tuple, set)):
            continue
        for t in teknikler:
            if t not in TEKNOLOJILER or t in destek.get(appid, set()) or t in cikar.get(appid, set()):
                continue
            destek.setdefault(appid, set()).add(t)
            eklenen += 1
    return eklenen


def main(oyunlar_yolu=None, ayrinti=True, yt_yolu=YT_DESTEK, pcgw_yolu=PCGW_DOSYA):
    """oyunlar_yolu: eşleştirilecek uygulama listesi (varsayılan: flutter/assets/data/oyunlar.json).
    ayrinti: eşleşmeyen adlar için benzer adayları yazdır (günlük işte kapalı).
    Dönüş: YouTube'dan eklenenler (youtube_ekle)."""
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
    cikar = {}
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
            cikar[int(anahtar)] = set(teknolojiler)
            for t in teknolojiler:
                destek.get(int(anahtar), set()).discard(t)

    # 4) PCGamingWiki önbelleğinde görülenler: sadece eksik olanlar, elle çıkarılanlar hariç
    pcgw_destek = pcgw.olcekleme_destegi(pcgw_yolu) if pcgw_yolu and os.path.exists(pcgw_yolu) else {}
    pcgw_eklenen = pcgw_ekle(destek, cikar, ad_by_id, pcgw_destek)

    # 5) YouTube benchmark bölümlerinde görülenler: sadece eksik olanlar, elle çıkarılanlar hariç
    try:
        yt_destek = json.load(open(yt_yolu, encoding="utf-8")) if yt_yolu and os.path.exists(yt_yolu) else {}
    except ValueError:
        yt_destek = {}
    yt_eklenen = youtube_ekle(destek, cikar, ad_by_id, yt_destek)
    with open(os.path.join(KLASOR, "youtube.json"), "w", encoding="utf-8") as f:
        json.dump(yt_eklenen, f, indent=1, ensure_ascii=False)

    sira = {"dlss": 0, "fsr": 1, "xess": 2}
    cikti = {str(k): sorted(v, key=sira.get) for k, v in sorted(destek.items()) if v}
    json.dump(cikti, open(os.path.join(KLASOR, "destek.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)

    say = {t: sum(1 for v in cikti.values() if t in v) for t in sira}
    print(f"Destek bilgisi olan oyun: {len(cikti)} / {len(oyunlar)}  ({say})")
    print(f"AMD listesinde olup eşleşmeyen ad: {len(eslesmeyen)}")
    print(f"PCGamingWiki'den eklenen destek: {pcgw_eklenen}")
    yt_ozet = ", ".join(ad_by_id[int(a)] + ": " + "/".join(v) for a, v in yt_eklenen.items())
    print(f"YouTube'dan eklenen destek: {sum(len(v) for v in yt_eklenen.values())} ({yt_ozet})")
    if not ayrinti:
        return yt_eklenen
    adlar_normal = list(tam.keys())
    for bolum, a in eslesmeyen:
        aday = difflib.get_close_matches(normal(a), adlar_normal, n=1, cutoff=0.8)
        if aday:
            print(f"  BENZER [{bolum}] {a!r} ~ {ad_by_id[tam[aday[0]]]!r} (id {tam[aday[0]]})")
    return yt_eklenen


if __name__ == "__main__":
    main()
