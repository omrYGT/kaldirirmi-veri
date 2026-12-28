"""arac/okuma_denemesi.py testleri: gerçek Gemini._sor, sahte HTTP ve sahte YouTube; gerçek veri dosyasına yazmaz."""
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import okuma_denemesi as D  # noqa: E402
import youtube_fps as Y  # noqa: E402

KANAL = "UCYcVUqtQ0Bjl_h9qyWu969Q"
FLASH, HYDROGEN = Y.KONTROL_MODELLERI


def kayit(i, fps=100.0, kontrol=100.0, **ek):
    fark = round(abs(fps - kontrol) / kontrol, 3)
    return {"video": f"v{i}", "kanal": KANAL, "bas": 30, "oyun_id": i, "gpu": f"Kart {i}", "ayar": "ultra", "fps": fps,
            "durum": "otomatik", "tarih": "2026-12-20", "model": Y.OKUYUCU_MODEL, "ornek_model": HYDROGEN,
            "ornek": "tutmadi" if fark > Y.ORNEK_FARK else "tuttu", "ornek_fps": kontrol, "ornek_fark": fark, **ek}


class SahteYT:
    def __init__(self, anahtar):
        self.birim = 0

    def detaylar(self, ids):
        self.birim += 1
        return [{"id": v, "snippet": {"title": "GİZLİ BAŞLIK", "publishedAt": "2020-01-01T00:00:00Z",
                                      "description": "GİZLİ AÇIKLAMA\n0:30 1080p Ultra\n4:00 1080p Low"},
                 "contentDetails": {"duration": "PT6M"}} for v in ids if v != "silinmis"]


class Secim(unittest.TestCase):
    def test_ayrilanlarin_hepsi_ve_farkli_oyun_kartlardan_on_iki_anlasan(self):
        olcumler = ([kayit(i, fps=150.0) for i in range(12)] + [kayit(100 + i) for i in range(30)]
                    + [kayit(200, oyun_id=100), kayit(201, gpu="Kart 101"), kayit(202, fps=108.0), kayit(203, ornek="bekliyor")])
        liste, referans = D.liste_sec(olcumler)
        self.assertEqual({b["video"] for b in liste["ayrilan"]}, {f"v{i}" for i in range(12)})
        self.assertEqual(len(liste["anlasan"]), 12)
        for alan in ("video", "oyun_id", "gpu"):
            self.assertEqual(len({b[alan] for b in liste["anlasan"]}), 12, alan)
        self.assertNotIn("v202", [b["video"] for b in liste["anlasan"]], "fark %8")
        self.assertEqual(D.liste_sec(olcumler[::-1]), (liste, referans), "kayıt sırası seçimi değiştirmez")
        self.assertEqual(referans["v0:30"], {"lite": 150.0, "kontrol": 100.0, "kontrol_modeli": HYDROGEN})

    def test_depodaki_liste(self):
        liste = json.load(open(D.LISTE, encoding="utf-8"))
        referans = json.load(open(D.SONUC, encoding="utf-8"))["referans"]
        self.assertEqual({g: len(b) for g, b in liste.items()}, {"ayrilan": 12, "anlasan": 12})
        hepsi = liste["ayrilan"] + liste["anlasan"]
        for b in hepsi:
            self.assertEqual(set(b), {"video", "bas", "oyun_id", "gpu", "ayar"})
        self.assertEqual({D.anahtar(b) for b in hepsi}, set(referans))
        fark = lambda b: abs(referans[D.anahtar(b)]["lite"] / referans[D.anahtar(b)]["kontrol"] - 1)
        self.assertTrue(all(fark(b) > 0.15 for b in liste["ayrilan"]))
        self.assertTrue(all(fark(b) <= 0.05 for b in liste["anlasan"]))


