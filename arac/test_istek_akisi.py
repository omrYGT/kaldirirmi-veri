"""
Oyun isteklerinin yolu (arac/gunluk.py istenen_oyunlar ve oyunlari_ekle, arac/oyun_istegi.py): hiçbir istek kaybolmamalı,
kullanıcının yazdığı metin dosyaya, loga ve Summary'ye geçmemeli. Ağa çıkılmaz. Kullanım:  python arac/test_istek_akisi.py
"""
import contextlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import urllib.parse
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KOK, "arac"))
import gunluk as G  # noqa: E402
import oyun_istegi  # noqa: E402
import steam_veri as S  # noqa: E402
from oyun_adi import ozet  # noqa: E402

BUGUN = "2026-12-29"


def detay(appid, ad, ham="GPU: RTX 3060", yakinda=False, inceleme=5):
    return {"appid": appid, "ad": ad, "inceleme": inceleme, "turler": ["Action"], "yakinda": yakinda,
            "gereksinim": {"minimum": {"ham": ham}, "onerilen": {"ham": ""}}}


class Ortam(unittest.TestCase):
    """Geçici data/ ve yayin/ klasörleri; Supabase ve Steam sahte"""

    def setUp(self):
        k = tempfile.TemporaryDirectory()
        self.addCleanup(k.cleanup)
        self.d, self.y = os.path.join(k.name, "data"), os.path.join(k.name, "yayin")
        os.makedirs(self.d)
        os.makedirs(self.y)
        G.yaz(os.path.join(self.d, "oyunlar.json"), [
            {"appid": 100, "ad": "Assetto Corsa", "turler": ["Racing"]},
            {"appid": 101, "ad": "Türü Boş Oyun", "turler": []},
            {"appid": 102, "ad": "Resim Programı", "turler": ["Utilities"]}])
        G.yaz(os.path.join(self.d, "elle_oyunlar.json"),
              [{"appid": -1, "ad": "VALORANT", "turler": ["Action"], "takma": ["valo"]},
               {"appid": 252950, "ad": "Rocket League", "turler": ["Sports"]}])
        for y in (mock.patch.multiple(G, DATA=self.d, YAYIN=self.y, GUNLUK=os.path.join(self.d, "gunluk_oyunlar.json"),
                                      ATLANAN=os.path.join(self.d, "gunluk_atlanan.json"),
                                      ISTEKLER=os.path.join(self.d, "oyun_istekleri.json"),
                                      YOUTUBE_ISTEKLER=os.path.join(self.d, "youtube.json"), BEKLEME=0),
                  mock.patch.object(G.time, "sleep"),
                  mock.patch.object(G.yetiskin, "bilgi", return_value={"numaralar": set(), "etiketler": [], "ekler": []}),
                  mock.patch.object(G, "oyun_listesini_yaz")):
            y.start()
            self.addCleanup(y.stop)
        self.arama, self.steam, self.aranan, self.sorulan = {}, {}, [], []

    def indir(self, url, **_):
        self.assertIn("storesearch", url)
        terim = urllib.parse.unquote(url.split("term=")[1].split("&")[0])
        self.aranan.append(terim)
        s = self.arama.get(terim, [])
        return None if s is None else {"items": [{"type": "app", "id": i, "name": a} for i, a in s]}

    def sorgula(self, appid, **_):
        self.sorulan.append(appid)
        return self.steam.get(appid, ("cevapsiz", None))

    def sahte(self, istekler):
        y = contextlib.ExitStack()
        y.enter_context(mock.patch.object(
            G, "_supabase_cagir", return_value=None if istekler is None else [{"metin": m} for m in istekler]))
        y.enter_context(mock.patch.object(G.S, "indir", side_effect=self.indir))
        y.enter_context(mock.patch.object(G.S, "oyun_sorgula", side_effect=self.sorgula))
        return y

    def istenen(self, istekler, bugun=BUGUN, bitis=None):
        with self.sahte(istekler):
            return G.istenen_oyunlar(bugun, bitis)

    def hizli(self, istekler, bugun=BUGUN):
        """Hızlı işin tamamı; dönüş: Summary metni"""
        yol = os.path.join(self.d, "summary.md")
        with open(yol, "w", encoding="utf-8"):
            pass
        self.log = io.StringIO()
        with self.sahte(istekler), mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": yol}), \
                contextlib.redirect_stdout(self.log):
            oyun_istegi.main(bugun)
        with open(yol, encoding="utf-8") as f:
            return f.read()

    def atlanan(self):
        return G.oku(G.ATLANAN, {})


