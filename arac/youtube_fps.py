"""
Kaldırır Mı? - YouTube benchmark videolarından FPS okuma
--------------------------------------------------------
1. YouTube Data API (resmi, YT_API_KEY): kanalın yüklemelerini yeniden eskiye 50'şer sayfa gezer (bir
   çalıştırmada en fazla 40 sayfa). İşlenmiş ve kalıcı atlanan videoların ayrıntısı istenmez; yeterli video
   okununca gezme durur. Başlıktan oyun ve ekran kartı (bellek sürümü dahil, ör. "6GB"), açıklamadaki
   bölümlerden (chapter) çözünürlük ve ayar, açıklamadan işlemci ve RAM çıkarılır. Açıklamada hiç işlemci
   yazmıyorsa kanalın test işlemcisi kullanılır; yazıyor ama tanınmıyorsa işlemci boş kalır.
2. Sadece kalibrasyona yarayan ve en az 30 sn süren bölümler okunur (1080p; ölçekleme, FG, RT ve DLSS 5
   kapalı; ön ayarı değiştirilmemiş: "Low Textures", "Custom", "Competitive", FPS kilidi vb. yok). Doğaldan düşük
   çözünürlük ölçeği ("75% RS", "(810p)") ve modlu/ölçekli TSR ölçekleme sayılır; yalın TSR, "TSR N/Native/100%",
   "FSR N", "XeSS N" doğal çözünürlükte AA'dır (DLAA sınıfı). Açıklamada bölüm listesi var ama hiçbiri uygun değilse
   istek harcanmaz. Gemini API (GEMINI_API_KEY) videonun YouTube linkini alır, video indirilmez. Bölümler 6'şarlı
   gruplar halinde gider: her grup TEK istektir, gruptaki her bölüm ayrı bir video kesitidir (ücretsiz
   katman: model başına günde 20 istek). Açıklamada bölüm listesi yoksa bölümleri Gemini kendisi bulur (yine
   tek istek); bulduğu bölümlerden de 30 sn'den kısa olanların ölçümü tutulmaz.
3. Her kesitte FPS sayacı (MSI Afterburner / RTSS) 5 farklı anda okunur, ortancası alınır; tutarsız olanlar
   "kontrol" diye işaretlenir. Ekranda varsa %1 low da okunur (0.1% low değil) ve isteğe bağlı "low1" alanına
   yazılır; FPS'ten büyük ya da FPS'in %20'sinden küçükse kaydedilmez, ölçüme not düşülür.
   Başlıkta oyun adından sonra ":" ve ek sözcük geliyorsa ("Hell Let Loose: Vietnam") ve o tam ad listede yoksa
   video listedeki oyuna eşleştirilmez (ayrı bir oyun olabilir). Aynı ayar sadece kenar yumuşatması farklı birkaç kez ölçüldüyse önce TAA /
   varsayılan, yoksa DLAA / Native AA, en son FXAA / SMAA tutulur. Gemini'nin cevabındaki bölüm numaraları
   tam olarak 0..n-1 değilse okumalar yanlış bölüme yazılabilir: videonun o çalıştırmadaki bütün ölçümleri
   reddedilir.
4. Video, bütün uygun bölümleri okununca "işlendi" sayılır; yarım kalan video sonraki çalıştırmada ölçülmemiş
   bölümlerinden devam eder. Başarısız okumalar sayılır; 3. başarısızlıkta video kalıcı olarak atlanır.
   Gemini'nin sınırı dolması başarısızlık sayılmaz. Bir istek geçici hatada (503 vb.) en fazla 2 kez denenir
   (ikincisi yedek modelle); boş ya da beklenmedik cevap da başarısızlık sayılır ve sonraki videoya geçilir.
   Raporun sonunda Gemini'ye giden istek sayısı (başarılılar ayrı) yazar.

Kalıcı olarak sadece kendi çıkardığımız sayılar ve video kimliği saklanır (YouTube API kuralları:
başlık/açıklama gibi ham veri kalıcı saklanmaz). Başlıklar sadece çalıştırma raporunda görünür.

Çıktılar:
  data/youtube/olcumler.json   ölçümler (video + bölüm başına bir kayıt)
  data/youtube/islenen2.json   bitmiş video kimlikleri (tekrar işlenmesin)
  data/youtube/hatalar.json    başarısız okumalar: {video: {"sayi", "son", "neden"}}; sayi 3 = kalıcı atla
  data/youtube/butce.json      Gemini'nin günlük ücretsiz video süresi sayacı
Kullanım: python arac/youtube_fps.py [video_sayisi]      (varsayılan 3)
"""
import datetime
import json
import os
import re
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KOK, "motor"))
import topluluk_kalibrasyon as TK  # noqa: E402  (kanal doğrulaması)

KLASOR = os.path.join(KOK, "data", "youtube")
AYAR_DOSYA = os.path.join(KLASOR, "ayar.json")
OLCUMLER = os.path.join(KLASOR, "olcumler.json")
ISLENEN = os.path.join(KLASOR, "islenen2.json")
BUTCE = os.path.join(KLASOR, "butce.json")
OLCEKLEME = os.path.join(KLASOR, "olcekleme.json")
HATALAR = os.path.join(KLASOR, "hatalar.json")

# Kanal kimlikleri (isimle değil kimlikle eşleşir; kopya kanallar karışmasın)
KANALLAR = {
    "UCYcVUqtQ0Bjl_h9qyWu969Q": "zWORMz Gaming",
    "UCTRVJFBQxb-aCNzBQ--g4pg": "Tech Imperium",
    "UCueyCLPsCxjk1ZwtAmu6Gvw": "Testing Games",
}
# Kanal türü: listede yoksa "gpu"; CPU karşılaştırma kanalları için "cpu"
KANAL_TUR = {
    "UCueyCLPsCxjk1ZwtAmu6Gvw": "cpu",
}
# Açıklamada işlemci yazmıyorsa kanalın test bilgisayarındaki işlemci (zWORMz'un videolarında hep bu)
KANAL_ISLEMCI = {"UCYcVUqtQ0Bjl_h9qyWu969Q": "AMD Ryzen 7 9800X3D"}
GUNLUK_VIDEO_SANIYE = 7 * 3600     # ücretsiz katman 8 saat; 1 saat pay
CPU_GUNLUK_SANIYE = 2 * 3600       # CPU videoları için günlük en fazla 2 saat video (toplam 7 saati aşmaz)
CPU_GUNLUK_ISTEK = 6               # CPU videoları için günlük en fazla 6 Gemini isteği
CPU_HEDEF_OLCUM = 30               # Bu hedefe (30+ ölçüm, 10+ oyun) ulaşınca CPU payı durur
CPU_HEDEF_OYUN = 10
KARE_HIZI = 0.2                    # Gemini'ye saniyede 0.2 kare (5 sn'de bir): FPS sayacı için yeterli, 5 kat az veri
BOLUM_EN_FAZLA = 120               # bir bölümün en fazla ilk 2 dakikası gönderilir
EN_KISA_BOLUM = 30                 # bundan kısa bölümler Gemini'ye hiç gönderilmez
ISTEK_ARASI = 15                   # istekler arası bekleme (dakikalık sınır)
ISTEK_BASI_BOLUM = 6               # bir Gemini isteğinde en fazla bu kadar bölüm (kesit); fazlası sonraki istekte
EN_FAZLA_SAYFA = 40                # bir çalıştırmada kanal arşivinde en fazla 40 x 50 video geriye gidilir
EN_FAZLA_HATA = 3                  # bu kadar başarısız okumadan sonra video kalıcı olarak atlanır
EN_FAZLA_DENEME = 2                # bir istek geçici hatada (503 vb.) en fazla bu kadar denenir, sonra video bırakılır
EN_FAZLA_GECICI = 2                # arka arkaya bu kadar video geçici sunucu hatası verirse çalıştırma durur
LOW1_ALT_ORAN = 0.20              # low1 < fps x bu oran ya da low1 > fps ise okuma hatası sayılır, kaydedilmez
LOW1_ISTEM = ("At the same moments also read the '1% low' value if the overlay shows it and put it in \"low1\". "
              "Use the 1% low, NOT the 0.1% low (if only 0.1% low is shown, use null). ")
YT = "https://www.googleapis.com/youtube/v3/"
GEM = "https://generativelanguage.googleapis.com/v1beta/"


# ------------------------------------------------------------------ yardımcılar
def _istek(url, veri=None, baslik=None, zaman=600):
    req = urllib.request.Request(url, data=json.dumps(veri).encode() if veri is not None else None,
                                 headers={"Content-Type": "application/json", **(baslik or {})})
    with urllib.request.urlopen(req, timeout=zaman) as r:
        return json.loads(r.read().decode("utf-8"))


def _oku(yol, bos):
    try:
        return json.load(open(yol, encoding="utf-8"))
    except (OSError, ValueError):
        return bos


def _yaz(yol, veri):
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=1)


def normal(s):
    s = (s or "").lower().replace("™", "").replace("®", "").replace("’", "'")
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


ROMA = {"ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6", "vii": "7", "viii": "8", "ix": "9", "x": "10"}
# Oyun adından hemen sonra gelince başka (devam / yeniden yapım) oyunu gösteren sözcük: "Kingdom Come Deliverance 2",
# "Rayman Legends Retold". O tam ad listede yoksa video listedeki oyuna eşleştirilmez.
DEVAM = re.compile(r"[2-9]|ii|iii|iv|vi|vii|viii|ix|remake|retold|reforged|reborn|rebirth")


def roma_rakam(n):
    """normal() adındaki Roma rakamlarını (ilk sözcük hariç) rakama çevirir: "kingdom come deliverance ii" ->
    "kingdom come deliverance 2" (başlıklarda çoğunlukla rakamla yazılır)."""
    t = n.split()
    return " ".join(t[:1] + [ROMA.get(x, x) for x in t[1:]])


def sure_saniye(iso):
    """PT1H2M3S -> 3723"""
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def zaman_saniye(t):
    p = [int(x) for x in t.split(":")]
    return p[0] * 3600 + p[1] * 60 + p[2] if len(p) == 3 else p[0] * 60 + p[1]


