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
Listeden çıkarılan oyunların adresleri (aynı dosyada "kaldirilan") ana sayfaya yönlendirilir (noindex).
Site haritasındaki lastmod: sayfanın içeriği (alt bilgideki tarih hariç) değişmediyse önceki tarih korunur. Önceki
tarihler ve içerik özetleri yayındaki sitenin sayfa_durum.json dosyasından okunur (site her seferinde sıfırdan
üretildiği ve site işi depoya yazamadığı için); okunamazsa bütün sayfalar bugünün tarihini alır.
Ayarlar: data/site.json. Kullanım: python site/uret.py [çıktı_klasörü]   (varsayılan: _site)
Hiçbir dış kaynak (yazı tipi, analiz, reklam) yüklenmez: Onest yazı tipi (OFL) site/statik/'ten siteyle birlikte sunulur.
Görünüm (2026-12): site/statik/ içindeki esnek-logo.js (her sayfa), canli-ornek.js ve pc-kur.js (ana sayfa) ve
pc-kur-cizim.svg (ana sayfadaki "parça parça kur" çizimi) site/tasarim/referans.html'deki tasarımdan alındı.
Ana sayfadaki bütün sayılar veriden ve fps_motoru'ndan hesaplanır; elle yazılmış sayı yoktur.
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
from surum_duyurusu import magazada  # noqa: E402

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
POPULER_OYUN = 150      # kart sayfalarında listelenen oyun sayısı
ANA_SAYFA_OYUN = 36
STATIK = os.path.join(os.path.dirname(os.path.abspath(__file__)), "statik")
STATIK_DOSYALAR = ("esnek-logo.js", "canli-ornek.js", "pc-kur.js", "ekran-yukselt.webp", "ekran-cs2.webp",
                   "paylasim-tr.jpg", "paylasim-en.jpg",
                   "onest-latin.woff2", "onest-latin-ext.woff2", "OFL-Onest.txt")
