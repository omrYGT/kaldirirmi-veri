"""
Kart özelliği (motor/kart_ozellik.py): data/kart_ozellik.json, data/kart_fiyat.json, parcalar.json alanları.
Kullanım:  python motor/test_kart_ozellik.py
"""
import contextlib
import datetime
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

BURASI = os.path.dirname(os.path.abspath(__file__))
KOK = os.path.dirname(BURASI)
sys.path.insert(0, BURASI)
import kart_ozellik  # noqa: E402
import parca_uret  # noqa: E402
import uygulama_verisi  # noqa: E402

YENI = ("tdp", "psu", "pcie", "surucu", "teknoloji", "fiyat")
GUNCEL = parca_uret.GUNCEL_GPU


def oku(*yol):
    with open(os.path.join(KOK, *yol), encoding="utf-8") as f:
        return json.load(f)


def yaz_json(yol, veri):
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(veri, f)


class Kaynak(unittest.TestCase):
    def test_kart_ozellik_elle_ve_kaynakli(self):
        d = oku("data", "kart_ozellik.json")
        self.assertEqual(len(d["kartlar"]), 73)
        liste = {g["ad"] for g in parca_uret.gpular()}
        self.assertEqual(set(d["kartlar"]) - liste, set())
        for ad, k in d["kartlar"].items():
            self.assertNotIn(None, k.values(), ad)
            self.assertTrue(k.get("kaynak", "").startswith("http"), ad)
            self.assertEqual(k.get("tarih"), "2027-01-01", ad)
            if "pcie" in k:
                self.assertRegex(k["pcie"], r"^\d+\.0 x\d+$", ad)
            if "surucu" in k:
                self.assertIn(k["surucu"], ("guncel", "guvenlik"), ad)
        self.assertEqual({k["seri"] for k in d["teknoloji"]},
                         {"RTX 50", "RTX 40", "RTX 30", "RTX 20", "RX 9000", "RX 7000", "RX 6000", "RX 5000",
                          "Arc A", "Arc B"})

    def test_fiyat_dosyasi_bos(self):
        d = oku("data", "kart_fiyat.json")
        self.assertEqual(d["fiyatlar"], {})
        self.assertIn("_aciklama", d)

    def test_fiyat_adresi_izinli_ve_izinsiz(self):
        self.assertTrue(kart_ozellik.fiyat_adresi_gecerli("https://www.vatanbilgisayar.com/rtx-5060"))
        self.assertTrue(kart_ozellik.fiyat_adresi_gecerli("https://vatanbilgisayar.com/rtx-5060"))
        self.assertTrue(kart_ozellik.fiyat_adresi_gecerli("https://www.mediamarkt.com.tr/tr/product/x"))
        self.assertTrue(kart_ozellik.fiyat_adresi_gecerli("https://www.teknosa.com/urun"))
        self.assertTrue(kart_ozellik.fiyat_adresi_gecerli("https://www.itopya.com/urun"))
        self.assertTrue(kart_ozellik.fiyat_adresi_gecerli("https://www.incehesap.com/urun"))
        self.assertFalse(kart_ozellik.fiyat_adresi_gecerli("http://www.vatanbilgisayar.com/rtx-5060"))
        self.assertFalse(kart_ozellik.fiyat_adresi_gecerli("https://www.vatanbilgisayar.com/rtx-5060?utm=1"))
        self.assertFalse(kart_ozellik.fiyat_adresi_gecerli("https://www.amazon.com.tr/rtx-5060"))
        self.assertFalse(kart_ozellik.fiyat_adresi_gecerli("https://evil-vatanbilgisayar.com/x"))
        self.assertFalse(kart_ozellik.fiyat_adresi_gecerli("https://vatanbilgisayar.com.evil.com/x"))

    def test_guncel_21_kartta_tdp_var(self):
        d = oku("data", "kart_ozellik.json")["kartlar"]
        self.assertEqual(len(GUNCEL), 21)
        eksik = [ad for ad in sorted(GUNCEL) if "tdp" not in d.get(ad, {})]
        self.assertEqual(eksik, [])


