"""
İşlemci tavanı grafik ayarına göre değişir (uygulama 0.12.2+): Düşük 1,10 · Orta 1,05 · Yüksek 1,00 · Ultra 0,95.
  1. Kural: yalnız tavan çarpılır; kart tarafı, cezalar, 30 FPS tabanı ve FPS kilidi aynı; "kcAyar" geçerliyse kc yerine.
  2. Yayındaki bütün oyunlar, 5 bilgisayar: Düşük >= Orta >= Yüksek >= Ultra, Düşük ile Ultra aynı değil (kilit, 999 ve
     yuvarlama dışında); kcAyar'ı olmayan oyunda Yüksek birebir eskisi gibi.
  3. Kapı: site ve günlük denetimler, 0.12.2 iki mağazada da yayınlanana kadar yayındaki uygulamanın (eski) kuralıyla.
Dart ile eşitlik ve 0.12.1'in yeni veriyi okuması: site/test_fps_motoru.py. kcAyar'ın öğrenilmesi:
motor/test_topluluk_kalibrasyon.py. Ağa çıkmaz.  Kullanım:  python site/test_tavan_ayari.py
"""
import json
import math
import os
import shutil
import sys
import tempfile
import unittest
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(KOK, k) for k in ("site", "motor", "arac")]
import celiski  # noqa: E402
import fps_motoru as F  # noqa: E402
import geri_test as G  # noqa: E402
import kanit  # noqa: E402
import surum_duyurusu  # noqa: E402
import uret  # noqa: E402
import youtube_fps as Y  # noqa: E402

PCLER = [("UHD 620", "Intel Core i5-8250U", 8), ("GTX 1050 Ti", "Intel Core i5-8400", 16),
         ("GTX 1650", "Intel Core i5-10400F", 16), ("RTX 3060 12GB", "AMD Ryzen 5 5600", 16),
         ("RTX 4060", "AMD Ryzen 5 5600", 16)]
# Kart çok güçlü: dört ayarı da işlemci sınırlar. İşlemci 80 / önerilen 100 -> tavan 80
ISLEMCILI = {"id": 1, "ad": "x", "min": {"gpu": 5, "cpu": 10}, "oner": {"gpu": 10, "cpu": 100}}
GUCLU = F.pc_olustur({"puan": 500, "vram": 24}, {"puan": 80}, 32)


def yayin(ad):
    with open(os.path.join(KOK, "yayin", ad), encoding="utf-8") as f:
        return json.load(f)


def uygulama(android, windows):
    return {"sema": 1, "android": {"enAz": "0.8.0", "son": android}, "windows": {"enAz": "0.8.0", "son": windows}}


def kal(kc, **ek):
    return {"kalibrasyon": {"k": 1.0, "kc": kc, **ek}}


def fpsler(o, pc=GUCLU):
    return [F.tahmin(o, pc, a)[0] for a in F.AYAR_SIRA]


