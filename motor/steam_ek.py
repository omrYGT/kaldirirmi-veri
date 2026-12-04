"""
Kaldırır mı? – Steam inceleme oranı ve oyun modları (0.10.0+)

Steam'in herkese açık uç noktalarından (anahtar gerekmez):
  appreviews/<id>?json=1&language=all&purchase_type=all&num_per_page=0  -> olumlu oy oranı, inceleme sayısı
  api/appdetails?appids=<id>&filters=categories                       -> tek oyunculu / çok oyunculu / co-op
Önbellek: data/steam_ek.json. Bir oyun 30 günde bir yenilenir; günde en fazla 150 oyun sorulur,
istekler arasında beklenir. Steam dışı (eksi numaralı, elle eklenen) oyunlar hiç sorulmaz.
Çıktı (motor/uygulama_verisi.py ekler): "steam": {"olumlu": 92, "inceleme": 154000, "mod": ["tek", "cok", "coop", "yerel"]}
"""
import datetime
import json
import os
import time

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ONBELLEK = os.path.join(KOK, "data", "steam_ek.json")
YENILEME_GUN = 30
GUNLUK_EN_FAZLA = 150
BEKLEME = 1.5
SURE_SINIRI = 12 * 60     # günlük işin 30 dakikalık sınırını aşmamak için bir çalıştırmada en fazla 12 dakika
INCELEME_URL = ("https://store.steampowered.com/appreviews/{}?json=1&language=all&purchase_type=all"
                "&num_per_page=0")
AYRINTI_URL = "https://store.steampowered.com/api/appdetails?appids={}&filters=categories&l=english"

# Steam kategori numaraları
TEK = {2}                              # Single-player
COK_CEVRIMICI = {36, 20, 27}           # Online PvP, MMO, Cross-Platform Multiplayer
COK_GENEL = {1}                        # Multi-player (çevrimiçi ya da yerel olabilir)
COOP_CEVRIMICI = {38}                  # Online Co-op
COOP_GENEL = {9}                       # Co-op (çevrimiçi ya da yerel olabilir)
YEREL_COOP = {39}                      # Shared/Split Screen Co-op
YEREL_GENEL = {24}                     # Shared/Split Screen (co-op ya da PvP)
YEREL_PVP = {37}                       # Shared/Split Screen PvP
LAN = {47, 48}                         # LAN PvP / LAN Co-op
MOD_SIRASI = ("tek", "cok", "coop", "yerel")


def modlar(kategoriler):
    """Steam kategori numaralarından ["tek", "cok", "coop", "yerel"] alt kümesi."""
    k = set(kategoriler)
    yerel_var = bool(k & (YEREL_COOP | YEREL_GENEL | YEREL_PVP | LAN))
    m = set()
    if k & TEK:
        m.add("tek")
    # Genel "Multi-player" / "Co-op" sadece yerel bir karşılığı yoksa çevrimiçi sayılır
    if k & COK_CEVRIMICI or (k & COK_GENEL and not yerel_var):
        m.add("cok")
    if k & COOP_CEVRIMICI or (k & COOP_GENEL and not k & (YEREL_COOP | YEREL_GENEL | {48})):
        m.add("coop")
    if k & YEREL_COOP or (k & YEREL_GENEL and not k & YEREL_PVP):
        m.add("yerel")
    return [x for x in MOD_SIRASI if x in m]


def inceleme_ozeti(veri):
    """appreviews yanıtından (olumlu %, inceleme sayısı). Okunamazsa None."""
    if not isinstance(veri, dict) or veri.get("success") != 1 or not isinstance(veri.get("query_summary"), dict):
        return None
    q = veri["query_summary"]
    olumlu, olumsuz = q.get("total_positive"), q.get("total_negative")
    if not isinstance(olumlu, int) or not isinstance(olumsuz, int):
        return None
    toplam = olumlu + olumsuz
    return (round(100 * olumlu / toplam) if toplam else None), toplam