class Uretim(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.gecici = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.gecici.cleanup)
        with contextlib.redirect_stdout(io.StringIO()):
            yol = parca_uret.yaz(cls.gecici.name, no_yol=os.path.join(cls.gecici.name, "no.json"))
        cls.parcalar = oku(yol)
        cls.gpu = {g["ad"]: g for g in cls.parcalar["gpu"]}

    def test_alanlar_yazilir(self):
        k = self.gpu["RTX 5060"]
        kaynak = oku("data", "kart_ozellik.json")["kartlar"]["RTX 5060"]
        self.assertEqual(k["tdp"], kaynak["tdp"])
        self.assertEqual(k["psu"], kaynak["psu"])
        self.assertEqual(k["surucu"], "guncel")
        self.assertEqual(k["teknoloji"], ["dlss", "kareUretimi", "cokluKareUretimi"])
        self.assertNotIn("fiyat", k)
        self.assertEqual(self.gpu["GTX 1050 Ti"]["surucu"], "guvenlik")

    def test_bos_fiyat_alani_yok(self):
        self.assertFalse(any("fiyat" in g for g in self.parcalar["gpu"]))

    def test_laptop_ve_dahili_teknolojisiz(self):
        for g in self.parcalar["gpu"]:
            if g.get("laptop") or g.get("dahili"):
                self.assertNotIn("teknoloji", g, g["ad"])
                self.assertNotIn("tdp", g, g["ad"])

    def test_teknoloji_ornekleri(self):
        self.assertNotIn("cokluKareUretimi", self.gpu["RTX 4070"]["teknoloji"])
        self.assertEqual(self.gpu["RTX 4070"]["teknoloji"], ["dlss", "kareUretimi"])
        self.assertNotIn("kareUretimi", self.gpu["RTX 3060 12GB"]["teknoloji"])
        self.assertEqual(self.gpu["RTX 3060 12GB"]["teknoloji"], ["dlss"])
        self.assertIn("fsr41", self.gpu["RX 6600"]["teknoloji"])
        self.assertNotIn("yzKareUretimi", self.gpu["RX 6600"]["teknoloji"])
        self.assertEqual(self.gpu["RX 6600"]["teknoloji"], ["fsr41", "fsr31KareUretimi"])
        self.assertNotIn("teknoloji", self.gpu["GTX 1660 Super"])
        self.assertEqual(self.gpu["RX 5700 XT"]["teknoloji"], ["fsr31"])
        self.assertEqual(self.gpu["Arc B580"]["teknoloji"], ["xess3", "cokluKareUretimi"])
        self.assertEqual(self.gpu["RX 9070 XT"]["teknoloji"], ["fsr41", "yzKareUretimi"])

    def test_yeni_alanlar_cikarilinca_eskiyle_ayni(self):
        with mock.patch.object(kart_ozellik, "ekle", lambda gpular, *a, **k: None):
            with contextlib.redirect_stdout(io.StringIO()):
                yol = parca_uret.yaz(os.path.join(self.gecici.name, "eski"),
                                     no_yol=os.path.join(self.gecici.name, "no.json"))
            eski = oku(yol)
        yeni = json.loads(json.dumps(self.parcalar))
        for g in yeni["gpu"]:
            for a in YENI:
                g.pop(a, None)
        self.assertEqual(yeni, eski)

    def test_tahmin_listesine_eklenmez(self):
        p = uygulama_verisi.parca_listesi()
        self.assertFalse(any(a in g for g in p["gpu"] for a in YENI))

    def test_guncel_kartlarda_tdp(self):
        for ad in GUNCEL:
            self.assertIn("tdp", self.gpu[ad], ad)


