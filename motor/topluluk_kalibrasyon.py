"""
Kaldırır Mı? - Topluluk kalibrasyonu
------------------------------------
Kullanıcıların "anonim olarak paylaş" açıkken gönderdiği FPS bildirimlerinden oyun katsayısı
(oyunlar.json'daki "k") üretir. Böylece bir kişinin telefondan ya da bilgisayardan bildirdiği FPS,
aynı oyunun herkesteki (her ekran kartı, her platform) tahminini düzeltir.

Nasıl çalışır:
  1. Supabase'deki "kalibrasyon_ozeti" fonksiyonu SADECE toplu veri verir: bir oyun + ekran kartı +
     ayar için en az 3 farklı cihazdan bildirim varsa, o grubun ortanca FPS'i, en sık işlemcisi,
     ortanca RAM'i ve watt'ı. Tek tek bildirimler ve cihaz kimlikleri buraya hiç gelmez.
  2. Her grup için uygulamanın FPS motorunun (Dart: lib/motor/fps_motoru.dart) Python kopyasıyla,
     oyun katsayısı OLMADAN 1080p tahmin hesaplanır. Ölçülen / tahmin = o grubun önerdiği katsayı.
     Sadece ekran kartının sınırladığı gruplar kullanılır (işlemci sınırlıysa katsayı anlamsız).
     ÖLÇÜLEN FPS'i işlemci tavanına %10'dan fazla yaklaşan (ölçülen >= tavanın %90'ı) gruplar k'ya girmez:
     ölçülen FPS'i işlemci belirliyor olabilir. Bunlar "cpu_sinirli" diye data/cpu_sinirli.json'a yazılır;
     ileride "önerilen işlemci = 100 FPS" sabiti bunlarla öğrenilecek (docs/cpu_tavani_plan.md).
     Karar katsayısız ekran kartı tahminiyle değil ölçülen FPS'le verilir (06.12.2026'dan önce tahminle
     veriliyordu; k'si 1'den küçük oyunların düşük ayar ölçümleri yanlışlıkla dışarıda kalıyordu). Tavandan
     uzak ölçümün oranı, tavan uygulanmamış ekran kartı tahminine göre alınır (gpu_tahmini).
     İşlemci tavanı katsayısı "kc" (14.12.2026): motorun tavanı (100 x işlemci / önerilen işlemci) oyundan bağımsız,
     ölçümle sınanmamış bir sabittir. Ölçülen FPS bu tavanı AŞIYORSA tavan o oyunda gerçekten düşüktür (işlemci en
     az ölçülen FPS'i verdi): oyunun tavanı kc = en büyük (ölçülen / tavan) ile yükseltilir (sınır KC_SINIR) ve
     uygulama motoru tavanı kc ile çarpar. %90 kuralı düzeltilmiş tavana (tavan x kc) göre uygulanır: ondan uzak
     ölçüm (ham tavanı aşsa da) kart sınırlıdır, k'ya girer. Ona yakın (onu belirleyen dahil) ve ham tavanı aşan
     ölçüm, katsayısız ekran kartı tahmininden de yüksekse k'ya girer (kart en az bu kadar FPS verdi: oran k için
     alt sınırdır); düşükse ölçümü işlemci de belirlemiş olabilir, sadece tavanı düzeltir ("kc" kararı).
     kc yalnızca doğrulanmış kanalların YouTube ölçümlerinden çıkar; anonim kullanıcı grupları tavanı değiştiremez
     (günlük sıçrama sınırı yalnız k'da), tavanı aşan bildirimleri eskisi gibi işlemci sınırlı sayılır.
     YouTube testi olan oyunda kullanıcı grupları k'yi toplamda en çok x1.25 / ÷1.25 oynatır (MAKS_KULLANICI_ETKISI).
     Önceden tavanı aşan ölçüm de "işlemci sınırlı" sayılıp atılıyordu (Overwatch 2: RTX 3050 + Ryzen 7 5700G,
     Ultra 151 ve Düşük 377 FPS, motorun tavanı 145): oyun hiç kalibre edilmiyor, tahmin 145'te kalıyordu.
     Supabase'e ulaşılamazsa son başarılı çalıştırmanın kullanıcı grupları (data/kalibrasyon_ozeti_son.json)
     kullanılır; YouTube ölçümleri her durumda eklenir.
  3. Oyunun katsayısı, elle ölçülmüş katsayı (data/oyun_katsayilari.json) ön bilgi kabul edilerek
     cihaz sayısıyla ağırlıklı ortalanır. Az bildirim varken katsayı fazla oynamaz; bildirim arttıkça
     topluluğun ölçümü ağır basar. Sınırlar: 0.35 – 3.0.
  4. Haritalı oyunlarda (data/haritalar.json, ör. CS2) bildirim haritayla gelir. Oyun katsayısı
     hesaplanırken harita etkisi çıkarılır; sonra her harita için ölçülen / (tahmin x oyun katsayısı)
     oranından harita katsayısı "c" bulunur (ön bilgi: haritalar.json'daki tahmin, 3 cihaz ağırlığında).
     Sınırlar: 0.6 – 1.6.
Çıktılar: data/topluluk_katsayilari.json
  {"appid": {"k": 1.23, "kc": 2.61, "cihaz": 7, "grup": 2, "haritalar": {"mirage": {"c": 1.05, "cihaz": 4}},
             "eski": {"k": 1.1, "cihaz": 3, "grup": 1, ...} | null}}
  ("kc" sadece 1'den büyükse; yalnız kc'si olan oyunda k = ön bilgi: elle ölçülmüş katsayı ya da 1.0)
  Geriye uyumluluk: kc'yi okumayan uygulama sürümleri (0.10.3 ve öncesi) tavanı düzeltemez; k'yı ve ölçüm
  sayısını onlara kc'li hesapla verirsek "kalibre edildi" deyip tahmini düzeltmezler (Overwatch 2: rozet kalibre,
  tahmin her ayarda 145). Bu yüzden kc'li oyunda "eski", aynı ölçümlerin kc'siz (14.12.2026 öncesi) kuralla
  hesabıdır (tavana %90 yakın ya da onu aşan ölçüm girmez; hiç ölçüm girmiyorsa null). katsayilar(),
  guven_bilgisi() ve harita_katsayilari() kc'li oyunda "eski"yi verir: yayindaki k / guven / aralik / haritalar
  eski anlamını korur. Yeni değerler (kc dahil) tavanli_kalibrasyonlar() ile yayindaki isteğe bağlı
  "kalibrasyon" nesnesine gider; onu yalnız kc'yi bilen sürümler okur (motor/uygulama_verisi.py).
uygulama_verisi.py bu dosyadaki katsayıyı elle ölçülmüş olanın yerine kullanır.
  data/kalibrasyon_kararlari.json: {"video@bas": karar} YouTube ölçümü başına: "k" (k'ya girdi), "kc" (sadece işlemci
  tavanını düzeltti), "cpu" (işlemci tavanına dayanmış olabilir), "coz" (1080p dışı), "kanal" (kanal doğrulanmadı),
  "diger" (diğer kurallar). motor/kanit.py, kalibrasyona girmeyen kanıtları uygulamada "tahmine katılmadı" diye
  işaretlemek için okur.
  data/cpu_sinirli.json: [{"kaynak", "oyun_id", "gpu", "cpu", "ayar", "fps", "cihaz", "yakinlik", ...}]
  data/kilit_sinirli.json: aynı biçim + "kilit"; yakinlik = ölçülen FPS / oyunun FPS kilidi (>= 0.95). Ölçülen FPS'i
  oyunun kilidi belirlediği için k'ya girmez (kilit önce bakılır; kilitteki ölçüm işlemci sınırlı sayılmaz).
  (yakinlik = ölçülen FPS / işlemci tavanı; >= 0.9. Kullanıcı grupları zaten toplu: en az 3 cihazın ortancası.)
  data/karma_katsayilari.json: {"kart": {kart adı: fk}, "oyun": {"appid": {"k", "ayar": {dusuk, orta, yuksek, ultra}}}}
  (25.12.2026, motor/karma_model.py): kart düzeltmesi ve oyuna özel ayar çarpanları, k'ya giren YouTube ölçümlerinden
  (karar "k") ve elle ölçülmüş k'lardan. Kullanıcı grupları girmez; k'sına kullanıcı grubu giren oyuna karma yazılmaz.
  Minecraft ailesi ("temel" ilişkisi) girmez. Mevcut k / kc değişmez: karmayı yalnız onu bilen sürümler okur.
  data/kalibrasyon_ozeti_son.json: {"degisti": "2026-12-06", "gruplar": [...]}  Supabase'in son cevabı (aynı
  toplu alanlar; cpu_sinirli.json'daki kullanıcı grupları gibi en az 3 cihazın ortancası, cihaz kimliği yok).
YouTube kanal doğrulaması: referans kanal (zWORMz Gaming) dışındaki kanalların ölçümleri, aynı oyun + ekran
kartı + ayar (+ çözünürlük, ölçekleme, FG/RT) çakışmalarında referansla karşılaştırılır. En az 3 çakışma ve 2 oyunda
fark (oyun başına medyanların medyanı: her oyunun bir oyu var) %15'in altındaysa kanal "dogrulandi", değilse
"kontrol"dür; "kontrol" kanalların ölçümleri k'ya girmez. Onaylı kanal gidip gelmesin: %20 ve üstünde hemen, arada
ancak iki ayrı günün çalıştırmasında üst üste aşarsa düşer ("asim": ilk aştığı gün). Durumu youtube_fps.py
data/youtube/ayar.json "kanallar"a yazar; "elle": "dogrulandi" | "kontrol" ile sabitlenebilir. Durum değişince Günlük
raporu giren / çıkan ölçüm sayısını yazar (kanal_degisimleri).
Laptop kanalları ("laptop": true; ör. Benchmark Blitzz): referans kanal masaüstü kart kullandığı için çakışma
olmaz. Bunların ikinci doğrulama yolu topluluktur: Günlük, Supabase "laptop_dogrulama_ozeti"nden (oyun + laptop
kart + ayar, 1080p, ölçeklemesiz; en az 2 cihazın ortancası) kanalın aynı oyun + kart + ayar seviyesindeki
1080p ölçümleriyle çakışmaları sayar. Kural aynı. ayar.json'a sadece sonuç yazılır ("topluluk": {"cakisma", "oyun",
"medyan_fark"}); topluluğun FPS değerleri depoya hiç yazılmaz.
Elle okumalar (27.12.2026, data/youtube/elle_okumalar.json): elle eklenen YouTube ölçümleri. Kanal doğrulaması aranmaz;
onun yerine oyunun en az 2 farklı kart VE 2 farklı kanaldan okuması olmalı (elle_gruplari). Tahmini düşürecek oyunda
(ham oranların geometrik ortalaması 1'in altında) ayrıca Düşük ya da Orta ayarda, puanı 35'in altında bir kartla okuma
gerekir: güçlü kart okumasıyla düşürülen oyun zayıf bilgisayarda haksız yere "Kaldırmaz"a düşebiliyor (Orta'da okunan FPS'i
kart Düşük'te de verir). Okumalar oyunun kalibrasyona giren otomatik testlerinden ortalamada düşük değilse oyun düşürülmüyor
demektir, zayıf kart aranmaz. Tutmayan oyunun okumaları "diger" olur. Videosu olcumler.json'da da olan okuma sayılmaz. Kanal doğrulamasını etkilemez.
Onaysız ölçümler (29.12.2026, olcumler.json'da "onaysiz": true): geniş aramanın listemizde olmayan kanallardan okudukları.
Yalnız ayar.json "genis_arama": {"tahmine_kat": true} iken ve okuması doğrulanmışsa ("okuma_onayi": "avg" ekrandaki AVG,
"model" kontrol modeli) kullanılır. Kural elle okumalarınkiyle aynı, ikisi birbirini tamamlayabilir; ek şart: kanalların
gerçek / tahmin oranları birbirinden en çok ONAYSIZ_KANAL_FARK kat ayrı. Ayrıysa oyun "çelişki"dir, onaysız ölçümü girmez
(elle okumalar kendi başına giriyorsa kalır). Girince yalnız o oyunun k / kc'sini değiştirir: fk'ye, genel ayar çarpanlarına
ve kanal onayına katılmaz; o oyuna karma yazılmaz (karma bu ölçümleri bilmez), uygulama k'yi kullanır.
Gereksinim düzeltmesi (27.12.2026, data/gereksinim_duzeltme.json): geliştiricinin yazdığı parçalar gerçek ihtiyacı
anlatmayan oyunun ekran kartı çarpanı ("gpu") ve işlemci tavanı düzeltmesi ("tavan"; kc tavanı yalnız yükseltebilir).
Yayındaki "ek" alanına yazılır (gereksinim_duzeltmeleri); k / kc / karma onun üstüne hesaplanır.
Hafif oyunların çarpanı (HAFIF_EK; uygulama_verisi.hafif_ekle) ve yazılı incelemelerin çarpanı (motor/yazili_inceleme.py) aynı
    alandadır ama hesaba katılmaz: surum_farklari ayıklar.
"""
import datetime
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import karma_model  # noqa: E402

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CIKTI = os.path.join(KOK, "data", "topluluk_katsayilari.json")
CPU_SINIRLI = os.path.join(KOK, "data", "cpu_sinirli.json")
KILIT_SINIRLI = os.path.join(KOK, "data", "kilit_sinirli.json")
SON_OZET = os.path.join(KOK, "data", "kalibrasyon_ozeti_son.json")
ELLE = os.path.join(KOK, "data", "oyun_katsayilari.json")
HARITALAR = os.path.join(KOK, "data", "haritalar.json")
YT_OLCUMLER = os.path.join(KOK, "data", "youtube", "olcumler.json")
YT_AYAR = os.path.join(KOK, "data", "youtube", "ayar.json")
ELLE_OKUMALAR = os.path.join(KOK, "data", "youtube", "elle_okumalar.json")   # her zaman olcumler.json'un yanında aranır
CELISKILER = "celiskiler.json"               # tahminle çelişen testler (arac/celiski.py); olcumler.json'un yanında aranır
CELISKI_NEDENI = "tahminle çelişiyor"
GEREKSINIM_DUZELTME = os.path.join(KOK, "data", "gereksinim_duzeltme.json")
KARARLAR = os.path.join(KOK, "data", "kalibrasyon_kararlari.json")
KARMA = os.path.join(KOK, "data", "karma_katsayilari.json")
ELLE_OYUNLAR = os.path.join(KOK, "data", "elle_oyunlar.json")
ELLE_KART, ELLE_AGIRLIK = "RTX 3050 Laptop 4GB", 2.0   # data/oyun_katsayilari.json bu kartla ölçüldü (karma eğitimi)
ELLE_EN_AZ_KART, ELLE_EN_AZ_KANAL = 2, 2   # elle okunan oyun: en az bu kadar farklı kart ve kanal
ONAYSIZ_KANAL_FARK = 1.25                    # onaysız ölçümle: iki kanalın gerçek / tahmin oranı en çok bu kat ayrı
ELLE_ZAYIF_KART = 35.0                      # tahmini düşüren oyunda bu puanın altında bir kartla Düşük / Orta okuma gerekir
YT_AGIRLIK = 3   # bir YouTube benchmark ölçümü = 3 cihazlık kullanıcı bildirimi kadar bilgi
EN_AZ_CIHAZ = 5  # anonim kullanıcı grupları için gereken en az farklı cihaz sayısı (Sybil koruması)
MAKS_GRUP_AGIRLIK = 10       # tek bir anonim kullanıcı grubunun alabileceği en yüksek ağırlık
MAKS_SICRAMA = 1.35          # kullanıcı bildirimleriyle tek günde en fazla x1.35 / ÷1.35 değişim
MAKS_KULLANICI_ETKISI = 1.25  # YouTube testi olan oyunda kullanıcı grupları k'yi toplamda en fazla x1.25 / ÷1.25 oynatır

