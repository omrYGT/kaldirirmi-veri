"""
Geliştiricinin minimumda yazdığı dahili grafik (uygulama 0.12.2+): oyunlar.json'da isteğe bağlı min.dahili.
  1. Veri: metindeki dahili grafik (AMD'nin HD kartlarıyla karışmadan) ve min.dahili'nin koşulları.
  2. Kural: kartı min.dahili'ye, RAM'i minimuma yeten bilgisayarda 30 / Düşük oranı; işlemci tavanını geçmez, hiçbir FPS
     düşmez, ayar sırası bozulmaz; alan yoksa eski sonuç.
  3. Dart ile site motoru birebir aynı; kalibrasyonun ham tahmini alandan etkilenmez.
  4. Kapı: site ve günlük denetimler kuralı 0.12.2 iki mağazada da yayınlanınca kullanır.
Ağa çıkmaz.  Kullanım:  python site/test_dahili_grafik.py
"""
import copy
import json
import os
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(KOK, k) for k in ("site", "motor", "arac")]
import fps_motoru as F  # noqa: E402
import parcalar as P  # noqa: E402
import test_fps_motoru as E  # noqa: E402
import topluluk_kalibrasyon as TK  # noqa: E402
import uret  # noqa: E402
import uygulama_verisi as U  # noqa: E402

BOZUK = (None, 0, -4, True, "4", [], {})
# Kullanıcının altı bilgisayarı: (ekran kartı, işlemci, RAM)
PCLER = [("UHD 620", "Intel Core i5-8250U", 8), ("Radeon 610M", "AMD Ryzen 3 7320U", 8),
         ("Radeon Vega 8", "AMD Ryzen 3 3200G", 16), ("GT 1030", "Intel Core i5-3470", 8),
         ("GTX 1650", "Intel Core i5-10400F", 16), ("RTX 4060", "AMD Ryzen 5 5600X", 16)]


def pc(gpu, cpu=100, ram=8, vram=0):
    return F.pc_olustur({"puan": gpu, "vram": vram}, {"puan": cpu}, ram)


def fpsler(o, p, coz=1080):
    return [F.tahmin(o, p, a, coz)[0] for a in F.AYAR_SIRA]


def dahilisiz(o):
    return {**o, "min": {a: v for a, v in (o.get("min") or {}).items() if a != "dahili"}}


def yeni_alanlarla():
    """Yayındaki liste, günlük işin yazacağı karma, min.dahili ve hafif oyun "ek"iyle (yayında henüz olmasalar da)"""
    oyunlar, p = E.karmali_yayin()
    oyunlar = [dahilisiz(o) for o in oyunlar]
    for o in oyunlar:
        if o.get("ek") == TK.HAFIF_EK:
            del o["ek"]
    U.dahili_ekle(oyunlar)
    U.hafif_ekle(oyunlar)
    return oyunlar, p


class Metin(unittest.TestCase):
    def test_dahili_grafik(self):
        for metin, bekle in (
                ("Intel® UHD Graphics 630 / NVIDIA® GeForce® GTX 660 2GB / AMD Radeon™ HD 7850 2GB", 5),
                ("GeForce GTX 950, Radeon R7 360, or Intel HD Graphics 630", 5),
                ("AMD Radeon HD 5770 | NVIDIA GTS 450 | Intel(R) HD4600", 3),
                ("GTX 660 (2GB) | R7 370 (2GB) or Intel® Iris® Xe Graphics or AMD® Radeon™ Vega 8", 12),   # en güçlüsü
                ("AMD Radeon 680M / NVIDIA GeForce GTX 1050", P.GPU["RADEON 680M"][0]),
                # AMD'nin aynı numaralı kartları Intel HD değildir
                ("Intel HD Graphics 4000, Nvidia GeForce 8000, ATI Radeon HD 4800 Series", 2),
                ("GeForce 8800, Radeon HD4000, Intel HD4000", 2),
                ("Geforce 7800, AMD HD 4600", None), ("GeForce 200 Series / Radeon HD 4000 Series", None),
                ("GTX 560 / HD 5700", None), ("ATI Radeon HD 4800 Series", None), ("HD 4600", None),
                ("AMD Radeon RX Vega 56", None), ("NVIDIA GeForce 840M", None), ("Intel Arc A380", None),
                ("Integrated graphics", None), ("GTX 1060", None), ("", None), (None, None)):
            self.assertEqual(P.dahili_grafik(metin), bekle, metin)

    def test_minimum_secimi_degismez(self):
        c = P.gereksinim_cozumle({"ekran_karti": "GTX 660 or Intel HD 630"})
        self.assertEqual((c["gpu"], "dahili" in c), (P.GPU["GTX 660"][0], False))


