"""
arac/yama_farki.py testleri: tarih ayrımı, silinmiş video, tek gruplu oyun, işlemci tavanı, kart markası, veri sızmaması.
YouTube'un yerine sahte cevap verilir; ağa çıkmaz.  Kullanım:  python arac/test_yama_farki.py
"""
import contextlib
import glob
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KOK, "arac"))
import yama_farki as Y  # noqa: E402

OYUN, YAMA = 1091500, "2023-09-21"
ONCE, SONRA = "2023-09-20T23:59:59Z", "2023-09-21T00:00:00Z"
PARCALAR = {"gpu": [{"ad": "N", "marka": "NVIDIA", "puan": 100, "vram": 12}, {"ad": "A", "marka": "AMD", "puan": 100, "vram": 12}],
            "cpu": [{"ad": "C", "puan": 100}, {"ad": "Zayıf", "puan": 1}]}
# gpu 100 = önerilen kart -> kart tarafı 59 FPS (Yüksek); işlemci tavanı 100 x 100 / 50 = 200
OYUNLAR = [{"id": OYUN, "ad": "Cyberpunk 2077", "min": {}, "oner": {"gpu": 100, "cpu": 50, "ram": 8, "vram": 4}, "k": 1.0}]


class YT:
    """youtube_fps.YouTube.detaylar'ın sahtesi: yalnız yayin'daki videolar gelir (öbürleri silinmiş)."""

    def __init__(self, yayin):
        self.yayin, self.birim, self.gruplar = yayin, 0, []

    def detaylar(self, ids):
        self.birim += 1
        self.gruplar.append(len(ids))
        return [{"id": i, "snippet": {"title": "GİZLİ BAŞLIK", "channelTitle": "GİZLİ KANAL", "publishedAt": self.yayin[i]}}
                for i in ids if i in self.yayin]


def olcum(video, fps, gpu="N", **ek):
    return {"video": video, "kanal": "UCgizli", "bas": 10, "oyun_id": OYUN, "gpu": gpu, "cpu": "C", "ram": 16, "cozunurluk": 1080,
            "ayar": "yuksek", "olcekleme": "kapali", "fps": float(fps), "durum": "otomatik", **ek}


def hesapla(olcumler, yayin, kararlar=None, yamalar=((OYUN, YAMA),)):
    kararlar = {f"{k['video']}@10": "k" for k in olcumler} if kararlar is None else kararlar
    return Y.hesapla(olcumler, kararlar, OYUNLAR, PARCALAR, YT(yayin), yamalar)


class Ayrim(unittest.TestCase):
    def test_yama_gunu_sonraya_girer_ve_ortanca_orani(self):
        s, = hesapla([olcum("a", 59), olcum("b", 118), olcum("c", 118), olcum("d", 118)],
                     {"a": ONCE, "b": ONCE, "c": SONRA, "d": "2026-01-01T00:00:00Z"})
        self.assertEqual((s["oyun_id"], s["yama"]), (OYUN, YAMA))
        self.assertEqual(s["once"], {"test": 2, "oran": 1.5})
        self.assertEqual(s["sonra"], {"test": 2, "oran": 2.0})
        self.assertEqual(s["fark"], 33.3)

    def test_marka_farki(self):
        s, = hesapla([olcum("a", 59), olcum("b", 118), olcum("c", 59, "A"), olcum("d", 59, "A")],
                     {"a": ONCE, "b": SONRA, "c": ONCE, "d": SONRA})
        self.assertEqual({m: x["fark"] for m, x in s["marka"].items()}, {"NVIDIA": 100.0, "AMD": 0.0})
        self.assertEqual((s["marka"]["AMD"]["once"], s["marka"]["AMD"]["sonra"]), (1, 1))

    def test_iki_yamali_oyun_her_tarihe_gore_ayrilir(self):
        yayin = {"a": "2025-01-01T00:00:00Z", "b": "2026-01-01T00:00:00Z", "c": "2026-12-01T00:00:00Z"}
        s = hesapla([olcum(v, 59) for v in yayin], yayin, yamalar=((OYUN, "2025-11-17"), (OYUN, "2026-08-20")))
        self.assertEqual([(x["once"]["test"], x["sonra"]["test"]) for x in s], [(1, 2), (2, 1)])

    def test_elli_videoda_bir_istek(self):
        yt = YT({f"v{i:02d}": ONCE for i in range(60)})
        k = [olcum(v, 59) for v in yt.yayin] + [olcum("v00", 59, bas=99)]
        Y.hesapla(k, {f"{x['video']}@{x['bas']}": "k" for x in k}, OYUNLAR, PARCALAR, yt, ((OYUN, YAMA),))
        self.assertEqual(yt.gruplar, [50, 10])


