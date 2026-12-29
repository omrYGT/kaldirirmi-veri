"""
arac/youtube_fps.py'nin video önceliğini ve geniş aramasını sahte YouTube ve Gemini ile test eder (ağ yok, kota harcanmaz):
elle okumaların sayılması, doymuş oyun, eksik kart grubu, günde oyun başına 2 video, oyunların bütün YouTube'da aranması,
onaysız kanal ölçümünün tahmine giriş kuralı ve Actions özetinin satırları.
Kullanım:  python arac/test_genis_arama.py
"""
import json
import os
import sys
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_youtube_fps as T  # noqa: E402  (sahte YouTube / Gemini ve sabit örnek veri)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site"))
import fps_motoru as F  # noqa: E402

Y, TK = T.Y, T.Y.TK
SahteYT, SahteGemini = T.SahteYT, T.SahteGemini
ZW = TK.REFERANS_KANAL
PUAN = {g["ad"]: g["puan"] for g in T.ORNEK_PARCALAR["gpu"]}


class Ortam(unittest.TestCase):
    """Akış testlerinin ortamı (test_youtube_fps.Akis'in kurulumu ve yardımcıları, testleri değil)"""
    YABANCI = T.Akis.YABANCI
    setUp, tearDown, calistir, oku = T.Akis.setUp, T.Akis.tearDown, T.Akis.calistir, T.Akis.oku
    kartli, kabul_olcum, cok_videolu, kart_kur = T.Akis.kartli, T.Akis.kabul_olcum, T.Akis.cok_videolu, T.Akis.kart_kur
    canli_kur, kontrol_ortami = T.Akis.canli_kur, T.Akis.kontrol_ortami

    def arsiv(self, **videolar):
        """zWORMz'un arşivi: {kimlik: (kart, oyun)}"""
        SahteYT.sayfalar = [list(videolar)]
        SahteYT.videolar = {v: self.kartli(v, *x) for v, x in videolar.items()}

    def elle_yaz(self, *okumalar):
        """elle_okumalar.json: (video, oyun, kart, kanal, fps) -> Yüksek ayarda okuma"""
        Y._yaz(os.path.join(self.gecici.name, "elle_okumalar.json"), [
            {"oyun_id": oyun, "gpu": gpu, "cpu": "AMD Ryzen 7 9800X3D", "ram": 16, "cozunurluk": 1080, "ayar": "yuksek",
             "olcekleme": "kapali", "fg": False, "rt": False, "fps": float(fps), "low1": None, "video": v, "bas": 5,
             "kanal_adi": kanal, "durum": "onayli", "tarih": "2026-12-27"} for v, oyun, gpu, kanal, fps in okumalar])

    def doymus(self, oyun, kartlar=("GTX 1650", "GTX 1660 Super", "RTX 3070"), n=6):
        """oyun için n farklı videodan ölçüm, kartlar sırayla"""
        return [self.kabul_olcum(oyun, kartlar[i % len(kartlar)], "dusuk", video_id=f"d{oyun}_{i}") for i in range(n)]


