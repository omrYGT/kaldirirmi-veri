"""
arac/youtube_fps.py'nin akışını sahte YouTube ve Gemini ile test eder (ağ yok, kota harcanmaz).
Kontrol edilenler: arşivde sayfa sayfa gezme (en fazla 40 sayfa, işlenmişlere ayrıntı istenmez, yeterince video
okununca durma), 6'dan fazla bölümün sonraki istekte okunması, bölüm numarası kontrolü, 3 hatada kalıcı atlama,
Gemini sınırı dolunca yarım kalan videonun devam etmesi, işlemci seçimi, YAYGIN_BELLEK anahtarları.
Kullanım:  python arac/test_youtube_fps.py
"""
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
import youtube_fps as Y  # noqa: E402

KANAL = next(iter(Y.KANALLAR))
BASLIK = "RTX 3060 | Cyberpunk 2077 - 1080p Low, Medium, High, Ultra"   # gerçek listede: RTX 3060 12GB, 1091500
AYARLAR = ["Low", "Medium", "High", "Ultra"]


def video(vid, bolum_sayisi=4, baslik=BASLIK, aciklama_basi="CPU: AMD Ryzen 5 7600"):
    """bolum_sayisi kadar 1080p ölçeklemesiz bölüm (90 sn arayla) + bir 1440p bölüm (okunmamalı)."""
    satirlar = [aciklama_basi]
    t = 30
    for i in range(bolum_sayisi):
        satirlar.append(f"{t // 60}:{t % 60:02d} 1080p {AYARLAR[i % 4]}" + (f" (sahne {i // 4 + 1})" if i >= 4 else ""))
        t += 90
    satirlar.append(f"{t // 60}:{t % 60:02d} 1440p Ultra")
    sure = t + 90
    return {"id": vid, "snippet": {"title": baslik, "description": "\n".join(satirlar)},
            "contentDetails": {"duration": f"PT{sure // 60}M{sure % 60}S"}}


def video_bolumlu(vid, bolumler, sure, baslik=BASLIK):
    """bolumler: [(başlangıç sn, etiket), ...] — açıklamaya "m:ss etiket" satırları olarak yazılır."""
    satirlar = ["CPU: AMD Ryzen 5 7600"] + [f"{t // 60}:{t % 60:02d} {ad}" for t, ad in bolumler]
    return {"id": vid, "snippet": {"title": baslik, "description": "\n".join(satirlar)},
            "contentDetails": {"duration": f"PT{sure // 60}M{sure % 60}S"}}


def fpsli_cevap(*fps):
    """i. kesit için fps[i] (5 okuma)."""
    return lambda kesitler: {"bolumler": [{"bolum": i, "okumalar": [{"fps": fps[i]}] * 5}
                                          for i in range(len(kesitler))]}


class SahteYT(Y.YouTube):
    sayfalar, videolar = [], {}

    def __init__(self, anahtar):
        super().__init__(anahtar)
        self.sayfa_istekleri, self.detay_istekleri = [], []
        SahteYT.son = self

    def _get(self, yol, **p):
        self.birim += 1
        if yol == "playlistItems":
            i = int(p.get("pageToken") or 0)
            self.sayfa_istekleri.append(i)
            r = {"items": [{"contentDetails": {"videoId": v}} for v in self.sayfalar[i]]}
            if i + 1 < len(self.sayfalar):
                r["nextPageToken"] = str(i + 1)
            return r
        ids = p["id"].split(",")
        self.detay_istekleri.append(ids)
        return {"items": [self.videolar[v] for v in ids]}


def dogru_cevap(kesitler):
    """Her kesit için 5 okuma; FPS bölüm sırasıyla azalır."""
    return {"birden_fazla_gpu": False,
            "bolumler": [{"bolum": i, "okumalar": [{"t": 1, "fps": 120 - 10 * i}] * 5} for i in range(len(kesitler))]}


class SahteGemini(Y.Gemini):
    cevaplar = []   # sırayla: fonksiyon(kesitler) -> cevap, ya da fırlatılacak istisna

    def __init__(self, anahtar, model=None):
        self.anahtar, self.model, self.yedek = anahtar, "sahte", "sahte-yedek"
        self.gunluk_dolu, self.gonderilen, self.sure = set(), 0, 0
        self.istekler = []
        SahteGemini.son = self

    def _sor(self, video_id, istem, bas=None, son=None, kesitler=None):
        self.istekler.append((video_id, kesitler))
        c = self.cevaplar.pop(0) if self.cevaplar else dogru_cevap
        if isinstance(c, Exception):
            raise c
        return c(kesitler)


