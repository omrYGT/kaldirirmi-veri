"""
Kaldırır Mı? - Günlük güncelleme
--------------------------------
GitHub Actions bunu her gün kendiliğinden çalıştırır (.github/workflows/gunluk.yml).
Elle de çalıştırılabilir:  python arac/gunluk.py

Ne yapar?
  1. Supabase'e küçük bir sorgu atar. Ücretsiz plandaki proje 1 hafta kullanılmayınca duraklatılıyor;
     her gün bir sorgu gelince bu hiç olmaz. (SUPABASE_URL ve SUPABASE_KEY ortam değişkenleri gerekir.
     Anahtar, uygulamadaki herkese açık "publishable" anahtardır, gizli anahtar asla kullanılmaz.)
  2. Steam'in "Yeni çıkanlar" ve "Çok satanlar" listeleriyle SteamSpy'ın son 2 haftanın en çok
     oynananlar listesine bakar. Listemizde olmayan oyunların sistem gereksinimlerini Steam'den çeker,
     yeterince ilgi gören (en az 100 inceleme ya da çok satanlarda) oyunları data/gunluk_oyunlar.json'a ekler.
     Yetişkin içerikli yeni oyun eklenmez (motor/yetiskin.py), raporda adı ve nedeniyle yazar; listedeki bir
     oyunun durumu sonradan değişirse silinmez, raporda uyarılır.
  3. DLSS / FSR destek listesini yeni oyunlarla yeniden eşleştirir.
  4. Uygulamanın indirdiği yayin/oyunlar.json, yayin/parcalar.json ve yayin/surum.json dosyalarını üretir.
     Parça listesine data/yeni_parcalar.json'daki parçalar da eklenir.
     Listeler değişmediyse sürüm numarası da değişmez, uygulama boşuna indirme yapmaz.
  5. Gereksinimlerde geçip listemizde olmayan parçaları data/rapor/eksik_parcalar.json'a yazar.
     Haftalık kontrol bu rapora bakıp eksik parçaları data/yeni_parcalar.json'a ekler.
  6. Kapak adresi tahmin edilmiş ya da eksik Steam oyunlarının gerçek kapak adresini Steam'den sorar
     (motor/kapak_duzelt.py, data/kapak_duzeltme.json).
  7. Kullanıcıların FPS bildirimlerinden oyun katsayılarını günceller (motor/topluluk_kalibrasyon.py):
     böylece bildirilen FPS herkesin (telefon ve bilgisayar) tahminini düzeltir.
  8. Haberler sekmesi için yayin/haberler.json'u üretir (NVIDIA sürücüsü, oyunların resmî Steam
     duyuruları, data/duyurular.json). Ayrıntılar motor/haberler.py'de. Haberlerde bir sorun olursa
     oyun listesi yine de güncellenir.
  9. Steam'den olumlu inceleme oranı, inceleme sayısı ve oyun modlarını (tek / çok oyunculu, co-op) sorar
     (motor/steam_ek.py, data/steam_ek.json önbelleği: günde en fazla 2000 oyun, 30 günde bir yenilenir).
 10. SteamSpy'dan Steam kullanıcı etiketlerini sorar (benzer oyun önerileri; motor/steam_etiket.py,
     data/steam_etiket.json önbelleği: saniyede en fazla 1 istek, günde en fazla 300 oyun, 30 günde bir yenilenir,
     önce bugün eklenen oyunlar).
 11. yayin/uygulama.json'daki en yeni sürümün duyurusu data/duyurular.json'da yoksa data/surum_notlari.json'daki
     metinle ekler (motor/surum_duyurusu.py; haberlerden önce, böylece aynı çalıştırmada çevrilir).
 12. Steam'den her oyunun gerçek dikey kapak (library_capsule, 600x900) adresini sorar; varsayılan adresten farklıysa
     yayin/oyunlar.json'a "dikey" olarak yazılır (motor/steam_dikey.py, data/steam_dikey.json: günde en fazla 300
     oyun, 30 günde bir yenilenir, popüler oyunlar önce).
"""
import datetime
import difflib
import json
import math
import os
import sys
import re
import time
import urllib.parse
import urllib.request

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, KOK)
sys.path.insert(0, os.path.join(KOK, "motor"))
import haberler  # noqa: E402
import kapak_duzelt  # noqa: E402
import topluluk_kalibrasyon  # noqa: E402
import olcekleme_eslestir  # noqa: E402
import parca_uret  # noqa: E402
import pcgw  # noqa: E402
import steam_ek  # noqa: E402
import steam_etiket  # noqa: E402
import steam_dikey  # noqa: E402
import surum_duyurusu  # noqa: E402
import surum_haberi  # noqa: E402
import yetiskin  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geri_test  # noqa: E402  ("Güven: Yüksek" ölçütleri)
import celiski  # noqa: E402  (tahminle çelişen testler)
import youtube_fps  # noqa: E402  (Lite örneklem kontrolü özeti)
import steam_veri as S  # noqa: E402
import igdb_kapak  # noqa: E402
import uygulama_verisi  # noqa: E402

DATA = os.path.join(KOK, "data")
YAYIN = os.path.join(KOK, "yayin")
GUNLUK = os.path.join(DATA, "gunluk_oyunlar.json")
ATLANAN = os.path.join(DATA, "gunluk_atlanan.json")

EN_FAZLA_ISTEK = 80     # bir günde en fazla bu kadar oyunun ayrıntısı çekilir (Steam'i yormamak için)
RAPOR_GUN = 7           # yetişkin içerik kuralının elediği oyun bu kadar gün raporda yazar
EN_AZ_INCELEME = 100    # çok satanlarda olmayan yeni bir oyunun listeye girmesi için gereken inceleme sayısı
BEKLEME = 1.5


def oku(yol, bos):
    if not os.path.exists(yol):
        return bos
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


def yaz(yol, veri):
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=1)


def supabase_uyandir():
    adres = os.environ.get("SUPABASE_URL", "").rstrip("/")
    anahtar = os.environ.get("SUPABASE_KEY", "")
    if not adres or not anahtar:
        print("Supabase: adres ya da anahtar verilmedi, atlandı")
        return False
    if not anahtar.startswith("sb_publishable_"):
        print("Supabase: sadece herkese açık (publishable) anahtar kullanılır, atlandı")
        return False
    istek = urllib.request.Request(
        f"{adres}/rest/v1/rpc/fps_ozeti2",
        data=json.dumps({"p_oyun_id": 730}).encode("utf-8"),
        headers={"apikey": anahtar, "Content-Type": "application/json", "User-Agent": S.USER_AGENT},
        method="POST",
    )
    try:
        with urllib.request.urlopen(istek, timeout=30) as r:
            print(f"Supabase: yanıt verdi (kod {r.status})")
            return True
    except Exception as e:  # iş durmasın; ertesi gün tekrar denenir
        print(f"Supabase: ulaşılamadı ({e})")
        return False


