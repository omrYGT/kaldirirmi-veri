"""
arac/youtube_fps.py'nin video önceliğini ve geniş aramasını sahte YouTube ve Gemini ile test eder (ağ yok, kota harcanmaz):
elle okumaların sayılması, doymuş oyun, eksik kart grubu, günde oyun başına 2 video, oyunların bütün YouTube'da aranması,
onaysız kanal ölçümünün tahmine giriş kuralı ve Actions özetinin satırları.
Kullanım:  python arac/test_genis_arama.py
"""
import datetime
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


class GenisOrtam(Ortam):
    """Geniş arama açık (ayar.json); arama sonuçları oyun kimliğiyle verilir."""
    AD = {o["id"]: o["ad"] for o in T.ORNEK_OYUNLAR}

    def genis_kur(self, arama=None, olcumler=(), **ayar):
        Y._yaz(self.yollar["ayar"], {"genis_arama": {"acik": True, "tahmine_kat": False}, **ayar})
        Y._yaz(self.yollar["olcumler"], list(olcumler))
        SahteYT.sayfalar, SahteYT.videolar, SahteYT.aramalar = [], {}, {}
        for oyun, videolar in (arama or {}).items():
            SahteYT.aramalar[(None, Y.oyun_sorgusu(self.AD[oyun]))] = [v["id"] for v in videolar]
            SahteYT.videolar.update({v["id"]: v for v in videolar})

    def yv(self, vid, kart="RTX 4060", oyun=570, kanal="A", baslik=None, **k):
        """Listemizde olmayan kanalın videosu (kanal: adı; kimliği "UC" + adı)"""
        v = T.video(vid, baslik=baslik or f"{kart} | {self.AD[oyun]} - 1080p Low, Medium, High, Ultra", **k)
        v["snippet"].update(channelId="UC" + kanal, channelTitle=kanal)
        return v

    def aranan(self, yt):
        return [q for k, q in yt.arama_istekleri if k is None]


