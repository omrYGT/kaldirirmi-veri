"""Yazılı incelemelerden oyun çarpanı (motor/yazili_inceleme.py). Günlük hatla birlikte: motor/test_veri_010.py YaziliInceleme.
Çalıştırma: python motor/test_yazili_inceleme.py"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yazili_inceleme as Y  # noqa: E402


def satir(**alan):
    return {"oyun_id": 1, "oyun": "A", "gpu": "G1", "cpu": "C", "cpuVarsayilan": None, "coz": 1080, "ayar": "yuksek", "fps": 60,
            "watt": None, "kaynak": "S1", "tarih": None, "url": "https://ornek.test", **alan}


class Okuma(unittest.TestCase):
    def oku(self, metin):
        """(oku() sonucu, yazılan uyarı). metin None: dosya yok"""
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as c:
            yol = os.path.join(d, "yazili_incelemeler.json")
            if metin is not None:
                with open(yol, "w", encoding="utf-8") as f:
                    f.write(metin)
            return Y.oku(yol), c.getvalue()

    def test_dosya_yok_ya_da_bozuk(self):
        for metin in (None, "", "{", "[]", "null", "5", "{}", '{"satirlar": 5}', '{"satirlar": {"a": 1}}', '{"satirlar": null}'):
            sonuc, uyari = self.oku(metin)
            self.assertEqual(sonuc, {}, metin)
            self.assertIn("UYARI: yazili_incelemeler.json okunamadı", uyari, metin)

    def test_bozuk_satir_atlanir(self):
        iyi = [satir(), satir(oyun_id=-7, cpu=None, cpuVarsayilan="C"), satir(watt=80)]
        bozuk = [5, None, {}, [], satir(oyun_id="1"), satir(oyun_id=True), satir(gpu=None), satir(gpu=""), satir(cpu=None), satir(cpu=5),
                 satir(kaynak=None), satir(ayar="Yüksek"), satir(ayar=None), satir(ayar=[]), satir(coz=1081), satir(coz="1080"),
                 satir(coz=None), satir(coz=[]), satir(fps=0), satir(fps=-3), satir(fps="60"), satir(fps=None), satir(fps=True),
                 satir(watt=0), satir(watt="80"), satir(watt=True)]
        sonuc, uyari = self.oku(json.dumps({"satirlar": iyi + bozuk}))
        self.assertEqual(sonuc, {1: [iyi[0], iyi[2]], -7: [iyi[1]]})
        self.assertIn(f"{len(bozuk)} bozuk satır atlandı", uyari)
        self.assertEqual(self.oku(json.dumps({"satirlar": iyi}))[1], "")
        self.assertIn("bozuk satır", self.oku('{"satirlar": [' + json.dumps(satir()).replace("60", "NaN") + "]}")[1])

    def test_gercek_dosya(self):
        with contextlib.redirect_stdout(io.StringIO()) as c:
            satirlar = Y.oku()
        self.assertEqual((c.getvalue(), len(satirlar), sum(len(v) for v in satirlar.values())), ("", 30, 184))
        with open(Y.DOSYA, encoding="utf-8") as f:
            d = json.load(f)
        self.assertEqual(len(d["bilerekAlinmayan"]), 6)
        self.assertTrue(all(s["url"].startswith("https://") for s in d["satirlar"]))


if __name__ == "__main__":
    unittest.main()
