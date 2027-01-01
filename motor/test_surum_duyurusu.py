"""motor/surum_duyurusu.py testleri: python motor/test_surum_duyurusu.py"""
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import haberler  # noqa: E402
import surum_duyurusu as S  # noqa: E402

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DUYURU_METNI = """{
 "aciklama": "x",
 "duyurular": [
  {"id": "surum-0-9-0", "tarih": "2026-12-04", "baslik": "0.9.0", "ozet": "", "url": ""},
  {"id": "windows-store", "tarih": "2026-11-30", "baslik": "Store", "ozet": "", "url": ""}
 ]
}
"""

# uygulama.json'a gerektiğinde elle eklenen alanlar (uygulama: lib/guncelleme.dart, dort_k.dart, uzaktan_ayar.dart)
ISTEGE_BAGLI = {"veriSemasi", "dortK", "dortKTarih", "topluluk", "pro"}


class Ortam(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d)
        self.uyg = os.path.join(self.d, "uygulama.json")
        self.duy = os.path.join(self.d, "duyurular.json")
        self.notlar = os.path.join(self.d, "surum_notlari.json")
        self.durum = os.path.join(self.d, "surum_duyurusu.json")
        self.uygulama("0.10.1", "0.10.1")
        with open(self.duy, "w", encoding="utf-8") as f:
            f.write(DUYURU_METNI)
        self.not_yaz({"0.10.1": {"baslik": "0.10 yayında", "ozet": "Ekip modu \"x\""}})

    def uygulama(self, android, windows):
        with open(self.uyg, "w", encoding="utf-8") as f:
            json.dump({"sema": 1, "android": {"enAz": "0.8.0", "son": android},
                       "windows": {"enAz": "0.8.0", "son": windows}}, f)

    def not_yaz(self, notlar):
        with open(self.notlar, "w", encoding="utf-8") as f:
            json.dump({"aciklama": "", "notlar": notlar}, f, ensure_ascii=False)

    def calistir(self, bugun="2026-12-12"):
        return S.surum_duyurusu_ekle(bugun, self.uyg, self.duy, self.notlar, self.durum)

    def duyurular(self):
        return json.load(open(self.duy, encoding="utf-8"))["duyurular"]


class Surum(unittest.TestCase):
    def test_en_yeni_surum_sayisal(self):
        self.assertEqual(S.en_yeni_surum({"sema": 1, "android": {"son": "0.9.0"}, "windows": {"son": "0.10.1"}}), "0.10.1")
        self.assertEqual(S.en_yeni_surum({"android": {"son": "0.10.2"}, "windows": {"son": "0.10.10"}}), "0.10.10")
        self.assertIsNone(S.en_yeni_surum({"sema": 1, "android": {"son": "x"}}))
        self.assertEqual(S.duyuru_id("0.10.1"), "surum-0-10-1")


class Ekleme(Ortam):
    def test_yoksa_notlardan_eklenir_ve_bicim_korunur(self):
        r = self.calistir()
        self.assertEqual(r, {"surum": "0.10.1", "durum": "eklendi"})
        d = self.duyurular()
        self.assertEqual(d[0], {"id": "surum-0-10-1", "tarih": "2026-12-12", "baslik": "0.10 yayında",
                                "ozet": "Ekip modu \"x\"", "url": ""})
        self.assertEqual(len(d), 3)
        satirlar = open(self.duy, encoding="utf-8").read().splitlines()
        self.assertTrue(satirlar[3].startswith('  {"id": "surum-0-10-1"'))   # tek satır, listenin başı
        self.assertEqual(satirlar[4], DUYURU_METNI.splitlines()[3])         # eski satırlar aynen
        # ikinci çalıştırma: zaten var
        self.assertEqual(self.calistir()["durum"], "var")
        self.assertEqual(len(self.duyurular()), 3)

    def test_iki_platformdan_buyugu(self):
        self.uygulama("0.10.1", "0.9.0")
        self.assertEqual(self.calistir()["surum"], "0.10.1")

    def test_not_yoksa_eklenmez_uyari(self):
        self.uygulama("0.10.2", "0.10.2")
        r = self.calistir()
        self.assertEqual(r, {"surum": "0.10.2", "durum": "not_eksik"})
        self.assertEqual(len(self.duyurular()), 2)
        self.assertIn("Sürüm notu eksik: 0.10.2", S.rapor_satiri(r))

    def test_elle_silinen_tekrar_eklenmez(self):
        self.assertEqual(self.calistir()["durum"], "eklendi")
        with open(self.duy, "w", encoding="utf-8") as f:
            f.write(DUYURU_METNI)                                      # elle silindi
        r = self.calistir()
        self.assertEqual(r["durum"], "silinmis")
        self.assertEqual(len(self.duyurular()), 2)

    def test_elle_yazilan_duyuru_gorulmus_sayilir(self):
        S.duyuru_ekle({"id": "surum-0-10-1", "tarih": "2026-12-09", "baslik": "elle", "ozet": "", "url": ""}, self.duy)
        self.assertEqual(self.calistir()["durum"], "var")
        self.assertEqual(json.load(open(self.durum))["gorulen"], ["0.9.0", "0.10.1"])
        with open(self.duy, "w", encoding="utf-8") as f:
            f.write(DUYURU_METNI)
        self.assertEqual(self.calistir()["durum"], "silinmis")

    def test_bos_liste_ve_haberler_okur(self):
        with open(self.duy, "w", encoding="utf-8") as f:
            f.write('{\n "duyurular": [\n ]\n}\n')
        self.assertEqual(self.calistir()["durum"], "eklendi")
        h = haberler.elle_duyurular(self.duy)
        self.assertEqual([x["id"] for x in h], ["duyuru-surum-0-10-1"])
        self.assertEqual(h[0]["diller"], {"tr": {"baslik": "0.10 yayında", "ozet": "Ekip modu \"x\""}})