class GenisArama(GenisOrtam):
    def test_sira_olcumsuz_populerlikle_sonra_tek_videolu_kilitli_ve_hafif_sonda(self):
        oyunlar = [{"id": i, "ad": str(i), "sira": s, **ek} for i, s, ek in (
            (1, 5, {}), (2, 1, {}), (3, 0, {}), (4, 2, {"fpsKilidi": 60}), (5, 3, {}), (6, 4, {}), (7, 6, {}),
            (8, 7, {"cikis": "2027-03-01"}))]
        sira = Y.genis_sirasi(oyunlar, {3: 1, 6: 2}, {"aranan": {"7": "2026-12-16"}}, "2026-12-29", hafif={5})
        self.assertEqual([o["id"] for o in sira], [2, 1, 3, 4, 5], "7 son 14 günde arandı, 8 daha çıkmadı, 6'nın 2 videosu var")
        sira = Y.genis_sirasi(oyunlar, {}, {"aranan": {"7": "2026-12-15"}}, "2026-12-29", videolu={2})
        self.assertEqual([o["id"] for o in sira][:4], [3, 5, 6, 1], "onaylı kanalda videosu bekleyen 2 aranmaz")
        self.assertIn(7, [o["id"] for o in sira], "14 gün doldu")

    def test_hafif_oyun_her_kartta_200_ustu(self):
        parcalar = {"gpu": [{"ad": "eski", "puan": 5, "vram": 1}, {"ad": "zayıf", "puan": 25, "vram": 4}, {"ad": "güçlü", "puan": 300, "vram": 16}],
                    "cpu": [{"ad": "C", "puan": 900}]}
        oyunlar = [{"id": 1, "min": {"gpu": 1, "cpu": 1}, "oner": {"gpu": 2, "cpu": 1}},
                   {"id": 2, "min": {"gpu": 50, "cpu": 10}, "oner": {"gpu": 100, "cpu": 10}}, {"id": 3}]
        self.assertEqual(Y.hafif_oyunlar(oyunlar, parcalar), {1})

    def test_olcumsuz_oyun_butun_youtubeda_aranir_kayit_onaysiz_kalir(self):
        self.genis_kur({570: [self.yv("a", "RTX 4060")]})
        yt, gem = self.calistir(adet=20)
        self.assertEqual(self.aranan(yt)[:3], ["Counter-Strike 2 FPS test 1080p", "VALORANT FPS test 1080p", "Dota 2 FPS test 1080p"])
        self.assertEqual(len(yt.arama_istekleri), len(T.ORNEK_OYUNLAR), "oyun başına 1 arama, onaylı kanallarda arama yok")
        self.assertEqual([v for v, _ in gem.istekler], ["a"])
        k = self.oku("olcumler", [])
        self.assertEqual({(x["durum"], x["onaysiz"], x["kanal"], x["kanal_adi"]) for x in k}, {("kontrol", True, "UCA", "A")})
        d = self.oku("genis", {})
        self.assertEqual(set(d["aranan"]), {str(o["id"]) for o in T.ORNEK_OYUNLAR})
        with open(self.yollar["genis"], encoding="utf-8") as f:
            self.assertNotIn("Low, Medium", f.read(), "video başlığı saklanmaz")

    def test_kapaliyken_arama_yok(self):
        self.genis_kur({570: [self.yv("a")]}, genis_arama={"acik": False, "tahmine_kat": False})
        yt, gem = self.calistir(adet=20)
        self.assertEqual((yt.arama_istekleri, gem.istekler), ([], []))

    def test_gunde_en_cok_20_arama_ayni_gun_surer(self):
        self.assertEqual(Y.GUNLUK_ARAMA, 20)
        self.genis_kur()
        with mock.patch.object(Y, "GUNLUK_ARAMA", 3):
            yt, _ = self.calistir()
            self.assertEqual(self.aranan(yt), [Y.oyun_sorgusu(self.AD[i]) for i in (730, -1, 570)])
            yt, _ = self.calistir()
            self.assertEqual(yt.arama_istekleri, [], "bugünkü hak bitti")
            Y._yaz(self.yollar["butce"], {**self.oku("butce", {}), "tarih": "2026-01-01"})
            yt, _ = self.calistir()
            self.assertEqual(self.aranan(yt), [Y.oyun_sorgusu(self.AD[i]) for i in (252950, 105600, 413150)],
                             "bulunamayan oyun 14 gün aranmaz")

    def test_youtube_birimi_siniri_asilmaz(self):
        self.genis_kur()
        kalan = 3 * Y.ARAMA_BIRIM + Y.TAM_GEZME_BIRIM
        Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "yt_birim": Y.YT_GUNLUK_BIRIM - kalan})
        yt, _ = self.calistir()
        self.assertEqual(len(yt.arama_istekleri), 2, "arşiv gezmesinin payı ve küçük istekler ayrılır")
        self.assertLessEqual(self.oku("butce", {})["yt_birim"], Y.YT_GUNLUK_BIRIM)
        self.assertIn("geniş arama yarına kaldı", self.rapor)

    def test_ag_hatasinda_oyun_aranmis_sayilmaz(self):
        self.genis_kur()
        with mock.patch.object(SahteYT, "ara", side_effect=TimeoutError()):
            self.calistir()
        self.assertEqual(self.oku("genis", {})["aranan"], {})
        self.assertIn("Geniş arama yapılamadı", self.rapor)

    def test_uc_farkli_kanal_biri_zayif_biri_guclu_ikisi_bugun_biri_yarin(self):
        self.genis_kur({570: [self.yv("g1", "RTX 4060", kanal="A"), self.yv("g2", "RTX 4070", kanal="A"), self.yv("o", "GTX 1060 6GB", kanal="B"),
                              self.yv("z", "GTX 1650", kanal="C"), self.yv("x", "RX 6600", kanal="D")]})
        with mock.patch.object(Y, "GUNLUK_ARAMA", 3):
            yt, gem = self.calistir(adet=20)
            self.assertEqual([v for v, _ in gem.istekler], ["z", "g1"], "önce zayıf ve güçlü kart; günde oyun başına 2 video")
            self.assertEqual(self.oku("genis", {})["aday"], {"570": ["o"]})
            Y._yaz(self.yollar["butce"], {**self.oku("butce", {}), "tarih": "2026-01-01", "arama": 3})
            yt, gem = self.calistir(adet=20)
        self.assertEqual([v for v, _ in gem.istekler], ["o"], "üçüncüsü yeni arama harcamadan ertesi gün")
        self.assertNotIn(Y.oyun_sorgusu("Dota 2"), self.aranan(yt))
        self.assertEqual(self.oku("genis", {})["aday"], {})

    def test_secim(self):
        def a(ad, kart, kanal, **ek):
            return ({"vid": ad, "gpu": kart, "gruplar": [[{}]], **ek}, "UC" + kanal, kanal)
        def sec(*adaylar):  # noqa: E306
            return [x[0]["vid"] for x in Y.genis_sec(list(adaylar), PUAN)]
        self.assertEqual(sec(a("1", "RTX 4060", "A"), a("2", "RTX 4070", "A"), a("3", "RX 6600", "a !")), ["1"], "aynı kanaldan tek video")
        self.assertEqual(sec(a("z", "GTX 1650", "A"), a("g", "RTX 4060", "A"), a("z2", "GTX 1650", "B")), ["z2", "g"],
                         "zayıf ve güçlü kart farklı kanaldan olacak biçimde seçilir")
        self.assertEqual(sec(a("z", "GTX 1650", "A"), a("z2", "GTX 1050 Ti", "B")), ["z2", "z"], "35 puanın altındaki kart önce")
        self.assertEqual(sec(a("5", "RTX 5070", "A"), a("4", "RTX 4060", "B"), a("n", "RTX 4070", "C", gruplar=[None])), ["4", "n", "5"],
                         "bölüm listesi olan ve günlük payı sınırlı olmayan kart önce")

    def test_video_sartlari(self):
        esl = Y.Eslestirici(T.ORNEK_OYUNLAR, T.ORNEK_PARCALAR)

        def neden(**k):
            sure = k.pop("sure", None)
            v = self.yv("v", **k)
            if sure:
                v["contentDetails"]["duration"] = f"PT{sure}S"
            return Y.genis_plani(v, 570, esl, set())[1]
        self.assertIsNone(neden())
        for ad, k in (("başka oyun", {"oyun": 105600}), ("devam oyunu", {"baslik": "RTX 4060 | Dota 3 - 1080p"}),
                      ("40 dakikadan uzun", {"sure": 2401}), ("Shorts", {"sure": 180}),
                      ("Shorts etiketi", {"baslik": "RTX 4060 | Dota 2 - 1080p #shorts"}),
                      ("optimized", {"baslik": "RTX 4060 | Dota 2 - 1080p Optimized Settings"}),
                      ("best settings", {"baslik": "RTX 4060 | Dota 2 - BEST SETTINGS 1080p"}),
                      ("best graphics settings", {"baslik": "RTX 4060 | Dota 2 best graphics settings for FPS"}),
                      ("modlu", {"baslik": "RTX 4060 | Dota 2 with 200 mods - 1080p"}),
                      ("işlemci yok", {"aciklama_basi": "RAM: 16GB"}), ("işlemci tanınmıyor", {"aciklama_basi": "CPU: Core i4-999"}),
                      ("iki kart", {"baslik": "RTX 4060 vs RX 7600 | Dota 2 - 1080p"}), ("kart yok", {"baslik": "Dota 2 - 1080p benchmark"}),
                      ("bölümde yazmayan ölçekleme", {"baslik": "RTX 4060 | Dota 2 - 1080p DLSS Quality"}),
                      ("yasaklı kanal", {"kanal": "Hardware Tested"}), ("yasaklı kanal 2", {"kanal": "QualityTechSG"}),
                      ("yasaklı kanal 3", {"kanal": "Jansn  Benchmarks"}), ("kapalı kanal", {"kanal": "Tech Imperium"}),
                      ("kapalı kanal 2", {"kanal": "TESTING GAMES"})):
            with self.subTest(ad):
                self.assertTrue(neden(**k))
        v = self.yv("v")
        v["snippet"]["channelId"] = ZW
        self.assertTrue(Y.genis_plani(v, 570, esl, set())[1], "listedeki kanalın arşivi zaten geziliyor")

    def test_oyun_kart_islemci_ve_ayar_nerede_yaziyorsa_oradan(self):
        esl = Y.Eslestirici(T.ORNEK_OYUNLAR, T.ORNEK_PARCALAR)

        def plan(baslik, aciklama, sure="PT10M"):
            v = {"id": "v", "snippet": {"title": baslik, "description": aciklama, "channelId": "UCA", "channelTitle": "A"},
                 "contentDetails": {"duration": sure}}
            p, neden = Y.genis_plani(v, 570, esl, set())
            return p and (p["gpu"], p["cpu"], [[b and (b["bas"], b["cozunurluk"], b["ayar"]) for b in g] if g else g for g in p["gruplar"]]) or neden
        sistem = "GPU: NVIDIA GeForce RTX 4060\nCPU: AMD Ryzen 5 5600\n"
        self.assertEqual(plan("Benchmark in 1080p", "Game: Dota 2\n" + sistem + "0:00 Low\n1:30 High"),
                         ("RTX 4060", "AMD Ryzen 5 5600", [[(0, 1080, "dusuk"), (90, 1080, "yuksek")]]))
        self.assertEqual(plan("Dota 2 - RTX 4060 + Ryzen 5 5600 - 1080p", "Settings: High"),
                         ("RTX 4060", "AMD Ryzen 5 5600", [[(0, 1080, "yuksek")]]), "tek ayarlı video: bütün videoyu Gemini'ye göndermeden")
        self.assertEqual(plan("Dota 2 - RTX 4060 - 1080p", sistem), ("RTX 4060", "AMD Ryzen 5 5600", [None]), "ayar ekrandan okunur")
        self.assertEqual(plan("Dota 2 - RTX 4060 - 1080p", sistem + "Settings: Low / High"), ("RTX 4060", "AMD Ryzen 5 5600", [None]))
        for baslik, aciklama in (("Dota 2 - RTX 4060 - 1080p", sistem + "Settings: High, DLSS Quality"),
                                 ("Dota 2 - RTX 4060 - 1080p", sistem + "Upscaling: DLSS Quality\n0:00 Low\n1:30 High"),
                                 ("Dota 2 - RTX 4060 - 1080p", sistem + "Frame Generation: On\n0:00 Low\n1:30 High"),
                                 ("Dota 2 - RTX 4060 - 1440p", sistem), ("Dota 2 - RTX 4060 - 1440p", sistem + "0:00 Low\n1:30 High")):
            with self.subTest(baslik + aciklama):
                self.assertIsInstance(plan(baslik, aciklama), str)

    def test_elle_okunan_video_okunmaz(self):
        self.genis_kur({570: [self.yv("e1", kanal="A"), self.yv("b", kanal="B")]})
        self.elle_yaz(("e1", 570, "RTX 4060", "A", 900))
        _, gem = self.calistir(adet=20)
        self.assertEqual([v for v, _ in gem.istekler], ["b"], "aynı videonun elle okuması kalır")

    def test_onayli_kanalda_okunacak_videosu_olan_oyun_aranmaz(self):
        self.genis_kur({570: [self.yv("a")]})
        SahteYT.sayfalar, SahteYT.videolar = [["z"]], {**SahteYT.videolar, "z": self.kartli("z", "RTX 4060", "Dota 2")}
        yt, gem = self.calistir(adet=20)
        self.assertEqual([v for v, _ in gem.istekler], ["z"])
        self.assertNotIn(Y.oyun_sorgusu("Dota 2"), self.aranan(yt))

    def test_gunun_yarisi_genis_aramaya_kalani_eski_siraya(self):
        self.assertEqual(Y.GENIS_GUNLUK_SANIYE, 3.5 * 3600)
        self.genis_kur({730: [self.yv("a", oyun=730)], -1: [self.yv("b", oyun=-1)], 252950: [self.yv("c", oyun=252950)]})
        SahteYT.sayfalar = [["z1", "z2"]]
        SahteYT.videolar.update(z1=self.kartli("z1", "RTX 4060", "Dota 2"), z2=self.kartli("z2", "RTX 4060", "Terraria"))
        sn = sum(s - b for b, s in map(Y.kesit, Y.bolumleri_ayir(SahteYT.videolar["z1"]["snippet"]["description"], 480)[:4]))
        with mock.patch.object(Y, "GENIS_GUNLUK_SANIYE", 2 * sn):
            _, gem = self.calistir(adet=20)
        self.assertEqual([v for v, _ in gem.istekler], ["a", "b", "z1", "z2"], "önce geniş arama kendi payı kadar, sonra eski sıra")
        self.assertEqual(self.oku("butce", {})["genis"]["saniye"], 2 * sn)
        self.assertEqual(self.oku("genis", {})["aday"], {"252950": ["c"]}, "sığmayan video yarına")
        # payını dolduramazsa kalan süre eski sıranındır
        self.genis_kur()
        SahteYT.sayfalar = [["z1", "z2"]]
        SahteYT.videolar = {v: self.kartli(v, "RTX 4060", o) for v, o in (("z1", "Dota 2"), ("z2", "Terraria"))}
        for a in ("butce", "genis"):
            Y._yaz(self.yollar[a], {})
        Y._yaz(self.yollar["islenen"], [])
        with mock.patch.object(Y, "GUNLUK_VIDEO_SANIYE", 2 * sn):
            _, gem = self.calistir(adet=20)
        self.assertEqual([v for v, _ in gem.istekler], ["z1", "z2"])

    def test_gecici_hatada_video_yarina_kalir(self):
        self.genis_kur({570: [self.yv("a")]})
        SahteGemini.cevaplar = [Y.GeciciHata("503")]
        self.calistir(adet=20)
        self.assertEqual((self.oku("genis", {})["aday"], self.oku("hatalar", {})), ({"570": ["a"]}, {}))
        _, gem = self.calistir(adet=20)
        self.assertEqual([v for v, _ in gem.istekler], ["a"], "yeni arama gerekmez")

    def test_kart_aramasinda_da_yasakli_kanal_ve_elle_video_okunmaz(self):
        videolar = [self.yv("yasak", "GTX 1080 Ti", kanal="Hardware Tested"), self.yv("elle", "GTX 1080 Ti", kanal="B"),
                    self.yv("iyi", "GTX 1080 Ti", kanal="C")]
        self.kart_kur("GTX 1080 Ti", arama={"GTX 1080 Ti": videolar})
        self.elle_yaz(("elle", 570, "GTX 1080 Ti", "B", 300))
        _, gem = self.calistir(adet=20)
        self.assertEqual([v for v, _ in gem.istekler], ["iyi"])


