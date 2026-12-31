"""site/uret.py: işaretsiz adresler, eski adres yönlendirmesi, lastmod. python site/test_site.py"""
import html
import json
import os
import re
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import uret  # noqa: E402

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def kucuk_site(cikti, bugun="2026-12-12", oyun_sayisi=25):
    s = uret.Site(cikti)
    bf = next(o for o in s.oyunlar if o["id"] == 2807960)
    s.oyunlar = [o for o in s.oyunlar[:oyun_sayisi] if o is not bf] + [bf]
    s.kartlar = s.kartlar[:2]
    s.bugun = bugun
    return s


class Slug(unittest.TestCase):
    def test_isaretsiz(self):
        self.assertEqual(uret.slug("Battlefield™ 6"), "battlefield-6")
        self.assertEqual(uret.slug("Call of Duty®: Warzone™"), "call-of-duty-warzone")
        self.assertEqual(uret.slug("Kingdom Rush  - Tower Defense"), "kingdom-rush-tower-defense")
        self.assertEqual(uret.slug("Pokémon & Ödül"), "pokemon-and-odul")

    def test_eski_adres_dosyasi(self):
        veri = json.load(open(os.path.join(KOK, "data", "site_eski_adresler.json"), encoding="utf-8"))["oyun"]
        self.assertEqual(veri["battlefieldtm-6"], 2807960)
        self.assertEqual(veri["call-of-duty-warzonetm"], 1938090)
        self.assertTrue(all("tm" in s for s in veri))


class Uretim(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d)

    def test_yonlendirme_ve_site_haritasi(self):
        cikti = os.path.join(self.d, "s")
        s = kucuk_site(cikti)
        s.uret(onceki_okuyucu=lambda: {})
        eski = os.path.join(cikti, "oyun", "battlefieldtm-6", "index.html")
        sayfa = open(eski, encoding="utf-8").read()
        hedef = f"{s.url}/oyun/battlefield-6/"
        self.assertIn(f'<link rel="canonical" href="{hedef}">', sayfa)
        self.assertIn(f'<meta http-equiv="refresh" content="0; url={hedef}">', sayfa)
        en = open(os.path.join(cikti, "en", "game", "battlefieldtm-6", "index.html"), encoding="utf-8").read()
        self.assertIn(f"{s.url}/en/game/battlefield-6/", en)
        self.assertTrue(os.path.exists(os.path.join(cikti, "oyun", "battlefield-6", "index.html")))
        harita = open(os.path.join(cikti, "sitemap.xml"), encoding="utf-8").read()
        self.assertIn("/oyun/battlefield-6/", harita)
        self.assertNotIn("battlefieldtm", harita)                  # haritada yalnız yeni adresler
        # listede olmayan oyunun eski adresine yönlendirme yazılmaz
        idler = {o["id"] for o in s.oyunlar}
        for eski_adres, oyun_id in s.eski_adresler().items():
            var = os.path.exists(os.path.join(cikti, "oyun", eski_adres, "index.html"))
            self.assertEqual(var, oyun_id in idler, eski_adres)
        self.assertEqual(s.yonlendirme, sum(1 for i in s.eski_adresler().values() if i in idler))

    def test_lastmod_icerik_degismediyse_korunur(self):
        c1 = os.path.join(self.d, "s1")
        s1 = kucuk_site(c1, "2026-12-01")
        s1.uret(onceki_okuyucu=lambda: (_ for _ in ()).throw(OSError("ilk yayın")))
        durum1 = json.load(open(os.path.join(c1, "sayfa_durum.json")))
        self.assertTrue(durum1)
        self.assertEqual({v["t"] for v in durum1.values()}, {"2026-12-01"})
        # ertesi gün: aynı veri, bir oyunun verisi değişti
        c2 = os.path.join(self.d, "s2")
        s2 = kucuk_site(c2, "2026-12-02")
        degisen = s2.oyunlar[3]
        degisen["minYazi"] = dict(degisen.get("minYazi") or {}, islemci="Farklı işlemci 9000")
        s2.uret(onceki_okuyucu=lambda: durum1)
        harita = open(os.path.join(c2, "sitemap.xml"), encoding="utf-8").read()
        tarihler = dict(re.findall(r"<loc>([^<]+)</loc><lastmod>([^<]+)</lastmod>", harita))
        yeni = {u for u, t in tarihler.items() if t == "2026-12-02"}
        self.assertEqual(yeni, {f"{s2.url}/oyun/{degisen['_slug']}/", f"{s2.url}/en/game/{degisen['_slug']}/"})
        self.assertEqual(json.load(open(os.path.join(c2, "sayfa_durum.json")))[
            f"{s2.taban}/oyun/{degisen['_slug']}/"]["t"], "2026-12-02")
        # alt bilgideki tarih farklı olsa da özet aynı
        self.assertIn("2026-12-02", open(os.path.join(c2, "oyun", s2.oyunlar[0]["_slug"], "index.html"),
                                         encoding="utf-8").read())

    def test_bozuk_onceki_durum(self):
        s = kucuk_site(os.path.join(self.d, "s"))
        s.ozetler = {"/a/": "h1", "/b/": "h2", "/c/": "h3"}
        lm = s.lastmod_hesapla({"/a/": {"h": "h1", "t": "2026-11-01"}, "/b/": {"h": "h1", "t": "2026-11-01"},
                                "/c/": {"h": "h3", "t": "2099-01-01"}})
        self.assertEqual(lm, {"/a/": "2026-11-01", "/b/": "2026-12-12", "/c/": "2026-12-12"})
        self.assertEqual(s.onceki_durum(lambda: ["liste"]), {})


