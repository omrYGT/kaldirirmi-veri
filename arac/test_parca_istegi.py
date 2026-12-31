"""
Otomatik parça isteği testleri (arac/parca_istegi.py, data/parca_katalogu.json, .github/workflows/oyun_istegi.yml).
Ağa çıkılmaz (Supabase yanıtı sahte). Kullanım:  python arac/test_parca_istegi.py
"""
import contextlib
import io
import json
import os
import re
import sys
import tempfile
import unittest
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KOK, "arac"))
import gunluk as G  # noqa: E402
import parca_istegi as PI  # noqa: E402


def oku(*yol):
    with open(os.path.join(KOK, *yol), encoding="utf-8") as f:
        return json.load(f)


def icerik(yol):
    with open(yol, "rb") as f:
        return f.read()


def gpu(ad, puan=10, laptop=False, **k):
    return {"ad": ad, "marka": k.pop("marka", "NVIDIA"), "puan": puan, "vram": 2, "laptop": laptop, **k}


def cpu(ad, puan=50, laptop=False, **k):
    return {"ad": ad, "marka": "AMD" if ad.startswith("AMD") else "Intel", "puan": puan, "laptop": laptop, **k}


def katalog_kaydi(p, **k):
    return {**p, "eslesme": [], "hesap": {"kaynaklar": {"A": p["puan"], "B": p["puan"]}, "komsular": ["X"]}, **k}


class Sadelestirme(unittest.TestCase):
    def test_ornekler(self):
        """Aynı örnekler sunucudaki SQL işleviyle de denenir (sunucu/parca_istegi_test.ts)"""
        for x in oku("sunucu", "parca_sade_ornek.json"):
            with self.subTest(x["metin"]):
                self.assertEqual((PI.sade(x["metin"], x["tur"]), PI.laptop_mu(x["metin"])), (x["sade"], x["laptop"]))

    def test_uzaklik_yan_yana_yer_degisimi_bir_sayilir(self):
        for a, b, n in (("rtx3006", "rtx3060", 1), ("rx58o", "rx580", 1), ("ryzn55600", "ryzen55600", 1),
                        ("abc", "abc", 0), ("", "ab", 2), ("gtx1560", "gtx1650", 1), ("abcd", "acbe", 2)):
            self.assertEqual(PI.uzaklik(a, b), n, (a, b))
            self.assertEqual(PI.uzaklik(b, a), n, (b, a))