# Ana sayfa: hero'daki "Canlı örnek" kartı. Oyunlar Steam numarasıyla (adlar veride farklı yazılabilir:
# "ELDEN RING", "PUBG: BATTLEGROUNDS"); listede olmayan atlanır. Kartlar parcalar.json adıyla.
CANLI_OYUNLAR = (730, 1091500, 1245620, 1086940, 578080, 1172470)   # CS2, Cyberpunk 2077, Elden Ring, BG3, PUBG, Apex
CANLI_KARTLAR = ("GTX 1650", "RTX 3050 Laptop 4GB", "RTX 3060 12GB", "RTX 4060", "RX 6600")
CANLI_BAS = (1091500, "RTX 3050 Laptop 4GB")                         # açılışta seçili: Cyberpunk 2077 + RTX 3050 Laptop
POPULER_BAG = (3240220, 1091500, 730, -1)                            # hero'daki bağlantılar: GTA V, Cyberpunk, CS2, VALORANT
KUR_OYUN, KUR_KART, KUR_AYAR = 1091500, "RTX 3060 12GB", "yuksek"    # "parça parça kur": Cyberpunk 2077, RTX 3060 12GB
TABLO_KART = "RTX 3060 12GB"                                         # popüler oyunlar tablosu
ANA_TABLO_OYUN = 10
# Oyun türleri yayin/oyunlar.json'da Türkçe (motor/uygulama_verisi.py TR sözlüğü); İngilizce sayfa için geri çevrilir
TUR_EN = {"Aksiyon": "Action", "Macera": "Adventure", "Bağımsız": "Indie", "Simülasyon": "Simulation", "RPG": "RPG",
          "Strateji": "Strategy", "MMO": "MMO", "Gündelik": "Casual", "Yarış": "Racing", "Spor": "Sports", "Oyun": "Game"}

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
        # Güven rozeti: uygulamanın rozet metinleriyle aynı (lib/l10n/app_tr.arb rozet*; test_fps_motoru.py denetler).
        # (tekil, çoğul): {n} ölçüm sayısı
        "rozet": {"gereksinim": "Tahmini · sistem gereksinimlerinden", "sayisiz": "Gerçek ölçümle ayarlandı",
                  "youtube": ("{n} YouTube testiyle ayarlandı", "{n} YouTube testiyle ayarlandı"),
                  "gelistirici": "Geliştirici ölçümüyle ayarlandı",
                  "kullanici": ("{n} oyuncu bildirimiyle ayarlandı", "{n} oyuncu bildirimiyle ayarlandı"),
                  "karisik": ("{n} ölçümle ayarlandı", "{n} ölçümle ayarlandı")},
        # Tek ölçümlü oyun: ölçümsüzdeki gibi gri ve "Tahmini"; ölçüm bilgisi ve videosu görünür
        "tek_olcum": {"youtube": "Tahmini · 1 gerçek test", "kullanici": "Tahmini · 1 oyuncu bildirimi"},
        "tek_olcum_not": "Bu oyunda tek gerçek ölçüm var; tahminleri kaba değer olarak düşün.",
        "tek_olcum_test": "1 gerçek test: {sistem}, {coz}p {ayar} ayarda {fps} FPS",
        "videoyu_izle": "Videoyu izle",
        "guven_aciklama": "Tahminler oyunun sistem gereksinimlerinden hesaplanır; gerçek ölçümü olan oyunlarda (YouTube'daki benchmark videoları ve geliştirici ölçümleri) oyuna özel ayarlanır ve yeni ölçümler geldikçe güncellenir. Uygulamada kendi FPS'ini bildirirsen tahminler senin bilgisayarına göre ayarlanır.",
        "cta_baslik": "Kendi bilgisayarın için tam sonuç", "cta_metin": "Kendi ekran kartın, işlemcin, RAM'in ve laptop watt değerinle; DLSS/FSR, 1440p ve yükseltme simülasyonu dahil. Ücretsiz, reklamsız, hesap gerektirmez.",
        "play": "Google Play'den indir", "ms": "Microsoft Store'dan indir (Windows)",
        "play_yakinda": "Android · Google Play'de yakında",
        "benzer": "Benzer oyunlar", "diger_kartlar": "Diğer ekran kartları",
        "kart_baslik": "{kart} Hangi Oyunları Kaldırır? {n} Oyunda FPS",
        "kart_h1": "{kart} hangi oyunları kaldırır?",
        "kart_aciklama": "{kart} ile {n} PC oyununun {rahat} tanesi 1080p Yüksek ayarda rahat çalışır. Popüler oyunlarda Düşük–Ultra ayarda tahmini FPS.",
        "kart_ozet": "<b>{kart}</b> ({cpu}, {ram} GB RAM) ile {n} oyunun:",
        "rahat": "Rahat oynar", "ayar_dusurerek": "Ayar düşürerek", "kaldirmaz": "Kaldırmaz",
        # F.acilmaz: FPS'in yerine (uygulamadaki l10n.acilmaz ile aynı söz) ve tablonun altındaki açıklaması
        "acilmaz": "Açılmaz",
        "acilmaz_not": "Açılmaz: oyun bu ekran kartını ya da işlemciyi desteklemiyor, resmî olarak açılmıyor. Ayar düşürmek işe yaramaz.",
        # Oyun listedeki hiçbir kartta açılmıyorsa: örnek kartlı "oyun_giris" ve "oyun_aciklama" yerine
        "oyun_giris_acilmaz": "{ad} aşağıdaki ekran kartlarının hiçbirinde açılmıyor.",
        "oyun_aciklama_acilmaz": "{ad} listemizdeki ekran kartlarının hiçbirinde açılmıyor. Sistem gereksinimleri ve SSD/VRAM bilgisi.",
        "kart_tablo": "Popüler oyunlarda {kart} FPS", "oyun": "Oyun", "sonuc": "Sonuç",
        "seviye": {"ultra": "Ultra'da rahat", "yuksek": "Yüksek'te rahat", "orta": "Orta ayarda", "dusuk": "Düşük ayarda", "kaldirmaz": "Kaldırmaz"},
        "alt": "FPS değerleri tahminidir; gerçek sonuç sürücüye, oyun sahnesine ve ayarlara göre değişebilir. Veriler her gün güncellenir.",
        "pcgw": "FPS kilidi ve ölçekleme bilgilerinin bir kısmı <a href=\"https://www.pcgamingwiki.com\" rel=\"nofollow\">PCGamingWiki</a>'den alınmıştır (CC BY-NC-SA 3.0).",
        "gizlilik": "Gizlilik", "diger_dil": "English", "guncelleme": "Son güncelleme",
        "sonuc_yok": "Oyun bulunamadı", "bulunamadi": "Sayfa bulunamadı", "ana_sayfa": "Ana sayfa",
        "nasil": "Nasıl çalışır?", "nasil_metin": "Kaldırır Mı?, oyunların sistem gereksinimlerini ekran kartı ve işlemci puanlarıyla karşılaştırır. Gerçek ölçümü olan oyunlarda tahmin, benchmark videolarındaki ölçümlerle ayarlanır; veriler her gün güncellenir. Kendi bilgisayarın için uygulamayı indir.",
        "sss_soru": "{kart} ile {ad} kaç FPS verir?", "sss_cevap": "{kart} ile {ad} 1080p'de Düşük ayarda ~{d}, Yüksek ayarda ~{y}, Ultra ayarda ~{u} FPS verir (tahmini).",
        # yeni görünüm (header, footer, ana sayfa)
        "nav_oyunlar": "Oyunlar", "nav_kartlar": "Ekran kartları", "nav_nasil": "Nasıl hesaplanır",
        "nav_indir": "Uygulamayı indir", "dil_kisa": "EN",
        "ust_etiket": "Ücretsiz PC oyun performans tahmini", "ara_etiket": "Oyun ara", "populer": "Popüler:",
        "canli": "Canlı örnek", "canli_bas": "1080p · {ram} GB RAM", "cizgi": "Çizgi: 60 FPS",
        "canli_not": "Değerler sitenin FPS motorundan; uygulamayla aynı hesap. İşlemci:",
        "canli_metin": {"ile": "{kart} ile {oyun}: {hukum}", "ultra": "Ultra ayarda rahat oynar",
                        "yuksek": "Yüksek ayarda rahat oynar", "orta": "Orta ayarda oynanır",
                        "dusuk": "Düşük ayarda oynanır", "kaldirmaz": "Kaldırmaz"},
        "serit": ("oyun", "ekran kartı", "işlemci", "oyunda gerçek ölçüm"),
        "kur_ust": "Nasıl çalışır", "kur_h2": "Bilgisayarını parça parça kur, FPS'i biz söyleyelim.",
        "kur_adim": ("İşlemci", "Bellek", "Ekran kartı", "Güç kaynağı"),
        "kur_cizim": "Parça parça toplanan oyun bilgisayarı",
        "kur_metin": {"bekle": "Parçalar takılınca hesaplanır", "hesap": "Hesaplanıyor…",
                      "sonuc_y": "Kaldırır · Yüksek ayarda rahat oynar", "sonuc_a": "Kaldırır · Yüksek ayarda oynanır",
                      "sonuc_k": "Yüksek ayarda zorlanır",
                      "adim": ["Kasa ve anakart", "İşlemci takılıyor", "Bellek takılıyor", "Ekran kartı takılıyor",
                               "Güç kaynağı bağlanıyor", "Açıldı"]},
        "tur": "Tür", "tum_oyunlar": "Tüm {n} oyunda ara →",
        "renk_notu": ("55+ rahat", "30–54 oynanır", "30 altı"),
        "nasil_h2": "Tahminler nereden geliyor?",
        "nasil_ogeler": (("Gereksinimler ve puanlar", "Her oyunun resmî sistem gereksinimleri, {g} ekran kartı ve {c} işlemcinin performans puanlarıyla karşılaştırılır."),
                         ("Gerçek ölçümler", "{o} oyunda tahmin, benchmark videolarından ve geliştirici testlerinden alınan gerçek FPS ölçümleriyle ayarlanır."),
                         ("Her gün güncel", "Yeni oyunlar ve yeni ölçümler her gün otomatik olarak eklenir.")),
        "indir_h2": "Kendi bilgisayarın için tam sonuç.",
        "indir_p": "Site örnek sistemlerle hesaplar. Uygulama senin donanımınla hesaplar; hesap gerektirmez.",
        "indir_artilar": ("Windows'ta donanımını tek tıkla algılar", "Laptop'larda kartın watt değerini hesaba katar",
                          "DLSS, FSR ve 1440p tahminleri", "Yükseltince kaç FPS kazanacağını gösterir"),
        "ekran_genis": "Kaldırır Mı? Windows uygulamasında Yükselt ekranı: yeni ekran kartıyla oyunlarda kazanılacak FPS",
        "ekran_tel": "Kaldırır Mı? telefonda Counter-Strike 2 sayfası: ayarlara göre tahmini FPS",
        "paylasim": "paylasim-tr.jpg", "paylasim_alt": "Kaldırır Mı? — Oyunu almadan önce FPS'ini öğren",
        "alt_ucretsiz": "Ücretsiz, reklamsız", "alt_ipucu": "Yeşil noktayı çekip bırakmayı dene.",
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
        "rozet": {"gereksinim": "Estimated · from system requirements", "sayisiz": "Adjusted with real measurements",
                  "youtube": ("Adjusted with 1 YouTube test", "Adjusted with {n} YouTube tests"),
                  "gelistirici": "Adjusted with a developer measurement",
                  "kullanici": ("Adjusted with 1 player report", "Adjusted with {n} player reports"),
                  "karisik": ("Adjusted with 1 measurement", "Adjusted with {n} measurements")},
        "tek_olcum": {"youtube": "Estimated · 1 real test", "kullanici": "Estimated · 1 player report"},
        "tek_olcum_not": "This game has only one real measurement, so treat the estimates as rough values.",
        "tek_olcum_test": "1 real test: {sistem}, {fps} FPS at {coz}p {ayar}",
        "videoyu_izle": "Watch the video",
        "guven_aciklama": "Estimates are calculated from the game's system requirements; for games with real measurements (benchmark videos on YouTube and developer measurements) they are adjusted game by game and updated as new measurements come in. In the app, reporting your own FPS adjusts the estimates to your computer.",
        "cta_baslik": "Exact result for your own PC", "cta_metin": "With your own graphics card, CPU, RAM and laptop power limit; including DLSS/FSR, 1440p and upgrade simulation. Free, no ads, no account.",
        "play": "Get it on Google Play", "ms": "Get it from Microsoft Store (Windows)",
        "play_yakinda": "Android · Coming soon to Google Play",
        "benzer": "Similar games", "diger_kartlar": "Other graphics cards",
        "kart_baslik": "What Games Can {kart} Run? FPS in {n} Games",
        "kart_h1": "What games can {kart} run?",
        "kart_aciklama": "{kart} runs {rahat} of {n} PC games smoothly at 1080p High. Estimated FPS at Low to Ultra in popular games.",
        "kart_ozet": "With <b>{kart}</b> ({cpu}, {ram} GB RAM), out of {n} games:",
        "rahat": "Runs smoothly", "ayar_dusurerek": "With lower settings", "kaldirmaz": "Won't run",
        "acilmaz": "Won't launch",
        "acilmaz_not": "Won't launch: the game doesn't support this graphics card or processor and officially doesn't launch. Lowering the settings won't help.",
        "oyun_giris_acilmaz": "{ad} won't launch on any of the graphics cards below.",
        "oyun_aciklama_acilmaz": "{ad} won't launch on any of the graphics cards we list. System requirements, SSD and VRAM info.",
        "kart_tablo": "{kart} FPS in popular games", "oyun": "Game", "sonuc": "Result",
        "seviye": {"ultra": "Smooth on Ultra", "yuksek": "Smooth on High", "orta": "On Medium", "dusuk": "On Low", "kaldirmaz": "Won't run"},
        "alt": "FPS values are estimates; real results vary with drivers, game scenes and settings. Data is updated daily.",
        "pcgw": "Some of the FPS cap and upscaling information comes from <a href=\"https://www.pcgamingwiki.com\" rel=\"nofollow\">PCGamingWiki</a> (CC BY-NC-SA 3.0).",
        "gizlilik": "Privacy", "diger_dil": "Türkçe", "guncelleme": "Last updated",
        "sonuc_yok": "No game found", "bulunamadi": "Page not found", "ana_sayfa": "Home",
        "nasil": "How does it work?", "nasil_metin": "Will It Run? compares each game's system requirements with graphics card and processor scores. For games with real measurements, the estimate is adjusted with measurements from benchmark videos; the data is updated every day. Get the app for your own PC.",
        "sss_soru": "How many FPS does {ad} get with {kart}?", "sss_cevap": "With {kart}, {ad} gets ~{d} FPS on Low, ~{y} FPS on High and ~{u} FPS on Ultra at 1080p (estimated).",
        # new look (header, footer, home page)
        "nav_oyunlar": "Games", "nav_kartlar": "Graphics cards", "nav_nasil": "How it works",
        "nav_indir": "Get the app", "dil_kisa": "TR",
        "ust_etiket": "Free PC game performance estimates", "ara_etiket": "Search games", "populer": "Popular:",
        "canli": "Live example", "canli_bas": "1080p · {ram} GB RAM", "cizgi": "Line: 60 FPS",
        "canli_not": "Values come from the site's FPS engine, the same calculation as the app. Processor:",
        "canli_metin": {"ile": "{oyun} on {kart}: {hukum}", "ultra": "smooth on Ultra",
                        "yuksek": "smooth on High", "orta": "playable on Medium",
                        "dusuk": "playable on Low", "kaldirmaz": "won't run"},
        "serit": ("games", "graphics cards", "processors", "games with real measurements"),
        "kur_ust": "How it works", "kur_h2": "Build your PC piece by piece, we'll tell you the FPS.",
        "kur_adim": ("Processor", "Memory", "Graphics card", "Power supply"),
        "kur_cizim": "A gaming PC being assembled piece by piece",
        "kur_metin": {"bekle": "Calculated once the parts are in", "hesap": "Calculating…",
                      "sonuc_y": "It runs · smooth on High", "sonuc_a": "It runs · playable on High",
                      "sonuc_k": "Struggles on High",
                      "adim": ["Case and motherboard", "Installing the processor", "Installing the memory",
                               "Installing the graphics card", "Connecting the power supply", "Powered on"]},
        "tur": "Genre", "tum_oyunlar": "Search all {n} games →",
        "renk_notu": ("55+ smooth", "30–54 playable", "under 30"),
        "nasil_h2": "Where do the estimates come from?",
        "nasil_ogeler": (("Requirements and scores", "Each game's official system requirements are compared with performance scores for {g} graphics cards and {c} processors."),
                         ("Real measurements", "In {o} games, the estimate is adjusted with real FPS measurements from benchmark videos and developer tests."),
                         ("Updated every day", "New games and new measurements are added automatically every day.")),
        "indir_h2": "The exact result for your own PC.",
        "indir_p": "The site calculates with sample systems. The app calculates with your own hardware, no account needed.",
        "indir_artilar": ("Detects your hardware in one click on Windows", "Takes your laptop GPU's power limit into account",
                          "DLSS, FSR and 1440p estimates", "Shows how many FPS an upgrade would gain you"),
        "ekran_genis": "Will It Run? Windows app, Upgrade screen: FPS you would gain in games with a new graphics card",
        "ekran_tel": "Will It Run? on a phone, Counter-Strike 2 page: estimated FPS for each setting",
        "paylasim": "paylasim-en.jpg", "paylasim_alt": "Will It Run? — Know your FPS before you buy",
        "alt_ucretsiz": "Free, no ads", "alt_ipucu": "Try pulling the green dot and letting go.",
    },
}
DILLER = ("tr", "en")