class Sayim(Ortam):
    def test_elle_videolar_da_sayilir_ayni_video_bir_kez(self):
        temel = {"kanal": ZW, "durum": "otomatik", "cozunurluk": 1080, "oyun_id": 1, "ayar": "orta"}
        olcumler = [{**temel, "video": "a", "gpu": "X"}, {**temel, "video": "b", "gpu": "Y"}]
        elle = [{"oyun_id": 1, "gpu": "Y", "video": "b"}, {"oyun_id": 1, "gpu": "Z", "video": "c"},
                {"oyun_id": 1, "gpu": "Z", "video": "c"}, {"oyun_id": 2, "gpu": "X", "video": "e"}]
        s = Y.kapsam_sayimi(olcumler, {ZW}, elle)
        self.assertEqual(s["video"], {1: 3, 2: 1})
        self.assertEqual(s["oyun_kart"], {1: {"X", "Y", "Z"}, 2: {"X"}})
        self.assertEqual(s["kart_video"], {(1, "X"): 1, (1, "Y"): 1, (1, "Z"): 1, (2, "X"): 1})

    def test_yalniz_kalibrasyona_giren_elle_okuma_sayilir(self):
        """Dota 2: 2 kart, 2 kanal -> girer; Terraria: tek kanal -> girmez. Anahtar kapalıysa hiçbiri girmez."""
        self.elle_yaz(("e1", 570, "RTX 4060", "K1", 900), ("e2", 570, "GTX 1650", "K2", 900),
                      ("e3", 105600, "RTX 4060", "K1", 900), ("e4", 105600, "GTX 1650", "K1", 900))
        for kat, beklenen in ((True, {570: 2}), (False, {})):
            Y._yaz(self.yollar["ayar"], {"kalibrasyona_kat": kat})
            g = Y.elle_sayilanlar([], {ZW}, T.ORNEK_OYUNLAR, T.ORNEK_PARCALAR)
            self.assertEqual(Y.kapsam_sayimi([], {ZW}, g)["video"], beklenen)

    def test_elle_olculen_oyun_siranin_basina_gecmez(self):
        """Dota 2'nin 2 elle videosu var: v=0 olan Terraria önce okunur, özet de Dota 2'yi ölçümlü sayar."""
        self.arsiv(d=("RTX 4060", "Dota 2"), t=("RTX 4060", "Terraria"))
        self.elle_yaz(("e1", 570, "RTX 4060", "K1", 900), ("e2", 570, "GTX 1650", "K2", 900))
        Y._yaz(self.yollar["ayar"], {"kalibrasyona_kat": True})
        _, gem = self.calistir(adet=2)
        self.assertEqual([v for v, _ in gem.istekler], ["t", "d"])
        self.assertIn("| ilk 100 | 8 | 1 | 1 |", self.rapor)

    def test_siralama_0_sonra_1_sonra_2_5_videolu(self):
        self.arsiv(iki=("RTX 4060", "Counter-Strike 2"), bir=("RTX 4060", "VALORANT"), sifir=("RTX 4060", "Hogwarts Legacy"))
        Y._yaz(self.yollar["olcumler"], self.cok_videolu(730, "GTX 1650", 2) + self.cok_videolu(-1, "GTX 1650", 1))
        _, gem = self.calistir(adet=5)
        self.assertEqual([v for v, _ in gem.istekler], ["sifir", "bir", "iki"], "popülerlik yalnız grubun içinde")