# ------------------------------------------------------------------ etiketleme (başlık + açıklama)
COZ = [(r"\b(2160p|4k)\b", 2160), (r"\b1440p\b", 1440), (r"\b1080p\b", 1080), (r"\b(900p|720p)\b", None)]
AYAR = [  # sıra önemli: önce uzun ifadeler
    (r"\b(very high|v\.? ?high|vhigh)\b", "cok_yuksek"),
    (r"\b(ultra|epic|max(imum)?|extreme|insane|cinematic)\b", "ultra"),
    (r"\bhigh\b", "yuksek"),
    (r"\b(medium|med|original|normal)\b", "orta"),
    (r"\b(low|lowest|very low)\b", "dusuk"),
]
OLCEK = [(r"\bdlss ?\d?(\.\d)?\b", "dlss"), (r"\bfsr ?\d?(\.\d)?\b", "fsr"), (r"\bxess ?\d?\b", "xess"),
         (r"\btsr\b", "tsr")]
OLCEK_MOD = [(r"ultra ?performance|\bup\b", "ultraPerformans"), (r"performance|\bp\b", "performans"),
             (r"balanced|\bb\b", "dengeli"), (r"quality|\bq\b", "kalite")]
BOLUM_RE = [re.compile(r"^\s*(\d{1,2}:\d{2}(?::\d{2})?)\s*[-–—:|]?\s*(.+?)\s*$"),     # 0:28 1080p Low
            re.compile(r"^\s*(.+?)\s*[-–—|]\s*(\d{1,2}:\d{2}(?::\d{2})?)\s*$")]    # 1080p Low - 0:28


# Doğal çözünürlükte çalışan yapay zekâ / üretici AA'sı: ölçekleme DEĞİLDİR ("FSR 3.1 Native AA", "DLSS Native AA",
# kısaltmalarıyla "FSR N", "XeSS N", "TSR N", "TSR 100%")
NATIVE_AA = r"\b(?:fsr|xess|dlss|tsr) ?\d?(?:\.\d)? ?(?:native(?: ?aa)?|n(?![\w%])|100 ?%)"
# Ön ayar değiştirilmiş (dokular, özel / rekabetçi ayarlar) ya da FPS sınırlanmış bölümler: ölçüm ön ayarı temsil etmez
DEGISIK = (r"\b(textures?|custom|optimi[sz]ed|competitive|tweaked|modified|mixed|locked|capped)\b"
           r"|fps ?(lock|cap|limit)")
# Aynı videoda aynı ayar birden fazla kenar yumuşatmayla ölçüldüyse hangisinin kalacağı (küçük olan önce)
KENAR_SIRA = {"varsayilan": 0, "dlaa": 1, "fxaa": 2}
# Bölüm adında geçen ve oyunun desteklediğini gösteren ölçekleme teknolojileri (uygulamadaki "olc" değerleri).
# DLAA ve DLSS 5 de DLSS desteğidir; "FSR Native AA" FSR desteğidir. TSR / RSR / çözünürlük ölçeği uygulamada yok.
TEKNIK = (("dlss", r"\bdlss ?\d?(?:\.\d)?\b|\bdlaa\b"), ("fsr", r"\bfsr ?\d?(?:\.\d)?\b"),
          ("xess", r"\bxess ?\d?(?:\.\d)?\b"))


def kenar_sinifi(m):
    """Bölüm etiketindeki kenar yumuşatma (küçük harfli metin):
    "varsayilan" = TAA ya da hiç yazmıyor (oyunun varsayılanı) · "dlaa" = DLAA / FSR-XeSS-TSR Native AA, yalın TSR ·
    "fxaa" = FXAA / SMAA / AA kapalı (hafif, FPS'i varsayılandan yüksek gösterir). MSAA/SSAA hiç okunmaz.
    Ölçekli TSR'nin sınıfı önemsizdir: ölçekleme sayıldığı için zaten kalibrasyona girmez."""
    if re.search(r"\btaa\b", m):
        return "varsayilan"
    if re.search(NATIVE_AA + r"|\bnative ?aa\b|\bdlaa\b|\btsr\b", m):
        return "dlaa"
    if re.search(r"\b(fxaa|smaa|no aa|aa off)\b|anti-?aliasing:? off", m):
        return "fxaa"
    return "varsayilan"


def cozunurluk_olcegi(m, coz):
    """Çözünürlük ölçeği: "dogal", "dusuk" (doğaldan az çizer: "75% RS", "render scale", "(810p)") ya da "ust"
    (doğaldan fazla: "resolution scale 150", süper örnekleme)."""
    yuzde = [int(x) for g in re.findall(
        r"(?:render|resolution|res) ?scale:? ?(\d{2,3})\b|\brs ?(\d{2,3})\b|(?<![\w.])(\d{2,3}) ?%|%(\d{2,3})\b", m)
        for x in g if x]
    if any(y > 100 for y in yuzde):
        return "ust"
    if any(y < 100 for y in yuzde):
        return "dusuk"
    if yuzde:
        return "dogal"   # "RS 100%", "TSR 100%"
    if re.search(r"\b(?:render|resolution|res) ?scal(?:e|ing)\b|\brs\b|\bdrs\b|dynamic res", m):
        return "dusuk"   # ölçek yazıyor ama oranı yok: doğal sayılmaz
    icteki = [int(x) for x in re.findall(r"\((\d{3,4})p\)", m)]
    return "dusuk" if any(x < coz for x in icteki) else "dogal"


def bolum_etiketi(metin):
    """'1080p Ultra DLSS Quality + FG' -> {cozunurluk, ayar, olcekleme, olcekleyici, fg, rt, dlss5, kenar, degisik}
    ya da None. Doğaldan düşük çözünürlük ölçeği (ör. "75% RS") ölçekleme sayılır: olcekleme "ozel"."""
    m = metin.lower()
    if re.search(r"\b(msaa|ssaa|supersampl\w*|dsr|dldsr)\b", m):
        return None   # Ultra + MSAA gibi uygulamada olmayan ayarlar kullanılmaz
    # DLSS 5 (nöral işleme) ayrı tutulur: ölçekleme değil, FPS'i düşüren ek bir efekt. Kalibrasyona girmez.
    dlss5 = bool(re.search(r"\bdlss ?5(\.\d)?\b|neural render", m))
    m = re.sub(r"\bdlss ?5(\.\d)?\b( neural rendering)?", " ", m) if dlss5 else m
    m = re.sub(r"\(\s*dlss ?\d?(?:\.\d)?\s*\)", " ", m)   # "DLAA (DLSS4.5)": sürüm notu, ölçekleme değil
    kenar = kenar_sinifi(m)
    coz = next((c for r, c in COZ if re.search(r, m)), "yok")
    if coz is None or coz == "yok":
        return None
    olcek = cozunurluk_olcegi(m, coz)
    if olcek == "ust":
        return None
    m = re.sub(NATIVE_AA, " ", m)   # Native AA ölçekleyici sanılmasın
    ayar = next((a for r, a in AYAR if re.search(r, m)), None)
    if not ayar:
        return None
    olc = next((o for r, o in OLCEK if re.search(r, m)), None)
    mod = next((o for r, o in OLCEK_MOD if re.search(r, m)), None) if olc else None
    if olc == "tsr" and not mod and olcek == "dogal":
        olc = None    # mod ve ölçek yazmayan TSR doğal çözünürlükte AA'dır (DLAA sınıfı)
    if olc:
        olcekleme = mod or ("ozel" if olcek == "dusuk" else "kalite")
    else:
        olcekleme = "ozel" if olcek == "dusuk" else "kapali"
        olc = "rs" if olcek == "dusuk" else None
    return {"cozunurluk": coz, "ayar": ayar, "olcekleme": olcekleme,
            "olcekleyici": olc, "fg": bool(re.search(r"\b(fg|frame ?gen(eration)?|mfg)\b", m)),
            "rt": bool(re.search(r"\b(rt|ray ?tracing|path ?tracing|pt)\b", m)), "dlss5": dlss5, "kenar": kenar,
            "degisik": bool(re.search(DEGISIK, m))}


def olcekleme_teknikleri(aciklama):
    """Açıklamadaki benchmark bölümlerinin (çözünürlüğü ve ön ayarı tanınan bölüm adları) andığı ölçekleme
    teknolojileri: {"dlss", "fsr", "xess"} alt kümesi. "Intro" gibi bölümler ve açıklamanın geri kalanı
    (sponsor, başka oyunlar) bakılmaz."""
    bulunan = set()
    for _, ad in bolum_satirlari(aciklama):
        if not bolum_etiketi(ad):
            continue
        m = ad.lower()
        bulunan |= {t for t, r in TEKNIK if re.search(r, m)}
    return bulunan


def olcekleme_kaydet(depo, oyun_id, vid, teknikler):
    """depo: {"appid": {"dlss": "video", ...}} (data/youtube/olcekleme.json). Her teknolojinin ilk görüldüğü video
    kalır. Değişti mi döner."""
    if not oyun_id or not teknikler:
        return False
    oyun = depo.setdefault(str(oyun_id), {})
    yeni = {t: vid for t in sorted(teknikler) if t not in oyun}
    oyun.update(yeni)
    return bool(yeni)


def bolum_satirlari(aciklama):
    """Açıklamadaki zaman damgalı satırlar: [(saniye, ad), ...] (etiketlenemeyenler dahil)."""
    satirlar = []
    for satir in (aciklama or "").splitlines():
        for rx in BOLUM_RE:
            m = rx.match(satir)
            if m:
                t, ad = (m.group(1), m.group(2)) if rx is BOLUM_RE[0] else (m.group(2), m.group(1))
                satirlar.append((zaman_saniye(t), ad))
                break
    return sorted(satirlar)


def bolumleri_ayir(aciklama, sure):
    satirlar = bolum_satirlari(aciklama)
    bolumler = []
    for i, (bas, ad) in enumerate(satirlar):
        son = satirlar[i + 1][0] if i + 1 < len(satirlar) else sure
        etiket = bolum_etiketi(ad)
        if etiket and son - bas >= 20:
            bolumler.append({"bas": bas, "son": son, "ad_ham": ad, **etiket})
    # "Very High" sadece videoda Ultra yoksa Ultra sayılır; varsa atlanır (uygulamada 4 seviye var)
    for coz in {b["cozunurluk"] for b in bolumler}:
        ayni = [b for b in bolumler if b["cozunurluk"] == coz]
        ultra_var = any(b["ayar"] == "ultra" for b in ayni)
        for b in ayni:
            if b["ayar"] == "cok_yuksek":
                b["ayar"] = None if ultra_var else "ultra"
    return [b for b in bolumler if b["ayar"]]


def kalibrasyona_yarar(b):
    """Şimdilik sadece bu bölümler oyun katsayısına giriyor; hakkımızı diğerlerine harcamayalım."""
    return (b["cozunurluk"] == 1080 and b["olcekleme"] == "kapali" and not b["fg"] and not b["rt"]
            and not b.get("dlss5") and not b.get("degisik"))


