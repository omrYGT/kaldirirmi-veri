"""
Kaldırır Mı? — statik web sitesi üreticisi (SEO)
------------------------------------------------
yayin/oyunlar.json + yayin/parcalar.json'dan, uygulamadaki FPS motorunun birebir kopyasıyla (site/fps_motoru.py)
Türkçe ve İngilizce sayfalar üretir:
  /                      ana sayfa (arama, popüler oyunlar, ekran kartları)
  /oyun/<ad>/            oyun sayfası: popüler kartlarda Düşük/Orta/Yüksek/Ultra FPS tablosu, gereksinimler
  /ekran-karti/<ad>/     kart sayfası: kaç oyunu rahat oynatır, popüler oyunlarda FPS
  /en/...                aynıları İngilizce (/en/game/<ad>/, /en/gpu/<ad>/)
  sitemap.xml, robots.txt, ara.json (arama listesi), 404.html
Adresler ™ ® © işaretsiz üretilir. İşaretli addan üretilmiş eski adreslere (data/site_eski_adresler.json) yeni
adrese yönlendiren küçük sayfa konur (meta refresh + canonical); site haritasında yalnız yeni adresler olur.
Site haritasındaki lastmod: sayfanın içeriği (alt bilgideki tarih hariç) değişmediyse önceki tarih korunur. Önceki
tarihler ve içerik özetleri yayındaki sitenin sayfa_durum.json dosyasından okunur (site her seferinde sıfırdan
üretildiği ve site işi depoya yazamadığı için); okunamazsa bütün sayfalar bugünün tarihini alır.
Ayarlar: data/site.json. Kullanım: python site/uret.py [çıktı_klasörü]   (varsayılan: _site)
Hiçbir dış kaynak (yazı tipi, analiz, reklam) yüklenmez.
"""
import datetime
import hashlib
import html
import json
import os
import re
import shutil
import sys
import unicodedata
import urllib.request
from urllib.parse import urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fps_motoru as F  # noqa: E402

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "motor"))
import gorunen_ad  # noqa: E402

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POPULER_OYUN = 150      # kart sayfalarında listelenen oyun sayısı
ANA_SAYFA_OYUN = 36

