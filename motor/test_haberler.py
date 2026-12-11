"""
motor/haberler.py: elle yazılan duyurular ("gun" ile süreli olanlar dahil) ve data/duyurular.json'un kendisi.
Ağa çıkmaz. Kullanım:  python motor/test_haberler.py
"""
import datetime
import json
import os
import re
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


# biçim artığı: BBCode/HTML etiketi, yer tutucu, HTML kaçışı ("\[beta\]" gibi kaçırılmış düz köşeli parantez metindir)
ARTIK = re.compile(r"\[/?(?:b|i|u|s|p|h[1-6]|url|img|list|olist|\*|table|tr|td|th|video|previewyoutube|quote|hr)"
                   r"\b[^\]]*\]|<[^>]+>|\{STEAM_CLAN_IMAGE\}|&[a-z]+;", re.I)
ORNEK = ("[p][img src=\"{STEAM_CLAN_IMAGE}/4649813/kapak.jpg\"][/img][/p]"
         "[h2]Patch [b]1.2[/b] notes[/h2][p]Hello &amp; welcome, \\[beta\\] players![/p][p][/p]"
         "[list][*][p]Fixed [url=https://x.com]a crash[/url][/p][/*][*]Better [i]FPS[/i][/*][/list]"
         "[table][tr][td]GPU[/td][td]FPS[/td][/tr][/table]"
         "[img]{STEAM_CLAN_IMAGE}/1/ikinci.png[/img]"
         "[previewyoutube=dQw4w9WgXcQ;full][/previewyoutube]"
         "[video mp4=\"{STEAM_CLAN_IMAGE}/1/klip.mp4\" poster=\"x\"][/video]"
         "<p>HTML <b>part</b><br>second line</p><ul><li>one</li></ul><h3>Sub</h3>"
         "<img src=\"https://cdn.example.com/u.jpg\">\nhttps://store.steampowered.com/app/1")
RESIM = "https://clan.akamai.steamstatic.com/images"


class TamMetinBloklari(unittest.TestCase):
    def test_bbcode_ve_html_bloklara_doner_artik_kalmaz(self):
        b = H.bloklara_ayir(ORNEK)
        self.assertEqual(b, [
            {"t": "img", "u": f"{RESIM}/4649813/kapak.jpg"},
            {"t": "h", "x": "Patch 1.2 notes"},
            {"t": "p", "x": "Hello & welcome, [beta] players!"},
            {"t": "li", "x": "Fixed a crash"},
            {"t": "li", "x": "Better FPS"},
            {"t": "p", "x": "GPU · FPS"},
            {"t": "img", "u": f"{RESIM}/1/ikinci.png"},
            {"t": "link", "u": "https://www.youtube.com/watch?v=dQw4w9WgXcQ"},
            {"t": "link", "u": f"{RESIM}/1/klip.mp4"},
            {"t": "p", "x": "HTML part"},
            {"t": "p", "x": "second line"},
            {"t": "li", "x": "one"},
            {"t": "h", "x": "Sub"},
            {"t": "img", "u": "https://cdn.example.com/u.jpg"},
            {"t": "link", "u": "https://store.steampowered.com/app/1"},
        ])
        for x in b:
            self.assertFalse(ARTIK.search(x.get("x", "") + x.get("u", "")), x)

    def test_gorsel_yer_tutucusu_ve_kapak(self):
        self.assertEqual(H.resim_adresi("{STEAM_CLAN_IMAGE}/9/a.jpg"), f"{RESIM}/9/a.jpg")
        self.assertEqual(H.resim_adresi('"//cdn.x/a.png"'), "https://cdn.x/a.png")
        self.assertIsNone(H.resim_adresi("javascript:alert(1)"))
        b = H.bloklara_ayir(ORNEK)
        self.assertEqual(H.kapak_secimi(b), f"{RESIM}/4649813/kapak.jpg", "ilk görsel")
        self.assertEqual(H.kapak_secimi([{"t": "p", "x": "a"}], {"kapakUrl": "https://k/h.jpg"}), "https://k/h.jpg")

    def test_ozet_liste_isareti_artigi_kalmaz(self):
        self.assertEqual(H.temizle("Controls [*] Long press [/*] [*] Double [/*]"), "Controls Long press Double")


def _detay(*uzunluklar, hid="steam-1", tarih=1):
    bloklar = [{"t": "img", "u": "https://i/a.jpg"}] + [{"t": "p", "x": chr(97 + i) * n} for i, n in enumerate(uzunluklar)]
    return {"id": hid, "tur": "oyun", "tarih": tarih, "orijinal": "en", "bloklar": bloklar}


def _haber(hid="steam-1", tarih=1):
    return {"id": hid, "tur": "oyun", "baslik": "Title", "ozet": "Sum", "tarih": tarih, "orijinal": "en", "dil": "en"}