class TekOlcum(unittest.TestCase):
    """Tek ölçümlü oyun ölçümsüz gibi temkinli gösterilir; ölçüm bilgisi ve videosu görünür, FPS tahmini değişmez."""
    TEST = {"v": "abcDEF12345", "t": 75, "kanal": "K", "gpu": "RTX 4060", "cpu": "Intel Core i5-12400F", "coz": 1080,
            "ayar": "yuksek", "fps": 90.4}

    @classmethod
    def setUpClass(cls):
        cls.site = uret.Site(os.path.join(tempfile.gettempdir(), "kullanilmaz"))
        temel = next(o for o in cls.site.oyunlar if o["id"] == 1091500)
        cls.sade = {a: v for a, v in temel.items() if a not in ("k", "guven", "kanit", "kalibrasyon", "fpsKilidi", "karma")}
        cls.sade["_slug"] = "deneme"

    def oyun(self, n, **ek):
        kanit = [{**self.TEST, "v": f"abcDEF1234{i}"} for i in range(n)]
        return {**self.sade, "k": 1.4, "guven": {"olcum": n, "youtube": n}, "kanit": kanit, **ek}

    def sayfa(self, o, dil="tr"):
        h = self.site.oyun_sayfasi(o, dil, [])[2]
        return h, re.search(r'<div class="cipler"><span class="rozet (\w)">([^<]+)</span>', h).groups()

    def test_rozet_gri_tahmini_ve_video_gorunur(self):
        disarida = {**self.TEST, "v": "disaridaki1", "dis": "cpu"}
        o = self.oyun(1)
        o["kanit"] = [disarida] + o["kanit"]
        for dil, rozet, test in (("tr", "Tahmini · 1 gerçek test",
                                  "1 gerçek test: RTX 4060 + Intel Core i5-12400F, 1080p Yüksek ayarda 90 FPS"),
                                 ("en", "Estimated · 1 real test",
                                  "1 real test: RTX 4060 + Intel Core i5-12400F, 90 FPS at 1080p High")):
            h, r = self.sayfa(o, dil)
            self.assertEqual(r, ("g", rozet))
            self.assertEqual(self.sayfa({**self.sade}, dil)[1][0], "g", "ölçümsüzle aynı renk")
            self.assertIn(uret.M[dil]["tek_olcum_not"], h)
            self.assertIn(test, h)
            self.assertIn('href="https://www.youtube.com/watch?v=abcDEF12340&amp;t=75s"', h)
            self.assertNotIn("disaridaki1", h)

    def test_diger_oyunlarin_sayfasi_ayni(self):
        for o, r in ((self.oyun(2), ("a", "2 YouTube testiyle ayarlandı")),
                     (self.oyun(0, guven={"olcum": 1, "elle": True}), ("a", "Geliştirici ölçümüyle ayarlandı")),
                     (self.sade, ("g", "Tahmini · sistem gereksinimlerinden"))):
            h, rozet = self.sayfa(o)
            self.assertEqual(rozet, r)
            self.assertNotIn(uret.M["tr"]["tek_olcum_not"], h)
            self.assertNotIn("youtube.com/watch", h)

    def test_videosuz_tek_bildirim(self):
        h, r = self.sayfa(self.oyun(0, guven={"olcum": 1, "kullanici": 1}))
        self.assertEqual(r, ("g", "Tahmini · 1 oyuncu bildirimi"))
        self.assertIn(uret.M["tr"]["tek_olcum_not"], h)
        self.assertNotIn("youtube.com/watch", h)

    def test_cok_yuksek_fps_sayiyla_yazilir_ve_tahmin_ayni(self):
        """"144+" yalnız hiç ölçümü olmayan oyunda; tek ölçümlü oyunda sayı yazılır"""
        tek, iki = self.oyun(1), self.oyun(2)
        self.assertEqual([uret.fps_yazi(f, tek) for f in (90, 150, 250, 400)], ["90", "150", "250", "300+"])
        self.assertEqual([uret.fps_yazi(f, self.sade) for f in (90, 150, 250, 400)], ["90", "150", "144+", "144+"])
        self.assertEqual([uret.fps_yazi(f, iki) for f in (90, 150, 250, 400)], ["90", "150", "250", "300+"])
        for dil in ("tr", "en"):
            self.assertNotIn("144+", self.sayfa(tek, dil)[0])
        for k in self.site.kartlar:
            for a in uret.F.AYAR_SIRA:
                self.assertEqual(uret.F.tahmin(tek, k["pc"], a), uret.F.tahmin(iki, k["pc"], a))


