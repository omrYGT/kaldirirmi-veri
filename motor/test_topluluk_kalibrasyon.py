"""
motor/topluluk_kalibrasyon.py:
- Supabase'e ulaşılamazsa son bilinen kullanıcı gruplarıyla (data/kalibrasyon_ozeti_son.json) hesaplanır; YouTube
  ölçümleri yine yansır. Son bilinen grup yoksa ve yayındaki bir katsayı kullanıcı bildirimine dayanıyorsa
  topluluk_katsayilari.json'un üzerine yazılmaz (sadece YouTube ile hesaplamak o katsayıları silerdi).
- İşlemci sınırlı gruplar (ÖLÇÜLEN FPS tavanın %90'ından yakın) k'ya girmez, "cpu_sinirli" olarak
  saklanır. Katsayısız ekran kartı tahmini tavana yakın ama ölçüm uzaksa grup k'ya girer (Blood of Dawnwalker).
- 14.12.2026: tavanı AŞAN ölçüm oyunun işlemci tavanı katsayısını (kc) belirler; kart tahmini ölçümün altındaysa
  k'ya da girer (Overwatch 2). %90 kuralı kc ile düzeltilmiş tavana göre uygulanır. Her YouTube ölçümünün kararı
  ("k", "kc", "cpu", "coz", "kanal", "diger") data/kalibrasyon_kararlari.json'a yazılır.
Kullanım:  python motor/test_topluluk_kalibrasyon.py
"""
import ast
import json
import math
import os
import re
import shutil
import statistics
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import topluluk_kalibrasyon as TK  # noqa: E402
sys.path.insert(0, os.path.join(TK.KOK, "site"))
import fps_motoru as F  # noqa: E402

YAYIN = os.path.join(TK.KOK, "yayin")
DAWNWALKER = 3751260
OVERWATCH2 = 2357570


def _yayin_oku(ad):
    with open(os.path.join(YAYIN, ad), encoding="utf-8") as f:
        return json.load(f)


def _youtube(oyun_id, gpu, cpu, ayar, fps, video, bas):
    """youtube_gruplari satırı: sabit örnek ölçüm (gerçek ölçümler her gün değişir)"""
    return {"oyun_id": oyun_id, "gpu": gpu, "gpu_watt": None, "cpu": cpu, "ram": 32, "ayar": ayar, "harita": "",
            "fps": fps, "cihaz_sayisi": TK.YT_AGIRLIK, "kaynak": "youtube", "video": video, "bas": bas}


def _sabit_youtube(*gruplar):
    return mock.patch.object(TK, "youtube_gruplari", lambda *a, **k: [dict(g) for g in gruplar])


