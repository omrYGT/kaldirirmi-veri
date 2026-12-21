"""
motor/haberler.py: elle yazılan duyurular, haber sınırı ve data/duyurular.json'un kendisi.
Ağa çıkmaz. Kullanım:  python motor/test_haberler.py
"""
import datetime
import json
import os
import re
import sys
import tempfile
import time
import unittest
import urllib.parse
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import haberler as H  # noqa: E402

GUN = 86400
BASLANGIC = int(datetime.datetime(2026, 12, 4, tzinfo=datetime.timezone.utc).timestamp())
# 0.7.0 ve sonrası uygulamaların okuduğu alanlar; duyuru bunların dışında alan taşımamalı
DUYURU_ALANLARI = {"id", "tur", "baslik", "ozet", "url", "tarih", "kaynak", "dil", "orijinal", "diller"}


def _dosya(duyurular):
    f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
    json.dump({"duyurular": duyurular}, f, ensure_ascii=False)
    f.close()
    return f.name


class SuresizDuyuru(unittest.TestCase):
    """Kaldırır Mı? duyurularında süre sınırı yok: "Kaldırır Mı?" sekmesi sürüm geçmişi gibi çalışır."""

    def setUp(self):
        self.yol = _dosya([
            {"id": "yeni", "tarih": "2026-12-04", "baslik": "Yeni", "ozet": "o"},
            {"id": "eski", "tarih": "2024-01-01", "baslik": "Eski", "ozet": "o"},
        ])
        self.addCleanup(os.remove, self.yol)

    def test_yillar_sonra_da_kalir(self):
        simdi = BASLANGIC + 800 * GUN
        kalan = H.birlestir([], H.elle_duyurular(self.yol), simdi)
        self.assertEqual([h["id"] for h in kalan], ["duyuru-yeni", "duyuru-eski"])

    def test_dosyadan_silinen_duyuru_kalkar(self):
        yayinda = H.elle_duyurular(self.yol)
        kalan = H.birlestir(yayinda, [d for d in yayinda if d["id"] != "duyuru-eski"], BASLANGIC)
        self.assertEqual([h["id"] for h in kalan], ["duyuru-yeni"])

    def test_yalniz_bilinen_alanlar_yayina_yazilir(self):
        for d in H.elle_duyurular(self.yol):
            self.assertLessEqual(set(d), DUYURU_ALANLARI)


def _oyun_haberi(i, oyun, tarih):
    return {"id": f"steam-{i}", "tur": "oyun", "baslik": "t", "ozet": "", "tarih": tarih, "oyunId": oyun,
            "kaynak": f"Oyun {oyun}", "orijinal": "en", "dil": "en"}


def _surucu(surum, tarih):
    return {"id": f"nvidia-{surum}", "tur": "surucu", "baslik": "s", "ozet": "", "tarih": tarih, "kaynak": "NVIDIA"}


class HaberSiniri(unittest.TestCase):
    """2026-12-17..21: 120 haberin hepsi oyun haberiydi; sürücü ve duyurular listeden düşmüştü."""

    def setUp(self):
        self.simdi = BASLANGIC + 60 * GUN
        self.oyunlar = [_oyun_haberi(i, i, self.simdi - i) for i in range(200)]       # hepsi bugünden, 200 ayrı oyun
        self.surucu = _surucu("1", self.simdi - 44 * GUN)
        self.duyurular = H.elle_duyurular()

    def test_surucu_ve_butun_duyurular_kalir_kalani_en_yeni_oyun_haberleri(self):
        kalan = H.birlestir([self.surucu], self.oyunlar + self.duyurular, self.simdi)
        idler = {h["id"] for h in kalan}
        self.assertEqual(len(kalan), H.EN_FAZLA_HABER)
        self.assertIn("nvidia-1", idler)
        self.assertGreaterEqual(len(self.duyurular), 4)
        self.assertLessEqual({d["id"] for d in self.duyurular}, idler)
        oyun = [h["id"] for h in kalan if h["tur"] == "oyun"]
        self.assertEqual(oyun, [f"steam-{i}" for i in range(H.EN_FAZLA_HABER - 1 - len(self.duyurular))])
        self.assertEqual([h["tarih"] for h in kalan], sorted((h["tarih"] for h in kalan), reverse=True))

    def test_surucu_45_gun_kalir(self):
        kalan = H.birlestir([self.surucu, _surucu("0", self.simdi - 46 * GUN)], [], self.simdi)
        self.assertEqual([h["id"] for h in kalan], ["nvidia-1"])

    def test_oyun_basina_sinir_birlestirmeden_sonra_da_gecerli(self):
        eski = [_oyun_haberi(i, 236390, self.simdi - i * GUN) for i in range(2, 17)]     # War Thunder: günlerin birikmesi
        yeni = [_oyun_haberi(i, 236390, self.simdi - i * GUN) for i in range(2)] + [_oyun_haberi(99, 730, self.simdi - 9)]
        kalan = H.birlestir(eski, yeni, self.simdi)
        self.assertEqual([h["id"] for h in kalan], ["steam-0", "steam-99", "steam-1"])

    def test_ayrilan_haberler_siniri_asarsa_oyun_haberi_kalmaz_hicbiri_dusmez(self):
        cok = [dict(self.duyurular[0], id=f"duyuru-{i}") for i in range(H.EN_FAZLA_HABER + 5)]
        kalan = H.birlestir([], cok + self.oyunlar, self.simdi)
        self.assertEqual({h["id"] for h in kalan}, {d["id"] for d in cok})


