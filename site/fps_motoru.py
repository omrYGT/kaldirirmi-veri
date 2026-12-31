"""
Uygulamadaki FPS motorunun (lib/motor/fps_motoru.dart, v0.3) birebir Python kopyası.
Web sitesindeki sayılar uygulamayla aynı çıksın diye sabitler ve adımlar Dart koduyla aynıdır.
Dart tarafında bir sabit değişirse burası da değişmeli (site/test_fps_motoru.py bunu kontrol eder).

Kalibrasyon (yayin/oyunlar.json, isteğe bağlı): "k" ekran kartı tarafını çarpar. Gerçek ölçüm motorun işlemci
tavanını aştığında (motor/topluluk_kalibrasyon.py "kc") oyunda ayrıca "kalibrasyon": {"k", "kc", "guven", "aralik",
["haritalar"]} nesnesi olur; geçerliyse k, kc (işlemci tavanı çarpanı), güven, aralık ve harita katsayıları
ondan alınır (uygulama: Oyun.fromJson). Üst düzey k / guven bu oyunlarda kc'yi okumayan eski sürümler içindir.
k ya da kc varsa tahmin "kalibre" sayılır ve minimum gereksinim tabanı uygulanmaz (FpsMotoru.kaynak).

İşlemci tavanı grafik ayarına göre değişir (uygulama 0.12.2+): TAVAN_AYAR. "kalibrasyon"da isteğe bağlı "kcAyar" (aynı
ölçümlerden, tavan ayarın çarpanıyla çarpılarak öğrenilen kc) varsa kc'nin yerine o kullanılır. 0.12.2 yayınlanana kadar
site ve günlük denetimler tavan_kurali(..., False) ile eski kuralı kullanır (motor/kanit.py yayin_kurali).

Karma model (uygulama 0.12.0+, isteğe bağlı; motor/karma_model.py): oyunlar.json "karma": {"k", "ayar", "yuksek"} varsa
k yerine karma.k ve oyuna özel ayar çarpanları kullanılır, kc yine "kalibrasyon"dan gelir. parcalar.json "fk" (kart
düzeltmesi) yalnız ekran kartı tarafını çarpar: karma varsa ya da oyunun hiçbir katsayısı (k, kc, ek) yoksa.
Site bu alanları ancak uygulama yayındayken kullanır (site/uret.py karma_acik).

Laptop watt sınırı (uygulama 0.12.2+, isteğe bağlı): parcalar.json "wattTavan" (watt_siniri). Site 0.12.2 yayınlanınca okur.
Dahili grafik (uygulama 0.12.2+, isteğe bağlı): oyunlar.json min.dahili (dahili_yeter). Eski tavan kuralıyla okunmaz.
Tek RAM modülü (uygulama 0.12.3+): TEK_KANAL, yalnız pc_olustur(tek_modul=True) ile. Site tek kanal seçimi sunmaz.
720p, 900p ve 4K (uygulama 0.12.3+): COZ_CARPANI, VRAM_EKI. Site bu çözünürlükleri göstermez.
Açılmaz (uygulama 0.12.3+, isteğe bağlı): oyunlar.json "kartSarti", "islemciSarti"; parcalar.json "nesil", "komut" (acilmaz).
Yalnız karar değişir (seviye, hedefte); tahmin() FPS'i olduğu gibi verir: kalibrasyon ve geri test etkilenmez.
"""
import math
import re