class SupabaseYoksa(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory()
        self.addCleanup(self.gecici.cleanup)
        d = self.gecici.name
        self.cikti = os.path.join(d, "topluluk_katsayilari.json")
        self.cpu_cikti = os.path.join(d, "cpu_sinirli.json")
        self.son = os.path.join(d, "kalibrasyon_ozeti_son.json")
        self.kararlar = os.path.join(d, "kalibrasyon_kararlari.json")
        self.kilit = os.path.join(d, "kilit_sinirli.json")   # gerçek data/kilit_sinirli.json'a yazılmasın
        self.karma = os.path.join(d, "karma_katsayilari.json")

    def calistir(self, getir):
        return TK.calistir(getir, YAYIN, cikti=self.cikti, cpu_cikti=self.cpu_cikti, son_ozet=self.son,
                           bugun="2026-12-06", kararlar_cikti=self.kararlar, kilit_cikti=self.kilit,
                           karma_cikti=self.karma)

    def oku(self, yol):
        with open(yol, encoding="utf-8") as f:
            return json.load(f)

    def test_son_bilinen_yok_ve_kullanici_katsayisi_varsa_dosya_korunur(self):
        with open(self.cikti, "w", encoding="utf-8") as f:
            json.dump({"730": {"k": 1.1, "cihaz": 4, "grup": 1, "kullanici": 4, "youtube": 0}}, f)
        once = open(self.cikti, "rb").read()
        sonuc = self.calistir(lambda: None)
        self.assertIsNone(sonuc["oyun"])
        self.assertIn("korundu", sonuc["durum"])
        self.assertEqual(open(self.cikti, "rb").read(), once)

    def test_kullanici_katsayisi_yoksa_youtube_ile_hesaplanir(self):
        with open(self.cikti, "w", encoding="utf-8") as f:
            json.dump({"730": {"k": 0.9, "cihaz": 3, "grup": 1, "kullanici": 0, "youtube": 1}}, f)
        sonuc = self.calistir(lambda: None)
        self.assertIsNotNone(sonuc["oyun"])
        self.assertIn("ulaşılamadı", sonuc["durum"])
        self.assertEqual(sonuc["grup"], 0)
        self.assertEqual(sonuc["youtube"], len(TK.youtube_gruplari()))

    def test_son_bilinen_gruplar_kullanilir(self):
        grup = {"oyun_id": DAWNWALKER, "gpu": "RTX 4060", "gpu_watt": None, "cpu": "Intel Core i5-12600KF",
                "ram": 16, "ayar": "yuksek", "harita": "", "fps": 40, "cihaz_sayisi": 6, "cihaz_kimligi": "x"}
        self.enterContext(_sabit_youtube(*(
            _youtube(DAWNWALKER, "RTX 4060", "Intel Core i5-12600KF", ayar, fps, "VosMPuwcqqU", bas)
            for ayar, fps, bas in (("orta", 58.0, 542), ("dusuk", 60.0, 1581)))))
        ilk = self.calistir(lambda: [grup])
        self.assertEqual(ilk["durum"], "tamam")
        son = self.oku(self.son)
        self.assertEqual(son["degisti"], "2026-12-06")
        self.assertNotIn("cihaz_kimligi", son["gruplar"][0])     # sadece toplu alanlar saklanır
        k_ilk = self.oku(self.cikti)
        ikinci = self.calistir(lambda: None)
        self.assertIn("2026-12-06 tarihli son bilinen", ikinci["durum"])
        self.assertEqual(ikinci["grup"], 1)
        self.assertEqual(self.oku(self.cikti), k_ilk)            # kullanıcı katsayısı silinmedi
        self.assertEqual(self.oku(self.cikti)[str(DAWNWALKER)]["kullanici"], 6)

    def test_gruplar_degismediyse_son_bilinen_dosyasi_degismez(self):
        self.calistir(lambda: [])
        once = open(self.son, "rb").read()
        TK.calistir(lambda: [], YAYIN, cikti=self.cikti, cpu_cikti=self.cpu_cikti, son_ozet=self.son,
                    bugun="2026-12-09", kararlar_cikti=self.kararlar, kilit_cikti=self.kilit, karma_cikti=self.karma)
        self.assertEqual(open(self.son, "rb").read(), once)

    def test_ulasilirsa_hesaplanir(self):
        sonuc = self.calistir(lambda: [])   # bildirim yok ama Supabase cevap verdi
        self.assertEqual(sonuc["durum"], "tamam")
        self.assertEqual(sonuc["grup"], 0)
        self.assertEqual(sonuc["kullanici_grup"], {"gelen": 0, "giren": 0, "uzak": 0})
        self.assertEqual(self.oku(self.son)["gruplar"], [])


def _kart(hedef_fps, rg=50.0):
    """Önerilen ekran kartı rg puanlı oyunda Yüksek ayarda tam hedef_fps verecek kart puanı"""
    return rg * (hedef_fps / TK.K_ONER) ** (1 / TK.US)


class CpuSinirli(unittest.TestCase):
    """Ölçülen FPS işlemci tavanının %90'ına ulaşan (tavanı aşmayan) gruplar k'ya girmez, ayrıca saklanır.
    Tavanı aşan ölçüm motorun tavanının bu oyunda düşük olduğunu gösterir: kc'yi belirler."""
    OYUN = {"id": 1, "oner": {"gpu": 50.0, "cpu": 100.0}, "min": {}}   # 100 puanlı işlemcide tavan 100 FPS

    def hesapla(self, gpu_fps, olcum=80.0, kaynak=None, oyun=None, cihaz=None, **ek):
        parcalar = {"gpu": [{"ad": "G", "puan": _kart(gpu_fps)}], "cpu": [{"ad": "C", "puan": 100.0}]}
        n = cihaz if cihaz is not None else (TK.YT_AGIRLIK if kaynak == "youtube" else TK.EN_AZ_CIHAZ)
        grup = {"oyun_id": 1, "gpu": "G", "cpu": "C", "ram": 16, "ayar": "yuksek", "fps": olcum,
                "cihaz_sayisi": n, **({"kaynak": kaynak} if kaynak else {}), **ek}
        cpu = []
        sonuc = TK.katsayilari_hesapla([grup], [oyun or self.OYUN], parcalar, {}, None, cpu)
        return sonuc, cpu

    def test_yakinlik(self):
        p = TK.pc_olustur({"puan": _kart(95)}, {"puan": 100.0}, 16, None)
        self.assertAlmostEqual(TK.cpu_yakinligi(self.OYUN, p, "yuksek"), 0.95)
        self.assertAlmostEqual(TK.olcum_yakinligi(self.OYUN, p, "yuksek", 72), 0.72)
        yarim = {**self.OYUN, "ek": {"tum": 0.5}}                  # motor: (tavan x ek.tum) = 50
        self.assertAlmostEqual(TK.olcum_yakinligi(yarim, p, "yuksek", 45), 0.9)
        islemcisiz = {"id": 2, "oner": {"gpu": 50.0}, "min": {}}
        self.assertIsNone(TK.cpu_yakinligi(islemcisiz, p, "yuksek"))
        self.assertIsNone(TK.olcum_yakinligi(islemcisiz, p, "yuksek", 95))

    def test_uzak_grup_k_ya_girer(self):
        sonuc, cpu = self.hesapla(85)                     # ölçüm tavanın %80'i: ekran kartı belirliyor
        self.assertIn("1", sonuc)
        self.assertEqual(cpu, [])

    def test_tahmin_tavana_yakin_ama_olcum_uzaksa_k_ya_girer(self):
        """Blood of Dawnwalker: katsayısız tahmin tavanın %91'i, ölçüm %53'ü. Eski kural grubu atıyordu."""
        sonuc, cpu = self.hesapla(95, olcum=60)
        self.assertEqual(cpu, [])
        oran = TK.EN_AZ_CIHAZ / (TK.ON_AGIRLIK_YOK + TK.EN_AZ_CIHAZ)
        self.assertAlmostEqual(sonuc["1"]["k"], (60 / 95) ** oran, places=3)

    def test_tahmin_tavanin_ustunde_olcum_uzaksa_oran_tavansiz_tahminle(self):
        """Motorda k tavandan önce ekran kartı FPS'ine çarpılır: oran tavan uygulanmamış tahminle alınır."""
        sonuc, cpu = self.hesapla(150, olcum=60)
        self.assertEqual(cpu, [])
        oran = TK.EN_AZ_CIHAZ / (TK.ON_AGIRLIK_YOK + TK.EN_AZ_CIHAZ)
        self.assertAlmostEqual(sonuc["1"]["k"], (60 / 150) ** oran, places=3)

    def test_olcum_tavana_yakin_k_ya_girmez(self):
        """Kullanıcı grubu tavanın %90'ından yakınsa ya da tavanı aşıyorsa (kc'yi yalnız YouTube belirler) k'ya
        girmez; YouTube ölçümü tavanın %90'ı ile tavan arasındaysa da."""
        for olcum in (90, 95, 100):
            _, cpu = self.hesapla(85, olcum=olcum, kaynak="youtube")
            self.assertEqual(len(cpu), 1, olcum)
        for gpu_fps in (85, 150):
            for olcum in (90, 95, 100, 110):              # %90 sınırı dahil, tavanın kendisi ve üstü de
                sonuc, cpu = self.hesapla(gpu_fps, olcum=olcum)
                self.assertEqual(sonuc, {}, (gpu_fps, olcum))
                self.assertEqual(len(cpu), 1)
                self.assertEqual(cpu[0]["kaynak"], "kullanici")
                self.assertAlmostEqual(cpu[0]["yakinlik"], olcum / 100, places=3)
                self.assertNotIn("kc", cpu[0])
                self.assertEqual((cpu[0]["gpu"], cpu[0]["cpu"], cpu[0]["fps"], cpu[0]["cihaz"]),
                                 ("G", "C", float(olcum), TK.EN_AZ_CIHAZ))

    def test_tavani_asan_olcum_kart_tahmininin_ustundeyse_k_ve_kc(self):
        """YouTube: ölçülen 110 > tavan 100, kart tahmini 85: tavan yanlış (kc = 1.1) ve oran 110/85 k'ya girer."""
        sonuc, cpu = self.hesapla(85, olcum=110, kaynak="youtube")
        self.assertEqual(cpu, [])
        oran = TK.YT_AGIRLIK / (TK.ON_AGIRLIK_YOK + TK.YT_AGIRLIK)
        self.assertAlmostEqual(sonuc["1"]["k"], (110 / 85) ** oran, places=3)
        self.assertEqual(sonuc["1"]["kc"], 1.1)
        self.assertEqual(sonuc["1"]["youtube"], 1)

    def test_tavani_asan_olcum_kart_tahmininin_altindaysa_yalniz_kc(self):
        """YouTube: ölçülen 110 > tavan 100, kart tahmini 150: ölçümü (düzeltilmiş) işlemci tavanı belirlemiş
        olabilir, k'ya girmez; ama tavanı en az 110'a çıkarır. Oyun yine de kalibre sayılır (kc)."""
        sonuc, cpu = self.hesapla(150, olcum=110, kaynak="youtube")
        self.assertEqual(sonuc["1"], {"k": 1.0, "kc": 1.1, "kcAyar": 1.1, "cihaz": TK.YT_AGIRLIK, "grup": 0,
                                      "kullanici": 0, "youtube": 1})
        self.assertEqual(len(cpu), 1)
        self.assertEqual((cpu[0]["kc"], cpu[0]["fps"], cpu[0]["kaynak"]), (1.1, 110.0, "youtube"))
        self.assertAlmostEqual(cpu[0]["yakinlik"], 1.1, places=3)

    def test_kullanici_grubu_tavani_degistiremez(self):
        """Anonim kullanıcı grubu (5 cihaz) tavanı aşsa da kc çıkmaz: işlemci sınırlı sayılır (Sybil koruması)."""
        for gpu_fps in (85, 150):
            sonuc, cpu = self.hesapla(gpu_fps, olcum=300 if gpu_fps == 150 else 110)
            self.assertEqual(sonuc, {}, gpu_fps)
            self.assertEqual(len(cpu), 1)
            self.assertNotIn("kc", cpu[0])

    def test_tavani_asan_ama_orani_uc_olcum_kullanilmaz(self):
        """Kart tahmini 20, ölçülen 110 (5,5 kat): okuma ya da eşleştirme hatası olabilir; kc de k da çıkmaz."""
        sonuc, cpu = self.hesapla(20, olcum=110, kaynak="youtube")
        self.assertEqual((sonuc, cpu), ({}, []))

    def test_kc_ust_siniri(self):
        sonuc, _ = self.hesapla(800, olcum=700, kaynak="youtube")      # 7 kat: kc 5'te kesilir
        self.assertEqual(sonuc["1"]["kc"], TK.KC_SINIR[1])

    @staticmethod
    def coklu_girdi(olcumler):
        """olcumler: [(kart tahmini, ölçülen FPS)] (YouTube, her biri ayrı video). -> (gruplar, parçalar)"""
        parcalar = {"gpu": [{"ad": f"G{i}", "puan": _kart(g)} for i, (g, _) in enumerate(olcumler)],
                    "cpu": [{"ad": "C", "puan": 100.0}]}
        gruplar = [{"oyun_id": 1, "gpu": f"G{i}", "cpu": "C", "ram": 16, "ayar": "yuksek", "fps": f,
                    "cihaz_sayisi": TK.YT_AGIRLIK, "kaynak": "youtube", "video": f"v{i}", "bas": 10}
                   for i, (_, f) in enumerate(olcumler)]
        return gruplar, parcalar

    def coklu(self, olcumler):
        """olcumler: [(kart tahmini, ölçülen FPS)] (YouTube, her biri ayrı video). -> (sonuç, cpu, kararlar)"""
        gruplar, parcalar = self.coklu_girdi(olcumler)
        cpu, kararlar = [], {}
        sonuc = TK.katsayilari_hesapla(gruplar, [self.OYUN], parcalar, {}, None, cpu, kararlar=kararlar)
        return sonuc, cpu, kararlar

    def ayarli(self, olcumler):
        """olcumler: [(ayar, ölçülen FPS)]; kart tahmini ölçümle aynı, tavan 100. -> (sonuç, cpu, kararlar)"""
        gruplar, parcalar = self.coklu_girdi([(fps / TK.AYAR[ayar], fps) for ayar, fps in olcumler])
        gruplar = [{**g, "ayar": ayar} for g, (ayar, _) in zip(gruplar, olcumler)]
        cpu, kararlar = [], {}
        return TK.katsayilari_hesapla(gruplar, [self.OYUN], parcalar, {}, None, cpu, kararlar=kararlar), cpu, kararlar

    def test_kcAyar_tavanin_ayar_carpaniyla_ogrenilir(self):
        """kc = en büyük (ölçülen / tavan); kcAyar = en büyük (ölçülen / (tavan x ayarın çarpanı)), en az 1"""
        for olcumler, kc, kc_ayar in (([("yuksek", 130)], 1.3, 1.3), ([("dusuk", 130)], 1.3, 1.182), ([("orta", 130)], 1.3, 1.238),
                                      ([("ultra", 130)], 1.3, 1.368), ([("dusuk", 130), ("ultra", 120)], 1.3, 1.263),
                                      ([("dusuk", 104)], 1.04, 1.0)):
            kayit = self.ayarli(olcumler)[0]["1"]
            self.assertEqual((kayit["kc"], kayit["kcAyar"]), (kc, kc_ayar), olcumler)

    def test_kcAyar_ust_siniri_ve_tavani_asmayan_oyunda_yok(self):
        self.assertEqual(self.hesapla(800, olcum=700, kaynak="youtube")[0]["1"]["kcAyar"], TK.KC_SINIR[1])
        # Ultra 98: ham tavanın (100) altında, Ultra tavanının (95) üstünde: seçim kc ile aynı, ikisi de yok
        sonuc, cpu, _ = self.ayarli([("ultra", 98), ("yuksek", 60)])
        self.assertNotIn("kc", sonuc["1"])
        self.assertNotIn("kcAyar", sonuc["1"])
        self.assertEqual(len(cpu), 1)

    def test_ayar_carpani_k_kc_ve_kararlari_degistirmez(self):
        olcumler = [("dusuk", 130), ("dusuk", 112), ("ultra", 91), ("ultra", 88), ("orta", 104), ("yuksek", 95), ("yuksek", 70)]
        def sade(sonuc, cpu, kararlar):
            return {a: {x: y for x, y in v.items() if x != "kcAyar"} for a, v in sonuc.items()}, cpu, kararlar
        yeni = sade(*self.ayarli(olcumler))
        with mock.patch.dict(TK.TAVAN_AYAR, {a: 1.0 for a in TK.AYAR}):
            self.assertEqual(yeni, sade(*self.ayarli(olcumler)))

    def test_yuzde_90_kurali_duzeltilmis_tavana_gore(self):
        """Tavanı 105'e çıkaran ölçüm varken 92 FPS (düzeltilmiş tavanın %88'i) k'ya girer; yokken işlemci sınırlı."""
        _, cpu, kararlar = self.coklu([(95, 92)])
        self.assertEqual((len(cpu), kararlar), (1, {"v0@10": "cpu"}))
        sonuc, cpu, kararlar = self.coklu([(150, 105), (95, 92), (120, 95)])
        self.assertEqual(kararlar, {"v0@10": "kc", "v1@10": "k", "v2@10": "cpu"})   # 95 >= 0,9 x 105
        self.assertEqual(sonuc["1"]["kc"], 1.05)
        self.assertEqual(sonuc["1"]["youtube"], 2)                    # k'ya giren + tavanı düzelten
        self.assertEqual(sonuc["1"]["grup"], 1)
        self.assertEqual([c.get("kc") for c in cpu], [1.05, 1.05])

    def test_duzeltilmis_tavandan_uzak_olcum_tavani_assa_da_k_ya_girer(self):
        """İnceleme bulgusu (14.12.2026): gerçek k 0,75, motorun tavanı 3 kat düşük. 300 FPS tavanı 3 katına çıkarır;
        150 ve 120 ham tavanı aşsa da düzeltilmiş tavanın %50 ve %40'ı: kart sınırlı, k'ya girer. Yalnızca tavanı
        aşanların oranı 1'in üstündeyse k'ya girmesi k'yı yukarı kaydırırdı."""
        sonuc, cpu, kararlar = self.coklu([(400, 300), (200, 150), (160, 120)])
        self.assertEqual(kararlar, {"v0@10": "kc", "v1@10": "k", "v2@10": "k"})
        self.assertEqual(sonuc["1"]["kc"], 3.0)
        self.assertAlmostEqual(sonuc["1"]["k"], 0.75 ** (6 / 9), places=3)
        self.assertEqual((sonuc["1"]["youtube"], sonuc["1"]["grup"]), (3, 2))
        self.assertEqual(len(cpu), 1)
        # Tavanı belirleyen ölçüm kart tahmininden yüksekse oran alt sınır olarak k'ya girer (Overwatch 2 Düşük)
        _, _, kararlar = self.coklu([(200, 300), (200, 150)])
        self.assertEqual(kararlar, {"v0@10": "k", "v1@10": "k"})

    def test_eski_kural_tavana_yakin_ya_da_asan_olcumu_almaz(self):
        """tavan_duzeltmesi=False: 14.12.2026 öncesi kural (kc'yi okumayan sürümler için): kc yok; tavanın %90'ına
        ulaşan ya da onu aşan ölçüm k'ya girmez."""
        gruplar, parcalar = self.coklu_girdi([(85, 60), (150, 110), (85, 110)])
        eski = TK.katsayilari_hesapla(gruplar, [self.OYUN], parcalar, {}, tavan_duzeltmesi=False)
        self.assertNotIn("kc", eski["1"])
        self.assertEqual((eski["1"]["youtube"], eski["1"]["grup"]), (1, 1))
        self.assertAlmostEqual(eski["1"]["k"], (60 / 85) ** 0.5, places=3)
        gruplar, parcalar = self.coklu_girdi([(150, 110), (85, 110)])
        self.assertEqual(TK.katsayilari_hesapla(gruplar, [self.OYUN], parcalar, {}, tavan_duzeltmesi=False), {})

    def test_eski_kayitlari_ekle(self):
        """kc'li oyuna "eski" = aynı grupların kc'siz kuralla sonucu; hiç ölçüm girmiyorsa None. kc'siz oyuna eklenmez."""
        for olcumler, eski_var in (([(85, 60), (150, 110), (85, 110)], True), ([(150, 110), (85, 110)], False)):
            gruplar, parcalar = self.coklu_girdi(olcumler)
            sonuc = TK.katsayilari_hesapla(gruplar, [self.OYUN], parcalar, {})
            self.assertIn("kc", sonuc["1"])
            TK.eski_kayitlari_ekle(sonuc, gruplar, [self.OYUN], parcalar, {})
            beklenen = TK.katsayilari_hesapla(gruplar, [self.OYUN], parcalar, {}, tavan_duzeltmesi=False).get("1")
            self.assertEqual(sonuc["1"]["eski"], beklenen)
            self.assertEqual(sonuc["1"]["eski"] is not None, eski_var)
        gruplar, parcalar = self.coklu_girdi([(85, 60)])
        sonuc = TK.katsayilari_hesapla(gruplar, [self.OYUN], parcalar, {})
        self.assertNotIn("eski", TK.eski_kayitlari_ekle(sonuc, gruplar, [self.OYUN], parcalar, {})["1"])

    def test_okuyucular_kc_li_oyunda_eski_anlami_verir(self):
        kayitlar = {"1": {"k": 1.3, "kc": 2.0, "cihaz": 6, "grup": 1, "kullanici": 0, "youtube": 2, "eski": None},
                    "2": {"k": 1.1, "kc": 1.5, "kcAyar": 1.4, "cihaz": 9, "grup": 3, "kullanici": 0, "youtube": 3,
                          "haritalar": {"m": {"c": 1.2, "cihaz": 5}},
                          "eski": {"k": 1.05, "cihaz": 3, "grup": 1, "kullanici": 0, "youtube": 1,
                                   "haritalar": {"m": {"c": 1.1, "cihaz": 5}}}},
                    "3": {"k": 0.9, "cihaz": 3, "grup": 1, "kullanici": 0, "youtube": 1}}
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, "k.json")
            with open(yol, "w", encoding="utf-8") as f:
                json.dump(kayitlar, f)
            self.assertEqual(TK.katsayilar(yol), {"2": 1.05, "3": 0.9})
            self.assertEqual(TK.guven_bilgisi(yol), {"2": {"kullanici": 0, "youtube": 1},
                                                     "3": {"kullanici": 0, "youtube": 1}})
            self.assertEqual(TK.harita_katsayilari(yol), {"2": {"m": 1.1}})
            self.assertEqual(TK.tavanli_kalibrasyonlar(yol), {
                "1": {"k": 1.3, "kc": 2.0, "kullanici": 0, "youtube": 2, "haritalar": {}},
                "2": {"k": 1.1, "kc": 1.5, "kcAyar": 1.4, "kullanici": 0, "youtube": 3, "haritalar": {"m": 1.2}}})

    def test_kararlar(self):
        _, _, kararlar = self.coklu([(85, 60), (150, 110), (85, 110), (20, 110), (95, 92)])
        self.assertEqual(kararlar, {"v0@10": "k", "v1@10": "kc", "v2@10": "k", "v3@10": "diger", "v4@10": "k"})

    def test_ram_yetmiyorsa_k_ya_girmez(self):
        oyun = {**self.OYUN, "min": {"ram": 32}}
        sonuc, cpu = self.hesapla(85, oyun=oyun)          # 16 GB < en az 32 GB: FPS'i bellek belirliyor
        self.assertEqual((sonuc, cpu), ({}, []))

    def test_youtube_olcumu_video_ile_saklanir(self):
        _, cpu = self.hesapla(120, olcum=95, kaynak="youtube", video="abc", bas=42)
        self.assertEqual((cpu[0]["kaynak"], cpu[0]["video"], cpu[0]["bas"]), ("youtube", "abc", 42))

    def test_dawnwalker_iki_olcum_de_k_ya_girer(self):
        """06.12.2026 vakası, gerçek oyun ve parça verisiyle: RTX 4060 + i5-12600KF, 1080p Düşük 60 / Orta 58 FPS."""
        oyunlar, parcalar = _yayin_oku("oyunlar.json"), _yayin_oku("parcalar.json")
        if not any(o["id"] == DAWNWALKER for o in oyunlar):
            self.skipTest("oyun listede yok")
        gruplar = [{"oyun_id": DAWNWALKER, "gpu": "RTX 4060", "cpu": "Intel Core i5-12600KF", "ram": 32,
                    "ayar": ayar, "fps": fps, "cihaz_sayisi": TK.YT_AGIRLIK, "kaynak": "youtube"}
                   for ayar, fps in (("dusuk", 60.0), ("orta", 58.0))]
        cpu = []
        sonuc = TK.katsayilari_hesapla(gruplar, oyunlar, parcalar, {}, None, cpu)
        self.assertEqual(cpu, [])
        self.assertEqual(sonuc[str(DAWNWALKER)]["youtube"], 2)
        self.assertLess(sonuc[str(DAWNWALKER)]["k"], 0.8)

    def test_overwatch2_tavani_asan_olcumler_k_ve_kc(self):
        """14.12.2026 vakası, gerçek oyun ve parça verisiyle: RTX 3050 8GB + Ryzen 7 5700G, 1080p Ultra 151 /
        Düşük 377 FPS. Motorun işlemci tavanı ~145; iki ölçüm de tavanı aşıyor. Eski kural ikisini de atıyordu
        (oyun k'siz kalıyor, uygulama "Tahmini · sistem gereksinimlerinden" diyordu)."""
        oyunlar, parcalar = _yayin_oku("oyunlar.json"), _yayin_oku("parcalar.json")
        if not any(o["id"] == OVERWATCH2 for o in oyunlar):
            self.skipTest("oyun listede yok")
        gruplar = [{"oyun_id": OVERWATCH2, "gpu": "RTX 3050 8GB", "cpu": "AMD Ryzen 7 5700G", "ram": 16,
                    "ayar": ayar, "fps": fps, "cihaz_sayisi": TK.YT_AGIRLIK, "kaynak": "youtube",
                    "video": "HHvKIoDgYwA", "bas": bas}
                   for ayar, fps, bas in (("ultra", 151.0, 40), ("dusuk", 377.0, 657))]
        cpu, kararlar = [], {}
        sonuc = TK.katsayilari_hesapla(gruplar, oyunlar, parcalar, {}, None, cpu, kararlar=kararlar)
        kayit = sonuc[str(OVERWATCH2)]
        self.assertEqual((kayit["youtube"], kayit["grup"]), (2, 2))
        self.assertEqual(cpu, [])
        self.assertEqual(kararlar, {"HHvKIoDgYwA@40": "k", "HHvKIoDgYwA@657": "k"})
        self.assertGreater(kayit["k"], 1.1)
        self.assertGreater(kayit["kc"], 2.5)                        # 377 / ~145
        self.assertAlmostEqual(kayit["kcAyar"], kayit["kc"] / 1.1, places=2)      # 377 Düşük'te ölçüldü
        # kc'yi okumayan sürümler için kc'siz kural: iki ölçüm de tavanı aşıyor, hiçbiri k'ya girmez (eskisi gibi)
        self.assertEqual(TK.katsayilari_hesapla(gruplar, oyunlar, parcalar, {}, tavan_duzeltmesi=False), {})

    def test_calistir_dosyaya_yazar(self):
        with tempfile.TemporaryDirectory() as d:
            cikti, cpu_cikti = os.path.join(d, "k.json"), os.path.join(d, "cpu.json")
            kararlar = os.path.join(d, "kararlar.json")
            sonuc = TK.calistir(lambda: [], YAYIN, cikti=cikti, cpu_cikti=cpu_cikti,
                                son_ozet=os.path.join(d, "son.json"), kararlar_cikti=kararlar,
                                kilit_cikti=os.path.join(d, "kilit.json"), karma_cikti=os.path.join(d, "karma.json"))
            self.assertIn("cpu_sinirli", sonuc)
            self.assertEqual(len(json.load(open(cpu_cikti, encoding="utf-8"))), sonuc["cpu_sinirli"])
            k = json.load(open(cikti, encoding="utf-8"))
            self.assertEqual(sonuc["tavan"], sum("kc" in v for v in k.values()))
            tavanli = TK.tavanli_kalibrasyonlar(cikti)
            self.assertEqual(set(tavanli), {a for a, v in k.items() if "kc" in v})
            self.assertTrue(all("eski" in v for v in k.values() if "kc" in v))
            self.assertEqual({a for a, v in k.items() if "kcAyar" in v}, set(tavanli))
            for a, v in tavanli.items():
                self.assertEqual(v["kcAyar"], k[a]["kcAyar"])
                self.assertTrue(1 <= v["kcAyar"] <= TK.KC_SINIR[1], (a, v))
            # kc'yi okumayan sürümlerin k'sı: kc'li oyunda "eski" (yoksa oyun hiç yok), diğerlerinde kaydın kendisi
            beklenen = {a: (v["eski"]["k"] if "kc" in v else v["k"]) for a, v in k.items()
                        if "kc" not in v or v["eski"]}
            self.assertEqual(TK.katsayilar(cikti), beklenen)
            self.assertEqual(set(TK.guven_bilgisi(cikti)), set(beklenen))
            karar = TK.kararlari_oku(kararlar)
            self.assertTrue(karar)
            self.assertLessEqual(set(karar.values()), {"k", "kc", "cpu", "coz", "kanal", "mod", "diger"})
            # k'ya ya da kc'ye katılan her ölçümün oyununun katsayısı var
            olcumler = json.load(open(TK.YT_OLCUMLER, encoding="utf-8"))
            for o in olcumler:
                if karar.get(f"{o.get('video')}@{o.get('bas') or 0}") in ("k", "kc"):
                    self.assertIn(str(o["oyun_id"]), k, o)

    def test_cpu_turu_olcumler_youtube_gruplarina_girmez(self):
        with tempfile.TemporaryDirectory() as d:
            ayar = os.path.join(d, "ayar.json")
            olcum = os.path.join(d, "olcumler.json")
            with open(ayar, "w", encoding="utf-8") as f:
                json.dump({"kalibrasyona_kat": True}, f)
            with open(olcum, "w", encoding="utf-8") as f:
                json.dump([
                    {"tur": "cpu", "grup": "v1:30", "video": "v1", "bas": 30, "oyun_id": 100, "kanal": TK.REFERANS_KANAL,
                     "gpu": "RTX 4090", "cpu": "AMD Ryzen 5 5600", "cozunurluk": 1080, "ayar": "dusuk",
                     "olcekleme": "kapali", "fg": False, "rt": False, "fps": 180.0, "durum": "otomatik"},
                    {"video": "v2", "bas": 40, "oyun_id": 100, "kanal": TK.REFERANS_KANAL,
                     "gpu": "RTX 4060", "cpu": "AMD Ryzen 7 9800X3D",
                     "cozunurluk": 1080, "ayar": "ultra", "olcekleme": "kapali", "fg": False, "rt": False,
                     "fps": 90.0, "durum": "otomatik"},
                ], f)
            kararlar = {}
            gruplar = TK.youtube_gruplari(olcum, ayar, kararlar)
            self.assertEqual(len(gruplar), 1)
            self.assertEqual(gruplar[0]["video"], "v2")
            self.assertEqual(kararlar, {"v1@30": "diger"})

    def test_youtube_gruplari_elenenlerin_kararini_yazar(self):
        temel = {"oyun_id": 100, "kanal": TK.REFERANS_KANAL, "gpu": "RTX 4060", "cpu": "AMD Ryzen 7 9800X3D",
                 "cozunurluk": 1080, "ayar": "ultra", "olcekleme": "kapali", "fg": False, "rt": False, "fps": 90.0,
                 "durum": "otomatik"}
        with tempfile.TemporaryDirectory() as d:
            ayar, olcum = os.path.join(d, "ayar.json"), os.path.join(d, "olcumler.json")
            with open(ayar, "w", encoding="utf-8") as f:
                json.dump({"kalibrasyona_kat": True}, f)
            with open(olcum, "w", encoding="utf-8") as f:
                json.dump([{**temel, "video": "a", "bas": 1},
                           {**temel, "video": "b", "bas": 2, "cozunurluk": 1440},
                           {**temel, "video": "c", "bas": 3, "kanal": "UCbilinmeyen"},
                           {**temel, "video": "d", "bas": 4, "olcekleme": "kalite"}], f)
            kararlar = {}
            gruplar = TK.youtube_gruplari(olcum, ayar, kararlar)
        self.assertEqual([g["video"] for g in gruplar], ["a"])
        self.assertEqual(kararlar, {"b@2": "coz", "c@3": "kanal", "d@4": "diger"})


