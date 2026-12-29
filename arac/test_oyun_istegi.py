"""
Hızlı oyun isteği işinin testleri (arac/oyun_istegi.py, .github/workflows/oyun_istegi.yml).
Ağa çıkılmaz (Supabase ve Steam yanıtları sahte). Kullanım:  python arac/test_oyun_istegi.py
"""
import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KOK, "arac"))
import gunluk as G  # noqa: E402
import oyun_istegi  # noqa: E402
from oyun_adi import ozet  # noqa: E402


def detay(appid, ad, gereksinim=True):
    ham = "GPU: RTX 3060" if gereksinim else ""
    return {"appid": appid, "ad": ad, "inceleme": 5, "turler": ["Action"],
            "gereksinim": {"minimum": {"ham": ham}, "onerilen": {"ham": ""}}}


class OyunIstegi(unittest.TestCase):
    def setUp(self):
        self.klasor = tempfile.TemporaryDirectory()
        k = self.klasor.name
        os.makedirs(os.path.join(k, "data"))
        os.makedirs(os.path.join(k, "yayin"))
        G.yaz(os.path.join(k, "data", "oyunlar.json"), [{"appid": 100, "ad": "Listede", "turler": ["Action"]}])
        G.yaz(os.path.join(k, "data", "gunluk_atlanan.json"), {"300": {"neden": "gereksinim_yok", "tarih": "2026-12-01"}})
        G.yaz(os.path.join(k, "yayin", "surum.json"), {"surum": 2026120100})
        self.yamalar = [
            mock.patch.multiple(G, DATA=os.path.join(k, "data"), YAYIN=os.path.join(k, "yayin"),
                                GUNLUK=os.path.join(k, "data", "gunluk_oyunlar.json"),
                                ATLANAN=os.path.join(k, "data", "gunluk_atlanan.json"),
                                ISTEKLER=os.path.join(k, "data", "oyun_istekleri.json"),
                                YOUTUBE_ISTEKLER=os.path.join(k, "data", "youtube", "oyun_istekleri.json"),
                                BEKLEME=0),
            # Uzun adımlar bu işte hiç çağrılmamalı
            mock.patch.object(G.haberler, "uret", side_effect=AssertionError("haberler çalıştı")),
            mock.patch.object(G.kapak_duzelt, "calistir", side_effect=AssertionError("kapak çalıştı")),
            mock.patch.object(G.steam_ek, "guncelle", side_effect=AssertionError("steam_ek çalıştı")),
            mock.patch.object(G.topluluk_kalibrasyon, "calistir", side_effect=AssertionError("kalibrasyon çalıştı")),
            mock.patch.object(G, "adaylar", side_effect=AssertionError("yeni oyun taraması çalıştı")),
            # Steam içerik notu: temiz (kuralın testleri test_yetiskin.py'de)
            mock.patch.object(G.yetiskin, "bilgi", return_value={"numaralar": set(), "etiketler": [], "ekler": []}),
        ]
        for y in self.yamalar:
            y.start()
        self.uretilen = []

        def uret(kalibrasyon_sonra=False):
            self.uretilen.append(kalibrasyon_sonra)
            if kalibrasyon_sonra:
                G.yaz(os.path.join(G.YAYIN, "surum.json"), {"surum": 2026120599})

        self.liste = mock.patch.object(G, "oyun_listesini_yaz", side_effect=uret)
        self.liste.start()

    def tearDown(self):
        self.liste.stop()
        for y in reversed(self.yamalar):
            y.stop()
        self.klasor.cleanup()

    def calistir(self, istekler, steam_arama, detaylar, **k):
        """istekler: Supabase özeti; steam_arama: {metin: [(id, ad)]}; detaylar: {appid: detay}"""
        def supabase(fonksiyon, govde):
            self.assertEqual(fonksiyon, "oyun_istekleri_ozeti")
            return [{"metin": m, "kisi": 1} for m in istekler]

        def indir(url, **_):
            metin = re.search(r"term=([^&]+)", url).group(1)
            from urllib.parse import unquote
            return {"items": [{"type": "app", "id": i, "name": a} for i, a in steam_arama.get(unquote(metin), [])]}

        with mock.patch.object(G, "_supabase_cagir", side_effect=supabase), \
                mock.patch.object(G.S, "indir", side_effect=indir), \
                mock.patch.object(G.S, "oyun_sorgula", side_effect=lambda a, **_: (
                    ("tamam", detaylar[a]) if a in detaylar else ("cevapsiz", None))), \
                mock.patch.object(G.time, "sleep"):
            return oyun_istegi.calistir("2026-12-05", **k)

    def test_bekleyen_yoksa_liste_uretilmez(self):
        # Listede olan (100), atlanan (300) ve Steam'de bulunamayan istek: yapılacak bir şey yok
        s = self.calistir(["listede", "atlanan", "bulunmayan oyun"],
                          {"listede": [(100, "Listede")], "atlanan": [(300, "Atlanan")]}, {})
        self.assertEqual(s, {"bekleyen": [], "eklenen": [], "surum": None})
        self.assertEqual(self.uretilen, [])
        self.assertFalse(os.path.exists(G.GUNLUK))
        kayit = G.oku(G.ISTEKLER, {})
        self.assertEqual(kayit["zaten_var"], {ozet("listede"): 100})  # listede olan Steam'de aranmaz
        self.assertEqual(kayit["cozulen"], {ozet("atlanan"): 300})
        self.assertIn(ozet("bulunmayan oyun"), kayit["bulunamayan"])

    def test_istenen_oyun_eklenir_ve_liste_yenilenir(self):
        s = self.calistir(["yeni oyun", "gereksinimsiz"],
                          {"yeni oyun": [(200, "Yeni Oyun")], "gereksinimsiz": [(400, "Gereksinimsiz")]},
                          {200: detay(200, "Yeni Oyun"), 400: detay(400, "Gereksinimsiz", gereksinim=False)})
        self.assertEqual(s["bekleyen"], [200, 400])
        self.assertEqual(s["eklenen"], ["Yeni Oyun"])
        self.assertEqual(s["surum"], 2026120599)
        self.assertEqual(self.uretilen, [False, True])  # günlük işteki gibi iki tur
        gunluk = G.oku(G.GUNLUK, [])
        self.assertEqual([g["appid"] for g in gunluk], [200])
        self.assertEqual((gunluk[0]["kaynak"], gunluk[0]["eklenme"]), ("gunluk", "2026-12-05"))
        # Gereksinimi olmayan oyuna her çalıştırmada bakılmasın diye atlananlara yazılır
        self.assertEqual(G.oku(G.ATLANAN, {})["400"]["neden"], "gereksinim_yok")

        # İkinci çalıştırma: artık bekleyen yok
        self.uretilen.clear()
        s2 = self.calistir(["yeni oyun", "gereksinimsiz"], {}, {})
        self.assertEqual(s2["bekleyen"], [])
        self.assertEqual(self.uretilen, [])

    def test_sure_dolunca_kalanlar_sonraki_calistirmaya(self):
        # Süre: başlangıç + iki arama içinde; ilk oyun ayrıntısından önce doluyor
        zaman = iter([0, 0, 0])
        with mock.patch.object(G.time, "monotonic", side_effect=lambda: next(zaman, 1000)):
            s = self.calistir(["yeni oyun", "ikinci"], {"yeni oyun": [(200, "Yeni Oyun")], "ikinci": [(201, "Ikinci")]},
                              {200: detay(200, "Yeni Oyun"), 201: detay(201, "Ikinci")}, sure_siniri=60)
        self.assertEqual((s["bekleyen"], s["eklenen"]), ([200, 201], []))
        self.assertTrue(G.ISTEK_RAPORU["sure_doldu"])
        self.assertEqual(self.uretilen, [])
        self.assertNotIn("200", G.oku(G.ATLANAN, {}))  # atlanmadı: sonraki çalıştırmada bakılır
        # Sonraki çalıştırma (süre yeterli): ikisi de eklenir
        s = self.calistir(["yeni oyun", "ikinci"], {}, {200: detay(200, "Yeni Oyun"), 201: detay(201, "Ikinci")})
        self.assertEqual(s["eklenen"], ["Yeni Oyun", "Ikinci"])
        self.assertFalse(G.ISTEK_RAPORU["sure_doldu"])

    def test_supabase_ulasilamazsa_bir_sey_yapilmaz(self):
        with mock.patch.object(G, "_supabase_cagir", return_value=None):
            s = oyun_istegi.calistir("2026-12-05")
        self.assertEqual(s["eklenen"], [])
        self.assertEqual(self.uretilen, [])