CSS = """
@font-face{font-family:'Onest';font-style:normal;font-weight:400 700;font-display:swap;src:url(onest-latin-ext.woff2) format('woff2');
unicode-range:U+0100-02BA,U+02BD-02C5,U+02C7-02CC,U+02CE-02D7,U+02DD-02FF,U+0304,U+0308,U+0329,U+1D00-1DBF,U+1E00-1E9F,U+1EF2-1EFF,U+2020,U+20A0-20AB,U+20AD-20C4,U+2113,U+2C60-2C7F,U+A720-A7FF}
@font-face{font-family:'Onest';font-style:normal;font-weight:400 700;font-display:swap;src:url(onest-latin.woff2) format('woff2');
unicode-range:U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD}
:root{color-scheme:dark;--bg:#0A0A0A;--yuzey:#111113;--yuzey2:#0F0F11;--cizgi:#1A1A1C;--cizgi2:#222225;--secili:#2A2A2E;
--beyaz:#FFFFFF;--metin:#EDEDED;--soluk:#A1A1AA;--silik:#71717A;--sonuk:#52525B;--bos:#3F3F46;
--yesil:#4ADE80;--amber:#FBBF24;--kirmizi:#F87171}
*{box-sizing:border-box}html{-webkit-text-size-adjust:100%}
body{margin:0;background:var(--bg);color:var(--metin);font:16px/1.55 'Onest',system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;-webkit-font-smoothing:antialiased}
a{color:var(--metin)}a:hover{color:var(--beyaz)}
.gizli{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0);white-space:nowrap}
.bag{text-decoration:none;color:var(--soluk);transition:color .15s}.bag:hover{color:var(--beyaz)}
.btn{display:inline-block;text-decoration:none;font-weight:600;border-radius:10px;padding:13px 20px;transition:opacity .15s}.btn:hover{opacity:.88}
.btn-beyaz,.btn-beyaz:hover{background:var(--beyaz);color:var(--bg)}
/* ortak üst ve alt bölüm */
.ust{position:relative;border-bottom:1px solid var(--cizgi)}
.ust-ic{max-width:1200px;margin:0 auto;padding:16px 24px;display:flex;align-items:center;justify-content:space-between;gap:12px 16px;flex-wrap:wrap}
.marka{display:flex;align-items:center;gap:10px;color:var(--beyaz);text-decoration:none;font-weight:600;font-size:17px}.marka:hover{color:var(--beyaz)}
.ust-nav{display:flex;align-items:center;gap:28px;font-size:14px;flex-wrap:wrap}
.ust-nav .btn{padding:8px 14px;border-radius:8px}
.logo-esnek{overflow:visible;position:relative;z-index:5}.logo-esnek [data-k="tut"]{cursor:grab;touch-action:none}.logo-esnek [data-k="tut"]:active{cursor:grabbing}
.alt{border-top:1px solid var(--cizgi)}
.alt-ic{max-width:1200px;margin:0 auto;padding:28px 24px;display:flex;flex-wrap:wrap;align-items:flex-start;justify-content:space-between;gap:20px 48px;font-size:13px;color:var(--silik)}
.alt-marka{display:flex;align-items:center;gap:14px}
.alt-ipucu{color:var(--sonuk);font-size:12px}
.alt-metin{margin:0;flex:1 1 420px;max-width:640px;color:var(--silik);font-size:13px;line-height:1.6}.alt-metin a{color:var(--soluk)}
@media(max-width:640px){.ust-ic{padding:14px 20px}.ust-nav{gap:8px 18px;font-size:13px}.nav-nasil{display:none}}
/* oyun, kart ve 404 sayfaları (içerik yapısı eskisiyle aynı; yeni renk ve yazı tipi) */
.sar{max-width:960px;margin:0 auto;padding:0 24px 64px}
h1{font-size:32px;line-height:1.15;margin:32px 0 10px;letter-spacing:-.03em;font-weight:600;color:var(--beyaz)}
h2{font-size:22px;margin:36px 0 12px;font-weight:600;letter-spacing:-.02em;color:var(--beyaz)}
h3{font-weight:600;color:var(--beyaz)}
p{color:var(--soluk)}b{color:var(--beyaz);font-weight:600}
.rozet{display:inline-block;padding:4px 10px;border-radius:999px;font-size:13px;background:var(--yuzey);border:1px solid var(--secili)}
.rozet.y{color:var(--yesil)}.rozet.a{color:var(--amber)}.rozet.g{color:var(--soluk)}
.cipler{display:flex;flex-wrap:wrap;gap:8px;margin:12px 0}
.tablo{width:100%;border-collapse:collapse;font-size:15px;background:var(--yuzey2)}
.tablo th,.tablo td{padding:12px 14px;text-align:right;border-bottom:1px solid var(--cizgi);white-space:nowrap}
.tablo th:first-child,.tablo td:first-child{text-align:left;white-space:normal}
.tablo th{color:var(--silik);font-weight:500;font-size:13px}
.tablo td{font-variant-numeric:tabular-nums}
.tablo td[colspan]{text-align:left}
.tablo tr:last-child td{border-bottom:0}.tablo tbody tr:hover{background:#141416}
.kaydir{overflow-x:auto;border:1px solid #1F1F22;border-radius:14px}
.f.y{color:var(--yesil)}.f.a{color:var(--amber)}.f.k{color:var(--kirmizi)}
.kutu{background:var(--yuzey2);border:1px solid var(--cizgi2);border-radius:16px;padding:20px 22px;margin:24px 0}
.kutu h2{margin-top:0}
.ikili{display:grid;grid-template-columns:1fr 1fr;gap:14px}@media(max-width:640px){.ikili{grid-template-columns:1fr}h1{font-size:26px}}
.ikili h3{margin:0 0 4px;font-size:16px}
.ikili dl{margin:0}.ikili dt{color:var(--silik);font-size:13px;margin-top:8px}.ikili dd{margin:2px 0 0}
.dugmeler{display:flex;flex-wrap:wrap;gap:10px;margin-top:12px}
.dugme{display:inline-block;padding:13px 20px;border-radius:10px;background:var(--beyaz);color:var(--bg);text-decoration:none;font-weight:600;transition:opacity .15s}
.dugme:hover{color:var(--bg);opacity:.88}
.dugme.ikincil{background:transparent;border:1px solid var(--secili);color:var(--metin)}.dugme.ikincil:hover{color:var(--beyaz)}
.dugme.pasif{background:transparent;border:1px solid var(--secili);color:var(--soluk);font-weight:400;cursor:default}.dugme.pasif:hover{opacity:1}
.izgara{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:8px;padding:0;list-style:none}
.izgara a{display:block;padding:10px 12px;background:var(--yuzey);border:1px solid var(--cizgi2);border-radius:10px;text-decoration:none;font-size:15px;transition:border-color .15s,color .15s}
.izgara a:hover{border-color:var(--secili);color:var(--beyaz)}
.ozet{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}.ozet div{background:var(--yuzey2);border:1px solid var(--cizgi2);border-radius:14px;padding:16px}
.ozet strong{display:block;font-size:30px;font-weight:600;letter-spacing:-.03em}.ozet span{color:var(--soluk);font-size:14px}
.kucuk{font-size:13px;color:var(--silik)}sup{font-size:9px;color:var(--silik);margin-left:2px}
/* ana sayfa */
.ana h2,.ana h3,.ana p{margin:0}
.gir{animation:gir .7s cubic-bezier(.2,.8,.2,1) both}.g1{animation-delay:.05s}.g2{animation-delay:.1s}.g3{animation-delay:.15s}.g4{animation-delay:.2s}
@keyframes gir{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:none}}
.hero{max-width:1200px;margin:0 auto;padding:88px 24px 72px;display:flex;flex-wrap:wrap;align-items:center;gap:56px}
.hero-sol{flex:1 1 440px;min-width:0;display:flex;flex-direction:column;gap:24px}
.ust-baslik{font-size:14px;color:var(--soluk);letter-spacing:.01em}
.hero-h1{margin:0;font-size:clamp(40px,5vw,62px);line-height:1.04;letter-spacing:-.035em;font-weight:600;color:var(--beyaz)}
.hero-p{font-size:18px;line-height:1.6;color:var(--soluk);max-width:520px}
.hero-ara{display:flex;flex-direction:column;gap:12px;max-width:520px}
.ara-kutu{display:flex;align-items:center;gap:10px;height:52px;padding:0 16px;border:1px solid var(--secili);border-radius:10px;background:var(--yuzey);transition:border-color .15s}
.ara-kutu:focus-within{border-color:var(--soluk)}
.ara-girdi{flex:1;min-width:0;background:transparent;border:0;outline:0;color:var(--beyaz);font:inherit;font-size:16px}
.ara-girdi::-webkit-search-cancel-button{filter:invert(.6)}
.kisayol{font:inherit;font-size:12px;color:var(--silik);border:1px solid var(--secili);border-radius:5px;padding:2px 6px}
#sonuclar:empty{display:none}#sonuclar .izgara{margin:0}#sonuclar p{margin:0;font-size:14px}
.populer-bag{font-size:13px;color:var(--silik)}
.hero-sag{flex:1 1 500px;min-width:0;display:flex;flex-direction:column;gap:10px}
.canli{border:1px solid var(--cizgi2);border-radius:16px;background:var(--yuzey2);overflow:hidden}
.canli-bas{display:flex;justify-content:space-between;align-items:center;gap:12px;padding:14px 20px;border-bottom:1px solid #1C1C1F;font-size:12px;color:var(--silik)}
.canli-sekmeler{display:flex;gap:22px;padding:0 20px;border-bottom:1px solid #1C1C1F;overflow-x:auto}
.sekme{flex:none;background:none;border:0;border-bottom:2px solid transparent;color:var(--silik);padding:14px 0 12px;font:inherit;font-size:14px;cursor:pointer;white-space:nowrap;transition:color .2s,border-color .2s}.sekme:hover{color:var(--beyaz)}
.canli-kartlar{padding:18px 20px 6px;display:flex;flex-wrap:wrap;gap:6px}
.seg{background:transparent;color:var(--soluk);border:1px solid var(--secili);border-radius:8px;padding:8px 12px;font:inherit;font-size:13px;cursor:pointer;transition:background-color .2s,color .2s}.seg:hover{color:var(--beyaz)}
.canli-satirlar{padding:14px 20px 20px;display:flex;flex-direction:column;gap:16px}
.canli-satir{display:grid;grid-template-columns:64px minmax(0,1fr) 64px;align-items:center;gap:14px}
.ayar-ad{font-size:14px;color:var(--soluk)}
.cubuk{position:relative;height:10px;border-radius:5px;background:#1A1A1D}
.dolgu{height:100%;border-radius:5px;width:0;background-color:var(--bos);transition:width .7s cubic-bezier(.2,.8,.2,1),background-color .4s}
.cizgi60{position:absolute;left:25%;top:-5px;bottom:-5px;width:1px;background:var(--bos)}
.canli-satir .sayi{text-align:right;font-size:18px;font-weight:600;font-variant-numeric:tabular-nums;color:var(--beyaz)}
.canli-alt{display:flex;align-items:center;gap:10px;padding:14px 20px;border-top:1px solid #1C1C1F;font-size:14px}
.hukum-nokta{flex:none;width:8px;height:8px;border-radius:50%;background:var(--bos)}
.cizgi-not{margin-left:auto;color:var(--silik);font-size:12px;white-space:nowrap}
.canli-not{font-size:12px;color:var(--silik)}
.serit{border-top:1px solid var(--cizgi);border-bottom:1px solid var(--cizgi)}
.serit-ic{max-width:1200px;margin:0 auto;display:grid;grid-template-columns:repeat(4,1fr)}
.serit-oge{padding:32px 24px;display:flex;flex-direction:column;gap:6px;border-left:1px solid var(--cizgi)}.serit-oge:first-child{border-left:0}
.serit-oge strong{font-size:40px;line-height:1.15;font-weight:600;letter-spacing:-.03em;color:var(--beyaz);font-variant-numeric:tabular-nums}
.serit-oge span{color:var(--soluk);font-size:14px}
@media(max-width:860px){.serit-ic{grid-template-columns:1fr 1fr}.serit-oge:nth-child(3){border-left:0}.serit-oge:nth-child(n+3){border-top:1px solid var(--cizgi)}}
@media(max-width:480px){.serit-oge{padding:22px 20px}.serit-oge strong{font-size:30px}}
.kur{position:relative}
.kur-ic{display:flex;align-items:center}
.pc-kutu{max-width:1200px;width:100%;margin:0 auto;padding:72px 24px;display:flex;flex-wrap:wrap;align-items:center;gap:56px}
.pc-metin{flex:1 1 340px;min-width:0;display:flex;flex-direction:column;gap:22px}
.bolum-ust{font-size:14px;color:var(--soluk)}
.bolum-h2{font-size:34px;line-height:1.1;font-weight:600;letter-spacing:-.03em;color:var(--beyaz)}
.pc-adim{margin:4px 0 0;padding:0;list-style:none;display:flex;flex-direction:column;gap:16px}
.pc-adim li{display:flex;align-items:center;gap:14px;color:var(--sonuk);transition:color .3s}
.isaret-n{flex:none;width:26px;height:26px;border-radius:50%;border:1.5px solid var(--secili);display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:600;transition:background-color .3s,border-color .3s,color .3s}
.adim-yazi{display:flex;flex-direction:column;gap:2px}.adim-ad{font-size:16px;font-weight:600}.model{font-size:13px;color:var(--silik)}
.kur-sonuc{margin-top:6px;border:1px solid var(--cizgi2);border-radius:14px;padding:18px 20px;background:#0E0E10;display:flex;flex-direction:column;gap:10px;max-width:420px}
.kur-sistem{font-size:13px;color:var(--silik)}
.kur-deger{display:flex;align-items:baseline;gap:8px}.kur-deger span{font-size:15px;color:var(--silik)}
.kur-fps{font-size:48px;line-height:1;font-weight:600;letter-spacing:-.04em;color:var(--bos);font-variant-numeric:tabular-nums}
.kur-cubuk{height:5px;border-radius:3px;background:#1A1A1D;overflow:hidden}
.kur-bar{height:100%;width:0;background:var(--yesil);border-radius:3px;transition:width .2s}
.kur-hukum{font-size:14px;color:var(--silik)}
.pc-cizim{flex:1 1 480px;min-width:0;display:flex;flex-direction:column;align-items:center;gap:12px}
.pc-svg{display:block;width:100%;height:auto;max-height:100%;overflow:visible}
.kur-altyazi{font-size:12px;color:var(--sonuk);letter-spacing:.04em}
@media(max-width:760px){.pc-kutu{padding:24px 20px;gap:20px}.pc-adim{display:none}.pc-cizim svg{max-height:38vh}.pc-metin{gap:14px}.pc-metin .bolum-h2{font-size:26px}}
.bolum{max-width:1200px;margin:0 auto;padding:96px 24px 24px;display:flex;flex-direction:column;gap:28px}
.bolum-bas{display:flex;flex-wrap:wrap;align-items:flex-end;justify-content:space-between;gap:16px}
.bolum-bas>div{display:flex;flex-direction:column;gap:8px}
.bolum-alt{color:var(--soluk);font-size:15px}
.tum{font-size:14px}
.tablo-sar{overflow-x:auto;border:1px solid #1F1F22;border-radius:14px}
.pop-tablo{width:100%;min-width:640px;border-collapse:collapse;font-size:15px}
.pop-tablo th{padding:14px 8px;font-weight:500;color:var(--silik);font-size:13px;text-align:left}
.pop-tablo td{padding:16px 8px}
.pop-tablo th:first-child,.pop-tablo td:first-child{padding-left:20px;width:40px}
.pop-tablo th:last-child,.pop-tablo td:last-child{padding-right:20px}
.pop-tablo .s{text-align:right;font-variant-numeric:tabular-nums}
.pop-tablo tbody tr{border-top:1px solid var(--cizgi);transition:background-color .15s}.pop-tablo tbody tr:hover{background:#141416}
.pop-tablo .no{color:var(--silik);font-variant-numeric:tabular-nums}
.pop-tablo .ad a{color:var(--beyaz);font-weight:500;text-decoration:none}.pop-tablo .ad a:hover{color:var(--yesil)}
.pop-tablo .tur{color:var(--soluk)}
.renk-notu{font-size:13px;color:var(--silik);display:flex;flex-wrap:wrap;gap:4px 18px}
.renk-notu i{font-style:normal;margin-right:6px}
.bolum .izgara{margin:0}
.nasil{padding-bottom:96px;gap:40px}
.nasil .bolum-h2{max-width:640px}
.nasil-izgara{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:40px}
.nasil-oge{border-top:1px solid var(--secili);padding-top:20px;display:flex;flex-direction:column;gap:10px}
.nasil-no{font-size:13px;color:var(--silik);font-variant-numeric:tabular-nums}
.nasil-oge h3{font-size:19px}
.nasil-oge p{color:var(--soluk);line-height:1.65}
.indir{border-top:1px solid var(--cizgi)}
.indir-ic{max-width:1200px;margin:0 auto;padding:96px 24px;display:flex;flex-wrap:wrap;align-items:center;gap:56px}
.indir-sol{flex:1 1 380px;min-width:0;display:flex;flex-direction:column;gap:22px}
.indir-sol .bolum-h2{font-size:38px}
.indir-p{color:var(--soluk);font-size:17px;line-height:1.6}
.artilar{margin:0;padding:0;list-style:none;display:flex;flex-direction:column;gap:12px;color:var(--metin);font-size:15px}
.artilar li{display:flex;gap:10px;align-items:center}.artilar svg{flex:none}
.indir .dugmeler{margin-top:6px}
.indir-sag{flex:1 1 520px;min-width:0;position:relative;padding-bottom:48px}
.ekran-genis{display:block;width:88%;height:auto;border:1px solid #26262A;border-radius:12px}
.ekran-tel{position:absolute;right:0;bottom:0;width:30%;height:auto;border:6px solid #1A1A1D;border-radius:26px;background:var(--bg)}
@media(max-width:640px){.hero{padding:48px 20px 56px;gap:40px}.bolum{padding:72px 20px 20px}.indir-ic{padding:72px 20px;gap:40px}.bolum-h2,.indir-sol .bolum-h2{font-size:28px}.nasil{padding-bottom:72px}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
"""