ELLE = os.path.join(DATA, "elle_eklenecek.json")
ISTEKLER = os.path.join(DATA, "oyun_istekleri.json")
# YouTube FPS işinin "oyun listede yok" videolarından açtığı otomatik istekler: {metin: son görülme günü}
YOUTUBE_ISTEKLER = os.path.join(DATA, "youtube", "oyun_istekleri.json")
ISTEK_RAPORU = {"istek": 0, "youtube": 0, "eslesen": 0, "aranan": 0, "zaten_var": 0, "sure_doldu": False}
EN_AZ_KAPSAMA = 0.5   # kısmi eşleşmede istek, oyun adının en az yarısı kadar olmalı
YAKINLIK = 0.9        # yazım hatası: istek ile listedeki ad arasındaki en düşük benzerlik oranı


def _supabase_cagir(fonksiyon, govde):
    """Supabase'deki izinli bir fonksiyonu herkese açık anahtarla çağırır. Olmazsa None."""
    adres = os.environ.get("SUPABASE_URL", "").rstrip("/")
    anahtar = os.environ.get("SUPABASE_KEY", "")
    if not adres or not anahtar.startswith("sb_publishable_"):
        return None
    istek = urllib.request.Request(
        f"{adres}/rest/v1/rpc/{fonksiyon}",
        data=json.dumps(govde).encode("utf-8"),
        headers={"apikey": anahtar, "Content-Type": "application/json", "User-Agent": S.USER_AGENT},
        method="POST",
    )
    try:
        with urllib.request.urlopen(istek, timeout=30) as r:
            return json.loads(r.read().decode("utf-8") or "null")
    except Exception as e:  # noqa: BLE001 - iş durmasın
        print(f"Supabase {fonksiyon}: ulaşılamadı ({e})")
        return None


def _sadele(metin):
    """Karşılaştırma için: küçük harf, sadece harf ve rakam, tek boşluk ("Hollow Knight™: Silksong" -> "hollow knight silksong")."""
    m = (metin or "").lower().replace("™", "").replace("®", "")
    m = re.sub(r"[^\w\s]", " ", m)
    return re.sub(r"\s+", " ", m).strip()


def _artikelsiz(ad):
    """Baştaki "the" atılır: "the witcher 3 wild hunt" -> "witcher 3 wild hunt" (sadeleştirilmiş adlar için)."""
    return ad[4:] if ad.startswith("the ") else ad


def eslesme_asamasi(istek, ad):
    """Sadeleştirilmiş istek ile Steam'deki sadeleştirilmiş ad: 1 = birebir, 2 = ad istekle başlıyor,
    3 = kısmi (istek adın içinde kelime olarak geçiyor ve adın en az yarısı kadar), None = eşleşmiyor.
    Baştaki "the" iki tarafta da yok sayılır."""
    i, a = _artikelsiz(istek or ""), _artikelsiz(ad or "")
    if not i or not a:
        return None
    if a == i:
        return 1
    if a.startswith(i + " "):
        return 2
    if re.search(r"(^| )" + re.escape(i) + r"( |$)", a) and len(i) / len(a) >= EN_AZ_KAPSAMA:
        return 3
    return None


def steam_eslestir(metin, ogeler, inceleme_sayilari):
    """Steam araması sonuçlarından ([{"type", "id", "name"}]) isteğe en uygun oyunun appid'i; yoksa None.
    Önce birebir ad, sonra istekle başlayan ad, sonra kısmi eşleşme (bkz. eslesme_asamasi). Kazanan aşamada birden
    fazla aday kalırsa (ör. "grid" için GRID Legends, GRID Autosport) inceleme sayısı en yüksek olan seçilir;
    eşitlikte (ya da sayı alınamazsa) Steam'in sırası. inceleme_sayilari([appid]) -> {appid: n} sadece birden
    fazla aday kalınca, bir kez çağrılır.
    Günlük iş ve hızlı oyun isteği işi bu kuralı birlikte kullanır (istenen_oyunlar)."""
    istek = _sadele(metin)
    asamalar = {}
    for oge in (ogeler or [])[:10]:
        if oge.get("type") != "app" or not oge.get("id"):
            continue
        asama = eslesme_asamasi(istek, _sadele(oge.get("name", "")))
        if asama and int(oge["id"]) not in asamalar.get(asama, []):
            asamalar.setdefault(asama, []).append(int(oge["id"]))
    if not asamalar:
        return None
    adaylar = asamalar[min(asamalar)][:5]
    if len(adaylar) == 1:
        return adaylar[0]
    sayilar = inceleme_sayilari(adaylar) or {}
    return max(adaylar, key=lambda a: (sayilar.get(a) or 0, -adaylar.index(a)))


def _populerlik_sorucu(bugun, bitis=None):
    """Bir çalıştırma boyunca kullanılan popülerlik sorgusu: sor([appid]) -> {appid: inceleme sayısı}.
    Önce data/steam_ek.json önbelleği; orada olmayanlar tek istekte, tek denemeyle Steam'e sorulur (ve önbelleğe
    yazılır). Steam bir kez yanıt vermezse ya da süre (bitis, time.monotonic) dolduysa o çalıştırmada Steam'e bir daha
    gidilmez; sadece önbellek kullanılır, önbellekte olmayan adaylar Steam'in sırasıyla seçilir."""
    calisiyor = [True]

    def steam(url):
        if not calisiyor[0] or _sure_doldu(bitis):
            return None
        time.sleep(BEKLEME)
        v = S.indir(url, deneme=1)
        if v is None:
            calisiyor[0] = False
            print("Steam popülerlik bilgisi alınamadı; bu çalıştırmada sadece önbellek kullanılacak")
        return v

    def sor(adaylar):
        return steam_ek.inceleme_sayilari(adaylar, bugun, steam, yol=os.path.join(DATA, "steam_ek.json"))

    return sor


def _haric_yolu():
    return os.path.join(DATA, "haric_oyunlar.json")


