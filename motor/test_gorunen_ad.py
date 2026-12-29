"""Görünen ad temizliği, dikey kapak ve IGDB kapak yardımcıları: python motor/test_gorunen_ad.py"""
import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

BURASI = os.path.dirname(os.path.abspath(__file__))
KOK = os.path.dirname(BURASI)
sys.path[:0] = [BURASI, os.path.join(KOK, "arac"), KOK]
import gorunen_ad  # noqa: E402
import gunluk  # noqa: E402
import haberler as H  # noqa: E402
import igdb_kapak  # noqa: E402
import olcekleme_eslestir  # noqa: E402
import pcgw  # noqa: E402
import steam_dikey as D  # noqa: E402
import youtube_fps  # noqa: E402

ISARET = re.compile(r"[™®©]")


def _ham_adlar():
    adlar = []
    for ad in ("oyunlar.json", "ek_steam_oyunlari.json", "gunluk_oyunlar.json", "elle_oyunlar.json"):
        adlar += [g["ad"] for g in json.load(open(os.path.join(KOK, "data", ad), encoding="utf-8"))]
    return adlar


class Temizle(unittest.TestCase):
    def test_ornekler(self):
        T = gorunen_ad.temizle
        self.assertEqual(T("Battlefield™ 6"), "Battlefield 6")
        self.assertEqual(T("Call of Duty®: Warzone™"), "Call of Duty: Warzone")
        self.assertEqual(T("Kingdom Rush  - Tower Defense"), "Kingdom Rush - Tower Defense")
        self.assertEqual(T("Arcade Tycoon ™ : Simulation Game"), "Arcade Tycoon : Simulation Game")
        self.assertEqual(T("MotoGP™18"), "MotoGP18")          # eşleştiricilerle aynı: boşluk eklenmez
        self.assertEqual(T("Soldats Inconnus : Mémoires"), "Soldats Inconnus : Mémoires")
        self.assertEqual(T(" Counter-Strike 2 "), "Counter-Strike 2")
        self.assertEqual(T("™"), "™")                          # boş kalırsa ham ad
        self.assertIsNone(T(None))

    def test_eslestirme_anahtarlari_ham_adla_ayni(self):
        """Temiz addan çıkan eşleştirme anahtarı ham adınkiyle aynı: Steam / PCGW / YouTube / ölçekleme eşleştirmesi
        yayındaki ada geçse de sonuç değişmez."""
        fonksiyonlar = {
            "olcekleme": olcekleme_eslestir.normal, "pcgw": pcgw._normal_ad,
            "pcgw_baslik": lambda a: re.sub(r"\s+", " ", pcgw._sayfa_basligi(a)),   # MediaWiki boşlukları teke indirir
            "youtube": youtube_fps.normal, "youtube_sorgu": youtube_fps.arama_sorgusu, "gunluk": gunluk.oyun_adi.anahtar}
        adlar = [a for a in _ham_adlar() if gorunen_ad.temizle(a) != a]
        self.assertGreater(len(adlar), 100)
        for ad_, f in fonksiyonlar.items():
            fark = [a for a in adlar if f(a) != f(gorunen_ad.temizle(a))]
            self.assertEqual(fark, [], ad_)


