"""
Çelişki denetimi (arac/celiski.py): onaylı testin kendi videosu çıkarılarak hesaplanan tahminle karşılaştırılması,
"düzeltme adayı" oyunlar ve data/youtube/celiskiler.json. Ağa çıkmaz.  Kullanım:  python arac/test_celiski.py
"""
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import celiski as C  # noqa: E402

G, TK = C.G, C.TK
OYUN = {"id": 1, "ad": "Deneme", "min": {"gpu": 20.0, "cpu": 20.0, "ram": 8.0}, "oner": {"gpu": 50.0, "cpu": 50.0, "ram": 8.0}}
PARCALAR = {"gpu": [{"ad": a, "puan": p, "vram": 8} for a, p in (("K30", 30.0), ("K50", 50.0), ("K60", 60.0), ("K80", 80.0))],
            "cpu": [{"ad": "C", "puan": 190.0}, {"ad": "YAVAS", "puan": 20.0}]}      # YAVAS'ın işlemci tavanı 40 FPS


def olcum(video, kart, fps, oyun_id=1, ayar="yuksek", **ek):
    return {"video": video, "bas": 30, "kanal": TK.REFERANS_KANAL, "oyun_id": oyun_id, "gpu": kart, "cpu": "C", "ram": 16,
            "cozunurluk": 1080, "ayar": ayar, "olcekleme": "kapali", "fg": False, "rt": False, "fps": float(fps),
            "durum": "otomatik", "tarih": "2026-12-27", "model": "gemini-3.5-flash-lite", **ek}


# Katsayısız tahminin (K50 Yüksek 53, K80 Yüksek 81, K60 63, K30 34 FPS dolayında) çevresinde dört uyumlu test
UYUMLU = [olcum("v1", "K50", 52), olcum("v2", "K80", 82), olcum("v3", "K60", 62), olcum("v4", "K30", 34)]


