"""
motor/topluluk_kalibrasyon.py: Supabase'e ulaşılamadığında topluluk_katsayilari.json'un üzerine yazılmamalı
(sadece YouTube ölçümleriyle hesaplamak kullanıcı bildirimlerinden gelen katsayıları silerdi).
İşlemci sınırlı gruplar (tavana takılı ya da %10'dan yakın) k'ya girmez, "cpu_sinirli" olarak saklanır.
Kullanım:  python motor/test_topluluk_kalibrasyon.py
"""
import json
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
        self.cpu_cikti = os.path.join(self.gecici.name, "cpu_sinirli.json")
        shutil.copyfile(TK.CIKTI, self.cikti)

    def test_ulasilamazsa_dosya_korunur(self):
        once = open(self.cikti, "rb").read()
        sonuc = TK.calistir(lambda: None, YAYIN, cikti=self.cikti, cpu_cikti=self.cpu_cikti)
        self.assertIsNone(sonuc["oyun"])
        self.assertIn("korundu", sonuc["durum"])
        self.assertEqual(open(self.cikti, "rb").read(), once)

    def test_ulasilirsa_hesaplanir(self):
        sonuc = TK.calistir(lambda: [], YAYIN, cikti=self.cikti, cpu_cikti=self.cpu_cikti)   # bildirim yok ama Supabase cevap verdi
        self.assertEqual(sonuc["durum"], "tamam")
        self.assertEqual(sonuc["grup"], 0)


def _kart(hedef_fps, rg=50.0):
    """Önerilen ekran kartı rg puanlı oyunda Yüksek ayarda tam hedef_fps verecek kart puanı"""
    return rg * (hedef_fps / TK.K_ONER) ** (1 / TK.US)


class CpuSinirli(unittest.TestCase):
    """İşlemci tavanına takılan ya da %10'dan fazla yaklaşan gruplar k'ya girmez, ayrıca saklanır."""
    OYUN = {"id": 1, "oner": {"gpu": 50.0, "cpu": 100.0}, "min": {}}   # 100 puanlı işlemcide tavan 100 FPS

    def hesapla(self, gpu_fps, olcum=80.0, kaynak=None, **ek):
        parcalar = {"gpu": [{"ad": "G", "puan": _kart(gpu_fps)}], "cpu": [{"ad": "C", "puan": 100.0}]}
        grup = {"oyun_id": 1, "gpu": "G", "cpu": "C", "ram": 16, "ayar": "yuksek", "fps": olcum,
                "cihaz_sayisi": 3, **({"kaynak": kaynak} if kaynak else {}), **ek}
        cpu = []
        sonuc = TK.katsayilari_hesapla([grup], [self.OYUN], parcalar, {}, None, cpu)
        return sonuc, cpu

    def test_yakinlik(self):
        p = TK.pc_olustur({"puan": _kart(95)}, {"puan": 100.0}, 16, None)
        self.assertAlmostEqual(TK.cpu_yakinligi(self.OYUN, p, "yuksek"), 0.95)
        self.assertIsNone(TK.cpu_yakinligi({"id": 2, "oner": {"gpu": 50.0}, "min": {}}, p, "yuksek"))

    def test_uzak_grup_k_ya_girer(self):
        sonuc, cpu = self.hesapla(85)                     # tavanın %85'i: ekran kartı belirliyor
        self.assertIn("1", sonuc)
        self.assertEqual(cpu, [])

    def test_yaklasan_ve_takilan_gruplar_k_ya_girmez(self):
        for gpu_fps in (90, 95, 150):                     # %90 sınırı dahil, tavanın üstü de
            sonuc, cpu = self.hesapla(gpu_fps)
            self.assertEqual(sonuc, {}, gpu_fps)
            self.assertEqual(len(cpu), 1)
            self.assertEqual(cpu[0]["kaynak"], "kullanici")
            self.assertAlmostEqual(cpu[0]["yakinlik"], gpu_fps / 100, places=3)
            self.assertEqual((cpu[0]["gpu"], cpu[0]["cpu"], cpu[0]["fps"], cpu[0]["cihaz"]), ("G", "C", 80.0, 3))

    def test_youtube_olcumu_video_ile_saklanir(self):
        _, cpu = self.hesapla(120, kaynak="youtube", video="abc", bas=42)
        self.assertEqual((cpu[0]["kaynak"], cpu[0]["video"], cpu[0]["bas"]), ("youtube", "abc", 42))

    def test_calistir_dosyaya_yazar(self):
        with tempfile.TemporaryDirectory() as d:
            cikti, cpu_cikti = os.path.join(d, "k.json"), os.path.join(d, "cpu.json")
            sonuc = TK.calistir(lambda: [], YAYIN, cikti=cikti, cpu_cikti=cpu_cikti)
            self.assertIn("cpu_sinirli", sonuc)
            self.assertEqual(len(json.load(open(cpu_cikti, encoding="utf-8"))), sonuc["cpu_sinirli"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
