"""
Oyun isteği eşleştirme kuralları (arac/gunluk.py; günlük iş ve hızlı oyun isteği işi birlikte kullanır).
Ağa çıkılmaz. Kullanım:  python arac/test_istek_eslestirme.py
"""
import json
import os
import sys
import tempfile
import unittest
import urllib.parse
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gunluk as G  # noqa: E402
from oyun_adi import Dizin, ozet  # noqa: E402

# Steam'in "grid" araması (2026-12-05, cc=TR) gerçek yanıtı
GRID_ARAMA = [
    (1110100, "Power Rangers: Battle for the Grid"), (1307710, "GRID Legends"), (1533680, "Dead Grid"),
    (3659280, "Off The Grid"), (221540, "DG2: Defense Grid 2"), (1080920, "Defense Grid 2 - Aftermath"),
    (1543290, "Hack Grid"), (684690, "Grid Cartographer"), (2281480, "Battle Grid"), (2576200, "Into The Grid"),
]


def ogeler(liste, tur="app"):
    return [{"type": tur, "id": i, "name": a} for i, a in liste]


class Asama(unittest.TestCase):
    def test_asamalar(self):
        a = G.eslesme_asamasi
        self.assertEqual(a("grid", "grid"), 1)
        self.assertEqual(a("witcher 3", "the witcher 3"), 1)  # baştaki "the" yok sayılır
        self.assertEqual(a("grid", "grid legends"), 2)
        self.assertEqual(a("witcher 3", "the witcher 3 wild hunt"), 2)
        self.assertEqual(a("knight silksong", "hollow knight silksong"), 3)  # 15/22 >= yarısı
        self.assertIsNone(a("silksong", "hollow knight silksong"))  # 8/22: adın yarısından az
        self.assertIsNone(a("grid", "power rangers battle for the grid"))
        self.assertIsNone(a("grid", "off the grid"))
        self.assertIsNone(a("grid", "gridiron"))  # kelimenin parçası değil, kelime olarak geçmeli
        self.assertIsNone(a("", "grid"))


class SteamEslestir(unittest.TestCase):
    def test_grid_gercek_arama(self):
        # Birebir "GRID" yok; "grid" ile başlayan iki aday var: GRID Legends ve Grid Cartographer. İnceleme sayısı
        # yüksek olan seçilir. Power Rangers / Off The Grid / Dead Grid hiç aday olmaz.
        sor = mock.Mock(return_value={1307710: 12000, 684690: 300})
        self.assertEqual(G.steam_eslestir("grid", ogeler(GRID_ARAMA), sor), 1307710)
        sor.assert_called_once()  # adaylar tek seferde sorulur
        self.assertEqual(sorted(sor.call_args.args[0]), [684690, 1307710])

    def test_tek_aday_populerlige_bakilmaz(self):
        sor = mock.Mock(return_value={})
        self.assertEqual(G.steam_eslestir("grid legends", ogeler(GRID_ARAMA), sor), 1307710)
        sor.assert_not_called()

    def test_birden_fazla_aday_en_populer(self):
        liste = [(1, "GRID Legends"), (2, "GRID Autosport"), (3, "GRID (2019)"), (4, "Power Rangers: Battle for the Grid")]
        inceleme = {1: 5000, 2: 9000, 3: 3000, 4: 99999}
        sorulan = []

        def sor(adaylar):
            sorulan.extend(adaylar)
            return {a: inceleme[a] for a in adaylar}

        self.assertEqual(G.steam_eslestir("grid", ogeler(liste), sor), 2)
        self.assertEqual(sorted(sorulan), [1, 2, 3])  # sadece kazanan aşamadaki adaylar sorulur

    def test_birebir_her_zaman_once(self):
        liste = [(1, "GRID Legends"), (2, "GRID"), (3, "GRID Autosport")]
        sor = mock.Mock(return_value={1: 10**6, 2: 1, 3: 10**6})
        self.assertEqual(G.steam_eslestir("Grid", ogeler(liste), sor), 2)
        sor.assert_not_called()

    def test_esitlikte_steam_sirasi_ve_inceleme_alinamazsa(self):
        liste = [(1, "Doom Eternal"), (2, "Doom 3")]
        self.assertEqual(G.steam_eslestir("doom", ogeler(liste), lambda a: {1: 0, 2: 0}), 1)
        self.assertEqual(G.steam_eslestir("doom", ogeler(liste), lambda a: {}), 1)  # alınamadı
        self.assertEqual(G.steam_eslestir("doom", ogeler(liste), lambda a: None), 1)
        self.assertEqual(G.steam_eslestir("doom", ogeler(liste), lambda a: {2: 40}), 2)  # sadece biri biliniyor

    def test_kismi_ve_bulunamayan(self):
        self.assertEqual(G.steam_eslestir("Knight: Silksong", ogeler([(5, "Hollow Knight: Silksong")]), lambda a: {}), 5)
        self.assertIsNone(G.steam_eslestir("silksong", ogeler([(5, "Hollow Knight: Silksong")]), lambda a: {}))
        self.assertIsNone(G.steam_eslestir("grid", [], lambda a: {}))
        self.assertIsNone(G.steam_eslestir("grid", None, lambda a: {}))

    def test_uygulama_olmayan_sonuc_atlanir(self):
        self.assertIsNone(G.steam_eslestir("grid", ogeler([(9, "GRID")], tur="bundle"), lambda a: {}))
        self.assertIsNone(G.steam_eslestir("grid", [{"type": "app", "name": "GRID"}], lambda a: {}))  # id yok