class Workflow(unittest.TestCase):
    def oku(self, ad):
        with open(os.path.join(KOK, ".github", "workflows", ad), encoding="utf-8") as f:
            return f.read()

    def test_tetikler_ve_ortak_concurrency(self):
        w = self.oku("oyun_istegi.yml")
        self.assertRegex(w, r"repository_dispatch:\s*\n\s*types: \[oyun_istegi\]")
        self.assertIn("workflow_dispatch:", w)
        grup = re.compile(r"concurrency:\s*\n\s*group: (\S+)")
        self.assertEqual(grup.search(w).group(1), grup.search(self.oku("gunluk.yml")).group(1))
        self.assertIn("cancel-in-progress: false", w)
        self.assertIn("python arac/oyun_istegi.py", w)
        # Steam süre sınırı + son isteğin yeniden denemeleri (~5 dk) + liste üretimi işin süresine sığmalı
        dakika = int(re.search(r"timeout-minutes: (\d+)", w).group(1))
        self.assertGreaterEqual(dakika * 60, oyun_istegi.SURE_SINIRI + 8 * 60)
        # Uzun adımların anahtarları bu işe verilmez
        for gizli in ("DEEPL_KEY", "YT_API_KEY", "GEMINI_API_KEY"):
            self.assertNotIn(gizli, w)


if __name__ == "__main__":
    unittest.main()