class SteamSorgu(unittest.TestCase):
    """steam_veri.oyun_sorgula: "oyun değil", "mağazada yok" ve "cevap yok" birbirinden ayrı"""

    def sor(self, *yanitlar):
        self.url = []
        y = iter(yanitlar)

        def indir(url, **_):
            self.url.append(url)
            return next(y)
        with mock.patch.object(S, "indir", side_effect=indir), mock.patch.object(S.time, "sleep"):
            return S.oyun_sorgula(5)

    def test_durumlar(self):
        oyun = {"5": {"success": True, "data": {"type": "game", "name": "Oyun"}}}
        self.assertEqual(self.sor(oyun)[0], "tamam")
        self.assertEqual(len(self.url), 1)
        self.assertEqual(self.sor({"5": {"success": True, "data": {"type": "dlc"}}}), ("oyun_degil", None))
        self.assertEqual(self.sor(None), ("cevapsiz", None))

    def test_turkiyede_yoksa_bir_kez_baska_ulkeyle_sorulur(self):
        oyun = {"5": {"success": True, "data": {"type": "game", "name": "Oyun"}}}
        durum, o = self.sor({"5": {"success": False}}, oyun)
        self.assertEqual((durum, o["ad"]), ("tamam", "Oyun"))
        self.assertEqual(["cc=tr" in u for u in self.url], [True, False])
        self.assertEqual(self.sor({"5": {"success": False}}, {"5": {"success": False}}), ("magazada_yok", None))
        self.assertEqual(self.sor({"5": {"success": False}}, None), ("cevapsiz", None))


class KaliciAtlama(Ortam):
    def ekle(self, aday, bugun=BUGUN, **k):
        with self.sahte([]):
            return G.oyunlari_ekle(aday, bugun, **k)

    def test_steam_cevapsizsa_kalici_atlanmaz(self):
        self.assertEqual(self.ekle({200: "elle"}), [])
        self.assertEqual(self.atlanan(), {})
        self.steam[200] = ("tamam", detay(200, "Yeni Oyun"))
        self.assertEqual(self.ekle({200: "elle"}), ["Yeni Oyun"])

    def test_ust_uste_cevapsizsa_steam_zorlanmaz(self):
        self.ekle({a: "elle" for a in range(200, 220)})
        self.assertEqual(len(self.sorulan), 3)
        self.assertEqual(self.atlanan(), {})

    def test_oyun_degil_kalicidir_gereksinimsiz_30_gunde_bir_denenir(self):
        self.steam = {200: ("oyun_degil", None), 201: ("tamam", detay(201, "Gereksinimsiz", ham="")),
                      202: ("magazada_yok", None)}
        self.ekle({200: "elle", 201: "elle", 202: "elle"})
        self.assertEqual({a: k["neden"] for a, k in self.atlanan().items()},
                         {"200": "oyun_degil", "201": "gereksinim_yok", "202": "magazada_yok"})
        self.sorulan.clear()
        self.ekle({200: "elle", 201: "elle", 202: "elle"}, "2027-01-27")      # 29 gün
        self.assertEqual(self.sorulan, [])
        self.steam[201] = ("tamam", detay(201, "Gereksinimsiz"))              # yayıncı gereksinimleri yazmış
        self.assertEqual(self.ekle({}, "2027-01-28"), ["Gereksinimsiz"])      # istek listeden düşmüş olsa da
        self.assertEqual(sorted(self.sorulan), [201, 202])
        self.assertEqual({a: k["tarih"] for a, k in self.atlanan().items()}, {"200": BUGUN, "202": "2027-01-28"})

    def test_eski_kayitlar_yavas_yavas_yeniden_denetlenir(self):
        G.yaz(G.ATLANAN, {str(a): f"2026-11-{a - 299:02d}" for a in range(300, 312)})
        self.steam = {a: ("oyun_degil", None) for a in range(300, 312)}
        self.ekle({311: "yeni"})
        self.assertEqual(self.sorulan, [300, 301, 302, 303, 304])             # en eskiden, çalıştırma başına 5
        self.assertEqual(self.atlanan()["300"]["neden"], "oyun_degil")
        self.assertEqual(self.atlanan()["305"], "2026-11-06")
        self.sorulan.clear()
        self.ekle({}, tekrar=False)                                           # hızlı iş: yalnız istenenler
        self.assertEqual(self.sorulan, [])
        self.ekle({311: "elle"}, tekrar=False)
        self.assertEqual(self.sorulan, [311])

    def test_istenmemis_eski_kayit_az_incelemeliyse_eklenmez(self):
        G.yaz(G.ATLANAN, {"300": "2026-11-01", "301": "2026-11-01"})
        G.yaz(G.ISTEKLER, {"cozulen": {"istenmis oyun": 301}})
        self.steam = {a: ("tamam", detay(a, f"Oyun {a}")) for a in (300, 301)}
        self.assertEqual(self.ekle({}), ["Oyun 301"])
        self.assertEqual(self.atlanan(), {})

    def test_cikmamis_istenen_oyun_unutulmaz(self):
        # Gereksinimi henüz yazılmamış olsa da "gereksinim yok" sayılmaz; istek 30 günlük pencereden düşse de çıkınca eklenir
        self.steam[200] = ("tamam", detay(200, "Çıkmamış", ham="", yakinda=True))
        self.ekle({200: "elle", 201: "yeni"} | {})
        self.assertEqual(self.atlanan(), {"200": {"neden": "cikmadi", "tarih": BUGUN, "ad": "Çıkmamış", "istendi": True}})
        self.sorulan.clear()
        self.ekle({200: "elle"})                                              # aynı gün ikinci kez sorulmaz
        self.assertEqual(self.sorulan, [])
        self.steam[200] = ("tamam", detay(200, "Çıkmamış"))
        self.assertEqual(self.ekle({}, "2027-03-15"), ["Çıkmamış"])
        self.assertEqual(self.atlanan(), {})

    def test_elle_eklenen_steam_oyunu_yeniden_cekilmez(self):
        self.ekle({252950: "cok_satan"})
        self.assertEqual(self.sorulan, [])


