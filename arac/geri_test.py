"""
Kaldırır Mı? - FPS motoru geri testi
-----------------------------------
data/youtube/olcumler.json'daki gerçek ölçümleri FPS motorunun (site/fps_motoru.py = uygulamadaki
lib/motor/fps_motoru.dart) tahminiyle karşılaştırır. Motor değişikliği önerileri SADECE bu düzenekte
hatayı düşürdüğü gösterilirse kabul edilir.

Sızıntı olmasın diye oyun katsayısı (k) ve işlemci tavanı katsayısı (kc) yayin/oyunlar.json'dan ALINMAZ (oradakiler
bu ölçümlerle hesaplandı); her ölçüm için topluluk_kalibrasyon'un yöntemiyle yeniden hesaplanır:
  yok    kalibrasyonsuz: k hiç kullanılmaz (motor + 30 FPS tabanı, uygulamadaki k'siz oyun gibi)
  oyun   oyun dışarıda: ölçümün OYUNUNUN bütün YouTube ölçümleri kalibrasyondan çıkarılır; o oyunun k'si
         sadece elle ölçülmüş katsayıdan (data/oyun_katsayilari.json) gelebilir
  video  video dışarıda: sadece ölçümün VİDEOSU çıkarılır (aynı oyunun başka videoları k'ye katkı verir).
         Aynı videonun öbür ayarları aynı kart/işlemciyle ölçüldüğü için onlar da dışarıda kalır.
Uygulamadaki gibi: topluluk k'si varsa o, yoksa elle ölçülmüş k, o da yoksa k yok.
Kullanıcı bildirimleri (Supabase) şu an hiçbir oyunda yok (topluluk_katsayilari.json: "kullanici": 0); olunca
bu düzeneğe ayrıca eklenmeli.

Değerlendirilen ölçümler: ölçekleme / FG / RT / DLSS 5 kapalı, 1080p ya da 1440p (motor 4K hesaplamıyor),
otomatik ya da elle onaylı ("--kontrol" ile "kontrol" işaretliler de), FPS sınırına takılı olmayan,
oyunu ve parçaları tanınan ölçümler.

Adaylar (motor dosyaları DEĞİŞMEZ; parametreli kopya `ham` üzerinde denenir):
  a) yumuşak CPU tavanı: min(gpu, cpu) yerine (gpu^-p + cpu^-p)^(-1/p)
  b) kademeli VRAM cezası: eksik VRAM oranıyla artan çarpan (eski: iki basamak)
  c) çözünürlük ve ayar çarpanları en küçük karelerle (video sabit etkili, mevcut sabitlere doğru ridge),
     oyun bazında çapraz doğrulama: her oyun, kendisi hiç görülmeden öğrenilen çarpanlarla tahmin edilir.
Kalibrasyon parametreleri (motor değil, k hesabı; sadece "video dışarıda" modunu etkiler): ön bilgi ağırlığı,
k sınırları ve 06.12.2026 öncesi işlemci yakınlığı kuralı. Karar yalnızca video modundaki farkla verilir.
Karma model (motor/karma_model.py; uygulama 0.12.0+): kart düzeltmesi (fk) ve oyuna özel ayar çarpanları. Videolar KAT kata
bölünür; her katın ölçümleri, o kattaki videolar hiç görülmeden yeniden öğrenilen katsayılarla tahmin edilir ("Bugünkü"
sütunu da aynı katlarla). Oyun başına hatası data/guven_olcutleri.json "karma_hata" olur (karma.yuksek kararı).
Elle okumalar (data/youtube/elle_okumalar.json) hiçbir tabloya, ölçüte ve karara katılmaz; rapordaki kendi bölümlerinde
değerlendirilir (elle_raporu).
Karar kuralı: en az EN_AZ_OLCUM ölçüm ve EN_AZ_OYUN oyun; medyan yüzde hata hem "yok" hem "video" modunda
en az KABUL_PUAN puan düşmeli ve oyunlar yeniden örneklenerek (bootstrap) bulunan %95 aralığın üst ucu 0'ın
altında olmalı.

Kullanım:  python arac/geri_test.py [--kontrol] [--yaz]
           --yaz: raporu data/rapor/geri_test.md'ye de yazar
"""
import argparse
import copy
import hashlib
import json
import math
import os
import random
import re
import statistics
import sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KOK, "site"))
sys.path.insert(0, os.path.join(KOK, "motor"))
import fps_motoru as F  # noqa: E402
import kanit  # noqa: E402
import karma_model  # noqa: E402
import pcgw  # noqa: E402  (oyun motoru bilgisi: motor önseli deneyi)
import topluluk_kalibrasyon as TK  # noqa: E402

OLCUMLER = os.path.join(KOK, "data", "youtube", "olcumler.json")
RAPOR = os.path.join(KOK, "data", "rapor", "geri_test.md")
ONAYLI = ("otomatik", "onayli")
# Etiketi olcumler.json'da tutulmadığı için elle bulunan, değerlendirmeye girmemesi gereken eski kayıtlar
HARIC = {("M_IrGHVHlVE", 602): "1440p High / Low Textures: ön ayarı değiştirilmiş eski kayıt"}
# Yanlış oyuna eşleşmiş videolar: hem değerlendirmeden hem kalibrasyon kaynağından çıkarılır. (Hell Let Loose:
# Vietnam videoları 05.12'de olcumler.json'dan silindi ve eşleştirme düzeltildi; liste şimdilik boş.)
HARIC_VIDEO = {}
SINIF = ((100, "giriş (puan <100)"), (200, "orta (100-200)"), (math.inf, "üst (≥200)"))
MODLAR = {"yok": "kalibrasyonsuz", "oyun": "oyun dışarıda", "video": "video dışarıda"}
EN_AZ_OLCUM, EN_AZ_OYUN, KABUL_PUAN = 30, 10, 2.0
BOOTSTRAP, TOHUM = 2000, 20261205
RIDGE = 1.0          # log çarpan başına: mevcut sabit = 1 video içi karşılaştırma kadar ön bilgi
KADEME = {"ultra": 1.0, "yuksek": 0.7, "orta": 0.4, "dusuk": 0.15}   # b) ayara göre VRAM duyarlılığı
VARSAYILAN = {"p": None, "vram": None, "ayar": dict(F.AYAR), "coz": {1080: 1.0, 1440: F._coz_carpani(1440)}}
PARAMETRE = (("ayar", "dusuk"), ("ayar", "orta"), ("ayar", "ultra"), ("coz", 1440))   # c) öğrenilenler


