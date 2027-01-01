"""
Tek RAM modülü (tek kanal; uygulama 0.12.3+): dahili grafikte ekran kartı tarafındaki FPS'in çarpanı.
  1. Tablo (F.TEK_KANAL) uygulamadakiyle (modeller.dart tekKanalCarpanlari) aynı; listedeki her dahili grafiğin grubu belli.
  2. Kural: işlemci tavanı değişmez, iki 30 FPS tabanı da çarpandan önce uygulanır, tek modül hiçbir FPS'i artırmaz.
  3. Dart ile site motoru birebir aynı (tek ve çift modül).
  4. Site tek kanal seçimi sunmaz: pc_olustur'un varsayılanı eskisiyle aynı.
Ağa çıkmaz.  Kullanım:  python site/test_ram_kanali.py
"""
import os
import re
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(KOK, k) for k in ("site", "motor", "arac")]
import fps_motoru as F  # noqa: E402
import test_dahili_grafik as D  # noqa: E402
import test_fps_motoru as E  # noqa: E402

# Çarpanı bilerek olmayan dahili grafikler (nedeni: modeller.dart tekKanalCarpanlari)
CARPANSIZ = {"Iris Xe", "Iris Plus", "Iris 550", "Arc Graphics (Core Ultra)", "Arc 130T", "Arc 140T",
             "Arc 130V (Lunar Lake)", "Arc 140V (Lunar Lake)", "Radeon 8050S", "Radeon 8060S", "Steam Deck GPU",
             "Radeon 610M", "Radeon 820M", "UHD 600", "UHD 605", "HD 505", "HD 2500", "HD 3000", "HD 7560D"}
# Eşitlik testinin kartları: üç gruptan, çarpansız dahili ve ayrı kart; (kart, işlemci, RAM)
PCLER = [("UHD 620", "Intel Core i5-8250U", 8), ("Radeon Vega 3", "AMD Ryzen 3 3200G", 6),
         ("Radeon Vega 8", "AMD Ryzen 3 3200G", 16), ("UHD 770", "Intel Core i5-12400F", 16),
         ("Radeon 780M", "AMD Ryzen 7 8845HS", 16), ("Radeon 680M", "Intel Core 2 Duo E8400", 8),
         ("Iris Xe", "Intel Core i5-1235U", 8), ("Steam Deck GPU", "AMD Ryzen 3 3200G", 16),
         ("GTX 1650", "Intel Core i5-10400F", 16)]
# Dart sürücüsü: durumda "tek" varsa onaylanmış tek modül
DART_TEK = E.DART_ANA.replace("laptop: g.laptop, hedefFps: hedef);",
                              "laptop: g.laptop, hedefFps: hedef,\n            ramModul: d['tek'] == true ? 1 : null, "
                              "tekModulOnayli: d['tek'] == true);")
assert DART_TEK != E.DART_ANA


def fpsler(o, p, coz=1080):
    return [F.tahmin(o, p, a, coz)[0] for a in F.AYAR_SIRA]


class Tablo(unittest.TestCase):
    def test_uygulamadakiyle_ayni(self):
        yol = os.path.join(E.MOTOR, "modeller.dart")
        if not os.path.isfile(yol):
            raise unittest.SkipTest(f"uygulama reposu bulunamadı: {E.UYGULAMA}")
        with open(yol, encoding="utf-8") as f:
            govde = re.search(r"const tekKanalCarpanlari = <String, double>\{(.*?)\};", f.read(), re.S).group(1)
        self.assertEqual({a: float(b) for a, b in re.findall(r"'([^']+)': ([\d.]+)", govde)}, F.TEK_KANAL)

    def test_listedeki_her_dahili_grafigin_grubu_belli(self):
        gpular = E.karmali_yayin()[1]["gpu"]
        dahili = {g["ad"] for g in gpular if g.get("dahili")}
        self.assertEqual(dahili - set(F.TEK_KANAL), CARPANSIZ)   # yeni kart: gruba ya da CARPANSIZ'a ekle
        for g in gpular:
            tek = F.pc_olustur(g, {"puan": 50}, 16, tek_modul=True)["kanal"]
            self.assertEqual(tek, F.TEK_KANAL.get(g["ad"], 1.0) if g.get("dahili") else 1.0, g["ad"])
            self.assertEqual(F.pc_olustur(g, {"puan": 50}, 16)["kanal"], 1.0, g["ad"])
        # Ayrı kartın adı tabloda olsa da çarpan yok
        self.assertEqual(F.pc_olustur({"ad": "HD 4600", "puan": 3}, {"puan": 50}, tek_modul=True)["kanal"], 1.0)