class Denetim(unittest.TestCase):
    def setUp(self):
        self.enterContext(mock.patch.object(TK, "elle_okumalar", lambda *a, **k: []))

    def veri(self, olcumler, oyunlar=(OYUN,)):
        return G.Veri([dict(k) for k in olcumler], [dict(o) for o in oyunlar], PARCALAR, {})

    def celisen(self, olcumler, **kw):
        return [(x["video"], x["fps"]) for x in C.denetle(self.veri(olcumler, **kw))["celisen"]]

    def test_uyumlu_testler_isaretlenmez(self):
        self.assertEqual(C.denetle(self.veri(UYUMLU)), {"celisen": [], "aday": []})

    def test_iki_yonde_1_8_kattan_fazla_sapan_isaretlenir(self):
        for fps, beklenen in ((7, True), (28, True), (32, False), (75, False), (140, True)):
            liste = self.celisen(UYUMLU + [olcum("x", "K50", fps)])
            self.assertEqual(("x", fps) in liste, beklenen, (fps, liste))

    def test_kaydedilen_alanlar(self):
        x = C.denetle(self.veri(UYUMLU + [olcum("x", "K50", 7)]))["celisen"][0]
        self.assertEqual({a: v for a, v in x.items() if a != "tahmin"},
                         {"video": "x", "bas": 30, "oyun_id": 1, "ad": "Deneme", "gpu": "K50", "cpu": "C", "ayar": "yuksek", "fps": 7.0})
        self.assertTrue(40 < x["tahmin"] < 60, x)

    def test_kendi_videosu_tahmine_katilmaz(self):
        """Aynı videonun bütün testleri aynı yöne kayıksa birbirini doğrulayamaz; tahmin videonun FPS'lerinden etkilenmez"""
        def tahminler(kat):
            kendi = [olcum("x", k, f * kat) for k, f in (("K50", 52), ("K80", 82))]
            return {k["gpu"]: t for k, t in C.tahminler(self.veri(UYUMLU + kendi)) if k["video"] == "x"}
        self.assertEqual(tahminler(1), tahminler(3))
        self.assertEqual(set(tahminler(1)), {"K50", "K80"})
        self.assertEqual(self.celisen(UYUMLU + [olcum("x", "K50", 52 * 3), olcum("x", "K80", 82 * 3)]), [("x", 156.0), ("x", 246.0)])

    def test_denetime_girmeyenler(self):
        uygun = olcum("x", "K50", 7)
        for ad, ek in (("dogrulanmis", {"celiski": "dogrulandi"}), ("elle onaylı", {"durum": "onayli"}),
                       ("kontrol", {"durum": "kontrol"}), ("işlemcisi yok", {"cpu": None}), ("tanınmayan işlemci", {"cpu": "yok"}),
                       ("1440p", {"cozunurluk": 1440}), ("ölçekleme", {"olcekleme": "kalite"}), ("FPS sınırı", {"sinirli": True}),
                       ("onaysız kanal", {"kanal": "baska"}), ("ışın izleme", {"rt": True}),
                       ("eski sürüm", {"eski_surum": True})):
            self.assertEqual(self.celisen(UYUMLU + [{**uygun, **ek}]), [], ad)
        self.assertEqual(self.celisen(UYUMLU + [uygun]), [("x", 7.0)])

    def test_minecraft_ailesi_ve_elle_okumalar_girmez(self):
        mc = [{**OYUN, "id": i, "ad": "MC", "ek": {"gpu": 1.0}} for i in (-4, -13)]
        self.assertEqual(self.celisen([olcum("m", "K50", 700, -4), olcum("n", "K50", 5, -13)], oyunlar=(OYUN, *mc)), [])
        elle = olcum("e", "K50", 7, durum="onayli", kanal=None, kanal_adi="X")
        with mock.patch.object(TK, "elle_okumalar", lambda *a, **k: [elle]):
            self.assertNotIn("e", [v for v, _ in self.celisen(UYUMLU)])

    def test_duzeltme_adayi_iki_farkli_video_ayni_yonde(self):
        """Oranı sınır dışı (k'ya giremeyen) iki video: aday. Tek videonun iki testi ya da ters yönlü iki video: değil."""
        tek = [olcum("a", "K50", 500), olcum("a", "K80", 700)]
        self.assertEqual(C.denetle(self.veri(tek))["aday"], [])
        ters = [olcum("a", "K50", 500), olcum("b", "K80", 6)]
        self.assertEqual(C.denetle(self.veri(ters))["aday"], [])
        aday = C.denetle(self.veri([olcum("a", "K50", 500), olcum("b", "K80", 700), olcum("c", "K60", 63)]))["aday"]
        self.assertEqual([(x["oyun_id"], x["ad"], [(t["video"], t["fps"]) for t in x["testler"]]) for x in aday],
                         [(1, "Deneme", [("a", 500.0), ("b", 700.0)])])
        self.assertTrue(all(t["tahmin"] < t["fps"] / C.ADAY_ORAN for t in aday[0]["testler"]))

    def test_butun_testleri_celisen_oyunda_iki_video_ayni_yondeyse_isaretlenmez(self):
        """Rocket League, 27.12.2026: iki video da tahminin iki katı; ikisi de çıkınca oyun ölçümsüz kalıyordu (780M 82 -> 34,
        gerçek 90). Birbirini destekleyen testler hesapta kalır, oyun raporda düzeltme adayı olur."""
        a, b, uyumlu = olcum("a", "K50", 500), olcum("b", "K80", 700), olcum("c", "K60", 63)
        d = C.denetle(self.veri([a, b]))
        self.assertEqual((d["celisen"], [(x["oyun_id"], len(x["testler"])) for x in d["aday"]]), ([], [(1, 2)]))
        dusuk = [olcum("a", "K50", 7), olcum("b", "K80", 8)]
        self.assertEqual(self.celisen(dusuk), [])
        # istisna dar: uyumlu testi olan oyun, tek video ve ters yönlü iki video eskisi gibi işaretlenir
        self.assertEqual(self.celisen([a, b, uyumlu]), [("a", 500.0), ("b", 700.0)])
        self.assertEqual(self.celisen([a, olcum("a", "K80", 700)]), [("a", 500.0), ("a", 700.0)])
        self.assertEqual(self.celisen([a, olcum("b", "K80", 6)]), [("a", 500.0), ("b", 6.0)])
        # iki video yukarı, üçüncüsü aşağı: yalnız desteklenmeyen işaretlenir
        self.assertEqual(self.celisen([a, b, olcum("c", "K60", 5)]), [("c", 5.0)])

    def test_tavani_asan_test_tavansiz_tahminle_karsilastirilir(self):
        """Rainbow Six Siege, 27.12.2026: işlemci tavanının (206) düşük olduğunu kanıtlayan tek video, o tavana göre
        "çelişiyor" sayılıp atılıyordu. Tahmini tavan sınırlıyorsa daha yüksek test ekran kartı tahminiyle karşılaştırılır."""
        def bak(kart, fps, ayar="yuksek"):
            d = C.denetle(self.veri(UYUMLU + [olcum("x", kart, fps, cpu="YAVAS", ayar=ayar)]))
            return [round(x["tahmin"]) for x in d["celisen"] if x["video"] == "x"]
        self.assertEqual(bak("K50", 85), [])                  # tavan 40 (2,1 kat), ekran kartı 53 (1,6 kat)
        self.assertEqual(bak("K50", 150), [53])               # ekran kartı tahminini de 1,8 kattan fazla aşıyor
        self.assertEqual(bak("K50", 20), [40])                # tahminden düşük test: bugünkü gibi, tavanlı tahminle
        self.assertEqual(bak("K80", 45, "dusuk"), [])         # tavanla ekran kartı tahmini arasında: tavan düşük, test değil
        hizli = C.denetle(self.veri(UYUMLU + [olcum("x", "K50", 106)]))["celisen"]     # tavana takılmayan tahmin değişmez
        self.assertEqual([round(x["tahmin"]) for x in hizli], [53])

    def test_dogrulanmis_test_aday_sayilir(self):
        liste = [olcum("a", "K50", 500, celiski="dogrulandi"), olcum("b", "K80", 700, durum="onayli")]
        d = C.denetle(self.veri(liste))
        self.assertEqual((d["celisen"], len(d["aday"])), ([], 1))

    def test_videolar_kumelenir(self):
        """Hız için birkaç video birlikte çıkarılır; aynı oyunun iki videosu aynı kümede olamaz (biri ötekinin dayanağı)"""
        liste = [olcum(f"v{i}", "K50", 50, oyun_id=i % 7) for i in range(100)] + [olcum("v0", "K50", 50, oyun_id=50)]
        kumeler = C.video_kumeleri(liste)
        self.assertEqual(sorted(v for k in kumeler for v in k), sorted({x["video"] for x in liste}))
        oyunlari = {}
        for x in liste:
            oyunlari.setdefault(x["video"], set()).add(x["oyun_id"])
        for k in kumeler:
            self.assertLessEqual(len(k), C.KUME)
            self.assertEqual(len(set().union(*[oyunlari[v] for v in k])), sum(len(oyunlari[v]) for v in k))