class BozukKayit(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.oz = os.path.join(self.d.name, "ozellik.json")
        self.fy = os.path.join(self.d.name, "fiyat.json")

    def test_bozuk_kayit_atlanir_uretim_surer(self):
        yaz_json(self.oz, {"kartlar": {
            "RTX 5060": {"tdp": 145, "psu": 550, "pcie": "5.0 x8", "surucu": "guncel"},
            "RTX 5070": {"tdp": 0, "psu": -1, "pcie": "PCIe 5", "surucu": "eski"},
            "Yok Kart": {"tdp": 100, "surucu": "guncel"},
            "RTX 5080": "bozuk",
        }, "teknoloji": [{"seri": "RTX 50", "kodlar": ["dlss", "kareUretimi", "cokluKareUretimi"]}]})
        yaz_json(self.fy, {"fiyatlar": {
            "RTX 5060": {"alt": 10, "ust": 5, "tarih": "2027-01-01"},
            "RTX 5070": {"alt": 0, "ust": 10, "tarih": "2027-01-01"},
            "RTX 5080": {"alt": 10, "ust": 20, "tarih": "bozuk"},
            "RTX 5090": {"alt": 10, "ust": 20, "tarih": "2027-12-31"},
            "Yok Kart": {"alt": 10, "ust": 20, "tarih": "2027-01-01"},
        }})
        g = [{"ad": "RTX 5060", "laptop": False}, {"ad": "RTX 5070", "laptop": False},
             {"ad": "RTX 5080", "laptop": False}, {"ad": "RTX 5090", "laptop": False}]
        atlanan = kart_ozellik.ekle(g, self.oz, self.fy, datetime.date(2027, 1, 1))
        self.assertEqual(g[0]["tdp"], 145)
        self.assertEqual(g[0]["pcie"], "5.0 x8")
        self.assertNotIn("fiyat", g[0])
        self.assertNotIn("tdp", g[1])
        self.assertNotIn("psu", g[1])
        self.assertNotIn("pcie", g[1])
        self.assertNotIn("surucu", g[1])
        self.assertTrue(any("Yok Kart" in a for a in atlanan))
        self.assertTrue(any("RTX 5070" in a for a in atlanan))
        self.assertGreaterEqual(len(g), 4)

    def test_uretim_bozuk_dosyada_durmaz(self):
        yaz_json(self.oz, {"kartlar": {"RTX 5060": {"tdp": "x"}}, "teknoloji": []})
        yaz_json(self.fy, {"fiyatlar": {}})
        g = parca_uret.gpular()
        with mock.patch.object(kart_ozellik, "OZELLIK", self.oz), mock.patch.object(kart_ozellik, "FIYAT", self.fy):
            kart_ozellik.ekle(g, self.oz, self.fy)
        self.assertTrue(any(x["ad"] == "RTX 5060" for x in g))
        self.assertNotIn("tdp", next(x for x in g if x["ad"] == "RTX 5060"))

    def test_magazali_fiyat_parcalara_gecer(self):
        yaz_json(self.oz, {"kartlar": {}, "teknoloji": []})
        yaz_json(self.fy, {"fiyatlar": {
            "RTX 5060": {
                "alt": 33499, "ust": 33499, "tarih": "2027-01-01",
                "magaza": "Vatan Bilgisayar",
                "adres": "https://www.vatanbilgisayar.com/rtx-5060",
            },
            "RTX 5070": {"alt": 24000, "ust": 28000, "tarih": "2027-01-01"},
        }})
        g = [{"ad": "RTX 5060", "laptop": False}, {"ad": "RTX 5070", "laptop": False}]
        kart_ozellik.ekle(g, self.oz, self.fy, datetime.date(2027, 1, 1))
        self.assertEqual(g[0]["fiyat"], {
            "alt": 33499, "ust": 33499, "tarih": "2027-01-01",
            "magaza": "Vatan Bilgisayar",
            "adres": "https://www.vatanbilgisayar.com/rtx-5060",
        })
        self.assertEqual(g[1]["fiyat"], {"alt": 24000, "ust": 28000, "tarih": "2027-01-01"})
        self.assertNotIn("magaza", g[1]["fiyat"])

    def test_bozuk_magaza_atlanir(self):
        yaz_json(self.oz, {"kartlar": {}, "teknoloji": []})
        yaz_json(self.fy, {"fiyatlar": {
            "RTX 5060": {
                "alt": 33499, "ust": 33499, "tarih": "2027-01-01",
                "magaza": "Vatan Bilgisayar",
                "adres": "https://www.vatanbilgisayar.com/rtx-5060?utm=1",
            },
            "RTX 5070": {
                "alt": 24000, "ust": 28000, "tarih": "2027-01-01",
                "magaza": "Vatan Bilgisayar",
                "adres": "https://www.vatanbilgisayar.com/rtx-5070",
            },
            "RTX 5080": {
                "alt": 40000, "ust": 40000, "tarih": "2027-01-01",
                "magaza": "Amazon",
                "adres": "https://www.amazon.com.tr/x",
            },
            "RTX 5090": {
                "alt": 50000, "ust": 50000, "tarih": "2027-01-01",
                "adres": "https://www.vatanbilgisayar.com/rtx-5090",
            },
        }})
        g = [{"ad": "RTX 5060", "laptop": False}, {"ad": "RTX 5070", "laptop": False},
             {"ad": "RTX 5080", "laptop": False}, {"ad": "RTX 5090", "laptop": False}]
        atlanan = kart_ozellik.ekle(g, self.oz, self.fy, datetime.date(2027, 1, 1))
        for x in g:
            self.assertNotIn("fiyat", x)
        self.assertGreaterEqual(len(atlanan), 4)


class Ozet(unittest.TestCase):
    def test_23_ve_24_gun(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        oz = os.path.join(d.name, "ozellik.json")
        fy = os.path.join(d.name, "fiyat.json")
        yaz_json(oz, {"kartlar": {}, "teknoloji": []})
        yaz_json(fy, {"fiyatlar": {
            "RTX 5060": {"alt": 1, "ust": 2, "tarih": "2026-12-09"},   # 23 gün: 2027-01-01
            "RTX 5070": {"alt": 1, "ust": 2, "tarih": "2026-12-08"},   # 24 gün
        }})
        g = [{"ad": "RTX 5060", "laptop": False}, {"ad": "RTX 5070", "laptop": False}]
        s = kart_ozellik.ozet_satirlari("2027-01-01", g, oz, fy)
        self.assertEqual(len(s), 1)
        self.assertIn("RTX 5070", s[0])
        self.assertNotIn("RTX 5060", s[0])
        self.assertIn("yenilenecek", s[0])

    def test_soylenecek_yoksa_bolum_yok(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        oz = os.path.join(d.name, "ozellik.json")
        fy = os.path.join(d.name, "fiyat.json")
        yaz_json(oz, {"kartlar": {"RTX 5060": {"tdp": 145, "surucu": "guncel"}}, "teknoloji": []})
        yaz_json(fy, {"fiyatlar": {}})
        g = [{"ad": "RTX 5060", "laptop": False}]
        self.assertEqual(kart_ozellik.ozet_satirlari("2027-01-01", g, oz, fy), [])


if __name__ == "__main__":
    unittest.main()