def gonderilir(b):
    """Gemini'ye gönderilecek (ya da Gemini'nin bulduğu bölümlerden ölçümü tutulacak) bölüm: kalibrasyona yarar
    ve en az EN_KISA_BOLUM saniye. Daha kısa bölümde 5 sn'de 1 kareyle FPS sayacı güvenilir okunamaz."""
    return kalibrasyona_yarar(b) and b["son"] - b["bas"] >= EN_KISA_BOLUM


def kesit(b):
    """Bölümün Gemini'ye gönderilen aralığı (sn): menü geçişi atlansın diye başından 5 sn sonra, en fazla 2 dakika."""
    return b["bas"] + 5, min(b["son"], b["bas"] + 5 + BOLUM_EN_FAZLA)


def sistem_bilgisi(aciklama):
    a = aciklama or ""
    cpu = re.search(r"(?:cpu|processor)\s*[:\-–]\s*([^\n|]+)", a, re.I)
    if not cpu:
        cpu = re.search(r"\b((?:AMD )?Ryzen \d \d{4,5}\w*|(?:Intel )?Core (?:i\d|Ultra \d)[ -]\d{3,5}\w*)", a, re.I)
    ram = re.search(r"(\d{1,3})\s*GB\s*(?:of\s*)?(?:DDR\d|RAM)", a, re.I) or \
        re.search(r"RAM\s*[:\-–]\s*(?:DDR\d\s*)?(\d{1,3})\s*GB", a, re.I)
    return (cpu.group(1).strip()[:60] if cpu else None), (int(ram.group(1)) if ram else None)