class Yayin(unittest.TestCase):
    def test_yayinda_isaret_ve_cift_bosluk_yok_ham_ad_degismedi(self):
        yayin = json.load(open(os.path.join(KOK, "yayin", "oyunlar.json"), encoding="utf-8"))
        self.assertFalse([o["ad"] for o in yayin if ISARET.search(o["ad"]) or "  " in o["ad"] or o["ad"] != o["ad"].strip()])
        self.assertTrue(any(ISARET.search(a) for a in _ham_adlar()), "data/ altındaki ham adlar korunur")
        bf = next(o for o in yayin if o["id"] == 2807960)
        self.assertEqual(bf["ad"], "Battlefield 6")

    def test_haber_kaynagi_temizlenir_eski_haberler_dahil(self):
        d = tempfile.mkdtemp()
        cikti = os.path.join(d, "yayin")
        os.makedirs(cikti)
        import time
        simdi = int(time.time())
        eski = {"sema": 1, "tarih": "2026-12-11", "haberler": [
            {"id": "steam-1", "tur": "oyun", "baslik": "Season", "ozet": "x", "url": "https://s/1", "tarih": simdi - 3600,
             "kaynak": "Apex Legends™", "oyunId": 1172470, "dil": "en", "orijinal": "en",
             "diller": {"en": {"baslik": "Season", "ozet": "x"}}}]}
        json.dump(eski, open(os.path.join(cikti, "haberler.json"), "w", encoding="utf-8"))

        def indir(adres):
            if "GetNewsForApp" in adres and "appid=2807960" in adres:
                return {"appnews": {"newsitems": [{"gid": "2", "title": "Update", "date": simdi, "url": "https://s/2",
                                                   "feedname": "steam_community_announcements", "contents": "Hello"}]}}
            return {}
        with mock.patch.dict(os.environ, {"DEEPL_KEY": "", "GEMINI_API_KEY": ""}), \
                mock.patch.object(H, "cevir", lambda hs, **k: 0), \
                mock.patch.object(H, "tam_metin_cevir", lambda ds: {k: 0 for k in (
                    "cevrilen", "atlanan", "istek", "tekrar", "hata", "uyusmaz", "kota")}), \
                mock.patch.object(H, "elle_duyurular", lambda: []):
            H.uret(cikti, oyunlar=[{"id": 2807960, "ad": "Battlefield™ 6", "sira": 0}], indir=indir, bekle=0)
        kaynaklar = {h["id"]: h["kaynak"] for h in json.load(open(os.path.join(cikti, "haberler.json"),
                                                                    encoding="utf-8"))["haberler"]}
        self.assertEqual(kaynaklar.get("steam-1"), "Apex Legends")
        self.assertFalse([k for k in kaynaklar.values() if ISARET.search(k)])


def _oge(appid, dosya, bicim=None, basari=1):
    return {"id": appid, "success": basari,
            "assets": {"asset_url_format": bicim or f"steam/apps/{appid}/${{FILENAME}}?t=17", "library_capsule": dosya}}