class OkumaOnayi(GenisOrtam):
    """Onaysız kanalın okuması: ekrandaki AVG anlık okumalarla uyuşuyorsa doğru, yoksa kontrol modeli aynı kesiti okur."""
    @staticmethod
    def cevap(*fps, avg=None):
        return lambda kesitler: {"bolumler": [
            {"bolum": i, "okumalar": [{"t": t, "fps": f, "avg": avg and f} for t in range(7)]} for i, f in enumerate(fps[:len(kesitler)])]}

    def onaylar(self):
        return [(k["okuma_onayi"], "kesit" in k, k["durum"]) for k in self.oku("olcumler", [])]

    def test_avg_dogrularsa_kontrol_modeli_harcanmaz(self):
        self.genis_kur({570: [self.yv("a")]})
        SahteGemini.kontrolcular_ayar = list(Y.KONTROL_MODELLERI)
        SahteGemini.cevaplar = [self.cevap(100, 90, 80, 70, avg=True)]
        _, gem = self.calistir(adet=20)
        self.assertEqual(self.onaylar(), [("avg", False, "kontrol")] * 4)
        self.assertEqual(len(gem.istekler), 1)

    def test_avg_yoksa_kontrol_modeli_ayni_kesiti_okur(self):
        self.genis_kur({570: [self.yv("a")]})
        SahteGemini.kontrolcular_ayar = list(Y.KONTROL_MODELLERI)
        SahteGemini.cevaplar = [self.cevap(100, 90, 80, 70), self.cevap(110, 90, 100, 70)]
        with mock.patch.object(Y, "genis_kontrol_hakki", lambda gem, butce: 5):
            _, gem = self.calistir(adet=20)
        self.assertEqual([(v, k) for v, k in gem.istekler][0][1], gem.istekler[1][1], "aynı kesitler")
        self.assertEqual(gem.kontrol_istekleri, ["a"])
        self.assertEqual(self.onaylar(), [("model", False, "kontrol"), ("model", False, "kontrol"), ("tutmadi", False, "kontrol"),
                                          ("model", False, "kontrol")], "üçüncü okuma %20 farklı")
        self.assertEqual([k.get("onay_fps") for k in self.oku("olcumler", [])], [110, 90, 100, 70])

    def test_kontrol_hakki_yoksa_bekler(self):
        self.genis_kur({570: [self.yv("a")]})
        SahteGemini.kontrolcular_ayar = list(Y.KONTROL_MODELLERI)
        SahteGemini.cevaplar = [self.cevap(100, 90, 80, 70)]
        with mock.patch.object(Y, "genis_kontrol_hakki", lambda gem, butce: 0):
            self.calistir(adet=20)
        self.assertEqual(self.onaylar(), [("bekliyor", True, "kontrol")] * 4)
        with mock.patch.object(Y, "genis_kontrol_hakki", lambda gem, butce: 5):
            self.calistir(adet=20)
        self.assertEqual(self.onaylar(), [("tutmadi", False, "kontrol")] * 4, "sonraki çalıştırmada okunur (120, 110, ...)")

    def test_ayar_sirasi_tutarsiz_okuma_dogru_sayilmaz(self):
        self.genis_kur({570: [self.yv("a")]})
        SahteGemini.cevaplar = [self.cevap(100, 90, 120, 70, avg=True)]
        self.calistir(adet=20)
        self.assertEqual([o for o, *_ in self.onaylar()], ["avg", "tutmadi", "tutmadi", "avg"])

    def test_kontrol_payi(self):
        """40 istek: geniş arama açıkken 10'u onaysız okumalara, örnekleme 10, Blitzz 10, kanal doğrulaması 4; 6'sı serbest"""
        class G:
            kontrolcular = list(Y.KONTROL_MODELLERI)
            kalan = 20

            def model_kalan(self, m):
                return self.kalan
        b = {"genis": {"kontrol_istek": 0}}
        with mock.patch.dict(Y.KANAL_MODELLER, {"UCAB89lnjc4d84tWcJ3T01gw": ("x",)}, clear=True):
            self.assertEqual((Y.genis_kontrol_hakki(G(), b), Y.kontrol_modeli_kalani(G(), b, True), Y.kontrol_modeli_kalani(G(), b)), (10, 6, 6))
            b["genis"]["kontrol_istek"] = 7
            self.assertEqual(Y.genis_kontrol_hakki(G(), b), 3)
            G.kalan = 8       # 16 kaldı: 14'ü kanalların payı
            self.assertEqual(Y.genis_kontrol_hakki(G(), b), 2)


