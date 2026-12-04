"""
Kaldırır Mı? - YouTube benchmark videolarından FPS okuma (deneme sürümü)
------------------------------------------------------------------------
1. YouTube Data API (resmi, YT_API_KEY): seçili kanalların son videolarını bulur. Başlıktan oyun ve
   ekran kartını, açıklamadaki bölümlerden (chapter) çözünürlük ve ayarı, açıklamadan işlemci ve RAM'i çıkarır.
2. Gemini API (GEMINI_API_KEY): videonun YouTube linkini verir, her bölümde ekrandaki FPS sayacını
   (MSI Afterburner / RTSS) 5 farklı anda okutur. Video indirilmez; Google kendisi izler.
3. Okumaların ortancası alınır, tutarsız olanlar "kontrol" diye işaretlenir.

Kalıcı olarak sadece kendi çıkardığımız sayılar ve video kimliği saklanır (YouTube API kuralları:
başlık/açıklama gibi ham veri kalıcı saklanmaz). Başlıklar sadece çalıştırma raporunda görünür.

Çıktılar:
  data/youtube/olcumler.json   ölçümler (video + bölüm başına bir kayıt)
  data/youtube/islenen2.json   Gemini'ye okutulmuş video kimlikleri (tekrar işlenmesin)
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
KLASOR = os.path.join(KOK, "data", "youtube")
OLCUMLER = os.path.join(KLASOR, "olcumler.json")
ISLENEN = os.path.join(KLASOR, "islenen2.json")
BUTCE = os.path.join(KLASOR, "butce.json")

# Kanal kimlikleri (isimle değil kimlikle eşleşir; kopya kanallar karışmasın)
KANALLAR = {
    "UCYcVUqtQ0Bjl_h9qyWu969Q": "zWORMz Gaming",
}
# Açıklamada işlemci yazmıyorsa kanalın test bilgisayarındaki işlemci (zWORMz'un videolarında hep bu)
KANAL_ISLEMCI = {"UCYcVUqtQ0Bjl_h9qyWu969Q": "AMD Ryzen 7 9800X3D"}
GUNLUK_VIDEO_SANIYE = 7 * 3600     # ücretsiz katman 8 saat; 1 saat pay
KARE_HIZI = 0.2                    # Gemini'ye saniyede 0.2 kare (5 sn'de bir): FPS sayacı için yeterli, 5 kat az veri
BOLUM_EN_FAZLA = 120               # bir bölümün en fazla ilk 2 dakikası gönderilir
ISTEK_ARASI = 15                   # istekler arası bekleme (dakikalık sınır)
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
OLCEK = [(r"\bdlss ?\d?(\.\d)?\b", "dlss"), (r"\bfsr ?\d?(\.\d)?\b", "fsr"), (r"\bxess ?\d?\b", "xess")]
OLCEK_MOD = [(r"ultra ?performance|\bup\b", "ultraPerformans"), (r"performance|\bp\b", "performans"),
             (r"balanced|\bb\b", "dengeli"), (r"quality|\bq\b", "kalite")]
BOLUM_RE = [re.compile(r"^\s*(\d{1,2}:\d{2}(?::\d{2})?)\s*[-–—:|]?\s*(.+?)\s*$"),     # 0:28 1080p Low
            re.compile(r"^\s*(.+?)\s*[-–—|]\s*(\d{1,2}:\d{2}(?::\d{2})?)\s*$")]    # 1080p Low - 0:28


def bolum_etiketi(metin):
    """'1080p Ultra DLSS Quality + FG' -> {cozunurluk, ayar, olcekleme, fg, rt} ya da None"""
    m = metin.lower()
    if re.search(r"\b(msaa|ssaa|supersampl\w*|dsr|dldsr|resolution scale \d{3})", m):
        return None   # Ultra + MSAA gibi uygulamada olmayan ayarlar kullanılmaz
    # DLSS 5 (nöral işleme) ayrı tutulur: ölçekleme değil, FPS'i düşüren ek bir efekt. Kalibrasyona girmez.
    dlss5 = bool(re.search(r"\bdlss ?5(\.\d)?\b|neural render", m))
    m = re.sub(r"\bdlss ?5(\.\d)?\b( neural rendering)?", " ", m) if dlss5 else m
    coz = next((c for r, c in COZ if re.search(r, m)), "yok")
    if coz is None or coz == "yok":
        return None
    ayar = next((a for r, a in AYAR if re.search(r, m)), None)
    if not ayar:
        return None
    olc = next((o for r, o in OLCEK if re.search(r, m)), None)
    mod = next((o for r, o in OLCEK_MOD if re.search(r, m)), None) if olc else None
    return {"cozunurluk": coz, "ayar": ayar, "olcekleme": (mod or "kalite") if olc else "kapali",
            "olcekleyici": olc, "fg": bool(re.search(r"\b(fg|frame ?gen(eration)?|mfg)\b", m)),
            "rt": bool(re.search(r"\b(rt|ray ?tracing|path ?tracing|pt)\b", m)), "dlss5": dlss5}


def bolumleri_ayir(aciklama, sure):
    satirlar = []
    for satir in (aciklama or "").splitlines():
        for rx in BOLUM_RE:
            m = rx.match(satir)
            if m:
                t, ad = (m.group(1), m.group(2)) if rx is BOLUM_RE[0] else (m.group(2), m.group(1))
                satirlar.append((zaman_saniye(t), ad))
                break
    satirlar.sort()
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
            and not b.get("dlss5"))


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


# Bellek yazmayan başlıklarda kartın en yaygın sürümü (ör. "RTX 2060" = 6 GB, "RTX 4060 Ti" = 8 GB)
YAYGIN_BELLEK = {"rtx 2060": 6, "rtx 3050": 8, "rtx 3060": 12, "rtx 4060 ti": 8, "rtx 5060 ti": 16, "gtx 1060": 6,
                 "gtx 1650": 4, "rx 580": 8, "rx 570": 4, "rx 6500 xt": 4, "rx 7600 xt": 16, "rx 9060 xt": 16,
                 "arc a770": 16}


class Eslestirici:
    def __init__(self, oyunlar, parcalar):
        self.oyun = {}
        for o in oyunlar:
            for ad in [o["ad"]] + (o.get("takma") or []):
                self.oyun.setdefault(normal(ad), o["id"])
        self.gpu = sorted(((_parca_normal(g["ad"]), g) for g in parcalar["gpu"]), key=lambda x: -len(x[0]))
        self.cpu = sorted(((_parca_normal(c["ad"]), c) for c in parcalar["cpu"]), key=lambda x: -len(x[0]))

    def oyun_basliktan(self, baslik):
        """Başlığın herhangi bir yerinde geçen en uzun oyun adı (kelime sınırlarıyla)."""
        t = " " + normal(baslik) + " "
        en = None
        for k, v in self.oyun.items():
            if len(k) >= 4 and " " + k + " " in t and (en is None or len(k) > en[0]):
                en = (len(k), v)
        if en:
            return en[1]
        # "The Witcher 3: Wild Hunt" gibi listedeki adın başı geçiyorsa (tek aday)
        for parca in re.split(r"\s+[-–—|]\s+|[!?(]", baslik):
            v = self.oyun_bul(parca) if len(normal(parca)) >= 8 else None
            if v:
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

    def son_videolar(self, kanal_id, adet):
        uploads = "UU" + kanal_id[2:]          # kanalın "yüklemeler" listesi
        r = self._get("playlistItems", part="contentDetails", playlistId=uploads, maxResults=min(50, adet))
        return [i["contentDetails"]["videoId"] for i in r.get("items", [])]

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
        r = None
        # Asıl ve yedek model sırayla denenir: biri meşgulse (503) diğeri çoğu zaman boştur
        modeller = [self.model, self.yedek, self.model, self.yedek, self.model, self.yedek]
        for deneme, model in enumerate(modeller):
            if model in self.gunluk_dolu:
                if all(m in self.gunluk_dolu for m in modeller):
                    raise LimitDoldu("iki modelin de günlük sınırı doldu")
                continue
            try:
                r = _istek(GEM + f"models/{model}:generateContent", govde,
                           baslik={"x-goog-api-key": self.anahtar}, zaman=900)
                break
            except urllib.error.HTTPError as e:
                ayrinti = _hata_ayrintisi(e)
                print(f"   {model}: HTTP {e.code} — {ayrinti}", flush=True)
                if e.code == 429 and "perday" in ayrinti.lower().replace("_", ""):
                    # günlük sınır modele özel: bu model bugün atlanır, diğeriyle devam edilir
                    self.gunluk_dolu.add(model)
                    if all(m in self.gunluk_dolu for m in modeller):
                        raise LimitDoldu(ayrinti) from e
                    continue
                if e.code not in (429, 500, 502, 503, 504):
                    raise
                if deneme == len(modeller) - 1:
                    if e.code == 429:
                        raise LimitDoldu(ayrinti) from e
                    raise
                m = re.search(r"tekrar dene: (\d+(?:\.\d+)?)s", ayrinti)
                bekle = min(120, int(float(m.group(1))) + 2) if m else 20 * (deneme // 2 + 1)
                print(f"   {bekle} sn bekleniyor...", flush=True)
                time.sleep(bekle)
        time.sleep(ISTEK_ARASI)
        metin = "".join(p.get("text", "") for c in r.get("candidates", [])
                        for p in c.get("content", {}).get("parts", []))
        return json.loads(re.search(r"\{.*\}", metin, re.S).group(0))

    def bul_ve_oku(self, video_id):
        istem = (
            "This is a PC game benchmark video. Find every segment where the game is tested with a specific "
            "resolution and graphics preset (the video usually shows the settings menu or a text label before each "
            "test). For each segment give start and end seconds, the resolution (e.g. 1080p, 1440p, 4K), the preset "
            "name exactly as shown (e.g. Low, Medium, High, Very High, Ultra), the upscaler and its mode if any "
            "(e.g. DLSS Quality, FSR Balanced, or none), whether frame generation is on, and whether DLSS 5 neural rendering is on (write 'DLSS 5' in the label if it is). Then read the FPS from "
            "the performance overlay (MSI Afterburner / RivaTuner) at 5 different moments inside the segment, plus "
            "'1% low' if shown. Only report what you can actually read; use null otherwise. Never estimate or guess. "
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
        """Bütün bölümler TEK istekte gönderilir: her bölüm ayrı bir video kesiti, sırası bölüm numarasıdır."""
        kesitler = [(b["bas"] + 5, min(b["son"], b["bas"] + 5 + BOLUM_EN_FAZLA)) for b in bolumler]
        istem = (
            f"You are given {len(kesitler)} clips from the same PC game benchmark video, in order (clip 0 is the "
            "first). Each clip is one test segment. A performance overlay (MSI Afterburner / RivaTuner) shows the "
            "current FPS on screen, often also '1% low'. For EACH clip, read the FPS shown in the overlay at 5 "
            "different moments spread across that clip (skip menus and loading screens). Only report numbers you can "
            "actually read; if the overlay is not readable, use null. Never estimate or guess. "
            "If two or more GPUs are shown side by side, set \"birden_fazla_gpu\": true.\n"
            'Answer ONLY with JSON: {"birden_fazla_gpu": false, "bolumler": [{"bolum": 0, "okumalar": '
            '[{"t": 75, "fps": 61, "low1": 48}]}]}'
        )
        c = self._sor(video_id, istem, kesitler=kesitler)
        self.gonderilen += sum(s_ - b for b, s_ in kesitler)
        return {"birden_fazla_gpu": bool(c.get("birden_fazla_gpu")), "bolumler": c.get("bolumler") or []}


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


# ------------------------------------------------------------------ doğrulama
def degerlendir(okumalar):
    fps = [float(o["fps"]) for o in okumalar if isinstance(o.get("fps"), (int, float)) and 1 <= o["fps"] <= 1000]
    low = [float(o["low1"]) for o in okumalar if isinstance(o.get("low1"), (int, float)) and 1 <= o["low1"] <= 1000]
    if len(fps) < 3:
        return None
    ort = statistics.median(fps)
    yayilim = (max(fps) - min(fps)) / ort if ort else 9
    return {"fps": round(ort, 1), "low1": round(statistics.median(low), 1) if len(low) >= 3 else None,
            "okuma": len(fps), "yayilim": round(yayilim, 2),
            "durum": "otomatik" if yayilim <= 0.25 else "kontrol"}


SIRA = {"dusuk": 0, "orta": 1, "yuksek": 2, "ultra": 3}


def sira_kontrol(kayitlar):
    """Aynı video + çözünürlük + ölçekleme içinde Düşük ≥ Orta ≥ Yüksek ≥ Ultra (±%5) olmalı."""
    gruplar = {}
    for k in kayitlar:
        gruplar.setdefault((k["video"], k["cozunurluk"], k["olcekleme"], k["fg"], k.get("dlss5", False)), []).append(k)
    for g in gruplar.values():
        g.sort(key=lambda k: SIRA[k["ayar"]])
        for a, b in zip(g, g[1:]):
            if a["ayar"] != b["ayar"] and b["fps"] > a["fps"] * 1.05:
                a["durum"] = b["durum"] = "kontrol"
                a.setdefault("not", "ayar sırası tutarsız")
                b.setdefault("not", "ayar sırası tutarsız")
        if len(g) >= 3 and max(k["fps"] for k in g) - min(k["fps"] for k in g) <= 1:
            for k in g:   # bütün ayarlarda aynı FPS: oyun FPS sınırına takılı
                k["sinirli"] = True


def tekillestir(kayitlar):
    """Aynı videoda aynı ayar birden fazla ölçüldüyse (ör. Ultra ve Ultra + MSAA) en yüksek FPS'li kalır;
    ek ağır seçenekler (MSAA vb.) hep FPS'i düşürdüğü için standart ayar en yüksek olandır."""
    en = {}
    for k in kayitlar:
        a = (k["video"], k["cozunurluk"], k["ayar"], k["olcekleme"], k.get("olcekleyici"), k["fg"], k["rt"],
             k.get("dlss5", False))
        if a not in en or k["fps"] > en[a]["fps"]:
            en[a] = k
    return sorted(en.values(), key=lambda k: (k["video"], k["bas"]))