def kategori_listesi(veri, appid):
    """appdetails yanıtından kategori numaraları. Oyun mağazada yoksa []; yanıt okunamazsa None."""
    if not isinstance(veri, dict) or not isinstance(veri.get(str(appid)), dict):
        return None
    oyun = veri[str(appid)]
    if not oyun.get("success"):
        return []
    data = oyun.get("data")
    if isinstance(data, list):   # kategori yoksa Steam boş liste döndürür
        return []
    if not isinstance(data, dict):
        return None
    return [c["id"] for c in data.get("categories") or [] if isinstance(c, dict) and isinstance(c.get("id"), int)]


def oku(yol=ONBELLEK):
    try:
        with open(yol, encoding="utf-8") as f:
            veri = json.load(f)
    except (OSError, ValueError):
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
    """Sorulması gereken Steam oyunları: önce hiç sorulmamışlar (verilen sırayla), sonra 30 günü geçenler (en eskisi önce)."""
    yeni, eski = [], []
    for a in appidler:
        if not isinstance(a, int) or a <= 0:
            continue
        kayit = onbellek["oyunlar"].get(str(a))
        yas = _yas(kayit, bugun) if kayit else None
        if yas is None:
            yeni.append(a)
        elif yas >= YENILEME_GUN:
            eski.append((kayit["tarih"], a))
    return yeni + [a for _, a in sorted(eski)]


def guncelle(appidler, bugun, indir, yol=ONBELLEK, bekle=time.sleep, saat=time.monotonic,
             en_fazla=GUNLUK_EN_FAZLA, sure_siniri=SURE_SINIRI):
    """Önbelleği günceller. indir(url) -> JSON ya da None. Günlük sayaç önbellekte tutulur (iş günde iki kez çalışır).
    Döndürür: {"sorulan": n, "yeni": n, "hata": n, "bekleyen": n}"""
    veri = oku(yol)
    if veri["gun"].get("tarih") != bugun:
        veri["gun"] = {"tarih": bugun, "sayi": 0}
    kalan_hak = max(0, en_fazla - veri["gun"].get("sayi", 0))
    liste = sorulacaklar(appidler, veri, bugun)
    sonuc = {"sorulan": 0, "yeni": 0, "hata": 0, "bekleyen": len(liste)}
    basla = saat()
    ilk = True
    for appid in liste[:kalan_hak]:
        if saat() - basla > sure_siniri:
            break
        if not ilk:
            bekle(BEKLEME)
        ilk = False
        ozet = inceleme_ozeti(indir(INCELEME_URL.format(appid)))
        bekle(BEKLEME)
        kategoriler = kategori_listesi(indir(AYRINTI_URL.format(appid)), appid)
        sonuc["sorulan"] += 1
        veri["gun"]["sayi"] = veri["gun"].get("sayi", 0) + 1
        if ozet is None or kategoriler is None:
            sonuc["hata"] += 1          # önbelleğe yazılmaz: sonraki çalıştırmada yeniden sorulur
            continue
        kayit = {"tarih": bugun, "inceleme": ozet[1], "mod": modlar(kategoriler)}
        if ozet[0] is not None:
            kayit["olumlu"] = ozet[0]
        veri["oyunlar"][str(appid)] = kayit
        sonuc["yeni"] += 1
    sonuc["bekleyen"] -= sonuc["yeni"]
    yaz(veri, yol)
    return sonuc


def bilgiler(yol=ONBELLEK):
    """uygulama_verisi.py için: {"appid": {"olumlu": 92, "inceleme": 154000, "mod": [...]}} (tarih olmadan)."""
    sonuc = {}
    for a, k in oku(yol)["oyunlar"].items():
        try:
            if int(a) <= 0:
                continue
        except ValueError:
            continue
        s = {x: k[x] for x in ("olumlu", "inceleme") if isinstance(k.get(x), int)}
        s["mod"] = [m for m in k.get("mod") or [] if m in MOD_SIRASI]
        sonuc[a] = s
    return sonuc