class GercekDuyurular(unittest.TestCase):
    """data/duyurular.json'daki 0.9.0 duyurusu."""

    def setUp(self):
        self.duyuru = {d["id"]: d for d in H.elle_duyurular()}["duyuru-surum-0-9-0"]

    def test_yedi_dil_elle_yazili(self):
        self.assertEqual(set(self.duyuru["diller"]), set(H.DILLER))
        for dil, m in self.duyuru["diller"].items():
            self.assertTrue(m["baslik"] and m["ozet"], dil)
        self.assertEqual(self.duyuru["baslik"], "Kaldırır Mı? 0.9.0 yayında")
        self.assertEqual(self.duyuru["diller"]["en"]["baslik"], "Will It Run? 0.9.0 is out")

    def test_ceviri_gerekmez_ve_metinler_degismez(self):
        once = json.loads(json.dumps(self.duyuru))
        with tempfile.TemporaryDirectory() as d:
            yeni = H.cevir([self.duyuru], anahtar="", onbellek_yolu=os.path.join(d, "o.json"))
        self.assertEqual(yeni, 0)
        self.assertEqual(self.duyuru["diller"], once["diller"])
        self.assertEqual((self.duyuru["baslik"], self.duyuru["dil"]), (once["baslik"], "tr"))
        self.assertNotIn("ceviri", self.duyuru)
        self.assertEqual(H.eksik_dil_sayisi([self.duyuru]), 0)

    def test_hicbir_duyuruda_sure_alani_yok(self):
        with open(H.DUYURULAR, encoding="utf-8") as f:
            self.assertFalse([d["id"] for d in json.load(f)["duyurular"] if "gun" in d])


# biçim artığı: BBCode/HTML etiketi, yer tutucu, HTML kaçışı ("\[beta\]" gibi kaçırılmış düz köşeli parantez metindir)
ARTIK = re.compile(r"\[/?(?:b|i|u|s|p|h[1-6]|url|img|list|olist|\*|table|tr|td|th|video|previewyoutube|quote|hr)"
                   r"\b[^\]]*\]|<[^>]+>|\{STEAM_CLAN_IMAGE\}|&[a-z]+;", re.I)
ORNEK = ("[p][img src=\"{STEAM_CLAN_IMAGE}/4649813/kapak.jpg\"][/img][/p]"
         "[h2]Patch [b]1.2[/b] notes[/h2][p]Hello &amp; welcome, \\[beta\\] players![/p][p][/p]"
         "[list][*][p]Fixed [url=https://x.com]a crash[/url][/p][/*][*]Better [i]FPS[/i][/*][/list]"
         "[table][tr][td]GPU[/td][td]FPS[/td][/tr][/table]"
         "[img]{STEAM_CLAN_IMAGE}/1/ikinci.png[/img]"
         "[previewyoutube=dQw4w9WgXcQ;full][/previewyoutube]"
         "[video mp4=\"{STEAM_CLAN_IMAGE}/1/klip.mp4\" poster=\"x\"][/video]"
         "<p>HTML <b>part</b><br>second line</p><ul><li>one</li></ul><h3>Sub</h3>"
         "<img src=\"https://cdn.example.com/u.jpg\">\nhttps://store.steampowered.com/app/1")
RESIM = "https://clan.akamai.steamstatic.com/images"