def liste_adlari():
    """Listedeki oyunlar: {sadeleştirilmiş ad (baştaki "the" atılmış): appid}."""
    adlar, haric = {}, uygulama_verisi.haric_oyunlar(_haric_yolu())
    for yol in (os.path.join(DATA, "oyunlar.json"), os.path.join(DATA, "ek_steam_oyunlari.json"), GUNLUK):
        for g in oku(yol, []):
            ad = _artikelsiz(_sadele(g.get("ad")))
            if ad and g.get("appid") and int(g["appid"]) not in haric:
                adlar.setdefault(ad, int(g["appid"]))
    return adlar


def listede_benzeri(metin, adlar):
    """İstek (yazım hatasıyla da olsa) listedeki bir oyun mu? appid ya da None.
    Benzerlik en az YAKINLIK olmalı ve adlardaki sayılar birebir aynı olmalı ("black ops 7" isteği
    listedeki "black ops 6"ya, "fifa 23" "fifa 22"ye bağlanmasın). ("asetto corsa" -> Assetto Corsa)"""
    i = _artikelsiz(_sadele(metin))
    if not i:
        return None
    if i in adlar:
        return adlar[i]
    sayilar = re.findall(r"\d+", i)
    en, en_oran = None, YAKINLIK
    for ad, appid in adlar.items():
        if 2 * min(len(ad), len(i)) / (len(ad) + len(i)) < YAKINLIK:
            continue  # uzunluk farkı yüzünden zaten yeterince benzer olamaz
        if re.findall(r"\d+", ad) != sayilar:
            continue
        oran = difflib.SequenceMatcher(None, i, ad).ratio()
        if oran > en_oran or (en is None and oran >= en_oran):
            en, en_oran = appid, oran
    return en


def _sure_doldu(bitis):
    return bitis is not None and time.monotonic() > bitis


STEAM_ISTEGI = re.compile(r"steam:(\d{1,10})", re.I)   # uygulamanın içe aktarmadan gönderdiği appid isteği


def istenen_oyunlar(bugun, bitis=None):
    """Uygulamadaki "Oyun iste" isteklerini işler, Steam'de bulunanların appid'lerini döndürür.
    - Listede zaten olan oyun (yazım hatasıyla istense de, bkz. listede_benzeri) Steam'de aranmaz;
      istek "zaten_var" olarak kapanır.
    - Kalanlar Steam'de aranır ve steam_eslestir kuralıyla eşleştirilir.
    - "steam:<appid>" biçimindeki istekler (uygulamada "Steam'den içe aktar" > listede olmayan oyunlar) aranmaz:
      appid doğrudan kullanılır. Oyun değilse (DLC, program) ya da şartları tutmuyorsa oyunlari_ekle eklemez.
    Kayıt: data/oyun_istekleri.json (cozulen, zaten_var, bulunamayan). Bulunamayan bir ada 7 gün sonra tekrar bakılır.
    YouTube FPS işinin otomatik istekleri (data/youtube/oyun_istekleri.json, son 30 gün) uygulama isteklerinden
    sonra aynı kurallarla işlenir; Steam'de bulunamayan sessizce "bulunamayan"a düşer.
    bitis: time.monotonic() cinsinden süre sınırı (hızlı iş); dolunca kalan istekler Steam'de aranmaz, sonraki
    çalıştırmaya kalır."""
    kayit = oku(ISTEKLER, {})
    cozulen = kayit.setdefault("cozulen", {})
    zaten_var = kayit.setdefault("zaten_var", {})
    bulunamayan = kayit.setdefault("bulunamayan", {})
    ozet = _supabase_cagir("oyun_istekleri_ozeti", {"p_gun": 30}) or []
    sinir = (datetime.date.fromisoformat(bugun) - datetime.timedelta(days=30)).isoformat()
    youtube = [m for m, g in sorted(oku(YOUTUBE_ISTEKLER, {}).items()) if g >= sinir
               and m not in {(s or {}).get("metin") for s in ozet}]
    ozet = list(ozet) + [{"metin": m} for m in youtube]
    adlar = liste_adlari() if ozet else {}
    bulunan, aranan, zaten, doldu = [], 0, 0, False
    populerlik = _populerlik_sorucu(bugun, bitis)
    for satir in ozet:
        metin = (satir or {}).get("metin") or ""
        if not metin:
            continue
        appid = STEAM_ISTEGI.fullmatch(metin.strip())
        if appid:
            bulunan.append(int(appid.group(1)))
            continue
        if metin in cozulen:
            bulunan.append(int(cozulen[metin]))
            continue
        if metin in zaten_var:
            zaten += 1
            continue
        benzer = listede_benzeri(metin, adlar)
        if benzer:
            zaten_var[metin] = benzer
            bulunamayan.pop(metin, None)  # 7 günlük bekleme de kalkar
            zaten += 1
            continue
        son = bulunamayan.get(metin)
        if son and (datetime.date.fromisoformat(bugun) - datetime.date.fromisoformat(son)).days < 7:
            continue
        if aranan >= 25:  # günde en fazla 25 arama
            break
        if _sure_doldu(bitis):
            doldu = True
            break
        aranan += 1
        time.sleep(BEKLEME)
        v = S.indir("https://store.steampowered.com/api/storesearch/?term="
                    + urllib.parse.quote(metin) + "&l=english&cc=TR") or {}
        secilen = steam_eslestir(metin, v.get("items"), populerlik)
        if secilen:
            cozulen[metin] = secilen
            bulunamayan.pop(metin, None)
            bulunan.append(secilen)
        else:
            bulunamayan[metin] = bugun
    if ozet or os.path.exists(ISTEKLER):
        yaz(ISTEKLER, kayit)
    ISTEK_RAPORU.update(istek=len(ozet) - len(youtube), youtube=len(youtube), eslesen=len(bulunan), aranan=aranan,
                        zaten_var=zaten, sure_doldu=doldu)
    print(f"Oyun istekleri: {len(ozet)} istek, Steam'de eşleşen: {len(bulunan)}, listede zaten olan: {zaten}, "
          f"bugün aranan: {aranan}")
    return bulunan


