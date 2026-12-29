"""
Yetişkin içerik kuralı (motor/yetiskin.py, arac/gunluk.py, data/haric_oyunlar.json) ve listeden çıkan oyunların
sitedeki / günlük işteki izleri. Ağa çıkılmaz (Steam yanıtları sahte).  python arac/test_yetiskin.py
"""
import json
import os
import re
import sys
import tempfile
import unittest
import urllib.parse
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for k in ("arac", "motor", "site"):
    sys.path.insert(0, os.path.join(KOK, k))
import gunluk as G  # noqa: E402
import haberler  # noqa: E402
import topluluk_kalibrasyon  # noqa: E402
import uret  # noqa: E402
import uygulama_verisi  # noqa: E402
import yetiskin as Y  # noqa: E402

CIKAN = {1809530, 459820, 777130, 333600, 420110, 602520, 782250, 385800, 611790, 4873800, 2415010, 1227890, 2429860,
         383080, 1335200, 760460}
# Yanlış çıkarma olmasın: MiSide, Muse Dash, Soul Dossier, 1121910, Cyberpunk 2077, The Witcher 3, Baldur's Gate 3,
# Drunken Goddess Reflux, Hatred
KALAN = {2527500, 774171, 1520470, 1121910, 1091500, 292030, 1086940, 4150720, 341940}


def oku(*p):
    with open(os.path.join(KOK, *p), encoding="utf-8") as f:
        return json.load(f)


def steam(ekler, numaralar, etiketler=None, kapali=(), sayac=None):
    """Sahte Steam: ekler {appid: [(id, ad)]}, numaralar {appid: [içerik numarası]}; kapali: yanıt vermeyen ülkeler."""
    def indir(url):
        if sayac is not None:
            sayac.append(url)
        if "dlcforapp" in url:
            a, cc = int(re.search(r"appid=(\d+)", url).group(1)), re.search(r"cc=(\w+)", url).group(1)
            if a not in ekler or cc in kapali:
                return {"status": 2}
            return {"status": 1, "dlc": [{"id": i, "name": ad} for i, ad in ekler[a]]}
        ids = [x["appid"] for x in json.loads(urllib.parse.unquote(url.split("input_json=")[1]))["ids"]]
        return {"response": {"store_items": [
            {"id": i, "success": 1, "content_descriptorids": numaralar.get(i, []),
             "tags": [{"tagid": t, "weight": 1} for t in (etiketler or {}).get(i, [])]} for i in ids]}}
    return indir


class Kural(unittest.TestCase):
    def neden(self, *a, **k):
        return Y.neden(Y.bilgi(10, steam(*a, **k), bekle=lambda s: None))

    def test_oyunun_kendisi(self):
        self.assertIn("3", self.neden({10: []}, {10: [1, 3, 5]}))
        self.assertIn("4", self.neden({10: []}, {10: [1, 4, 5]}))

    def test_ek_icerik_adiyla_yazilir(self):
        n = self.neden({10: [(11, "Müzik"), (12, "18+ Patch")]}, {10: [1, 5], 12: [1, 3, 4, 5]})
        self.assertIn("18+ Patch", n)
        self.assertNotIn("Müzik", n)

    def test_genel_yetiskin_notlari_yetmez(self):
        # Cyberpunk 2077 [1,2,5], The Witcher 3 [1,5], Baldur's Gate 3 [1,2,5]
        self.assertIsNone(self.neden({10: [(11, "Ek")]}, {10: [1, 2, 5], 11: [1, 2, 5]}))

    def test_50den_cok_ek_icerik_paketlenir(self):
        sayac = []
        ekler = [(100 + i, f"Ek {i}") for i in range(120)]
        self.assertIn("Ek 119", self.neden({10: ekler}, {219: [3]}, sayac=sayac))
        self.assertEqual(sum("GetItems" in u for u in sayac), 3)

    def test_bir_ulkede_yoksa_oteki_denenir(self):
        self.assertIn("3", self.neden({10: []}, {10: [3]}, kapali=("us",)))     # ör. Zula: ABD mağazasında yok
        self.assertIsNone(Y.bilgi(99, steam({}, {}), bekle=lambda s: None))     # hiçbirinde yok: bilinmiyor

    def test_yanit_yoksa_hata_verir(self):
        for yanit in (None, [], {}, "bozuk"):
            with self.assertRaises(Y.YanitYok):
                Y.bilgi(10, lambda u: yanit, bekle=lambda s: None)
        # Ek içerik listesi geldi ama içerik numaraları gelmedi: "temiz" sayılmaz
        yarim = steam({10: []}, {})
        with self.assertRaises(Y.YanitYok):
            Y.bilgi(10, lambda u: yarim(u) if "dlcforapp" in u else None, bekle=lambda s: None)

    def test_supheli_yalniz_uyaridir(self):
        b = Y.bilgi(10, steam({10: []}, {10: [1, 5]}, {10: [12095, 122]}), bekle=lambda s: None)
        self.assertIsNone(Y.neden(b))
        self.assertTrue(Y.supheli(b))
        b = Y.bilgi(10, steam({10: []}, {10: [1, 5]}, {10: [122, 19, 21, 12095]}), bekle=lambda s: None)
        self.assertFalse(Y.supheli(b))


