"""arac/gunluk_yedek.py ve iş akışlarındaki yedek saat kuralları.  Kullanım: python arac/test_gunluk_yedek.py"""
import contextlib
import datetime
import io
import os
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gunluk_yedek as GY  # noqa: E402

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SIMDI = datetime.datetime(2026, 12, 22, 9, 40, tzinfo=datetime.timezone.utc)


def calisma(no, bitis, olay="workflow_dispatch", sonuc="success"):
    return {"id": no, "updated_at": f"2026-12-22T{bitis}:00Z", "event": olay, "conclusion": sonuc}


class Karar(unittest.TestCase):
    def api(self, calismalar=(), isler=None):
        """isler: {çalışma no: guncelle işinin sonucu}. İstenen adresler self.adresler'de."""
        self.adresler = []

        def getir(yol):
            self.adresler.append(yol)
            m = re.search(r"/actions/runs/(\d+)/jobs", yol)
            if m:
                return {"jobs": [{"name": "yedek_kontrol", "conclusion": "success"},
                                 {"name": "guncelle", "conclusion": isler[int(m.group(1))]}]}
            return {"workflow_runs": list(calismalar)}
        return getir

    def test_son_3_saatte_basarili_guncelleme_varsa_atlanir(self):
        self.assertTrue(GY.yakinda_guncellendi(self.api([calisma(1, "08:04")]), SIMDI))
        self.assertIn("status=success", self.adresler[0])
        self.assertIn("/actions/workflows/gunluk.yml/runs", self.adresler[0])

    def test_eski_ya_da_basarisiz_calisma_sayilmaz(self):
        self.assertTrue(GY.yakinda_guncellendi(self.api([calisma(1, "06:41")]), SIMDI))
        self.assertFalse(GY.yakinda_guncellendi(self.api([calisma(1, "06:39")]), SIMDI))
        self.assertFalse(GY.yakinda_guncellendi(self.api([calisma(1, "09:00", sonuc="failure")]), SIMDI))
        self.assertFalse(GY.yakinda_guncellendi(self.api([]), SIMDI))

    def test_atlanan_yedek_calisma_guncelleme_sayilmaz(self):
        """Atlanan çalışma da GitHub'da "success" görünür: sayılsaydı atlamalar birbirini uzatırdı."""
        c = [calisma(7, "09:00", "schedule")]
        self.assertFalse(GY.yakinda_guncellendi(self.api(c, {7: "skipped"}), SIMDI))
        self.assertTrue(GY.yakinda_guncellendi(self.api(c, {7: "success"}), SIMDI))

    def test_tetikleyen_calisma_atlandi_mi(self):
        self.assertTrue(GY.atlandi_mi(self.api(isler={5: "skipped"}), 5))
        self.assertFalse(GY.atlandi_mi(self.api(isler={5: "success"}), 5))

    def test_komut_ciktisi_ve_api_hatasinda_calisir(self):
        def bozuk(yol):
            raise OSError("ağ yok")
        for arg, getir, beklenen in ((["son"], self.api([calisma(1, "08:04")]), "false"), (["son"], self.api([]), "true"),
                                     (["son"], bozuk, "true"), (["tetik", "5"], self.api(isler={5: "skipped"}), "false"),
                                     (["tetik", "5"], self.api(isler={5: "success"}), "true"), (["tetik", "5"], bozuk, "true")):
            with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
                yol = os.path.join(d, "cikti")
                GY.main(arg, getir, SIMDI, yol)
                with open(yol, encoding="utf-8") as f:
                    self.assertEqual(f.read(), f"calissin={beklenen}\n", arg)


class IsAkislari(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        def oku(ad):
            with open(os.path.join(KOK, ".github", "workflows", ad), encoding="utf-8") as f:
                return f.read()
        cls.gunluk, cls.yt, cls.site = oku("gunluk.yml"), oku("youtube_fps.yml"), oku("site.yml")

    @staticmethod
    def isi(metin, ad):
        """jobs altındaki işin metni (iki boşluk girintili ad)"""
        return re.search(rf"^  {ad}:\n((?:    .*\n|\s*\n)+)", metin, re.M).group(1)

    def test_yedek_saatler(self):
        self.assertEqual(re.findall(r'cron: "([^"]+)"', self.gunluk), ["37 9 * * *", "37 17 * * *"])
        self.assertNotIn("04:17", self.gunluk)

    def test_yalniz_zamanlanmis_calisma_kontrol_edilir(self):
        self.assertIn("if: ${{ github.event_name == 'schedule' }}", self.isi(self.gunluk, "yedek_kontrol"))
        self.assertIn("python3 arac/gunluk_yedek.py son", self.isi(self.gunluk, "yedek_kontrol"))
        g = self.isi(self.gunluk, "guncelle")
        self.assertIn("needs: yedek_kontrol", g)
        self.assertIn("if: ${{ !cancelled() && needs.yedek_kontrol.outputs.calissin != 'false' }}", g)

    def test_atlanan_calisma_youtube_ve_siteyi_calistirmaz(self):
        for metin, asil in ((self.yt, "oku"), (self.site, "yayinla")):
            k = self.isi(metin, "yedek_kontrol")
            self.assertIn("github.event.workflow_run.event == 'schedule'", k)
            self.assertIn('python3 arac/gunluk_yedek.py tetik "$CALISMA"', k)
            self.assertIn("actions: read", k)
            a = self.isi(metin, asil)
            self.assertIn("needs: yedek_kontrol", a)
            self.assertIn("!cancelled()", a)
            self.assertIn("needs.yedek_kontrol.outputs.calissin != 'false'", a)
            self.assertIn("github.event.workflow_run.conclusion == 'success'", a)

    def test_atlanan_calisma_suren_site_yayinini_iptal_etmez(self):
        self.assertIn("cancel-in-progress: ${{ github.event.workflow_run.event != 'schedule' }}", self.site)

    def test_is_adi_kodla_ayni(self):
        self.assertTrue(self.isi(self.gunluk, GY.IS_ADI))


if __name__ == "__main__":
    unittest.main()
