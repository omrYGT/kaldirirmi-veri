"""
Kaldırır Mı? - Küçük yazı okuma denemesi (MEDIA_RESOLUTION_HIGH)
----------------------------------------------------------------
Soru: Gemini'ye videoyu yüksek çözünürlükte (kare başına 70 yerine 280 token) göndermek FPS sayacını daha doğru okutuyor mu?
Yalnız elle başlatılır: GitHub > Actions > "Okuma denemesi" > Run workflow. Hiçbir ayarı değiştirmez, yalnız önerir.

1. Sabit liste (data/youtube/okuma_deneme.json): örneklem kontrolü yapılmış kayıtlardan iki modelin %15'ten çok ayrıldığı
   bölümlerin hepsi ("ayrilan") ve %5 içinde anlaştığı 12 bölüm ("anlasan").
2. Her bölüm okuyucu modelle (Lite) iki kez okunur: bugünkü ayarla ve HIGH ile. İstem, kesit, sıcaklık, kare hızı ve AVG
   kuralı günlük işle aynıdır (youtube_fps.py'nin kendi işlevleri). Ayrılanlar kontrol modeliyle de HIGH okunur.
3. İstekler ve video süresi günlük işin sayaçlarına (butce.json) yazılır. Günlük sınır ya da kontrol modellerinin günlük
   işten artan hakkı bitince durur; sonraki çalıştırma okunmamış bölümlerden devam eder.
4. Sonuç data/youtube/okuma_deneme_sonuc.json'a ve işin özetine yazılır; olcumler.json'a, kalibrasyona ve hesaplara girmez.
"""
import contextlib
import datetime
import hashlib
import os
import statistics
import sys
import time
import urllib.error

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import youtube_fps as Y  # noqa: E402

LISTE = os.path.join(Y.KLASOR, "okuma_deneme.json")
SONUC = os.path.join(Y.KLASOR, "okuma_deneme_sonuc.json")
ANLASAN_SAYISI = 12
ANLASMA = 0.05                  # iki model bu kadar yakınsa anlaşmış sayılır
SURE_SINIRI = 100 * 60          # bir çalıştırma en fazla (sn)
EN_FAZLA_ARDISIK_HATA = 3
LITE = ("lite_varsayilan", "lite_yuksek")
KONTROL = "kontrol_yuksek"


def anahtar(b):
    return f"{b['video']}:{b['bas']}"


def liste_sec(olcumler):
    """Dönüş: (liste, referans). Seçim kayıt sırasına bağlı değildir (kimliğin özetiyle sıralanır)."""
    uygun = [k for k in olcumler if k.get("ornek") in ("tuttu", "tutmadi") and k.get("ornek_fps") and k.get("tur") != "cpu"
             and k.get("model") == Y.OKUYUCU_MODEL and k.get("kanal") not in Y.KANAL_ISTEM and not Y.yanlis_oyun_mu(k)
             and "birden fazla kart" not in (k.get("not") or "")]
    uygun.sort(key=lambda k: hashlib.sha1(anahtar(k).encode("utf-8")).hexdigest())
    fark = lambda k: abs(k["fps"] - k["ornek_fps"]) / k["ornek_fps"]
    secilen = {"ayrilan": [k for k in uygun if fark(k) > Y.ORNEK_FARK], "anlasan": []}
    for k in uygun:
        if len(secilen["anlasan"]) < ANLASAN_SAYISI and fark(k) <= ANLASMA and not any(
                k[a] == x[a] for x in secilen["anlasan"] for a in ("video", "oyun_id", "gpu")):
            secilen["anlasan"].append(k)
    liste = {g: [{a: k[a] for a in ("video", "bas", "oyun_id", "gpu", "ayar")} for k in ks] for g, ks in secilen.items()}
    referans = {anahtar(k): {"lite": k["fps"], "kontrol": k["ornek_fps"], "kontrol_modeli": k["ornek_model"]}
                for ks in secilen.values() for k in ks}
    return liste, referans