class IstegeBagliAlanlar(Ortam):
    def test_gunluk_is_elle_eklenen_alanlari_silmez(self):
        """"pro", "dortK" gibi alanlar elle yazılır; günlük iş ve site dosyayı yalnız okur, tek baytı değişmez"""
        veri = {"sema": 1, "android": {"enAz": "0.8.0", "son": "0.10.1"}, "windows": {"enAz": "0.8.0", "son": "0.10.1"},
                "dortK": "acik", "dortKTarih": "2027-03-15", "topluluk": "acik", "pro": "cikti", "veriSemasi": 1, "yeniAlan": [1]}
        with open(self.uyg, "w", encoding="utf-8") as f:
            json.dump(veri, f)
        with open(self.uyg, "rb") as f:
            once = f.read()
        for beklenen in ("eklendi", "var"):
            r = S.surum_duyurusu_ekle("2027-01-01", self.uyg, self.duy, self.notlar, self.durum)
            self.assertEqual(r, {"surum": "0.10.1", "durum": beklenen})
        self.assertTrue(S.magazada(veri, (0, 10, 1)))
        with open(self.uyg, "rb") as f:
            self.assertEqual(f.read(), once)


class GercekDosyalar(unittest.TestCase):
    def test_uygulama_json(self):
        u = json.load(open(os.path.join(KOK, "yayin", "uygulama.json"), encoding="utf-8"))
        self.assertEqual(set(u) - ISTEGE_BAGLI, {"sema", "android", "windows"})
        for p in ("android", "windows"):
            self.assertEqual(u[p]["enAz"], "0.8.0")
            self.assertGreaterEqual(S.surum_sayisi(u[p]["son"]), (0, 12, 1), "0.12.1 iki mağazada da yayında (2026-12-26)")
        notlar = json.load(open(os.path.join(KOK, "data", "surum_notlari.json"), encoding="utf-8"))["notlar"]
        self.assertIn(S.en_yeni_surum(u), notlar, "yayındaki sürümün notu hazır olmalı")

    def test_0_11_0_notu_hazir_uygulama_json_guncellenince_eklenir(self):
        gercek = os.path.join(KOK, "data", "surum_notlari.json")
        notu = json.load(open(gercek, encoding="utf-8"))["notlar"]["0.11.0"]
        with tempfile.TemporaryDirectory() as d:
            yol = {a: os.path.join(d, a) for a in ("uygulama", "duyurular", "durum")}
            with open(yol["duyurular"], "w", encoding="utf-8") as f:
                f.write(DUYURU_METNI)
            for son, beklenen in (("0.10.1", "0.10.1"), ("0.11.0", "0.11.0")):
                with open(yol["uygulama"], "w", encoding="utf-8") as f:
                    json.dump({"android": {"son": son}, "windows": {"son": "0.10.1"}}, f)
                r = S.surum_duyurusu_ekle("2026-12-23", yol["uygulama"], yol["duyurular"], gercek, yol["durum"])
                self.assertEqual(r, {"surum": beklenen, "durum": "eklendi"})
            ilk = json.load(open(yol["duyurular"], encoding="utf-8"))["duyurular"][0]
        self.assertEqual((ilk["id"], ilk["baslik"], ilk["ozet"]), ("surum-0-11-0", notu["baslik"], notu["ozet"]))

    def test_yayinlanan_surumlerin_duyurulari_gercek_tarihleriyle(self):
        d = json.load(open(os.path.join(KOK, "data", "duyurular.json"), encoding="utf-8"))["duyurular"]
        tarih = {x["id"]: x["tarih"] for x in d}
        self.assertEqual(len(tarih), len(d), "id'ler benzersiz")
        self.assertEqual({i: tarih.get(i) for i in ("surum-0-8-0", "surum-0-10-2", "surum-0-11-0")},
                         {"surum-0-8-0": "2026-12-02", "surum-0-10-2": "2026-12-13", "surum-0-11-0": "2026-12-19"})
        self.assertNotIn("surum-0-10-3", tarih, "yayınlandığı doğrulanamadı")
        self.assertEqual([x["tarih"] for x in d], sorted((x["tarih"] for x in d), reverse=True), "yeniden eskiye")
        for x in d:
            self.assertTrue(x["baslik"] and x["ozet"], x["id"])
        notu = json.load(open(os.path.join(KOK, "data", "surum_notlari.json"), encoding="utf-8"))["notlar"]["0.11.0"]
        k = next(x for x in d if x["id"] == "surum-0-11-0")
        self.assertEqual((k["baslik"], k["ozet"]), (notu["baslik"], notu["ozet"]))

    def test_gunluk_is_0_11_1_duyurusunu_tam_bir_kez_ekler_0_11_2_yi_eklemez(self):
        """Gerçek dosyaların kopyasıyla; 0.11.1 yayında, 0.11.2'nin yalnız notu hazır. Günlük iş 0.11.1'i gerçekten
        ekledikten sonra da geçerli kalsın diye 0.11.1 ve sonrasının kaydı kopyadan çıkarılır."""
        gercek = os.path.join(KOK, "data", "surum_notlari.json")
        notlar = json.load(open(gercek, encoding="utf-8"))["notlar"]
        self.assertIn("0.11.2", notlar)
        duyurular = json.load(open(os.path.join(KOK, "data", "duyurular.json"), encoding="utf-8"))["duyurular"]
        gorulen = json.load(open(os.path.join(KOK, "data", "surum_duyurusu.json"), encoding="utf-8"))["gorulen"]
        gorulen = [s for s in gorulen if S.surum_sayisi(s) < (0, 11, 1)]
        eski = [x for x in duyurular if not x["id"].startswith("surum-")
                or S.surum_sayisi(x["id"][6:].replace("-", ".")) < (0, 11, 1)]
        with tempfile.TemporaryDirectory() as g:
            uyg, duy, durum = (os.path.join(g, a) for a in ("uygulama.json", "duyurular.json", "durum.json"))
            for yol, veri in ((uyg, {"android": {"son": "0.11.1"}, "windows": {"son": "0.11.1"}}),
                              (duy, {"duyurular": eski}), (durum, {"gorulen": gorulen})):
                with open(yol, "w", encoding="utf-8") as f:
                    json.dump(veri, f, ensure_ascii=False, indent=1)
            sonuclar = [S.surum_duyurusu_ekle(gun, uyg, duy, gercek, durum)
                        for gun in ("2026-12-23", "2026-12-23", "2026-12-24")]
            yeni = json.load(open(duy, encoding="utf-8"))["duyurular"]
        self.assertEqual(sonuclar, [{"surum": "0.11.1", "durum": x} for x in ("eklendi", "var", "var")])
        self.assertEqual(yeni, [{"id": "surum-0-11-1", "tarih": "2026-12-23", "url": "", **notlar["0.11.1"]}] + eski)

    def test_0_12_1_notu(self):
        n = json.load(open(os.path.join(KOK, "data", "surum_notlari.json"), encoding="utf-8"))["notlar"]["0.12.1"]
        self.assertEqual(n, {
            "baslik": "0.12.1 yayında: Yılbaşı teması ve daha doğru FPS",
            "ozet": "FPS artık ekran kartına ve ayara göre her oyunda ayrı hesaplanıyor. Parça araması yazım hatasını da "
                    "anlıyor; listede olmayan ekran kartını ya da işlemciyi tek dokunuşla isteyebiliyorsun. 3 Ocak'a "
                    "kadar ana sayfada kar ve yeni yıla geri sayım var."})

    def test_0_10_1_duyurusu_ve_notu(self):
        d = json.load(open(os.path.join(KOK, "data", "duyurular.json"), encoding="utf-8"))["duyurular"]
        k = next(x for x in d if x["id"] == "surum-0-10-1")
        self.assertEqual((k["tarih"], k["url"]), ("2026-12-09", ""))
        self.assertEqual(k["baslik"], "0.10 yayında: Ekip modu, Steam'den içe aktarma ve fazlası")
        self.assertTrue(k["ozet"].startswith("Ekip moduyla arkadaşlarınla"))
        notlar = json.load(open(os.path.join(KOK, "data", "surum_notlari.json"), encoding="utf-8"))["notlar"]
        self.assertNotIn("0.10.2", notlar)
        self.assertEqual(notlar["0.10.1"]["baslik"], k["baslik"])


if __name__ == "__main__":
    unittest.main()
