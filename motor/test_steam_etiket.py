"""motor/steam_etiket.py testleri: python motor/test_steam_etiket.py"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import steam_etiket as E  # noqa: E402

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Gerçek SteamSpy appdetails yanıtından (Counter-Strike 2, 2026-12-12) kısaltılmış
CS2 = {"appid": 730, "name": "Counter-Strike 2",
       "tags": {"FPS": 92915, "Shooter": 66801, "Multiplayer": 63697, "Competitive": 54559, "Action": 48314,
                "Team-Based": 47182, "e-sports": 44449, "Tactical": 42094, "First-Person": 40115, "PvP": 35174,
                "Online Co-Op": 34544, "Co-op": 30775, "Free to Play": 20000, "Great Soundtrack": 100}}


class Secim(unittest.TestCase):
    def test_anahtar(self):
        self.assertEqual(E.anahtar("Open World"), "open_world")
        self.assertEqual(E.anahtar("Souls-like"), "souls_like")
        self.assertEqual(E.anahtar("Rock'n'Roll & Metal"), "rocknroll_and_metal")
        self.assertEqual(E.anahtar("e-sports"), "e_sports")

    def test_kara_liste_ve_ilk_8(self):
        s = E.secilen(E.yanit_etiketleri(CS2))
        self.assertEqual(s, ["fps", "shooter", "competitive", "team_based", "e_sports", "tactical",
                             "first_person", "pvp"])
        for genel in ("singleplayer", "multiplayer", "great_soundtrack", "free_to_play", "action"):
            self.assertNotIn(genel, s)

    def test_buyuk_kucuk_harf_ve_tekrar(self):
        self.assertEqual(E.secilen(["free to play", "RPG", "rpg", "Open World"]), ["rpg", "open_world"])

    def test_yanit_cozumleme(self):
        self.assertEqual(E.yanit_etiketleri({"appid": 1, "tags": []}), [])   # etiketsiz oyun
        self.assertIsNone(E.yanit_etiketleri(None))
        self.assertIsNone(E.yanit_etiketleri({"appid": 1}))
        self.assertIsNone(E.yanit_etiketleri({"tags": "x"}))
        # oy sayısına göre sıralar; en fazla SAKLANAN tane
        t = {f"T{i}": i for i in range(30)}
        r = E.yanit_etiketleri({"tags": t})
        self.assertEqual(len(r), E.SAKLANAN)
        self.assertEqual(r[0], "T29")


class Guncelleme(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.yol = os.path.join(self.d, "steam_etiket.json")
        self.istenen = []
        self.beklemeler = []

    def indir(self, url):
        self.istenen.append(int(url.rsplit("=", 1)[1]))
        return {"tags": {"Racing": 10, "Singleplayer": 5}} if not url.endswith("=13") else None

    def calistir(self, idler, bugun="2026-12-12", **k):
        return E.guncelle(idler, bugun, self.indir, yol=self.yol, bekle=self.beklemeler.append, **k)

    def test_steam_disi_sorulmaz_ve_bekleme(self):
        s = self.calistir([-1, 0, 11, 12, 11])
        self.assertEqual(self.istenen, [11, 12])
        self.assertEqual(self.beklemeler, [E.BEKLEME])          # istekler arasında, saniyede en fazla 1
        self.assertGreaterEqual(E.BEKLEME, 1.0)
        self.assertEqual(s, {"sorulan": 2, "yeni": 2, "hata": 0, "bekleyen": 0})
        self.assertEqual(E.etiketler(self.yol), {"11": ["racing"], "12": ["racing"]})

    def test_gunluk_sinir_iki_calistirmada_ortak(self):
        s1 = self.calistir([1, 2, 3, 4, 5], en_fazla=3)
        self.assertEqual((s1["yeni"], s1["bekleyen"]), (3, 2))
        s2 = self.calistir([1, 2, 3, 4, 5], en_fazla=3)        # aynı gün ikinci çalıştırma: hak bitti
        self.assertEqual((s2["sorulan"], s2["bekleyen"]), (0, 2))
        s3 = self.calistir([1, 2, 3, 4, 5], bugun="2026-12-13", en_fazla=3)
        self.assertEqual((s3["yeni"], s3["bekleyen"]), (2, 0))
        self.assertEqual(self.istenen, [1, 2, 3, 4, 5])

    def test_hata_yazilmaz_yarin_yeniden(self):
        s = self.calistir([13, 14])
        self.assertEqual((s["hata"], s["yeni"], s["bekleyen"]), (1, 1, 1))
        self.assertNotIn("13", E.oku(self.yol)["oyunlar"])

    def test_30_gun_onbellek_ve_once_yeniler(self):
        self.calistir([1, 2], bugun="2026-11-01")
        self.calistir([2], bugun="2026-11-05")                 # 2 sorulmadı (yaşı 4 gün)
        self.istenen.clear()
        v = E.oku(self.yol)
        v["oyunlar"]["2"]["tarih"] = "2026-10-20"              # 2 daha eski
        E.yaz(v, self.yol)
        self.calistir([1, 2, 9], bugun="2026-11-29")           # 1: 28 gün -> sorulmaz
        self.assertEqual(self.istenen, [9, 2])
        self.istenen.clear()
        self.calistir([1, 2, 9], bugun="2026-12-01")           # 1: 30 gün
        self.assertEqual(self.istenen, [1])

    def test_bos_etiket_7_gunde_dolu_30_gunde(self):
        v = E.oku(self.yol)
        v["oyunlar"] = {"1": {"tarih": "2026-12-01", "etiket": []}, "2": {"tarih": "2026-12-01", "etiket": ["RPG"]}}
        E.yaz(v, self.yol)
        self.calistir([1, 2], bugun="2026-12-07")              # 6 gün: ikisi de sorulmaz
        self.assertEqual(self.istenen, [])
        self.calistir([1, 2], bugun="2026-12-08")              # 7 gün: sadece boş olan
        self.assertEqual(self.istenen, [1])

    def test_sure_siniri(self):
        zaman = iter(range(0, 1000, 100))
        s = E.guncelle([1, 2, 3, 4], "2026-12-12", self.indir, yol=self.yol, bekle=lambda _: None,
                       saat=lambda: next(zaman), sure_siniri=250)
        self.assertEqual(s["sorulan"], 2)


class ElleVeYayin(unittest.TestCase):
    def test_steam_disi_oyunlarin_elle_etiketi_var(self):
        elle = json.load(open(os.path.join(KOK, "data", "elle_oyunlar.json"), encoding="utf-8"))
        for g in elle:
            if g["appid"] < 0:
                self.assertEqual(len(E.secilen(g.get("etiket"))), 8, g["ad"])

    def test_yayin_alani(self):
        oyunlar = json.load(open(os.path.join(KOK, "yayin", "oyunlar.json"), encoding="utf-8"))
        val = next(o for o in oyunlar if o["id"] == -1)
        self.assertEqual(val["etiket"][:3], ["fps", "shooter", "tactical"])
        for o in oyunlar:
            if "etiket" in o:
                self.assertTrue(1 <= len(o["etiket"]) <= 8)
                self.assertTrue(all(isinstance(t, str) and t == E.anahtar(t) for t in o["etiket"]))


if __name__ == "__main__":
    unittest.main()
