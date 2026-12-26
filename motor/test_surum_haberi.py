"""motor/surum_haberi.py ve haberler.py'deki sürüm haberi testleri: python motor/test_surum_haberi.py"""
import contextlib
import copy
import json
import os
import re
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import haberler as H  # noqa: E402
import surum_duyurusu as SD  # noqa: E402
import surum_haberi as S  # noqa: E402

SURUM = "0.12.1"
KIMLIK = "duyuru-surum-0-12-1"
DUYURU = {"id": "surum-0-12-1", "tarih": "2026-12-26", "baslik": "0.12.1 yayında", "ozet": "Kısa özet.", "url": ""}


def oku(yol):
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


class GercekVeri(unittest.TestCase):
    def test_her_surumun_haberi_eksiksiz(self):
        """0.12.1'den itibaren sürüm notu olan her sürümün kapağı, görselleri ve 7 dilde metni olmalı."""
        notlar = oku(SD.NOTLAR)["notlar"]
        surumler = [s for s in notlar if tuple(int(x) for x in s.split(".")) >= S.ILK_SURUM]
        self.assertIn(SURUM, surumler)
        for s in surumler:
            with self.subTest(surum=s):
                self.assertEqual(S.eksikler(s), [], f"Önce: python arac/haber_gorseli/uret.py {s}, sonra 7 dilin metni")

    def test_metinler_emojisiz(self):
        for ad in os.listdir(S.KLASOR):
            metin = json.dumps(oku(os.path.join(S.KLASOR, ad)), ensure_ascii=False)
            self.assertIsNone(re.search("[\u2600-\u27bf\ufe0f\U0001f000-\U0001faff]", metin), ad)