class SurumFarki(unittest.TestCase):
    """2026-12-22: sürüm satırının (Minecraft + Shader) yayındaki "ek"i ana oyunun k / kc'sini de içerir. Kendi ölçümü
    olunca "ek" elle yazılan farka döner; k da ona göre hesaplanmazsa ilk günle ikinci günün katsayısı farklı çıkar."""

    def test_elle_yazilan_fark_kullanilir(self):
        oyunlar = [{"id": -4, "ek": {"gpu": 0.4, "tum": 5.0}}, {"id": -13, "ek": {"gpu": 0.176, "tum": 3.912}},
                   {"id": 5, "ek": {"gpu": 0.9}}]
        elle = [{"appid": -4}, {"appid": -13, "temel": -4, "ek": {"gpu": 0.35}}, {"appid": 5, "ek": {"gpu": 0.7}}]
        sonuc = TK.surum_farklari(oyunlar, elle)
        self.assertEqual([o.get("ek") for o in sonuc], [None, {"gpu": 0.35}, {"gpu": 0.9}])
        self.assertEqual(oyunlar[1]["ek"], {"gpu": 0.176, "tum": 3.912}, "yayındaki liste değişmez")

    def test_hafif_oyunun_eki_hesaba_girmez(self):
        """Kendiliğinden yazılan "ek" (HAFIF_EK) ayıklanır; elle yazılmış aynı değer ve Minecraft'ın farkı kalır"""
        ek = dict(TK.HAFIF_EK)
        oyunlar = [{"id": 1, "ek": ek}, {"id": 2, "ek": ek}, {"id": 3, "ek": ek}, {"id": -13, "ek": ek}, {"id": 4, "ek": {"gpu": 1.7}}]
        elle = [{"appid": 2, "ek": ek}, {"appid": -4}, {"appid": -13, "temel": -4, "ek": ek}]
        sonuc = TK.surum_farklari(oyunlar, elle, {3: ek})
        self.assertEqual([o.get("ek") for o in sonuc], [None, ek, ek, ek, {"gpu": 1.7}])
        self.assertEqual(oyunlar[0]["ek"], ek, "yayındaki liste değişmez")

    def test_yazili_inceleme_eki_hesaba_girmez(self):
        ek = {"gpu": 0.49, "yazili": True}
        oyunlar = [{"id": 1, "ek": ek}, {"id": 3, "ek": ek}, {"id": 4, "ek": {"gpu": 0.49}}, {"id": 5}]
        sonuc = TK.surum_farklari(oyunlar, [{"appid": -4}], {3: {"gpu": 2.5}})
        self.assertEqual([o.get("ek") for o in sonuc], [None, {"gpu": 2.5}, {"gpu": 0.49}, None])
        self.assertEqual(oyunlar[0]["ek"], ek, "yayındaki liste değişmez")

    def test_surumun_kendi_katsayisi_ana_oyunun_ustune(self):
        """Fark, ana oyunun k / kc'sinin üstüne kurulur; sürümün kendi ölçümü yalnız kalan sapmayı düzeltir."""
        self.assertEqual(TK.temel_eki({"gpu": 0.35}, 2.0, 4.0), {"gpu": 0.175, "tum": 4.0})
        self.assertEqual(TK.temel_eki({"tum": 1.4}, 1.0, 1.0), {"tum": 1.4})
        self.assertIsNone(TK.temel_eki(None, 1.0, 1.0))
        parcalar = {"gpu": [{"ad": "G", "puan": 50, "vram": 8}], "cpu": [{"ad": "C", "puan": 400}]}
        oyun = {"min": {"gpu": 50, "ram": 8}}
        oyunlar = [{"id": 1, **oyun}, {"id": 2, **oyun, "ek": {"gpu": 0.5}}]

        def grup(oid, fps):
            return {"oyun_id": oid, "gpu": "G", "cpu": "C", "ram": 16, "ayar": "yuksek", "fps": fps,
                    "cihaz_sayisi": TK.YT_AGIRLIK, "kaynak": "youtube", "video": f"v{oid}{fps}", "bas": 0}
        ana = [grup(1, 62 + i) for i in range(6)]
        yeni = TK.surumleri_kur(ana + [grup(2, 40)], oyunlar, parcalar, {}, {2: 1})
        k1 = TK.katsayilari_hesapla(ana, oyunlar, parcalar, {})["1"]["k"]
        self.assertGreater(k1, 1.5)
        self.assertEqual([o.get("ek") for o in yeni], [None, {"gpu": round(0.5 * k1, 3)}])
        self.assertEqual(oyunlar[1]["ek"], {"gpu": 0.5}, "verilen liste değişmez")
        k2 = TK.katsayilari_hesapla([grup(2, 31 * 0.5 * k1)], yeni, parcalar, {})["2"]["k"]
        self.assertAlmostEqual(k2, 1.0, places=2, msg="ölçüm ana oyun + farkla aynıysa sürümün k'si 1")

    def test_ikinci_gun_ayni_katsayi(self):
        """calistir, yayındaki "ek" ana oyunun katsayısını içerse de içermese de aynı sonucu yazar"""
        oyunlar = _yayin_oku("oyunlar.json")
        self.enterContext(_sabit_youtube(
            _youtube(-4, "RTX 3070", "AMD Ryzen 7 5800X3D", "yuksek", 746.0, "xMXdS3s3hO8", 52),
            _youtube(-13, "GTX 1060 6GB", "AMD Ryzen 9 5900X", "yuksek", 114.0, "6JdLONjyeC4", 1665),
            _youtube(-13, "GTX 1080", "AMD Ryzen 9 5900X", "yuksek", 145.0, "ynXgLszi8rY", 742)))
        k13 = []
        for ek in ({"gpu": 0.176, "tum": 3.912}, {"gpu": 0.35}):
            with tempfile.TemporaryDirectory() as d:
                yeni = [{**o, "ek": ek} if o["id"] == -13 else o for o in oyunlar]
                for ad, veri in (("oyunlar.json", yeni), ("parcalar.json", _yayin_oku("parcalar.json"))):
                    with open(os.path.join(d, ad), "w", encoding="utf-8") as f:
                        json.dump(veri, f)
                yol = {a: os.path.join(d, a) for a in ("k", "cpu", "son", "kilit", "karar", "karma")}
                TK.calistir(lambda: [], d, cikti=yol["k"], cpu_cikti=yol["cpu"], son_ozet=yol["son"],
                            kilit_cikti=yol["kilit"], kararlar_cikti=yol["karar"], karma_cikti=yol["karma"])
                with open(yol["k"], encoding="utf-8") as f:
                    k13.append(json.load(f).get("-13"))
        self.assertTrue(k13[0], "shader sayfasının kendi ölçümleri var")
        self.assertEqual(k13[0], k13[1])


