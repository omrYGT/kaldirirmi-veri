"""
motor/topluluk_kalibrasyon.py:
- Supabase'e ulaşılamazsa son bilinen kullanıcı gruplarıyla (data/kalibrasyon_ozeti_son.json) hesaplanır; YouTube
  ölçümleri yine yansır. Son bilinen grup yoksa ve yayındaki bir katsayı kullanıcı bildirimine dayanıyorsa
  topluluk_katsayilari.json'un üzerine yazılmaz (sadece YouTube ile hesaplamak o katsayıları silerdi).
- İşlemci sınırlı gruplar (ÖLÇÜLEN FPS tavana takılı ya da %10'dan yakın) k'ya girmez, "cpu_sinirli" olarak
  saklanır. Katsayısız ekran kartı tahmini tavana yakın ama ölçüm uzaksa grup k'ya girer (Blood of Dawnwalker).
Kullanım:  python motor/test_topluluk_kalibrasyon.py
"""
import json
import os
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import topluluk_kalibrasyon as TK  # noqa: E402

YAYIN = os.path.join(TK.KOK, "yayin")
DAWNWALKER = 3751260


def _yayin_oku(ad):
    with open(os.path.join(YAYIN, ad), encoding="utf-8") as f:
        return json.load(f)


class SupabaseYoksa(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory()
        self.addCleanup(self.gecici.cleanup)
        d = self.gecici.name
        self.cikti = os.path.join(d, "topluluk_katsayilari.json")
        self.cpu_cikti = os.path.join(d, "cpu_sinirli.json")
        self.son = os.path.join(d, "kalibrasyon_ozeti_son.json")

    def calistir(self, getir):
        return TK.calistir(getir, YAYIN, cikti=self.cikti, cpu_cikti=self.cpu_cikti, son_ozet=self.son,
                           bugun="2026-12-06")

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
                    bugun="2026-12-09")
        self.assertEqual(open(self.son, "rb").read(), once)

    def test_ulasilirsa_hesaplanir(self):
        sonuc = self.calistir(lambda: [])   # bildirim yok ama Supabase cevap verdi
        self.assertEqual(sonuc["durum"], "tamam")
        self.assertEqual(sonuc["grup"], 0)
        self.assertEqual(self.oku(self.son)["gruplar"], [])


def _kart(hedef_fps, rg=50.0):
    """Önerilen ekran kartı rg puanlı oyunda Yüksek ayarda tam hedef_fps verecek kart puanı"""
    return rg * (hedef_fps / TK.K_ONER) ** (1 / TK.US)


class CpuSinirli(unittest.TestCase):
    """Ölçülen FPS işlemci tavanına takılan ya da %10'dan fazla yaklaşan gruplar k'ya girmez, ayrıca saklanır."""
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

    def test_olcum_tavana_yakin_ya_da_ustunde_k_ya_girmez(self):
        for gpu_fps in (85, 150):
            for olcum in (90, 95, 110):                   # %90 sınırı dahil, tavanın üstü de
                sonuc, cpu = self.hesapla(gpu_fps, olcum=olcum)
                self.assertEqual(sonuc, {}, (gpu_fps, olcum))
                self.assertEqual(len(cpu), 1)
                self.assertEqual(cpu[0]["kaynak"], "kullanici")
                self.assertAlmostEqual(cpu[0]["yakinlik"], olcum / 100, places=3)
                self.assertEqual((cpu[0]["gpu"], cpu[0]["cpu"], cpu[0]["fps"], cpu[0]["cihaz"]),
                                 ("G", "C", float(olcum), TK.EN_AZ_CIHAZ))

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

    def test_calistir_dosyaya_yazar(self):
        with tempfile.TemporaryDirectory() as d:
            cikti, cpu_cikti = os.path.join(d, "k.json"), os.path.join(d, "cpu.json")
            sonuc = TK.calistir(lambda: [], YAYIN, cikti=cikti, cpu_cikti=cpu_cikti,
                                son_ozet=os.path.join(d, "son.json"))
            self.assertIn("cpu_sinirli", sonuc)
            self.assertEqual(len(json.load(open(cpu_cikti, encoding="utf-8"))), sonuc["cpu_sinirli"])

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
            gruplar = TK.youtube_gruplari(olcum, ayar)
            self.assertEqual(len(gruplar), 1)
            self.assertEqual(gruplar[0]["video"], "v2")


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
        self.assertEqual(d["UCyeni"], {"ad": "Yeni", "durum": "kontrol", "cakisma": 0, "medyan_fark": None})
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
                                                                      {"cakisma": 3, "medyan_fark": 0.091}))
        self.assertEqual(list(sonuc), [self.BB])
        self.assertNotIn("66.0", metin, "topluluğun FPS değerleri depoya yazılmaz")
        # doğrulanan laptop kanalı youtube_gruplari'nda (k) yer alır; durum ölçümlerden yeniden hesaplanınca korunur
        self.assertEqual(TK.kanal_dogrulamasi(self.olcumler(), ayar["kanallar"])[self.BB]["durum"], "dogrulandi")

    def test_az_cakisma_ya_da_buyuk_fark_kontrol(self):
        self.assertEqual(self.kaydet(self.topluluk(1.2))[1]["kanallar"][self.BB]["durum"], "kontrol")
        self.assertEqual(self.kaydet(self.topluluk(1.0)[:2])[1]["kanallar"][self.BB]["topluluk"]["cakisma"], 2)
        self.assertEqual(self.kaydet(self.topluluk(1.0)[:2])[1]["kanallar"][self.BB]["durum"], "kontrol")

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
                                son_ozet=yollar["son"], kilit_cikti=yollar["kilit"])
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


if __name__ == "__main__":
    unittest.main(verbosity=2)