class EslestirmeKurallari(unittest.TestCase):
    """Küçük, elle kurulmuş liste ve katalogla kurallar"""

    def setUp(self):
        self.parcalar = {"gpu": [gpu("RTX 3060 12GB", yaygin=True), gpu("RTX 3060 8GB"), gpu("RTX 3060 Laptop", laptop=True),
                                 gpu("MX330", laptop=True), gpu("GTX 1650"), gpu("GTX 1660"), gpu("GTX 1660 Super")],
                         "cpu": [cpu("AMD Ryzen 5 5600"), cpu("Intel Core i5-9500")], "eskiAdlar": {}}
        self.katalog = {"gpu": [katalog_kaydi(gpu("GT 420")), katalog_kaydi(gpu("GTX 1650 Laptop", laptop=True)),
                                katalog_kaydi(gpu("R5 M330", laptop=True, marka="AMD"), diger_adlar=["Radeon R5 M330"]),
                                katalog_kaydi(gpu("GT 430"), onay=True, onay_nedeni="tek kaynak")],
                        "cpu": [katalog_kaydi(cpu("AMD 3020e", laptop=True))], "bilinen": {"gpu": ["gt425"], "cpu": []}}
        self.e = PI.Eslestirici(self.parcalar, self.katalog)

    def bul(self, tur, metin, algilanan=""):
        s, p = self.e.bul(tur, PI.sade(metin, tur), PI.laptop_mu(metin), PI.sade(algilanan, tur), PI.laptop_mu(algilanan))
        return s, p and p["ad"]

    def test_listedeki_parca(self):
        self.assertEqual(self.bul("gpu", "nvidia rtx 3060"), ("listede", "RTX 3060 12GB"))
        self.assertEqual(self.bul("gpu", "RTX 3060 laptop"), ("listede", "RTX 3060 Laptop"))
        self.assertEqual(self.bul("gpu", "NVIDIA GeForce MX330"), ("listede", "MX330"))

    def test_katalogdaki_tek_ve_kesin_eslesme_eklenir(self):
        self.assertEqual(self.bul("gpu", "GeForce GT 420"), ("ekle", "GT 420"))
        self.assertEqual(self.bul("gpu", "AMD Radeon R5 M330"), ("ekle", "R5 M330"))
        self.assertEqual(self.bul("cpu", "AMD 3020e with Radeon Graphics"), ("ekle", "AMD 3020e"))
        # Masaüstü sürümü listede, laptop sürümü yalnız katalogda
        self.assertEqual(self.bul("gpu", "GTX 1650 laptop"), ("ekle", "GTX 1650 Laptop"))
        self.assertEqual(self.bul("gpu", "GTX 1650"), ("listede", "GTX 1650"))

    def test_onay_bekleyen_ve_puansiz_bilinen_ad_eklenmez(self):
        self.assertEqual(self.bul("gpu", "gt 430"), ("kuyruk", None))
        self.assertEqual(self.bul("gpu", "gt 425"), ("kuyruk", None))  # GT 420'nin yazım hatası sanılmaz

    def test_ryzen_kisaltmasi(self):
        """"R5 5600" Ryzen 5 5600'dür; yalnız işlemcide ve dört haneli modelde (R7 240 ekran kartıdır)"""
        for metin in ("R5 5600", "r5-5600", "R55600", "amd r5 5600"):
            self.assertEqual(self.bul("cpu", metin), ("listede", "AMD Ryzen 5 5600"), metin)
        self.assertEqual(self.bul("gpu", "R5 5600"), ("kuyruk", None))
        self.assertEqual(self.bul("cpu", "R7 5600"), ("kuyruk", None))      # öyle bir model yok
        self.assertEqual(self.bul("cpu", "R5 240"), ("kuyruk", None))
        self.assertEqual(self.bul("cpu", "işlemcim", "R5 5600"), ("listede", "AMD Ryzen 5 5600"))

    def test_kuyruk_nedeni(self):
        """Onay kuyruğundaki istekler Summary'de nedenine göre sayılır (metin yazılmaz)"""
        for tur, metin, neden in (("gpu", "ekran kartım", "model_yok"), ("gpu", "rtx", "model_yok"),
                                  ("gpu", "gtx 1560", "cok_model"), ("gpu", "gt 42o", "cok_model"),
                                  ("gpu", "gt 430", "onay"), ("gpu", "gt 425", "bilgisi_yok"),
                                  ("gpu", "voodoo 3000", "benzeri_yok"), ("cpu", "rtx 3060", "benzeri_yok")):
            ad = PI.sade(metin, tur)
            self.assertEqual(self.e.bul(tur, ad)[0], "kuyruk", metin)
            self.assertEqual(self.e.kuyruk_nedeni(tur, ad), neden, metin)
            self.assertIn(neden, PI.KUYRUK_NEDENLERI)
        self.parcalar["gpu"], self.katalog["gpu"] = [gpu("820M", marka="AMD")], [katalog_kaydi(gpu("820M"))]
        e = PI.Eslestirici(self.parcalar, self.katalog)
        self.assertEqual((e.bul("gpu", "820m")[0], e.kuyruk_nedeni("gpu", "820m")), ("kuyruk", "marka"))

    def test_gpu_istegi_yalniz_kartlarda_cpu_istegi_yalniz_islemcilerde(self):
        self.assertEqual(self.bul("cpu", "rtx 3060"), ("kuyruk", None))
        self.assertEqual(self.bul("gpu", "ryzen 5 5600"), ("kuyruk", None))
        self.assertEqual(self.bul("gpu", "9500 GT"), ("kuyruk", None))
        self.assertEqual(self.bul("cpu", "9500 GT"), ("kuyruk", None))

    def test_yazim_hatasi_tek_en_yakin_modele_gider(self):
        self.assertEqual(self.bul("gpu", "rtx 3006"), ("listede", "RTX 3060 12GB"))   # bellek / laptop sürümleri tek model
        self.assertEqual(self.bul("cpu", "ryzn 5 5600"), ("listede", "AMD Ryzen 5 5600"))
        self.assertEqual(self.bul("gpu", "tg 420"), ("ekle", "GT 420"))
        self.assertEqual(self.bul("gpu", "gt 42o"), ("kuyruk", None))   # GT 420 de GT 425 de (bilinen ad) olabilir

    def test_esit_yakin_iki_model_kuyruga(self):
        self.assertEqual(self.bul("gpu", "gtx 166"), ("listede", "GTX 1660"))
        self.assertEqual(self.bul("gpu", "gtx 1560"), ("kuyruk", None))                # 1650 ve 1660 bir harf uzakta

    def test_iki_markanin_ayni_model_adi(self):
        """Sunucu markayı silip gönderir: "GeForce 820M" de "Radeon 820M" de "820m". Biri katalogdaysa hangisinin
        istendiği bilinemez; öteki markanın kartı ne eklenir ne de listede sayılır (26.12.2026: Radeon 820M eklenmişti)"""
        nvidia = gpu("820M Laptop", 2.5, laptop=True)
        amd = gpu("Radeon 820M", 11, marka="AMD", dahili=True)
        adlar = ("NVIDIA GeForce 820M", "820M", "820M Laptop", "AMD Radeon(TM) 820M Graphics")
        for listede, katalogda, beklenen in (([], [nvidia, amd], "kuyruk"), ([amd], [nvidia], "kuyruk"),
                                             ([nvidia], [amd], "kuyruk"), ([nvidia, amd], [], "listede")):
            e = PI.Eslestirici({"gpu": listede, "cpu": [], "eskiAdlar": {}},
                               {"gpu": [katalog_kaydi(p) for p in katalogda], "cpu": []})
            for ad in adlar:
                with self.subTest(ad, listede=[p["ad"] for p in listede]):
                    self.assertEqual(e.bul("gpu", PI.sade(ad, "gpu"), PI.laptop_mu(ad))[0], beklenen)

    def test_super_kisaltmasi(self):
        self.assertEqual(self.bul("gpu", "gtx 1660s"), ("listede", "GTX 1660 Super"))
        self.assertEqual(self.bul("gpu", "gtx 1650s"), ("kuyruk", None))   # GTX 1650 Super bu listede yok, 1650 sayılmaz

    def test_algilanan_ad_yalniz_yazilan_cozulmezse_kullanilir(self):
        self.assertEqual(self.bul("gpu", "asus laptopum", "AMD Radeon R5 M330"), ("ekle", "R5 M330"))
        self.assertEqual(self.bul("gpu", "gtx 1560", "NVIDIA GeForce GTX 1650"), ("listede", "GTX 1650"))
        self.assertEqual(self.bul("gpu", "gt 420", "NVIDIA GeForce GTX 1650"), ("ekle", "GT 420"))
        self.assertEqual(self.bul("gpu", "gt 430", "NVIDIA GeForce GTX 1650"), ("kuyruk", None))
        self.assertEqual(self.bul("gpu", "voodoo 3000", "NVIDIA GeForce GTX 1650"), ("kuyruk", None))  # başka parça yazılmış

    def test_yalniz_model_numarasi_tek_modelse_eslesir(self):
        self.assertEqual(self.bul("gpu", "3060"), ("listede", "RTX 3060 12GB"))
        self.assertEqual(self.bul("gpu", "m330"), ("ekle", "R5 M330"))                 # MX330 değil
        self.assertEqual(self.bul("cpu", "9500"), ("listede", "Intel Core i5-9500"))

    def test_baska_seri_yazim_hatasi_sayilmaz(self):
        self.katalog["gpu"] = [k for k in self.katalog["gpu"] if k["ad"] != "R5 M330"]
        self.katalog["bilinen"]["gpu"].append("r7m360")   # "M" bilinen bir seri eki
        self.e = PI.Eslestirici(self.parcalar, self.katalog)
        self.assertEqual(self.bul("gpu", "m330"), ("kuyruk", None))

    def test_iki_hata_yalniz_uzun_adda_ve_tek_rakamda(self):
        self.assertEqual(self.bul("cpu", "ryzn 5 560"), ("listede", "AMD Ryzen 5 5600"))   # 8 karakter: 2 hata olabilir
        self.assertEqual(self.bul("gpu", "gtx 1770"), ("kuyruk", None))                    # iki rakamı farklı
        self.assertEqual(self.bul("cpu", "ryzen 5 9900"), ("kuyruk", None))


