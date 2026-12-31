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
        # Elden Ring: 120 fps hackable -> notta "Capped at 60" olsa da kilit sayılmaz
        elden = "|steam appid = 1245620\n|60 fps = true\n|120 fps = hackable\n|120 fps notes = Capped at 60 FPS."
        self.assertIsNone(P.sayfa_coz(elden)["fpsKilidi"])

        # Undertale: 60 fps false + açık "capped at 30" notu
        under = "|steam appid = 391540\n|60 fps = false\n|60 fps notes = Frame rate is capped at 30 FPS."
        s = P.sayfa_coz(under)
        self.assertEqual(s["fpsKilidi"], 30)
        self.assertEqual(s["kilitNotu"], "60 fps=false: Frame rate is capped at 30 FPS")

        # Dead by Daylight: 120 fps limited -> 120
        dbd = "|steam appid = 381210\n|60 fps = true\n|120 fps = limited\n|120 fps notes = Capped at 120 FPS."
        self.assertEqual(P.sayfa_coz(dbd)["fpsKilidi"], 120)

        # Uncapped/unlocked notu -> None (yanlış pozitif olmasın)
        uncapped = "|steam appid = 10\n|60 fps = true\n|120 fps = false\n|120 fps notes = Framerate is uncapped after patch 1.2."
        self.assertIsNone(P.sayfa_coz(uncapped)["fpsKilidi"])

        # Cutscene / menu kilidi -> oyun içi kilit sayılmaz
        cutscene = "|steam appid = 11\n|60 fps = true\n|120 fps = limited\n|120 fps notes = Cutscenes are capped at 60 FPS."
        self.assertIsNone(P.sayfa_coz(cutscene)["fpsKilidi"])

    def _kilit(self, v60, n60, v120, n120):
        metin = f"|60 fps = {v60}\n|60 fps notes = {n60}\n|120 fps = {v120}\n|120 fps notes = {n120}\n"
        return P.sayfa_coz(metin)["fpsKilidi"]

    def test_hackable_asla_kilit_sayilmaz(self):
        # Gerçek PCGW örnekleri: ayarlardan / ini / mod ile açılabilen oyunlar
        self.assertIsNone(self._kilit("true", "Choice between 30, 45, and 60 FPS caps.", "hackable",
                                      "See [[#Unlocking the Frame rate (FPS)|Unlocking the Frame rate (FPS)]]."))  # Genshin
        self.assertIsNone(self._kilit("true", "", "hackable",
                                      "Frame rate is capped at 60 FPS. See [[#High frame rate|High frame rate]]."))  # Skyrim SE
        self.assertIsNone(self._kilit("true", "30 FPS or 60 FPS limit.", "hackable",
                                      "See [[#High frame rate|High frame rate]]."))  # Detroit
        self.assertIsNone(self._kilit("hackable", "Frame rate is capped at 30 FPS.", "hackable", ""))  # L.A. Noire
        self.assertIsNone(self._kilit("true", "Locked to 60 FPS.", "hackable", "Use this mod."))  # Nightreign

    def test_yalnizca_acik_capped_locked_ifadesi(self):
        # 120 fps false ama not yok: eskiden varsayılan 60'tı, artık kilit yok
        self.assertIsNone(self._kilit("true", "", "false", ""))
        # Çıplak sayı ya da "60 FPS cap" kalıbı kilit sayılmaz
        self.assertIsNone(self._kilit("false", "Runs at 30 FPS on most systems.", "false", ""))
        self.assertIsNone(self._kilit("true", "", "false", "Has a 60 FPS cap."))
        # Açık ifade: capped / locked / limited at|to X
        self.assertEqual(self._kilit("true", "", "false", "Game is locked at 60 FPS."), 60)
        self.assertEqual(self._kilit("true", "", "false", "Capped to 100 FPS."), 100)
        self.assertEqual(self._kilit("true", "", "limited", "Capped at 120 FPS."), 120)
        # Not "60 fps notes" alanında olabilir (Stardew Valley)
        self.assertEqual(self._kilit("true", "Capped at 60 FPS.", "false", ""), 60)
        # 60 fps true ve 120 fps true: kilit yok
        self.assertIsNone(self._kilit("true", "Capped at 60 FPS.", "true", ""))

    def test_acilabilir_ya_da_kismi_kilit_sayilmaz(self):
        for notu in ("Capped at 60 FPS, can be unlocked in the settings.",
                     "Capped at 60 FPS. Edit the .ini file to raise it.",
                     "Capped at 60 FPS. Use a mod to remove the limit.",
                     "Capped at 60 FPS; a community fix is available.",
                     "The multiplayer mode is capped at 60 FPS.",
                     "The GOG version is capped at 60 FPS.",
                     "Internal render on item and player physics is capped at 60.",
                     "Fighting Ground, online fights and Game Center are locked to 60 FPS."):
            self.assertIsNone(self._kilit("true", "", "limited", notu), notu)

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
            # Elden Ring hackable, Genshin'de açık kilit notu yok: ikisi de kilit almaz
            self.assertEqual(P.fps_kilitleri(yol), {})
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