AYAR = {"dusuk": 1.5, "orta": 1.2, "yuksek": 1.0, "ultra": 0.83}
AYAR_SIRA = ["dusuk", "orta", "yuksek", "ultra"]
# İşlemci tavanının çarpanı (uygulama: Ayar.tavanCarpani): yüksek ayar işlemciyi de yorar (görüş mesafesi, gölge, kalabalık)
TAVAN_AYAR = {"dusuk": 1.10, "orta": 1.05, "yuksek": 1.0, "ultra": 0.95}
TAVAN_SURUMU = (0, 12, 2)   # TAVAN_AYAR ve "kcAyar"ı kullanan ilk uygulama sürümü
_US, _K_IKISI, _K_ONER, _K_MIN, _MAKS_ORAN, _BILGISIZ_GPU = 0.9, 46.0, 59.0, 31.0, 2.5, 4.0
# Laptop kartının puanı girilen watt'ın listedeki watt'a oranının bu üssüyle değişir (uygulama 0.12.3+: wattUssu; önce 0,33).
# Dayanak: aynı laptopta farklı güç limitiyle kontrollü testler (site/test_watt_tavani.py Us).
WATT_USSU = 0.44
# Tek RAM modülünde (tek kanal) dahili grafiğin ekran kartı tarafındaki FPS çarpanı (uygulama: tekKanalCarpanlari,
# lib/motor/modeller.dart; tabloda olmayan grafiklerin nedeni orada). Dayanak (12.2026), tek / çift modül FPS'i:
#   A 0,80: 8 test, ortanca 0,86, aralık 0,68-0,94
#   B 0,65: aynı toplam RAM'le tek temiz test Vega 8'de 0,51; toplam RAM'i farklı üç test 0,37-0,62; bilerek temkinli
#   C 0,65: Radeon 760M'de 0,65 ve 0,69; Radeon 780M'de aynı laptopta %33-48 kayıp (Notebookcheck)
TEK_KANAL = {ad: carpan for carpan, adlar in (
    (0.80, ("HD 4000", "HD 4200", "HD 4400", "HD 4600", "HD 5000", "HD 5300", "HD 5500", "HD 5600", "HD 6000",
            "HD 520", "HD 530", "HD 615", "HD 620", "HD 630", "UHD 610", "UHD 620", "UHD 630", "Radeon Vega 3")),
    (0.65, ("UHD 730", "UHD 750", "UHD 770", "Radeon Vega 6", "Radeon Vega 7", "Radeon Vega 8", "Radeon Vega 10",
            "Radeon Vega 11", "Radeon 740M")),
    (0.65, ("Radeon 660M", "Radeon 680M", "Radeon 760M", "Radeon 780M", "Radeon 840M", "Radeon 860M", "Radeon 880M",
            "Radeon 890M"))) for ad in adlar}
_VRAM_MIN = {"ultra": 0.75, "yuksek": 0.85, "orta": 0.93, "dusuk": 1.0}
_VRAM_REC = {"ultra": 0.88, "yuksek": 0.95, "orta": 1.0, "dusuk": 1.0}


# Çözünürlüğün ekran kartı tarafındaki çarpanı ve ekran belleği eki (GB); işlemci tavanı değişmez. Uygulamadaki kopyası ve
# ölçüm dayanağı: lib/motor/fps_motoru.dart _cozunurlukCarpani, _vramEki (4K 0,42: 19 çift, ortanca 0,38, geometrik
# ortalama 0,41; TechPowerUp RTX 5070 0,42). Tabloda olmayan çözünürlük hata verir: 1080p
# sayılırsa sonuç sessizce yanlış olurdu.
COZ_CARPANI = {720: 1.45, 900: 1.20, 1080: 1.0, 1440: 0.71, 2160: 0.42}
VRAM_EKI = {720: 0.0, 900: 0.0, 1080: 0.0, 1440: 0.5, 2160: 1.5}


def _coz_carpani(coz):
    return COZ_CARPANI[coz]


def _vram_eki(coz):
    return VRAM_EKI[coz]


def watt_siniri(gpu, watt):
    """Hesapta sayılan watt: kartın isteğe bağlı "wattTavan"ı (pozitif tam sayı) girilenden küçükse o, değilse girilen"""
    tavan = gpu.get("wattTavan")
    return min(watt, tavan) if type(tavan) is int and tavan > 0 else watt