# ------------------------------------------------------------------ parametreli motor
def ham(o, pc, ayar, coz, P=VARSAYILAN):
    """site/fps_motoru._ham'ın parametreli kopyası. P=VARSAYILAN iken birebir aynı sonucu verir
    (test_geri_test.py bütün oyunlarda kontrol eder). -> (fps, sınırlayan, vram_az)"""
    g, c, r = pc["gpu"], pc["cpu"], pc["ram"]
    mn = F._gereksinim(o.get("min"))
    rec = F._gereksinim(o.get("oner")) if o.get("oner") else None
    ek = o.get("ek") or {}
    ek_gpu, ek_tum = float(ek.get("gpu", 1.0)), float(ek.get("tum", 1.0))

    rec_gpu = rec["gpu"] if rec and (rec["gpu"] or 0) > 0 else None
    min_gpu = mn["gpu"] if (mn["gpu"] or 0) > 0 else None
    if rec_gpu is not None and min_gpu is not None:
        rec_s = min(rec_gpu, min_gpu * F._MAKS_ORAN)
        gpu_fps = F._K_IKISI * (g / rec_s) ** (F._US / 2) * (g / min_gpu) ** (F._US / 2)
    elif rec_gpu is not None:
        gpu_fps = F._K_ONER * (g / rec_gpu) ** F._US
    elif min_gpu is not None:
        gpu_fps = F._K_MIN * (g / min_gpu) ** F._US
    else:
        gpu_fps = F._K_MIN * (g / F._BILGISIZ_GPU) ** F._US
    k = F.etkin_k(o)
    gpu_fps *= (k if k is not None else 1.0) * ek_gpu * P["coz"].get(coz, 1.0)
    if F.fk_uygulanir(o):
        gpu_fps *= pc["fk"]

    cpu_tavan = None
    if rec and rec["cpu"] is not None and rec["cpu"] > 0:
        cpu_tavan = 100 * c / rec["cpu"]
    elif mn["cpu"] is not None and mn["cpu"] > 0:
        cpu_tavan = 60 * c / mn["cpu"]
    if cpu_tavan is not None:   # oyunun işlemci tavanı katsayısı ve ayarın tavan çarpanı (site/fps_motoru ile aynı)
        cpu_tavan *= F.tavan_kc(o)
        cpu_tavan *= F.tavan_carpani(o, ayar)

    fps = gpu_fps * F.ayar_carpani(o, ayar, P["ayar"])
    sinir = "gpu"
    if cpu_tavan is not None:
        if P["p"]:                       # a) yumuşak minimum
            sinir = "cpu" if cpu_tavan < fps else "gpu"
            fps = (fps ** -P["p"] + cpu_tavan ** -P["p"]) ** (-1 / P["p"])
        elif fps > cpu_tavan:
            fps, sinir = cpu_tavan, "cpu"
    fps *= ek_tum

    hedef_ram = rec["ram"] if rec and rec["ram"] is not None else mn["ram"]
    if hedef_ram is not None and r < hedef_ram:
        if mn["ram"] is not None and r < mn["ram"]:
            fps *= 0.55
            sinir = "ram"
        else:
            fps *= 0.97 if r >= 16 else 0.88

    vram_az = False
    v = pc["vram"] - F._vram_eki(coz)
    if pc["vram"] > 0:
        min_v, rec_v = mn["vram"], (rec["vram"] if rec else None)
        if P["vram"] is not None:        # b) kademeli: eksik oranı x ayar duyarlılığı x ölçek
            hedef = rec_v if rec_v is not None else min_v
            if hedef and v < hedef:
                fps *= max(0.4, 1 - P["vram"] * KADEME[ayar] * (hedef - v) / hedef)
                vram_az = ayar in ("ultra", "yuksek")
        elif min_v is not None and v < min_v:
            fps *= F._VRAM_MIN[ayar]
            vram_az = ayar != "dusuk"
        elif rec_v is not None and v < rec_v:
            fps *= F._VRAM_REC[ayar]
            vram_az = ayar in ("ultra", "yuksek")
    return fps, sinir, vram_az


def tahmin(o, pc, ayar="yuksek", coz=1080, P=VARSAYILAN):
    """site/fps_motoru.tahmin'in parametreli kopyası (30 FPS tabanı ve Dart yuvarlaması dahil)."""
    taban = 1.0
    if F.kaynak(o) == "gereksinim" and F.karsilar(pc, F._gereksinim(o.get("min"))):
        dusuk = ham(F.eski_tavan(o), pc, "dusuk", 1080, P)[0]
        if 0 < dusuk < 30:
            taban = 30 / dusuk
    fps, sinir, _ = ham(o, pc, ayar, coz, P)
    sonuc = max(1, min(999, int(math.floor(fps * taban + 0.5))))
    kilit = F._kilit_degeri(o)
    if kilit is not None and sonuc > kilit:
        sonuc = kilit
    return sonuc, sinir


# ------------------------------------------------------------------ veri
class Veri:
    def __init__(self, olcumler=None, oyunlar=None, parcalar=None, elle=None):
        self.temel = TK.surum_temelleri()      # {sürüm id: ana oyun id}; sürümün "ek"i burada yalnız elle yazılan fark
        def oku(yol):
            with open(yol, encoding="utf-8") as f:
                return json.load(f)
        self.olcumler = olcumler if olcumler is not None else oku(OLCUMLER)
        if olcumler is None:                   # tahminle çelişen testler üretimdeki gibi "kontrol" sayılır
            TK.celiski_isaretle(self.olcumler, os.path.join(os.path.dirname(OLCUMLER), TK.CELISKILER))
        if oyunlar is None:   # sürüm satırlarının (Minecraft + Shader) "ek"i kalibrasyondaki gibi elle yazılan fark
            oyunlar = TK.surum_farklari(oku(os.path.join(KOK, "yayin", "oyunlar.json")))
        parcalar = parcalar if parcalar is not None else oku(os.path.join(KOK, "yayin", "parcalar.json"))
        self.elle = elle if elle is not None else (oku(TK.ELLE) if os.path.exists(TK.ELLE) else {})
        # yayindaki "kalibrasyon" (kc'li oyunun k / kc'si) bu ölçümlerle hesaplandı: sızıntı olmasın diye atılır
        # (üst düzey k ise her ölçümde üzerine yazılır). "karma" ve "fk" da öyle: karma_degerlendir yeniden öğrenir
        self.oyun = {o["id"]: {a: v for a, v in o.items() if a not in ("kc", "kalibrasyon", "karma")} for o in oyunlar}
        self.gpu = {g["ad"]: {a: v for a, v in g.items() if a != "fk"} for g in parcalar.get("gpu", [])}
        self.cpu = {c["ad"]: c for c in parcalar.get("cpu", [])}
        self.eski = parcalar.get("eskiAdlar") or {}

    def parca(self, tablo, ad):
        return tablo.get(self.eski.get(ad, ad)) if ad else None


def yayindaki(veri):
    """Verinin, oyunları yayındaki uygulamanın işlemci tavanı kuralıyla hesaplanan kopyası (kanit.yayin_kurali): günlük
    denetimler için. Rapor (bu betik) her zaman yeni kuralı ölçer."""
    veri = copy.copy(veri)
    veri.oyun = {o["id"]: o for o in kanit.yayin_kurali(veri.oyun.values())}
    return veri


def kayitli_kanallar(yol=TK.YT_AYAR):
    """data/youtube/ayar.json "kanallar" (ad ve "elle" sabitlemesi için)."""
    try:
        return json.load(open(yol, encoding="utf-8")).get("kanallar") or {}
    except (OSError, ValueError, AttributeError):
        return {}


def kalibrasyon_kaynagi(olcumler, haric=True, kanallar=None):
    """topluluk_kalibrasyon.youtube_gruplari'nın seçtiği ölçümler (aynı koşul; test_geri_test kontrol eder).
    haric: yanlış oyuna eşleşmiş videolar (HARIC_VIDEO) çıkarılır; False iken üretimdeki seçimin aynısı.
    kanallar: ayar.json "kanallar" (None: dosyadan); doğrulanmamış ("kontrol") kanalların ölçümleri girmez."""
    dogru = TK.dogrulanmis_kanallar(olcumler, kayitli_kanallar() if kanallar is None else kanallar)
    return [k for k in olcumler
            if (not (haric and k.get("video") in HARIC_VIDEO) and k.get("kanal") in dogru and k.get("tur") != "cpu" and k.get("cozunurluk") == 1080 and k.get("olcekleme") == "kapali" and not k.get("fg")
                and not k.get("rt") and not k.get("dlss5") and not k.get("performans_modu") and not k.get("sinirli")
                and not k.get("mod") and not k.get("eski_surum") and k.get("durum") in ("otomatik", "onayli")
                and k.get("oyun_id") and k.get("gpu") and k.get("cpu") and k.get("ayar") in TK.AYAR)]


def genis_ayari(yol=TK.YT_AYAR):
    """data/youtube/ayar.json "genis_arama" (onaysız ölçümler tahmine katılıyor mu)."""
    try:
        return json.load(open(yol, encoding="utf-8")).get("genis_arama") or {}
    except (OSError, ValueError, AttributeError):
        return {}


def elle_kaynagi(veri):
    """Elle okumalardan ve ("tahmine_kat" açıksa) geniş aramanın onaysız ölçümlerinden üretimde kalibrasyona girenler
    (topluluk_kalibrasyon.elle_gruplari)"""
    okumalar = TK.elle_okumalar(veri.olcumler)
    return TK.elle_gruplari(okumalar, list(veri.oyun.values()),
                            {"gpu": list(veri.gpu.values()), "cpu": list(veri.cpu.values()), "eskiAdlar": veri.eski},
                            otomatik=kalibrasyon_kaynagi(veri.olcumler),
                            onaysiz=TK.onaysiz_olcumler(veri.olcumler, okumalar) if TK.onaysiz_acik_mi({"genis_arama": genis_ayari()}) else ())