def adaylar(istenen=()):
    """Bakılacak oyunlar: {appid: kaynak}. Kaynak "elle" / "cok_satan" / "steamspy" ise inceleme şartı aranmaz.
    data/elle_eklenecek.json'daki ve uygulamadan "Oyun iste" ile istenen oyunlar en başa konur,
    böylece günlük sınıra takılmaz. data/haric_oyunlar.json "istisna"daki oyunlar da (yanlış elenip geri istenenler)."""
    sonuc = {}
    for appid in list(oku(ELLE, {}).get("oyunlar", [])) + sorted(yetiskin.istisnalar(_haric_yolu())) + list(istenen):
        sonuc[int(appid)] = "elle"
    v = S.indir("https://store.steampowered.com/api/featuredcategories/?cc=tr&l=english") or {}
    for anahtar, kaynak in (("top_sellers", "cok_satan"), ("new_releases", "yeni"), ("specials", "indirim")):
        for oge in (v.get(anahtar) or {}).get("items", []) or []:
            if oge.get("type", 0) != 0 or not oge.get("id"):
                continue  # 0 = oyun; paketler ve diğerleri atlanır
            appid = int(oge["id"])
            if sonuc.get(appid) not in ("cok_satan", "elle"):
                sonuc[appid] = kaynak
    time.sleep(BEKLEME)
    v = S.indir("https://steamspy.com/api.php?request=top100in2weeks") or {}
    for anahtar in v:
        if str(anahtar).isdigit():
            sonuc.setdefault(int(anahtar), "steamspy")
    return sonuc


def populerlik(inceleme):
    """uygulama_verisi.populerlik_puani'nın inceleme sayısından kaba bir karşılığı
    (SteamSpy verisi olmayan yeni oyunlar için; sahip sayısı ~25 x inceleme sayılır)."""
    inceleme = max(0, int(inceleme or 0))
    return math.log10(inceleme + 1) * 2 + math.log10(inceleme * 25 + 1)


def bilinen_oyunlar():
    """Listede zaten olan (ya da bir daha bakılmayacak) oyunlar: (bilinen appid'ler, {appid: atlanma günü})."""
    bilinen = {int(g["appid"]) for g in oku(os.path.join(DATA, "oyunlar.json"), [])}
    bilinen |= {int(g["appid"]) for g in oku(os.path.join(DATA, "ek_steam_oyunlari.json"), [])}
    bilinen |= {int(g["appid"]) for g in oku(GUNLUK, [])}
    bilinen |= uygulama_verisi.haric_oyunlar(_haric_yolu())   # oyun olmayan ya da yetişkin içerikli (data/haric_oyunlar.json)
    atlanan = {int(k): v for k, v in oku(ATLANAN, {}).items()}
    return bilinen, atlanan


def yeni_oyunlari_topla(bugun):
    try:
        istenen = istenen_oyunlar(bugun)
    except Exception as e:  # noqa: BLE001 - istekler hiçbir zaman günlük işi durdurmamalı
        print(f"Oyun istekleri okunamadı: {e}")
        istenen = []
    return oyunlari_ekle(adaylar(istenen), bugun)


# Bu çalıştırmada: "cevapsiz" Steam içerik bilgisi alınamadığı için ertelenen, "supheli" eklenen ama bakılması gereken
YETISKIN_RAPORU = {"cevapsiz": [], "supheli": []}


def _yetiskin_nedeni(o):
    """Yeni oyun yetişkin içerik kuralına takılıyorsa gerekçe, yoksa None. Steam yanıt vermezse yetiskin.YanitYok,
    oyunun içerik bilgisi hiçbir mağazada yoksa LookupError."""
    tur = set(o.get("turler") or []) & uygulama_verisi.YETISKIN
    if tur:
        return "Steam türü: " + ", ".join(sorted(tur))
    b = yetiskin.bilgi(o["appid"], lambda u: S.indir(u, deneme=2))
    if b is None:
        raise LookupError
    neden = yetiskin.neden(b)
    if not neden and yetiskin.supheli(b):
        YETISKIN_RAPORU["supheli"].append(f"{o['ad']} ({o['appid']}): {yetiskin.supheli(b)}")
    return neden


def yetiskin_satirlari(bugun):
    """Yetişkin içerik kuralının rapor satırları: elenen yeni oyunlar (son RAPOR_GUN gün), listede durumu değişenler
    (karar verilene kadar her gün), Steam yanıt vermediği için ertelenenler ve şüpheliler."""
    sinir = (datetime.date.fromisoformat(bugun) - datetime.timedelta(days=RAPOR_GUN)).isoformat()
    istisna = yetiskin.istisnalar(_haric_yolu())
    elenen = [(a, k) for a, k in (oku(_haric_yolu(), {}).get("oyunlar") or {}).items()
              if k.get("kaynak") == "otomatik" and k.get("tarih", "") >= sinir and int(a) not in istisna]
    satirlar = [f"- Yetişkin içerik kuralının elediği yeni oyun (son {RAPOR_GUN} gün): {len(elenen)}"
                + (" — yanlışsa data/haric_oyunlar.json \"istisna\"ya ekle" if elenen else "")]
    satirlar += [f"  - {k.get('ad')} ({a}), {k.get('tarih')}: {k.get('neden')}" for a, k in elenen]
    uyari = yetiskin.uyarilar(os.path.join(DATA, "yetiskin_kontrol.json"), _haric_yolu())
    if uyari:
        satirlar.append(f"- UYARI: listede olup yetişkin içerik kuralına takılan {len(uyari)} oyun (silinmedi; "
                        "data/haric_oyunlar.json \"oyunlar\"a ya da \"istisna\"ya ekleyerek karar ver)")
        satirlar += [f"  - {k.get('ad')} ({a}), {k.get('tarih')}: {k.get('neden')}" for a, k in uyari.items()]
    if YETISKIN_RAPORU["supheli"]:
        satirlar.append("- UYARI: eklenen ama cinsellik etiketi önde olan oyun: " + "; ".join(YETISKIN_RAPORU["supheli"]))
    if YETISKIN_RAPORU["cevapsiz"]:
        satirlar.append("- Steam içerik bilgisi alınamadığı için sonraki çalıştırmaya kalan oyun: "
                        + ", ".join(YETISKIN_RAPORU["cevapsiz"][:20]))
    return satirlar