class AmdAdlari(unittest.TestCase):
    """AMD işlemcinin Windows adı (data/amd_adlari.json): "w/ Radeon 780M Graphics", "Eight-Core Processor" ..."""

    @classmethod
    def setUpClass(cls):
        cls.parcalar, cls.katalog = oku("yayin", "parcalar.json"), oku("data", "parca_katalogu.json")

    def test_amd_adlari_uretilir(self):
        """Uygulamanın atamadığı ek, doğrulanmış tablodan (data/amd_adlari.json) üretilir; tabloda olmayana ad uydurulmaz"""
        A = G.parca_uret.amd_adlari
        self.assertEqual(A("AMD Ryzen 7 7840HS"),
                         ["AMD Ryzen 7 7840HS w/ Radeon 780M", "AMD Ryzen 7 7840HS w/ Radeon 780M Graphics"])
        self.assertEqual(A("AMD Ryzen AI 9 HX 370"),
                         ["AMD Ryzen AI 9 HX 370 w/ Radeon 890M", "AMD Ryzen AI 9 HX 370 w/ Radeon 890M Graphics"])
        self.assertEqual(A("AMD FX-8350"), ["AMD FX-8350 Eight-Core Processor"])
        self.assertEqual(A("AMD A8-7600"), ["AMD A8-7600 Radeon R7, 10 Compute Cores 4C+6G"])
        self.assertEqual(A("AMD A8-3870K"), ["AMD A8-3870 APU with Radeon HD Graphics"])     # Windows "K" yazmıyor
        for ad in ("AMD Ryzen 5 5600", "AMD Ryzen 7 7840HX", "AMD Ryzen 99 9999U", "Intel Core i5-9500"):
            self.assertEqual(A(ad), [])

    def test_sonradan_eklenen_amd_islemcinin_adi_kendiliginden_uretilir(self):
        """Katalogdan listeye giren işlemcide elle iş yok: Windows adları eskiAdlar'a kendiliğinden girer"""
        katalogda = ["AMD Ryzen 7 8745HS", "AMD FX-8300", "AMD A10-5800K"]
        with mock.patch.object(G.parca_uret, "yeni_parcalar", return_value={"gpu": [], "cpu": []}):
            once = G.parca_uret.eski_adlar([], [cpu("AMD Ryzen 5 5600"), cpu("Intel Core i5-9500")])
            sonra = G.parca_uret.eski_adlar([], [cpu("AMD Ryzen 5 5600"), cpu("Intel Core i5-9500"), *map(cpu, katalogda)])
        self.assertEqual(once, G.parca_uret.ESKI_ADLAR)
        self.assertEqual({a: b for a, b in sonra.items() if a not in once},
                         {"AMD Ryzen 7 8745HS w/ Radeon 780M Graphics": "AMD Ryzen 7 8745HS",
                          "AMD Ryzen 7 8745HS w/ Radeon 780M": "AMD Ryzen 7 8745HS",
                          "AMD FX-8300 Eight-Core Processor": "AMD FX-8300",
                          "AMD A10-5800K APU with Radeon HD Graphics": "AMD A10-5800K"})

    @staticmethod
    def elle_eksik(cpular, yeni):
        """Windows adı eksik işlemcilerden parça isteğiyle (otomatik) eklenmemiş olanlar"""
        oto = {p["ad"] for p in yeni if p.get("katalog")}
        return [ad for ad in PI.windows_adi_eksik(cpular) if ad not in oto]

    def test_ekli_ad_bildiren_her_islemcinin_adi_var(self):
        """Ekli ad bildiren ailelerden listeye giren işlemcinin adı tabloda olmalı; yoksa uygulama onu tanımaz. Parça
        isteğiyle otomatik eklenen testi kırmızı yapmaz: data/rapor/parca_istegi.json "windows_adi_eksik"te listelenir."""
        self.assertEqual(self.elle_eksik(self.parcalar["cpu"], oku("data", "yeni_parcalar.json")["cpu"]), [])
        self.assertGreater(sum(1 for c in self.parcalar["cpu"] if PI.EKLI_AD.search(c["ad"])), 50)

    def test_yalniz_otomatik_eklenenin_eksik_adi_hos_gorulur(self):
        adlar = ["AMD A8-9999K", "AMD FX-9999", "AMD Athlon X4 999", "AMD Ryzen AI 9 999", "AMD Ryzen 5 7949HS"]
        tanidik = ["AMD FX-8350", "AMD Ryzen 5 5600", "Intel Core i5-9500"]     # adı tabloda ya da ek bildirmiyor
        cpular = [cpu(a) for a in (*adlar, *tanidik)]
        self.assertEqual(PI.windows_adi_eksik(cpular), adlar)
        self.assertEqual(self.elle_eksik(cpular, []), adlar)
        elle = [{"ad": a} for a in adlar]                                       # yeni_parcalar.json'a elle yazılan
        self.assertEqual(self.elle_eksik(cpular, elle), adlar)
        self.assertEqual(self.elle_eksik(cpular, [{**elle[0], "katalog": True}, *elle[1:]]), adlar[1:])

    def test_kendiliginden_eklenebilen_ryzenin_adi_var(self):
        """Aynı kural katalogda: istenince listeye girecek Ryzen'in ekli adı da şimdiden tabloda olmalı"""
        aile = re.compile(r"Ryzen AI |Ryzen \d (PRO )?(7\d4\d(U|HS?)|8[2-9]\d\dGE?|8\d4\d(U|HS?)|(H )?2\d\d|[12]\d00X?)$")
        adlar = [c["ad"] for c in self.katalog["cpu"] if aile.search(c["ad"]) and not c.get("onay")]
        self.assertEqual([ad for ad in adlar if not G.parca_uret.amd_adlari(ad)], [])

    def test_istekte_algilanan_amd_adi_taninir(self):
        """Uygulamanın bildirdiği "w/ Radeon 780M Graphics" ekli ad, listede de katalogda da doğru işlemciyi bulur"""
        e = PI.Eslestirici(self.parcalar, self.katalog)
        for ad, dogru in (("AMD Ryzen 7 7840HS w/ Radeon 780M Graphics", "AMD Ryzen 7 7840HS"),
                          ("AMD Ryzen 7 8745HS w/ Radeon 780M Graphics", "AMD Ryzen 7 8745HS"),
                          ("AMD Ryzen 7 260 w/ Radeon 780M Graphics", "AMD Ryzen 7 260"),
                          ("AMD FX(tm)-8350 Eight-Core Processor", "AMD FX-8350"),
                          ("AMD A10-7850K Radeon R7, 12 Compute Cores 4C+8G", "AMD A10-7850K")):
            bulunan = e.kesin("cpu", PI.sade(ad, "cpu"))
            self.assertEqual(bulunan, {PI.sade(dogru, "cpu")}, ad)

    def test_uretilen_ad_yazim_hatasi_kuralini_degistirmez(self):
        """Tabloda adı olmayan işlemcinin "w/" ekli adı eskisi gibi en yakın modele gider"""
        k = {"gpu": [], "cpu": [katalog_kaydi(cpu("AMD Ryzen 7 8745HS")), katalog_kaydi(cpu("AMD Ryzen 7 9999HS"))]}
        e = PI.Eslestirici({"gpu": [], "cpu": []}, k)
        self.assertEqual(e.bul("cpu", PI.sade("AMD Ryzen 7 9999HS w/ Radeon 780M Graphics", "cpu"), False)[1]["ad"],
                         "AMD Ryzen 7 9999HS")

    def test_tablo_tutarli(self):
        """Her ad tek işlemciye gider ve işlemci listede ya da katalogda vardır"""
        t = oku("data", "amd_adlari.json")
        adlar = [a for l in G.parca_uret.AMD_ADLARI.values() for a in l]
        self.assertEqual(len(adlar), len(set(adlar)))
        var = {p["ad"] for p in (*self.parcalar["cpu"], *self.katalog["cpu"])}
        self.assertEqual(set(G.parca_uret.AMD_ADLARI) - var, set())
        self.assertFalse(var & set(adlar))
        self.assertTrue(t["aciklama"] and all(k.startswith("https://") for k in t["kaynaklar"]))