class Secim(unittest.TestCase):
    def test_yalniz_tahmine_katilan_otomatik_ve_onayli_olcum(self):
        k = [olcum("a", 59), olcum("b", 59, durum="onayli"), olcum("c", 59, durum="kontrol"), olcum("d", 59), olcum("e", 59),
             olcum("f", 59, oyun_id=570)]
        s, = hesapla(k, {x["video"]: ONCE for x in k}, {"a@10": "k", "b@10": "k", "c@10": "k", "d@10": "kanal", "f@10": "k"})
        self.assertEqual(s["once"]["test"], 2)

    def test_islemci_tavanindaki_olcum_ayri_sayilir(self):
        k = [olcum("a", 59), olcum("b", 230), olcum("c", 195), olcum("d", 2, cpu="Zayıf"), olcum("e", 59)]
        s, = hesapla(k, {"a": ONCE, "b": ONCE, "c": SONRA, "d": SONRA, "e": SONRA},
                     {"a@10": "k", "b@10": "kc", "c@10": "cpu", "d@10": "k", "e@10": "k"})
        self.assertEqual((s["once"]["test"], s["sonra"]["test"], s["fark"]), (1, 1, 0.0))
        self.assertEqual(s["islemci_tavani"], {"once": 1, "sonra": 2})


class Eksikler(unittest.TestCase):
    def test_silinmis_video_sayilir_ama_karsilastirmaya_girmez(self):
        s, = hesapla([olcum("a", 59), olcum("b", 59), olcum("silinmis", 590)], {"a": ONCE, "b": SONRA})
        self.assertEqual((s["once"]["test"], s["sonra"]["test"], s["tarihsiz"], s["fark"]), (1, 1, 1, 0.0))

    def test_tek_gruplu_oyunda_fark_yok(self):
        s, = hesapla([olcum("a", 59), olcum("b", 59)], {"a": SONRA, "b": SONRA})
        self.assertEqual((s["once"], s["sonra"]["test"], s["fark"]), ({"test": 0, "oran": None}, 2, None))
        self.assertIsNone(s["marka"]["NVIDIA"]["fark"])
        self.assertIn("| — |", Y.metin([s], {OYUN: "Cyberpunk 2077"}))

    def test_hic_olcumu_olmayan_oyun(self):
        s, = hesapla([], {})
        self.assertEqual((s["once"]["test"], s["sonra"]["test"], s["fark"], s["marka"]), (0, 0, None, {}))

    def test_cogu_gelmezse_sonuc_yazilmaz(self):
        with self.assertRaises(RuntimeError):
            hesapla([olcum(v, 59) for v in "abcde"], {"a": ONCE, "b": ONCE})