class DikeyKapak(unittest.TestCase):
    def setUp(self):
        self.yol = os.path.join(tempfile.mkdtemp(), "steam_dikey.json")
        self.istekler = []

    def indir(self, url):
        import urllib.parse
        ids = [x["appid"] for x in json.loads(urllib.parse.unquote(url.split("input_json=")[1]))["ids"]]
        self.istekler.append(ids)
        return {"response": {"store_items": [
            _oge(a, "library_600x900.jpg" if a % 2 else f"abc{a}/library_capsule.jpg") for a in ids if a != 99]}}

    def test_adres(self):
        self.assertEqual(D.dikey_adresi(_oge(2807960, "5efb/library_capsule.jpg")),
                         "https://shared.akamai.steamstatic.com/store_item_assets/steam/apps/2807960/5efb/library_capsule.jpg?t=17")
        self.assertIsNone(D.dikey_adresi(_oge(730, "library_600x900.jpg")))   # varsayılanla aynı
        self.assertIsNone(D.dikey_adresi({"id": 1, "assets": {}}))
        self.assertIsNone(D.dikey_adresi(_oge(1, "x.jpg", bicim="steam/apps/1/x")))   # ${FILENAME} yok
        self.assertIn("include_assets", D.istek_adresi([1]).replace("%22", '"'))

    def test_guncelle_paket_sinir_hata_ve_cikti(self):
        idler = [-5, 2, 3, 99] + list(range(100, 160))
        s = D.guncelle(idler, "2026-12-12", self.indir, yol=self.yol, bekle=lambda _: None, en_fazla=55)
        self.assertEqual([len(p) for p in self.istekler], [50, 5])          # 50'lik paket, günlük sınır 55
        self.assertNotIn(-5, self.istekler[0])
        self.assertEqual((s["sorulan"], s["hata"]), (55, 1))                 # 99 yanıtta yok
        self.assertEqual(s["bekleyen"], 63 - 54)
        a = D.adresler(self.yol)
        self.assertIn("2", a)
        self.assertNotIn("3", a)                                             # tek numara: varsayılan dosya
        self.assertNotIn("99", D.oku(self.yol)["oyunlar"])                   # hata: yarın yeniden
        self.istekler.clear()
        D.guncelle(idler, "2026-12-12", self.indir, yol=self.yol, bekle=lambda _: None, en_fazla=55)
        self.assertEqual(self.istekler, [], "aynı gün hak bitti")
        D.guncelle(idler, "2026-12-13", self.indir, yol=self.yol, bekle=lambda _: None, en_fazla=55)
        self.assertEqual(self.istekler[0][0], 99, "önce hiç sorulmamışlar (popülerlik sırasıyla)")

    def test_30_gun(self):
        D.guncelle([2, 4], "2026-11-01", self.indir, yol=self.yol, bekle=lambda _: None)
        self.istekler.clear()
        D.guncelle([2, 4], "2026-11-30", self.indir, yol=self.yol, bekle=lambda _: None)
        self.assertEqual(self.istekler, [])
        D.guncelle([2, 4], "2026-12-01", self.indir, yol=self.yol, bekle=lambda _: None)
        self.assertEqual(self.istekler, [[2, 4]])

    def test_steam_durumu_yok_varsayilan_farkli(self):
        self.assertEqual(D.steam_durumu(_oge(1, "abc/library_capsule.jpg")), "farkli")
        self.assertEqual(D.steam_durumu(_oge(1, "library_600x900.jpg")), "varsayilan")
        cod = {"id": 2933620, "success": 1, "assets": {"asset_url_format": "steam/apps/2933620/${FILENAME}",
                                                       "main_capsule": "x.jpg", "header": "h.jpg"}}
        self.assertEqual(D.steam_durumu(cod), "yok")                         # Black Ops 6: library_capsule yok
        self.assertEqual(D.steam_durumu({"id": 1, "success": 2}), "yok")

    def test_eski_kayit_yeniden_sorulur_populer_once(self):
        """17.12.2026 öncesi kayıtlarda "steam" yok (varsayılanla yok ayırt edilmiyordu): hiç sorulmamış sayılır;
        yenileme de popülerlik sırasıyla."""
        D.yaz({"oyunlar": {"5": {"tarih": "2026-12-16", "dikey": None},
                           "6": {"tarih": "2026-11-01", "dikey": None, "steam": "varsayilan"},
                           "7": {"tarih": "2026-12-16", "dikey": None, "steam": "varsayilan"}}, "gun": {}}, self.yol)
        self.assertEqual(D.sorulacaklar([7, 6, 5, 8], D.oku(self.yol), "2026-12-17"), [5, 8, 6])

    def test_igdb_yedegi(self):
        D.yaz({"oyunlar": {"10": {"tarih": "2026-12-17", "dikey": None, "steam": "yok"},
                           "11": {"tarih": "2026-12-17", "dikey": None, "steam": "varsayilan"},
                           "12": {"tarih": "2026-12-17", "dikey": None, "steam": "yok", "igdb": None,
                                  "igdb_tarih": "2026-12-10"},
                           "13": {"tarih": "2026-12-17", "dikey": None, "steam": "yok"}}, "gun": {}}, self.yol)
        oyunlar = [(13, "C"), (10, "A"), (11, "B"), (12, "D")]
        self.assertEqual(D.igdb_aranacaklar(oyunlar, "2026-12-17", self.yol), {13: "C", 10: "A"})
        self.assertEqual(D.igdb_aranacaklar(oyunlar, "2026-12-17", self.yol, en_fazla=1), {13: "C"})
        D.igdb_yaz({"10": {"kapak": D.IGDB_KAPAK + "co1.jpg"}, "13": {"kapak": "https://baska/x.jpg"}},
                   {10: "A", 13: "C"}, "2026-12-17", self.yol)
        self.assertEqual(D.adresler(self.yol), {"10": D.IGDB_KAPAK + "co1.jpg"})
        self.assertEqual(D.igdb_aranacaklar(oyunlar, "2026-12-17", self.yol), {})   # 30 gün sorulmaz
        self.assertEqual(D.igdb_aranacaklar(oyunlar, "2027-01-11", self.yol), {12: "D"})    # 12: 32 gün
        self.assertEqual(D.igdb_aranacaklar(oyunlar, "2027-01-16", self.yol), {13: "C", 10: "A", 12: "D"})
        # Steam'e yeniden sorulduğunda yine yoksa IGDB yedeği korunur; Steam kapak verirse Steam'inki
        def indir(url):
            return {"response": {"store_items": [{"id": 10, "success": 1, "assets": {"asset_url_format": "f/${FILENAME}"}}]}}
        D.guncelle([10], "2027-02-01", indir, yol=self.yol, bekle=lambda _: None)
        self.assertEqual(D.adresler(self.yol)["10"], D.IGDB_KAPAK + "co1.jpg")

    def test_yayinda(self):
        yayin = {o["id"]: o for o in json.load(open(os.path.join(KOK, "yayin", "oyunlar.json"), encoding="utf-8"))}
        self.assertIn("/2807960/", yayin[2807960]["dikey"])
        self.assertTrue(yayin[2807960]["dikey"].split("?")[0].endswith("/library_capsule.jpg"))
        self.assertNotIn("dikey", yayin[730])                                # varsayılan adres doğru
        for o in yayin.values():
            if "dikey" in o:
                self.assertNotEqual(o["dikey"], D.VARSAYILAN.format(o["id"]))
            if o["id"] < 0 and str(o.get("kapakUrl", "")).startswith(D.IGDB_KAPAK):
                self.assertEqual(o.get("dikey"), o["kapakUrl"], o["ad"])  # Steam dışı: IGDB kapağı dikey