def oyunlari_ekle(aday, bugun, bitis=None):
    """aday: {appid: kaynak}. Listede olmayanların Steam ayrıntısını çeker; uygun olanları data/gunluk_oyunlar.json'a
    ekler. Sistem gereksinimi olmayanlar data/gunluk_atlanan.json'a, yetişkin içerik kuralına takılanlar
    (motor/yetiskin.py) data/haric_oyunlar.json'a yazılır. Dönüş: eklenen oyunların adları.
    Günlük iş ve hızlı oyun isteği işi (arac/oyun_istegi.py) aynı kuralları kullanır. bitis: time.monotonic() cinsinden
    süre sınırı; dolunca kalan adaylara bakılmaz (sonraki çalıştırmada yine aday olurlar)."""
    bilinen, atlanan = bilinen_oyunlar()
    gunluk = oku(GUNLUK, [])
    yeni_aday = [a for a in aday if a not in bilinen and a not in atlanan]
    print(f"Aday: {len(aday)}, listede olmayan: {len(yeni_aday)}")

    istisna = yetiskin.istisnalar(_haric_yolu())
    YETISKIN_RAPORU.update(cevapsiz=[], supheli=[])
    eklenen, cevapsiz = [], 0
    for appid in yeni_aday[:EN_FAZLA_ISTEK]:
        if _sure_doldu(bitis):
            ISTEK_RAPORU["sure_doldu"] = True
            print("Süre sınırı doldu; kalan adaylara sonraki çalıştırmada bakılacak")
            break
        time.sleep(BEKLEME)
        o = S.oyun_detayi(appid)
        if o is None or not (o["gereksinim"]["minimum"]["ham"] or o["gereksinim"]["onerilen"]["ham"]):
            atlanan[appid] = bugun  # oyun değil ya da sistem gereksinimi yok: bir daha bakılmaz
            continue
        if o.get("yakinda"):
            continue  # henüz çıkmadı; çıkınca yine listelerde görünür
        if aday[appid] not in ("elle", "cok_satan", "steamspy") and (o.get("inceleme") or 0) < EN_AZ_INCELEME:
            continue  # şimdilik az ilgi görüyor; listelerde kalırsa sonraki günlerde tekrar bakılır
        if appid not in istisna:
            try:
                neden = _yetiskin_nedeni(o)
                cevapsiz = 0
            except (yetiskin.YanitYok, LookupError) as e:   # bilinmeden eklenmez; sonraki çalıştırmada yine aday
                YETISKIN_RAPORU["cevapsiz"].append(f"{o['ad']} ({appid})")
                cevapsiz = cevapsiz + 1 if isinstance(e, yetiskin.YanitYok) else 0
                if cevapsiz >= yetiskin.EN_FAZLA_HATA:
                    print("Steam içerik bilgisi alınamıyor; kalan adaylara sonraki çalıştırmada bakılacak")
                    break
                continue
            if neden:
                yetiskin.elenen_kaydet(appid, o["ad"], neden, bugun, _haric_yolu())
                print(f"  - yetişkin içerik, eklenmedi: {o['ad']} ({appid}): {neden}")
                continue
        o["pop"] = round(populerlik(o.get("inceleme")), 3)
        o["eklenme"] = bugun
        o["kaynak"] = "gunluk"
        gunluk.append(o)
        eklenen.append(o["ad"])
        print(f"  + {o['ad']} ({appid})")

    yaz(GUNLUK, gunluk)
    yaz(ATLANAN, {str(k): v for k, v in sorted(atlanan.items())})
    return eklenen


def cpu_uyari_satiri(liste):
    """Yalnız işlemcisi tanınmadığı için k'ya girmeyen YouTube ölçümleri: özet satırı (boşsa "") ve her biri için
    GitHub Actions uyarısı (::warning::, çalıştırma sayfasında görünür)."""
    if not liste:
        return ""
    parca = []
    for x in liste:
        ham = topluluk_kalibrasyon.cpu_ham_metni(x)
        parca.append(f"{x.get('video')}@{x.get('bas')} ({ham})")
        print(f"::warning title=İşlemci tanınmadı::YouTube ölçümü k'ya girmedi: https://youtu.be/{x.get('video')}"
              f"?t={x.get('bas')} oyun {x.get('oyun_id')}, okunan işlemci: {ham}")
    return f"\n- UYARI: işlemcisi tanınmadığı için k'ya girmeyen {len(liste)} YouTube ölçümü: " + ", ".join(parca)


GUVEN_TUTARSIZ = []   # son oyun listesi üretiminde güven / katılan test sayısı çelişen oyunlar (liste yazılmadı)


GIZLENEN_KANIT = []   # son oyun listesinde tahminle çeliştiği için gösterilmeyen testler (kanit.uzaklik_denetimi)


def gizlenen_kanit_satiri(liste):
    return (f"- Tahminle çeliştiği için uygulamada gösterilmeyen test: {len(liste)}"
            + (" (" + " | ".join(f"{x['ad']}, {celiski.test_metni(x)}" for x in liste) + ")" if liste else ""))


def celiski_satirlari():
    """Çelişki denetimi (arac/celiski.py): data/youtube/celiskiler.json'u yazar. Dönüş: günlük raporun satırları"""
    try:
        return celiski.rapor_satirlari(celiski.gunluk())
    except Exception as e:  # noqa: BLE001 - denetim oyun listesini durdurmamalı; dünkü celiskiler.json kalır
        return [f"- Çelişki denetimi: yapılamadı ({e})"]


def guven_uyari_satiri(liste):
    """Güven sayısı ile tahmine katılan test sayısı çelişirse yayin/ yazılmaz; raporda UYARI."""
    if not liste:
        return "- Güven / test listesi tutarlılığı: tamam"
    return (f"- UYARI: {len(liste)} oyunda güven sayısı ile tahmine katılan YouTube testi sayısı çelişiyor; "
            "yayin/oyunlar.json ve surum.json YAZILMADI (eski liste yayında): "
            + ", ".join(f"{x['ad']} ({x['id']}): guven.youtube {x['guven']}, katılan {x['katilan']}" for x in liste[:20]))


def karma_satiri(kal):
    """Günlük raporun karma model satırı; k'sına kullanıcı grubu giren (karma almayan) oyun varsa UYARI."""
    if "karma" not in kal:
        return ""
    k = kal.get("karma_kullanici") or []
    return (f"\n- Karma model: {kal['karma']} oyun"
            + (f"\n- UYARI: k'sına kullanıcı grubu girdiği için karma yazılmayan {len(k)} oyun: " + ", ".join(k[:20])
               if k else ""))


def kanal_degisim_satiri(kal):
    """Onay durumu değişen YouTube kanalı: canlı FPS'ler oynar, raporda uyarı (değişen yoksa "")."""
    return "".join(f"\n- ⚠️ Kanal durumu değişti: {x['ad']}, {x['sayi']} ölçüm "
                   + ("girdi" if x["durum"] == "dogrulandi" else "çıktı") for x in kal.get("kanal_degisen") or [])