class Sizinti(unittest.TestCase):
    """YouTube kuralı: video kimliği, başlık, kanal ve yayın tarihi ne dosyaya ne loga yazılır."""
    GIZLI = ("vidGIZLI", "GİZLİ", "UCgizli", "2019-03-04", "2024-05-06", "ANAHTAR")

    def calistir(self, d, yt):
        yayin = os.path.join(d, "yayin")
        os.makedirs(yayin)
        for ad, veri in (("oyunlar.json", OYUNLAR), ("parcalar.json", PARCALAR)):
            with open(os.path.join(yayin, ad), "w", encoding="utf-8") as f:
                json.dump(veri, f)
        olcumler = [olcum("vidGIZLI1", 59), olcum("vidGIZLI2", 118)]
        cikti = io.StringIO()
        with mock.patch.dict(os.environ, {"YT_API_KEY": "ANAHTAR"}), mock.patch.object(Y.YF, "YouTube", lambda a: yt), \
                mock.patch.object(Y.kanit, "olcumleri_oku", lambda: olcumler), \
                mock.patch.object(Y.TK, "kararlari_oku", lambda: {f"{k['video']}@10": "k" for k in olcumler}), \
                contextlib.redirect_stdout(cikti), contextlib.redirect_stderr(cikti):
            try:
                Y.calistir(yayin, os.path.join(d, "rapor"))
            except SystemExit as e:
                cikti.write(str(e))
        dosyalar = {}
        for yol in glob.glob(os.path.join(d, "rapor", "*")):
            with open(yol, encoding="utf-8") as f:
                dosyalar[os.path.basename(yol)] = f.read()
        return cikti.getvalue(), dosyalar

    def test_dosyalar_ve_log_temiz(self):
        with tempfile.TemporaryDirectory() as d:
            log, dosyalar = self.calistir(d, YT({"vidGIZLI1": "2019-03-04T00:00:00Z", "vidGIZLI2": "2024-05-06T00:00:00Z"}))
        self.assertEqual(sorted(dosyalar), ["yama_farki.json", "yama_farki.md"])
        satir = json.loads(dosyalar["yama_farki.json"])["oyunlar"][0]
        self.assertEqual(set(satir), {"oyun_id", "yama", "once", "sonra", "fark", "marka", "islemci_tavani", "tarihsiz"})
        self.assertEqual((satir["once"]["test"], satir["sonra"]["test"], satir["fark"]), (1, 1, 100.0))
        for metin in (log, *dosyalar.values()):
            for g in self.GIZLI:
                self.assertNotIn(g, metin)

    def test_api_hatasi_adresi_loga_dusurmez(self):
        class Bozuk(YT):
            def detaylar(self, ids):
                raise Y.urllib.error.URLError(f"https://x/videos?id={','.join(ids)}&key=ANAHTAR")
        with tempfile.TemporaryDirectory() as d:
            log, dosyalar = self.calistir(d, Bozuk({}))
        self.assertIn("YouTube", log)
        self.assertEqual(dosyalar, {})
        for g in self.GIZLI:
            self.assertNotIn(g, log)


class Tanim(unittest.TestCase):
    def test_oyun_ve_tarihler(self):
        self.assertEqual(Y.YAMALAR, (
            (1091500, "2023-09-21"), (-3, "2025-08-07"), (1938090, "2022-11-16"), (1172470, "2025-03-25"),
            (1716740, "2023-11-20"), (578080, "2023-09-06"), (1643320, "2025-11-17"), (1643320, "2026-08-20"),
            (1285190, "2026-03-24"), (2479810, "2025-11-06"), (252490, "2026-06-04"), (-4, "2026-12-08")))

    def test_is_akisi_yalniz_elle(self):
        with open(os.path.join(KOK, ".github", "workflows", "yama_farki.yml"), encoding="utf-8") as f:
            y = f.read()
        self.assertIn("workflow_dispatch:", y)
        for yok in ("schedule:", "cron:", "workflow_run:", "push:", "GEMINI"):
            self.assertNotIn(yok, y)
        self.assertIn("group: youtube-fps", y)
        self.assertIn("YT_API_KEY: ${{ secrets.YT_API_KEY }}", y)


if __name__ == "__main__":
    unittest.main(verbosity=2)