class OnaysizOrtam(GenisOrtam):
    def onaysiz(self, vid, gpu, kanal, carpan=1.2, oyun=570, onay="avg"):
        """Katsayısız tahminin carpan katı okunmuş, onaysız kanalın kaydı"""
        o = next(o for o in T.ORNEK_OYUNLAR if o["id"] == oyun)
        g = next(g for g in T.ORNEK_PARCALAR["gpu"] if g["ad"] == gpu)
        c = max(T.ORNEK_PARCALAR["cpu"], key=lambda c: c["puan"])
        return {"video": vid, "kanal": "UC" + kanal, "kanal_adi": kanal, "onaysiz": True, "durum": "kontrol", "okuma_onayi": onay,
                "bas": 5, "oyun_id": oyun, "gpu": gpu, "cpu": c["ad"], "ram": 16, "cozunurluk": 1080, "ayar": "yuksek",
                "olcekleme": "kapali", "fg": False, "rt": False, "low1": None, "okuma": 5, "tarih": "2026-12-28",
                "fps": round(TK.gpu_tahmini(o, TK.pc_olustur(g, c, 16, None), "yuksek")[0] * carpan, 1)}

    def ayarla(self, kat):
        self.genis_kur(kalibrasyona_kat=True, genis_arama={"acik": True, "tahmine_kat": kat})


