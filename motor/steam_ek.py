"""
Kaldırır mı? – Steam inceleme oranı ve oyun modları (0.10.0+)

Steam'in herkese açık uç noktasından (anahtar gerekmez), tek istekte 50 oyun:
  api.steampowered.com/IStoreBrowseService/GetItems/v1/?input_json=...
    -> inceleme sayısı ve olumlu oy oranı (reviews.summary_filtered), kategoriler (tek / çok oyunculu / co-op)
(Eski appreviews adresi 2026-12'den beri Steam ana sayfasına yönlendiriyor; önbellek hiç dolmamıştı.)
Önbellek: data/steam_ek.json. Bir oyun 30 günde bir yenilenir (son 30 günde çıkanlar her gün: uygulamadaki
"Yeni çıkanlar" inceleme eşiği çıkış gününe göre artar, çıkış günü alınmış sayı bir ay kalırsa büyük çıkış elenir); günde en fazla 2000 oyun sorulur,
istekler arasında beklenir. Steam dışı (eksi numaralı, elle eklenen) oyunlar hiç sorulmaz.
Oyun isteklerinde aday seçimi (arac/gunluk.py) inceleme sayısını önce bu önbellekten okur (inceleme_sayilari).
Çıktı (motor/uygulama_verisi.py ekler): "steam": {"olumlu": 92, "inceleme": 154000, "mod": ["tek", "cok", "coop", "yerel"]}
"""
import datetime
import json
import os
import time
import urllib.parse

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ONBELLEK = os.path.join(KOK, "data", "steam_ek.json")
YENILEME_GUN = 30
YENI_CIKIS_GUN = 30       # çıkışı bu kadar gün içinde olan oyunlar her gün yeniden sorulur
GUNLUK_EN_FAZLA = 2000
PAKET = 50                # bir istekte sorulan oyun sayısı
BEKLEME = 1.5
SURE_SINIRI = 12 * 60     # günlük işin 30 dakikalık sınırını aşmamak için bir çalıştırmada en fazla 12 dakika
STEAM_URL = "https://api.steampowered.com/IStoreBrowseService/GetItems/v1/?input_json={}"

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


def istek_adresi(appidler):
    """GetItems adresi: verilen oyunların inceleme özeti ve kategorileri."""
    istek = {"ids": [{"appid": int(a)} for a in appidler],
             "context": {"language": "english", "country_code": "TR"},
             "data_request": {"include_reviews": True}}
    return STEAM_URL.format(urllib.parse.quote(json.dumps(istek, separators=(",", ":"))))


def oge_kaydi(oge, bugun):
    """GetItems store_items öğesinden önbellek kaydı: {"tarih", "inceleme", "olumlu"?, "mod"}.
    Mağazada olmayan oyun (success != 1) inceleme 0 ve boş modla kaydedilir."""
    kayit = {"tarih": bugun, "inceleme": 0, "mod": []}
    if oge.get("success") != 1:
        return kayit
    inc = oge.get("reviews") if isinstance(oge.get("reviews"), dict) else {}
    ozet = inc.get("summary_filtered") or inc.get("summary_unfiltered") or {}
    if isinstance(ozet.get("review_count"), int):
        kayit["inceleme"] = ozet["review_count"]
        if kayit["inceleme"] and isinstance(ozet.get("percent_positive"), int):
            kayit["olumlu"] = ozet["percent_positive"]
    kat = oge.get("categories") if isinstance(oge.get("categories"), dict) else {}
    numaralar = [n for alan in ("supported_player_categoryids", "feature_categoryids")
                 for n in kat.get(alan) or [] if isinstance(n, int)]
    kayit["mod"] = modlar(numaralar)
    return kayit


def toplu_sor(appidler, bugun, indir):
    """Tek istekte verilen oyunları sorar: {appid: kayıt}. Yanıt okunamazsa None.
    Yanıtta olmayan oyun sonuçta da olmaz (sonraki çalıştırmada yeniden sorulur)."""
    veri = indir(istek_adresi(appidler))
    ogeler = ((veri or {}).get("response") or {}).get("store_items") if isinstance(veri, dict) else None
    if not isinstance(ogeler, list):
        return None
    istenen = {int(a) for a in appidler}
    sonuc = {}
    for oge in ogeler:
        if isinstance(oge, dict) and oge.get("id") in istenen:
            sonuc[oge["id"]] = oge_kaydi(oge, bugun)
    return sonuc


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