class Dosya(unittest.TestCase):
    """celiskiler.json: günlük iş yazar; olcumler.json'a yalnız YouTube işi işler (iki iş aynı dosyayı değiştirmesin)"""
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.klasor = d.name
        self.yol = os.path.join(d.name, TK.CELISKILER)
        self.k = olcum("x", "K50", 7)

    def yaz(self, *kayitlar):
        C.yaz([{"video": k["video"], "bas": k["bas"], "oyun_id": k["oyun_id"], "ad": "D", "gpu": k["gpu"], "cpu": "C",
                "ayar": k["ayar"], "fps": k["fps"], "tahmin": 50} for k in kayitlar], self.yol)

    def test_yaz_ve_isaretle(self):
        self.yaz(self.k)
        k, b = dict(self.k), olcum("y", "K50", 7)
        self.assertEqual(TK.celiski_isaretle([k, b], self.yol), [k])
        self.assertEqual((k["durum"], k["celiski"], k["not"], b["durum"]), ("kontrol", "bekliyor", "tahminle çelişiyor", "otomatik"))
        self.assertEqual(TK.celiski_isaretle([k, b], self.yol), [])              # ikinci kez işaretlenmez

    def test_dogrulanan_ve_yeniden_okunan_kayit_isaretlenmez(self):
        self.yaz(self.k)
        for ek in ({"celiski": "dogrulandi"}, {"fps": 50.0}, {"durum": "onayli"}):
            self.assertEqual(TK.celiski_isaretle([{**self.k, **ek}], self.yol), [], ek)

    def test_dosya_yok_ya_da_bozuk(self):
        self.assertEqual(TK.celiski_isaretle([dict(self.k)], self.yol), [])
        for icerik in ("{", "[]", '{"kayitlar": 3}', '{"kayitlar": [1, {}]}'):
            with open(self.yol, "w", encoding="utf-8") as f:
                f.write(icerik)
            self.assertEqual(TK.celiski_isaretle([dict(self.k)], self.yol), [], icerik)

    def test_butun_okuyucular_isareti_gorur(self):
        """Kalibrasyon, kanıt listesi ve geri test: işaretli test YouTube işi çalışmadan da o gün tahmine katılmaz"""
        import kanit
        self.yaz(self.k)
        olc, ayar = os.path.join(self.klasor, "olcumler.json"), os.path.join(self.klasor, "ayar.json")
        with open(olc, "w", encoding="utf-8") as f:
            json.dump([self.k, *UYUMLU], f)
        with open(ayar, "w", encoding="utf-8") as f:
            json.dump({"kalibrasyona_kat": True}, f)
        videolar = [k["video"] for k in UYUMLU]
        self.assertEqual([g["video"] for g in TK.youtube_gruplari(olc, ayar)], videolar)
        self.assertEqual(sorted({x["v"] for x in kanit.kanitlar(kanit.olcumleri_oku(olc))[1]}), videolar)
        with mock.patch.object(G, "OLCUMLER", olc):
            self.assertEqual([k["video"] for k in G.kalibrasyon_kaynagi(G.Veri(None, [OYUN], PARCALAR, {}).olcumler, kanallar={})], videolar)

    def test_gunluk(self):
        """Dosya her gün baştan yazılır; henüz olcumler.json'a işlenmemiş işaret ertesi gün de aynı çıkar"""
        olc = os.path.join(self.klasor, "olcumler.json")
        with open(olc, "w", encoding="utf-8") as f:
            json.dump([self.k, *UYUMLU], f)
        with mock.patch.object(TK, "elle_okumalar", lambda *a, **k: []), mock.patch.object(G, "OLCUMLER", olc):
            icerik = []
            for _ in range(2):
                d = C.gunluk(self.yol, oyunlar=[OYUN], parcalar=PARCALAR)
                self.assertEqual([x["video"] for x in d["celisen"]], ["x"])
                with open(self.yol, encoding="utf-8") as f:
                    icerik.append(f.read())
        self.assertEqual(icerik[0], icerik[1])

    def test_rapor_satirlari(self):
        self.assertEqual(C.rapor_satirlari({"celisen": [], "aday": []}), ["- Çelişki denetimi: tahminle çelişen yeni test yok"])
        x = {"video": "x", "bas": 30, "oyun_id": 1, "ad": "Deneme", "gpu": "K50", "cpu": "C", "ayar": "ultra", "fps": 7.0, "tahmin": 53}
        satirlar = C.rapor_satirlari({"celisen": [x], "aday": [{"oyun_id": 1, "ad": "Deneme", "testler": [x, {**x, "video": "y"}]}]})
        self.assertIn("Deneme, K50, Ultra: test 7, tahmin 53", satirlar[0])
        self.assertIn("1 test", satirlar[0])
        self.assertTrue(satirlar[1].startswith("- Düzeltme adayı: Deneme"), satirlar[1])


if __name__ == "__main__":
    unittest.main()