SINIR = (0.35, 3.0)
ORAN_SINIRI = (0.2, 5.0)     # YouTube benchmark grupları için uç oran sınırı
ORAN_SINIRI_KULLANICI = (0.35, 3.0)  # anonim kullanıcı grupları için daha sıkı uç oran sınırı
ON_AGIRLIK_ELLE = 6          # elle ölçülmüş katsayı = 6 cihazlık bilgi
ON_AGIRLIK_YOK = 3           # ölçüm yoksa ön bilgi 1.0 = 3 cihazlık bilgi
HARITA_SINIR = (0.6, 1.6)
CPU_YAKIN = 0.9              # ölçülen FPS işlemci tavanının bu oranını geçerse grup "cpu_sinirli"
KILIT_YAKIN = 0.95           # ölçülen FPS oyunun FPS kilidinin (fpsKilidi) bu oranına ulaşırsa grup "kilit_sinirli"
KC_SINIR = (1.0, 5.0)        # işlemci tavanı katsayısı (kc) sınırları; uygulama 1-10 arasını kabul eder
HAFIF_EK = {"gpu": 1.6}      # ölçümsüz iki boyutlu ve hafif oyunların yayındaki "ek"i (uygulama_verisi.hafif_ekle)
TAVAN_SINIR = (0.2, 1.0)     # elle yazılan tavan düzeltmesi (data/gereksinim_duzeltme.json "tavan")
ON_AGIRLIK_HARITA = 3        # haritalar.json'daki tahmini harita katsayısı = 3 cihazlık bilgi

# --- FPS motoru (fps_motoru.dart ile aynı; 1080p, ölçekleme kapalı) -----------------------------
AYAR = {"dusuk": 1.5, "orta": 1.2, "yuksek": 1.0, "ultra": 0.83}
TAVAN_AYAR = {"dusuk": 1.10, "orta": 1.05, "yuksek": 1.0, "ultra": 0.95}   # işlemci tavanının ayar çarpanı (uygulama 0.12.2+)
VMIN = {"ultra": .75, "yuksek": .85, "orta": .93, "dusuk": 1.0}
VREC = {"ultra": .88, "yuksek": .95, "orta": 1.0, "dusuk": 1.0}
K_IKISI, K_ONER, K_MIN, BILGISIZ_GPU, US, MAKS_ORAN = 46.0, 59.0, 31.0, 4, 0.9, 2.5
WATT_USSU = 0.44               # laptop kartında puan = liste puanı x (watt / listedeki watt)^WATT_USSU (uygulama 0.12.3+)


def pc_olustur(gpu, cpu, ram, watt):
    g_puan = gpu["puan"]
    if gpu.get("laptop") and watt and gpu.get("watt"):
        tavan = gpu.get("wattTavan")            # bu watt'ın üstü FPS kazandırmaz (uygulama 0.12.2+, Pc.gpuPuan)
        w = min(watt, tavan) if type(tavan) is int and tavan > 0 else watt
        g_puan = gpu["puan"] * (w / gpu["watt"]) ** WATT_USSU
    return {"g": g_puan, "c": cpu["puan"], "r": float(ram), "v": gpu.get("vram", 0) or 0}


def _gpu_ve_tavan(o, p, ayar):
    """(ekran kartının vereceği FPS (ayar dahil, ek.tum hariç), işlemci tavanı (TAVAN_AYAR'sız) ya da None)"""
    rec = o.get("oner") or {}
    mn = o.get("min") or {}
    g = p["g"]
    rg = rec.get("gpu") if (rec.get("gpu") or 0) > 0 else None
    mg = mn.get("gpu") if (mn.get("gpu") or 0) > 0 else None
    if rg and mg:
        rs = min(rg, mg * MAKS_ORAN)
        gf = K_IKISI * (g / rs) ** (US / 2) * (g / mg) ** (US / 2)
    elif rg:
        gf = K_ONER * (g / rg) ** US
    elif mg:
        gf = K_MIN * (g / mg) ** US
    else:
        gf = K_MIN * (g / BILGISIZ_GPU) ** US
    ek = o.get("ek") or {}
    gf *= ek.get("gpu", 1.0)
    tavan = None
    if (rec.get("cpu") or 0) > 0:
        tavan = 100 * p["c"] / rec["cpu"]
    elif (mn.get("cpu") or 0) > 0:
        tavan = 60 * p["c"] / mn["cpu"]
    return gf * AYAR[ayar], tavan


def fps_kilidi(o):
    """Oyunun kesin FPS kilidi (oyunlar.json "fpsKilidi"; site/fps_motoru._kilit_degeri ile aynı kural) ya da None."""
    k = o.get("fpsKilidi")
    return int(k) if isinstance(k, (int, float)) and not isinstance(k, bool) and k > 0 else None


def kilit_yakinligi(o, fps):
    """Ölçülen FPS / oyunun FPS kilidi (>= KILIT_YAKIN: ölçümü kilit belirliyor). Kilit yoksa None."""
    kilit = fps_kilidi(o)
    return fps / kilit if kilit else None


def cpu_yakinligi(o, p, ayar):
    """Ekran kartı tahmini / işlemci tavanı (>= 1: tavana takılı). Oyunun işlemci gereksinimi yoksa None.
    Sadece bilgi için (geri_test aynı hesabı kontrol eder); k hesabında olcum_yakinligi kullanılır."""
    f, tavan = _gpu_ve_tavan(o, p, ayar)
    return f / tavan if tavan else None


