"""Yazılı incelemelerden oyun çarpanı (motor/yazili_inceleme.py). Günlük hatla birlikte: motor/test_veri_010.py YaziliInceleme.
Çalıştırma: python motor/test_yazili_inceleme.py"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import yazili_inceleme as Y  # noqa: E402


def satir(**alan):
    return {"oyun_id": 1, "oyun": "A", "gpu": "G1", "cpu": "C", "cpuVarsayilan": None, "coz": 1080, "ayar": "yuksek", "fps": 60,
            "watt": None, "kaynak": "S1", "tarih": None, "url": "https://ornek.test", **alan}


class Okuma(unittest.TestCase):
    def oku(self, metin):
        """(oku() sonucu, yazılan uyarı). metin None: dosya yok"""
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as c:
            yol = os.path.join(d, "yazili_incelemeler.json")
            if metin is not None:
                with open(yol, "w", encoding="utf-8") as f:
                    f.write(metin)
            return Y.oku(yol), c.getvalue()

    def test_dosya_yok_ya_da_bozuk(self):
        for metin in (None, "", "{", "[]", "null", "5", "{}", '{"satirlar": 5}', '{"satirlar": {"a": 1}}', '{"satirlar": null}'):
            sonuc, uyari = self.oku(metin)
            self.assertEqual(sonuc, {}, metin)
            self.assertIn("UYARI: yazili_incelemeler.json okunamadı", uyari, metin)

    def test_bozuk_satir_atlanir(self):
        iyi = [satir(), satir(oyun_id=-7, cpu=None, cpuVarsayilan="C"), satir(watt=80)]
        bozuk = [5, None, {}, [], satir(oyun_id="1"), satir(oyun_id=True), satir(gpu=None), satir(gpu=""), satir(cpu=None), satir(cpu=5),
                 satir(kaynak=None), satir(ayar="Yüksek"), satir(ayar=None), satir(ayar=[]), satir(coz=1081), satir(coz="1080"),
                 satir(coz=None), satir(coz=[]), satir(fps=0), satir(fps=-3), satir(fps="60"), satir(fps=None), satir(fps=True),
                 satir(watt=0), satir(watt="80"), satir(watt=True)]
        sonuc, uyari = self.oku(json.dumps({"satirlar": iyi + bozuk}))
        self.assertEqual(sonuc, {1: [iyi[0], iyi[2]], -7: [iyi[1]]})
        self.assertIn(f"{len(bozuk)} bozuk satır atlandı", uyari)
        self.assertEqual(self.oku(json.dumps({"satirlar": iyi}))[1], "")
        self.assertIn("bozuk satır", self.oku('{"satirlar": [' + json.dumps(satir()).replace("60", "NaN") + "]}")[1])

    def test_gercek_dosya(self):
        with contextlib.redirect_stdout(io.StringIO()) as c:
            satirlar = Y.oku()
        self.assertEqual((c.getvalue(), len(satirlar), sum(len(v) for v in satirlar.values())), ("", 30, 184))
        with open(Y.DOSYA, encoding="utf-8") as f:
            d = json.load(f)
        self.assertEqual(len(d["bilerekAlinmayan"]), 6)
        self.assertTrue(all(s["url"].startswith("https://") for s in d["satirlar"]))


class Carpan(unittest.TestCase):
    """Uydurma oyun ve kartlar: yalnız önerilen ekran kartı yazıyor (taban ve işlemci tavanı yok), FPS 100-500 arası (yuvarlama
    sonucu etkilemesin)."""
    PARCALAR = {"gpu": [{"ad": "G1", "puan": 100, "vram": 8, "fk": 1.15}, {"ad": "G2", "puan": 200, "vram": 8, "fk": 0.9},
                        {"ad": "G3", "puan": 300, "vram": 8}, {"ad": "L1", "puan": 200, "vram": 8, "laptop": True, "watt": 100}],
                "cpu": [{"ad": "C", "puan": 100}], "eskiAdlar": {"Eski G2": "G2", "Eski C": "C"}}

    def oyun(self, **alan):
        return {"id": 1, "ad": "A", "min": {}, "oner": {"gpu": 50}, "aralik": 0.4, **alan}

    def olculen(self, kat, gpu="G1", oyun=None, **alan):
        """Katsayısız (fk'siz) tahminin kat katı FPS ölçülmüş satır"""
        s = satir(gpu=gpu, **alan)
        x = Y.olcumlere_cevir([s], self.PARCALAR)
        return {**s, "fps": (Y.F.tahmin(oyun or self.oyun(), x[0]["pc"], s["ayar"], s["coz"])[0] if x else 60) * kat}

    def ekle(self, *satirlar, oyun=None, haric=()):
        o = oyun or self.oyun()
        sonuc = Y.oyunlara_ekle([o], self.PARCALAR, haric, {1: list(satirlar)})
        return o, sonuc

    def yakin(self, a, b):
        self.assertAlmostEqual(a / b, 1, delta=0.01)

    def test_tek_kaynak(self):
        o, [(_, f, c)] = self.ekle(self.olculen(0.5), self.olculen(0.5, "G2"))
        self.yakin(f, 0.5)
        self.yakin(c, 0.5 ** 0.6)
        self.assertEqual(o, {**self.oyun(), "ek": {"gpu": round(c, 3), "yazili": True}})
        # Kaynak içinde ortanca: uçtaki tek satır sonucu değiştirmez
        _, [(_, f, _)] = self.ekle(self.olculen(1.3), self.olculen(1.3, "G2"), self.olculen(0.3, "G3"))
        self.yakin(f, 1.3)

    def test_iki_kaynak(self):
        """Kaynakların ortalaması: satırı çok olan kaynak ağır basmaz; ağırlık 0,8"""
        cok = [self.olculen(0.5, g, ayar=a) for g in ("G1", "G2") for a in ("dusuk", "yuksek", "ultra")]
        _, [(_, f, c)] = self.ekle(*cok, self.olculen(0.8, "G3", kaynak="S2"))
        self.yakin(f, 0.4 ** 0.5)
        self.yakin(c, 0.4 ** 0.4)

    def test_en_az_iki_kart(self):
        for satirlar in ([self.olculen(0.5)], [self.olculen(0.5), self.olculen(0.5, ayar="dusuk", kaynak="S2")],
                         [self.olculen(0.5, "G2"), self.olculen(0.5, "Eski G2")],             # aynı kartın eski adı
                         [self.olculen(0.5), self.olculen(0.5, "Bilinmeyen")], [self.olculen(0.5, "Bilinmeyen")],
                         [self.olculen(0.5), self.olculen(0.5, "G2", cpu="Bilinmeyen")], []):
            o, sonuc = self.ekle(*satirlar)
            self.assertEqual((o, sonuc), (self.oyun(), []), satirlar)
        self.assertEqual(Y.oyunlara_ekle([self.oyun()], self.PARCALAR, (), {}), [])

    def test_bilinmeyen_kart_otekileri_bozmaz(self):
        _, [(_, f, _)] = self.ekle(self.olculen(0.5), self.olculen(0.5, "Eski G2", cpu=None, cpuVarsayilan="Eski C"),
                                   self.olculen(9, "Bilinmeyen"))
        self.yakin(f, 0.5)

    def test_sinirlar(self):
        for kat, kaynaklar, beklenen in ((0.08, "S1", 0.4), (0.25, ("S1", "S2"), 0.4), (8, "S1", 2.5), (4, ("S1", "S2"), 2.5)):
            kaynaklar = (kaynaklar,) * 2 if isinstance(kaynaklar, str) else kaynaklar
            o, [(_, _, c)] = self.ekle(*(self.olculen(kat, g, oyun=self.oyun(oner={"gpu": 100}), kaynak=k)
                                         for g, k in zip(("G1", "G2"), kaynaklar)), oyun=self.oyun(oner={"gpu": 100}))
            self.assertEqual((c, o["ek"]["gpu"]), (beklenen, beklenen), kat)

    def test_cozunurluk_ayar_ve_watt_satirdan(self):
        """Satırlar kendi koşuluyla hesaplanır: aynı kat, farklı çözünürlük / ayar / watt'ta aynı f"""
        _, [(_, f, _)] = self.ekle(self.olculen(0.7, coz=720, ayar="dusuk"), self.olculen(0.7, "G2", coz=2160, ayar="ultra"),
                                   self.olculen(0.7, "L1", watt=50))
        self.yakin(f, 0.7)
        a, b = (Y.olcumlere_cevir([satir(gpu="L1", watt=w)], self.PARCALAR)[0]["pc"]["gpu"] for w in (None, 50))
        self.assertAlmostEqual(b, a * 0.5 ** Y.F.WATT_USSU)

    def test_islemci_tavani_ve_kilit_hesapta(self):
        """Tavanda kesilen tahminde f, ekran kartının tavansız tahminine göre bulunur"""
        o = self.oyun(oner={"gpu": 50, "cpu": 50})                     # tavan 100 x 100 / 50 = 200
        tavansiz = Y.olcumlere_cevir([satir(gpu="G3"), satir(gpu="G2")], self.PARCALAR)
        kart = [Y.F.tahmin(self.oyun(), x["pc"])[0] for x in tavansiz]
        self.assertGreater(min(kart), 200)
        _, [(_, f, _)] = self.ekle(satir(gpu="G3", fps=kart[0] * 0.5), satir(gpu="G2", fps=kart[1] * 0.5), oyun=dict(o))
        self.yakin(f, 0.5)
        # Ölçüm tavanın üstünde: hiçbir kart çarpanı farkı kapatamaz, oyuna dokunulmaz. Kilitte de öyle
        for sinirli in (o, self.oyun(fpsKilidi=60)):
            self.assertEqual(self.ekle(satir(gpu="G3", fps=230), satir(gpu="G2", fps=230), oyun=dict(sinirli)), (sinirli, []))

    def test_kucuk_duzeltme_yazilmaz(self):
        """Çarpan 1'e çok yakınsa "ek" yazılmaz: yazılsa kart düzeltmesi (fk) boşuna kapanırdı"""
        for kat, yazilir in ((1.0, False), (1.02, False), (0.98, False), (1.06, True), (0.94, True)):
            o, sonuc = self.ekle(self.olculen(kat), self.olculen(kat, "G2"))
            self.assertEqual(("ek" in o, len(sonuc)), (yazilir, 1), kat)
            self.assertEqual(Y.F.fk_uygulanir(o), not yazilir)

    def test_kalibrasyonlu_ya_da_elle_ayarli_oyun_degismez(self):
        ayar = {"dusuk": 1.5, "orta": 1.2, "yuksek": 1.0, "ultra": 0.83}
        for alan in ({"k": 1.0}, {"kalibrasyon": {"k": 1.0, "kc": 1.2}}, {"karma": {"k": 1.0, "ayar": ayar}},
                     {"ek": {"gpu": 1.0, "tum": 0.35}}, {"ek": {"gpu": 1.6}}):
            o, sonuc = self.ekle(self.olculen(0.5), self.olculen(0.5, "G2"), oyun=self.oyun(**alan))
            self.assertEqual((o, sonuc), (self.oyun(**alan), []), alan)
        self.assertEqual(self.ekle(self.olculen(0.5), self.olculen(0.5, "G2"), haric={1}), (self.oyun(), []))
        # Yalnız tahmine katılmayan test listesi olan oyun ölçümsüzdür
        self.assertEqual(len(self.ekle(self.olculen(0.5), self.olculen(0.5, "G2"), oyun=self.oyun(kalibrasyon={"kanit": []}))[1]), 1)

    def test_gereksinim_kaydinin_ustune_hesaplanir(self):
        """"ek" yalnız yazili_temelleri'ndeki kayıtla aynıysa engel değil: çarpan onun üstüne yazılır, işlemci tavanı durur"""
        temel = {"gpu": 2.0, "tum": 0.5}
        o = self.oyun(ek=dict(temel), oner={"gpu": 50, "cpu": 20})               # tavan 500, düzeltilmiş 250
        satirlar = [self.olculen(0.5, oyun=o), self.olculen(0.5, "G2", oyun=self.oyun())]
        with mock.patch.object(Y.topluluk_kalibrasyon, "yazili_temelleri", lambda: {1: temel}):
            yeni, [(_, f, c)] = self.ekle(*satirlar, oyun=dict(o))
            self.yakin(f, 0.5)
            self.assertEqual(yeni["ek"], {"gpu": round(2.0 * c, 3), "tum": 0.5, "yazili": True})
            self.assertEqual(temel, {"gpu": 2.0, "tum": 0.5}, "kayıt değişmez")
            # Başka "ek" (elle yazılan, kaydı değişmiş ya da daha önce çarpılmış) yine engel
            for ek in ({"gpu": 2.0}, {"gpu": 1.0, "tum": 0.5}, yeni["ek"]):
                self.assertFalse(Y.uygun(self.oyun(ek=ek)), ek)
            # Çarpan 1'e çok yakınsa kayıt olduğu gibi kalır; gerçek testi olan oyuna yine dokunulmaz
            self.assertEqual(self.ekle(self.olculen(1.0, oyun=o), self.olculen(1.0, "G2", oyun=o), oyun=dict(o))[0], o)
            self.assertFalse(Y.uygun({**o, "k": 1.0}))
        self.assertFalse(Y.uygun(o))

    def test_gercek_kayitlar(self):
        """Yalnız Cities: Skylines II kaydında "yazili" yazar; kaydı aynı dosyadan gelen Far Cry 4'e dokunulmaz"""
        TK = Y.topluluk_kalibrasyon
        kayitlar = TK.gereksinim_duzeltmeleri()
        self.assertEqual(TK.yazili_temelleri(), {949230: {"gpu": 1.6129, "tum": 0.62}})
        self.assertEqual({a for a in Y.oku() if a in kayitlar and Y.uygun({"id": a, "ek": kayitlar[a]})}, {949230})
        self.assertIn(298110, set(Y.oku()) & set(kayitlar))

    def test_rozet_guven_ve_aralik_degismez(self):
        o, _ = self.ekle(self.olculen(0.5), self.olculen(0.5, "G2"))
        self.assertEqual(Y.F.kaynak(o), "gereksinim")
        self.assertEqual(Y.F.kaynak_durumu(o), Y.F.kaynak_durumu(self.oyun()))
        # Ayar çarpanları geneldir: her ayar aynı oranda değişir
        pc = Y.olcumlere_cevir([satir(gpu="G3")], self.PARCALAR)[0]["pc"]
        for a in Y.F.AYAR:
            self.assertAlmostEqual(Y.F._ham(o, pc, a, 1080)[0] / Y.F._ham(self.oyun(), pc, a, 1080)[0], o["ek"]["gpu"])


if __name__ == "__main__":
    unittest.main()