class IgdbKapak(unittest.TestCase):
    def test_kapaksizlar_ve_duzeltmeye_yazma(self):
        d = tempfile.mkdtemp()
        elle, duz = os.path.join(d, "elle.json"), os.path.join(d, "duz.json")
        json.dump([{"appid": -1, "kapak": "https://a"}, {"appid": -5}, {"appid": -8}], open(elle, "w"))
        json.dump({"aciklama": "x", "elle": {"-8": "https://hsr"}, "cozulen": {"1": "u"}}, open(duz, "w"))
        eksik = igdb_kapak.kapaksizlar({-1: "Valorant", -5: "Genshin Impact", -8: "Honkai: Star Rail"}, elle, duz)
        self.assertEqual(eksik, {-5: "Genshin Impact"})
        n = igdb_kapak.duzeltmeye_yaz({"-5": {"ad": "Genshin Impact", "kapak": "https://g"},
                                       "-1": {"ad": "VALORANT", "kapak": "https://v2"}}, eksik, duz)
        self.assertEqual(n, 1)
        v = json.load(open(duz, encoding="utf-8"))
        self.assertEqual(v["elle"], {"-8": "https://hsr", "-5": "https://g"})
        self.assertEqual(v["cozulen"], {"1": "u"})

    def test_gercek_durum(self):
        self.assertLessEqual(set(igdb_kapak.kapaksizlar()), {-5, -8})   # Günlük IGDB adımı doldurdukça azalır