class Akis(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory()
        k = self.gecici.name
        self.yollar = {ad: os.path.join(k, ad + ".json") for ad in ("olcumler", "islenen", "butce", "hatalar")}
        for p in (mock.patch.object(Y, "OLCUMLER", self.yollar["olcumler"]),
                  mock.patch.object(Y, "ISLENEN", self.yollar["islenen"]),
                  mock.patch.object(Y, "BUTCE", self.yollar["butce"]),
                  mock.patch.object(Y, "HATALAR", self.yollar["hatalar"]),
                  mock.patch.object(Y, "YouTube", SahteYT), mock.patch.object(Y, "Gemini", SahteGemini),
                  mock.patch.dict(os.environ, {"YT_API_KEY": "sahte", "GEMINI_API_KEY": "sahte"})):
            p.start()
            self.addCleanup(p.stop)
        os.environ.pop("GITHUB_STEP_SUMMARY", None)
        SahteGemini.cevaplar = []

    def tearDown(self):
        self.gecici.cleanup()

    def calistir(self, adet=1):
        with contextlib.redirect_stdout(io.StringIO()) as cikti:
            Y.calistir(adet)
        self.rapor = cikti.getvalue()
        return SahteYT.son, SahteGemini.son

    def oku(self, ad, bos):
        return Y._oku(self.yollar[ad], bos)

    def test_sayfalama_yeterli_video_bulununca_durur(self):
        SahteYT.sayfalar = [["a1", "a2"], ["b1", "b2"], ["c1"]]
        SahteYT.videolar = {v: video(v) for p in SahteYT.sayfalar for v in p}
        Y._yaz(self.yollar["islenen"], ["a1", "a2"])
        yt, gem = self.calistir(adet=1)
        self.assertEqual(yt.sayfa_istekleri, [0, 1], "yeterli video bulununca sonraki sayfa istenmemeli")
        self.assertEqual(yt.detay_istekleri, [["b1", "b2"]], "işlenmiş videoların ayrıntısı istenmemeli")
        self.assertEqual(len(gem.istekler), 1)
        self.assertIn("b1", self.oku("islenen", []))

    def test_en_fazla_40_sayfa(self):
        SahteYT.sayfalar = [[f"v{i}"] for i in range(45)]
        SahteYT.videolar = {}
        Y._yaz(self.yollar["islenen"], [f"v{i}" for i in range(45)])
        yt, _ = self.calistir(adet=3)
        self.assertEqual(len(yt.sayfa_istekleri), Y.EN_FAZLA_SAYFA)
        self.assertEqual(yt.detay_istekleri, [])

    def test_yedi_bolum_iki_istekte_okunur(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v", bolum_sayisi=7)}
        _, gem = self.calistir()
        self.assertEqual([len(k) for _, k in gem.istekler], [6, 1], "1440p bölüm gönderilmemeli")
        self.assertIn("v", self.oku("islenen", []))

    def test_bolum_numarasi_bozuksa_reddedilir(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v")}
        bir_den = lambda k: {"bolumler": [{"bolum": i + 1, "okumalar": [{"fps": 60}] * 5} for i in range(len(k))]}
        SahteGemini.cevaplar = [bir_den]
        self.calistir()
        self.assertEqual(self.oku("olcumler", []), [])
        self.assertNotIn("v", self.oku("islenen", []))
        self.assertEqual(self.oku("hatalar", {})["v"]["sayi"], 1)

    def test_numara_hatasi_onceki_grubun_olcumlerini_de_atar(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v", bolum_sayisi=7)}
        SahteGemini.cevaplar = [dogru_cevap, lambda k: {"bolumler": []}]
        self.calistir()
        self.assertEqual(self.oku("olcumler", []), [])
        self.assertNotIn("v", self.oku("islenen", []))

    def test_uc_hatada_kalici_atlanir(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v", "w"]], {"v": video("v"), "w": video("w")}
        Y._yaz(self.yollar["hatalar"], {"v": {"sayi": 2, "son": "2026-12-01", "neden": "x"}})
        SahteGemini.cevaplar = [RuntimeError("bozuk cevap")]
        self.calistir(adet=1)
        self.assertEqual(self.oku("hatalar", {})["v"]["sayi"], 3)
        self.assertIn("kalıcı olarak atlanacak", self.rapor)
        yt, gem = self.calistir(adet=1)
        self.assertEqual(yt.detay_istekleri, [["w"]], "3 kez başarısız olan videonun ayrıntısı bile istenmemeli")
        self.assertEqual([v for v, _ in gem.istekler], ["w"])

    def test_basarili_okuma_hata_sayacini_siler(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v")}
        Y._yaz(self.yollar["hatalar"], {"v": {"sayi": 1, "son": "2026-12-01", "neden": "x"}})
        self.calistir()
        self.assertNotIn("v", self.oku("hatalar", {}))
        self.assertIn("v", self.oku("islenen", []))

    def test_sinir_dolunca_yarim_video_kaldigi_yerden_devam_eder(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v", bolum_sayisi=7)}
        SahteGemini.cevaplar = [dogru_cevap, Y.LimitDoldu("GenerateRequestsPerDay (limit 20)")]
        self.calistir()
        olcumler = self.oku("olcumler", [])
        self.assertTrue(olcumler, "ilk grubun ölçümleri kalmalı")
        self.assertNotIn("v", self.oku("islenen", []))
        self.assertNotIn("v", self.oku("hatalar", {}), "sınır dolması videonun hatası sayılmaz")
        _, gem = self.calistir()
        olculen = {k["bas"] for k in olcumler}
        uygun = [b for b in Y.bolumleri_ayir(SahteYT.videolar["v"]["snippet"]["description"], 9999)
                 if Y.kalibrasyona_yarar(b)]
        beklenen = [Y.kesit(b) for b in uygun if b["bas"] not in olculen]
        self.assertEqual(gem.istekler[0][1], beklenen, "sadece ölçülmemiş bölümler okunmalı")
        self.assertIn("v", self.oku("islenen", []))

    def test_kenar_yumusatmada_taa_secilir(self):
        """Aynı 1080p Ultra üç kez: FXAA en yüksek FPS'li olsa da TAA'lı ölçüm kalmalı."""
        v = video_bolumlu("v", [(30, "1080p Ultra / TAA"), (150, "1080p Ultra / FXAA"), (270, "1080p Ultra / DLAA")], 400)
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": v}
        SahteGemini.cevaplar = [fpsli_cevap(50, 70, 60)]
        self.calistir()
        olcumler = self.oku("olcumler", [])
        self.assertEqual([(k["bas"], k["kenar"], k["fps"]) for k in olcumler], [(30, "varsayilan", 50.0)])

    def test_30_saniyeden_kisa_bolum_gonderilmez(self):
        v = video_bolumlu("v", [(30, "1080p Low"), (120, "1080p Medium"), (145, "1080p High"), (235, "1440p Ultra")], 300)
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": v}
        _, gem = self.calistir()
        self.assertEqual(gem.istekler[0][1], [(35, 120), (150, 235)], "25 sn'lik Medium gönderilmemeli")

    def test_sadece_kisa_bolumu_olan_video_istek_harcamaz(self):
        v = video_bolumlu("v", [(30, "1080p Low"), (55, "1080p High"), (80, "1440p Ultra")], 300)
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": v}
        _, gem = self.calistir()
        self.assertEqual(gem.istekler, [])
        self.assertIn("v", self.oku("islenen", []))

    def test_geminin_buldugu_kisa_bolumun_olcumu_tutulmaz(self):
        v = video_bolumlu("v", [], 600)   # açıklamada bölüm listesi yok: Gemini bölümleri kendisi bulur
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": v}
        okuma = [{"fps": 60}] * 5
        SahteGemini.cevaplar = [lambda k: {"bolumler": [
            {"bas": 30, "son": 200, "etiket": "1080p Ultra", "okumalar": okuma},
            {"bas": 210, "son": 230, "etiket": "1080p High", "okumalar": okuma}]}]
        _, gem = self.calistir()
        self.assertEqual(gem.istekler[0][1], None, "bütün video tek istekte")
        self.assertEqual([k["bas"] for k in self.oku("olcumler", [])], [30])

    def test_1080p_bolumu_olmayan_video_istek_harcamaz(self):
        v = video("v", bolum_sayisi=0)
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": v}
        _, gem = self.calistir()
        self.assertEqual(gem.istekler, [])
        self.assertIn("v", self.oku("islenen", []))


class KenarYumusatma(unittest.TestCase):
    def test_etiket(self):
        beklenen = {
            "1080p Ultra": ("varsayilan", "kapali"), "1080p Ultra / TAA": ("varsayilan", "kapali"),
            "1080p Ultra / DLAA": ("dlaa", "kapali"), "1080p Ultra FSR Native AA": ("dlaa", "kapali"),
            "1080p Ultra FSR 3.1 Native AA": ("dlaa", "kapali"), "1080p High XeSS Native AA": ("dlaa", "kapali"),
            "1080p Ultra / FXAA": ("fxaa", "kapali"), "1080p Ultra + SMAA": ("fxaa", "kapali"),
            "1080p Ultra FSR Quality": ("varsayilan", "kalite"), "1080p Ultra DLSS Balanced": ("varsayilan", "dengeli"),
        }
        for metin, (kenar, olc) in beklenen.items():
            e = Y.bolum_etiketi(metin)
            self.assertEqual((e["kenar"], e["olcekleme"]), (kenar, olc), metin)
        self.assertTrue(Y.kalibrasyona_yarar(Y.bolum_etiketi("1080p Ultra FSR Native AA")), "Native AA ölçekleme değil")
        for metin in ("1080p Ultra + MSAA", "1080p Ultra 4x SSAA"):
            self.assertIsNone(Y.bolum_etiketi(metin), metin)

    def test_tekillestir_sirasi(self):
        def k(bas, kenar, fps):
            d = {"video": "v", "bas": bas, "cozunurluk": 1080, "ayar": "ultra", "olcekleme": "kapali",
                 "olcekleyici": None, "fg": False, "rt": False, "dlss5": False, "fps": fps}
            if kenar:
                d["kenar"] = kenar
            return d

        def secilen(*kayitlar):
            sonuc = Y.tekillestir(list(kayitlar))
            self.assertEqual(len(sonuc), 1)
            return sonuc[0]["bas"]

        self.assertEqual(secilen(k(1, "fxaa", 90), k(2, "dlaa", 80), k(3, "varsayilan", 70)), 3)
        self.assertEqual(secilen(k(1, "fxaa", 90), k(2, "dlaa", 80)), 2)
        self.assertEqual(secilen(k(1, "fxaa", 90)), 1)
        self.assertEqual(secilen(k(1, "varsayilan", 60), k(2, "varsayilan", 65)), 2, "aynı sınıfta en yüksek FPS")
        self.assertEqual(secilen(k(1, None, 60), k(2, "fxaa", 90)), 1, "kenar alanı olmayan eski kayıt varsayılan")


class Parcalar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        kok = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cls.oyunlar = json.load(open(os.path.join(kok, "yayin", "oyunlar.json"), encoding="utf-8"))
        cls.parcalar = json.load(open(os.path.join(kok, "yayin", "parcalar.json"), encoding="utf-8"))
        cls.esl = Y.Eslestirici(cls.oyunlar, cls.parcalar)

    def plan(self, aciklama_basi):
        return Y.video_plani(video("v", aciklama_basi=aciklama_basi), KANAL, self.esl, set())

    def test_islemci(self):
        self.assertEqual(self.plan("CPU: AMD Ryzen 5 7600")["cpu"], "AMD Ryzen 5 7600")
        self.assertEqual(self.plan("Test sistemi")["cpu"], Y.KANAL_ISLEMCI[KANAL], "hiç yazmıyorsa varsayılan")
        p = self.plan("CPU: Ryzen 9 9999XYZ")
        self.assertIsNone(p["cpu"], "yazıyor ama tanınmıyorsa boş kalmalı")
        self.assertEqual(p["cpu_ham"], "Ryzen 9 9999XYZ")

    def test_numaralar_tamam(self):
        c = lambda *n: {"bolumler": [{"bolum": x} for x in n]}
        self.assertTrue(Y.numaralar_tamam(c(0, 1, 2), 3))
        self.assertTrue(Y.numaralar_tamam(c(2, 0, 1), 3))
        self.assertTrue(Y.numaralar_tamam(c("0", "1"), 2))
        for yanlis in (c(1, 2, 3), c(0, 0, 1), c(0, 1), c(0, 1, 2, 3), c(True, 0), c(0.0, 1), c()):
            self.assertFalse(Y.numaralar_tamam(yanlis, 3), yanlis)
        self.assertFalse(Y.numaralar_tamam({"bolumler": [{"okumalar": []}]}, 1))
        self.assertFalse(Y.numaralar_tamam({"bolumler": ["0"]}, 1))

    def test_yaygin_bellek_anahtarlari_eslesir(self):
        """Her YAYGIN_BELLEK anahtarı gpu_basliktan'ın ürettiği bir kart adına (bellek eki atılmış) karşılık gelmeli."""
        bazlar = {re.sub(r" \d+ ?gb$", "", re.sub(r"\s+", " ", re.sub(r"\blaptop\b", " ", Y._parca_normal(g["ad"]))).strip())
                  for g in self.parcalar["gpu"]}
        self.assertFalse([k for k in Y.YAYGIN_BELLEK if k not in bazlar])


if __name__ == "__main__":
    unittest.main(verbosity=2)