def olcum_yakinligi(o, p, ayar, fps):
    """ÖLÇÜLEN FPS / ölçülen FPS'in işlemci tavanı (motordaki gibi tavan x ek.tum). >= CPU_YAKIN: ölçümü işlemci
    belirlemiş olabilir. Ekran kartı tahmini burada kullanılmaz: o katsayısız tahmin, k'si 1'den küçük oyunlarda
    fazla çıkar ve ekran kartının sınırladığı ölçümleri yanlışlıkla işlemci sınırlı sayardı (Blood of Dawnwalker,
    06.12.2026: tahmin 103, tavan 113, ölçülen 60). Oyunun işlemci gereksinimi yoksa None."""
    _, tavan = _gpu_ve_tavan(o, p, ayar)
    if not tavan:
        return None
    return fps / (tavan * (o.get("ek") or {}).get("tum", 1.0))


def gpu_tahmini(o, p, ayar):
    """İşlemci tavanı uygulanmadan katsayısız tahmin (ek.tum, RAM ve VRAM dahil) ve sınırlayan ("GPU" ya da "RAM").
    Ölçüm işlemci tavanından uzaksa (olcum_yakinligi < CPU_YAKIN) ölçülen FPS'i ekran kartı belirlemiştir; motorda
    k tavandan önce ekran kartı FPS'ine çarpıldığı için oran bu tahmine göre alınır."""
    sade = {**o, "oner": {**(o.get("oner") or {}), "cpu": None}, "min": {**(o.get("min") or {}), "cpu": None}}
    return ham_tahmin(sade, p, ayar)


def ham_tahmin(o, p, ayar):
    """Katsayısız tahmin ve sınırlayan ("GPU", "CPU", "RAM")."""
    rec = o.get("oner") or {}
    mn = o.get("min") or {}
    ek = o.get("ek") or {}
    f, tavan = _gpu_ve_tavan(o, p, ayar)
    if tavan is not None:
        tavan *= TAVAN_AYAR[ayar]
    sin = "GPU"
    if tavan is not None and f > tavan:
        f, sin = tavan, "CPU"
    f *= ek.get("tum", 1.0)
    hedef = rec.get("ram") or mn.get("ram")
    if hedef and p["r"] < hedef:
        if mn.get("ram") and p["r"] < mn["ram"]:
            f *= 0.55
            sin = "RAM"
        else:
            f *= 0.97 if p["r"] >= 16 else 0.88
    v = p["v"]
    if v > 0:
        if mn.get("vram") and v < mn["vram"]:
            f *= VMIN[ayar]
        elif rec.get("vram") and v < rec["vram"]:
            f *= VREC[ayar]
    return f, sin


