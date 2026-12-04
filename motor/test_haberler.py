"""
motor/haberler.py: elle yazılan duyurular ("gun" ile süreli olanlar dahil) ve data/duyurular.json'un kendisi.
Ağa çıkmaz. Kullanım:  python motor/test_haberler.py
"""
import datetime
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import haberler as H  # noqa: E402

GUN = 86400
BASLANGIC = int(datetime.datetime(2026, 12, 4, tzinfo=datetime.timezone.utc).timestamp())
# 0.7.0 ve sonrası uygulamaların okuduğu alanlar; duyuru bunların dışında alan taşımamalı
DUYURU_ALANLARI = {"id", "tur", "baslik", "ozet", "url", "tarih", "kaynak", "dil", "orijinal", "diller"}


def _dosya(duyurular):
    f = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, encoding="utf-8")
    json.dump({"duyurular": duyurular}, f, ensure_ascii=False)
    f.close()
    return f.name


class SureliDuyuru(unittest.TestCase):
    def setUp(self):
        self.yol = _dosya([
            {"id": "kisa", "tarih": "2026-12-04", "gun": 14, "baslik": "Kısa", "ozet": "o"},
            {"id": "uzun", "tarih": "2026-12-04", "baslik": "Uzun", "ozet": "o"},
        ])
        self.addCleanup(os.remove, self.yol)

    def _idler(self, gun_sonra):
        return {d["id"] for d in H.elle_duyurular(BASLANGIC + gun_sonra * GUN, self.yol)}

    def test_14_gun_boyunca_listede(self):
        self.assertEqual(self._idler(13.9), {"duyuru-kisa", "duyuru-uzun"})

    def test_14_gunden_sonra_duser(self):
        self.assertEqual(self._idler(14.1), {"duyuru-uzun"})

    def test_gunsuz_duyuru_45_gun_kalir(self):
        simdi = BASLANGIC + 40 * GUN
        kalan = H.birlestir([], H.elle_duyurular(simdi, self.yol), simdi)
        self.assertEqual([h["id"] for h in kalan], ["duyuru-uzun"])

    def test_yayindaki_suresi_dolan_duyuru_kalkar(self):
        eski = H.elle_duyurular(BASLANGIC + GUN, self.yol)          # dün yayinda ikisi de vardı
        simdi = BASLANGIC + 15 * GUN
        kalan = H.birlestir(eski, H.elle_duyurular(simdi, self.yol), simdi)
        self.assertEqual([h["id"] for h in kalan], ["duyuru-uzun"])

    def test_gun_alani_yayina_yazilmaz(self):
        for d in H.elle_duyurular(BASLANGIC, self.yol):
            self.assertLessEqual(set(d), DUYURU_ALANLARI)


class GercekDuyurular(unittest.TestCase):
    """data/duyurular.json'daki 0.9.0 duyurusu."""

    def setUp(self):
        self.duyuru = {d["id"]: d for d in H.elle_duyurular(BASLANGIC)}["duyuru-surum-0-9-0"]

    def test_yedi_dil_elle_yazili(self):
        self.assertEqual(set(self.duyuru["diller"]), set(H.DILLER))
        for dil, m in self.duyuru["diller"].items():
            self.assertTrue(m["baslik"] and m["ozet"], dil)
        self.assertEqual(self.duyuru["baslik"], "Kaldırır Mı? 0.9.0 yayında")
        self.assertEqual(self.duyuru["diller"]["en"]["baslik"], "Will It Run? 0.9.0 is out")

    def test_ceviri_gerekmez_ve_metinler_degismez(self):
        once = json.loads(json.dumps(self.duyuru))
        with tempfile.TemporaryDirectory() as d:
            yeni = H.cevir([self.duyuru], anahtar="", onbellek_yolu=os.path.join(d, "o.json"))
        self.assertEqual(yeni, 0)
        self.assertEqual(self.duyuru["diller"], once["diller"])
        self.assertEqual((self.duyuru["baslik"], self.duyuru["dil"]), (once["baslik"], "tr"))
        self.assertNotIn("ceviri", self.duyuru)
        self.assertEqual(H.eksik_dil_sayisi([self.duyuru]), 0)

    def test_18_aralikta_duser(self):
        ids = {d["id"] for d in H.elle_duyurular(BASLANGIC + 15 * GUN)}
        self.assertNotIn("duyuru-surum-0-9-0", ids)


if __name__ == "__main__":
    unittest.main(verbosity=2)