class Kural(unittest.TestCase):
    def test_islemci_sinirinda_dort_ayar(self):
        self.assertEqual(fpsler(ISLEMCILI), [88, 84, 80, 76])
        self.assertEqual({F.tahmin(ISLEMCILI, GUCLU, a)[1] for a in F.AYAR_SIRA}, {"cpu"})

    def test_kart_sinirinda_degismez(self):
        zayif = F.pc_olustur({"puan": 8, "vram": 24}, {"puan": 80}, 32)
        for a in ("orta", "yuksek", "ultra"):
            self.assertEqual(F.tahmin(ISLEMCILI, zayif, a), F.tahmin(*F.tavan_kurali([ISLEMCILI], False), zayif, a), a)
            self.assertEqual(F.tahmin(ISLEMCILI, zayif, a)[1], "gpu")

    def test_ek_ram_vram_ve_kilit_tavandan_sonra(self):
        o = {**ISLEMCILI, "ek": {"tum": 0.5}}
        self.assertEqual(fpsler(o), [44, 42, 40, 38])
        ramli = {**ISLEMCILI, "oner": {**ISLEMCILI["oner"], "ram": 64}}
        self.assertEqual(fpsler(ramli), [round(x * 0.97) for x in (88, 84, 80, 76)])
        self.assertEqual(fpsler({**ISLEMCILI, "fpsKilidi": 82}), [82, 82, 80, 76])

    def test_kcAyar_kc_nin_yerine(self):
        self.assertEqual(fpsler({**ISLEMCILI, **kal(1.5)}), [132, 126, 120, 114])
        self.assertEqual(fpsler({**ISLEMCILI, **kal(1.5, kcAyar=1.25)}), [110, 105, 100, 95])
        self.assertEqual(fpsler({**ISLEMCILI, **kal(1.5, kcAyar=1)}), [88, 84, 80, 76])

    def test_kcAyar_yok_bozuk_ya_da_sinir_disi_kc_ye_doner(self):
        beklenen = fpsler({**ISLEMCILI, **kal(1.5)})
        for bozuk in (None, "1.2", True, 0.99, 0, -1, 10.01, math.nan, math.inf, [], {}):
            o = {**ISLEMCILI, **kal(1.5, kcAyar=bozuk)}
            self.assertEqual(fpsler(o), beklenen, bozuk)
            self.assertEqual(F.kaynak(o), "kalibre", bozuk)          # nesnenin geri kalanı geçerli
        # Üst düzeyde okunmaz; kalibrasyonu bozuk nesnede de
        self.assertEqual(fpsler({**ISLEMCILI, "kcAyar": 1.2}), fpsler(ISLEMCILI))
        self.assertEqual(fpsler({**ISLEMCILI, "kalibrasyon": {"k": 1.0, "kcAyar": 1.2}}), fpsler(ISLEMCILI))

    def test_30_fps_tabani_yuksegi_degistirmez(self):
        """Taban (minimumu karşılayana Düşük'te en az 30) tavanın ayar çarpanı olmadan hesaplanır: yoksa Düşük'ün tavanı
        yükselince Orta, Yüksek ve Ultra düşerdi."""
        o = {**ISLEMCILI, "oner": {"gpu": 10, "cpu": 400}}       # tavan 80 x 100 / 400 = 20 -> taban 1,5
        self.assertEqual(fpsler(*F.tavan_kurali([o], False)), [30, 30, 30, 30])
        self.assertEqual(fpsler(o), [33, 32, 30, 29])            # 33 / 31,5 / 30 / 28,5

    def test_eski_kural_kopyayla(self):
        o = {**ISLEMCILI, **kal(1.5, kcAyar=1.25)}
        eski, = F.tavan_kurali([o], False)
        self.assertEqual(fpsler(eski), [120] * 4)                # kc, çarpansız (0.12.1 ve öncesi)
        self.assertEqual(fpsler(o), [110, 105, 100, 95])         # verilen kayıt değişmedi
        self.assertIs(F.tavan_kurali([o], True)[0], o)


class ButunOyunlar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.oyunlar, p = yayin("oyunlar.json"), yayin("parcalar.json")
        gpu, cpu = {g["ad"]: g for g in p["gpu"]}, {c["ad"]: c for c in p["cpu"]}
        cls.pcler = {f"{g} + {c}": F.pc_olustur(gpu[g], cpu[c], r) for g, c, r in PCLER}
        cls.fps = {ad: {o["id"]: fpsler(o, pc) for o in cls.oyunlar} for ad, pc in cls.pcler.items()}

    def test_ayar_dustukce_fps_dusmez(self):
        kotu = [(ad, i, f) for ad, d in self.fps.items() for i, f in d.items() if f != sorted(f, reverse=True)]
        self.assertEqual(kotu, [])

    def test_dusuk_ile_ultra_ayni_degil(self):
        """Aynı kalabilenler: ikisi de FPS kilidinde ya da 999 sınırında; 7 FPS'in altında %15 fark yuvarlanıp kaybolur"""
        kilit = {o["id"]: F._kilit_degeri(o) for o in self.oyunlar}
        kotu = [(ad, i, f) for ad, d in self.fps.items() for i, f in d.items()
                if f[0] == f[3] and f[0] not in (kilit[i], 999) and f[0] >= 7]
        self.assertEqual(kotu, [])

    def test_yuksek_yalniz_kcAyar_li_oyunda_degisebilir(self):
        # min.dahili'siz: eski kural onu da okumaz, burada yalnız tavanın farkına bakılır (site/test_dahili_grafik.py)
        oyunlar = [{**o, "min": {a: v for a, v in o["min"].items() if a != "dahili"}} for o in self.oyunlar]
        eskiler = F.tavan_kurali(oyunlar, False)
        ayarli = {o["id"] for o in self.oyunlar if "kcAyar" in (o.get("kalibrasyon") or {})}
        for ad, pc in self.pcler.items():
            degisen = {o["id"] for o, e in zip(oyunlar, eskiler) if F.tahmin(o, pc, "yuksek") != F.tahmin(e, pc, "yuksek")}
            self.assertLessEqual(degisen, ayarli, ad)