class TamMetinBloklari(unittest.TestCase):
    def test_bbcode_ve_html_bloklara_doner_artik_kalmaz(self):
        b = H.bloklara_ayir(ORNEK)
        self.assertEqual(b, [
            {"t": "img", "u": f"{RESIM}/4649813/kapak.jpg"},
            {"t": "h", "x": "Patch 1.2 notes"},
            {"t": "p", "x": "Hello & welcome, [beta] players!"},
            {"t": "li", "x": "Fixed a crash"},
            {"t": "li", "x": "Better FPS"},
            {"t": "p", "x": "GPU · FPS"},
            {"t": "img", "u": f"{RESIM}/1/ikinci.png"},
            {"t": "link", "u": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"},
            {"t": "link", "u": f"{RESIM}/1/klip.mp4"},
            {"t": "p", "x": "HTML part"},
            {"t": "p", "x": "second line"},
            {"t": "li", "x": "one"},
            {"t": "h", "x": "Sub"},
            {"t": "img", "u": "https://cdn.example.com/u.jpg"},
            {"t": "link", "u": "https://store.steampowered.com/app/1"},
        ])
        for x in b:
            self.assertFalse(ARTIK.search(x.get("x", "") + x.get("u", "")), x)

    def test_gorsel_yer_tutucusu_ve_kapak(self):
        self.assertEqual(H.resim_adresi("{STEAM_CLAN_IMAGE}/9/a.jpg"), f"{RESIM}/9/a.jpg")
        self.assertEqual(H.resim_adresi('"//cdn.x/a.png"'), "https://cdn.x/a.png")
        self.assertIsNone(H.resim_adresi("javascript:alert(1)"))
        b = H.bloklara_ayir(ORNEK)
        self.assertEqual(H.kapak_secimi(b), f"{RESIM}/4649813/kapak.jpg", "ilk görsel")
        self.assertEqual(H.kapak_secimi([{"t": "p", "x": "a"}], {"kapakUrl": "https://k/h.jpg"}), "https://k/h.jpg")

    def test_ozet_liste_isareti_artigi_kalmaz(self):
        self.assertEqual(H.temizle("Controls [*] Long press [/*] [*] Double [/*]"), "Controls Long press Double")


def _detay(*uzunluklar, hid="steam-1", tarih=1):
    bloklar = [{"t": "img", "u": "https://i/a.jpg"}] + [{"t": "p", "x": chr(97 + i) * n} for i, n in enumerate(uzunluklar)]
    return {"id": hid, "tur": "oyun", "tarih": tarih, "orijinal": "en", "bloklar": bloklar}


def _haber(hid="steam-1", tarih=1):
    return {"id": hid, "tur": "oyun", "baslik": "Title", "ozet": "Sum", "tarih": tarih, "orijinal": "en", "dil": "en"}


class SahteGemini:
    """Gemini generateContent taklidi: istemdeki metinleri her dile "dil:metin" diye çevirir.
    bozuk: {dil: fonksiyon(metinler) -> metinler} o dilin cevabını bozar. hata: sırayla fırlatılacak istisnalar."""

    def __init__(self, bozuk=None, hata=None):
        self.istekler, self.bozuk, self.hata = [], bozuk or {}, list(hata or [])

    def __call__(self, govde, model=None):
        self.modeller = getattr(self, "modeller", []) + [model]
        istem = govde["contents"][0]["parts"][0]["text"]
        metinler = json.loads(istem.split("Texts:\n", 1)[1])
        self.istekler.append(metinler)
        if self.hata:
            raise self.hata.pop(0)
        cevap = {}
        for dil in H.TAM_METIN_DILLER:
            cevap[dil] = self.bozuk.get(dil, lambda x: x)([f"{dil}:{m}" for m in metinler])
        return {"candidates": [{"content": {"parts": [{"text": json.dumps(cevap, ensure_ascii=False)}]}}]}


class TamMetinCevirisi(unittest.TestCase):
    """Tam metin Gemini ile (haber başına tek istek, günde en fazla 15); DeepL'e hiç gitmez."""

    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.butce = os.path.join(self.d.name, "butce.json")

    def cevir(self, detaylar, gemini, gun=BASLANGIC):
        return H.tam_metin_cevir(detaylar, anahtar="k", gonder=gemini, butce_yolu=self.butce, bekle=0,
                                 simdi=datetime.datetime.fromtimestamp(gun, datetime.timezone.utc))

    def test_tek_istek_2500_sinir_sonrasi_orijinal_ve_tekrar_cevrilmez(self):
        g = SahteGemini()
        det = {"steam-1": _detay(1000, 1000, 1000)}
        s = self.cevir(det, g)
        self.assertEqual((s["cevrilen"], s["atlanan"], s["istek"]), (1, 0, 1))
        self.assertEqual([len(m) for m in g.istekler[0]], [1000, 1000], "yalnız 2500'e kadarki bölüm")
        diller = det["steam-1"]["diller"]
        self.assertEqual(set(diller), set(H.TAM_METIN_DILLER))
        tr = diller["tr"]
        self.assertEqual(tr[0], {"t": "img", "u": "https://i/a.jpg"})
        self.assertEqual(tr[1], {"t": "p", "x": "tr:" + "a" * 1000})
        self.assertEqual(tr[3], {"t": "p", "x": "c" * 1000, "ceviri": False}, "sınırı aşan blok orijinal")
        self.assertEqual(det["steam-1"]["ceviri_model"], "gemini-3.5-flash-lite")
        # aynı haber tekrar çevrilmez
        self.assertEqual(self.cevir(det, g)["cevrilen"], 0)
        self.assertEqual(len(g.istekler), 1)

    def test_istem_teknik_terimleri_ve_adlari_korur(self):
        istem = H.ceviri_istemi(["DLSS"])
        for terim in ("game names", "Low, Medium, High, Ultra", "numbers", "DLSS, FSR", "FPS"):
            self.assertIn(terim, istem)

    def test_blok_yapisi_korunmazsa_o_dil_ceviri_false(self):
        g = SahteGemini(bozuk={
            "de": lambda c: c[:-1],                       # eksik metin
            "fr": lambda c: None,                         # dil yok
            "es": lambda c: [c[0], {"x": c[1]}],          # metin değil
            "ru": lambda c: ["", c[1]]})                  # boş metin
        det = {"steam-1": _detay(300, 400)}
        self.cevir(det, g)
        diller = det["steam-1"]["diller"]
        for dil in ("de", "fr", "es", "ru"):
            self.assertEqual(diller[dil], [{"t": "img", "u": "https://i/a.jpg"},
                                           {"t": "p", "x": "a" * 300, "ceviri": False},
                                           {"t": "p", "x": "b" * 400, "ceviri": False}], dil)
        self.assertEqual(diller["tr"][1]["x"], "tr:" + "a" * 300)
        self.assertEqual(json.load(open(self.butce, encoding="utf-8"))["uyusmaz"], 4)
        self.assertEqual(diller["pt"][2]["x"], "pt:" + "b" * 400)

    def test_cevrilmeden_donen_dil_ceviri_false_kisa_adlar_ayni_kalabilir(self):
        cumle = "Search for treasure across lonely islands and befriend a cast of salty seabugs"
        kaynak = [{"t": "h", "x": "Sea of Sorrow"}, {"t": "p", "x": cumle}, {"t": "li", "x": "Geekay Esports (GK)"}]
        det = {"steam-1": {"id": "steam-1", "tarih": 1, "orijinal": "en", "bloklar": kaynak}}
        g = SahteGemini(bozuk={"tr": lambda c: [k["x"] for k in kaynak],                  # 11.12 Silksong
                               "es": lambda c: [c[0], c[1], "Geekay Esports (GK)"]})  # ad aynı: doğru
        s = self.cevir(det, g)
        diller = det["steam-1"]["diller"]
        self.assertTrue(all(b.get("ceviri") is False for b in diller["tr"]), "Türkçe çevrilmeden döndü")
        self.assertEqual(diller["es"][1]["x"], "es:" + cumle)
        self.assertEqual(diller["es"][2]["x"], "Geekay Esports (GK)")
        self.assertEqual(s["uyusmaz"], 1)
        self.assertFalse(H.cevrilmemis(kaynak, [{"t": "h", "x": "Sea of Sorrow"}, {"t": "p", "x": "Issız adalarda hazine ara"},
                                                {"t": "li", "x": "Geekay Esports (GK)"}]))

    def test_gunluk_15_istek_siniri_ayri_sayac(self):
        g = SahteGemini()
        det = {f"steam-{i}": _detay(100, hid=f"steam-{i}", tarih=i) for i in range(20)}
        s = self.cevir(det, g)
        self.assertEqual((s["cevrilen"], s["atlanan"], s["istek"]), (15, 5, 15))
        self.assertEqual({k for k, v in det.items() if not v.get("diller")}, {f"steam-{i}" for i in range(5)},
                         "en yeniler önce")
        self.assertEqual(json.load(open(self.butce, encoding="utf-8"))["istek"], 15)
        s = self.cevir(det, g)                                                # aynı gün
        self.assertEqual((s["cevrilen"], s["atlanan"]), (0, 5))
        self.assertEqual(len(g.istekler), 15)
        s = self.cevir(det, g, gun=BASLANGIC + GUN)                          # ertesi gün
        self.assertEqual((s["cevrilen"], s["atlanan"], s["istek"]), (5, 0, 5))

    def test_503_bir_kez_daha_denenir_sonra_ertesi_gune_429_durdurur(self):
        g = SahteGemini(hata=[H.GeminiGecici("HTTP 503"), H.GeminiGecici("HTTP 503")])
        det = {"steam-2": _detay(100, hid="steam-2", tarih=2), "steam-1": _detay(100, hid="steam-1", tarih=1)}
        s = self.cevir(det, g)
        self.assertEqual((s["cevrilen"], s["atlanan"], s["istek"]), (1, 1, 3), "503: iki deneme, haber yarına")
        self.assertEqual((s["tekrar"], s["hata"], s["uyusmaz"], s["kota"]), (1, 1, 0, False))
        self.assertEqual(json.load(open(self.butce, encoding="utf-8"))["tekrar"], 1, "sebep logsuz da görülsün")
        self.assertNotIn("diller", det["steam-2"])
        g = SahteGemini(hata=[H.GeminiKota("HTTP 429")])
        det = {f"steam-{i}": _detay(100, hid=f"steam-{i}", tarih=i) for i in range(3)}
        s = self.cevir(det, g, gun=BASLANGIC + GUN)
        self.assertEqual((s["cevrilen"], s["atlanan"], len(g.istekler)), (0, 3, 1), "429: o gün başka istek yok")
        self.assertTrue(s["kota"])

    def test_anahtar_yoksa_atlanir(self):
        s = H.tam_metin_cevir({"steam-1": _detay(100)}, anahtar="", gonder=SahteGemini(), butce_yolu=self.butce)
        self.assertEqual((s["cevrilen"], s["atlanan"]), (0, 1))

    def test_deepl_tam_metin_icin_cagrilmaz_youtube_butcesine_dokunmaz(self):
        govde = "Paragraph " + "lorem ipsum " * 40
        simdi = int(time.time())

        def indir(adres):
            if "GetNewsForApp" in adres:
                return {"appnews": {"newsitems": [{"gid": "9", "title": "Patch", "date": simdi, "url": "https://s/9",
                                                   "feedname": "steam_community_announcements",
                                                   "contents": f"[h2]Notes[/h2][p]{govde}[/p]"}]}}
            return {}
        deepl_giden, gemini = [], SahteGemini()
        yt_butce = os.path.join(H.KOK, "data", "youtube", "butce.json")
        yt_once = open(yt_butce, encoding="utf-8").read() if os.path.exists(yt_butce) else None
        cikti = os.path.join(self.d.name, "yayin")
        gercek_cevir, gercek_tam = H.cevir, H.tam_metin_cevir
        with mock.patch.dict(os.environ, {"DEEPL_KEY": "d:fx", "GEMINI_API_KEY": "g"}), \
                mock.patch.object(H, "deepl_kullanim", lambda a: (0, 500_000)), \
                mock.patch.object(H, "deepl_cevir", lambda m, *a, **k: deepl_giden.extend(m) or [f"Ç{x}" for x in m]), \
                mock.patch.object(H, "_gemini_gonder", lambda govde_, a, model=None: gemini(govde_, model)), \
                mock.patch.object(H, "cevir", lambda hs, **k: gercek_cevir(
                    hs, onbellek_yolu=os.path.join(self.d.name, "o.json"), **k)), \
                mock.patch.object(H, "tam_metin_cevir", lambda ds: gercek_tam(ds, butce_yolu=self.butce, bekle=0)), \
                mock.patch.object(H, "elle_duyurular", lambda: []):
            ozet = H.uret(cikti, oyunlar=[{"id": 10, "ad": "Oyun"}], indir=indir, bekle=0)
        self.assertTrue(deepl_giden, "başlık/özet DeepL'e gider")
        self.assertFalse(any(govde.strip() in m for m in deepl_giden), "tam metin DeepL'e gitmez")
        self.assertTrue(all(len(m) <= 240 for m in deepl_giden))
        self.assertEqual(len(gemini.istekler), 1)
        self.assertEqual((ozet["tam_metin_cevrilen"], ozet["tam_metin_atlanan"]), (1, 0))
        det = json.load(open(os.path.join(cikti, "haber", "steam-9.json"), encoding="utf-8"))
        self.assertEqual(det["diller"]["tr"][0], {"t": "h", "x": "tr:Notes"})
        yt_sonra = open(yt_butce, encoding="utf-8").read() if os.path.exists(yt_butce) else None
        self.assertEqual(yt_sonra, yt_once, "YouTube FPS'in Gemini bütçesi (butce.json) değişmez")
        self.assertEqual(json.load(open(self.butce, encoding="utf-8"))["istek"], 1)


class CeviriOnarimVeYenidenDeneme(unittest.TestCase):
    """Modele yalnız metinler gider, yapı kaynak bloklardan kurulur (2026-12-21); 503'te model zinciri;
    yapısı tutmayan dilin sonraki günlerde yeniden denenmesi."""
    GUN1 = datetime.datetime(2026, 12, 12, 20, tzinfo=datetime.timezone.utc)

    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.butce = os.path.join(self.d.name, "butce.json")

    def gun(self, n):
        return self.GUN1 + datetime.timedelta(days=n)

    def cevir(self, detaylar, gemini, gun=0, anahtar="sir-anahtar"):
        return H.tam_metin_cevir(detaylar, anahtar=anahtar, gonder=gemini, butce_yolu=self.butce,
                                 simdi=self.gun(gun), bekle=0)

    def test_metinler_kaynak_bloklara_yerlesir(self):
        kaynak = [{"t": "p", "x": "Unleash your inner primal with the Mystery Box today, there is plenty to discover."},
                  {"t": "img", "u": "https://i/a.jpg"}, {"t": "h", "x": "Details"}]
        metin = "Mystery Box ile içindeki vahşi doğayı serbest bırak, keşfedilecek çok şey var."
        self.assertEqual(H.metinleri_yerlestir(kaynak, [metin, "Ayrıntılar"]), (
            [{"t": "p", "x": metin}, {"t": "img", "u": "https://i/a.jpg"}, {"t": "h", "x": "Ayrıntılar"}], None))
        for gelen, neden in ((None, "dil yok"), ([metin], "metin sayısı"), ("metin", "metin sayısı"),
                             ([metin, "  "], "boş metin"), ([metin, {"x": "a"}], "boş metin"),
                             ([kaynak[0]["x"], "Ayrıntılar"], "çevrilmemiş (İngilizceyle aynı)")):
            self.assertEqual(H.metinleri_yerlestir(kaynak, gelen), (None, neden))

    def test_istekte_gorsel_adresi_ve_blok_yapisi_yok(self):
        # 2026-12-21 (Find The Needle): 18 görsel adresi 6 dilde tekrar yazılınca yanıt 16384 token'da kesiliyordu
        govdeler = []
        g = SahteGemini()
        det = _detay(300, 300)
        H.tam_metin_cevir({"steam-1": det}, anahtar="k", butce_yolu=self.butce, simdi=self.gun(0), bekle=0,
                          gonder=lambda govde, model=None: govdeler.append(govde) or g(govde, model))
        istem = govdeler[0]["contents"][0]["parts"][0]["text"]
        self.assertNotIn("https://", istem)
        self.assertEqual(g.istekler[0], ["a" * 300, "b" * 300])
        sema = govdeler[0]["generationConfig"]["responseSchema"]
        self.assertEqual(sema["required"], list(H.TAM_METIN_DILLER))
        self.assertEqual({(a["minItems"], a["maxItems"]) for a in sema["properties"].values()}, {(2, 2)})
        self.assertEqual(det["diller"]["ru"], [{"t": "img", "u": "https://i/a.jpg"}, {"t": "p", "x": "ru:" + "a" * 300},
                                               {"t": "p", "x": "ru:" + "b" * 300}])

    def test_yarim_kalan_yanit_ayri_sayilir(self):
        def yanit(metin, bitis):
            return lambda govde, model=None: {"candidates": [{"finishReason": bitis,
                                                              "content": {"parts": [{"text": metin}]}}]}
        s = self.cevir({"steam-1": _detay(100)}, yanit('{"tr": ["Yarım kal', "MAX_TOKENS"))
        self.assertEqual(s["uyusmaz_neden"], {"yanıt yarım kaldı (token sınırı)": 6})
        s = self.cevir({"steam-1": _detay(100)}, yanit("bozuk", "STOP"), gun=1)
        self.assertEqual(s["uyusmaz_neden"], {"yanıt JSON değil": 6})

    def test_503te_zincirdeki_model(self):
        g = SahteGemini(hata=[H.GeminiGecici("HTTP 503")])
        det = _detay(100)
        s = self.cevir({"steam-1": det}, g)
        self.assertEqual(g.modeller, ["gemini-3.5-flash-lite", "gemini-3.7-flash"])
        self.assertEqual((s["cevrilen"], s["istek"], s["tekrar"]), (1, 2, 1))
        self.assertEqual(det["ceviri_model"], "gemini-3.7-flash")
        # zincirin hepsi meşgul: haber ertesi güne, hata türü sayılır
        g2 = SahteGemini(hata=[H.GeminiGecici("HTTP 503"), H.GeminiGecici("HTTP 503")])
        s2 = self.cevir({"steam-2": _detay(100, hid="steam-2")}, g2)
        self.assertEqual((s2["hata"], s2["hata_turu"]), (1, {"HTTP 503": 1}))
        self.assertEqual(json.load(open(self.butce, encoding="utf-8"))["hata_turu"], {"HTTP 503": 1})

    def test_hata_turu_sir_icermez(self):
        import socket
        import urllib.error
        http = urllib.error.HTTPError("https://x?key=sir-anahtar", 400, "Bad Request", {}, None)
        self.assertEqual(H.hata_turu(http), "HTTP 400")
        self.assertEqual(H.hata_turu(urllib.error.HTTPError("u", 404, "nf", {}, None)), "HTTP 404")
        self.assertEqual(H.hata_turu(socket.timeout("timed out")), "zaman aşımı")
        self.assertEqual(H.hata_turu(urllib.error.URLError(socket.timeout())), "zaman aşımı")
        self.assertEqual(H.hata_turu(urllib.error.URLError("dns")), "ağ")
        self.assertEqual(H.hata_turu(json.JSONDecodeError("x", "doc", 0)), "JSON ayrıştırma")
        self.assertEqual(H.hata_turu(H.GeminiGecici("HTTP 503")), "HTTP 503")
        g = SahteGemini(hata=[http])
        s = self.cevir({"steam-1": _detay(100)}, g)
        self.assertEqual(s["hata_turu"], {"HTTP 400": 1})
        self.assertNotIn("sir-anahtar", open(self.butce, encoding="utf-8").read())

    def test_tutmayan_dil_farkli_gunlerde_en_fazla_2_kez_daha(self):
        bozuk_tr = SahteGemini(bozuk={"tr": lambda c: c[:-1]})
        det = _detay(100)
        s = self.cevir({"steam-1": det}, bozuk_tr, gun=0)
        self.assertEqual((s["uyusmaz"], s["uyusmaz_neden"]), (1, {"metin sayısı": 1}))
        self.assertEqual(det["ceviri_eksik"], {"tr": 1})
        es_once = det["diller"]["es"]
        self.assertTrue(det["diller"]["tr"][1]["ceviri"] is False)
        self.assertEqual(len(bozuk_tr.istekler), 1)
        self.cevir({"steam-1": det}, bozuk_tr, gun=0)                      # aynı gün yeniden denenmez
        self.assertEqual(len(bozuk_tr.istekler), 1)
        self.cevir({"steam-1": det}, bozuk_tr, gun=1)                      # 1. ek deneme
        self.cevir({"steam-1": det}, bozuk_tr, gun=2)                      # 2. ek deneme
        self.assertEqual(det["ceviri_eksik"], {"tr": 3})
        self.cevir({"steam-1": det}, bozuk_tr, gun=3)                      # artık denenmez
        self.cevir({"steam-1": det}, bozuk_tr, gun=4)
        self.assertEqual(len(bozuk_tr.istekler), 3)
        self.assertEqual(det["diller"]["es"], es_once, "tutan diller korunur")
        self.assertTrue(det["diller"]["tr"][1]["ceviri"] is False)

    def test_yeniden_denemede_duzelen_dil_yazilir(self):
        det = _detay(100)
        self.cevir({"steam-1": det}, SahteGemini(bozuk={"tr": lambda c: c[:-1], "ru": lambda c: c[:-1]}), gun=0)
        self.assertEqual(det["ceviri_eksik"], {"tr": 1, "ru": 1})
        s = self.cevir({"steam-1": det}, SahteGemini(bozuk={"ru": lambda c: c[:-1]}), gun=1)
        self.assertEqual((s["yeniden"], s["cevrilen"], s["uyusmaz"]), (1, 0, 1))
        self.assertEqual(det["diller"]["tr"][1], {"t": "p", "x": "tr:" + "a" * 100})
        self.assertEqual(det["ceviri_eksik"], {"ru": 2})
        self.cevir({"steam-1": det}, SahteGemini(), gun=2)
        self.assertNotIn("ceviri_eksik", det)
        self.assertNotIn("ceviri_tarih", det)

    def test_once_hic_cevrilmemisler_sonra_yeniden_denemeler(self):
        eski = _detay(100, hid="steam-eski", tarih=5)
        self.cevir({"steam-eski": eski}, SahteGemini(bozuk={"tr": lambda c: c[:-1]}), gun=0)
        yeni = _detay(100, hid="steam-yeni", tarih=1)
        g = SahteGemini()
        with mock.patch.object(H, "TAM_METIN_GUNLUK", 1):
            s = self.cevir({"steam-eski": eski, "steam-yeni": yeni}, g, gun=1)
        self.assertEqual((s["cevrilen"], s["yeniden"]), (1, 0))
        self.assertIn("diller", yeni)
        self.assertEqual(eski["ceviri_eksik"], {"tr": 1}, "hak bitti: yeniden deneme sonraya kaldı")

    def test_sure_siniri_yeni_istek_baslatmaz(self):
        an = [0]
        g = SahteGemini()
        orijinal = g.__call__

        def yavas(govde, model=None):
            an[0] += 200                                    # her istek 200 sn sürüyor
            return orijinal(govde, model)
        dets = {f"steam-{i}": _detay(100, hid=f"steam-{i}", tarih=10 - i) for i in range(5)}
        s = H.tam_metin_cevir(dets, anahtar="k", gonder=yavas, butce_yolu=self.butce, simdi=self.GUN1, bekle=0,
                              saat=lambda: an[0])
        self.assertEqual((s["cevrilen"], s["sure_ertesi"], s["atlanan"]), (3, 2, 2))   # 0,200,400 başladı; 600>480
        self.assertEqual(len(g.istekler), 3)
        self.assertNotIn("diller", dets["steam-4"])
        self.assertEqual(H.TAM_METIN_SURE, 480)

    def test_sure_bitince_zincirde_ikinci_model_denenmez(self):
        an = [0]

        def mesgul(govde, model=None):
            an[0] += 500
            raise H.GeminiGecici("HTTP 503")
        s = H.tam_metin_cevir({"steam-1": _detay(100)}, anahtar="k", gonder=mesgul, butce_yolu=self.butce,
                              simdi=self.GUN1, bekle=0, saat=lambda: an[0])
        self.assertEqual((s["istek"], s["tekrar"], s["sure_ertesi"], s["hata"]), (1, 0, 1, 0))

    def test_tek_istek_zaman_asimi_120(self):
        alinan = {}

        class Yanit:
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self):
                return b"{}"
        with mock.patch.object(H.urllib.request, "urlopen", lambda istek, timeout: alinan.update(t=timeout) or Yanit()):
            H._gemini_gonder({}, "k")
        self.assertEqual(alinan["t"], 120)

    def test_detay_dosyasi_deneme_bilgisini_tasir(self):
        klasor = os.path.join(self.d.name, "haber")
        os.makedirs(klasor)
        det = _detay(100)
        self.cevir({"steam-1": det}, SahteGemini(bozuk={"tr": lambda c: c[:-1]}), gun=0)
        json.dump(det, open(os.path.join(klasor, "steam-1.json"), "w", encoding="utf-8"), ensure_ascii=False)
        h = dict(_haber(), oyunId=10)
        yeni = H.detay_dosyalari([h], klasor, [{"id": 10}])["steam-1"]
        self.assertEqual((yeni["ceviri_eksik"], yeni["ceviri_tarih"]), (det["ceviri_eksik"], det["ceviri_tarih"]))