class KanalDogrulama(unittest.TestCase):
    """Referans dışı kanal, zWORMz ile çapraz kontrol edilene kadar ("kontrol") k'ya girmez."""
    REF = TK.REFERANS_KANAL

    def olcum(self, kanal, oyun, gpu, fps, ayar="yuksek", coz=1080, video=None, **ek):
        return {"video": video or f"{kanal}-{oyun}-{gpu}-{ayar}-{coz}", "bas": 10, "kanal": kanal, "oyun_id": oyun,
                "gpu": gpu, "cpu": "AMD Ryzen 7 9800X3D", "cozunurluk": coz, "ayar": ayar, "olcekleme": "kapali",
                "fg": False, "rt": False, "fps": fps, "durum": "otomatik", **ek}

    def veri(self, carpan, n=3, coz=1080):
        """Referansta n oyun; "UCdiger" aynı oyun + kart + ayarda referans x carpan, ayrıca çakışmasız 1 ölçüm."""
        ref = [self.olcum(self.REF, 100 + i, "RTX 4060", 100.0) for i in range(n)]
        diger = [self.olcum("UCdiger", 100 + i, "RTX 4060", 100.0 * carpan, coz=coz) for i in range(n)]
        return ref + diger + [self.olcum("UCdiger", 500, "RTX 3060", 70.0)]

    def gruplar(self, olcumler, kanallar=None):
        with tempfile.TemporaryDirectory() as d:
            o, a = os.path.join(d, "olcumler.json"), os.path.join(d, "ayar.json")
            json.dump(olcumler, open(o, "w", encoding="utf-8"))
            json.dump({"kalibrasyona_kat": True, **({"kanallar": kanallar} if kanallar else {})},
                      open(a, "w", encoding="utf-8"))
            return TK.youtube_gruplari(o, a)

    def test_referans_her_zaman_dogrulandi_yeni_kanal_kontrol(self):
        d = TK.kanal_dogrulamasi([self.olcum("UCyeni", 1, "RTX 4060", 60.0)], adlar={"UCyeni": "Yeni"})
        self.assertEqual(d[self.REF], {"durum": "dogrulandi", "referans": True})
        self.assertEqual(d["UCyeni"], {"ad": "Yeni", "durum": "kontrol", "cakisma": 0, "oyun": 0, "medyan_fark": None})
        self.assertEqual(self.gruplar([self.olcum("UCyeni", 1, "RTX 4060", 60.0)]), [])

    def test_yuzde_15_altinda_dogrulanir_ve_k_ya_girer(self):
        d = TK.kanal_dogrulamasi(self.veri(1.10))
        self.assertEqual(d["UCdiger"]["durum"], "dogrulandi")
        self.assertEqual(d["UCdiger"]["cakisma"], 3)
        self.assertAlmostEqual(d["UCdiger"]["medyan_fark"], 0.10)
        kanal_sayisi = {}
        for g in self.gruplar(self.veri(1.10)):
            kanal_sayisi[g["video"].split("-")[0]] = kanal_sayisi.get(g["video"].split("-")[0], 0) + 1
        self.assertEqual(kanal_sayisi, {self.REF: 3, "UCdiger": 4})   # çakışmasız ölçüm de artık girer

    def test_yuzde_15_ve_ustu_ya_da_az_cakisma_kontrol_kalir(self):
        self.assertEqual(TK.kanal_dogrulamasi(self.veri(1.16))["UCdiger"]["durum"], "kontrol")
        self.assertEqual(TK.kanal_dogrulamasi(self.veri(0.80))["UCdiger"]["durum"], "kontrol")
        self.assertEqual(TK.kanal_dogrulamasi(self.veri(1.02, n=2))["UCdiger"]["durum"], "kontrol")
        self.assertEqual([g for g in self.gruplar(self.veri(1.3)) if g["video"].startswith("UCdiger")], [])

    def cok_oyunlu(self, farklar):
        """farklar: {oyun: [göreli fark, ...]}; her fark ayrı kartta bir çakışma"""
        v = []
        for oyun, liste in farklar.items():
            for i, f in enumerate(liste):
                v += [self.olcum(self.REF, oyun, f"kart{i}", 100.0),
                      self.olcum("UCdiger", oyun, f"kart{i}", 100.0 * (1 + f))]
        return v

    def test_oyun_basina_agirlik(self):
        """8 çakışmanın 5'i tek oyundan (hepsi %40 sapmış): çakışma medyanı %40, ama oyun başına bir oy -> %5"""
        d = TK.kanal_dogrulamasi(self.cok_oyunlu({1: [0.4] * 5, 2: [0.05, 0.05], 3: [0.02]}))["UCdiger"]
        self.assertEqual((d["durum"], d["cakisma"], d["oyun"], d["medyan_fark"]), ("dogrulandi", 8, 3, 0.05))
        # Tersi: bir oyunun çok sayıdaki iyi çakışması, diğer oyunlardaki sapmayı örtemez
        d = TK.kanal_dogrulamasi(self.cok_oyunlu({1: [0.01] * 5, 2: [0.3], 3: [0.3]}))["UCdiger"]
        self.assertEqual((d["durum"], d["medyan_fark"]), ("kontrol", 0.3))

    def test_tek_oyunla_onaylanmaz(self):
        d = TK.kanal_dogrulamasi(self.cok_oyunlu({1: [0.01] * 6}))["UCdiger"]
        self.assertEqual((d["durum"], d["cakisma"], d["oyun"]), ("kontrol", 6, 1))

    def test_onayli_kanal_gunden_gune_gidip_gelmez(self):
        """Onaylı kanal %15'i aşınca hemen düşmez: iki ayrı günün hesabında üst üste aşarsa düşer."""
        onayli = {"UCdiger": {"durum": "dogrulandi"}}

        def gun(carpan, kanallar, g):
            return {"UCdiger": TK.kanal_dogrulamasi(self.veri(carpan), kanallar, gun=g)["UCdiger"]}
        k1 = gun(1.16, onayli, "2026-12-26")
        self.assertEqual((k1["UCdiger"]["durum"], k1["UCdiger"]["asim"]), ("dogrulandi", "2026-12-26"))
        self.assertEqual(gun(1.16, k1, "2026-12-26"), k1, "aynı gün ikinci hesap ikinci kez sayılmaz")
        self.assertEqual(gun(1.16, k1, None), k1, "gün verilmeyen hesap (kalibrasyon, geri test) gün saymaz")
        k2 = gun(1.16, k1, "2026-12-27")
        self.assertEqual(k2["UCdiger"]["durum"], "kontrol")
        self.assertNotIn("asim", k2["UCdiger"])
        # Araya sınırın altında bir gün girerse sayaç sıfırlanır
        ara = gun(1.10, k1, "2026-12-27")
        self.assertEqual((ara["UCdiger"]["durum"], "asim" in ara["UCdiger"]), ("dogrulandi", False))
        self.assertEqual(gun(1.16, ara, "2026-12-28")["UCdiger"]["durum"], "dogrulandi")
        # Düşen kanal %15-20 arasında geri gelmez, %15'in altında gelir
        self.assertEqual(gun(1.16, k2, "2026-12-28")["UCdiger"]["durum"], "kontrol")
        self.assertEqual(gun(1.14, k2, "2026-12-28")["UCdiger"]["durum"], "dogrulandi")

    def test_onayli_kanal_belirgin_asimda_hemen_duser(self):
        for g in ("2026-12-26", None):
            d = TK.kanal_dogrulamasi(self.veri(1.21), {"UCdiger": {"durum": "dogrulandi"}}, gun=g)["UCdiger"]
            self.assertEqual((d["durum"], "asim" in d), ("kontrol", False), g)

    def test_onayli_kanal_ilk_asim_gununde_k_ya_girmeye_devam_eder(self):
        kanallar = {"UCdiger": {"durum": "dogrulandi", "asim": "2026-12-26"}}
        self.assertEqual(len([g for g in self.gruplar(self.veri(1.16), kanallar) if g["video"].startswith("UCdiger")]), 4)

    def test_kaydet_iki_gun(self):
        with tempfile.TemporaryDirectory() as d:
            o, a = os.path.join(d, "olcumler.json"), os.path.join(d, "ayar.json")
            json.dump(self.veri(1.16), open(o, "w", encoding="utf-8"))
            json.dump({"kanallar": {"UCdiger": {"durum": "dogrulandi"}}}, open(a, "w", encoding="utf-8"))
            durumlar = [TK.kanal_durumlarini_kaydet(o, a, bugun=g)["UCdiger"]["durum"]
                        for g in ("2026-12-26", "2026-12-26", "2026-12-27")]
            self.assertEqual(durumlar, ["dogrulandi", "dogrulandi", "kontrol"])

    def test_farkli_cozunurluk_ya_da_onaysiz_olcum_cakisma_sayilmaz(self):
        self.assertEqual(TK.kanal_dogrulamasi(self.veri(1.0, coz=1440))["UCdiger"]["cakisma"], 0)
        v = self.veri(1.0)
        for k in v:
            if k["kanal"] == "UCdiger":
                k["durum"] = "kontrol"
        self.assertEqual(TK.kanal_dogrulamasi(v)["UCdiger"]["cakisma"], 0)

    def test_elle_sabitleme(self):
        d = TK.kanal_dogrulamasi(self.veri(1.5), {"UCdiger": {"ad": "Diğer", "elle": "dogrulandi"}})
        self.assertEqual(d["UCdiger"]["durum"], "dogrulandi")
        self.assertEqual(d["UCdiger"]["ad"], "Diğer")
        d = TK.kanal_dogrulamasi(self.veri(1.0), {"UCdiger": {"elle": "kontrol"}})
        self.assertEqual(d["UCdiger"]["durum"], "kontrol")

    def test_kaydet_degismediyse_dokunmaz(self):
        with tempfile.TemporaryDirectory() as d:
            o, a = os.path.join(d, "olcumler.json"), os.path.join(d, "ayar.json")
            json.dump(self.veri(1.05), open(o, "w", encoding="utf-8"))
            json.dump({"kalibrasyona_kat": True, "_aciklama": "x"}, open(a, "w", encoding="utf-8"))
            k = TK.kanal_durumlarini_kaydet(o, a, adlar={self.REF: "zWORMz Gaming"})
            ayar = json.load(open(a, encoding="utf-8"))
            self.assertEqual(ayar["_aciklama"], "x")
            self.assertEqual(ayar["kanallar"], k)
            self.assertEqual(k["UCdiger"]["durum"], "dogrulandi")
            once = os.path.getmtime(a)
            os.utime(a, (once - 100, once - 100))
            TK.kanal_durumlarini_kaydet(o, a, adlar={self.REF: "zWORMz Gaming"})
            self.assertEqual(os.path.getmtime(a), once - 100)


class KanalDegisimi(unittest.TestCase):
    """Günlük raporu: kanalın onayı değişince kaç ölçümün kalibrasyona girdiği / çıktığı"""

    def degisim(self, eski, yeni, kat=True):
        olcumler = [{"kanal": k, "video": f"{k}{i}", "bas": 10} for k in ("UCa", "UCb") for i in range(4)]
        with tempfile.TemporaryDirectory() as d:
            o, a = os.path.join(d, "olcumler.json"), os.path.join(d, "ayar.json")
            json.dump(olcumler, open(o, "w", encoding="utf-8"))
            json.dump({"kalibrasyona_kat": kat, "kanallar": {"UCa": {"ad": "A Kanalı"}}}, open(a, "w", encoding="utf-8"))
            return TK.kanal_degisimleri(eski, yeni, o, a)

    def test_dusen_ve_onaylanan_kanal(self):
        onayli = {"UCa0@10": "k", "UCa1@10": "cpu", "UCa2@10": "kc", "UCa3@10": "coz"}
        kontrol = dict.fromkeys(onayli, "kanal")
        sabit = {f"UCb{i}@10": "k" for i in range(4)}
        self.assertEqual(self.degisim({**onayli, **sabit}, {**kontrol, **sabit}),
                         [{"kanal": "UCa", "ad": "A Kanalı", "durum": "kontrol", "sayi": 3}])
        self.assertEqual(self.degisim({**kontrol, **sabit}, {**onayli, **sabit}),
                         [{"kanal": "UCa", "ad": "A Kanalı", "durum": "dogrulandi", "sayi": 3}])

    def test_degismeyen_yeni_ya_da_kapali(self):
        onayli = {f"UCa{i}@10": "k" for i in range(4)}
        self.assertEqual(self.degisim(onayli, onayli), [])
        self.assertEqual(self.degisim(onayli, {**onayli, "UCa0@10": "diger"}), [], "tek ölçümün kararı kanal durumu değil")
        self.assertEqual(self.degisim({}, onayli), [], "önceki karar yoksa karşılaştırılamaz")
        self.assertEqual(self.degisim(dict.fromkeys(onayli, "kanal"), dict.fromkeys(onayli, "diger"), kat=False), [])


class LaptopToplulukDogrulamasi(unittest.TestCase):
    """Laptop kanalı: zWORMz'la çakışmaz; topluluk ortancasıyla (oyun + kart + ayar, 1080p, en az 2 cihaz)."""
    BB, KART = "UCAB89lnjc4d84tWcJ3T01gw", "RTX 3050 Laptop 4GB"

    def olcum(self, oyun, fps, ayar="yuksek", coz=1080):
        return {"video": f"v{oyun}{ayar}{coz}", "bas": 10, "kanal": self.BB, "oyun_id": oyun, "gpu": self.KART,
                "cpu": None, "cozunurluk": coz, "ayar": ayar, "olcekleme": "kapali", "fg": False, "rt": False,
                "fps": fps, "durum": "otomatik", "tgp": 75}

    def topluluk(self, carpan, cihaz=2):
        return [{"oyun_id": 100 + i, "gpu": self.KART, "ayar": "yuksek", "fps": 60.0 * carpan, "cihaz_sayisi": cihaz}
                for i in range(3)]

    def olcumler(self):
        return [self.olcum(100 + i, 60.0) for i in range(3)]

    def test_siki_eslesme(self):
        self.assertEqual(len(TK.topluluk_farklari(self.olcumler(), self.BB, self.topluluk(1.1))), 3)
        self.assertEqual(TK.topluluk_farklari(self.olcumler(), self.BB, self.topluluk(1.0, cihaz=1)), [],
                         "tek cihazlık grup sayılmaz")
        farkli_ayar = [dict(r, ayar="dusuk") for r in self.topluluk(1.0)]
        self.assertEqual(TK.topluluk_farklari(self.olcumler(), self.BB, farkli_ayar), [], "ayar seviyesi aynı olmalı")
        self.assertEqual(TK.topluluk_farklari([self.olcum(100, 60.0, coz=1440)], self.BB, self.topluluk(1.0)), [])
        baska_kart = [dict(r, gpu="RTX 3050 Laptop 6GB") for r in self.topluluk(1.0)]
        self.assertEqual(TK.topluluk_farklari(self.olcumler(), self.BB, baska_kart), [])

    def kaydet(self, topluluk, olcumler=None):
        with tempfile.TemporaryDirectory() as d:
            o, a = os.path.join(d, "olcumler.json"), os.path.join(d, "ayar.json")
            json.dump(olcumler or self.olcumler(), open(o, "w", encoding="utf-8"))
            json.dump({"kalibrasyona_kat": True, "kanallar": {
                TK.REFERANS_KANAL: {"ad": "zWORMz Gaming", "durum": "dogrulandi", "referans": True},
                self.BB: {"ad": "Benchmark Blitzz", "durum": "kontrol", "laptop": True}}}, open(a, "w", encoding="utf-8"))
            sonuc = TK.laptop_dogrulamasi_kaydet(topluluk, o, a)
            metin = open(a, encoding="utf-8").read()
            return sonuc, json.loads(metin), metin

    def test_3_cakisma_yuzde_15_altinda_dogrulanir_ve_k_ya_girer(self):
        sonuc, ayar, metin = self.kaydet(self.topluluk(1.1))
        k = ayar["kanallar"][self.BB]
        self.assertEqual((k["durum"], k["laptop"], k["topluluk"]), ("dogrulandi", True,
                                                                      {"cakisma": 3, "oyun": 3, "medyan_fark": 0.091}))
        self.assertEqual(list(sonuc), [self.BB])
        self.assertNotIn("66.0", metin, "topluluğun FPS değerleri depoya yazılmaz")
        # doğrulanan laptop kanalı youtube_gruplari'nda (k) yer alır; durum ölçümlerden yeniden hesaplanınca korunur
        self.assertEqual(TK.kanal_dogrulamasi(self.olcumler(), ayar["kanallar"])[self.BB]["durum"], "dogrulandi")

    def test_az_cakisma_ya_da_buyuk_fark_kontrol(self):
        self.assertEqual(self.kaydet(self.topluluk(1.2))[1]["kanallar"][self.BB]["durum"], "kontrol")
        self.assertEqual(self.kaydet(self.topluluk(1.0)[:2])[1]["kanallar"][self.BB]["topluluk"]["cakisma"], 2)
        self.assertEqual(self.kaydet(self.topluluk(1.0)[:2])[1]["kanallar"][self.BB]["durum"], "kontrol")

    def test_yalniz_laptop_kanallarinin_durumu_yazilir(self):
        """Günlük masaüstü kanalının durumunu yeniden hesaplamaz: gün sayımı YouTube çalıştırmasının işi"""
        with tempfile.TemporaryDirectory() as d:
            o, a = os.path.join(d, "olcumler.json"), os.path.join(d, "ayar.json")
            json.dump(self.olcumler(), open(o, "w", encoding="utf-8"))
            masaustu = {"ad": "Masaüstü", "durum": "dogrulandi", "asim": "2026-12-26", "cakisma": 8, "oyun": 3,
                        "medyan_fark": 0.16}
            json.dump({"kanallar": {"UCmasa": masaustu, self.BB: {"durum": "kontrol", "laptop": True}}},
                      open(a, "w", encoding="utf-8"))
            TK.laptop_dogrulamasi_kaydet(self.topluluk(1.1), o, a, bugun="2026-12-27")
            k = json.load(open(a, encoding="utf-8"))["kanallar"]
            self.assertEqual(k["UCmasa"], masaustu)
            self.assertEqual(k[self.BB]["durum"], "dogrulandi")

    def test_supabase_yoksa_dokunulmaz(self):
        sonuc, ayar, _ = self.kaydet(None)
        self.assertIsNone(sonuc)
        self.assertNotIn("topluluk", ayar["kanallar"][self.BB])

    def test_kart_basina_tgp_araligiyla_cagrilir(self):
        cagrilar = []

        def cagir(govde):
            cagrilar.append(govde)
            return [{"gpu": "RTX 3050 Laptop 4GB", "oyun_id": 1}, {"gpu": "RTX 5050 Laptop", "oyun_id": 2},
                    {"gpu": "RTX 4060 Laptop", "oyun_id": 3}]
        r = TK.laptop_toplulugu(cagir)
        self.assertEqual(cagrilar, [{"p_en_az": 2, "p_watt_min": 60, "p_watt_max": 90},
                                    {"p_en_az": 2, "p_watt_min": 70, "p_watt_max": 100}])
        self.assertEqual(r, [{"gpu": "RTX 3050 Laptop 4GB", "oyun_id": 1}, {"gpu": "RTX 5050 Laptop", "oyun_id": 2}],
                         "her çağrıdan yalnız aralığı verilen kart")
        self.assertIsNone(TK.laptop_toplulugu(lambda g: None))

    def test_sql_tgp_filtresi(self):
        sql = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sunucu",
                                "guncelleme_v5_laptop_dogrulama.sql"), encoding="utf-8").read()
        self.assertIn("p_watt_min smallint default null", sql)
        self.assertIn("p_watt_max smallint default null", sql)
        self.assertIn("x.gpu_watt is null or", sql, "watt'ı boş (Bilmiyorum) bildirimler dahil")
        self.assertIn("laptop_dogrulama_ozeti(integer, smallint, smallint) to anon", sql)
        self.assertIn("drop function if exists public.laptop_dogrulama_ozeti(integer);", sql)

    def test_laptop_olmayan_kanal_topluluk_yoluyla_dogrulanmaz(self):
        d = TK.kanal_dogrulamasi(self.olcumler(), {self.BB: {"topluluk": {"cakisma": 5, "medyan_fark": 0.01}}})
        self.assertEqual(d[self.BB]["durum"], "kontrol")