ARA_JS = """
(function(){var k=document.getElementById('ara'),s=document.getElementById('sonuclar'),veri=null;
function esc(t){return String(t).replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;').replace(/"/g,'&quot;')}
function norm(t){return t.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g,'').replace(/[ıİ]/g,'i').replace(/[^a-z0-9]+/g,' ').trim()}
function yukle(cb){if(veri)return cb();fetch(k.dataset.kaynak).then(function(r){return r.json()}).then(function(j){veri=j.map(function(x){x.n=norm(x.a+' '+(x.t||''));return x});cb()})}
k.addEventListener('input',function(){var q=norm(k.value);if(q.length<2){s.innerHTML='';return}
yukle(function(){var b=veri.filter(function(x){return x.n.indexOf(q)>=0}).slice(0,12);
s.innerHTML=b.length?'<ul class="izgara">'+b.map(function(x){return '<li><a href="'+k.dataset.yol+encodeURIComponent(x.s)+'/">'+esc(x.a)+'</a></li>'}).join('')+'</ul>':'<p>'+esc(k.dataset.yok)+'</p>'})});
document.addEventListener('keydown',function(ev){var a=document.activeElement;if(ev.key!=='/'||ev.ctrlKey||ev.metaKey||ev.altKey||(a&&(/^(INPUT|TEXTAREA|SELECT)$/.test(a.tagName)||a.isContentEditable)))return;ev.preventDefault();k.focus()});})();
"""


