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
     her dilin metni elle verilebilir (verilen diller DeepL'e gitmez). Süre sınırı yoktur: "Kaldırır Mı?"
     sekmesi sürüm geçmişi gibi çalışır; duyuru yalnız dosyadan silinirse kalkar.

Diller (0.8.0+): Her haberde "diller" alanı vardır: {"tr": {"baslik", "ozet"}, "en": {...}, "es": ...}.
NVIDIA haberini her dilde biz yazıyoruz. Steam duyuruları İngilizcedir, Kaldırır Mı? duyuruları Türkçedir;
eksik diller DeepL ile çevrilir. Eski uygulamalar için "baslik"/"ozet" alanları Türkçe kalır.
Anahtar GitHub'da gizli olarak (Settings > Secrets and variables > Actions > DEEPL_KEY) durur, depoya asla
yazılmaz. Her metin bir kez çevrilir ve data/ceviri_onbellek.json'da saklanır. DeepL'in ücretsiz aylık sınırı
aşılmasın diye önce Türkçe ve İngilizce, sonra diğer dillerde başlıklar, en son özetler çevrilir; sınır
yaklaşınca kalanlar o gün çevrilmez (uygulama o alanı İngilizce gösterir). Anahtar yoksa ya da DeepL'e
ulaşılamazsa haber orijinal dilinde kalır.

Tam metin (0.9.x+): Steam duyurularının tam içeriği (BBCode/HTML) basit bloklara çevrilir ve her haber ayrı
dosyaya yazılır: yayin/haber/<id>.json {"sema", "id", "tur", "baslik", "kaynak", "url", "tarih", "kapak",
"orijinal", "bloklar": [{"t": "p"|"h"|"li", "x"} | {"t": "img"|"link", "u"}], "diller": {dil: [bloklar]}}.
haberler.json'a yalnız "kapak" (ilk görsel, yoksa oyunun kapakUrl'si) ve "detay": true/false eklenir.
Tam metin Gemini (GEMINI_MODEL) ile çevrilir, DeepL'e hiç gitmez (DeepL yalnız başlık + özet): haber başına TEK
istek; modele yalnız metinler gider ve her dilde yalnız metin listesi döner (görsel adresleri ve blok türleri kodda
kaynak bloklardan konur: metinleri_yerlestir). Haber başına en fazla TAM_METIN_SINIR karakter çevrilir;
sonrası orijinal dilde kalır ve bloğa "ceviri": false yazılır. Bir dilin metin sayısı tutmazsa ya da dil
çevrilmeden (İngilizce) dönmüşse o dilin bütün metin blokları "ceviri": false (orijinal) kalır. Yapısı
tutmayan dil sonraki günlerde en fazla CEVIRI_EK_DENEME kez daha denenir ("ceviri_eksik": {dil: deneme},
"ceviri_tarih"); tutan diller korunur. Günde en fazla TAM_METIN_GUNLUK istek (data/haber_ceviri_butce.json;
YouTube FPS'in Gemini bütçesinden ayrı; hata türleri ve eleme nedenleri de orada sayılır). 503'te GEMINI_ZINCIR'deki
sıradaki model denenir, hepsi meşgulse haber ertesi güne kalır; 429'da o gün başka istek atılmaz. Çeviriler detay
dosyasında durur ("diller" ve kaynak blokların özeti "ceviri_ozet"); bloklar değişmedikçe haber tekrar çevrilmez.
Sürücü haberlerinin tam metin kaynağı yok: "detay": false. Listeden düşen haberin dosyası silinir.
Kaldırır Mı? sürüm duyurularının tam metni, kapağı ve görselleri data/surum_haberleri/X-Y-Z.json'dan gelir
(motor/surum_haberi.py): 7 dili elle yazılır, Gemini'ye gitmez. Dosyası olmayan ya da eksik olan duyuru "detay": false.

Bir kaynak o gün ulaşılamazsa önceki dosyadaki haberleri kaybolmaz: eski ve yeni haberler birleştirilir,
sadece süresi dolanlar (oyun haberleri 21 gün, sürücüler 45 gün) düşer. Listede en fazla EN_FAZLA_HABER haber
durur: önce sürücü ve Kaldırır Mı? haberlerine yer ayrılır, kalanı en yeni oyun haberleriyle dolar (birlestir).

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
import urllib.error
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gorunen_ad  # noqa: E402
import surum_haberi  # noqa: E402
import yetiskin  # noqa: E402

SEMA = 1  # 0.7.0 uygulaması sema 1 dışını reddeder; "diller"/"orijinal" eklemeleri geriye uyumlu, o yüzden 1 kalıyor
USER_AGENT = "KaldirirMi-veri/1.0 (+https://github.com/omrYGT/kaldirirmi-veri)"
EN_FAZLA_HABER = 120
OYUN_HABER_GUN = 21  # oyun duyuruları bu kadar gün listede kalır
SURUCU_HABER_GUN = 45  # sürücü haberleri (Kaldırır Mı? duyurularında süre sınırı yok)
OYUN_BASINA = 2  # bir oyundan en fazla kaç duyuru (günlerin birikmesinden sonra da: birlestir)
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
TAM_METIN_SINIR = 2500  # haber başına çevrilen tam metin karakteri (her hedef dilde aynı bölüm)
TAM_METIN_GUNLUK = 15  # tam metin çevirisi için günde en fazla bu kadar Gemini isteği
TAM_METIN_DILLER = ("tr", "es", "pt", "de", "fr", "ru")
TAM_METIN_CIKTI = 16384  # yanıtın token sınırı
GEMINI_MODEL = "gemini-3.5-flash-lite"
# 503 (model meşgul) olunca sıradaki model denenir (arac/youtube_fps.py'deki zincir gibi); her deneme günlük
# TAM_METIN_GUNLUK istek hakkından düşer
GEMINI_ZINCIR = (GEMINI_MODEL, "gemini-3.7-flash")
TAM_METIN_SURE = 8 * 60  # adım bu kadar saniyeyi geçince yeni istek başlatılmaz, kalanlar ertesi güne
GEMINI_ZAMAN_ASIMI = 120  # tek Gemini isteği için saniye
CEVIRI_EK_DENEME = 2  # yapısı tutmayan dil, farklı günlerde en fazla bu kadar daha denenir; sonra "ceviri": false kalır
GEMINI_ADRES = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
TAM_METIN_BUTCE = os.path.join(KOK, "data", "haber_ceviri_butce.json")
STEAM_RESIM_KOK = "https://clan.akamai.steamstatic.com/images"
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
_BBCODE = re.compile(r"\[/?(?:[a-z][a-z0-9*]*|\*)(?:[ =][^\]]*)?\]", re.I)  # [b], [url=...], [p align="start"], [*]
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


# ---------------------------------------------------------------- tam metin -> bloklar

_IMG = re.compile(r"\[img([^\]]*)\](.*?)\[/img\]", re.I | re.S)
_HTML_IMG = re.compile(r"<img\b[^>]*?\bsrc\s*=\s*[\"']([^\"']+)[\"'][^>]*>", re.I)
_YOUTUBE = re.compile(r"\[previewyoutube\s*=?\s*\"?([\w-]{6,})[^\]]*\].*?\[/previewyoutube\]", re.I | re.S)
_IFRAME_YT = re.compile(r"<iframe\b[^>]*?youtube(?:-nocookie)?\.com/embed/([\w-]{6,})[^>]*>.*?</iframe>", re.I | re.S)
_VIDEO = re.compile(r"\[video\b([^\]]*)\].*?\[/video\]", re.I | re.S)
_BASLIK = re.compile(r"\[(h[1-6])[^\]]*\](.*?)\[/\1\]|<(h[1-6])\b[^>]*>(.*?)</\3>", re.I | re.S)
_SATIR_SONU = re.compile(r"\[/?(?:p|br|hr|list|olist|quote|table|tr|carousel|code|spoiler)\b[^\]]*\]"
                         r"|</?(?:p|br|hr|div|ul|ol|blockquote|table|tr)\b[^>]*>", re.I)
_HUCRE = re.compile(r"\[/t[dh]\]|</t[dh]>", re.I)
_MADDE = re.compile(r"\[\*\]|<li\b[^>]*>", re.I)
_MADDE_SONU = re.compile(r"\[/\*\]|</li>", re.I)
_ISARET = "\x00"


def resim_adresi(u):
    """{STEAM_CLAN_IMAGE}/... yer tutucusunu gerçek adrese çevirir; http(s) değilse None."""
    u = html.unescape((u or "").strip().strip("\"'"))
    u = re.sub(r"\{STEAM_CLAN_IMAGE\}", STEAM_RESIM_KOK, u, flags=re.I)
    if u.startswith("//"):
        u = "https:" + u
    return u if re.match(r"https?://\S+$", u) else None


def _isaret(tur, deger):
    deger = re.sub(r"\s+", " ", deger or "").strip()
    return f"\n{_ISARET}{tur}{_ISARET}{deger}\n" if deger else "\n"


def _img(m):
    oz, ic = m.group(1), m.group(2)
    src = re.search(r"src\s*=\s*\"?([^\"\s\]]+)", oz, re.I) or re.match(r"\s*=\s*\"?([^\"\s\]]+)", oz)
    return _isaret("img", resim_adresi(src.group(1) if src else ic) or "")


def _video(m):
    oz = m.group(1)
    for alan in ("mp4", "webm"):
        a = re.search(alan + r"\s*=\s*\"([^\"]+)\"", oz, re.I)
        if a and resim_adresi(a.group(1)):
            return _isaret("link", resim_adresi(a.group(1)))
    return "\n"


def _duz(metin):
    """Satır içi kalan BBCode/HTML'yi atar, HTML kaçışlarını çözer, boşlukları sadeleştirir."""
    m = _BBCODE.sub("", metin)
    m = _HTML.sub("", m)
    m = html.unescape(m)
    m = m.replace("\\[", "[").replace("\\]", "]")
    m = re.sub(r"\\+(?=\s|$)", " ", m)
    return re.sub(r"\s+", " ", m).strip(" ·")


def bloklara_ayir(icerik):
    """Steam duyurusunun BBCode/HTML karışık içeriği -> [{"t": "p"|"h"|"li", "x"} | {"t": "img"|"link", "u"}].
    Görseller gerçek adrese çevrilir, YouTube ve video gömmeleri "link" olur; biçim artığı kalmaz."""
    if not icerik:
        return []
    m = icerik.replace("\r", "")
    m = _IMG.sub(_img, m)
    m = _HTML_IMG.sub(lambda x: _isaret("img", resim_adresi(x.group(1)) or ""), m)
    m = _YOUTUBE.sub(lambda x: _isaret("link", f"https://www.youtube.com/watch?v={x.group(1)}"), m)
    m = _IFRAME_YT.sub(lambda x: _isaret("link", f"https://www.youtube.com/watch?v={x.group(1)}"), m)
    m = _VIDEO.sub(_video, m)
    m = _BASLIK.sub(lambda x: _isaret("h", _duz(x.group(2) if x.group(2) is not None else x.group(4))), m)
    m = _MADDE.sub(f"\n{_ISARET}li{_ISARET}", m)
    m = _MADDE_SONU.sub("\n", m)
    m = _HUCRE.sub(" · ", m)
    m = _SATIR_SONU.sub("\n", m)
    bloklar = []
    bos_madde = False       # "[*][p]metin[/p]": maddenin metni sonraki satırda
    for satir in m.split("\n"):
        if satir.startswith(_ISARET):
            _, tur, deger = satir.split(_ISARET, 2)
            bos_madde = tur == "li" and not _duz(deger)
            if bos_madde:
                continue
        else:
            tur, deger = "p", satir
            if bos_madde and _duz(deger):
                tur, bos_madde = "li", False
        if tur in ("img", "link"):
            if deger and not (bloklar and bloklar[-1] == {"t": tur, "u": deger}):
                bloklar.append({"t": tur, "u": deger})
            continue
        x = _duz(deger)
        if not x:
            continue
        if tur == "p" and resim_adresi(x) and " " not in x:
            bloklar.append({"t": "link", "u": resim_adresi(x)})     # tek başına adres satırı
        else:
            bloklar.append({"t": tur, "x": x})
    return bloklar


def kapak_secimi(bloklar, oyun=None):
    """Haberin kapak görseli: ilk görsel bloğu, yoksa oyunun kapakUrl'si."""
    return next((b["u"] for b in bloklar if b["t"] == "img"), None) or (oyun or {}).get("kapakUrl")


def ceviri_bolumu(bloklar, sinir=TAM_METIN_SINIR):
    """Çevrilecek metin bloklarının sıra numaraları: baştan, toplam karakter sınırı aşılmadan (sınırı aşan ilk
    bloktan sonrası orijinal dilde kalır)."""
    secilen, toplam = [], 0
    for i, b in enumerate(bloklar):
        if "x" not in b:
            continue
        if toplam + len(b["x"]) > sinir:
            break
        secilen.append(i)
        toplam += len(b["x"])
    return secilen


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
    """Sürüm notundaki oyun adları (en fazla 5). Önce "... for the latest new games ... including X, Y, and Z."
    cümlesi, yoksa "Game Ready for X, Y and Z" başlığı. Oyun adı olmayan genel ifadeler ("updates supporting DLSS")
    alınmaz; ad bulunamazsa [] (özet genel cümleyle yazılır)."""
    if not notlar:
        return []
    duz = temizle(urllib.parse.unquote(notlar), en_fazla=2000)
    son = r"(?=\.\s+[A-Z]|\.\s*$|\s+This new )"          # cümle sonu; "S.T.A.L.K.E.R. 2" içindeki nokta değil
    m = (re.search(r"Game Ready Driver provides [^.]*?\bincluding (.+?)" + son, duz)
         or re.search(r"Game Ready (?:Driver )?(?:provides the best gaming experience )?for (.+?)" + son, duz))
    if not m:
        return []
    parca = re.split(r",\s*", m.group(1))
    if parca[-1].startswith("and "):                        # "X, Y, and Z": addaki "and" bölünmez
        parca[-1] = parca[-1][4:]
    else:
        parca[-1:] = re.split(r"\s+and\s+", parca[-1])
    genel = re.compile(r"^(?:the )?(?:latest|updates?)\b|technolog", re.I)
    return [p.strip(" .") for p in parca if 2 <= len(p.strip()) <= 60 and not genel.search(p.strip())][:5]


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


# ---------------------------------------------------------------- haber filtresi
# Steam duyurularından rutin, haber değeri olmayanlar elenir: haftalık ban raporları, rutin bakım / kesinti
# duyuruları, yalnız birkaç küçük düzeltme içeren hotfix'ler ve içeriği boş / çok kısa duyurular. Büyük
# güncellemeler, sezon ve yama notları hiçbir kuralla elenmez (KORUNAN). Kalıplar 7 dilde (tr en es pt de fr ru).
KISA_ICERIK = 120          # düz metni bundan kısa ve hiç maddesi olmayan duyuru "kısa"
HOTFIX_EN_FAZLA_MADDE = 8  # hotfix başlıklı duyuru bundan az/eşit madde ve ...
HOTFIX_EN_FAZLA_UZUNLUK = 1500   # ... bundan kısa düz metinle "yalnız birkaç küçük düzeltme"
BAKIM_EN_FAZLA_UZUNLUK = 1500    # bakım duyurusu bundan uzunsa (güncelleme içeriği de anlatıyordur) elenmez

_K = re.I | re.U
# Sezon / büyük güncelleme / genişleme / çıkış: hiçbir kuralla elenmez
_GUCLU = re.compile(
    r"\bseason\b|\bmajor update\b|\bbig update\b|\bexpansion\b|\bdlc\b|\brelease\b|\blaunch|\bupdate notes\b"
    r"|\bpatch ?notes\b|\bsezon|\bbüyük güncelleme|\bgenişleme|yama notları|güncelleme notları"
    r"|\btemporada\b|notas del parche|notas de (la )?actualizaci[oó]n|expansi[oó]n|lanzamiento"
    r"|notas de atualiza[cç][aã]o|notas do patch|expans[aã]o|lan[cç]amento"
    r"|\bsaison\b|patchnotes|patch-notes|erweiterung|gro[ßs]es update"
    r"|notes de (mise à jour|patch)|grosse mise à jour|extension"
    r"|сезон|крупное обновление|список изменений|дополнени|патч-ноут", _K)
# Kısa duyuruda ayrıca korunan: sürüm numaralı güncelleme / yama ("Update 44.2", "Patch 1.3", "v1.0.5")
_SURUMLU = re.compile(r"\b(update|patch|version|güncelleme|yama|sürüm|actualizaci[oó]n|parche|versi[oó]n"
                      r"|atualiza[cç][aã]o|vers[aã]o|aktualisierung|mise à jour|обновлени\w*|патч|верси\w*)"
                      r"\s*#?\s*v?\d|\bv\d+(\.\d+)+", _K)
_BAN = re.compile(
    r"\bban ?waves?\b|\bweekly bans?\b|\bbans? (notice|report|update|list|announcement)s?\b|\bbanned accounts\b"
    r"|\banti-?cheat (report|update|statistics)\b"
    r"|\bban (raporu|duyurusu|dalgası)|haftalık (ban|yasaklama)|yasaklama (raporu|duyurusu|dalgası)|yasaklanan hesap"
    r"|oleada de (baneos|bloqueos)|baneos semanales|informe de (baneos|sanciones)|cuentas baneadas"
    r"|onda de banimentos|banimentos semanais|relat[oó]rio de banimento|contas banidas"
    r"|bannwelle|sperrwelle|w[öo]chentliche (sperren|bans)|gesperrte konten"
    r"|vague de bannissements|bannissements hebdomadaires|rapport de bannissement|comptes bannis"
    r"|волна (банов|блокировок)|еженедельн\w* (баны|блокировк\w*)|заблокированн\w* аккаунт|отчёт о блокировк", _K)
_BAKIM = re.compile(
    r"\bmaintenance\b|\bscheduled downtime\b|\bserver (outage|downtime|restart|maintenance)s?\b"
    r"|\bservers? (are |is )?(down|offline)\b|\boutage\b"
    r"|\bbakım\b|\bbakim\b|sunucu (bakımı|kesintisi)|planlı kesinti|\bkesinti\b"
    r"|mantenimiento|ca[ií]da de (los )?servidores|manuten[cç][aã]o|servidores (fora do ar|offline)"
    r"|wartung|serverausfall|server-?wartung|wartungsarbeiten"
    r"|maintenance programmée|interruption de service|serveurs (hors ligne|indisponibles)"
    r"|технически\w* работ|профилактик|обслуживани\w* сервер|сервер\w* недоступн", _K)
# Bakım duyurusunda etkinlik / güncelleme de anlatılıyorsa elenmez ("Winter Event and Maintenance")
_BAKIM_ISTISNA = re.compile(r"\bevent\b|\bupdate\b|etkinlik|güncelleme|evento|actualizaci|atualiza|veranstaltung"
                            r"|aktualisierung|événement|mise à jour|событи|обновлени", _K)
_HOTFIX = re.compile(r"\bhot ?fix(es)?\b|\bquick ?fix(es)?\b|\bminor fix(es)?\b|\bsmall fix(es)?\b"
                     r"|\bcompatibility fix\b|küçük düzeltme|hızlı düzeltme|hızlı yama|correcci[oó]n r[aá]pida"
                     r"|parche r[aá]pido|corre[cç][aã]o r[aá]pida|kleine korrektur|schnellkorrektur"
                     r"|correctif|исправлени\w*|хотфикс", _K)
# Hotfix'i bile korur (sezonla ya da büyük güncellemeyle gelen düzeltme)
_HOTFIX_KORUMA = re.compile(r"\bseason\b|\bmajor update\b|\bexpansion\b|\bdlc\b|\brelease\b|\bsezon|\btemporada\b"
                            r"|\bsaison\b|сезон", _K)


def icerik_olcusu(icerik):
    """Steam duyurusunun (BBCode / HTML) düz metin uzunluğu ve madde sayısı."""
    icerik = icerik or ""
    return len(temizle(icerik, 10 ** 9)), len(_MADDE.findall(icerik))


def elenme_nedeni(baslik, icerik=None):
    """Duyuru elenecekse kural adı ("ban", "bakim", "hotfix", "kisa"), yoksa None. icerik=None: yalnız başlık
    kuralları (ban, bakım) uygulanır (içeriği elde olmayan eski haberler)."""
    baslik = baslik or ""
    if _GUCLU.search(baslik):
        return None
    if _BAN.search(baslik):
        return "ban"
    if icerik is None:
        if _BAKIM.search(baslik) and not _BAKIM_ISTISNA.search(baslik):
            return "bakim"
        return None
    uzunluk, madde = icerik_olcusu(icerik)
    if _BAKIM.search(baslik) and not _BAKIM_ISTISNA.search(baslik) and uzunluk < BAKIM_EN_FAZLA_UZUNLUK:
        return "bakim"
    if (_HOTFIX.search(baslik) and not _HOTFIX_KORUMA.search(baslik)
            and madde <= HOTFIX_EN_FAZLA_MADDE and uzunluk < HOTFIX_EN_FAZLA_UZUNLUK):
        return "hotfix"
    if uzunluk < KISA_ICERIK and madde == 0 and not _SURUMLU.search(baslik):
        return "kisa"
    return None


# ---------------------------------------------------------------- BÜYÜK HARF -> doğal yazım
KISALTMALAR = {
    "PC", "PS4", "PS5", "XBOX", "DLC", "DLCS", "FPS", "RPG", "MMO", "MMORPG", "PVP", "PVE", "NPC", "NPCS", "XP", "HP",
    "UI", "UX", "HUD", "HDR", "DLSS", "FSR", "XESS", "RTX", "GPU", "CPU", "RAM", "VRAM", "AI", "VR", "AR", "4K",
    "FAQ", "QA", "QOL", "BETA", "AMA", "PTR", "PTS", "TTK", "MVP", "EU", "NA", "US", "UK", "EA", "FC", "TV", "OST",
    "API", "SDK", "LTM", "ID", "OK", "GOTY", "AAA", "TGA", "PVPVE", "2D", "3D", "UTC", "CET", "PST", "PT", "ET",
}
_KUCUK_KELIME = {"a", "an", "and", "the", "of", "in", "on", "at", "to", "for", "or", "nor", "but", "by", "with",
                 "from", "as", "vs", "via"}
_KELIME = re.compile(r"[^\W\d_]+(?:['’][^\W\d_]+)?|\w+", re.U)


def tamamen_buyuk_mu(metin):
    harfler = [c for c in metin or "" if c.isalpha()]
    return len(harfler) >= 4 and sum(c.isupper() for c in harfler) / len(harfler) >= 0.9


def dogal_yazim(metin, korunan=(), baslik=False):
    """Tamamen BÜYÜK HARF metni doğal yazıma çevirir; değilse olduğu gibi döner. Kısaltmalar (KISALTMALAR), rakam
    içeren sözcükler (S25, V1.2), Roma rakamları ve korunan sözcükler (oyun adının sözcükleri) olduğu gibi kalır.
    baslik=True: İngilizce başlık yazımı (her sözcük büyük harfle, bağlaçlar küçük); değilse cümle düzeni."""
    if not tamamen_buyuk_mu(metin):
        return metin
    koru = {k.upper() for k in KISALTMALAR} | {k.upper() for k in korunan if k}
    cumle_basi = [True]

    def cevir(m):
        s = m.group(0)
        bas = cumle_basi[0]
        cumle_basi[0] = False
        if (s.upper() in koru or any(c.isdigit() for c in s)
                or re.fullmatch(r"[IVX]{2,4}", s)):
            return s
        k = s.lower()
        if bas or (baslik and k not in _KUCUK_KELIME):
            return k[:1].upper() + k[1:]
        return k

    parcalar, son = [], 0
    for m in _KELIME.finditer(metin):
        ara = metin[son:m.start()]
        if re.search(r"[.!?:]\s*$", ara) or (son == 0 and not ara.strip()):
            cumle_basi[0] = True
        parcalar.append(ara)
        parcalar.append(cevir(m))
        son = m.end()
    parcalar.append(metin[son:])
    return "".join(parcalar)


def orijinal_baslik(h):
    """Haberin kaynak dildeki başlığı (çevrilmiş haberde diller[orijinal].baslik)."""
    return ((h.get("diller") or {}).get(h.get("orijinal") or "en") or {}).get("baslik") or h.get("baslik") or ""


def _oyun_adi_sozcukleri(ad):
    return {w for w in _KELIME.findall(ad or "") if w.isupper() or any(c.isdigit() for c in w)}


def oyun_haberleri(oyun, simdi, indir=_indir, elenen=None):
    """Bir oyunun son resmî Steam duyuruları. Rutin duyurular (elenme_nedeni) elenir ve OYUN_BASINA sınırına
    sayılmaz; elenen: liste verilirse elenenler (kural, başlık) buraya eklenir."""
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
        neden = elenme_nedeni(baslik, h.get("contents") or "")
        if neden:
            if elenen is not None:
                elenen.append((neden, oyun.get("ad", ""), baslik))
            continue
        koru = _oyun_adi_sozcukleri(oyun.get("ad"))
        sonuc.append({
            "id": f"steam-{h.get('gid')}",
            "tur": "oyun",
            "baslik": dogal_yazim(baslik, koru, baslik=True),
            "ozet": dogal_yazim(temizle(h.get("contents") or ""), koru),
            "url": h.get("url") or f"https://store.steampowered.com/news/app/{oyun['id']}",
            "tarih": tarih,
            "kaynak": oyun.get("ad", ""),
            "oyunId": oyun["id"],
            "dil": "en",
            "orijinal": "en",
            "_icerik": h.get("contents") or "",   # tam metin: ayrı dosyaya gider, haberler.json'a yazılmaz
        })
        if len(sonuc) >= OYUN_BASINA:
            break
    return sonuc


def elle_duyurular(yol=DUYURULAR):
    """data/duyurular.json'daki Kaldırır Mı? duyuruları (süre sınırı yok). Tarih "2026-12-01" biçiminde yazılır."""
    sonuc = []
    for d in _oku(yol, {}).get("duyurular", []):
        try:
            tarih = datetime.datetime.fromisoformat(str(d["tarih"])).replace(tzinfo=datetime.timezone.utc)
        except (KeyError, ValueError):
            continue
        if not d.get("baslik") or not d.get("id"):
            continue
        diller = {"tr": {"baslik": d["baslik"], "ozet": d.get("ozet", "")}}
        for dil, metin in (d.get("diller") or {}).items():  # elle yazılmış çeviriler (isteğe bağlı)
            if dil in DILLER and isinstance(metin, dict) and metin.get("baslik"):
                diller[dil] = {"baslik": metin["baslik"], "ozet": metin.get("ozet", "")}
        for dil, metin in ((surum_haberi.yayindaki(d["id"]) or {}).get("diller") or {}).items():
            diller.setdefault(dil, {"baslik": metin["baslik"], "ozet": metin["ozet"]})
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


def cevir(haberler, anahtar=None, gonder=None, onbellek_yolu=CEVIRI_ONBELLEK, kullanim=None, istatistik=None):
    """Haberlerin eksik dillerini doldurur. Kaç metnin yeni çevrildiğini döndürür.
    Önceden çevrilmiş metinler önbellekten gelir; DeepL'e sadece yeni metinler gider ve aylık sınır aşılmaz.
    kullanim: (kullanilan, sinir) döndüren fonksiyon (denemeler için); verilmezse DeepL'e sorulur.
    Sadece başlık + özet; tam metin DeepL'e gitmez (tam_metin_cevir, Gemini). istatistik: verilirse
    "kullanim_orani" (DeepL aylık kullanımı) yazılır."""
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
    k = None
    if anahtar:
        k = kullanim() if kullanim else deepl_kullanim(anahtar)
        butce = max(0, int(k[1] * BUTCE_ORANI) - k[0]) if k else YEDEK_BUTCE
    else:
        butce = 0
    if istatistik is not None:
        istatistik["kullanim_orani"] = round(k[0] / k[1], 3) if k and k[1] else None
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


class GeminiGecici(Exception):
    """503 / 500 / 502 / 504: model meşgul; haber ertesi güne kalır."""


class GeminiKota(Exception):
    """429: kota / hız sınırı; o gün başka istek atılmaz."""


def kota_gunu(simdi=None):
    """Gemini'nin günlük sınırının günü: Pasifik saatiyle gece yarısı sıfırlanır (arac/youtube_fps.py ile aynı)."""
    simdi = simdi or datetime.datetime.now(datetime.timezone.utc)
    try:
        from zoneinfo import ZoneInfo
        return simdi.astimezone(ZoneInfo("America/Los_Angeles")).date().isoformat()
    except Exception:  # noqa: BLE001  (tzdata yok)
        return (simdi.astimezone(datetime.timezone.utc) - datetime.timedelta(hours=8)).date().isoformat()


def hata_turu(e):
    """Hatanın sır içermeyen kısa türü (rapor için): "HTTP 503", "zaman aşımı", "ağ", "JSON ayrıştırma"..."""
    import socket
    if isinstance(e, (GeminiGecici, GeminiKota)):
        return str(e).split(" (")[0] if str(e).startswith("HTTP") else type(e).__name__
    if isinstance(e, urllib.error.HTTPError):
        return f"HTTP {e.code}"
    if isinstance(e, (socket.timeout, TimeoutError)) or (
            isinstance(e, urllib.error.URLError) and isinstance(e.reason, (socket.timeout, TimeoutError))):
        return "zaman aşımı"
    if isinstance(e, urllib.error.URLError):
        return "ağ"
    if isinstance(e, ValueError):
        return "JSON ayrıştırma"
    return type(e).__name__


def _gemini_gonder(govde, anahtar, model=GEMINI_MODEL):
    istek = urllib.request.Request(GEMINI_ADRES.format(model=model), data=json.dumps(govde).encode("utf-8"),
                                   method="POST", headers={"x-goog-api-key": anahtar,
                                                           "Content-Type": "application/json",
                                                           "User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(istek, timeout=GEMINI_ZAMAN_ASIMI) as r:
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        if e.code == 429:
            raise GeminiKota(f"HTTP 429") from e
        if e.code in (500, 502, 503, 504):
            raise GeminiGecici(f"HTTP {e.code}") from e
        raise


def ceviri_istemi(metinler):
    return (
        "Translate every string of this news article from English into Turkish (tr), Spanish (es), "
        "Brazilian Portuguese (pt), German (de), French (fr) and Russian (ru).\n"
        "Return ONLY a JSON object: {\"tr\": [...], \"es\": [...], \"pt\": [...], \"de\": [...], \"fr\": [...], "
        f"\"ru\": [...]}}. Each list has exactly {len(metinler)} strings: the translations of the input strings, in the "
        "same order, written in that list's language. Never copy an English sentence unchanged.\n"
        "Do NOT translate: game names, graphics setting / preset names (Low, Medium, High, Ultra, Epic, ...), "
        "numbers and version numbers, units, and technical terms or acronyms (DLSS, FSR, XeSS, FPS, RTX, ray "
        "tracing, ...). Keep them exactly as written inside the translated sentence.\n"
        "Texts:\n" + json.dumps(metinler, ensure_ascii=False))


def ceviri_semasi(sayi):
    """Yanıtın biçimi: her dilde tam olarak [sayi] metin."""
    liste = {"type": "ARRAY", "items": {"type": "STRING"}, "minItems": sayi, "maxItems": sayi}
    return {"type": "OBJECT", "properties": {dil: liste for dil in TAM_METIN_DILLER},
            "required": list(TAM_METIN_DILLER), "propertyOrdering": list(TAM_METIN_DILLER)}


def metinleri_yerlestir(kaynak, metinler):
    """Bir dilin çevrilmiş metinlerini kaynak bloklara yerleştirir; tür, sıra ve görsel / bağlantı adresleri kaynaktan
    gelir. Dönüş: (bloklar, None) ya da (None, neden): "dil yok", "metin sayısı", "boş metin",
    "çevrilmemiş (İngilizceyle aynı)"."""
    if metinler is None:
        return None, "dil yok"
    if not isinstance(metinler, list) or len(metinler) != sum("x" in k for k in kaynak):
        return None, "metin sayısı"
    if not all(isinstance(m, str) and m.strip() for m in metinler):
        return None, "boş metin"
    sira = iter(metinler)
    ceviri = [{"t": k["t"], "x": next(sira)} if "x" in k else dict(k) for k in kaynak]
    if cevrilmemis(kaynak, ceviri):
        return None, "çevrilmemiş (İngilizceyle aynı)"
    return ceviri, None


def cevrilmemis(kaynak, ceviri):
    """Dil çevrilmeden dönmüş mü: cümle bloklarının (6+ kelime, 40+ karakter) en az yarısı kaynakla aynı.
    Kısa bloklar (takım, sürüm, ürün adları) aynı kalabilir; onlara bakılmaz."""
    cumle = [(k["x"], c["x"]) for k, c in zip(kaynak, ceviri)
             if "x" in k and len(k["x"]) >= 40 and len(k["x"].split()) >= 6]
    return bool(cumle) and sum(a == b for a, b in cumle) * 2 >= len(cumle)


class SureDoldu(Exception):
    """Tam metin adımının süre sınırı (TAM_METIN_SURE) doldu: yeni istek başlatılmaz."""


def gemini_cevir(bloklar, anahtar, gonder=None, sayac=None, bekle=20, modeller=GEMINI_ZINCIR, sure_var=None):
    """Blokları TEK istekte 6 dile çevirir: {dil: bloklar ya da None (yapı tutmadı)}. 503'te zincirdeki sıradaki
    model denenir (flash-lite -> flash); hepsi meşgulse GeminiGecici. sayac: {"istek": n} her istekte artar; "tekrar"
    503 sonrası deneme; son çağrının "son_model"i (cevap veren model) ve "son_nedenler"i {dil: elenme nedeni}.
    gonder(govde, model) -> generateContent yanıtı."""
    gonder = gonder or (lambda govde, model: _gemini_gonder(govde, anahtar, model))
    sayac = {} if sayac is None else sayac
    metinler = [b["x"] for b in bloklar if "x" in b]
    govde = {"contents": [{"parts": [{"text": ceviri_istemi(metinler)}]}],
             "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2,
                                  "responseSchema": ceviri_semasi(len(metinler)),
                                  "maxOutputTokens": TAM_METIN_CIKTI}}
    for i, model in enumerate(modeller):
        sayac["istek"] = sayac.get("istek", 0) + 1
        try:
            cevap = gonder(govde, model)
            sayac["son_model"] = model
            break
        except GeminiGecici:
            if i == len(modeller) - 1 or sayac["istek"] >= TAM_METIN_GUNLUK:
                raise
            if sure_var is not None and not sure_var():
                raise SureDoldu("süre sınırı") from None   # 503 sonrası zincirdeki model süre bitince denenmez
            sayac["tekrar"] = sayac.get("tekrar", 0) + 1      # 503 sonrası sıradaki modelle deneme
            if bekle:
                time.sleep(bekle)
    try:
        veri = json.loads(cevap["candidates"][0]["content"]["parts"][0]["text"])
    except (KeyError, IndexError, TypeError, ValueError):
        veri = None
    nedenler = sayac["son_nedenler"] = {}
    if not isinstance(veri, dict):
        yarim = isinstance(cevap, dict) and (cevap.get("candidates") or [{}])[0].get("finishReason") == "MAX_TOKENS"
        neden = "yanıt yarım kaldı (token sınırı)" if yarim else "yanıt JSON değil"
        nedenler.update({dil: neden for dil in TAM_METIN_DILLER})
        return {dil: None for dil in TAM_METIN_DILLER}
    sonuc = {}
    for dil in TAM_METIN_DILLER:
        sonuc[dil], neden = metinleri_yerlestir(bloklar, veri.get(dil))
        if neden:
            nedenler[dil] = neden
    return sonuc


def ceviri_ozeti(bloklar):
    return hashlib.sha1(json.dumps(bloklar, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def _dil_bloklari(bloklar, son, ceviri):
    """Çevrilen bölüm (0..son) + sonrası orijinal ("ceviri": false). ceviri None: bütün metin orijinal."""
    liste = []
    for i, b in enumerate(bloklar):
        if ceviri is not None and i <= son:
            liste.append(dict(ceviri[i]))
        elif "x" in b:
            liste.append({**b, "ceviri": False})
        else:
            liste.append(dict(b))
    return liste


def _eksik_diller(det):
    """Önceki denemede yapısı tutmayan diller: {dil: deneme sayısı}."""
    e = det.get("ceviri_eksik")
    return {d: n for d, n in e.items() if d in TAM_METIN_DILLER and isinstance(n, int)} if isinstance(e, dict) else {}


def tam_metin_cevir(detaylar, anahtar=None, gonder=None, butce_yolu=TAM_METIN_BUTCE, simdi=None, bekle=20,
                    saat=time.monotonic, sure_siniri=TAM_METIN_SURE):
    """Detayların tam metnini Gemini ile çevirir. Önce hiç çevrilmemişler (yeniden eskiye), sonra önceki bir günde
    yapısı tutmayan dili olanlar (her dil en fazla CEVIRI_EK_DENEME kez daha, farklı günlerde; tutan diller korunur).
    Dönüş: {"cevrilen": haber, "atlanan": haber (bugün yapılamayan), "istek", "tekrar" (503 sonrası diğer modelle
    deneme), "hata" (ertesi güne kalan haber), "hata_turu" {tür: n}, "uyusmaz" (yapısı tutmayan dil),
    "uyusmaz_neden" {neden: n}, "kota" (429)}; günlük sayaçlar data/haber_ceviri_butce.json'da da durur."""
    anahtar = anahtar if anahtar is not None else os.environ.get("GEMINI_API_KEY", "").strip()
    gun = kota_gunu(simdi)
    butce = _oku(butce_yolu, {})
    if butce.get("tarih") != gun:
        butce = {"tarih": gun, "istek": 0}
    for a in ("tekrar", "hata", "uyusmaz"):
        butce.setdefault(a, 0)
    for a in ("hata_turu", "uyusmaz_neden"):
        if not isinstance(butce.get(a), dict):
            butce[a] = {}
    once = json.loads(json.dumps(butce))
    sonuc = {"cevrilen": 0, "atlanan": 0, "yeniden": 0, "sure_ertesi": 0}
    basla = saat()

    def sure_var():
        return saat() - basla < sure_siniri
    durdu = False
    isler = []
    for det in detaylar.values():
        if det.get("tur") == "duyuru":
            continue                           # sürüm haberinin bütün dilleri elle yazılır (surum_haberi)
        bolum = ceviri_bolumu(det["bloklar"])
        ozet = ceviri_ozeti(det["bloklar"])
        if not bolum:
            continue
        if det.get("ceviri_ozet") == ozet and det.get("diller"):
            eksik = _eksik_diller(det)
            tekrar = {d: n for d, n in eksik.items() if n <= CEVIRI_EK_DENEME}
            if not tekrar or det.get("ceviri_tarih") == gun:
                continue                       # çevrildi; ya da yeniden denenecek dil yok / bugün zaten denendi
            isler.append((1, -int(det.get("tarih") or 0), det, bolum, ozet, tekrar))
        else:
            isler.append((0, -int(det.get("tarih") or 0), det, bolum, ozet, None))
    for _, _, det, bolum, ozet, tekrar in sorted(isler, key=lambda x: x[:2]):
        if tekrar is None:
            for a in ("diller", "ceviri_ozet", "ceviri_model", "ceviri_eksik", "ceviri_tarih"):
                det.pop(a, None)
        if not anahtar or durdu or butce["istek"] >= TAM_METIN_GUNLUK:
            if tekrar is None:
                sonuc["atlanan"] += 1
            continue
        if not sure_var():
            sonuc["sure_ertesi"] += 1                  # süre sınırı: yeni istek yok, haber ertesi güne
            sonuc["atlanan"] += tekrar is None
            continue
        son = bolum[-1]
        try:
            ceviriler = gemini_cevir(det["bloklar"][:son + 1], anahtar, gonder, butce, bekle, sure_var=sure_var)
        except SureDoldu:
            sonuc["sure_ertesi"] += 1
            sonuc["atlanan"] += tekrar is None
            continue
        except GeminiKota as e:
            print(f"  Gemini tam metin: {hata_turu(e)}; kalanlar yarın")
            butce["kota"] = True
            durdu = True
            sonuc["atlanan"] += tekrar is None
            continue
        except Exception as e:  # noqa: BLE001 - 503 ya da ağ: haber ertesi güne
            tur = hata_turu(e)
            print(f"  Gemini tam metin ({det['id']}): {tur}; ertesi güne")
            butce["hata"] += 1
            butce["hata_turu"][tur] = butce["hata_turu"].get(tur, 0) + 1
            sonuc["atlanan"] += tekrar is None
            continue
        model = butce.pop("son_model", GEMINI_MODEL)
        son_nedenler = butce.pop("son_nedenler", {})
        if tekrar is None:
            eksik = {}
            det["diller"] = {dil: _dil_bloklari(det["bloklar"], son, c) for dil, c in ceviriler.items()}
            det["ceviri_ozet"] = ozet
            det["ceviri_model"] = model
            sonuc["cevrilen"] += 1
            denenen = TAM_METIN_DILLER
        else:
            eksik = _eksik_diller(det)
            denenen = list(tekrar)
            sonuc["yeniden"] += 1
        for dil in denenen:
            if ceviriler.get(dil) is None:
                eksik[dil] = eksik.get(dil, 0) + 1
                butce["uyusmaz"] += 1
                neden = son_nedenler.get(dil, "bilinmiyor")
                butce["uyusmaz_neden"][neden] = butce["uyusmaz_neden"].get(neden, 0) + 1
            else:
                det["diller"][dil] = _dil_bloklari(det["bloklar"], son, ceviriler[dil])
                eksik.pop(dil, None)
        if eksik:
            det["ceviri_eksik"] = eksik
            det["ceviri_tarih"] = gun
        else:
            det.pop("ceviri_eksik", None)
            det.pop("ceviri_tarih", None)
    butce.pop("son_model", None)
    butce.pop("son_nedenler", None)
    if butce != once:
        os.makedirs(os.path.dirname(butce_yolu), exist_ok=True)
        with open(butce_yolu, "w", encoding="utf-8") as f:
            json.dump(butce, f, ensure_ascii=False)
    sonuc.update({a: butce.get(a, 0) for a in ("istek", "tekrar", "hata", "uyusmaz")}, kota=bool(butce.get("kota")),
                 hata_turu=dict(butce["hata_turu"]), uyusmaz_neden=dict(butce["uyusmaz_neden"]))
    return sonuc


def eksik_dil_sayisi(haberler):
    """Başlığı çevrilmemiş (haber, dil) sayısı."""
    return sum(1 for h in haberler for d in DILLER if not (h.get("diller") or {}).get(d, {}).get("baslik"))


# ---------------------------------------------------------------- birleştirme

def _haber_sirasi(h):
    return -int(h.get("tarih", 0)), h["id"]


def birlestir(eski, yeni, simdi):
    """Eski ve yeni haberleri kimliğe göre birleştirir, süresi dolanları atar, yeniden eskiye sıralar. Sürücü ve
    Kaldırır Mı? haberlerinin hepsi kalır; EN_FAZLA_HABER'in kalanı, oyun başına en fazla OYUN_BASINA olmak üzere
    en yeni oyun haberleriyle dolar."""
    hepsi = {h["id"]: h for h in eski}
    hepsi.update({h["id"]: h for h in yeni})  # aynı kimlikte yeni bilgi geçerli
    yeni_idler = {h["id"] for h in yeni}
    ayrilan, oyun, oyun_sayisi = [], [], {}
    for h in sorted(hepsi.values(), key=_haber_sirasi):
        if h.get("tur") == "duyuru":
            if h["id"] in yeni_idler:  # duyurular.json'dan silinen duyuru uygulamadan da kalkar
                ayrilan.append(h)
            continue
        oyun_mu = h.get("tur") == "oyun"
        if int(h.get("tarih", 0)) < simdi - (OYUN_HABER_GUN if oyun_mu else SURUCU_HABER_GUN) * 86400:
            continue
        if not oyun_mu:
            ayrilan.append(h)
            continue
        kimlik = h.get("oyunId") or h.get("kaynak")
        oyun_sayisi[kimlik] = oyun_sayisi.get(kimlik, 0) + 1
        if oyun_sayisi[kimlik] <= OYUN_BASINA:
            oyun.append(h)
    return sorted(ayrilan + oyun[:max(0, EN_FAZLA_HABER - len(ayrilan))], key=_haber_sirasi)


def detay_dosyalari(haberler, klasor, oyunlar=None):
    """Steam haberlerinin tam metin detayları: bugün indirilen içerikten (_icerik) ya da önceki dosyadan. Sürüm
    duyurularınınki data/surum_haberleri'nden (surum_haberi).
    haberler'e "kapak" ve "detay" yazar, _icerik alanını siler. Dönüş: {id: detay} (çevrilmemiş hâliyle)."""
    oyun = {o.get("id"): o for o in oyunlar or []}
    detaylar = {}
    for h in haberler:
        icerik = h.pop("_icerik", None)
        haber = surum_haberi.yayindaki(h["id"]) if h.get("tur") == "duyuru" else None
        if haber:
            detaylar[h["id"]] = {
                "sema": SEMA, "id": h["id"], "tur": "duyuru", "baslik": h["baslik"], "kaynak": h["kaynak"],
                "url": h.get("url", ""), "tarih": h.get("tarih"), "kapak": haber["kapak"], "orijinal": "tr",
                "bloklar": haber["bloklar"], "diller": {dil: haber["diller"][dil]["bloklar"] for dil in surum_haberi.DILLER}}
            h["detay"] = True
            h["kapak"] = haber["kapak"]
            continue
        if h.get("tur") != "oyun":
            h["detay"] = False
            h.pop("kapak", None)
            continue
        eski = _oku(os.path.join(klasor, f"{h['id']}.json"), {})
        bloklar = bloklara_ayir(icerik) if icerik else eski.get("bloklar") or []
        if not any("x" in b for b in bloklar):
            h["detay"] = False
            h.pop("kapak", None)
            continue
        kapak = kapak_secimi(bloklar, oyun.get(h.get("oyunId")))
        det = {"sema": SEMA, "id": h["id"], "tur": "oyun", "baslik": (h.get("diller") or {}).get(
                   h.get("orijinal", "en"), {}).get("baslik") or h.get("baslik", ""),
               "kaynak": h.get("kaynak") or "Steam", "url": h.get("url") or
               f"https://store.steampowered.com/news/app/{h.get('oyunId')}", "tarih": h.get("tarih"),
               "kapak": kapak, "orijinal": h.get("orijinal", "en"), "bloklar": bloklar}
        if eski.get("ceviri_ozet") == ceviri_ozeti(bloklar) and eski.get("diller"):
            # aynı bloklar daha önce çevrildi: çeviri detay dosyasından gelir, tekrar istenmez
            det.update(diller=eski["diller"], ceviri_ozet=eski["ceviri_ozet"],
                       **{a: eski[a] for a in ("ceviri_model", "ceviri_eksik", "ceviri_tarih") if eski.get(a)})
        detaylar[h["id"]] = det
        h["detay"] = True
        if kapak:
            h["kapak"] = kapak
        else:
            h.pop("kapak", None)
    return detaylar


def detaylari_yaz(detaylar, klasor):
    """yayin/haber/<id>.json dosyalarını yazar (değiştiyse); listede olmayan haberlerin dosyalarını siler.
    Dönüş: (yazılan, silinen)."""
    os.makedirs(klasor, exist_ok=True)
    yazilan = 0
    for hid, det in detaylar.items():
        yol = os.path.join(klasor, f"{hid}.json")
        if _oku(yol, None) != det:
            with open(yol + ".gecici", "w", encoding="utf-8") as f:
                json.dump(det, f, ensure_ascii=False, separators=(",", ":"))
            os.replace(yol + ".gecici", yol)
            yazilan += 1
    silinen = 0
    for ad in os.listdir(klasor):
        if ad.endswith(".json") and ad[:-5] not in detaylar:
            os.remove(os.path.join(klasor, ad))
            silinen += 1
    return yazilan, silinen


def haricsiz(haberler):
    """Listeden çıkarılan oyunların (data/haric_oyunlar.json) önceki günlerden kalan haberleri yayından kalkar."""
    haric = yetiskin.haric_oyunlar()
    return [h for h in haberler if h.get("oyunId") not in haric]


def uret(cikti, oyunlar=None, indir=_indir, bekle=BEKLEME):
    """yayin/haberler.json'u ve yayin/haber/<id>.json detaylarını üretir. Özet sözlüğü döndürür."""
    simdi = int(time.time())
    bugun = datetime.datetime.now(datetime.timezone.utc).date()
    if oyunlar is None:
        oyunlar = _oku(os.path.join(cikti, "oyunlar.json"), [])
    yol = os.path.join(cikti, "haberler.json")
    eski = _oku(yol, {}).get("haberler", [])
    eski_metin = json.dumps(eski, ensure_ascii=False, sort_keys=True)   # aşağıda eski haberler yerinde düzeltilir

    yeni = elle_duyurular()
    surucu = nvidia_haberi(indir)
    if surucu:
        yeni.append(surucu)
    oyun_sayisi = 0
    elenen = []
    for o in haber_oyunlari(oyunlar, bugun):
        bulunan = oyun_haberleri(o, simdi, indir, elenen=elenen)
        oyun_sayisi += len(bulunan)
        yeni.extend(bulunan)
        if bekle:
            time.sleep(bekle)

    # Önceki günlerden kalan oyun haberlerine de başlık kuralları (ban, bakım) uygulanır: içerikleri elde yok
    yeni_id = {y["id"] for y in yeni}
    kalan_eski = [h for h in haricsiz(eski) if not (h.get("tur") == "oyun" and h["id"] not in yeni_id
                                          and elenme_nedeni(orijinal_baslik(h)))]
    eski_elenen = len(eski) - len(kalan_eski)
    haberler = birlestir(kalan_eski, yeni, simdi)
    for h in haberler:   # kaynak (oyun adı) görünen addır: ™ ® © yok (eski günlerden kalan haberler dahil)
        if isinstance(h.get("kaynak"), str):
            h["kaynak"] = gorunen_ad.temizle(h["kaynak"])
    klasor = os.path.join(cikti, "haber")
    detaylar = detay_dosyalari(haberler, klasor, oyunlar)
    ist = {}
    cevrilen = cevir(haberler, istatistik=ist)          # DeepL: yalnız başlık + özet
    tam = tam_metin_cevir(detaylar)                      # Gemini: tam metin
    yazilan, silinen = detaylari_yaz(detaylar, klasor)
    # Başlık ya da özet değiştiyse de (ör. temizleme düzeldiyse) dosya yeniden yazılır
    if json.dumps(haberler, ensure_ascii=False, sort_keys=True) != eski_metin or not os.path.exists(yol):
        os.makedirs(cikti, exist_ok=True)
        gecici = yol + ".gecici"
        with open(gecici, "w", encoding="utf-8") as f:
            json.dump({"sema": SEMA, "tarih": bugun.isoformat(), "haberler": haberler}, f,
                      ensure_ascii=False, indent=1)
        os.replace(gecici, yol)
    kurallar = {}
    for kural, _, _ in elenen:
        kurallar[kural] = kurallar.get(kural, 0) + 1
    return {"toplam": len(haberler), "surucu": surucu["baslik"] if surucu else None, "oyun": oyun_sayisi,
            "elenen": len(elenen) + eski_elenen, "elenen_kural": kurallar,
            "cevrilen": cevrilen, "ingilizce": sum(1 for h in haberler if h.get("dil") == "en"),
            "eksik": eksik_dil_sayisi(haberler), "detay": len(detaylar), "detay_yazilan": yazilan,
            "detay_silinen": silinen, "tam_metin_cevrilen": tam["cevrilen"], "tam_metin_atlanan": tam["atlanan"],
            "tam_metin_istek": tam["istek"], "tam_metin_tekrar": tam["tekrar"], "tam_metin_hata": tam["hata"],
            "tam_metin_uyusmaz": tam["uyusmaz"], "tam_metin_kota": tam["kota"],
            "tam_metin_hata_turu": tam.get("hata_turu", {}), "tam_metin_uyusmaz_neden": tam.get("uyusmaz_neden", {}),
            "tam_metin_yeniden": tam.get("yeniden", 0), "tam_metin_sure_ertesi": tam.get("sure_ertesi", 0), "tam_metin_dilli": sum(1 for x in detaylar.values() if x.get("diller")),
            "deepl_kullanim": ist.get("kullanim_orani")}


if __name__ == "__main__":
    print(uret(sys.argv[1] if len(sys.argv) > 1 else os.path.join(KOK, "yayin")))