class KilitSinirli(unittest.TestCase):
    """Oyunun FPS kilidinin %95'ine ulaşan ölçüm k'ya girmez, "kilit_sinirli" olarak ayrıca saklanır."""
    OYUN = {"id": 1, "oner": {"gpu": 50.0, "cpu": 50.0}, "min": {}, "fpsKilidi": 60}   # işlemci tavanı 200 FPS

    def hesapla(self, olcum, gpu_fps=150, oyun=None, kaynak="youtube", **ek):
        parcalar = {"gpu": [{"ad": "G", "puan": _kart(gpu_fps)}], "cpu": [{"ad": "C", "puan": 100.0}]}
        grup = {"oyun_id": 1, "gpu": "G", "cpu": "C", "ram": 16, "ayar": "yuksek", "fps": olcum,
                "cihaz_sayisi": TK.YT_AGIRLIK, "kaynak": kaynak, **ek}
        cpu, kilit = [], []
        sonuc = TK.katsayilari_hesapla([grup], [oyun or self.OYUN], parcalar, {}, None, cpu, kilit_sinirli=kilit)
        return sonuc, cpu, kilit

    def test_fps_kilidi_degeri(self):
        for deger, beklenen in ((60, 60), (30.0, 30), (0, None), (-5, None), (True, None), ("60", None), (None, None)):
            self.assertEqual(TK.fps_kilidi({"fpsKilidi": deger}), beklenen, deger)
        self.assertIsNone(TK.fps_kilidi({}))
        self.assertIsNone(TK.kilit_yakinligi({}, 60))
        self.assertAlmostEqual(TK.kilit_yakinligi(self.OYUN, 57), 0.95)

    def test_gta_legacy_188de_duran_okumalar_ogrenmeye_girmez(self):
        """Yayındaki kararlar: 188'in %95'ine (178,6) ulaşan Legacy okumaları k / ayar / fk öğrenimine girmedi"""
        with open(TK.YT_OLCUMLER, encoding="utf-8") as f:
            legacy = [k for k in json.load(f) if k.get("oyun_id") == 271590]
        kararlar = TK.kararlari_oku()
        dayanan = [f"{k['video']}@{k['bas']}" for k in legacy if k["fps"] >= TK.KILIT_YAKIN * 188]
        self.assertGreaterEqual(len(dayanan), 8)
        self.assertEqual({a: kararlar.get(a) for a in dayanan if kararlar.get(a) in TK.KALIBRASYONA_GIREN}, {})
        with open(TK.KILIT_SINIRLI, encoding="utf-8") as f:
            kilit = [k for k in json.load(f) if k["oyun_id"] == 271590]
        self.assertGreaterEqual(len(kilit), 8)
        self.assertEqual({k["kilit"] for k in kilit}, {188})

    def test_kilide_dayanan_olcum_k_ya_girmez(self):
        for olcum in (57, 59.5, 60, 61):                     # %95 sınırı dahil; kilidin biraz üstü de (okuma payı)
            sonuc, cpu, kilit = self.hesapla(olcum, video="v", bas=30)
            self.assertEqual((sonuc, cpu), ({}, []), olcum)
            self.assertEqual(len(kilit), 1)
            self.assertEqual((kilit[0]["kilit"], kilit[0]["fps"], kilit[0]["video"], kilit[0]["bas"], kilit[0]["kaynak"]),
                             (60, float(olcum), "v", 30, "youtube"))
            self.assertAlmostEqual(kilit[0]["yakinlik"], olcum / 60, places=3)

    def test_kilidin_altindaki_olcum_k_ya_girer(self):
        sonuc, cpu, kilit = self.hesapla(56.9)
        self.assertIn("1", sonuc)
        self.assertEqual((cpu, kilit), ([], []))

    def test_kilidi_olmayan_oyun_etkilenmez(self):
        oyun = {k: v for k, v in self.OYUN.items() if k != "fpsKilidi"}
        sonuc, _, kilit = self.hesapla(60, oyun=oyun)
        self.assertIn("1", sonuc)
        self.assertEqual(kilit, [])

    def test_kilit_islemci_kontrolunden_once(self):
        """İşlemci tavanına da yakın ölçüm (tavan 60 FPS) cpu_sinirli değil kilit_sinirli sayılır."""
        oyun = {**self.OYUN, "oner": {"gpu": 50.0, "cpu": 166.7}}
        _, cpu, kilit = self.hesapla(59, oyun=oyun)
        self.assertEqual((len(cpu), len(kilit)), (0, 1))

    def test_kullanici_grubu_da_saklanir(self):
        _, _, kilit = self.hesapla(60, kaynak="kullanici", cihaz_sayisi=TK.EN_AZ_CIHAZ)
        self.assertEqual(kilit[0]["kaynak"], "kullanici")

    def test_calistir_dosyaya_yazar(self):
        with tempfile.TemporaryDirectory() as d:
            yollar = {a: os.path.join(d, a + ".json") for a in ("k", "cpu", "kilit", "son")}
            sonuc = TK.calistir(lambda: [], YAYIN, cikti=yollar["k"], cpu_cikti=yollar["cpu"],
                                son_ozet=yollar["son"], kilit_cikti=yollar["kilit"],
                                kararlar_cikti=os.path.join(d, "kararlar.json"),
                                karma_cikti=os.path.join(d, "karma.json"))
            self.assertEqual(len(json.load(open(yollar["kilit"], encoding="utf-8"))), sonuc["kilit_sinirli"])


class SybilKorumasi(unittest.TestCase):
    OYUN = {"id": 1, "oner": {"gpu": 50.0, "cpu": 50.0}, "min": {}}   # 250 puanlı işlemcide tavan 500 FPS
    PARCA = {"gpu": [{"ad": "G", "puan": _kart(60)}], "cpu": [{"ad": "C", "puan": 250.0}]}

    def test_kullanici_grubu_5_cihazdan_azsa_reddedilir_youtube_3_ile_girer(self):
        az = [{"oyun_id": 1, "gpu": "G", "cpu": "C", "ram": 16, "ayar": "yuksek", "fps": 50, "cihaz_sayisi": 4}]
        self.assertEqual(TK.katsayilari_hesapla(az, [self.OYUN], self.PARCA, {}), {})
        tam = [{"oyun_id": 1, "gpu": "G", "cpu": "C", "ram": 16, "ayar": "yuksek", "fps": 50, "cihaz_sayisi": 5}]
        self.assertIn("1", TK.katsayilari_hesapla(tam, [self.OYUN], self.PARCA, {}))
        yt = [{"oyun_id": 1, "gpu": "G", "cpu": "C", "ram": 16, "ayar": "yuksek", "fps": 50,
               "cihaz_sayisi": TK.YT_AGIRLIK, "kaynak": "youtube"}]
        self.assertIn("1", TK.katsayilari_hesapla(yt, [self.OYUN], self.PARCA, {}))

    def test_grup_agirlik_tavani_ve_gunluk_sicrama_siniri(self):
        saldiri = [{"oyun_id": 1, "gpu": "G", "cpu": "C", "ram": 16, "ayar": "yuksek",
                    "fps": 170, "cihaz_sayisi": 500}]  # oran ~2.83x, 500 sahte cihaz
        # onceki={} -> ilk günde 1.0 ön bilgisinden en fazla MAKS_SICRAMA (1.35) katına çıkabilir
        ilk_gun = TK.katsayilari_hesapla(saldiri, [self.OYUN], self.PARCA, {}, onceki={})
        self.assertEqual(ilk_gun["1"]["k"], TK.MAKS_SICRAMA)
        self.assertEqual(ilk_gun["1"]["cihaz"], 500)
        # Mevcut k=0.90 iken sahte kullanıcı seli -> en fazla 0.90 * 1.35 = 1.215
        ikinci = TK.katsayilari_hesapla(saldiri, [self.OYUN], self.PARCA, {},
                                        onceki={"1": {"k": 0.9, "youtube": 0}})
        self.assertAlmostEqual(ikinci["1"]["k"], round(0.9 * TK.MAKS_SICRAMA, 3), places=3)

    def _grup(self, oran, cihaz=5, **ek):
        """Tahmini 60 FPS olan kartla, tahminin [oran] katını ölçen kullanıcı grubu"""
        return {"oyun_id": 1, "gpu": "G", "cpu": "C", "ram": 16, "ayar": "yuksek", "fps": 60 * oran, "cihaz_sayisi": cihaz, **ek}

    def _youtube(self, oran):
        return self._grup(oran, TK.YT_AGIRLIK, kaynak="youtube", video="abcDEF12345", bas=0)

    def _k(self, *gruplar, elle=None, **ek):
        return TK.katsayilari_hesapla(list(gruplar), [self.OYUN], self.PARCA, elle or {}, **ek)["1"]["k"]

    def test_tahminden_uzak_kullanici_grubu_girmez(self):
        for oran in (0.34, 3.05, 999 / 60, 1 / 60):
            sayim = {}
            self.assertEqual(TK.katsayilari_hesapla([self._grup(oran, 500)], [self.OYUN], self.PARCA, {}, sayim=sayim), {}, oran)
            self.assertEqual(sayim, {"gelen": 1, "giren": 0, "uzak": 1}, oran)
        for oran in (0.36, 2.95):
            sayim = {}
            self.assertIn("1", TK.katsayilari_hesapla([self._grup(oran)], [self.OYUN], self.PARCA, {}, sayim=sayim), oran)
            self.assertEqual(sayim, {"gelen": 1, "giren": 1, "uzak": 0}, oran)

    def test_uzak_grup_diger_gruplarin_sonucunu_degistirmez(self):
        durust = [self._grup(1.2), self._youtube(1.1)]
        self.assertEqual(self._k(*durust, self._grup(999 / 60, 500), self._grup(1 / 60, 500)), self._k(*durust))

    def test_sayim_yalniz_kullanici_gruplarini_sayar(self):
        sayim = {}
        TK.katsayilari_hesapla([self._grup(1.2), self._grup(1.1, 4), self._grup(9), self._youtube(1.1), {"oyun_id": "x"}],
                               [self.OYUN], self.PARCA, {}, sayim=sayim)
        self.assertEqual(sayim, {"gelen": 4, "giren": 1, "uzak": 1})   # 4 cihazlık ve bozuk grup: yalnız "gelen"

    def test_youtube_testi_olan_oyunda_kullanicilar_en_cok_yuzde_25_oynatir(self):
        sinir = TK.MAKS_KULLANICI_ETKISI
        self.assertEqual(sinir, 1.25)
        for elle in ({}, {"1": 0.8}):
            yalniz = self._k(self._youtube(1.1), elle=elle)
            for oran, kat in ((2.9, sinir), (0.36, 1 / sinir)):
                saldiri = [self._grup(oran, 500) for _ in range(6)]
                self.assertAlmostEqual(self._k(self._youtube(1.1), *saldiri, elle=elle), yalniz * kat, places=2)
                # Günlere yayılsa da: her gün bir öncekinin üstüne eklenmez
                onceki = {"1": {"k": yalniz, "youtube": 1}}
                for _ in range(10):
                    onceki = TK.katsayilari_hesapla([self._youtube(1.1), *saldiri], [self.OYUN], self.PARCA, elle, onceki=onceki)
                self.assertAlmostEqual(onceki["1"]["k"], yalniz * kat, places=2)
            # Sınırın içindeki kullanıcı grubu bugünkü gibi tam ağırlığıyla
            beklenen = TK._agirlikli(elle.get("1", 1.0), TK.ON_AGIRLIK_ELLE if elle else TK.ON_AGIRLIK_YOK,
                                     [(math.log(1.1), 3), (math.log(1.15), 5)])
            self.assertAlmostEqual(self._k(self._youtube(1.1), self._grup(1.15), elle=elle), beklenen, places=3)

    def test_youtube_testi_olmayan_oyunda_yuzde_25_siniri_yok(self):
        self.assertGreater(self._k(self._grup(2.5, 10)), 1.25)

    def test_kc_li_oyunun_eski_kaydi_da_sinirli(self):
        gruplar = [self._youtube(1.1), *[self._grup(2.9, 500) for _ in range(6)]]
        yalniz = TK.katsayilari_hesapla(gruplar[:1], [self.OYUN], self.PARCA, {}, tavan_duzeltmesi=False)["1"]["k"]
        eski = TK.katsayilari_hesapla(gruplar, [self.OYUN], self.PARCA, {}, tavan_duzeltmesi=False)["1"]["k"]
        self.assertAlmostEqual(eski, yalniz * TK.MAKS_KULLANICI_ETKISI, places=2)