# ------------------------------------------------------------------ eşleştirme (oyun, ekran kartı, işlemci)
def _parca_normal(s):
    s = normal(s)
    s = re.sub(r"\b(nvidia|geforce|amd|radeon|intel|arc|graphics|gpu|desktop)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


# Bellek yazmayan başlıklarda kartın en yaygın sürümü (ör. "RTX 2060" = 6 GB, "RTX 4060 Ti" = 8 GB).
# Anahtarlar _parca_normal'den geçmiş adlardır: marka sözcükleri silinir ("Arc A770" -> "a770").
YAYGIN_BELLEK = {"rtx 2060": 6, "rtx 3050": 8, "rtx 3060": 12, "rtx 4060 ti": 8, "rtx 5060 ti": 16, "gtx 1060": 6,
                 "gtx 1650": 4, "rx 580": 8, "rx 570": 4, "rx 6500 xt": 4, "rx 7600 xt": 16, "rx 9060 xt": 16,
                 "a770": 16}


class Eslestirici:
    def __init__(self, oyunlar, parcalar):
        self.oyun = {}
        self.tek_takma = set()   # tek sözcüklü takma adlar ("knight", "minecraft"): sadece başlık bölümünün başında
        for o in oyunlar:
            for i, ad in enumerate([o["ad"]] + (o.get("takma") or [])):
                for k in dict.fromkeys((normal(ad), roma_rakam(normal(ad)))):
                    if k and k not in self.oyun:
                        self.oyun[k] = o["id"]
                        if i > 0 and " " not in k:
                            self.tek_takma.add(k)
        self.gpu = sorted(((_parca_normal(g["ad"]), g) for g in parcalar["gpu"]), key=lambda x: -len(x[0]))
        self.cpu = sorted(((_parca_normal(c["ad"]), c) for c in parcalar["cpu"]), key=lambda x: -len(x[0]))

    @staticmethod
    def alt_baslikli(baslik, anahtar):
        """Başlıkta oyun adından (normal() anahtarı) hemen sonra ":" ve bir sözcük geliyor mu? Örn. "Hell Let
        Loose: Vietnam" -> "hell let loose" için True. Bu ayrı bir oyun (devam / yan oyun) olabilir; tam adı
        listede olsaydı daha uzun eşleşme olarak o seçilirdi."""
        metin = (baslik or "").lower().replace("™", "").replace("®", "").replace("’", "'")
        desen = r"(?<![a-z0-9])" + r"[^a-z0-9]+".join(map(re.escape, anahtar.split())) + r"(?![a-z0-9])"
        return any(re.match(r"[ \t]*:[ \t]*[a-z0-9]", metin[m.end():]) for m in re.finditer(desen, metin))

    def devamli(self, t, k):
        """normal() başlıkta (t, boşlukla çevrili) k'nin her geçişinden sonra bir devam sözcüğü (DEVAM) mü geliyor
        ve o tam ad listede yok mu? Örn. "rayman legends retold" -> "rayman legends" için True."""
        gecis = [m.end() for m in re.finditer(" " + re.escape(k) + " ", t)]
        if not gecis:
            return False
        for son in gecis:
            sonraki = t[son:].split(" ", 1)[0]
            if not DEVAM.fullmatch(sonraki) or k + " " + sonraki in self.oyun:
                return False
        return True

    @staticmethod
    def bolum_basinda(baslik, k):
        """k, başlığın " - ", "|", ":" vb. ile ayrılan bölümlerinden birinin başında mı? ("RTX 3060 - Knight Online"
        evet; "LEGO Batman: Legacy of the Dark Knight", "Destroying the RTX 5080 in Minecraft" hayır)"""
        return any((normal(p) + " ").startswith(k + " ")
                   for p in re.split(r"\s+[-–—|]\s+|[:!?(\[\]/|]|\s+vs\.?\s+", baslik or ""))

    def oyun_basliktan(self, baslik):
        """Başlığın herhangi bir yerinde geçen en uzun oyun adı (kelime sınırlarıyla). Sayılmayanlar: adından sonra
        ":" ve ek sözcük gelen ("Hell Let Loose: Vietnam" listedeki "Hell Let Loose" değildir), adından sonra devam
        numarası ya da "Remake / Retold" gelen ("Kingdom Come Deliverance 2" listedeki 1. oyun değildir; Roma rakamı
        ve rakam aynı sayılır) ve başlık bölümünün başında olmayan tek sözcüklü takma ad ("Dark Knight")."""
        t = " " + normal(baslik) + " "
        en = None
        for k, v in self.oyun.items():
            if (len(k) >= 4 and " " + k + " " in t and (en is None or len(k) > en[0])
                    and not self.alt_baslikli(baslik, k) and not self.devamli(t, k)
                    and (k not in self.tek_takma or self.bolum_basinda(baslik, k))):
                en = (len(k), v)
        if en:
            return en[1]
        # "The Witcher 3: Wild Hunt" gibi listedeki adın başı geçiyorsa (tek aday)
        for parca in re.split(r"\s+[-–—|]\s+|[!?(]", baslik):
            v = self.oyun_bul(parca) if len(normal(parca)) >= 8 else None
            tp = " " + normal(parca) + " "
            if v and not any(self.alt_baslikli(parca, k) or self.devamli(tp, k) for k, i in self.oyun.items()
                             if i == v and tp.startswith(" " + k + " ")):
                return v
        return None

    def gpu_basliktan(self, baslik):
        """Başlığın herhangi bir yerinde geçen ekran kartı. Konsol videoları (PS5/Xbox) None döner."""
        if re.search(r"\b(ps5|ps4|xbox|switch|steam deck)\b", baslik, re.I) and not re.search(
                r"\b(rtx|gtx|rx|arc)\b", baslik, re.I):
            return None
        laptop = bool(re.search(r"\b(laptop|mobile|max-?q|notebook)\b", baslik, re.I))
        t = " " + _parca_normal(re.sub(r"\b(laptop|mobile|max-?q|notebook)\b", " ", baslik, flags=re.I)) + " "
        adaylar = []
        for ad, p in self.gpu:
            if bool(p.get("laptop")) != laptop:
                continue
            a = re.sub(r"\s+", " ", re.sub(r"\blaptop\b", " ", ad)).strip()
            for anahtar, bellek in ((a, 2), (re.sub(r" \d+ ?gb$", "", a), 1)):
                i = t.find(" " + anahtar + " ")
                if i < 0 or not anahtar:
                    continue
                sonra = t[i + len(anahtar) + 2:].split(" ", 1)[0]
                if re.fullmatch(r"ti|super|xtx|xt|gre|s", sonra):     # 'RTX 4060 Ti' 'RTX 4060' değildir
                    continue
                if bellek == 1 and re.fullmatch(r"\d+ ?gb", sonra) and sonra.replace(" ", "") not in a.replace(" ", ""):
                    continue                                          # başlıkta başka bellek yazıyor
                adaylar.append([len(anahtar), bellek, 0, p.get("vram") or 0, p["ad"], re.sub(r" \d+ ?gb$", "", a)])
                break
        if not adaylar:
            return None
        # Bellek sürümü: önce başlığın herhangi bir yerinde yazan bellek ("Are 6GB of VRAM Enough?"),
        # yoksa o kartın en yaygın sürümü, o da yoksa en büyük bellekli sürüm
        basliktaki = {int(x) for x in re.findall(r"\b(\d{1,2}) ?gb\b", baslik, re.I)}
        for a in adaylar:
            yaygin = YAYGIN_BELLEK.get(a[5])
            a[2] = 2 if a[3] in basliktaki else 1 if yaygin == a[3] else 0
        return max(adaylar)[4]

    def oyun_bul(self, ad):
        n = normal(ad)
        if n in self.oyun:
            return self.oyun[n]
        # sondaki yıl / "remastered" vb. eklerle tekrar dene; en uzun ön ek eşleşmesi
        aday = [(len(k), v) for k, v in self.oyun.items() if len(k) >= 4 and (n.startswith(k + " ") or n == k)]
        if aday:
            return max(aday)[1]
        # videodaki ad, listedeki adın başı ise ("The Witcher 3: Wild Hunt" -> "... Wild Hunt — Remastered"):
        # sadece tek aday varsa kabul et
        aday = {v for k, v in self.oyun.items() if len(n) >= 8 and k.startswith(n + " ")}
        return aday.pop() if len(aday) == 1 else None

    def _parca(self, liste, metin, laptop=None):
        n = " " + _parca_normal(metin) + " "
        for ad, p in liste:
            if ad and " " + ad + " " in n:
                if laptop is not None and bool(p.get("laptop")) != laptop:
                    continue
                return p["ad"]
        return None

    def gpu_bul(self, metin):
        """Başlıktaki kart adı ('RTX 3060', 'RX 7600 XT 16GB', 'RTX 4060 Laptop') -> parcalar.json adı.
        'RTX 4060 Ti' asla 'RTX 4060' ile eşleşmez; bellek yazmıyorsa en çok bellekli sürüm alınır."""
        laptop = bool(re.search(r"\b(laptop|mobile|max-?q|notebook)\b", metin or "", re.I))
        n = _parca_normal(re.sub(r"\b(laptop|mobile|max-?q|notebook)\b", " ", metin or "", flags=re.I))
        n = re.sub(r"\bin 20\d\d\b.*$", "", n).strip()
        adaylar = []
        for ad, p in self.gpu:
            if bool(p.get("laptop")) != laptop:
                continue
            a = re.sub(r"\blaptop\b", " ", ad)
            a = re.sub(r"\s+", " ", a).strip()
            if a == n:
                return p["ad"]
            kalan_a = a[len(n):].strip() if a.startswith(n + " ") else None
            if kalan_a and re.fullmatch(r"\d+ ?gb", kalan_a):          # 'rtx 3060' -> 'rtx 3060 12gb'
                adaylar.append((1, p.get("vram") or 0, p["ad"]))
            kalan_n = n[len(a):].strip() if n.startswith(a + " ") else None
            if kalan_n and not re.match(r"(ti|super|xtx|xt|gre|s)\b", kalan_n):   # 'rx 6600 8gb' -> 'rx 6600'
                adaylar.append((0, len(a), p["ad"]))
        return max(adaylar)[2] if adaylar else None

    def cpu_bul(self, metin):
        return self._parca(self.cpu, metin or "")

    def cpular_basliktan(self, baslik):
        """Başlıktaki tüm işlemcileri geçiş sırasına göre döndürür (uzun eşleşme kısayı örter)."""
        t = " " + _parca_normal(baslik) + " "
        bulunan = []   # [(bas, son, ad)]
        for ad, p in self.cpu:
            if not ad:
                continue
            for m in re.finditer(r"(?<!\S)" + re.escape(ad) + r"(?!\S)", t):
                b, s = m.start(), m.end()
                if any(not (s <= eb or b >= es) for eb, es, _ in bulunan):
                    continue
                bulunan.append((b, s, p["ad"]))
        bulunan.sort(key=lambda x: x[0])
        return list(dict.fromkeys(x[2] for x in bulunan))

    def gpu_aciklamadan(self, aciklama):
        """Açıklamadaki tek ekran kartını bulur (önce GPU:/Graphics: satırı, yoksa kart adı geçen satır)."""
        a = aciklama or ""
        for m in re.finditer(r"^(?:gpu|graphics(?: card)?|vga|video card)\s*[:\-–]\s*(.+)$", a, re.I | re.M):
            g = self.gpu_basliktan(m.group(1))
            if g:
                return g
        for satir in a.splitlines():
            if re.search(r"\b(rtx|gtx|rx|arc|radeon|geforce)\b", satir, re.I):
                g = self.gpu_basliktan(satir)
                if g:
                    return g
        return None


def baslik_ayir(baslik):
    """zWORMz kalıbı: 'RTX 3050 6GB | Cyberpunk 2077 - 1080p, 1440p - Low, Medium' -> (gpu kısmı, oyun kısmı)"""
    if "|" not in baslik:
        return None, None
    gpu, geri = baslik.split("|", 1)
    oyun = re.split(r"\s+[-–—]\s+|\s+\(|\s+\d{3,4}p\b|\s+4k\b", geri.strip(), maxsplit=1, flags=re.I)[0]
    oyun = re.sub(r"\s+(benchmark|test(ed)?|gameplay)\b.*$", "", oyun, flags=re.I)
    return gpu.strip(), oyun.strip(" -–—:")


# ------------------------------------------------------------------ YouTube Data API
class YouTube:
    def __init__(self, anahtar):
        self.anahtar = anahtar
        self.birim = 0

    def _get(self, yol, **p):
        self.birim += 1
        p["key"] = self.anahtar
        return _istek(YT + yol + "?" + urllib.parse.urlencode(p), zaman=60)

    def yuklemeler(self, kanal_id, en_fazla_sayfa=EN_FAZLA_SAYFA):
        """Kanalın yüklemeleri, yeniden eskiye 50'şer kimlik (sayfa başına 1 kota birimi). Gezen döngü
        yeterli video bulunca durursa sonraki sayfalar hiç istenmez."""
        uploads = "UU" + kanal_id[2:]          # kanalın "yüklemeler" listesi
        token = None
        for _ in range(en_fazla_sayfa):
            p = {"part": "contentDetails", "playlistId": uploads, "maxResults": 50}
            if token:
                p["pageToken"] = token
            r = self._get("playlistItems", **p)
            yield [i["contentDetails"]["videoId"] for i in r.get("items", [])]
            token = r.get("nextPageToken")
            if not token:
                return

    def detaylar(self, ids):
        if not ids:
            return []
        r = self._get("videos", part="snippet,contentDetails", id=",".join(ids[:50]))
        return r.get("items", [])


# ------------------------------------------------------------------ Gemini
class Gemini:
    def __init__(self, anahtar, model=None):
        self.anahtar = anahtar
        liste = self._modeller()
        self.model = model or os.environ.get("GEMINI_MODEL") or (liste[0] if liste else "gemini-flash-latest")
        self.yedek = next((m for m in liste if m != self.model), "gemini-flash-latest")
        self.gunluk_dolu = set()   # bugün günlük sınırı dolan modeller
        self.gonderilen = 0   # bu çalıştırmada Gemini'ye gönderilen video saniyesi
        self.sure = 0
        self.istek = 0        # bu çalıştırmada generateContent'e giden istek (hatalılar dahil)
        self.basarili = 0     # bunlardan cevap (HTTP 200) alınanlar

    def _modeller(self):
        """Hesapta kullanılabilen 'flash' modelleri, en yeniden eskiye (lite/tts/image/live hariç)."""
        try:
            r = _istek(GEM + "models?pageSize=200", baslik={"x-goog-api-key": self.anahtar}, zaman=60)
        except urllib.error.URLError:
            return []
        adaylar = []
        for m in r.get("models", []):
            ad = m["name"].split("/")[-1]
            if ("generateContent" in m.get("supportedGenerationMethods", []) and "flash" in ad
                    and not re.search(r"lite|tts|image|live|audio|exp|preview|thinking", ad)):
                v = re.search(r"gemini-(\d+(?:\.\d+)?)", ad)
                adaylar.append((float(v.group(1)) if v else 0, "latest" not in ad, -len(ad), ad))
        return [a[3] for a in sorted(adaylar, reverse=True)]

    def _sor(self, video_id, istem, bas=None, son=None, kesitler=None):
        """Videonun sadece istenen aralıklarını, 5 saniyede 1 kareyle gönderir. kesitler=[(bas, son), ...] verilirse
        hepsi TEK istekte gider (ücretsiz katmanda günlük istek sayısı çok az: model başına 20)."""
        def parca(b, s_):
            meta = {"fps": KARE_HIZI}
            if b is not None:
                meta["startOffset"] = f"{int(b)}s"
            if s_ is not None:
                meta["endOffset"] = f"{int(s_)}s"
            return {"fileData": {"fileUri": f"https://www.youtube.com/watch?v={video_id}"}, "videoMetadata": meta}
        videolar = [parca(b, s_) for b, s_ in kesitler] if kesitler else [parca(bas, son)]
        govde = {
            "contents": [{"parts": videolar + [{"text": istem}]}],
            "generationConfig": {"temperature": 0, "responseMimeType": "application/json"},
        }
        # En fazla EN_FAZLA_DENEME deneme: geçici hatada (503 vb.) bir kez, yedek modelle tekrar; yine olmazsa
        # video bırakılır (hata sayacına yazılır), sonraki videoya geçilir. Günlük sınırı dolan model (429 PerDay)
        # deneme sayılmaz, diğer modele geçilir.
        r, deneme, son_hata = None, 0, "iki modelin de günlük sınırı doldu"
        while r is None:
            acik = [m for m in dict.fromkeys((self.model, self.yedek)) if m not in self.gunluk_dolu]
            if not acik:
                raise LimitDoldu(son_hata)
            model = acik[deneme % len(acik)]
            self.istek += 1
            try:
                r = _istek(GEM + f"models/{model}:generateContent", govde,
                           baslik={"x-goog-api-key": self.anahtar}, zaman=900)
            except urllib.error.HTTPError as e:
                ayrinti = _hata_ayrintisi(e)
                print(f"   {model}: HTTP {e.code} — {ayrinti}", flush=True)
                if e.code == 429 and "perday" in ayrinti.lower().replace("_", ""):
                    self.gunluk_dolu.add(model)   # günlük sınır modele özel: bu model bugün atlanır
                    son_hata = ayrinti
                    continue
                if e.code not in (429, 500, 502, 503, 504):
                    raise
                deneme += 1
                if deneme >= EN_FAZLA_DENEME:
                    if e.code == 429:
                        raise LimitDoldu(ayrinti) from e
                    raise GeciciHata(f"HTTP {e.code}, {deneme} denemede de olmadı: {ayrinti}"[:200]) from e
                m = re.search(r"tekrar dene: (\d+(?:\.\d+)?)s", ayrinti)
                bekle = min(120, int(float(m.group(1))) + 2) if m else 20
                print(f"   {bekle} sn bekleniyor...", flush=True)
                time.sleep(bekle)
            except (TimeoutError, urllib.error.URLError) as e:
                print(f"   {model}: {e}", flush=True)
                deneme += 1
                if deneme >= EN_FAZLA_DENEME:
                    raise GeciciHata(f"{e}, {deneme} denemede de olmadı"[:200]) from e
                print("   20 sn bekleniyor...", flush=True)
                time.sleep(20)
        self.basarili += 1
        time.sleep(ISTEK_ARASI)
        return cevap_coz(r)

    def bul_ve_oku(self, video_id):
        istem = (
            "This is a PC game benchmark video. Find every segment where the game is tested with a specific "
            "resolution and graphics preset (the video usually shows the settings menu or a text label before each "
            "test). For each segment give start and end seconds, the resolution (e.g. 1080p, 1440p, 4K), the preset "
            "name exactly as shown (e.g. Low, Medium, High, Very High, Ultra), the anti-aliasing method if shown "
            "(e.g. TAA, FXAA, SMAA, DLAA, FSR Native AA), the upscaler and its mode if any "
            "(e.g. DLSS Quality, FSR Balanced, or none), whether frame generation is on, and whether DLSS 5 neural rendering is on (write 'DLSS 5' in the label if it is). Then read the FPS from "
            "the performance overlay (MSI Afterburner / RivaTuner) at 5 different moments inside the segment. "
            + LOW1_ISTEM + "Only report what you can actually read; use null otherwise. Never estimate or guess. "
            "If the video shows two or more GPUs side by side, set \"birden_fazla_gpu\": true.\n"
            'Answer ONLY with JSON: {"birden_fazla_gpu": false, "bolumler": [{"bolum": 0, "bas": 30, "son": 200, '
            '"etiket": "1080p Ultra DLSS Quality FG", "okumalar": [{"t": 75, "fps": 61, "low1": 48}]}]}'
        )
        c = self._sor(video_id, istem)
        self.gonderilen += self.sure
        return c

    @staticmethod
    def bolumler_cevaptan(cevap, sure):
        """bul_ve_oku cevabındaki bölümleri, açıklamadan çıkarılmış gibi bölüm listesine çevirir."""
        bolumler = []
        for i, b in enumerate(cevap.get("bolumler", [])):
            b["bolum"] = i
            try:
                bas, son = int(b["bas"]), int(b.get("son") or sure)
            except (KeyError, TypeError, ValueError):
                bolumler.append(None)
                continue
            etiket = bolum_etiketi(str(b.get("etiket") or ""))
            if etiket and etiket["ayar"] == "cok_yuksek":
                etiket["ayar"] = "ultra"   # emin değil; sıra kontrolü ve elle kontrol yakalar
            bolumler.append({"bas": bas, "son": son, "ad_ham": str(b.get("etiket"))[:60], **etiket}
                            if etiket else None)
        return bolumler

    def oku(self, video_id, bolumler):
        """Verilen bölümler (en fazla ISTEK_BASI_BOLUM) TEK istekte gönderilir: her bölüm ayrı bir video kesiti,
        sırası bölüm numarasıdır. Numaraların 0..n-1 olduğunu çağıran numaralar_tamam ile kontrol eder."""
        kesitler = [kesit(b) for b in bolumler]
        istem = (
            f"You are given {len(kesitler)} clips from the same PC game benchmark video, in order (clip 0 is the "
            "first). Each clip is one test segment. A performance overlay (MSI Afterburner / RivaTuner) shows the "
            "current FPS on screen, often also '1% low'. For EACH clip, read the FPS shown in the overlay at 5 "
            "different moments spread across that clip (skip menus and loading screens). " + LOW1_ISTEM
            + "Only report numbers you can "
            "actually read; if the overlay is not readable, use null. Never estimate or guess. "
            f"Return exactly one entry per clip, with \"bolum\" numbered 0 to {len(kesitler) - 1} in clip order, "
            "even if nothing is readable in that clip (then give an empty \"okumalar\" list). "
            "If two or more GPUs are shown side by side, set \"birden_fazla_gpu\": true.\n"
            'Answer ONLY with JSON: {"birden_fazla_gpu": false, "bolumler": [{"bolum": 0, "okumalar": '
            '[{"t": 75, "fps": 61, "low1": 48}]}]}'
        )
        c = self._sor(video_id, istem, kesitler=kesitler)
        self.gonderilen += sum(s_ - b for b, s_ in kesitler)
        return {"birden_fazla_gpu": bool(c.get("birden_fazla_gpu")), "bolumler": c.get("bolumler") or []}

    def cpu_oku(self, video_id, bolumler, cpular):
        """Yan yana CPU karşılaştırma bölümlerini TEK istekte okur; her panelin işlemci adı ve FPS okumaları."""
        kesitler = [kesit(b) for b in bolumler]
        adaylar = ", ".join(cpular)
        istem = (
            f"You are given {len(kesitler)} clips from a side-by-side PC CPU benchmark video, in order (clip 0 is the "
            "first). Each clip tests one game on multiple CPUs side by side with the same graphics card. "
            f"The CPUs compared in this video are: {adaylar}. "
            "For EACH clip and EACH CPU panel on screen, identify the CPU label matching one of the given CPUs and "
            "read the FPS shown in its performance overlay (MSI Afterburner / RivaTuner) at 5 different moments "
            "spread across that clip (skip menus and loading screens). " + LOW1_ISTEM
            + "Only report numbers you can actually read; if unreadable, use null. Never estimate or guess. "
            f"Return exactly one entry per clip, with \"bolum\" numbered 0 to {len(kesitler) - 1} in clip order.\n"
            'Answer ONLY with JSON: {"bolumler": [{"bolum": 0, "paneller": [{"cpu": "' + cpular[0] + '", '
            '"okumalar": [{"t": 45, "fps": 112, "low1": 84}]}]}]}'
        )
        c = self._sor(video_id, istem, kesitler=kesitler)
        self.gonderilen += sum(s_ - b for b, s_ in kesitler)
        return {"bolumler": c.get("bolumler") or []}


def _hata_ayrintisi(e):
    """Google'ın hata cevabından hangi sınırın dolduğunu çıkarır (ör. 'GenerateRequestsPerDay..., limit 250')."""
    try:
        govde = json.loads(e.read().decode("utf-8"))
    except Exception:  # noqa: BLE001
        return str(e)
    hata = govde.get("error", {})
    parcalar = []
    for d in hata.get("details", []):
        for v in d.get("violations", []):
            parcalar.append(f"{v.get('quotaMetric', '')} / {v.get('quotaId', '')} (limit {v.get('quotaValue', '?')})")
        if d.get("retryDelay"):
            parcalar.append(f"tekrar dene: {d['retryDelay']}")
    return "; ".join(parcalar) or hata.get("message", str(e))[:300]


class LimitDoldu(Exception):
    """Gemini 429'u beklemeye rağmen sürdü: günlük/dakikalık ücretsiz sınır dolmuş olabilir."""


class GeminiHatasi(Exception):
    """Gemini'den kullanılabilir cevap alınamadı (meşgul, boş ya da beklenmedik cevap). Video başarısız sayılır."""


class GeciciHata(GeminiHatasi):
    """Sunucu yoğunluğu (5xx), zaman aşımı veya ağ hatası; videonun kendi suçu sayılmaz."""


def cevap_coz(r):
    """generateContent cevabındaki JSON nesnesi. Boş (aday yok, metin yok; ör. güvenlik engeli, MAX_TOKENS) ya da
    beklenmedik (JSON değil, "bolumler" liste değil) cevapta GeminiHatasi; bölüm listesindeki sözlük olmayan
    öğeler atılır."""
    if not isinstance(r, dict):
        raise GeminiHatasi("Gemini'den cevap gelmedi")
    neden = []
    geri = r.get("promptFeedback")
    if isinstance(geri, dict) and geri.get("blockReason"):
        neden.append(f"engel: {geri['blockReason']}")
    metin = ""
    for c in r.get("candidates") or []:
        if not isinstance(c, dict):
            continue
        if c.get("finishReason") not in (None, "STOP"):
            neden.append(f"bitiş: {c['finishReason']}")
        icerik = c.get("content")
        for p in (icerik.get("parts") or []) if isinstance(icerik, dict) else []:
            if isinstance(p, dict) and isinstance(p.get("text"), str):
                metin += p["text"]
    ek = f" ({', '.join(neden)})" if neden else ""
    bulunan = re.search(r"\{.*\}", metin, re.S)
    if not bulunan:
        raise GeminiHatasi(f"Gemini boş cevap döndürdü{ek}")
    try:
        c = json.loads(bulunan.group(0))
    except ValueError:
        raise GeminiHatasi(f"Gemini'nin cevabı geçerli JSON değil{ek}") from None
    bolumler = c.get("bolumler", [])
    if not isinstance(bolumler, list):
        raise GeminiHatasi(f"beklenmedik cevap: \"bolumler\" liste değil{ek}")
    c["bolumler"] = [b for b in bolumler if isinstance(b, dict)]
    return c


# ------------------------------------------------------------------ doğrulama
def degerlendir(okumalar):
    okumalar = [o for o in okumalar if isinstance(o, dict)]   # bozuk cevap bütün çalıştırmayı durdurmasın
    fps =[float(o["fps"]) for o in okumalar if isinstance(o.get("fps"), (int, float)) and 1 <= o["fps"] <= 1000]
    low = [float(o["low1"]) for o in okumalar if isinstance(o.get("low1"), (int, float)) and 1 <= o["low1"] <= 1000]
    if len(fps) < 3:
        return None
    ort = statistics.median(fps)
    yayilim = (max(fps) - min(fps)) / ort if ort else 9
    d = {"fps": round(ort, 1), "low1": round(statistics.median(low), 1) if len(low) >= 3 else None,
         "okuma": len(fps), "yayilim": round(yayilim, 2),
         "durum": "otomatik" if yayilim <= 0.25 else "kontrol"}
    sorun = low1_sorunu(d["fps"], d["low1"])
    if sorun:
        d["low1"], d["not"] = None, sorun
    return d


def low1_sorunu(fps, low1):
    """low1 FPS'ten büyükse ya da FPS'in LOW1_ALT_ORAN'ından küçükse (ör. 0.1% low okunmuş) neden; değilse None."""
    if low1 is None or not fps:
        return None
    if low1 > fps or low1 < fps * LOW1_ALT_ORAN:
        return f"low1 şüpheli ({low1:g}, FPS {fps:g}), kaydedilmedi"
    return None


SIRA = {"dusuk": 0, "orta": 1, "yuksek": 2, "ultra": 3}


def not_ekle(k, metin):
    """Ölçümün notuna ekler (aynısı varsa tekrar yazmaz)."""
    eski = [n for n in (k.get("not") or "").split("; ") if n]
    if metin not in eski:
        k["not"] = "; ".join(eski + [metin])


def sira_kontrol(kayitlar):
    """Aynı video + çözünürlük + ölçekleme içinde Düşük ≥ Orta ≥ Yüksek ≥ Ultra (±%5) olmalı."""
    gruplar = {}
    for k in kayitlar:
        if k.get("tur") == "cpu":
            continue
        gruplar.setdefault((k["video"], k["cozunurluk"], k["olcekleme"], k["fg"], k.get("dlss5", False)), []).append(k)
    for g in gruplar.values():
        g.sort(key=lambda k: SIRA[k["ayar"]])
        for a, b in zip(g, g[1:]):
            if a["ayar"] != b["ayar"] and b["fps"] > a["fps"] * 1.05:
                a["durum"] = b["durum"] = "kontrol"
                not_ekle(a, "ayar sırası tutarsız")
                not_ekle(b, "ayar sırası tutarsız")
        if len(g) >= 3 and max(k["fps"] for k in g) - min(k["fps"] for k in g) <= 1:
            for k in g:   # bütün ayarlarda aynı FPS: oyun FPS sınırına takılı
                k["sinirli"] = True


def tekillestir(kayitlar):
    """Aynı videoda aynı ayar birden fazla ölçüldüyse (sadece kenar yumuşatma ya da sahne farklı) biri kalır:
    önce oyunun varsayılanı (TAA ya da AA yazmıyor), yoksa DLAA / Native AA, en son FXAA / SMAA (KENAR_SIRA).
    Aynı sınıfta birden fazlaysa en yüksek FPS'li. "kenar" alanı olmayan eski kayıtlar varsayılan sayılır."""
    def sira(k):
        return KENAR_SIRA.get(k.get("kenar", "varsayilan"), 0), -k["fps"]
    en = {}
    for k in kayitlar:
        if k.get("tur") == "cpu":
            a = ("cpu", k["video"], k["bas"], k.get("oyun_id"), k.get("cpu"), k["cozunurluk"], k["ayar"],
                 k["olcekleme"], k.get("olcekleyici"), k["fg"], k["rt"], k.get("dlss5", False))
        else:
            a = (k["video"], k["cozunurluk"], k["ayar"], k["olcekleme"], k.get("olcekleyici"), k["fg"], k["rt"],
                 k.get("dlss5", False))
        if a not in en or sira(k) < sira(en[a]):
            en[a] = k
    return sorted(en.values(), key=lambda k: (k["video"], k["bas"], k.get("cpu") or ""))


# ------------------------------------------------------------------ ana akış
def _bolum_no(x):
    """Gemini'nin yazdığı bölüm numarası: tam sayı ya da rakamlardan oluşan metin; başka her şey hata."""
    if isinstance(x, bool):
        raise ValueError(x)
    if isinstance(x, int):
        return x
    if isinstance(x, str) and x.strip().isdigit():
        return int(x)
    raise ValueError(x)


def numaralar_tamam(cevap, n):
    """Cevapta her kesit için tam bir kayıt olmalı: bölüm numaraları (sırası önemsiz) tam olarak 0..n-1.
    Değilse (eksik, fazla, tekrar, 1'den başlayan) okumalar yanlış bölüme yazılabilir."""
    try:
        return sorted(_bolum_no(b["bolum"]) for b in cevap.get("bolumler") or []) == list(range(n))
    except (KeyError, TypeError, ValueError, AttributeError):
        return False


def _numaralar(cevap):
    try:
        return [b.get("bolum") for b in cevap.get("bolumler") or []]
    except AttributeError:
        return "?"


def video_plani(v, kanal_id, esl, olculen):
    """Bir video için ne yapılacağı; Gemini'ye istek atılmaz (kuru çalıştırma da bunu kullanır).
    durum: "oku"   -> gruplar: her biri tek istek (bölüm listesi; None = bölümleri Gemini bulsun)
           "bitti" -> işlendi sayılır, istek gerekmez
           "atla"  -> şimdilik atlanır (eşleştirme ileride iyileşirse tekrar denenir; 1 kota birimi)"""
    vid, sn = v["id"], v["snippet"]
    sure = sure_saniye(v["contentDetails"]["duration"])
    aciklama = sn.get("description")
    gpu, oyun_id = esl.gpu_basliktan(sn["title"]), esl.oyun_basliktan(sn["title"])
    cpu_ham, ram = sistem_bilgisi(aciklama)
    if cpu_ham:
        cpu = esl.cpu_bul(cpu_ham)   # yazıyor ama tanınmıyorsa boş kalır: yanlış işlemci yazılmasın
    else:
        cpu = esl.cpu_bul(KANAL_ISLEMCI[kanal_id]) if kanal_id in KANAL_ISLEMCI else None
    tum = bolumleri_ayir(aciklama, sure)
    uygun = [b for b in tum if gonderilir(b)]
    p = {"vid": vid, "baslik": sn["title"], "sure": sure, "gpu": gpu, "oyun_id": oyun_id, "cpu": cpu,
         "cpu_ham": cpu_ham, "ram": ram, "tum": tum, "uygun": uygun, "gruplar": [], "tahmini": 0, "neden": "",
         "teknik": olcekleme_teknikleri(aciklama)}
    # Bölüm listesi var ama hiçbiri okunmaya değmez (etiketi tanınmayanlar dahil, ör. "4K RT Overdrive"): hak harcanmaz.
    # Gemini'ye bölüm buldurmak sadece açıklamada hiç bölüm listesi yoksa.
    if (tum or len(bolum_satirlari(aciklama)) >= 2) and not uygun:
        return {**p, "durum": "bitti",
                "neden": f"1080p, ölçeklemesiz, ön ayarı değiştirilmemiş, en az {EN_KISA_BOLUM} sn bölüm yok"}
    sorun = [s for s, var in (("ekran kartı bulunamadı", gpu), ("oyun listede yok ya da bulunamadı", oyun_id))
             if not var]
    if sorun:
        return {**p, "durum": "atla", "neden": "; ".join(sorun)}
    if not uygun:           # açıklamada bölüm listesi yok: Gemini bölümleri kendisi bulur
        return {**p, "durum": "oku", "gruplar": [None], "tahmini": sure}
    # Önceki bir çalıştırmada ölçülmüş bölümler tekrar okunmaz (yarım kalan video kaldığı yerden devam eder)
    kalan = [b for b in uygun if (vid, b["bas"]) not in olculen]
    if not kalan:
        return {**p, "durum": "bitti", "neden": "bütün bölümler daha önce ölçülmüş"}
    gruplar = [kalan[i:i + ISTEK_BASI_BOLUM] for i in range(0, len(kalan), ISTEK_BASI_BOLUM)]
    return {**p, "durum": "oku", "gruplar": gruplar, "tahmini": sum(s - b for b, s in map(kesit, kalan))}


def video_oku(gem, p, kanal_id, bugun):
    """Planın bütün gruplarını sırayla okur. Dönüş sözlüğü:
    kayitlar: geçerli ölçümler · adlar: {bas: bölüm adı} (rapor için) · satirlar: okunamayan bölümler
    hata: video başarısız sayılacaksa nedeni · limit: Gemini sınırı dolduysa Google'ın mesajı.
    Numara hatasında videonun bu çalıştırmadaki BÜTÜN ölçümleri atılır; sınır ya da başka bir hatada
    önceki grupların doğrulanmış ölçümleri kalır."""
    s = {"kayitlar": [], "adlar": {}, "satirlar": [], "hata": None, "limit": None, "gecici": False}
    cok_gpu = False
    for grup in p["gruplar"]:
        try:
            if grup is None:
                gem.sure = p["sure"]
                cevap = gem.bul_ve_oku(p["vid"])
                bolumler = [b if (b and gonderilir(b)) else None
                            for b in Gemini.bolumler_cevaptan(cevap, p["sure"])]
                if not cevap.get("bolumler"):
                    s["hata"] = "Gemini videoda bölüm bulamadı"
                    break
            else:
                cevap = gem.oku(p["vid"], grup)
                bolumler = grup
                if not numaralar_tamam(cevap, len(grup)):
                    s.update(kayitlar=[], adlar={}, satirlar=[],
                             hata=f"bölüm numaraları 0..{len(grup) - 1} değil: {_numaralar(cevap)}")
                    return s
        except LimitDoldu as e:
            s["limit"] = str(e)
            break
        except GeciciHata as e:
            s["hata"] = f"Gemini hatası: {e}"[:200]
            s["gecici"] = True
            break
        except Exception as e:  # noqa: BLE001  ağ / Gemini / bozuk cevap
            s["hata"] = f"Gemini hatası: {e}"[:200]
            break
        cok_gpu |= bool(cevap.get("birden_fazla_gpu"))
        for b_cevap in cevap["bolumler"]:
            b = bolumler[_bolum_no(b_cevap["bolum"])]
            if not b:
                continue
            d = degerlendir(b_cevap.get("okumalar") or [])
            if not d:
                s["satirlar"].append(f"| {b['ad_ham']} | okunamadı | | | |")
                continue
            s["adlar"][b["bas"]] = b["ad_ham"]
            s["kayitlar"].append({
                "video": p["vid"], "kanal": kanal_id, "bas": b["bas"], "oyun_id": p["oyun_id"], "gpu": p["gpu"],
                "cpu": p["cpu"], "ram": p["ram"], "cozunurluk": b["cozunurluk"], "ayar": b["ayar"],
                "olcekleme": b["olcekleme"], "olcekleyici": b["olcekleyici"], "fg": b["fg"], "rt": b["rt"],
                "dlss5": b.get("dlss5", False), "kenar": b.get("kenar", "varsayilan"),
                **d, "tarih": bugun, "model": gem.model})
    if cok_gpu:
        for k in s["kayitlar"]:
            k["durum"] = "kontrol"
            not_ekle(k, "ekranda birden fazla kart")
    return s


def cpu_video_mu(baslik):
    """Başlık birden fazla işlemci karşılaştırması ('vs') içeriyor mu?"""
    return bool(re.search(r"\bvs\.?\b", baslik or "", re.I))


def cpu_bolumleri_ayir(aciklama, sure, esl, baslik=""):
    """CPU karşılaştırma videosundaki oyun bölümlerini çıkarır (1080p, ölçeklemesiz, FG/RT/DLSS 5 kapalı)."""
    satirlar = bolum_satirlari(aciklama)
    if not satirlar:
        return []
    zamanli = {t for t, _ in satirlar}
    genel = (baslik or "") + "\n" + "\n".join(
        s for s in (aciklama or "").splitlines() if not any(rx.match(s) for rx in BOLUM_RE)
    )
    vars_coz = next((c for r, c in COZ if re.search(r, genel.lower())), None)
    vars_ayar = next((a for r, a in AYAR if re.search(r, genel.lower())), None)
    if vars_ayar == "cok_yuksek":
        vars_ayar = "ultra"
    bolumler = []
    for i, (bas, ad) in enumerate(satirlar):
        son = satirlar[i + 1][0] if i + 1 < len(satirlar) else sure
        if son - bas < EN_KISA_BOLUM:
            continue
        oyun_id = esl.oyun_basliktan(ad)
        if not oyun_id:
            continue
        m = ad.lower()
        dlss5 = bool(re.search(r"\bdlss ?5(\.\d)?\b|neural render", m))
        coz = next((c for r, c in COZ if re.search(r, m)), vars_coz)
        ayar = next((a for r, a in AYAR if re.search(r, m)), vars_ayar) or "yuksek"
        if ayar == "cok_yuksek":
            ayar = "ultra"
        if coz != 1080 or cozunurluk_olcegi(m, coz) != "dogal":
            continue
        m_temiz = re.sub(NATIVE_AA, " ", m)
        olc = next((o for r, o in OLCEK if re.search(r, m_temiz)), None)
        if olc == "tsr" and not next((o for r, o in OLCEK_MOD if re.search(r, m_temiz)), None):
            olc = None
        b = {
            "bas": bas, "son": son, "ad_ham": ad, "oyun_id": oyun_id,
            "cozunurluk": coz, "ayar": ayar, "olcekleme": "ozel" if olc else "kapali",
            "olcekleyici": olc, "fg": bool(re.search(r"\b(fg|frame ?gen(eration)?|mfg)\b", m)),
            "rt": bool(re.search(r"\b(rt|ray ?tracing|path ?tracing|pt)\b", m)), "dlss5": dlss5,
            "kenar": kenar_sinifi(m), "degisik": bool(re.search(DEGISIK, m)),
        }
        if gonderilir(b):
            bolumler.append(b)
    return bolumler


def cpu_video_plani(v, kanal_id, esl, olculen_cpu):
    """Yan yana CPU karşılaştırma videosu için plan. "durum": "oku" | "bitti" | "atla"."""
    vid, sn = v["id"], v["snippet"]
    sure = sure_saniye(v["contentDetails"]["duration"])
    baslik, aciklama = sn["title"], sn.get("description") or ""
    cpular = esl.cpular_basliktan(baslik) if cpu_video_mu(baslik) else []
    gpu = esl.gpu_aciklamadan(aciklama)
    _, ram = sistem_bilgisi(aciklama)
    tum = bolum_satirlari(aciklama)
    uygun = cpu_bolumleri_ayir(aciklama, sure, esl, baslik)
    p = {"vid": vid, "baslik": baslik, "sure": sure, "tur": "cpu", "cpular": cpular, "gpu": gpu,
         "oyun_id": None, "cpu": None, "cpu_ham": None, "ram": ram, "tum": tum, "uygun": uygun,
         "gruplar": [], "tahmini": 0, "neden": "", "teknik": set()}
    if not cpu_video_mu(baslik):
        return {**p, "durum": "bitti", "neden": "CPU karşılaştırma başlığı değil"}
    if tum and not uygun:
        return {**p, "durum": "bitti", "neden": f"1080p, ölçeklemesiz, en az {EN_KISA_BOLUM} sn oyun bölümü yok"}
    sorun = [s for s, var in (("başlıkta en az 2 işlemci bulunamadı", len(cpular) >= 2),
                              ("açıklamada ekran kartı bulunamadı", bool(gpu)),
                              ("oyun bölümleri bulunamadı", bool(uygun))) if not var]
    if sorun:
        return {**p, "durum": "atla", "neden": "; ".join(sorun)}
    kalan = [b for b in uygun if any((vid, b["bas"], c) not in olculen_cpu for c in cpular)]
    if not kalan:
        return {**p, "durum": "bitti", "neden": "bütün CPU bölümleri daha önce ölçülmüş"}
    gruplar = [kalan[i:i + ISTEK_BASI_BOLUM] for i in range(0, len(kalan), ISTEK_BASI_BOLUM)]
    return {**p, "durum": "oku", "gruplar": gruplar, "tahmini": sum(s - b for b, s in map(kesit, kalan))}


def cpu_video_oku(gem, p, kanal_id, bugun, esl):
    """CPU karşılaştırma planının bölümlerini yan yana paneller halinde okur."""
    s = {"kayitlar": [], "adlar": {}, "satirlar": [], "hata": None, "limit": None, "gecici": False}
    izinli = set(p["cpular"])
    for grup in p["gruplar"]:
        try:
            cevap = gem.cpu_oku(p["vid"], grup, p["cpular"])
            if not numaralar_tamam(cevap, len(grup)):
                s.update(kayitlar=[], adlar={}, satirlar=[],
                         hata=f"bölüm numaraları 0..{len(grup) - 1} değil: {_numaralar(cevap)}")
                return s
        except LimitDoldu as e:
            s["limit"] = str(e)
            break
        except GeciciHata as e:
            s["hata"] = f"Gemini hatası: {e}"[:200]
            s["gecici"] = True
            break
        except Exception as e:  # noqa: BLE001
            s["hata"] = f"Gemini hatası: {e}"[:200]
            break
        for b_cevap in cevap["bolumler"]:
            b = grup[_bolum_no(b_cevap["bolum"])]
            s["adlar"][b["bas"]] = b["ad_ham"]
            okunan_panel = 0
            for pnl in b_cevap.get("paneller") or []:
                if not isinstance(pnl, dict):
                    continue
                cpu_ad = esl.cpu_bul(str(pnl.get("cpu") or ""))
                if not cpu_ad or cpu_ad not in izinli:
                    continue
                d = degerlendir(pnl.get("okumalar") or [])
                if not d:
                    continue
                okunan_panel += 1
                s["kayitlar"].append({
                    "tur": "cpu", "grup": f"{p['vid']}:{b['bas']}",
                    "video": p["vid"], "kanal": kanal_id, "bas": b["bas"],
                    "oyun_id": b["oyun_id"], "gpu": p["gpu"], "cpu": cpu_ad, "ram": p["ram"],
                    "cozunurluk": b["cozunurluk"], "ayar": b["ayar"], "olcekleme": b["olcekleme"],
                    "olcekleyici": b["olcekleyici"], "fg": b["fg"], "rt": b["rt"],
                    "dlss5": b.get("dlss5", False), "kenar": b.get("kenar", "varsayilan"),
                    **d, "tarih": bugun, "model": gem.model,
                })
            if not okunan_panel:
                s["satirlar"].append(f"| {b['ad_ham']} | okunamadı | | | |")
    return s


def cpu_hedef_doldu_mu(olcumler):
    """Onaylı/otomatik CPU ölçümleri hedefe (30+ ölçüm ve 10+ oyun) ulaştı mı?"""
    gecerli = [k for k in olcumler if k.get("tur") == "cpu" and k.get("durum") in ("otomatik", "onayli")
               and k.get("oyun_id") and k.get("cpu")]
    return len(gecerli) >= CPU_HEDEF_OLCUM and len({k["oyun_id"] for k in gecerli}) >= CPU_HEDEF_OYUN


def kota_gunu(simdi=None):
    """Gemini'nin ücretsiz günlük sınırının ait olduğu gün: sınırlar Pasifik saatiyle gece yarısı sıfırlanır
    (kışın 08:00, yazın 07:00 UTC; Türkiye saatiyle 11:00 / 10:00). Saat dilimi verisi yoksa UTC-8."""
    simdi = simdi or datetime.datetime.now(datetime.timezone.utc)
    try:
        from zoneinfo import ZoneInfo
        return simdi.astimezone(ZoneInfo("America/Los_Angeles")).date().isoformat()
    except Exception:  # noqa: BLE001  (tzdata yok)
        return (simdi.astimezone(datetime.timezone.utc) - datetime.timedelta(hours=8)).date().isoformat()


def cikti_yaz(**alanlar):
    """GitHub Actions adım çıktıları (ör. yeni_olcum=3): iş akışı yeni ölçüm varsa Günlük güncellemeyi başlatır."""
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            for a, d in alanlar.items():
                f.write(f"{a}={d}\n")


def ozet_yaz(metin):
    print(metin)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(metin + "\n")


def kota_dolu_mu(butce, gun):
    """Bu kota gününde iki modelin de günlük sınırı daha önce dolduysa True: iş hiç istek atmadan biter."""
    return butce.get("tarih") == gun and bool(butce.get("dolu"))


def calistir(adet=3):
    yt_anahtar, gem_anahtar = os.environ.get("YT_API_KEY"), os.environ.get("GEMINI_API_KEY")
    if not yt_anahtar or not gem_anahtar:
        sys.exit("YT_API_KEY ve GEMINI_API_KEY gerekli (GitHub Secrets).")
    kota = kota_gunu()
    butce = _oku(BUTCE, {})
    if kota_dolu_mu(butce, kota):
        # Bugünün Gemini sınırı daha önceki bir çalıştırmada doldu: YouTube kotası ve istek harcamadan bitir
        ozet_yaz(f"# YouTube FPS okuma — {datetime.date.today().isoformat()}\n\nGemini'nin bugünkü ücretsiz "
                 f"sınırı ({kota}, Pasifik saati) daha önceki bir çalıştırmada doldu; hiç istek atılmadı. "
                 "Sınır Türkiye saatiyle 11:00'de (yazın 10:00) sıfırlanır.")
        cikti_yaz(yeni_olcum=0)
        return
    if butce.get("tarih") != kota:
        butce = {"tarih": kota, "saniye": 0, "cpu_saniye": 0, "cpu_istek": 0}
    else:
        butce.setdefault("cpu_saniye", 0)
        butce.setdefault("cpu_istek", 0)
    yt, gem = YouTube(yt_anahtar), Gemini(gem_anahtar)
    oyunlar_listesi = _oku(os.path.join(KOK, "yayin", "oyunlar.json"), [])
    esl = Eslestirici(oyunlar_listesi, _oku(os.path.join(KOK, "yayin", "parcalar.json"), {"gpu": [], "cpu": []}))
    oyun_sira = {o["id"]: o.get("sira", 10 ** 9) for o in oyunlar_listesi if "id" in o}
    kalibreli = {o["id"] for o in oyunlar_listesi if "id" in o and o.get("k") is not None}
    olcumler, islenen, hatalar = _oku(OLCUMLER, []), set(_oku(ISLENEN, [])), _oku(HATALAR, {})
    kalici = {v for v, h in hatalar.items() if h.get("sayi", 0) >= EN_FAZLA_HATA}
    olculen = {(k["video"], k["bas"]) for k in olcumler if k.get("tur") != "cpu"}
    olculen_cpu = {(k["video"], k["bas"], k["cpu"]) for k in olcumler if k.get("tur") == "cpu" and k.get("cpu")}
    bugun = datetime.date.today().isoformat()
    olc_depo = _oku(OLCEKLEME, {})

    rapor = [f"# YouTube FPS okuma — {bugun}", f"Gemini modeli: `{gem.model}` (yedek: `{gem.yedek}`)", ""]
    atlanan = []
    yeni = []
    okunan, dur, ardisik_gecici = 0, False, 0   # okunan: Gemini'ye gönderilen video sayısı (adet bununla sınırlı)
    # Sıra: önce GPU kanalları (oyun katsayısı k için öncelikli), sonra CPU karşılaştırma kanalları
    for kanal_id in sorted(KANALLAR, key=lambda k: KANAL_TUR.get(k, "gpu") == "cpu"):
        kanal_tur = KANAL_TUR.get(kanal_id, "gpu")
        if kanal_tur == "cpu" and cpu_hedef_doldu_mu(olcumler + yeni):
            rapor.append(f"- CPU hedefi ({CPU_HEDEF_OLCUM}+ ölçüm, {CPU_HEDEF_OYUN}+ oyun) doldu; CPU kanalı atlandı.")
            continue
        kanal_dur = False
        for sayfa in yt.yuklemeler(kanal_id):
            # işlenmiş ve kalıcı atlanan videoların ayrıntısı istenmez
            adaylar = []
            for idx, v in enumerate(yt.detaylar([i for i in sayfa if i not in islenen and i not in kalici])):
                p = cpu_video_plani(v, kanal_id, esl, olculen_cpu) if kanal_tur == "cpu" else video_plani(v, kanal_id, esl, olculen)
                vid = p["vid"]
                if kanal_tur != "cpu":
                    olcekleme_kaydet(olc_depo, p["oyun_id"], vid, p["teknik"])
                link = f"https://youtu.be/{vid}"
                if p["durum"] != "oku":
                    atlanan.append(f"- atlandı: [{p['baslik'][:80]}]({link}) — {p['neden']}")
                    if p["durum"] == "bitti":
                        islenen.add(vid)
                        hatalar.pop(vid, None)
                    continue
                adaylar.append((idx, p, link))
            if kanal_tur != "cpu":
                adaylar.sort(key=lambda x: (x[1]["oyun_id"] in kalibreli, oyun_sira.get(x[1]["oyun_id"], 10 ** 9), x[0]))
            for _, p, link in adaylar:
                vid = p["vid"]
                if okunan >= adet:
                    dur = True
                    break
                if butce["saniye"] + p["tahmini"] > GUNLUK_VIDEO_SANIYE:
                    rapor.append("- Günlük ücretsiz Gemini video süresi doldu, kalanlar yarın.")
                    dur = True
                    break
                istek = len(p["gruplar"])
                if kanal_tur == "cpu" and (butce["cpu_saniye"] + p["tahmini"] > CPU_GUNLUK_SANIYE
                                           or butce["cpu_istek"] + istek > CPU_GUNLUK_ISTEK):
                    rapor.append("- Günlük CPU video payı (2 saat / 6 istek) doldu, kalan CPU videoları yarın.")
                    kanal_dur = True
                    break
                okunan += 1
                if kanal_tur == "cpu":
                    rapor += ["", f"## [{p['baslik']}]({link}) (CPU)",
                              f"Kart: **{p['gpu']}** · İşlemciler: {', '.join(p['cpular'])} · RAM: {p['ram'] or '?'} GB"
                              f" · {len(p['uygun'])} bölüm, {istek} istek",
                              "", "| Bölüm | FPS | 1% low | Okuma | Durum |", "|---|---|---|---|---|"]
                else:
                    rapor += ["", f"## [{p['baslik']}]({link})",
                              f"Kart: **{p['gpu']}** · İşlemci: {p['cpu'] or p['cpu_ham'] or '?'} · RAM: {p['ram'] or '?'} GB"
                              + (f" · {len(p['uygun'])} bölüm, {istek} istek" if p["uygun"]
                                 else " · _bölümleri Gemini videodan buldu_"),
                              "", "| Bölüm | FPS | 1% low | Okuma | Durum |", "|---|---|---|---|---|"]
                print(f">> {okunan}/{adet} okunuyor: {p['baslik'][:70]} ({p['sure'] // 60} dk, {istek} istek)",
                      flush=True)
                once = gem.gonderilen
                once_istek = gem.istek
                s = cpu_video_oku(gem, p, kanal_id, bugun, esl) if kanal_tur == "cpu" else video_oku(gem, p, kanal_id, bugun)
                harcanan_sn = gem.gonderilen - once
                butce["saniye"] += harcanan_sn
                if kanal_tur == "cpu":
                    butce["cpu_saniye"] += harcanan_sn
                    butce["cpu_istek"] += gem.istek - once_istek
                yeni += s["kayitlar"]
                # sıra kontrolü önceki çalıştırmalarda ölçülmüş bölümlerle birlikte (CPU videoları hariç)
                if kanal_tur != "cpu":
                    sira_kontrol([k for k in olcumler + yeni if k["video"] == vid])
                for k in s["kayitlar"]:
                    etiket = s["adlar"].get(k["bas"], "?")
                    if k.get("tur") == "cpu":
                        etiket = f"{etiket} ({k['cpu']})"
                    rapor.append(f"| {etiket} | {k['fps']} | {k['low1'] or '—'} | {k['okuma']} | "
                                 f"{k['durum']}{' (' + k['not'] + ')' if k.get('not') else ''} |")
                rapor += s["satirlar"]
                if s["limit"]:
                    rapor += ["| — | Gemini ücretsiz sınırı doldu; kalan bölümler ve videolar sonraki çalıştırmada | | | |",
                              "", f"**Google'ın mesajı:** `{s['limit']}`"]
                    dur = True
                    break
                if s["hata"]:
                    if s.get("gecici"):
                        ardisik_gecici += 1
                        rapor.append(f"| — | {s['hata']} (geçici sunucu hatası, videoya yazılmadı) | | | |")
                        if ardisik_gecici >= EN_FAZLA_GECICI:
                            rapor.append(
                                f"| — | Arka arkaya {ardisik_gecici} videoda geçici sunucu hatası; kota korunarak "
                                "sonraki çalıştırmaya bırakıldı | | | |"
                            )
                            dur = True
                            break
                    else:
                        ardisik_gecici = 0
                        h = hatalar.setdefault(vid, {"sayi": 0})
                        h.update(sayi=h["sayi"] + 1, son=bugun, neden=s["hata"])
                        rapor.append(f"| — | {s['hata']} — başarısız {h['sayi']}/{EN_FAZLA_HATA}"
                                     + (", video kalıcı olarak atlanacak" if h["sayi"] >= EN_FAZLA_HATA else "")
                                     + " | | | |")
                else:
                    ardisik_gecici = 0
                    islenen.add(vid)
                    hatalar.pop(vid, None)
                    if kanal_tur != "cpu" and p.get("oyun_id"):
                        kalibreli.add(p["oyun_id"])
            if dur or kanal_dur:
                break
        if dur:
            break

    def _olcum_anahtar(k):
        return (k.get("tur") == "cpu", k["video"], k["bas"], k.get("cpu") if k.get("tur") == "cpu" else None)

    eski = {_olcum_anahtar(k) for k in yeni}
    olcumler = tekillestir([k for k in olcumler if _olcum_anahtar(k) not in eski] + yeni)
    _yaz(OLCUMLER, olcumler)
    _yaz(ISLENEN, sorted(islenen))
    _yaz(HATALAR, dict(sorted(hatalar.items())))
    if gem.gunluk_dolu >= {gem.model, gem.yedek}:
        butce["dolu"] = True       # bu kota gününün sonraki çalıştırmaları hiç istek atmadan biter
    _yaz(BUTCE, butce)
    _yaz(OLCEKLEME, dict(sorted(olc_depo.items(), key=lambda x: int(x[0]))))
    kaydedilen = sum(_olcum_anahtar(k) in eski for k in olcumler)
    # Kanal doğrulaması: referans dışı kanallar zWORMz ile çapraz kontrol edilene kadar "kontrol" (k'ya girmez)
    kanallar = TK.kanal_durumlarini_kaydet(OLCUMLER, AYAR_DOSYA, adlar=KANALLAR)
    cikti_yaz(yeni_olcum=kaydedilen)
    if atlanan:
        rapor += ["", f"Atlanan video: {len(atlanan)}" + (" (ilk 20'si)" if len(atlanan) > 20 else "")] + atlanan[:20]
    rapor += ["", f"Yeni ölçüm: **{len(yeni)}** (otomatik onay: {sum(k['durum'] == 'otomatik' for k in yeni)}, "
                  f"kontrol: {sum(k['durum'] == 'kontrol' for k in yeni)}) · Toplam: {len(olcumler)} · "
                  f"Kalıcı atlanan: {sum(h.get('sayi', 0) >= EN_FAZLA_HATA for h in hatalar.values())} · "
                  f"YouTube kota: {yt.birim} birim · Bugün Gemini'ye giden video: {butce['saniye'] // 60} dk",
               "", f"Gemini'ye giden istek: {gem.istek} (başarılı {gem.basarili})"]
    if kanallar:
        rapor += ["", "Kanal doğrulaması: " + ", ".join(
            f"{d.get('ad', a)}: {d['durum']}" + ("" if d.get("referans") else f" ({d.get('cakisma', 0)} çakışma)")
            for a, d in kanallar.items())]
    ozet_yaz("\n".join(rapor))


def olcekleme_geri_doldur():
    """Daha önce işlenmiş (ayrıntısı artık istenmeyen) videoların açıklamalarını bir kez okuyup ölçekleme
    desteğini data/youtube/olcekleme.json'a ekler. YouTube kotası: 50 video başına 1 birim. Oyun: videonun
    ölçümlerindeki oyun, ölçümü yoksa başlıktan."""
    yt_anahtar = os.environ.get("YT_API_KEY")
    if not yt_anahtar:
        sys.exit("YT_API_KEY gerekli.")
    yt = YouTube(yt_anahtar)
    esl = Eslestirici(_oku(os.path.join(KOK, "yayin", "oyunlar.json"), []),
                      _oku(os.path.join(KOK, "yayin", "parcalar.json"), {"gpu": [], "cpu": []}))
    olcumler = _oku(OLCUMLER, [])
    oyun = {k["video"]: k["oyun_id"] for k in olcumler if k.get("oyun_id")}
    ids = sorted(set(_oku(ISLENEN, [])) | set(oyun) | set(_oku(HATALAR, {})))
    depo = _oku(OLCEKLEME, {})
    eklenen = []
    for i in range(0, len(ids), 50):
        for v in yt.detaylar(ids[i:i + 50]):
            oyun_id = oyun.get(v["id"]) or esl.oyun_basliktan(v["snippet"]["title"])
            once = set(depo.get(str(oyun_id), {}))
            if olcekleme_kaydet(depo, oyun_id, v["id"], olcekleme_teknikleri(v["snippet"].get("description"))):
                eklenen.append((oyun_id, sorted(set(depo[str(oyun_id)]) - once), v["id"]))
    _yaz(OLCEKLEME, dict(sorted(depo.items(), key=lambda x: int(x[0]))))
    print(f"{len(ids)} video, YouTube kota: {yt.birim} birim, yeni destek: {len(eklenen)}")
    for oyun_id, t, vid in eklenen:
        print(f"  {oyun_id}: {', '.join(t)} ({vid})")


if __name__ == "__main__":
    if sys.argv[1:] == ["--olcekleme"]:
        olcekleme_geri_doldur()
    else:
        calistir(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
