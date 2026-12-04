"""
Kaldırır Mı? - Haberler
-----------------------
Uygulamanın "Haberler" sekmesinin indirdiği yayin/haberler.json dosyasını üretir. Günlük iş (arac/gunluk.py) çağırır.

Kaynaklar (hepsi resmî ve herkese açık):
  1. NVIDIA sürücüleri: NVIDIA'nın kendi sürücü arama servisinden en yeni GeForce Game Ready sürücüsü.
     Haberi Türkçe biz yazıyoruz; bağlantı NVIDIA'nın sürücü sayfasına gider.
  2. Oyun duyuruları: Steam'in haber servisinden, listemizdeki popüler ve yeni çıkan oyunların
     resmî duyuruları (yamalar, güncellemeler, etkinlikler). Başlık ve kısa bir özet gösterilir,
     tamamı için Steam'deki duyuruya gidilir. Bu duyurular İngilizcedir.
  3. Kaldırır Mı? duyuruları: data/duyurular.json'a elle yazılanlar (ör. "0.7.0 çıktı"). "diller" alanıyla
     her dilin metni elle verilebilir (verilen diller DeepL'e gitmez); "gun" alanı verilirse duyuru o kadar
     gün sonra listeden kendiliğinden düşer.

Diller (0.8.0+): Her haberde "diller" alanı vardır: {"tr": {"baslik", "ozet"}, "en": {...}, "es": ...}.
NVIDIA haberini her dilde biz yazıyoruz. Steam duyuruları İngilizcedir, Kaldırır Mı? duyuruları Türkçedir;
eksik diller DeepL ile çevrilir. Eski uygulamalar için "baslik"/"ozet" alanları Türkçe kalır.
Anahtar GitHub'da gizli olarak (Settings > Secrets and variables > Actions > DEEPL_KEY) durur, depoya asla
yazılmaz. Her metin bir kez çevrilir ve data/ceviri_onbellek.json'da saklanır. DeepL'in ücretsiz aylık sınırı
aşılmasın diye önce Türkçe ve İngilizce, sonra diğer dillerde başlıklar, en son özetler çevrilir; sınır
yaklaşınca kalanlar o gün çevrilmez (uygulama o alanı İngilizce gösterir). Anahtar yoksa ya da DeepL'e
ulaşılamazsa haber orijinal dilinde kalır.

Bir kaynak o gün ulaşılamazsa önceki dosyadaki haberleri kaybolmaz: eski ve yeni haberler birleştirilir,
sadece süresi dolanlar (oyun haberleri 21 gün, diğerleri 45 gün) düşer.

Elle denemek için:  python motor/haberler.py yayin
"""
import datetime
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

SEMA = 1  # 0.7.0 uygulaması sema 1 dışını reddeder; "diller"/"orijinal" eklemeleri geriye uyumlu, o yüzden 1 kalıyor
USER_AGENT = "KaldirirMi-veri/1.0 (+https://github.com/omrYGT/kaldirirmi-veri)"
EN_FAZLA_HABER = 120
OYUN_HABER_GUN = 21  # oyun duyuruları bu kadar gün listede kalır
DIGER_HABER_GUN = 45  # sürücü ve Kaldırır Mı? duyuruları
OYUN_BASINA = 2  # bir oyundan en fazla kaç duyuru
POPULER_OYUN = 45  # haberine bakılan en popüler oyun sayısı
YENI_OYUN = 20  # haberine bakılan yeni çıkan oyun sayısı (son 60 gün)
BEKLEME = 0.4  # Steam'e iki istek arası saniye