class Karma(unittest.TestCase):
    """Karma model (motor/karma_model.py): eğitim satırları k'ya giren YouTube ölçümleriyle aynı süzgeçten geçer; kullanıcı
    grupları ve Minecraft ailesi girmez; sonuç her hesapta data/karma_katsayilari.json'a baştan yazılır."""
    OYUNLAR = [{"id": i, "oner": {"gpu": 50.0, "cpu": 100.0}, "min": {}} for i in (1, 2, 3)] + \
        [{"id": i, "oner": {"gpu": 50.0, "cpu": 100.0}, "min": {}} for i in (-4, -13)]
    PARCALAR = {"gpu": [{"ad": "GTX 1650", "puan": 40.0}, {"ad": "RTX 4060", "puan": 118.0},
                        {"ad": TK.ELLE_KART, "puan": 45.0, "laptop": True}],
                "cpu": [{"ad": "C", "puan": 400.0}]}            # tavan 400 FPS

    def yt(self, oyun, gpu, ayar, fps, video="v", bas=1):
        return {**_youtube(oyun, gpu, "C", ayar, fps, video, bas), "ram": 16}

    def kullanici(self, oyun, gpu, ayar, fps, cihaz=TK.EN_AZ_CIHAZ):
        return {"oyun_id": oyun, "gpu": gpu, "gpu_watt": None, "cpu": "C", "ram": 16, "ayar": ayar, "harita": "",
                "fps": fps, "cihaz_sayisi": cihaz}

    def hesapla(self, gruplar, elle=None):
        satirlar = []
        sonuc = TK.katsayilari_hesapla(gruplar, self.OYUNLAR, self.PARCALAR, elle or {}, karma_satirlari=satirlar)
        return satirlar, sonuc, TK.karma_hesapla(satirlar, sonuc, self.PARCALAR, elle or {}, {-13: -4})

    def tahmin(self, gpu, ayar):
        g = next(x for x in self.PARCALAR["gpu"] if x["ad"] == gpu)
        return TK.gpu_tahmini(self.OYUNLAR[0], TK.pc_olustur(g, self.PARCALAR["cpu"][0], 16, None), ayar)[0]

    def test_satir_yalniz_k_ya_giren_youtube_olcumunden(self):
        kararlar = {}
        gruplar = [self.yt(1, "GTX 1650", "yuksek", 60.0, "k"),
                   self.yt(1, "GTX 1650", "yuksek", 375.0, "cpu"),       # işlemci tavanına yakın
                   self.yt(1, "GTX 1650", "yuksek", 2.0, "diger"),       # uç oran
                   self.kullanici(1, "GTX 1650", "orta", 70.0)]
        satirlar = []
        TK.katsayilari_hesapla(gruplar, self.OYUNLAR, self.PARCALAR, {}, kararlar=kararlar, karma_satirlari=satirlar)
        self.assertEqual({a: k for a, k in kararlar.items()}, {"k@1": "k", "cpu@1": "cpu", "diger@1": "diger"})
        self.assertEqual([(s["oyun"], s["kart"], s["ayar"], s["agirlik"]) for s in satirlar],
                         [(1, "GTX 1650", "yuksek", 1.0)])
        self.assertAlmostEqual(satirlar[0]["y"], math.log(60.0 / self.tahmin("GTX 1650", "yuksek")))

    def test_elle_olculmus_k_ayarsiz_ve_iki_agirlikta(self):
        s = TK.karma_egitimi([], {"1": 1.3, "-4": 5.0, "-13": 2.0}, {-13: -4})
        self.assertEqual(s, [{"oyun": 1, "kart": "RTX 3050 Laptop 4GB", "ayar": None, "y": math.log(1.3), "agirlik": 2.0}])

    def test_minecraft_ailesi_girmez(self):
        gruplar = [self.yt(i, "RTX 4060", "yuksek", 100.0, f"v{i}") for i in (1, -4, -13)]
        satirlar, sonuc, karma = self.hesapla(gruplar)
        self.assertEqual(set(sonuc), {"1", "-4", "-13"})                  # bugünkü k yine hesaplanır
        self.assertEqual(set(karma["oyun"]), {"1"})
        self.assertEqual({s["oyun"] for s in TK.karma_egitimi(satirlar, {}, {-13: -4})}, {1})

    def test_kullanici_grubu_carpanlari_etkilemez_ve_oyunu_karma_almaz(self):
        gruplar = [self.yt(o, g, a, f, f"{o}{g}{a}") for o in (1, 2) for g, f in (("GTX 1650", 60.0), ("RTX 4060", 120.0))
                   for a in ("dusuk", "ultra")]
        _, _, once = self.hesapla(gruplar)
        _, sonuc, sonra = self.hesapla(gruplar + [self.kullanici(2, "RTX 4060", "dusuk", 330.0),
                                                  self.kullanici(3, "GTX 1650", "dusuk", 50.0)])
        self.assertEqual({a for a, v in sonuc.items() if v.get("kullanici")}, {"2", "3"})
        self.assertEqual(sonra["kart"], once["kart"])
        self.assertEqual(sonra["oyun"], {"1": once["oyun"]["1"]})
        self.assertEqual((once["kullanici"], sonra["kullanici"]), ([], ["2", "3"]))

    def test_5_cihazdan_az_kullanici_grubu_karmayi_engellemez(self):
        gruplar = [self.yt(1, "RTX 4060", "yuksek", 100.0)]
        _, _, karma = self.hesapla(gruplar + [self.kullanici(1, "RTX 4060", "yuksek", 100.0, cihaz=4)])
        self.assertEqual((set(karma["oyun"]), karma["kullanici"]), ({"1"}, []))

    def calistir(self, d, *gruplar, kullanici=()):
        yol = {a: os.path.join(d, a + ".json") for a in ("k", "cpu", "son", "kilit", "karar", "karma")}
        with _sabit_youtube(*gruplar):
            ozet = TK.calistir(lambda: list(kullanici), YAYIN, cikti=yol["k"], cpu_cikti=yol["cpu"], son_ozet=yol["son"],
                               kilit_cikti=yol["kilit"], kararlar_cikti=yol["karar"], karma_cikti=yol["karma"])
        return ozet, TK.karma_oku(yol["karma"])

    def test_calistir_her_gun_bastan_yazar(self):
        """Ölçümü kalmayan oyun ertesi gün dosyadan çıkar; bütün kartlar yazılır."""
        cp = _youtube(1091500, "RTX 4060", "AMD Ryzen 7 9800X3D", "ultra", 80.0, "cp", 1)
        dw = _youtube(DAWNWALKER, "RTX 4060", "AMD Ryzen 7 9800X3D", "ultra", 60.0, "dw", 1)
        elle = {a for a in json.load(open(TK.ELLE, encoding="utf-8"))}
        self.assertNotIn(str(DAWNWALKER), elle)
        with tempfile.TemporaryDirectory() as d:
            ozet, ilk = self.calistir(d, cp, dw)
            self.assertIn(str(DAWNWALKER), ilk["oyun"])
            self.assertEqual(set(ilk["oyun"][str(DAWNWALKER)]), {"k", "ayar"})
            self.assertEqual(set(ilk["kart"]), {g["ad"] for g in _yayin_oku("parcalar.json")["gpu"]})
            self.assertEqual((ozet["karma"], ozet["karma_kullanici"]), (len(ilk["oyun"]), []))
            _, ikinci = self.calistir(d, cp)
            self.assertNotIn(str(DAWNWALKER), ikinci["oyun"])
            self.assertEqual(set(ikinci["oyun"]), set(ilk["oyun"]) - {str(DAWNWALKER)})
            kullanici = {**dw, "cihaz_sayisi": TK.EN_AZ_CIHAZ}
            for a in ("kaynak", "video", "bas"):
                del kullanici[a]
            ozet, ucuncu = self.calistir(d, cp, dw, kullanici=[kullanici])
            self.assertEqual(ozet["karma_kullanici"], [str(DAWNWALKER)])
            self.assertNotIn(str(DAWNWALKER), ucuncu["oyun"])

    def test_bozuk_ya_da_olmayan_dosya_bos(self):
        bos = {"kart": {}, "oyun": {}}
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, "x.json")
            self.assertEqual(TK.karma_oku(yol), bos)
            for icerik in ("{bozuk", "[]", '{"kart": [], "oyun": 5}'):
                with open(yol, "w", encoding="utf-8") as f:
                    f.write(icerik)
                self.assertEqual(TK.karma_oku(yol), bos, icerik)


class ElleOkumalar(unittest.TestCase):
    """data/youtube/elle_okumalar.json (27.12.2026): kanal doğrulaması yerine oyun başına en az 2 kart ve 2 kanal; tahmini
    düşürecek oyunda ayrıca Düşük ya da Orta ayarda zayıf (35 puanın altı) kart okuması. Kural tutmazsa oyunun kararı
    "diger"."""
    OYUNLAR = [{"id": i, "oner": {"gpu": 50.0, "cpu": 100.0}, "min": {}} for i in (1, 2)]
    PARCALAR = {"gpu": [{"ad": "GUCLU", "puan": 100.0}, {"ad": "ORTA", "puan": 60.0}, {"ad": "SINIR", "puan": 35.0},
                        {"ad": "ZAYIF", "puan": 34.0}],
                "cpu": [{"ad": "C", "puan": 900.0}]}            # tavan 900 FPS

    def okuma(self, gpu, ayar, carpan, video, kanal, oyun=1, **ek):
        """Katsayısız tahminin carpan katı okunan kayıt"""
        g = next(x for x in self.PARCALAR["gpu"] if x["ad"] == gpu)
        f = TK.gpu_tahmini(self.OYUNLAR[0], TK.pc_olustur(g, self.PARCALAR["cpu"][0], 16, None), ayar)[0]
        return {"oyun_id": oyun, "gpu": gpu, "cpu": "C", "ram": 16, "cozunurluk": 1080, "ayar": ayar, "olcekleme": "kapali",
                "fg": False, "rt": False, "fps": round(f * carpan, 1), "low1": None, "video": video, "bas": 5,
                "kanal_adi": kanal, "durum": "onayli", "tarih": "2026-12-27", **ek}

    def gruplar(self, elle, olcumler=(), oyunlar=None, kat=True):
        """-> (kalibrasyona giden gruplar, elenenlerin kararları)"""
        kararlar = {}
        with tempfile.TemporaryDirectory() as d:
            for ad, veri in (("olcumler", list(olcumler)), ("ayar", {"kalibrasyona_kat": kat}), ("elle_okumalar", elle)):
                with open(os.path.join(d, ad + ".json"), "w", encoding="utf-8") as f:
                    json.dump(veri, f)
            g = TK.youtube_gruplari(os.path.join(d, "olcumler.json"), os.path.join(d, "ayar.json"), kararlar,
                                    oyunlar=oyunlar or self.OYUNLAR, parcalar=self.PARCALAR)
        return g, kararlar

    def videolar(self, elle, **k):
        g, kararlar = self.gruplar(elle, **k)
        return [x["video"] for x in g], kararlar

    def test_iki_kart_iki_kanal_girer(self):
        a = self.okuma("GUCLU", "ultra", 1.5, "a", "K1")
        g, kararlar = self.gruplar([a, self.okuma("ORTA", "yuksek", 1.5, "b", "K2")])
        self.assertEqual(g[0], {"oyun_id": 1, "gpu": "GUCLU", "gpu_watt": None, "cpu": "C", "ram": 16, "ayar": "ultra",
                                "harita": "", "fps": a["fps"], "cihaz_sayisi": TK.YT_AGIRLIK, "kaynak": "youtube",
                                "video": "a", "bas": 5})
        self.assertEqual(([x["video"] for x in g], kararlar), (["a", "b"], {}))

    def test_tek_karttan_ya_da_tek_kanaldan_okunan_oyun_kullanilmaz(self):
        a = self.okuma("GUCLU", "ultra", 1.5, "a", "K1")
        for ad, b in (("tek okuma", []), ("tek kanal", [self.okuma("ORTA", "yuksek", 1.5, "b", "K1")]),
                      ("tek kart", [self.okuma("GUCLU", "yuksek", 1.5, "b", "K2")]),
                      ("ikinci kart 1440p", [self.okuma("ORTA", "yuksek", 1.5, "b", "K2", cozunurluk=1440)]),
                      ("ikinci kart tanınmıyor", [{**self.okuma("ORTA", "yuksek", 1.5, "b", "K2"), "gpu": "YOK"}]),
                      ("ikinci kart başka oyunda", [self.okuma("ORTA", "yuksek", 1.5, "b", "K2", oyun=2)])):
            with self.subTest(ad):
                v, kararlar = self.videolar([a] + b)
                self.assertEqual(v, [])
                self.assertEqual(kararlar, {f"{x['video']}@5": "diger" for x in [a] + b})

    def test_ayni_video_iki_kez_sayilmaz(self):
        """Video olcumler.json'a da girdiyse (başka saniyeden bile olsa) yalnız oradaki ölçüm sayılır; elle okumanın
        kararı yazılmaz (oradaki kaydın kararını ezmesin)."""
        elle = [self.okuma("GUCLU", "ultra", 1.5, "a", "K1"), self.okuma("ORTA", "yuksek", 1.5, "b", "K2"),
                self.okuma("ZAYIF", "dusuk", 1.5, "c", "K3")]
        oto = {**elle[0], "kanal": TK.REFERANS_KANAL, "bas": 90, "fps": 111.0, "durum": "otomatik"}
        g, kararlar = self.gruplar(elle, [oto])
        self.assertEqual([(x["video"], x["bas"], x["fps"]) for x in g],
                         [("a", 90, 111.0), ("b", 5, elle[1]["fps"]), ("c", 5, elle[2]["fps"])])
        self.assertEqual(kararlar, {})
        # Kalan okumalar tek kart / tek kanala düşerse oyunun elle okumaları kullanılmaz
        v, kararlar = self.videolar(elle[:2], olcumler=[oto])
        self.assertEqual((v, kararlar), (["a"], {"b@5": "diger"}))

    def test_dusuren_oyunda_dusuk_ya_da_orta_ayarda_zayif_kart_gerekir(self):
        """Zayıf kart Orta'da bu FPS'i veriyorsa Düşük'te en az o kadar verir: haksız "Kaldırmaz" riski doğmaz"""
        elle = [self.okuma("GUCLU", "ultra", 0.5, "a", "K1"), self.okuma("ORTA", "yuksek", 0.7, "b", "K2")]
        self.assertEqual(self.videolar(elle), ([], {"a@5": "diger", "b@5": "diger"}))
        for ad, gpu, ayar, girer in (("zayıf kart Düşük", "ZAYIF", "dusuk", True), ("zayıf kart Orta", "ZAYIF", "orta", True),
                                     ("zayıf kart Yüksek", "ZAYIF", "yuksek", False),
                                     ("35 puan zayıf sayılmaz", "SINIR", "dusuk", False),
                                     ("35 puan zayıf sayılmaz, Orta", "SINIR", "orta", False)):
            with self.subTest(ad):
                v, _ = self.videolar(elle + [self.okuma(gpu, ayar, 0.8, "c", "K3")])
                self.assertEqual(v, ["a", "b", "c"] if girer else [])

    def test_yukselten_oyunda_zayif_kart_aranmaz(self):
        """Oranların geometrik ortalaması 1'den büyükse (1,6 x 0,7) tek tek 1'in altında kalan okuma olsa da girer"""
        v, _ = self.videolar([self.okuma("GUCLU", "ultra", 1.6, "a", "K1"), self.okuma("ORTA", "yuksek", 0.7, "b", "K2")])
        self.assertEqual(v, ["a", "b"])

    def test_otomatik_testlerden_yuksek_okuma_dusurmez(self):
        """Otomatik testler tahmini zaten x0,5'e indirmiş oyunda x0,7 okumak yükseltir: zayıf kart aranmaz; x0,4 okumak düşürür"""
        oto = {**self.okuma("SINIR", "yuksek", 0.5, "o", None), "kanal": TK.REFERANS_KANAL, "durum": "otomatik"}
        for carpan, girer in ((0.7, True), (0.4, False)):
            elle = [self.okuma("GUCLU", "ultra", carpan, "a", "K1"), self.okuma("ORTA", "yuksek", carpan, "b", "K2")]
            with self.subTest(carpan):
                self.assertEqual(self.videolar(elle, olcumler=[oto])[0], ["o", "a", "b"] if girer else ["o"])
                self.assertEqual(self.videolar(elle, olcumler=[{**oto, "oyun_id": 2}])[0], ["o"])    # başka oyunun testi sayılmaz

    def test_dusurme_karari_carpansiz_tahmine_gore(self):
        """Gereksinim çarpanı (x4) olan oyunda ölçülen, çarpanlı tahminin altında kalsa da oyun tahmini düşürmüyor"""
        elle = [self.okuma("GUCLU", "ultra", 3.0, "a", "K1"), self.okuma("ORTA", "yuksek", 3.2, "b", "K2")]
        with mock.patch.object(TK, "gereksinim_duzeltmeleri", lambda *a: {1: {"gpu": 4.0}}):
            for ek in (None, {"gpu": 4.0}):         # ilk gün yayında çarpan yok, sonraki gün var
                oyunlar = [{**self.OYUNLAR[0], **({"ek": ek} if ek else {})}]
                self.assertEqual(self.videolar(elle, oyunlar=oyunlar), (["a", "b"], {}), ek)

    def test_anahtar_kapaliyken_ya_da_dosya_yokken(self):
        elle = [self.okuma("GUCLU", "ultra", 1.5, "a", "K1"), self.okuma("ORTA", "yuksek", 1.5, "b", "K2")]
        self.assertEqual(self.videolar(elle, kat=False)[0], [])
        self.assertEqual(TK.elle_okumalar([], os.path.join("yok", "yok.json")), [])