class ListedeBenzeri(unittest.TestCase):
    """Depodaki gerçek liste ve takma adlarla (kuralın kendisi motor/test_oyun_adi.py'de)"""

    @classmethod
    def setUpClass(cls):
        cls.adlar = G.liste_adlari()
        cls.dizin = Dizin(cls.adlar)

    def test_listedeki_oyunlar_bulunur(self):
        for metin, appid in {
            "asetto corsa": 244210, "assetto corsa competizone": 805550, "witcher 3: wild hunt": 292030,
            "call of duty black ops6": 2933620, "cod black ops cold war": 1985810, "cod modern warfare": 2000950,
            "cod warzone": 1938090, "gta vice city": 1546990, "gta san andres": 1547000, "cs 1.6": 10, "cs16": 10,
            "flight 2024": 2537590, "the last of us part 1": 1888930, "resident evil 4 remake": 2050650,
            "resident evil 4 (2005)": 254700, "call of duty: modern warfare (2019)": 2000950, "aseta korsa": 244210,
            "call of dury": 1938090, "assassin vallhala": 2208920, "way of hunter 2": 2543830, "combat maste": 2281730,
            "trakmania": 2225070,
        }.items():
            self.assertEqual(self.dizin.bul(metin), appid, metin)

    def test_steam_disi_oyunlar_da_sayilir(self):
        elle = {g["ad"]: g["appid"] for g in G.oku(os.path.join(G.DATA, "elle_oyunlar.json"), [])}
        for ad, appid in elle.items():
            self.assertEqual(self.dizin.bul(ad), appid, ad)
        self.assertEqual(self.dizin.bul("volarant"), elle["VALORANT"])

    def test_farkli_oyunlar_baglanmaz(self):
        for metin in ("gta 6", "gta vi", "fifa 23", "halfh", "asett", "eldens zer", "alan wake remastered", "grid", ""):
            self.assertIsNone(self.dizin.bul(metin), metin)

    def test_uygulamada_gorunen_her_oyun_sayilir(self):
        yayinda = {o["id"] for o in G.oku(os.path.join(G.YAYIN, "oyunlar.json"), [])}
        self.assertLessEqual(yayinda, set(G._listedeki_oyunlar()))      # uygulamada görünen her oyun sayılır
        # Steam türlerini boş döndürüyor, elle yazıldı (29.12.2026). Gizli oyunun sayılmadığı: test_istek_akisi.py
        self.assertLessEqual({241930, 1371580, 71250, 1049590}, set(self.adlar.values()))