class IgdbGunluk(unittest.TestCase):
    SIR = "cok-gizli-sir-123"

    def setUp(self):
        d = tempfile.mkdtemp()
        self.yayin, self.duz = os.path.join(d, "oyunlar.json"), os.path.join(d, "duz.json")
        json.dump([{"id": -5, "ad": "Genshin Impact"}, {"id": -8, "ad": "Honkai: Star Rail"},
                   {"id": 730, "ad": "Counter-Strike 2", "kapakUrl": "https://k"}], open(self.yayin, "w"))
        json.dump({"aciklama": "x", "elle": {}, "cozulen": {}}, open(self.duz, "w"))
        self.istekler = []

    def istek(self, url, veri=None, basliklar=None):
        self.istekler.append((url, veri, basliklar))
        if "oauth2/token" in url:
            return {"access_token": "jeton"}
        if b"Genshin" in veri:
            return [{"name": "Genshin Impact", "cover": {"image_id": "co1abc"}}]
        return []

    def calistir(self, ortam):
        return igdb_kapak.gunluk_calistir(ortam, self.istek, self.yayin, self.duz)

    def test_yalniz_kapaksizlar_sorulur_elleye_yazilir(self):
        s = self.calistir({"TWITCH_CLIENT_ID": "id", "TWITCH_CLIENT_SECRET": self.SIR})
        self.assertEqual((s["aranan"], s["bulunan"], s["yazilan"], s["durum"]), (2, 1, 1, "tamam"))
        sorgular = b" ".join(v for u, v, _ in self.istekler if "igdb" in u)
        self.assertNotIn(b"Counter-Strike", sorgular)
        self.assertEqual(json.load(open(self.duz))["elle"],
                         {"-5": "https://images.igdb.com/igdb/image/upload/t_cover_big_2x/co1abc.jpg"})
        self.assertIn("IGDB kapak: 1 bulundu", igdb_kapak.rapor_satiri(s))
        # sır adreste değil gövdede; dosyalara yazılmaz
        self.assertFalse(any(self.SIR in u for u, _, _ in self.istekler))
        for yol in (self.yayin, self.duz):
            self.assertNotIn(self.SIR, open(yol, encoding="utf-8").read())
        # ikinci çalıştırma: -5 artık elle'de, yalnız -8 aranır
        self.istekler.clear()
        self.assertEqual(self.calistir({"TWITCH_CLIENT_ID": "id", "TWITCH_CLIENT_SECRET": self.SIR})["aranan"], 1)

    def test_steamde_dikey_kapagi_olmayan_igdbde_aranir(self):
        dikey_yol = os.path.join(os.path.dirname(self.yayin), "dikey.json")
        json.dump([{"id": 2933620, "ad": "Call of Duty: Black Ops 6", "sira": 1, "kapakUrl": "https://k"},
                   {"id": 730, "ad": "Counter-Strike 2", "sira": 0, "kapakUrl": "https://k"}], open(self.yayin, "w"))
        D.yaz({"oyunlar": {"2933620": {"tarih": "2026-12-17", "dikey": None, "steam": "yok"},
                           "730": {"tarih": "2026-12-17", "dikey": None, "steam": "varsayilan"}}, "gun": {}}, dikey_yol)

        def istek(url, veri=None, basliklar=None):
            self.istekler.append((url, veri, basliklar))
            if "oauth2/token" in url:
                return {"access_token": "jeton"}
            return [{"name": "Call of Duty: Black Ops 6", "cover": {"image_id": "co8abc"}}] if b"Black Ops 6" in veri else []
        s = igdb_kapak.gunluk_calistir({"TWITCH_CLIENT_ID": "id", "TWITCH_CLIENT_SECRET": self.SIR}, istek,
                                       self.yayin, self.duz, dikey_yol, bugun="2026-12-17")
        self.assertEqual((s["aranan"], s["dikey_aranan"], s["dikey_bulunan"]), (0, 1, 1))
        self.assertNotIn(b"Counter-Strike", b" ".join(v for u, v, _ in self.istekler if "igdb" in u))
        self.assertEqual(D.adresler(dikey_yol), {"2933620": D.IGDB_KAPAK + "co8abc.jpg"})
        self.assertIn("1 tanesine IGDB dikey kapağı bulundu", igdb_kapak.rapor_satiri(s))
        self.assertNotIn(self.SIR, open(dikey_yol, encoding="utf-8").read())

    def test_anahtar_yoksa_atlanir(self):
        s = self.calistir({})
        self.assertEqual(s["durum"], "anahtar_yok")
        self.assertEqual(self.istekler, [])
        self.assertIn("anahtar yok", igdb_kapak.rapor_satiri(s))

    def test_giris_hatasinda_sir_mesaja_girmez(self):
        def bozuk(url, veri=None, basliklar=None):
            raise ValueError(f"hata {url} {veri}")
        with self.assertRaises(RuntimeError) as h:
            igdb_kapak.giris("id", self.SIR, bozuk)
        self.assertNotIn(self.SIR, str(h.exception))
        self.assertIsNone(h.exception.__cause__)
        s = igdb_kapak.gunluk_calistir({"TWITCH_CLIENT_ID": "id", "TWITCH_CLIENT_SECRET": self.SIR},
                                       bozuk, self.yayin, self.duz)
        self.assertEqual(s["durum"], "giris_hatasi")
        self.assertNotIn(self.SIR, igdb_kapak.rapor_satiri(s))

    def test_gunluk_akisinda_anahtarlar_secrets_ten(self):
        yml = open(os.path.join(KOK, ".github", "workflows", "gunluk.yml"), encoding="utf-8").read()
        self.assertIn("TWITCH_CLIENT_ID: ${{ secrets.TWITCH_CLIENT_ID }}", yml)
        self.assertIn("TWITCH_CLIENT_SECRET: ${{ secrets.TWITCH_CLIENT_SECRET }}", yml)


if __name__ == "__main__":
    unittest.main()