class EskiSurum(unittest.TestCase):
    """Oyun yenilenmeden önce çekilmiş video ("eski_surum": true; The Witcher 3 Remastered) hesaba girmez, kayıtta kalır"""
    def test_kalibrasyona_girmez(self):
        k = {"video": "v", "kanal": TK.REFERANS_KANAL, "bas": 1, "oyun_id": 5, "gpu": "G", "cpu": "C", "cozunurluk": 1080, "ayar": "ultra",
             "olcekleme": "kapali", "fps": 100.0, "durum": "otomatik"}
        liste, kararlar = [k, {**k, "video": "eski", "eski_surum": True}], {}
        with tempfile.TemporaryDirectory() as d:
            for ad, veri in (("olcumler", liste), ("ayar", {"kalibrasyona_kat": True})):
                with open(os.path.join(d, ad + ".json"), "w", encoding="utf-8") as f:
                    json.dump(veri, f)
            g = TK.youtube_gruplari(os.path.join(d, "olcumler.json"), os.path.join(d, "ayar.json"), kararlar, oyunlar=[], parcalar={})
        self.assertEqual(([x["video"] for x in g], kararlar), (["v"], {"eski@1": "diger"}))

    def test_kanal_denetiminde_yeni_surumle_karsilastirilmaz(self):
        a = {"oyun_id": 5, "gpu": "G", "ayar": "ultra", "fps": 100.0, "durum": "otomatik"}
        eski = {**a, "eski_surum": True}
        self.assertEqual(TK._cakisma_anahtari(eski), TK._cakisma_anahtari(dict(eski)))
        self.assertNotEqual(TK._cakisma_anahtari(eski), TK._cakisma_anahtari(a))


class ElleOkumaDosyasi(unittest.TestCase):
    """data/youtube/elle_okumalar.json'un kendisi ve gerçek veriyle etkisi"""

    @classmethod
    def setUpClass(cls):
        with open(TK.ELLE_OKUMALAR, encoding="utf-8") as f:
            cls.okumalar = json.load(f)

    def test_alanlar_ve_adlar(self):
        p = _yayin_oku("parcalar.json")
        gpu, cpu = ({x["ad"] for x in p[t]} for t in ("gpu", "cpu"))
        oyunlar = {o["id"] for o in _yayin_oku("oyunlar.json")}
        alanlar = {"oyun_id", "gpu", "cpu", "ram", "cozunurluk", "ayar", "olcekleme", "fg", "rt", "fps", "low1", "video", "bas",
                   "kanal_adi", "durum", "tarih"}         # video başlığı, açıklaması ve yayın tarihi yazılmaz
        for k in self.okumalar:
            self.assertEqual(set(k), alanlar, k)
            self.assertTrue(k["oyun_id"] in oyunlar and k["gpu"] in gpu and k["cpu"] in cpu, k)
            self.assertRegex(k["video"], r"^[A-Za-z0-9_-]{11}$")
            self.assertTrue(k["fps"] > 0 and k["ayar"] in TK.AYAR and k["kanal_adi"].strip(), k)
        anahtarlar = [(k["video"], k["bas"]) for k in self.okumalar]
        self.assertEqual(len(set(anahtarlar)), len(anahtarlar))

    def test_diger_oyunlarin_k_ve_kc_si_degismez(self):
        oyunlar, parcalar = TK.surum_farklari(_yayin_oku("oyunlar.json")), _yayin_oku("parcalar.json")
        with open(TK.ELLE, encoding="utf-8") as f:
            elle = json.load(f)

        def hesapla():
            g = TK.youtube_gruplari(oyunlar=oyunlar, parcalar=parcalar)
            return TK.katsayilari_hesapla(g, TK.surumleri_kur(g, oyunlar, parcalar, elle), parcalar, elle, TK.harita_tablosu())
        sonra = hesapla()
        with mock.patch.object(TK, "elle_okumalar", lambda *a: []):
            once = hesapla()
        okunan = {str(k["oyun_id"]) for k in self.okumalar}
        self.assertTrue(okunan & set(sonra))
        # Sürüm satırının hesabı ana oyunun k'sından başlar (surumleri_kur): ana oyun okunduysa o da değişebilir
        okunan |= {str(a) for a, ana in TK.surum_temelleri().items() if str(ana) in okunan}
        self.assertEqual({a: v for a, v in sonra.items() if a not in okunan},
                         {a: v for a, v in once.items() if a not in okunan})


class OnaysizOlcumler(unittest.TestCase):
    """Geniş aramanın onaysız kanallardan okudukları ("onaysiz"): yalnız ayar.json "genis_arama.tahmine_kat" açıkken, okuması
    doğrulanmışsa ve elle okumalarla aynı kuralla (2 kart, 2 kanal, düşürende zayıf kart) tahmine girer; ayrıca kanalların
    gerçek / tahmin oranları en çok %25 ayrı olmalı. fk'ye, genel ayar çarpanlarına ve kanal onayına hiç katılmaz."""
    OYUNLAR, PARCALAR, okuma = ElleOkumalar.OYUNLAR, ElleOkumalar.PARCALAR, ElleOkumalar.okuma

    def onaysiz(self, gpu, ayar, carpan, video, kanal, onay="avg", **ek):
        return {**self.okuma(gpu, ayar, carpan, video, kanal), "kanal": "UC" + kanal, "onaysiz": True, "durum": "kontrol",
                "okuma_onayi": onay, **ek}

    def gruplar(self, olcumler, elle=(), kat=True, genis=True):
        """-> ([(video, onaysız işaretli mi)], kararlar, çelişenler)"""
        kararlar, celisen = {}, {}
        with tempfile.TemporaryDirectory() as d:
            ayar = {"kalibrasyona_kat": True, **({"genis_arama": {"acik": True, "tahmine_kat": kat}} if genis else {})}
            for ad, veri in (("olcumler", list(olcumler)), ("ayar", ayar), ("elle_okumalar", list(elle))):
                with open(os.path.join(d, ad + ".json"), "w", encoding="utf-8") as f:
                    json.dump(veri, f)
            g = TK.youtube_gruplari(os.path.join(d, "olcumler.json"), os.path.join(d, "ayar.json"), kararlar,
                                    oyunlar=self.OYUNLAR, parcalar=self.PARCALAR, celisen=celisen)
        return [(x["video"], x.get("onaysiz", False)) for x in g], kararlar, celisen

    def test_iki_kart_iki_kanal_girer(self):
        o = [self.onaysiz("GUCLU", "ultra", 1.5, "a", "K1"), self.onaysiz("ORTA", "yuksek", 1.6, "b", "K2", "model")]
        self.assertEqual(self.gruplar(o), ([("a", True), ("b", True)], {}, {}))

    def test_tek_kanaldan_iki_video_girmez(self):
        o = [self.onaysiz("GUCLU", "ultra", 1.5, "a", "K1"), self.onaysiz("ORTA", "yuksek", 1.5, "b", "K1")]
        self.assertEqual(self.gruplar(o), ([], {"a@5": "kanal", "b@5": "kanal"}, {}))
        o[1]["kanal_adi"] = "k 1"        # aynı ad, farklı yazılış (kopya kanal): yine tek kanal
        self.assertEqual(self.gruplar(o)[0], [])
        o[1].update(kanal_adi="K2", gpu="GUCLU", fps=o[0]["fps"], ayar="ultra")
        self.assertEqual(self.gruplar(o)[0], [], "iki kanal, tek kart")

    def test_okumasi_dogrulanmayan_girmez(self):
        a = self.onaysiz("GUCLU", "ultra", 1.5, "a", "K1")
        for onay in ("bekliyor", "tutmadi", None):
            self.assertEqual(self.gruplar([a, self.onaysiz("ORTA", "yuksek", 1.5, "b", "K2", onay)])[0], [], onay)

    def test_dusuren_oyunda_zayif_kart_sarti(self):
        o = [self.onaysiz("GUCLU", "ultra", 0.7, "a", "K1"), self.onaysiz("ORTA", "yuksek", 0.7, "b", "K2")]
        self.assertEqual(self.gruplar(o)[0], [])
        self.assertEqual(self.gruplar(o + [self.onaysiz("ZAYIF", "yuksek", 0.7, "c", "K3")])[0], [], "Yüksek ayar yetmez")
        self.assertEqual(len(self.gruplar(o + [self.onaysiz("ZAYIF", "dusuk", 0.7, "c", "K3")])[0]), 3)

    def test_elle_okuma_ile_birbirini_tamamlar(self):
        """Elle okuma onaysız ölçüm sayesinde giriyorsa o da işaretli: fk'yi dolaylı olarak da değiştirmesin"""
        elle, o = [self.okuma("GUCLU", "ultra", 1.5, "a", "K1")], [self.onaysiz("ORTA", "yuksek", 1.5, "b", "K2")]
        self.assertEqual(self.gruplar([], elle), ([], {"a@5": "diger"}, {}))
        self.assertEqual(self.gruplar(o, elle), ([("a", True), ("b", True)], {}, {}))
        elle.append(self.okuma("ORTA", "orta", 1.5, "c", "K3"))
        self.assertEqual(self.gruplar(o, elle)[0], [("a", False), ("c", False), ("b", True)], "zaten giren elle okuma aynen kalır")

    def test_yuzde_25ten_ayri_iki_kanal_celiski(self):
        def ciftler(carpan, elle=()):
            return self.gruplar([self.onaysiz("GUCLU", "ultra", 1.6, "a", "K1"), self.onaysiz("ORTA", "yuksek", carpan, "b", "K2")], elle)
        self.assertEqual(len(ciftler(1.6 * 1.24)[0]), 2)
        self.assertEqual(len(ciftler(1.6 / 1.24)[0]), 2)
        giren, kararlar, celisen = ciftler(1.6 * 1.27)
        self.assertEqual((giren, kararlar), ([], {"a@5": "kanal", "b@5": "kanal"}))
        self.assertEqual(celisen, {1: {"K1": 1.6, "K2": 2.03}})
        # Kendi başına giren elle okumalar çelişen onaysız ölçüm yüzünden çıkmaz
        elle = [self.okuma("GUCLU", "ultra", 1.6, "e1", "E1"), self.okuma("ORTA", "yuksek", 1.6, "e2", "E2")]
        giren, _, celisen = ciftler(1.6 * 1.27, elle)
        self.assertEqual((giren, set(celisen[1])), ([("e1", False), ("e2", False)], {"K1", "K2", "E1", "E2"}))

    def test_kapaliyken_hicbir_sey_degismez(self):
        o = [self.onaysiz("GUCLU", "ultra", 1.5, "a", "K1"), self.onaysiz("ORTA", "yuksek", 1.5, "b", "K2")]
        elle = [self.okuma("GUCLU", "ultra", 1.5, "e", "K3")]
        for k in ({"kat": False}, {"genis": False}, {"kat": "evet"}):
            self.assertEqual(self.gruplar(o, elle, **k), ([], {"a@5": "kanal", "b@5": "kanal", "e@5": "diger"}, {}), k)

    def test_elle_okunan_videonun_onaysiz_kaydi_sayilmaz(self):
        """Onaysız okuma elle okumayı kalibrasyondan çıkarmaz; aynı videodan elle okuma kalır"""
        elle = [self.okuma("GUCLU", "ultra", 1.5, "a", "K1"), self.okuma("ORTA", "yuksek", 1.5, "b", "K2")]
        o = [self.onaysiz("GUCLU", "ultra", 9.0, "a", "K1", bas=90)]
        for kat in (True, False):
            self.assertEqual(self.gruplar(o, elle, kat=kat), ([("a", False), ("b", False)], {"a@90": "kanal"}, {}))

    def test_kart_duzeltmesine_ve_ayar_carpanlarina_katilmaz(self):
        parcalar = {"gpu": [{"ad": a, "puan": p, "vram": 8} for a, p in (("RTX 4060", 118.0), ("RTX 3060 12GB", 100.0), ("GTX 1650", 37.0))],
                    "cpu": self.PARCALAR["cpu"]}
        oyunlar = [{"id": i, "oner": {"gpu": 50.0, "cpu": 100.0}, "min": {}} for i in range(1, 9)]

        def grup(oyun, gpu, ayar, fps, video, **ek):
            return {**_youtube(oyun, gpu, "C", ayar, fps, video, 5), **ek}
        onayli = [grup(i, a, s, f + i, f"v{i}{a}") for i in range(1, 7) for a, s, f in
                  (("RTX 4060", "yuksek", 150), ("RTX 3060 12GB", "ultra", 90), ("GTX 1650", "dusuk", 75))]
        ek = [grup(o, a, s, f, f"o{o}{a}", onaysiz=True) for o in (1, 7) for a, s, f in
              (("RTX 4060", "dusuk", 400), ("GTX 1650", "ultra", 90))]

        def hesapla(gruplar):
            satirlar = []
            sonuc = TK.katsayilari_hesapla(gruplar, oyunlar, parcalar, {}, karma_satirlari=satirlar)
            return sonuc, TK.karma_hesapla(satirlar, sonuc, parcalar, {}, {})
        (once, km_once), (sonra, km_sonra) = hesapla(onayli), hesapla(onayli + ek)
        self.assertEqual(km_sonra["kart"], km_once["kart"])
        self.assertEqual({a: v for a, v in km_once["oyun"].items() if a != "1"}, km_sonra["oyun"],
                         "onaysız ölçümün girdiği oyunda karma yazılmaz: karma onu bilmez, uygulama k'yi kullanır")
        self.assertEqual({a: v for a, v in sonra.items() if a not in ("1", "7")}, {a: v for a, v in once.items() if a != "1"})
        self.assertNotEqual(sonra["1"]["k"], once["1"]["k"])
        self.assertEqual((sonra["7"]["youtube"], sonra["7"]["onaysiz"]), (2, 2))
        self.assertNotIn("onaysiz", sonra["2"])
        self.assertEqual(km_sonra["kullanici"], [])

    def test_kanal_onayina_ve_kanal_degisimine_katilmaz(self):
        o = [self.onaysiz("GUCLU", "ultra", 1.5, f"v{i}", "K1", oyun_id=1 + i % 2) for i in range(6)]
        zw = [{**self.okuma("GUCLU", "ultra", 1.5, f"z{i}", ""), "kanal": TK.REFERANS_KANAL, "oyun_id": 1 + i % 2} for i in range(2)]
        self.assertNotIn("UCK1", TK.kanal_dogrulamasi(o + zw))
        with tempfile.TemporaryDirectory() as d:
            yol = [os.path.join(d, a) for a in ("olcumler.json", "ayar.json")]
            for y, veri in zip(yol, (o, {"kalibrasyona_kat": True})):
                with open(y, "w", encoding="utf-8") as f:
                    json.dump(veri, f)
            eski, yeni = ({f"v{i}@5": karar for i in range(6)} for karar in ("kanal", "k"))
            self.assertEqual(TK.kanal_degisimleri(eski, yeni, *yol), [], "kanal onaylandı sanılmaz")