class Veri(unittest.TestCase):
    def dahili(self, metin="GeForce GTX 660 or Intel HD 630", gpu=20, **alan):
        o = {"id": 1, "ad": "A", "min": {"gpu": gpu}, "minYazi": {"ekran_karti": metin}, **alan}
        U.dahili_ekle([o])
        return o["min"].get("dahili")

    def test_kosullar(self):
        self.assertEqual(self.dahili(), 4.0)                                    # HD 630: 5 x 0,8
        for gpu, bekle in ((6.5, None), (6.6, 4.0), (25, 4.0), (25.1, None), (None, None)):   # 1,3 x 5 < gpu <= 5 x 5
            self.assertEqual(self.dahili(gpu=gpu), bekle, gpu)
        for metin in ("GTX 660 or Intel HD 630 (720p)", "GTX 660. Intel HD 630 not supported", "Does not run on Intel HD 630",
                      "GTX 660 or better", None):
            self.assertIsNone(self.dahili(metin), metin)
        for alan in ({"k": 1.0}, {"kalibrasyon": {"k": 1.0, "kc": 1.0}}, {"ek": {"gpu": 0.9}}):
            self.assertIsNone(self.dahili(**alan), alan)

    def test_hafif_oyunun_eki_engel_degil(self):
        o = {"id": 1, "min": {"gpu": 20}, "minYazi": {"ekran_karti": "GTX 660 / Intel HD 630"}, "etiket": ["pixel_graphics"]}
        U.dahili_ekle([o])
        U.hafif_ekle([o])
        self.assertEqual((o["min"]["dahili"], o["ek"]), (4.0, TK.HAFIF_EK))

    def test_gercek_liste(self):
        oyunlar, _ = yeni_alanlarla()
        var = {o["ad"]: o["min"]["dahili"] for o in oyunlar if "dahili" in o["min"]}
        self.assertTrue(50 <= len(var) <= 90, len(var))      # 30.12.2026: 65
        self.assertEqual([var.get(a) for a in ("Factorio", "Hades II", "Mount & Blade II: Bannerlord")], [4.0] * 3)
        for o in oyunlar:
            if "dahili" in o["min"]:
                self.assertEqual(F.kaynak(o), "gereksinim", o["ad"])
                self.assertLess(o["min"]["dahili"], o["min"]["gpu"], o["ad"])


