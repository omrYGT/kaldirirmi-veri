"""python motor/test_karma_model.py : karma model (kart düzeltmesi + oyuna özel ayar çarpanı)"""
import json
import math
import os
import random
import sys
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KOK, "motor"))
import karma_model as KM  # noqa: E402

TEMEL = {"dusuk": 1.5, "orta": 1.2, "yuksek": 1.0, "ultra": 0.83}
KARTLAR = [{"ad": "GTX 1050 Ti", "puan": 29.0}, {"ad": "GTX 1650", "puan": 40.0}, {"ad": "GTX 1060 6GB", "puan": 52.0},
           {"ad": "RTX 3060 12GB", "puan": 100.0}, {"ad": "RTX 4060", "puan": 118.0}, {"ad": "RTX 3080 12GB", "puan": 220.0}]


def uret(oyun=40, gurultu=0.05, fk=None, ayar=None, tohum=1):
    """Bilinen etkilerden sahte ölçüm: oyun k'si, kart çarpanı, oyuna özel ayar çarpanı."""
    r, s, fk, ayar = random.Random(tohum), [], fk or {}, ayar or {}
    for o in range(1, oyun + 1):
        k = math.exp(r.uniform(-0.5, 0.5))
        for g in KARTLAR:
            for a in KM.AYAR_SIRA:
                y = math.log(k * fk.get(g["ad"], 1.0) * (ayar.get(o, TEMEL)[a] / TEMEL[a])) + r.gauss(0, gurultu)
                s.append({"oyun": o, "kart": g["ad"], "ayar": a, "y": y, "agirlik": 1.0})
    return s