class Doyma(Ortam):
    def neden(self, kart, kartlar, n=6):
        s = {"video": {1: n}, "oyun_kart": {1: set(kartlar)}}
        return Y.bekletme_nedeni({"oyun_id": 1, "gpu": kart}, s, PUAN, "2026-12-29")

    def test_doymus_tanimi(self):
        """v >= 6, en az 3 farklı kart, biri 40 puanın altında, biri 60 ve üstünde"""
        tam = ("GTX 1650", "GTX 1060 6GB", "GTX 1660 Super")           # 37, 50, 64 puan
        self.assertEqual([self.neden("RTX 4060", tam, n) for n in (5, 6, 11)], [None, "doymus", "doymus"])
        self.assertEqual(self.neden("GTX 1050 Ti", tam), "doymus", "az ölçülen kart istisnası kalktı")
        self.assertEqual(Y.doymus_oyunlar({"video": {1: 6, 2: 6, 3: 5}, "oyun_kart": {1: set(tam), 2: {"GTX 1650"}, 3: set(tam)}},
                                          PUAN), {1})

    def test_eksik_gruptan_kart_okunur(self):
        for ad, kartlar, okunan, bekleyen in (
                ("zayıf eksik", ("RTX 4060", "RTX 3070", "RX 6600"), ("GTX 1650", "GTX 1050 Ti"), ("RTX 4070", "GTX 1060 6GB")),
                ("güçlü eksik", ("GTX 1650", "GTX 1050 Ti", "GTX 1060 6GB"), ("RTX 4060",), ("GTX 1650", "GTX 1060 3GB")),
                ("ikisi de eksik", ("GTX 1060 6GB",), ("GTX 1650", "RTX 4060"), ("GTX 1060 3GB",)),
                ("üçüncü kart eksik", ("GTX 1650", "RTX 4060"), ("GTX 1060 6GB", "RTX 3070"), ("GTX 1650", "RTX 4060"))):
            with self.subTest(ad):
                self.assertEqual([self.neden(k, kartlar) for k in okunan], [None] * len(okunan))
                self.assertEqual([self.neden(k, kartlar) for k in bekleyen], ["kart"] * len(bekleyen))

    def test_doymus_oyunun_videosu_okunmaz_eksik_grubunki_okunur(self):
        self.arsiv(doymus=("RTX 4060", "Cyberpunk 2077"), guclu=("RTX 4060", "Dota 2"), zayif=("GTX 1050 Ti", "Dota 2"))
        Y._yaz(self.yollar["olcumler"], self.doymus(1091500) + self.doymus(570, ("RTX 4070", "RTX 3070", "RX 7600")))
        _, gem = self.calistir(adet=10)
        self.assertEqual([v for v, _ in gem.istekler], ["zayif"])
        self.assertEqual(self.oku("islenen", []), ["zayif"], "bekletilen video işlenmiş sayılmaz")
        self.assertIn("doymuş oyun diye bekletilen: 2", self.rapor, "Dota 2 da zayıf kartla doydu")

    def test_canli_oyun_doymus_olsa_da_yeni_videosu_okunur(self):
        self.canli_kur(self.doymus(570), {"yeni": ("RTX 4060", "Dota 2", 1)})
        _, gem = self.calistir(adet=10)
        self.assertEqual([v for v, _ in gem.istekler], ["yeni"])

    def test_iki_kartli_videoda_yalniz_eksik_grubun_bolumleri(self):
        s = {"video": {1: 6}, "oyun_kart": {1: {"GTX 1650", "GTX 1050 Ti", "RTX 3050 Laptop 4GB"}}}
        grup = lambda kart: [{"bas": 30, "son": 200, "gpu": kart, "ayar": "orta"}]  # noqa: E731
        p = {"oyun_id": 1, "gpu": "RTX 3050 Laptop 4GB", "kartlar": ["RTX 3050 Laptop 4GB", "RTX 5050 Laptop"], "sure": 400,
             "gruplar": [grup("RTX 3050 Laptop 4GB"), grup("RTX 5050 Laptop")]}
        q = Y.eksik_grup_bolumleri(p, s, PUAN)
        self.assertEqual((q["gruplar"], q["kismi"]), ([grup("RTX 5050 Laptop")], True))
        self.assertEqual(Y.eksik_grup_bolumleri(p, {**s, "video": {1: 5}}, PUAN), p, "6 videonun altında bütün bölümler")
        yok = {**p, "gruplar": [g for g in p["gruplar"] if g not in q["gruplar"]]}
        self.assertEqual(Y.eksik_grup_bolumleri(yok, s, PUAN), yok, "kart istisnasıyla seçilen videonun bölümleri boş kalmaz")

    def test_gunde_ayni_oyundan_en_cok_2_video(self):
        self.arsiv(a=("RTX 4060", "Dota 2"), b=("GTX 1650", "Dota 2"), c=("RTX 4070", "Dota 2"), t=("RTX 4060", "Terraria"))
        _, gem = self.calistir(adet=10)
        okunan = [v for v, _ in gem.istekler]
        self.assertEqual((len(okunan), "t" in okunan), (3, True), "Dota 2'den 2, Terraria'dan 1")
        self.assertIn("bugün 2 videosu okunan oyun diye bekletilen: 1", self.rapor)
        _, gem = self.calistir(adet=10)
        self.assertEqual(gem.istekler, [], "aynı gün ikinci çalıştırma da saymaya devam eder")
        Y._yaz(self.yollar["butce"], {**self.oku("butce", {}), "tarih": "2026-01-01"})
        _, gem = self.calistir(adet=10)
        self.assertEqual(len(gem.istekler), 1, "ertesi gün üçüncüsü okunur")

    # ---- kart için ölçüm gerekiyorsa
    def test_gerekli_kart_ayni_karttan_en_az_videolu_doymamis_oyunda_okunur(self):
        """RX 6600'ün Dota 2'de 1 videosu var, Terraria'da yok: ikisi de 2 videolu, önce Terraria."""
        self.arsiv(dota=("RX 6600", "Dota 2"), terraria=("RX 6600", "Terraria"))
        Y._yaz(self.yollar["olcumler"], [
            self.kabul_olcum(570, "RX 6600", "ultra", video_id="e1"), self.kabul_olcum(570, "GTX 1650", "ultra", video_id="e2")]
            + self.cok_videolu(105600, "GTX 1650", 2))
        _, gem = self.calistir(adet=1)
        self.assertEqual([v for v, _ in gem.istekler], ["terraria"])

    def test_gerekli_kartin_baska_videosu_yoksa_doymus_oyun_kart_basina_3(self):
        olcum = self.doymus(1091500) + self.doymus(570) + self.doymus(730)
        self.arsiv(s1=("RX 6600", "Cyberpunk 2077"), s2=("RX 6600", "Dota 2"), s3=("RX 6600", "Counter-Strike 2"),
                   s4=("RX 6600", "Cyberpunk 2077"), yaygin=("RTX 4060", "Dota 2"))
        Y._yaz(self.yollar["olcumler"], olcum)
        _, gem = self.calistir(adet=10)
        okunan = [v for v, _ in gem.istekler]
        self.assertEqual((len(okunan), "yaygin" in okunan), (3, False))
        # Doymamış oyunda videosu varsa doymuş oyun okunmaz
        self.arsiv(s1=("RX 6600", "Cyberpunk 2077"), acik=("RX 6600", "Terraria"))
        for a, veri in (("olcumler", olcum), ("islenen", []), ("butce", {})):
            Y._yaz(self.yollar[a], veri)
        with mock.patch.object(Y, "GUNLUK_VIDEO_SANIYE", 300):      # yalnız bir video sığar
            _, gem = self.calistir(adet=10)
        self.assertEqual([v for v, _ in gem.istekler], ["acik"])

    def test_kart_aramasinda_doymamis_oyunun_videosu_once(self):
        def y(vid, oyun):
            return T.Akis.yabanci_video(self, vid, "GTX 1080 Ti", oyun)
        for videolar, okunan in (([y("d", "Cyberpunk 2077"), y("a", "Terraria")], ["a"]),
                                 ([y("d", "Cyberpunk 2077")], ["d"])):
            self.kart_kur("GTX 1080 Ti", arama={"GTX 1080 Ti": videolar})
            for a, veri in (("olcumler", self.doymus(1091500)), ("islenen", []), ("butce", {})):
                Y._yaz(self.yollar[a], veri)
            _, gem = self.calistir(adet=10)
            self.assertEqual([v for v, _ in gem.istekler], okunan)


