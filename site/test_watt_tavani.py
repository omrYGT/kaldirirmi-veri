"""
Laptop watt üst sınırı (uygulama 0.12.2+): parcalar.json'da isteğe bağlı "wattTavan". Girilen watt bunun üstündeyse hesapta
sınır kullanılır; altında ve alanı olmayan kartta puan (watt / kart watt)^WATT_USSU ile değişir (uygulama 0.12.3+: 0,44).
  1. Veri: yalnız RTX 4050 / 4060 / 4070 Laptop'ta, listedeki watt kadar.
  2. Kural: sınırın altı, eşiti, üstü; bozuk alan yok sayılır.
  3. Motorun üç kopyası (Dart, site, kalibrasyon) aynı puanı ve FPS'i verir.
  4. Üs: her kopyada aynı; kontrollü testlere uyar; watt girilmeyen ve listedeki watt'taki kart hiç değişmez.
  5. Kapı: site alanı 0.12.2 iki mağazada da yayınlanınca okur.
Ağa çıkmaz.  Kullanım:  python site/test_watt_tavani.py
"""
import json
import os
import re
import shutil
import statistics
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(KOK, k) for k in ("site", "motor", "arac")]
import fps_motoru as F  # noqa: E402
import parca_uret  # noqa: E402
import parcalar  # noqa: E402
import test_fps_motoru as E  # noqa: E402
import topluluk_kalibrasyon as TK  # noqa: E402
import uret  # noqa: E402

SINIRLI = {"RTX 4050 Laptop": 100, "RTX 4060 Laptop": 115, "RTX 4070 Laptop": 115}
CPU = {"ad": "C", "puan": 100}
WATTLAR = (None, 45, 99, 100, 101, 140, 175)
BOZUK = (None, 0, -5, True, "100", 99.5, [], {})


def puan(gpu, watt):
    return F.pc_olustur(gpu, CPU, 16, watt)["gpu"]


def beklenen_puan(gpu, watt):
    return gpu["puan"] * (watt / gpu["watt"]) ** 0.44 if watt else gpu["puan"]


class Veri(unittest.TestCase):
    def test_yalniz_uc_kart(self):
        gpu = parca_uret.gpular()
        self.assertEqual({g["ad"]: g["wattTavan"] for g in gpu if "wattTavan" in g}, SINIRLI)
        for g in gpu:
            if "wattTavan" in g:
                self.assertEqual((g["wattTavan"], type(g["wattTavan"])), (g["watt"], int), g["ad"])

    def test_yayindaki_oteki_alanlar_degismez(self):
        """Alan dışında kart kaydı aynı (eski sürümler okumaz; SEMA 1)"""
        with open(os.path.join(KOK, "yayin", "parcalar.json"), encoding="utf-8") as f:
            yayin = {g["ad"]: g for g in json.load(f)["gpu"]}
        for g in parca_uret.gpular():
            if g["ad"] in SINIRLI:
                self.assertEqual({a: g[a] for a in ("puan", "vram", "laptop", "watt")},
                                 {a: yayin[g["ad"]][a] for a in ("puan", "vram", "laptop", "watt")})