class IstenenOyunlar(unittest.TestCase):
    """istenen_oyunlar: günlük işin ve hızlı işin ortak giriş noktası"""

    def setUp(self):
        self.k = tempfile.TemporaryDirectory()
        d = os.path.join(self.k.name, "data")
        os.makedirs(d)
        G.yaz(os.path.join(d, "oyunlar.json"), [{"appid": 244210, "ad": "Assetto Corsa", "turler": ["Racing"]}])
        G.yaz(os.path.join(d, "oyun_istekleri.json"),
              {"cozulen": {}, "bulunamayan": {"asetto corsa": "2026-12-05", "gta 6": "2026-12-04"}})
        self.yama = mock.patch.multiple(G, DATA=d, YAYIN=os.path.join(self.k.name, "yayin"),
                                        ATLANAN=os.path.join(d, "gunluk_atlanan.json"), GUNLUK=os.path.join(d, "gunluk_oyunlar.json"),
                                        ISTEKLER=os.path.join(d, "oyun_istekleri.json"),
                                        YOUTUBE_ISTEKLER=os.path.join(d, "youtube", "oyun_istekleri.json"))
        self.yama.start()
        self.populerlik_istekleri = []
        self.sayilar = {1307710: 3012, 684690: 66}

    def tearDown(self):
        self.yama.stop()
        self.k.cleanup()

    def calistir(self, istekler, arama, bitis=None):
        aranan = []

        def indir(url, **_):
            if "storesearch" in url:
                aranan.append(url)
                return {"items": ogeler(arama.get(url.split("term=")[1].split("&")[0], []))}
            self.populerlik_istekleri.append(url)
            ids = [i["appid"] for i in json.loads(urllib.parse.unquote(url.split("input_json=")[1]))["ids"]]
            return {"response": {"store_items": [{"id": a, "appid": a, "success": 1,
                                                  "reviews": {"summary_filtered": {"review_count": self.sayilar.get(a, 10)}}}
                                                 for a in ids]}}

        with mock.patch.object(G, "_supabase_cagir", return_value=[{"metin": m} for m in istekler]), \
                mock.patch.object(G.S, "indir", side_effect=indir), mock.patch.object(G.time, "sleep"):
            return G.istenen_oyunlar("2026-12-05", bitis), aranan

    def test_yazim_hatali_istek_zaten_var_olarak_kapanir_ve_engeli_kalkar(self):
        bulunan, aranan = self.calistir(["asetto corsa", "gta 6", "grid"], {"grid": GRID_ARAMA})
        kayit = G.oku(G.ISTEKLER, {})
        self.assertEqual(kayit["zaten_var"], {ozet("asetto corsa"): 244210})
        self.assertNotIn(ozet("asetto corsa"), kayit["bulunamayan"])  # 7 günlük engel kalktı
        self.assertEqual(kayit["bulunamayan"], {ozet("gta 6"): "2026-12-04"})  # süresi dolmayan bekler
        self.assertEqual(kayit["cozulen"], {ozet("grid"): 1307710})  # Power Rangers değil
        self.assertEqual(bulunan, [1307710])
        self.assertEqual(len(aranan), 1)  # sadece "grid" Steam'de arandı
        self.assertEqual(G.ISTEK_RAPORU["zaten_var"], 1)

        # İkinci çalıştırma: kapanan istek tekrar ne listeyle ne Steam'le karşılaştırılır
        _, aranan2 = self.calistir(["asetto corsa", "grid"], {})
        self.assertEqual(aranan2, [])
        self.assertEqual(G.ISTEK_RAPORU["zaten_var"], 1)

    def test_steam_appid_istegi_aranmadan_kullanilir(self):
        # Uygulamada "Steam'den içe aktar": listede olmayan oyunlar "steam:<appid>" diye istenir
        bulunan, aranan = self.calistir(["steam:1091500", "STEAM:730", "steam:abc", "steam:1 2"], {})
        self.assertEqual(bulunan, [1091500, 730])
        self.assertEqual(len(aranan), 2)  # geçersiz olanlar ad gibi aranır (bulunamaz)
        self.assertEqual(G.oku(G.ISTEKLER, {})["cozulen"], {})

    def test_youtube_istekleri_ayni_akistan_gecer(self):
        """YouTube FPS'in "oyun listede yok" videolarından açtığı istekler: uygulama isteklerinden sonra aranır,
        listede olan "zaten_var" olur, Steam'de bulunamayan sessizce "bulunamayan"a düşer, 30 günden eski alınmaz."""
        os.makedirs(os.path.dirname(G.YOUTUBE_ISTEKLER))
        G.yaz(G.YOUTUBE_ISTEKLER, {"grid": "2026-12-04", "asetto corsa": "2026-12-04",
                                   "bilinmeyen oyun xyz": "2026-12-05", "eski oyun": "2026-10-01"})
        bulunan, aranan = self.calistir(["hades"], {"grid": GRID_ARAMA})
        terimler = [u.split("term=")[1].split("&")[0] for u in aranan]
        self.assertEqual(terimler, ["hades", "bilinmeyen%20oyun%20xyz", "grid"], "önce uygulama istekleri")
        kayit = G.oku(G.ISTEKLER, {})
        self.assertEqual(kayit["cozulen"], {ozet("grid"): 1307710})
        self.assertEqual(kayit["zaten_var"], {ozet("asetto corsa"): 244210})
        self.assertEqual(kayit["bulunamayan"][ozet("bilinmeyen oyun xyz")], "2026-12-05")
        self.assertNotIn(ozet("eski oyun"), str(kayit))
        self.assertEqual(bulunan, [1307710])
        self.assertEqual((G.ISTEK_RAPORU["istek"], G.ISTEK_RAPORU["youtube"]), (1, 3))

    def test_gunluk_is_ayni_kurali_kullanir(self):
        # yeni_oyunlari_topla -> istenen_oyunlar -> steam_eslestir
        with mock.patch.object(G, "istenen_oyunlar", wraps=G.istenen_oyunlar) as ist, \
                mock.patch.object(G, "steam_eslestir", wraps=G.steam_eslestir) as esl, \
                mock.patch.object(G, "adaylar", return_value={}), \
                mock.patch.object(G, "_supabase_cagir", return_value=[{"metin": "grid"}]), \
                mock.patch.object(G.S, "indir", return_value={"items": ogeler(GRID_ARAMA)}), \
                mock.patch.object(G.time, "sleep"):
            G.yeni_oyunlari_topla("2026-12-05")
        ist.assert_called_once()
        esl.assert_called_once()
        self.assertEqual(G.oku(G.ISTEKLER, {})["cozulen"], {ozet("grid"): 1307710})

    # Süre sınırı (hızlı iş): dolunca kalan istekler aranmaz ve sonraki çalıştırmaya kalır
    def test_sure_dolunca_arama_durur(self):
        zaman = iter([0, 0])  # grid aranır (ve popülerliği sorulur), sonra süre dolar
        with mock.patch.object(G.time, "monotonic", side_effect=lambda: next(zaman, 100)):
            bulunan, aranan = self.calistir(["grid", "hades", "celeste"], {"grid": GRID_ARAMA}, bitis=50)
        self.assertEqual(len(aranan), 1)  # sadece "grid"
        self.assertTrue(G.ISTEK_RAPORU["sure_doldu"])
        kayit = G.oku(G.ISTEKLER, {})
        self.assertNotIn(ozet("hades"), kayit["bulunamayan"])  # aranmadı: bir sonraki çalıştırmada aranır
        self.assertNotIn(ozet("celeste"), kayit["bulunamayan"])

    def test_populerlik_onbellekten(self):
        G.steam_ek.yaz({"oyunlar": {"1307710": {"tarih": "2026-12-05", "inceleme": 3012, "mod": []},
                                    "684690": {"tarih": "2026-12-05", "inceleme": 66, "mod": []}}},
                       os.path.join(G.DATA, "steam_ek.json"))
        bulunan, _ = self.calistir(["grid"], {"grid": GRID_ARAMA})
        self.assertEqual(bulunan, [1307710])
        self.assertEqual(self.populerlik_istekleri, [])  # Steam'e popülerlik sorulmadı