class OnaysizSayim(OnaysizOrtam):
    def test_yalniz_tahmine_girince_sayilir(self):
        o = [self.onaysiz("a", "RTX 4060", "A"), self.onaysiz("b", "GTX 1650", "B")]
        for kat, olcumler, beklenen in ((True, o, {570: 2}), (False, o, {}), (True, o[:1], {})):
            self.ayarla(kat)
            g = Y.elle_sayilanlar(olcumler, {ZW}, T.ORNEK_OYUNLAR, T.ORNEK_PARCALAR)
            self.assertEqual(Y.kapsam_sayimi(olcumler, {ZW}, g)["video"], beklenen, (kat, len(olcumler)))

    def test_yeterli_ya_da_celisen_oyun_yeniden_aranmaz(self):
        """tahmine_kat kapalı: oyun ölçümsüz sayılır ama kuralı sağlayan okumaları var; hak ölçümü olmayan oyuna kalır"""
        self.ayarla(False)
        Y._yaz(self.yollar["olcumler"], [
            self.onaysiz("a", "RTX 4060", "A"), self.onaysiz("b", "GTX 1650", "B"),
            self.onaysiz("c", "RTX 4060", "A", 1.2, 105600), self.onaysiz("d", "GTX 1650", "B", 1.8, 105600),
            self.onaysiz("e", "RTX 4060", "A", 1.2, 730)])
        yt, _ = self.calistir(adet=20)
        sorgular = self.aranan(yt)
        self.assertNotIn(Y.oyun_sorgusu("Dota 2"), sorgular)
        self.assertNotIn(Y.oyun_sorgusu("Terraria"), sorgular)
        self.assertIn(Y.oyun_sorgusu("Counter-Strike 2"), sorgular, "tek okuma yetmez")
        self.assertEqual(self.oku("genis", {})["celiski"], {"105600": {"A": 1.2, "B": 1.8}})
        self.assertIn("Çelişki (kanalların gerçek / tahmin oranı %25'ten fazla ayrı, tahmine girmez): Terraria (A 1.2, B 1.8)", self.rapor)
        self.assertIn("tahmine girebilecek oyun: 1 (Dota 2); tahmine_kat kapalı, girmiyor", self.rapor)