class GercekVeri(unittest.TestCase):
    """Yayındaki liste ve gerçek katalog"""

    @classmethod
    def setUpClass(cls):
        cls.parcalar, cls.katalog = oku("yayin", "parcalar.json"), oku("data", "parca_katalogu.json")
        cls.e = PI.Eslestirici(cls.parcalar, cls.katalog)

    def bul(self, tur, metin):
        s, p = self.e.bul(tur, PI.sade(metin, tur), PI.laptop_mu(metin))
        return s, p and p["ad"]

    def test_istenen_alti_parca(self):
        """25.12.2026'da istenen parçalar ya listede ya da (kaynakları uyuşmadığı için) katalogda onay bekliyor"""
        onay = {p["ad"] for t in ("gpu", "cpu") for p in self.katalog[t] if p.get("onay")}
        for tur, metin, ad in (("gpu", "NVIDIA GeForce 210", "GT 210"), ("gpu", "210", "GT 210"),
                               ("gpu", "NVIDIA GeForce GT 420", "GT 420"), ("gpu", "NVIDIA GeForce 9500 GT", "9500 GT"),
                               ("gpu", "AMD Radeon R5 M330", "R5 M330"), ("gpu", "r5 m330", "R5 M330"), ("gpu", "M330", "R5 M330"),
                               ("cpu", "AMD Ryzen 5 7500X3D 6-Core Processor", "AMD Ryzen 5 7500X3D"),
                               ("cpu", "AMD 3020e with Radeon Graphics", "AMD 3020e")):
            self.assertEqual(self.bul(tur, metin), ("kuyruk", None) if ad in onay else ("listede", ad), metin)
        self.assertFalse(onay & {"GT 210", "AMD Ryzen 5 7500X3D"})

    def test_eposta_ile_istenen_alti_parca(self):
        """26.12.2026'da onaylanan parçalar katalogdaki puanlarıyla listede, laptop kartının Windows adı eskiAdlar'da"""
        for tur, metin, ad, puan, laptop in (
                ("cpu", "AMD A8-7650K Radeon R7, 10 Compute Cores 4C+6G", "AMD A8-7650K", 16, False),
                ("cpu", "AMD Ryzen 7 170 with Radeon Graphics", "AMD Ryzen 7 170", 81, True),
                ("cpu", "AMD Ryzen 7 7445HS", "AMD Ryzen 7 7445HS", 81, True),
                ("cpu", "Intel(R) Core(TM) i5-3337U CPU @ 1.80GHz", "Intel Core i5-3337U", 21, True),
                ("cpu", "Intel(R) Core(TM) i3-5005U CPU @ 2.00GHz", "Intel Core i3-5005U", 18, True),
                ("gpu", "AMD Radeon HD 7670M", "HD 7670M", 3.5, True)):
            self.assertEqual(self.bul(tur, metin), ("listede", ad), metin)
            p = next(p for p in self.parcalar[tur] if p["ad"] == ad)
            self.assertEqual((p["puan"], p["laptop"]), (puan, laptop), ad)
            self.assertNotIn(ad, [k["ad"] for k in self.katalog[tur]])
        self.assertEqual(self.parcalar["eskiAdlar"]["Radeon HD 7670M"], "HD 7670M")

    def test_geforce_820m_listede_radeon_820m_ayri(self):
        """26.12.2026'da onaylandı. Windows adında "Laptop" yok: uygulama kartı eskiAdlar'dan bulur (840M gibi)"""
        p = {g["ad"]: g for g in self.parcalar["gpu"]}
        self.assertEqual([p["820M"][a] for a in ("marka", "puan", "vram", "laptop")], ["NVIDIA", 2.5, 2, True])
        self.assertEqual([p["Radeon 820M"][a] for a in ("marka", "dahili")], ["AMD", True])   # puanı ölçümle değişebilir
        eski = self.parcalar["eskiAdlar"]
        self.assertEqual([eski.get(a) for a in ("NVIDIA GeForce 820M", "GeForce GT 820M")], ["820M", "820M"])
        self.assertNotIn("820M", [b for a, b in eski.items() if "radeon" in a.lower()])
        self.assertFalse([k["ad"] for k in self.katalog["gpu"] if PI.sade(k["ad"], "gpu") in ("820m", "gt820m")])
        # Bekleyen istek karşılanmış sayılır (sunucu markayı göndermez: "820m" iki kartın da adıdır, ikisi de listede)
        for metin in ("NVIDIA GeForce 820M", "GeForce 820M Laptop", "820M", "AMD Radeon(TM) 820M Graphics"):
            self.assertEqual(self.bul("gpu", metin)[0], "listede", metin)
        self.assertEqual(self.bul("gpu", "NVIDIA GeForce GT 820M laptop"), ("listede", "820M"))

    def test_gt_620m_ve_eski_laptop_kartlari_listede(self):
        """31.12.2026'da onaylandı (yalnız Wikipedia hesabı ayrışıyordu). Liste burada üretilir: yayin/ günlük işte yenilenir"""
        with tempfile.TemporaryDirectory() as k, contextlib.redirect_stdout(io.StringIO()):
            G.parca_uret.yaz(k, os.path.join(k, "no.json"))
            parcalar = json.loads(icerik(os.path.join(k, "parcalar.json")).decode("utf-8"))
        liste, e = {g["ad"]: g for g in parcalar["gpu"]}, PI.Eslestirici(parcalar, self.katalog)
        kartlar = {"GT 620M": 2.5, "GT 525M": 2.5, "GT 540M": 2.5, "GT 630M": 2.5, "GT 635M": 3, "GT 640M": 3.5, "GT 645M": 3.5,
                   "GT 650M": 4, "GT 720M": 2.5, "GT 730M": 3, "GT 745M": 3.5, "710M": 2.5}
        self.assertFalse(set(kartlar) & {p["ad"] for p in self.katalog["gpu"]})
        for ad, puan in kartlar.items():
            with self.subTest(ad):
                self.assertEqual([liste[ad][a] for a in ("marka", "puan", "laptop")], ["NVIDIA", puan, True])
                self.assertEqual(parcalar["eskiAdlar"][f"NVIDIA GeForce {ad}"], ad)
                for metin in (f"NVIDIA GeForce {ad}", ad):
                    s, p = e.bul("gpu", PI.sade(metin, "gpu"), PI.laptop_mu(metin))
                    self.assertEqual((s, p and p["ad"]), ("listede", ad), metin)
                # Masaüstü kart ("GT 620") laptop kartına gitmez
                p = e.bul("gpu", PI.sade(f"NVIDIA GeForce {ad[:-1]}", "gpu"), False)[1]
                self.assertNotIn(p and p["ad"], kartlar)

    def test_yazim_hatalari(self):
        for tur, metin, model in (("gpu", "rtx 3006", "RTX 3060"), ("gpu", "rx 58o", "RX 580"),
                                  ("cpu", "ryzn 5 5600", "AMD Ryzen 5 5600")):
            s, ad = self.bul(tur, metin)
            self.assertEqual((s, PI.sade(ad, tur)), ("listede", PI.sade(model, tur)), metin)

    def test_uydurma_ve_belirsiz_adlar_kuyruga(self):
        for tur, metin in (("gpu", "gtx 1560"), ("cpu", "i5 14200f"), ("gpu", "süper kart 9999"), ("gpu", "rtx 6090"),
                           ("gpu", "gtx 2080"), ("cpu", "ryzen 5 9500"), ("cpu", "9500 GT"), ("gpu", "ekran kartım"),
                           ("gpu", "210m x"), ("cpu", "abcdefgh"), ("gpu", ""), ("cpu", "i5")):
            self.assertEqual(self.bul(tur, metin), ("kuyruk", None), metin)


    def test_listedeki_ve_katalogdaki_her_ad_kendisiyle_eslesir(self):
        for tur in ("gpu", "cpu"):
            # Aynı sadeleşmiş adın başka markası katalogdaysa ("820m") listedeki ad da belirsizdir
            markalar = {}
            for p in self.katalog[tur]:
                markalar.setdefault(PI.sade(p["ad"], tur), set()).add(p["marka"])
            for p in self.parcalar[tur]:
                s, b = self.e.bul(tur, PI.sade(p["ad"], tur), PI.laptop_mu(p["ad"]))
                if markalar.get(PI.sade(p["ad"], tur), set()) - {x["marka"] for x in self.parcalar[tur]
                                                                 if PI.sade(x["ad"], tur) == PI.sade(p["ad"], tur)}:
                    self.assertEqual((s, b), ("kuyruk", None), p["ad"])
                    continue
                self.assertEqual((s, PI.sade(b["ad"], tur)), ("listede", PI.sade(p["ad"], tur)), p["ad"])
            for p in self.katalog[tur]:
                s, b = self.e.bul(tur, PI.sade(p["ad"], tur), PI.laptop_mu(p["ad"]))
                self.assertEqual((s, b and b["ad"]), ("kuyruk", None) if p.get("onay") else ("ekle", p["ad"]), p["ad"])


class Katalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parcalar, cls.k = oku("yayin", "parcalar.json"), oku("data", "parca_katalogu.json")

    def test_alanlar_ve_puan_hesabi(self):
        for tur in ("gpu", "cpu"):
            self.assertGreater(len(self.k[tur]), 300)
            for p in self.k[tur]:
                with self.subTest(p["ad"]):
                    self.assertIn(p["marka"], ("NVIDIA", "AMD", "Intel"))
                    self.assertGreaterEqual(p["puan"], 0.5)
                    self.assertIsInstance(p["laptop"], bool)
                    self.assertIsInstance(p["eslesme"], list)
                    v = list(p["hesap"]["kaynaklar"].values())
                    self.assertTrue(v and p["hesap"]["komsular"])
                    # Puan, kaynakların tahmin aralığında (yuvarlama payıyla)
                    self.assertTrue(min(v) * 0.9 - 0.5 <= p["puan"] <= max(v) * 1.1 + 0.5, (p["puan"], v))
                    if not p.get("onay"):   # kendiliğinden eklenebilir: en az iki kaynak, en fazla %25 fark
                        # Aynı sitenin iki verisi ("Notebookcheck", "Notebookcheck (hız, çekirdek)") tek kaynak sayılır
                        self.assertGreaterEqual(len({a.split(" (")[0] for a in p["hesap"]["kaynaklar"]}), 2)
                        pay = [0.05 if x < 10 else 0.5 for x in (min(v), max(v))]   # (yazılan değerler yuvarlanmış)
                        self.assertLessEqual((max(v) - pay[1]) / (min(v) + pay[0]), 1.25)
                        self.assertNotIn("onay_nedeni", p)
                    else:
                        self.assertTrue(p["onay_nedeni"])
                    if tur == "gpu" and not p.get("dahili") and not p.get("onay"):
                        self.assertGreater(p["vram"], 0)

    def test_islemcinin_laptop_isareti_adiyla_uyusur(self):
        """Soneki kesin olan işlemciler: "HQ/HK/HX/U" laptop, Ryzen "G/GE" masaüstü"""
        for p in self.k["cpu"]:
            if re.search(r"Core i\d-\d{4,5}(H|HQ|HK|HX|U|UL|HL|EQ|UE|LE)$|Core \d \d{3}(U|UL|H|HL|HX)$|Ryzen \d (PRO )?\d{4}(U|H|HS|HX)$", p["ad"]):
                self.assertTrue(p["laptop"], p["ad"])
            elif re.search(r"Ryzen \d (PRO )?\d{4}(G|GE|X|XT)$|Core i\d-\d{4,5}(K|KF|KS|F|T|TE)$", p["ad"]):
                self.assertFalse(p["laptop"], p["ad"])

    def test_listedekinin_ayni_parcasi_kendiliginden_eklenmez(self):
        """Listedeki parçanın başka yazılışı ("Arc 140V" = "Arc 140V (Lunar Lake)") ikinci kez listeye girmesin"""
        for p in self.k["gpu"]:
            if p["ad"] in ("Arc 130V", "Arc 140V", "RX 8050S", "RX 8060S"):
                self.assertTrue(p.get("onay"), p["ad"])

    def test_listede_olan_parca_katalogda_yok_adlar_tekil(self):
        for tur in ("gpu", "cpu"):
            liste = {p["ad"].lower() for p in self.parcalar[tur]}
            adlar = [p["ad"].lower() for p in self.k[tur]]
            self.assertEqual(len(adlar), len(set(adlar)))
            self.assertFalse(liste & set(adlar))
            anahtar = [(PI.sade(p["ad"], tur), p["laptop"]) for p in self.k[tur]]
            self.assertEqual({a for a in anahtar if anahtar.count(a) > 1}, set())

    def test_istenen_aileler_var(self):
        adlar = " | ".join(p["ad"] for p in self.k["cpu"])
        for aile in ("Threadripper", "Celeron", "Pentium", "Athlon", "Core i3-4", "Core i5-2", "Core i7-3"):
            self.assertIn(aile, adlar)
        self.assertTrue(any(p.get("dahili") for p in self.k["gpu"]) and any(p["laptop"] for p in self.k["gpu"]))