def pc_olustur(gpu, cpu, ram=16, watt=None, tek_modul=False):
    """gpu/cpu: parcalar.json kayıtları. Laptop kartında watt verilirse puan (watt/kart watt)^WATT_USSU ile ölçeklenir; kartta
    "wattTavan" varsa üstü sayılmaz (uygulama 0.12.2+, Parca.wattTavan). tek_modul: tek RAM modülü biliniyor (uygulama
    0.12.3+, Pc.kanalCarpani); yalnız TEK_KANAL'daki dahili grafikte FPS'i değiştirir. nesil ve komut yalnız acilmaz() için."""
    puan = gpu["puan"]
    if gpu.get("laptop") and watt and gpu.get("watt"):
        puan = puan * (watt_siniri(gpu, watt) / gpu["watt"]) ** WATT_USSU
    fk = gpu.get("fk")   # kart düzeltmesi (uygulama Parca.fk): 0,7-1,4 arası sayı, yoksa ya da bozuksa 1; puana girmez
    return {"gpu": puan, "cpu": cpu["puan"], "ram": float(ram), "vram": float(gpu.get("vram") or 0),
            "fk": float(fk) if _sayi(fk) and 0.7 <= fk <= 1.4 else 1.0,
            "kanal": TEK_KANAL.get(gpu.get("ad"), 1.0) if tek_modul and gpu.get("dahili") else 1.0,
            "nesil": gpu.get("nesil"), "komut": cpu.get("komut")}


def _gereksinim(d):
    d = d or {}
    return {k: (float(d[k]) if d.get(k) is not None else None) for k in ("gpu", "cpu", "ram", "vram")}


def karsilar(pc, r):
    if not r or (r["gpu"] is None and r["cpu"] is None):
        return False
    if r["gpu"] is not None and pc["gpu"] < r["gpu"]:
        return False
    if r["cpu"] is not None and pc["cpu"] < r["cpu"]:
        return False
    if r["ram"] is not None and pc["ram"] < r["ram"]:
        return False
    if pc["vram"] > 0 and r["vram"] is not None and pc["vram"] < r["vram"]:
        return False
    return True


def dahili_yeter(o, pc):
    """Geliştiricinin minimumda yazdığı dahili grafiğe (isteğe bağlı min.dahili: pozitif sayı) kartın puanı, minimum RAM'e
    RAM'i yetiyor mu (uygulama 0.12.2+: FpsMotoru.dahiliYeter). İşlemciye ve ekran belleğine bakılmaz."""
    mn = o.get("min") or {}
    dahili = mn.get("dahili")
    if o.get("_eskiTavan") or not _sayi(dahili) or dahili <= 0:
        return False
    return pc["gpu"] >= dahili and (mn.get("ram") is None or pc["ram"] >= mn["ram"])