class Gunluk(unittest.TestCase):
    BUGUN = "2026-12-24"

    def setUp(self):
        self.k = tempfile.TemporaryDirectory()
        self.addCleanup(self.k.cleanup)
        self.d = os.path.join(self.k.name, "data")
        self.y = os.path.join(self.k.name, "yayin")
        os.makedirs(self.d)
        os.makedirs(self.y)
        for ad, v in (("oyunlar.json", [{"appid": 100, "ad": "Listede"}]),
                      ("haric_oyunlar.json", {"_aciklama": "a", "oyunlar": {"500": {"ad": "Elle", "neden": "n", "tarih": "t"}},
                                              "istisna": {}})):
            G.yaz(os.path.join(self.d, ad), v)
        G.yaz(os.path.join(self.y, "oyunlar.json"), [{"id": 100, "ad": "Listede", "sira": 0}, {"id": -1, "ad": "Dışı", "sira": 1}])
        for y in (mock.patch.multiple(G, DATA=self.d, YAYIN=self.y, GUNLUK=os.path.join(self.d, "gunluk_oyunlar.json"),
                                      ATLANAN=os.path.join(self.d, "gunluk_atlanan.json"), BEKLEME=0),
                  mock.patch.object(G.time, "sleep"),
                  mock.patch.object(G.S, "oyun_sorgula", side_effect=lambda a, **_: ("tamam", self.detay(a)))):
            y.start()
            self.addCleanup(y.stop)
        self.turler = {}

    def detay(self, a):
        return {"appid": a, "ad": f"Oyun {a}", "inceleme": 5000, "turler": self.turler.get(a, ["Action"]),
                "gereksinim": {"minimum": {"ham": "GPU: RTX 3060"}, "onerilen": {"ham": ""}}}

    def ekle(self, idler, indir):
        with mock.patch.object(G.S, "indir", side_effect=lambda u, **_: indir(u)):
            return G.oyunlari_ekle({a: "elle" for a in idler}, self.BUGUN)

    def haric(self):
        return G.oku(os.path.join(self.d, "haric_oyunlar.json"), {})

    def rapor(self, bugun=BUGUN):
        return "\n".join(G.yetiskin_satirlari(bugun))

    def test_elenen_kaydedilir_ve_raporda_ad_numara_neden_yazar(self):
        self.turler[203] = ["Action", "Nudity"]
        self.assertEqual(self.ekle([201, 202, 203], steam({201: [], 202: [(9, "18+ DLC")], 203: []}, {9: [3, 4]})), ["Oyun 201"])
        self.assertEqual([g["appid"] for g in G.oku(G.GUNLUK, [])], [201])
        h = self.haric()
        self.assertEqual(set(h["oyunlar"]), {"500", "202", "203"})
        self.assertEqual(h["_aciklama"], "a")
        self.assertEqual(h["oyunlar"]["202"]["kaynak"], "otomatik")
        r = self.rapor()
        for x in ("Oyun 202", "202", "18+ DLC", "Oyun 203", "Nudity", "istisna"):
            self.assertIn(x, r)
        self.assertNotIn("Elle", r)                          # elle çıkarılanlar her gün tekrarlanmaz
        self.assertIn("Oyun 202", self.rapor("2026-12-30"))  # hızlı istek işinin eledikleri de kaçmasın: 7 gün yazar
        self.assertNotIn("Oyun 202", self.rapor("2027-01-05"))
        sayac = []
        self.ekle([202], steam({}, {}, sayac=sayac))
        self.assertEqual(sayac, [])                          # bir daha sorulmaz

    def test_istisna_elenen_oyunu_geri_getirir(self):
        kotu = steam({202: []}, {202: [3]})
        self.ekle([202], kotu)
        h = self.haric()
        h["istisna"]["202"] = {"ad": "Oyun 202", "neden": "yanlış elendi"}
        G.yaz(os.path.join(self.d, "haric_oyunlar.json"), h)
        with mock.patch.object(G.S, "indir", return_value={}):
            aday = G.adaylar()
        self.assertEqual(aday.get(202), "elle")              # listelerde görünmese de yeniden aday
        self.assertEqual(self.ekle(aday, kotu), ["Oyun 202"])
        self.assertNotIn("Oyun 202", self.rapor())

    def test_steam_yanit_vermezse_oyun_ertesi_gune_kalir(self):
        self.assertEqual(self.ekle([201, 202, 203, 204, 205], lambda u: None), [])
        self.assertEqual(G.S.oyun_sorgula.call_count, 3)      # üst üste 3 yanıtsızda durur, işi uzatmaz
        self.assertEqual(G.oku(G.ATLANAN, {}), {})
        self.assertEqual(set(self.haric()["oyunlar"]), {"500"})
        self.assertIn("Oyun 201", self.rapor())
        self.assertEqual(self.ekle([201], steam({201: []}, {})), ["Oyun 201"])

    def test_listedeki_oyun_silinmez_uyarilir(self):
        yol = os.path.join(self.d, "yetiskin_kontrol.json")
        liste = G.oku(os.path.join(self.y, "oyunlar.json"), [])
        s = Y.listeyi_kontrol_et(liste, self.BUGUN, steam({100: [(9, "Adult Patch")]}, {9: [3]}), yol, bekle=lambda s: None)
        self.assertEqual((s["sorulan"], s["hata"]), (1, 0))  # Steam dışı (-1) sorulmaz
        self.assertEqual(set(self.haric()["oyunlar"]), {"500"})
        r = self.rapor()
        for x in ("UYARI", "Listede", "100", "Adult Patch"):
            self.assertIn(x, r)
        self.assertIn("Adult Patch", self.rapor("2027-02-01"))   # karar verilene kadar her gün
        # aynı gün ikinci çalıştırma yeniden sormaz
        self.assertEqual(Y.listeyi_kontrol_et(liste, self.BUGUN, steam({}, {}), yol, bekle=lambda s: None)["sorulan"], 0)
        # istisnaya eklenince uyarı susar
        h = self.haric()
        h["istisna"]["100"] = {"ad": "Listede", "neden": "n"}
        G.yaz(os.path.join(self.d, "haric_oyunlar.json"), h)
        self.assertNotIn("Adult Patch", self.rapor())

    def test_kontrol_sirayla_doner_ve_yanitsizda_durur(self):
        yol = os.path.join(self.d, "yetiskin_kontrol.json")
        liste = [{"id": i, "ad": str(i)} for i in range(1, 9)]
        iyi = steam({i: [] for i in range(1, 9)}, {})
        Y.listeyi_kontrol_et(liste, "2026-12-24", iyi, yol, en_fazla=5, bekle=lambda s: None)
        Y.listeyi_kontrol_et(liste, "2026-12-25", iyi, yol, en_fazla=5, bekle=lambda s: None)
        t = G.oku(yol, {})["oyunlar"]
        self.assertEqual({a for a, g in t.items() if g == "2026-12-25"}, {"6", "7", "8", "1", "2"})
        s = Y.listeyi_kontrol_et(liste, "2026-12-26", lambda u: None, yol, en_fazla=5, bekle=lambda s: None)
        self.assertEqual((s["sorulan"], s["hata"]), (0, 3))
        self.assertEqual(G.oku(yol, {})["oyunlar"], t)