class Kural(unittest.TestCase):
    G = {"ad": "L", "puan": 82, "vram": 6, "laptop": True, "watt": 100, "wattTavan": 100}

    def test_ustu_sinirda_kalir_alti_ayni(self):
        for w in (100, 101, 115, 140, 300):
            self.assertEqual(puan(self.G, w), 82, w)
        for w in (None, 35, 80, 99):
            self.assertEqual(puan(self.G, w), beklenen_puan(self.G, w), w)
        self.assertLess(puan(self.G, 80), 82)

    def test_alani_olmayan_kartta_sinir_yok(self):
        for g in parca_uret.gpular():
            if g.get("laptop") and g.get("watt") and "wattTavan" not in g:
                for w in (g["watt"] // 2, g["watt"], g["watt"] + 40):
                    self.assertEqual(puan(g, w), beklenen_puan(g, w), (g["ad"], w))

    def test_bozuk_alan_yok_sayilir(self):
        for b in BOZUK:
            self.assertEqual(puan({**self.G, "wattTavan": b}, 140), beklenen_puan(self.G, 140), repr(b))

    def test_masaustu_kartta_watt_sayilmaz(self):
        self.assertEqual(puan({**self.G, "laptop": False}, 60), 82)


class Us(unittest.TestCase):
    # Aynı laptop, farklı güç limiti (31.12.2026): {watt: FPS}. RTX 5070'inki göreli.
    KONTROLLU = ({35: 43, 50: 52, 65: 58, 80: 63, 100: 65}, {35: 61, 50: 73, 65: 80, 80: 86, 100: 89},   # RTX 4050
                 {42: 26.6, 80: 38.9, 100: 42.7},                                                         # RTX 4060
                 {35: 53, 50: 66, 65: 73, 80: 79, 105: 91}, {80: 116, 105: 124},                          # RTX 4070
                 {55: 86, 90: 118, 105: 127, 115: 130}, {55: 79, 90: 106, 105: 114, 115: 118},            # RTX 5070 Ti
                 {55: 61, 90: 80, 105: 87, 115: 89}, {60: 79, 85: 90, 105: 99, 115: 100}, {85: 99, 130: 122})   # 5070, 3070

    def hatalar(self, us):
        """Her serinin en yüksek wattından hesaplanan FPS'in yüzde hatası (FPS puanın 0,9 üssüyle artar)"""
        return [abs(s[max(s)] * (w / max(s)) ** (us * F._US) / fps - 1) * 100
                for s in self.KONTROLLU for w, fps in s.items() if w != max(s)]

    def test_her_kopyada_ayni(self):
        self.assertEqual((F.WATT_USSU, TK.WATT_USSU, parcalar.WATT_USSU), (0.44,) * 3)
        yol = os.path.join(E.MOTOR, "modeller.dart")
        if not os.path.isfile(yol):
            self.skipTest("uygulama reposu yok")
        with open(yol, encoding="utf-8") as f:
            self.assertEqual(re.findall(r"^const double wattUssu = ([\d.]+);", f.read(), re.M), ["0.44"])

    def test_kontrollu_testlere_eskisinden_iyi_uyar(self):
        yeni, eski = self.hatalar(F.WATT_USSU), self.hatalar(0.33)
        self.assertLess(statistics.mean(yeni), 5)
        self.assertLess(max(yeni), 15)
        self.assertGreater(statistics.mean(eski), statistics.mean(yeni) + 2)

    def test_watt_girilmeyen_ve_listedeki_wattaki_kart_degismez(self):
        for g in parca_uret.gpular():
            self.assertEqual((puan(g, None), puan(g, g.get("watt"))), (g["puan"], g["puan"]), g["ad"])


class UcKopyaAyni(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        oyunlar, cls.p = E.karmali_yayin()
        cls.oyunlar = oyunlar[:150]
        var = {g["ad"]: g for g in cls.p["gpu"]}
        for ad, w in SINIRLI.items():
            var[ad]["wattTavan"] = w
        cls.p["gpu"] += [{**Kural.G, "ad": f"Bozuk {i}", "wattTavan": b} for i, b in enumerate(BOZUK)]
        cls.gpu, cls.cpu = {g["ad"]: g for g in cls.p["gpu"]}, {c["ad"]: c for c in cls.p["cpu"]}
        kartlar = [*SINIRLI, "RTX 4080 Laptop", "RTX 5060 Laptop", "RTX 3050 Laptop 4GB"]
        cls.durumlar = [{"gpu": g, "cpu": "AMD Ryzen 7 7735HS", "ram": 16, "watt": w, "hedefler": [60]}
                        for g in kartlar for w in WATTLAR]
        cls.durumlar += [{"gpu": f"Bozuk {i}", "cpu": "AMD Ryzen 7 7735HS", "ram": 16, "watt": 140, "hedefler": [60]}
                         for i in range(len(BOZUK))]

    def test_dart(self):
        sonuc = E.dart_calistir(E.dart_hazir(), self.oyunlar, self.p, self.durumlar)
        self.assertEqual(len(sonuc), len(self.durumlar) * len(self.oyunlar))
        sayi, farklar = E.karsilastir(sonuc, self.oyunlar, self.durumlar, self.gpu, self.cpu)
        self.assertGreater(sayi, 50000)
        self.assertEqual(farklar[:20], [])

    def test_kalibrasyon(self):
        for d in self.durumlar:
            a = (self.gpu[d["gpu"]], self.cpu[d["cpu"]], d["ram"], d["watt"])
            self.assertEqual(TK.pc_olustur(*a)["g"], F.pc_olustur(*a)["gpu"], d)

    def test_yuz_watt_ustu_ayni_fps(self):
        g, c = self.gpu["RTX 4050 Laptop"], self.cpu["AMD Ryzen 7 7735HS"]
        for o in self.oyunlar:
            f = {w: [F.tahmin(o, F.pc_olustur(g, c, 16, w), a) for a in F.AYAR_SIRA] for w in (None, 80, 100, 140)}
            self.assertEqual(f[140], f[100], o["ad"])
            self.assertEqual(f[None], f[100], o["ad"])
            self.assertTrue(all(x[0] <= y[0] for x, y in zip(f[80], f[100])), o["ad"])


class Kapi(unittest.TestCase):
    def test_site_0_12_2_ile_okur(self):
        for surum, bekle in (("0.12.1", {}), ("0.12.2", SINIRLI)):
            with tempfile.TemporaryDirectory() as d:
                shutil.copy(os.path.join(KOK, "yayin", "oyunlar.json"), d)
                with open(os.path.join(d, "parcalar.json"), "w", encoding="utf-8") as f:
                    json.dump({"gpu": parca_uret.gpular(), "cpu": []}, f)
                with open(os.path.join(d, "uygulama.json"), "w", encoding="utf-8") as f:
                    json.dump({"sema": 1, **{p: {"enAz": "0.8.0", "son": surum} for p in ("android", "windows")}}, f)
                p = uret.yayin_verisi(d)[1]
            self.assertEqual({g["ad"]: g["wattTavan"] for g in p["gpu"] if "wattTavan" in g}, bekle, surum)


if __name__ == "__main__":
    unittest.main(verbosity=2)