class DetayDosyalari(unittest.TestCase):
    def test_kapak_detay_kaynak_url_ve_silinen_haber_dosyasi(self):
        with tempfile.TemporaryDirectory() as d:
            klasor = os.path.join(d, "haber")
            os.makedirs(klasor)
            with open(os.path.join(klasor, "steam-eski.json"), "w", encoding="utf-8") as f:
                f.write("{}")
            haberler = [dict(_haber("steam-5"), kaynak="War Thunder", oyunId=236390,
                             url="https://store.steampowered.com/news/app/236390/view/5", _icerik=ORNEK),
                        dict(_haber("steam-6"), kaynak="CS2", oyunId=730, url="https://s/6", _icerik="[p]Only text[/p]"),
                        {"id": "nvidia-1", "tur": "surucu", "baslik": "x", "tarih": 1},
                        {"id": "duyuru-a", "tur": "duyuru", "baslik": "y", "tarih": 1}]
            det = H.detay_dosyalari(haberler, klasor, [{"id": 730, "kapakUrl": "https://k/730.jpg"}])
            yazilan, silinen = H.detaylari_yaz(det, klasor)
            self.assertEqual((yazilan, silinen), (2, 1))
            self.assertEqual(sorted(os.listdir(klasor)), ["steam-5.json", "steam-6.json"], "listeden düşen silinir")
            h = {x["id"]: x for x in haberler}
            self.assertEqual((h["steam-5"]["detay"], h["steam-5"]["kapak"]), (True, f"{RESIM}/4649813/kapak.jpg"))
            self.assertEqual(h["steam-6"]["kapak"], "https://k/730.jpg", "görsel yoksa oyunun kapağı")
            self.assertEqual((h["nvidia-1"]["detay"], h["duyuru-a"]["detay"]), (False, False))
            self.assertNotIn("kapak", h["nvidia-1"])
            self.assertFalse(any("_icerik" in x for x in haberler), "tam metin haberler.json'a girmez")
            dosya = json.load(open(os.path.join(klasor, "steam-5.json"), encoding="utf-8"))
            self.assertEqual((dosya["kaynak"], dosya["url"]), ("War Thunder", "https://store.steampowered.com/news/app/236390/view/5"))
            self.assertEqual(dosya["bloklar"][1], {"t": "h", "x": "Patch 1.2 notes"})
            # önceki çeviri detay dosyasında durur; bloklar aynıysa taşınır (tekrar istenmez)
            dosya.update(diller={"tr": dosya["bloklar"]}, ceviri_ozet=H.ceviri_ozeti(dosya["bloklar"]))
            with open(os.path.join(klasor, "steam-5.json"), "w", encoding="utf-8") as f:
                json.dump(dosya, f)
            # ertesi gün içerik gelmezse (Steam'e ulaşılamadı) önceki dosyadaki bloklar kullanılır
            ertesi = [dict(_haber("steam-5"), kaynak="War Thunder", oyunId=236390, url="u")]
            det2 = H.detay_dosyalari(ertesi, klasor)
            self.assertEqual(det2["steam-5"]["bloklar"], dosya["bloklar"])
            self.assertTrue(ertesi[0]["detay"])
            self.assertEqual(det2["steam-5"]["diller"], {"tr": dosya["bloklar"]})
            self.assertEqual(H.tam_metin_cevir(det2, anahtar="k", gonder=SahteGemini(),
                                               butce_yolu=os.path.join(d, "b.json"))["cevrilen"], 0)


