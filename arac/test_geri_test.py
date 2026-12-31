"""
arac/geri_test.py'nin kendisinin doğruluğu: parametreli motor varsayılan ayarlarla site/fps_motoru ile birebir
aynı mı, kalibrasyon topluluk_kalibrasyon ile aynı mı, sızıntı var mı, en küçük kareler bilinen çarpanları
buluyor mu, karar kuralı. Ağa çıkmaz.  Kullanım:  python arac/test_geri_test.py
"""
import copy
import functools
import json
import math
import os
import random
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geri_test as G  # noqa: E402

F, TK = G.F, G.TK


def olcum(oyun_id, video, bas, gpu, cpu, ayar, fps):
    """Sabit örnek ölçüm (data/youtube/olcumler.json biçimi): gerçek ölçümler her gün eklenir / yeniden okunur."""
    return {"video": video, "kanal": TK.REFERANS_KANAL, "bas": bas, "oyun_id": oyun_id, "gpu": gpu, "cpu": cpu,
            "ram": 32, "cozunurluk": 1080, "ayar": ayar, "olcekleme": "kapali", "olcekleyici": None, "fg": False,
            "rt": False, "dlss5": False, "kenar": "varsayilan", "fps": fps, "low1": None, "okuma": 7, "yayilim": 0.1,
            "durum": "otomatik", "tarih": "2026-12-18", "model": "x"}


# COD MW4: iki video birbirini kalibre eder
COD = [olcum(4435490, "6W4rd158bzQ", 68, "GTX 1650", "Intel Core i5-12600KF", "dusuk", 61.0),
       olcum(4435490, "jOq6PtpQU3g", 24, "RTX 4060", "Intel Core i5-12600KF", "ultra", 84.0)]
MINECRAFT = [olcum(-4, "xMXdS3s3hO8", 52, "RTX 3070", "AMD Ryzen 7 5800X3D", "yuksek", 746.0),
             olcum(-13, "ynXgLszi8rY", 742, "GTX 1080", "AMD Ryzen 9 5900X", "yuksek", 145.0),
             olcum(-13, "eHW2Iru_YjU", 1037, "RX 570 4GB", "AMD Ryzen 9 5900X", "yuksek", 62.0),
             olcum(-13, "J8YM0oMiF5o", 1226, "GTX 1050 Ti", "AMD Ryzen 9 5900X", "yuksek", 96.0),
             olcum(-13, "6JdLONjyeC4", 1665, "GTX 1060 6GB", "AMD Ryzen 9 5900X", "yuksek", 114.0),
             olcum(-13, "5bJpUNQzVtY", 199, "RX 6900 XT", "AMD Ryzen 9 5900X", "yuksek", 442.0)]


