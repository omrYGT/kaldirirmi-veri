"""
"Açılmaz" verisi (motor/acilmama.py): data/acilmama.json oyun şartları, data/parca_nesli.json kart nesli ve işlemci komut seti,
yayına yazılan isteğe bağlı alanlar. Karar (motor): site/test_acilmaz.py.  Kullanım:  python motor/test_acilmama.py
"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

BURASI = os.path.dirname(os.path.abspath(__file__))
KOK = os.path.dirname(BURASI)
sys.path.insert(0, BURASI)
import acilmama  # noqa: E402
import parca_no  # noqa: E402
import parca_uret  # noqa: E402
import uygulama_verisi  # noqa: E402

NESIL_SAYISI = {"yeni": 147, "gtx16": 11, "nv_eski": 35, "nv_maxwell1": 17, "nv_kepler": 65, "rdna1": 11, "vega": 9,
                "amd_eski": 40, "amd_dx11": 51, "intel_eski": 16, "intel_dx11": 7}
KOMUT_SAYISI = {"yok": 41, "avx": 23, "f16c": 47}
KART_ORNEK = {"nv_eski": "GT 1030, GT 1030 DDR4, GTX 965M", "amd_eski": "HD 7790, R7 260X, R7 M360", "intel_eski": "HD 520, UHD 610, Iris Xe",
              "nv_maxwell1": "GTX 750 Ti 2GB, GTX 750 Ti 4GB, GTX 950M, GTX 960M 2GB, GTX 960M 4GB, MX110, MX130",
              "amd_dx11": "R7 370 2GB, R7 370 4GB, R9 280X, R5 M430", "intel_dx11": "HD 5500"}
ISLEMCI_ORNEK = {"Intel Core i7-3770": "f16c", "Intel Core i7-3610QM": "f16c", "Intel Core i5-2400": "avx", "Intel Core i5-4460": None, "Intel Pentium G4560": "yok"}


def oku(*yol):
    with open(os.path.join(KOK, *yol), encoding="utf-8") as f:
        return json.load(f)


class Kaynak(unittest.TestCase):
    """Elle yazılan iki dosya"""

    def test_nesil_ve_komut_sayilari(self):
        d = oku("data", "parca_nesli.json")
        self.assertEqual({n: len(l) for n, l in d["kart"].items()}, NESIL_SAYISI)
        self.assertEqual({n: len(l) for n, l in d["islemci"].items()}, KOMUT_SAYISI)
        self.assertEqual(set(d["kart"]), set(acilmama.NESILLER))
        for tur in ("kart", "islemci"):
            adlar = [a for l in d[tur].values() for a in l]
            self.assertEqual(len(adlar), len(set(adlar)), "iki nesilde birden olan parça")

    def test_ornekler(self):
        nesil, komut = acilmama.parca_alanlari()
        for beklenen, adlar in KART_ORNEK.items():
            for ad in adlar.split(", "):
                self.assertEqual(nesil.get(ad), beklenen, ad)
        for ad, beklenen in ISLEMCI_ORNEK.items():
            self.assertEqual(komut.get(ad), beklenen, ad)
        self.assertEqual(len(nesil), 409)
        self.assertNotIn("MX570", nesil)          # kaynaklar çelişiyor
        self.assertNotIn("R7 M265", nesil)        # aynı adla iki çip: Opal (11_1) ve Topaz (12_0)

    def test_listedeki_her_parca_parca_listesinde(self):
        nesil, komut = acilmama.parca_alanlari()
        self.assertEqual(set(nesil) - {g["ad"] for g in parca_uret.gpular()}, set())
        self.assertEqual(set(komut) - {c["ad"] for c in parca_uret.cpular()}, set())

    def test_oyun_sartlari_gecerli_ve_kaynakli(self):
        d, cikti = oku("data", "acilmama.json"), io.StringIO()
        with contextlib.redirect_stdout(cikti):
            sartlar = acilmama.oyun_sartlari()
        self.assertEqual(cikti.getvalue(), "")     # atlanan satır yok
        self.assertEqual((len(d["kart"]), len(d["islemci"]), len(sartlar)), (27, 12, 36))
        self.assertEqual(set(d["notlar"]), {str(a) for a in sartlar})
        for tur in ("kart", "islemci"):
            for a in d[tur]:
                self.assertTrue(d["kaynaklar"][a][tur].strip(), a)

    def test_bilerek_eklenmeyenler(self):
        s = acilmama.oyun_sartlari()
        self.assertEqual(s[4080220], {"islemciSarti": "avx2"})                          # FC 27: DirectX 11 seçeneği var
        for a in (2515020, 1172710):                                                    # FF XVI, Dune: RX 400 / 500
            self.assertNotIn("amd_eski", s[a]["kartSarti"]["acilmaz"])
        self.assertNotIn("islemciSarti", s[1888930])                                    # The Last of Us Part I
        for a in (2807960, 1716740, 2537590, 2246340, 392160, 2369390):   # BF6, Starfield, MSFS 2024, MH Wilds, X4, Far Cry 6
            self.assertNotIn(a, s)


class Okuma(unittest.TestCase):
    def yaz(self, veri):
        g = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
        self.addCleanup(os.unlink, g.name)
        with g:
            json.dump(veri, g)
        return g.name

    def test_bozuk_satir_atlanir(self):
        yol = self.yaz({"kart": {"1": {"neden": "dx12", "acilmaz": ["nv_kepler"]}, "2": {"neden": "uydurma", "acilmaz": ["vega"]},
                                 "3": {"neden": "dx12", "acilmaz": ["voodoo"]}, "4": {"neden": "dx12", "acilmaz": []},
                                 "5": {"neden": "dx12", "acilmaz": ["yeni"]}},
                        "islemci": {"1": "avx", "6": "yok", "7": "sse"}})
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            s = acilmama.oyun_sartlari(yol)
        self.assertEqual(s, {1: {"kartSarti": {"neden": "dx12", "acilmaz": ["nv_kepler"]}, "islemciSarti": "avx"}})
        self.assertEqual(cikti.getvalue().count("UYARI"), 6)

    def test_dosya_yoksa_bos(self):
        self.assertEqual((acilmama.oyun_sartlari("yok.json"), acilmama.parca_alanlari("yok.json")), ({}, ({}, {})))

    def test_listede_olmayan_parcaya_alan_yazilmaz(self):
        g, c = [{"ad": "RTX 9999"}, {"ad": "MX570"}, {"ad": "GTX 770 2GB"}], [{"ad": "Intel Core i9-99999K"}, {"ad": "Intel Core i7-3770"}]
        acilmama.parcalara_ekle(g, c)
        self.assertEqual(g, [{"ad": "RTX 9999"}, {"ad": "MX570"}, {"ad": "GTX 770 2GB", "nesil": "nv_kepler"}])
        self.assertEqual(c, [{"ad": "Intel Core i9-99999K"}, {"ad": "Intel Core i7-3770", "komut": "f16c"}])


class Yayin(unittest.TestCase):
    """Üretilen dosyalar (yayin/oyunlar.json'u günlük iş yazar: burada geçici klasöre üretilir)"""

    @classmethod
    def setUpClass(cls):
        g = tempfile.TemporaryDirectory()
        cls.addClassCleanup(g.cleanup)
        with contextlib.redirect_stdout(io.StringIO()):
            no = os.path.join(g.name, "no.json")
            with open(parca_no.DOSYA, encoding="utf-8") as f, open(no, "w", encoding="utf-8") as h:
                h.write(f.read())
            parca_uret.yaz(g.name, no)
            uygulama_verisi.main(g.name)
        cls.oyunlar, cls.parcalar = oku(g.name, "oyunlar.json"), oku(g.name, "parcalar.json")

    def test_oyun_alanlari(self):
        bulunan = {o["id"]: {a: o[a] for a in ("kartSarti", "islemciSarti") if a in o} for o in self.oyunlar
                   if "kartSarti" in o or "islemciSarti" in o}
        self.assertEqual(bulunan, acilmama.oyun_sartlari())
        self.assertEqual({tuple(sorted(s["kartSarti"])) for s in bulunan.values() if "kartSarti" in s}, {("acilmaz", "neden")})
        d = oku("data", "acilmama.json")
        self.assertEqual({a: next(o["ad"] for o in self.oyunlar if o["id"] == int(a)) for a in d["notlar"]}, d["notlar"])

    def test_parca_alanlari(self):
        nesil, komut = acilmama.parca_alanlari()
        for parcalar in (self.parcalar, oku("yayin", "parcalar.json")):
            self.assertEqual({g["ad"]: g["nesil"] for g in parcalar["gpu"] if "nesil" in g}, nesil)
            self.assertEqual({c["ad"]: c["komut"] for c in parcalar["cpu"] if "komut" in c}, komut)


if __name__ == "__main__":
    unittest.main()