UZUN = "[p]" + "Balance changes and new content for everyone. " * 40 + "[/p]"
MADDELI = "[list]" + "".join(f"[*]Fixed bug number {i} in the menu" for i in range(30)) + "[/list]"


class NvidiaOzeti(unittest.TestCase):
    """Sürücü notundan oyun adları (2026-12-22: özet "... RTX technologies includi için hazırlanmış" çıkmıştı)."""
    NOT_621_47 = (
        "<b>Game Ready for Path of Exile 2</b><br />This new Game Ready Driver provides the best gaming experience for "
        "the latest new games and updates supporting DLSS and RTX technologies including Path of Exile 2, Rayman Legends "
        "Retold, and Assetto Corsa EVO.<br />  <br />  <b>Fixed Gaming Bugs</b><br />  <ul><li>Nioh 3: Colors may appear "
        "incorrect during gameplay after updating to Release 620 drivers [7100570]</li></ul>")

    def haber(self, notlar):
        bilgi = {"Version": "621.47", "ReleaseDateTime": "Tue Dec 01, 2026", "Name": "GeForce%20Game%20Ready%20Driver",
                 "ReleaseNotes": urllib.parse.quote(notlar)}
        with mock.patch.object(H, "_surucu_bilgisi", lambda _: bilgi):
            return H.nvidia_haberi(lambda _: None)

    def test_gercek_nottan_oyun_adlari_ve_ozet(self):
        h = self.haber(self.NOT_621_47)
        self.assertEqual(h["ozet"], "Path of Exile 2, Rayman Legends Retold, Assetto Corsa EVO için hazırlanmış yeni "
                         "sürücü. GeForce Experience ya da NVIDIA uygulamasından ya da NVIDIA'nın sitesinden indirebilirsin.")
        for dil, m in h["diller"].items():
            self.assertIn("Rayman Legends Retold", m["ozet"], dil)
            self.assertNotRegex(m["ozet"], r"includi|technolog|updates supporting", dil)

    def test_bicimler(self):
        for notlar, beklenen in (
                ("Game Ready for DOOM, Portal with RTX and Hades II. Fixed bugs", ["DOOM", "Portal with RTX", "Hades II"]),
                ("<b>Game Ready for S.T.A.L.K.E.R. 2: Heart of Chornobyl</b><br />This new Game Ready Driver provides "
                 "support.", ["S.T.A.L.K.E.R. 2: Heart of Chornobyl"]),
                ("This new Game Ready Driver provides the best gaming experience for the latest new games including "
                 "Ratchet and Clank, Hades II, and DOOM.", ["Ratchet and Clank", "Hades II", "DOOM"]),
                ("This new Game Ready Driver provides the best gaming experience for the latest new games and updates "
                 "supporting DLSS and RTX technologies.", []),
                ("Fixed bugs only.", []), ("", [])):
            self.assertEqual(H._oyunlar_notundan(urllib.parse.quote(notlar)), beklenen, notlar)

    def test_oyun_bulunamazsa_genel_cumle(self):
        self.assertTrue(self.haber("Fixed bugs only.")["ozet"].startswith("Yeni oyunlar için iyileştirmeler"))