def secim(veri, kontrol=False):
    """-> (değerlendirilecekler, [(ölçüm, dışlanma nedeni)])"""
    durumlar = ONAYLI + (("kontrol",) if kontrol else ())
    kanal_durumu = TK.kanal_dogrulamasi(veri.olcumler, kayitli_kanallar())
    secilen, dislanan = [], []
    for k in veri.olcumler:
        o = veri.oyun.get(k.get("oyun_id"))
        kd = kanal_durumu.get(k.get("kanal")) or {}
        kanal_etiket = f"{kd.get('ad') or k.get('kanal') or '?'} ({kd.get('durum', 'kontrol')})"
        g, c = veri.parca(veri.gpu, k.get("gpu")), veri.parca(veri.cpu, k.get("cpu"))
        if k.get("tur") == "cpu":
            neden = "CPU karşılaştırma ölçümü"
        elif k.get("video") in HARIC_VIDEO:
            neden = HARIC_VIDEO[k["video"]]
        elif (k.get("video"), k.get("bas")) in HARIC:
            neden = HARIC[(k["video"], k["bas"])]
        elif k.get("olcekleme") != "kapali" or k.get("fg") or k.get("rt") or k.get("dlss5") or k.get("performans_modu"):
            neden = "ölçekleme / FG / RT / DLSS 5 / Performance Mode açık"
        elif k.get("cozunurluk") not in (1080, 1440):
            neden = f"{k.get('cozunurluk')}p: motor sadece 1080p ve 1440p hesaplıyor"
        elif k.get("durum") not in durumlar:
            neden = f"durum: {k.get('durum')}"
        elif k.get("sinirli"):
            neden = "oyunun FPS sınırına takılı"
        elif k.get("ayar") not in F.AYAR or not k.get("fps"):
            neden = "ayar ya da FPS yok"
        elif not o or not g or not c:
            neden = "oyun / ekran kartı / işlemci tanınmadı"
        else:
            secilen.append({"video": k["video"], "bas": k["bas"], "kanal": k.get("kanal"), "kanal_etiket": kanal_etiket, "oyun_id": o["id"], "o": o, "g": g, "c": c,
                            "ram": k.get("ram") or 16, "ayar": k["ayar"], "coz": k["cozunurluk"],
                            "fps": float(k["fps"])})
            continue
        dislanan.append((k, neden))
    return secilen, dislanan


def cpu_yakinligi(o, pc, ayar, coz, P=VARSAYILAN):
    """topluluk_kalibrasyon.cpu_yakinligi'nin ham ile hesabı: ekran kartı tahmini / işlemci tavanı.
    Sınırsız işlemci (ve bol RAM, VRAM hesabı yok) ile sadece ekran kartı; sınırsız ekran kartı ile sadece tavan.
    ek.tum ikisinde de aynı olduğu için oranda sadeleşir. Tavan ayar çarpansız (F.eski_tavan): öğrenme kuralları ona
    bakmaz. Oyunun işlemci gereksinimi yoksa None."""
    o, sert = F.eski_tavan(o), {**P, "p": 0}
    temiz = {**pc, "ram": math.inf, "vram": 0}
    gpu = ham(o, {**temiz, "cpu": math.inf}, ayar, coz, sert)[0]
    tavan = ham(o, {**temiz, "gpu": math.inf}, ayar, coz, sert)[0]
    return None if math.isinf(tavan) or tavan <= 0 else gpu / tavan


def olcum_yakinligi(o, pc, ayar, coz, fps, P=VARSAYILAN):
    """topluluk_kalibrasyon.olcum_yakinligi'nin ham ile hesabı: ölçülen FPS / işlemci tavanı (ek.tum dahil).
    Sınırsız ekran kartıyla (bol RAM, VRAM hesabı yok) sadece tavan (ayar çarpansız) kalır. İşlemci gereksinimi yoksa None."""
    tavan = ham(F.eski_tavan(o), {**pc, "ram": math.inf, "vram": 0, "gpu": math.inf}, ayar, coz, {**P, "p": 0})[0]
    return None if math.isinf(tavan) or tavan <= 0 else fps / tavan


def kayit(o, k, kc, kc_ayar=None):
    """Oyun kaydı, uygulamanın okuyacağı biçimde k ve kc (varsa kcAyar) ile: kc varsa yayindaki gibi "kalibrasyon"
    nesnesinde (site/fps_motoru._kal), yoksa üst düzey k."""
    o = {**o, "k": k, "kalibrasyon": None}
    if kc is not None:
        o["kalibrasyon"] = {"k": k if k is not None else 1.0, "kc": kc, "kcAyar": kc_ayar}
    return o


def olcum_tavani(o, pc, ayar, coz, P=VARSAYILAN):
    """topluluk_kalibrasyon.olcum_tavani'nın ham ile hesabı: katsayısız, ayar çarpansız işlemci tavanı x ek.tum (sınırsız
    ekran kartı, bol RAM, VRAM hesabı yok). İşlemci gereksinimi yoksa None."""
    tavan = ham(F.eski_tavan(kayit(o, None, None)), {**pc, "ram": math.inf, "vram": 0, "gpu": math.inf}, ayar, coz,
                {**P, "p": 0})[0]
    return None if math.isinf(tavan) or tavan <= 0 else tavan


def surum_kayitlari(veri, kaynak, P=VARSAYILAN):
    """{sürüm id: satır}: sürümün farkı ("ek"), ana oyunun yalnız bu kaynakla hesaplanan k / kc'siyle birleştirilmiş
    (topluluk_kalibrasyon.surumleri_kur'un aynısı)."""
    analar = set(veri.temel.values())
    ks, kcs, _ = katsayilar_ve_tavanlar(veri, [k for k in kaynak if k["oyun_id"] in analar], P)
    sonuc = {}
    for i, ana in veri.temel.items():
        o = veri.oyun.get(i)
        if o:
            k = ks.get(ana) or veri.elle.get(str(ana)) or 1.0
            sonuc[i] = {**o, "ek": TK.temel_eki(o.get("ek"), float(k), float(kcs.get(ana) or 1.0))}
    return sonuc