class Kural(unittest.TestCase):
    O = {"id": 1, "ad": "A", "min": {"gpu": 19.0, "cpu": 43, "ram": 6.0, "vram": 2.0, "dahili": 4.0},
         "oner": {"gpu": 40, "cpu": 60, "ram": 8.0, "vram": 3.0}}

    def test_kart_ve_ram_siniri(self):
        for gpu, ram, uyar in ((4.0, 8, True), (3.99, 8, False), (4.0, 6, True), (4.0, 5, False), (8, 16, True)):
            p = pc(gpu, ram=ram)
            self.assertEqual(fpsler(self.O, p)[0], 30 if uyar else fpsler(dahilisiz(self.O), p)[0], (gpu, ram))
            self.assertEqual(fpsler(self.O, p) == fpsler(dahilisiz(self.O), p), not uyar, (gpu, ram))
        self.assertEqual(fpsler(self.O, pc(4)), [30, 24, 20, 17])
        self.assertEqual(F.tahmin(self.O, pc(4), "dusuk"), (30, "gpu"))

    def test_islemci_tavanini_gecmez(self):
        zayif = pc(4, cpu=12)         # tavan: Düşük 22, Yüksek 20, Ultra 19
        self.assertEqual([F.tahmin(self.O, zayif, a) for a in F.AYAR_SIRA], [(22, "cpu"), (21, "cpu"), (20, "gpu"), (17, "gpu")])
        for cpu in range(1, 100):
            p = pc(4, cpu=cpu)
            for a in F.AYAR_SIRA:
                self.assertLessEqual(F.tahmin(self.O, p, a)[0], max(1, F.islemci_tavani(self.O, p, a) + 0.5), (cpu, a))

    def test_minimumu_karsilayan_pcde_eski_taban(self):
        o = {**self.O, "min": {**self.O["min"], "gpu": 19.0}, "oner": {"gpu": 200, "cpu": 300}}
        p = pc(19, cpu=43, vram=2)
        self.assertTrue(F.karsilar(p, F._gereksinim(o["min"])))
        self.assertEqual([F.tahmin(o, p, a) for a in F.AYAR_SIRA], [F.tahmin(dahilisiz(o), p, a) for a in F.AYAR_SIRA])
        self.assertGreaterEqual(fpsler(o, p)[0], 30)      # işlemci tavanı 14 olsa da: minimum tabanı tavanla sınırlı değil

    def test_kilit_olcum_ve_bozuk_alan(self):
        self.assertEqual(fpsler({**self.O, "fpsKilidi": 25}, pc(4)), [25, 24, 20, 17])
        for alan in ({"k": 0.9}, {"kalibrasyon": {"k": 0.9, "kc": 1.2}}):
            self.assertEqual(fpsler({**self.O, **alan}, pc(4)), fpsler({**dahilisiz(self.O), **alan}, pc(4)), alan)
        for b in BOZUK:
            o = {**self.O, "min": {**self.O["min"], "dahili": b}}
            self.assertEqual(fpsler(o, pc(4)), fpsler(dahilisiz(self.O), pc(4)), repr(b))


class ButunOyunlar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.oyunlar, cls.p = yeni_alanlarla()
        g, c = ({x["ad"]: x for x in cls.p[t]} for t in ("gpu", "cpu"))
        cls.pcler = {a: F.pc_olustur(g[a], c[b], r) for a, b, r in PCLER}

    def test_hicbir_fps_dusmez_ve_sira_bozulmaz(self):
        artan = 0
        for ad, p in self.pcler.items():
            for o in self.oyunlar:
                for coz in (1080, 1440):
                    yeni, eski = fpsler(o, p, coz), fpsler(dahilisiz(o), p, coz)
                    hafifsiz = fpsler({**o, "ek": {}}, p, coz) if o.get("ek") == TK.HAFIF_EK else yeni
                    self.assertTrue(all(a >= b for a, b in zip(yeni, eski)), (ad, o["ad"], eski, yeni))
                    self.assertTrue(all(a >= b for a, b in zip(yeni, hafifsiz)), (ad, o["ad"], hafifsiz, yeni))
                    self.assertEqual(yeni, sorted(yeni, reverse=True), (ad, o["ad"]))
                    if "dahili" not in o["min"]:
                        self.assertEqual(yeni, eski, (ad, o["ad"]))
                    artan += yeni != eski
        self.assertGreater(artan, 20)

    def test_kalibrasyonun_ham_tahmini_ayni(self):
        p = self.p
        g, c = p["gpu"][0], p["cpu"][0]
        for o in self.oyunlar:
            if "dahili" in o["min"]:
                a, b = (TK.ham_tahmin(x, TK.pc_olustur(g, c, 16, None), "dusuk") for x in (o, dahilisiz(o)))
                self.assertEqual(a, b, o["ad"])