class HaberFiltresi(unittest.TestCase):
    """Rutin Steam duyuruları elenir; büyük güncelleme, sezon ve yama notları asla (17.12.2026, son 30 gün)."""

    def test_ban_raporlari_7_dilde(self):
        for b in ("PUBG: BATTLEGROUNDS Weekly Bans Notice (11/16~11/22)", "Ban Wave #12", "Anti-Cheat Report - November",
                  "Haftalık ban raporu", "Oleada de baneos", "Onda de banimentos", "Bannwelle im Dezember",
                  "Vague de bannissements", "Волна банов"):
            self.assertEqual(H.elenme_nedeni(b, UZUN), "ban", b)

    def test_rutin_bakim(self):
        for b in ("[Maintenance Notice] Scheduled Maintenance – Dec 17", "Server Maintenance 12/03", "Sunucu bakımı",
                  "Mantenimiento programado", "Wartungsarbeiten am Dienstag", "Технические работы на серверах"):
            self.assertEqual(H.elenme_nedeni(b, "[p]Servers will be down for 2 hours.[/p]"), "bakim", b)
        # etkinlik / güncelleme de anlatan ya da uzun bakım duyurusu kalır
        self.assertIsNone(H.elenme_nedeni("Facility Notice 1.0.4: Winter Event and Maintenance", MADDELI))
        self.assertIsNone(H.elenme_nedeni("Maintenance", UZUN * 2))

    def test_kucuk_hotfix_elenir_buyuk_kalir(self):
        kucuk = "[list][*]Fixed a crash[*]Fixed a typo[/list]"
        self.assertEqual(H.elenme_nedeni("Hotfix 12.7.1", kucuk), "hotfix")
        self.assertEqual(H.elenme_nedeni("Dawn of War IV – Hotfix Update 1.0.3", kucuk), "hotfix")
        self.assertIsNone(H.elenme_nedeni("Dawn of War IV – Hotfix Update 1.0.5", MADDELI), "23+ madde: kalır")
        self.assertIsNone(H.elenme_nedeni("Season 3 Hotfix", kucuk), "sezonla gelen düzeltme kalır")

    def test_bos_ya_da_cok_kisa(self):
        bos = "[img]{STEAM_CLAN_IMAGE}/1/a.png[/img][h2][url=https://x/1]Read the full announcement here![/url][/h2]"
        self.assertEqual(H.elenme_nedeni("Special Drops - December 2026", bos), "kisa")
        self.assertEqual(H.elenme_nedeni("Some news", ""), "kisa")
        self.assertIsNone(H.elenme_nedeni("Patch Notes - Update 44.2", bos), "yama notu boş da olsa kalır")
        self.assertIsNone(H.elenme_nedeni("Apex Legends: Latest Update 11/16/2026", "Short."), "sürümlü güncelleme")

    def test_buyuk_guncelleme_sezon_yama_notlari_asla_elenmez(self):
        for b in ("Call of Duty: Warzone Season 1 Reloaded Patch Notes", "Rocket League S25 Patch Notes v2.80",
                  "Major Update Teaser", "Patch Notes 1.1.1", "Path of Exile 2 1.0 Full Release is Here!",
                  "Sezon 4 yama notları", "Notas del parche 2.0", "Patchnotes 1.2", "Notes de mise à jour 3.1",
                  "Сезон 5", "Weekly Bans and Season 2 Patch Notes", "Server maintenance and patch notes 2.1"):
            for icerik in ("", "[list][*]Fix[/list]", UZUN):
                self.assertIsNone(H.elenme_nedeni(b, icerik), (b, icerik[:10]))

    def test_icerik_yoksa_yalniz_baslik_kurallari(self):
        self.assertEqual(H.elenme_nedeni("Weekly Bans Notice"), "ban")
        self.assertEqual(H.elenme_nedeni("Scheduled Maintenance"), "bakim")
        self.assertIsNone(H.elenme_nedeni("Hotfix"))
        self.assertIsNone(H.elenme_nedeni("Some news"))

    def test_oyun_haberleri_elenen_oyun_basina_siniri_doldurmaz(self):
        simdi = int(time.time())
        ogeler = [{"gid": str(i), "title": t, "date": simdi - i, "url": f"https://s/{i}",
                   "feedname": "steam_community_announcements", "contents": c}
                  for i, (t, c) in enumerate([("Weekly Bans Notice", UZUN), ("Scheduled Maintenance", "[p]Down.[/p]"),
                                              ("Patch Notes 2.0", MADDELI), ("NEW HERO: BEX & BOGG", UZUN)])]
        elenen = []
        hs = H.oyun_haberleri({"id": 570, "ad": "Dota 2"}, simdi, indir=lambda a: {"appnews": {"newsitems": ogeler}},
                              elenen=elenen)
        self.assertEqual([h["baslik"] for h in hs], ["Patch Notes 2.0", "New Hero: Bex & Bogg"])
        self.assertEqual([e[0] for e in elenen], ["ban", "bakim"])
        self.assertEqual(set(hs[0]), {"id", "tur", "baslik", "ozet", "url", "tarih", "kaynak", "oyunId", "dil",
                                      "orijinal", "_icerik"}, "haber şeması değişmez")

    def test_eski_haberden_ban_duyurusu_kalkar(self):
        simdi = int(time.time())
        d = tempfile.mkdtemp()
        eski = [{"id": "steam-1", "tur": "oyun", "baslik": "Haftalık ban", "ozet": "", "url": "u", "tarih": simdi - 60,
                 "kaynak": "PUBG", "oyunId": 1, "dil": "tr", "orijinal": "en",
                 "diller": {"en": {"baslik": "PUBG Weekly Bans Notice (12/07~12/13)", "ozet": ""}}},
                {"id": "steam-2", "tur": "oyun", "baslik": "Yama 2", "ozet": "", "url": "u", "tarih": simdi - 60,
                 "kaynak": "PUBG", "oyunId": 1, "dil": "en", "orijinal": "en"}]
        json.dump({"sema": 1, "haberler": eski}, open(os.path.join(d, "haberler.json"), "w", encoding="utf-8"))
        with mock.patch.object(H, "cevir", lambda hs, **k: 0), \
                mock.patch.object(H, "tam_metin_cevir", lambda ds: {a: 0 for a in ("cevrilen", "atlanan", "istek",
                                                                             "tekrar", "hata", "uyusmaz", "kota")}), \
                mock.patch.object(H, "elle_duyurular", lambda: []), mock.patch.object(H, "nvidia_haberi", lambda i: None):
            ozet = H.uret(d, oyunlar=[], indir=lambda a: {}, bekle=0)
        kalan = json.load(open(os.path.join(d, "haberler.json"), encoding="utf-8"))["haberler"]
        self.assertEqual([h["id"] for h in kalan], ["steam-2"])
        self.assertEqual(ozet["elenen"], 1)