class Kapi(unittest.TestCase):
    """karma_acik gibi: yeni kural ancak 0.12.2 android ve windows'ta yayındayken; bilgi yoksa eski kural."""

    def test_surum_sarti(self):
        self.assertEqual(F.TAVAN_SURUMU, (0, 12, 2))
        for a, w, bekle in (("0.12.1", "0.12.1", False), ("0.12.2", "0.12.1", False), ("0.12.1", "0.12.2", False),
                            ("0.12.2", "0.12.2", True), ("0.13", "1.0.0", True), ("0.12", "0.12.2", False)):
            self.assertIs(surum_duyurusu.magazada(uygulama(a, w), F.TAVAN_SURUMU), bekle, (a, w))
        for bozuk in (None, {}, [], "x", {"android": {"son": "0.12.2"}}, uygulama("0.12.2", None), uygulama("x", "0.12.2")):
            self.assertIs(surum_duyurusu.magazada(bozuk, F.TAVAN_SURUMU), False, bozuk)

    def klasor(self, surum):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        oyunlar = [{**o, **kal(1.5, kcAyar=1.25)} if o["id"] == 1091500 else o for o in yayin("oyunlar.json")]
        for ad, veri in (("oyunlar.json", oyunlar), ("parcalar.json", yayin("parcalar.json")),
                         ("uygulama.json", uygulama(surum, surum))):
            with open(os.path.join(d, ad), "w", encoding="utf-8") as f:
                json.dump(veri, f)
        return d, {o["id"]: o for o in oyunlar}

    def test_site(self):
        for surum, acik in (("0.12.1", False), ("0.12.2", True)):
            d, ham = self.klasor(surum)
            s = uret.Site(os.path.join(tempfile.gettempdir(), "kaldirirmi_site_test_kullanilmaz"), d)
            pc = {**s.kart_bul("RTX 4060")["pc"], "cpu": 40}
            ayni_kalan = 0
            for o in s.oyunlar:
                bekle, = F.tavan_kurali([ham[o["id"]]], acik)
                self.assertEqual([F.tahmin(o, pc, a) for a in F.AYAR_SIRA], [F.tahmin(bekle, pc, a) for a in F.AYAR_SIRA], o["ad"])
                f = fpsler(o, pc)
                ayni_kalan += f[0] == f[3]
            self.assertEqual(ayni_kalan > 600, not acik, (surum, ayni_kalan))

    def yayinda(self, surum):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        yol = os.path.join(d, "uygulama.json")
        with open(yol, "w", encoding="utf-8") as f:
            json.dump(uygulama(surum, surum), f)
        return mock.patch.object(surum_duyurusu, "UYGULAMA", yol)

    PARCALAR = {"gpu": [{"ad": "G", "puan": 500, "vram": 24}], "cpu": [{"ad": "C", "puan": 80}]}

    def test_kanit_uzakligi(self):
        """Yayınlanan tahminden 1,5 kattan uzak test gizlenir: tahmin, yayındaki uygulamanın gösterdiği sayı olmalı"""
        test = {"oyun_id": 1, "gpu": "G", "cpu": "C", "ram": 32, "ayar": "dusuk", "cozunurluk": 1080, "fps": 125}
        oyun = dict(ISLEMCILI)
        for surum, bekle in (("0.12.1", 80), ("0.12.2", None)):    # 125 / 80 = 1,56 · 125 / 88 = 1,42
            with self.yayinda(surum):
                self.assertEqual(kanit.uzaklik_denetimi([oyun], self.PARCALAR)(test), bekle, surum)
        self.assertEqual(oyun, ISLEMCILI)                          # yayına yazılacak kayıt işaretlenmez

    def olcumler(self):
        def olcum(video, ayar, fps):
            return {"video": video, "bas": 5, "kanal": G.TK.REFERANS_KANAL, "oyun_id": 1, "gpu": "G", "cpu": "C", "ram": 32,
                    "cozunurluk": 1080, "ayar": ayar, "olcekleme": "kapali", "fg": False, "rt": False, "fps": float(fps),
                    "durum": "otomatik", "tarih": "2026-12-27", "model": "x"}
        return [olcum("a", "dusuk", 40), olcum("b", "ultra", 70)]

    def test_celiski_denetimi(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(G.TK, "elle_okumalar", lambda *a, **k: []):
            yol = os.path.join(d, "olcumler.json")
            with open(yol, "w", encoding="utf-8") as f:
                json.dump(self.olcumler(), f)
            for surum, tahmin in (("0.12.1", 80), ("0.12.2", 88)):
                with self.yayinda(surum), mock.patch.object(G, "OLCUMLER", yol):
                    sonuc = celiski.gunluk(os.path.join(d, "celiskiler.json"), [ISLEMCILI], self.PARCALAR)
                self.assertEqual([(x["video"], x["tahmin"]) for x in sonuc["celisen"]], [("a", tahmin)], surum)

    def test_guven_olcutleri(self):
        veri = G.Veri(self.olcumler(), [ISLEMCILI], self.PARCALAR, {})
        for surum, hata in (("0.12.1", 57.1), ("0.12.2", 64.3)):    # ortanca: 80 / 40 ve 80 / 70 · 88 / 40 ve 76 / 70
            with self.yayinda(surum):
                self.assertEqual(G.oyun_olcutleri(G.yayindaki(veri), {})[1]["hata"], hata, surum)
        self.assertEqual(G.oyun_olcutleri(veri, {})[1]["hata"], 64.3)    # rapor (geri_test.py): her zaman yeni kural

    def test_guven_olcutleri_yayindaki_kuralla_yazilir(self):
        for surum, bekle in (("0.12.1", [80] * 4), ("0.12.2", [88, 84, 80, 76])):
            veri, gorulen = G.Veri([], [ISLEMCILI], self.PARCALAR, {}), []
            with (self.yayinda(surum), tempfile.TemporaryDirectory() as d, mock.patch.object(G, "Veri", lambda: veri),
                  mock.patch.object(G, "oyun_olcutleri", lambda v: gorulen.append(v) or {})):
                G.olcutleri_yaz(os.path.join(d, "olcut.json"))
            self.assertEqual([fpsler(v.oyun[1]) for v in gorulen], [bekle], surum)

    def test_youtube_puan_onerisi(self):
        """Yalnız kartın sınırladığı ölçüm sayılır: Düşük'te kart 84 FPS, işlemci tavanı eski kuralda 80, yenide 88"""
        parcalar = {"gpu": [{"ad": "G", "puan": 8.8, "vram": 24}], "cpu": [{"ad": "C", "puan": 80}]}
        olcumler = [{**self.olcumler()[0], "video": f"v{i}", "kanal": "UCx", "fps": 126.0} for i in range(8)]
        for surum, bekle in (("0.12.1", []), ("0.12.2", ["G"])):
            with self.yayinda(surum):
                oneri = Y.puan_onerileri(olcumler, {"UCx"}, ["G"], [ISLEMCILI], parcalar)
            self.assertEqual([x["ad"] for x in oneri], bekle, surum)

    def test_youtube_hafif_oyunlar(self):
        o = {**ISLEMCILI, **kal(2, kcAyar=3)}                      # Yüksek: 160 / 240 FPS (hafif: 200 üstü)
        for surum, bekle in (("0.12.1", set()), ("0.12.2", {1})):
            with self.yayinda(surum):
                self.assertEqual(Y.hafif_oyunlar([o], self.PARCALAR), bekle, surum)


if __name__ == "__main__":
    unittest.main(verbosity=2)
