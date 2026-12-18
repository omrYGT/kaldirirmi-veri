"""motor/rekabetci.py testleri: python motor/test_rekabetci.py"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rekabetci as R  # noqa: E402
import steam_etiket as E  # noqa: E402

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOS = {"ekle": set(), "cikar": set(), "kilit_belirsiz": set()}


class Kural(unittest.TestCase):
    def test_rekabet_etiketi_ve_tur_birlikte_gerekir(self):
        self.assertTrue(R.kural({"competitive", "fps"}))
        self.assertTrue(R.kural({"e_sports", "moba"}))
        self.assertTrue(R.kural({"competitive", "2d_fighter"}))
        self.assertTrue(R.kural({"competitive", "racing"}))
        self.assertTrue(R.kural({"competitive", "tactical", "shooter"}))
        # Tek başına rekabet etiketi ya da tür yetmez (Elden Ring, Rust: competitive + pvp; tek oyunculu FPS)
        self.assertFalse(R.kural({"competitive", "pvp", "open_world"}))
        self.assertFalse(R.kural({"fps", "shooter", "singleplayer"}))
        self.assertFalse(R.kural({"competitive", "tactical"}))   # taktik strateji
        self.assertFalse(R.kural(None))

    def test_steam_etiket_anahtarlariyla_uyumlu(self):
        # SteamSpy adları anahtar()'dan geçince kuraldaki adlarla eşleşir
        self.assertEqual({E.anahtar(x) for x in ("Competitive", "e-sports", "FPS", "MOBA", "2D Fighter",
                                                 "Hero Shooter", "Battle Royale")},
                         {"competitive", "e_sports", "fps", "moba", "2d_fighter", "hero_shooter", "battle_royale"})


class Liste(unittest.TestCase):
    def test_oncelik(self):
        liste = {"ekle": {1, 4}, "cikar": {2}, "kilit_belirsiz": {3, 4}}
        self.assertTrue(R.rekabetci_mi(1, set(), liste))                      # ekle etiketi yenerse
        self.assertFalse(R.rekabetci_mi(2, {"competitive", "fps"}, liste))     # cikar kuralı yener
        self.assertFalse(R.rekabetci_mi(3, {"competitive", "fighting"}, liste))  # kilit belirsiz: 60'ta kalsın
        self.assertFalse(R.rekabetci_mi(4, {"competitive", "fps"}, liste))     # kilit_belirsiz her şeyi yener
        self.assertTrue(R.rekabetci_mi(5, {"competitive", "fps"}, liste))      # listede yok: kural

    def test_dosya_yoksa_ya_da_bozuksa_bos(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(R.oku(os.path.join(d, "yok.json")), BOS)
            yol = os.path.join(d, "bozuk.json")
            with open(yol, "w", encoding="utf-8") as f:
                f.write("[1, 2")
            self.assertEqual(R.oku(yol), BOS)
            with open(yol, "w", encoding="utf-8") as f:
                json.dump({"ekle": {"730": "CS2", "x": "?"}, "cikar": [1]}, f)
            self.assertEqual(R.oku(yol), {"ekle": {730}, "cikar": set(), "kilit_belirsiz": set()})


class GercekListe(unittest.TestCase):
    """data/rekabetci.json: Ömer'in kararları (Faz 2B)."""

    @classmethod
    def setUpClass(cls):
        cls.liste = R.oku()
        with open(R.DOSYA, encoding="utf-8") as f:
            cls.ham = json.load(f)

    def test_kararlar(self):
        ekle, cikar, belirsiz = self.liste["ekle"], self.liste["cikar"], self.liste["kilit_belirsiz"]
        # "Eklenebilir" 5: Titanfall 2, NARAKA, Arena Breakout: Infinite, Zula, F1 25
        for appid in (1237970, 1203220, 2073620, 714210, 3059520):
            self.assertIn(appid, ekle)
        # Rekabetçi değil: Destiny 2, WoT Blitz, River City Melee, Awesomenauts
        for appid in (1085660, 444200, 763710, 204300):
            self.assertIn(appid, cikar)
        self.assertFalse(R.rekabetci_mi(1790600, {"competitive", "fighting"}, self.liste))  # Sparking! ZERO
        self.assertIn(1790600, belirsiz)
        self.assertFalse(ekle & cikar)
        self.assertFalse(belirsiz & ekle)

    def test_dovus_kilitleri(self):
        # Karar 8: rekabetçi dövüş oyunlarında 60 FPS kilidi yalnız PCGamingWiki'den doğrulananlarda
        with open(os.path.join(KOK, "data", "fps_kilidi.json"), encoding="utf-8") as f:
            kilit = json.load(f)
        dogrulanan_60 = (389730, 1778820, 678950, 1364780, 307780, 1971870, 627270, 45760, 383980, 245170)
        for appid in dogrulanan_60:
            self.assertEqual(kilit["kilitler"].get(str(appid)), 60, appid)
            self.assertTrue(kilit["notlar"].get(str(appid)), appid)
        # PCGW 120 fps = true: kilitsiz (Brawlhalla, KurtzPel, Undisputed)
        for appid in (291550, 844870, 1451190):
            self.assertNotIn(str(appid), kilit["kilitler"])

    def test_her_kayitta_ad_var(self):
        for bolum in ("ekle", "cikar", "kilit_belirsiz"):
            for appid, ad in self.ham.get(bolum, {}).items():
                self.assertTrue(isinstance(ad, str) and ad.strip(), (bolum, appid))


if __name__ == "__main__":
    unittest.main()