# ------------------------------------------------------------------ okuma
@contextlib.contextmanager
def medya(deger):
    """Okuma süresince MEDYA_COZUNURLUK; sonra eski değeri."""
    eski, Y.MEDYA_COZUNURLUK = Y.MEDYA_COZUNURLUK, deger
    try:
        yield
    finally:
        Y.MEDYA_COZUNURLUK = eski


def kesitleri_bul(yt, bolumler, kesitler):
    """Kesiti bilinmeyen bölümlerin aralığını günlük işle aynı kuralla (Y.kesit) videonun bölüm listesinden bulur. Yalnız
    aralık saklanır. Silinmiş videoda None (okunmaz); bölüm listesinde yoksa ilk EN_KISA_BOLUM saniyesi alınır."""
    eksik = [b for b in bolumler if anahtar(b) not in kesitler]
    ids = sorted({b["video"] for b in eksik})
    for i in range(0, len(ids), 50):
        for v in yt.detaylar(ids[i:i + 50]):
            sure = Y.sure_saniye(v["contentDetails"]["duration"])
            zamanlar = [t for t, _ in Y.bolum_satirlari(v["snippet"].get("description"))] + [sure]
            for b in [b for b in eksik if b["video"] == v["id"]]:
                if b["bas"] in zamanlar[:-1]:
                    kesit = Y.kesit({"bas": b["bas"], "son": min(t for t in zamanlar if t > b["bas"])})
                else:
                    kesit = (b["bas"] + 5, b["bas"] + Y.EN_KISA_BOLUM)
                kesitler[anahtar(b)] = list(kesit)
    for b in eksik:
        kesitler.setdefault(anahtar(b), None)


def oku(gem, b, kesit, tur, kontrol_modeli):
    """Bölümü bir kez okur; dönüş: saklanacak sonuç. Bozuk cevapta fps None ve "hata"."""
    lite = tur in LITE
    anlar = Y.LITE_AN_SAYISI if lite else 5         # günlük işteki gibi: Lite 7 an ve kırpma, kontrol modeli 5 an
    secenek = {"anlar": anlar} if lite else {"modeller": sorted(gem.kontrolcular, key=lambda m: m != kontrol_modeli)}
    once, basla = gem.istek, time.monotonic()
    s, okumalar, gem.son_kullanim = {}, [], {}
    with medya(None if tur == "lite_varsayilan" else Y.MEDYA_YUKSEK):
        try:
            cevap = gem.oku(b["video"], [{"kesit": kesit}], **secenek)
            if Y.numaralar_tamam(cevap, 1):
                okumalar = [o for o in cevap["bolumler"][0].get("okumalar") or [] if isinstance(o, dict)]
            else:
                s["hata"] = "bölüm numarası yanlış"
        except Y.GeciciHata:
            raise
        except Y.GeminiHatasi as e:
            s["hata"] = str(e)[:200]
        if Y.MEDYA_COZUNURLUK:
            s["medya"] = "yuksek"
        s.update({"fps": None, "avg": None}, **(Y.degerlendir(okumalar, kirp=lite, oynanis=True) or {}))
    oynanis = Y.oynanis_anlari(okumalar)
    sayi = lambda alan: sum(isinstance(o.get(alan), (int, float)) and 1 <= o[alan] <= 1000 for o in oynanis)
    s.update(model=gem.son_model, an=len(oynanis) + max(0, anlar - len(okumalar)), an_okunan=sayi("fps"), an_avg=sayi("avg"),
             token=gem.son_kullanim.get("promptTokenCount"), saniye=kesit[1] - kesit[0],
             tarih=datetime.date.today().isoformat())
    if gem.istek - once == 1:                       # yeniden denemelerin beklemesi yanıt süresi sayılmaz
        s["yanit_sn"] = round(max(0, time.monotonic() - basla - Y.ISTEK_ARASI), 1)
    return s


def eksikler(liste, sonuc):
    """Okunacaklar sırayla: önce bütün bölümler Lite ile (varsayılan, HIGH), sonra ayrılanlar kontrol modeliyle."""
    isler = [(b, t) for b in liste["ayrilan"] + liste["anlasan"] for t in LITE] + [(b, KONTROL) for b in liste["ayrilan"]]
    return [(b, t) for b, t in isler if sonuc["kesitler"].get(anahtar(b), True) and t not in sonuc["okumalar"].get(anahtar(b), {})]