class Populerlik(unittest.TestCase):
    """_populerlik_sorucu: önce data/steam_ek.json, Steam'e tek deneme, bir kez alınamazsa sadece önbellek"""

    def setUp(self):
        self.k = tempfile.TemporaryDirectory()
        self.addCleanup(self.k.cleanup)
        self.yama = mock.patch.object(G, "DATA", self.k.name)
        self.yama.start()
        self.addCleanup(self.yama.stop)
        G.steam_ek.yaz({"oyunlar": {"1": {"tarih": "2026-11-01", "inceleme": 500, "mod": []},
                                    "2": {"tarih": "2026-12-01", "inceleme": 70, "mod": []}}},
                       os.path.join(self.k.name, "steam_ek.json"))
        self.istekler = []

    def steam(self, yanit):
        def indir(url, deneme=5):
            self.istekler.append((url, deneme))
            if yanit is None:
                return None
            ids = [i["appid"] for i in json.loads(urllib.parse.unquote(url.split("input_json=")[1]))["ids"]]
            return {"response": {"store_items": [{"id": a, "appid": a, "success": 1,
                                                  "reviews": {"summary_filtered": {"review_count": yanit}}}
                                                 for a in ids]}}
        return mock.patch.object(G.S, "indir", side_effect=indir)

    def test_onbellekte_varsa_steame_gidilmez(self):
        with self.steam(999), mock.patch.object(G.time, "sleep") as uyku:
            self.assertEqual(G._populerlik_sorucu("2026-12-05")([1, 2]), {1: 500, 2: 70})
        self.assertEqual(self.istekler, [])
        uyku.assert_not_called()

    def test_eksikler_tek_istekte_tek_denemeyle_sorulur_ve_onbellege_yazilir(self):
        with self.steam(999), mock.patch.object(G.time, "sleep"):
            self.assertEqual(G._populerlik_sorucu("2026-12-05")([1, 3, 4]), {1: 500, 3: 999, 4: 999})
        self.assertEqual(len(self.istekler), 1)
        self.assertEqual(self.istekler[0][1], 1)
        self.assertIn("IStoreBrowseService/GetItems", self.istekler[0][0])
        onbellek = G.steam_ek.oku(os.path.join(self.k.name, "steam_ek.json"))["oyunlar"]
        self.assertEqual(onbellek["3"]["inceleme"], 999)

    def test_bir_kez_alinamazsa_sadece_onbellek(self):
        with self.steam(None), mock.patch.object(G.time, "sleep"):
            p = G._populerlik_sorucu("2026-12-05")
            self.assertEqual(p([1, 3]), {1: 500})
            self.assertEqual(p([2, 4]), {2: 70})  # Steam'e bir daha gidilmedi, önbellek yine okunur
        self.assertEqual(len(self.istekler), 1)

    def test_sure_dolduysa_steame_gidilmez(self):
        with self.steam(999), mock.patch.object(G.time, "sleep"), mock.patch.object(G.time, "monotonic", return_value=100):
            self.assertEqual(G._populerlik_sorucu("2026-12-05", bitis=50)([1, 3]), {1: 500})
        self.assertEqual(self.istekler, [])


class GercekKayit(unittest.TestCase):
    def test_depodaki_kayit_duzeltildi(self):
        k = G.istek_kaydi()     # dosya eski (ad) ya da yeni (özet) biçimde olabilir
        # Eski kuralın yanlış eşleşmesi (Power Rangers: Battle for the Grid, 1110100) silindi; yeni kural
        # "grid"i yeniden çözer: istekle başlayan adaylardan en çok incelemeli GRID Legends (1307710).
        self.assertIn(k["cozulen"].get(ozet("grid")), (None, 1307710))
        self.assertNotIn(ozet("asetto corsa"), k["bulunamayan"])


if __name__ == "__main__":
    unittest.main()