class SiraVeSinir(Ortam):
    def test_arama_siniri_dolunca_appid_ve_cozulmus_istekler_islenir(self):
        G.yaz(G.ISTEKLER, {"cozulen": {"onceden cozulen": 500}})
        adlar = [f"bilinmeyen oyun {chr(97 + i)}{chr(97 + i)}" for i in range(26)]
        bulunan = self.istenen(adlar + ["steam:600", "onceden cozulen", "assetto corsa"])
        self.assertEqual(bulunan, [600, 500])
        self.assertEqual(len(self.aranan), 25)
        self.assertEqual((G.ISTEK_RAPORU["sinir"], G.ISTEK_RAPORU["zaten_var"]), (1, 1))

    def test_sure_dolunca_da_appid_istegi_islenir(self):
        bulunan = self.istenen(["yeni ad", "steam:600"], bitis=0)
        self.assertEqual((bulunan, self.aranan, G.ISTEK_RAPORU["sure_doldu"]), ([600], [], True))

    def test_arama_cevapsizsa_bulunamadi_yazilmaz(self):
        self.arama["yeni ad"] = None
        self.istenen(["yeni ad"])
        self.assertEqual(G.oku(G.ISTEKLER, {})["bulunamayan"], {})
        self.assertEqual(G.ISTEK_RAPORU["cevapsiz"], 1)
        self.arama["yeni ad"] = [(700, "Yeni Ad")]
        self.assertEqual(self.istenen(["yeni ad"]), [700])

    def test_ust_uste_cevapsizsa_aramalar_durur(self):
        adlar = [f"ad {chr(97 + i)}{chr(97 + i)}" for i in range(8)]
        self.arama = {a: None for a in adlar}
        self.istenen(adlar)
        self.assertEqual(len(self.aranan), 3)
        self.assertEqual(G.ISTEK_RAPORU["cevapsiz"], 8)