class TamMetinCevirisi(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory()
        self.addCleanup(self.d.cleanup)
        self.onbellek = os.path.join(self.d.name, "o.json")
        self.giden = []

    def gonder(self, govde):
        self.giden.append(govde)
        return {"translations": [{"text": f"{govde['target_lang']}:{m}"} for m in govde["text"]]}

    def cevir(self, haberler, detaylar, kullanilan=100_000, sinir=500_000):
        ist = {}
        H.cevir(haberler, anahtar="k:fx", gonder=self.gonder, onbellek_yolu=self.onbellek,
                kullanim=lambda: (kullanilan, sinir), detaylar=detaylar, istatistik=ist)
        return ist

    def gonderilen(self):
        return sum(len(m) for g in self.giden for m in g["text"])

    def test_haber_basina_2500_sinir_sonrasi_orijinal_ceviri_false(self):
        det = {"steam-1": _detay(1000, 1000, 1000)}
        ist = self.cevir([_haber()], det)
        self.assertEqual(ist["tam_metin_cevrilen"], 1)
        diller = det["steam-1"]["diller"]
        self.assertEqual(set(diller), set(H.DILLER) - {"en"})
        tr = diller["tr"]
        self.assertEqual(tr[0], {"t": "img", "u": "https://i/a.jpg"})
        self.assertEqual([b["x"][:3] for b in tr[1:3]], ["TR:", "TR:"])
        self.assertEqual(tr[3], {"t": "p", "x": "c" * 1000, "ceviri": False}, "2500'ü aşan blok orijinal")
        tam = [len(m) for g in self.giden for m in g["text"] if len(m) >= 1000]
        self.assertEqual(sum(tam), 2000 * 6, "her hedef dilde en fazla 2500 (burada 2000)")
        # aynı metin tekrar çevrilmez (önbellek)
        self.giden.clear()
        det2 = {"steam-1": _detay(1000, 1000, 1000)}
        self.cevir([_haber()], det2)
        self.assertEqual(self.giden, [])
        self.assertEqual(det2["steam-1"]["diller"]["de"][1]["x"], "DE:" + "a" * 1000)

    def test_kullanim_yuzde_80_ustundeyse_tam_metin_cevrilmez_baslik_cevrilir(self):
        det = {"steam-1": _detay(500)}
        h = _haber()
        ist = self.cevir([h], det, kullanilan=410_000)
        self.assertEqual(ist["tam_metin_cevrilen"], 0)
        self.assertEqual(det["steam-1"]["diller"], {})
        self.assertEqual(self.gonderilen(), (len("Title") + len("Sum")) * 6, "yalnız başlık/özet")
        self.assertEqual(h["diller"]["tr"]["baslik"], "TR:Title")
        self.assertEqual(ist["kullanim_orani"], 0.82)

    def test_yuzde_80_sinirini_gececek_haber_bolunmez_atlanir(self):
        det = {"steam-1": _detay(2000, tarih=2, hid="steam-1"), "steam-2": _detay(100, tarih=1, hid="steam-2")}
        # 400.000 - 390.000 - başlık/özet = ~9.900 karakter: 2000×6 sığmaz, 100×6 sığar
        ist = self.cevir([_haber("steam-1", 2), _haber("steam-2", 1)], det, kullanilan=390_000)
        self.assertEqual(det["steam-1"]["diller"], {})
        self.assertEqual(set(det["steam-2"]["diller"]), set(H.DILLER) - {"en"})
        self.assertEqual(ist["tam_metin_cevrilen"], 1)

    def test_kullanim_bilinmiyorsa_tam_metin_cevrilmez(self):
        det = {"steam-1": _detay(300)}
        H.cevir([_haber()], anahtar="k:fx", gonder=self.gonder, onbellek_yolu=self.onbellek, kullanim=lambda: None,
                detaylar=det)
        self.assertEqual(det["steam-1"]["diller"], {})


class DetayDosyalari(unittest.TestCase):
    def test_kapak_detay_kaynak_url_ve_silinen_haber_dosyasi(self):
        with tempfile.TemporaryDirectory() as d:
            klasor = os.path.join(d, "haber")
            os.makedirs(klasor)
            with open(os.path.join(klasor, "steam-eski.json"), "w", encoding="utf-8") as f:
                f.write("{}")
            haberler = [dict(_haber("steam-5"), kaynak="War Thunder", oyunId=236390,
                             url="https://store.steampowered.com/news/app/236390/view/5", _icerik=ORNEK),
                        dict(_haber("steam-6"), kaynak="CS2", oyunId=730, url="https://s/6", _icerik="[p]Only text[/p]"),
                        {"id": "nvidia-1", "tur": "surucu", "baslik": "x", "tarih": 1},
                        {"id": "duyuru-a", "tur": "duyuru", "baslik": "y", "tarih": 1}]
            det = H.detay_dosyalari(haberler, klasor, [{"id": 730, "kapakUrl": "https://k/730.jpg"}])
            yazilan, silinen = H.detaylari_yaz(det, klasor)
            self.assertEqual((yazilan, silinen), (2, 1))
            self.assertEqual(sorted(os.listdir(klasor)), ["steam-5.json", "steam-6.json"], "listeden düşen silinir")
            h = {x["id"]: x for x in haberler}
            self.assertEqual((h["steam-5"]["detay"], h["steam-5"]["kapak"]), (True, f"{RESIM}/4649813/kapak.jpg"))
            self.assertEqual(h["steam-6"]["kapak"], "https://k/730.jpg", "görsel yoksa oyunun kapağı")
            self.assertEqual((h["nvidia-1"]["detay"], h["duyuru-a"]["detay"]), (False, False))
            self.assertNotIn("kapak", h["nvidia-1"])
            self.assertFalse(any("_icerik" in x for x in haberler), "tam metin haberler.json'a girmez")
            dosya = json.load(open(os.path.join(klasor, "steam-5.json"), encoding="utf-8"))
            self.assertEqual((dosya["kaynak"], dosya["url"]), ("War Thunder", "https://store.steampowered.com/news/app/236390/view/5"))
            self.assertEqual(dosya["bloklar"][1], {"t": "h", "x": "Patch 1.2 notes"})
            # ertesi gün içerik gelmezse (Steam'e ulaşılamadı) önceki dosyadaki bloklar kullanılır
            ertesi = [dict(_haber("steam-5"), kaynak="War Thunder", oyunId=236390, url="u")]
            det2 = H.detay_dosyalari(ertesi, klasor)
            self.assertEqual(det2["steam-5"]["bloklar"], dosya["bloklar"])
            self.assertTrue(ertesi[0]["detay"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