def slug(ad):
    # ™ ® © NFKD'den önce atılır; yoksa "™" -> "tm" olur ("battlefieldtm-6")
    t = gorunen_ad.temizle(ad).replace("ı", "i").replace("İ", "I").replace("&", " and ")
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")


def e(s):
    return html.escape(str(s if s is not None else ""), quote=True)


def sayi(n, dil):
    """1605 -> "1.605" (tr) / "1,605" (en)"""
    return f"{n:,}".replace(",", "." if dil == "tr" else ",")


def icerik_ozeti(veri):
    """Önbellek kırıcı sürüm: içeriğin SHA-256'sının ilk 8 karakteri (içerik değişmezse aynı kalır)."""
    return hashlib.sha256(veri if isinstance(veri, bytes) else veri.encode("utf-8")).hexdigest()[:8]


def css_metni():
    """stil.css'in son hâli: yazı tipi adresleri içerik sürümüyle (url(onest-latin.woff2?v=...))."""
    css = CSS.strip()
    for ad in ("onest-latin.woff2", "onest-latin-ext.woff2"):
        css = css.replace(f"url({ad})", f"url({ad}?v={statik_surum(ad)})")
    return css


_SURUMLER = {}


def statik_surum(ad):
    """site/statik/'teki dosyanın içerik sürümü; stil.css için üretilen CSS'in."""
    if ad not in _SURUMLER:
        _SURUMLER[ad] = icerik_ozeti(css_metni() if ad == "stil.css" else open(os.path.join(STATIK, ad), "rb").read())
    return _SURUMLER[ad]


def logo_svg(gen, yuk, selam):
    """Esnek K logosu (site/statik/esnek-logo.js: svg.logo-esnek; yeşil nokta çekilip bırakılır)."""
    return (f'<svg class="logo-esnek" data-selam="{1 if selam else 0}" width="{gen}" height="{yuk}" '
            'viewBox="440 440 200 230" aria-hidden="true"><g data-k="harf" stroke="#FFFFFF" stroke-width="36" '
            'stroke-linecap="round" fill="none"><path d="M467.9,466.8L467.9,653.2"/><path d="M567.4,466.8L477.1,563.5"/>'
            '<path d="M511.9,545.2L591.0,653.2"/></g><path data-k="ip" d="" fill="none" stroke="#4ADE80" '
            'stroke-width="14" stroke-linecap="round" stroke-linejoin="round"/><circle data-k="halka" cx="614.9" '
            'cy="491.1" r="22" fill="none" stroke="#4ADE80" stroke-width="6" opacity="0"/><ellipse data-k="nokta" '
            'cx="614.9" cy="491.1" rx="22" ry="22" fill="#4ADE80"/><circle data-k="tut" cx="614.9" cy="491.1" r="110" '
            'fill="transparent"/></svg>')