class ListeyeEkleme(unittest.TestCase):
    """motor/parca_uret.py: katalogdan gelen (çoğu eski) parça listenin başına değil, gücüne göre yerine konur"""

    def test_sira(self):
        liste = [gpu("RTX 5090", 400), gpu("GTX 1650", 37), gpu("GT 710", 3), gpu("MX330", 13, laptop=True),
                 gpu("RX 550 2GB", 13, marka="AMD"), gpu("HD 4000", 2, marka="Intel", dahili=True)]
        yeni = [gpu("GT 420", 2.5, katalog=True), gpu("GTX 460 SE", 11, katalog=True), gpu("RTX 7000", 90),
                gpu("940M", 9, laptop=True, katalog=True), gpu("RTX 6000 X", 900, katalog=True)]
        adlar = [x["ad"] for x in G.parca_uret._yenileri_ekle(liste, yeni, True)]
        self.assertEqual(adlar, ["RTX 6000 X", "RTX 7000", "RTX 5090", "GTX 1650", "GTX 460 SE", "GT 710", "GT 420", "MX330",
                                 "940M", "RX 550 2GB", "HD 4000"])

    def test_otomatik_eklenen_parca_oyun_gereksinimlerini_degistirmez(self):
        """Bir kullanıcının isteğiyle eklenen eski parça, onu gereksinim metninde anan oyunların (ör. "i5-750", "GT 440")
        tahminini herkes için kaydırmasın; elle eklenen parça eskisi gibi gereksinim puanı da olur"""
        import parca_uret
        import parcalar as P
        for katalog, beklenen in ((True, (P.CPU["I5-750"], P.GPU["GT 440"])), (False, (77, (88, 1)))):
            ek = {"katalog": True} if katalog else {}
            yeni = {"gpu": [{**gpu("GT 440", 88), "vram": 1, "eslesme": ["GT 440"], **ek}],
                    "cpu": [{"ad": "Intel Core i5-750", "marka": "Intel", "puan": 77, "laptop": False, "eslesme": ["I5-750"], **ek}]}
            with mock.patch.dict(P.CPU), mock.patch.dict(P.GPU), mock.patch.object(parca_uret, "yeni_parcalar", lambda: yeni):
                P._uygulama_tablosunu_ekle()
                P._yeni_parcalari_ekle()
                self.assertEqual((P.CPU["I5-750"], P.GPU["GT 440"]), beklenen)

    def test_eski_adlar_oyun_gereksinimlerini_etkilemez(self):
        """Uygulama için üretilen Windows adları gereksinim eşleştirmesine hiç girmez"""
        import parca_uret
        import parcalar as P
        with mock.patch.dict(P.CPU), mock.patch.dict(P.GPU), \
                mock.patch.object(parca_uret, "eski_adlar", side_effect=AssertionError("eskiAdlar okundu")):
            once = dict(P.GPU), dict(P.CPU)
            P._uygulama_tablosunu_ekle()
            P._yeni_parcalari_ekle()
            self.assertEqual((P.GPU, P.CPU), once)
        for ad in oku("yayin", "parcalar.json")["eskiAdlar"]:
            if ad.startswith(("NVIDIA ", "AMD ", "Intel(R) ")):
                self.assertNotIn(ad.upper(), P.GPU)
                self.assertNotIn(ad.upper(), P.CPU)

    def test_laptop_kartinin_windows_adi_uretilir(self):
        g = [gpu("MX450", 20, laptop=True), gpu("RX 6600M", 80, marka="AMD", laptop=True),
             gpu("Arc A370M", 30, marka="Intel", laptop=True), gpu("Radeon 625", 4, marka="AMD", laptop=True),
             gpu("GTX 960M 4GB", 20, laptop=True), gpu("GTX 960M 2GB", 19, laptop=True),
             gpu("GTX 555M 3GB", 7, laptop=True), {**gpu("GTX 555M 1GB", 6, laptop=True), "yaygin": True},
             gpu("RTX 4060 Laptop", 100, laptop=True), gpu("GTX 1650", 37), gpu("Radeon 840M", 20, marka="AMD", dahili=True)]
        with mock.patch.object(G.parca_uret, "yeni_parcalar", return_value={"gpu": [], "cpu": []}):
            eski = G.parca_uret.eski_adlar(g)
        self.assertEqual({a: b for a, b in eski.items() if a not in G.parca_uret.ESKI_ADLAR},
                         {"NVIDIA GeForce MX450": "MX450", "AMD Radeon RX 6600M": "RX 6600M",
                          "Intel(R) Arc(TM) A370M Graphics": "Arc A370M", "AMD Radeon 625": "Radeon 625",
                          "NVIDIA GeForce GTX 555M": "GTX 555M 1GB"})
        self.assertEqual(eski["GTX 960M"], "GTX 960M 2GB")

    def test_windows_adi_eski_adlara_girer(self):
        """Laptop kartının Windows adında "Laptop" geçmez; uygulama onu eskiAdlar üzerinden bulur"""
        yeni = {"gpu": [gpu("GT 210", 0.5), gpu("R5 M330", 3, laptop=True, marka="AMD", watt=18, diger_adlar=["Radeon R5 M330"], eslesme=[]),
                        gpu("Radeon 620", 5, laptop=True, marka="AMD", watt=25, diger_adlar=["Radeon 620"], eslesme=[])],
                "cpu": [cpu("AMD 3020e", 18, laptop=True, diger_adlar=["AMD 3020e APU"], eslesme=[])]}
        with tempfile.TemporaryDirectory() as k, contextlib.redirect_stdout(io.StringIO()), \
                mock.patch.object(G.parca_uret, "yeni_parcalar", return_value=yeni):
            no = os.path.join(k, "no.json")
            with open(os.path.join(KOK, "data", "parca_no.json"), "rb") as a, open(no, "wb") as b:
                b.write(a.read())
            G.parca_uret.yaz(k, no)
            p = json.loads(icerik(os.path.join(k, "parcalar.json")).decode("utf-8"))
        self.assertEqual((p["eskiAdlar"]["Radeon R5 M330"], p["eskiAdlar"]["AMD 3020e APU"]), ("R5 M330", "AMD 3020e"))
        self.assertEqual(p["eskiAdlar"]["GeForce 210"], "GT 210")
        # Windows adı listedeki adla aynıysa da bulunmalı (uygulama laptop kartını addan değil eskiAdlar'dan bulur)
        self.assertEqual(p["eskiAdlar"]["AMD Radeon 620"], "Radeon 620")