class Eslesme(Ortam):
    def test_listedeki_oyun_takma_ad_ve_steam_disi(self):
        self.istenen(["valorant", "valo", "aseta korsa", "rocket league"])
        self.assertEqual(self.aranan, [])
        self.assertEqual(sorted(G.oku(G.ISTEKLER, {})["zaten_var"].values()), [-1, -1, 100, 252950])

    def test_listede_gosterilmeyen_oyun_listede_sayilmaz(self):
        """Verisi olup uygulamada görünmeyen oyun (türü boş, program): istek "zaten var" diye kapanmaz"""
        self.arama = {"türü boş oyun": [(101, "Türü Boş Oyun")]}
        self.assertEqual(self.istenen(["türü boş oyun"]), [101])
        self.assertEqual(G.oku(G.ISTEKLER, {})["zaten_var"], {})

    def test_steamde_acilmis_adla_da_aranir(self):
        self.arama = {"grand theft auto 3": [(800, "Grand Theft Auto III – The Definitive Edition")],
                      "solasta 2": [(801, "Solasta II")]}
        self.assertEqual(self.istenen(["gta 3", "solasta 2"]), [800, 801])
        self.assertEqual(self.aranan, ["gta 3", "grand theft auto 3", "solasta 2"])

    def test_duzeltilmis_ad_birden_cok_oyuna_uyarsa_secilmez(self):
        """Yazımı düzeltilmiş ad tahmindir: "assettto" (yarım) popülerliğe bakılıp bir oyuna bağlanmaz"""
        self.arama = {"assetto": [(810, "Assetto Corsa EVO"), (811, "Assetto Corsa Rally")]}
        self.assertEqual(self.istenen(["asseto"]), [])
        self.assertEqual(self.aranan, ["asseto", "assetto"])

    def test_demo_secilmez_ve_oyun_olmadigi_anlasilan_ad_yeniden_aranir(self):
        self.arama = {"kasaba oyunu": [(900, "Kasaba Oyunu Demo")], "kedi oyunu": [(901, "Kedi Oyunu Arkadaş Bileti"),
                                                                                   (902, "Kedi Oyunu OG")]}
        self.assertEqual(self.istenen(["kasaba oyunu"]), [])
        G.yaz(G.ISTEKLER, {"cozulen": {"kedi oyunu": 901}})
        G.yaz(G.ATLANAN, {"901": {"neden": "oyun_degil", "tarih": BUGUN}})
        self.assertEqual(self.istenen(["kedi oyunu"]), [902])

    def test_lego_ayri_oyundur(self):
        self.arama = {"kahramanlar birligi": [(910, "LEGO Kahramanlar Birligi")]}
        self.assertEqual(self.istenen(["kahramanlar birligi"]), [])

    def test_youtube_adindaki_yorum_atilir(self):
        G.yaz(G.YOUTUBE_ISTEKLER, {"assetto corsa amazing graphics": BUGUN, "yeni ad looking terrible": BUGUN})
        self.arama = {"yeni ad": [(920, "Yeni Ad")]}
        self.assertEqual(self.istenen([]), [920])
        self.assertEqual(self.aranan, ["yeni ad"])