NVIDIA_ADRES = (
    "https://gfwsl.geforce.com/services_toolkit/services/com/nvidia/services/AjaxDriverService.php"
    "?func=DriverManualLookup&psid=127&pfid=995&osID=57&languageCode=1033&isWHQL=1&dch=1&sort1=0&numberOfResults=1"
)
STEAM_HABER = (
    "https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/"
    "?appid={id}&count=6&maxlength=0&format=json&feeds=steam_community_announcements"
)

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DILLER = ("tr", "en", "es", "pt", "de", "fr", "ru")
DEEPL_HEDEF = {"tr": "TR", "en": "EN-US", "es": "ES", "pt": "PT-BR", "de": "DE", "fr": "FR", "ru": "RU"}
DEEPL_KAYNAK = {"tr": "TR", "en": "EN"}
BUTCE_ORANI = 0.9  # DeepL aylık sınırının en fazla bu kadarı kullanılır
YEDEK_BUTCE = 20000  # kullanım bilgisi alınamazsa bir çalışmada en fazla bu kadar karakter gönderilir
DUYURULAR = os.path.join(KOK, "data", "duyurular.json")
CEVIRI_ONBELLEK = os.path.join(KOK, "data", "ceviri_onbellek.json")


def _indir(adres, zaman_asimi=25):
    istek = urllib.request.Request(adres, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(istek, timeout=zaman_asimi) as r:
        return json.loads(r.read().decode("utf-8"))


def _oku(yol, bos):
    try:
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return bos


# ---------------------------------------------------------------- metin temizleme

_BBCODE_IMG = re.compile(r"\[img[^\]]*\].*?\[/img\]", re.I | re.S)
_BBCODE_VIDEO = re.compile(r"\[(previewyoutube|video)[^\]]*\].*?\[/\1\]", re.I | re.S)
_BBCODE = re.compile(r"\[/?[a-z][a-z0-9*]*(?:[ =][^\]]*)?\]", re.I)  # [b], [url=...], [p align="start"]
_HTML = re.compile(r"<[^>]+>")
_STEAM_RESIM = re.compile(r"\{STEAM_CLAN_IMAGE\}\S*", re.I)
_ADRES = re.compile(r"https?://\S+")


def temizle(metin, en_fazla=230):
    """Steam duyurusunun BBCode/HTML'li metninden düz, kısa bir özet çıkarır."""
    if not metin:
        return ""
    m = _BBCODE_IMG.sub(" ", metin)
    m = _BBCODE_VIDEO.sub(" ", m)
    m = _STEAM_RESIM.sub(" ", m)
    m = _HTML.sub(" ", m)
    m = _BBCODE.sub(" ", m)
    m = _ADRES.sub(" ", m)
    m = html.unescape(m)
    m = m.replace("\\[", "[").replace("\\]", "]")  # Steam düz köşeli parantezi \[ diye kaçırıyor
    m = re.sub(r"\\+(?=\s|$)", " ", m)  # tek başına kalan ters bölüler
    m = re.sub(r"\s+", " ", m).strip()
    if len(m) <= en_fazla:
        return m
    kes = m[:en_fazla].rsplit(" ", 1)[0].rstrip(",.;:-–")
    return kes + "…"


# ---------------------------------------------------------------- kaynaklar

def _surucu_bilgisi(veri):
    """NVIDIA yanıtında sürüm bilgisini taşıyan sözlüğü bulur (yapı iç içe; yeri değişebilir)."""
    if isinstance(veri, dict):
        if "Version" in veri and "ReleaseDateTime" in veri:
            return veri
        for v in veri.values():
            bulunan = _surucu_bilgisi(v)
            if bulunan:
                return bulunan
    elif isinstance(veri, list):
        for v in veri:
            bulunan = _surucu_bilgisi(v)
            if bulunan:
                return bulunan
    return None


def _oyunlar_notundan(notlar):
    """Sürüm notundaki "Game Ready for X, Y and Z" cümlesinden oyun adlarını çıkarmaya çalışır."""
    if not notlar:
        return []
    duz = temizle(urllib.parse.unquote(notlar), en_fazla=2000)
    m = re.search(r"Game Ready (?:Driver )?(?:provides the best gaming experience )?for ([^.]{3,160})", duz)
    if not m:
        return []
    parca = re.split(r",\s*|\s+and\s+|\s+ve\s+", m.group(1))
    return [p.strip(" .") for p in parca if 2 <= len(p.strip()) <= 60][:5]


def nvidia_haberi(indir=_indir):
    """En yeni GeForce Game Ready sürücüsünü Türkçe bir haber olarak döndürür; olmazsa None."""
    try:
        bilgi = _surucu_bilgisi(indir(NVIDIA_ADRES))
    except Exception as e:  # noqa: BLE001 - haber kaynağı hiçbir zaman günlük işi durdurmamalı
        print(f"  NVIDIA'ya ulaşılamadı: {e}")
        return None
    if not bilgi:
        return None
    surum = str(bilgi.get("Version", "")).strip()
    if not surum:
        return None
    try:
        tarih = datetime.datetime.strptime(str(bilgi.get("ReleaseDateTime", "")).strip(), "%a %b %d, %Y")
        tarih = tarih.replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        tarih = datetime.datetime.now(datetime.timezone.utc)
    ad = urllib.parse.unquote(str(bilgi.get("Name", "GeForce Game Ready Driver")))
    oyunlar = _oyunlar_notundan(str(bilgi.get("ReleaseNotes", "")))
    tur_adi = "Game Ready" if "game ready" in ad.lower() else "GeForce"
    diller = nvidia_metinleri(surum, tur_adi, oyunlar)
    return {
        "id": f"nvidia-{surum}",
        "tur": "surucu",
        "baslik": diller["tr"]["baslik"],
        "ozet": diller["tr"]["ozet"],
        "url": str(bilgi.get("DetailsURL") or "https://www.nvidia.com/tr-tr/geforce/drivers/"),
        "tarih": int(tarih.timestamp()),
        "kaynak": "NVIDIA",
        "marka": "NVIDIA",
        "dil": "tr",
        "orijinal": "tr",
        "diller": diller,
    }


def nvidia_metinleri(surum, tur_adi, oyunlar):
    """NVIDIA sürücü haberinin her dildeki başlığı ve özeti (çeviri gerekmez)."""
    liste = ", ".join(oyunlar)
    k = {  # dil: (başlık, oyunlu giriş, oyunsuz giriş, indirme cümlesi)
        "tr": (f"NVIDIA yeni {tur_adi} sürücüsünü yayınladı: {surum}",
               f"{liste} için hazırlanmış yeni sürücü. ",
               "Yeni oyunlar için iyileştirmeler ve hata düzeltmeleri içeren yeni sürücü. ",
               "GeForce Experience ya da NVIDIA uygulamasından ya da NVIDIA'nın sitesinden indirebilirsin."),
        "en": (f"NVIDIA released a new {tur_adi} driver: {surum}",
               f"New driver optimized for {liste}. ",
               "New driver with improvements for new games and bug fixes. ",
               "Download it from the NVIDIA app, GeForce Experience or NVIDIA's website."),
        "es": (f"NVIDIA lanza un nuevo controlador {tur_adi}: {surum}",
               f"Nuevo controlador optimizado para {liste}. ",
               "Nuevo controlador con mejoras para juegos nuevos y corrección de errores. ",
               "Descárgalo desde la aplicación NVIDIA, GeForce Experience o la web de NVIDIA."),
        "pt": (f"NVIDIA lança novo driver {tur_adi}: {surum}",
               f"Novo driver otimizado para {liste}. ",
               "Novo driver com melhorias para jogos novos e correções de bugs. ",
               "Baixe pelo app da NVIDIA, pelo GeForce Experience ou pelo site da NVIDIA."),
        "de": (f"NVIDIA veröffentlicht neuen {tur_adi}-Treiber: {surum}",
               f"Neuer Treiber, optimiert für {liste}. ",
               "Neuer Treiber mit Verbesserungen für neue Spiele und Fehlerbehebungen. ",
               "Download über die NVIDIA App, GeForce Experience oder die NVIDIA-Website."),
        "fr": (f"NVIDIA publie un nouveau pilote {tur_adi} : {surum}",
               f"Nouveau pilote optimisé pour {liste}. ",
               "Nouveau pilote avec des améliorations pour les nouveaux jeux et des corrections de bugs. ",
               "Téléchargez-le via l'application NVIDIA, GeForce Experience ou le site de NVIDIA."),
        "ru": (f"NVIDIA выпустила новый драйвер {tur_adi}: {surum}",
               f"Новый драйвер, оптимизированный для {liste}. ",
               "Новый драйвер с улучшениями для новых игр и исправлениями ошибок. ",
               "Скачать его можно в приложении NVIDIA, GeForce Experience или на сайте NVIDIA."),
    }
    return {d: {"baslik": b, "ozet": (g1 if oyunlar else g2) + son} for d, (b, g1, g2, son) in k.items()}


def haber_oyunlari(oyunlar, bugun):
    """Haberine bakılacak oyunlar: en popülerler + son 60 günde çıkanlar (sadece Steam'dekiler)."""
    steam = [o for o in oyunlar if isinstance(o.get("id"), int) and o["id"] > 0]
    secilen = {o["id"]: o for o in steam[:POPULER_OYUN]}
    sinir = (bugun - datetime.timedelta(days=60)).isoformat()
    yeniler = [o for o in steam if (o.get("cikis") or "") >= sinir]
    for o in yeniler[:YENI_OYUN]:
        secilen.setdefault(o["id"], o)
    return list(secilen.values())


def oyun_haberleri(oyun, simdi, indir=_indir):
    """Bir oyunun son resmî Steam duyuruları."""
    try:
        veri = indir(STEAM_HABER.format(id=oyun["id"]))
    except Exception as e:  # noqa: BLE001
        print(f"  {oyun.get('ad')}: Steam haberine ulaşılamadı ({e})")
        return []
    sonuc = []
    sinir = simdi - OYUN_HABER_GUN * 86400
    for h in (veri.get("appnews") or {}).get("newsitems") or []:
        if h.get("feedname") not in (None, "steam_community_announcements"):
            continue
        tarih = int(h.get("date") or 0)
        baslik = (h.get("title") or "").strip()
        if tarih < sinir or not baslik:
            continue
        sonuc.append({
            "id": f"steam-{h.get('gid')}",
            "tur": "oyun",
            "baslik": baslik,
            "ozet": temizle(h.get("contents") or ""),
            "url": h.get("url") or f"https://store.steampowered.com/news/app/{oyun['id']}",
            "tarih": tarih,
            "kaynak": oyun.get("ad", ""),
            "oyunId": oyun["id"],
            "dil": "en",
            "orijinal": "en",
        })
        if len(sonuc) >= OYUN_BASINA:
            break
    return sonuc


def elle_duyurular(simdi=None, yol=DUYURULAR):
    """data/duyurular.json'daki Kaldırır Mı? duyuruları. Tarih "2026-12-01" biçiminde yazılır.
    İsteğe bağlı "gun" alanı duyurunun kaç gün listede kalacağıdır (yoksa DIGER_HABER_GUN); süresi dolan
    duyuru buradan dönmez, birlestir de onu listeden atar. "gun" haberler.json'a yazılmaz."""
    simdi = int(time.time()) if simdi is None else simdi
    sonuc = []
    for d in _oku(yol, {}).get("duyurular", []):
        try:
            tarih = datetime.datetime.fromisoformat(str(d["tarih"])).replace(tzinfo=datetime.timezone.utc)
        except (KeyError, ValueError):
            continue
        if not d.get("baslik") or not d.get("id"):
            continue
        gun = d.get("gun")
        if isinstance(gun, int) and not isinstance(gun, bool) and tarih.timestamp() + gun * 86400 < simdi:
            continue
        diller = {"tr": {"baslik": d["baslik"], "ozet": d.get("ozet", "")}}
        for dil, metin in (d.get("diller") or {}).items():  # elle yazılmış çeviriler (isteğe bağlı)
            if dil in DILLER and isinstance(metin, dict) and metin.get("baslik"):
                diller[dil] = {"baslik": metin["baslik"], "ozet": metin.get("ozet", "")}
        sonuc.append({
            "id": f"duyuru-{d['id']}",
            "tur": "duyuru",
            "baslik": d["baslik"],
            "ozet": d.get("ozet", ""),
            "url": d.get("url", ""),
            "tarih": int(tarih.timestamp()),
            "kaynak": "Kaldırır Mı?",
            "dil": "tr",
            "orijinal": "tr",
            "diller": diller,
        })
    return sonuc


# ---------------------------------------------------------------- çeviri

def _anahtar(metin, hedef="tr"):
    """Önbellek anahtarı. Türkçe için eski biçim korunur (0.7.0'daki önbellek boşa gitmesin)."""
    if hedef == "tr":
        return hashlib.sha1(metin.encode("utf-8")).hexdigest()
    return hashlib.sha1(f"{hedef}|{metin}".encode("utf-8")).hexdigest()


def _deepl_adresi(anahtar, yol):
    kok = "https://api-free.deepl.com" if anahtar.endswith(":fx") else "https://api.deepl.com"  # ücretsiz anahtar ":fx" ile biter
    return kok + yol


def deepl_kullanim(anahtar):
    """Bu ay kullanılan ve izin verilen karakter sayısı: (kullanilan, sinir). Olmazsa None."""
    istek = urllib.request.Request(_deepl_adresi(anahtar, "/v2/usage"), headers={
        "Authorization": f"DeepL-Auth-Key {anahtar}", "User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(istek, timeout=20) as r:
            v = json.loads(r.read().decode("utf-8"))
        return int(v["character_count"]), int(v["character_limit"])
    except Exception as e:  # noqa: BLE001
        print(f"  DeepL kullanım bilgisi alınamadı: {e}")
        return None


def deepl_cevir(metinler, anahtar, gonder=None, kaynak="EN", hedef="TR"):
    """Metinleri DeepL ile çevirir (sırası korunur). Olmazsa None."""
    def _gonder(govde):
        istek = urllib.request.Request(_deepl_adresi(anahtar, "/v2/translate"),
                                       data=json.dumps(govde).encode("utf-8"), method="POST", headers={
            "Authorization": f"DeepL-Auth-Key {anahtar}",
            "Content-Type": "application/json",
            "User-Agent": USER_AGENT,
        })
        with urllib.request.urlopen(istek, timeout=40) as r:
            return json.loads(r.read().decode("utf-8"))

    gonder = gonder or _gonder
    sonuc = []
    for i in range(0, len(metinler), 40):  # tek istekte en fazla 50 metin kabul ediliyor
        parca = metinler[i:i + 40]
        try:
            cevap = gonder({"text": parca, "source_lang": kaynak, "target_lang": hedef})
            ceviriler = [t["text"] for t in cevap["translations"]]
        except Exception as e:  # noqa: BLE001 - kota dolduysa ya da ulaşılamadıysa o dil o gün çevrilmez
            print(f"  DeepL çevirisi yapılamadı ({kaynak}->{hedef}): {e}")
            return None
        if len(ceviriler) != len(parca):
            return None
        sonuc.extend(ceviriler)
    return sonuc


def _hazirla(h):
    """Haberin orijinal dilini ve "diller" alanını hazırlar (eski biçimdeki haberler dahil)."""
    if not isinstance(h.get("diller"), dict):
        h["diller"] = {}
    if h.get("orijinal") not in DEEPL_KAYNAK:
        # 0.7.0 biçimi: Türkçeye çevrilmiş haberin İngilizcesi elimizde yok; Türkçeyi kaynak say
        h["orijinal"] = "tr" if h.get("dil") == "tr" else "en"
    orj = h["orijinal"]
    if orj not in h["diller"]:
        h["diller"][orj] = {"baslik": h.get("baslik") or "", "ozet": h.get("ozet") or ""}
    return h["diller"][orj]


def cevir(haberler, anahtar=None, gonder=None, onbellek_yolu=CEVIRI_ONBELLEK, kullanim=None):
    """Haberlerin eksik dillerini doldurur. Kaç metnin yeni çevrildiğini döndürür.
    Önceden çevrilmiş metinler önbellekten gelir; DeepL'e sadece yeni metinler gider ve aylık sınır aşılmaz.
    kullanim: (kullanilan, sinir) döndüren fonksiyon (denemeler için); verilmezse DeepL'e sorulur."""
    anahtar = anahtar if anahtar is not None else os.environ.get("DEEPL_KEY", "").strip()
    onbellek = _oku(onbellek_yolu, {})
    kayitli = dict(onbellek)  # dosyadaki hali (değiştiyse yeniden yazılır)

    # 1) Yapılacak işler: (öncelik, -tarih, kaynak dil, hedef dil, metin)
    isler = []
    for h in haberler:
        kaynak = _hazirla(h)
        for dil in DILLER:
            if dil == h["orijinal"]:
                continue
            mevcut = h["diller"].get(dil) or {}
            for alan in ("baslik", "ozet"):
                m = kaynak.get(alan) or ""
                if not m or mevcut.get(alan):
                    continue
                oncelik = 0 if dil in ("tr", "en") else (1 if alan == "baslik" else 2)
                isler.append((oncelik, -int(h.get("tarih", 0)), h["orijinal"], dil, m))
    isler.sort(key=lambda i: (i[0], i[1]))

    # 2) Önbellekte olmayanları bütçe içinde seç
    if anahtar:
        k = kullanim() if kullanim else deepl_kullanim(anahtar)
        butce = max(0, int(k[1] * BUTCE_ORANI) - k[0]) if k else YEDEK_BUTCE
    else:
        butce = 0
    secilen = {}  # (kaynak, hedef) -> [metin]
    harcanan = 0
    for _, _, kay, hed, m in isler:
        if _anahtar(m, hed) in onbellek or m in secilen.get((kay, hed), []):
            continue
        if harcanan + len(m) > butce:
            continue  # daha kısa bir metin hâlâ sığabilir
        secilen.setdefault((kay, hed), []).append(m)
        harcanan += len(m)

    # 3) Çevir
    yeni_cevrilen = 0
    for (kay, hed), metinler in secilen.items():
        ceviriler = deepl_cevir(metinler, anahtar, gonder, DEEPL_KAYNAK[kay], DEEPL_HEDEF[hed])
        if ceviriler:
            for m, c in zip(metinler, ceviriler):
                onbellek[_anahtar(m, hed)] = c
            yeni_cevrilen += len(ceviriler)

    # 4) Haberlere yaz; eski uygulamalar için baslik/ozet Türkçe
    kullanilan = {}
    for h in haberler:
        kaynak = h["diller"][h["orijinal"]]
        for dil in DILLER:
            if dil == h["orijinal"]:
                continue
            hedef = dict(h["diller"].get(dil) or {})
            for alan in ("baslik", "ozet"):
                m = kaynak.get(alan) or ""
                if not m:
                    hedef.setdefault(alan, "")
                    continue
                a = _anahtar(m, dil)
                if a in onbellek:
                    kullanilan[a] = onbellek[a]  # listede duran haberlerin çevirileri saklanır
                    hedef.setdefault(alan, onbellek[a])
            if hedef.get("baslik"):
                h["diller"][dil] = {"baslik": hedef["baslik"], "ozet": hedef.get("ozet", "")}
        tr = h["diller"].get("tr") or {}
        if tr.get("baslik"):
            h["baslik"], h["ozet"], h["dil"] = tr["baslik"], tr.get("ozet") or kaynak.get("ozet", ""), "tr"
        else:
            h["baslik"], h["ozet"], h["dil"] = kaynak.get("baslik", ""), kaynak.get("ozet", ""), h["orijinal"]
        if h["dil"] != h["orijinal"]:
            h["ceviri"] = True
        else:
            h.pop("ceviri", None)
    # Önbellekte sadece listede hâlâ duran haberlerin çevirileri kalır (dosya büyümez)
    if kullanilan != kayitli and (kullanilan or os.path.exists(onbellek_yolu)):
        os.makedirs(os.path.dirname(onbellek_yolu), exist_ok=True)
        with open(onbellek_yolu, "w", encoding="utf-8") as f:
            json.dump(kullanilan, f, ensure_ascii=False, indent=0)
    return yeni_cevrilen


def eksik_dil_sayisi(haberler):
    """Başlığı çevrilmemiş (haber, dil) sayısı."""
    return sum(1 for h in haberler for d in DILLER if not (h.get("diller") or {}).get(d, {}).get("baslik"))


# ---------------------------------------------------------------- birleştirme

def birlestir(eski, yeni, simdi):
    """Eski ve yeni haberleri kimliğe göre birleştirir; süresi dolanları atar, yeniden eskiye sıralar."""
    hepsi = {h["id"]: h for h in eski}
    hepsi.update({h["id"]: h for h in yeni})  # aynı kimlikte yeni bilgi geçerli
    kalan = []
    for h in hepsi.values():
        gun = OYUN_HABER_GUN if h.get("tur") == "oyun" else DIGER_HABER_GUN
        if h.get("tur") == "duyuru" and h["id"] not in {y["id"] for y in yeni}:
            continue  # duyurular.json'dan silinen duyuru uygulamadan da kalkar
        if int(h.get("tarih", 0)) >= simdi - gun * 86400:
            kalan.append(h)
    kalan.sort(key=lambda h: (-int(h["tarih"]), h["id"]))
    return kalan[:EN_FAZLA_HABER]


def uret(cikti, oyunlar=None, indir=_indir, bekle=BEKLEME):
    """yayin/haberler.json'u üretir. Özet sözlüğü döndürür."""
    simdi = int(time.time())
    bugun = datetime.datetime.now(datetime.timezone.utc).date()
    if oyunlar is None:
        oyunlar = _oku(os.path.join(cikti, "oyunlar.json"), [])
    yol = os.path.join(cikti, "haberler.json")
    eski = _oku(yol, {}).get("haberler", [])

    yeni = list(elle_duyurular(simdi))
    surucu = nvidia_haberi(indir)
    if surucu:
        yeni.append(surucu)
    oyun_sayisi = 0
    for o in haber_oyunlari(oyunlar, bugun):
        bulunan = oyun_haberleri(o, simdi, indir)
        oyun_sayisi += len(bulunan)
        yeni.extend(bulunan)
        if bekle:
            time.sleep(bekle)

    haberler = birlestir(eski, yeni, simdi)
    cevrilen = cevir(haberler)
    # Başlık ya da özet değiştiyse de (ör. temizleme düzeldiyse) dosya yeniden yazılır
    if haberler != eski or not os.path.exists(yol):
        os.makedirs(cikti, exist_ok=True)
        gecici = yol + ".gecici"
        with open(gecici, "w", encoding="utf-8") as f:
            json.dump({"sema": SEMA, "tarih": bugun.isoformat(), "haberler": haberler}, f,
                      ensure_ascii=False, indent=1)
        os.replace(gecici, yol)
    return {"toplam": len(haberler), "surucu": surucu["baslik"] if surucu else None, "oyun": oyun_sayisi,
            "cevrilen": cevrilen, "ingilizce": sum(1 for h in haberler if h.get("dil") == "en"),
            "eksik": eksik_dil_sayisi(haberler)}


if __name__ == "__main__":
    print(uret(sys.argv[1] if len(sys.argv) > 1 else os.path.join(KOK, "yayin")))