class KarmaSurumSarti(unittest.TestCase):
    """Karma / fk'li sayılar ancak ikisini okuyan uygulama (0.12.0) iki mağazada da yayındayken gösterilir: kaynak
    yayin/uygulama.json'daki android.son ve windows.son; o güne kadar bugünkü motor. Kendiliğinden açılır."""
    KARMA = {"k": 2.5, "ayar": {"dusuk": 1.3, "orta": 1.1, "yuksek": 1.0, "ultra": 0.8}, "yuksek": True}

    @staticmethod
    def uygulama(android, windows):
        return {"sema": 1, "android": {"enAz": "0.8.0", "son": android}, "windows": {"enAz": "0.8.0", "son": windows}}

    def test_ikisi_de_0_12_0_ya_da_ustu(self):
        for a, w, bekle in (("0.11.1", "0.11.1", False), ("0.12.0", "0.11.3", False), ("0.11.9", "0.12.0", False),
                            ("0.12.0", "0.12.0", True), ("0.12.1", "0.13.0", True), ("1.0.0", "0.12.0", True),
                            ("0.12", "0.12.0", True), ("0.9.0", "0.9.0", False), ("0.100.0", "0.12.0", True)):
            self.assertIs(uret.karma_acik(self.uygulama(a, w)), bekle, (a, w))

    def test_bozuk_ya_da_eksik_bilgi_kapali(self):
        iyi = {"son": "0.12.0"}
        for u in (None, {}, [], "x", {"android": iyi}, {"windows": iyi}, {"android": iyi, "windows": "0.12.0"},
                  self.uygulama("0.12.0", None), self.uygulama("0.12.0", "x"), self.uygulama(0.12, "0.12.0")):
            self.assertIs(uret.karma_acik(u), False, u)

    def klasor(self, uygulama):
        """yayin/ kopyası: yalnız Cyberpunk 2077'de karma, her kartta fk (yayındaki karma alanları atılır)"""
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d)
        oku = lambda ad: json.load(open(os.path.join(KOK, "yayin", ad), encoding="utf-8"))   # noqa: E731
        oyunlar, p = oku("oyunlar.json"), oku("parcalar.json")
        for o in oyunlar:
            o.pop("karma", None)
            if o["id"] == 1091500:
                o["karma"] = self.KARMA
        for g in p["gpu"]:
            g["fk"] = 1.15
        for ad, veri in (("oyunlar.json", oyunlar), ("parcalar.json", p), ("uygulama.json", uygulama)):
            with open(os.path.join(d, ad), "w", encoding="utf-8") as f:
                json.dump(veri, f)
        return d

    def fps(self, uygulama):
        """Sitenin Cyberpunk 2077 (karma) ve karmasız, katsayısız bir oyundaki sayıları"""
        s = uret.Site(os.path.join(tempfile.gettempdir(), "kaldirirmi_site_test_kullanilmaz"), self.klasor(uygulama))
        pc = s.kart_bul("GTX 1650")["pc"]
        cp = next(o for o in s.oyunlar if o["id"] == 1091500)
        sade = next(o for o in s.oyunlar if not {"k", "kalibrasyon", "ek", "fpsKilidi"} & set(o) and
                    40 < uret.F.tahmin(o, {**pc, "fk": 1.0})[0] < 90 and uret.F.tahmin(o, pc)[1] == "gpu")
        return uret.F.tahmin(cp, pc, "dusuk")[0], uret.F.tahmin(sade, pc)[0], pc["fk"], \
            [("karma" in o) for o in s.oyunlar].count(True)

    def test_site_kendiliginden_gecer(self):
        kapali = self.fps(self.uygulama("0.12.0", "0.11.3"))
        acik = self.fps(self.uygulama("0.12.0", "0.12.0"))
        self.assertEqual((kapali[2:], acik[2:]), ((1.0, 0), (1.15, 1)))
        self.assertNotEqual(kapali[0], acik[0])
        self.assertNotEqual(kapali[1], acik[1])

    def test_site_bugunku_uygulama_json_ile_calisir(self):
        with open(os.path.join(KOK, "yayin", "uygulama.json"), encoding="utf-8") as f:
            acik = uret.karma_acik(json.load(f))
        oyunlar, p = uret.yayin_verisi()
        if not acik:
            self.assertFalse([o["id"] for o in oyunlar if "karma" in o] + [g["ad"] for g in p["gpu"] if "fk" in g])
        else:
            self.assertGreater(sum("karma" in o for o in oyunlar), 100)
            self.assertTrue(all("fk" in g for g in p["gpu"]))

    def test_0_12_1_ile_site_karma_motorda(self):
        """0.12.1 iki mağazada da yayında (2026-12-26): site bugünkü uygulama.json ile karma sayıları gösterir"""
        with open(os.path.join(KOK, "yayin", "uygulama.json"), encoding="utf-8") as f:
            self.assertIs(uret.karma_acik(json.load(f)), True)