def katsayilar_ve_tavanlar(veri, kaynak, P=VARSAYILAN, karma_satirlari=None):
    """topluluk_kalibrasyon.katsayilari_hesapla'nın (sadece YouTube grupları) parametreli motorla aynısı, iki geçiş:
    1) oyun başına işlemci tavanı katsayısı kc (ölçüm katsayısız tavanı aşıyor ve oranı makulse en büyük
    ölçülen / tavan), 2) k: kc ile düzeltilmiş tavanın CPU_YAKIN katına ulaşan ölçüm k'ya girmez; ancak ham tavanı
    aşan ve kart tahmininden de yüksek olan girer (oran k için alt sınır).
    Kalibrasyon adayları P'de (yoksa üretimdeki değer): "on" ön bilgi ağırlığı (oyunun elle ölçülmüş k'si
    yokken), "ksinir" k sınırları, "cpu_kural": "tahmin" iken 06.12.2026 öncesi kural (işlemci yakınlığı
    katsayısız ekran kartı tahminiyle, oran tavanlı tahminle; kc yok). -> ({appid: k}, {appid: kc}, {appid: kcAyar})
    kcAyar: aynı ölçümlerde tavan ayarın çarpanıyla (F.TAVAN_AYAR); sürümlü ana oyunda (Minecraft) yayındaki gibi yok.
    karma_satirlari: liste verilirse k'ya giren her ölçüm karma eğitim satırı olarak eklenir (üretimdeki gibi).
    Ön bilgi ağırlığı 0 iken k'ya giren ölçümü olmayan (yalnız işlemciye takılan) oyunun k'sı yoktur."""
    on_yok = P.get("on", TK.ON_AGIRLIK_YOK)
    alt, ust = P.get("ksinir", TK.SINIR)
    eski_kural = P.get("cpu_kural") == "tahmin"
    toplam, adaylar, kc_ham, kc_ayar = {}, [], {}, {}
    surumler = surum_kayitlari(veri, kaynak, P) if any(k["oyun_id"] in veri.temel for k in kaynak) else {}
    for k in kaynak:
        o = surumler.get(k["oyun_id"]) or veri.oyun.get(k["oyun_id"])
        g, c = veri.parca(veri.gpu, k["gpu"]), veri.parca(veri.cpu, k["cpu"])
        fps = float(k["fps"])
        if not o or not g or not c or fps <= 0:
            continue
        kilit = F._kilit_degeri(o)     # oyunun FPS kilidine dayanmış: k'ya girmez (kilit_sinirli)
        if kilit is not None and fps / kilit >= TK.KILIT_YAKIN:
            continue
        o = kayit(o, None, None)
        pc = F.pc_olustur(g, c, float(k.get("ram") or 16))
        if eski_kural:
            yakin = cpu_yakinligi(o, pc, k["ayar"], 1080, P)
            if yakin is not None and yakin >= TK.CPU_YAKIN:
                continue
            f, sin, _ = ham(o, pc, k["ayar"], 1080, P)
            if sin == "gpu" and f > 0 and TK.ORAN_SINIRI[0] <= fps / f <= TK.ORAN_SINIRI[1]:
                toplam.setdefault(o["id"], []).append((math.log(fps / f), TK.YT_AGIRLIK))
            continue
        tavan = olcum_tavani(o, pc, k["ayar"], 1080, P)
        f, sin, _ = ham(o, {**pc, "cpu": math.inf}, k["ayar"], 1080, P)
        makul = sin == "gpu" and f > 0 and TK.ORAN_SINIRI[0] <= fps / f <= TK.ORAN_SINIRI[1]
        if tavan and fps > tavan and makul:
            kc_ham[o["id"]] = max(kc_ham.get(o["id"], 1.0), fps / tavan)
            kc_ayar[o["id"]] = max(kc_ayar.get(o["id"], 1.0), fps / (tavan * F.TAVAN_AYAR[k["ayar"]]))
        adaylar.append((o, fps, tavan, f, makul, g["ad"], k["ayar"], k.get("onaysiz")))
    kc = {a: min(TK.KC_SINIR[1], max(TK.KC_SINIR[0], v)) for a, v in kc_ham.items() if v > TK.KC_SINIR[0]}
    for o, fps, tavan, f, makul, kart, ayar, onaysiz in adaylar:
        if tavan and fps >= TK.CPU_YAKIN * tavan * kc.get(o["id"], 1.0):   # düzeltilmiş tavana yakın
            asti = fps > tavan
            if asti and not makul:                 # uç oran
                continue
            if not (asti and fps >= f):            # "kc" ya da "cpu": k'ya girmez
                continue
        if not makul:
            continue
        toplam.setdefault(o["id"], []).append((math.log(fps / f), TK.YT_AGIRLIK))
        if karma_satirlari is not None and not onaysiz:
            karma_satirlari.append({"oyun": o["id"], "kart": kart, "ayar": ayar, "y": math.log(fps / f), "agirlik": 1.0})
    sonuc = {}
    for appid in sorted(set(toplam) | set(kc)):
        k0 = veri.elle.get(str(appid))
        agirlik, liste = TK.ON_AGIRLIK_ELLE if k0 else on_yok, toplam.get(appid, [])
        if not agirlik and not liste:
            continue
        k = TK._agirlikli(k0 or 1.0, agirlik, liste)
        sonuc[appid] = round(min(ust, max(alt, k)), 3)
    ana = set(veri.temel.values())
    return (sonuc, {a: round(v, 3) for a, v in kc.items()},
            {a: round(min(TK.KC_SINIR[1], kc_ayar[a]), 3) for a in kc if a not in ana})


def katsayilar(veri, kaynak, P=VARSAYILAN):
    """katsayilar_ve_tavanlar'ın sadece k'ları: {appid: k}"""
    return katsayilar_ve_tavanlar(veri, kaynak, P)[0]


def oyun_katsayisi(veri, kaynak, s, mod, P, onbellek):
    """Ölçüm s'nin oyunu için uygulamanın kullanacağı (k, kc, kcAyar) (sızıntısız). None = yok."""
    if mod == "yok":
        return None, None, None
    alan = "oyun_id" if mod == "oyun" else "video"
    anahtar = (alan, s[alan])
    if anahtar not in onbellek:
        onbellek[anahtar] = katsayilar_ve_tavanlar(veri, [k for k in kaynak if k[alan] != s[alan]], P)
    k, kc, kc_ayar = (x.get(s["oyun_id"]) for x in onbellek[anahtar])
    return (k if k is not None else veri.elle.get(str(s["oyun_id"]))), kc, kc_ayar


def oyun_satiri(veri, kaynak, s, mod, P, onbellek):
    """Ölçüm s'nin oyun satırı. Sürüm satırında (Minecraft + Shader) ana oyunun k / kc'si de eklidir; ölçümün videosu
    ana oyunun hesabına hiçbir modda girmez (aynı videoda iki sayfanın da bölümü olabilir)."""
    if mod == "yok" or s["oyun_id"] not in veri.temel:
        return s["o"]
    anahtar = ("satir", s["video"])
    if anahtar not in onbellek:
        onbellek[anahtar] = surum_kayitlari(veri, [k for k in kaynak if k["video"] != s["video"]], P)
    return onbellek[anahtar][s["oyun_id"]]


def gpu_sinifi(g):
    return next(ad for ust, ad in SINIF if g["puan"] < ust)


def degerlendir(veri, secilen, kaynak, mod, P=VARSAYILAN):
    """Her ölçüm için tahmin ve yüzde hata ((tahmin - ölçüm) / ölçüm)."""
    onbellek, satirlar = {}, []
    for s in secilen:
        k, kc, kc_ayar = oyun_katsayisi(veri, kaynak, s, mod, P, onbellek)
        o = oyun_satiri(veri, kaynak, s, mod, P, onbellek)
        t, sinir = tahmin(kayit(o, k, kc, kc_ayar), F.pc_olustur(s["g"], s["c"], float(s["ram"])), s["ayar"],
                          s["coz"], P)
        satirlar.append({**s, "k": k, "kc": kc, "tahmin": t, "sinir": sinir, "hata": 100 * (t - s["fps"]) / s["fps"]})
    return satirlar


# ------------------------------------------------------------------ karma model
KAT = 10


def video_kati(video):
    """Videonun katı (0..KAT-1): kimliğinden, kalıcı; aynı videonun bütün ölçümleri aynı katta."""
    return int(hashlib.sha1(video.encode("utf-8")).hexdigest(), 16) % KAT


def karma_ogren(veri, kaynak):
    """Yalnız bu ölçümlerden -> ({appid: k}, {appid: kc}, {appid: kcAyar}, karma_model.ogren sonucu); üretimdeki hesabın aynısı."""
    satirlar = []
    katsayi = katsayilar_ve_tavanlar(veri, kaynak, karma_satirlari=satirlar)
    m = karma_model.ogren(TK.karma_egitimi(satirlar, veri.elle, veri.temel), list(veri.gpu.values()), TK.AYAR)
    onaysiz = {k["oyun_id"] for k in kaynak if k.get("onaysiz")}      # bu oyunlara karma yazılmaz (TK.karma_hesapla)
    return *katsayi, {**m, "oyun": {a: v for a, v in m["oyun"].items() if a not in onaysiz}}


def karma_modeli(veri, kaynak):
    """satir_tahminleri'nin kullandığı model: yalnız bu ölçümlerden öğrenilen katsayılar ve sürüm kayıtları"""
    return (*karma_ogren(veri, kaynak), surum_kayitlari(veri, kaynak))


def satir_tahminleri(veri, s, model, carpanlar):
    """Bir satırın (secim) -> (bugünkü motorun, karma modelin) sonuç satırı. Karma yalnız yayında yazılacağı oyuna
    (uygulama_verisi.karma_ekle: k ya da kc var, sürüm farkı yok) uygulanır; fk'nin yerini motor belirler."""
    ks, kcs, kc_ayar, m, surumler = model
    a = s["oyun_id"]
    k = ks.get(a, veri.elle.get(str(a)))
    kc = kcs.get(a)
    o = kayit(surumler.get(a, s["o"]), k, kc, kc_ayar.get(a))
    surum_farki = o.get("ek") and a not in carpanlar
    ozel = m["oyun"].get(a) if (k is not None or kc is not None) and not surum_farki else None
    sonuc = []
    for oyun, fk in ((o, 1.0), ({**o, "karma": ozel}, m["kart"].get(s["g"]["ad"], 1.0))):
        t, sinir = tahmin(oyun, F.pc_olustur({**s["g"], "fk": fk}, s["c"], float(s["ram"])), s["ayar"], s["coz"])
        sonuc.append({**s, "k": k, "kc": kc, "tahmin": t, "sinir": sinir, "hata": 100 * (t - s["fps"]) / s["fps"]})
    return tuple(sonuc)


