"""arac/haber_gorseli/uret.py testleri (ekran çekmeden, çizmeden): python arac/test_haber_gorseli.py"""
import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

try:
    import PIL  # noqa: F401
except ImportError:
    PIL = None
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "haber_gorseli"))
if PIL:
    import uret as U


@unittest.skipUnless(PIL, "Pillow yok (görseller bilgisayarda üretilir)")
class Uret(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.d = Path(t.name)

    def test_ayarsiz_surum_varsayilan_kapak(self):
        ayar = U.ayar_oku("9.9.9")
        self.assertEqual((ayar["tema"], ayar["gorseller"]), ("sade", []))
        self.assertTrue(2 <= len(ayar["simgeler"]) <= 3)
        self.assertEqual([p["ad"] for p in U.cekim_plani(ayar, ["kapak"])], ["kapak_telefon", "kapak_arka"])

    def test_plan_kapak_turkce_gorseller_yedi_dil(self):
        plan = U.cekim_plani(U.ayar_oku("0.12.1"), ["kapak", "fps", "arama", "yilbasi"])
        self.assertEqual({p["dil"] for p in plan if p["ad"].startswith("kapak")}, {"tr"})
        for ad in ("fps", "arama_bul", "arama_iste", "yilbasi"):
            self.assertEqual([p["dil"] for p in plan if p["ad"] == ad], list(U.DILLER))

    def test_plan_sade_temada_gun_oyun_ve_bilgisayar(self):
        ayar = U.ayar_oku("0.12.2")
        plan = U.cekim_plani(ayar, ["kapak", "fps", "olcumlu", "hafif"])
        self.assertEqual({p["tarih"] for p in plan}, {"2027-01-05T12:00:00"})           # yılbaşı dönemi bitti: kar yok
        self.assertNotIn("kapak_atki", [p["ad"] for p in plan])
        for g in ayar["gorseller"]:
            bu = [p for p in plan if p["ad"] == g["ad"]]
            self.assertEqual([p["dil"] for p in bu], list(U.DILLER))
            self.assertTrue(all((p.get("oyun"), p.get("pc")) == (g.get("oyun"), g.get("pc")) for p in bu))
        self.assertTrue(plan[0]["kaydir"])                                              # telefonda FPS kartı görünsün
        self.assertTrue(all("tarih" not in p for p in U.cekim_plani(U.ayar_oku("0.12.1"), ["kapak", "fps"])
                            if p["ad"] != "kapak_atki"))

    def test_push_edilmis_gorsel_degisirse_yeni_ad(self):
        self.assertEqual(U.dosya_adi(self.d, "kapak", b"a", lambda y: True), "kapak.webp")
        (self.d / "kapak.webp").write_bytes(b"a")
        self.assertEqual(U.dosya_adi(self.d, "kapak", b"a", lambda y: True), "kapak.webp")
        self.assertEqual(U.dosya_adi(self.d, "kapak", b"b", lambda y: False), "kapak.webp")    # henüz push edilmedi
        self.assertEqual(U.dosya_adi(self.d, "kapak", b"b", lambda y: True), "kapak-2.webp")
        (self.d / "kapak-2.webp").write_bytes(b"b")
        self.assertEqual(U.dosya_adi(self.d, "kapak", b"c", lambda y: True), "kapak-3.webp")

    def test_iskelet_ve_adres_guncelleme(self):
        yol = self.d / "9-9-9.json"
        U.adresleri_yaz("9.9.9", {"kapak": "kapak.webp", "fps-tr": "fps-tr.webp"}, ["fps"], yol)
        v = json.loads(yol.read_text(encoding="utf-8"))
        self.assertEqual(list(v["diller"]), list(U.surum_haberi.DILLER))
        v["bloklar"][0]["x"] = "Elle yazılan"
        yol.write_text(U.haber_metni(v), encoding="utf-8")
        U.adresleri_yaz("9.9.9", {"fps-de": "fps-de-2.webp"}, ["fps"], yol)
        v2 = json.loads(yol.read_text(encoding="utf-8"))
        self.assertTrue(v2["diller"]["de"]["bloklar"][3]["u"].endswith("/9-9-9/fps-de-2.webp"))
        self.assertTrue(v2["diller"]["fr"]["bloklar"][3]["u"].endswith("/9-9-9/fps-fr.webp"))
        self.assertEqual((v2["bloklar"], v2["kapak"]), (v["bloklar"], v["kapak"]))            # metin ve kapak aynen

    def test_haber_dosyasi_ayni_bicimde_yazilir(self):
        yol = Path(U.surum_haberi.KLASOR) / "0-12-1.json"
        metin = yol.read_text(encoding="utf-8")
        self.assertEqual(U.haber_metni(json.loads(metin)), metin)

    def test_takilan_komut_alt_sureciyle_kapanir(self):
        alt = "import time; time.sleep(60)"
        kod = f"import subprocess, sys; p = subprocess.Popen([sys.executable, '-c', {alt!r}]); print(p.pid, flush=True); p.wait()"
        basla = time.time()
        sonuc, cikti = U.calistir([sys.executable, "-c", kod], 3, self.d / "g.txt")
        self.assertIsNone(sonuc)
        self.assertLess(time.time() - basla, 30)
        if os.name == "nt":
            r = subprocess.run(["tasklist", "/FI", f"PID eq {cikti.split()[0]}"], capture_output=True, text=True,
                               stdin=subprocess.DEVNULL, timeout=30)
            self.assertNotIn(cikti.split()[0], r.stdout)

    def test_biten_komutun_kodu_ve_ciktisi(self):
        self.assertEqual(U.calistir([sys.executable, "-c", "print('tamam'); raise SystemExit(3)"], 30, self.d / "g.txt"),
                         (3, "tamam\n"))


if __name__ == "__main__":
    unittest.main()