class DusukPuanliKart(unittest.TestCase):
    """Puanı 1'in altındaki kartın (GT 210) sayfası: bütün oyunlar listelenir, 0 FPS ve boş tablo yok"""

    def test_kart_sayfasi(self):
        with tempfile.TemporaryDirectory() as d:
            s = kucuk_site(d)
            s.kartlar = [s.kart_kaydi("GT 210")]
            self.assertEqual(s.kartlar[0]["pc"]["gpu"], 0.5)
            s.uret(onceki_okuyucu=lambda: {})
            for yol in (("ekran-karti", "gt-210"), ("en", "gpu", "gt-210")):
                with open(os.path.join(d, *yol, "index.html"), encoding="utf-8") as f:
                    sayfa = f.read()
                self.assertIn("Battlefield", sayfa)
                self.assertIsNone(re.search(r"(?<![\d.,])0 FPS|\bnan\b|\binf\b", sayfa, re.I))

    def test_hicbir_kartta_acilmayan_oyunun_sayfasi(self):
        """Örnek kart yok: örnekli cümle, açıklama ve soru-cevap yerine oyunun açılmadığı yazılır"""
        with tempfile.TemporaryDirectory() as d:
            s = kucuk_site(d)
            s.kartlar = [s.kart_kaydi("GT 210")]
            o = next(o for o in s.oyunlar if uret.F.acilmaz(o, s.kartlar[0]["pc"]))
            for dil, cumle in (("tr", "hiçbirinde açılmıyor"), ("en", "won't launch on any")):
                sayfa = s.oyun_sayfasi(o, dil, [])[2]
                aciklama = re.search(r'<meta name="description" content="([^"]*)"', sayfa).group(1)
                self.assertIn(cumle, sayfa.split("<h1>")[1])
                self.assertIn(cumle, html.unescape(aciklama))
                self.assertIn(uret.M[dil]["acilmaz"], sayfa.split("<tbody>")[1])
                self.assertNotIn("FAQPage", sayfa)
                self.assertIsNone(re.search(r"\d FPS|~|None|<b></b>|\{\w+\}", sayfa.split("<h1>")[1].split("</table>")[0] + aciklama))


