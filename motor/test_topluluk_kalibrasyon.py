"""
motor/topluluk_kalibrasyon.py: Supabase'e ulaşılamadığında topluluk_katsayilari.json'un üzerine yazılmamalı
(sadece YouTube ölçümleriyle hesaplamak kullanıcı bildirimlerinden gelen katsayıları silerdi).
Kullanım:  python motor/test_topluluk_kalibrasyon.py
"""
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import topluluk_kalibrasyon as TK  # noqa: E402

YAYIN = os.path.join(TK.KOK, "yayin")


class SupabaseYoksa(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory()
        self.addCleanup(self.gecici.cleanup)
        self.cikti = os.path.join(self.gecici.name, "topluluk_katsayilari.json")
        shutil.copyfile(TK.CIKTI, self.cikti)

    def test_ulasilamazsa_dosya_korunur(self):
        once = open(self.cikti, "rb").read()
        sonuc = TK.calistir(lambda: None, YAYIN, cikti=self.cikti)
        self.assertIsNone(sonuc["oyun"])
        self.assertIn("korundu", sonuc["durum"])
        self.assertEqual(open(self.cikti, "rb").read(), once)

    def test_ulasilirsa_hesaplanir(self):
        sonuc = TK.calistir(lambda: [], YAYIN, cikti=self.cikti)   # bildirim yok ama Supabase cevap verdi
        self.assertEqual(sonuc["durum"], "tamam")
        self.assertEqual(sonuc["grup"], 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