class Yayin(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.oyunlar = oku("yayin", "oyunlar.json")
        cls.idler = {o["id"] for o in cls.oyunlar}
        cls.haric = oku("data", "haric_oyunlar.json")

    def test_liste(self):
        self.assertEqual(CIKAN & self.idler, set())
        self.assertEqual(KALAN - self.idler, set())
        self.assertEqual(uygulama_verisi.haric_oyunlar() & self.idler, set())
        self.assertLessEqual(CIKAN, uygulama_verisi.haric_oyunlar())
        self.assertIn("341940", self.haric["istisna"])
        for a, k in self.haric["oyunlar"].items():
            self.assertTrue(k.get("ad") and k.get("neden") and k.get("tarih"), a)

    def test_istisna_haric_sayilmaz(self):
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, "h.json")
            G.yaz(yol, {"oyunlar": {"1": {}, "2": {}}, "istisna": {"2": {}}})
            self.assertEqual(uygulama_verisi.haric_oyunlar(yol), {1})

    def test_bozuk_haric_dosyasi_bos_sayilmaz(self):
        # Sessizce boş sayılsaydı çıkarılan oyunlar yayına geri dönerdi
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, "h.json")
            self.assertEqual(uygulama_verisi.haric_oyunlar(yol), set())      # dosya yok
            with open(yol, "w", encoding="utf-8") as f:
                f.write('{"oyunlar": {"1": {},}}')
            with self.assertRaises(ValueError):
                uygulama_verisi.haric_oyunlar(yol)

    def test_eski_haberler_yayindan_kalkar(self):
        h = [{"id": "steam-1", "tur": "oyun", "oyunId": 459820}, {"id": "steam-2", "tur": "oyun", "oyunId": 730},
             {"id": "d", "tur": "duyuru"}]
        self.assertEqual([x["id"] for x in haberler.haricsiz(h)], ["steam-2", "d"])

    def test_kalibrasyon_cikan_oyunun_bildirimiyle_bozulmaz(self):
        with open(os.path.join(KOK, "yayin", "parcalar.json"), encoding="utf-8") as f:
            parcalar = json.load(f)
        gpu = next(x["ad"] for x in parcalar["gpu"] if x["ad"] == "RTX 4060")
        cpu = next(x["ad"] for x in parcalar["cpu"] if "12400F" in x["ad"])
        gruplar = [{"oyun_id": i, "gpu": gpu, "cpu": cpu, "ram": 16, "ayar": "yuksek", "harita": "", "fps": 70,
                    "cihaz_sayisi": 5} for i in (459820, 1091500)]
        k = topluluk_kalibrasyon.katsayilari_hesapla(gruplar, self.oyunlar, parcalar, {})
        self.assertEqual(set(k), {"1091500"})