class Gizlilik(Ortam):
    def test_dosyada_metin_yerine_ozet_durur(self):
        self.arama["çok gizli ad"] = [(700, "Çok Gizli Ad")]
        self.istenen(["çok gizli ad", "hiç yok böyle", "asetto corsa"])
        with open(G.ISTEKLER, encoding="utf-8") as f:
            ham = f.read()
        for m in ("gizli", "hiç", "asetto"):
            self.assertNotIn(m, ham)
        k = json.loads(ham)
        self.assertEqual((k["cozulen"], k["zaten_var"], k["bulunamayan"]),
                         ({ozet("çok gizli ad"): 700}, {ozet("asetto corsa"): 100}, {ozet("hiç yok böyle"): BUGUN}))

    def test_gercek_kayit_kayipsiz_cevrilir(self):
        """Depodaki gerçek dosyanın kopyası: çevrilmişse de aynen okunur"""
        shutil.copy(os.path.join(KOK, "data", "oyun_istekleri.json"), G.ISTEKLER)
        eski = G.oku(G.ISTEKLER, {})
        yeni = G.istek_kaydi()
        cevrilmis = eski.get("anahtar") == "sha256"
        for bolum in ("cozulen", "zaten_var", "bulunamayan"):
            for metin, deger in eski[bolum].items():
                bulunan = yeni[bolum].get(metin if cevrilmis else ozet(metin))
                self.assertIsNotNone(bulunan)
                if bolum == "bulunamayan":
                    self.assertGreaterEqual(bulunan, deger)     # aynı ada düşen iki yazılıştan yeni tarihli kalır
                else:
                    self.assertEqual(bulunan, deger)
            self.assertTrue(all(len(a) == 16 for a in yeni[bolum]))
        G.yaz(G.ISTEKLER, yeni)
        self.assertEqual(G.istek_kaydi(), yeni)                 # ikinci kez çevrilmez

    def test_eski_kuralin_yanlis_zaten_var_kaydi_yeniden_aranir(self):
        G.yaz(G.ISTEKLER, {"zaten_var": {"asetto corsa": 100, "bambaska oyun": 100}})
        self.arama["bambaska oyun"] = [(700, "Bambaska Oyun")]
        self.assertEqual(self.istenen(["asetto corsa", "bambaska oyun"]), [700])

    def test_log_ve_summary_kullanici_metni_icermez(self):
        self.arama = {"xqzgizli bir": [(700, "Steam Adı Bir")], "xqzgizli iki": None,
                      "steam adı üç xqzgizli": []}
        self.steam[600] = ("tamam", detay(600, "Çıkmamış Oyun", yakinda=True))
        s = self.hizli(["xqzgizli bir", "xqzgizli iki", "steam adı üç xqzgizli", "steam:600"])
        self.assertNotIn("xqzgizli", s + self.log.getvalue())
        self.assertIn("Çıkmamış Oyun", s)

    def test_hata_metni_loga_yazilmaz(self):
        self.log = io.StringIO()
        with mock.patch.object(G, "istenen_oyunlar", side_effect=ValueError("xqzgizli")), \
                mock.patch.object(G, "adaylar", return_value={}), contextlib.redirect_stdout(self.log):
            G.yeni_oyunlari_topla(BUGUN)
            with self.assertRaises(SystemExit) as e:
                oyun_istegi.main(BUGUN)
        self.assertNotIn("xqzgizli", self.log.getvalue() + str(e.exception))
        self.assertIn("ValueError", self.log.getvalue())
        self.assertTrue(e.exception.__suppress_context__ or e.exception.__context__ is None)