def calistir():
    basla = time.monotonic()
    yt_anahtar, gem_anahtar = os.environ.get("YT_API_KEY"), os.environ.get("GEMINI_API_KEY")
    if not yt_anahtar or not gem_anahtar:
        sys.exit("YT_API_KEY ve GEMINI_API_KEY gerekli (GitHub Secrets).")
    liste, sonuc = Y._oku(LISTE, None), Y._oku(SONUC, None)
    if not liste or not sonuc:
        sys.exit("Deneme listesi ya da sonuç dosyası okunamadı.")
    gun = Y.kota_gunu()
    butce, notlar, ardisik = Y.butce_ac(Y._oku(Y.BUTCE, {}), gun), [], 0
    gem = Y.Gemini(gem_anahtar, istek_hakki=Y.GUNLUK_ISTEK - butce["istek"], zincir=[Y.OKUYUCU_MODEL],
                   kontrolcular=Y.KONTROL_MODELLERI,
                   model_hakki={m: max(0, n - butce["model_istek"].get(m, 0)) for m, n in Y.MODEL_GUNLUK.items()},
                   gunluk_sayac=butce["model_istek"], dolu_kaydi=butce["model_dolu"], kaydet=lambda: Y._yaz(Y.BUTCE, butce))
    isler = eksikler(liste, sonuc)
    if isler and not Y.kota_dolu_mu(butce, gun):
        yt = Y.YouTube(yt_anahtar)
        try:
            kesitleri_bul(yt, [b for b, _ in isler], sonuc["kesitler"])
        finally:
            butce["yt_birim"] += yt.birim
            Y._yaz(Y.BUTCE, butce)
        Y._yaz(SONUC, sonuc)
    notlar += [f"{a}: video açılamadı, okunmadı." for a, k in sonuc["kesitler"].items() if not k]
    isler = eksikler(liste, sonuc)
    for b, tur in isler:
        a, kesit = anahtar(b), sonuc["kesitler"].get(anahtar(b))
        if Y.kota_dolu_mu(butce, gun):
            notlar.append("Bugünün Gemini sınırı doldu.")
            break
        if butce["saniye"] + butce.get("kontrol_yeniden_saniye", 0) + kesit[1] - kesit[0] > Y.GUNLUK_VIDEO_SANIYE:
            notlar.append("7 saatlik günlük video sınırı doldu.")
            break
        if tur == KONTROL and Y.kontrol_modeli_kalani(gem, butce) <= 0:
            notlar.append("Bugün kontrol modellerinin boş hakkı kalmadı (kalanı günlük işin payı).")
            break
        if time.monotonic() - basla > SURE_SINIRI:
            notlar.append("Çalıştırmanın süre sınırı doldu.")
            break
        once, basarili = gem.istek, gem.basarili
        try:
            sonuc["okumalar"].setdefault(a, {})[tur] = oku(gem, b, kesit, tur, sonuc["referans"][a]["kontrol_modeli"])
            ardisik = 0
        except Y.LimitDoldu as e:
            notlar.append(f"Gemini sınırı doldu: {e}")
            break
        except (Y.GeciciHata, urllib.error.URLError) as e:
            notlar.append(f"{a} ({tur}) okunamadı, sonraki çalıştırmada yeniden denenecek: {e}")
            ardisik += 1
            if ardisik >= EN_FAZLA_ARDISIK_HATA:
                notlar.append("Arka arkaya hata: çalıştırma durdu.")
                break
        finally:
            butce["istek"] += gem.istek - once
            butce["saniye"] += (kesit[1] - kesit[0]) * (gem.basarili > basarili)
            Y._yaz(Y.BUTCE, butce)
            Y._yaz(SONUC, sonuc)
    kalan = len(eksikler(liste, sonuc))
    notlar.append(f"Bu çalıştırmada {gem.istek} istek. " + (
        f"Kalan okuma: {kalan}. Aynı işi yarın yeniden başlat; kaldığı yerden devam eder." if kalan else "Bütün okumalar bitti."))
    Y.ozet_yaz(ozet(liste, sonuc) + "\n## Notlar\n" + "\n".join(f"- {n}" for n in dict.fromkeys(notlar)))