class Ortak(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.veri = G.Veri()
        cls.oyunlar = list(cls.veri.oyun.values())
        g, c = cls.veri.gpu, cls.veri.cpu
        cls.gpular = [g[a] for a in ("GTX 1650", "GTX 1060 6GB", "RTX 3060 12GB", "RTX 4060", "RTX 5070", "RTX 5090")]
        cls.gpular.append(next(x for x in g.values() if x.get("laptop") and x.get("watt")))
        cls.cpular = [c["AMD Ryzen 7 9800X3D"], c["Intel Core i5-12600KF"],
                      min(c.values(), key=lambda x: x["puan"])]


@functools.lru_cache(maxsize=1)
def rapor_metni():
    """Gerçek veriyle rapor (dakikalar sürer): içeriğine bakan testler aynı metni kullanır."""
    return G.rapor(G.Veri())


class MotorAyni(Ortak):
    def test_varsayilan_parametreler_site_motoruyla_birebir(self):
        farklar = []
        for gpu in self.gpular:
            for cpu in self.cpular:
                for ram in (8, 16):
                    pc = F.pc_olustur(gpu, cpu, ram, 60 if gpu.get("laptop") else None)
                    for o in self.oyunlar:
                        for ayar in F.AYAR_SIRA:
                            for coz in (1080, 1440):
                                if F._ham(o, pc, ayar, coz) != G.ham(o, pc, ayar, coz):
                                    farklar.append(("ham", o["id"], gpu["ad"], cpu["ad"], ram, ayar, coz))
                                for k, kc, *ek in ((None, None), (0.8, None), (1.0, 1.5, 1.2), (1.0, 1.5)):   # kc, kcAyar: işlemci tavanı
                                    ok = G.kayit(o, k, kc, *ek)
                                    if F._ham(ok, pc, ayar, coz) != G.ham(ok, pc, ayar, coz):
                                        farklar.append(("ham", o["id"], gpu["ad"], cpu["ad"], ram, ayar, coz, k, kc))
                                    if F.tahmin(ok, pc, ayar, coz) != G.tahmin(ok, pc, ayar, coz):
                                        farklar.append(("tahmin", o["id"], gpu["ad"], cpu["ad"], ram, ayar, coz, k, kc))
        if farklar:
            self.fail(f"{len(farklar)} fark, ilk 10: {farklar[:10]}")

    def test_eski_tavan_kurali_site_motoruyla_birebir(self):
        """0.12.1 ve öncesinin tavanı (F.tavan_kurali): günlük denetimler, 0.12.2 yayınlanana kadar"""
        pc = F.pc_olustur(self.gpular[3], self.cpular[2], 16)
        for o in F.tavan_kurali([G.kayit(o, 1.0, 1.5, 1.2) for o in self.oyunlar] + self.oyunlar, False):
            for ayar in F.AYAR_SIRA:
                self.assertEqual(F.tahmin(o, pc, ayar), G.tahmin(o, pc, ayar), (o["id"], ayar))

    def test_karma_ve_fk_site_motoruyla_birebir(self):
        """Karma (oyuna özel k + ayar çarpanları) ve kart düzeltmesi (fk) iki motorda da aynı uygulanır"""
        karma = {"k": 1.083, "ayar": {"dusuk": 1.325, "orta": 1.097, "yuksek": 1.05, "ultra": 0.839}}
        for gpu in self.gpular[:4]:
            pc = F.pc_olustur({**gpu, "fk": 1.13}, self.cpular[1], 16)
            for o in self.oyunlar[::7]:
                for ek in ({}, {"karma": karma}, {"k": 1.4, "karma": karma}, {"k": 1.4},
                           {"kalibrasyon": {"k": 1.2, "kc": 1.6}, "karma": karma}, {"karma": {**karma, "k": 0}}):
                    for ayar in F.AYAR_SIRA:
                        self.assertEqual(F._ham({**o, **ek}, pc, ayar, 1080), G.ham({**o, **ek}, pc, ayar, 1080), (o["id"], ek))
                        self.assertEqual(F.tahmin({**o, **ek}, pc, ayar), G.tahmin({**o, **ek}, pc, ayar), (o["id"], ek))

    def test_yumusak_minimum(self):
        """Yumuşak minimum hiçbir zaman sert minimumdan büyük değil; p büyüdükçe ona yaklaşır."""
        # Sabit işlemci: listeye daha zayıf bir işlemci eklenince dengeli (kart = işlemci) oyun kalmayabilir
        pc = F.pc_olustur(self.gpular[3], self.veri.cpu["Intel Core 2 Duo E8400"], 16)
        oranlar = {3: [], 60: []}
        for o in self.oyunlar:
            sert = G.ham(o, pc, "yuksek", 1080)[0]
            for p in oranlar:
                oranlar[p].append(G.ham(o, pc, "yuksek", 1080, {**G.VARSAYILAN, "p": p})[0] / sert)
        self.assertLessEqual(max(oranlar[3] + oranlar[60]), 1 + 1e-12)
        self.assertGreater(min(oranlar[60]), 0.98)
        self.assertLess(min(oranlar[3]), 0.85, "dengeli sistemde belirgin düşüş (tam dengede 2^(-1/3) = 0.79)")
        self.assertGreaterEqual(min(oranlar[3]), 2 ** (-1 / 3) - 1e-12)


class KalibrasyonAyni(Ortak):
    def test_kaynak_ve_katsayilar_uretimle_ayni(self):
        kanallar = G.kayitli_kanallar()
        with tempfile.TemporaryDirectory() as d:
            ayar = os.path.join(d, "ayar.json")
            with open(ayar, "w", encoding="utf-8") as f:
                json.dump({"kalibrasyona_kat": True, "kanallar": kanallar, "genis_arama": G.genis_ayari()}, f)
            gruplar = TK.youtube_gruplari(G.OLCUMLER, ayar)
        # Üretim: otomatik ölçümler + elle okumalar (geri test ikisini ayrı tutar)
        kaynak = G.kalibrasyon_kaynagi(self.veri.olcumler, haric=False, kanallar=kanallar) + G.elle_kaynagi(self.veri)
        self.assertEqual([(k["oyun_id"], k["gpu"], k["ayar"], k["fps"]) for k in kaynak],
                         [(g["oyun_id"], g["gpu"], g["ayar"], g["fps"]) for g in gruplar])
        parcalar = {"gpu": list(self.veri.gpu.values()), "cpu": list(self.veri.cpu.values()),
                    "eskiAdlar": self.veri.eski}
        oyunlar = TK.surumleri_kur(gruplar, self.oyunlar, parcalar, self.veri.elle)
        uretim = TK.katsayilari_hesapla(gruplar, oyunlar, parcalar, self.veri.elle)
        self.assertTrue(uretim)
        ks, kcs, kc_ayar = G.katsayilar_ve_tavanlar(self.veri, kaynak)
        self.assertEqual(ks, {int(a): v["k"] for a, v in uretim.items()})
        self.assertEqual(kcs, {int(a): v["kc"] for a, v in uretim.items() if "kc" in v})
        ana = set(self.veri.temel.values())      # Minecraft'ın kc'si "ek"e taşınır, kcAyar'ı yayına yazılmaz
        self.assertEqual(kc_ayar, {int(a): v["kcAyar"] for a, v in uretim.items() if "kcAyar" in v and int(a) not in ana})
        self.assertTrue(any(kc_ayar[a] != kcs[a] for a in kc_ayar))
        self.assertEqual(G.katsayilar(self.veri, kaynak), ks)

    def test_onaysiz_olcumler_uretimle_ayni(self):
        """"tahmine_kat" açıkken geniş aramanın ölçümleri geri testte de aynı oyunda k'ya girer, karmaya girmez; kapalıyken yok"""
        olculen = {k["oyun_id"] for k in self.veri.olcumler} | {k["oyun_id"] for k in TK.elle_okumalar([])}
        o = next(o for o in self.veri.oyun.values() if o["id"] not in olculen and "k" not in o and not o.get("fpsKilidi")
                 and not o.get("ek") and (o.get("oner") or {}).get("gpu", 0) > 60 and (o.get("oner") or {}).get("cpu", 0) < 80)
        cpu = "AMD Ryzen 7 9800X3D"
        ek = [{"video": f"onaysiz{i}", "kanal": f"UC{i}", "kanal_adi": f"Kanal {i}", "onaysiz": True, "durum": "kontrol",
               "okuma_onayi": "avg", "bas": 5, "oyun_id": o["id"], "gpu": gpu, "cpu": cpu, "ram": 16, "cozunurluk": 1080,
               "ayar": "yuksek", "olcekleme": "kapali", "fg": False, "rt": False,
               "fps": 1.2 * TK.gpu_tahmini(o, TK.pc_olustur(self.veri.gpu[gpu], self.veri.cpu[cpu], 16, None), "yuksek")[0]}
              for i, gpu in enumerate(("GTX 1650", "RTX 3060 12GB"))]
        olcumler = [k for k in self.veri.olcumler if not k.get("onaysiz")] + ek      # gerçek onaysız okumalar deneyi bozmasın
        veri = G.Veri(olcumler, list(self.veri.oyun.values()),
                      {"gpu": list(self.veri.gpu.values()), "cpu": list(self.veri.cpu.values()), "eskiAdlar": self.veri.eski}, self.veri.elle)
        for kat, beklenen in ((True, ["onaysiz0", "onaysiz1"]), (False, [])):
            with mock.patch.object(G, "genis_ayari", lambda: {"acik": True, "tahmine_kat": kat}):
                kaynak = G.kalibrasyon_kaynagi(olcumler) + G.elle_kaynagi(veri)
            self.assertEqual([k["video"] for k in kaynak if k.get("onaysiz")], beklenen)
            ks, _, _, m = G.karma_ogren(veri, kaynak)
            self.assertEqual((o["id"] in ks, o["id"] in m["oyun"]), (kat, False))
            if kat:
                self.assertEqual(m["kart"], G.karma_ogren(veri, [k for k in kaynak if not k.get("onaysiz")])[-1]["kart"])

    def test_surum_satirlari_uretimle_ayni(self):
        """Minecraft sürümleri: geri testin sabit ölçümlerle (MINECRAFT) kurduğu satır (ana oyunun k / kc'si + fark) ve
        kendi k / kc'si, yayını üreten kodunkiyle (topluluk_kalibrasyon + uygulama_verisi.temel_katsayilari) aynı."""
        import uygulama_verisi
        veri = G.Veri(MINECRAFT)
        kaynak = G.kalibrasyon_kaynagi(veri.olcumler)
        self.assertEqual(len(kaynak), len(MINECRAFT))
        ks, kcs, _ = G.katsayilar_ve_tavanlar(veri, kaynak)
        satirlar = G.surum_kayitlari(veri, kaynak)
        self.assertEqual(sorted(satirlar), [-13, -12, -11])
        gruplar = [{"oyun_id": k["oyun_id"], "gpu": k["gpu"], "gpu_watt": None, "cpu": k["cpu"], "ram": k["ram"],
                    "ayar": k["ayar"], "harita": "", "fps": k["fps"], "cihaz_sayisi": TK.YT_AGIRLIK,
                    "kaynak": "youtube", "video": k["video"], "bas": k["bas"]} for k in MINECRAFT]
        parcalar = {"gpu": list(veri.gpu.values()), "cpu": list(veri.cpu.values()), "eskiAdlar": veri.eski}
        oyunlar = list(veri.oyun.values())
        uretim = TK.katsayilari_hesapla(gruplar, TK.surumleri_kur(gruplar, oyunlar, parcalar, veri.elle), parcalar,
                                        veri.elle)
        ana = uretim["-4"]
        self.assertGreater(ana["kc"], 1)
        yayin = [{"id": -4, "kalibrasyon": {"k": ana["k"], "kc": ana["kc"]}}]
        yayin += [{"id": i, **({"ek": dict(veri.oyun[i]["ek"])} if veri.oyun[i].get("ek") else {})} for i in satirlar]
        uygulama_verisi.temel_katsayilari(yayin, veri.temel)
        yayin = {o["id"]: o for o in yayin}
        for i, o in satirlar.items():
            self.assertEqual(o.get("ek"), yayin[i].get("ek"), i)
            y = uretim.get(str(i)) or {}
            self.assertEqual((ks.get(i), kcs.get(i)), (y.get("k"), y.get("kc")), i)
        self.assertIn(-13, ks, "shader sayfasının kendi ölçümü var")

    def test_yayindaki_kalibrasyon_kullanilmaz(self):
        """Yayındaki "kalibrasyon" (k, kc) bu ölçümlerle hesaplandı: Veri onu atar (sızıntı yok); yeniden hesaplanır."""
        self.assertFalse([o for o in self.oyunlar if "kc" in o or "kalibrasyon" in o])
        v = G.Veri(self.veri.olcumler, [{**o, "kalibrasyon": {"k": 1.2, "kc": 3.0}} for o in self.oyunlar],
                   {"gpu": list(self.veri.gpu.values()), "cpu": list(self.veri.cpu.values())}, self.veri.elle)
        self.assertFalse([o for o in v.oyun.values() if "kalibrasyon" in o])

    def test_olcum_tavani_uretimle_ayni(self):
        for gpu, cpu in [(g, c) for g in self.gpular if not g.get("laptop") for c in self.cpular]:
            for o in self.oyunlar[:400]:
                a = G.olcum_tavani(o, F.pc_olustur(gpu, cpu, 16.0), "ultra", 1080)
                b = TK.olcum_tavani(o, TK.pc_olustur(gpu, cpu, 16, None), "ultra")
                if b is None:
                    self.assertIsNone(a, o["ad"])
                else:
                    self.assertAlmostEqual(a, b, places=9, msg=o["ad"])

    def test_kanal_dogrulamasi_uretimle_ayni(self):
        """İkinci bir kanal, referans ölçümlerinin kopyasıyla (x1.05: doğrulanır, x1.30: kontrol) ve elle
        sabitlemeyle: geri_test.kalibrasyon_kaynagi = topluluk_kalibrasyon.youtube_gruplari."""
        ref = [k for k in self.veri.olcumler if k.get("kanal") == TK.REFERANS_KANAL]
        for carpan, kanallar, girer in ((1.05, {}, True), (1.30, {}, False),
                                        (1.30, {"UCdiger": {"elle": "dogrulandi"}}, True),
                                        (1.05, {"UCdiger": {"elle": "kontrol"}}, False)):
            olcumler = self.veri.olcumler + [{**k, "kanal": "UCdiger", "video": "d-" + k["video"],
                                              "fps": round(float(k["fps"]) * carpan, 1)} for k in ref]
            with tempfile.TemporaryDirectory() as d:
                o, a = os.path.join(d, "olcumler.json"), os.path.join(d, "ayar.json")
                with open(o, "w", encoding="utf-8") as f:
                    json.dump(olcumler, f)
                with open(a, "w", encoding="utf-8") as f:
                    json.dump({"kalibrasyona_kat": True, "kanallar": kanallar}, f)
                gruplar = TK.youtube_gruplari(o, a)
            kaynak = G.kalibrasyon_kaynagi(olcumler, haric=False, kanallar=kanallar)
            self.assertEqual([(k["video"], k["bas"], k["fps"]) for k in kaynak],
                             [(g["video"], g["bas"], g["fps"]) for g in gruplar], (carpan, kanallar))
            self.assertEqual(any(k["video"].startswith("d-") for k in kaynak), girer, (carpan, kanallar))

    def test_motor_ailesi_ve_medyan_sizintisiz(self):
        self.assertEqual(G.motor_ailesi("Frostbite 3"), "Frostbite")
        self.assertEqual(G.motor_ailesi("Unreal Engine 5.4"), "Unreal Engine 5")
        self.assertEqual(G.motor_ailesi("Unreal Engine 4"), "Unreal Engine 4")
        self.assertEqual(G.motor_ailesi("CryEngine V"), "CryEngine V")
        self.assertIsNone(G.motor_ailesi(""))
        motorlar = {"1": "Frostbite 3", "2": "Frostbite", "3": "Frostbite 2", "4": "Frostbite", "5": "Unity"}
        ks = {1: 1.0, 2: 1.25, 3: 1.5, 4: 3.0, 5: 0.9}
        self.assertEqual(G.motor_medyanlari(ks, motorlar), {"Frostbite": (1.375, 4)})
        # Değerlendirilen oyun kendi motor medyanına girmez; 3 oyunun altında motor yok sayılır
        self.assertEqual(G.motor_medyanlari(ks, motorlar, haric_oyun=4), {"Frostbite": (1.25, 3)})
        self.assertEqual(G.motor_medyanlari({1: 1.0, 2: 1.2}, motorlar), {})

    def test_motor_onseli_yalnizca_k_siz_olcumu_degistirir(self):
        secilen, _ = G.secim(self.veri)
        kaynak = G.kalibrasyon_kaynagi(self.veri.olcumler)
        oyunlar = sorted({s["oyun_id"] for s in secilen})
        motorlar = {str(o): "Test Engine" for o in oyunlar}
        motorlar.update({a: "Test Engine" for a in list(self.veri.elle)[:5]})
        taban, aday = G.motor_onseli(self.veri, secilen, kaynak, motorlar)
        self.assertEqual(len(taban), len(aday))
        for t, a in zip(taban, aday):
            if t["k"] is not None:
                self.assertIs(t, a)
            else:
                self.assertIn("motor", a)
                self.assertGreaterEqual(a["motor_oyun"], G.MOTOR_EN_AZ_OYUN)
        # Motor bilgisi yoksa hiçbir şey değişmez
        taban, aday = G.motor_onseli(self.veri, secilen, kaynak, {})
        self.assertEqual([t["tahmin"] for t in taban], [a["tahmin"] for a in aday])

    def test_rapor_kanal_kirilimi(self):
        metin = rapor_metni()
        self.assertIn("## Kanallar", metin)
        self.assertIn("dogrulandi (referans)", metin)
        self.assertIn("| Kanal: ", metin)

    def test_fps_kilidi_kurali_uretimle_ayni(self):
        """Kalibrasyon kaynağındaki oyunlara yapay FPS kilidi verilir (bazı ölçümler kilide dayanır, bazıları değil):
        geri_test.katsayilar = topluluk_kalibrasyon.katsayilari_hesapla ve dışlanan ölçüm sayısı aynı."""
        kaynak = G.kalibrasyon_kaynagi(self.veri.olcumler, haric=False)
        en_dusuk = {}
        for k in kaynak:
            en_dusuk[k["oyun_id"]] = min(en_dusuk.get(k["oyun_id"], math.inf), float(k["fps"]))
        kilitli = sorted(en_dusuk)[::2]                 # oyunların yarısında kilit = en düşük ölçüm (o ölçüm dışlanır)
        veri = copy.copy(self.veri)
        veri.oyun = {i: ({**o, "fpsKilidi": int(en_dusuk[i])} if i in kilitli else o) for i, o in self.veri.oyun.items()}
        gruplar = [{"oyun_id": k["oyun_id"], "gpu": k["gpu"], "gpu_watt": None, "cpu": k["cpu"],
                    "ram": k.get("ram") or 16, "ayar": k["ayar"], "harita": "", "fps": k["fps"],
                    "cihaz_sayisi": TK.YT_AGIRLIK, "kaynak": "youtube"} for k in kaynak]
        parcalar = {"gpu": list(self.veri.gpu.values()), "cpu": list(self.veri.cpu.values()),
                    "eskiAdlar": self.veri.eski}
        kilit = []
        oyunlar = TK.surumleri_kur(gruplar, list(veri.oyun.values()), parcalar, self.veri.elle)
        uretim = TK.katsayilari_hesapla(gruplar, oyunlar, parcalar, self.veri.elle, kilit_sinirli=kilit)
        self.assertGreaterEqual(len(kilit), len(kilitli))
        self.assertEqual(G.katsayilar(veri, kaynak), {int(a): v["k"] for a, v in uretim.items()})
        self.assertNotEqual(G.katsayilar(veri, kaynak), G.katsayilar(self.veri, kaynak), "kural hiçbir şeyi değiştirmedi")

    def test_cpu_yakinligi_uretimle_ayni(self):
        """geri_test.cpu_yakinligi = topluluk_kalibrasyon.cpu_yakinligi: bütün oyunlarda, zayıf / güçlü sistemde"""
        cpular = self.cpular + [self.veri.cpu["AMD Ryzen 5 3600"]]
        for gpu, cpu in [(g, c) for g in self.gpular if not g.get("laptop") for c in cpular]:
            for ayar in ("dusuk", "ultra"):
                for o in self.oyunlar:
                    a = G.cpu_yakinligi({**o, "k": None}, F.pc_olustur(gpu, cpu, 16.0), ayar, 1080)
                    b = TK.cpu_yakinligi(o, TK.pc_olustur(gpu, cpu, 16, None), ayar)
                    if b is None:
                        self.assertIsNone(a, o["ad"])
                    else:
                        self.assertAlmostEqual(a, b, places=9, msg=o["ad"])

    def test_yanlis_eslesen_videolar_dislanir(self):
        video = "jOq6PtpQU3g"
        veri = G.Veri(COD)
        self.assertTrue([k for k in G.kalibrasyon_kaynagi(veri.olcumler) if k["video"] == video])
        with mock.patch.dict(G.HARIC_VIDEO, {video: "yanlış oyun"}):
            self.assertFalse([k for k in G.kalibrasyon_kaynagi(veri.olcumler) if k["video"] == video])
            secilen, dislanan = G.secim(veri, kontrol=True)
            self.assertFalse([s for s in secilen if s["video"] == video])
            self.assertIn("yanlış oyun", [n for _, n in dislanan])


class Sizinti(Ortak):
    """Bir ölçümün kendi FPS'i (ve modda dışarıda kalanlar) kendi tahminini değiştirmemeli."""

    def veri_yap(self, olcumler):
        return G.Veri(olcumler, self.oyunlar, {"gpu": list(self.veri.gpu.values()),
                                               "cpu": list(self.veri.cpu.values())}, self.veri.elle)

    def tahminler(self, olcumler, mod, video=None):
        """{(video, bas): tahmin}; video verilirse yalnız o videonun ölçümleri hesaplanır (kalibrasyon yine bütün
        ölçümlerden)."""
        v = self.veri_yap(olcumler)
        secilen = [s for s in G.secim(v)[0] if video in (None, s["video"])]
        return {(s["video"], s["bas"]): s["tahmin"]
                for s in G.degerlendir(v, secilen, G.kalibrasyon_kaynagi(v.olcumler), mod)}

    def bozulmus(self, video, kat=3.0, olcumler=None):
        return [{**k, "fps": k["fps"] * kat} if k["video"] == video else k for k in olcumler or self.veri.olcumler]

    def sizintilar(self, videolar):
        """Her videonun FPS'leri 3 katına çıkarılınca o videonun kendi tahmini değişen ölçümler: [(mod, video, bas)].
        Bütün ölçümlerin tahmini bir kez, sonra her video için yalnız o videonun satırları hesaplanır (bütün geri
        testi video başına 6 kez yapmak 613 videoda saatler sürüyordu).
        Onaylı kanal listesi sabit tutulur: bir videoyu bozmak, az çakışmayla onaylı kanalın onayını düşürüp yüzlerce
        başka ölçümü çıkarabilir. O değişiklik başka ölçümlerden gelir, ölçümün kendi tahminine sızması değildir."""
        onayli = TK.dogrulanmis_kanallar(self.veri.olcumler, G.kayitli_kanallar())
        fark = []
        with mock.patch.object(TK, "dogrulanmis_kanallar", lambda *a, **k: onayli):
            for mod in ("video", "oyun", "yok"):
                once = {}
                for a, t in self.tahminler(self.veri.olcumler, mod).items():
                    once.setdefault(a[0], {})[a] = t
                for video in videolar:
                    sonra = self.tahminler(self.bozulmus(video), mod, video)
                    self.assertEqual(set(sonra), set(once.get(video, {})), video)
                    fark += [(mod, *a) for a in sonra if sonra[a] != once[video][a]]
        return fark

    def kaynak_videolari(self):
        return sorted({k["video"] for k in G.kalibrasyon_kaynagi(self.veri.olcumler)})

    def test_video_ve_oyun_modunda_kendi_olcumu_kullanilmaz(self):
        self.assertEqual(self.sizintilar(self.kaynak_videolari()), [])

    def test_denetim_bilerek_eklenen_sizintiyi_yakalar(self):
        """Ölçümün kendisi katsayıya katılırsa (dışarıda bırakma çalışmazsa) sizintilar() her modda bulmalı."""
        def sizdiran(veri, kaynak, s, mod, P, onbellek):
            if "hepsi" not in onbellek:
                onbellek["hepsi"] = G.katsayilar_ve_tavanlar(veri, kaynak, P)
            return tuple(x.get(s["oyun_id"]) for x in onbellek["hepsi"])
        videolar = self.kaynak_videolari()[::20]
        self.assertEqual(self.sizintilar(videolar), [])
        with mock.patch.object(G, "oyun_katsayisi", sizdiran):
            fark = self.sizintilar(videolar)
        for mod in ("video", "oyun", "yok"):
            bulunan = {v for m, v, _ in fark if m == mod}
            self.assertGreater(len(bulunan), len(videolar) / 2, mod)

    def test_video_modunda_ayni_oyunun_baska_videosu_kullanilir(self):
        # COD MW4: 6W4rd158bzQ (GTX 1650) ve jOq6PtpQU3g (RTX 4060) birbirini kalibre eder
        bozuk = self.bozulmus("6W4rd158bzQ", olcumler=COD)
        once, sonra = self.tahminler(COD, "video"), self.tahminler(bozuk, "video")
        self.assertNotEqual(once[("jOq6PtpQU3g", 24)], sonra[("jOq6PtpQU3g", 24)])
        once, sonra = self.tahminler(COD, "oyun"), self.tahminler(bozuk, "oyun")
        self.assertEqual(once[("jOq6PtpQU3g", 24)], sonra[("jOq6PtpQU3g", 24)], "oyun modunda aynı oyun kullanılmaz")


class Karma(Ortak):
    """Karma model (motor/karma_model.py) geri testte: video bazında 10 kat, her katta karma yeniden öğrenilir; bugünkü
    motor da aynı katlarda (adil karşılaştırma)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.secilen, _ = G.secim(cls.veri)
        cls.kaynak = G.kalibrasyon_kaynagi(cls.veri.olcumler)
        cls.bugun, cls.karma = G.karma_degerlendir(cls.veri, cls.secilen, cls.kaynak)

    def test_yayindaki_karma_ve_fk_kullanilmaz(self):
        """Yayındaki alanlar bu ölçümlerle öğrenildi: sızıntı olmasın diye Veri atar"""
        veri = G.Veri([], [{"id": 1, "ad": "x", "karma": {"k": 1}}], {"gpu": [{"ad": "G", "puan": 1, "fk": 1.2}]}, {})
        self.assertEqual((veri.oyun, veri.gpu), ({1: {"id": 1, "ad": "x"}}, {"G": {"ad": "G", "puan": 1}}))

    def test_egitim_satirlari_ve_model_uretimle_ayni(self):
        kanallar = G.kayitli_kanallar()
        gruplar = [{"oyun_id": k["oyun_id"], "gpu": k["gpu"], "gpu_watt": None, "cpu": k["cpu"], "ram": k.get("ram") or 16,
                    "ayar": k["ayar"], "harita": "", "fps": k["fps"], "cihaz_sayisi": TK.YT_AGIRLIK, "kaynak": "youtube",
                    "video": k["video"], "bas": k["bas"]}
                   for k in G.kalibrasyon_kaynagi(self.veri.olcumler, kanallar=kanallar)]
        parcalar = {"gpu": list(self.veri.gpu.values()), "cpu": list(self.veri.cpu.values()), "eskiAdlar": self.veri.eski}
        uretim = []
        sonuc = TK.katsayilari_hesapla(gruplar, TK.surumleri_kur(gruplar, self.oyunlar, parcalar, self.veri.elle), parcalar,
                                       self.veri.elle, karma_satirlari=uretim)
        geri = []
        G.katsayilar_ve_tavanlar(self.veri, self.kaynak, karma_satirlari=geri)
        self.assertGreater(len(geri), 500)
        self.assertEqual([{**s, "y": round(s["y"], 9)} for s in geri], [{**s, "y": round(s["y"], 9)} for s in uretim])
        m = G.karma_ogren(self.veri, self.kaynak)[-1]
        u = TK.karma_hesapla(uretim, sonuc, parcalar, self.veri.elle, self.veri.temel)
        self.assertEqual((m["kart"], {str(a): v for a, v in m["oyun"].items()}), (u["kart"], u["oyun"]))

    def test_katlar_video_bazinda_ve_kalici(self):
        katlar = {}
        for s in self.secilen:
            katlar.setdefault(s["video"], set()).add(G.video_kati(s["video"]))
        self.assertTrue(all(len(k) == 1 for k in katlar.values()))
        self.assertEqual(set.union(*katlar.values()), set(range(G.KAT)))
        self.assertEqual([G.video_kati(v) for v in ("HHvKIoDgYwA", "xMXdS3s3hO8")],
                         [G.video_kati(v) for v in ("HHvKIoDgYwA", "xMXdS3s3hO8")])

    def test_kendi_videosu_tahmini_etkilemez(self):
        """Bir videonun bütün ölçümleri 1,3 katına çıkarılınca o videonun iki tahmini de değişmez, hatası değişir"""
        # Kalibrasyona giren videolardan, sabit sırayla: onaysız kanalın videosu seçilirse bozulacak ölçüm olmaz
        video = max(sorted({k["video"] for k in self.kaynak}), key=lambda v: sum(s["video"] == v for s in self.secilen))
        kaynak = [{**k, "fps": k["fps"] * 1.3} if k["video"] == video else k for k in self.kaynak]
        self.assertNotEqual(kaynak, self.kaynak)
        parca = [s for s in self.secilen if s["video"] == video]
        for yeni, eski in zip(G.karma_degerlendir(self.veri, parca, kaynak), (self.bugun, self.karma)):
            self.assertEqual([s["tahmin"] for s in yeni], [s["tahmin"] for s in eski if s["video"] == video])

    def test_satirlar_ayni_sirada_ve_kurallar(self):
        for liste in (self.bugun, self.karma):
            self.assertEqual([(s["video"], s["bas"], s["ayar"]) for s in liste],
                             [(s["video"], s["bas"], s["ayar"]) for s in self.secilen])
        aile = set(self.veri.temel) | set(self.veri.temel.values())
        fark = 0
        for b, m in zip(self.bugun, self.karma):
            if m["oyun_id"] in aile:       # Minecraft ailesi: karma ve fk uygulanmaz
                self.assertEqual(b["tahmin"], m["tahmin"])
            fark += b["tahmin"] != m["tahmin"]
        self.assertGreater(fark, len(self.bugun) / 2)

    def test_rapor_bolumu(self):
        metin = "\n".join(G.karma_raporu(self.bugun, self.karma))
        for parca in ("Karma model", "| Bugünkü", "| Karma", "**Tümü**", "Ayar: ultra", "GPU sınıfı: ", ": laptop", "%95 aralık",
                      "Karar: "):
            self.assertIn(parca, metin)
        self.assertNotIn("Kanal:", metin)

    def test_karma_hata_olcutlerde(self):
        olcut = G.oyun_olcutleri(self.veri)
        for oid in (730, 1091500):
            hata = [abs(s["hata"]) for s in self.karma if s["oyun_id"] == oid]
            self.assertEqual(olcut[oid]["karma_hata"], round(G.statistics.median(hata), 1), oid)
        self.assertGreater(sum("karma_hata" in v for v in olcut.values()), 100)
        self.assertFalse([a for a in (-4, -13) if "karma_hata" in olcut.get(a, {})])


class GuvenOlcutleri(Ortak):
    """"Güven: Yüksek" kararının girdileri (data/guven_olcutleri.json): oyunun video dışarıda medyan hatası + video sayısı"""

    def test_raporun_video_moduyla_ayni(self):
        olcut = G.oyun_olcutleri(self.veri)
        secilen, _ = G.secim(self.veri)
        kaynak = G.kalibrasyon_kaynagi(self.veri.olcumler)
        for oid in (730, 1091500, 2357570):    # rapordaki (bütün kaynakla, yavaş) hesapla aynı hata
            satir = G.degerlendir(self.veri, [s for s in secilen if s["oyun_id"] == oid], kaynak, "video")
            if satir:
                self.assertEqual(olcut[oid]["hata"], round(G.ozet(satir)["medyan"], 1), oid)
        self.assertGreater(len(olcut), 100)

    def test_video_sayisi_yalniz_katsayiya_giren_olcumlerden(self):
        veri = G.Veri([olcum(1091500, v, b, "RTX 4060", "AMD Ryzen 7 9800X3D", ayar, fps) for v, b, ayar, fps in (
            ("v1", 10, "ultra", 80.0), ("v1", 90, "dusuk", 130.0), ("v2", 10, "yuksek", 95.0), ("v3", 10, "orta", 110.0))])
        ks = [k for k in G.kalibrasyon_kaynagi(veri.olcumler) if k["oyun_id"] == 1091500]
        videolar = sorted({k["video"] for k in ks})
        self.assertEqual(len(videolar), 3)
        kararlar = {f"{k['video']}@{k['bas']}": "cpu" if k["video"] == videolar[0] else "k" for k in ks}
        olcut = G.oyun_olcutleri(veri, kararlar)
        self.assertEqual(olcut[1091500]["video"], len(videolar) - 1)

    def test_dosyaya_yazilir(self):
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, "olcut.json")
            G.olcutleri_yaz(yol, {5: {"hata": 9.5, "video": 3}})
            with open(yol, encoding="utf-8") as f:
                self.assertEqual(json.load(f), {"5": {"hata": 9.5, "video": 3}})


class Carpanlar(Ortak):
    def sentetik(self, P_gercek, ayarlar, cozler=(1080,), video_sayisi=6, gurultu=0.0):
        rnd = random.Random(1)
        gpu, cpu = self.veri.gpu["GTX 1650"], self.veri.cpu["AMD Ryzen 7 9800X3D"]
        pc = F.pc_olustur(gpu, cpu, 32)
        oyunlar = [o for o in self.oyunlar if all(G.ham({**o, "k": None}, pc, a, c, P)[1] == "gpu"
                                                    for a in F.AYAR for c in (1080, 1440)
                                                    for P in (G.VARSAYILAN, P_gercek))][:video_sayisi]
        secilen = []
        for i, o in enumerate(oyunlar):
            etki = math.exp(rnd.uniform(-0.5, 0.5))          # oyun katsayısı / kart hatası: video etkisi
            for a in ayarlar:
                for c in cozler:
                    f = G.ham({**o, "k": None}, pc, a, c, P_gercek)[0] * etki * math.exp(rnd.gauss(0, gurultu))
                    secilen.append({"video": f"v{i}", "bas": len(secilen), "oyun_id": o["id"], "o": o, "g": gpu,
                                    "c": cpu, "ram": 32, "ayar": a, "coz": c, "fps": f})
        return secilen

    def test_bilinen_carpanlari_bulur(self):
        P = {**G.VARSAYILAN, "ayar": {"dusuk": 1.8, "orta": 1.3, "yuksek": 1.0, "ultra": 0.7},
             "coz": {1080: 1.0, 1440: 0.65}}
        ogrenilen, destek = G.carpan_ogren(self.sentetik(P, F.AYAR_SIRA, (1080, 1440)), ridge=1e-9)
        for t, d in G.PARAMETRE:
            self.assertAlmostEqual(ogrenilen[t][d], P[t][d], places=3, msg=(t, d))
        self.assertEqual(set(destek.values()), {6})

    def test_karsilastirmasi_olmayan_carpan_mevcut_kalir(self):
        P = {**G.VARSAYILAN, "ayar": {**F.AYAR, "orta": 1.4}}
        ogrenilen, destek = G.carpan_ogren(self.sentetik(P, ("orta", "yuksek")))
        self.assertGreater(ogrenilen["ayar"]["orta"], 1.3)
        self.assertEqual((ogrenilen["ayar"]["ultra"], ogrenilen["coz"][1440]), (0.83, 0.71))
        self.assertEqual(destek["ayar:ultra"], 0)

    def test_tek_olcumlu_video_carpan_ogretmez(self):
        P = {**G.VARSAYILAN, "ayar": {**F.AYAR, "ultra": 0.5}}
        tekli = [s for s in self.sentetik(P, ("ultra",))]
        self.assertEqual(G.carpan_ogren(tekli)[0]["ayar"]["ultra"], 0.83, "video etkisinden ayrılamaz")


class Olcutler(unittest.TestCase):
    def test_ozet(self):
        s = [{"hata": h, "oyun_id": 1} for h in (-10, 5, 30, -50)]
        o = G.ozet(s)
        self.assertEqual((o["n"], o["medyan"], o["ort"], o["yirmi"], o["egilim"]), (4, 20.0, 23.75, 50.0, -2.5))
        self.assertIsNone(G.ozet([]))

    def test_bootstrap_ve_karar(self):
        taban = [{"oyun_id": i % 5, "hata": 20.0} for i in range(40)]
        iyi = [{"oyun_id": i % 5, "hata": 10.0} for i in range(40)]
        self.assertEqual(G.bootstrap(taban, iyi), (-10.0, -10.0))
        self.assertIsNone(G.bootstrap(taban[:1], iyi[:1]))
        self.assertTrue(G.karar(29, 12, -5, -5, (-6, -4)).startswith("karar verilemez"))
        self.assertTrue(G.karar(40, 9, -5, -5, (-6, -4)).startswith("karar verilemez"))
        self.assertEqual(G.karar(40, 12, -5, -5, (-6, -4)), "KABUL")
        self.assertEqual(G.karar(40, 12, -5, -1, (-6, -4)), "ret", "iki modda da iyileşmeli")
        self.assertEqual(G.karar(40, 12, -5, -5, (-6, 0.5)), "ret", "aralık 0'ı içeriyorsa ret")

    def test_gpu_sinifi(self):
        self.assertEqual([G.gpu_sinifi({"puan": p}) for p in (37, 99, 100, 199, 200, 450)],
                         ["giriş (puan <100)"] * 2 + ["orta (100-200)"] * 2 + ["üst (≥200)"] * 2)


class ElleOkumalar(Ortak):
    """data/youtube/elle_okumalar.json: geri testin var olan ölçütlerine karışmaz, ayrı satırda raporlanır."""

    def test_kaynaga_secime_ve_olcutlere_karismaz(self):
        elle = {k["video"] for k in TK.elle_okumalar(self.veri.olcumler)}
        self.assertTrue(elle)
        self.assertFalse(elle & {k["video"] for k in G.kalibrasyon_kaynagi(self.veri.olcumler)})
        self.assertFalse(elle & {s["video"] for s in G.secim(self.veri)[0]})
        olcutler = G.oyun_olcutleri(self.veri)
        with mock.patch.object(TK, "elle_okumalar", lambda *a: []):
            self.assertEqual(G.oyun_olcutleri(self.veri), olcutler)

    def test_ayri_satir(self):
        n = len(TK.elle_okumalar(self.veri.olcumler))
        satirlar = G.elle_raporu(self.veri)
        self.assertIn(f"| Elle okumalar, karma | {n} |", "\n".join(satirlar))
        self.assertIn("\n".join(satirlar), rapor_metni())
        with mock.patch.object(TK, "elle_okumalar", lambda *a: []):
            self.assertEqual(G.elle_raporu(self.veri), [])


class Rapor(Ortak):
    def test_rapor_uretilir(self):
        r = rapor_metni()
        for parca in ("## Kalibrasyonsuz (yok)", "## Oyun dışarıda (oyun)", "## Video dışarıda (video)",
                      "GPU sınıfı", "Laptop / masaüstü", "Oyun kalibrasyonu", "a) yumuşak CPU tavanı, p=3",
                      "Karma model", "a) yumuşak CPU tavanı, p=8", "b) kademeli VRAM", "c) öğrenilen çarpanlar"):
            self.assertIn(parca, r)

    def test_yalniz_islemciye_takilan_olcumu_olan_oyunda_rapor_cokmez(self):
        """Ölçümleri yalnız işlemci tavanına takılan oyunun kc'si var, k'ya giren ölçümü yok. Ön bilgi ağırlığı 0
        adayında k'sı hesaplanamaz: sıfıra bölünmez, "yok" sayılır. Üretimdeki ağırlıkta k önceki gibi 1.0."""
        oyun = {"id": 999, "ad": "Örnek Oyun", "sira": 1, "agirlik": 50, "min": {"gpu": 40, "cpu": 40, "ram": 8},
                "oner": {"gpu": 90, "cpu": 70, "ram": 16}}
        islemci = [olcum(999, f"islemci{i}", 0, "RTX 5090", "Intel Core i5-9400F", "dusuk", 150.0) for i in (1, 2)]
        veri = copy.copy(self.veri)
        veri.oyun = {**self.veri.oyun, 999: oyun}
        veri.olcumler = COD + islemci
        kaynak = G.kalibrasyon_kaynagi(veri.olcumler)
        ks, kcs, _ = G.katsayilar_ve_tavanlar(veri, kaynak)
        self.assertEqual(ks[999], 1.0)
        self.assertGreater(kcs[999], 1.0)
        ks0, kcs0, _ = G.katsayilar_ve_tavanlar(veri, kaynak, {**G.VARSAYILAN, "on": 0})
        self.assertNotIn(999, ks0)
        self.assertIn(4435490, ks0)                  # k'ya giren ölçümü olan oyun etkilenmez
        self.assertEqual(kcs0, kcs)
        veri.olcumler = COD + islemci[:1]            # oyunun tek videosu dışarıda kalınca k'sı yok
        r = G.rapor(veri)
        self.assertIn("| ön bilgi ağırlığı 0 |", r)
        satir = next(s for s in r.splitlines() if s.startswith("| islemci1 |"))
        self.assertEqual(satir.split(" | ")[9], "yok")
        veri.olcumler = COD + islemci
        self.assertIn("| ön bilgi ağırlığı 0 |", G.rapor(veri))

    def test_cpu_turu_olcumler_geri_testten_ve_kalibrasyon_kaynagindan_dislanir(self):
        cpu_olcum = {"tur": "cpu", "grup": "v1:30", "video": "v1", "bas": 30, "oyun_id": 1091500,
                     "gpu": "RTX 4090", "cpu": "AMD Ryzen 5 5600", "cozunurluk": 1080, "ayar": "dusuk",
                     "olcekleme": "kapali", "fg": False, "rt": False, "fps": 180.0, "durum": "otomatik"}
        self.assertEqual(G.kalibrasyon_kaynagi([cpu_olcum]), [])
        sahte = G.Veri(olcumler=[cpu_olcum], oyunlar=list(self.veri.oyun.values()),
                       parcalar={"gpu": list(self.veri.gpu.values()), "cpu": list(self.veri.cpu.values())},
                       elle=self.veri.elle)
        secilen, dislanan = G.secim(sahte)
        self.assertEqual(secilen, [])
        self.assertEqual(dislanan[0][1], "CPU karşılaştırma ölçümü")


if __name__ == "__main__":
    unittest.main(verbosity=2)
