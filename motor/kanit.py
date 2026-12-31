"""
Kaldırır mı? – YouTube ölçümlerinden oyun başına "kanıt" listesi, FPS aralığı ve %1 low oranı (0.10.0+)

Girdi: data/youtube/olcumler.json (arac/youtube_fps.py üretir) ve yanındaki elle_okumalar.json (elle yazılır; kanalın adı
"kanal_adi" alanında)
Kullanan: motor/uygulama_verisi.py, yayin/oyunlar.json'a isteğe bağlı alanlar ekler:
  "kanit":   [{"v": video, "t": bölüm başı (sn), "kanal": "zWORMz Gaming", "gpu", "cpu", "coz", "ayar",
               "fps", "low1", ["dis"]}]   en yeniden eskiye, oyun başına en fazla 12
             "dis" (14.12.2026+): ölçüm tahmini düzeltmede (k / kc) kullanılmadıysa nedeni: "cpu" (işlemci tavanına
             dayanmış olabilir), "coz" (1080p dışı; k 1080p ölçümlerle hesaplanır), "kanal" (kanal doğrulanmadı),
             "diger". Karar data/kalibrasyon_kararlari.json'dan (topluluk_kalibrasyon.calistir yazar); kararı
             bilinmeyen ölçümde alan yazılmaz. Uygulama bu kanıtın altına "Tahmine katılmadı: <neden>" yazar; böylece
             "Tahmini" rozeti ile "Benzer sistemde gerçek test" satırı birbiriyle çelişmez.
             "dis"li test, aynı parçalarla yayınlanan tahminden UZAK_ORAN kattan fazla uzaksa hiç yazılmaz (uzaklik_denetimi).
  "aralik":  tahminin ± oranı (0.20 / 0.25 / 0.40, güven.olcum'a göre; geliştiricininki olmayan tek ölçüm 0.40)
  "guven.yuksek" (22.12.2026+): true = "Güven: Yüksek" (yuksek_guven kuralı); geçmeyen oyunda alan yazılmaz
  "lowOran": %1 low / ortalama FPS (0.4–0.95)
Eski uygulamalar bu alanları okumaz; SEMA değişmez.
"""
import json
import math
import os
import statistics
import sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLCUMLER = os.path.join(KOK, "data", "youtube", "olcumler.json")
LOW_INCELEMELER = os.path.join(KOK, "data", "low_incelemeler.json")   # elle yazılır: yazılı incelemelerin %1 low oranları
GUVEN_OLCUTLERI = os.path.join(KOK, "data", "guven_olcutleri.json")   # arac/geri_test.py olcutleri_yaz
sys.path.insert(0, os.path.join(KOK, "site"))
import fps_motoru as F  # noqa: E402  (uygulamadaki tahminin aynısı)
sys.path.insert(0, os.path.join(KOK, "arac"))
from youtube_fps import KANALLAR  # noqa: E402  (kanal kimliği -> görünen ad)
import surum_duyurusu  # noqa: E402  (yayındaki uygulama sürümü)
import topluluk_kalibrasyon  # noqa: E402  (elle okumalar)

ONAYLI = ("otomatik", "onayli")
EN_FAZLA_KANIT = 12
UZAK_ORAN = 1.5            # tahmine katılmayan test, yayınlanan tahminden bu kattan fazla uzaksa gösterilmez
YUKSEK_OLCUM, YUKSEK_VIDEO, YUKSEK_HATA = 5, 3, 15.0
VARSAYILAN_LOW = 0.75
LOW_EN_AZ, LOW_EN_COK = 0.4, 0.95
LOW_ON_AGIRLIK = 3         # genel oranın ağırlığı: 3 gözlem (low_oranlari)


def olcumleri_oku(yol=OLCUMLER):
    """olcumler.json + yanındaki elle_okumalar.json ("elle": True ile işaretli; aynı video iki kez girmez)"""
    try:
        with open(yol, encoding="utf-8") as f:
            veri = json.load(f)
    except (OSError, ValueError):
        return []
    if not isinstance(veri, list):
        return []
    topluluk_kalibrasyon.celiski_isaretle(veri, os.path.join(os.path.dirname(yol), topluluk_kalibrasyon.CELISKILER))
    elle = topluluk_kalibrasyon.elle_okumalar(
        veri, os.path.join(os.path.dirname(yol), os.path.basename(topluluk_kalibrasyon.ELLE_OKUMALAR)))
    elle_video = {k.get("video") for k in elle}      # elle okunan videonun onaysız kaydı gösterilmez
    return ([k for k in veri if not (k.get("onaysiz") and k.get("video") in elle_video)] if elle_video else veri) + [
        {**k, "elle": True} for k in elle]