def karma_degerlendir(veri, secilen, kaynak):
    """Video bazında KAT kat: her katın ölçümleri o kattaki videolar olmadan öğrenilen katsayılarla. -> (bugünkü
    motorun satırları, karma modelin satırları), secilen ile aynı sırada (satir_tahminleri)."""
    carpanlar = TK.gereksinim_duzeltmeleri()
    model = {}
    bugun, karma = [], []
    for s in secilen:
        kat = video_kati(s["video"])
        if kat not in model:
            model[kat] = karma_modeli(veri, [k for k in kaynak if video_kati(k["video"]) != kat])
        b, m = satir_tahminleri(veri, s, model[kat], carpanlar)
        bugun.append(b)
        karma.append(m)
    return bugun, karma


def karma_raporu(bugun, karma):
    """Raporun "Bugünkü / Karma" tablosu: tümü, ayar, kart sınıfı, laptop / masaüstü"""
    tb, tk = ozet(bugun), ozet(karma)
    aralik = bootstrap(bugun, karma)
    oyun_sayisi = len({s["oyun_id"] for s in bugun})
    r = [f"## Karma model (video bazında {KAT} kat)", "",
         "Kart düzeltmesi (fk) ve oyuna özel ayar çarpanları her katta yeniden öğrenilir; \"Bugünkü\" aynı katlarda bugünkü "
         "k / kc hesabıdır. Medyan ve ortalama yüzde hata, eksi fark = iyileşme.", "",
         "| | Ölçüm | Bugünkü medyan | Karma medyan | Fark (puan) | Bugünkü ortalama | Karma ortalama | "
         "%20 içinde (bugünkü → karma) |", "|---|---|---|---|---|---|---|---|"]
    def satir(ad, b, k):
        return (f"| {ad} | {b['n']} | {_y(b['medyan'])} | {_y(k['medyan'])} | {_y(k['medyan'] - b['medyan'], True)} | "
                f"{_y(b['ort'])} | {_y(k['ort'])} | {_y(b['yirmi'])} → {_y(k['yirmi'])} |")
    r.append(satir("**Tümü**", tb, tk))
    for baslik, anahtar in KIRILIM:
        if baslik not in ("Ayar", "GPU sınıfı", "Laptop / masaüstü"):
            continue
        gruplar = {}
        for b, k in zip(bugun, karma):
            gruplar.setdefault(anahtar(b), ([], []))
            gruplar[anahtar(b)][0].append(b)
            gruplar[anahtar(b)][1].append(k)
        r += [satir(f"{baslik}: {ad}", ozet(b), ozet(k)) for ad, (b, k) in sorted(gruplar.items())]
    r += ["", f"%95 aralık (oyunlar yeniden örneklenerek): {'—' if not aralik else f'{aralik[0]:+.1f} … {aralik[1]:+.1f}'} · "
              f"**Karar: {kalibrasyon_karari(tb['n'], oyun_sayisi, tk['medyan'] - tb['medyan'], aralik)}** (medyan en az "
              f"{KABUL_PUAN} puan düşmeli, aralığın üst ucu 0'ın altında olmalı)"]
    return r


def elle_raporu(veri):
    """Raporun "Elle okumalar" bölümü (okuma yoksa boş): diğer tablolara karışmayan okumalar, karma modelle, her biri
    kendi videosunun katı dışarıdayken."""
    secilen = []
    for k in TK.elle_okumalar(veri.olcumler):
        o, g, c = veri.oyun.get(k["oyun_id"]), veri.parca(veri.gpu, k["gpu"]), veri.parca(veri.cpu, k["cpu"])
        if o and g and c:
            secilen.append({"video": k["video"], "bas": k["bas"], "oyun_id": o["id"], "o": o, "g": g, "c": c, "ram": k["ram"],
                            "ayar": k["ayar"], "coz": k["cozunurluk"], "fps": float(k["fps"])})
    if not secilen:
        return []
    kaynak = kalibrasyon_kaynagi(veri.olcumler)
    r = ["## Elle okumalar", "",
         "data/youtube/elle_okumalar.json; yukarıdaki ve aşağıdaki tablolara, \"Güven: Yüksek\" ölçütlerine ve kararlara girmez. "
         "İlk satırda okumalar kalibrasyona hiç katılmaz, ikincide her okuma kendi videosu olmadan tahmin edilir.", "",
         "| | Ölçüm | Medyan %hata | Ortalama %hata | %20 içinde |", "|---|---|---|---|---|"]
    for ad, kullanilan in (("Elle okumalar katılmadan, karma", kaynak), ("Elle okumalar, karma", kaynak + elle_kaynagi(veri))):
        t = ozet(karma_degerlendir(veri, secilen, kullanilan)[1])
        r.append(f"| {ad} | {t['n']} | {_y(t['medyan'])} | {_y(t['ort'])} | {_y(t['yirmi'])} |")
    return r


# ------------------------------------------------------------------ "Güven: Yüksek" ölçütleri
def oyun_olcutleri(veri=None, kararlar=None):
    """{appid: {"hata": video dışarıda medyan yüzde hata, "video": katsayıya ölçümü giren video sayısı, "karma_hata":
    karma modelin video bazında KAT katlı medyan yüzde hatası (karma almayan Minecraft ailesinde yok)}}
    Hata, raporun "video" modundaki satırlarla aynıdır; oyunun katsayısı yalnız kendi (sürümse ana oyunun da)
    ölçümlerinden geldiği için kaynak oyun oyun ayrılır (saniyeler sürer). kararlar: kalibrasyon_kararlari.json; "cpu" / "diger" sayılmaz."""
    veri = veri or Veri()
    kararlar = TK.kararlari_oku() if kararlar is None else kararlar
    kaynak, secilen = {}, {}
    tum_kaynak, tum_secilen = kalibrasyon_kaynagi(veri.olcumler), secim(veri)[0]
    for k in tum_kaynak:
        kaynak.setdefault(k["oyun_id"], []).append(k)
    for s in tum_secilen:
        secilen.setdefault(s["oyun_id"], []).append(s)
    aile, karma = set(veri.temel) | set(veri.temel.values()), {}
    for s in karma_degerlendir(veri, tum_secilen, tum_kaynak)[1]:
        if s["oyun_id"] not in aile:
            karma.setdefault(s["oyun_id"], []).append(abs(s["hata"]))
    sonuc = {}
    for a in sorted(set(kaynak) & set(secilen)):
        hata = ozet(degerlendir(veri, secilen[a], kaynak[a] + kaynak.get(veri.temel.get(a), []), "video"))["medyan"]
        videolar = {k["video"] for k in kaynak[a] if kararlar.get(f"{k['video']}@{k.get('bas') or 0}") in ("k", "kc")}
        sonuc[a] = {"hata": round(hata, 1), "video": len(videolar)}
        if a in karma:
            sonuc[a]["karma_hata"] = round(statistics.median(karma[a]), 1)
    return sonuc


def olcutleri_yaz(yol=None, olcutler=None):
    """data/guven_olcutleri.json (motor/kanit.yuksek_guven okur; günlük iş kalibrasyondan hemen sonra yazar). Hata, yayındaki
    uygulamanın kuralıyla: rozet kullanıcının gördüğü tahmini anlatır."""
    olcutler = oyun_olcutleri(yayindaki(Veri())) if olcutler is None else olcutler
    with open(yol or kanit.GUVEN_OLCUTLERI, "w", encoding="utf-8") as f:
        json.dump({str(a): v for a, v in olcutler.items()}, f, indent=1, sort_keys=True)
    return olcutler


# ------------------------------------------------------------------ ölçütler
def ozet(satirlar):
    if not satirlar:
        return None
    ape = [abs(s["hata"]) for s in satirlar]
    return {"n": len(ape), "medyan": statistics.median(ape), "ort": statistics.fmean(ape),
            "yirmi": 100 * sum(a <= 20 for a in ape) / len(ape),
            "egilim": statistics.median(s["hata"] for s in satirlar)}


KIRILIM = (
    ("Çözünürlük", lambda s: f"{s['coz']}p"),
    ("Ayar", lambda s: s["ayar"]),
    ("GPU sınıfı", lambda s: gpu_sinifi(s["g"])),
    ("Laptop / masaüstü", lambda s: "laptop" if s["g"].get("laptop") else "masaüstü"),
    ("Oyun kalibrasyonu", lambda s: "kalibreli (k var)" if s["k"] is not None else "kalibresiz (k yok)"),
    # "kontrol" kanalların ölçümleri k'ya girmez ama burada değerlendirilir: referansa göre hatası görünür
    ("Kanal", lambda s: s["kanal_etiket"]),
)