class AnaSayfa(unittest.TestCase):
    """Yeni ana sayfa: bölümler, motorla birebir aynı sayılar, EN metinleri, ortak görünüm."""

    @classmethod
    def setUpClass(cls):
        cls.d = tempfile.mkdtemp()
        cls.site = uret.Site(os.path.join(cls.d, "x"))
        cls.sayfa = {dil: cls.site.ana_sayfa(dil)[2] for dil in uret.DILLER}
        oyunlar, p = uret.yayin_verisi()
        cls.oyunlar = {o["id"]: o for o in oyunlar}
        cls.gpu, cls.cpu = {g["ad"]: g for g in p["gpu"]}, {c["ad"]: c for c in p["cpu"]}
        cls.p = p
        cls.ayar = json.load(open(os.path.join(KOK, "data", "site.json"), encoding="utf-8"))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.d)

    def canli_veri(self, dil):
        return json.loads(re.search(r'<script type="application/json" id="canli-veri">(.*?)</script>',
                                    self.sayfa[dil], re.S).group(1))

    def test_bolumler_sirasiyla(self):
        for dil, h in self.sayfa.items():
            sira = [h.index(x) for x in ('class="hero"', 'id="canli"', 'class="serit"', 'id="kur"', 'id="oyunlar"',
                                         'id="kartlar"', 'id="nasil"', 'id="indir"', 'class="alt"')]
            self.assertEqual(sira, sorted(sira), dil)
            self.assertIn('id="canli-veri"', h)

    def test_canli_veri_motorla_birebir_ayni(self):
        F = uret.F
        for dil in uret.DILLER:
            v = self.canli_veri(dil)
            self.assertEqual([k["ad"] for k in v["kartlar"]],
                             ["GTX 1650", "RTX 3050 Laptop 4GB", "RTX 3060 12GB", "RTX 4060", "RX 6600"])
            self.assertEqual([o["ad"] for o in v["oyunlar"]][:2], ["Counter-Strike 2", "Cyberpunk 2077"])
            self.assertEqual(len(v["oyunlar"]), 6)
            for k in v["kartlar"]:   # işlemciler data/site.json'daki referans işlemciler
                g = self.gpu[k["ad"]]
                self.assertEqual(k["cpu"], self.ayar["islemci_laptop"] if g.get("laptop") else self.ayar["islemci_masaustu"])
            for o, ov in zip([self.oyunlar[i] for i in uret.CANLI_OYUNLAR], v["oyunlar"]):
                for k, fps in zip(v["kartlar"], ov["fps"]):
                    g = self.gpu[k["ad"]]
                    pc = F.pc_olustur(g, self.cpu[k["cpu"]], self.ayar["ram"], g.get("watt"))
                    self.assertEqual(fps, [F.tahmin(o, pc, a)[0] for a in F.AYAR_SIRA], (o["ad"], k["ad"]))
            self.assertEqual(v["oyunlar"][v["bas"]["oyun"]]["ad"], "Cyberpunk 2077")
            self.assertEqual(v["kartlar"][v["bas"]["kart"]]["ad"], "RTX 3050 Laptop 4GB")
            self.assertEqual(set(v["metin"]), {"ile", "ultra", "yuksek", "orta", "dusuk", "kaldirmaz"})

    def test_kur_ve_serit_veriden(self):
        F = uret.F
        cp = self.oyunlar[1091500]
        pc = F.pc_olustur(self.gpu["RTX 3060 12GB"], self.cpu["AMD Ryzen 5 7600"], 16)
        beklenen = F.tahmin(cp, pc, "yuksek")[0]
        self.assertEqual((self.ayar["islemci_masaustu"], self.ayar["ram"]), ("AMD Ryzen 5 7600", 16))
        # ölçümle ayarlanan oyun: rozeti gri olmayan (uygulamadaki KaynakDurumu.kalibre; "kalibrasyon" nesnesi dahil)
        olculen = sum(1 for o in self.oyunlar.values() if F.kaynak_durumu(o)["tur"] != "gereksinim")
        for dil, h in self.sayfa.items():
            kur = re.search(r'<section id="kur"[^>]*>', h).group(0)
            self.assertIn(f'data-fps="{beklenen}"', kur)
            metin = json.loads(__import__("html").unescape(re.search(r'data-metin="([^"]*)"', kur).group(1)))
            self.assertEqual(len(metin["adim"]), 6)
            self.assertEqual(metin["bekle"], uret.M[dil]["kur_metin"]["bekle"])
            self.assertIn('<span class="model">Ryzen 5 7600</span>', h)
            self.assertIn('<span class="model">RTX 3060 12GB</span>', h)
            serit = re.findall(r'<div class="serit-oge"><strong>([^<]+)</strong>', h)
            self.assertEqual(serit, [uret.sayi(n, dil) for n in (len(self.oyunlar), len(self.p["gpu"]), len(self.p["cpu"]), olculen)])
        self.assertEqual(uret.sayi(1605, "tr"), "1.605")
        self.assertEqual(uret.sayi(1605, "en"), "1,605")

    def test_populer_tablo_3060_ve_renkler(self):
        F = uret.F
        h = self.sayfa["tr"]
        k = self.site.kart_bul("RTX 3060 12GB")
        ilk = self.site.oyunlar[0]
        satir = re.search(r'<tbody><tr>(.*?)</tr>', h).group(1)
        self.assertIn(f'href="{self.site.yol("tr", "oyun", ilk["_slug"])}"', satir)
        fps = [F.tahmin(ilk, k["pc"], a)[0] for a in F.AYAR_SIRA]
        hucre = re.findall(r'<td class="s f ([yak])">([^<]+)</td>', satir)
        self.assertEqual([r for r, _ in hucre], [uret.renk(f) for f in fps])
        self.assertEqual([x for _, x in hucre], [uret.fps_yazi(f, ilk) for f in fps])
        self.assertEqual(uret.renk(55), "y")
        self.assertEqual(uret.renk(54), "a")
        self.assertEqual(uret.renk(29), "k")

    def test_en_ana_sayfada_turkce_kalmamis(self):
        h = self.sayfa["en"]
        gorunur = re.sub(r"<script.*?</script>|<style.*?</style>|<svg.*?</svg>", " ", h, flags=re.S)
        gorunur = re.sub(r"<[^>]+>", " ", gorunur)
        oyun_adlari = " ".join(o["ad"] for o in self.oyunlar.values())
        self.assertFalse([c for c in set(re.findall(r"[ğışĞŞİı]", gorunur)) if c not in oyun_adlari])
        for anahtar in ("ust_etiket", "canli", "cizgi", "kur_h2", "nasil_h2", "indir_h2", "indir_p", "alt_ipucu",
                        "nav_oyunlar", "nav_indir", "tum_oyunlar", "populer"):
            tr = uret.M["tr"][anahtar].split("{")[0].strip()
            self.assertNotIn(tr, h, anahtar)
        self.assertIn("Build your PC piece by piece, we&#x27;ll tell you the FPS.".replace("&#x27;", "'"), h)
        self.assertIn("Live example", h)
        self.assertIn("Where do the estimates come from?", h)
        self.assertEqual(set(uret.M["tr"]), set(uret.M["en"]), "iki dilde aynı anahtarlar")
        self.assertIn("1,605", h) if len(self.oyunlar) == 1605 else None

    def test_magaza_dugmeleri_ve_ekranlar(self):
        h = self.sayfa["tr"]
        indir = h[h.index('id="indir"'):]
        if self.ayar.get("ms_store"):
            self.assertIn(self.ayar["ms_store"], indir)
        if self.ayar.get("play_yakinda"):
            self.assertIn('<span class="dugme pasif">', indir)
        else:
            self.assertIn(f'href="{self.ayar["play"]}"', indir)
        self.assertRegex(indir, r'<img class="ekran-genis" src="[^"]*/ekran-yukselt\.webp\?v=[0-9a-f]{8}"[^>]* alt="[^"]{20,}"')
        self.assertRegex(indir, r'<img class="ekran-tel" src="[^"]*/ekran-cs2\.webp\?v=[0-9a-f]{8}"[^>]* alt="[^"]{20,}"')

    def test_uygulama_google_playde_yayinda(self):
        self.assertIs(self.ayar["play_yakinda"], False)
        for h in self.sayfa.values():
            self.assertNotIn("dugme pasif", h)

    def test_paylasim_gorseli(self):
        import hashlib
        for dil, h in self.sayfa.items():
            ad = f"paylasim-{dil}.jpg"
            v = hashlib.sha256(open(os.path.join(uret.STATIK, ad), "rb").read()).hexdigest()[:8]
            adres = f"{self.site.url}/{ad}?v={v}"
            self.assertIn(f'<meta property="og:image" content="{adres}">', h)
            self.assertIn(f'<meta name="twitter:image" content="{adres}">', h)
            self.assertTrue(adres.startswith("https://"))
            self.assertIn('<meta property="og:image:width" content="1200">', h)
            self.assertIn('<meta property="og:image:height" content="630">', h)
            self.assertIn('<meta name="twitter:card" content="summary_large_image">', h)
            self.assertIn(f'<meta property="og:image:alt" content="{uret.e(uret.M[dil]["paylasim_alt"])}">', h)
            self.assertNotIn("ikon-512.png", h)
        self.assertIn("Know your FPS before you buy", self.sayfa["en"])
        self.assertNotIn("paylasim-tr.jpg", self.sayfa["en"])

    def test_arama_kisayolu_ve_populer_baglar(self):
        h = self.sayfa["tr"]
        self.assertIn('id="ara"', h)
        self.assertIn("ev.key!=='/'", h)
        for i in uret.POPULER_BAG:
            o = self.site.oyun_bul(i)
            if o:
                self.assertIn(f'<a class="bag" href="{self.site.yol("tr", "oyun", o["_slug"])}">', h)