class Ortam(unittest.TestCase):
    """Gerçek 0.12.1 haberinin geçici klasördeki kopyası."""

    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d)
        self.klasor, self.gorsel = os.path.join(self.d, "haber"), os.path.join(self.d, "gorsel")
        os.makedirs(self.klasor)
        shutil.copytree(os.path.join(S.GORSEL_KLASORU, "0-12-1"), os.path.join(self.gorsel, "0-12-1"))
        self.veri = S.oku(SURUM)
        self.yaz(self.veri)

    def yaz(self, veri):
        with open(os.path.join(self.klasor, "0-12-1.json"), "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False)

    def eksikler(self):
        return S.eksikler(SURUM, self.klasor, self.gorsel)


class Eksikler(Ortam):
    def test_tam_haber(self):
        self.assertEqual(self.eksikler(), [])
        self.assertEqual(S.rapor_satiri(SURUM, self.klasor, self.gorsel), "")
        self.assertEqual(S.yayindaki(KIMLIK, self.klasor, self.gorsel), self.veri)

    def test_eksik_ya_da_bozuk_haber_yayinlanmaz(self):
        def dil_yok(v): del v["diller"]["ru"]
        def bos_yazi(v): v["diller"]["fr"]["bloklar"][0]["x"] = " "
        def ozetsiz(v): v["diller"]["en"]["ozet"] = ""
        def gorselsiz(v): v["bloklar"] = [b for b in v["bloklar"] if b["t"] != "img"]
        def kapaksiz(v): del v["kapak"]
        def baska_adres(v): v["kapak"] = "https://ornek.com/kapak.webp"
        def eksik_blok(v): v["diller"]["de"]["bloklar"].pop()
        def yeni_tur(v): v["bloklar"][0] = {"t": "tablo", "x": "a"}
        for boz, beklenen in ((dil_yok, "ru: blok yok"), (bos_yazi, "fr: 1. blok"), (ozetsiz, "en: başlık ya da özet yok"),
                              (gorselsiz, "tr: metin içi görsel yok"), (kapaksiz, "kapak"), (baska_adres, "kapak"),
                              (eksik_blok, "de: blok sırası"), (yeni_tur, "bilinmeyen blok türü")):
            with self.subTest(boz.__name__):
                v = copy.deepcopy(self.veri)
                boz(v)
                self.yaz(v)
                self.assertIn(beklenen, " | ".join(self.eksikler()))
                self.assertIsNone(S.yayindaki(KIMLIK, self.klasor, self.gorsel))

    def test_gorsel_dosyasi_yok_ya_da_buyuk(self):
        yol = os.path.join(self.gorsel, "0-12-1", "fps-de.webp")
        with open(yol, "wb") as f:
            f.write(b"0" * (S.EN_BUYUK + 1))
        self.assertEqual(self.eksikler(), ["de: görsel 200 KB'tan büyük: fps-de.webp"])
        os.remove(yol)
        self.assertEqual(self.eksikler(), ["de: görsel dosyası yok: fps-de.webp"])

    def test_rapor_satiri(self):
        self.assertIn("⚠️ Sürüm haberi görseli eksik: 0.12.2", S.rapor_satiri("0.12.2", self.klasor, self.gorsel))
        for s in ("0.11.1", "", None):       # eski sürümlerin haberi düz özet; sürüm okunamadıysa uyarı yok
            self.assertEqual(S.rapor_satiri(s, self.klasor, self.gorsel), "")
        with open(os.path.join(self.klasor, "0-12-1.json"), "w", encoding="utf-8") as f:
            f.write("bozuk {")
        self.assertIn("haber dosyası yok", S.rapor_satiri(SURUM, self.klasor, self.gorsel))

    def test_kimlikten_surum(self):
        self.assertEqual(S.duyurudan_surum(KIMLIK), SURUM)
        self.assertEqual(S.duyurudan_surum("surum-0-12-1"), SURUM)
        for k in ("duyuru-windows-store", "steam-1", "surum-x", None):
            self.assertIsNone(S.duyurudan_surum(k))


class Uretim(Ortam):
    """Günlük işin çağırdığı H.uret, geçici klasörde ve internetsiz."""

    @contextlib.contextmanager
    def internetsiz(self, duyurular):
        yol = os.path.join(self.d, "duyurular.json")
        with open(yol, "w", encoding="utf-8") as f:
            json.dump({"duyurular": duyurular}, f, ensure_ascii=False)
        yasak = mock.Mock(side_effect=AssertionError("çeviri servisi çağrıldı"))
        gercek_cevir, gercek_tam, gercek_elle, gercek_haber = H.cevir, H.tam_metin_cevir, H.elle_duyurular, S.yayindaki
        self.cevrilecek = []

        def cevir(hs, **k):
            self.cevrilecek = [(h["id"], sorted(h.get("diller") or {})) for h in hs]
            return gercek_cevir(hs, anahtar="", onbellek_yolu=os.path.join(self.d, "onbellek.json"), **k)
        with mock.patch.object(H, "cevir", cevir), \
                mock.patch.object(H, "elle_duyurular", lambda: gercek_elle(yol)), \
                mock.patch.object(H, "tam_metin_cevir", lambda ds: gercek_tam(
                    ds, anahtar="g", gonder=yasak, butce_yolu=os.path.join(self.d, "butce.json"), bekle=0)), \
                mock.patch.object(S, "yayindaki", lambda k: gercek_haber(k, self.klasor, self.gorsel)), \
                mock.patch.object(H, "nvidia_haberi", lambda i: None), \
                mock.patch.object(H.urllib.request, "urlopen", yasak), \
                mock.patch.object(H.time, "time", lambda: 1798300800):     # 2026-12-26 16:00 UTC
            yield

    def uret(self, *duyurular):
        cikti = os.path.join(self.d, "yayin")
        with self.internetsiz(list(duyurular)):
            H.uret(cikti, oyunlar=[], indir=lambda a: {}, bekle=0)
        self.dosya = os.path.join(cikti, "haber", KIMLIK + ".json")
        return {h["id"]: h for h in oku(os.path.join(cikti, "haberler.json"))["haberler"]}

    def test_detay_kapak_ve_yedi_dil(self):
        h = self.uret(DUYURU)[KIMLIK]
        self.assertIs(h["detay"], True)
        self.assertEqual(h["kapak"], self.veri["kapak"])
        self.assertEqual(self.cevrilecek, [(KIMLIK, sorted(("tr",) + S.DILLER))])       # DeepL'e iş kalmaz
        for dil in S.DILLER:
            self.assertEqual(h["diller"][dil], {a: self.veri["diller"][dil][a] for a in ("baslik", "ozet")})
        d = oku(self.dosya)
        self.assertEqual({k: d[k] for k in ("sema", "id", "tur", "baslik", "kaynak", "url", "kapak", "orijinal", "bloklar")},
                         {"sema": 1, "id": KIMLIK, "tur": "duyuru", "baslik": DUYURU["baslik"], "kaynak": "Kaldırır Mı?",
                          "url": h["url"], "kapak": self.veri["kapak"], "orijinal": "tr", "bloklar": self.veri["bloklar"]})
        self.assertEqual(d["tarih"], h["tarih"])
        self.assertEqual(d["diller"], {dil: self.veri["diller"][dil]["bloklar"] for dil in S.DILLER})

    def test_ertesi_gun_ayni_sonuc_dosya_silinmez(self):
        ilk = self.uret(DUYURU)
        with open(self.dosya, "rb") as f:
            bayt = f.read()
        self.assertEqual(self.uret(DUYURU), ilk)
        with open(self.dosya, "rb") as f:
            self.assertEqual(f.read(), bayt)

    def test_onceden_yayinlanan_duz_duyuru_yukselir(self):
        """0.12.1 duyurusu haberler.json'da düz özet olarak duruyor: günlük iş aynı kaydı detaylı yapar."""
        gorsel, self.gorsel = self.gorsel, os.path.join(self.d, "yok")
        h = self.uret(DUYURU)[KIMLIK]
        self.assertIs(h["detay"], False)       # yarım haber yayınlanmaz
        self.assertNotIn("kapak", h)
        self.assertFalse(os.path.exists(self.dosya))
        self.gorsel = gorsel
        self.assertIs(self.uret(DUYURU)[KIMLIK]["detay"], True)
        self.assertTrue(os.path.exists(self.dosya))

    def test_diger_duyurular_eskisi_gibi(self):
        eski = {**DUYURU, "id": "surum-0-11-1", "baslik": "0.11.1 yayında"}
        diger = {**DUYURU, "id": "windows-store", "baslik": "Store", "url": "https://ornek.com"}
        for h in self.uret(eski, diger).values():
            self.assertIs(h["detay"], False)
            self.assertNotIn("kapak", h)
            self.assertEqual(sorted(h["diller"]), ["tr"])
        self.assertFalse(os.path.exists(self.dosya))


if __name__ == "__main__":
    unittest.main()