# ------------------------------------------------------------------ özet ve öneri
def _fark(x, y):
    return abs(x - y) / y


def _farklar(bolumler, sonuc, referans):
    """[(varsayılanın farkı, HIGH'ın farkı)]: yalnız iki okuması da olan bölümler. referans(anahtar) -> FPS ya da None."""
    cikti = []
    for b in bolumler:
        o, r = sonuc["okumalar"].get(anahtar(b), {}), referans(anahtar(b))
        x, y = ((o.get(t) or {}).get("fps") for t in LITE)
        if x and y and r:
            cikti.append((_fark(x, r), _fark(y, r)))
    return cikti


def olcutler(liste, sonuc):
    """Dönüş: (anlaşan farkları, ayrılan farkları); bkz. _farklar. Ayrılanlarda ikisi de aynı kontrol okumasına (HIGH) göre."""
    return (_farklar(liste["anlasan"], sonuc, lambda a: sonuc["referans"][a]["kontrol"]),
            _farklar(liste["ayrilan"], sonuc, lambda a: (sonuc["okumalar"].get(a, {}).get(KONTROL) or {}).get("fps")))


def _ortanca(farklar, i):
    return round(statistics.median(f[i] for f in farklar), 3) if farklar else None


def karar(liste, sonuc):
    """Karar kuralı: anlaşanlarda sapma artmadıysa VE ayrılanlarda fark azaldıysa HIGH önerilir. Dönüş: (True | False | None,
    cümle); None: okumalar bitmedi. Yalnız öneridir, ayarı kimse kendiliğinden değiştirmez."""
    eksik = len(eksikler(liste, sonuc))
    anlasan, ayrilan = olcutler(liste, sonuc)
    if eksik or not anlasan or not ayrilan:
        return None, f"Karar için erken: {eksik} okuma eksik."
    artmadi, azaldi = _ortanca(anlasan, 1) <= _ortanca(anlasan, 0), _ortanca(ayrilan, 1) < _ortanca(ayrilan, 0)
    neden = (f"anlaşanlarda sapma {'artmadı' if artmadi else 'arttı'}, "
             f"ayrılanlarda fark {'azaldı' if azaldi else 'azalmadı'}")
    if artmadi and azaldi:
        return True, f"Öneri: HIGH açılsın ({neden})."
    return False, f"Öneri: bugünkü gibi kalsın ({neden})."


def _yuzde(x):
    return "—" if x is None else f"%{x * 100:.1f}".replace(".", ",")


def _fps(s):
    return "okunmadı" if s is None else "okunamadı" if not s.get("fps") else f"{s['fps']:g}"