class Deneme(unittest.TestCase):
    def setUp(self):
        g = tempfile.TemporaryDirectory()
        self.addCleanup(g.cleanup)
        self.yol = {a: os.path.join(g.name, a + ".json") for a in ("liste", "sonuc", "butce", "olcumler")}
        self.olcumler = [kayit(1, fps=150.0), kayit(2, fps=150.0), kayit(3), kayit(4)]
        liste, referans = D.liste_sec(self.olcumler)
        Y._yaz(self.yol["liste"], liste)
        Y._yaz(self.yol["sonuc"], {"referans": referans, "kesitler": {}, "okumalar": {}})
        Y._yaz(self.yol["olcumler"], self.olcumler)
        self.giden = []           # (video, model, HIGH mı)
        self.fps = lambda video, model, yuksek: 100
        self.hata = lambda video, model, yuksek: None
        for p in (mock.patch.object(D, "LISTE", self.yol["liste"]), mock.patch.object(D, "SONUC", self.yol["sonuc"]),
                  mock.patch.object(Y, "BUTCE", self.yol["butce"]), mock.patch.object(Y, "OLCUMLER", self.yol["olcumler"]),
                  mock.patch.object(Y, "YouTube", SahteYT), mock.patch.object(Y, "_istek", self.istek),
                  mock.patch.object(Y.time, "sleep", lambda s: None),
                  mock.patch.dict(os.environ, {"YT_API_KEY": "sahte", "GEMINI_API_KEY": "sahte"})):
            p.start()
            self.addCleanup(p.stop)
        os.environ.pop("GITHUB_STEP_SUMMARY", None)

    def istek(self, url, veri=None, baslik=None, zaman=600):
        model = url.split("models/")[1].split(":")[0]
        parca = veri["contents"][0]["parts"][0]
        video = parca["fileData"]["fileUri"].split("v=")[1]
        yuksek = veri["generationConfig"].get("mediaResolution") == "MEDIA_RESOLUTION_HIGH"
        self.kesit = parca["videoMetadata"]
        self.giden.append((video, model, yuksek))
        if self.hata(video, model, yuksek):
            raise self.hata(video, model, yuksek)
        fps = self.fps(video, model, yuksek)
        okumalar = [{"t": i, "oynanis": i > 0, "fps": fps, "avg": fps, "low1": None} for i in range(7)]
        return {"candidates": [{"content": {"parts": [{"text": json.dumps({"bolumler": [{"bolum": 0, "okumalar": okumalar}]})}]},
                                "finishReason": "STOP"}],
                "usageMetadata": {"promptTokenCount": 7000 if yuksek else 2000}}

    def calistir(self):
        self.giden.clear()
        with contextlib.redirect_stdout(io.StringIO()) as cikti:
            D.calistir()
        self.sonuc = Y._oku(self.yol["sonuc"], {})
        self.butce = Y._oku(self.yol["butce"], {})
        return cikti.getvalue()

    def test_her_bolum_iki_kez_ayrilanlar_kontrol_modeliyle_de(self):
        rapor = self.calistir()
        lite = [(v, y) for v, m, y in self.giden if m == Y.OKUYUCU_MODEL]
        self.assertEqual(sorted(lite), [(f"v{i}", y) for i in (1, 2, 3, 4) for y in (False, True)])
        self.assertEqual(sorted(g for g in self.giden if g[1] != Y.OKUYUCU_MODEL),
                         [("v1", HYDROGEN, True), ("v2", HYDROGEN, True)], "ilk kontrolü yapan model")
        self.assertEqual(self.kesit, {"fps": 0.2, "startOffset": "85s", "endOffset": "205s"}, "günlük işin kesiti")
        self.assertIsNone(Y.MEDYA_COZUNURLUK, "sabit eski haline döner")
        o = self.sonuc["okumalar"]["v1:30"]
        self.assertEqual({t: s.get("medya") for t, s in o.items()},
                         {"lite_varsayilan": None, "lite_yuksek": "yuksek", "kontrol_yuksek": "yuksek"})
        self.assertEqual((o["lite_yuksek"]["fps"], o["lite_yuksek"]["avg"], o["lite_yuksek"]["token"],
                          o["lite_yuksek"]["an"], o["lite_yuksek"]["an_okunan"], o["lite_yuksek"]["an_avg"]),
                         (100, 100, 7000, 6, 6, 6), "menü anı sayılmaz")
        self.assertIn("Öneri", rapor)

    def test_istek_ve_sure_butceye_yazilir_gunluk_is_devam_edebilir(self):
        self.calistir()
        self.assertEqual((self.butce["tarih"], self.butce["istek"], self.butce["saniye"]), (Y.kota_gunu(), 10, 1200))
        self.assertEqual(self.butce["model_istek"], {Y.OKUYUCU_MODEL: 8, HYDROGEN: 2})
        self.assertEqual(self.butce["yt_birim"], 1)
        self.assertEqual(set(self.butce), set(Y.butce_ac({}, Y.kota_gunu())), "günlük işin beklediği alanlar")

    def test_video_siniri_asilmaz_ertesi_gun_kaldigi_yerden(self):
        Y._yaz(self.yol["butce"], {"tarih": Y.kota_gunu(), "saniye": Y.GUNLUK_VIDEO_SANIYE - 500, "kontrol_yeniden_saniye": 100})
        rapor = self.calistir()
        self.assertEqual(len(self.giden), 3)
        self.assertIn("günlük video sınırı", rapor)
        self.assertIn("Karar için erken", rapor)
        ilk = list(self.giden)
        Y._yaz(self.yol["butce"], {"tarih": "2026-01-01"})
        self.calistir()
        self.assertEqual(len(self.giden), 7)
        self.assertFalse(set(ilk) & set(self.giden), "okunan bölüm bir daha okunmaz")
        self.calistir()
        self.assertEqual(self.giden, [])

    def test_kontrol_modeli_yalniz_bos_hakla(self):
        with mock.patch.object(Y, "kontrol_modeli_kalani", lambda gem, butce: 1 - gem.model_istek.get(HYDROGEN, 0)):
            rapor = self.calistir()
        self.assertEqual(sum(m == HYDROGEN for _, m, _ in self.giden), 1)
        self.assertEqual(sum(m == Y.OKUYUCU_MODEL for _, m, _ in self.giden), 8, "Lite okumaları tamamlanır")
        self.assertIn("kontrol modellerinin boş hakkı", rapor)

    def test_silinmis_video_atlanir_karari_engellemez(self):
        liste, sonuc = Y._oku(self.yol["liste"], {}), Y._oku(self.yol["sonuc"], {})
        liste["anlasan"][0]["video"] = "silinmis"
        sonuc["referans"]["silinmis:30"] = {"lite": 1.0, "kontrol": 1.0, "kontrol_modeli": FLASH}
        Y._yaz(self.yol["liste"], liste)
        Y._yaz(self.yol["sonuc"], sonuc)
        rapor = self.calistir()
        self.assertEqual(len(self.giden), 8)
        self.assertIn("silinmis:30: video açılamadı", rapor)
        self.assertNotIn("Karar için erken", rapor)

    def test_gun_doluysa_istek_atilmaz(self):
        Y._yaz(self.yol["butce"], {"tarih": Y.kota_gunu(), "istek": Y.GUNLUK_ISTEK})
        self.calistir()
        self.assertEqual(self.giden, [])

    def test_gecici_hata_kaydedilmez_sonra_yeniden_denenir(self):
        self.hata = lambda v, m, y: TimeoutError("timed out") if v == "v3" and y else None
        self.calistir()
        self.assertEqual(set(self.sonuc["okumalar"]["v3:30"]), {"lite_varsayilan"})
        self.assertEqual(set(self.sonuc["okumalar"]["v4:30"]), {"lite_varsayilan", "lite_yuksek"})
        self.hata = lambda v, m, y: None
        self.calistir()
        self.assertEqual(self.giden, [("v3", Y.OKUYUCU_MODEL, True)])

    def test_kalibrasyona_girmez_video_bilgisi_saklanmaz(self):
        once = open(self.yol["olcumler"], "rb").read()
        self.fps = lambda v, m, y: 5
        self.calistir()
        self.assertEqual(open(self.yol["olcumler"], "rb").read(), once)
        metin = open(self.yol["sonuc"], encoding="utf-8").read()
        for yasak in ("GİZLİ", "2020-01-01"):
            self.assertNotIn(yasak, metin)
        kok = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        okuyan = [f"{k}/{a}" for k in ("arac", "motor", "site", "sunucu", "kalibrasyon")
                  for a in sorted(os.listdir(os.path.join(kok, k))) if a.endswith(".py")
                  and re.search(r"okuma_deneme(_sonuc)?\.json", open(os.path.join(kok, k, a), encoding="utf-8").read())]
        self.assertEqual(okuyan, ["arac/okuma_denemesi.py"], "hesaplar bu dosyaları okumaz")