# ------------------------------------------------------------------ metinler
M = {
    "tr": {
        "ad": "Kaldırır Mı?", "html_dil": "tr", "oyun_yol": "oyun", "kart_yol": "ekran-karti", "kok": "",
        "slogan": "Bilgisayarın hangi oyunu kaç FPS ile çalıştırır?",
        "ana_baslik": "Kaldırır Mı? — Bilgisayarım bu oyunu kaldırır mı? FPS hesaplama",
        "ana_aciklama": "{n} PC oyununda ekran kartına, işlemcine ve RAM'ine göre Düşük, Orta, Yüksek ve Ultra ayarda kaç FPS alacağını öğren. Ücretsiz, reklamsız.",
        "ara": "Oyun ara… (ör. GTA V, Cyberpunk, CS2)", "populer_oyunlar": "Popüler oyunlar", "kartlar": "Ekran kartları",
        "oyun_baslik": "{ad} Kaç FPS Verir? Ekran Kartına Göre FPS ve Sistem Gereksinimleri",
        "oyun_h1": "{ad} kaç FPS verir?",
        "oyun_aciklama": "{ad}: {n} ekran kartında 1080p Düşük, Orta, Yüksek ve Ultra ayarda tahmini FPS. Örneğin {kart} ile Yüksek ayarda ~{fps} FPS. Sistem gereksinimleri ve SSD/VRAM bilgisi.",
        "oyun_giris": "Aşağıdaki tabloda {ad} oyununun popüler ekran kartlarında 1080p çözünürlükte hangi grafik ayarında kaç FPS vereceği tahmin ediliyor. Örneğin <b>{kart}</b> ile Yüksek ayarda yaklaşık <b>{fps} FPS</b>.",
        "varsayim": "Her kart, altında yazan işlemci ve {ram} GB RAM ile hesaplandı. Kendi bilgisayarının tam sonucu için uygulamayı kullan.",
        "cpu_isaret": "= bu değerde FPS'i işlemci sınırlıyor; daha güçlü işlemciyle daha yüksek olabilir.",
        "kart": "Ekran kartı", "dusuk": "Düşük", "orta": "Orta", "yuksek": "Yüksek", "ultra": "Ultra", "q_yuksek": "1440p Yüksek",
        "gereksinim": "Sistem gereksinimleri", "minimum": "Minimum", "onerilen": "Önerilen",
        "islemci": "İşlemci", "ekran_karti": "Ekran kartı", "ram": "RAM", "depolama": "Depolama",
        "ssd_gerekli": "SSD gerekli", "ssd_onerilen": "SSD önerilir", "vram": "Ekran belleği (VRAM)",
        "fps_kilidi": "Oyun kilidi: {fps} FPS",
        "guven_dogru": "Doğrulanmış · {n} gerçek ölçüm", "guven_kismen": "Kısmen doğrulanmış · {n} gerçek ölçüm",
        "guven_tahmin": "Tahmini · sistem gereksinimlerinden",
        "guven_aciklama": "Tahminler sistem gereksinimlerinden hesaplanır; gerçek ölçümü olan oyunlarda kullanıcıların FPS bildirimleri, benchmark videoları ve geliştirici ölçümleriyle her gün düzeltilir.",
        "cta_baslik": "Kendi bilgisayarın için tam sonuç", "cta_metin": "Kendi ekran kartın, işlemcin, RAM'in ve laptop watt değerinle; DLSS/FSR, 1440p ve yükseltme simülasyonu dahil. Ücretsiz, reklamsız, hesap gerektirmez.",
        "play": "Google Play'den indir", "ms": "Microsoft Store'dan indir (Windows)",
        "play_yakinda": "Android · Google Play'de yakında",
        "benzer": "Benzer oyunlar", "diger_kartlar": "Diğer ekran kartları",
        "kart_baslik": "{kart} Hangi Oyunları Kaldırır? {n} Oyunda FPS",
        "kart_h1": "{kart} hangi oyunları kaldırır?",
        "kart_aciklama": "{kart} ile {n} PC oyununun {rahat} tanesi 1080p Yüksek ayarda rahat çalışır. Popüler oyunlarda Düşük–Ultra ayarda tahmini FPS.",
        "kart_ozet": "<b>{kart}</b> ({cpu}, {ram} GB RAM) ile {n} oyunun:",
        "rahat": "Rahat oynar", "ayar_dusurerek": "Ayar düşürerek", "kaldirmaz": "Kaldırmaz",
        "kart_tablo": "Popüler oyunlarda {kart} FPS", "oyun": "Oyun", "sonuc": "Sonuç",
        "seviye": {"ultra": "Ultra'da rahat", "yuksek": "Yüksek'te rahat", "orta": "Orta ayarda", "dusuk": "Düşük ayarda", "kaldirmaz": "Kaldırmaz"},
        "alt": "FPS değerleri tahminidir; gerçek sonuç sürücüye, oyun sahnesine ve ayarlara göre değişebilir. Veriler her gün güncellenir.",
        "pcgw": "FPS kilidi ve ölçekleme bilgilerinin bir kısmı <a href=\"https://www.pcgamingwiki.com\" rel=\"nofollow\">PCGamingWiki</a>'den alınmıştır (CC BY-NC-SA 3.0).",
        "gizlilik": "Gizlilik", "diger_dil": "English", "guncelleme": "Son güncelleme",
        "sonuc_yok": "Oyun bulunamadı", "bulunamadi": "Sayfa bulunamadı", "ana_sayfa": "Ana sayfa",
        "nasil": "Nasıl çalışır?", "nasil_metin": "Kaldırır Mı?, oyunların sistem gereksinimlerini ekran kartı ve işlemci puanlarıyla karşılaştırır. Gerçek kullanıcı ölçümleri ve benchmark videolarıyla her gün kendini düzeltir. Kendi bilgisayarın için uygulamayı indir.",
        "sss_soru": "{kart} ile {ad} kaç FPS verir?", "sss_cevap": "{kart} ile {ad} 1080p'de Düşük ayarda ~{d}, Yüksek ayarda ~{y}, Ultra ayarda ~{u} FPS verir (tahmini).",
    },
    "en": {
        "ad": "Will It Run?", "html_dil": "en", "oyun_yol": "game", "kart_yol": "gpu", "kok": "en/",
        "slogan": "How many FPS will your PC get in every game?",
        "ana_baslik": "Will It Run? — Can my PC run this game? FPS calculator",
        "ana_aciklama": "See how many FPS you'll get in {n} PC games at Low, Medium, High and Ultra settings for your graphics card, CPU and RAM. Free, no ads.",
        "ara": "Search games… (e.g. GTA V, Cyberpunk, CS2)", "populer_oyunlar": "Popular games", "kartlar": "Graphics cards",
        "oyun_baslik": "{ad} FPS by Graphics Card — Can I Run It? System Requirements",
        "oyun_h1": "How many FPS will {ad} get?",
        "oyun_aciklama": "{ad}: estimated FPS at 1080p Low, Medium, High and Ultra on {n} graphics cards. For example ~{fps} FPS on High with {kart}. System requirements, SSD and VRAM info.",
        "oyun_giris": "The table below estimates how many FPS {ad} runs at on popular graphics cards at 1080p for each graphics preset. For example, about <b>{fps} FPS</b> on High with <b>{kart}</b>.",
        "varsayim": "Each card is calculated with the processor shown under it and {ram} GB RAM. Use the app for an exact result on your own PC.",
        "cpu_isaret": "= the processor limits FPS here; a faster CPU may get more.",
        "kart": "Graphics card", "dusuk": "Low", "orta": "Medium", "yuksek": "High", "ultra": "Ultra", "q_yuksek": "1440p High",
        "gereksinim": "System requirements", "minimum": "Minimum", "onerilen": "Recommended",
        "islemci": "Processor", "ekran_karti": "Graphics", "ram": "Memory", "depolama": "Storage",
        "ssd_gerekli": "SSD required", "ssd_onerilen": "SSD recommended", "vram": "Video memory (VRAM)",
        "fps_kilidi": "Game cap: {fps} FPS",
        "guven_dogru": "Verified · {n} real measurements", "guven_kismen": "Partly verified · {n} real measurements",
        "guven_tahmin": "Estimated · from system requirements",
        "guven_aciklama": "Estimates are calculated from system requirements and, for games with real measurements, corrected daily using players' FPS reports, benchmark videos and developer measurements.",
        "cta_baslik": "Exact result for your own PC", "cta_metin": "With your own graphics card, CPU, RAM and laptop power limit; including DLSS/FSR, 1440p and upgrade simulation. Free, no ads, no account.",
        "play": "Get it on Google Play", "ms": "Get it from Microsoft Store (Windows)",
        "play_yakinda": "Android · Coming soon to Google Play",
        "benzer": "Similar games", "diger_kartlar": "Other graphics cards",
        "kart_baslik": "What Games Can {kart} Run? FPS in {n} Games",
        "kart_h1": "What games can {kart} run?",
        "kart_aciklama": "{kart} runs {rahat} of {n} PC games smoothly at 1080p High. Estimated FPS at Low to Ultra in popular games.",
        "kart_ozet": "With <b>{kart}</b> ({cpu}, {ram} GB RAM), out of {n} games:",
        "rahat": "Runs smoothly", "ayar_dusurerek": "With lower settings", "kaldirmaz": "Won't run",
        "kart_tablo": "{kart} FPS in popular games", "oyun": "Game", "sonuc": "Result",
        "seviye": {"ultra": "Smooth on Ultra", "yuksek": "Smooth on High", "orta": "On Medium", "dusuk": "On Low", "kaldirmaz": "Won't run"},
        "alt": "FPS values are estimates; real results vary with drivers, game scenes and settings. Data is updated daily.",
        "pcgw": "Some of the FPS cap and upscaling information comes from <a href=\"https://www.pcgamingwiki.com\" rel=\"nofollow\">PCGamingWiki</a> (CC BY-NC-SA 3.0).",
        "gizlilik": "Privacy", "diger_dil": "Türkçe", "guncelleme": "Last updated",
        "sonuc_yok": "No game found", "bulunamadi": "Page not found", "ana_sayfa": "Home",
        "nasil": "How does it work?", "nasil_metin": "Will It Run? compares each game's system requirements with graphics card and processor scores, and corrects itself daily using real player measurements and benchmark videos. Get the app for your own PC.",
        "sss_soru": "How many FPS does {ad} get with {kart}?", "sss_cevap": "With {kart}, {ad} gets ~{d} FPS on Low, ~{y} FPS on High and ~{u} FPS on Ultra at 1080p (estimated).",
    },
}
DILLER = ("tr", "en")