class CiktiDosyalari(unittest.TestCase):
    """Bütün sayfa türleri (küçük site): ortak üst/alt bölüm, betikler, statik dosyalar, "{{" kalıntısı."""

    @classmethod
    def setUpClass(cls):
        cls.d = tempfile.mkdtemp()
        cls.cikti = os.path.join(cls.d, "s")
        cls.site = kucuk_site(cls.cikti)
        cls.site.uret(onceki_okuyucu=lambda: {})

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.d)

    def htmller(self):
        for kok, _, dosyalar in os.walk(self.cikti):
            for f in dosyalar:
                if f.endswith(".html"):
                    yol = os.path.join(kok, f)
                    yield yol, open(yol, encoding="utf-8").read()

    def test_cift_suslu_parantez_kalmamis(self):
        sayi = 0
        for yol, h in self.htmller():
            self.assertNotIn("{{", h, yol)
            sayi += 1
        self.assertGreater(sayi, 50)

    def test_ortak_gorunum_ve_betikler(self):
        ana = os.path.join(self.cikti, "index.html")
        for yol, h in self.htmller():
            if 'http-equiv="refresh"' in h:          # eski adres yönlendirmesi: dokunulmaz
                self.assertNotIn("logo-esnek", h)
                continue
            self.assertIn('<header class="ust">', h, yol)
            self.assertIn('<svg class="logo-esnek" data-selam="1"', h, yol)
            self.assertIn('<footer class="alt">', h, yol)
            self.assertRegex(h, r'esnek-logo\.js\?v=[0-9a-f]{8}" defer', yol)
            ana_mi = yol in (ana, os.path.join(self.cikti, "en", "index.html"))
            self.assertEqual("canli-ornek.js" in h, ana_mi, yol)
            self.assertEqual("pc-kur.js" in h, ana_mi, yol)
            self.assertNotIn("fonts.googleapis", h, yol)
        for ad in uret.STATIK_DOSYALAR:
            self.assertTrue(os.path.exists(os.path.join(self.cikti, ad)), ad)
        css = open(os.path.join(self.cikti, "stil.css"), encoding="utf-8").read()
        self.assertIn("font-display:swap", css)
        self.assertRegex(css, r"url\(onest-latin-ext\.woff2\?v=[0-9a-f]{8}\)")
        self.assertIn("U+0131", css)            # ı (latin)
        self.assertIn("U+0100-02BA", css)       # ş ğ İ (latin-ext)

    def test_statik_baglantilar_icerik_surumlu(self):
        import hashlib
        h = open(os.path.join(self.cikti, "index.html"), encoding="utf-8").read()

        def gercek(ad):
            return hashlib.sha256(open(os.path.join(self.cikti, ad), "rb").read()).hexdigest()[:8]
        for ad in ("stil.css", "esnek-logo.js", "canli-ornek.js", "pc-kur.js", "ekran-yukselt.webp", "ekran-cs2.webp"):
            v = re.search(re.escape(f"/{ad}?v=") + r"([0-9a-f]{8})\"", h)
            self.assertTrue(v, ad)
            self.assertEqual(v.group(1), gercek(ad), ad)
            self.assertNotRegex(h, re.escape(f"/{ad}") + r'"', ad)       # sürümsüz bağlantı kalmadı
        css = open(os.path.join(self.cikti, "stil.css"), encoding="utf-8").read()
        for ad in ("onest-latin.woff2", "onest-latin-ext.woff2"):
            self.assertIn(f"url({ad}?v={gercek(ad)})", css)
        self.assertIn(f'href="{self.site.taban}/onest-latin.woff2?v={gercek("onest-latin.woff2")}" as="font"', h)
        oyun = open(os.path.join(self.cikti, "oyun", "battlefield-6", "index.html"), encoding="utf-8").read()
        self.assertIn(f"/stil.css?v={gercek('stil.css')}", oyun)

    def test_ayni_veriyle_iki_uretim_birebir_ayni(self):
        ikinci = os.path.join(self.d, "s2")
        kucuk_site(ikinci).uret(onceki_okuyucu=lambda: {})
        farkli = []
        for kok, _, dosyalar in os.walk(self.cikti):
            for f in dosyalar:
                a = os.path.join(kok, f)
                b = os.path.join(ikinci, os.path.relpath(a, self.cikti))
                if open(a, "rb").read() != open(b, "rb").read():
                    farkli.append(os.path.relpath(a, self.cikti))
        self.assertEqual(farkli, [])

    def test_oyun_ve_kart_sayfasi_icerigi_korundu(self):
        oyun = open(os.path.join(self.cikti, "oyun", "battlefield-6", "index.html"), encoding="utf-8").read()
        self.assertIn('<table class="tablo">', oyun)
        self.assertIn('class="rozet', oyun)
        self.assertIn('application/ld+json', oyun)
        self.assertEqual(oyun.count("<tr>"), len(self.site.kartlar) + 1)
        kart = next(iter(self.site.kartlar))
        k = open(os.path.join(self.cikti, "ekran-karti", kart["slug"], "index.html"), encoding="utf-8").read()
        self.assertIn('<div class="ozet">', k)
        self.assertIn('<table class="tablo">', k)


if __name__ == "__main__":
    unittest.main()