class Summary(Ortam):
    def test_nedenlerine_gore_sayi(self):
        self.steam = {600: ("tamam", detay(600, "Çıkmamış", yakinda=True)), 601: ("tamam", detay(601, "Boş", ham="")),
                      603: ("oyun_degil", None), 604: ("tamam", detay(604, "Eklenecek"))}
        G.yaz(os.path.join(self.d, "haric_oyunlar.json"), {"oyunlar": {"605": {"ad": "Yetişkin", "neden": "x"}}})
        s = self.hizli([f"steam:{a}" for a in (600, 601, 603, 604, 605, 101, 602)] + ["assetto corsa", "yok böyle"])
        for satir in ("- Eklenen: 1 (Eklenecek)", "  - Henüz çıkmadı: 1 (Çıkmamış)", "  - Sistem gereksinimi yok: 1 (Boş)",
                      "  - Steam cevap vermedi, sonraki çalıştırmada yeniden bakılacak: 1",
                      "  - Oyun değil (DLC, demo, program): 1", "  - Yetişkin içerik ya da elle çıkarılmış: 1",
                      "  - Verisi var ama listede gösterilmiyor (türü boş ya da program): 1",
                      "- İstenip listede olmayan oyun: 6", "- Steam'de bulunamayan ad: 1 (7 günde bir yeniden aranır)"):
            self.assertIn(satir + "\n", s)
        self.assertNotIn("Yetişkin)", s)

    def test_eklenen_yoksa_tek_cumleyle_neden(self):
        self.assertIn("- Eklenen: 0 — istek yok\n", self.hizli([]))
        self.assertIn("- Eklenen: 0 — istekler okunamadı (Supabase cevap vermedi)\n", self.hizli(None))
        self.assertIn("- Eklenen: 0 — istenen oyunlar zaten listede\n", self.hizli(["assetto corsa"]))
        self.assertIn("- Eklenen: 0 — yeni istek yok\n", self.hizli(["assetto corsa"]))
        self.assertIn("- Eklenen: 0 — yeni istenen adlar Steam'de bulunamadı\n", self.hizli(["yok böyle"]))
        self.steam[600] = ("tamam", detay(600, "Çıkmamış", yakinda=True))
        self.assertIn("- Eklenen: 0 — bakılan 1 oyun eklenemedi (en çok: henüz çıkmadı)\n", self.hizli(["steam:600"]))
        self.assertIn("- Eklenen: 0 — yeni istek yok\n", self.hizli(["steam:600"]))      # bugün zaten bakıldı

    def test_istekler_okunamadiysa_gunluk_raporda_uyari(self):
        uyari = "- UYARI: oyun istekleri okunamadı, sonraki çalıştırmada yeniden denenecek"
        self.istenen(None)
        self.assertEqual(G.istek_satirlari()[0], uyari)
        self.istenen(["assetto corsa"])
        self.assertNotIn(uyari, G.istek_satirlari())
        with mock.patch.object(G, "istenen_oyunlar", side_effect=ValueError), mock.patch.object(G, "adaylar", return_value={}):
            G.yeni_oyunlari_topla(BUGUN)
        self.assertEqual(G.istek_satirlari()[0], uyari)

    def test_turu_bos_oyun_raporda_uyari_verir(self):
        """Steam bazen türü boş döndürür: oyun listede görünmez ama artık sessizce kaybolmaz (Shadow of Mordor, 29.12.2026)"""
        G.yaz(G.GUNLUK, [{"appid": 103, "ad": "Yeni™ Oyun", "turler": []}, {"appid": 104, "ad": "Çıkarılmış", "turler": []}])
        G.yaz(os.path.join(self.d, "haric_oyunlar.json"), {"oyunlar": {"104": {"ad": "Çıkarılmış"}}})
        s = G.tursuz_satirlari()
        self.assertEqual(len(s), 1)
        self.assertTrue(s[0].startswith("- UYARI: Steam türü boş olduğu için listede görünmeyen 2 oyun"), s)
        for ad in ("Türü Boş Oyun (101)", "Yeni™ Oyun (103)"):
            self.assertIn(ad, s[0])
        G.yaz(G.GUNLUK, [])
        G.yaz(os.path.join(self.d, "oyunlar.json"), [{"appid": 100, "ad": "Assetto Corsa", "turler": ["Racing"]}])
        self.assertEqual(G.tursuz_satirlari(), [])

    def test_sinir_ve_sunucu_siniri(self):
        adlar = [f"bilinmeyen oyun {chr(97 + i // 26)}{chr(97 + i % 26)}" for i in range(500)]
        s = self.hizli(adlar)
        self.assertIn("- Sınır dolduğu için sonraki çalıştırmaya kalan ad: 475\n", s)
        self.assertIn("UYARI: sunucu en fazla 500 istek döndürüyor", s)


class IsAkislari(unittest.TestCase):
    def oku(self, ad):
        with open(os.path.join(KOK, ".github", "workflows", ad), encoding="utf-8") as f:
            return f.read()

    def test_yeni_istek_bekleyen_gunluk_guncellemeyi_iptal_etmez(self):
        """GitHub aynı grupta varsayılan olarak tek bekleyen iş tutar, yenisi eskisini iptal eder. "queue: max" hepsini
        sırada tutar; "cancel-in-progress: true" ile birlikte kullanılamaz."""
        for ad in ("gunluk.yml", "oyun_istegi.yml"):
            self.assertRegex(self.oku(ad), r"concurrency:\n  group: gunluk\n  cancel-in-progress: false\n(  #.*\n)*  queue: max\n", ad)

    def test_sirada_bekleyen_is_guncel_dali_alir(self):
        """ref verilmezse checkout, iş sıraya girdiği andaki commit'i alır: öndeki işin yazdığı dosyalar eksik kalır"""
        for ad in ("gunluk.yml", "oyun_istegi.yml"):
            w = self.oku(ad)
            self.assertEqual(w.count("uses: actions/checkout@"),
                             w.count("ref: ${{ github.event.repository.default_branch }}"), ad)


if __name__ == "__main__":
    unittest.main()