CSS = """
:root{color-scheme:dark;--bg:#09090A;--yuzey:#18181B;--secili:#27272A;--metin:#F4F4F5;--soluk:#A1A1AA;--silik:#71717A;
--yesil:#4ADE80;--amber:#FBBF24;--kirmizi:#F87171}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--metin);font:16px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
a{color:var(--metin)}a:hover{color:var(--yesil)}
.sar{max-width:960px;margin:0 auto;padding:0 18px}
header{border-bottom:1px solid var(--secili)}header .sar{display:flex;align-items:center;gap:12px;height:60px}
.logo{display:flex;align-items:center;gap:10px;text-decoration:none;font-weight:700;font-size:18px}
.logo img{border-radius:8px;box-shadow:0 0 0 1px var(--secili)}
header nav{margin-left:auto;font-size:14px}header nav a{color:var(--soluk);text-decoration:none}
h1{font-size:30px;line-height:1.2;margin:28px 0 8px;letter-spacing:-.02em}h2{font-size:20px;margin:32px 0 12px}
p{color:var(--soluk)}b{color:var(--metin)}
.rozet{display:inline-block;padding:4px 10px;border-radius:999px;font-size:13px;background:var(--yuzey);border:1px solid var(--secili)}
.rozet.y{color:var(--yesil)}.rozet.a{color:var(--amber)}.rozet.g{color:var(--soluk)}
.cipler{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}
.tablo{width:100%;border-collapse:collapse;font-size:15px;background:var(--yuzey);border-radius:12px;overflow:hidden}
.tablo th,.tablo td{padding:10px 12px;text-align:right;border-bottom:1px solid var(--secili);white-space:nowrap}
.tablo th:first-child,.tablo td:first-child{text-align:left;white-space:normal}
.tablo th{color:var(--silik);font-weight:600;font-size:13px;text-transform:uppercase;letter-spacing:.03em}
.tablo tr:last-child td{border-bottom:0}.kaydir{overflow-x:auto;border-radius:12px}
.f.y{color:var(--yesil)}.f.a{color:var(--amber)}.f.k{color:var(--kirmizi)}
.kutu{background:var(--yuzey);border:1px solid var(--secili);border-radius:16px;padding:18px 20px;margin:20px 0}
.kutu h2{margin-top:0}
.ikili{display:grid;grid-template-columns:1fr 1fr;gap:14px}@media(max-width:640px){.ikili{grid-template-columns:1fr}h1{font-size:24px}}
.ikili dl{margin:0}.ikili dt{color:var(--silik);font-size:13px;margin-top:8px}.ikili dd{margin:2px 0 0}
.dugmeler{display:flex;flex-wrap:wrap;gap:10px;margin-top:12px}
.dugme{display:inline-block;padding:12px 18px;border-radius:12px;background:var(--metin);color:var(--bg);text-decoration:none;font-weight:700}
.dugme.ikincil{background:var(--secili);color:var(--metin)}
.dugme.pasif{background:transparent;border:1px dashed var(--secili);color:var(--soluk);font-weight:600;cursor:default}.dugme:hover{color:var(--bg);opacity:.9}.dugme.ikincil:hover{color:var(--metin)}
.izgara{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:8px;padding:0;list-style:none}
.izgara a{display:block;padding:10px 12px;background:var(--yuzey);border-radius:10px;text-decoration:none;font-size:15px}
.izgara a:hover{background:var(--secili)}
.ara{width:100%;padding:14px 16px;border-radius:14px;border:1px solid var(--secili);background:var(--yuzey);color:var(--metin);font-size:17px;outline:none}
.ara:focus{border-color:var(--soluk)}#sonuclar{margin-top:8px}
.ozet{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.ozet div{background:var(--yuzey);border-radius:12px;padding:14px}
.ozet strong{display:block;font-size:28px}.ozet span{color:var(--soluk);font-size:14px}
footer{border-top:1px solid var(--secili);margin-top:48px;padding:24px 0;color:var(--silik);font-size:14px}footer a{color:var(--soluk)}
.kucuk{font-size:13px;color:var(--silik)}sup{font-size:9px;color:var(--silik);margin-left:2px}
"""