class Akis(unittest.TestCase):
    """Supabase özeti -> liste, rapor ve sonuç bildirimi"""

    GIZLI = "benim cihazim ahmet 05321234567 rtx 9999 zxqwv"

    def setUp(self):
        self.klasor = tempfile.TemporaryDirectory()
        k = self.klasor.name
        os.makedirs(os.path.join(k, "data", "youtube"))
        os.makedirs(os.path.join(k, "yayin"))
        self.yol = lambda *a: os.path.join(k, *a)
        G.yaz(self.yol("yayin", "parcalar.json"), {
            "gpu": [{**gpu("RTX 3060 12GB", 100), "fk": 1.0}, {**gpu("GTX 1650", 37), "fk": 0.95}],
            "cpu": [cpu("AMD Ryzen 5 5600", 100)], "eskiAdlar": {}})
        G.yaz(self.yol("yayin", "surum.json"), {"surum": 1})
        G.yaz(self.yol("data", "yeni_parcalar.json"), {"aciklama": "x", "gpu": [], "cpu": [], "yoksay": []})
        G.yaz(self.yol("data", "karma_katsayilari.json"), {"kart": {"RTX 3060 12GB": 1.0, "GTX 1650": 0.95}, "oyun": {}})
        PI.katalog_yaz({"aciklama": "x", "gpu": [katalog_kaydi(gpu("GT 420", 2.5), eslesme=["GT 420"]),
                                                 katalog_kaydi(gpu("HD 630", 5, marka="Intel", dahili=True)),
                                                 katalog_kaydi(gpu("GT 430"), onay=True, onay_nedeni="tek kaynak")],
                        "cpu": [katalog_kaydi(cpu("AMD 3020e", 18, laptop=True))], "bilinen": {"gpu": [], "cpu": []}},
                       self.yol("data", "parca_katalogu.json"))
        self.uretilen = []

        def uret(kalibrasyon_sonra=False):
            self.uretilen.append(kalibrasyon_sonra)
            G.yaz(self.yol("yayin", "surum.json"), {"surum": 2})

        self.yamalar = [mock.patch.multiple(G, DATA=self.yol("data"), YAYIN=self.yol("yayin")),
                        mock.patch.object(G, "oyun_listesini_yaz", side_effect=uret)]
        for y in self.yamalar:
            y.start()
        self.gonderilen = []

    def tearDown(self):
        for y in self.yamalar:
            y.stop()
        self.klasor.cleanup()

    @staticmethod
    def satir(tur, metin, kisi=1, algilanan=""):
        """Sunucunun döndürdüğü satır: yalnız sadeleştirilmiş ad"""
        return {"tur": tur, "sade": PI.sade(metin, tur), "laptop": PI.laptop_mu(metin),
                "alg_sade": PI.sade(algilanan, tur), "alg_laptop": PI.laptop_mu(algilanan), "kisi": kisi}

    def calistir(self, satirlar, bugun="2026-12-26"):
        def supabase(fonksiyon, govde):
            if fonksiyon == "parca_istekleri_ozeti":
                return satirlar
            self.assertEqual(fonksiyon, "parca_sonuc_yaz")
            self.gonderilen.append(govde["p_sonuclar"])
            return len(govde["p_sonuclar"])

        cikti = io.StringIO()
        ozet = self.yol("ozet.md")
        with mock.patch.object(G, "_supabase_cagir", side_effect=supabase), \
                mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": ozet}), \
                contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(cikti):
            kod = PI.main(bugun)
        return kod, cikti.getvalue() + (icerik(ozet).decode("utf-8") if os.path.exists(ozet) else "")

    def test_markasi_belirsiz_istek_kimseyi_eklemez_kuyrukta_kalir(self):
        k = G.oku(self.yol("data", "parca_katalogu.json"), {})
        k["gpu"] += [katalog_kaydi(gpu("820M Laptop", 2.5, laptop=True), onay=True, onay_nedeni="kaynaklar ayrışıyor"),
                     katalog_kaydi(gpu("Radeon 820M", 11, marka="AMD", dahili=True))]
        PI.katalog_yaz(k, self.yol("data", "parca_katalogu.json"))
        self.calistir([self.satir("gpu", "NVIDIA GeForce 820M")])
        self.assertEqual(G.oku(self.yol("data", "yeni_parcalar.json"), {})["gpu"], [])
        self.assertEqual([x["sonuc"] for x in self.gonderilen[0]], ["kuyrukta"])
        self.assertEqual(G.oku(self.yol("data", "rapor", "parca_istegi.json"), {})["kuyrukta"], 1)

    def test_kesin_eslesme_listeye_tasinir(self):
        kod, cikti = self.calistir([self.satir("gpu", "GeForce GT 420", 2), self.satir("cpu", "AMD 3020e", 1)])
        self.assertEqual(kod, 0)
        y = G.oku(self.yol("data", "yeni_parcalar.json"), {})
        self.assertEqual([(p["ad"], p["puan"], p["eklenme"], p["katalog"]) for p in y["gpu"] + y["cpu"]],
                         [("GT 420", 2.5, "2026-12-26", True), ("AMD 3020e", 18, "2026-12-26", True)])
        self.assertTrue(all(p["kaynak"] and "hesap" not in p for p in y["gpu"] + y["cpu"]))
        k = G.oku(self.yol("data", "parca_katalogu.json"), {})
        self.assertEqual([p["ad"] for p in k["gpu"] + k["cpu"]], ["HD 630", "GT 430"])
        self.assertEqual(self.uretilen, [False, True])
        self.assertIn("GT 420", cikti)
        # Kart düzeltmesi (fk) günlük işe kadar geçici: sıra bozulmaz, sınır içinde
        self.assertIn("GT 420", G.oku(self.yol("data", "karma_katsayilari.json"), {})["kart"])
        # YouTube listesini yalnız YouTube işi yazar (iki iş aynı dosyayı yazıp push'ta çakışmasın)
        self.assertFalse(os.path.exists(self.yol("data", "youtube", "oncelikli_kartlar.json")))
        # Dosya elle düzenlenebilir kalsın: her parça tek satırda
        self.assertIn(b'\n  {"ad": "GT 420", ', icerik(self.yol("data", "yeni_parcalar.json")))
        self.assertEqual({(s["sade"], s["sonuc"]) for s in self.gonderilen[0]}, {("gt420", "eklendi"), ("3020e", "eklendi")})

    def test_windows_adi_bilinmeyen_otomatik_islemci_listelenir(self):
        """Eksik ad işi durdurmaz: raporda ve günlük özette görünür, adı tabloya yazılınca kendiliğinden düşer"""
        k = G.oku(self.yol("data", "parca_katalogu.json"), {})
        k["cpu"].append(katalog_kaydi(cpu("AMD A8-9999K", 14)))
        PI.katalog_yaz(k, self.yol("data", "parca_katalogu.json"))
        y = G.oku(self.yol("data", "yeni_parcalar.json"), {})
        y["cpu"].append(cpu("AMD FX-9999"))                          # elle eklenen: burada değil, testte yakalanır
        G.yaz(self.yol("data", "yeni_parcalar.json"), y)

        def rapor():
            return G.oku(self.yol("data", "rapor", "parca_istegi.json"), {})["windows_adi_eksik"]

        satir = "- Windows adı eksik (data/amd_adlari.json'a eklenmeli): AMD A8-9999K"
        kod, cikti = self.calistir([self.satir("cpu", "AMD A8-9999K"), self.satir("cpu", "AMD 3020e")])
        self.assertEqual((kod, rapor()), (0, ["AMD A8-9999K"]))
        self.assertIn(satir, cikti)
        os.remove(self.yol("ozet.md"))
        _, cikti = self.calistir([], "2026-12-27")                    # eklemesiz günde de unutulmaz
        self.assertEqual(rapor(), ["AMD A8-9999K"])
        self.assertIn(satir, cikti)
        os.remove(self.yol("ozet.md"))
        with mock.patch.dict(G.parca_uret.AMD_ADLARI, {"AMD A8-9999K": ["AMD A8-9999 APU with Radeon HD Graphics"]}):
            _, cikti = self.calistir([], "2026-12-28")
        self.assertEqual(rapor(), [])
        self.assertNotIn("Windows adı eksik", cikti)

    def test_dahili_grafik_eklenir(self):
        self.calistir([self.satir("gpu", "Intel HD Graphics 630")])
        self.assertEqual(G.oku(self.yol("data", "yeni_parcalar.json"), {})["gpu"][0]["ad"], "HD 630")

    def test_listede_olan_istek_yalniz_sayilir(self):
        kod, _ = self.calistir([self.satir("gpu", "rtx 3060", 3), self.satir("gpu", "rtx 3006", 1)])
        self.assertEqual((kod, self.uretilen), (0, []))
        r = G.oku(self.yol("data", "rapor", "parca_istegi.json"), {})
        self.assertEqual(r["arama_bulamadi"], [{"tur": "gpu", "ad": "RTX 3060 12GB", "kisi": 4}])
        self.assertEqual({s["sonuc"] for s in self.gonderilen[0]}, {"listede"})

    def test_yeni_eklenen_parcanin_eski_istegi_arama_hatasi_sayilmaz(self):
        self.calistir([self.satir("gpu", "gt 420", 2)])
        p = G.oku(self.yol("yayin", "parcalar.json"), {})
        p["gpu"].append(gpu("GT 420", 2.5))
        G.yaz(self.yol("yayin", "parcalar.json"), p)
        self.uretilen.clear()
        self.calistir([self.satir("gpu", "gt 420", 2)], "2026-12-27")
        self.assertEqual(self.uretilen, [])
        self.assertEqual(G.oku(self.yol("data", "rapor", "parca_istegi.json"), {})["arama_bulamadi"], [])
        self.assertEqual({s["sonuc"] for s in self.gonderilen[-1]}, {"eklendi"})

    def test_belirsiz_istek_kuyrukta_kalir_adi_hicbir_yere_yazilmaz(self):
        once = {y: icerik(y) for y in self.dosyalar()}
        kod, cikti = self.calistir([self.satir("gpu", "zxq 9999", 1), self.satir("gpu", "gt 430", 5)])
        self.assertEqual((kod, self.uretilen), (0, []))
        self.assertEqual({(s["sade"], s["sonuc"]) for s in self.gonderilen[0]}, {("zxq9999", "kuyrukta"), ("gt430", "kuyrukta")})
        r = G.oku(self.yol("data", "rapor", "parca_istegi.json"), {})
        self.assertEqual((r["kuyrukta"], r["arama_bulamadi"], r["eklenen"]), (2, [], []))
        self.assertIn("- Onay kuyruğunda: 2 ", cikti)
        self.assertIn("  - Katalogda var, onay bekliyor: 1\n  - Hiç benzeri yok: 1\n", cikti)
        self.assertNotIn("zxq", cikti.lower())
        for y in self.dosyalar():
            if once.get(y) != icerik(y):
                self.assertNotIn(b"zxq", icerik(y).lower(), y)

    def dosyalar(self):
        return [os.path.join(d, a) for d, _, adlar in os.walk(self.klasor.name) for a in adlar]

    def test_ham_metin_ve_cihaz_hicbir_dosyaya_ve_ciktiya_yazilmaz(self):
        """Sunucu bir gün ham metin ya da fazladan alan döndürse bile (ve hata çıksa bile) ad sızmaz"""
        kotu = [{"tur": "gpu", "sade": self.GIZLI, "metin": self.GIZLI, "cihaz": "11111111-2222-3333-4444-555555555555", "kisi": 1},
                {"tur": "gpu", "sade": {"a": self.GIZLI}, "kisi": "x"}, {"tur": self.GIZLI, "sade": "rtx3060", "kisi": 1}, None, 5]
        _, cikti = self.calistir(kotu)
        # Beklenmeyen hata: yalnız türü yazılır, metni yazılmaz
        with mock.patch.object(PI, "istekleri_isle", side_effect=ValueError(self.GIZLI)):
            kod, hata = self.calistir([self.satir("gpu", self.GIZLI)])
        self.assertEqual(kod, 1)
        self.assertIn("ValueError", hata)
        hepsi = cikti + hata + "".join(icerik(y).decode("utf-8") for y in self.dosyalar())
        for parca in ("ahmet", "0532", "zxqwv", "11111111"):
            self.assertNotIn(parca, hepsi)

    def test_supabase_yoksa_bir_sey_yapilmaz(self):
        with mock.patch.object(G, "_supabase_cagir", return_value=None), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(PI.main("2026-12-26"), 0)
        self.assertEqual(self.uretilen, [])
        self.assertFalse(os.path.exists(self.yol("data", "rapor", "parca_istegi.json")))

    def test_ayni_istek_yeniden_gelince_dosyalar_degismez(self):
        s = [self.satir("gpu", "rtx 3060", 3), self.satir("gpu", "zxq 9999", 1)]
        self.calistir(s)
        once = {y: icerik(y) for y in self.dosyalar() if not y.endswith("ozet.md")}
        self.calistir(s, "2026-12-27")
        self.assertEqual({y: icerik(y) for y in self.dosyalar() if not y.endswith("ozet.md")}, once)

    def test_bir_calistirmada_en_fazla_sinir_kadar_eklenir(self):
        with mock.patch.object(PI, "EN_FAZLA_EKLEME", 1):
            self.calistir([self.satir("gpu", "gt 420"), self.satir("cpu", "AMD 3020e")])
        y = G.oku(self.yol("data", "yeni_parcalar.json"), {})
        self.assertEqual(len(y["gpu"] + y["cpu"]), 1)
        self.assertEqual(len(self.gonderilen[0]), 1)   # sığmayan istek "bekliyor" kalır, sonraki çalıştırmada eklenir