def _liste_ve_parcalar():
    """parcalar.json (karma "fk" her turda yeniden) ve ardından oyunlar.json + surum.json. Liste yazılmazsa (güven
    tutarsızlığı) parcalar.json da önceki haline döner: sha256 ikisini birlikte denetler."""
    yol = os.path.join(YAYIN, "parcalar.json")
    onceki = None
    if os.path.exists(yol):
        with open(yol, "rb") as f:
            onceki = f.read()
    parca_uret.yaz(YAYIN)
    rapor = uygulama_verisi.main(YAYIN)
    GUVEN_TUTARSIZ[:] = rapor.get("guven_tutarsiz") or []
    GIZLENEN_KANIT[:] = rapor.pop("gizlenen_kanit", None) or []
    if GUVEN_TUTARSIZ and onceki is not None:
        with open(yol, "wb") as f:
            f.write(onceki)
    return rapor


def oyun_listesini_yaz(kalibrasyon_sonra=False):
    """yayin/parcalar.json, yayin/oyunlar.json ve yayin/surum.json'u üretir (liste değişmediyse sürüm değişmez).
    Yeni oyunların DLSS / FSR desteği eşleştirilir. kalibrasyon_sonra=False: ilk tur (günlük işte ardından topluluk
    kalibrasyonu çalışır ve bu fonksiyon kalibrasyon_sonra=True ile tekrar çağrılır). True: son tur; eksik parça
    raporu data/rapor/eksik_parcalar.json'a yazılır ve döndürülür."""
    os.makedirs(YAYIN, exist_ok=True)
    if not kalibrasyon_sonra:
        _liste_ve_parcalar()
        olcekleme_eslestir.main(os.path.join(YAYIN, "oyunlar.json"), ayrinti=False)
        return None
    rapor = _liste_ve_parcalar()  # yeni oyunların DLSS / FSR bilgisi, yeni katsayılar ve karma ile tekrar
    os.makedirs(os.path.join(DATA, "rapor"), exist_ok=True)
    yaz(os.path.join(DATA, "rapor", "eksik_parcalar.json"), rapor)
    return rapor


def kapsam_satirlari(yayin_yolu=None, butce_yolu=None, n=200, olcum_yolu=None, bugun=None):
    """Ölçüm kapsamı: popüler ilk n oyunun kaçında kalibrasyona giren gerçek ölçüm (kullanıcı bildirimi ya da
    YouTube) var, ve YouTube FPS işinin bekleyen okunacak video sayısı (data/youtube/butce.json "bekleyen")."""
    oyunlar = sorted(oku(yayin_yolu or os.path.join(YAYIN, "oyunlar.json"), []), key=lambda o: o.get("sira", 10 ** 9))
    ilk = oyunlar[:n]
    olculen = sum(1 for o in ilk if ((o.get("guven") or {}).get("olcum") or 0) > 0)
    butce = oku(butce_yolu or os.path.join(DATA, "youtube", "butce.json"), {})
    bekleyen = butce.get("bekleyen")
    olcumler = oku(olcum_yolu or os.path.join(DATA, "youtube", "olcumler.json"), [])
    kontrol = youtube_fps.kontrol_yeniden_satiri(butce)
    return [f"- Popüler ilk {len(ilk)} oyunun {olculen}'inde kalibrasyona giren ölçüm var",
            f"- Bekleyen okunacak video: {bekleyen if bekleyen is not None else '?'}"
            + (f" (YouTube FPS, {butce.get('tarih')})" if butce.get("tarih") else ""),
            f"- 503 nedeniyle atlanan video: {butce.get('atlanan_503', 0)}"
            ] + ([f"- {kontrol}"] if kontrol else []) + youtube_fps.lite_orneklem_satirlari(olcumler, bugun)


def _turler(sayilar):
    """{"HTTP 503": 4, "zaman aşımı": 1} -> " (HTTP 503: 4, zaman aşımı: 1)"; boşsa ""."""
    if not isinstance(sayilar, dict) or not sayilar:
        return ""
    return " (" + ", ".join(f"{k}: {v}" for k, v in sorted(sayilar.items(), key=lambda x: -x[1])) + ")"