class KontrolYeniden(Ortam):
    """Eski "kontrol" kayıtlarının yeniden okunması: doymuş oyuna süre yok, tahminden uzak kayıt önce, günde 30 dakika"""
    def kayit(self, oyun, vid, fps):
        return {**self.kabul_olcum(oyun, "RTX 3060 12GB", "ultra", video_id=vid), "bas": 30, "durum": "kontrol", "fps": fps}

    def test_gunluk_pay_30_dakika(self):
        self.assertEqual(Y.KONTROL_YENIDEN_SANIYE, 30 * 60)

    def test_doymus_oyun_disarida_uzak_kayit_once(self):
        olcumler = [self.kayit(730, "populer", 80), self.kayit(570, "uzak", 500), self.kayit(1091500, "doymus", 500)]
        sira = {730: 0, 570: 5, 1091500: 1}
        self.assertEqual([k["video"] for k in Y.kontrol_sirasi(olcumler, sira, {1091500}, lambda k: k["fps"] > 120)],
                         ["uzak", "populer"])

    def test_uzaklik_yayindaki_tahmine_gore_1_5_kat(self):
        oyunlar = [{"id": 570, "min": {"gpu": 50, "cpu": 10}, "oner": {"gpu": 100, "cpu": 10}}]
        parcalar = {"gpu": [{"ad": "G", "puan": 100, "vram": 8}], "cpu": [{"ad": "C", "puan": 900}]}
        uzak = Y.uzak_kayit(oyunlar, parcalar)
        k = {"oyun_id": 570, "gpu": "G", "cpu": "C", "ram": 16, "ayar": "yuksek", "cozunurluk": 1080}
        t = F.tahmin(oyunlar[0], F.pc_olustur(parcalar["gpu"][0], parcalar["cpu"][0], 16), "yuksek")[0]
        self.assertEqual([uzak({**k, "fps": t * c}) for c in (1.45, 1.6, 1 / 1.6, 1 / 1.45)], [False, True, True, False])
        self.assertFalse(uzak({**k, "fps": 1.0, "gpu": "YOK"}), "tahmini olmayan kayıt uzak sayılmaz")

    def test_akista_doymus_oyunun_kaydi_okunmaz(self):
        self.kontrol_ortami()
        Y._yaz(self.yollar["olcumler"], self.oku("olcumler", []) + self.doymus(570))
        _, gem = self.calistir()
        self.assertEqual(gem.istekler, [])


if __name__ == "__main__":
    unittest.main(verbosity=2)
