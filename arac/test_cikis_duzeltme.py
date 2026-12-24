"""
Elle doğrulanmış çıkış tarihleri (data/cikis_duzeltme.json, motor/uygulama_verisi.py). Steam'in tarihini ezer, günlük iş
dosyaya dokunmaz. Ağa çıkılmaz.  python arac/test_cikis_duzeltme.py
"""
import contextlib
import datetime
import glob
import io
import json
import os
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KOK, "motor"))
import uygulama_verisi as U  # noqa: E402

DOSYA = "cikis_duzeltme.json"
DOGRU = {730: "2023-09-27", -1: "2020-06-02", -2: "2009-10-27", -3: "2017-09-26", -4: "2011-11-18",
         2357570: "2022-10-04", 1938090: "2022-11-16", 2933620: "2024-10-25", 3606480: "2025-11-14",
         3405690: "2025-09-26",
         # 24.12.2026, ikinci tur: tarihi hiç olmayan öteki oyunlar
         -5: "2020-09-28", -7: "2004-11-23", -8: "2023-04-26", -9: "2024-07-04", 252950: "2015-07-07",
         550900: "2006-12-17", 714210: "2015-02-20", 1030300: "2025-09-04", 1097150: "2020-08-04",
         1285190: "2025-09-12", 1449110: "2025-10-29", 1808500: "2025-10-30", 2073620: "2025-09-15",
         2073850: "2023-12-07", 2507950: "2024-12-05", 2807960: "2025-10-10", 3059520: "2025-05-30",
         3159330: "2025-03-20", 3321460: "2026-03-19", 3513350: "2024-05-23", 3527290: "2025-06-16",
         3764200: "2026-02-27", 3932890: "2025-11-15"}
# Boş kalır. Günü resmî kaynaktan doğrulanamadı: Roblox, Minecraft: Bedrock Edition, Knight Online (Steam'deki tarih
# Steam'e geliş günü), Infestation: The New Beginning. Bilerek boş: Minecraft'ın eski sürüm ve shader satırları.
BOS = {-6, -10, 389430, 226700, -11, -12, -13}


def oku(*p):
    with open(os.path.join(KOK, *p), encoding="utf-8") as f:
        return json.load(f)


class Secim(unittest.TestCase):
    def test_elle_yazilan_steam_tarihini_ezer(self):
        g = {"appid": 730, "cikis_tarihi": "21 Aug, 2012"}
        self.assertEqual(U.cikis_sec(g, {730: "2023-09-27"}), "2023-09-27")
        self.assertEqual(U.cikis_sec(dict(g, cikis="2012-08-21"), {730: "2023-09-27"}), "2023-09-27")

    def test_duzeltme_yoksa_eskisi_gibi(self):
        self.assertEqual(U.cikis_sec({"appid": 5, "cikis_tarihi": "21 Aug, 2012"}, {730: "2023-09-27"}), "2012-08-21")
        self.assertEqual(U.cikis_sec({"appid": 5, "cikis": "2020-01-02"}, {}), "2020-01-02")
        self.assertIsNone(U.cikis_sec({"appid": 5}, {}))


class Dosya(unittest.TestCase):
    def yaz(self, d, icerik):
        yol = os.path.join(d, DOSYA)
        with open(yol, "w", encoding="utf-8") as f:
            json.dump(icerik, f)
        return yol

    def test_dosya_yoksa_bos(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(U.elle_cikislar(os.path.join(d, DOSYA)), {})

    def test_bozuk_satir_atlanir_ve_yazilir(self):
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as c:
            yol = self.yaz(d, {"oyunlar": {"1": {"cikis": "2020-02-30"}, "2": {"cikis": "2020-02-03"}, "3": {},
                                           "4": {"cikis": "20200203"}}})
            self.assertEqual(U.elle_cikislar(yol), {2: "2020-02-03"})
        self.assertEqual(c.getvalue().count("UYARI"), 3)

    def test_gercek_dosya(self):
        kayit = oku("data", DOSYA)["oyunlar"]
        self.assertEqual(U.elle_cikislar(), DOGRU)
        self.assertEqual({int(a) for a in kayit}, set(DOGRU))   # bozuk satır yok
        for a, k in kayit.items():
            self.assertTrue(k["ad"], a)
            self.assertTrue(k["kaynak"].startswith("https://"), a)
            self.assertLessEqual(datetime.date.fromisoformat(k["cikis"]), datetime.date.today(), a)

    def test_hicbir_betik_dosyaya_dokunmaz(self):
        """Dosyanın adı yalnız onu okuyan uygulama_verisi.py'de geçer: günlük iş üstüne yazamaz."""
        gecen = set()
        for uzanti in ("*.py", "*.yml"):
            for yol in glob.glob(os.path.join(KOK, "**", uzanti), recursive=True) + \
                    glob.glob(os.path.join(KOK, ".github", "**", uzanti), recursive=True):
                with open(yol, encoding="utf-8") as f:
                    if DOSYA in f.read():
                        gecen.add(os.path.basename(yol))
        self.assertEqual(gecen, {"uygulama_verisi.py", os.path.basename(__file__)})


class Uretim(unittest.TestCase):
    def test_uretilen_listede_dogru_tarihler(self):
        with open(os.path.join(KOK, "data", DOSYA), "rb") as f:
            once = f.read()
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            U.main(d)
            with open(os.path.join(d, "oyunlar.json"), encoding="utf-8") as f:
                uretilen = {o["id"]: o.get("cikis") for o in json.load(f)}
        self.assertEqual({a: uretilen[a] for a in DOGRU}, DOGRU)
        self.assertEqual({a: uretilen[a] for a in BOS}, dict.fromkeys(BOS))
        self.assertEqual(uretilen[4465480], "2012-08-21")   # ayrı CS:GO kaydı kendi tarihinde kalır
        with open(os.path.join(KOK, "data", DOSYA), "rb") as f:
            self.assertEqual(f.read(), once)


if __name__ == "__main__":
    unittest.main()