# --- Katsayı hesabı -----------------------------------------------------------------------------
def harita_tablosu(yol=HARITALAR):
    """{"appid": {"harita_id": c_tahmin}} (sıra korunmaz, sadece katsayılar)"""
    try:
        d = json.load(open(yol, encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return {a: {h["id"]: float(h.get("c", 1.0)) for h in v}
            for a, v in d.items() if not a.startswith("_") and isinstance(v, list)}


def _agirlikli(on_deger, on_agirlik, liste):
    pay = on_agirlik * math.log(on_deger) + sum(l * n for l, n in liste)
    return math.exp(pay / (on_agirlik + sum(n for _, n in liste)))


def _sinir_kaydi(s, o, g, c, ram, ayar, fps, n, yakin, **ek):
    kayit = {"kaynak": s.get("kaynak") or "kullanici", "oyun_id": o["id"], "gpu": g["ad"], "cpu": c["ad"], "ram": ram,
             "ayar": ayar, "harita": (s.get("harita") or "").strip(), "fps": round(fps, 1), "cihaz": n,
             "yakinlik": round(yakin, 3), **ek}
    kayit.update({a: s[a] for a in ("video", "bas") if s.get(a) is not None})
    return kayit


def olcum_tavani(o, p, ayar):
    """Ölçülen FPS'in karşılaştırılacağı işlemci tavanı: motorun kc'siz ve ayar çarpansız (TAVAN_AYAR) tavanı x ek.tum
    (olcum_yakinligi'nin paydası). Oyunun işlemci gereksinimi yoksa None."""
    _, tavan = _gpu_ve_tavan(o, p, ayar)
    return tavan * (o.get("ek") or {}).get("tum", 1.0) if tavan else None


def _karar_anahtari(s):
    """YouTube ölçümünün kimliği ("video@bas"); videosu olmayan grup (kullanıcı) için None."""
    return f"{s['video']}@{s.get('bas') or 0}" if s.get("video") else None


def _karar(kararlar, s, karar):
    a = _karar_anahtari(s)
    if kararlar is not None and a:
        kararlar[a] = karar


def katsayilari_hesapla(gruplar, oyunlar, parcalar, elle, haritalar=None, cpu_sinirli=None, onceki=None,
                        kilit_sinirli=None, kararlar=None, tavan_duzeltmesi=True, karma_satirlari=None, sayim=None):
    """gruplar: kalibrasyon_ozeti satırları. Dönüş: {appid: {"k", ["kc", "kcAyar"], "cihaz", "grup", ["haritalar"]}}
    cpu_sinirli: liste verilirse işlemci sınırlı (k'ya girmeyen) gruplar buna eklenir.
    kilit_sinirli: liste verilirse oyunun FPS kilidine dayanmış (k'ya girmeyen) gruplar buna eklenir.
    onceki: bir önceki topluluk_katsayilari.json sözlüğü verilirse kullanıcı kaynaklı ani sıçramalar sınırlanır.
    kararlar: sözlük verilirse her YouTube grubunun kararı ("k", "kc", "cpu", "diger") "video@bas" anahtarıyla yazılır.
    karma_satirlari: liste verilirse k'ya giren her YouTube ölçümü karma eğitim satırı olarak eklenir (karma_model.ogren).
    sayim: sözlük verilirse kullanıcı gruplarının sayıları yazılır: "gelen", "giren" (k'ya), "uzak" (oranı
    ORAN_SINIRI_KULLANICI dışında; k'ya girmez).
    k'sine YouTube ölçümü giren oyunda kullanıcı grupları k'yi, onlarsız hesaplanan k'den en çok MAKS_KULLANICI_ETKISI kat
    uzaklaştırabilir (günlere yayılsa da; MAKS_SICRAMA yalnız bir günü sınırlar).
    İki geçiş: 1) oyun başına işlemci tavanı katsayısı kc = en büyük (ölçülen / motorun tavanı), sadece tavanı aşan
    ve oranı makul (ORAN_SINIRI) ölçümlerden; 2) k, tavanı kc ile düzeltilmiş motora göre (modül açıklaması).
    kcAyar: aynı ölçümlerden en büyük (ölçülen / (tavan x TAVAN_AYAR)); tavanı ayara göre değişen motor (0.12.2+) kc yerine
    onu kullanır. Yalnız sonuca yazılır: k, kc ve kararlar ona bakmaz.
    tavan_duzeltmesi=False: kc'siz (14.12.2026 öncesi) kural; kc'yi okumayan uygulama sürümleri için "eski" kayıt."""
    haritalar = haritalar or {}
    gpu = {g["ad"]: g for g in parcalar.get("gpu", [])}
    cpu = {c["ad"]: c for c in parcalar.get("cpu", [])}
    eski = parcalar.get("eskiAdlar", {}) or {}
    oyun = {o["id"]: o for o in oyunlar}
    sayim = {} if sayim is None else sayim
    sayim.update(gelen=0, giren=0, uzak=0)
    toplam = {}   # appid -> [(log oran, ağırlık)]        (harita etkisi çıkarılmış)
    yt_toplam = {}  # appid -> aynı listenin yalnız YouTube ölçümleri
    cihaz_toplam = {}  # appid -> gerçek toplam cihaz/ağırlık sayısı
    harita = {}   # appid -> harita -> [(log ham oran, ağırlık)]
    harita_cihaz = {}  # appid -> harita -> gerçek cihaz sayısı
    kaynak_sayisi = {}  # appid -> {"kullanici": cihaz, "youtube": ölçüm}  (uygulamadaki güven rozeti için)

    def say_ekle(o, n, yt_mi):
        cihaz_toplam[o["id"]] = cihaz_toplam.get(o["id"], 0) + n
        say = kaynak_sayisi.setdefault(o["id"], {"kullanici": 0, "youtube": 0})
        if s.get("onaysiz"):
            say["onaysiz"] = say.get("onaysiz", 0) + 1     # "youtube"un kaçı (karma_hesapla o oyuna karma yazmaz)
        if yt_mi:
            say["youtube"] += 1                  # bir YouTube ölçümü (ağırlığı YT_AGIRLIK)
        else:
            say["kullanici"] += n                # farklı cihaz sayısı

    # 1. geçiş: grupları ayıkla, oyun başına işlemci tavanı katsayısını (kc) bul
    adaylar = []
    kc_ham = {}   # appid -> en büyük ölçülen / tavan (sadece tavanı aşan, oranı makul ölçümler)
    kc_ayar = {}  # appid -> aynı ölçümlerde en büyük ölçülen / (tavan x TAVAN_AYAR)
    for s in gruplar:
        yt_mi = s.get("kaynak") == "youtube"
        sayim["gelen"] += not yt_mi
        try:
            o = oyun.get(int(s["oyun_id"]))
            g = gpu.get(eski.get(s["gpu"], s["gpu"]))
            c = cpu.get(eski.get(s["cpu"], s["cpu"]))
            ayar, fps, n = s["ayar"], float(s["fps"]), int(s["cihaz_sayisi"])
            ram = float(s.get("ram") or 16)
        except (KeyError, TypeError, ValueError):
            _karar(kararlar, s, "diger")
            continue
        en_az = YT_AGIRLIK if yt_mi else EN_AZ_CIHAZ
        if not o or not g or not c or ayar not in AYAR or fps <= 0 or n < en_az:
            _karar(kararlar, s, "diger")
            continue
        kilit_yakin = kilit_yakinligi(o, fps)
        if kilit_yakin is not None and kilit_yakin >= KILIT_YAKIN:
            if kilit_sinirli is not None:
                kilit_sinirli.append(_sinir_kaydi(s, o, g, c, ram, ayar, fps, n, kilit_yakin, kilit=fps_kilidi(o)))
            _karar(kararlar, s, "diger")
            continue
        pc = pc_olustur(g, c, ram, s.get("gpu_watt"))
        tavan = olcum_tavani(o, pc, ayar)
        tahmin, sin = gpu_tahmini(o, pc, ayar)
        alt_oran, ust_oran = ORAN_SINIRI if yt_mi else ORAN_SINIRI_KULLANICI
        uzak = tahmin > 0 and not alt_oran <= fps / tahmin <= ust_oran
        makul = sin == "GPU" and tahmin > 0 and not uzak
        sayim["uzak"] += uzak and not yt_mi
        if tavan and fps > tavan and makul and yt_mi:   # kc yalnızca doğrulanmış kanalların ölçümlerinden
            kc_ham[o["id"]] = max(kc_ham.get(o["id"], 1.0), fps / tavan)
            kc_ayar[o["id"]] = max(kc_ayar.get(o["id"], 1.0), fps / (tavan * TAVAN_AYAR[ayar]))
        adaylar.append((s, o, g, c, ram, ayar, fps, n, yt_mi, tavan, tahmin, sin, makul))
    kc = {a: min(KC_SINIR[1], max(KC_SINIR[0], v)) for a, v in kc_ham.items() if v > KC_SINIR[0]}
    if not tavan_duzeltmesi:
        kc = {}

    # 2. geçiş: k, tavanı kc ile düzeltilmiş motora göre
    for s, o, g, c, ram, ayar, fps, n, yt_mi, tavan, tahmin, sin, makul in adaylar:
        agirlik = n if yt_mi else min(n, MAKS_GRUP_AGIRLIK)
        kc_o = kc.get(o["id"], 1.0)
        if tavan and fps >= CPU_YAKIN * tavan * kc_o:
            # Ölçüm (kc ile düzeltilmiş) işlemci tavanına yakın ya da onu belirleyen ölçüm: işlemci de sınırlamış
            # olabilir. Düzeltilmiş tavandan uzak ölçüm (ham tavanı aşsa da) kart sınırlıdır, aşağıda k'ya girer.
            # Anonim kullanıcı grupları tavanı değiştiremez (günlük sıçrama sınırı yalnız k'da): ham tavanı aşan
            # bildirimleri de eskisi gibi işlemci sınırlı sayılır.
            tavani_asti = tavan_duzeltmesi and yt_mi and fps > tavan
            if tavani_asti and not makul:     # uç oran: okuma ya da eşleştirme hatası olabilir
                _karar(kararlar, s, "diger")
                continue
            if not (tavani_asti and fps >= tahmin):
                # Kart tahmini ölçümün üstünde: ölçümü işlemci belirlemiş olabilir, k'ya girmez. Tavanı aşan YouTube
                # ölçümü yine de oyunun tavanını düzeltti ("kc"); aşmayan "cpu". (Kart tahmini ölçümün altındaysa
                # kart en az bu kadar FPS verdi: oran k için alt sınırdır, k'ya girer; Overwatch 2 Düşük 377.)
                if cpu_sinirli is not None:
                    cpu_sinirli.append(_sinir_kaydi(s, o, g, c, ram, ayar, fps, n, fps / tavan,
                                                    **({"kc": round(kc_o, 3)} if kc_o > 1 else {})))
                if tavani_asti:
                    say_ekle(o, n, yt_mi)
                _karar(kararlar, s, "kc" if tavani_asti else "cpu")
                continue
        if sin != "GPU" or tahmin <= 0:      # RAM yetmiyor: ölçülen FPS'i bellek belirliyor
            _karar(kararlar, s, "diger")
            continue
        if not makul:                         # uç oran
            _karar(kararlar, s, "diger")
            continue
        oran = fps / tahmin
        h = (s.get("harita") or "").strip()
        tablo = haritalar.get(str(o["id"]), {})
        if h:
            if h not in tablo:      # bilinmeyen / havuzdan çıkmış harita: kullanılmaz
                _karar(kararlar, s, "diger")
                continue
            harita.setdefault(o["id"], {}).setdefault(h, []).append((math.log(oran), agirlik))
            harita_cihaz.setdefault(o["id"], {})[h] = harita_cihaz.get(o["id"], {}).get(h, 0) + n
            oran /= tablo[h]        # oyun katsayısı için harita etkisini çıkar
        toplam.setdefault(o["id"], []).append((math.log(oran), agirlik))
        if yt_mi:
            yt_toplam.setdefault(o["id"], []).append((math.log(oran), agirlik))
        else:
            sayim["giren"] += 1
        say_ekle(o, n, yt_mi)
        if karma_satirlari is not None and yt_mi and not s.get("onaysiz"):
            karma_satirlari.append({"oyun": o["id"], "kart": g["ad"], "ayar": ayar, "y": math.log(oran), "agirlik": 1.0})
        _karar(kararlar, s, "k")
    sonuc = {}
    for appid in sorted(set(toplam) | set(kc)):
        liste = toplam.get(appid, [])
        k0 = elle.get(str(appid))
        on = (k0 or 1.0, ON_AGIRLIK_ELLE if k0 else ON_AGIRLIK_YOK)
        k = _agirlikli(*on, liste)
        say = kaynak_sayisi.get(appid, {})
        if onceki is not None and say.get("kullanici", 0) > 0:
            eski_kayit = onceki.get(str(appid)) if isinstance(onceki, dict) else None
            ref_k = None
            if isinstance(eski_kayit, dict) and eski_kayit.get("k") and eski_kayit.get("youtube", 0) == say.get("youtube", 0):
                ref_k = float(eski_kayit["k"])
            elif say.get("youtube", 0) == 0:
                ref_k = float(k0 or 1.0)
            if ref_k is not None and ref_k > 0:
                k = min(ref_k * MAKS_SICRAMA, max(ref_k / MAKS_SICRAMA, k))
        if appid in yt_toplam:
            k_yt = _agirlikli(*on, yt_toplam[appid])   # kullanıcı grubu yoksa k'nin kendisi
            k = min(k_yt * MAKS_KULLANICI_ETKISI, max(k_yt / MAKS_KULLANICI_ETKISI, k))
        k = min(SINIR[1], max(SINIR[0], k))
        kayit = {"k": round(k, 3), "cihaz": cihaz_toplam.get(appid, sum(n for _, n in liste)), "grup": len(liste),
                 **say}
        if appid in kc:
            kayit["kc"] = round(kc[appid], 3)
            kayit["kcAyar"] = round(min(KC_SINIR[1], kc_ayar[appid]), 3)
        tablo = haritalar.get(str(appid), {})
        hs = {}
        for h, hl in harita.get(appid, {}).items():
            # ham oran = k x c  ->  c = ham oran / k
            hl2 = [(l - math.log(k), n) for l, n in hl]
            c = _agirlikli(tablo[h], ON_AGIRLIK_HARITA, hl2)
            hs[h] = {"c": round(min(HARITA_SINIR[1], max(HARITA_SINIR[0], c)), 3),
                     "cihaz": harita_cihaz.get(appid, {}).get(h, sum(n for _, n in hl))}
        if hs:
            kayit["haritalar"] = hs
        sonuc[str(appid)] = kayit
    return sonuc


def karma_egitimi(satirlar, elle, temeller):
    """Karma modelin eğitim satırları: katsayilari_hesapla'nın karma_satirlari'ndan ve elle ölçülmüş k'lardan
    (ayarsız), Minecraft ailesi (temeller: {sürüm id: ana oyun id}) hariç."""
    aile = set(temeller) | set(temeller.values())
    return [s for s in satirlar if s["oyun"] not in aile] + [
        {"oyun": int(a), "kart": ELLE_KART, "ayar": None, "y": math.log(k), "agirlik": ELLE_AGIRLIK}
        for a, k in elle.items() if int(a) not in aile]


def karma_hesapla(satirlar, sonuc, parcalar, elle, temeller=None):
    """{"kart": {ad: fk}, "oyun": {"appid": {"k", "ayar"}}, "kullanici": [appid, ...]}. sonuc: katsayilari_hesapla'nın
    çıktısı. "kullanici": k'sına kullanıcı grubu girdiği için karma almayan oyunlar (karma o bildirimleri bilmez). Onaysız
    kanalın ölçümü giren oyun da karma almaz."""
    m = karma_model.ogren(karma_egitimi(satirlar, elle, surum_temelleri() if temeller is None else temeller),
                          parcalar.get("gpu", []), AYAR)
    kullanici = sorted(a for a, v in sonuc.items() if v.get("kullanici", 0) > 0)
    bilmedigi = set(kullanici) | {a for a, v in sonuc.items() if v.get("onaysiz")}
    return {"kart": m["kart"], "oyun": {str(a): v for a, v in m["oyun"].items() if str(a) not in bilmedigi},
            "kullanici": kullanici}


REFERANS_KANAL = "UCYcVUqtQ0Bjl_h9qyWu969Q"   # zWORMz Gaming: okumaları videolarla elle doğrulanmış referans
# Kanalın onayı yalnız bu modellerin okumaları için geçerli (diğer modellerin okumaları kalibrasyona girmez).
# Benchmark Blitzz (2026-12-15): Lite bu kanalın ekranında 1% LOW'u FPS diye okuyor; gemini-4-hydrogen 5 elle
# kontrolün hepsinde ±%2 içinde. youtube_fps.py kanalı yalnız bu modellerle (sırayla) okutur.
KANAL_IZINLI_MODELLER = {"UCAB89lnjc4d84tWcJ3T01gw": ("gemini-4-hydrogen", "gemini-3.8-flash")}
KANAL_FARK = 0.15            # referansa uzaklık (oyun başına medyanların medyanı) bunun altındaysa kanal "dogrulandi"
KANAL_FARK_DUSUR = 0.20      # onaylı kanal bu uzaklıkta hemen düşer; arada (%15-20) ancak iki ayrı gün üst üste aşarsa
KANAL_EN_AZ_CAKISMA = 3      # karar için en az bu kadar oyun + kart + ayar çakışması
KANAL_EN_AZ_OYUN = 2         # ... ve en az bu kadar farklı oyundan (tek oyun kanalı onaylatamaz)
LAPTOP_EN_AZ_CIHAZ = 2       # laptop kanalının topluluk çakışması: o oyun + kart + ayarda en az bu kadar cihaz
# Laptop kanallarının kartları için topluluk bildirimlerinde kabul edilen TGP aralığı (W); watt'ı boş bildirim dahil.
# Benchmark Blitzz: RTX 3050 Laptop 4GB 75 W, RTX 5050 Laptop 85 W.
LAPTOP_TGP_ARALIK = {"RTX 3050 Laptop 4GB": (60, 90), "RTX 5050 Laptop": (70, 100)}


def laptop_toplulugu(cagir, araliklar=None):
    """Kart başına TGP aralığıyla laptop_dogrulama_ozeti satırları; her çağrıdan yalnız o kartın satırları alınır.
    cagir(govde) -> satırlar ya da None. Herhangi bir çağrı olmazsa None (önceki sonuç korunur)."""
    satirlar = []
    for gpu, (en_az, en_cok) in (araliklar or LAPTOP_TGP_ARALIK).items():
        r = cagir({"p_en_az": LAPTOP_EN_AZ_CIHAZ, "p_watt_min": en_az, "p_watt_max": en_cok})
        if r is None:
            return None
        satirlar += [x for x in r if x.get("gpu") == gpu]
    return satirlar


def _cakisma_anahtari(k):
    """İki kanalın ölçümü bu anahtar aynıysa karşılaştırılabilir (işlemci farklı olabilir)."""
    if (k.get("durum") not in ("otomatik", "onayli") or k.get("sinirli") or not k.get("fps") or not k.get("oyun_id")
            or not k.get("gpu") or not k.get("ayar")):
        return None
    return (k["oyun_id"], k["gpu"], k["ayar"], k.get("cozunurluk"), k.get("olcekleme"), bool(k.get("fg")),
            bool(k.get("rt")), bool(k.get("dlss5")), bool(k.get("performans_modu")), bool(k.get("eski_surum")))


def _medyan(v):
    s = sorted(v)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2


def _fark_ozeti(farklar):
    """[(oyun_id, göreli fark)] -> {"cakisma", "oyun", "medyan_fark"}. Fark, oyun başına medyanların medyanı: her
    oyunun bir oyu var, çok çakışması olan tek oyun (ör. 8 çakışmanın 3'ü Fortnite) sonucu belirlemez."""
    oyun = {}
    for o, f in farklar:
        oyun.setdefault(o, []).append(f)
    return {"cakisma": len(farklar), "oyun": len(oyun),
            "medyan_fark": round(_medyan([_medyan(v) for v in oyun.values()]), 3) if oyun else None}


def _yeterli(d):
    """Çakışma özeti karar vermeye yetiyor mu ("oyun" yazılmamış eski kayıt yeterli sayılır)"""
    return ((d.get("cakisma") or 0) >= KANAL_EN_AZ_CAKISMA and d.get("medyan_fark") is not None
            and d.get("oyun", KANAL_EN_AZ_OYUN) >= KANAL_EN_AZ_OYUN)


def _kanal_karari(ozetler, eski, gun):
    """-> (durum, asim). ozetler: çakışma özetleri (laptop kanalında referans + topluluk; biri tutarsa yeter).
    Onaylı kanal gidip gelmesin: fark KANAL_FARK_DUSUR'a ulaşırsa hemen, yoksa şart iki ayrı günün hesabında üst üste
    tutmazsa düşer. asim: şartın ilk tutmadığı gün. gun None (yalnız okuyan hesap): gün sayılmaz."""
    ozetler = [d for d in ozetler if _yeterli(d)]
    if any(d["medyan_fark"] < KANAL_FARK for d in ozetler):
        return "dogrulandi", None
    if eski.get("durum") != "dogrulandi" or any(d["medyan_fark"] >= KANAL_FARK_DUSUR for d in ozetler):
        return "kontrol", None
    asim = eski.get("asim")
    if gun and asim and gun > asim:
        return "kontrol", None
    return "dogrulandi", asim or gun


def kanal_dogrulamasi(olcumler, kanallar=None, adlar=None, gun=None):
    """{kanal: {"durum": "dogrulandi" | "kontrol", "cakisma": n, "oyun": n, "medyan_fark": 0.08, ["asim"], ...}}.
    kanallar: ayar.json'daki eski kayıtlar ("ad" ve "elle" korunur; "durum" ve "asim" kararı etkiler, _kanal_karari);
    adlar: {kanal: ad} (youtube_fps.KANALLAR); gun: durumu kaydeden çalıştırmanın günü (kalibrasyon ve geri test vermez)."""
    kanallar, adlar = kanallar or {}, adlar or {}
    fpsler = {}
    for k in olcumler:
        a = _cakisma_anahtari(k)
        if a and k.get("kanal"):
            fpsler.setdefault(k["kanal"], {}).setdefault(a, []).append(float(k["fps"]))
    ref = {a: _medyan(v) for a, v in fpsler.get(REFERANS_KANAL, {}).items()}
    sonuc = {}
    gorulen = {k["kanal"] for k in olcumler if k.get("kanal") and not k.get("onaysiz")}   # aramayla bulunan kanal kaydedilmez
    for kanal in sorted(gorulen | set(kanallar) | set(adlar) | {REFERANS_KANAL}):
        eski = kanallar.get(kanal) if isinstance(kanallar.get(kanal), dict) else {}
        kayit = {}
        if adlar.get(kanal) or eski.get("ad"):
            kayit["ad"] = adlar.get(kanal) or eski["ad"]
        if kanal == REFERANS_KANAL:
            kayit.update(durum="dogrulandi", referans=True)
        else:
            ozet = _fark_ozeti([(a[0], abs(_medyan(v) - ref[a]) / ref[a])
                                for a, v in fpsler.get(kanal, {}).items() if a in ref])
            ozetler = [ozet]
            if eski.get("laptop") and isinstance(eski.get("topluluk"), dict):
                ozetler.append(eski["topluluk"])   # ikinci yol: topluluk çakışmaları (Günlük hesaplar)
            durum, asim = _kanal_karari(ozetler, eski, gun)
            if eski.get("elle") in ("dogrulandi", "kontrol"):
                durum, asim = eski["elle"], None
                kayit["elle"] = durum
            kayit.update(durum=durum, **ozet)
            if asim:
                kayit["asim"] = asim
            if eski.get("laptop"):
                kayit["laptop"] = True
                if isinstance(eski.get("topluluk"), dict):
                    kayit["topluluk"] = eski["topluluk"]
        sonuc[kanal] = kayit
    return sonuc


def _bugun():
    return datetime.datetime.now(datetime.timezone.utc).date().isoformat()


def kanal_durumlarini_kaydet(olcum_yol=YT_OLCUMLER, ayar_yol=YT_AYAR, adlar=None, bugun=None):
    """ayar.json "kanallar"ı ölçümlerden yeniden yazar (değiştiyse). Dönüş: kanallar sözlüğü."""
    try:
        ayar = json.load(open(ayar_yol, encoding="utf-8"))
        olcumler = json.load(open(olcum_yol, encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    kanallar = kanal_dogrulamasi(olcumler, ayar.get("kanallar"), adlar, gun=bugun or _bugun())
    if kanallar != ayar.get("kanallar"):
        ayar["kanallar"] = kanallar
        with open(ayar_yol, "w", encoding="utf-8") as f:
            json.dump(ayar, f, ensure_ascii=False, indent=1)
            f.write("\n")
    return kanallar


def topluluk_farklari(olcumler, kanal, topluluk, en_az=LAPTOP_EN_AZ_CIHAZ):
    """Laptop kanalının ölçümleriyle topluluk ortancaları arasındaki göreli farklar: [(oyun_id, fark)], çakışma
    başına bir tane.
    Sıkı eşleşme: oyun + kart + ayar seviyesi, 1080p, ölçekleme / FG / RT / DLSS 5 kapalı, topluluk grubunda en
    az en_az cihaz. topluluk: laptop_dogrulama_ozeti satırları {oyun_id, gpu, ayar, fps, cihaz_sayisi}."""
    tp = {(r.get("oyun_id"), r.get("gpu"), r.get("ayar")): float(r["fps"]) for r in topluluk or []
          if (r.get("cihaz_sayisi") or 0) >= en_az and r.get("fps")}
    fpsler = {}
    for k in olcumler:
        if (k.get("kanal") != kanal or k.get("tur") == "cpu" or not _cakisma_anahtari(k)
                or k.get("cozunurluk") != 1080 or k.get("olcekleme") != "kapali" or k.get("fg") or k.get("rt")
                or k.get("dlss5") or k.get("performans_modu")):
            continue
        fpsler.setdefault((k["oyun_id"], k["gpu"], k["ayar"]), []).append(float(k["fps"]))
    return [(a[0], abs(_medyan(v) - tp[a]) / tp[a]) for a, v in sorted(fpsler.items(), key=str) if a in tp]


def laptop_dogrulamasi_kaydet(topluluk, olcum_yol=YT_OLCUMLER, ayar_yol=YT_AYAR, bugun=None):
    """Günlük: "laptop": true kanallar için topluluk çakışmalarını ayar.json'a yazar (sadece sayı ve medyan fark)
    ve bu kanalların durumunu yeniden hesaplar (diğerlerini YouTube çalıştırması yazar; burada gün sayılmasın).
    topluluk None (Supabase'e ulaşılamadı): dosyaya dokunulmaz, None döner.
    Dönüş: {kanal: kayıt} (sadece laptop kanalları)."""
    if topluluk is None:
        return None
    try:
        ayar = json.load(open(ayar_yol, encoding="utf-8"))
        olcumler = json.load(open(olcum_yol, encoding="utf-8"))
    except (OSError, ValueError):
        return None
    celiski_isaretle(olcumler, os.path.join(os.path.dirname(olcum_yol), CELISKILER))
    kanallar = {a: dict(v) for a, v in (ayar.get("kanallar") or {}).items()}
    for kanal, d in kanallar.items():
        if d.get("laptop"):
            d["topluluk"] = _fark_ozeti(topluluk_farklari(olcumler, kanal, topluluk))
    hesap = kanal_dogrulamasi(olcumler, kanallar, gun=bugun or _bugun())
    yeni = {a: hesap[a] if d.get("laptop") else d for a, d in kanallar.items()}
    if yeni != ayar.get("kanallar"):
        ayar["kanallar"] = yeni
        with open(ayar_yol, "w", encoding="utf-8") as f:
            json.dump(ayar, f, ensure_ascii=False, indent=1)
            f.write("\n")
    return {a: v for a, v in yeni.items() if v.get("laptop")}


def dogrulanmis_kanallar(olcumler, kanallar=None):
    """k'ya girebilecek kanalların kümesi."""
    return {a for a, v in kanal_dogrulamasi(olcumler, kanallar).items() if v["durum"] == "dogrulandi"}


KALIBRASYONA_GIREN = ("k", "kc", "cpu")   # kanalı onaylı ve kalibrasyonda kullanılan ölçümün kararı


def kanal_degisimleri(eski, yeni, olcum_yol=YT_OLCUMLER, ayar_yol=YT_AYAR):
    """Önceki ve yeni kalibrasyon kararlarından ({"video@bas": karar}) onay durumu değişen kanallar:
    [{"kanal", "ad", "durum", "sayi"}]; sayi: kalibrasyona giren (dogrulandi) ya da çıkan (kontrol) ölçüm sayısı.
    Onaysız kanalın her ölçümünün kararı "kanal"dır (youtube_gruplari)."""
    try:
        ayar = json.load(open(ayar_yol, encoding="utf-8"))
        olcumler = json.load(open(olcum_yol, encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not ayar.get("kalibrasyona_kat"):
        return []
    kanal_olcumleri = {}
    for k in olcumler:
        if k.get("kanal") and not k.get("onaysiz") and _karar_anahtari(k):
            kanal_olcumleri.setdefault(k["kanal"], set()).add(_karar_anahtari(k))
    sonuc = []
    for kanal, anahtarlar in sorted(kanal_olcumleri.items()):
        ortak = [a for a in anahtarlar if a in eski and a in yeni]
        onayli_e, onayli_y = (all(d[a] != "kanal" for a in ortak) for d in (eski, yeni))
        if not ortak or onayli_e == onayli_y:
            continue
        giren_e, giren_y = ({a for a in anahtarlar if d.get(a) in KALIBRASYONA_GIREN} for d in (eski, yeni))
        kayit = (ayar.get("kanallar") or {}).get(kanal) or {}
        sonuc.append({"kanal": kanal, "ad": kayit.get("ad") or kanal, "durum": "dogrulandi" if onayli_y else "kontrol",
                      "sayi": len(giren_y - giren_e if onayli_y else giren_e - giren_y)})
    return sonuc


def cpu_ham_metni(k):
    """Uyarı/rapor için YouTube ölçümünün okunan işlemci metni (cpu_ham, cpu_denendi)."""
    h = k.get("cpu_ham")
    if h:
        return f'"{h}"'
    if h == "":
        return "açıklamada işlemci yok"
    return "açıklama alınamadı" if k.get("cpu_denendi") else "ham metin kayıtlı değil"


def _kosullar_uygun(k):
    """Onaylı ve uygulamanın tahminiyle aynı koşulda okunmuş (1080p, ölçekleme / FG / RT kapalı, Minecraft'ta performans modu
    kurulu değil, oyunun yenilenmeden önceki sürümü değil) YouTube ölçümü mü? İşlemcisi ayrıca aranır."""
    return bool(k.get("tur") != "cpu" and k.get("cozunurluk") == 1080 and k.get("olcekleme") == "kapali" and not k.get("fg")
                and not k.get("rt") and not k.get("dlss5") and not k.get("performans_modu") and not k.get("sinirli") and not k.get("mod")
                and not k.get("eski_surum") and k.get("durum") in ("otomatik", "onayli") and k.get("oyun_id") and k.get("gpu") and k.get("ayar") in AYAR)


def _yt_grubu(k):
    """YouTube ölçümü -> kalibrasyon_ozeti satırı biçiminde grup"""
    return {"oyun_id": k["oyun_id"], "gpu": k["gpu"], "gpu_watt": None, "cpu": k["cpu"], "ram": k.get("ram") or 16,
            "ayar": k["ayar"], "harita": "", "fps": k["fps"], "cihaz_sayisi": YT_AGIRLIK, "kaynak": "youtube",
            "video": k.get("video"), "bas": k.get("bas"), **({"onaysiz": True} if k.get("onaysiz") else {})}


def celiski_isaretle(olcumler, yol=None):
    """celiskiler.json'daki testleri "kontrol"e alır (neden: "tahminle çelişiyor", "celiski": "bekliyor"); olcumler yerinde
    değişir, işaretlenenler döner. Dosyayı günlük iş yazar; olcumler.json'a YouTube işi işler. O çalışana kadar da test
    tahmine ve kanıt listesine girmesin diye bütün okuyucular bunu çağırır. Yeniden okumada doğrulanan ("celiski":
    "dogrulandi"), değeri değişen ya da elle onaylanan test işaretlenmez."""
    try:
        with open(yol or os.path.join(os.path.dirname(YT_OLCUMLER), CELISKILER), encoding="utf-8") as f:
            kayitlar = json.load(f)["kayitlar"]
        celisen = {(x["video"], x["bas"], x["oyun_id"], x["gpu"], x["ayar"], float(x["fps"])) for x in kayitlar}
    except (OSError, ValueError, KeyError, TypeError):
        return []
    sonuc = []
    for k in olcumler:
        if (isinstance(k, dict) and k.get("durum") == "otomatik" and not k.get("celiski") and k.get("tur") != "cpu" and k.get("fps")
                and (k.get("video"), k.get("bas"), k.get("oyun_id"), k.get("gpu"), k.get("ayar"), float(k["fps"])) in celisen):
            notlar = [n for n in (k.get("not") or "").split("; ") if n and n != CELISKI_NEDENI]
            k.update(durum="kontrol", celiski="bekliyor", **{"not": "; ".join(notlar + [CELISKI_NEDENI])})
            sonuc.append(k)
    return sonuc


def kanal_anahtari(ad):
    """Kanal adının karşılaştırma biçimi: "Jansn  Benchmarks" = "jansnbenchmarks" (elle okumada kanalın yalnız adı var)"""
    return re.sub(r"[\W_]+", "", (ad or "").casefold())


def elle_okumalar(olcumler, yol=ELLE_OKUMALAR):
    """data/youtube/elle_okumalar.json; videosu olcumler.json'da da olan okuma atlanır (aynı test iki kez sayılmasın).
    Onaysız kanalın kaydı elle okumayı düşürmez (onun yerine onaysiz_olcumler onu atlar)."""
    try:
        with open(yol, encoding="utf-8") as f:
            okumalar = json.load(f)
    except (OSError, ValueError):
        return []
    otomatik = {k.get("video") for k in olcumler if isinstance(k, dict) and not k.get("onaysiz")}
    return [k for k in okumalar if k.get("video") not in otomatik]


def onaysiz_olcumler(olcumler, okumalar):
    """Geniş aramanın okuması doğrulanmış ölçümleri (modül açıklaması, "Onaysız ölçümler"), kuralın değerlendireceği biçimde
    ("durum": "otomatik"); videosu elle de okunmuşsa (okumalar) atlanır."""
    elle = {k.get("video") for k in okumalar}
    return [{**k, "durum": "otomatik"} for k in olcumler if isinstance(k, dict) and k.get("onaysiz")
            and k.get("okuma_onayi") in ("avg", "model") and k.get("video") not in elle]


def onaysiz_acik_mi(ayar):
    genis = ayar.get("genis_arama") if isinstance(ayar, dict) else None
    return isinstance(genis, dict) and genis.get("tahmine_kat") is True


def elle_ham_oranlar(okumalar, oyunlar, parcalar):
    """[(okuma, ln(okunan FPS / katsayısız tahmin))]; koşulu uymayan, oyunu ya da parçası tanınmayan okuma girmez.
    Gereksinim çarpanı katılmaz: çarpanlı tahminin altında kalan okuma, oyunun tahminini düşürüyor demek değildir."""
    carpanlar = gereksinim_duzeltmeleri()
    eski = parcalar.get("eskiAdlar") or {}
    gpu, cpu = ({x["ad"]: x for x in parcalar.get(t, [])} for t in ("gpu", "cpu"))
    oyun = {o["id"]: o for o in oyunlar}
    sonuc = []
    for k in okumalar:
        o = oyun.get(k.get("oyun_id"))
        g = gpu.get(eski.get(k.get("gpu"), k.get("gpu")))
        c = cpu.get(eski.get(k.get("cpu"), k.get("cpu")))
        if not (_kosullar_uygun(k) and o and g and c and (k.get("fps") or 0) > 0):
            continue
        if o["id"] in carpanlar:
            o = {a: v for a, v in o.items() if a != "ek"}
        tahmin = gpu_tahmini(o, pc_olustur(g, c, k.get("ram") or 16, None), k["ayar"])[0]
        sonuc.append((k, math.log(k["fps"] / tahmin)))
    return sonuc


def _kanal_oranlari(liste):
    """[(ölçüm, kart, ln oran)] -> {kanal adı: gerçek / tahmin oranlarının geometrik ortalaması}"""
    kanal, ad = {}, {}
    for k, _, oran in liste:
        a = kanal_anahtari(k.get("kanal_adi"))
        ad.setdefault(a, k.get("kanal_adi"))
        kanal.setdefault(a, []).append(oran)
    return {ad[a]: math.exp(sum(v) / len(v)) for a, v in kanal.items()}


def elle_gruplari(okumalar, oyunlar, parcalar, kararlar=None, otomatik=(), onaysiz=(), celisen=None):
    """Elle okumalardan kalibrasyona girenler, _yt_grubu biçiminde (kural: modül açıklaması, "Elle okumalar"). Girmeyenin
    kararı "diger" olur. otomatik: kalibrasyona giren otomatik ölçümler; elle okumalar oyunun otomatik testlerinden
    yüksekse tahmini düşürmez, zayıf kart aranmaz.
    onaysiz: onaysiz_olcumler; aynı kuralla ve kanal farkı şartıyla, elle okumalarla birlikte. Onlar sayesinde girenler (elle
    okuma dahil) "onaysiz" işaretlidir. celisen: sözlük verilirse kanalları ayrışan oyunlar {oyun: {kanal adı: oran}}."""
    eski = parcalar.get("eskiAdlar") or {}
    zayif = {g["ad"] for g in parcalar.get("gpu", []) if g["puan"] < ELLE_ZAYIF_KART}
    oyun, yabanci, giren, birlikte = {}, {}, set(), set()
    for kayitlar, tablo in ((okumalar, oyun), (onaysiz, yabanci)):
        for k, oran in elle_ham_oranlar(kayitlar, oyunlar, parcalar):
            tablo.setdefault(k["oyun_id"], []).append((k, eski.get(k["gpu"], k["gpu"]), oran))
    testler = {}
    for k, oran in elle_ham_oranlar([k for k in otomatik if k.get("oyun_id") in oyun or k.get("oyun_id") in yabanci], oyunlar, parcalar):
        testler.setdefault(k["oyun_id"], []).append(oran)

    def uygun(oyun_id, liste, kanallar):
        yeterli = len({g for _, g, _ in liste}) >= ELLE_EN_AZ_KART and len(kanallar - {None, ""}) >= ELLE_EN_AZ_KANAL
        ortalama, test = sum(oran for _, _, oran in liste) / len(liste), testler.get(oyun_id)
        dusuren = ortalama < 0 and not (test and ortalama >= sum(test) / len(test))
        return yeterli and (not dusuren or any(k["ayar"] in ("dusuk", "orta") and g in zayif for k, g, _ in liste))
    for oyun_id, liste in oyun.items():
        if uygun(oyun_id, liste, {k.get("kanal_adi") for k, _, _ in liste}):
            giren |= {_karar_anahtari(k) for k, _, _ in liste}
    for oyun_id, liste in yabanci.items():
        liste = oyun.get(oyun_id, []) + liste
        if not uygun(oyun_id, liste, {kanal_anahtari(k.get("kanal_adi")) for k, _, _ in liste}):
            continue
        oranlar = _kanal_oranlari(liste)
        if max(oranlar.values()) / min(oranlar.values()) > ONAYSIZ_KANAL_FARK:
            if celisen is not None:
                celisen[oyun_id] = {a: round(v, 2) for a, v in oranlar.items()}
        else:
            birlikte |= {_karar_anahtari(k) for k, _, _ in liste}
    gruplar = []
    for k in okumalar:
        if _karar_anahtari(k) in giren:
            gruplar.append(_yt_grubu(k))
        elif _karar_anahtari(k) in birlikte:
            gruplar.append(_yt_grubu({**k, "onaysiz": True}))
        else:
            _karar(kararlar, k, "diger")
    for k in onaysiz:                          # girmeyenin kararı "kanal" kalır (youtube_gruplari)
        if _karar_anahtari(k) in birlikte:
            gruplar.append(_yt_grubu(k))
            if kararlar is not None:
                kararlar.pop(_karar_anahtari(k), None)
    return gruplar


def _yayin_oku(ad):
    with open(os.path.join(KOK, "yayin", ad), encoding="utf-8") as f:
        return json.load(f)


def youtube_gruplari(olcum_yol=YT_OLCUMLER, ayar_yol=YT_AYAR, kararlar=None, cpu_taninmayan=None, oyunlar=None,
                     parcalar=None, celisen=None):
    """data/youtube/olcumler.json + yanındaki elle_okumalar.json -> kalibrasyon_ozeti satırı biçiminde gruplar.
    Sadece data/youtube/ayar.json'da "kalibrasyona_kat": true ise. Kullanılanlar: 1080p, ölçekleme/FG/RT
    kapalı, FPS sınırına takılmamış, otomatik onaylı ya da elle onaylanmış, doğrulanmış kanaldan ölçümler.
    kararlar: sözlük verilirse burada elenen ölçümlerin kararı yazılır ("kanal", "coz", "mod", "diger"; anahtar "video@bas").
    cpu_taninmayan: liste verilirse yalnız işlemcisi boş (tanınmamış) olduğu için elenen ölçümler eklenir
    ({"video", "bas", "oyun_id", "cpu_ham", "cpu_denendi"}); günlük çıktıda uyarı olarak listelenir.
    oyunlar, parcalar: elle okumaların kuralı için (elle_gruplari); verilmezse yayin/ klasöründen okunur.
    Onaysız kanalların ölçümleri yalnız "genis_arama": {"tahmine_kat": true} iken katılır (celisen: elle_gruplari)."""
    try:
        ayar = json.load(open(ayar_yol, encoding="utf-8"))
        olcumler = json.load(open(olcum_yol, encoding="utf-8"))
    except (OSError, ValueError, AttributeError):
        return []
    if not isinstance(ayar, dict) or not isinstance(olcumler, list):
        return []
    celiski_isaretle(olcumler, os.path.join(os.path.dirname(olcum_yol), CELISKILER))
    kat = ayar.get("kalibrasyona_kat")
    dogru = dogrulanmis_kanallar(olcumler, ayar.get("kanallar")) if kat else set()
    gruplar, otomatik = [], []
    for k in olcumler:
        if not isinstance(k, dict):
            continue
        model_uygun = (k.get("kanal") not in KANAL_IZINLI_MODELLER
                       or k.get("model") in KANAL_IZINLI_MODELLER[k.get("kanal")])
        cpu_disinda_uygun = kat and k.get("kanal") in dogru and model_uygun and _kosullar_uygun(k)
        if cpu_disinda_uygun and k.get("cpu"):
            gruplar.append(_yt_grubu(k))
            otomatik.append(k)
        else:
            # Uygulamada kanıt olarak görünebilecek ama kalibrasyona hiç girmeyen ölçüm: nedeni (kanıtta gösterilir)
            neden = ("mod" if k.get("mod") else "kanal" if kat and k.get("kanal") not in dogru else
                     "coz" if k.get("cozunurluk") != 1080 else "diger")
            _karar(kararlar, k, neden)
            if cpu_disinda_uygun and cpu_taninmayan is not None:
                cpu_taninmayan.append({"video": k.get("video"), "bas": k.get("bas"), "oyun_id": k.get("oyun_id"),
                                       "cpu_ham": k.get("cpu_ham"), "cpu_denendi": k.get("cpu_denendi")})
    if not kat:
        return []
    okumalar = elle_okumalar(olcumler, os.path.join(os.path.dirname(olcum_yol), os.path.basename(ELLE_OKUMALAR)))
    onaysiz = onaysiz_olcumler(olcumler, okumalar) if onaysiz_acik_mi(ayar) else []
    if okumalar or onaysiz:
        oyunlar = surum_farklari(_yayin_oku("oyunlar.json")) if oyunlar is None else oyunlar
        parcalar = _yayin_oku("parcalar.json") if parcalar is None else parcalar
        gruplar += elle_gruplari(okumalar, oyunlar, parcalar, kararlar, otomatik, onaysiz, celisen)
    return gruplar


GRUP_ALANLARI = ("oyun_id", "gpu", "gpu_watt", "cpu", "ram", "ayar", "harita", "fps", "cihaz_sayisi")


def son_gruplar(son_ozet=SON_OZET, cikti=CIKTI):
    """Supabase'e ulaşılamadığında kullanılacak kullanıcı grupları: (gruplar, açıklama) ya da (None, neden).
    Önce son başarılı çalıştırmanın kopyası (son_ozet); o yoksa ve yayındaki katsayıların hiçbiri kullanıcı
    bildirimine dayanmıyorsa boş liste (bilgi kaybı yok); ikisi de değilse None (katsayılar korunur)."""
    try:
        son = json.load(open(son_ozet, encoding="utf-8"))
        if isinstance(son.get("gruplar"), list):
            return son["gruplar"], f"{son.get('degisti', '?')} tarihli son bilinen kullanıcı grupları kullanıldı"
    except (OSError, ValueError, AttributeError):
        pass
    try:
        eski = json.load(open(cikti, encoding="utf-8")) if os.path.exists(cikti) else {}
        if not any((v or {}).get("kullanici", 0) > 0 for v in eski.values()):
            return [], "yayındaki katsayıların hiçbiri kullanıcı bildirimine dayanmıyordu"
    except (OSError, ValueError, AttributeError):
        pass
    return None, "son bilinen kullanıcı grupları yok"


def _elle_oyunlar():
    with open(ELLE_OYUNLAR, encoding="utf-8") as f:
        return json.load(f)


def surum_temelleri():
    """{sürüm id: ana oyun id} (data/elle_oyunlar.json "temel"; ör. Minecraft + Shader -> Minecraft)"""
    return {e["appid"]: e["temel"] for e in _elle_oyunlar() if e.get("temel") is not None}


def temel_eki(ek, k, kc):
    """Sürümün elle yazılan farkı ("ek") + ana oyunun k / kc'si -> sürüm satırının yayındaki "ek"i ya da None:
    ek.tum x kc (motor tum'u hem ekran kartı FPS'ine hem işlemci tavanına uygular), ek.gpu x k / kc."""
    ek = ek or {}
    yeni = {"gpu": round(ek.get("gpu", 1.0) * k / kc, 3), "tum": round(ek.get("tum", 1.0) * kc, 3)}
    return {a: v for a, v in yeni.items() if v != 1.0} or None


def surumleri_kur(gruplar, oyunlar, parcalar, elle, temeller=None, onceki=None):
    """Sürüm satırlarının "ek"i (elle yazılan fark) ana oyunun bu gruplarla hesaplanan k / kc'siyle birleştirilmiş oyun
    listesi (temel_eki; yayındaki satırla aynı). Sürümün kendi ölçümleri buna göre değerlendirilir: katsayısı yalnız
    ana oyun + farktan kalan sapmayı düzeltir. Verilen liste değişmez."""
    temeller = surum_temelleri() if temeller is None else temeller
    analar = {str(a) for a in temeller.values()}
    ana = katsayilari_hesapla([s for s in gruplar if str(s.get("oyun_id")) in analar], oyunlar, parcalar, elle,
                              harita_tablosu(), onceki=onceki)
    sonuc = []
    for o in oyunlar:
        if o["id"] in temeller:
            a = str(temeller[o["id"]])
            v = ana.get(a) or {}
            ek = temel_eki(o.get("ek"), float(v.get("k") or elle.get(a) or 1.0), float(v.get("kc") or 1.0))
            o = {**{x: y for x, y in o.items() if x != "ek"}, **({"ek": ek} if ek else {})}
        sonuc.append(o)
    return sonuc


def gereksinim_duzeltmeleri(yol=GEREKSINIM_DUZELTME):
    """{oyun id: yayındaki "ek"} (data/gereksinim_duzeltme.json). "gpu": ekran kartı FPS'inin çarpanı; "tavan" (TAVAN_SINIR):
    işlemci tavanının çarpanı. Motorda ek.tum ikisini de çarptığı için ek.tum = tavan, ek.gpu = gpu / tavan yazılır: ekran
    kartının verdiği FPS yalnız "gpu" kadar değişir, işlemci tavanı "tavan" kadar iner. Bir alanı geçersiz kayıt hiç okunmaz.
    Sürüm ailesi (Minecraft) alamaz; onun "ek"i elle yazılan sürüm farkıdır."""
    try:
        with open(yol, encoding="utf-8") as f:
            oyunlar = json.load(f)["oyunlar"]
    except (OSError, ValueError, KeyError):
        return {}
    temeller = surum_temelleri()
    aile = {str(i) for i in (*temeller, *temeller.values())}
    sonuc = {}
    for a, v in oyunlar.items():
        gpu, tavan = v.get("gpu", 1), v.get("tavan", 1)
        if (a in aile or not all(type(x) in (int, float) for x in (gpu, tavan)) or gpu <= 0
                or not TAVAN_SINIR[0] <= tavan <= TAVAN_SINIR[1] or gpu == tavan == 1):
            continue
        sonuc[int(a)] = {"gpu": round(gpu / tavan, 4), "tum": tavan} if tavan != 1 else {"gpu": gpu}
    return sonuc


def yazili_temelleri(yol=GEREKSINIM_DUZELTME):
    """gereksinim_duzeltmeleri'nden yalnız kaydında "yazili": true olanlar: yazılı inceleme çarpanı (motor/yazili_inceleme.py)
    bu "ek"in üstüne hesaplanır. Öteki kayıtlar (ör. Far Cry 4) o çarpanı hiç almaz."""
    try:
        with open(yol, encoding="utf-8") as f:
            secili = {int(a) for a, v in json.load(f)["oyunlar"].items() if v.get("yazili") is True}
    except (OSError, ValueError, KeyError):
        return {}
    return {a: ek for a, ek in gereksinim_duzeltmeleri(yol).items() if a in secili}


def surum_farklari(oyunlar, elle_oyunlar=None, carpanlar=None):
    """Sürüm satırlarında ve ana oyunlarında yayındaki "ek" yerine elle yazılan fark (ana oyunda başlangıç çarpanı:
    Minecraft gpu 4,0).
    Gereksinimi düzeltilen oyunda (carpanlar; None: gereksinim_duzeltmeleri) "ek" o çarpandır: yayındaki listede henüz yoksa
    eklenir, varsa üst üste binmez.
    Yayındaki "ek" ana oyunun k / kc'sini de içerir (temel_eki); hesap her gün yalnız farktan başlar, yoksa ana oyunun
    katsayısı üst üste binerdi. Hafif oyunun kendiliğinden yazılan "ek"i (HAFIF_EK) çıkarılır: ölçüm gelince yayından
    kalkar, k onun üstüne öğrenilirse tahmin 1,6 kat düşük kalırdı. Yazılı inceleme çarpanı ("yazili" işaretli "ek",
    motor/yazili_inceleme.py) aynı nedenle çıkarılır; gereksinim kaydının üstüne hesaplanmışsa geriye o kayıt kalır.
    Verilen liste değişmez."""
    if elle_oyunlar is None:
        elle_oyunlar = _elle_oyunlar()
    aile = {i for e in elle_oyunlar if e.get("temel") is not None for i in (e["appid"], e["temel"])}
    fark = {**(gereksinim_duzeltmeleri() if carpanlar is None else carpanlar),
            **{i: next((e.get("ek") for e in elle_oyunlar if e["appid"] == i), None) for i in aile}}
    elle_ekli = {e["appid"] for e in elle_oyunlar if e.get("ek")}
    fark.update({o["id"]: None for o in oyunlar if (o.get("ek") == HAFIF_EK or (o.get("ek") or {}).get("yazili"))
                 and o["id"] not in fark and o["id"] not in elle_ekli})
    return [{**{a: v for a, v in o.items() if a != "ek"}, **({"ek": fark[o["id"]]} if fark[o["id"]] else {})}
            if o["id"] in fark else o for o in oyunlar]


def calistir(ozet_getir, yayin_klasoru, cikti=CIKTI, cpu_cikti=CPU_SINIRLI, son_ozet=SON_OZET, bugun=None,
             kilit_cikti=KILIT_SINIRLI, kararlar_cikti=KARARLAR, karma_cikti=KARMA):
    """ozet_getir(): Supabase'den grupları döndürür (olmazsa None). Özet sözlüğü döndürür.
    Kullanıcı bildirimlerine ek olarak YouTube benchmark ölçümleri de kullanılır (anahtar açıksa).
    Supabase cevap verirse gruplar son_ozet'e yazılır (sadece toplu alanlar; değişmediyse dosyaya dokunulmaz).
    Ulaşılamazsa son bilinen gruplarla (son_gruplar) hesaplanır: YouTube ölçümleri yine yansır, kullanıcı
    bildirimlerinden gelen katsayılar silinmez. Son bilinen grup da yoksa dosyaya dokunulmaz."""
    gruplar = ozet_getir()
    durum = "tamam"
    if gruplar is None:
        gruplar, neden = son_gruplar(son_ozet, cikti)
        if gruplar is None:
            return {"durum": f"Supabase'e ulaşılamadı, {neden}; eski katsayılar korundu", "oyun": None}
        durum = f"Supabase'e ulaşılamadı; {neden}"
    else:
        sade = [{a: s.get(a) for a in GRUP_ALANLARI} for s in gruplar]
        try:
            eski = json.load(open(son_ozet, encoding="utf-8")).get("gruplar")
        except (OSError, ValueError, AttributeError):
            eski = None
        if sade != eski:
            gun = bugun or _bugun()
            _yaz_degistiyse(son_ozet, {"_aciklama": "Supabase kalibrasyon_ozeti'nin son cevabı (en az 3 cihazlık toplu "
                                       "gruplar). Supabase'e ulaşılamayan günlerde kullanılır.",
                                       "degisti": gun, "gruplar": sade})
    with open(os.path.join(yayin_klasoru, "oyunlar.json"), encoding="utf-8") as f:
        oyunlar = surum_farklari(json.load(f))
    with open(os.path.join(yayin_klasoru, "parcalar.json"), encoding="utf-8") as f:
        parcalar = json.load(f)
    kararlar, cpu_taninmayan = {}, []
    yt = youtube_gruplari(kararlar=kararlar, cpu_taninmayan=cpu_taninmayan, oyunlar=oyunlar, parcalar=parcalar)
    gruplar = gruplar + yt
    elle = json.load(open(ELLE, encoding="utf-8")) if os.path.exists(ELLE) else {}
    try:
        onceki_katsayilar = json.load(open(cikti, encoding="utf-8")) if os.path.exists(cikti) else {}
    except (OSError, ValueError):
        onceki_katsayilar = {}
    oyunlar = surumleri_kur(gruplar, oyunlar, parcalar, elle, onceki=onceki_katsayilar)
    cpu_sinirli, kilit_sinirli, karma_satirlari, sayim = [], [], [], {}
    sonuc = katsayilari_hesapla(gruplar, oyunlar, parcalar, elle, harita_tablosu(), cpu_sinirli,
                                onceki=onceki_katsayilar, kilit_sinirli=kilit_sinirli, kararlar=kararlar,
                                karma_satirlari=karma_satirlari, sayim=sayim)
    karma = karma_hesapla(karma_satirlari, sonuc, parcalar, elle)
    eski_kayitlari_ekle(sonuc, gruplar, oyunlar, parcalar, elle, onceki_katsayilar)
    _yaz_degistiyse(cikti, sonuc)
    kanal_degisen = kanal_degisimleri(_oku_cikti(kararlar_cikti), kararlar)
    _yaz_degistiyse(kararlar_cikti, kararlar)
    _yaz_degistiyse(karma_cikti, {"kart": karma["kart"], "oyun": karma["oyun"]})
    for liste, yol in ((cpu_sinirli, cpu_cikti), (kilit_sinirli, kilit_cikti)):
        liste.sort(key=lambda x: (x["oyun_id"], x["kaynak"], x["gpu"], x["cpu"], x["ayar"], x.get("video", ""),
                                  x.get("bas") or 0, x["harita"]))
        _yaz_degistiyse(yol, liste)
    return {"durum": durum, "oyun": len(sonuc), "grup": len(gruplar) - len(yt), "youtube": len(yt),
            "harita": sum(len(v.get("haritalar", {})) for v in sonuc.values()), "cpu_sinirli": len(cpu_sinirli),
            "kilit_sinirli": len(kilit_sinirli), "tavan": sum(1 for v in sonuc.values() if "kc" in v),
            "cpu_taninmayan": cpu_taninmayan, "karma": len(karma["oyun"]), "karma_kullanici": karma["kullanici"],
            "kanal_degisen": kanal_degisen, "kullanici_grup": sayim}


def _eski_anlam(v):
    """Kaydın kc'yi okumayan sürümler için anlamı: kc'li oyunda "eski" (yoksa None), değilse kaydın kendisi."""
    if not isinstance(v, dict):
        return None
    return v.get("eski") if "kc" in v else v


def eski_kayitlari_ekle(sonuc, gruplar, oyunlar, parcalar, elle, onceki=None):
    """kc'li her oyuna "eski": aynı grupların kc'siz kuralla sonucu (hiç ölçüm girmiyorsa None). Kullanıcı sıçrama
    sınırı (onceki) kc'li oyunda önceki "eski"ye göre uygulanır. Yan etki listeleri (cpu_sinirli, kararlar) yazılmaz:
    onlar yeni (kc'li) hesabın kararlarıdır."""
    tavanli = [a for a, v in sonuc.items() if "kc" in v]
    if not tavanli:
        return sonuc
    onceki_eski = None
    if onceki is not None:
        onceki_eski = {a: e for a, v in onceki.items() if (e := _eski_anlam(v))}
    eski = katsayilari_hesapla(gruplar, oyunlar, parcalar, elle, harita_tablosu(), onceki=onceki_eski,
                               tavan_duzeltmesi=False)
    for a in tavanli:
        sonuc[a]["eski"] = eski.get(a)
    return sonuc


def _yaz_degistiyse(yol, veri):
    try:
        eski = json.load(open(yol, encoding="utf-8")) if os.path.exists(yol) else None
    except ValueError:
        eski = None
    if veri != eski:
        with open(yol, "w", encoding="utf-8") as f:
            json.dump(veri, f, indent=1, sort_keys=True, ensure_ascii=False)


def _oku_cikti(yol):
    if not os.path.exists(yol):
        return {}
    try:
        d = json.load(open(yol, encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def katsayilar(yol=CIKTI):
    """uygulama_verisi.py için: {"appid": k}, kc'yi okumayan sürümlerin anlamıyla (kc'li oyunda "eski")."""
    try:
        return {a: e["k"] for a, v in _oku_cikti(yol).items() if (e := _eski_anlam(v))}
    except (KeyError, TypeError):
        return {}


def tavanli_kalibrasyonlar(yol=CIKTI):
    """uygulama_verisi.py için, yalnız işlemci tavanı düzeltilen (kc > 1) oyunlar: kc'yi bilen sürümlerin kullanacağı
    {"appid": {"k", "kc", ["kcAyar"], "kullanici", "youtube", "haritalar": {"harita_id": c}}}"""
    sonuc = {}
    for a, v in _oku_cikti(yol).items():
        if not (isinstance(v, dict) and isinstance(v.get("kc"), (int, float)) and v["kc"] > 1
                and isinstance(v.get("k"), (int, float))):
            continue
        sonuc[a] = {"k": v["k"], "kc": v["kc"], **({"kcAyar": v["kcAyar"]} if "kcAyar" in v else {}), "kullanici": v.get("kullanici", 0), "youtube": v.get("youtube", 0),
                    "haritalar": {h: x["c"] for h, x in (v.get("haritalar") or {}).items()}}
    return sonuc


def kararlari_oku(yol=KARARLAR):
    """kanit.py için: {"video@bas": karar} (calistir yazar). Dosya yoksa ya da bozuksa boş sözlük."""
    try:
        d = json.load(open(yol, encoding="utf-8"))
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def karma_oku(yol=KARMA):
    """parca_uret.py ("fk") ve uygulama_verisi.py ("karma") için: {"kart": {ad: fk}, "oyun": {"appid": {"k", "ayar"}}}.
    Dosya yoksa ya da bozuksa ikisi de boş."""
    d = _oku_cikti(yol)
    return {a: d[a] if isinstance(d.get(a), dict) else {} for a in ("kart", "oyun")}


def harita_katsayilari(yol=CIKTI):
    """uygulama_verisi.py için: {"appid": {"harita_id": c}} (sadece topluluktan gelenler)"""
    if not os.path.exists(yol):
        return {}
    try:
        return {a: {h: x["c"] for h, x in e.get("haritalar", {}).items()}
                for a, v in _oku_cikti(yol).items() if (e := _eski_anlam(v)) and e.get("haritalar")}
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return {}


def guven_bilgisi(yol=CIKTI):
    """uygulama_verisi.py için: {"appid": {"kullanici": 7, "youtube": 3}} (tahmini düzelten gerçek ölçümler)"""
    if not os.path.exists(yol):
        return {}
    try:
        return {a: {"kullanici": e.get("kullanici", 0), "youtube": e.get("youtube", 0)}
                for a, v in _oku_cikti(yol).items() if (e := _eski_anlam(v))}
    except (OSError, ValueError, AttributeError):
        return {}