class SiteIzleri(unittest.TestCase):
    def test_kaldirilan_oyunun_adresi_ana_sayfaya_gider(self):
        kaldirilan = oku("data", "site_eski_adresler.json")["kaldirilan"]
        self.assertEqual(set(kaldirilan.values()), CIKAN)
        with tempfile.TemporaryDirectory() as d:
            s = uret.Site(os.path.join(d, "s"))
            s.oyunlar, s.kartlar = s.oyunlar[:12], s.kartlar[:2]
            s.uret(onceki_okuyucu=lambda: {})
            harita = open(os.path.join(s.cikti, "sitemap.xml"), encoding="utf-8").read()
            ara = {x["s"] for x in json.load(open(os.path.join(s.cikti, "ara.json"), encoding="utf-8"))}
            for adres in kaldirilan:
                for klasor, hedef in (("oyun", "/"), ("en/game", "/en/")):
                    sayfa = open(os.path.join(s.cikti, klasor, adres, "index.html"), encoding="utf-8").read()
                    self.assertIn(f'content="0; url={s.url}{hedef}"', sayfa)
                    self.assertIn('name="robots" content="noindex"', sayfa)
                self.assertNotIn(f"/{adres}/", harita)
                self.assertNotIn(adres, ara)

    def test_geri_gelen_oyunun_sayfasi_ezilmez(self):
        with tempfile.TemporaryDirectory() as d:
            s = uret.Site(os.path.join(d, "s"))
            s.oyunlar, s.kartlar = s.oyunlar[:3], s.kartlar[:1]
            o = s.oyunlar[0]
            with mock.patch.object(s, "kaldirilan_adresler", return_value={o["_slug"]: o["id"]}):
                s.uret(onceki_okuyucu=lambda: {})
            self.assertNotIn("noindex", open(os.path.join(s.cikti, "oyun", o["_slug"], "index.html"), encoding="utf-8").read())


if __name__ == "__main__":
    unittest.main()
