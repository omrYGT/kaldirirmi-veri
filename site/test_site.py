"""site/uret.py: işaretsiz adresler, eski adres yönlendirmesi, lastmod. python site/test_site.py"""
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import uret  # noqa: E402

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def kucuk_site(cikti, bugun="2026-12-12", oyun_sayisi=25):
    s = uret.Site(cikti)
    bf = next(o for o in s.oyunlar if o["id"] == 2807960)
    s.oyunlar = [o for o in s.oyunlar[:oyun_sayisi] if o is not bf] + [bf]
    s.kartlar = s.kartlar[:2]
    s.bugun = bugun
    return s


class Slug(unittest.TestCase):
    def test_isaretsiz(self):
        self.assertEqual(uret.slug("Battlefield™ 6"), "battlefield-6")
        self.assertEqual(uret.slug("Call of Duty®: Warzone™"), "call-of-duty-warzone")
        self.assertEqual(uret.slug("Kingdom Rush  - Tower Defense"), "kingdom-rush-tower-defense")
        self.assertEqual(uret.slug("Pokémon & Ödül"), "pokemon-and-odul")

    def test_eski_adres_dosyasi(self):
        veri = json.load(open(os.path.join(KOK, "data", "site_eski_adresler.json"), encoding="utf-8"))["oyun"]
        self.assertEqual(veri["battlefieldtm-6"], 2807960)
        self.assertEqual(veri["call-of-duty-warzonetm"], 1938090)
        self.assertTrue(all("tm" in s for s in veri))


class Uretim(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d)

    def test_yonlendirme_ve_site_haritasi(self):
        cikti = os.path.join(self.d, "s")
        s = kucuk_site(cikti)
        s.uret(onceki_okuyucu=lambda: {})
        eski = os.path.join(cikti, "oyun", "battlefieldtm-6", "index.html")
        sayfa = open(eski, encoding="utf-8").read()
        hedef = f"{s.url}/oyun/battlefield-6/"
        self.assertIn(f'<link rel="canonical" href="{hedef}">', sayfa)
        self.assertIn(f'<meta http-equiv="refresh" content="0; url={hedef}">', sayfa)
        en = open(os.path.join(cikti, "en", "game", "battlefieldtm-6", "index.html"), encoding="utf-8").read()
        self.assertIn(f"{s.url}/en/game/battlefield-6/", en)
        self.assertTrue(os.path.exists(os.path.join(cikti, "oyun", "battlefield-6", "index.html")))
        harita = open(os.path.join(cikti, "sitemap.xml"), encoding="utf-8").read()
        self.assertIn("/oyun/battlefield-6/", harita)
        self.assertNotIn("battlefieldtm", harita)                  # haritada yalnız yeni adresler
        # listede olmayan oyunun eski adresine yönlendirme yazılmaz
        idler = {o["id"] for o in s.oyunlar}
        for eski_adres, oyun_id in s.eski_adresler().items():
            var = os.path.exists(os.path.join(cikti, "oyun", eski_adres, "index.html"))
            self.assertEqual(var, oyun_id in idler, eski_adres)
        self.assertEqual(s.yonlendirme, sum(1 for i in s.eski_adresler().values() if i in idler))

    def test_lastmod_icerik_degismediyse_korunur(self):
        c1 = os.path.join(self.d, "s1")
        s1 = kucuk_site(c1, "2026-12-01")
        s1.uret(onceki_okuyucu=lambda: (_ for _ in ()).throw(OSError("ilk yayın")))
        durum1 = json.load(open(os.path.join(c1, "sayfa_durum.json")))
        self.assertTrue(durum1)
        self.assertEqual({v["t"] for v in durum1.values()}, {"2026-12-01"})
        # ertesi gün: aynı veri, bir oyunun verisi değişti
        c2 = os.path.join(self.d, "s2")
        s2 = kucuk_site(c2, "2026-12-02")
        degisen = s2.oyunlar[3]
        degisen["minYazi"] = dict(degisen.get("minYazi") or {}, islemci="Farklı işlemci 9000")
        s2.uret(onceki_okuyucu=lambda: durum1)
        harita = open(os.path.join(c2, "sitemap.xml"), encoding="utf-8").read()
        tarihler = dict(re.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", harita))
        yeni = {u for u, t in tarihler.items() if t == "2026-12-02"}
        self.assertEqual(yeni, {f"{s2.url}/oyun/{degisen['_slug']}/", f"{s2.url}/en/game/{degisen['_slug']}/"})
        self.assertEqual(json.load(open(os.path.join(c2, "sayfa_durum.json")))[
            f"{s2.taban}/oyun/{degisen['_slug']}/"]["t"], "2026-12-02")
        # alt bilgideki tarih farklı olsa da özet aynı
        self.assertIn("2026-12-02", open(os.path.join(c2, "oyun", s2.oyunlar[0]["_slug"], "index.html"),
                                         encoding="utf-8").read())

    def test_bozuk_onceki_durum(self):
        s = kucuk_site(os.path.join(self.d, "s"))
        s.ozetler = {"/a/": "h1", "/b/": "h2", "/c/": "h3"}
        lm = s.lastmod_hesapla({"/a/": {"h": "h1", "t": "2026-11-01"}, "/b/": {"h": "h1", "t": "2026-11-01"},
                                "/c/": {"h": "h3", "t": "2099-01-01"}})
        self.assertEqual(lm, {"/a/": "2026-11-01", "/b/": "2026-12-12", "/c/": "2026-12-12"})
        self.assertEqual(s.onceki_durum(lambda: ["liste"]), {})


if __name__ == "__main__":
    unittest.main()