ARA_JS = """
(function(){var k=document.getElementById('ara'),s=document.getElementById('sonuclar'),veri=null;
function esc(t){return String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;')}
function norm(t){return t.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').replace(/[ıİ]/g,'i').replace(/[^a-z0-9]+/g,' ').trim()}
function yukle(cb){if(veri)return cb();fetch(k.dataset.kaynak).then(function(r){return r.json()}).then(function(j){veri=j.map(function(x){x.n=norm(x.a+' '+(x.t||''));return x});cb()})}
k.addEventListener('input',function(){var q=norm(k.value);if(q.length<2){s.innerHTML='';return}
yukle(function(){var b=veri.filter(function(x){return x.n.indexOf(q)>=0}).slice(0,12);
s.innerHTML=b.length?'<ul class="izgara">'+b.map(function(x){return '<li><a href="'+k.dataset.yol+encodeURIComponent(x.s)+'/">'+esc(x.a)+'</a></li>'}).join('')+'</ul>':'<p>'+esc(k.dataset.yok)+'</p>'})});})();
"""


def slug(ad):
    # ™ ® © NFKD'den önce atılır; yoksa "™" -> "tm" olur ("battlefieldtm-6")
    t = gorunen_ad.temizle(ad).replace("ı", "i").replace("İ", "I").replace("&", " and ")
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def e(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def renk(fps):
    return "y" if fps >= 55 else "a" if fps >= 30 else "k"


def olcumsuz_cok_yuksek(o, fps):
    kilit = o.get("fpsKilidi")
    if isinstance(kilit, (int, float)) and kilit > 0 and fps >= kilit:
        return False
    if o.get("k") is not None:
        return False
    if fps >= 200:
        return True
    if fps < 144:
        return False
    mn, rec = o.get("min") or {}, o.get("oner") or {}
    ref_gpu = mn.get("gpu") or rec.get("gpu")
    ref_cpu = rec.get("cpu") or mn.get("cpu")
    return ref_gpu is None or ref_gpu < 10 or ref_cpu is None


def fps_yazi(fps, o=None):
    if o is not None and olcumsuz_cok_yuksek(o, fps):
        return "144+"
    return "300+" if fps >= 300 else str(fps)


def hucre(fps, sinir, o=None):
    """FPS hücresi; işlemci sınırlıyorsa küçük işaret (açıklaması tablonun altında)"""
    kilitli = bool(o and o.get("fpsKilidi") and fps >= o["fpsKilidi"])
    isaret = '<sup title="CPU">◆</sup>' if sinir == "cpu" and not kilitli else ""
    return f'<td class="f {renk(fps)}">{fps_yazi(fps, o)}{isaret}</td>'


class Site:
    def __init__(self, cikti):
        self.cikti = cikti
        self.ayar = json.load(open(os.path.join(KOK, "data", "site.json"), encoding="utf-8"))
        self.url = self.ayar["site_url"].rstrip("/")
        self.taban = urlparse(self.url).path.rstrip("/")          # ör. /kaldirirmi-veri
        self.oyunlar = json.load(open(os.path.join(KOK, "yayin", "oyunlar.json"), encoding="utf-8"))
        p = json.load(open(os.path.join(KOK, "yayin", "parcalar.json"), encoding="utf-8"))
        self.gpu = {g["ad"]: g for g in p["gpu"]}
        self.cpu = {c["ad"]: c for c in p["cpu"]}
        self.oyunlar.sort(key=lambda o: (o.get("sira") if o.get("sira") is not None else 10 ** 9, o["ad"]))
        # benzersiz adresler
        gorulen = set()
        for o in self.oyunlar:
            s = slug(o["ad"]) or f"oyun-{o['id']}"   # Latin harfi olmayan adlar
            if s in gorulen:
                s = f"{s}-{o['id']}"
            gorulen.add(s)
            o["_slug"] = s
        self.kartlar = []
        for ad in self.ayar["kartlar"]:
            g = self.gpu.get(ad)
            if not g:
                print(f"uyarı: site.json'daki kart parça listesinde yok: {ad}")
                continue
            if ad in self.ayar.get("islemci_dahili", {}):
                cpu_ad = self.ayar["islemci_dahili"][ad]
            elif g.get("laptop"):
                cpu_ad = self.ayar["islemci_laptop"]
            elif self.ayar.get("islemci_ust") and g["puan"] >= self.ayar.get("ust_kart_puani", 10 ** 9):
                cpu_ad = self.ayar["islemci_ust"]
            else:
                cpu_ad = self.ayar["islemci_masaustu"]
            cpu = self.cpu[cpu_ad]
            self.kartlar.append({"ad": ad, "slug": slug(ad), "cpu": cpu_ad,
                                 "pc": F.pc_olustur(g, cpu, self.ayar["ram"], g.get("watt"))})
        self.bugun = datetime.date.today().isoformat()
        self.sayfalar = []   # (tr_yol, en_yol) site haritası için
        self.ozetler = {}    # yol -> içerik özeti (alt bilgideki tarih hariç); lastmod için
        self.yonlendirme = 0

    # ---------------------------------------------------------- eski adresler ve lastmod
    def eski_adresler(self):
        """data/site_eski_adresler.json: {"oyun": {"eski-adres": oyun_id}}"""
        yol = os.path.join(KOK, "data", "site_eski_adresler.json")
        try:
            veri = json.load(open(yol, encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return {s: i for s, i in (veri.get("oyun") or {}).items() if isinstance(s, str) and isinstance(i, int)}

    def yonlendirme_sayfasi(self, hedef):
        h = e(self.tam(hedef))
        return (f'<!DOCTYPE html>\n<html><head><meta charset="utf-8"><title>{h}</title>'
                f'<link rel="canonical" href="{h}">'
                f'<meta http-equiv="refresh" content="0; url={h}"></head>'
                f'<body><a href="{h}">{h}</a></body></html>')

    def yonlendirmeleri_yaz(self):
        """Eski (işaretli addan üretilmiş) oyun adreslerine yeni adrese giden sayfa. Döndürür: yazılan eski adres sayısı."""
        id_slug = {o["id"]: o["_slug"] for o in self.oyunlar}
        guncel = set(id_slug.values())
        sayi = 0
        for eski, oyun_id in sorted(self.eski_adresler().items()):
            yeni = id_slug.get(oyun_id)
            if not yeni or eski == yeni or eski in guncel:
                continue
            for dil in DILLER:
                m = M[dil]
                self.yaz(self.yol(dil, m["oyun_yol"], eski), self.yonlendirme_sayfasi(self.yol(dil, m["oyun_yol"], yeni)))
            sayi += 1
        self.yonlendirme = sayi
        return sayi

    def ozet(self, icerik):
        return hashlib.sha1(icerik.replace(self.bugun, "").encode("utf-8")).hexdigest()[:16]

    def onceki_durum(self, okuyucu=None):
        """Yayındaki sitenin sayfa_durum.json'u: {"yol": {"h": özet, "t": "2026-12-01"}}. Okunamazsa {}."""
        def oku():
            req = urllib.request.Request(f"{self.url}/sayfa_durum.json", headers={"User-Agent": "KaldirirMi-Site/1.0"})
            with urllib.request.urlopen(req, timeout=20) as r:
                return json.loads(r.read().decode("utf-8"))
        try:
            veri = (okuyucu or oku)()
        except Exception as hata:  # noqa: BLE001 - ilk yayında ya da site kapalıyken bütün sayfalar bugünü alır
            print(f"uyarı: önceki sayfa_durum.json okunamadı ({hata}); lastmod bugün")
            return {}
        return veri if isinstance(veri, dict) else {}

    def lastmod_hesapla(self, onceki):
        """{yol: lastmod}; içerik özeti öncekiyle aynıysa önceki tarih, değilse bugün."""
        sonuc = {}
        for yol, h in self.ozetler.items():
            k = onceki.get(yol)
            ayni = isinstance(k, dict) and k.get("h") == h and isinstance(k.get("t"), str) \
                and re.fullmatch(r"\d{4}-\d{2}-\d{2}", k["t"]) and k["t"] <= self.bugun
            sonuc[yol] = k["t"] if ayni else self.bugun
        return sonuc

    # ---------------------------------------------------------- yardımcılar
    def yol(self, dil, *parcalar):
        """Site içi mutlak yol: /kaldirirmi-veri/en/game/x/"""
        ic = M[dil]["kok"] + "/".join(parcalar)
        return f"{self.taban}/{ic}" + ("/" if parcalar else "")

    def tam(self, yol):
        return urlparse(self.url)._replace(path=yol).geturl()

    def yaz(self, yol, icerik):
        dosya = os.path.join(self.cikti, yol[len(self.taban):].strip("/"), "index.html") \
            if not yol.endswith(".html") else os.path.join(self.cikti, yol[len(self.taban):].strip("/"))
        os.makedirs(os.path.dirname(dosya), exist_ok=True)
        with open(dosya, "w", encoding="utf-8") as f:
            f.write(icerik)
        self.ozetler[yol] = self.ozet(icerik)

    def magaza(self, dil):
        m = M[dil]
        d = []
        if self.ayar.get("ms_store"):
            d.append(f'<a class="dugme" href="{e(self.ayar["ms_store"])}" rel="nofollow">{m["ms"]}</a>')
        if self.ayar.get("play_yakinda"):
            d.append(f'<span class="dugme pasif">{m["play_yakinda"]}</span>')
        elif self.ayar.get("play"):
            d.append(f'<a class="dugme ikincil" href="{e(self.ayar["play"])}" rel="nofollow">{m["play"]}</a>')
        if not d:
            return ""
        return (f'<div class="kutu"><h2>{m["cta_baslik"]}</h2><p>{m["cta_metin"]}</p>'
                f'<div class="dugmeler">{"".join(d)}</div></div>')

    def sayfa(self, dil, yol, diger_yol, baslik, aciklama, govde, json_ld=None):
        m = M[dil]
        diger = "en" if dil == "tr" else "tr"
        tr_yol, en_yol = (yol, diger_yol) if dil == "tr" else (diger_yol, yol)
        ld_json = json.dumps(json_ld, ensure_ascii=False).replace("<", "\\u003c") if json_ld else ""
        ld = f'<script type="application/ld+json">{ld_json}</script>' if json_ld else ""
        return f"""<!DOCTYPE html>
<html lang="{m['html_dil']}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(baslik)}</title>
<meta name="description" content="{e(aciklama)}">
<link rel="canonical" href="{self.tam(yol)}">
<link rel="alternate" hreflang="tr" href="{self.tam(tr_yol)}">
<link rel="alternate" hreflang="en" href="{self.tam(en_yol)}">
<link rel="alternate" hreflang="x-default" href="{self.tam(en_yol)}">
<meta property="og:title" content="{e(baslik)}">
<meta property="og:description" content="{e(aciklama)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{self.tam(yol)}">
<meta name="theme-color" content="#09090A">
<meta name="color-scheme" content="dark">
<link rel="icon" href="{self.taban}/ikon.svg" type="image/svg+xml">
<link rel="icon" href="{self.taban}/ikon-32.png" sizes="32x32">
<link rel="apple-touch-icon" href="{self.taban}/ikon-180.png">
<meta property="og:image" content="{self.url}/ikon-512.png">
<link rel="stylesheet" href="{self.taban}/stil.css">
{ld}
</head>
<body>
<header><div class="sar"><a class="logo" href="{self.yol(dil)}"><img src="{self.taban}/ikon.svg" width="32" height="32" alt="">{m['ad']}</a>
<nav><a href="{diger_yol}" hreflang="{diger}">{m['diger_dil']}</a></nav></div></header>
<main class="sar">
{govde}
</main>
<footer><div class="sar">{m['alt']}<br>{m['pcgw']}<br>{m['guncelleme']}: {self.bugun} · <a href="{e(self.ayar['gizlilik'])}" rel="nofollow">{m['gizlilik']}</a></div></footer>
</body>
</html>"""

    # ---------------------------------------------------------- oyun sayfası
    def oyun_sayfasi(self, o, dil, benzerler):
        m = M[dil]
        satirlar, ornek = [], None
        for k in self.kartlar:
            t = {a: F.tahmin(o, k["pc"], a) for a in F.AYAR_SIRA}
            f = {a: t[a][0] for a in t}
            q = F.tahmin(o, k["pc"], "yuksek", 1440)
            if ornek is None and k["ad"] in ("RTX 3060 12GB", "RTX 4060"):
                ornek = (k["ad"], f)
            hucreler = "".join(hucre(*t[a], o) for a in F.AYAR_SIRA)
            satirlar.append(f'<tr><td><a href="{self.yol(dil, m["kart_yol"], k["slug"])}">{e(k["ad"])}</a>'
                            f'<br><span class="kucuk">{e(k["cpu"])}</span></td>{hucreler}{hucre(*q, o)}</tr>')
        if ornek is None:
            k = self.kartlar[len(self.kartlar) // 2]
            ornek = (k["ad"], {a: F.tahmin(o, k["pc"], a)[0] for a in F.AYAR_SIRA})
        ad = o["ad"]
        n = len(self.kartlar)
        # güven rozeti
        gv = (o.get("guven") or {}).get("olcum", 0)
        rozet = (f'<span class="rozet y">{m["guven_dogru"].format(n=gv)}</span>' if gv >= 5 else
                 f'<span class="rozet a">{m["guven_kismen"].format(n=gv)}</span>' if gv >= 1 else
                 f'<span class="rozet g">{m["guven_tahmin"]}</span>')
        cipler = [rozet]
        dep = o.get("depolama") or {}
        if dep.get("ssd") == "gerekli":
            cipler.append(f'<span class="rozet a">{m["ssd_gerekli"]}</span>')
        elif dep.get("ssd") == "onerilen":
            cipler.append(f'<span class="rozet g">{m["ssd_onerilen"]}</span>')
        if o.get("fpsKilidi"):
            cipler.append(f'<span class="rozet g">{m["fps_kilidi"].format(fps=o["fpsKilidi"])}</span>')
        # gereksinimler
        def blok(baslik, yazi, ger):
            if not yazi and not ger:
                return ""
            yazi, ger = yazi or {}, ger or {}
            satir = []
            for anahtar, etiket in (("islemci", m["islemci"]), ("ekran_karti", m["ekran_karti"]), ("ram", m["ram"])):
                if yazi.get(anahtar):
                    satir.append(f"<dt>{etiket}</dt><dd>{e(yazi[anahtar])}</dd>")
            if ger.get("vram"):
                satir.append(f"<dt>{m['vram']}</dt><dd>{e(ger['vram'])} GB</dd>")
            return f"<div><h3>{baslik}</h3><dl>{''.join(satir)}</dl></div>" if satir else ""
        ger = blok(m["minimum"], o.get("minYazi"), o.get("min")) + blok(m["onerilen"], o.get("onerYazi"), o.get("oner"))
        if dep.get("gb"):
            ger += f'<div><dl><dt>{m["depolama"]}</dt><dd>{e(dep["gb"])} GB</dd></dl></div>'
        diger = "en" if dil == "tr" else "tr"
        yol = self.yol(dil, m["oyun_yol"], o["_slug"])
        diger_yol = self.yol(diger, M[diger]["oyun_yol"], o["_slug"])
        govde = f"""
<h1>{e(m['oyun_h1'].format(ad=ad))}</h1>
<div class="cipler">{''.join(cipler)}</div>
<p>{m['oyun_giris'].format(ad=e(ad), kart=e(ornek[0]), fps=fps_yazi(ornek[1]['yuksek'], o))}</p>
<div class="kaydir"><table class="tablo"><thead><tr><th>{m['kart']}</th><th>{m['dusuk']}</th><th>{m['orta']}</th>
<th>{m['yuksek']}</th><th>{m['ultra']}</th><th>{m['q_yuksek']}</th></tr></thead><tbody>{''.join(satirlar)}</tbody></table></div>
<p class="kucuk">◆ {m['cpu_isaret']} {m['varsayim'].format(ram=self.ayar['ram'])} {m['guven_aciklama']}</p>
{self.magaza(dil)}
{f'<h2>{m["gereksinim"]}</h2><div class="kutu ikili">{ger}</div>' if ger else ''}
{self.oyun_izgarasi(dil, benzerler, m['benzer'])}
"""
        sss = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
            {"@type": "Question", "name": m["sss_soru"].format(kart=k_ad, ad=ad),
             "acceptedAnswer": {"@type": "Answer", "text": m["sss_cevap"].format(
                 kart=k_ad, ad=ad, d=fps_yazi(f["dusuk"], o), y=fps_yazi(f["yuksek"], o), u=fps_yazi(f["ultra"], o))}}
            for k_ad, f in [ornek]]}
        return yol, diger_yol, self.sayfa(
            dil, yol, diger_yol, m["oyun_baslik"].format(ad=ad) + f" | {m['ad']}",
            m["oyun_aciklama"].format(ad=ad, n=n, kart=ornek[0], fps=fps_yazi(ornek[1]["yuksek"], o)), govde, sss)

    def oyun_izgarasi(self, dil, oyunlar, baslik):
        if not oyunlar:
            return ""
        m = M[dil]
        li = "".join(f'<li><a href="{self.yol(dil, m["oyun_yol"], o["_slug"])}">{e(o["ad"])}</a></li>' for o in oyunlar)
        return f'<h2>{baslik}</h2><ul class="izgara">{li}</ul>'

    def kart_izgarasi(self, dil, haric=None):
        m = M[dil]
        li = "".join(f'<li><a href="{self.yol(dil, m["kart_yol"], k["slug"])}">{e(k["ad"])}</a></li>'
                     for k in self.kartlar if k["ad"] != haric)
        return f'<h2>{m["diger_kartlar"] if haric else m["kartlar"]}</h2><ul class="izgara">{li}</ul>'

    # ---------------------------------------------------------- kart sayfası
    def kart_sayfasi(self, k, dil):
        m = M[dil]
        say = {"rahat": 0, "ayar": 0, "yok": 0}
        for o in self.oyunlar:
            s = F.seviye(o, k["pc"])
            say["rahat" if s in ("ultra", "yuksek") else "yok" if s == "kaldirmaz" else "ayar"] += 1
        n = len(self.oyunlar)
        satirlar = []
        for o in self.oyunlar[:POPULER_OYUN]:
            s = F.seviye(o, k["pc"])
            hucreler = "".join(hucre(*F.tahmin(o, k["pc"], a), o) for a in F.AYAR_SIRA)
            satirlar.append(f'<tr><td><a href="{self.yol(dil, m["oyun_yol"], o["_slug"])}">{e(o["ad"])}</a></td>'
                            f'{hucreler}<td>{m["seviye"][s]}</td></tr>')
        diger = "en" if dil == "tr" else "tr"
        yol = self.yol(dil, m["kart_yol"], k["slug"])
        diger_yol = self.yol(diger, M[diger]["kart_yol"], k["slug"])
        govde = f"""
<h1>{e(m['kart_h1'].format(kart=k['ad']))}</h1>
<p>{m['kart_ozet'].format(kart=e(k['ad']), cpu=e(k['cpu']), ram=self.ayar['ram'], n=n)}</p>
<div class="ozet"><div><strong class="f y">{say['rahat']}</strong><span>{m['rahat']}</span></div>
<div><strong class="f a">{say['ayar']}</strong><span>{m['ayar_dusurerek']}</span></div>
<div><strong class="f k">{say['yok']}</strong><span>{m['kaldirmaz']}</span></div></div>
<h2>{e(m['kart_tablo'].format(kart=k['ad']))}</h2>
<div class="kaydir"><table class="tablo"><thead><tr><th>{m['oyun']}</th><th>{m['dusuk']}</th><th>{m['orta']}</th>
<th>{m['yuksek']}</th><th>{m['ultra']}</th><th>{m['sonuc']}</th></tr></thead><tbody>{''.join(satirlar)}</tbody></table></div>
<p class="kucuk">◆ {m['cpu_isaret']} {m['guven_aciklama']}</p>
{self.magaza(dil)}
{self.kart_izgarasi(dil, haric=k['ad'])}
"""
        return yol, diger_yol, self.sayfa(
            dil, yol, diger_yol, m["kart_baslik"].format(kart=k["ad"], n=n) + f" | {m['ad']}",
            m["kart_aciklama"].format(kart=k["ad"], n=n, rahat=say["rahat"]), govde)

    # ---------------------------------------------------------- ana sayfa
    def ana_sayfa(self, dil):
        m = M[dil]
        diger = "en" if dil == "tr" else "tr"
        yol, diger_yol = self.yol(dil), self.yol(diger)
        n = len(self.oyunlar)
        govde = f"""
<h1>{m['slogan']}</h1>
<p>{m['ana_aciklama'].format(n=f'{n:,}'.replace(',', '.' if dil == 'tr' else ','))}</p>
<input id="ara" class="ara" type="search" autocomplete="off" placeholder="{e(m['ara'])}"
 data-kaynak="{self.taban}/ara.json" data-yol="{self.yol(dil, m['oyun_yol'])}" data-yok="{e(m['sonuc_yok'])}">
<div id="sonuclar"></div>
{self.magaza(dil)}
{self.oyun_izgarasi(dil, self.oyunlar[:ANA_SAYFA_OYUN], m['populer_oyunlar'])}
{self.kart_izgarasi(dil)}
<h2>{m['nasil']}</h2><p>{m['nasil_metin']}</p>
<script>{ARA_JS}</script>
"""
        ld = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": m["ad"],
              "operatingSystem": "Android, Windows", "applicationCategory": "UtilitiesApplication",
              "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}
        return yol, diger_yol, self.sayfa(dil, yol, diger_yol, m["ana_baslik"], m["ana_aciklama"].format(n=n), govde, ld)

    # ---------------------------------------------------------- hepsi
    def uret(self, onceki_okuyucu=None):
        if os.path.exists(self.cikti):
            shutil.rmtree(self.cikti)
        os.makedirs(self.cikti)
        with open(os.path.join(self.cikti, "stil.css"), "w", encoding="utf-8") as f:
            f.write(CSS.strip())
        with open(os.path.join(self.cikti, ".nojekyll"), "w") as f:
            f.write("")
        burasi = os.path.dirname(os.path.abspath(__file__))
        for ad in ("ikon.svg", "ikon-32.png", "ikon-180.png", "ikon-512.png"):
            shutil.copy(os.path.join(burasi, ad), os.path.join(self.cikti, ad))
        # arama listesi (ad + takma adlar)
        with open(os.path.join(self.cikti, "ara.json"), "w", encoding="utf-8") as f:
            json.dump([{"a": o["ad"], "s": o["_slug"], **({"t": " ".join(o["takma"])} if o.get("takma") else {})}
                       for o in self.oyunlar], f, ensure_ascii=False, separators=(",", ":"))
        tur = {}
        for o in self.oyunlar:
            tur.setdefault(tuple(o.get("tur") or []), []).append(o)
        sayfa_sayisi = 0
        for dil in DILLER:
            yol, d_yol, icerik = self.ana_sayfa(dil)
            self.yaz(yol, icerik)
            if dil == "tr":
                self.sayfalar.append((yol, d_yol, "1.0"))
            for o in self.oyunlar:
                benzer = [x for x in tur[tuple(o.get("tur") or [])] if x is not o][:8]
                yol, d_yol, icerik = self.oyun_sayfasi(o, dil, benzer)
                self.yaz(yol, icerik)
                sayfa_sayisi += 1
                if dil == "tr":
                    self.sayfalar.append((yol, d_yol, "0.8"))
            for k in self.kartlar:
                yol, d_yol, icerik = self.kart_sayfasi(k, dil)
                self.yaz(yol, icerik)
                sayfa_sayisi += 1
                if dil == "tr":
                    self.sayfalar.append((yol, d_yol, "0.7"))
        # 404
        m = M["en"]
        self.yaz(f"{self.taban}/404.html", self.sayfa(
            "en", self.yol("en"), self.yol("tr"), m["bulunamadi"], m["bulunamadi"],
            f'<h1>{m["bulunamadi"]} · {M["tr"]["bulunamadi"]}</h1><p><a href="{self.yol("tr")}">Kaldırır Mı?</a> · '
            f'<a href="{self.yol("en")}">Will It Run?</a></p>'))
        self.yonlendirmeleri_yaz()
        self.site_haritasi(self.lastmod_hesapla(self.onceki_durum(onceki_okuyucu)))
        with open(os.path.join(self.cikti, "robots.txt"), "w", encoding="utf-8") as f:
            f.write(f"User-agent: *\nAllow: /\nSitemap: {self.url}/sitemap.xml\n")
        print(f"Site üretildi: {sayfa_sayisi + 2} sayfa ({len(self.oyunlar)} oyun x 2 dil, "
              f"{len(self.kartlar)} kart x 2 dil), eski adres yönlendirmesi: {self.yonlendirme} -> {self.cikti}")
        return sayfa_sayisi + 2

    def site_haritasi(self, lastmod=None):
        lastmod = lastmod or {}
        satirlar = ['<?xml version="1.0" encoding="UTF-8"?>',
                    '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
                    'xmlns:xhtml="http://www.w3.org/1999/xhtml">']
        for tr_yol, en_yol, oncelik in self.sayfalar:
            for yol in (tr_yol, en_yol):
                satirlar.append(
                    f"<url><loc>{e(self.tam(yol))}</loc><lastmod>{lastmod.get(yol, self.bugun)}</lastmod>"
                    f"<priority>{oncelik}</priority>"
                    f'<xhtml:link rel="alternate" hreflang="tr" href="{e(self.tam(tr_yol))}"/>'
                    f'<xhtml:link rel="alternate" hreflang="en" href="{e(self.tam(en_yol))}"/></url>')
        satirlar.append("</urlset>")
        with open(os.path.join(self.cikti, "sitemap.xml"), "w", encoding="utf-8") as f:
            f.write("\n".join(satirlar))
        # sonraki üretim için: haritadaki sayfaların içerik özeti ve lastmod'u
        durum = {yol: {"h": self.ozetler[yol], "t": lastmod.get(yol, self.bugun)}
                 for tr_yol, en_yol, _ in self.sayfalar for yol in (tr_yol, en_yol) if yol in self.ozetler}
        with open(os.path.join(self.cikti, "sayfa_durum.json"), "w", encoding="utf-8") as f:
            json.dump(durum, f, ensure_ascii=False, separators=(",", ":"), sort_keys=True)


if __name__ == "__main__":
    Site(sys.argv[1] if len(sys.argv) > 1 else os.path.join(KOK, "_site")).uret()