class RaporSatirlari(OnaysizOrtam):
    def test_okunan_videolarin_dagilimi(self):
        """v, videonun okunduğu andaki sayı; aynı gün çalıştırmalar toplanır, yarın sıfırdan"""
        self.arsiv(a=("RTX 4060", "Dota 2"), b=("RTX 4060", "VALORANT"), c=("RTX 4060", "Counter-Strike 2"), d=("RTX 4060", "Terraria"))
        Y._yaz(self.yollar["olcumler"], self.cok_videolu(-1, "GTX 1650", 1) + self.cok_videolu(730, "GTX 1650", 5)
               + self.cok_videolu(105600, "GTX 1650", 7))
        self.calistir(adet=2)
        self.assertIn("Bugün okunan 2 video: 0 videolu oyundan 1 · 1 videoludan 1 · 2-5 videoludan 0 · 6+ videoludan 0", self.rapor)
        self.calistir(adet=20)
        self.assertIn("Bugün okunan 4 video: 0 videolu oyundan 1 · 1 videoludan 1 · 2-5 videoludan 1 · 6+ videoludan 1", self.rapor)
        self.assertEqual(Y.butce_ac(self.oku("butce", {}), "2099-01-01")["dagilim"], [0, 0, 0, 0])

    def test_olcumsuz_oyun_sayisi_ve_dune_fark(self):
        self.arsiv(a=("RTX 4060", "Dota 2"))
        with mock.patch.object(Y, "OLCUMSUZ_ILK", (3, 100)):
            self.calistir(adet=20)
            self.assertIn("Ölçümsüz oyun: ilk 3: 2 · ilk 100: 9 (önceki gün kaydı yok)", self.rapor)
            bugun, bugunku = next(iter(self.oku("genis", {})["olcumsuz"].items()))
            self.assertEqual(bugunku, {"3": 2, "100": 9})
            dun, once = ((datetime.date.fromisoformat(bugun) - datetime.timedelta(n)).isoformat() for n in (1, 2))
            Y._yaz(self.yollar["genis"], {"olcumsuz": {once: {"3": 9, "100": 9}, dun: {"3": 3, "100": 9}, bugun: {"3": 1, "100": 1}}})
            self.calistir(adet=20)
        self.assertIn(f"Ölçümsüz oyun: ilk 3: 2 (-1) · ilk 100: 9 (0), {dun} gününe göre", self.rapor)

    def test_olcumsuz_kaydi_30_gun_tutulur(self):
        d = Y.genis_ac({"olcumsuz": {"2026-11-20": {"100": 1}, "2026-12-10": {"100": 2}}}, "2026-12-29")
        self.assertEqual(d["olcumsuz"], {"2026-12-10": {"100": 2}})

    def test_genis_arama_satiri(self):
        self.genis_kur({570: [self.yv("a")], 730: [self.yv("b", oyun=730)]})
        SahteGemini.cevaplar = [OkumaOnayi.cevap(100, 90, 80, 70, avg=True), OkumaOnayi.cevap(100, 90, 80, 70)]
        self.calistir(adet=20)
        self.assertIn("Geniş arama (bugün): aranan 10 oyun, bulunan 2 video, okunan 2; kabul edilen (okuması doğrulanan) 4 ölçüm, "
                      "kontrol modelini bekleyen 4, tutmayan 0", self.rapor)
        self.assertIn("Geniş aramada videosu bulunamayan 8 oyun: VALORANT, ", self.rapor)
        self.genis_kur(genis_arama={"acik": False, "tahmine_kat": False})
        self.calistir(adet=20)
        self.assertNotIn("Geniş arama (bugün)", self.rapor)

    def test_en_cok_sure_harcanan_5_oyun_yeniden_okumalarla(self):
        self.genis_kur({570: [self.yv("a")], 730: [self.yv("b", oyun=730)]})
        SahteGemini.kontrolcular_ayar = list(Y.KONTROL_MODELLERI)
        SahteGemini.cevaplar = [OkumaOnayi.cevap(100, 90, 80, 70, avg=True), OkumaOnayi.cevap(100, 90, 80, 70)]
        with mock.patch.object(Y, "genis_kontrol_hakki", lambda gem, butce: 5):
            _, gem = self.calistir(adet=20)
        self.assertEqual([v for v, _ in gem.istekler], ["b", "a", "a"], "Dota 2'nin videosu kontrol modeliyle bir kez daha okundu")
        sn = [sum(s - b for b, s in k) for _, k in gem.istekler]
        self.assertEqual(self.oku("butce", {})["oyun_saniye"], {"730": sn[0], "570": sn[1] + sn[2]})
        self.assertIn(f"Bugün en çok süre harcanan 5 oyun: Dota 2 {round((sn[1] + sn[2]) / 60)} dk, Counter-Strike 2 {round(sn[0] / 60)} dk", self.rapor)

    def test_celiski_listesi_kapali_aramada_da_guncellenir(self):
        self.genis_kur(kalibrasyona_kat=True, genis_arama={"acik": False, "tahmine_kat": True})
        Y._yaz(self.yollar["genis"], {"celiski": {"730": {"X": 1, "Y": 2}}})
        self.calistir(adet=20)
        self.assertEqual(self.oku("genis", {})["celiski"], {}, "artık çelişmeyen oyun listeden düşer")


if __name__ == "__main__":
    unittest.main(verbosity=2)