class GizlilikKodu(unittest.TestCase):
    def test_yapay_zeka_servisi_ve_baska_adres_kullanilmaz(self):
        with open(os.path.join(KOK, "arac", "parca_istegi.py"), encoding="utf-8") as f:
            kod = f.read()
        for yasak in ("gemini", "generativelanguage", "openai", "deepl", "urllib.request", "http://", "https://", "traceback"):
            self.assertNotIn(yasak, kod.lower().replace("(gemini dahil)", ""))


class Workflow(unittest.TestCase):
    def test_ayri_adim_birinin_hatasi_otekini_durdurmaz(self):
        with open(os.path.join(KOK, ".github", "workflows", "oyun_istegi.yml"), encoding="utf-8") as f:
            w = f.read()
        adimlar = re.split(r"\n      - ", w.split("steps:")[1])
        oyun = next(a for a in adimlar if "python arac/oyun_istegi.py" in a)
        parca = next(a for a in adimlar if "python arac/parca_istegi.py" in a)
        kaydet = next(a for a in adimlar if "git add data yayin" in a)
        self.assertLess(adimlar.index(oyun), adimlar.index(parca))
        self.assertLess(adimlar.index(parca), adimlar.index(kaydet))
        # Oyun adımı hata verse de parça adımı, ikisinden biri hata verse de kaydetme adımı çalışır
        self.assertIn("if: ${{ !cancelled() }}", parca)
        self.assertIn("if: ${{ !cancelled() }}", kaydet)
        self.assertNotIn("GEMINI", w)
        self.assertNotIn("service_role", w)


if __name__ == "__main__":
    unittest.main()