# ------------------------------------------------------------------ ana akış
def calistir(adet=3):
    yt_anahtar, gem_anahtar = os.environ.get("YT_API_KEY"), os.environ.get("GEMINI_API_KEY")
    if not yt_anahtar or not gem_anahtar:
        sys.exit("YT_API_KEY ve GEMINI_API_KEY gerekli (GitHub Secrets).")
    yt, gem = YouTube(yt_anahtar), Gemini(gem_anahtar)
    esl = Eslestirici(_oku(os.path.join(KOK, "yayin", "oyunlar.json"), []),
                      _oku(os.path.join(KOK, "yayin", "parcalar.json"), {"gpu": [], "cpu": []}))
    olcumler, islenen = _oku(OLCUMLER, []), set(_oku(ISLENEN, []))
    bugun = datetime.date.today().isoformat()
    butce = _oku(BUTCE, {})
    if butce.get("tarih") != bugun:
        butce = {"tarih": bugun, "saniye": 0}

    rapor = [f"# YouTube FPS okuma — {bugun}", f"Gemini modeli: `{gem.model}` (yedek: `{gem.yedek}`)", ""]
    yeni = []
    limit = False
    for kanal_id, kanal_ad in KANALLAR.items():
        if limit:
            break
        ids = [i for i in yt.son_videolar(kanal_id, 50) if i not in islenen]
        for v in yt.detaylar(ids):
            if len([1 for r in rapor if r.startswith("## ")]) >= adet:
                break
            vid, sn = v["id"], v["snippet"]
            sure = sure_saniye(v["contentDetails"]["duration"])
            gpu, oyun_id = esl.gpu_basliktan(sn["title"]), esl.oyun_basliktan(sn["title"])
            cpu_ham, ram = sistem_bilgisi(sn.get("description"))
            cpu = esl.cpu_bul(cpu_ham) or (esl.cpu_bul(KANAL_ISLEMCI[kanal_id]) if kanal_id in KANAL_ISLEMCI else None)
            tum_bolumler = bolumleri_ayir(sn.get("description"), sure)
            bolumler = [b for b in tum_bolumler if kalibrasyona_yarar(b)][:6]
            if tum_bolumler and not bolumler:
                islenen.add(vid)   # bölümleri var ama hiçbiri 1080p / DLSS'siz değil: hak harcamaya değmez
                rapor.append(f"- atlandı: [{sn['title'][:80]}](https://youtu.be/{vid}) — 1080p DLSS'siz bölüm yok")
                continue
            baslik = f"## [{sn['title']}](https://youtu.be/{vid})"
            sorun = []
            if not gpu:
                sorun.append("ekran kartı bulunamadı")
            if not oyun_id:
                sorun.append("oyun listede yok ya da bulunamadı")
            if sorun:   # kalıcı işaretlenmez: eşleştirme ileride iyileşirse tekrar denenir (sadece 1 kota birimi)
                rapor += [f"- atlandı: [{sn['title'][:80]}](https://youtu.be/{vid}) — {'; '.join(sorun)}"]
                continue
            tahmini = min(sure, len(bolumler) * BOLUM_EN_FAZLA) if bolumler else sure
            if butce["saniye"] + tahmini > GUNLUK_VIDEO_SANIYE:
                rapor.append("- Günlük ücretsiz Gemini video süresi doldu, kalanlar yarın.")
                break
            rapor += ["", baslik, f"Kart: **{gpu}** · İşlemci: {cpu or cpu_ham or '?'} · RAM: {ram or '?'} GB"
                      + ("" if bolumler else " · _bölümleri Gemini videodan buldu_"),
                      "", "| Bölüm | FPS | 1% low | Okuma | Durum |", "|---|---|---|---|---|"]
            print(f">> {sum(r.startswith('## ') for r in rapor)}/{adet} okunuyor: {sn['title'][:70]} "
                  f"({sure // 60} dk)", flush=True)
            gem.sure, once = sure, gem.gonderilen
            try:
                cevap = gem.oku(vid, bolumler) if bolumler else gem.bul_ve_oku(vid)
                if not bolumler:
                    bolumler = [b if (b and kalibrasyona_yarar(b)) else None
                                for b in gem.bolumler_cevaptan(cevap, sure)]
            except LimitDoldu as e:
                butce["saniye"] += gem.gonderilen - once
                rapor.append("| — | Gemini ücretsiz sınırı doldu; kalan videolar sonraki çalıştırmada | | | |")
                rapor.append("")
                rapor.append(f"**Google'ın mesajı:** `{e}`")
                limit = True
                break
            except Exception as e:  # noqa: BLE001
                butce["saniye"] += gem.gonderilen - once
                rapor.append(f"| — | Gemini hatası: {e} | | | |")
                continue
            butce["saniye"] += gem.gonderilen - once
            if not cevap.get("bolumler"):
                rapor.append("| — | hiçbir bölüm okunamadı (tekrar denenecek) | | | |")
                continue
            islenen.add(vid)
            cok_gpu = bool(cevap.get("birden_fazla_gpu"))
            for b_cevap in cevap.get("bolumler", []):
                try:
                    b = bolumler[int(b_cevap["bolum"])]
                except (KeyError, ValueError, IndexError, TypeError):
                    continue
                if not b:
                    continue
                d = degerlendir(b_cevap.get("okumalar") or [])
                if not d:
                    rapor.append(f"| {b['ad_ham']} | okunamadı | | | |")
                    continue
                kayit = {"video": vid, "kanal": kanal_id, "bas": b["bas"], "oyun_id": oyun_id, "gpu": gpu,
                         "cpu": cpu, "ram": ram, "cozunurluk": b["cozunurluk"], "ayar": b["ayar"],
                         "olcekleme": b["olcekleme"], "olcekleyici": b["olcekleyici"], "fg": b["fg"], "rt": b["rt"],
                         "dlss5": b.get("dlss5", False),
                         **d, "tarih": bugun, "model": gem.model}
                if cok_gpu:
                    kayit["durum"], kayit["not"] = "kontrol", "ekranda birden fazla kart"
                yeni.append(kayit)
            sira_kontrol([k for k in yeni if k["video"] == vid])
            for k in [k for k in yeni if k["video"] == vid]:
                ad = next((b["ad_ham"] for b in bolumler if b and b["bas"] == k["bas"]), "?")
                rapor.append(f"| {ad} | {k['fps']} | {k['low1'] or '—'} | {k['okuma']} | "
                             f"{k['durum']}{' (' + k['not'] + ')' if k.get('not') else ''} |")

    eski = {(k["video"], k["bas"]) for k in yeni}
    olcumler = tekillestir([k for k in olcumler if (k["video"], k["bas"]) not in eski] + yeni)
    _yaz(OLCUMLER, olcumler)
    _yaz(ISLENEN, sorted(islenen))
    _yaz(BUTCE, butce)
    rapor += ["", f"Yeni ölçüm: **{len(yeni)}** (otomatik onay: {sum(k['durum'] == 'otomatik' for k in yeni)}, "
                  f"kontrol: {sum(k['durum'] == 'kontrol' for k in yeni)}) · Toplam: {len(olcumler)} · "
                  f"YouTube kota: {yt.birim} birim · Bugün Gemini'ye giden video: {butce['saniye'] // 60} dk"]
    metin = "\n".join(rapor)
    print(metin)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(metin + "\n")


if __name__ == "__main__":
    calistir(int(sys.argv[1]) if len(sys.argv) > 1 else 3)