def main():
    bugun = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    print(f"Günlük güncelleme: {bugun}")
    supabase = supabase_uyandir()
    eklenen = yeni_oyunlari_topla(bugun)

    try:
        kapak = kapak_duzelt.calistir(bugun, S.indir)
        kapak_satiri = f"- Kapak düzeltme: {kapak['yeni']} yeni düzeltildi ({kapak['sorulan']} oyun soruldu), hâlâ kapaksız: {kapak['eksik']}"
    except Exception as e:  # noqa: BLE001 - kapaklar oyun listesini durdurmamalı
        kapak_satiri = f"- Kapak düzeltme: yapılamadı ({e})"

    try:
        # Yayında kapakUrl'si olmayan oyunlar IGDB'de aranır, bulunanlar data/kapak_duzeltme.json "elle"ye yazılır
        # (anahtarlar GitHub Secrets'tan; sır hiçbir dosyaya ya da loga yazılmaz)
        igdb_satiri = igdb_kapak.rapor_satiri(igdb_kapak.gunluk_calistir())
    except Exception as e:  # noqa: BLE001 - IGDB oyun listesini durdurmamalı; hata metni yerine yalnız türü
        igdb_satiri = f"- IGDB kapak: yapılamadı ({type(e).__name__})"

    try:
        # Popüler oyunlar önce: bir önceki listenin sırasıyla, ardından bugün eklenen oyunlar
        onceki = sorted(oku(os.path.join(YAYIN, "oyunlar.json"), []), key=lambda o: o.get("sira", 0))
        idler = [o["id"] for o in onceki] + [g["appid"] for g in oku(GUNLUK, [])]
        # Son 30 günde çıkanlar her gün yeniden sorulur (uygulamadaki "Yeni çıkanlar" inceleme eşiği)
        st = steam_ek.guncelle(list(dict.fromkeys(idler)), bugun, lambda u: S.indir(u, deneme=2),
                               taze=steam_ek.yeni_cikanlar(onceki, bugun))
        steam_satiri = (f"- Steam inceleme / mod bilgisi: {st['yeni']} oyun güncellendi, {st['hata']} hata, "
                        f"sırada bekleyen: {st['bekleyen']}")
    except Exception as e:  # noqa: BLE001 - Steam bilgisi oyun listesini durdurmamalı
        steam_satiri = f"- Steam inceleme / mod bilgisi: alınamadı ({e})"

    try:
        # Popüler oyunlar önce: bir önceki listenin sırası, ardından bugün eklenenler
        onceki = sorted(oku(os.path.join(YAYIN, "oyunlar.json"), []), key=lambda o: o.get("sira", 0))
        idler = [o["id"] for o in onceki] + [g["appid"] for g in oku(GUNLUK, [])]
        dk = steam_dikey.guncelle(idler, bugun, lambda u: S.indir(u, deneme=2))
        dikey_satiri = (f"- Dikey kapak: {dk['yeni']} oyun soruldu, varsayılandan farklı adresi olan: {dk['farkli']}, "
                        f"Steam'de dikey kapağı olmayan: {dk.get('yok', 0)} (IGDB yedeği bulunan: {dk.get('igdb', 0)}), "
                        f"sırada bekleyen: {dk['bekleyen']}" + (f", {dk['hata']} hata" if dk["hata"] else ""))
    except Exception as e:  # noqa: BLE001 - dikey kapak oyun listesini durdurmamalı
        dikey_satiri = f"- Dikey kapak: alınamadı ({e})"

    try:
        # Yeni oyunlar önce (bugün eklenenler), ardından bir önceki listenin popülerlik sırası
        onceki = sorted(oku(os.path.join(YAYIN, "oyunlar.json"), []), key=lambda o: o.get("sira", 0))
        yeniler = sorted(oku(GUNLUK, []), key=lambda g: str(g.get("eklenme") or ""), reverse=True)
        idler = [g["appid"] for g in yeniler] + [o["id"] for o in onceki]
        et = steam_etiket.guncelle(idler, bugun)
        etiket_satiri = (f"- Steam etiketleri: {et['yeni']} oyun güncellendi, kalan {et['bekleyen']}"
                         + (f" ({et['hata']} hata, yarın yeniden)" if et["hata"] else ""))
    except Exception as e:  # noqa: BLE001 - etiketler oyun listesini durdurmamalı
        etiket_satiri = f"- Steam etiketleri: alınamadı ({e})"

    try:
        onceki_oyunlar = sorted(oku(os.path.join(YAYIN, "oyunlar.json"), []), key=lambda o: o.get("sira", 0))
        bilinen_idler = {o["id"] for o in onceki_oyunlar}
        for g in oku(GUNLUK, []):
            if g.get("appid") not in bilinen_idler:
                onceki_oyunlar.append({"id": g["appid"], "ad": g["ad"]})
        pw = pcgw.guncelle(onceki_oyunlar, bugun)
        pcgw_satiri = (f"- PCGamingWiki: {pw['yeni']} oyun güncellendi ({pw['bulunan']} sayfa eşleşti), "
                       f"{pw['hata']} hata, sırada bekleyen: {pw['bekleyen']}")
    except Exception as e:  # noqa: BLE001 - PCGW bilgisi oyun listesini durdurmamalı
        pcgw_satiri = f"- PCGamingWiki: alınamadı ({e})"

    try:
        # Listedeki oyunların yetişkin içerik durumu: her gün bir bölümü. Kendiliğinden silinmez, raporda uyarılır
        yk = yetiskin.listeyi_kontrol_et(oku(os.path.join(YAYIN, "oyunlar.json"), []), bugun,
                                         lambda u: S.indir(u, deneme=2), os.path.join(DATA, "yetiskin_kontrol.json"))
        yetiskin_satiri = (f"- Yetişkin içerik kontrolü: listeden {yk['sorulan']} oyuna bakıldı"
                           + (f", {yk['hata']} yanıtsız (sonra yeniden)" if yk["hata"] else ""))
    except Exception as e:  # noqa: BLE001 - kontrol oyun listesini durdurmamalı
        yetiskin_satiri = f"- Yetişkin içerik kontrolü: yapılamadı ({e})"

    oyun_listesini_yaz()
    celiski_satiri = celiski_satirlari()      # kalibrasyondan önce: çelişen test bugünkü katsayılara girmez
    try:
        kal = topluluk_kalibrasyon.calistir(
            lambda: _supabase_cagir("kalibrasyon_ozeti", {"p_en_az": topluluk_kalibrasyon.EN_AZ_CIHAZ}), YAYIN)
        kal_satiri = (f"- Topluluk kalibrasyonu: {kal['oyun']} oyunun katsayısı kullanıcı bildirimlerinden "
                      f"({kal['grup']} grup, {kal.get('youtube', 0)} YouTube ölçümü, {kal.get('harita', 0)} harita; "
                     f"işlemci sınırlı, k'ya girmeyen: {kal.get('cpu_sinirli', 0)}; "
                      f"işlemci tavanı ölçümle düzeltilen (kc): {kal.get('tavan', 0)} oyun; "
                      f"FPS kilidine dayanmış, k'ya girmeyen: {kal.get('kilit_sinirli', 0)})"
                      + (f" — {kal['durum']}" if kal["durum"] != "tamam" else "")
                      if kal["oyun"] is not None else f"- Topluluk kalibrasyonu: {kal['durum']}")
        kal_satiri += cpu_uyari_satiri(kal.get("cpu_taninmayan") or [])
        kal_satiri += karma_satiri(kal)
        kal_satiri += kanal_degisim_satiri(kal)
    except Exception as e:  # noqa: BLE001 - kalibrasyon oyun listesini durdurmamalı
        kal_satiri = f"- Topluluk kalibrasyonu: yapılamadı ({e})"
    try:
        # Laptop YouTube kanallarının topluluk doğrulaması (oyun + laptop kart + ayar, 1080p, en az 2 cihaz;
        # kart başına TGP aralığı: 3050 60–90 W, 5050 70–100 W, watt'ı boş bildirim dahil)
        lap = topluluk_kalibrasyon.laptop_dogrulamasi_kaydet(topluluk_kalibrasyon.laptop_toplulugu(
            lambda govde: _supabase_cagir("laptop_dogrulama_ozeti", govde)))
        lap_satiri = ("- Laptop kanal doğrulaması: Supabase'e ulaşılamadı, önceki sonuç korundu" if lap is None else
                      "- Laptop kanal doğrulaması: " + (", ".join(
                          f"{v.get('ad', a)}: {(v.get('topluluk') or {}).get('cakisma', 0)}/"
                          f"{topluluk_kalibrasyon.KANAL_EN_AZ_CAKISMA} çakışma (topluluk), {v['durum']}"
                          for a, v in lap.items()) or "laptop kanalı yok"))
    except Exception as e:  # noqa: BLE001 - doğrulama oyun listesini durdurmamalı
        lap_satiri = f"- Laptop kanal doğrulaması: yapılamadı ({e})"
    try:   # "Güven: Yüksek" ölçütleri yeni katsayılarla (oyun başına geri test hatası + video sayısı)
        olcutler = geri_test.olcutleri_yaz()
        kal_satiri += f"\n- Güven ölçütleri: {len(olcutler)} oyunun geri test hatası güncellendi"
    except Exception as e:  # noqa: BLE001 - ölçütler oyun listesini durdurmamalı; eski dosya kalır
        kal_satiri += f"\n- Güven ölçütleri: yapılamadı ({e})"
    rapor = oyun_listesini_yaz(kalibrasyon_sonra=True)
    taninmayan_yeni = [x["ad"] for x in rapor["parcalar"] if x["durum"] == "taninmadi" and x["yeni"]]

    try:
        surum_sonucu = surum_duyurusu.surum_duyurusu_ekle(bugun)
        surum_satiri = surum_duyurusu.rapor_satiri(surum_sonucu)
        gorsel_uyarisi = surum_haberi.rapor_satiri(surum_sonucu["surum"])
        surum_satiri += "\n" + gorsel_uyarisi if gorsel_uyarisi else ""
    except Exception as e:  # noqa: BLE001 - sürüm duyurusu haberleri durdurmamalı
        surum_satiri = f"- Sürüm duyurusu: yapılamadı ({e})"

    try:
        haber = haberler.uret(YAYIN)
        haber_satiri = (f"- Haberler: {haber['toplam']} haber (bugün bulunan oyun duyurusu: {haber['oyun']}; "
                        f"elenen rutin duyuru: {haber.get('elenen', 0)}"
                        + (" (" + ", ".join(f"{k}: {v}" for k, v in sorted((haber.get('elenen_kural') or {}).items()))
                           + ")" if haber.get('elenen_kural') else "") + "; "
                        f"sürücü: {haber['surucu'] or 'ulaşılamadı'}; yeni çevrilen metin: {haber['cevrilen']}; "
                        f"çevrilemeyen haber: {haber['ingilizce']}; başlığı eksik dil: {haber['eksik']}; "
                        f"tam metinli: {haber.get('detay', 0)}, silinen dosya {haber.get('detay_silinen', 0)}; "
                        "DeepL aylık kullanım: " + (f"%{haber['deepl_kullanim'] * 100:.0f}"
                                                    if haber.get("deepl_kullanim") is not None else "bilinmiyor") + ")"
                        f"\n- Tam metin çevirisi: {haber.get('tam_metin_cevrilen', 0)} haber (Gemini), "
                        f"atlanan: {haber.get('tam_metin_atlanan', 0)} (bugün {haber.get('tam_metin_istek', 0)}/"
                        f"{haberler.TAM_METIN_GUNLUK} istek; 503 tekrarı: {haber.get('tam_metin_tekrar', 0)}, "
                        f"hata (ertesi güne): {haber.get('tam_metin_hata', 0)}{_turler(haber.get('tam_metin_hata_turu'))}, "
                        f"yapısı tutmayan dil: {haber.get('tam_metin_uyusmaz', 0)}{_turler(haber.get('tam_metin_uyusmaz_neden'))}"
                        + (f", önceki günden yeniden denenen haber: {haber['tam_metin_yeniden']}"
                           if haber.get('tam_metin_yeniden') else "")
                        + (f", süre sınırı: {haber['tam_metin_sure_ertesi']} haber ertesi güne"
                           if haber.get('tam_metin_sure_ertesi') else "")
                        + (", 429: bugün durdu" if haber.get('tam_metin_kota') else "")
                        + f"; çevirisi olan: {haber.get('tam_metin_dilli', 0)})")
    except Exception as e:  # noqa: BLE001 - haberler hiçbir zaman oyun listesini durdurmamalı
        haber_satiri = f"- Haberler: üretilemedi ({e})"

    surum = oku(os.path.join(YAYIN, "surum.json"), {})
    yt_olc = oku(os.path.join(DATA, "olcekleme", "youtube.json"), {})
    adlar = {o["id"]: o["ad"] for o in oku(os.path.join(YAYIN, "oyunlar.json"), [])}
    yt_olc_satiri = (f"- YouTube bölümlerinden eklenen ölçekleme desteği (elle verisi olmayanlar): {len(yt_olc)} oyun"
                     + (" (" + ", ".join(f"{adlar.get(int(a), a)}: {'/'.join(v)}" for a, v in list(yt_olc.items())[:20])
                        + ")" if yt_olc else ""))
    ozet = [
        f"## Günlük güncelleme ({bugun})",
        f"- Supabase: {'yanıt verdi' if supabase else 'ulaşılamadı ya da atlandı'}",
        f"- Yeni eklenen oyun: {len(eklenen)}" + (f" ({', '.join(eklenen[:20])})" if eklenen else ""),
        *yetiskin_satirlari(bugun),
        yetiskin_satiri,
        f"- Listedeki oyun: {surum.get('sayi')}, parça: {surum.get('parcaSayi')}, sürüm: {surum.get('surum')}",
        f"- Yeni oyunlarda tanınmayan parça: {len(taninmayan_yeni)}"
        + (f" ({', '.join(taninmayan_yeni[:20])})" if taninmayan_yeni else ""),
        f"- Yeni oyunlarda okunamayan gereksinim satırı: {len(rapor['okunamayan'])}",
        f"- Oyun istekleri (son 30 gün): {ISTEK_RAPORU['istek']} + YouTube'dan otomatik: {ISTEK_RAPORU['youtube']}, Steam'de eşleşen: {ISTEK_RAPORU['eslesen']}, "
        f"listede zaten olan: {ISTEK_RAPORU['zaten_var']}",
        kapak_satiri,
        igdb_satiri,
        kal_satiri,
        guven_uyari_satiri(GUVEN_TUTARSIZ),
        *celiski_satiri,
        gizlenen_kanit_satiri(GIZLENEN_KANIT),
        lap_satiri,
        *kapsam_satirlari(),
        yt_olc_satiri,
        steam_satiri,
        etiket_satiri,
        dikey_satiri,
        pcgw_satiri,
        surum_satiri,
        haber_satiri,
    ]
    print("\n".join(ozet))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("\n".join(ozet) + "\n")


if __name__ == "__main__":
    main()