def _sayi(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def _kal(o):
    """Geçerli "kalibrasyon" nesnesi ya da None. Dart Oyun.fromJson ile aynı kural: sözlük, k > 0 sayı ve
    1 <= kc <= 10 sayı; biri bozuksa nesnenin tamamı yok sayılır (üst düzey alanlar kullanılır)."""
    kal = o.get("kalibrasyon")
    if not isinstance(kal, dict):
        return None
    k, kc = kal.get("k"), kal.get("kc")
    if not (_sayi(k) and k > 0 and _sayi(kc) and 1 <= kc <= 10):
        return None
    return kal


def _k_degeri(o):
    kal = _kal(o)
    return float(kal["k"]) if kal else o.get("k")


def _kc_degeri(o):
    kal = _kal(o)
    return float(kal["kc"]) if kal else None


def tavan_kc(o):
    """İşlemci tavanı katsayısı (uygulama: Oyun.tavanKc): geçerli nesnede "kcAyar" 1-10 arası sayıysa o, yoksa kc."""
    kal = _kal(o)
    if not kal:
        return 1.0
    kc_ayar = kal.get("kcAyar")
    return float(kc_ayar if _sayi(kc_ayar) and 1 <= kc_ayar <= 10 and not o.get("_eskiTavan") else kal["kc"])


def eski_tavan(o):
    """Oyun satırının 0.12.1 ve öncesinin tavan kuralıyla (bütün ayarlarda aynı tavan, kc) hesaplanan kopyası"""
    return {**o, "_eskiTavan": True}


def tavan_kurali(oyunlar, acik):
    """Oyun satırları, acik değilse eski_tavan kopyalarıyla. "_" ile başlayan alan yayına yazılmaz."""
    return list(oyunlar) if acik else [eski_tavan(o) for o in oyunlar]


def tavan_carpani(o, ayar):
    return 1.0 if o.get("_eskiTavan") else TAVAN_AYAR[ayar]


def karma(o):
    """Geçerli "karma" nesnesi ya da None (uygulama: Karma.coz): k > 0 sayı; dört ayar da 0,3-4 arası sayı ve
    dusuk >= orta >= yuksek >= ultra. Biri bozuksa nesnenin tamamı yok sayılır."""
    m = o.get("karma")
    if not isinstance(m, dict) or not _sayi(m.get("k")) or m["k"] <= 0 or not isinstance(m.get("ayar"), dict):
        return None
    onceki = 4.0
    for ayar in AYAR_SIRA:
        c = m["ayar"].get(ayar)
        if not _sayi(c) or not 0.3 <= c <= onceki:
            return None
        onceki = c
    return m


def etkin_k(o):
    """Motorun kullandığı oyun katsayısı: karma varsa karma.k, yoksa k (uygulama: Oyun.etkinK)"""
    m = karma(o)
    return float(m["k"]) if m else _k_degeri(o)


def fk_uygulanir(o):
    """Kart düzeltmesi (fk) bu oyunda uygulanır mı (uygulama: Oyun.fkUygulanir): karma varsa ya da oyunun hiçbir
    katsayısı (k, kc, ek) yoksa. Karmasız k'lar ve "ek"ler fk'siz öğrenildi; fk onlarda iki kez sayılırdı."""
    if karma(o):
        return True
    ek = o.get("ek") or {}
    return (_k_degeri(o) is None and _kc_degeri(o) is None
            and float(ek.get("gpu", 1.0)) == 1.0 and float(ek.get("tum", 1.0)) == 1.0)


def ayar_carpani(o, ayar, genel=AYAR):
    """Grafik ayarının FPS çarpanı: karma varsa oyuna özel, yoksa genel (uygulama: FpsMotoru.ayarCarpani)"""
    m = karma(o)
    return float(m["ayar"][ayar]) if m else genel[ayar]


def guven(o):
    """Rozetin okuduğu güven sözlüğü (uygulama: Oyun.dogrulama): geçerli kalibrasyon nesnesindeki, yoksa üst düzey."""
    kal = _kal(o)
    if kal and isinstance(kal.get("guven"), dict):
        return kal["guven"]
    return o.get("guven")


def kaynak(o):
    """'kalibre' (gerçek ölçümden karma, k ya da kc var) | 'gereksinim' (yalnızca sistem gereksinimlerinden)."""
    return "kalibre" if karma(o) or _k_degeri(o) is not None or _kc_degeri(o) is not None else "gereksinim"


# ---------------------------------------------------------------- tahmin kaynağı (uygulama: lib/motor/kaynak_durumu.dart)
# Seviye "yuksek" (rozet yeşil): veride guven.yuksek (karma varsa karma.yuksek) true (3+ video, geri test hatası en çok %15; motor/kanit.py) ve
# toplam ölçüm en az bu kadar. Aralık yalnız ölçüm sayısından. Tek ölçümlü oyun (geliştirici ölçümü değilse) ölçümsüz
# gibi temkinli: seviye "dusuk", aralık ±%40 ("tekOlcum"); k ve FPS tahmini değişmez.
YUKSEK_GUVEN_OLCUMU = 5
VARSAYILAN_ARALIK, COK_OLCUM_ARALIGI, AZ_OLCUM_ARALIGI = 0.40, 0.20, 0.25
_VIDEO_KIMLIGI = re.compile(r"^[A-Za-z0-9_-]{6,20}$")


def _dart_round(x):
    """Dart num.round(): yarıyı sıfırdan uzağa (Python round() çifte yuvarlar)"""
    return int(math.floor(abs(x) + 0.5)) * (1 if x >= 0 else -1)


def kanitlar(o):
    """Oyunun YouTube testleri (uygulama: Kanit.listeCoz). Tam liste isteğe bağlı "kalibrasyon.kanit"te (liste ise,
    nesnenin geri kalanı geçersiz olsa da); yoksa üst düzey "kanit" (eski sürümler için süzülmüş liste).
    Bozuk kayıt atlanır. -> [{"dis": kod ya da None, ...}]"""
    kal = o.get("kalibrasyon")
    ham = kal["kanit"] if isinstance(kal, dict) and isinstance(kal.get("kanit"), list) else o.get("kanit")
    if not isinstance(ham, list):
        return []
    sonuc = []
    for e in ham:
        if not isinstance(e, dict):
            continue
        v, gpu, fps = e.get("v"), e.get("gpu"), e.get("fps")
        if not (isinstance(v, str) and _VIDEO_KIMLIGI.match(v) and isinstance(gpu, str) and gpu
                and _sayi(fps) and fps > 0):
            continue
        dis = e.get("dis")
        sonuc.append({**e, "dis": dis if isinstance(dis, str) and dis else None})
    return sonuc


def _dogrulama(g):
    """Uygulama Dogrulama.coz: sözlük değilse None; sayılar pozitif değilse 0."""
    if not isinstance(g, dict):
        return None
    def sayi(x):
        return _dart_round(x) if _sayi(x) and x > 0 else 0
    return {"olcum": sayi(g.get("olcum")), "kullanici": sayi(g.get("kullanici")),
            "youtube": sayi(g.get("youtube")), "elle": g.get("elle") is True, "yuksek": g.get("yuksek") is True}


# Veride oyun başına en fazla bu kadar test listelenir (motor/kanit.py EN_FAZLA_KANIT; uygulamada kanitEnFazla)
KANIT_EN_FAZLA = 12


def kaynak_durumu(o):
    """Tahminin kaynağı, uygulamadaki kaynakDurumu(o) ile aynı (kullanıcı katmanı yok: site kişisel ölçüm bilmez).
    Rozet, rengi ve sitedeki ölçüm sayıları yalnız buradan gelir. k ve kc yoksa guven sayıları yok sayılır.
    -> {"tur": gereksinim|sayisiz|youtube|gelistirici|kullanici|karisik, "ytBulunan", "ytKatilan", "kullanici",
        "gelistirici", "katilmayanKodlar" (sıralı), "islemciAyarli", "toplam", "tekOlcum", "seviye": yuksek|orta|dusuk,
        "aralik"}"""
    kl = kanitlar(o)
    if kaynak(o) != "kalibre":
        d = {"tur": "gereksinim", "ytBulunan": len(kl), "ytKatilan": 0, "kullanici": 0, "gelistirici": 0,
             "katilmayanKodlar": sorted({k["dis"] or "diger" for k in kl}), "islemciAyarli": False}
    else:
        g = _dogrulama(guven(o)) or {}
        # Liste en fazla KANIT_EN_FAZLA testle kesildiyse ve guven daha fazla diyorsa gerçek sayı guven'deki
        listede = sum(1 for k in kl if k["dis"] is None)
        kesik = len(kl) >= KANIT_EN_FAZLA and g.get("youtube", 0) > listede
        yt = g.get("youtube", 0) if not kl or kesik else listede
        kullanici = g.get("kullanici", 0)
        gelistirici = 1 if g.get("elle") else 0
        kaynaklar = [n for n in (yt, kullanici, gelistirici) if n > 0]
        tur = ("sayisiz" if not kaynaklar else "karisik" if len(kaynaklar) > 1 else
               "youtube" if yt else "kullanici" if kullanici else "gelistirici")
        d = {"tur": tur, "ytBulunan": len(kl) + (yt - listede) if kl else yt, "ytKatilan": yt, "kullanici": kullanici,
             "gelistirici": gelistirici, "katilmayanKodlar": sorted({k["dis"] for k in kl if k["dis"]}),
             "islemciAyarli": _kc_degeri(o) is not None}
    d["toplam"] = d["ytKatilan"] + d["kullanici"] + d["gelistirici"]
    kalibre = d["tur"] != "gereksinim"
    cok = d["toplam"] >= YUKSEK_GUVEN_OLCUMU
    m = karma(o)
    yuksek = cok and (m.get("yuksek") is True if m else (_dogrulama(guven(o)) or {}).get("yuksek", False))
    d["tekOlcum"] = kalibre and d["toplam"] == 1 and d["gelistirici"] == 0
    temkinli = not kalibre or d["tekOlcum"]
    d["seviye"] = "dusuk" if temkinli else "yuksek" if yuksek else "orta"
    d["aralik"] = VARSAYILAN_ARALIK if temkinli else COK_OLCUM_ARALIGI if cok else AZ_OLCUM_ARALIGI
    return d


def islemci_tavani(o, pc, ayar):
    """İşlemcinin bu ayardaki FPS tavanı (sürüm farkı "ek.tum" hariç); oyunun işlemci gereksinimi bilinmiyorsa None"""
    c, mn, rec = pc["cpu"], _gereksinim(o.get("min")), _gereksinim(o.get("oner"))
    if (rec["cpu"] or 0) > 0:
        tavan = 100 * c / rec["cpu"]
    elif (mn["cpu"] or 0) > 0:
        tavan = 60 * c / mn["cpu"]
    else:
        return None
    tavan *= tavan_kc(o)   # oyunun işlemci tavanı katsayısı (gerçek ölçüm tavanı aştıysa), sonra ayarın tavan çarpanı
    return tavan * tavan_carpani(o, ayar)


def _ham(o, pc, ayar, coz):
    g, r = pc["gpu"], pc["ram"]
    mn = _gereksinim(o.get("min"))
    rec = _gereksinim(o.get("oner")) if o.get("oner") else None
    ek = o.get("ek") or {}
    ek_gpu, ek_tum = float(ek.get("gpu", 1.0)), float(ek.get("tum", 1.0))

    rec_gpu = rec["gpu"] if rec and (rec["gpu"] or 0) > 0 else None
    min_gpu = mn["gpu"] if (mn["gpu"] or 0) > 0 else None
    if rec_gpu is not None and min_gpu is not None:
        rec_s = min(rec_gpu, min_gpu * _MAKS_ORAN)
        gpu_fps = _K_IKISI * (g / rec_s) ** (_US / 2) * (g / min_gpu) ** (_US / 2)
    elif rec_gpu is not None:
        gpu_fps = _K_ONER * (g / rec_gpu) ** _US
    elif min_gpu is not None:
        gpu_fps = _K_MIN * (g / min_gpu) ** _US
    else:
        gpu_fps = _K_MIN * (g / _BILGISIZ_GPU) ** _US
    k = etkin_k(o)
    gpu_fps *= (k if k is not None else 1.0) * ek_gpu * _coz_carpani(coz)
    if fk_uygulanir(o):
        gpu_fps *= pc["fk"]
    gpu_fps *= pc.get("kanal", 1.0)

    cpu_tavan = islemci_tavani(o, pc, ayar)
    fps = gpu_fps * ayar_carpani(o, ayar)   # ölçekleme kapalı
    sinir = "gpu"
    if cpu_tavan is not None and fps > cpu_tavan:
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
    v = pc["vram"] - _vram_eki(coz)
    if pc["vram"] > 0:
        min_v, rec_v = mn["vram"], (rec["vram"] if rec else None)
        if min_v is not None and v < min_v:
            fps *= _VRAM_MIN[ayar]
            vram_az = ayar != "dusuk"
        elif rec_v is not None and v < rec_v:
            fps *= _VRAM_REC[ayar]
            vram_az = ayar in ("ultra", "yuksek")
    return fps, sinir, vram_az


def _kilit_degeri(o):
    kilit = o.get("fpsKilidi")
    if isinstance(kilit, (int, float)) and not isinstance(kilit, bool) and kilit > 0:
        return int(kilit)
    return None


AKILLI_HEDEF = 0            # uygulamada Pc.hedefFps = 0: oyuna göre 144 ya da 60 (site 60 kullanır)
AKILLI_REKABETCI = 144
AKILLI_NORMAL = 60
MINIMUM_TOLERANSI = 0.97


def hedef_icin(o, hedef=60):
    """Uygulamadaki FpsMotoru.hedefIcin: akıllı hedefte rekabetçi oyunda 144, diğerlerinde 60; sabit hedefte kendisi."""
    if hedef == AKILLI_HEDEF:
        return AKILLI_REKABETCI if o.get("rekabetci") is True else AKILLI_NORMAL
    return hedef


def etkin_hedef(o, hedef=60):
    h = hedef_icin(o, hedef)
    kilit = _kilit_degeri(o)
    return kilit if kilit is not None and kilit < h else h


def taban_uygula(o, pc, ayar, fps, sinir, ham_dusuk):
    """Ölçümü olmayan oyunda 30 FPS tabanı -> (fps, sınırlayan). ham_dusuk(oyun): Düşük 1080p ham FPS.
    Minimumu karşılayan bilgisayarda bütün ayarlar 30 / Düşük oranıyla çarpılır. Karşılamıyor ama min.dahili'ye yetiyorsa
    (dahili_yeter) aynı oran, o ayarın işlemci tavanını geçmeden. İkisi birlikte sağlanırsa ilki geçerli: hiç küçük değil.
    fps'te RAM kanalının çarpanı (pc["kanal"]) varken ham_dusuk'ta yoktur: tek modülde sonuç 30'un altında kalabilir."""
    if kaynak(o) != "gereksinim":
        return fps, sinir
    minimum = karsilar(pc, _gereksinim(o.get("min")))
    if not minimum and not dahili_yeter(o, pc):
        return fps, sinir
    # Oran tavanın ayar çarpanı olmadan: yoksa Düşük'ün tavanı yükselince Orta, Yüksek ve Ultra düşerdi
    dusuk = ham_dusuk(eski_tavan(o))
    if not 0 < dusuk < 30:
        return fps, sinir
    yeni = fps * (30 / dusuk)
    tavan = None if minimum else islemci_tavani(o, pc, ayar)
    if tavan is not None:
        tavan *= float((o.get("ek") or {}).get("tum", 1.0))
        if yeni > tavan:
            return max(fps, tavan), "cpu"
    return yeni, sinir


def tahmin(o, pc, ayar="yuksek", coz=1080):
    """Uygulamadaki FpsMotoru.tahmin ile aynı (ölçekleme kapalı, kullanıcı düzeltmesi yok). -> (fps, sınırlayan)"""
    fps, sinir, _ = _ham(o, pc, ayar, coz)
    # Taban RAM kanalının çarpanı olmadan: yoksa tek modülün etkisini geri alırdı
    fps, sinir = taban_uygula(o, pc, ayar, fps, sinir, lambda x: _ham(x, {**pc, "kanal": 1.0}, "dusuk", 1080)[0])
    # Dart: (h.fps * carpan).round() — Dart round() yarıyı sıfırdan uzağa yuvarlar
    sonuc = max(1, min(999, int(math.floor(fps + 0.5))))
    kilit = _kilit_degeri(o)
    if kilit is not None and sonuc > kilit:
        sonuc = kilit
    return sonuc, sinir


ACILMAMA_NEDENLERI = ("isin", "dx12u", "dx12", "vulkan", "surum")
KOMUT_SIRASI = ("yok", "avx", "f16c", "avx2")     # azdan çoğa


def acilmaz(o, pc):
    """Oyun bu bilgisayarda hiç açılmıyor mu (uygulama: FpsMotoru.acilmaz) -> None ya da {"kart": neden, "islemci": gereken
    komut seti}; engellemeyen yan None. Kartın nesli oyunun "acilmaz" listesindeyse kart, işlemcinin komut seti gerekenden
    azsa işlemci engeller. Eksik ya da bozuk alan hiçbir zaman engellemez."""
    kart, sart = None, o.get("kartSarti")
    if isinstance(sart, dict) and isinstance(sart.get("neden"), str) and isinstance(sart.get("acilmaz"), list):
        if isinstance(pc.get("nesil"), str) and pc["nesil"] in sart["acilmaz"]:
            # Bu sürümün tanımadığı neden: genel metin ("... kartını desteklemiyor")
            kart = sart["neden"] if sart["neden"] in ACILMAMA_NEDENLERI else "surum"
    islemci, gereken, var = None, o.get("islemciSarti"), pc.get("komut")
    if gereken in KOMUT_SIRASI and var in KOMUT_SIRASI and KOMUT_SIRASI.index(var) < KOMUT_SIRASI.index(gereken):
        islemci = gereken
    return {"kart": kart, "islemci": islemci} if kart or islemci else None


def rahat_esigi(hedef=60):
    return hedef * 55 / 60


def seviye(o, pc, hedef=60):
    """'ultra' | 'yuksek' | 'orta' | 'dusuk' | 'kaldirmaz' (uygulamadaki Seviye). Açılmayan oyun FPS'e bakılmadan kaldirmaz."""
    if acilmaz(o, pc):
        return "kaldirmaz"
    h = etkin_hedef(o, hedef)
    f = {a: tahmin(o, pc, a)[0] for a in AYAR_SIRA}
    if f["ultra"] >= rahat_esigi(h):
        return "ultra"
    if f["yuksek"] >= rahat_esigi(h):
        return "yuksek"
    if f["orta"] >= rahat_esigi(h):   # 0.10.5+: Orta da aynı eşik (eskiden h * 50 / 60)
        return "orta"
    if f["dusuk"] >= 28:
        return "dusuk"
    return "kaldirmaz"


def hedefte(o, pc, hedef=60):
    """Uygulamadaki FpsMotoru.hedefte: hedefe herhangi bir ayarda (en geç Düşük'te) ulaşılıyor mu."""
    s = seviye(o, pc, hedef)
    if s == "kaldirmaz":
        return False
    return s != "dusuk" or tahmin(o, pc, "dusuk")[0] >= rahat_esigi(etkin_hedef(o, hedef))


def minimum_alti(o, pc):
    """Uygulamadaki FpsMotoru.minimumAlti: (gpu, vram) — minimumun %3'ten fazla altında olan yanlar; ikisi de
    değilse None. Bilinmeyen minimum ve paylaşımlı bellek (vram 0) sayılmaz."""
    mn = _gereksinim(o.get("min"))
    g, v = mn["gpu"], mn["vram"]
    gpu = g is not None and g > 0 and pc["gpu"] < g * MINIMUM_TOLERANSI
    vram = v is not None and v > 0 and pc["vram"] > 0 and pc["vram"] < v * MINIMUM_TOLERANSI
    return (gpu, vram) if gpu or vram else None