class Kural(unittest.TestCase):
    @staticmethod
    def pc(ad, puan, tek, cpu=100, ram=8):
        return F.pc_olustur({"ad": ad, "puan": puan, "vram": 0, "dahili": True}, {"puan": cpu}, ram, tek_modul=tek)

    def test_islemci_tavani_degismez(self):
        o = {"id": 1, "min": {"gpu": 10, "cpu": 100}}
        self.assertEqual(fpsler(o, self.pc("Radeon Vega 8", 40, True, 30)), fpsler(o, self.pc("Radeon Vega 8", 40, False, 30)))
        agir = {"id": 1, "min": {"gpu": 20, "cpu": 10}}
        self.assertEqual([F.tahmin(agir, self.pc("Radeon Vega 8", 40, t))[0] for t in (False, True)], [58, 38])

    def test_minimum_tabani_carpandan_once(self):
        o = {"id": 1, "min": {"gpu": 20, "cpu": 10}, "oner": {"gpu": 50, "cpu": 20}, "ek": {"gpu": 0.6}}
        self.assertEqual(fpsler(o, self.pc("Radeon 780M", 20, False)), [30, 24, 20, 17])
        self.assertEqual(fpsler(o, self.pc("Radeon 780M", 20, True)), [20, 16, 13, 11])

    def test_dahili_tabani_carpandan_once(self):
        o = D.Kural.O
        self.assertEqual(fpsler(o, self.pc("UHD 620", 4, False)), [30, 24, 20, 17])
        self.assertEqual(fpsler(o, self.pc("UHD 620", 4, True)), [24, 19, 16, 13])
        self.assertEqual(fpsler(o, self.pc("UHD 620", 4, False, cpu=12)), [22, 21, 20, 17])
        self.assertEqual(fpsler(o, self.pc("UHD 620", 4, True, cpu=12)), [22, 19, 16, 13])


class ButunOyunlar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.oyunlar, cls.parcalar = D.yeni_alanlarla()
        cls.gpu = {g["ad"]: g for g in cls.parcalar["gpu"]}
        cls.cpu = {c["ad"]: c for c in cls.parcalar["cpu"]}

    def test_tek_modul_hicbir_fpsi_artirmaz(self):
        for g, c, ram in PCLER:
            cift, tek = (F.pc_olustur(self.gpu[g], self.cpu[c], ram, tek_modul=t) for t in (False, True))
            fark = 0
            for o in self.oyunlar:
                for a, b in zip(fpsler(o, cift), fpsler(o, tek)):
                    self.assertTrue(math_taban(a, tek["kanal"]) <= b <= a, (g, o["ad"], a, b))
                    fark += a != b
            self.assertEqual(fark > 0, tek["kanal"] < 1, g)

    def test_elle_kurulan_pc_carpansiz(self):
        """pc_olustur'dan geçmeyen, "kanal" alanı olmayan bilgisayar da hesaplanır"""
        pc = F.pc_olustur(self.gpu["Radeon Vega 8"], self.cpu["AMD Ryzen 3 3200G"], 16)
        elle = {a: v for a, v in pc.items() if a != "kanal"}
        for o in self.oyunlar[:50]:
            self.assertEqual(fpsler(o, elle), fpsler(o, pc), o["ad"])

    def test_dart_ile_ayni(self):
        durumlar = [{"gpu": g, "cpu": c, "ram": r, "watt": None, "hedefler": [0, 60], "tek": t}
                    for g, c, r in PCLER for t in (False, True)]
        sonuc = E.dart_calistir(E.dart_hazir(), self.oyunlar, self.parcalar, durumlar, ana=DART_TEK)
        self.assertEqual(len(sonuc), len(durumlar) * len(self.oyunlar))
        sayi, farklar = E.karsilastir(sonuc, self.oyunlar, durumlar, self.gpu, self.cpu)
        self.assertGreater(sayi, 300000)
        self.assertEqual(farklar[:20], [])


def math_taban(fps, carpan):
    """Çift modüldeki FPS'in çarpanla inebileceği en küçük değer (yuvarlama ve FPS kilidi payı: 1)"""
    return int(fps * carpan) - 1


if __name__ == "__main__":
    unittest.main(verbosity=2)