def bootstrap(taban, aday, tekrar=BOOTSTRAP, tohum=TOHUM):
    """Oyunlar yeniden örneklenerek medyan yüzde hata farkının (aday - taban) %95 aralığı. Az oyunda None."""
    oyunlar = sorted({s["oyun_id"] for s in taban})
    if len(oyunlar) < 2:
        return None
    grup = {o: [(abs(t["hata"]), abs(a["hata"])) for t, a in zip(taban, aday) if t["oyun_id"] == o] for o in oyunlar}
    rnd = random.Random(tohum)
    farklar = []
    for _ in range(tekrar):
        cift = [x for _ in oyunlar for x in grup[rnd.choice(oyunlar)]]
        farklar.append(statistics.median(a for _, a in cift) - statistics.median(t for t, _ in cift))
    farklar.sort()
    return farklar[int(0.025 * tekrar)], farklar[int(0.975 * tekrar) - 1]


def karar(n, oyun_sayisi, d_yok, d_video, aralik):
    if n < EN_AZ_OLCUM or oyun_sayisi < EN_AZ_OYUN:
        return f"karar verilemez: veri az ({n} ölçüm / {oyun_sayisi} oyun; en az {EN_AZ_OLCUM} / {EN_AZ_OYUN})"
    if d_yok <= -KABUL_PUAN and d_video <= -KABUL_PUAN and aralik and aralik[1] < 0:
        return "KABUL"
    return "ret"


# ------------------------------------------------------------------ c) çarpanları öğren
def _coz(A, b):
    """Küçük doğrusal sistem (Gauss, kısmi pivot)."""
    n = len(b)
    M = [list(A[i]) + [b[i]] for i in range(n)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(M[r][i]))
        M[i], M[p] = M[p], M[i]
        for r in range(n):
            if r != i and M[r][i]:
                f = M[r][i] / M[i][i]
                M[r] = [x - f * y for x, y in zip(M[r], M[i])]
    return [M[i][n] / M[i][i] for i in range(n)]


def carpan_ogren(secilen, P0=VARSAYILAN, ridge=RIDGE):
    """Ayar (düşük/orta/ultra; yüksek = 1) ve 1440p (1080p = 1) çarpanları. Model, GPU sınırlı ölçümlerde:
    log(ölçüm / tahmin) + log(mevcut çarpanlar) = video etkisi + log(gerçek çarpanlar).
    Video etkisi (oyun katsayısı, kart puanı hatası) video içinde ortalama çıkarılarak atılır; çarpanları
    sadece AYNI videodaki farklı ayar/çözünürlük ölçümleri belirler. Ridge mevcut sabite doğru çeker:
    karşılaştırması olmayan çarpan mevcut değerinde kalır. -> (P, {parametre: destekleyen video sayısı})"""
    videolar = {}
    for s in secilen:
        f, sin, _ = ham({**s["o"], "k": None}, F.pc_olustur(s["g"], s["c"], float(s["ram"])), s["ayar"], s["coz"], P0)
        if sin != "gpu" or f <= 0:
            continue
        y = math.log(s["fps"] / f) + math.log(P0["ayar"][s["ayar"]]) + math.log(P0["coz"][s["coz"]])
        x = [1.0 if s[t] == d else 0.0 for t, d in PARAMETRE]
        videolar.setdefault(s["video"], []).append((y, x))
    n = len(PARAMETRE)
    A = [[ridge if i == j else 0.0 for j in range(n)] for i in range(n)]
    b0 = [math.log(P0[t][d]) for t, d in PARAMETRE]
    b = [ridge * v for v in b0]
    destek = {f"{t}:{d}": 0 for t, d in PARAMETRE}
    for satirlar in videolar.values():
        if len(satirlar) < 2:
            continue
        my = statistics.fmean(y for y, _ in satirlar)
        mx = [statistics.fmean(x[j] for _, x in satirlar) for j in range(n)]
        for y, x in satirlar:
            xd = [x[j] - mx[j] for j in range(n)]
            for i in range(n):
                b[i] += xd[i] * (y - my)
                for j in range(n):
                    A[i][j] += xd[i] * xd[j]
        for j, (t, d) in enumerate(PARAMETRE):
            if len({x[j] for _, x in satirlar}) > 1:
                destek[f"{t}:{d}"] += 1
    beta = _coz(A, b)
    P = copy.deepcopy(P0)
    for (t, d), v in zip(PARAMETRE, beta):
        P[t][d] = round(math.exp(v), 4)
    return P, destek


def capraz_dogrulama(veri, secilen, kaynak, mod):
    """Oyun bazında: her oyunun ölçümleri, o oyun hiç görülmeden öğrenilen çarpanlarla tahmin edilir."""
    satirlar = []
    for oyun in sorted({s["oyun_id"] for s in secilen}):
        P, _ = carpan_ogren([s for s in secilen if s["oyun_id"] != oyun])
        satirlar += degerlendir(veri, [s for s in secilen if s["oyun_id"] == oyun], kaynak, mod, P)
    sira = {(s["video"], s["bas"]): i for i, s in enumerate(secilen)}
    return sorted(satirlar, key=lambda s: sira[(s["video"], s["bas"])])


# ------------------------------------------------------------------ kalibrasyon parametreleri
# Ön bilgi ağırlığı (cihaz cinsinden; bir YouTube ölçümü = TK.YT_AGIRLIK) ve k sınırları. Bunlar sadece k'yi
# değiştirir: kalibrasyonsuz ("yok") mod etkilenmez, karar "video dışarıda" moduyla verilir.
ON_ADAYLARI = (0, 1, 2, 6)
SINIR_ADAYLARI = ((0.5, 2.0), (0.25, 4.0))


def kalibrasyon_karari(n, oyun_sayisi, d_video, aralik):
    if n < EN_AZ_OLCUM or oyun_sayisi < EN_AZ_OYUN:
        return f"karar verilemez: veri az ({n} ölçüm / {oyun_sayisi} oyun; en az {EN_AZ_OLCUM} / {EN_AZ_OYUN})"
    return "KABUL" if d_video <= -KABUL_PUAN and aralik and aralik[1] < 0 else "ret"


def kalibrasyon_adaylari(veri, secilen, kaynak, taban):
    """Kalibrasyon parametreleri tablosu (önce / sonra, video dışarıda modu). Ölçüm başına k değişimi de yazılır."""
    tv = ozet(taban["video"])
    oyunlar = len({s["oyun_id"] for s in taban["video"]})
    r = ["", "## Kalibrasyon parametreleri (video dışarıda)", "",
         f"Üretimdeki: ön bilgi ağırlığı {TK.ON_AGIRLIK_YOK} (elle ölçülmüş k varsa {TK.ON_AGIRLIK_ELLE}), "
         f"YouTube ölçümü başına ağırlık {TK.YT_AGIRLIK}, k sınırları {TK.SINIR[0]}–{TK.SINIR[1]}, işlemci yakınlığı "
         "ölçülen FPS ile. Satırlar tek değişiklik; medyan %hata ve parantez içinde değişimi (eksi = iyileşme).", "",
         "| Aday | k'si değişen ölçüm | Medyan (video) | MAPE | %20 içi (%) | Eğilim | %95 aralık | Karar |",
         "|---|---|---|---|---|---|---|---|",
         f"| üretimdeki (taban) | — | {_y(tv['medyan'])} | {_y(tv['ort'])} | {_y(tv['yirmi'])} | "
         f"{_y(tv['egilim'], True)} | — | — |"]
    adaylar = [("işlemci yakınlığı eski kuralla (katsayısız tahmin; 06.12.2026 öncesi)", {"cpu_kural": "tahmin"})]
    adaylar += [(f"ön bilgi ağırlığı {w}", {"on": w}) for w in ON_ADAYLARI]
    adaylar += [(f"k sınırları {a}–{u}", {"ksinir": (a, u)}) for a, u in SINIR_ADAYLARI]
    for ad, ek in adaylar:
        aday = degerlendir(veri, secilen, kaynak, "video", {**VARSAYILAN, **ek})
        av = ozet(aday)
        d = av["medyan"] - tv["medyan"]
        aralik = bootstrap(taban["video"], aday)
        degisen = sum(a["k"] != t["k"] for a, t in zip(aday, taban["video"]))
        r.append(f"| {ad} | {degisen} | {_y(av['medyan'])} ({_y(d, True)}) | {_y(av['ort'])} "
                 f"({_y(av['ort'] - tv['ort'], True)}) | {_y(av['yirmi'])} | {_y(av['egilim'], True)} | "
                 f"{'—' if not aralik else f'{aralik[0]:+.1f} … {aralik[1]:+.1f}'} | "
                 f"{kalibrasyon_karari(tv['n'], oyunlar, d, aralik)} |")
    return r