class KarmaModel(unittest.TestCase):
    def test_kart_kaymasini_bulur(self):
        m = KM.ogren(uret(fk={"GTX 1650": 1.13, "RTX 3080 12GB": 0.90}), KARTLAR, TEMEL)
        self.assertGreater(m["kart"]["GTX 1650"] / m["kart"]["RTX 3060 12GB"], 1.08)
        self.assertLess(m["kart"]["RTX 3080 12GB"] / m["kart"]["RTX 3060 12GB"], 0.94)

    def test_oyuna_ozel_ayari_bulur(self):
        ozel = {"dusuk": 2.0, "orta": 1.4, "yuksek": 1.0, "ultra": 0.7}
        m = KM.ogren(uret(ayar={3: ozel}), KARTLAR, TEMEL)
        # 6 ölçüm, N0 = 3: gerçek değere (2,0) yaklaşır ama küçültme yüzünden tam varmaz
        self.assertGreater(m["oyun"][3]["ayar"]["dusuk"], 1.72)
        self.assertLessEqual(m["oyun"][3]["ayar"]["dusuk"], 2.05)
        self.assertAlmostEqual(m["oyun"][4]["ayar"]["dusuk"], 1.5, delta=0.08)

    def test_tek_olcum_genel_degere_yakin_kalir(self):
        s = uret() + [{"oyun": 99, "kart": "RTX 4060", "ayar": "dusuk", "y": math.log(1.6), "agirlik": 1.0}]
        a = KM.ogren(s, KARTLAR, TEMEL)["oyun"][99]["ayar"]
        self.assertLess(a["dusuk"], 1.5 * 1.25)

    def test_uc_olcum_ezmez(self):
        s = uret()
        temiz = KM.ogren(s, KARTLAR, TEMEL)["oyun"][5]["k"]
        s.append({"oyun": 5, "kart": "RTX 4060", "ayar": "ultra", "y": math.log(0.21), "agirlik": 1.0})
        self.assertAlmostEqual(KM.ogren(s, KARTLAR, TEMEL)["oyun"][5]["k"] / temiz, 1.0, delta=0.04)

    def test_kart_ortalamasi_bir(self):
        s = uret(fk={"GTX 1650": 1.13})
        fk = KM.ogren(s, KARTLAR, TEMEL)["kart"]
        self.assertAlmostEqual(sum(math.log(fk[x["kart"]]) for x in s) / len(s), 0.0, delta=0.02)

    def test_bos_ve_taninmayan(self):
        self.assertEqual(KM.ogren([], KARTLAR, TEMEL), {"kart": {}, "oyun": {}})
        x = {"oyun": 1, "kart": "yok böyle kart", "ayar": "orta", "y": 0.1, "agirlik": 1.0}
        self.assertEqual(KM.ogren([x], KARTLAR, TEMEL), {"kart": {}, "oyun": {}})

    def test_elle_satiri_ayara_karismaz(self):
        m = KM.ogren(uret() + [{"oyun": 77, "kart": "RTX 4060", "ayar": None, "y": math.log(1.3), "agirlik": 2.0}],
                     KARTLAR, TEMEL)["oyun"][77]
        self.assertGreater(m["k"], 1.1)
        self.assertAlmostEqual(m["ayar"]["dusuk"], 1.5, delta=0.08)

    def test_olcumsuz_kart_yalniz_sira_bozulunca_kayar(self):
        """Puanı düşük ölçümlü kart düzeltmeden sonra onu geçerse o kartın gücüne çıkar, puanı yüksek ölçümlü kart onun
        altına inerse o kartın gücüne iner; aradaki ölçümsüz kart yerinde kalır"""
        kartlar = [{"ad": "A", "puan": 50.0}, {"ad": "x1", "puan": 52.0}, {"ad": "x2", "puan": 75.0}, {"ad": "x3", "puan": 98.0},
                   {"ad": "B", "puan": 100.0}]
        fk = KM.kart_carpanlari(kartlar, {"A": 0.12, "B": -0.12}, {})        # A ve B'nin mimarisi ölçümlü
        self.assertAlmostEqual(fk["A"], math.exp(0.12), places=6)            # ölçümsüz komşu ölçümlü kartı da çekmez
        self.assertAlmostEqual(fk["B"], math.exp(-0.12), places=6)
        guc = {g["ad"]: g["puan"] ** KM.US * fk[g["ad"]] for g in kartlar}
        self.assertEqual(fk["x2"], 1.0)
        self.assertAlmostEqual(guc["x1"], guc["A"], places=6)
        self.assertAlmostEqual(guc["x3"], guc["B"], places=6)
        self.assertGreater(fk["x1"], 1.0)
        self.assertLess(fk["x3"], 1.0)

    def test_yayindaki_kartlarda_bulasma_yok(self):
        """Bütün kartlar: ölçümü ve ölçümlü mimarisi olmayan kartın fk'si ya 1 ya da sırayı koruyan en küçük kayma"""
        with open(os.path.join(KOK, "yayin", "parcalar.json"), encoding="utf-8") as f:
            kartlar = json.load(f)["gpu"]
        r = random.Random(7)
        etki = {g["ad"]: r.gauss(0, 0.1) for g in kartlar if KM.mimari(g)}
        fk = KM.kart_carpanlari(kartlar, etki, {a: 4 for a in list(etki)[::3]})
        guc = {g["ad"]: math.log(g["puan"]) * KM.US + math.log(fk[g["ad"]]) for g in kartlar}
        olcumsuz = [g for g in kartlar if g["ad"] not in etki]
        self.assertGreater(len(olcumsuz), 100)
        kayan = 0
        for g in olcumsuz:
            alt = max((guc[a["ad"]] for a in kartlar if a["ad"] in etki and a["puan"] < g["puan"]), default=-math.inf)
            ust = min((guc[a["ad"]] for a in kartlar if a["ad"] in etki and a["puan"] > g["puan"]), default=math.inf)
            kendi = math.log(g["puan"]) * KM.US
            self.assertAlmostEqual(guc[g["ad"]], min(ust, max(alt, kendi)), places=9, msg=g["ad"])
            kayan += not alt <= kendi <= ust
        self.assertGreater(kayan, 0)
        onceki = -math.inf                                 # puanı yüksek kart düşük olandan güçsüz olamaz
        for p in sorted({g["puan"] for g in kartlar}):
            ayni = [guc[g["ad"]] for g in kartlar if g["puan"] == p]
            self.assertGreaterEqual(min(ayni), onceki - 1e-9, p)
            onceki = max(ayni)

    def test_gercek_kartlarda_guvenlik(self):
        """yayin/parcalar.json'daki bütün kartlarda: sınırlar ve puan sırası (Yükselt listesi ters dönmesin)."""
        with open(os.path.join(KOK, "yayin", "parcalar.json"), encoding="utf-8") as f:
            kartlar = json.load(f)["gpu"]
        r = random.Random(4)
        s = [{"oyun": r.randrange(60), "kart": r.choice(kartlar)["ad"], "ayar": r.choice(KM.AYAR_SIRA),
              "y": r.gauss(0, 0.4), "agirlik": 1.0} for _ in range(3000)]
        m = KM.ogren(s, kartlar, TEMEL)
        self.assertEqual(set(m["kart"]), {g["ad"] for g in kartlar})
        guc = {}
        for g in kartlar:
            fk = m["kart"][g["ad"]]
            self.assertTrue(KM.FK_SINIR[0] - 1e-3 <= fk <= KM.FK_SINIR[1] + 1e-3, g["ad"])
            guc.setdefault(g["puan"], []).append(g["puan"] ** KM.US * fk)
        onceki = 0.0
        for p in sorted(guc):
            self.assertGreaterEqual(min(guc[p]), onceki * (1 - 2e-3), p)
            onceki = max(guc[p])
        for o in m["oyun"].values():
            a = o["ayar"]
            self.assertTrue(a["dusuk"] >= a["orta"] >= a["yuksek"] == 1.0 >= a["ultra"], a)


if __name__ == "__main__":
    unittest.main()