class KilitleriYenileVeEtkin(unittest.TestCase):
    def test_kilitleri_yenile_eski_kayitlari_duzeltir(self):
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, "pcgw.json")
            P.yaz({"gun": {}, "oyunlar": {
                "1": {"tarih": "2026-12-01", "bulundu": True, "sayfa": "Eski Kilit", "fpsKilidi": 60, "motor": "X"},
                "2": {"tarih": "2026-12-01", "bulundu": True, "sayfa": "Gercek Kilit", "fpsKilidi": 60},
                "3": {"tarih": "2026-12-01", "bulundu": True, "sayfa": "Kilitsiz", "motor": "Y"},
            }}, yol)
            sorulan = []

            def indir(basliklar):
                sorulan.extend(basliklar)
                sayfalar = dict([
                    _sayfa(1, "Eski Kilit", "|steam appid = 1\n|60 fps = true\n|120 fps = hackable\n|120 fps notes = Capped at 60 FPS.\n{{Infobox game/row/engine|X}}"),
                    _sayfa(2, "Gercek Kilit", "|steam appid = 2\n|60 fps = true\n|120 fps = false\n|120 fps notes = Locked to 60 FPS.\n"),
                ])
                return {"query": {"pages": sayfalar}}

            r = P.kilitleri_yenile("2026-12-08", indir=indir, yol=yol, bekle=lambda _: None)
            self.assertEqual(sorted(sorulan), ["Eski Kilit", "Gercek Kilit"])  # kilitsiz oyun sorulmaz
            self.assertEqual(r["kalkan"], [{"id": "1", "sayfa": "Eski Kilit", "eski": 60}])
            self.assertEqual(r["degisen"], [])
            o = P.oku(yol)["oyunlar"]
            self.assertNotIn("fpsKilidi", o["1"])
            self.assertEqual(o["1"]["motor"], "X")
            self.assertEqual(o["2"]["fpsKilidi"], 60)
            self.assertEqual(o["2"]["kilitNotu"], "120 fps=false: Locked to 60 FPS")
            self.assertEqual(o["3"], {"tarih": "2026-12-01", "bulundu": True, "sayfa": "Kilitsiz", "motor": "Y"})

    def test_etkin_kilitler_elle_kazanir_haric_cikarir(self):
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, "pcgw.json")
            elle = os.path.join(d, "fps_kilidi.json")
            P.yaz({"gun": {}, "oyunlar": {"1": {"fpsKilidi": 60}, "2": {"fpsKilidi": 30}, "3": {"fpsKilidi": 60}}}, yol)
            with open(elle, "w", encoding="utf-8") as f:
                json.dump({"kilitler": {"2": 45, "4": 120, "5": 60}, "haric": ["3", 5]}, f)
            self.assertEqual(P.etkin_kilitler(yol, elle), {"1": 60, "2": 45, "4": 120})


class GercekVeri(unittest.TestCase):
    """data/pcgw.json ve data/fps_kilidi.json kural ile tutarlı mı"""

    def test_pcgw_kilitleri_acik_notla_ve_haric_kilit_almaz(self):
        o = P.oku()["oyunlar"]
        for a, k in o.items():
            if k.get("fpsKilidi"):
                self.assertTrue(k.get("kilitNotu"), a)
                self.assertRegex(k["kilitNotu"], r"(?i)(capped|locked|limited)\s+(at|to)", a)
                self.assertNotRegex(k["kilitNotu"], r"(?i)hackable", a)
        fk = json.load(open(P.ELLE_KILIT, encoding="utf-8"))
        haric = set(map(str, fk["haric"]))
        # Ayarlardan / ini ile açılabildiği bilinen oyunlar
        for a in ("-5", "-8", "3513350", "1222140", "753640", "244850", "72850", "489830", "377160"):
            self.assertIn(a, haric)
        self.assertFalse(haric & set(P.etkin_kilitler()))
        # Yalnızca üçüncü taraf mod / araçla açılabilen kilitler kalır (PCGW'de "hackable" olsalar da)
        etkin = P.etkin_kilitler()
        for a in ("1245620", "2622380", "814380", "570940", "236430", "335300", "374320",   # Elden Ring, Nightreign,
                  "389730", "1778820", "524220", "504230", "1150690", "427520"):          # Sekiro, Dark Souls, Tekken,
            self.assertEqual(etkin.get(a), 60, a)                                         # NieR, Celeste, OMORI, Factorio
        # Oyunun kendi menüsündeki en yüksek değer: Dead by Daylight, FINAL FANTASY VII REMAKE INTERGRADE, Nioh 2,
        # Persona 5 Royal
        for a in ("381210", "1462040", "1325200", "1687950"):
            self.assertEqual(etkin.get(a), 120, a)
            self.assertIn(a, fk["notlar"])
        # Sonic Adventure DX: PCGW "Gameplay is capped at 60 FPS" (29.12.2026, Ömer sayfadan doğruladı)
        self.assertEqual(etkin.get("71250"), 60)
        self.assertIn("Gameplay is capped at 60 FPS", fk["notlar"]["71250"])
        # 0.12.3 (31.12.2026): 20 yeni kilit; config'ten açılabilenler ve GTA V Enhanced (kaynağı forum) kilit değil
        for kilit, liste in ((30, "359870 377840"),
                             (60, "2417610 485510 1382330 1237320 851850 349040 1384160 257850 881100 460950 1337520 "
                                  "813230 3717070"),
                             (120, "2513280 1888160 2909400 1448440 1971650")):
            for a in liste.split():
                self.assertEqual(etkin.get(a), kilit, a)
                self.assertIn(f"{kilit} FPS", fk["notlar"].get(a, ""), a)
        for a in ("3240220", "489830", "377160", "1151340", "1222140", "208650", "287700", "1790600", "268910", "367520"):
            self.assertNotIn(a, etkin)
        self.assertIn("mod", fk["_aciklama"])
        self.assertTrue(set(fk.get("haric_notlar", {})) <= haric)


if __name__ == "__main__":
    unittest.main(verbosity=2)