class GereksinimDuzeltme(unittest.TestCase):
    """data/gereksinim_duzeltme.json: gereksinimi yanıltıcı oyunun başlangıç çarpanı ("gpu") ve işlemci tavanı düzeltmesi
    ("tavan"); yayındaki "ek": {"gpu": gpu / tavan, "tum": tavan}. Kalibrasyondan önce de uygulanır; yayında zaten varsa
    üst üste binmez."""
    REPO = 3241660

    def oku(self, oyunlar):
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, "g.json")
            with open(yol, "w", encoding="utf-8") as f:
                json.dump({"_aciklama": "x", "oyunlar": oyunlar}, f)
            return TK.gereksinim_duzeltmeleri(yol)

    def test_gecerli_carpan_ve_tavan_okunur(self):
        self.assertEqual(self.oku({"5": {"ad": "A", "gpu": 2.5}, "6": {"gpu": 0.43, "tavan": 0.6}, "7": {"tavan": 0.5},
                                   "-7": {"gpu": 2.6}, "11": {"gpu": 0.8}}),
                         {5: {"gpu": 2.5}, 6: {"gpu": 0.7167, "tum": 0.6}, 7: {"gpu": 2.0, "tum": 0.5}, -7: {"gpu": 2.6},
                          11: {"gpu": 0.8}})
        self.assertEqual(TK.gereksinim_duzeltmeleri(os.path.join("yok", "yok.json")), {})

    def test_gecersiz_kayit_hic_okunmaz(self):
        """Tavan 0,2-1 arası olmalı; bir alanı bozuk kaydın öteki alanı da uygulanmaz (yarım düzeltme olmasın)"""
        self.assertEqual(self.oku({"1": {"gpu": 1}, "2": {"gpu": "3"}, "3": {"gpu": True}, "4": {}, "5": {"tavan": 1},
                                   "6": {"tavan": 0.19}, "7": {"gpu": 2.0, "tavan": 1.2}, "8": {"gpu": 2.0, "tavan": "0.5"},
                                   "9": {"gpu": 0}, "10": {"gpu": -2.0}, "12": {"gpu": None, "tavan": 0.5}}), {})

    def test_tavan_yalniz_islemci_sinirli_tahmini_indirir(self):
        """Ekran kartı sınırlı tahmin aynı kalır, işlemci sınırlı tahmin tam tavan oranında iner; iki Python motorunda da
        (Dart: site/test_fps_motoru.py)"""
        oyun = {"id": 1, "min": {"gpu": 10.0, "cpu": 20, "ram": 8.0}, "oner": {"gpu": 25.0, "cpu": 40, "ram": 8.0}}
        ek = self.oku({"1": {"tavan": 0.4}})[1]
        kart = {"puan": 20.0, "vram": 4}, {"puan": 100.0}          # kart 41 FPS, tavan 250 (düzeltilmiş 100)
        islemci = {"puan": 300.0, "vram": 4}, {"puan": 60.0}       # kart 500'ün üstü, tavan 150
        for (g, c), oran, sinir in ((kart, 1.0, "GPU"), (islemci, 0.4, "CPU")):
            for ayar in TK.AYAR:
                a, b = (TK.ham_tahmin(o, TK.pc_olustur(g, c, 16, None), ayar) for o in (oyun, {**oyun, "ek": ek}))
                self.assertAlmostEqual(b[0], a[0] * oran, places=6, msg=(sinir, ayar))
                self.assertEqual((a[1], b[1]), (sinir, sinir))
                x, y = (F._ham(o, F.pc_olustur(g, c, 16), ayar, 1080)[0] for o in (oyun, {**oyun, "ek": ek}))
                self.assertAlmostEqual(y, x * oran, places=6, msg=(sinir, ayar))

    def test_carpan_yayindakinin_yerine_yazilir(self):
        oyunlar = [{"id": 5}, {"id": 5, "ek": {"gpu": 2.5}}, {"id": 5, "ek": {"gpu": 9.0}}, {"id": 6, "ek": {"gpu": 0.9}},
                   {"id": -4, "ek": {"gpu": 0.4, "tum": 5.0}}, {"id": -13, "ek": {"gpu": 0.2, "tum": 5.0}}]
        aile = [{"appid": -4}, {"appid": -13, "temel": -4, "ek": {"gpu": 0.35}}]
        # Sürümlü oyunda (Minecraft) elle yazılan fark geçerli: çarpan dosyası onu değiştiremez
        sonuc = TK.surum_farklari(oyunlar, aile, {5: {"gpu": 2.5}, -13: {"gpu": 3.0}, -4: {"gpu": 3.0}})
        self.assertEqual([o.get("ek") for o in sonuc],
                         [{"gpu": 2.5}, {"gpu": 2.5}, {"gpu": 2.5}, {"gpu": 0.9}, None, {"gpu": 0.35}])
        self.assertNotIn("ek", oyunlar[0], "verilen liste değişmez")

    def test_yazili_pay_ayiklaninca_tavan_kaydi_kalir(self):
        """Yazılı inceleme çarpanı gereksinim kaydının üstündeyse geriye kayıt kalır; kaydı olmayan oyunda hiçbir şey kalmaz"""
        kayit = {"gpu": 1.6129, "tum": 0.62}
        oyunlar = [{"id": 949230, "ek": {"gpu": 0.77, "tum": 0.62, "yazili": True}}, {"id": 949230, "ek": {"gpu": 0.477, "yazili": True}},
                   {"id": 949230}, {"id": 5, "ek": {"gpu": 0.5, "yazili": True}}]
        self.assertEqual([o.get("ek") for o in TK.surum_farklari(oyunlar)], [kayit, kayit, kayit, None])
        self.assertEqual([o.get("ek") for o in TK.surum_farklari(oyunlar, [], {})], [None] * 4)

    def iki_gun(self, oyun, *gruplar):
        """Yayında çarpan yokken (ilk gün) ve varken (sonraki gün) calistir -> [katsayılar, kararlar] (ikisi aynı olmalı)"""
        self.enterContext(_sabit_youtube(*gruplar))
        carpan = TK.gereksinim_duzeltmeleri()[oyun]
        oyunlar = [{a: v for a, v in o.items() if a != "ek"} if o["id"] == oyun else o for o in _yayin_oku("oyunlar.json")]
        sonuclar = []
        for ek in (None, carpan):
            with tempfile.TemporaryDirectory() as d:
                yeni = [{**o, "ek": ek} if ek and o["id"] == oyun else o for o in oyunlar]
                for ad, veri in (("oyunlar.json", yeni), ("parcalar.json", _yayin_oku("parcalar.json"))):
                    with open(os.path.join(d, ad), "w", encoding="utf-8") as f:
                        json.dump(veri, f)
                yol = {a: os.path.join(d, a) for a in ("k", "cpu", "son", "kilit", "karar", "karma")}
                TK.calistir(lambda: [], d, cikti=yol["k"], cpu_cikti=yol["cpu"], son_ozet=yol["son"],
                            kilit_cikti=yol["kilit"], kararlar_cikti=yol["karar"], karma_cikti=yol["karma"])
                sonuclar.append([json.load(open(yol[a], encoding="utf-8")) for a in ("k", "karar", "karma", "cpu")])
        self.assertEqual(sonuclar[0], sonuclar[1])
        return sonuclar[0][:2]

    def test_ilk_gun_ve_sonraki_gun_ayni_sonuc(self):
        """İlk çalıştırmada yayındaki listede çarpan yok, sonrakinde var: katsayılar, kararlar ve karma aynı; ilk gün de
        ölçümler "uç oran" diye atılmaz (çarpansız tahminin 6-8 katı)."""
        k, karar = self.iki_gun(self.REPO, _youtube(self.REPO, "RX 6600", "AMD Ryzen 5 5600GT", "ultra", 377.0, "Z36NPE4xH-g", 36),
                                _youtube(self.REPO, "GTX 1650", "Intel Core i5-14400F", "ultra", 226.0, "2tTdj6EbzpQ", 36))
        self.assertEqual(karar, {"Z36NPE4xH-g@36": "kc", "2tTdj6EbzpQ@36": "k"})
        self.assertTrue(0.8 < k[str(self.REPO)]["k"] < 1.3, k[str(self.REPO)])     # çarpandan kalan sapma

    def test_kalibrasyon_duzeltilmis_tavani_gorur(self):
        """Dota 2, i7-14700: yazılan tavan 411 FPS, düzeltilmiş 247. RTX 4060'taki 227 FPS işlemci sınırlıdır ("cpu"):
        ekran kartı katsayısını düşürmez; tavanın altındaki okuma k'ya girer. İlk gün de sonraki gün de."""
        k, karar = self.iki_gun(570, _youtube(570, "RTX 4060", "Intel Core i7-14700", "ultra", 227.0, "Yzg4ClRloUc", 1),
                                _youtube(570, "GTX 1050 Ti", "Intel Core i9-9900K", "ultra", 125.0, "Yzg4ClRloUc", 2))
        self.assertEqual(karar, {"Yzg4ClRloUc@1": "cpu", "Yzg4ClRloUc@2": "k"})
        self.assertNotIn("kc", k["570"])

    def test_duzeltilmis_tavani_asan_video_kc_ile_yukseltir(self):
        """Düzeltme son söz değil: onaylı video düzeltilmiş tavanı (247) aşarsa kc tavanı ölçülene kadar çıkarır"""
        k, karar = self.iki_gun(570, _youtube(570, "RTX 4060", "Intel Core i7-14700", "ultra", 300.0, "Yzg4ClRloUc", 1))
        self.assertIn(karar["Yzg4ClRloUc@1"], ("k", "kc"))
        i7 = next(c["puan"] for c in _yayin_oku("parcalar.json")["cpu"] if c["ad"] == "Intel Core i7-14700")
        self.assertAlmostEqual(k["570"]["kc"], 300 / (60 * i7 / 21 * 0.6), places=2)

    def test_dosyadaki_her_kayit_kurala_uyar(self):
        """Yükselten çarpan: en az 2 kart ve 2 videodan okunan (elle ya da onaylı otomatik), ham oranlarının geometrik ortalaması
        2,2'den büyük oyuna. "tavan" ve düşüren çarpan: dayandığı en az iki video ve gerekçe dosyada yazılı
        (ikinci yol: test_incelemeye_dayanan_tavan)."""
        carpanlar = TK.gereksinim_duzeltmeleri()
        with open(TK.GEREKSINIM_DUZELTME, encoding="utf-8") as f:
            dosya = {int(a): v for a, v in json.load(f)["oyunlar"].items()}
        self.assertEqual(set(dosya), set(carpanlar), "okunmayan kayıt var")
        self.assertFalse(set(carpanlar) & (set(TK.surum_temelleri()) | set(TK.surum_temelleri().values())))
        with open(TK.ELLE_OKUMALAR, encoding="utf-8") as f:
            okumalar = json.load(f)
        with open(TK.YT_OLCUMLER, encoding="utf-8") as f:
            okumalar += [k for k in json.load(f) if k.get("cpu")]
        oranlar = TK.elle_ham_oranlar(okumalar, _yayin_oku("oyunlar.json"), _yayin_oku("parcalar.json"))
        for a, v in dosya.items():
            if v.get("gpu", 1) > 1:
                liste = [(k, y) for k, y in oranlar if k["oyun_id"] == a]
                self.assertGreaterEqual(len({k["gpu"] for k, _ in liste}), 2, a)
                self.assertGreaterEqual(len({k["video"] for k, _ in liste}), 2, a)
                self.assertGreater(math.exp(sum(y for _, y in liste) / len(liste)), 2.2, a)
            if "islemciTesti" not in v and ("tavan" in v or v.get("gpu", 1) < 1):
                self.assertGreaterEqual(len(set(v["videolar"])), 2, a)
                self.assertTrue(all(re.fullmatch(r"[A-Za-z0-9_-]{11}", x) for x in v["videolar"]), a)
                self.assertTrue(v["not"].strip(), a)

    def test_incelemeye_dayanan_tavan(self):
        """Videosuz "tavan": tek incelemede en az 5 işlemci (364360 elle istisna: 3), değer inceleme / tavan oranının yaklaşık
        1,8-2 katı; "gpu" yazılmaz."""
        with open(TK.GEREKSINIM_DUZELTME, encoding="utf-8") as f:
            dosya = {int(a): v for a, v in json.load(f)["oyunlar"].items() if "islemciTesti" in v}
        self.assertEqual(set(dosya), {949230, 1142710, 364360})
        oyunlar = {o["id"]: {**o, "kalibrasyon": None} for o in _yayin_oku("oyunlar.json")}
        cpu = {c["ad"]: c["puan"] for c in _yayin_oku("parcalar.json")["cpu"]}
        for a, v in dosya.items():
            t = v["islemciTesti"]
            self.assertFalse({"gpu", "videolar"} & set(v), a)
            self.assertTrue(t["kaynak"] and t["sahne"] and t["kart"] and v["not"].strip(), a)
            self.assertGreaterEqual(len(t["fps"]), 3 if a == 364360 else 5, a)
            oran = statistics.median(fps / F.islemci_tavani(oyunlar[a], {"cpu": cpu[c]}, t["ayar"]) for c, fps in t["fps"].items())
            self.assertTrue(1.7 <= v["tavan"] / oran <= 2.05, (a, v["tavan"] / oran))

    def test_duzeltilen_oyunlar(self):
        """28.12.2026: 11 oyunun, 01.01.2027: 3 strateji oyununun değerleri (yayındaki "ek" biçiminde)"""
        c = TK.gereksinim_duzeltmeleri()
        for a, gpu, tavan in ((570, 0.43, 0.6), (289070, 1, 0.5), (49520, 1, 0.5), (304930, 0.65, 0.35), (264710, 1, 0.45),
                              (255710, 1, 0.35), (1030300, 4.0, 1), (231430, 0.6, 1), (394360, 1, 0.3),
                              (12210, 1, 0.48), (252490, 1, 0.65), (949230, 1, 0.62), (1142710, 1, 0.62), (364360, 1, 0.7)):
            self.assertAlmostEqual(c[a]["gpu"] * c[a].get("tum", 1), gpu, places=3, msg=a)
            self.assertEqual(c[a].get("tum", 1), tavan, a)


class ElleOlcumSurumu(unittest.TestCase):
    def test_gta5_elle_olcumu_legacy_nin(self):
        """Notebookcheck'in "GTA V 2015" ölçümü Enhanced'dan (4 Mart 2025) önceki oyunundur: 3240220'ye yazılmaz."""
        with open(TK.ELLE, encoding="utf-8") as f:
            elle = json.load(f)
        with open(os.path.join(TK.KOK, "kalibrasyon", "eslesme.json"), encoding="utf-8") as f:
            eslesme = json.load(f)
        self.assertEqual(eslesme["Grand Theft Auto V"], 271590)
        self.assertIn("271590", elle)
        self.assertNotIn("3240220", elle)

    def test_witcher3_elle_olcumu_yenilemeden_onceki_oyunun(self):
        """Notebookcheck'in ölçümü Remastered'dan (29 Eylül 2026) önceki oyunundur: 292030'un elle katsayısı yoktur,
        üretici betik de geri yazmaz."""
        with open(TK.ELLE, encoding="utf-8") as f:
            self.assertNotIn("292030", json.load(f))
        kal = os.path.join(TK.KOK, "kalibrasyon")
        with open(os.path.join(kal, "eslesme.json"), encoding="utf-8") as f:
            adlar = {ad for ad, i in json.load(f).items() if i == 292030}
        with open(os.path.join(kal, "oyun_katsayi.py"), encoding="utf-8") as f:
            haric = next(ast.literal_eval(s.value) for s in ast.parse(f.read()).body
                         if isinstance(s, ast.Assign) and s.targets[0].id == "KOTU")
        self.assertTrue(adlar)
        self.assertLessEqual(adlar, haric)


if __name__ == "__main__":
    unittest.main(verbosity=2)