def sorulacaklar(appidler, onbellek, bugun, taze=frozenset()):
    """Sorulması gereken Steam oyunları: önce hiç sorulmamışlar (verilen sırayla), sonra [taze]dekilerden (yeni
    çıkanlar) bugün sorulmamışlar (verilen sırayla), sonra 30 günü geçenler (en eskisi önce)."""
    yeni, tazele, eski = [], [], []
    for a in appidler:
        if not isinstance(a, int) or a <= 0:
            continue
        kayit = onbellek["oyunlar"].get(str(a))
        yas = _yas(kayit, bugun) if kayit else None
        if yas is None:
            yeni.append(a)
        elif a in taze and yas >= 1:
            tazele.append(a)
        elif yas >= YENILEME_GUN:
            eski.append((kayit["tarih"], a))
    return yeni + tazele + [a for _, a in sorted(eski)]


def yeni_cikanlar(oyunlar, bugun, gun=YENI_CIKIS_GUN):
    """Çıkışı son [gun] gün içinde olan oyunların appid'leri (yayin/oyunlar.json kayıtlarından: "id", "cikis")."""
    try:
        b = datetime.date.fromisoformat(bugun)
    except (TypeError, ValueError):
        return set()
    sonuc = set()
    for o in oyunlar or []:
        try:
            c = datetime.date.fromisoformat(o.get("cikis"))
        except (AttributeError, TypeError, ValueError):
            continue
        if 0 <= (b - c).days <= gun and isinstance(o.get("id"), int) and o["id"] > 0:
            sonuc.add(o["id"])
    return sonuc


def guncelle(appidler, bugun, indir, yol=ONBELLEK, bekle=time.sleep, saat=time.monotonic,
             en_fazla=GUNLUK_EN_FAZLA, sure_siniri=SURE_SINIRI, taze=frozenset()):
    """Önbelleği günceller (PAKET'er oyunluk isteklerle). indir(url) -> JSON ya da None. Günlük sayaç önbellekte
    tutulur (iş günde iki kez çalışır). [taze]: her gün yenilenecek oyunlar (yeni_cikanlar).
    Döndürür: {"sorulan": n, "yeni": n, "hata": n, "bekleyen": n}"""
    veri = oku(yol)
    if veri["gun"].get("tarih") != bugun:
        veri["gun"] = {"tarih": bugun, "sayi": 0}
    kalan_hak = max(0, en_fazla - veri["gun"].get("sayi", 0))
    liste = sorulacaklar(appidler, veri, bugun, taze)
    sonuc = {"sorulan": 0, "yeni": 0, "hata": 0, "bekleyen": len(liste)}
    basla = saat()
    liste = liste[:kalan_hak]
    for i in range(0, len(liste), PAKET):
        if saat() - basla > sure_siniri:
            break
        if i:
            bekle(BEKLEME)
        paket = liste[i:i + PAKET]
        gelen = toplu_sor(paket, bugun, indir) or {}
        sonuc["sorulan"] += len(paket)
        veri["gun"]["sayi"] = veri["gun"].get("sayi", 0) + len(paket)
        for appid in paket:
            if appid not in gelen:
                sonuc["hata"] += 1      # önbelleğe yazılmaz: sonraki çalıştırmada yeniden sorulur
                continue
            veri["oyunlar"][str(appid)] = gelen[appid]
            sonuc["yeni"] += 1
    sonuc["bekleyen"] -= sonuc["yeni"]
    yaz(veri, yol)
    return sonuc


def inceleme_sayilari(appidler, bugun, indir, yol=ONBELLEK):
    """Oyunların inceleme sayıları: {appid: n}. Önce önbellek (yaşına bakılmaz); önbellekte olmayanlar tek istekte
    Steam'e sorulur ve önbelleğe yazılır. Hepsi önbellekteyse Steam'e hiç gidilmez. Alınamayan oyun sonuçta olmaz."""
    veri = oku(yol)
    sonuc, eksik = {}, []
    for a in appidler:
        kayit = veri["oyunlar"].get(str(a))
        if isinstance(kayit, dict) and isinstance(kayit.get("inceleme"), int):
            sonuc[a] = kayit["inceleme"]
        elif isinstance(a, int) and a > 0:
            eksik.append(a)
    if eksik:
        gelen = toplu_sor(eksik, bugun, indir) or {}
        for a, kayit in gelen.items():
            veri["oyunlar"][str(a)] = kayit
            sonuc[a] = kayit["inceleme"]
        if gelen:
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
