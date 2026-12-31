"""
Çözünürlük (uygulama 0.12.3+: 720p, 900p, 4K). Dart ile eşitlik bütün çözünürlüklerde test_fps_motoru.py'de; burada kurallar:
  * çarpanlar ve ekran belleği eki; işlemci tavanı değişmez; tabloda olmayan çözünürlük hata verir (1080p sayılmaz)
  * 1080p ve 1440p, 0.12.2'nin kuralıyla (0,71 ve 0,5 GB; öteki her şey 1080p) birebir aynı
  * bütün oyunlarda 720p >= 900p >= 1080p >= 1440p >= 4K
  * topluluk FPS'lerinden ve YouTube okumalarından kalibrasyona yeni çözünürlük girmez; site onları göstermez

Kullanım:  python site/test_cozunurluk.py
"""
import json
import os
import re
import sys
import unittest

BURASI = os.path.dirname(os.path.abspath(__file__))
KOK = os.path.dirname(BURASI)
sys.path.insert(0, BURASI)
sys.path.insert(0, os.path.join(KOK, "motor"))
import fps_motoru as F  # noqa: E402
import topluluk_kalibrasyon as TK  # noqa: E402

COZLER = (720, 900, 1080, 1440, 2160)
YENI = (720, 900, 2160)


def _oku(*yol):
    with open(os.path.join(KOK, *yol), encoding="utf-8") as f:
        return f.read()


def _pcler():
    p = json.loads(_oku("yayin", "parcalar.json"))
    gpu, cpu = ({x["ad"]: x for x in p[t]} for t in ("gpu", "cpu"))
    return [F.pc_olustur(gpu[g], cpu[c], ram, watt, tek) for g, c, ram, watt, tek in (
        ("UHD 620", "Intel Core i5-8250U", 8, None, False),
        ("Radeon Vega 8", "AMD Ryzen 5 5600", 16, None, True),
        ("GTX 1050 Ti", "Intel Core i5-4460", 8, None, False),
        ("RTX 3060 12GB", "AMD Ryzen 5 5600", 16, None, False),
        ("RTX 4060 Laptop", "AMD Ryzen 7 7735HS", 16, 60, False),
        ("RTX 5090", "AMD Ryzen 7 9800X3D", 32, None, False))]


class Kural(unittest.TestCase):
    KART = {"min": {"gpu": 100, "cpu": 1, "ram": 8}, "oner": {"gpu": 100, "cpu": 1, "ram": 8}}
    ISLEMCI = {"min": {"gpu": 5, "cpu": 10}, "oner": {"gpu": 10, "cpu": 100}}

    @staticmethod
    def pc(gpu, cpu=100.0, vram=24.0):
        return {"gpu": gpu, "cpu": cpu, "ram": 16.0, "vram": vram, "fk": 1.0}

    def test_carpanlar(self):
        self.assertEqual([F.tahmin(self.KART, self.pc(100.0), "yuksek", c)[0] for c in COZLER], [67, 55, 46, 33, 19])
        self.assertEqual({F.tahmin(self.ISLEMCI, self.pc(500.0, 50.0), "yuksek", c) for c in COZLER}, {(50, "cpu")})

    def test_ekran_bellegi_eki(self):
        o = {"min": {**self.KART["min"], "vram": 4}, "oner": {**self.KART["oner"], "vram": 8}}
        az = {v: [F._ham(o, self.pc(100.0, vram=v), "ultra", c)[2] for c in COZLER] for v in (8.0, 9.0, 9.5)}
        self.assertEqual(az, {8.0: [False, False, False, True, True], 9.0: [False] * 4 + [True], 9.5: [False] * 5})

    def test_bilinmeyen_cozunurluk_1080p_sayilmaz(self):
        for coz in (0, 768, 4320, None):
            with self.assertRaises(KeyError):
                F.tahmin(self.KART, self.pc(100.0), "yuksek", coz)


class ButunOyunlar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.oyunlar = json.loads(_oku("yayin", "oyunlar.json"))
        cls.pcler = _pcler()

    def test_1080p_ve_1440p_degismedi(self):
        yeni = {(i, n, a, c): F.tahmin(o, pc, a, c) for i, pc in enumerate(self.pcler)
                for n, o in enumerate(self.oyunlar) for a in F.AYAR_SIRA for c in (1080, 1440)}
        eski_carpan, eski_ek = F._coz_carpani, F._vram_eki
        try:   # 0.12.2'deki iki işlev, aynen
            F._coz_carpani = lambda coz: 0.71 if coz == 1440 else 1.0
            F._vram_eki = lambda coz: 0.5 if coz == 1440 else 0.0
            farklar = [k for k, v in yeni.items() if F.tahmin(self.oyunlar[k[1]], self.pcler[k[0]], k[2], k[3]) != v]
        finally:
            F._coz_carpani, F._vram_eki = eski_carpan, eski_ek
        self.assertGreater(len(yeni), 50000)
        self.assertEqual(farklar[:5], [])

    def test_sira(self):
        bozuk, kesin = [], 0
        for pc in self.pcler:
            for o in self.oyunlar:
                for a in F.AYAR_SIRA:
                    t = [F.tahmin(o, pc, a, c) for c in COZLER]
                    for (once, s1), (sonra, s2) in zip(t, t[1:]):
                        kilit = F._kilit_degeri(o)
                        kart = s1 == s2 == "gpu" and sonra >= 10 and once < 999 and once != kilit
                        kesin += kart
                        if once < sonra or (kart and once == sonra):
                            bozuk.append((o["ad"], a, [x[0] for x in t]))
        self.assertGreater(kesin, 20000)
        self.assertEqual(bozuk[:5], [])


class KalibrasyonVeSite(unittest.TestCase):
    def test_topluluk_ozetleri_yalniz_1080p(self):
        """Günlük işin okuduğu iki özet (kalibrasyon_ozeti, laptop_dogrulama_ozeti) sunucuda 1080p'ye süzülür. fps_ozeti2
        yalnız sunucuyu uyandırmak için çağrılır, cevabı okunmaz."""
        gunluk = _oku("arac", "gunluk.py")
        self.assertEqual(re.findall(r"fps_ozeti\w*|v1/fps_bildirimleri", gunluk), ["fps_ozeti2"])
        self.assertIn("fps_ozeti2", re.search(r"def supabase_uyandir\(\):.*?\n\n\n", gunluk, re.S).group(0))
        for dosya, ad in (("guncelleme_v3_v4_ve_koruma.sql", "kalibrasyon_ozeti"),
                          ("guncelleme_v5_laptop_dogrulama.sql", "laptop_dogrulama_ozeti")):
            self.assertIn(ad, gunluk)
            govde = re.search(rf"create or replace function public\.{ad}\(.*?\$\$(.*?)\$\$", _oku("sunucu", dosya), re.S)
            self.assertIn("x.cozunurluk = 1080", govde.group(1), ad)

    def test_youtube_okumasi_kalibrasyona_yalniz_1080p(self):
        okuma = {"cozunurluk": 1080, "olcekleme": "kapali", "fg": False, "rt": False, "ayar": "yuksek", "durum": "onayli",
                 "oyun_id": 730, "gpu": "RTX 3060 12GB"}
        self.assertTrue(TK._kosullar_uygun(okuma))
        for coz in YENI:
            self.assertFalse(TK._kosullar_uygun({**okuma, "cozunurluk": coz}), coz)

    def test_site_yeni_cozunurluk_gostermez(self):
        self.assertNotRegex(_oku("site", "uret.py"), r"\b(720|900)p|, (720|900|2160)\)")


if __name__ == "__main__":
    unittest.main(verbosity=2)