# ------------------------------------------------------------------ deney: motor önseli (motor dosyaları değişmez)
MOTOR_EN_AZ_OYUN = 3     # bir motorun medyan k'sı en az bu kadar k'li oyundan hesaplanır


def motor_ailesi(ad):
    """PCGW motor adını aileye indirger: "Frostbite 3" -> "Frostbite"; Unreal Engine ana sürümü ayrı kalır."""
    ad = (ad or "").strip()
    if not ad:
        return None
    ue = re.match(r"(?i)unreal engine\s*(\d)", ad)
    if ue:
        return f"Unreal Engine {ue.group(1)}"
    return re.sub(r"[\s.]*\d+(\.\d+)*$", "", ad).strip() or ad


def motor_medyanlari(ks, motorlar, haric_oyun=None):
    """{motor ailesi: (medyan k, oyun sayısı)}; haric_oyun hesaba girmez (sızıntı olmasın)."""
    gruplar = {}
    for appid, k in ks.items():
        if appid == haric_oyun or k is None:
            continue
        aile = motor_ailesi(motorlar.get(str(appid)))
        if aile:
            gruplar.setdefault(aile, []).append(k)
    return {a: (statistics.median(v), len(v)) for a, v in gruplar.items() if len(v) >= MOTOR_EN_AZ_OYUN}


def motor_onseli(veri, secilen, kaynak, motorlar):
    """"Oyun dışarıda" modu: k'si olmayan ölçüme, oyununun motor ailesinin medyan k'sı uygulanır. Medyanlar
    o oyun hiç görülmeden (YouTube ölçümleri çıkarılarak yeniden hesaplanan k'lar + elle ölçülmüş k'lar)
    bulunur. -> (taban satırları, aday satırları)"""
    taban = degerlendir(veri, secilen, kaynak, "oyun")
    elle = {int(a): v for a, v in veri.elle.items()}
    aday, onbellek = [], {}
    for s, t in zip(secilen, taban):
        aile = motor_ailesi(motorlar.get(str(s["oyun_id"])))
        if t["k"] is not None or not aile:
            aday.append(t)
            continue
        if s["oyun_id"] not in onbellek:
            ks = {**elle, **katsayilar(veri, [k for k in kaynak if k["oyun_id"] != s["oyun_id"]])}
            onbellek[s["oyun_id"]] = motor_medyanlari(ks, motorlar, s["oyun_id"])
        medyan = onbellek[s["oyun_id"]].get(aile)
        if medyan is None:
            aday.append(t)
            continue
        k = round(medyan[0], 3)
        tt, sinir = tahmin({**s["o"], "k": k}, F.pc_olustur(s["g"], s["c"], float(s["ram"])), s["ayar"], s["coz"])
        aday.append({**t, "k": k, "tahmin": tt, "sinir": sinir, "hata": 100 * (tt - s["fps"]) / s["fps"],
                     "motor": aile, "motor_oyun": medyan[1]})
    return taban, aday


def motor_onseli_raporu(veri, secilen, kaynak, motorlar=None):
    motorlar = pcgw.motorlar() if motorlar is None else motorlar
    taban, aday = motor_onseli(veri, secilen, kaynak, motorlar)
    etkilenen = [i for i, a in enumerate(aday) if "motor" in a]
    tb, ad = [taban[i] for i in etkilenen], [aday[i] for i in etkilenen]
    oyunlar = len({a["oyun_id"] for a in ad})
    tum_t, tum_a = ozet(taban), ozet(aday)
    d_tum = tum_a["medyan"] - tum_t["medyan"]
    aralik = bootstrap(taban, aday)
    yeterli = len(ad) >= EN_AZ_OLCUM and oyunlar >= EN_AZ_OYUN
    karar_metni = ("yetersiz veri" if not yeterli else
                   "KABUL" if d_tum <= -KABUL_PUAN and aralik and aralik[1] < 0 else "ret")
    kalibresiz = sum(t["k"] is None for t in taban)
    motoru_bilinen = sum(t["k"] is None and motor_ailesi(motorlar.get(str(t["oyun_id"]))) is not None for t in taban)
    r = ["", "## Deney: motor önseli (motor dosyaları değişmedi)", "",
         "\"Oyun dışarıda\" modunda k'si olmayan ölçüme oyununun motor ailesinin (PCGamingWiki, data/pcgw.json) "
         f"medyan k'sı uygulanır. Medyan, en az {MOTOR_EN_AZ_OYUN} k'li oyunu olan motorlar için, değerlendirilen "
         "oyun hiç görülmeden (onun YouTube ölçümleri çıkarılıp yeniden hesaplanan k'lar + elle ölçülmüş k'lar) "
         f"bulunur. Karar: en az {EN_AZ_OLCUM} etkilenen ölçüm ve {EN_AZ_OYUN} oyun; tüm ölçümlerde medyan hata en "
         f"az {KABUL_PUAN} puan düşmeli ve oyunlar yeniden örneklenerek bulunan %95 aralığın üst ucu 0'ın altında "
         "olmalı.", "",
         f"Oyun dışarıda modunda k'siz ölçüm: {kalibresiz}; motoru bilinen: {motoru_bilinen}; motor medyanı "
         f"uygulanabilen (etkilenen): **{len(ad)} ölçüm, {oyunlar} oyun**.", "",
         "| | Ölçüm | Medyan %hata (önce) | Medyan %hata (sonra) | Fark (puan) | %20 içi (önce → sonra) |",
         "|---|---|---|---|---|---|",
         f"| Tümü | {tum_t['n']} | {_y(tum_t['medyan'])} | {_y(tum_a['medyan'])} | {_y(d_tum, True)} | "
         f"{_y(tum_t['yirmi'])} → {_y(tum_a['yirmi'])} |"]
    if ad:
        et, ea = ozet(tb), ozet(ad)
        r.append(f"| Etkilenenler | {et['n']} | {_y(et['medyan'])} | {_y(ea['medyan'])} | "
                 f"{_y(ea['medyan'] - et['medyan'], True)} | {_y(et['yirmi'])} → {_y(ea['yirmi'])} |")
    r += ["", f"%95 aralık (tüm ölçümler, oyunlar yeniden örneklenerek): "
              f"{'—' if not aralik else f'{aralik[0]:+.1f} … {aralik[1]:+.1f}'} · **Karar: {karar_metni}**", ""]
    if ad:
        r += ["| Oyun | Motor | Motor k (oyun sayısı) | Kart | Ayar | Ölçüm | Tahmin önce → sonra | Hata önce → sonra |",
              "|---|---|---|---|---|---|---|---|"]
        for t, a in zip(tb, ad):
            r.append(f"| {a['o']['ad'][:28]} | {a['motor']} | {a['k']} ({a['motor_oyun']}) | {a['g']['ad']} | "
                     f"{a['ayar']} {a['coz']}p | {a['fps']:.0f} | {t['tahmin']} → {a['tahmin']} | "
                     f"{_y(t['hata'], True)} → {_y(a['hata'], True)} |")
    tum_k = {**{int(a): v for a, v in veri.elle.items()}, **katsayilar(veri, kaynak)}
    r += ["", "Bütün veriyle motor medyanları (bilgi): " + (", ".join(
        f"{m} {v[0]:.2f} ({v[1]} oyun)" for m, v in sorted(motor_medyanlari(tum_k, motorlar).items(),
                                                            key=lambda x: -x[1][1])) or "yok")]
    return r, {"etkilenen": len(ad), "oyun": oyunlar, "fark": d_tum, "aralik": aralik, "karar": karar_metni}


# ------------------------------------------------------------------ rapor
def _y(x, isaret=False):
    return "—" if x is None else (f"{x:+.1f}" if isaret else f"{x:.1f}")


def _ozet_satiri(ad, o):
    return (f"| {ad} | {o['n']} | {_y(o['medyan'])} | {_y(o['ort'])} | {_y(o['yirmi'])} | {_y(o['egilim'], True)} |"
            if o else f"| {ad} | 0 | | | | |")