class DogalYazim(unittest.TestCase):
    def test_tamamen_buyuk_baslik(self):
        self.assertEqual(H.dogal_yazim("NEW HERO: BEX & BOGG", baslik=True), "New Hero: Bex & Bogg")
        self.assertEqual(H.dogal_yazim("BATTLEFIELD 6 GAME UPDATE 2.1.3.0", baslik=True),
                         "Battlefield 6 Game Update 2.1.3.0")
        self.assertEqual(H.dogal_yazim("THIS MONTH ON KAIROS", baslik=True), "This Month on Kairos")

    def test_kisaltma_oyun_adi_roma_rakami_korunur(self):
        koru = H._oyun_adi_sozcukleri("PUBG: BATTLEGROUNDS")
        self.assertEqual(H.dogal_yazim("PUBG: BATTLEGROUNDS NEW PVP MODE AND DLSS 4 SUPPORT", koru, baslik=True),
                         "PUBG: BATTLEGROUNDS New PVP Mode and DLSS 4 Support")
        self.assertEqual(H.dogal_yazim("DAWN OF WAR IV: NEW DLC OUT NOW", baslik=True), "Dawn of War IV: New DLC Out Now")

    def test_ozet_cumle_duzeni(self):
        self.assertEqual(H.dogal_yazim("THE EVENT STARTS TODAY. GET 2X XP ON PC!"),
                         "The event starts today. Get 2X XP on PC!")

    def test_karisik_metin_degismez(self):
        for m in ("THE SQUAD feat. IVE", "Patch Notes 1.2", "CHRISTMAS EVENT Season's Beatings! It's that time", "4K", ""):
            self.assertEqual(H.dogal_yazim(m, baslik=True), m)


if __name__ == "__main__":
    unittest.main(verbosity=2)