def okuma(fps, **ek):
    return {"model": "m", "fps": fps, "avg": None, "an": 7, "an_okunan": 7 if fps else 0, "an_avg": 0, "token": 2000,
            "saniye": 120, "yanit_sn": 20.0, **ek}


class Ozet(unittest.TestCase):
    """anlaşan a: referans 100; ayrılan b: kontrol HIGH 100."""

    def veri(self, anlasan, ayrilan, kontrol=100):
        b = {"bas": 30, "oyun_id": 1, "gpu": "Kart", "ayar": "ultra"}
        liste = {"ayrilan": [{"video": "b", **b}], "anlasan": [{"video": "a", **b}]}
        return liste, {"referans": {x + ":30": {"lite": 150.0, "kontrol": 100.0, "kontrol_modeli": FLASH} for x in "ab"},
                       "kesitler": {"a:30": [85, 205], "b:30": [85, 205]},
                       "okumalar": {"a:30": {"lite_varsayilan": okuma(anlasan[0]), "lite_yuksek": okuma(anlasan[1])},
                                    "b:30": {"lite_varsayilan": okuma(ayrilan[0]), "lite_yuksek": okuma(ayrilan[1]),
                                             "kontrol_yuksek": okuma(kontrol)}}}

    def test_karar_kurali(self):
        for anlasan, ayrilan, ac in (((102, 102), (130, 110), True), ((102, 101), (130, 110), True),
                                     ((102, 103), (130, 110), False), ((102, 102), (130, 130), False),
                                     ((102, 102), (110, 130), False)):
            self.assertEqual(D.karar(*self.veri(anlasan, ayrilan))[0], ac, (anlasan, ayrilan))

    def test_eksik_okumada_karar_verilmez(self):
        liste, sonuc = self.veri((102, 102), (130, 110))
        del sonuc["okumalar"]["b:30"]["kontrol_yuksek"]
        self.assertIsNone(D.karar(liste, sonuc)[0])

    def test_tablo_ve_en_cok_degisenler(self):
        metin = D.ozet(*self.veri((102, 101), (130, 110)))
        self.assertIn("| Anlaşan 1: Lite'ın referanstan ortanca sapması | %2,0 | %1,0 |", metin)
        self.assertIn("| Ayrılan 1: Lite'ın kontrol modelinden (HIGH) ortanca farkı | %30,0 | %10,0 |", metin)
        self.assertIn("kayıttaki eski fark: %50,0", metin)
        degisen = metin.split("En çok değişen")[1]
        self.assertLess(degisen.index("https://youtu.be/b?t=85"), degisen.index("https://youtu.be/a?t=85"))

    def test_yalniz_birinde_okunan_bolum_en_cok_degisendir(self):
        liste, sonuc = self.veri((102, None), (130, 110))
        degisen = D.ozet(liste, sonuc).split("En çok değişen")[1]
        self.assertLess(degisen.index("youtu.be/a"), degisen.index("youtu.be/b"))


class Is(unittest.TestCase):
    def test_yalniz_elle_baslar_gunluk_okumayla_ayni_anda_calismaz(self):
        klasor = os.path.join(Y.KOK, ".github", "workflows")
        oku = lambda ad: open(os.path.join(klasor, ad), encoding="utf-8").read()
        deneme, gunluk = oku("okuma_denemesi.yml"), oku("youtube_fps.yml")
        self.assertIn("\nname: Okuma denemesi\n", deneme)
        self.assertEqual(re.search(r"^on:\n((?:[ ].*\n)+)", deneme, re.M).group(1).split(), ["workflow_dispatch:"])
        grup = lambda m: re.search(r"^concurrency:\n  group: (\S+).*\n  cancel-in-progress: (\w+)", m, re.M).groups()
        self.assertEqual(grup(deneme), ("youtube-fps", "false"))
        self.assertEqual(grup(deneme), grup(gunluk))
        self.assertNotIn("olcumler.json", re.sub(r"#.*", "", deneme))


if __name__ == "__main__":
    unittest.main()