class DartIleAyni(unittest.TestCase):
    def test_dart(self):
        oyunlar, p = yeni_alanlarla()
        oyunlar = [o for o in oyunlar if "dahili" in o["min"]] + [o for o in oyunlar if "dahili" not in o["min"]][:60]
        ornek = [Kural.O, {**Kural.O, "fpsKilidi": 25}, {**Kural.O, "ek": {"gpu": 1.6}}, {**Kural.O, "ek": {"tum": 1.3}},
                 {**Kural.O, "k": 0.9}, {**Kural.O, "kalibrasyon": {"k": 0.9, "kc": 1.2}}, {**Kural.O, "oner": None},
                 dahilisiz(Kural.O), {**Kural.O, "oner": {"gpu": 200, "cpu": 300, "ram": 32}},
                 {**Kural.O, "min": {"gpu": 19.0, "dahili": 4.0}, "oner": None}]
        ornek += [{**Kural.O, "min": {**Kural.O["min"], "dahili": b}} for b in (*BOZUK, 3.99, 4.01, 19.0)]
        for i, o in enumerate(ornek):
            oyunlar.append({**copy.deepcopy(oyunlar[0]), "ad": f"Örnek {i}", **{a: o.get(a) for a in ("min", "oner")},
                            **{a: v for a, v in o.items() if a not in ("id", "ad")}, "id": 900001 + i})
            for a in ("k", "ek", "kalibrasyon", "karma", "fpsKilidi"):
                if a not in o:
                    oyunlar[-1].pop(a, None)
        p["gpu"] += [{"ad": f"Kart {x} {v}", "marka": "Intel", "puan": x, "vram": v} for x in (3.99, 4, 4.01, 19) for v in (0, 1, 4)]
        p["cpu"] += [{"ad": f"Cip {x}", "marka": "Intel", "puan": x} for x in (6, 12, 17, 43, 100)]
        durumlar = [{"gpu": a, "cpu": b, "ram": r, "watt": None, "hedefler": [0, 60]} for a, b, r in PCLER]
        durumlar += [{"gpu": f"Kart {x} {v}", "cpu": f"Cip {c}", "ram": r, "watt": None, "hedefler": [60]}
                     for x in (3.99, 4, 4.01, 19) for v in (0, 1, 4) for c in (6, 12, 17, 43, 100) for r in (4, 6, 8)]
        gpu, cpu = {g["ad"]: g for g in p["gpu"]}, {c["ad"]: c for c in p["cpu"]}
        sonuc = E.dart_calistir(E.dart_hazir(), oyunlar, p, durumlar)
        self.assertEqual(len(sonuc), len(durumlar) * len(oyunlar))
        sayi, farklar = E.karsilastir(sonuc, oyunlar, durumlar, gpu, cpu)
        self.assertGreater(sayi, 200000)
        self.assertEqual(farklar[:20], [])
        # Kuralın iki dalı da gerçekten sınandı: 30 / Düşük oranıyla çarpılan ve işlemci tavanında kalan
        pcler = [F.pc_olustur(gpu[d["gpu"]], cpu[d["cpu"]], d["ram"]) for d in durumlar]
        dallar = {F.tahmin(o, x, a)[1] for x in pcler for o in oyunlar if "dahili" in o["min"] for a in F.AYAR_SIRA
                  if F.tahmin(o, x, a)[0] > F.tahmin(dahilisiz(o), x, a)[0]}
        self.assertEqual(dallar, {"gpu", "cpu"})


class Kapi(unittest.TestCase):
    def test_site_0_12_2_ile_kullanir(self):
        oyunlar, p = yeni_alanlarla()
        hedef = next(o for o in oyunlar if o["ad"] == "Factorio")
        uhd = pc(4, cpu=57)
        for surum, bekle in (("0.12.1", fpsler(F.eski_tavan(dahilisiz(hedef)), uhd)), ("0.12.2", [30, 24, 20, 17])):
            with tempfile.TemporaryDirectory() as d:
                for ad, veri in (("oyunlar.json", oyunlar), ("parcalar.json", p),
                                 ("uygulama.json", {"sema": 1, **{x: {"enAz": "0.8.0", "son": surum}
                                                                  for x in ("android", "windows")}})):
                    with open(os.path.join(d, ad), "w", encoding="utf-8") as f:
                        json.dump(veri, f)
                liste = uret.yayin_verisi(d)[0]
            self.assertEqual(fpsler(next(o for o in liste if o["id"] == hedef["id"]), uhd), bekle, surum)
        self.assertLess(fpsler(F.eski_tavan(hedef), uhd)[0], 28)


if __name__ == "__main__":
    unittest.main(verbosity=2)