def kirilim_tablosu(satirlar):
    t = ["| | Ölçüm | Medyan %hata | Ortalama %hata (MAPE) | %20 içinde (%) | Eğilim (medyan, + = fazla tahmin) |",
         "|---|---|---|---|---|---|", _ozet_satiri("**Tümü**", ozet(satirlar))]
    for baslik, anahtar in KIRILIM:
        gruplar = {}
        for s in satirlar:
            gruplar.setdefault(anahtar(s), []).append(s)
        for ad in sorted(gruplar):
            t.append(_ozet_satiri(f"{baslik}: {ad}", ozet(gruplar[ad])))
    return t


def aday_satiri(ad, taban, aday, degisen):
    ty, tv = ozet(taban["yok"]), ozet(taban["video"])
    ay, av = ozet(aday["yok"]), ozet(aday["video"])
    d_yok, d_video = ay["medyan"] - ty["medyan"], av["medyan"] - tv["medyan"]
    aralik = bootstrap(taban["video"], aday["video"])
    oyunlar = len({s["oyun_id"] for s in taban["video"]})
    return (f"| {ad} | {degisen} | {_y(ay['medyan'])} ({_y(d_yok, True)}) | {_y(av['medyan'])} ({_y(d_video, True)}) | "
            f"{_y(av['ort'] - tv['ort'], True)} | {_y(av['yirmi'] - tv['yirmi'], True)} | "
            f"{'—' if not aralik else f'{aralik[0]:+.1f} … {aralik[1]:+.1f}'} | "
            f"{karar(ty['n'], oyunlar, d_yok, d_video, aralik)} |")


def rapor(veri, kontrol=False):
    secilen, dislanan = secim(veri, kontrol)
    kaynak = kalibrasyon_kaynagi(veri.olcumler)
    taban = {m: degerlendir(veri, secilen, kaynak, m) for m in MODLAR}
    oyunlar = sorted({s["oyun_id"] for s in secilen})
    r = ["# FPS motoru geri testi", "",
         f"Değerlendirilen: **{len(secilen)} ölçüm, {len(oyunlar)} oyun, {len({s['video'] for s in secilen})} video** "
         f"(olcumler.json'da {len(veri.olcumler)}; \"kontrol\" işaretliler {'dahil' if kontrol else 'hariç'}). "
         f"Kalibrasyon kaynağı: {len(kaynak)} YouTube ölçümü (kullanıcı bildirimi yok). "
         f"Karar için en az {EN_AZ_OLCUM} ölçüm ve {EN_AZ_OYUN} oyun gerekir.", ""]
    r += ["## Kanallar", "",
          f"Referans dışı kanal, aynı oyun + kart + ayar çakışmalarında (en az {TK.KANAL_EN_AZ_CAKISMA}, en az "
          f"{TK.KANAL_EN_AZ_OYUN} oyun) referansa uzaklığı (oyun başına medyanların medyanı) %{TK.KANAL_FARK * 100:.0f}'in "
          f"altındaysa \"dogrulandi\" olur. Onaylı kanal %{TK.KANAL_FARK_DUSUR * 100:.0f} ve üstünde hemen, arada ancak iki "
          "ayrı gün üst üste aşarsa düşer. \"kontrol\" kanalların ölçümleri k'ya girmez (aşağıdaki tablolarda yine "
          "değerlendirilir).", "",
          "| Kanal | Durum | Ölçüm | Çakışma | Oyun | Fark |", "|---|---|---|---|---|---|"]
    for kanal, d in TK.kanal_dogrulamasi(veri.olcumler, kayitli_kanallar()).items():
        n = sum(k.get("kanal") == kanal for k in veri.olcumler)
        fark = "—" if d.get("medyan_fark") is None else "%{:.1f}".format(d["medyan_fark"] * 100)
        r.append(f"| {d.get('ad', kanal)} | {d['durum']}{' (referans)' if d.get('referans') else ''}"
                 f"{' (elle)' if d.get('elle') else ''}{' (sınırı aştı: ' + d['asim'] + ')' if d.get('asim') else ''}"
                 f" | {n} | {d.get('cakisma', '—')} | {d.get('oyun', '—')} | {fark} |")
    r.append("")
    for m, ad in MODLAR.items():
        r += [f"## {ad.capitalize()} ({m})", ""] + kirilim_tablosu(taban[m]) + [""]

    r += karma_raporu(*karma_degerlendir(veri, secilen, kaynak)) + [""]
    r += elle_raporu(veri) + [""]

    r += ["## Ölçüm ölçüm", "", "| Video | Oyun | Kart | Çöz. | Ayar | Ölçüm | Tahmin (yok) | Hata | Tahmin (video) | k | Hata | Sınır |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for y, v in zip(taban["yok"], taban["video"]):
        r.append(f"| {y['video']} | {y['o']['ad'][:24]} | {y['g']['ad']} | {y['coz']} | {y['ayar']} | {y['fps']:.0f} | "
                 f"{y['tahmin']} | {_y(y['hata'], True)} | {v['tahmin']} | {v['k'] if v['k'] is not None else 'yok'} | "
                 f"{_y(v['hata'], True)} | {v['sinir']} |")
    r += ["", "Dışlananlar:", ""] + [f"- {k['video']} {k.get('cozunurluk')}p {k.get('ayar')}: {n}" for k, n in dislanan]

    r += ["", "## Adaylar", "",
          "Medyan %hata ve parantez içinde değişimi (puan; eksi = iyileşme). Diğer sütunlar \"video dışarıda\" modunda. "
          "%95 aralık: oyunlar yeniden örneklenerek medyan farkın aralığı (video modu).", "",
          "| Aday | Tahmini değişen ölçüm | Medyan (yok) | Medyan (video) | MAPE farkı | %20 içi farkı | %95 aralık | Karar |",
          "|---|---|---|---|---|---|---|---|"]
    adaylar = [(f"a) yumuşak CPU tavanı, p={p}", {**VARSAYILAN, "p": p}) for p in range(3, 9)]
    adaylar += [(f"b) kademeli VRAM cezası, ölçek={x}", {**VARSAYILAN, "vram": x}) for x in (0.25, 0.5, 0.75, 1.0)]
    for ad, P in adaylar:
        aday = {m: degerlendir(veri, secilen, kaynak, m, P) for m in ("yok", "video")}
        degisen = sum(a["tahmin"] != t["tahmin"] for a, t in zip(aday["yok"], taban["yok"]))
        r.append(aday_satiri(ad, taban, aday, degisen))
    cv = {m: capraz_dogrulama(veri, secilen, kaynak, m) for m in ("yok", "video")}
    degisen = sum(a["tahmin"] != t["tahmin"] for a, t in zip(cv["yok"], taban["yok"]))
    r.append(aday_satiri("c) öğrenilen çarpanlar (oyun bazında çapraz doğrulama)", taban, cv, degisen))

    r += kalibrasyon_adaylari(veri, secilen, kaynak, taban)
    r += motor_onseli_raporu(veri, secilen, kaynak)[0]

    P, destek = carpan_ogren(secilen)
    r += ["", "### c) Çarpanlar: mevcut ve bütün veriyle öğrenilen", "",
          "| Çarpan | Mevcut | Öğrenilen | Destekleyen video (aynı videoda karşılaştırma) |", "|---|---|---|---|"]
    for t, d in PARAMETRE:
        r.append(f"| {t} {d} | {VARSAYILAN[t][d]} | {P[t][d]} | {destek[f'{t}:{d}']} |")
    r += ["", "Oyun bazında çapraz doğrulamada her katman:", ""]
    for oyun in oyunlar:
        Pk, _ = carpan_ogren([s for s in secilen if s["oyun_id"] != oyun])
        r.append(f"- {veri.oyun[oyun]['ad'][:30]} dışarıda: " +
                 ", ".join(f"{t} {d} = {Pk[t][d]}" for t, d in PARAMETRE))
    return "\n".join(r)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[1])
    ap.add_argument("--kontrol", action="store_true", help='"kontrol" işaretli ölçümler de dahil')
    ap.add_argument("--yaz", action="store_true", help="raporu data/rapor/geri_test.md'ye de yaz")
    a = ap.parse_args()
    metin = rapor(Veri(), a.kontrol)
    print(metin)
    if a.yaz:
        os.makedirs(os.path.dirname(RAPOR), exist_ok=True)
        with open(RAPOR, "w", encoding="utf-8") as f:
            f.write(metin + "\n")


if __name__ == "__main__":
    main()