def ozet(liste, sonuc):
    """İşin özet sayfası (Markdown)."""
    hepsi = liste["ayrilan"] + liste["anlasan"]
    adlar = {o["id"]: o.get("ad") for o in Y._oku(os.path.join(Y.KOK, "yayin", "oyunlar.json"), []) if "id" in o}
    okumalar = {t: [s for s in (sonuc["okumalar"].get(anahtar(b), {}).get(t) for b in hepsi) if s] for t in (*LITE, KONTROL)}
    anlasan, ayrilan = olcutler(liste, sonuc)
    toplam = lambda t, alan: sum(s.get(alan) or 0 for s in okumalar[t])

    def satir(ad, f):
        return f"| {ad} | " + " | ".join(f(t) for t in okumalar) + " |"

    def ortalama(t, alan):
        d = [s[alan] for s in okumalar[t] if s.get(alan) is not None]
        return f"{statistics.mean(d):.0f}" if d else "—"

    eski = [_fark(r["lite"], r["kontrol"]) for r in (sonuc["referans"][anahtar(b)] for b in liste["ayrilan"])]
    r = ["# Okuma denemesi: varsayılan çözünürlük / HIGH", "", f"**{karar(liste, sonuc)[1]}**", "",
         "| | Varsayılan | HIGH |", "| --- | --- | --- |",
         f"| Anlaşan {len(anlasan)}: Lite'ın referanstan ortanca sapması | {_yuzde(_ortanca(anlasan, 0))} | {_yuzde(_ortanca(anlasan, 1))} |",
         f"| Ayrılan {len(ayrilan)}: Lite'ın kontrol modelinden (HIGH) ortanca farkı | {_yuzde(_ortanca(ayrilan, 0))} | {_yuzde(_ortanca(ayrilan, 1))} |",
         "", "Sayılar iki okuması da olan bölümlerdir. Ayrılan bölümlerde kayıttaki eski fark: "
         f"{_yuzde(round(statistics.median(eski), 3) if eski else None)} (eski istem ve kesitle okunmuştu; karara girmez).", "",
         "| | Lite varsayılan | Lite HIGH | Kontrol HIGH |", "| --- | --- | --- | --- |",
         satir("Okunan bölüm", lambda t: f"{sum(bool(s.get('fps')) for s in okumalar[t])}/{len(okumalar[t])}"),
         satir("Okunamayan an", lambda t: f"{toplam(t, 'an') - toplam(t, 'an_okunan')}/{toplam(t, 'an')} ("
               + _yuzde(1 - toplam(t, 'an_okunan') / toplam(t, 'an') if toplam(t, 'an') else None) + ")"),
         satir("AVG okunan an / bölüm", lambda t: f"{toplam(t, 'an_avg')} / {sum(bool(s.get('avg')) for s in okumalar[t])}"),
         satir("Bölüm başına giriş tokeni", lambda t: ortalama(t, "token")),
         satir("Toplam giriş tokeni", lambda t: str(toplam(t, "token"))),
         satir("Video süresi (dk)", lambda t: f"{toplam(t, 'saniye') / 60:.0f}"),
         satir("Ortalama yanıt süresi (sn)", lambda t: ortalama(t, "yanit_sn"))]

    def degisim(b):
        x, y = (_f.get("fps") for _f in (sonuc["okumalar"][anahtar(b)][t] for t in LITE))
        return _fark(y, x) if x and y else float("inf") if x or y else 0

    def bolum(b):
        o, kesit = sonuc["okumalar"].get(anahtar(b), {}), sonuc["kesitler"].get(anahtar(b)) or [b["bas"], b["bas"]]
        aralik = "–".join(f"{t // 60}:{t % 60:02d}" for t in kesit)
        return (f"| {adlar.get(b['oyun_id']) or b['oyun_id']} | {b['gpu']} | {b['ayar']} "
                f"| [{aralik}](https://youtu.be/{b['video']}?t={kesit[0]}) | "
                + " | ".join(_fps(o.get(t)) for t in (*LITE, KONTROL)) + f" | {sonuc['referans'][anahtar(b)]['kontrol']:g} |")

    baslik = ["", "| Oyun | Kart | Ayar | Video | Lite varsayılan | Lite HIGH | Kontrol HIGH | Eski kontrol |",
              "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    ikisi = [b for b in hepsi if all(t in sonuc["okumalar"].get(anahtar(b), {}) for t in LITE)]
    r += ["", "## En çok değişen 5 bölüm (elle bak)"] + baslik + [bolum(b) for b in sorted(ikisi, key=degisim, reverse=True)[:5]]
    for ad, grup in (("Ayrılan", "ayrilan"), ("Anlaşan", "anlasan")):
        r += ["", f"## {ad} bölümlerin hepsi"] + baslik + [bolum(b) for b in liste[grup]]
    return "\n".join(r) + "\n"


if __name__ == "__main__":
    if sys.argv[1:] == ["--liste"]:         # bir kez çalıştırıldı; liste sabittir
        if os.path.exists(LISTE) or os.path.exists(SONUC):
            sys.exit("Liste zaten var; değiştirilmez.")
        liste_, referans_ = liste_sec(Y._oku(Y.OLCUMLER, []))
        Y._yaz(LISTE, liste_)
        Y._yaz(SONUC, {"referans": referans_, "kesitler": {}, "okumalar": {}})
    else:
        calistir()
