"""
motor/pcgw.py birim testleri (ağa çıkmaz).
Kullanım:  python motor/test_pcgw.py
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcgw as P  # noqa: E402


def _sayfa(pid, title, wikitext):
    return str(pid), {"pageid": pid, "title": title, "revisions": [{"slots": {"main": {"*": wikitext}}}]}


class SayfaCoz(unittest.TestCase):
    def test_cyberpunk_ve_yorumlu_alan(self):
        wikitext = """
{{Infobox game
|engines =
{{Infobox game/row/engine|[[REDengine|REDengine 4]]}}
|steam appid = 1091500
|steam appid side = 1495710, 2060310
}}
{{Video
|upscaling = true
|upscaling tech = DLSS 4, FSR 3.1<!-- not: FSR 4 test -->, XeSS 2.0, MetalFX
|framegen = true
|framegen tech = DLSS FG, FSR FG
|60 fps = true
|120 fps = true
|120 fps notes = Up to 240 FPS. Cutscenes are capped at 30 FPS.
}}
"""
        s = P.sayfa_coz(wikitext, "Cyberpunk 2077")
        self.assertEqual(s["steam_appid"], [1091500, 1495710, 2060310])
        self.assertEqual(s["motor"], "REDengine 4")
        self.assertEqual(s["olc"], ["dlss", "fsr", "xess"])
        self.assertEqual(s["fg"], ["dlss", "fsr"])
        self.assertIsNone(s["fpsKilidi"])

    def test_fps_kilitleri_ve_istisnalar(self):
        # Elden Ring: 60 fps true, 120 fps hackable -> 60
        elden = "|steam appid = 1245620\n|60 fps = true\n|120 fps = hackable\n|120 fps notes = Capped at 60 FPS."
        self.assertEqual(P.sayfa_coz(elden)["fpsKilidi"], 60)

        # Undertale: 60 fps false + 30 FPS
        under = "|steam appid = 391540\n|60 fps = false\n|60 fps notes = Frame rate is capped at 30 FPS."
        self.assertEqual(P.sayfa_coz(under)["fpsKilidi"], 30)

        # Dead by Daylight: 120 fps limited -> 120
        dbd = "|steam appid = 381210\n|60 fps = true\n|120 fps = limited\n|120 fps notes = Capped at 120 FPS."
        self.assertEqual(P.sayfa_coz(dbd)["fpsKilidi"], 120)

        # Uncapped/unlocked notu -> None (yanlış pozitif olmasın)
        uncapped = "|steam appid = 10\n|60 fps = true\n|120 fps = false\n|120 fps notes = Framerate is uncapped after patch 1.2."
        self.assertIsNone(P.sayfa_coz(uncapped)["fpsKilidi"])

        # Cutscene / menu kilidi -> oyun içi kilit sayılmaz
        cutscene = "|steam appid = 11\n|60 fps = true\n|120 fps = limited\n|120 fps notes = Cutscenes are capped at 60 FPS."
        self.assertIsNone(P.sayfa_coz(cutscene)["fpsKilidi"])

    def test_bos_satir_tasmaz_ve_false_bayraklari(self):
        wikitext = (
            "|upscaling = false\n"
            "|upscaling tech = \n"
            "|upscaling notes = Mentions DLSS in notes only\n"
            "|framegen = false\n"
            "|framegen tech = DLSS FG\n"
        )
        s = P.sayfa_coz(wikitext)
        self.assertEqual(s["olc"], [])
        self.assertEqual(s["fg"], [])

        bos_teknoloji = "|upscaling = true\n|upscaling tech = \n|upscaling notes = DLSS was mentioned\n"
        self.assertEqual(P.sayfa_coz(bos_teknoloji)["olc"], [])


class GuncelleVeOnbellek(unittest.TestCase):
    def test_appid_dogrulama_allcaps_ve_30_gun_onbellek(self):
        oyunlar = [
            {"id": 1245620, "ad": "ELDEN RING"},
            {"id": 999999, "ad": "Cyberpunk 2077"},  # başlık tutsa da appid (1091500 != 999999) reddedilmeli
            {"id": -5, "ad": "Genshin Impact"},
        ]

        def sahte_indir(basliklar):
            pages = {}
            normalized = []
            for idx, b in enumerate(basliklar, start=1):
                if b == "Elden Ring":
                    k, v = _sayfa(100, "Elden Ring", "|steam appid = 1245620\n|60 fps = true\n|120 fps = hackable\n")
                    pages[k] = v
                elif b == "Cyberpunk 2077":
                    k, v = _sayfa(200, "Cyberpunk 2077", "|steam appid = 1091500\n|upscaling tech = DLSS 4\n")
                    pages[k] = v
                elif b == "Genshin Impact":
                    k, v = _sayfa(300, "Genshin Impact", "{{Infobox game/row/engine|Unity}}\n|60 fps = true\n|120 fps = false\n")
                    pages[k] = v
                else:
                    pages[str(-idx)] = {"pageid": -idx, "ns": 0, "title": b, "missing": ""}
            return {"query": {"normalized": normalized, "pages": pages}}

        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, "pcgw.json")
            cagrilar = []

            def takip(b):
                cagrilar.append(list(b))
                return sahte_indir(b)

            s1 = P.guncelle(oyunlar, "2026-12-07", indir=takip, yol=yol, bekle=lambda _: None)
            self.assertEqual(s1, {"yeni": 3, "bulunan": 2, "hata": 0, "bekleyen": 0})
            self.assertEqual(P.fps_kilitleri(yol), {"1245620": 60, "-5": 60})
            self.assertEqual(P.motorlar(yol), {"-5": "Unity"})
            self.assertFalse(P.oku(yol)["oyunlar"]["999999"]["bulundu"])

            # Aynı gün veya 29 gün sonra tekrar sorulmaz
            cagrilar.clear()
            s2 = P.guncelle(oyunlar, "2027-01-05", indir=takip, yol=yol, bekle=lambda _: None)
            self.assertEqual(s2["yeni"], 0)
            self.assertEqual(cagrilar, [])

            # 30. günde yeniden sorulur
            s3 = P.guncelle(oyunlar, "2027-01-06", indir=takip, yol=yol, bekle=lambda _: None)
            self.assertEqual(s3["yeni"], 3)
            self.assertGreaterEqual(len(cagrilar), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