def json_betik(veri):
    """<script> içine güvenle konacak JSON ("</script>" kapanamaz)."""
    return json.dumps(veri, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def renk(fps):
    return "y" if fps >= 55 else "a" if fps >= 30 else "k"


ROZET_SINIFI = {"yuksek": "y", "orta": "a", "dusuk": "g"}   # rozet rengi = güven seviyesi (uygulamayla aynı)


def rozet_metni(kd, m):
    """Güven rozetinin metni: F.kaynak_durumu sonucundan, uygulamanın rozetMetni ile aynı kural. Tek ölçümde tekil.
    Tek ölçümlü oyunda (kd "tekOlcum") ölçümsüzdeki gibi "Tahmini"."""
    if kd.get("tekOlcum"):
        return m["tek_olcum"][kd["tur"]]
    r = m["rozet"][kd["tur"]]
    if isinstance(r, str):
        return r
    n = kd["toplam"] if kd["tur"] == "karisik" else kd["ytKatilan"] if kd["tur"] == "youtube" else kd["kullanici"]
    return r[0 if n == 1 else 1].format(n=n)


def tek_olcum_notu(o, kd, m):
    """Tek ölçümlü oyunun temkinli notu: o tek test (sistem, ayar, FPS) ve YouTube bağlantısı. Diğer oyunlarda boş."""
    if not kd["tekOlcum"]:
        return ""
    t = next((k for k in F.kanitlar(o) if k["dis"] is None), None)
    if t is None:      # kullanıcı bildirimi ya da listesi olmayan test
        return f'<p>{m["tek_olcum_not"]}</p>'
    sistem = " + ".join(x for x in (t["gpu"], t.get("cpu")) if x)
    test = m["tek_olcum_test"].format(sistem=sistem, coz=t.get("coz") or 1080, ayar=m.get(t.get("ayar"), ""),
                                      fps=round(t["fps"]))
    bas = f'&t={int(t["t"])}s' if F._sayi(t.get("t")) and t["t"] > 0 else ""
    link = f'https://www.youtube.com/watch?v={t["v"]}{bas}'
    return (f'<p>{m["tek_olcum_not"]} {e(test)} · <a href="{e(link)}" rel="nofollow noopener">'
            f'{m["videoyu_izle"]}</a></p>')


def olcumsuz_cok_yuksek(o, fps):
    kilit = o.get("fpsKilidi")
    if isinstance(kilit, (int, float)) and kilit > 0 and fps >= kilit:
        return False
    if F.kaynak(o) == "kalibre":   # gerçek ölçümden k ya da kc (uygulama: FpsMotoru.kaynak); tek ölçüm de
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


def acilmaz_hucre(m):
    """Oyun bu sistemde hiç açılmıyor (F.acilmaz): satırdaki FPS hücrelerinin (iki tabloda da 5 sütun) yerine"""
    return f'<td class="f k" colspan="5">{m["acilmaz"]}</td>'


def acilmaz_notu(satirlar, m):
    """Tabloda açılmayan satır varsa altına açıklaması; yoksa boş"""
    return f'\n<p class="kucuk">{m["acilmaz_not"]}</p>' if any(acilmaz_hucre(m) in s for s in satirlar) else ""


KARMA_SURUMU = (0, 12, 0)   # oyunlar.json "karma" ve parcalar.json "fk" alanlarını okuyan ilk uygulama sürümü


def karma_acik(uygulama):
    """Site karma / fk'li sayıları gösterebilir mi: yayin/uygulama.json'da android ve windows "son" sürümlerinin ikisi
    de 0.12.0 ya da üstü."""
    return magazada(uygulama, KARMA_SURUMU)


def yayin_verisi(klasor=os.path.join(KOK, "yayin")):
    """(oyunlar, parcalar). Karma'yı okuyan uygulama iki mağazada da yayında değilse "karma" ve "fk" atılır, 0.12.2
    yayında değilse satırlar eski işlemci tavanı kuralıyla işaretlenir (F.tavan_kurali): site o güne kadar yayındaki
    motorun sayılarını gösterir; uygulama.json güncellenince kendiliğinden geçer. "wattTavan" da 0.12.2'yle okunur."""
    def oku(ad):
        with open(os.path.join(klasor, ad), encoding="utf-8") as f:
            return json.load(f)
    oyunlar, parcalar = oku("oyunlar.json"), oku("parcalar.json")
    try:
        uygulama = oku("uygulama.json")
    except (OSError, ValueError):
        uygulama = None
    if not karma_acik(uygulama):
        for kayitlar, alan in ((oyunlar, "karma"), (parcalar["gpu"], "fk")):
            for x in kayitlar:
                x.pop(alan, None)
    acik = magazada(uygulama, F.TAVAN_SURUMU)
    if not acik:
        for g in parcalar["gpu"]:
            g.pop("wattTavan", None)
    return F.tavan_kurali(oyunlar, acik), parcalar


class Site:
    def __init__(self, cikti, yayin=os.path.join(KOK, "yayin")):
        self.cikti = cikti
        self.ayar = json.load(open(os.path.join(KOK, "data", "site.json"), encoding="utf-8"))
        self.url = self.ayar["site_url"].rstrip("/")
        self.taban = urlparse(self.url).path.rstrip("/")          # ör. /kaldirirmi-veri
        self.oyunlar, p = yayin_verisi(yayin)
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
        self.gpu_sayisi, self.cpu_sayisi = len(p["gpu"]), len(p["cpu"])
        self.kartlar = [k for k in (self.kart_kaydi(ad) for ad in self.ayar["kartlar"]) if k]
        self.bugun = datetime.date.today().isoformat()
        self.sayfalar = []   # (tr_yol, en_yol) site haritası için
        self.ozetler = {}    # yol -> içerik özeti (alt bilgideki tarih hariç); lastmod için
        self.yonlendirme = 0

    def kart_kaydi(self, ad):
        """Kartın sitedeki hesap sistemi: data/site.json'daki referans işlemci (dahili / laptop / üst / masaüstü)
        ve RAM; laptop kartı kendi watt değeriyle. Parça listesinde yoksa None."""
        g = self.gpu.get(ad)
        if not g:
            print(f"uyarı: kart parça listesinde yok: {ad}")
            return None
        if ad in self.ayar.get("islemci_dahili", {}):
            cpu_ad = self.ayar["islemci_dahili"][ad]
        elif g.get("laptop"):
            cpu_ad = self.ayar["islemci_laptop"]
        elif self.ayar.get("islemci_ust") and g["puan"] >= self.ayar.get("ust_kart_puani", 10 ** 9):
            cpu_ad = self.ayar["islemci_ust"]
        else:
            cpu_ad = self.ayar["islemci_masaustu"]
        return {"ad": ad, "slug": slug(ad), "cpu": cpu_ad,
                "pc": F.pc_olustur(g, self.cpu[cpu_ad], self.ayar["ram"], g.get("watt"))}

    def kart_bul(self, ad):
        return next((k for k in self.kartlar if k["ad"] == ad), None) or self.kart_kaydi(ad)

    def oyun_bul(self, oyun_id):
        return next((o for o in self.oyunlar if o["id"] == oyun_id), None)

    # ---------------------------------------------------------- eski adresler ve lastmod
    def eski_adresler(self):
        """data/site_eski_adresler.json: {"oyun": {"eski-adres": oyun_id}}"""
        yol = os.path.join(KOK, "data", "site_eski_adresler.json")
        try:
            veri = json.load(open(yol, encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return {s: i for s, i in (veri.get("oyun") or {}).items() if isinstance(s, str) and isinstance(i, int)}

    def kaldirilan_adresler(self):
        """data/site_eski_adresler.json "kaldirilan": listeden çıkarılan oyunların son adresleri {"adres": oyun_id}"""
        try:
            with open(os.path.join(KOK, "data", "site_eski_adresler.json"), encoding="utf-8") as f:
                veri = json.load(f)
        except (OSError, ValueError):
            return {}
        return veri.get("kaldirilan") or {}

    def kaldirilanlari_yaz(self):
        """Listeden çıkarılan oyunun adresi ana sayfaya gider; noindex: arama motoru adresi dizinden düşürür.
        Oyun listeye geri geldiyse ya da adresi başka oyun kullanıyorsa dokunulmaz. Döndürür: yazılan adres sayısı."""
        guncel, sayi = {o["_slug"] for o in self.oyunlar}, 0
        for adres in sorted(self.kaldirilan_adresler()):
            if adres in guncel:
                continue
            for dil in DILLER:
                h = e(self.tam(self.yol(dil)))
                self.yaz(self.yol(dil, M[dil]["oyun_yol"], adres),
                         f'<!DOCTYPE html>\n<html lang="{M[dil]["html_dil"]}"><head><meta charset="utf-8">'
                         f'<title>{e(M[dil]["ad"])}</title><meta name="robots" content="noindex">'
                         f'<meta http-equiv="refresh" content="0; url={h}"></head>'
                         f'<body><a href="{h}">{e(M[dil]["ana_sayfa"])}</a></body></html>')
            sayi += 1
        return sayi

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

    def statik(self, ad):
        """Statik dosyanın sürümlü adresi: /kaldirirmi-veri/stil.css?v=1a2b3c4d (eski önbellek yeni sayfayı bozmasın)."""
        return f"{self.taban}/{ad}?v={statik_surum(ad)}"

    def tam(self, yol):
        return urlparse(self.url)._replace(path=yol).geturl()

    def yaz(self, yol, icerik):
        dosya = os.path.join(self.cikti, yol[len(self.taban):].strip("/"), "index.html") \
            if not yol.endswith(".html") else os.path.join(self.cikti, yol[len(self.taban):].strip("/"))
        os.makedirs(os.path.dirname(dosya), exist_ok=True)
        with open(dosya, "w", encoding="utf-8") as f:
            f.write(icerik)
        self.ozetler[yol] = self.ozet(icerik)

    def magaza_dugmeleri(self, dil):
        """data/site.json'a göre mağaza düğmeleri: ms_store, play_yakinda (tıklanamaz) ya da play."""
        m = M[dil]
        d = []
        if self.ayar.get("ms_store"):
            d.append(f'<a class="dugme" href="{e(self.ayar["ms_store"])}" rel="nofollow">{m["ms"]}</a>')
        if self.ayar.get("play_yakinda"):
            d.append(f'<span class="dugme pasif">{m["play_yakinda"]}</span>')
        elif self.ayar.get("play"):
            d.append(f'<a class="dugme ikincil" href="{e(self.ayar["play"])}" rel="nofollow">{m["play"]}</a>')
        return d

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

    def sayfa(self, dil, yol, diger_yol, baslik, aciklama, govde, json_ld=None, ana=False):
        m = M[dil]
        diger = "en" if dil == "tr" else "tr"
        tr_yol, en_yol = (yol, diger_yol) if dil == "tr" else (diger_yol, yol)
        ld_json = json.dumps(json_ld, ensure_ascii=False).replace("<", "\\u003c") if json_ld else ""
        ld = f'<script type="application/ld+json">{ld_json}</script>' if json_ld else ""
        ek_betik = "".join(f'<script src="{self.statik(b)}" defer></script>'
                           for b in (("canli-ornek.js", "pc-kur.js") if ana else ()))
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
<meta name="theme-color" content="#0A0A0A">
<meta name="color-scheme" content="dark">
<link rel="icon" href="{self.taban}/ikon.svg" type="image/svg+xml">
<link rel="icon" href="{self.taban}/ikon-32.png" sizes="32x32">
<link rel="apple-touch-icon" href="{self.taban}/ikon-180.png">
<meta property="og:image" content="{self.url}/{m['paylasim']}?v={statik_surum(m['paylasim'])}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{e(m['paylasim_alt'])}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:image" content="{self.url}/{m['paylasim']}?v={statik_surum(m['paylasim'])}">
<link rel="preload" href="{self.statik('onest-latin.woff2')}" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{self.statik('stil.css')}">
{ld}
<script src="{self.statik('esnek-logo.js')}" defer></script>
{ek_betik}
</head>
<body>
{self.ust_bolum(dil, diger_yol)}
<main class="{'ana' if ana else 'sar'}">
{govde}
</main>
{self.alt_bolum(dil)}
</body>
</html>"""

    def ust_bolum(self, dil, diger_yol):
        m = M[dil]
        diger = "en" if dil == "tr" else "tr"
        ev = self.yol(dil)
        return f"""<header class="ust"><div class="ust-ic">
<a class="marka" href="{ev}">{logo_svg(24, 26, selam=True)}{m['ad']}</a>
<nav class="ust-nav" aria-label="{e(m['ad'])}"><a class="bag" href="{ev}#oyunlar">{m['nav_oyunlar']}</a>
<a class="bag" href="{ev}#kartlar">{m['nav_kartlar']}</a>
<a class="bag nav-nasil" href="{ev}#nasil">{m['nav_nasil']}</a>
<a class="bag" href="{diger_yol}" hreflang="{diger}" lang="{diger}" aria-label="{e(m['diger_dil'])}">{m['dil_kisa']}</a>
<a class="btn btn-beyaz nav-indir" href="{ev}#indir">{m['nav_indir']}</a></nav>
</div></header>"""

    def alt_bolum(self, dil):
        m = M[dil]
        return f"""<footer class="alt"><div class="alt-ic">
<div class="alt-marka">{logo_svg(40, 46, selam=False)}<span>© {self.bugun[:4]} {m['ad']} · {m['alt_ucretsiz']}<br><span class="alt-ipucu">{m['alt_ipucu']}</span></span></div>
<p class="alt-metin">{m['alt']}<br>{m['pcgw']}<br>{m['guncelleme']}: {self.bugun} · <a href="{e(self.ayar['gizlilik'])}" rel="nofollow">{m['gizlilik']}</a></p>
</div></footer>"""

    # ---------------------------------------------------------- oyun sayfası
    def oyun_sayfasi(self, o, dil, benzerler):
        m = M[dil]
        satirlar, ornek, acilan = [], None, []
        for k in self.kartlar:
            bas = (f'<tr><td><a href="{self.yol(dil, m["kart_yol"], k["slug"])}">{e(k["ad"])}</a>'
                   f'<br><span class="kucuk">{e(k["cpu"])}</span></td>')
            if F.acilmaz(o, k["pc"]):
                satirlar.append(f"{bas}{acilmaz_hucre(m)}</tr>")
                continue
            acilan.append(k)
            t = {a: F.tahmin(o, k["pc"], a) for a in F.AYAR_SIRA}
            f = {a: t[a][0] for a in t}
            q = F.tahmin(o, k["pc"], "yuksek", 1440)
            if ornek is None and k["ad"] in ("RTX 3060 12GB", "RTX 4060"):
                ornek = (k["ad"], f)
            hucreler = "".join(hucre(*t[a], o) for a in F.AYAR_SIRA)
            satirlar.append(f"{bas}{hucreler}{hucre(*q, o)}</tr>")
        if ornek is None and acilan:
            k = acilan[len(acilan) // 2]
            ornek = (k["ad"], {a: F.tahmin(o, k["pc"], a)[0] for a in F.AYAR_SIRA})
        ad = o["ad"]
        n = len(acilan)   # açıklamadaki "n ekran kartında tahmini FPS"
        # güven rozeti
        kd = F.kaynak_durumu(o)
        rozet = f'<span class="rozet {ROZET_SINIFI[kd["seviye"]]}">{rozet_metni(kd, m)}</span>'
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
        sss = None
        if ornek:
            kart, f = ornek
            giris = m["oyun_giris"].format(ad=e(ad), kart=e(kart), fps=fps_yazi(f["yuksek"], o))
            aciklama = m["oyun_aciklama"].format(ad=ad, n=n, kart=kart, fps=fps_yazi(f["yuksek"], o))
            sss = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
                {"@type": "Question", "name": m["sss_soru"].format(kart=kart, ad=ad),
                 "acceptedAnswer": {"@type": "Answer", "text": m["sss_cevap"].format(
                     kart=kart, ad=ad, d=fps_yazi(f["dusuk"], o), y=fps_yazi(f["yuksek"], o), u=fps_yazi(f["ultra"], o))}}]}
        else:            # hiçbir kart açmıyor: örnek FPS yok
            giris, aciklama = m["oyun_giris_acilmaz"].format(ad=e(ad)), m["oyun_aciklama_acilmaz"].format(ad=ad)
        govde = f"""
<h1>{e(m['oyun_h1'].format(ad=ad))}</h1>
<div class="cipler">{''.join(cipler)}</div>
{tek_olcum_notu(o, kd, m)}
<p>{giris}</p>
<div class="kaydir"><table class="tablo"><thead><tr><th>{m['kart']}</th><th>{m['dusuk']}</th><th>{m['orta']}</th>
<th>{m['yuksek']}</th><th>{m['ultra']}</th><th>{m['q_yuksek']}</th></tr></thead><tbody>{''.join(satirlar)}</tbody></table></div>
<p class="kucuk">◆ {m['cpu_isaret']} {m['varsayim'].format(ram=self.ayar['ram'])} {m['guven_aciklama']}</p>{acilmaz_notu(satirlar, m)}
{self.magaza(dil)}
{f'<h2>{m["gereksinim"]}</h2><div class="kutu ikili">{ger}</div>' if ger else ''}
{self.oyun_izgarasi(dil, benzerler, m['benzer'])}
"""
        return yol, diger_yol, self.sayfa(
            dil, yol, diger_yol, m["oyun_baslik"].format(ad=ad) + f" | {m['ad']}",
            aciklama, govde, sss)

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
            if F.acilmaz(o, k["pc"]):
                hucreler = acilmaz_hucre(m)
            else:
                hucreler = ("".join(hucre(*F.tahmin(o, k["pc"], a), o) for a in F.AYAR_SIRA)
                            + f'<td>{m["seviye"][F.seviye(o, k["pc"])]}</td>')
            satirlar.append(f'<tr><td><a href="{self.yol(dil, m["oyun_yol"], o["_slug"])}">{e(o["ad"])}</a></td>{hucreler}</tr>')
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
<p class="kucuk">◆ {m['cpu_isaret']} {m['guven_aciklama']}</p>{acilmaz_notu(satirlar, m)}
{self.magaza(dil)}
{self.kart_izgarasi(dil, haric=k['ad'])}
"""
        return yol, diger_yol, self.sayfa(
            dil, yol, diger_yol, m["kart_baslik"].format(kart=k["ad"], n=n) + f" | {m['ad']}",
            m["kart_aciklama"].format(kart=k["ad"], n=n, rahat=say["rahat"]), govde)

    # ---------------------------------------------------------- ana sayfa
    def ana_sayfa_verisi(self):
        """Ana sayfadaki bütün sayılar (dilden bağımsız): veriden ve fps_motoru'ndan. Testler de bunu kullanır."""
        # Ölçümle ayarlanan oyun (tek ölçümlüler dahil; uygulamadaki KaynakDurumu.kalibre ile aynı)
        olculen = sum(1 for o in self.oyunlar if F.kaynak_durumu(o)["tur"] != "gereksinim")
        # Canlı örnek: her oyun x kart için 4 ayarın FPS'i (F.tahmin, sitenin kart sayfalarıyla aynı sistem)
        oyunlar = [o for o in (self.oyun_bul(i) for i in CANLI_OYUNLAR) if o]
        kartlar = [k for k in (self.kart_bul(ad) for ad in CANLI_KARTLAR) if k]
        canli = {
            "kartlar": [{"ad": k["ad"], "cpu": k["cpu"]} for k in kartlar],
            "oyunlar": [{"ad": o["ad"], "fps": [[F.tahmin(o, k["pc"], a)[0] for a in F.AYAR_SIRA] for k in kartlar]}
                        for o in oyunlar],
            "bas": {"oyun": next((i for i, o in enumerate(oyunlar) if o["id"] == CANLI_BAS[0]), 0),
                    "kart": next((i for i, k in enumerate(kartlar) if k["ad"] == CANLI_BAS[1]), 0)},
        }
        # "Parça parça kur": Cyberpunk 2077, RTX 3060 12GB + sitenin masaüstü referans işlemcisi, site RAM'i, Yüksek, 1080p
        kur_oyun = self.oyun_bul(KUR_OYUN)
        kur_cpu = self.ayar["islemci_masaustu"]
        kur_pc = F.pc_olustur(self.gpu[KUR_KART], self.cpu[kur_cpu], self.ayar["ram"])
        kur_fps = F.tahmin(kur_oyun, kur_pc, KUR_AYAR)[0] if kur_oyun else 0
        tablo_kart = self.kart_bul(TABLO_KART)
        tablo = [(o, [F.tahmin(o, tablo_kart["pc"], a)[0] for a in F.AYAR_SIRA]) for o in self.oyunlar[:ANA_TABLO_OYUN]]
        return {"oyun": len(self.oyunlar), "gpu": self.gpu_sayisi, "cpu": self.cpu_sayisi, "olculen": olculen,
                "canli": canli, "kur": {"oyun": kur_oyun, "gpu": KUR_KART, "cpu": kur_cpu, "ram": self.ayar["ram"],
                                        "fps": kur_fps},
                "tablo_kart": tablo_kart, "tablo": tablo,
                "populer": [o for o in (self.oyun_bul(i) for i in POPULER_BAG) if o]}

    def ana_sayfa(self, dil):
        m = M[dil]
        diger = "en" if dil == "tr" else "tr"
        yol, diger_yol = self.yol(dil), self.yol(diger)
        v = self.ana_sayfa_verisi()
        n = sayi(v["oyun"], dil)

        def oyun_yolu(o):
            return self.yol(dil, m["oyun_yol"], o["_slug"])

        # ---- hero: arama + popüler bağlantılar
        populer = " · ".join(f'<a class="bag" href="{oyun_yolu(o)}">{e(o["ad"])}</a>' for o in v["populer"])
        ara = f"""<div class="hero-ara gir g3">
<label class="ara-kutu"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#71717A" stroke-width="2" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>
<span class="gizli">{m['ara_etiket']}</span>
<input id="ara" class="ara-girdi" type="search" autocomplete="off" placeholder="{e(m['ara'])}" data-kaynak="{self.taban}/ara.json" data-yol="{self.yol(dil, m['oyun_yol'])}" data-yok="{e(m['sonuc_yok'])}">
<kbd class="kisayol" aria-hidden="true">/</kbd></label>
<div id="sonuclar" aria-live="polite"></div>
<p class="populer-bag">{m['populer']} {populer}</p>
</div>"""
        # ---- hero: canlı örnek
        c = v["canli"]
        sekmeler = "".join(f'<button type="button" class="sekme" data-oyun="{i}" role="tab">{e(o["ad"])}</button>'
                           for i, o in enumerate(c["oyunlar"]))
        kart_dugme = "".join(f'<button type="button" class="seg" data-kart="{i}">{e(k["ad"])}</button>'
                             for i, k in enumerate(c["kartlar"]))
        satirlar = "".join(f"""<div class="canli-satir" data-satir="{i}"><span class="ayar-ad">{m[a]}</span>
<div class="cubuk"><div class="dolgu"></div><span class="cizgi60" aria-hidden="true"></span></div>
<strong class="sayi">0</strong></div>""" for i, a in enumerate(F.AYAR_SIRA))
        canli_json = dict(c, metin=m["canli_metin"])
        canli = f"""<div class="hero-sag gir g4">
<div id="canli" class="canli">
<div class="canli-bas"><span>{m['canli']}</span><span>{m['canli_bas'].format(ram=self.ayar['ram'])}</span></div>
<div class="canli-sekmeler" role="tablist">{sekmeler}</div>
<div class="canli-kartlar">{kart_dugme}</div>
<div class="canli-satirlar">{satirlar}</div>
<div class="canli-alt"><span class="hukum-nokta" data-hukum-nokta></span><span data-hukum></span><span class="cizgi-not">{m['cizgi']}</span></div>
</div>
<p class="canli-not">{m['canli_not']} <span data-cpu></span>.</p>
<script type="application/json" id="canli-veri">{json_betik(canli_json)}</script>
</div>"""
        # ---- sayı şeridi
        serit = "".join(f'<div class="serit-oge"><strong>{sayi(s, dil)}</strong><span>{etiket}</span></div>'
                        for s, etiket in zip((v["oyun"], v["gpu"], v["cpu"], v["olculen"]), m["serit"]))
        # ---- parça parça kur (site/statik/pc-kur.js)
        kur = v["kur"]
        r = renk(kur["fps"])
        km = m["kur_metin"]
        kur_metin = {"bekle": km["bekle"], "hesap": km["hesap"], "sonuc": km["sonuc_" + r],
                     "renk": {"y": "#4ADE80", "a": "#FBBF24", "k": "#F87171"}[r], "adim": km["adim"]}
        cpu_kisa = re.sub(r"^(AMD|Intel)\s+", "", kur["cpu"])
        modeller = (cpu_kisa, f"{kur['ram']} GB", kur["gpu"], "")
        adimlar = "".join(f'<li data-k="adim{i}"><span class="isaret-n">{i + 1}</span><span class="adim-yazi">'
                          f'<span class="adim-ad">{ad}</span>' + (f'<span class="model">{e(md)}</span>' if md else "")
                          + '</span></li>' for i, (ad, md) in enumerate(zip(m["kur_adim"], modeller)))
        cizim = open(os.path.join(STATIK, "pc-kur-cizim.svg"), encoding="utf-8").read().strip()
        cizim = cizim.replace("{{etiket}}", e(m["kur_cizim"]))
        kur_ad = e(kur["oyun"]["ad"]) if kur["oyun"] else ""
        kur_bolum = f"""<section id="kur" class="kur" data-fps="{kur['fps']}" data-metin="{e(json.dumps(kur_metin, ensure_ascii=False))}">
<div class="kur-ic" data-k="ic">
<div class="pc-kutu">
<div class="pc-metin">
<p class="bolum-ust">{m['kur_ust']}</p>
<h2 class="bolum-h2">{m['kur_h2']}</h2>
<ol class="pc-adim">{adimlar}</ol>
<div class="kur-sonuc">
<span class="kur-sistem">{kur_ad} · {m[KUR_AYAR]} · 1080p</span>
<div class="kur-deger"><strong class="kur-fps" data-k="sonuc">—</strong><span>FPS</span></div>
<div class="kur-cubuk"><div class="kur-bar" data-k="bar"></div></div>
<span class="kur-hukum" data-k="hukum">{km['bekle']}</span>
</div>
</div>
<div class="pc-cizim">
{cizim}
<span class="kur-altyazi" data-k="altyazi">{km['adim'][0]}</span>
</div>
</div>
</div>
</section>"""
        # ---- popüler oyunlar tablosu (RTX 3060 12GB)
        tk = v["tablo_kart"]

        def tur_yazi(o):
            turler = o.get("tur") or []
            return ", ".join(TUR_EN.get(t, t) for t in turler) if dil == "en" else ", ".join(turler)
        tablo = "".join(
            f'<tr><td class="no">{i + 1}</td><td class="ad"><a href="{oyun_yolu(o)}">{e(o["ad"])}</a></td>'
            f'<td class="tur">{e(tur_yazi(o))}</td>'
            + "".join(f'<td class="s f {renk(f)}">{fps_yazi(f, o)}</td>' for f in fps) + "</tr>"
            for i, (o, fps) in enumerate(v["tablo"]))
        rn = m["renk_notu"]
        oyunlar_bolum = f"""<section id="oyunlar" class="bolum">
<div class="bolum-bas"><div><h2 class="bolum-h2">{m['populer_oyunlar']}</h2>
<p class="bolum-alt">{e(tk['ad'])} · {e(tk['cpu'])} · 1080p</p></div>
<a class="bag tum" href="#ara">{m['tum_oyunlar'].format(n=n)}</a></div>
<div class="tablo-sar"><table class="pop-tablo"><thead><tr><th>#</th><th>{m['oyun']}</th><th>{m['tur']}</th>
<th class="s">{m['dusuk']}</th><th class="s">{m['orta']}</th><th class="s">{m['yuksek']}</th><th class="s">{m['ultra']}</th></tr></thead>
<tbody>{tablo}</tbody></table></div>
<p class="renk-notu"><span><i class="f y">●</i>{rn[0]}</span><span><i class="f a">●</i>{rn[1]}</span><span><i class="f k">●</i>{rn[2]}</span></p>
</section>"""
        # ---- ekran kartları (kart sayfalarına iç bağlantı)
        kartlar_bolum = (f'<section id="kartlar" class="bolum"><h2 class="bolum-h2">{m["kartlar"]}</h2>'
                         + self.kart_izgarasi(dil).split("</h2>", 1)[1] + "</section>")
        # ---- tahminler nereden geliyor
        nasil = "".join(f'<div class="nasil-oge"><span class="nasil-no">{i + 1:02d}</span><h3>{b}</h3>'
                        f'<p>{t.format(g=sayi(v["gpu"], dil), c=sayi(v["cpu"], dil), o=sayi(v["olculen"], dil))}</p></div>'
                        for i, (b, t) in enumerate(m["nasil_ogeler"]))
        # ---- uygulama
        tik = ('<svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#4ADE80" stroke-width="2.5" '
               'aria-hidden="true"><path d="M5 12l5 5L20 7"/></svg>')
        artilar = "".join(f"<li>{tik}{a}</li>" for a in m["indir_artilar"])
        dugmeler = self.magaza_dugmeleri(dil)
        indir = f"""<section id="indir" class="indir"><div class="indir-ic">
<div class="indir-sol">
<h2 class="bolum-h2">{m['indir_h2']}</h2>
<p class="indir-p">{m['indir_p']}</p>
<ul class="artilar">{artilar}</ul>
{f'<div class="dugmeler">{"".join(dugmeler)}</div>' if dugmeler else ''}
</div>
<div class="indir-sag">
<img class="ekran-genis" src="{self.statik('ekran-yukselt.webp')}" width="1550" height="860" loading="lazy" decoding="async" alt="{e(m['ekran_genis'])}">
<img class="ekran-tel" src="{self.statik('ekran-cs2.webp')}" width="1080" height="2243" loading="lazy" decoding="async" alt="{e(m['ekran_tel'])}">
</div>
</div></section>"""
        govde = f"""
<section class="hero">
<div class="hero-sol">
<p class="ust-baslik gir">{m['ust_etiket']}</p>
<h1 class="hero-h1 gir g1">{m['slogan']}</h1>
<p class="hero-p gir g2">{m['ana_aciklama'].format(n=n)}</p>
{ara}
</div>
{canli}
</section>
<section class="serit" aria-label="{e(m['ad'])}"><div class="serit-ic">{serit}</div></section>
{kur_bolum}
{oyunlar_bolum}
{kartlar_bolum}
<section id="nasil" class="bolum nasil"><h2 class="bolum-h2">{m['nasil_h2']}</h2><div class="nasil-izgara">{nasil}</div></section>
{indir}
<script>{ARA_JS}</script>
"""
        ld = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": m["ad"],
              "operatingSystem": "Android, Windows", "applicationCategory": "UtilitiesApplication",
              "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}
        return yol, diger_yol, self.sayfa(dil, yol, diger_yol, m["ana_baslik"], m["ana_aciklama"].format(n=v["oyun"]), govde, ld,
                                          ana=True)

    # ---------------------------------------------------------- hepsi
    def uret(self, onceki_okuyucu=None):
        if os.path.exists(self.cikti):
            shutil.rmtree(self.cikti)
        os.makedirs(self.cikti)
        with open(os.path.join(self.cikti, "stil.css"), "w", encoding="utf-8", newline="") as f:   # bayt bayt: ?v= özetiyle aynı
            f.write(css_metni())
        with open(os.path.join(self.cikti, ".nojekyll"), "w") as f:
            f.write("")
        burasi = os.path.dirname(os.path.abspath(__file__))
        for ad in ("ikon.svg", "ikon-32.png", "ikon-180.png", "ikon-512.png"):
            shutil.copy(os.path.join(burasi, ad), os.path.join(self.cikti, ad))
        for ad in STATIK_DOSYALAR:   # yeni görünümün betikleri, ekran görüntüleri ve Onest yazı tipi
            shutil.copy(os.path.join(STATIK, ad), os.path.join(self.cikti, ad))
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
        kaldirilan = self.kaldirilanlari_yaz()
        self.site_haritasi(self.lastmod_hesapla(self.onceki_durum(onceki_okuyucu)))
        with open(os.path.join(self.cikti, "robots.txt"), "w", encoding="utf-8") as f:
            f.write(f"User-agent: *\nAllow: /\nSitemap: {self.url}/sitemap.xml\n")
        print(f"Site üretildi: {sayfa_sayisi + 2} sayfa ({len(self.oyunlar)} oyun x 2 dil, "
              f"{len(self.kartlar)} kart x 2 dil), eski adres yönlendirmesi: {self.yonlendirme}, "
              f"kaldırılan oyun adresi: {kaldirilan} -> {self.cikti}")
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