def _sayi(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and x > 0


def _onayli(k):
    return k.get("tur") != "cpu" and k.get("durum") in ONAYLI and isinstance(k.get("oyun_id"), int) and _sayi(k.get("fps"))


def _yerli(k):
    """Ölçekleme, kare üretimi, ışın izleme, DLSS 5 ve Performance Mode kapalı: uygulamanın tahminiyle aynı koşul."""
    return (k.get("olcekleme") in (None, "kapali") and not k.get("fg") and not k.get("rt")
            and not k.get("dlss5") and not k.get("performans_modu"))


DIS_KODLARI = ("cpu", "coz", "kanal", "diger")


def dis_kodu(karar):
    """Kalibrasyon kararı -> kanıttaki "dis" kodu. Kullanıldıysa ("k", "kc") ya da bilinmiyorsa None."""
    if not karar or karar in ("k", "kc"):
        return None
    return karar if karar in DIS_KODLARI else "diger"


def _karar(kararlar, k):
    return kararlar.get(f"{k['video']}@{k.get('bas') or 0}")


def yayin_kurali(oyunlar):
    """Oyun satırları, yayındaki uygulamanın işlemci tavanı kuralıyla: ayara göre tavan ve "kcAyar" ancak 0.12.2 iki mağazada
    da yayındayken (F.tavan_kurali). Günlük denetimler kullanıcının gördüğü sayıyla karşılaştırsın."""
    return F.tavan_kurali(oyunlar, surum_duyurusu.magazada(surum_duyurusu.yayindaki_uygulama(), F.TAVAN_SURUMU))


def uzaklik_denetimi(oyunlar, parcalar):
    """f(ölçüm): ölçüm, aynı kart, işlemci, RAM ve ayar için YAYINLANAN tahminden UZAK_ORAN kattan fazla uzaksa o tahmin,
    değilse None. oyunlar: yayına yazılacak kayıtlar (karma dahil), parcalar: parcalar.json içeriği. İşlemcisi bilinmeyen
    (ya da listede olmayan) testte işlemci tavanı sayılmaz. Tahmini olmayan ölçümde (4K, tanınmayan kart, ayarı yok) None."""
    oyun = {o["id"]: o for o in yayin_kurali(oyunlar)}
    gpu, cpu = ({p["ad"]: p for p in parcalar[a]} for a in ("gpu", "cpu"))
    eski = parcalar.get("eskiAdlar") or {}

    def f(k):
        o, g = oyun.get(k["oyun_id"]), gpu.get(eski.get(k["gpu"], k["gpu"]))
        coz = k.get("cozunurluk") or 1080
        if not o or not g or k.get("ayar") not in F.AYAR or coz not in (1080, 1440):
            return None
        c = cpu.get(eski.get(k.get("cpu"), k.get("cpu"))) or {"puan": math.inf}
        t = F.tahmin(o, F.pc_olustur(g, c, k.get("ram") or 16), k["ayar"], coz)[0]
        return t if max(t / k["fps"], k["fps"] / t) > UZAK_ORAN else None
    return f


def kanitlar(olcumler, kararlar=None, uzak=None, gizlenen=None):
    """{appid: [kanıt, ...]}, en yeniden eskiye, en fazla 12. Video başlığı saklanmaz. kararlar: {"video@bas": karar}
    (topluluk_kalibrasyon.kararlari_oku); verilirse kalibrasyonda kullanılmayan kanıta "dis" yazılır.
    Kalibrasyona giren (karar "k" / "kc") her ölçüm listede kalır: güven sayısı (guven.youtube) tam bunları sayar,
    liste onunla çelişmemeli. Girmeyenlerden aynı kart + çözünürlük + ayar için yalnız en yeni ölçüm gösterilir;
    aynı anahtarda kalibrasyona giren bir ölçüm varsa girmeyen hiç gösterilmez (onun yerini alamaz).
    12'yi aşarsa önce kalibrasyona girenler alınır.
    Elle okuma, kalibrasyon kararını verene kadar gösterilmez: güven sayısında henüz yok, liste onunla çelişirdi.
    Onaysız kanalın ölçümü (geniş arama, "onaysiz") yalnız tahmine girince ("k" / "kc") gösterilir.
    "mod": Minecraft'ın modsuz sayfasında Sodium / Iris / OptiFine kurulu test; sayfayı anlatmaz, kalibrasyon bıraktığı anda
    gösterilmez. "eski_surum" (oyun yenilenmeden önce çekilmiş video; ör. The Witcher 3 Remastered) da öyle.
    uzak: uzaklik_denetimi; tahmine katılmayıp yayınlanan tahminden uzak olan test listeye girmez (yerine aynı anahtarın
    tahmine yakın testi geçebilir). gizlenen: liste verilirse bu yüzden görünmeyenler (ölçüm, tahmin) olarak eklenir."""
    kararlar = kararlar or {}
    giren, secilen, uzaklar = [], {}, []   # secilen: (appid, gpu, coz, ayar) -> girmeyen ölçüm
    for k in olcumler:
        if k.get("onaysiz") and _karar(kararlar, k) in ("k", "kc"):
            k = {**k, "durum": "otomatik", "kanal": k.get("kanal_adi") or k.get("kanal")}
        if not (_onayli(k) and _yerli(k) and k.get("gpu") and k.get("video")):
            continue
        if k.get("elle") and not _karar(kararlar, k) or (k.get("mod") or k.get("eski_surum")) and _karar(kararlar, k) not in ("k", "kc"):
            continue
        if kararlar and not dis_kodu(_karar(kararlar, k)):
            giren.append(k)
            continue
        anahtar = (k["oyun_id"], k["gpu"], k.get("cozunurluk"), k.get("ayar"))
        tahmin = uzak(k) if uzak and _karar(kararlar, k) else None
        if tahmin:
            uzaklar.append((anahtar, k, tahmin))
            continue
        eski = secilen.get(anahtar)
        if eski is None or (k.get("tarih") or "", k.get("bas") or 0) > (eski.get("tarih") or "", eski.get("bas") or 0):
            secilen[anahtar] = k
    giren_anahtar = {(k["oyun_id"], k["gpu"], k.get("cozunurluk"), k.get("ayar")) for k in giren}
    if gizlenen is not None:
        gizlenen += [(k, tahmin) for a, k, tahmin in uzaklar if a not in giren_anahtar]
    oyunlar = {}
    for k in giren:
        oyunlar.setdefault(k["oyun_id"], ([], []))[0].append(k)
    for a, k in secilen.items():
        if a not in giren_anahtar:
            oyunlar.setdefault(k["oyun_id"], ([], []))[1].append(k)
    sira = lambda k: (k.get("tarih") or "", k["video"], -(k.get("bas") or 0))   # noqa: E731
    sonuc = {}
    for appid, (gir, girmez) in oyunlar.items():
        gir.sort(key=sira, reverse=True)
        girmez.sort(key=sira, reverse=True)
        liste = gir[:EN_FAZLA_KANIT]
        liste = sorted(liste + girmez[:EN_FAZLA_KANIT - len(liste)], key=sira, reverse=True)
        kayitlar = []
        for k in liste:
            kayit = {"v": k["video"], "t": int(k.get("bas") or 0),
                     "kanal": KANALLAR.get(k.get("kanal"), k.get("kanal") or k.get("kanal_adi") or ""), "gpu": k["gpu"]}
            if k.get("cpu"):
                kayit["cpu"] = k["cpu"]
            if k.get("cozunurluk"):
                kayit["coz"] = k["cozunurluk"]
            if k.get("ayar"):
                kayit["ayar"] = k["ayar"]
            kayit["fps"] = round(k["fps"])
            if _sayi(k.get("low1")):
                kayit["low1"] = round(k["low1"])
            dis = dis_kodu(_karar(kararlar, k))
            if dis:
                kayit["dis"] = dis
            kayitlar.append(kayit)
        sonuc[appid] = kayitlar
    return sonuc


def aralik(olcum, elle=False):
    """Tahminin ± oranı: 5+ gerçek ölçüm 0.20, 2–4 ölçüm 0.25, ölçüm yok 0.40. Tek ölçüm de 0.40 (ölçümsüz gibi
    temkinli), geliştiricinin kendi ölçümüyse (elle) 0.25. Aynı kural: site/fps_motoru.py kaynak_durumu.
    Geri testte (22.12.2026) gerçek FPS'nin 5+ / 1–4 / ölçümsüz gruplarında %60'tan fazlası bu aralıklara düştü;
    eski 0.08 / 0.12 / 0.20 yalnız %26–36'sını kapsıyordu. Tek ölçümle ayarlanan oyunda ±%25 yalnız %40'ını, ±%40
    %52'sini kapsadı (12 oyun, 25 tahmin)."""
    olcum = olcum or 0
    if olcum == 1 and not elle:
        return 0.40
    return 0.20 if olcum >= 5 else 0.25 if olcum >= 1 else 0.40


def guven_olcutleri(yol=GUVEN_OLCUTLERI):
    """{"appid": {"hata": geri test medyan hatası (%), "video": video sayısı, "karma_hata": karma modelin video bazında
    10 katlı geri test medyan hatası (%)}}; dosya yoksa ya da bozuksa boş."""
    try:
        with open(yol, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def yuksek_guven(olcum, olcut, alan="hata"):
    """"Güven: Yüksek" mi: en az 5 ölçüm, en az 3 video ve geri testte medyan hata en çok %15.
    alan="karma_hata": aynı kural karma modelin hatasıyla (oyunlar.json "karma.yuksek")."""
    if not isinstance(olcut, dict) or (olcum or 0) < YUKSEK_OLCUM:
        return False
    hata, video = olcut.get(alan), olcut.get("video")
    return _sayi(hata) and _sayi(video) and video >= YUKSEK_VIDEO and hata <= YUKSEK_HATA


def _sikistir(x):
    return round(min(LOW_EN_COK, max(LOW_EN_AZ, x)), 2)


def low_incelemeler(yol=LOW_INCELEMELER):
    """{appid: [oran, ...]}: yazılı incelemelerin %1 low / ortalama oranları, kaynak başına bir. Yalnız lowOran'a girer.
    Dosya yoksa ya da bozuksa boş; bozuk kayıt atlanır."""
    try:
        with open(yol, encoding="utf-8") as f:
            kayitlar = json.load(f)["oyunlar"]
        sonuc = {k["appid"]: [x for x in k["oranlar"].values() if _sayi(x) and x <= 1] for k in kayitlar
                 if isinstance(k, dict) and isinstance(k.get("appid"), int) and isinstance(k.get("oranlar"), dict)}
    except (OSError, ValueError, KeyError, TypeError):
        return {}
    return {a: liste for a, liste in sonuc.items() if liste}


def low_oranlari(olcumler, incelemeler=None):
    """({appid: oran}, genel oran). Gözlem: bir videonun low1/fps ortancası (aynı videonun ölçümleri birbirine benzer, tek
    sayılır) ya da bir yazılı inceleme (incelemeler: low_incelemeler()). Az gözlemli oyunun ortancası gürültülüdür, genel
    orana çekilir: (n x gözlemlerin ortancası + LOW_ON_AGIRLIK x genel) / (n + LOW_ON_AGIRLIK). Gözlemi olmayan oyun
    sözlükte yoktur (genel oran kullanılır). Genel oran bütün ölçümlerin ortancası (hiç ölçüm yoksa 0.75). Hepsi 0.4–0.95
    arasına sıkıştırılır. Kare üretimi (FG) açık ölçümler katılmaz: low1/fps oranını bozar.
    Videoyu dışarıda bırakan denemede (31.12.2026, 154 oyun) oyun başına ortalama hata, "en az 3 ölçüm, yoksa genel" diyen
    eski kuralın %21,9'undan %21,3'e indi."""
    videolar = {}
    for k in olcumler:
        if _onayli(k) and _sayi(k.get("low1")) and not k.get("fg") and not k.get("mod") and not k.get("eski_surum"):
            videolar.setdefault(k["oyun_id"], {}).setdefault(k.get("video"), []).append(k["low1"] / k["fps"])
    hepsi = [o for v in videolar.values() for liste in v.values() for o in liste]
    genel = _sikistir(statistics.median(hepsi)) if hepsi else VARSAYILAN_LOW
    gozlemler = {a: [statistics.median(liste) for liste in v.values()] for a, v in videolar.items()}
    for a, liste in (incelemeler or {}).items():
        gozlemler[a] = gozlemler.get(a, []) + liste
    return {a: _sikistir((len(g) * statistics.median(g) + LOW_ON_AGIRLIK * genel) / (len(g) + LOW_ON_AGIRLIK))
            for a, g in gozlemler.items()}, genel
