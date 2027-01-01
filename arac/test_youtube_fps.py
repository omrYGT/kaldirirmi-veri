"""
arac/youtube_fps.py'nin akışını sahte YouTube ve Gemini ile test eder (ağ yok, kota harcanmaz).
Kontrol edilenler: arşivde sayfa sayfa gezme (güvenlik sınırı 200 sayfa, işlenmişlere ayrıntı istenmez, yeterince video
okununca durma), 6'dan fazla bölümün sonraki istekte okunması, bölüm numarası kontrolü, 3 hatada kalıcı atlama,
Gemini sınırı dolunca yarım kalan videonun devam etmesi, işlemci seçimi, YAYGIN_BELLEK anahtarları;
değiştirilmiş ayar / çözünürlük ölçeği / TSR etiketleri, istek başına en fazla 2 deneme ve istek sayacı,
boş ya da beklenmedik Gemini cevabı (gerçek Gemini._sor, sahte HTTP ile).
Kullanım:  python arac/test_youtube_fps.py
"""
import contextlib
import io
import json
import os
import random
import re
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.parse
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import youtube_fps as Y  # noqa: E402

KANAL = next(iter(Y.KANALLAR))
GERCEK_DURDURULAN = dict(Y.OKUMASI_DURDURULAN)   # testlerde yamalanmadan önceki gerçek ayar
BASLIK = "RTX 3060 | Cyberpunk 2077 - 1080p Low, Medium, High, Ultra"   # gerçek listede: RTX 3060 12GB, 1091500
AYARLAR = ["Low", "Medium", "High", "Ultra"]

# Akış testlerinin sabit oyun ve parça listesi (yayin/ okunmaz): gerçek yayında katsayı, ölçüm ve sıra her gün değişir.
# "k": katsayısı olan (ölçülmüş) oyun; Dota 2, Terraria ve Stardew Valley ölçümsüz. Sıra: popülerlik.
ORNEK_OYUNLAR = [{**o, "sira": i} for i, o in enumerate([
    {"id": 730, "ad": "Counter-Strike 2", "takma": ["csgo", "cs go", "cs"], "k": 1.1},
    {"id": -1, "ad": "VALORANT", "takma": ["valo"], "k": 0.56},
    {"id": 570, "ad": "Dota 2", "takma": ["dota"]},
    {"id": 252950, "ad": "Rocket League", "takma": ["rl"], "k": 1.84},
    {"id": 105600, "ad": "Terraria", "takma": []},
    {"id": 413150, "ad": "Stardew Valley", "takma": ["sdv"]},
    {"id": 1091500, "ad": "Cyberpunk 2077", "takma": ["cp2077", "cyberpunk"], "k": 1.03},
    {"id": 1174180, "ad": "Red Dead Redemption 2", "takma": ["rdr2", "rdr 2", "red dead"], "k": 0.6},
    {"id": 892970, "ad": "Valheim", "takma": [], "k": 1.25},
    {"id": 990080, "ad": "Hogwarts Legacy", "takma": [], "k": 0.98},
])]
ORNEK_PARCALAR = {
    "gpu": [{"ad": ad, "vram": vram, "laptop": "Laptop" in ad, "puan": puan} for ad, vram, puan in (
        ("GTX 1050 Ti", 4, 31), ("GTX 1060 3GB", 3, 45), ("GTX 1060 6GB", 6, 50), ("GTX 1080 Ti", 11, 110), ("GTX 1650", 4, 37),
        ("GTX 1660 Super", 6, 64), ("RTX 2060 6GB", 6, 76), ("RTX 2080 Ti", 11, 145), ("RTX 3050 Laptop 4GB", 4, 56),
        ("RTX 3060 8GB", 8, 90), ("RTX 3060 12GB", 12, 100), ("RTX 3060 Laptop", 6, 88), ("RTX 3070", 8, 150), ("RTX 3080 Ti", 12, 225),
        ("RTX 4060", 8, 118), ("RTX 4060 Laptop", 8, 100), ("RTX 4070", 12, 185), ("RTX 5050 Laptop", 8, 95), ("RTX 5060", 8, 141),
        ("RTX 5070", 12, 225), ("RTX 5070 Ti", 16, 290), ("RTX 5080", 16, 330), ("RTX 5090", 32, 450), ("RX 6600", 8, 92),
        ("RX 6700 XT", 12, 132), ("RX 7600", 8, 116), ("RX 9070 XT", 16, 300))],
    "cpu": [{"ad": ad, "laptop": ad.endswith("H"), "puan": puan} for ad, puan in (
        ("AMD Ryzen 5 3600", 76), ("AMD Ryzen 5 5600", 100), ("AMD Ryzen 5 7600", 135), ("AMD Ryzen 7 9800X3D", 195),
        ("Intel Core i5-12400", 105), ("Intel Core i5-11400H", 78))],
}
GERCEK_KOK = Y.KOK


def video(vid, bolum_sayisi=4, baslik=BASLIK, aciklama_basi="CPU: AMD Ryzen 5 7600", yayin=None):
    """bolum_sayisi kadar 1080p ölçeklemesiz bölüm (90 sn arayla) + bir 1440p bölüm (okunmamalı). yayin: publishedAt."""
    satirlar = [aciklama_basi]
    t = 30
    for i in range(bolum_sayisi):
        satirlar.append(f"{t // 60}:{t % 60:02d} 1080p {AYARLAR[i % 4]}" + (f" (sahne {i // 4 + 1})" if i >= 4 else ""))
        t += 90
    satirlar.append(f"{t // 60}:{t % 60:02d} 1440p Ultra")
    sure = t + 90
    return {"id": vid, "snippet": {"title": baslik, "description": "\n".join(satirlar), "channelId": "UCYcVUqtQ0Bjl_h9qyWu969Q",
                                   **({"publishedAt": yayin} if yayin else {})},
            "contentDetails": {"duration": f"PT{sure // 60}M{sure % 60}S"}}


def video_bolumlu(vid, bolumler, sure, baslik=BASLIK):
    """bolumler: [(başlangıç sn, etiket), ...] — açıklamaya "m:ss etiket" satırları olarak yazılır."""
    satirlar = ["CPU: AMD Ryzen 5 7600"] + [f"{t // 60}:{t % 60:02d} {ad}" for t, ad in bolumler]
    return {"id": vid, "snippet": {"title": baslik, "description": "\n".join(satirlar), "channelId": "UCYcVUqtQ0Bjl_h9qyWu969Q"},
            "contentDetails": {"duration": f"PT{sure // 60}M{sure % 60}S"}}


def fpsli_cevap(*fps):
    """i. kesit için fps[i] (5 okuma)."""
    return lambda kesitler: {"bolumler": [{"bolum": i, "okumalar": [{"fps": fps[i]}] * 5}
                                          for i in range(len(kesitler))]}


def blitzz_video(vid, baslik="Cyberpunk 2077 Update v2.5 | RTX 3050 & RTX 5050 Laptop – DLSS, Frame Generation",
                  aciklama=None, sure=440):
    """Benchmark Blitzz biçimi: kart başlık satırları, "▶️" işaretli zaman damgaları, çözünürlük bölümde değil
    notta (1920×1080). 3050: Low, Medium (+ ölçekli Low DLSS Q, okunmaz); 5050: High, Ultra."""
    if aciklama is None:
        aciklama = "\n".join([
            "Timestamps 🕜", "", "Rtx 3050 4GB Laptop", "",
            "▶️ 0:00 – (3050) System Specs", "▶️ 0:15 – Low DLAA Native", "▶️ 1:35 – Medium DLAA Native",
            "▶️ 2:55 – Low DLSS Q", "", "Rtx 5050 8GB Laptop", "",
            "▶️ 4:00 – (5050) System Specs", "▶️ 4:20 – High DLAA Native", "▶️ 5:40 – Ultra DLAA Native", "",
            "📌 General Notes:", "- Gameplay is benchmarked at 1920×1080 across both laptops."])
    return {"id": vid, "snippet": {"title": baslik, "description": aciklama, "channelId": "UCAB89lnjc4d84tWcJ3T01gw"},
            "contentDetails": {"duration": f"PT{sure // 60}M{sure % 60}S"}}


class SahteYT(Y.YouTube):
    sayfalar, videolar, aramalar = [], {}, {}   # aramalar: {sorgu ya da (kanal, sorgu): [video kimlikleri]}
    kanal_sayfalari = {}                           # {kanal: sayfalar}; yoksa sayfalar

    def __init__(self, anahtar):
        super().__init__(anahtar)
        self.sayfa_istekleri, self.detay_istekleri, self.arama_istekleri = [], [], []
        SahteYT.son = self

    def _get(self, yol, **p):
        self.birim += 1
        if yol == "search":
            self.arama_istekleri.append((p.get("channelId"), p["q"]))
            ids = self.aramalar.get((p.get("channelId"), p["q"]), self.aramalar.get(p["q"], []))
            return {"items": [{"id": {"kind": "youtube#video", "videoId": v}} for v in ids]}
        if yol == "playlistItems":
            i = int(p.get("pageToken") or 0)
            self.sayfa_istekleri.append(i)
            sayfalar = self.kanal_sayfalari.get("UC" + p["playlistId"][2:], self.sayfalar)
            if not sayfalar:
                return {"items": []}
            r = {"items": [{"contentDetails": {"videoId": v}} for v in sayfalar[i]]}
            if i + 1 < len(sayfalar):
                r["nextPageToken"] = str(i + 1)
            return r
        ids = p["id"].split(",")
        self.detay_istekleri.append(ids)
        return {"items": [self.videolar[v] for v in ids]}


def dogru_cevap(kesitler):
    """Her kesit için 5 okuma; FPS bölüm sırasıyla azalır."""
    return {"birden_fazla_gpu": False,
            "bolumler": [{"bolum": i, "okumalar": [{"t": 1, "fps": 120 - 10 * i}] * 5} for i in range(len(kesitler))]}


class SahteGemini(Y.Gemini):
    cevaplar = []   # sırayla: fonksiyon(kesitler) -> cevap, ya da fırlatılacak istisna
    modeller = []   # sırayla: cevabı veren model (boşsa ana model)

    kontrolcular_ayar = []   # testte örneklem kontrol modelleri (gerçekte Y.KONTROL_MODELLERI)
    model_ayar = "sahte"     # testte okuyucu modelin adı (Y.OKUYUCU_MODEL verilirse Lite yolu: 7 an, kırpma)

    def __init__(self, anahtar, model=None, istek_hakki=Y.GUNLUK_ISTEK, zincir=None, kontrolcular=(), model_hakki=None,
                 **_):
        self.anahtar, self.model, self.yedek, self.hafif = anahtar, SahteGemini.model_ayar, "sahte-yedek", "sahte-hafif"
        self.kontrolcular = list(SahteGemini.kontrolcular_ayar)
        self.model_hakki, self.model_istek = {}, {}
        self.gunluk_dolu, self.gonderilen, self.sure = set(), 0, 0
        self.istek = self.basarili = 0
        self.istek_hakki, self.son_model = istek_hakki, None
        self.istekler, self.istemler = [], []
        SahteGemini.son = self

    def _sor(self, video_id, istem, bas=None, son=None, kesitler=None, yalniz_ana=False, modeller=None):
        self.yalniz_ana = getattr(self, "yalniz_ana", []) + [yalniz_ana]
        self.kontrol_istekleri = getattr(self, "kontrol_istekleri", []) + ([video_id] if modeller else [])
        if self.istek >= self.istek_hakki:
            raise Y.LimitDoldu(f"günlük toplam {Y.GUNLUK_ISTEK} istek sınırı doldu")
        self.istekler.append((video_id, kesitler))
        self.istemler.append(istem)
        self.istek += 1
        c = self.cevaplar.pop(0) if self.cevaplar else dogru_cevap
        if isinstance(c, Exception):
            if isinstance(c, Y.GeciciHata):
                self.ardisik_503 = getattr(self, "ardisik_503", 0) + Y.EN_FAZLA_DENEME   # gerçek: 3 deneme
            raise c
        self.ardisik_503 = 0
        self.basarili += 1
        self.son_model = self.modeller.pop(0) if self.modeller else (modeller[0] if modeller else self.model)
        return c(kesitler)


# Testte yamalanmayan yollar: yalnız okunur (elle yazılan dosya)
YALNIZ_OKUNAN = {"ELLE_KONTROL"}


def gercek_yollar():
    """youtube_fps'in şu anda gerçek depoyu gösteren dosya yolları (yamalanmamış sabitler)"""
    return {ad for ad, d in vars(Y).items() if isinstance(d, str) and d.endswith(".json") and d.startswith(GERCEK_KOK)}


class Akis(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory()
        k = self.gecici.name
        self.yollar = {ad: os.path.join(k, ad + ".json")
                       for ad in ("olcumler", "islenen", "butce", "hatalar", "olcekleme", "ayar", "istenen",
                                  "populer", "oncelikli", "kartlar", "yeni_parcalar", "cok_oyunlu", "genis")}
        os.makedirs(os.path.join(k, "yayin"))
        Y._yaz(os.path.join(k, "yayin", "oyunlar.json"), ORNEK_OYUNLAR)
        Y._yaz(os.path.join(k, "yayin", "parcalar.json"), ORNEK_PARCALAR)
        for p in (mock.patch.object(Y, "KOK", k),   # Y.calistir'ın okuduğu yayin/ bu sabit örnek
                  mock.patch.object(Y, "OLCUMLER", self.yollar["olcumler"]),
                  mock.patch.object(Y, "AYAR_DOSYA", self.yollar["ayar"]),
                  mock.patch.object(Y, "OLCEKLEME", self.yollar["olcekleme"]),
                  mock.patch.object(Y, "ISLENEN", self.yollar["islenen"]),
                  mock.patch.object(Y, "BUTCE", self.yollar["butce"]),
                  mock.patch.object(Y, "HATALAR", self.yollar["hatalar"]),
                  mock.patch.object(Y, "ISTENEN", self.yollar["istenen"]),
                  mock.patch.object(Y, "POPULER", self.yollar["populer"]),
                  mock.patch.object(Y, "ONCELIKLI", self.yollar["oncelikli"]),
                  mock.patch.object(Y, "ONCELIKLI_KARTLAR", self.yollar["kartlar"]),
                  mock.patch.object(Y, "YENI_PARCALAR", self.yollar["yeni_parcalar"]),
                  mock.patch.object(Y, "COK_OYUNLU", self.yollar["cok_oyunlu"]),
                  mock.patch.object(Y, "GENIS", self.yollar["genis"]),
                  mock.patch.object(Y, "POPULER_EN_AZ", 0),
                  mock.patch.object(Y, "OKUMASI_DURDURULAN", {}),   # laptop kanalı testleri okuma mekaniğini sınar
                  mock.patch.object(Y, "bekle_503", lambda: None),
                  mock.patch.object(Y, "KANALLAR", {"UCYcVUqtQ0Bjl_h9qyWu969Q": "zWORMz Gaming"}),
                  mock.patch.object(Y, "KANAL_TUR", {}),
                  mock.patch.object(Y, "YouTube", SahteYT), mock.patch.object(Y, "Gemini", SahteGemini),
                  mock.patch.dict(os.environ, {"YT_API_KEY": "sahte", "GEMINI_API_KEY": "sahte"})):
            p.start()
            self.addCleanup(p.stop)
        os.environ.pop("GITHUB_STEP_SUMMARY", None)
        os.environ.pop("GITHUB_OUTPUT", None)
        SahteGemini.cevaplar = []
        SahteGemini.modeller = []
        SahteGemini.kontrolcular_ayar = []
        SahteGemini.model_ayar = "sahte"
        SahteYT.aramalar, SahteYT.kanal_sayfalari = {}, {}

    def tearDown(self):
        self.gecici.cleanup()

    def calistir(self, adet=1):
        with contextlib.redirect_stdout(io.StringIO()) as cikti:
            Y.calistir(adet)
        self.rapor = cikti.getvalue()
        return SahteYT.son, SahteGemini.son

    def oku(self, ad, bos):
        return Y._oku(self.yollar[ad], bos)

    def test_butun_arsiv_listelenir_islenmislere_ayrinti_istenmez(self):
        """Kapsam sırası için onaylı kanalın bütün arşivi listelenir; işlenmiş videoların
        ayrıntısı istenmez; adet kadar video okunur."""
        SahteYT.sayfalar = [["a1", "a2"], ["b1", "b2"], ["c1"]]
        SahteYT.videolar = {v: video(v) for p in SahteYT.sayfalar for v in p}
        Y._yaz(self.yollar["islenen"], ["a1", "a2"])
        yt, gem = self.calistir(adet=1)
        self.assertEqual(yt.sayfa_istekleri, [0, 1, 2], "bütün sayfalar listelenir")
        self.assertEqual(yt.detay_istekleri, [["b1", "b2"], ["c1"]], "işlenmiş videoların ayrıntısı istenmemeli")
        self.assertEqual(len(gem.istekler), 1)
        self.assertIn("b1", self.oku("islenen", []))

    def test_islemcisiz_olcum_isaretli_yazilir_eskisi_bir_kez_sorgulanir(self):
        SahteYT.sayfalar = [["p1"]]
        SahteYT.videolar = {"p1": video("p1", aciklama_basi="CPU: Intel Pentium Gold 9999X"),
                            "eski": video("eski", aciklama_basi="CPU: Intel i5-11400H")}
        Y._yaz(self.yollar["olcumler"], [{"video": "eski", "kanal": KANAL, "bas": 30, "oyun_id": 1091500,
                                          "gpu": "RTX 3060 12GB", "cpu": None, "ram": 16, "cozunurluk": 1080,
                                          "ayar": "orta", "olcekleme": "kapali", "olcekleyici": None, "fg": False,
                                          "rt": False, "dlss5": False, "kenar": "varsayilan", "fps": 60.0,
                                          "low1": 50.0, "durum": "otomatik", "tarih": "2026-12-01"}])
        Y._yaz(self.yollar["islenen"], ["eski"])
        yt, _ = self.calistir(adet=1)
        olc = self.oku("olcumler", [])
        eski = next(k for k in olc if k["video"] == "eski")
        self.assertEqual(eski["cpu"], "Intel Core i5-11400H")
        self.assertIn("İşlemcisi boş ölçümler yeniden eşleştirildi: 1 ölçüm dolduruldu (eski)", self.rapor)
        yeni = [k for k in olc if k["video"] == "p1"]
        self.assertTrue(yeni)
        for k in yeni:
            self.assertIsNone(k["cpu"])
            self.assertEqual(k["cpu_ham"], "Intel Pentium Gold 9999X")
            self.assertTrue(k["cpu_denendi"])
        self.assertEqual(sum(1 for d in yt.detay_istekleri if d == ["eski"]), 1)
        # İkinci çalıştırma: hiçbir işlemcisiz ölçüm için ayrıntı istenmez
        Y._yaz(self.yollar["islenen"], ["eski", "p1"])
        yt2, _ = self.calistir(adet=1)
        self.assertEqual(yt2.detay_istekleri, [])

    def test_arsivin_tamami_gezilir_guvenlik_siniri_200_sayfa(self):
        self.assertEqual((Y.EN_FAZLA_SAYFA, Y.KISA_SAYFA), (200, 40))
        for toplam, gezilen in ((82, 82), (205, 200)):
            SahteYT.sayfalar, SahteYT.videolar = [[f"v{i}"] for i in range(toplam)], {}
            Y._yaz(self.yollar["islenen"], [f"v{i}" for i in range(toplam)])
            yt, _ = self.calistir(adet=3)
            self.assertEqual(yt.sayfa_istekleri, list(range(gezilen)), "sayfa bitince durur")
            self.assertEqual(yt.detay_istekleri, [])

    def test_gunluk_youtube_kotasi_yuzde_60i_asmaz(self):
        """Günlük birim sayacı tutulur; aramalara ayrılan pay ve bir tam gezme %60'a sığmıyorsa 40 sayfa gezilir."""
        self.assertEqual(Y.YT_GUNLUK_BIRIM, 6000)
        SahteYT.sayfalar, SahteYT.videolar = [[f"v{i}"] for i in range(50)], {}
        Y._yaz(self.yollar["islenen"], [f"v{i}" for i in range(50)])
        self.calistir()
        self.calistir()
        self.assertEqual(self.oku("butce", {})["yt_birim"], 100, "iki çalıştırmanın toplamı")
        sinir = Y.YT_GUNLUK_BIRIM - Y.TAM_GEZME_BIRIM - Y.GUNLUK_ARAMA * Y.ARAMA_BIRIM
        for birim, arama, sayfa in ((sinir, 0, 50), (sinir + 1, 0, 40), (sinir + 2000, 20, 50), (sinir + 2001, 20, 40)):
            Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "yt_birim": birim, "arama": arama})
            yt, _ = self.calistir()
            self.assertEqual(len(yt.sayfa_istekleri), sayfa, (birim, arama))
        # günde 9 çalıştırmanın hepsi tam gezse + 20 arama da sınırın içinde
        self.assertLessEqual(9 * Y.TAM_GEZME_BIRIM + Y.GUNLUK_ARAMA * Y.ARAMA_BIRIM, Y.YT_GUNLUK_BIRIM)

    def test_kanal_durumlari_ayar_dosyasina_yazilir(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v")}
        Y._yaz(self.yollar["ayar"], {"kalibrasyona_kat": True})
        with mock.patch.object(Y, "KANALLAR", {"UCYcVUqtQ0Bjl_h9qyWu969Q": "zWORMz Gaming", "UCyeni": "Yeni Kanal"}):
            self.calistir()
        ayar = self.oku("ayar", {})
        self.assertTrue(ayar["kalibrasyona_kat"])
        self.assertEqual(ayar["kanallar"]["UCYcVUqtQ0Bjl_h9qyWu969Q"],
                         {"ad": "zWORMz Gaming", "durum": "dogrulandi", "referans": True})
        self.assertEqual(ayar["kanallar"]["UCyeni"],
                         {"ad": "Yeni Kanal", "durum": "kontrol", "cakisma": 0, "oyun": 0, "medyan_fark": None})
        self.assertIn("Yeni Kanal: kontrol (0 çakışma)", self.rapor)

    def test_yedi_bolum_iki_istekte_okunur(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v", bolum_sayisi=7)}
        _, gem = self.calistir()
        self.assertEqual([len(k) for _, k in gem.istekler], [6, 1], "1440p bölüm gönderilmemeli")
        self.assertIn("v", self.oku("islenen", []))

    def test_bolum_numarasi_bozuksa_reddedilir(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v")}
        bir_den = lambda k: {"bolumler": [{"bolum": i + 1, "okumalar": [{"fps": 60}] * 5} for i in range(len(k))]}
        SahteGemini.cevaplar = [bir_den]
        self.calistir()
        self.assertEqual(self.oku("olcumler", []), [])
        self.assertNotIn("v", self.oku("islenen", []))
        self.assertEqual(self.oku("hatalar", {})["v"]["sayi"], 1)

    def test_numara_hatasi_onceki_grubun_olcumlerini_de_atar(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v", bolum_sayisi=7)}
        SahteGemini.cevaplar = [dogru_cevap, lambda k: {"bolumler": []}]
        self.calistir()
        self.assertEqual(self.oku("olcumler", []), [])
        self.assertNotIn("v", self.oku("islenen", []))

    def test_uc_hatada_kalici_atlanir(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v", "w"]], {"v": video("v"), "w": video("w")}
        Y._yaz(self.yollar["hatalar"], {"v": {"sayi": 2, "son": "2026-12-01", "neden": "x"}})
        SahteGemini.cevaplar = [RuntimeError("bozuk cevap")]
        self.calistir(adet=1)
        self.assertEqual(self.oku("hatalar", {})["v"]["sayi"], 3)
        self.assertIn("kalıcı olarak atlanacak", self.rapor)
        yt, gem = self.calistir(adet=1)
        self.assertEqual(yt.detay_istekleri, [["w"]], "3 kez başarısız olan videonun ayrıntısı bile istenmemeli")
        self.assertEqual([v for v, _ in gem.istekler], ["w"])

    def test_basarili_okuma_hata_sayacini_siler(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v")}
        Y._yaz(self.yollar["hatalar"], {"v": {"sayi": 1, "son": "2026-12-01", "neden": "x"}})
        self.calistir()
        self.assertNotIn("v", self.oku("hatalar", {}))
        self.assertIn("v", self.oku("islenen", []))

    def test_sinir_dolunca_yarim_video_kaldigi_yerden_devam_eder(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v", bolum_sayisi=7)}
        SahteGemini.cevaplar = [dogru_cevap, Y.LimitDoldu("GenerateRequestsPerDay (limit 20)")]
        self.calistir()
        olcumler = self.oku("olcumler", [])
        self.assertTrue(olcumler, "ilk grubun ölçümleri kalmalı")
        self.assertNotIn("v", self.oku("islenen", []))
        self.assertNotIn("v", self.oku("hatalar", {}), "sınır dolması videonun hatası sayılmaz")
        _, gem = self.calistir()
        olculen = {k["bas"] for k in olcumler}
        # aynı oyun + kart + ayar ikinci kez okunmaz (2. sahne); yalnız kabul edilen ("kontrol" olmayan) ölçümler sayılır
        olculen_ayar = {k["ayar"] for k in olcumler if k["durum"] in ("otomatik", "onayli")}
        uygun = [b for b in Y.bolumleri_ayir(SahteYT.videolar["v"]["snippet"]["description"], 9999)
                 if Y.kalibrasyona_yarar(b)]
        beklenen = [Y.kesit(b) for b in uygun if b["bas"] not in olculen and b["ayar"] not in olculen_ayar]
        self.assertEqual(gem.istekler[0][1] if gem.istekler else [], beklenen, "sadece ölçülmemiş bölümler okunmalı")
        self.assertIn("v", self.oku("islenen", []))

    def test_kenar_yumusatmada_taa_secilir(self):
        """Aynı 1080p Ultra üç kez: FXAA en yüksek FPS'li olsa da TAA'lı ölçüm kalmalı."""
        v = video_bolumlu("v", [(30, "1080p Ultra / TAA"), (150, "1080p Ultra / FXAA"), (270, "1080p Ultra / DLAA")], 400)
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": v}
        SahteGemini.cevaplar = [fpsli_cevap(50, 70, 60)]
        self.calistir()
        olcumler = self.oku("olcumler", [])
        self.assertEqual([(k["bas"], k["kenar"], k["fps"]) for k in olcumler], [(30, "varsayilan", 50.0)])

    def test_30_saniyeden_kisa_bolum_gonderilmez(self):
        v = video_bolumlu("v", [(30, "1080p Low"), (120, "1080p Medium"), (145, "1080p High"), (235, "1440p Ultra")], 300)
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": v}
        _, gem = self.calistir()
        self.assertEqual(gem.istekler[0][1], [(60, 120), (175, 235)], "25 sn'lik Medium gönderilmemeli")

    def test_sadece_kisa_bolumu_olan_video_istek_harcamaz(self):
        v = video_bolumlu("v", [(30, "1080p Low"), (55, "1080p High"), (80, "1440p Ultra")], 300)
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": v}
        _, gem = self.calistir()
        self.assertEqual(gem.istekler, [])
        self.assertIn("v", self.oku("islenen", []))

    def test_geminin_buldugu_kisa_bolumun_olcumu_tutulmaz(self):
        v = video_bolumlu("v", [], 600)   # açıklamada bölüm listesi yok: Gemini bölümleri kendisi bulur
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": v}
        okuma = [{"fps": 60}] * 5
        SahteGemini.cevaplar = [lambda k: {"bolumler": [
            {"bas": 30, "son": 200, "etiket": "1080p Ultra", "okumalar": okuma},
            {"bas": 210, "son": 230, "etiket": "1080p High", "okumalar": okuma}]}]
        _, gem = self.calistir()
        self.assertEqual(gem.istekler[0][1], None, "bütün video tek istekte")
        self.assertEqual([k["bas"] for k in self.oku("olcumler", [])], [30])

    def test_1080p_bolumu_olmayan_video_istek_harcamaz(self):
        v = video("v", bolum_sayisi=0)
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": v}
        _, gem = self.calistir()
        self.assertEqual(gem.istekler, [])
        self.assertIn("v", self.oku("islenen", []))


    # ---- 05.12 düzeltmeleri: değiştirilmiş ayar, çözünürlük ölçeği, TSR (akış içinde)
    def test_degistirilmis_ayar_gonderilmez(self):
        """COD MW4 (RTX 4060): sadece "Ultra / SMAA Nx" okunur; "Low Textures" bölümleri gönderilmez."""
        v = video_bolumlu("v", [(24, "1080p Ultra / SMAA Nx"), (251, "1080p Ultra / Low Textures / SMAA Nx"),
                                (367, "1080p Ultra / Low Textures / DLAA"), (501, "1080p Ultra / Low Textures / DLSS Q"),
                                (1057, "1080p Competitive / DLSS Q"), (1259, "1080p Competitive / DLAA")], 1400)
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": v}
        SahteGemini.cevaplar = [fpsli_cevap(90)]
        _, gem = self.calistir()
        self.assertEqual(gem.istekler[0][1], [(79, 199)])
        self.assertEqual([(k["bas"], k["fps"]) for k in self.oku("olcumler", [])], [(24, 90.0)])

    def test_olcekli_cozunurluk_gonderilmez(self):
        """Hell Let Loose (GTX 1650): "75% RS (810p)" bölümleri ölçekleme; doğal 1080p'ler okunur, varsayılan kalır."""
        v = video_bolumlu("v", [(67, "1080p Lowest"), (274, "1080p Lowest / FXAA"), (344, "1080p Lowest / TSR"),
                                (455, "1080p Lowest / 75% RS (810p)"), (708, "1080p Lowest / 75% RS (810p) / TSR"),
                                (781, "900p Lowest")], 1000)
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": v}
        SahteGemini.cevaplar = [fpsli_cevap(40, 45, 42)]
        _, gem = self.calistir()
        self.assertEqual([b for b, _ in gem.istekler[0][1]], [122, 284, 395])
        self.assertEqual([(k["bas"], k["kenar"]) for k in self.oku("olcumler", [])], [(67, "varsayilan")])

    def test_bolum_listesi_var_ama_uygun_bolum_yoksa_gemini_bolum_aramaz(self):
        """Cyberpunk (RTX 5090): bölümlerin hiçbiri etiketlenemiyor ("4K RT Overdrive"); bölüm buldurmak hak israfı."""
        v = video_bolumlu("v", [(0, "Intro, Specs & Stuff"), (84, "4K RT Overdrive / DLAA (DLSS4.5) / RR"),
                                (235, "4K RT Overdrive / DLSS4.5 Q / RR")], 600)
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": v}
        _, gem = self.calistir()
        self.assertEqual(gem.istekler, [])
        self.assertIn("v", self.oku("islenen", []))

    # ---- hak israfı ve boş cevap: gerçek Gemini._sor, sahte HTTP
    def gercek_gemini_ile(self, yanitlar, adet=2):
        """Y.Gemini'nin kendisi (_sor, cevap_coz dahil); HTTP cevapları sırayla `yanitlar`dan gelir."""
        gonderilen = []

        def sahte_istek(url, veri=None, baslik=None, zaman=600):
            gonderilen.append(url.split("models/")[1].split(":")[0])
            y = yanitlar.pop(0)
            if isinstance(y, Exception):
                raise y
            return y(len(veri["contents"][0]["parts"]) - 1) if callable(y) else y

        for p in (mock.patch.object(Y, "Gemini", ModelliGemini), mock.patch.object(Y, "_istek", sahte_istek),
                  mock.patch.object(Y.time, "sleep", lambda s: None)):
            p.start()
            self.addCleanup(p.stop)
        with contextlib.redirect_stdout(io.StringIO()) as cikti:
            Y.calistir(adet)
        self.rapor = cikti.getvalue()
        return gonderilen

    def test_503te_uc_model_denenir_video_atlanir_calistirma_surer(self):
        """ana -> yedek -> hafif; üçü de geçici hata ise v "geçici" işaretlenip atlanır (başarısızlık sayılmaz,
        işlenmemiş kalır), beklenip sonraki video (w) okunur."""
        SahteYT.sayfalar = [["v", "w"]]
        SahteYT.videolar = {"v": video("v"), "w": video("w", baslik=BASLIK.replace("RTX 3060", "GTX 1650"))}
        g = self.gercek_gemini_ile([http_hata(503), http_hata(503), TimeoutError("timed out"), gemini_yaniti])
        self.assertEqual(g, ["ana", "yedek", "hafif", "ana"], "w okunur")
        h = self.oku("hatalar", {})
        self.assertEqual(h["v"]["sayi"], 0, "geçici hata kalıcı hata sayacına yazılmamalı")
        self.assertTrue(h["v"]["gecici"])
        self.assertEqual(self.oku("islenen", []), ["w"])
        butce = self.oku("butce", {})
        self.assertEqual((butce["istek"], butce["atlanan_503"]), (4, 1))
        self.assertNotIn("Devre kesici", self.rapor)
        self.assertIn("503 nedeniyle atlanan video: 1", self.rapor)

    @mock.patch.object(Y, "OYUN_GUNLUK_VIDEO", 99)
    @mock.patch.object(Y, "DOYMUS_VIDEO", 99)
    def test_sure_siniri_ve_ara_kayit(self):
        ids = [f"s{i}" for i in range(12)]
        kartlar = ["RTX 3060", "GTX 1650", "RTX 4060", "RX 6600", "GTX 1080 Ti", "RX 6700 XT", "RTX 3070", "GTX 1050 Ti",
                   "RX 7600", "RTX 3080 Ti", "GTX 1660 Super", "RTX 4070"]
        SahteYT.sayfalar = [ids]
        SahteYT.videolar = {v: video(v, baslik=BASLIK.replace("RTX 3060", k)) for v, k in zip(ids, kartlar)}
        kayitlar = []
        gercek_yaz = Y._yaz
        with mock.patch.object(Y, "_yaz", lambda yol, veri: (kayitlar.append(yol), gercek_yaz(yol, veri))[1]):
            _, gem = self.calistir(adet=100)
        self.assertEqual(len(gem.istekler), 12)
        self.assertGreaterEqual(kayitlar.count(self.yollar["olcumler"]), 2, "10. videoda ara kayıt + son kayıt")
        # süre sınırı: zaman dolmuşsa yeni video başlamaz
        Y._yaz(self.yollar["islenen"], [])
        Y._yaz(self.yollar["olcumler"], [])
        Y._yaz(self.yollar["butce"], {})
        saat = iter([0] + [10 ** 6] * 100)
        with mock.patch.object(Y.time, "monotonic", lambda: next(saat)), \
                contextlib.redirect_stdout(io.StringIO()) as cikti:
            Y.calistir(100, sure_dk=200)
        self.assertEqual(len(SahteGemini.son.istekler), 0)
        self.assertIn("süre sınırına (200 dk)", cikti.getvalue())

    def test_video_suresi_dolunca_gun_dolu(self):
        self.assertTrue(Y.kota_dolu_mu({"tarih": "g", "saniye": Y.GUNLUK_VIDEO_SANIYE}, "g"))
        self.assertFalse(Y.kota_dolu_mu({"tarih": "g", "saniye": Y.GUNLUK_VIDEO_SANIYE - 1}, "g"))
        self.assertFalse(Y.kota_dolu_mu({"tarih": "dun", "saniye": Y.GUNLUK_VIDEO_SANIYE}, "g"))

    def test_arka_arkaya_8_gecici_hatada_calistirma_durur(self):
        ids = ["v1", "v2", "v3", "v4"]
        SahteYT.sayfalar = [ids]
        SahteYT.videolar = {v: video(v, baslik=BASLIK.replace("RTX 3060", k))
                            for v, k in zip(ids, ("RTX 3060", "GTX 1650", "RTX 4060", "RX 6600"))}
        SahteGemini.cevaplar = [Y.GeciciHata("HTTP 503")] * 3      # 3 video x 3 deneme = 9 >= 8
        _, gem = self.calistir(adet=10)
        self.assertEqual(len(gem.istekler), 3, "üçüncü videodan sonra durur, dördüncü denenmez")
        self.assertEqual(self.oku("butce", {})["atlanan_503"], 3)
        self.assertIn("Devre kesici: arka arkaya 9 geçici hata", self.rapor)

    def test_gecici_video_sonraki_pencerede_once_denenir(self):
        """Geçici işaretli video arşivin derinliklerinde olsa da (3. sayfa) sonraki pencerede ilk okunan olur."""
        SahteYT.sayfalar = [["a"], ["b"], ["v"]]
        SahteYT.videolar = {x: video(x) for x in "abv"}
        Y._yaz(self.yollar["hatalar"], {"v": {"sayi": 0, "gecici": "2026-12-08"}})
        yt, gem = self.calistir(adet=2)
        self.assertEqual([v for v, _ in gem.istekler], ["v", "a"])
        self.assertEqual(yt.detay_istekleri[0], ["v"], "önce geçici videonun ayrıntısı istenir")
        self.assertNotIn(["v"], yt.detay_istekleri[1:], "aynı video ikinci kez planlanmaz")
        self.assertNotIn("v", self.oku("hatalar", {}), "başarılı okuma geçici işaretini siler")
        self.assertIn("önce denendi", self.rapor)

    def test_hafif_model_cevap_verirse_olcum_onun_adiyla_kaydedilir(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v")}
        g = self.gercek_gemini_ile([http_hata(503), http_hata(503), gemini_yaniti], adet=1)
        self.assertEqual(g, ["ana", "yedek", "hafif"])
        self.assertEqual(self.oku("islenen", []), ["v"])
        self.assertEqual({k["model"] for k in self.oku("olcumler", [])}, {"hafif"})

    def test_503ten_sonra_ikinci_deneme_basarili(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v")}
        g = self.gercek_gemini_ile([http_hata(503), gemini_yaniti], adet=1)
        self.assertEqual(g, ["ana", "yedek"])
        self.assertEqual(self.oku("islenen", []), ["v"])
        self.assertIn("Gemini'ye giden istek: 2 (başarılı 1)", self.rapor)

    def test_model_sayaci_butceye_her_deneme_ve_429_dolu_raporu(self):
        """503 denemesi de bütçenin model sayacına girer (çift sayılmaz); 429 alan model bütçede gün için dolu kalır
        ve raporda 429 geldiği andaki sayaçla yazılır."""
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v")}
        Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "model_istek": {"gemini-3.8-flash": 14},
                                      "model_dolu": {"gemini-3.8-flash": 14}})
        self.gercek_gemini_ile([http_hata(503), gemini_yaniti], adet=1)
        butce = self.oku("butce", {})
        self.assertEqual(butce["model_istek"], {"gemini-3.8-flash": 14, "ana": 1, "yedek": 1})
        self.assertEqual(butce["model_dolu"], {"gemini-3.8-flash": 14})
        self.assertIn("gemini-3.8-flash: 14/20 (Google 429 verdi: bugün dolu; 429 geldiğinde sayaç 14/20)", self.rapor)

    def test_gunluk_toplam_20_istek_pencereler_arasinda_paylasilir(self):
        """Önceki pencereler 19 istek harcadıysa bu pencere 1 istek atar; 20'ye ulaşınca gün kapanır."""
        SahteYT.sayfalar = [["v", "w"]]
        SahteYT.videolar = {"v": video("v"), "w": video("w", baslik=BASLIK.replace("RTX 3060", "GTX 1650"))}
        Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "saniye": 0, "cpu_saniye": 0, "cpu_istek": 0,
                                      "istek": Y.GUNLUK_ISTEK - 1})
        _, gem = self.calistir(adet=5)
        self.assertEqual(len(gem.istekler), 1)
        butce = self.oku("butce", {})
        self.assertEqual(butce["istek"], Y.GUNLUK_ISTEK)
        self.assertTrue(butce["dolu"])
        self.assertIn(f"günlük toplam {Y.GUNLUK_ISTEK} Gemini isteği doldu".lower(), self.rapor.lower())
        self.assertTrue(Y.kota_dolu_mu(butce, Y.kota_gunu()))
        self.assertFalse(Y.kota_dolu_mu({"tarih": Y.kota_gunu(), "istek": 19}, Y.kota_gunu()))

    def test_yedi_bolumlu_video_hakki_asarsa_yarim_kalir(self):
        """Hak 1 istek, video 2 istek: ilk grup okunur, ikincisi sınır sayılır (hata değil), sonra devam eder."""
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v", bolum_sayisi=7)}
        Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "istek": Y.GUNLUK_ISTEK - 1})
        _, gem = self.calistir()
        self.assertEqual(len(gem.istekler), 1)
        self.assertTrue(self.oku("olcumler", []))
        self.assertNotIn("v", self.oku("islenen", []))
        self.assertNotIn("v", self.oku("hatalar", {}))

    def test_gunluk_sinir_deneme_sayilmaz(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v")}
        g = self.gercek_gemini_ile([http_hata(429, "GenerateRequestsPerDayPerProjectPerModel-FreeTier"),
                                    gemini_yaniti], adet=1)
        self.assertEqual(g, ["ana", "yedek"])
        self.assertEqual(self.oku("islenen", []), ["v"])

    def test_iki_modelin_sinir_dolunca_calistirma_durur_hata_sayilmaz(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v", "w"]], {"v": video("v"), "w": video("w")}
        gunluk = "GenerateRequestsPerDayPerProjectPerModel-FreeTier"
        g = self.gercek_gemini_ile([http_hata(429, gunluk), http_hata(429, gunluk), http_hata(429, gunluk)])
        self.assertEqual(g, ["ana", "yedek", "hafif"], "w denenmemeli")
        self.assertEqual(self.oku("hatalar", {}), {})
        self.assertTrue(self.oku("butce", {})["dolu"])
        self.assertEqual(self.oku("butce", {})["tarih"], Y.kota_gunu())

    def test_kota_doluysa_ayni_kota_gununde_hic_istek_atilmaz(self):
        """Günlük güncellemeden sonraki tetik: sınır sabah dolduysa iş YouTube'a ve Gemini'ye gitmeden hatasız biter."""
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v")}
        Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "saniye": 600, "dolu": True})
        cikti = os.path.join(self.gecici.name, "cikti.txt")
        SahteYT.son = SahteGemini.son = None
        with mock.patch.dict(os.environ, {"GITHUB_OUTPUT": cikti}):
            self.calistir()
        self.assertIsNone(SahteYT.son, "YouTube API'ye hiç gidilmemeli")
        self.assertIsNone(SahteGemini.son, "Gemini'ye (model listesi dahil) hiç gidilmemeli")
        self.assertIn("daha önceki bir çalıştırmada doldu", self.rapor)
        with open(cikti, encoding="utf-8") as f:
            self.assertEqual(f.read(), "yeni_olcum=0\nyeni_istek=0\n")

    def test_listede_olmayan_oyun_icin_istek_acilir(self):
        SahteYT.sayfalar = [["v", "w", "x", "y"]]
        SahteYT.videolar = {"v": video("v", baslik="RTX 4060 - Gears Of War: E-Day - Is it Optimized?"),
                            "w": video("w", baslik="RTX 4060 - GTA 6 - Can it run?"),
                            "x": video("x", baslik="PS5 Pro - Gears Of War: E-Day - 4K"),
                            "y": video("y", baslik="Some Unknown Game - 1080p")}
        onceki = (Y.datetime.date.today() - Y.datetime.timedelta(days=5)).isoformat()    # ISTEK_GUN geçince istek silinir
        Y._yaz(self.yollar["istenen"], {"godfall": onceki})
        cikti = os.path.join(self.gecici.name, "cikti.txt")
        with mock.patch.dict(os.environ, {"GITHUB_OUTPUT": cikti}):
            _, gem = self.calistir(adet=3)
        self.assertEqual(gem.istekler, [])
        istenen = self.oku("istenen", {})
        self.assertEqual(sorted(istenen), ["gears of war e day", "godfall"], "GTA 6, konsol ve kartsız video istenmez")
        self.assertNotIn("v", self.oku("islenen", []), "oyun eklenince sonraki çalıştırmada okunabilsin")
        self.assertIn("otomatik oyun isteği: gears of war e day", self.rapor)
        with open(cikti, encoding="utf-8") as f:
            self.assertIn("yeni_istek=1", f.read())

    # ---- hafif model (Flash-Lite) okumaları ana modelle doğrulanır
    def hafif_oku(self, *fps):
        """v videosunun 1080p bölümleri hafif modelle okunur."""
        v = video_bolumlu("v", [(30, "1080p Low"), (150, "1080p Ultra")], 400)
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": v}
        SahteGemini.cevaplar, SahteGemini.modeller = [fpsli_cevap(*fps)], ["sahte-hafif"]
        self.calistir()
        return {k["bas"]: k for k in self.oku("olcumler", [])}

    def test_hafif_model_okumasi_kontrol_kalir_kye_girmez(self):
        k = self.hafif_oku(80, 50)
        self.assertEqual({x["durum"] for x in k.values()}, {"kontrol"})
        self.assertEqual({x["dogrulama"] for x in k.values()}, {"bekliyor"})
        self.assertEqual(k[30]["kesit"], [85, 150])
        self.assertEqual(k[30]["model"], "sahte-hafif")
        self.assertIn(Y.HAFIF_NOT, k[30]["not"])
        self.assertIn("v", self.oku("islenen", []), "video işlendi sayılır; doğrulama ayrı yürür")
        self.assertIn("Hafif model okumaları: 2 (doğrulanan 0)", self.rapor)
        # k: topluluk kalibrasyonu sadece otomatik/onaylı ölçümleri alır
        self.assertEqual([x for x in k.values() if x["durum"] in ("otomatik", "onayli")], [])

    def test_ana_model_ile_uyusursa_otomatik(self):
        self.hafif_oku(80, 50)
        SahteGemini.cevaplar = [fpsli_cevap(84, 46)]          # %5 ve %8.7 fark: ikisi de %10 içinde
        cikti = os.path.join(self.gecici.name, "cikti.txt")
        with mock.patch.dict(os.environ, {"GITHUB_OUTPUT": cikti}):
            _, gem = self.calistir()
        self.assertEqual(gem.istekler, [("v", [(85, 150), (205, 325)])], "aynı kesitler, tek istek")
        self.assertEqual(gem.yalniz_ana, [True], "doğrulama sadece ana modelle")
        k = {x["bas"]: x for x in self.oku("olcumler", [])}
        self.assertEqual((k[30]["durum"], k[30]["dogrulama"], k[30]["fps"], k[30]["dogrulama_fps"]),
                         ("otomatik", "dogrulandi", 80.0, 84.0))
        self.assertEqual(k[30]["dogrulayan"], "sahte")
        self.assertNotIn("not", k[30])
        self.assertNotIn("kesit", k[30])
        self.assertIn("Hafif model okumaları: 2 (doğrulanan 2)", self.rapor)
        self.assertIn("bu pencerede: doğrulanan 2, uyuşmayan 0", self.rapor)
        with open(cikti, encoding="utf-8") as f:
            self.assertIn("yeni_olcum=2", f.read(), "durum değişince Günlük güncelleme çalışmalı")

    def test_uyusmazsa_ana_modelin_okumasi_kalir(self):
        self.hafif_oku(80, 50)
        SahteGemini.cevaplar = [fpsli_cevap(95, 49)]          # Low %16 farklı, Ultra %2
        self.calistir()
        k = {x["bas"]: x for x in self.oku("olcumler", [])}
        self.assertEqual((k[30]["fps"], k[30]["model"], k[30]["dogrulama"], k[30]["hafif_fps"], k[30]["durum"]),
                         (95.0, "sahte", "uyusmadi", 80.0, "otomatik"))
        self.assertIn("ana modelin okuması kaldı", k[30]["not"])
        self.assertEqual((k[150]["fps"], k[150]["dogrulama"], k[150]["durum"]), (50.0, "dogrulandi", "otomatik"))
        self.assertIn("Hafif model okumaları: 2 (doğrulanan 1)", self.rapor)

    def test_dogrulanan_degerlerle_ayar_sirasi_yeniden_kontrol_edilir(self):
        self.hafif_oku(80, 50)
        SahteGemini.cevaplar = [fpsli_cevap(80, 90)]          # Ultra uyuşmaz: ana model Ultra > Low okudu
        self.calistir()
        k = {x["bas"]: x for x in self.oku("olcumler", [])}
        self.assertEqual(k[30]["durum"], "kontrol")
        self.assertIn("ayar sırası tutarsız", k[30]["not"])

    def test_ana_model_okuyamazsa_iki_denemede_birakilir(self):
        self.hafif_oku(80, 50)
        bos = lambda kes: {"bolumler": [{"bolum": i, "okumalar": []} for i in range(len(kes))]}
        SahteGemini.cevaplar = [bos]
        self.calistir()
        self.assertEqual({x["dogrulama"] for x in self.oku("olcumler", [])}, {"bekliyor"})
        SahteGemini.cevaplar = [bos]
        self.calistir()
        k = self.oku("olcumler", [])
        self.assertEqual({x["dogrulama"] for x in k}, {"okunamadi"})
        self.assertEqual({x["durum"] for x in k}, {"kontrol"})
        _, gem = self.calistir()
        self.assertEqual(gem.istekler, [], "bırakılan doğrulama tekrar istek harcamaz")

    def test_ana_model_mesgulse_dogrulama_beklenir_okuma_devam_eder(self):
        """Gerçek _sor: doğrulamada ana model 503 -> tek deneme, yedeğe geçilmez; sonra normal okuma yapılır."""
        Y._yaz(self.yollar["olcumler"], [{
            "video": "eski", "kanal": "UCYcVUqtQ0Bjl_h9qyWu969Q", "bas": 30, "oyun_id": 1091500,
            "gpu": "RTX 3060 12GB", "cpu": None, "ram": None, "cozunurluk": 1080, "ayar": "dusuk",
            "olcekleme": "kapali", "olcekleyici": None, "fg": False, "rt": False, "fps": 80.0, "low1": None,
            "okuma": 5, "yayilim": 0.0, "durum": "kontrol", "dogrulama": "bekliyor", "kesit": [35, 150],
            "not": Y.HAFIF_NOT, "tarih": "2026-12-08", "model": "hafif"}])
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v")}
        g = self.gercek_gemini_ile([http_hata(503), gemini_yaniti], adet=1)
        self.assertEqual(g, ["ana", "ana"], "doğrulama: sadece ana, tek deneme; sonra v ana modelle okunur")
        k = {x["video"]: x for x in self.oku("olcumler", [])}
        self.assertEqual(k["eski"]["dogrulama"], "bekliyor")
        self.assertEqual(self.oku("islenen", []), ["v"])
        self.assertEqual(self.oku("hatalar", {}), {}, "doğrulamadaki 503 videoyu geçici işaretlemez")

    # ---- öncelikli (yeni eklenen) ekran kartları
    YABANCI = "UCyabanciKanalKimligi00a"

    def kart_kur(self, *kartlar, arama=None, kanal=(), eklenme="2026-12-20"):
        """kartlar: data/yeni_parcalar.json'daki kartlar; arama: {kart: [video]} (bütün YouTube'da arama sonucu);
        kanal: zWORMz'un arşivindeki videolar."""
        Y._yaz(self.yollar["yeni_parcalar"], {"gpu": [{"ad": k, "puan": 1, "eklenme": eklenme} for k in kartlar], "cpu": []})
        SahteYT.sayfalar = [[v["id"] for v in kanal]]
        SahteYT.videolar = {v["id"]: v for v in kanal}
        for k, videolar in (arama or {}).items():
            SahteYT.aramalar[(None, Y.kart_sorgusu(k))] = [v["id"] for v in videolar]
            SahteYT.videolar.update({v["id"]: v for v in videolar})

    def yabanci_video(self, vid, kart="GTX 1650", oyun="Cyberpunk 2077", **k):
        v = video(vid, baslik=f"{kart} | {oyun} - 1080p Low, Medium, High, Ultra", **k)
        v["snippet"]["channelId"] = self.YABANCI
        return v

    def test_yeni_kart_listeye_girer_ve_youtube_genelinde_aranir(self):
        self.kart_kur("GTX 1650", arama={"GTX 1650": [self.yabanci_video("y1")]})
        yt, gem = self.calistir(adet=20)
        self.assertEqual(yt.arama_istekleri, [(None, "GTX 1650 FPS test 1080p")])
        self.assertEqual([v for v, _ in gem.istekler], ["y1"])
        self.assertEqual(self.oku("kartlar", {})["kartlar"], {"GTX 1650": {"eklenme": "2026-12-20", "deneme": 0}})
        self.assertIn("Öncelikli kartlar", self.rapor)

    def test_onaysiz_kanal_olcumu_kontrol_kalir_kalibrasyona_girmez(self):
        """Kontrol modelleri açıkken bile: örneklem / yeniden okuma onaysız kanalın ölçümünü "otomatik" yapamaz, kanal
        zWORMz'la 3+ çakışsa da kendiliğinden onaylanmaz ve ayar.json'a yazılmaz."""
        self.kart_kur("GTX 1650", arama={"GTX 1650": [self.yabanci_video("y1")]})
        SahteGemini.model_ayar, SahteGemini.kontrolcular_ayar = Y.OKUYUCU_MODEL, ["k1", "k2"]
        Y._yaz(self.yollar["ayar"], {"kalibrasyona_kat": True, "kanallar": {KANAL: {"durum": "dogrulandi"}}})
        Y._yaz(self.yollar["olcumler"], [self.kabul_olcum(1091500, "GTX 1650", a, video_id="zw", bas=i) | {"fps": f}
                                         for i, (a, f) in enumerate((("dusuk", 120), ("orta", 110), ("yuksek", 100), ("ultra", 90)))])
        self.calistir(adet=20)
        self.calistir(adet=20)
        k = [x for x in self.oku("olcumler", []) if x["video"] == "y1"]
        self.assertEqual(len(k), 4)
        self.assertEqual({(x["durum"], x["onaysiz"], x["kanal"]) for x in k}, {("kontrol", True, self.YABANCI)})
        self.assertFalse(any("ornek" in x or "yeniden" in x or "dogrulama" in x for x in k))
        self.assertNotIn(self.YABANCI, self.oku("ayar", {})["kanallar"])
        gruplar = Y.TK.youtube_gruplari(self.yollar["olcumler"], self.yollar["ayar"])
        self.assertEqual({g["video"] for g in gruplar}, {"zw"})

    def test_mevcut_kanalda_videosu_varsa_arama_yapilmaz_once_o_okunur(self):
        kanal = [video("baska", baslik=BASLIK), video("zw1", baslik=BASLIK.replace("RTX 3060", "GTX 1650"))]
        self.kart_kur("GTX 1650", arama={"GTX 1650": [self.yabanci_video("y1")]}, kanal=kanal)
        yt, gem = self.calistir(adet=1)
        self.assertEqual(yt.arama_istekleri, [])
        self.assertEqual([v for v, _ in gem.istekler], ["zw1"], "kartın videosu sıranın başında")
        self.assertEqual({x["durum"] for x in self.oku("olcumler", [])}, {"otomatik"}, "onaylı kanal: mevcut kurallar")

    def test_bulunamayan_kart_14_gun_aranmaz_3_denemede_duser(self):
        self.kart_kur("GTX 1650")
        bugun = Y.datetime.date.today()
        yt, _ = self.calistir()
        self.assertEqual(len(yt.arama_istekleri), 1)
        self.assertEqual(self.oku("kartlar", {})["kartlar"]["GTX 1650"],
                         {"eklenme": "2026-12-20", "deneme": 1, "bulunamadi": bugun.isoformat()})
        for gun, deneme, aranir in ((13, 1, False), (14, 1, True), (14, 2, True)):
            onceki = (bugun - Y.datetime.timedelta(days=gun)).isoformat()
            Y._yaz(self.yollar["kartlar"], {"kartlar": {"GTX 1650": {"eklenme": "2026-12-20", "deneme": deneme,
                                                                     "bulunamadi": onceki}}})
            Y._yaz(self.yollar["butce"], {})
            yt, _ = self.calistir()
            self.assertEqual(len(yt.arama_istekleri), int(aranir), (gun, deneme))
        d = self.oku("kartlar", {})
        self.assertEqual(d["kartlar"], {})
        self.assertEqual(d["biten"], {"GTX 1650": {"neden": "video bulunamadı", "tarih": bugun.isoformat()}})
        # Düşen kart yeni_parcalar.json'da dursa da bir daha listeye girmez
        Y._yaz(self.yollar["butce"], {})
        yt, _ = self.calistir()
        self.assertEqual((yt.arama_istekleri, self.oku("kartlar", {})["kartlar"]), ([], {}))

    def test_gunde_en_fazla_5_kart_kart_basina_1_arama(self):
        kartlar = ["GTX 1050 Ti", "GTX 1650", "GTX 1660 Super", "RTX 3070", "RTX 4060", "RTX 4070", "RX 6600"]
        self.kart_kur(*kartlar, arama={"GTX 1050 Ti": [self.yabanci_video("y1", "GTX 1050 Ti")]})
        yt, _ = self.calistir(adet=20)
        self.assertEqual([q for _, q in yt.arama_istekleri], [Y.kart_sorgusu(k) for k in kartlar[:5]])
        yt, _ = self.calistir(adet=20)
        self.assertEqual(yt.arama_istekleri, [], "aynı gün ikinci çalıştırmada aranmaz (videosu bulunan kart da)")
        self.assertIn("bugün 5/5 arama", self.rapor)

    def test_kart_aramasi_populer_kotayi_ve_sinirlari_bozmaz(self):
        """Popüler kota önce dolar; kart videosu havuzdaki bir oyunun olsa da popüler sayaca ve 7 günlük seçilme
        yasağına yazılmaz; geniş aramanın 20'lik hakkından harcanmaz."""
        self.populer_kur(videolu={730: 1})
        SahteYT.videolar["y1"] = self.yabanci_video("y1", oyun="Dota 2")
        SahteYT.aramalar[(None, Y.kart_sorgusu("GTX 1650"))] = ["y1"]
        Y._yaz(self.yollar["yeni_parcalar"], {"gpu": [{"ad": "GTX 1650", "eklenme": "2026-12-20"}]})
        _, gem = self.calistir(adet=20)
        self.assertEqual([v for v, _ in gem.istekler], ["p730_0", "y1"], "önce popüler kota")
        b = self.oku("butce", {})
        self.assertEqual((b["populer"], b["populer_oyunlar"], b["kart_aranan"]), (1, [730], ["GTX 1650"]))
        self.assertEqual(b["arama"], 0, "kart araması ayrı sayılır")
        self.assertNotIn("570", self.oku("populer", {})["secilen"])

    def test_youtube_birim_siniri_dolarsa_kart_aranmaz_deneme_sayilmaz(self):
        self.kart_kur("GTX 1650")
        Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "arama": Y.GUNLUK_ARAMA,
                                      "yt_birim": Y.YT_GUNLUK_BIRIM - Y.ARAMA_BIRIM + 1})
        yt, _ = self.calistir()
        self.assertEqual(yt.arama_istekleri, [])
        self.assertEqual(self.oku("kartlar", {})["kartlar"]["GTX 1650"]["deneme"], 0)
        # Popüler aramanın kalan hakkı kart araması için harcanmaz
        Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "arama": Y.GUNLUK_ARAMA - 5,
                                      "yt_birim": Y.YT_GUNLUK_BIRIM - 6 * Y.ARAMA_BIRIM + 1})
        yt, _ = self.calistir()
        self.assertEqual(yt.arama_istekleri, [])

    def test_gemini_siniri_ya_da_gecici_hata_deneme_sayilmaz(self):
        for hata in (Y.LimitDoldu("sınır"), Y.GeciciHata("503")):
            self.kart_kur("GTX 1650", arama={"GTX 1650": [self.yabanci_video("y1")]})
            Y._yaz(self.yollar["butce"], {})
            SahteGemini.cevaplar = [hata]
            self.calistir(adet=20)
            self.assertEqual(self.oku("kartlar", {})["kartlar"]["GTX 1650"]["deneme"], 0, hata)
            self.assertNotIn("y1", self.oku("hatalar", {}), "onaysız kanalın videosu geçici listede birikmez")

    def test_kart_aramasi_hata_verirse_calistirma_dusmez(self):
        """search.list 403 (kota) ya da ağ hatası: deneme sayılmaz, o ana kadarki ve sonraki okumalar kaybolmaz."""
        self.kart_kur("GTX 1650", kanal=[video("zw1")])
        for hata in (urllib.error.HTTPError("u", 403, "quota key=GIZLI", {}, io.BytesIO(b"")), TimeoutError("GIZLI")):
            Y._yaz(self.yollar["islenen"], [])
            Y._yaz(self.yollar["olcumler"], [])
            Y._yaz(self.yollar["butce"], {})
            with mock.patch.object(SahteYT, "ara", side_effect=hata):
                _, gem = self.calistir(adet=20)
            self.assertEqual([v for v, _ in gem.istekler], ["zw1"])
            self.assertEqual(len(self.oku("olcumler", [])), 4)
            self.assertEqual(self.oku("kartlar", {})["kartlar"]["GTX 1650"]["deneme"], 0)
            self.assertIn("Öncelikli kart araması yapılamadı", self.rapor)
            self.assertNotIn("GIZLI", self.rapor)

    def test_sayacsiz_video_bulunmus_sayilmaz(self):
        self.kart_kur("GTX 1650", arama={"GTX 1650": [self.yabanci_video("y1")]})
        SahteGemini.cevaplar = [lambda kesitler: {"bolumler": [{"bolum": i, "okumalar": [{"t": 1, "fps": None}] * 5}
                                                               for i in range(len(kesitler))]}]
        self.calistir(adet=20)
        self.assertEqual(self.oku("olcumler", []), [])
        self.assertEqual(self.oku("kartlar", {})["kartlar"]["GTX 1650"]["deneme"], 1)

    def test_kart_aramasinda_okunmayacaklar(self):
        """Başka kart, listede olmayan oyun, 1080p bölümü olmayan, 20 dakikadan uzun, oyunun çıkışından eski video ve
        mevcut kanalın videosu (arşivden zaten bakıldı) okunmaz."""
        oyunlar = [{**o, "cikis": "2020-12-10"} if o["id"] == 1091500 else o for o in ORNEK_OYUNLAR]
        Y._yaz(os.path.join(self.gecici.name, "yayin", "oyunlar.json"), oyunlar)
        uzun = self.yabanci_video("uzun")
        uzun["contentDetails"]["duration"] = "PT25M"
        kucuk = self.yabanci_video("720p")
        kucuk["snippet"]["description"] = kucuk["snippet"]["description"].replace("1080p", "720p")
        self.kart_kur("GTX 1650", arama={"GTX 1650": [
            self.yabanci_video("baska", "GTX 1660 Super"), self.yabanci_video("oyunsuz", oyun="Bilinmeyen Oyun 9"), kucuk, uzun,
            self.yabanci_video("eski", yayin="2019-01-01T00:00:00Z"),
            video("zw", baslik=BASLIK.replace("RTX 3060", "GTX 1650"))]})
        _, gem = self.calistir(adet=20)
        self.assertEqual(gem.istekler, [])

    def test_kabul_edilen_3_farkli_video_birikince_listeden_cikar(self):
        self.kart_kur("GTX 1650", kanal=[video("zw3", baslik=BASLIK.replace("RTX 3060", "GTX 1650"))])
        Y._yaz(self.yollar["olcumler"],
               [self.kabul_olcum(1091500, "GTX 1650", "orta", video_id="zw1", bas=b) for b in (1, 2, 3)]
               + [{**self.kabul_olcum(730, "GTX 1650", "orta", kanal=self.YABANCI, video_id=f"y{i}"), "durum": "kontrol",
                   "onaysiz": True} for i in range(4)])
        Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "istek": Y.GUNLUK_ISTEK - 1})
        with mock.patch.object(Y, "KART_HEDEF_VIDEO", 3):
            self.calistir(adet=1)       # zw1 + zw3: 2 farklı kabul edilen video, onaysızlar sayılmaz
        self.assertIn("GTX 1650", self.oku("kartlar", {})["kartlar"])
        olc = self.oku("olcumler", [])
        Y._yaz(self.yollar["olcumler"], olc + [self.kabul_olcum(570, "GTX 1650", "orta", video_id="zw2")])
        Y._yaz(self.yollar["butce"], {})
        yt, _ = self.calistir(adet=1)
        self.assertEqual(yt.arama_istekleri, [])
        d = self.oku("kartlar", {})
        self.assertEqual((d["kartlar"], d["biten"]["GTX 1650"]["neden"]), ({}, "3 video"))

    # ---- popüler oyun kotası
    HAVUZ = {730: "Counter-Strike 2", 570: "Dota 2", 105600: "Terraria", 892970: "Valheim", 252950: "Rocket League",
             413150: "Stardew Valley", -1: "VALORANT"}

    def populer_kur(self, videolu=None, kanal_sayfasi=()):
        """Havuz = HAVUZ'daki oyunlar; videolu: {oyun id: video sayısı} (kanalın son 50 videosunda). kanal_sayfasi: kanalın
        öteki videoları ({kimlik: başlık})."""
        videolu = {i: 1 for i in self.HAVUZ} if videolu is None else videolu
        for p in (mock.patch.object(Y, "POPULER_EN_AZ", 5),
                  mock.patch.object(Y, "populer_havuz", lambda oyunlar, n=100: [o for o in oyunlar if o["id"] in self.HAVUZ])):
            p.start()
            self.addCleanup(p.stop)
        SahteYT.videolar, SahteYT.sayfalar = {}, [list(kanal_sayfasi)]
        for oid, adet in (videolu.items() if isinstance(videolu, dict) else ((o, 1) for o in videolu)):
            ad = self.HAVUZ[oid]
            ids = [f"p{oid}_{i}" for i in range(adet)]
            SahteYT.sayfalar[0] += ids
            for v in ids:
                SahteYT.videolar[v] = video(v, baslik=f"RTX 3060 - {ad} - 1080p Low, Medium, High, Ultra")
        for v, baslik in dict(kanal_sayfasi).items():
            SahteYT.videolar[v] = video(v, baslik=baslik)

    def test_populer_kota_en_az_5_once_doldurulur(self):
        self.populer_kur(kanal_sayfasi={"n1": BASLIK.replace("Cyberpunk 2077", "Hogwarts Legacy")})
        Y._yaz(self.yollar["ayar"], {"kanallar": {"UCYcVUqtQ0Bjl_h9qyWu969Q": {"durum": "dogrulandi"}}})
        yt, gem = self.calistir(adet=20)
        okunan = [v for v, _ in gem.istekler]
        self.assertTrue(all(v.startswith("p") for v in okunan[:5]), "popüler kota pencerenin başında")
        self.assertIn("Kapsam sırası: bu pencerede 3 video", self.rapor, "popüler kota 5 oyunda durur; kalan 2 + n1 kapsam sırasında")
        self.assertEqual(sorted(okunan), sorted([f"p{i}_0" for i in self.HAVUZ] + ["n1"]), "her video bir kez")
        butce = self.oku("butce", {})
        self.assertEqual((butce["populer"], len(butce["populer_oyunlar"])), (7, 7), "sayaç kapsam sırasında da sayar")
        self.assertIn("Popüler: 7/5-10 okundu (", self.rapor)
        self.assertEqual((yt.arama_istekleri, butce["arama"]), ([], 0), "popüler oyun için search.list yok")
        self.assertIn("search.list: 0 × 100", self.rapor)
        self.assertLess(yt.birim, Y.ARAMA_BIRIM)

    def test_populer_ust_sinir_kapsam_sirasini_durdurmaz(self):
        """Popüler sayaç 10'a ulaşsa da kapsam sırası (onaylı kanalların bekleyen videoları) havuz oyunlarını okumaya
        devam eder: tek çalıştırma sınırlara kadar okur; üst sınır yalnız popüler kota (arama) evresinde."""
        self.populer_kur(videolu={}, kanal_sayfasi={
            "a": "RTX 3060 - Counter-Strike 2 - 1080p", "b": "RTX 3060 - Dota 2 - 1080p",
            "n": BASLIK.replace("Cyberpunk 2077", "Hogwarts Legacy")})
        Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "istek": 9, "populer": 9,
                                      "populer_oyunlar": [252950], "arama": 0})
        _, gem = self.calistir(adet=20)
        okunan = [v for v, _ in gem.istekler]
        self.assertEqual(sorted(v for v in okunan if v in "ab"), ["a", "b"], "ikisi de okunur (sınır 10'u aşsa da)")
        self.assertIn("n", okunan, "havuz dışı video okunur")
        self.assertEqual(self.oku("butce", {})["populer"], 11, "sayaç saymaya devam eder")

    def test_alt_sinir_altindayken_son_pencerede_once_populer(self):
        """Günün son penceresi: 17 istek harcanmış, popüler 2 -> kalan 3 isteğin hepsi önce popüler kotaya."""
        self.populer_kur(kanal_sayfasi={"n": BASLIK.replace("Cyberpunk 2077", "Hogwarts Legacy")})
        Y._yaz(self.yollar["hatalar"], {"n": {"sayi": 0, "gecici": "2026-12-09"}})
        Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "istek": Y.GUNLUK_ISTEK - 3, "populer": 2,
                                      "populer_oyunlar": [], "arama": 0})
        _, gem = self.calistir(adet=20)
        self.assertEqual([v[0] for v, _ in gem.istekler], ["p", "p", "p"], "geçici video bile popülerden sonra")
        self.assertEqual(self.oku("butce", {})["populer"], 5)

    def test_kanallarda_videosu_olmayan_populer_oyun_istek_ve_arama_harcamaz(self):
        """Eski "video_yok" önbelleği (14 gün) kalktı: bakış ucuz, oyunu geniş arama arar (14 gün kuralı test_genis_arama'da)."""
        self.populer_kur(videolu={730: 1})
        Y._yaz(self.yollar["populer"], {"secilen": {}, "video_yok": {"570": Y.datetime.date.today().isoformat()}})
        yt, gem = self.calistir(adet=20)
        self.assertEqual([v for v, _ in gem.istekler], ["p730_0"], "video bulunamayan oyuna Gemini isteği gitmez")
        self.assertEqual(self.oku("populer", {}), {"secilen": {"730": Y.datetime.date.today().isoformat()}})
        yt2, gem2 = self.calistir(adet=20)
        self.assertEqual((yt.arama_istekleri, yt2.arama_istekleri, gem2.istekler), ([], [], []))

    # ---- popüler arama kapsamı: onaylı kanal -> kontrol kanalları, son 50 video önbelleği
    ZW, TI, TG = "UCYcVUqtQ0Bjl_h9qyWu969Q", "UCTRVJFBQxb-aCNzBQ--g4pg", "UCueyCLPsCxjk1ZwtAmu6Gvw"

    def uc_kanal(self, kanal_sayfalari=None):
        for p in (mock.patch.object(Y, "KANALLAR", {self.ZW: "zWORMz Gaming", self.TI: "Tech Imperium",
                                                    self.TG: "Testing Games"}),
                  mock.patch.object(Y, "KANAL_TUR", {self.TG: "cpu"}),
                  mock.patch.object(Y, "POPULER_EN_AZ", 1),
                  mock.patch.object(Y, "populer_havuz",
                                    lambda oyunlar, n=100: [o for o in oyunlar if o["id"] in (730, 570)])):
            p.start()
            self.addCleanup(p.stop)
        Y._yaz(self.yollar["ayar"], {"kanallar": {self.ZW: {"durum": "dogrulandi"}, self.TI: {"durum": "kontrol"},
                                                  self.TG: {"durum": "kontrol"}}})
        SahteYT.sayfalar, SahteYT.kanal_sayfalari = [], kanal_sayfalari or {}
        SahteYT.videolar = {"ti730": video("ti730", baslik="Counter-Strike 2 - RTX 3060 + R5 5600X - 1080p"),
                            "zw730": video("zw730", baslik="RTX 3060 - Counter-Strike 2 - 1080p")}

    def test_onayli_kanalda_yoksa_kontrol_kanalindan_okunur(self):
        self.uc_kanal(kanal_sayfalari={self.TI: [["ti730"]]})
        with mock.patch.object(Y, "populer_sirasi", lambda havuz, *a: sorted(havuz, key=lambda o: o["id"] != 730)):
            yt, gem = self.calistir(adet=5)
        self.assertEqual(yt.arama_istekleri, [])
        self.assertEqual([v for v, _ in gem.istekler], ["ti730"])
        self.assertIn("Counter-Strike 2 [Tech Imperium]", self.rapor)
        self.assertIn("Kanal: Tech Imperium", self.rapor)
        k = self.oku("olcumler", [])
        self.assertEqual({x["kanal"] for x in k}, {self.TI})

    def test_populer_oyun_icin_uc_kanalin_da_son_50_videosuna_bir_kez_bakilir(self):
        self.uc_kanal()
        bakilan, asil = [], Y.YouTube.yuklemeler

        def yuklemeler(yt, kanal, en_fazla_sayfa=200):
            if en_fazla_sayfa == 1:
                bakilan.append(kanal)
            return asil(yt, kanal, en_fazla_sayfa=en_fazla_sayfa)
        with mock.patch.object(Y.YouTube, "yuklemeler", yuklemeler):
            yt, gem = self.calistir(adet=5)
        self.assertEqual(bakilan, [self.ZW, self.TI, self.TG], "önce onaylı kanal; iki oyun için de aynı liste kullanılır")
        self.assertEqual((yt.arama_istekleri, gem.istekler), ([], []))

    def test_calistirma_gercek_depoya_yazmaz(self):
        """Yeni bir dosya yolu eklenip setUp'ta yamalanmazsa testler gerçek data/youtube'a yazar (genis_arama.json yazmıştı)."""
        self.assertEqual(gercek_yollar() - YALNIZ_OKUNAN, set())

    def test_son_50_videoda_bulunursa_search_list_kullanilmaz(self):
        self.uc_kanal(kanal_sayfalari={self.ZW: [["zw730", "x"]]})
        SahteYT.videolar["x"] = video("x", baslik=BASLIK.replace("Cyberpunk 2077", "Hogwarts Legacy"))
        with mock.patch.object(Y, "populer_sirasi", lambda havuz, *a: sorted(havuz, key=lambda o: o["id"] != 730)):
            yt, gem = self.calistir(adet=5)
        self.assertEqual(yt.arama_istekleri, [])
        self.assertEqual(yt.arama, 0)
        self.assertEqual(gem.istekler[0][0], "zw730")
        self.assertIn("Counter-Strike 2 [zWORMz Gaming]", self.rapor)
        self.assertIn("search.list: 0 × 100", self.rapor)

    def test_yeni_kota_gununde_sayac_sifirlanir(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v")}
        Y._yaz(self.yollar["butce"], {"tarih": "2026-01-01", "saniye": 9999, "dolu": True})
        _, gem = self.calistir()
        self.assertEqual(len(gem.istekler), 1)
        self.assertNotIn("dolu", self.oku("butce", {}))

    def test_bos_cevap_hata_sayilir_calistirma_devam_eder(self):
        """Cyberpunk (RTX 5090) hatası: boş cevap 'NoneType' hatası değil, düzgün bir başarısızlık olmalı."""
        SahteYT.sayfalar, SahteYT.videolar = [["v", "w"]], {"v": video("v"), "w": video("w")}
        bos = {"candidates": [{"finishReason": "MAX_TOKENS"}], "usageMetadata": {}}
        g = self.gercek_gemini_ile([bos, gemini_yaniti])
        self.assertEqual(g, ["ana", "ana"], "boş cevap tekrar denenmez (hak harcar)")
        h = self.oku("hatalar", {})["v"]
        self.assertEqual(h["sayi"], 1)
        self.assertIn("boş cevap", h["neden"])
        self.assertIn("MAX_TOKENS", h["neden"])
        self.assertNotIn("NoneType", h["neden"])
        self.assertEqual(self.oku("islenen", []), ["w"])
        self.assertIn("Gemini'ye giden istek: 2 (başarılı 2)", self.rapor)

    def test_istem_yuzde_bir_low_ister(self):
        v = video_bolumlu("v", [(30, "1080p Ultra")], 400)
        bos = video_bolumlu("w", [], 400)    # bölüm listesi yok: bul_ve_oku istemi
        SahteYT.sayfalar, SahteYT.videolar = [["v", "w"]], {"v": v, "w": bos}
        SahteGemini.cevaplar = [fpsli_cevap(60), lambda k: {"bolumler": []}]
        _, gem = self.calistir(adet=2)
        self.assertEqual(len(gem.istemler), 2)
        for istem in gem.istemler:
            self.assertIn("1% low", istem)
            self.assertIn("NOT the 0.1% low", istem)
            self.assertIn('"low1"', istem)

    def test_supheli_low1_kaydedilmez_not_dusulur(self):
        v = video_bolumlu("v", [(30, "1080p Low"), (150, "1080p Ultra")], 400)
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": v}
        SahteGemini.cevaplar = [lambda k: {"bolumler": [
            {"bolum": 0, "okumalar": [{"fps": 30, "low1": 4}] * 5},           # 0.1% low okunmuş gibi
            {"bolum": 1, "okumalar": [{"fps": 36, "low1": 24}] * 5}]}]         # Ultra > Low: sıra tutarsız
        self.calistir()
        k = {x["bas"]: x for x in self.oku("olcumler", [])}
        self.assertIsNone(k[30]["low1"])
        self.assertIn("low1 şüpheli (4, FPS 30)", k[30]["not"])
        self.assertIn("ayar sırası tutarsız", k[30]["not"], "sonraki not öncekini silmemeli")
        self.assertEqual(k[150]["low1"], 24.0)

    def test_birden_fazla_kart_notu_low1_notunu_silmez(self):
        v = video_bolumlu("v", [(30, "1080p Ultra")], 400)
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": v}
        SahteGemini.cevaplar = [lambda k: {"birden_fazla_gpu": True,
                                           "bolumler": [{"bolum": 0, "okumalar": [{"fps": 60, "low1": 70}] * 5}]}]
        self.calistir()
        k = self.oku("olcumler", [])[0]
        self.assertEqual(k["durum"], "kontrol")
        self.assertEqual(k["not"], "low1 şüpheli (70, FPS 60), kaydedilmedi; ekranda birden fazla kart")

    def test_yeni_olcum_sayisi_is_akisina_yazilir(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v")}
        cikti = os.path.join(self.gecici.name, "cikti.txt")
        with mock.patch.dict(os.environ, {"GITHUB_OUTPUT": cikti}):
            self.calistir()
        with open(cikti, encoding="utf-8") as f:
            self.assertEqual(f.read(), f"yeni_olcum={len(self.oku('olcumler', []))}\nyeni_istek=0\n")
        self.assertEqual(len(self.oku("olcumler", [])), 4)

    def test_olcekleme_destegi_bolum_adlarindan_kaydedilir(self):
        """Blood of Dawnwalker: bölümler "DLAA" diyordu ama uygulama "DLSS desteği bulunamadı" diyordu."""
        v = video_bolumlu("v", [(30, "1080p Medium DLAA"), (150, "1080p Low DLAA"), (270, "1440p High FSR Quality")],
                          400)
        bitmis = video_bolumlu("w", [(30, "4K Ultra XeSS Performance"), (150, "4K Ultra RT")], 300)
        SahteYT.sayfalar, SahteYT.videolar = [["w", "v"]], {"v": v, "w": bitmis}
        self.calistir(adet=1)
        self.assertEqual(self.oku("olcekleme", {}), {"1091500": {"dlss": "v", "fsr": "v", "xess": "w"}},
                         "okunmayan (1080p bölümü olmayan) videonun desteği de kaydedilir; ilk video kalır")

    def test_ozet_satiri_summarye_yazilir(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v")}
        ozet = os.path.join(self.gecici.name, "ozet.md")
        with mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": ozet}):
            self.calistir()
        with open(ozet, encoding="utf-8") as f:
            self.assertIn("Gemini'ye giden istek: 1 (başarılı 1)", f.read())

    def test_populer_kalibresiz_oyun_onceligi(self):
        """Kabul edilen videosu olmayan oyunlar yalnız popülerlik sırasıyla; başka kaynaktan k'sı olması geriye atmaz."""
        v_kalibreli = video_bolumlu("vk", [(30, "1080p Ultra")], 400, baslik="RTX 3060 | Kalibreli Oyun")
        v_az_pop = video_bolumlu("va", [(30, "1080p Ultra")], 400, baslik="RTX 3060 | Az Populer")
        v_cok_pop = video_bolumlu("vc", [(30, "1080p Ultra")], 400, baslik="RTX 3060 | Cok Populer")
        oyunlar_sahte = [
            {"id": 1, "ad": "Kalibreli Oyun", "takma": [], "sira": 7, "k": 1.1},
            {"id": 2, "ad": "Cok Populer", "takma": [], "sira": 5},
            {"id": 3, "ad": "Az Populer", "takma": [], "sira": 200},
        ]
        SahteYT.sayfalar = [["vk", "va", "vc"]]
        SahteYT.videolar = {"vk": v_kalibreli, "va": v_az_pop, "vc": v_cok_pop}
        gercek_oku = Y._oku
        with mock.patch.object(Y, "_oku", side_effect=lambda p, b=None: oyunlar_sahte if str(p).endswith("oyunlar.json") else gercek_oku(p, b)):
            _, gem = self.calistir(adet=3)
        self.assertEqual([v for v, _ in gem.istekler], ["vc", "vk", "va"])

    # ---- kapsam sırası (A), örneklem kontrolü (B), kanal doğrulaması (C)
    TI = "UCTRVJFBQxb-aCNzBQ--g4pg"

    def kabul_olcum(self, oyun_id, gpu, ayar, kanal="UCYcVUqtQ0Bjl_h9qyWu969Q", video_id="eski", bas=0):
        return {"video": video_id, "kanal": kanal, "bas": bas, "oyun_id": oyun_id, "gpu": gpu, "cpu": "AMD Ryzen 5 7600",
                "ram": 16, "cozunurluk": 1080, "ayar": ayar, "olcekleme": "kapali", "olcekleyici": None,
                "fg": False, "rt": False, "dlss5": False, "kenar": "varsayilan", "fps": 80.0, "low1": None,
                "okuma": 5, "yayilim": 0.1, "durum": "otomatik", "tarih": "2026-12-01", "model": "eski"}

    def test_kapsam_once_olcumsuz_populer_oyun_bir_okumadan_sonra_digeri(self):
        """Aynı oyunun iki videosu ve başka ölçümsüz oyun: oyun okununca diğer videosu geriye düşer."""
        SahteYT.sayfalar = [["c1", "c2", "h1"]]
        SahteYT.videolar = {"c1": self.kartli("c1", "RTX 3060"), "c2": self.kartli("c2", "GTX 1650"),
                            "h1": self.kartli("h1", "RTX 4060", "Hogwarts Legacy")}
        _, gem = self.calistir(adet=2)
        self.assertEqual([v for v, _ in gem.istekler], ["c1", "h1"])
        self.assertIn("bekleyen okunacak video: 1", self.rapor)
        self.assertEqual(self.oku("butce", {})["bekleyen"], 1)

    def test_kapsam_ayni_oyun_kart_ayar_ikinci_kez_okunmaz(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v")}
        Y._yaz(self.yollar["olcumler"], [self.kabul_olcum(1091500, "RTX 3060 12GB", a, bas=i)
                                         for i, a in enumerate(("dusuk", "orta", "yuksek", "ultra"))])
        _, gem = self.calistir(adet=3)
        self.assertEqual(gem.istekler, [], "bütün oyun + kart + ayar ölçülmüş: istek harcanmaz")
        self.assertIn("v", self.oku("islenen", []))
        self.assertIn("daha önce ölçülmüş", self.rapor)

    def test_kapsam_yalniz_olculmemis_ayar_okunur(self):
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v")}
        Y._yaz(self.yollar["olcumler"], [self.kabul_olcum(1091500, "RTX 3060 12GB", "yuksek")])
        _, gem = self.calistir(adet=1)
        self.assertEqual(len(gem.istekler[0][1]), 3, "Yüksek bölümü gönderilmez")

    def ornek_video_id(self, secilsin=True):
        return next(f"o{i}" for i in range(200) if Y.ornek_secilir(f"o{i}") == secilsin)

    def test_orneklem_kontrolu_isaretler_sonra_kontrol_modelleriyle_okur(self):
        SahteGemini.kontrolcular_ayar = ["kontrol-1", "kontrol-2"]
        vid, digeri = self.ornek_video_id(), self.ornek_video_id(False)
        SahteYT.sayfalar = [[vid, digeri]]
        SahteYT.videolar = {vid: video(vid), digeri: video(digeri, baslik=BASLIK.replace("RTX 3060", "GTX 1650"))}
        self.calistir(adet=2)
        olcumler = self.oku("olcumler", [])
        secilen = [k for k in olcumler if k["video"] == vid]
        self.assertTrue(secilen and all(k["ornek"] == "bekliyor" and k["kesit"] for k in secilen))
        self.assertTrue(all("ornek" not in k for k in olcumler if k["video"] == digeri), "örneklem dışı video")
        self.assertTrue(all(k["durum"] == "otomatik" for k in secilen), "kontrol beklerken k'ya girer")
        # sonraki pencere: kontrol modelleri ilk iki bölümü %15'ten fazla farklı okur
        SahteGemini.cevaplar = [fpsli_cevap(60, 110, 100, 90)]
        _, gem = self.calistir(adet=0)
        self.assertEqual(gem.kontrol_istekleri, [vid])
        k = {x["bas"]: x for x in self.oku("olcumler", []) if x["video"] == vid}
        ilk = k[min(k)]
        self.assertEqual((ilk["ornek"], ilk["durum"], ilk["ornek_model"], ilk["ornek_fps"]),
                         ("tutmadi", "kontrol", "kontrol-1", 60.0))
        self.assertIn("örneklem kontrolünde", ilk["not"])
        ikinci = k[sorted(k)[1]]
        self.assertEqual((ikinci["ornek"], ikinci["durum"]), ("tuttu", "otomatik"))
        self.assertNotIn("kesit", ikinci)
        self.assertIn("tutan 3, tutmayan 1", self.rapor)

    def test_kanal_dogrulamasi_yalniz_cakisan_bolum_okunur_video_islenmis_sayilmaz(self):
        Y._yaz(self.yollar["olcumler"], [self.kabul_olcum(1091500, "RTX 3060 12GB", "yuksek")])
        SahteYT.kanal_sayfalari = {"UCYcVUqtQ0Bjl_h9qyWu969Q": [[]], self.TI: [["t1", "t2"]]}
        SahteYT.videolar = {"t1": video("t1"), "t2": self.kartli("t2", "RTX 2080 Ti")}
        with mock.patch.object(Y, "KANALLAR", {"UCYcVUqtQ0Bjl_h9qyWu969Q": "zWORMz Gaming", self.TI: "Tech Imperium"}):
            _, gem = self.calistir(adet=5)
        self.assertEqual([v for v, _ in gem.istekler], ["t1"], "çakışma adayı olmayan t2 okunmaz")
        self.assertEqual(len(gem.istekler[0][1]), 1, "yalnız zWORMz'la çakışan Yüksek bölümü")
        self.assertNotIn("t1", self.oku("islenen", []), "kalan bölümler sonra okunabilir")
        self.assertEqual(self.oku("butce", {})["kanal_dogrulama"], 1)
        k = [x for x in self.oku("olcumler", []) if x["kanal"] == self.TI]
        self.assertEqual([(x["gpu"], x["ayar"]) for x in k], [("RTX 3060 12GB", "yuksek")])

    def lite_kapat(self, kanal):
        """kanalda son 7 günde 3/5 kontrol >%15 farklı"""
        return [{**self.kabul_olcum(9999, "GTX 1050 Ti", "dusuk", kanal=kanal, video_id=f"k{i}"),
                 "ornek": "tutmadi" if i < 3 else "tuttu", "ornek_tarih": Y.kota_gunu()} for i in range(5)]

    def test_lite_korumasi_kanal_kontrol_modelleriyle_okunur(self):
        SahteGemini.kontrolcular_ayar = ["kontrol-1", "kontrol-2"]
        Y._yaz(self.yollar["olcumler"], self.lite_kapat("UCYcVUqtQ0Bjl_h9qyWu969Q"))
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v")}
        _, gem = self.calistir(adet=1)
        self.assertEqual(gem.kontrol_istekleri, ["v"], "okuma kontrol modelleriyle")
        self.assertEqual({k["model"] for k in self.oku("olcumler", []) if k["video"] == "v"}, {"kontrol-1"})
        self.assertTrue(all("ornek" not in k for k in self.oku("olcumler", []) if k["video"] == "v"),
                        "kontrol modelinin okuması örnekleme girmez")
        self.assertIn("⚠️ Lite zWORMz Gaming kanalında ana okuyucu değil", self.rapor)

    def test_lite_korumasi_butce_dolunca_yalniz_o_kanal_durur(self):
        SahteGemini.kontrolcular_ayar = ["kontrol-1", "kontrol-2"]
        Y._yaz(self.yollar["olcumler"], self.lite_kapat(self.TI)
               + [self.kabul_olcum(1091500, "RTX 3060 12GB", "yuksek")])
        SahteYT.kanal_sayfalari = {"UCYcVUqtQ0Bjl_h9qyWu969Q": [["z1"]], self.TI: [["t1"]]}
        SahteYT.videolar = {"z1": self.kartli("z1", "GTX 1650"), "t1": video("t1")}
        SahteGemini.cevaplar = [Y.LimitDoldu("kontrol bütçesi doldu")]
        with mock.patch.object(Y, "KANALLAR", {"UCYcVUqtQ0Bjl_h9qyWu969Q": "zWORMz Gaming", self.TI: "Tech Imperium"}):
            _, gem = self.calistir(adet=5)
        self.assertEqual([v for v, _ in gem.istekler], ["t1", "z1"], "TI bütçeye takıldı, zWORMz Lite ile sürdü")
        self.assertIn("z1", self.oku("islenen", []))
        self.assertNotIn("t1", self.oku("islenen", []))
        self.assertIn("3.8 Flash + Hydrogen bütçesi doldu", self.rapor)

    def test_lite_yedi_an_kirpma_ve_kontrol_kesiti(self):
        SahteGemini.model_ayar = Y.OKUYUCU_MODEL
        SahteYT.sayfalar, SahteYT.videolar = [["v"]], {"v": video("v", bolum_sayisi=2)}
        # bölüm 0: tek uç değer (kırpılınca tutarlı); bölüm 1: geniş yayılım (kırpılsa da kontrol)
        SahteGemini.cevaplar = [lambda ks: {"bolumler": [
            {"bolum": 0, "okumalar": [{"fps": f} for f in (100, 101, 99, 100, 102, 98, 20)]},
            {"bolum": 1, "okumalar": [{"fps": f} for f in (40, 80, 60, 100, 50, 90, 70)]}]}]
        _, gem = self.calistir(adet=1)
        self.assertIn("at 7 different moments", gem.istemler[0])
        k = sorted(self.oku("olcumler", []), key=lambda x: x["bas"])
        self.assertEqual((k[0]["durum"], k[0]["fps"], k[0]["okuma"]), ("otomatik", 100.0, 7))
        self.assertEqual(k[1]["durum"], "kontrol")
        self.assertTrue(k[1]["kesit"], "kontrol okumasının kesiti yeniden okuma için saklanır")

    def test_lite_kontrol_okumasi_kalan_butceyle_yeniden_okunur(self):
        SahteGemini.kontrolcular_ayar = list(Y.KONTROL_MODELLERI)
        eski = {**self.kabul_olcum(1091500, "RTX 3060 12GB", "yuksek", video_id="z"), "model": Y.OKUYUCU_MODEL,
                "durum": "kontrol", "fps": 100.0, "kesit": [35, 155], "tarih": "2026-12-16"}
        Y._yaz(self.yollar["olcumler"], [eski])
        # örneklem / Blitzz / kanal doğrulaması payları bugün dolmuş: kalan bütçe yeniden okumaya
        Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "istek": 0, "ornek_istek": Y.ORNEK_GUNLUK,
                                      "kanal_istek": {a: n for a, n in Y.KANAL_GUNLUK_ISTEK.items()},
                                      "kanal_dogrulama": Y.KANAL_DOGRULAMA_GUNLUK})
        SahteGemini.cevaplar = [fpsli_cevap(104)]
        _, gem = self.calistir(adet=0)
        self.assertEqual(gem.kontrol_istekleri, ["z"])
        k = self.oku("olcumler", [])[0]
        self.assertEqual((k["durum"], k["model"], k["yeniden"], k["yeniden_model"], k["yeniden_fps"]),
                         ("otomatik", Y.OKUYUCU_MODEL, "tuttu", "gemini-3.8-flash", 104.0))
        self.assertNotIn("kesit", k)
        self.assertIn("otomatiğe geçen 1", self.rapor)

    def test_kanal_dogrulamasi_iki_taraf_bekleyen_ortak_okunur(self):
        """zWORMz'da ölçülmemiş ama iki kanalda da bekleyen oyun + kart + ayar: önce kontrol kanalı, sonra zWORMz
        tarafı (yalnız ortak bölümler) okunur; böylece çakışma oluşur."""
        zw = video_bolumlu("z1", [(30, "1080p Low"), (150, "1080p High"), (270, "1080p Ultra")], 400,
                           baslik="GTX 1660 Super | Cyberpunk 2077")
        ti = video_bolumlu("t1", [(30, "1080p High"), (150, "1080p Medium")], 300,
                           baslik="GTX 1660 Super | Cyberpunk 2077")
        SahteYT.kanal_sayfalari = {"UCYcVUqtQ0Bjl_h9qyWu969Q": [["z1"]], self.TI: [["t1"]]}
        SahteYT.videolar = {"z1": zw, "t1": ti}
        with mock.patch.object(Y, "KANALLAR", {"UCYcVUqtQ0Bjl_h9qyWu969Q": "zWORMz Gaming", self.TI: "Tech Imperium"}):
            _, gem = self.calistir(adet=2)
        self.assertEqual([(v, len(k)) for v, k in gem.istekler], [("t1", 1), ("z1", 1)])
        k = {(x["kanal"], x["ayar"]) for x in self.oku("olcumler", [])}
        self.assertEqual(k, {(self.TI, "yuksek"), ("UCYcVUqtQ0Bjl_h9qyWu969Q", "yuksek")})
        self.assertEqual(self.oku("butce", {})["kanal_dogrulama"], 2)

    def test_kanal_dogrulamasi_cakisma_kontrol_modelleriyle_okunur(self):
        SahteGemini.kontrolcular_ayar = list(Y.KONTROL_MODELLERI)
        zw = video_bolumlu("z1", [(30, "1080p High")], 200, baslik="GTX 1660 Super | Cyberpunk 2077")
        ti = video_bolumlu("t1", [(30, "1080p High")], 200, baslik="GTX 1660 Super | Cyberpunk 2077")
        SahteYT.kanal_sayfalari = {"UCYcVUqtQ0Bjl_h9qyWu969Q": [["z1"]], self.TI: [["t1"]]}
        SahteYT.videolar = {"z1": zw, "t1": ti}
        with mock.patch.object(Y, "KANALLAR", {"UCYcVUqtQ0Bjl_h9qyWu969Q": "zWORMz Gaming", self.TI: "Tech Imperium"}):
            _, gem = self.calistir(adet=2)
        self.assertEqual(gem.kontrol_istekleri, ["t1", "z1"], "iki taraf da Lite yerine kontrol modelleriyle")
        self.assertEqual({k["model"] for k in self.oku("olcumler", [])}, {"gemini-3.8-flash"})

    def test_lite_okunmus_cakismalar_kontrol_modelleriyle_yeniden_okunur(self):
        SahteGemini.kontrolcular_ayar = list(Y.KONTROL_MODELLERI)
        zw = {**self.kabul_olcum(1091500, "GTX 1660 Super", "yuksek", video_id="z"), "model": Y.OKUYUCU_MODEL,
              "fps": 90.0, "kesit": [35, 155]}
        ti = {**self.kabul_olcum(1091500, "GTX 1660 Super", "yuksek", kanal=self.TI, video_id="t"),
              "model": Y.OKUYUCU_MODEL, "fps": 142.0, "kesit": [35, 155]}
        Y._yaz(self.yollar["olcumler"], [zw, ti])
        SahteYT.kanal_sayfalari = {"UCYcVUqtQ0Bjl_h9qyWu969Q": [[]], self.TI: [[]]}
        SahteGemini.cevaplar = [fpsli_cevap(100), fpsli_cevap(104)]
        with mock.patch.object(Y, "KANALLAR", {"UCYcVUqtQ0Bjl_h9qyWu969Q": "zWORMz Gaming", self.TI: "Tech Imperium"}):
            _, gem = self.calistir(adet=0)
        self.assertEqual(sorted(gem.kontrol_istekleri), ["t", "z"])
        k = {x["video"]: x for x in self.oku("olcumler", [])}
        self.assertEqual((k["t"]["fps"], k["t"]["onceki_lite_fps"], k["t"]["model"]), (100.0, 142.0, "gemini-3.8-flash"))
        self.assertEqual((k["z"]["fps"], k["z"]["onceki_lite_fps"]), (104.0, 90.0))
        self.assertEqual(self.oku("butce", {})["kanal_dogrulama"], 2)
        self.assertEqual(Y.cakisma_yeniden_okunacaklar(self.oku("olcumler", []), self.TI), [],
                         "kontrol modeliyle okunanlar bir daha okunmaz")

    def test_celisen_test_kaydedilir_ve_guclu_modelle_yeniden_okunur(self):
        """Günlük işin yazdığı celiskiler.json: durum olcumler.json'a işlenir, kontrol modelleri yeniden okur (Lite değil)"""
        SahteGemini.kontrolcular_ayar = list(Y.KONTROL_MODELLERI)
        kayitlar = [{**self.kabul_olcum(1091500, "GTX 1660 Super", ayar, video_id=v), "model": Y.OKUYUCU_MODEL, "fps": 40.0,
                     "kesit": [35, 155]} for v, ayar in (("a", "yuksek"), ("b", "ultra"), ("c", "dusuk"))]
        Y._yaz(self.yollar["olcumler"], kayitlar)
        Y._yaz(os.path.join(self.gecici.name, Y.TK.CELISKILER), {"kayitlar": [
            {a: k[a] for a in ("video", "bas", "oyun_id", "gpu", "ayar", "fps")} for k in kayitlar[:2]]})
        SahteYT.sayfalar = [[]]
        SahteGemini.cevaplar = [fpsli_cevap(41), fpsli_cevap(90)]
        _, gem = self.calistir(adet=0)
        self.assertEqual(sorted(gem.kontrol_istekleri), ["a", "b"])
        k = {x["video"]: x for x in self.oku("olcumler", [])}
        sonuc = {v: (x["durum"], x["fps"], x.get("celiski")) for v, x in k.items()}
        self.assertEqual(sorted(x[1:] for x in (sonuc["a"], sonuc["b"])), [(40.0, "dogrulandi"), (90.0, None)])
        self.assertEqual((sonuc["a"][0], sonuc["b"][0], sonuc["c"]), ("otomatik", "otomatik", ("otomatik", 40.0, None)))
        self.assertIn("Tahminle çelişen testler: yeni işaretlenen 2, doğrulanan 1, değeri değişen 1, sonuçsuz 0 · bekleyen 0", self.rapor)

    def test_celisen_testler_istek_kalmazsa_kontrolde_bekler(self):
        """Bütçe yoksa istek atılmaz; işaret olcumler.json'da kalır, bekleyenler raporda görünür"""
        k = {**self.kabul_olcum(1091500, "GTX 1660 Super", "yuksek", video_id="a"), "model": Y.OKUYUCU_MODEL, "kesit": [35, 155]}
        Y._yaz(self.yollar["olcumler"], [k])
        Y._yaz(os.path.join(self.gecici.name, Y.TK.CELISKILER), {"kayitlar": [k]})
        SahteYT.sayfalar = [[]]
        _, gem = self.calistir(adet=0)
        self.assertEqual(gem.istekler, [])
        yeni = self.oku("olcumler", [])[0]
        self.assertEqual((yeni["durum"], yeni["celiski"], yeni["not"].split("; ")[-1]), ("kontrol", "bekliyor", "tahminle çelişiyor"))
        self.assertIn("yeni işaretlenen 1, doğrulanan 0, değeri değişen 0, sonuçsuz 0 · bekleyen 1", self.rapor)

    def test_kanal_dogrulamasi_gunluk_payi(self):
        Y._yaz(self.yollar["olcumler"], [self.kabul_olcum(1091500, "RTX 3060 12GB", "yuksek")])
        ids = [f"t{i}" for i in range(8)]
        SahteYT.kanal_sayfalari = {"UCYcVUqtQ0Bjl_h9qyWu969Q": [[]], self.TI: [ids]}
        SahteYT.videolar = {v: video(v) for v in ids}
        Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "istek": 0, "kanal_dogrulama": Y.KANAL_DOGRULAMA_GUNLUK - 2})
        with mock.patch.object(Y, "KANALLAR", {"UCYcVUqtQ0Bjl_h9qyWu969Q": "zWORMz Gaming", self.TI: "Tech Imperium"}):
            _, gem = self.calistir(adet=10)
        self.assertEqual(len(gem.istekler), 2)
        self.assertEqual(self.oku("butce", {})["kanal_dogrulama"], Y.KANAL_DOGRULAMA_GUNLUK)

    # ---- 2026-12-22: öncelikli oyunlar, laptop payı, onaylı kanalın çakışma sayısını artırma
    def test_oncelikli_oyun_populer_kotada_once_ve_10_istege_kadar(self):
        self.populer_kur()
        sonuncu = [413150, 570]     # ikisinin de ORNEK_OYUNLAR'da katsayısı yok
        Y._yaz(self.yollar["oncelikli"], {"oyunlar": [{"id": i} for i in sonuncu]})
        Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "istek": 0, "populer": 4})
        _, gem = self.calistir(adet=20)
        self.assertEqual([v for v, _ in gem.istekler][:2], [f"p{i}_0" for i in sonuncu])
        self.assertIn(f"Kapsam sırası: bu pencerede {len(self.HAVUZ) - 2} video", self.rapor,
                      "en az kota (5) dolsa da öncelikli oyunlar sürer; diğerleri 5'te durur, onları kapsam sırası okur")

    def test_oncelikli_oyun_olculunce_listeden_duser(self):
        liste = {"oyunlar": [{"id": 730}, {"id": 570}, {"id": 440}, {"id": "bozuk"}, 5]}
        Y._yaz(self.yollar["oncelikli"], liste)
        self.assertEqual(Y.oncelikli_oyunlar({}), [730, 570, 440])
        self.assertEqual(Y.AZ_VIDEO, 2)
        self.assertEqual(Y.oncelikli_oyunlar({730: 2, 570: 1}), [570, 440], "farklı video sayısı")
        self.assertEqual(Y.oncelikli_oyunlar({730: 4, 570: 2}), [440])
        os.remove(self.yollar["oncelikli"])
        self.assertEqual(Y.oncelikli_oyunlar({}), [])

    def test_oncelikli_oyun_katsayisi_olsa_da_2_farkli_videoya_kadar_kalir(self):
        """730'un yayında k'sı var (kullanıcı bildiriminden de gelebilir). Yalnız kabul edilen
        ölçümün videosu sayılır: "kontrol" okuması, onaysız kanal ve aynı videonun öteki ölçümleri sayılmaz."""
        self.assertIn("k", next(o for o in ORNEK_OYUNLAR if o["id"] == 730))
        tek = [self.kabul_olcum(730, "RTX 4060", a, video_id="v1", bas=i)
               for i, a in enumerate(("dusuk", "orta", "yuksek", "ultra"))]
        sayilmaz = [{**self.kabul_olcum(730, "RTX 5070", "dusuk", video_id="k1"), "durum": "kontrol"},
                    self.kabul_olcum(730, "RTX 5070", "orta", kanal=self.TI, video_id="k2")]
        for olcumler, kac in (([], 1), (tek + sayilmaz, 1), (tek[:1] + [{**tek[1], "video": "v2"}], 0)):
            self.populer_kur()
            Y._yaz(self.yollar["oncelikli"], {"oyunlar": [{"id": 730}]})
            Y._yaz(self.yollar["olcumler"], olcumler)
            Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "istek": 0, "populer": 5})   # en az kota dolu
            for a in ("islenen", "populer"):
                if os.path.exists(self.yollar[a]):
                    os.remove(self.yollar[a])
            _, gem = self.calistir(adet=20)
            okunan = [v for v, _ in gem.istekler]
            self.assertEqual(okunan.index("p730_0"), 0 if kac else len(self.HAVUZ) - 1, "öncelikli değilse sırası en son")
            self.assertIn(f"Kapsam sırası: bu pencerede {len(self.HAVUZ) - kac} video", self.rapor, len(olcumler))
            self.assertIn(f"öncelikli oyun (2 videonun altında): {kac}", self.rapor)

    def test_oncelikli_oyun_kapsam_sirasinda_en_onde(self):
        p = {"oyun_id": 5, "gpu": "RTX 3060 12GB"}
        sira = {5: 90, 6: 1}
        self.assertLess(Y.kapsam_anahtari(p, {5: 1}, sira, oncelikli={5}),
                        Y.kapsam_anahtari({**p, "oyun_id": 6}, {}, sira, oncelikli={5}))
        self.assertGreater(Y.kapsam_anahtari(p, {5: 2}, sira, oncelikli={5}),
                           Y.kapsam_anahtari({**p, "oyun_id": 6}, {}, sira, oncelikli={5}), "2 videoda öncelik biter")

    # ---- 2026-12-25: video kuyruğu (farklı video sayısı, doymuş oyun, eski video, kapsam tablosu)
    def cok_videolu(self, oyun_id, gpu, n, once="d"):
        """oyun_id için n farklı videodan birer kabul edilen ölçüm."""
        return [self.kabul_olcum(oyun_id, gpu, "dusuk", video_id=f"{once}{oyun_id}_{i}") for i in range(n)]

    def test_kapsam_tek_videolu_oyun_cok_olcumlu_olsa_da_once(self):
        """Tek videodan 4 ölçümü olan oyun, 2 videodan 2 ölçümü olan daha popüler oyundan önce okunur."""
        SahteYT.sayfalar = [["d", "h"]]
        SahteYT.videolar = {"d": self.kartli("d", "RTX 4060", "Dota 2"), "h": self.kartli("h", "RTX 4060", "Hogwarts Legacy")}
        Y._yaz(self.yollar["olcumler"], self.cok_videolu(570, "GTX 1650", 2)
               + [self.kabul_olcum(990080, "GTX 1650", a, bas=i) for i, a in enumerate(("dusuk", "orta", "yuksek", "ultra"))])
        _, gem = self.calistir(adet=2)
        self.assertEqual([v for v, _ in gem.istekler], ["h", "d"])

    def test_cok_videolu_oyun_yalniz_eksik_kart_grubuyla_ve_en_sonda(self):
        SahteYT.sayfalar = [["doymus", "nadir", "ikili"]]
        SahteYT.videolar = {"doymus": self.kartli("doymus", "GTX 1650"), "nadir": self.kartli("nadir", "RX 6600"),
                            "ikili": self.kartli("ikili", "RTX 4060", "Dota 2")}
        Y._yaz(self.yollar["olcumler"], self.cok_videolu(1091500, "GTX 1650", 11) + self.cok_videolu(570, "GTX 1650", 2)
               + self.cok_videolu(730, "RTX 4060", 15))
        _, gem = self.calistir(adet=10)
        self.assertEqual([v for v, _ in gem.istekler], ["ikili", "nadir"], "11 videolu oyun en sonda, yalnız güçlü kartla")
        self.assertNotIn("doymus", self.oku("islenen", []), "bekletilen video işlenmiş sayılmaz")
        self.assertEqual(self.oku("butce", {})["bekleyen"], 1)
        self.assertIn("kart grubu zaten ölçülmüş diye bekletilen: 1", self.rapor)

    def test_kart_15_olcume_calistirma_icinde_ulasinca_doymus_oyun_durur(self):
        """14 ölçümlü kart: ilk video okunur (4 ölçüm daha), aynı kartın ikinci videosu artık bekletilir."""
        SahteYT.sayfalar = [["a", "b"]]
        SahteYT.videolar = {"a": self.kartli("a", "RTX 4060"), "b": video_bolumlu("b", [(30, "1080p Ultra")], 200,
                                                                                 baslik="RTX 4060 | Cyberpunk 2077")}
        SahteYT.videolar["a"] = video_bolumlu("a", [(30, "1080p Low")], 200, baslik="RTX 4060 | Cyberpunk 2077")
        Y._yaz(self.yollar["olcumler"], self.cok_videolu(1091500, "GTX 1650", 11) + self.cok_videolu(730, "RTX 4060", 14))
        _, gem = self.calistir(adet=10)
        self.assertEqual([v for v, _ in gem.istekler], ["a"])

    def test_doymus_oyun_populer_kotada_okunmaz(self):
        self.populer_kur(videolu={730: 1})
        Y._yaz(self.yollar["olcumler"], self.cok_videolu(730, "RTX 3060 12GB", 15))
        yt, gem = self.calistir(adet=20)
        self.assertEqual((yt.arama_istekleri, gem.istekler), ([], []))
        self.assertIn("p730_0", sum(yt.detay_istekleri, []), "videosu görüldü ama bekletildi")
        self.assertNotIn("p730_0", self.oku("islenen", []))

    def test_3_yildan_eski_video_yalniz_2den_az_videolu_oyun_icin(self):
        bugun = Y.datetime.date.today()
        eski, yeni = f"{bugun.year - 4}-01-15T10:00:00Z", f"{bugun.year - 1}-01-15T10:00:00Z"
        kartli = lambda v, oyun, yayin: video(v, baslik=f"RTX 4060 | {oyun} - 1080p Low", yayin=yayin)  # noqa: E731
        SahteYT.sayfalar = [["e2", "y2", "e1", "e0"]]
        SahteYT.videolar = {"e2": kartli("e2", "Dota 2", eski), "y2": kartli("y2", "Terraria", yeni),
                            "e1": kartli("e1", "Hogwarts Legacy", eski), "e0": kartli("e0", "Valheim", eski)}
        Y._yaz(self.yollar["olcumler"], self.cok_videolu(570, "GTX 1650", 2) + self.cok_videolu(105600, "GTX 1650", 2)
               + self.cok_videolu(990080, "GTX 1650", 1))
        _, gem = self.calistir(adet=10)
        self.assertEqual([v for v, _ in gem.istekler], ["e0", "e1", "y2"])
        self.assertNotIn("e2", self.oku("islenen", []))
        self.assertIn("3 yıldan eski diye bekletilen: 1", self.rapor)
        for ad, yol in self.yollar.items():      # yayın tarihi hiçbir dosyaya yazılmaz
            if os.path.exists(yol):
                with open(yol, encoding="utf-8") as f:
                    metin = f.read()
                self.assertNotIn(eski[:10], metin, ad)
                self.assertNotIn(yeni[:10], metin, ad)

    def test_cikistan_onceki_eski_video_baska_oyundur_okunmaz(self):
        """Tam arşivde "FIFA 17" videosu "fifa" takma adıyla EA SPORTS FC 27 sanılmasın: 3 yıldan eski ve oyunun
        çıkış tarihinden önce yayımlanmış video v=0 olsa da okunmaz; oyun "uygun videosu yok" listesinde kalır."""
        SahteYT.sayfalar = [["fifa", "eski"]]
        SahteYT.videolar = {v: video(v, baslik=f"RTX 4060 | {ad} - 1080p Low", yayin="2017-01-15T10:00:00Z")
                            for v, ad in (("fifa", "Valheim"), ("eski", "Terraria"))}
        oyunlar = [{**o, **({"cikis": "2021-02"} if o["id"] == 892970 else {"cikis": "2011-05-16"} if o["id"] == 105600
                            else {})} for o in ORNEK_OYUNLAR]
        Y._yaz(os.path.join(Y.KOK, "yayin", "oyunlar.json"), oyunlar)
        _, gem = self.calistir(adet=10)
        self.assertEqual([v for v, _ in gem.istekler], ["eski"])
        self.assertNotIn("fifa", self.oku("islenen", []))
        self.assertIn("oyunun çıkışından önceki eski video diye bekletilen: 1", self.rapor)
        self.assertIn("Valheim", next(x for x in self.rapor.splitlines() if "videosu bulunamayan en popüler" in x))

    def test_yalniz_bekletilen_videosu_olan_oyun_secilmis_sayilmaz(self):
        """Son 50 videoda yalnız eski videosu olan oyun okunmaz, "seçildi" de yazılmaz: yeni videosu çıkınca beklemeden okunur."""
        self.populer_kur(videolu={570: 1})
        SahteYT.videolar["p570_0"]["snippet"]["publishedAt"] = "2018-01-01T00:00:00Z"
        Y._yaz(self.yollar["olcumler"], self.cok_videolu(570, "GTX 1650", 2))
        yt, gem = self.calistir(adet=20)
        self.assertEqual((yt.arama_istekleri, gem.istekler, self.oku("populer", {})), ([], [], {"secilen": {}}))
        SahteYT.sayfalar[0].insert(0, "yeni")
        SahteYT.videolar["yeni"] = self.kartli("yeni", "RTX 4060", "Dota 2")
        _, gem = self.calistir(adet=20)
        self.assertEqual([v for v, _ in gem.istekler], ["yeni"])

    def test_eski_ve_doymus_gecici_video_da_bekletilir(self):
        """Önceki pencerede 503 alan video önce denenir, ama bekletme kuralları onda da geçerli."""
        SahteYT.sayfalar = [["g"]]
        SahteYT.videolar = {"g": video("g", yayin="2019-01-01T00:00:00Z")}
        Y._yaz(self.yollar["hatalar"], {"g": {"sayi": 0, "gecici": "2026-12-24"}})
        Y._yaz(self.yollar["olcumler"], self.cok_videolu(1091500, "GTX 1650", 2))
        _, gem = self.calistir(adet=10)
        self.assertEqual(gem.istekler, [])
        self.assertEqual(self.oku("butce", {})["bekleyen"], 1)

    def test_kanal_islemcisi_eski_videoda_bos_kalir_sonra_da_dolmaz(self):
        SahteYT.sayfalar = [["e", "y"]]
        SahteYT.videolar = {"e": video("e", aciklama_basi="Test", yayin="2024-11-06T23:59:59Z"),
                            "y": video("y", baslik=BASLIK.replace("RTX 3060", "RTX 4060"), aciklama_basi="Test",
                                       yayin="2024-11-07T00:00:00Z")}
        for _ in range(2):
            self.calistir(adet=5)
            cpu = {k["video"]: k["cpu"] for k in self.oku("olcumler", [])}
            self.assertEqual(cpu, {"e": None, "y": "AMD Ryzen 7 9800X3D"})

    def test_tek_seferlik_duzeltme_bir_kez_calisir(self):
        SahteYT.sayfalar = [[]]
        SahteYT.videolar = {"x": video("x", aciklama_basi="Intel Xeon E3", yayin="2016-12-27T00:00:00Z")}
        k = {**self.kabul_olcum(570, "GTX 1060 6GB", "dusuk", video_id="x"), "cpu": "AMD Ryzen 7 9800X3D", "ram": 6}
        Y._yaz(self.yollar["ayar"], {"kalibrasyona_kat": True, "kart_surumu_duzeltme": "x"})
        Y._yaz(self.yollar["olcumler"], [k])
        yt, _ = self.calistir()
        self.assertEqual([(a["cpu"], a["ram"]) for a in self.oku("olcumler", [])], [(None, None)])
        self.assertEqual(yt.detay_istekleri, [["x"]])
        self.assertIn("Tek seferlik kontrol", self.rapor)
        self.assertTrue(self.oku("ayar", {})["kalibrasyona_kat"])
        Y._yaz(self.yollar["olcumler"], [k])       # işaret konduktan sonra yeniden bakılmaz
        yt, _ = self.calistir()
        self.assertEqual(self.oku("olcumler", [])[0]["ram"], 6)
        self.assertEqual(yt.detay_istekleri, [])

    def test_tek_seferlik_duzeltme_isaretten_once_kaydedilir(self):
        """Çalıştırma sonradan yarıda kalsa bile işaret konmuşsa düzeltme de diske yazılmış olmalı."""
        SahteYT.sayfalar, SahteYT.videolar = [["yok"]], {"x": video("x", aciklama_basi="Test")}
        Y._yaz(self.yollar["ayar"], {"kalibrasyona_kat": True})
        Y._yaz(self.yollar["olcumler"], [{**self.kabul_olcum(570, "GTX 1060 6GB", "dusuk", video_id="x"), "ram": 6}])
        with self.assertRaises(KeyError):       # "yok" videosunun ayrıntısı alınırken çalıştırma düşer
            self.calistir()
        self.assertTrue(self.oku("ayar", {})["ram_islemci_duzeltme"])
        self.assertIsNone(self.oku("olcumler", [])[0]["ram"])

    def test_gta5_surum_duzeltmesi_bir_kez_calisir_gemini_kullanmaz(self):
        SahteYT.sayfalar = [[]]
        SahteYT.videolar = {"g": video("g", baslik="GTX 1060 | GTA 5", yayin="2024-01-01T00:00:00Z")}
        k = self.kabul_olcum(3240220, "GTX 1060 6GB", "ultra", video_id="g")
        Y._yaz(self.yollar["ayar"], {"kalibrasyona_kat": True, "ram_islemci_duzeltme": "2026-12-25", "kart_surumu_duzeltme": "x"})
        Y._yaz(self.yollar["olcumler"], [k])
        yt, gem = self.calistir()
        self.assertEqual((self.oku("olcumler", []), yt.detay_istekleri, gem.istekler), ([{**k, "oyun_id": 271590}], [["g"]], []))
        self.assertIn("1 ölçüm Legacy'ye taşındı", self.rapor)
        ayar = self.oku("ayar", {})
        self.assertTrue(ayar["gta5_surum_duzeltme"] and ayar["kalibrasyona_kat"])
        self.assertEqual(ayar["ram_islemci_duzeltme"], "2026-12-25")
        Y._yaz(self.yollar["olcumler"], [k])       # işaret konduktan sonra yeniden bakılmaz
        yt, _ = self.calistir()
        self.assertEqual((self.oku("olcumler", []), yt.detay_istekleri), ([k], []))

    def test_gta5_surum_duzeltmesi_yapilamazsa_isaret_konmaz(self):
        SahteYT.sayfalar, SahteYT.videolar = [[]], {}
        k = self.kabul_olcum(3240220, "GTX 1060 6GB", "ultra", video_id="g")
        Y._yaz(self.yollar["ayar"], {"kalibrasyona_kat": True, "ram_islemci_duzeltme": "2026-12-25", "kart_surumu_duzeltme": "x"})
        Y._yaz(self.yollar["olcumler"], [k])
        self.calistir()       # sahte YouTube "g"yi bulamayıp hata verir
        self.assertEqual(self.oku("olcumler", []), [k])
        self.assertNotIn("gta5_surum_duzeltme", self.oku("ayar", {}))
        self.assertIn("GTA V sürüm ayrımı yapılamadı", self.rapor)

    def test_eski_surum_isareti_bir_kez_konur_gemini_kullanmaz(self):
        SahteYT.sayfalar = [[]]
        SahteYT.videolar = {"w": video("w", baslik="GTX 1060 | The Witcher 3", yayin="2024-01-01T00:00:00Z"),
                            "y": video("y", baslik="GTX 1060 | The Witcher 3", yayin="2026-10-01T00:00:00Z")}
        isaretli = {"kalibrasyona_kat": True, "ram_islemci_duzeltme": "x", "gta5_surum_duzeltme": "x", "kart_surumu_duzeltme": "x"}
        kayitlar = [self.kabul_olcum(292030, "GTX 1060 6GB", "ultra", video_id=v) for v in "wy"]
        Y._yaz(self.yollar["ayar"], isaretli)
        Y._yaz(self.yollar["olcumler"], kayitlar)
        yt, gem = self.calistir()
        ilk = self.oku("olcumler", [])
        self.assertEqual((ilk, yt.detay_istekleri, gem.istekler), ([{**kayitlar[0], "eski_surum": True}, kayitlar[1]], [["w", "y"]], []))
        self.assertIn("1 ölçüm oyunun eski sürümünden", self.rapor)
        self.assertNotIn("2024-01-01", json.dumps([ilk, self.oku("ayar", {})]) + self.rapor)
        yt, _ = self.calistir()                    # ikinci çalıştırma: soru yok, kayıtlar aynı
        self.assertEqual((self.oku("olcumler", []), yt.detay_istekleri), (ilk, []))
        SahteYT.videolar = {}                      # YouTube'a ulaşılamazsa işaret konmaz, sonraki çalıştırmada denenir
        Y._yaz(self.yollar["ayar"], isaretli)
        Y._yaz(self.yollar["olcumler"], kayitlar)
        self.calistir()
        self.assertNotIn("eski_surum_bakilan", self.oku("ayar", {}))
        self.assertEqual(self.oku("olcumler", []), kayitlar)

    def test_kart_surumu_duzeltmesi_bir_kez_calisir_gemini_kullanmaz(self):
        SahteYT.sayfalar = [[]]
        SahteYT.videolar = {"g": video("g", baslik="GTX 1060 | Dota 2", aciklama_basi="GPU: GeForce GTX 1060 3GB")}
        k = self.kabul_olcum(570, "GTX 1060 6GB", "ultra", video_id="g")
        isaretli = {"kalibrasyona_kat": True, "ram_islemci_duzeltme": "x", "gta5_surum_duzeltme": "x"}
        Y._yaz(self.yollar["ayar"], isaretli)
        Y._yaz(self.yollar["olcumler"], [k])
        yt, gem = self.calistir()
        self.assertEqual((self.oku("olcumler", []), yt.detay_istekleri, gem.istekler), ([{**k, "gpu": "GTX 1060 3GB"}], [["g"]], []))
        self.assertIn("1 ölçümün kartı düzeltildi", self.rapor)
        self.assertTrue(self.oku("ayar", {})["kart_surumu_duzeltme"])
        Y._yaz(self.yollar["olcumler"], [k])       # işaret konduktan sonra yeniden bakılmaz
        yt, _ = self.calistir()
        self.assertEqual((self.oku("olcumler", []), yt.detay_istekleri), ([k], []))
        SahteYT.videolar = {}                      # YouTube'a ulaşılamazsa işaret konmaz
        Y._yaz(self.yollar["ayar"], isaretli)
        self.calistir()
        self.assertNotIn("kart_surumu_duzeltme", self.oku("ayar", {}))
        self.assertEqual(self.oku("olcumler", []), [k])

    def kontrol_ortami(self, acik=True, saniye=0, sayfalar=((),), cevaplar=(), **butce):
        """a ve b videolarında birer eski "kontrol" kaydı (fps 185); yeni okumaları AVG 75."""
        SahteYT.sayfalar = [list(x) for x in sayfalar]
        SahteYT.videolar = {**{i: video_bolumlu(i, [(30, "1080p Ultra")], 400) for i in "ab"}, "y": self.kartli("y", "RTX 3060")}
        kayitlar = [{**self.kabul_olcum(570, "RTX 3060 12GB", "ultra", video_id=i), "bas": 30, "durum": "kontrol", "fps": 185.0} for i in "ab"]
        Y._yaz(self.yollar["ayar"], {"kalibrasyona_kat": True, "ram_islemci_duzeltme": "x", "gta5_surum_duzeltme": "x",
                                     "kart_surumu_duzeltme": "x", "kontrol_yeniden": acik})
        Y._yaz(self.yollar["olcumler"], kayitlar)
        Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "istek": 0, "saniye": saniye, "populer": Y.POPULER_EN_FAZLA, **butce})
        SahteGemini.cevaplar = list(cevaplar)
        return lambda k: {"bolumler": [{"bolum": 0, "okumalar": o_(70, 72, 71, 73, 74, avg=75)}]}

    def test_kontrol_kayitlari_yalniz_ayar_acikken_ve_gunluk_payla_yeniden_okunur(self):
        for acik, okunan in ((False, 0), (True, 1)):
            SahteGemini.cevaplar = [self.kontrol_ortami(acik, saniye=1000)]
            with mock.patch.object(Y, "KONTROL_YENIDEN_SANIYE", 200):
                _, gem = self.calistir()
            self.assertEqual(gem.istekler, [("a", [(85, 205)])][:okunan], "ikinci video günlük paya sığmaz")
            b = self.oku("butce", {})
            self.assertEqual((b.get("kontrol_yeniden_saniye", 0), b["saniye"], b["istek"]), (120 * okunan, 1000, okunan),
                             "yeniden okuma yeni videoların 7 saatlik payından harcamaz")
            self.assertEqual([(k["fps"], k["durum"]) for k in self.oku("olcumler", [])],
                             [(75.0, "otomatik"), (185.0, "kontrol")] if acik else [(185.0, "kontrol")] * 2)
        self.assertEqual(b["kontrol_yeniden"], {"okunan": 1, "kabul": 1, "okunamadi": 0, "fark": [59.5]})
        self.assertIn("yeniden okunan 1, kabul edilen 1, okunamayan 0", self.rapor)
        self.assertIn("ortancası %59,5", self.rapor)

    def test_yeniden_okuma_yeni_videolardan_sonra(self):
        self.kontrol_ortami(sayfalar=[["y"]])
        _, gem = self.calistir(adet=5)
        self.assertEqual([v for v, _ in gem.istekler][:2], ["y", "a"])

    def test_yeni_videolar_yarida_kaldiysa_yeniden_okuma_baslamaz(self):
        """Sınıra (video sayısı, iş süresi, 503) takılan çalıştırmadan sonra yeni videolar sonraki çalıştırmada sürer;
        yeniden okuma onların önüne geçmez."""
        self.kontrol_ortami(sayfalar=[["y"]])
        _, gem = self.calistir(adet=0)
        self.assertEqual(gem.istekler, [])

    def test_yeni_videolarin_payi_dolunca_yalniz_google_sinirina_kalan_sureyle(self):
        """Ücretsiz katman günde 8 saat: 7 saat yeni videoların, KONTROL_TAVAN'a kadar kalanı yeniden okumanın."""
        dolu = Y.GUNLUK_VIDEO_SANIYE - 10       # y (120 sn) sığmaz: günün payı doldu
        SahteGemini.cevaplar = [self.kontrol_ortami(saniye=dolu, sayfalar=[["y"]])]
        with mock.patch.object(Y, "KONTROL_TAVAN", Y.GUNLUK_VIDEO_SANIYE + 130):
            _, gem = self.calistir(adet=5)
        self.assertEqual([v for v, _ in gem.istekler], ["a"], "130 sn'ye bir kesit sığar")
        self.assertEqual(self.oku("butce", {})["saniye"], dolu)
        self.assertLessEqual(Y.KONTROL_TAVAN, 8 * 3600 - 600)
        # aynı gün ikinci çalıştırma payı baştan almaz
        self.kontrol_ortami(saniye=dolu, sayfalar=[["y"]], kontrol_yeniden_saniye=120)
        with mock.patch.object(Y, "KONTROL_TAVAN", Y.GUNLUK_VIDEO_SANIYE + 130):
            _, gem = self.calistir(adet=5)
        self.assertEqual(gem.istekler, [])

    def test_surumu_belirsiz_gta5_videosu_geminiye_gonderilmez(self):
        Y._yaz(os.path.join(self.gecici.name, "yayin", "oyunlar.json"), Gta5YeniOkuma.OYUNLAR)
        Y._yaz(os.path.join(self.gecici.name, "yayin", "parcalar.json"), Gta5YeniOkuma.PARCALAR)
        SahteYT.sayfalar = [["belirsiz", "kart"]]
        SahteYT.videolar = {"belirsiz": video("belirsiz", baslik="GTA 5 - RTX 2060 GIZLI", yayin="2026-01-01T00:00:00Z"),
                            "kart": video("kart", baslik="GTA 5 - GTX 480", yayin="2026-01-01T00:00:00Z")}
        _, gem = self.calistir(adet=5)
        self.assertEqual(len(gem.istekler), 1, "yalnız kartından sürümü kesinleşen video okunur")
        self.assertEqual({(k["video"], k["oyun_id"], k["durum"]) for k in self.oku("olcumler", [])},
                         {("kart", 271590, "otomatik")})
        self.assertIn(Y.SURUM_BELIRSIZ, self.rapor)
        self.assertNotIn("GIZLI", self.rapor)
        self.assertEqual(self.oku("islenen", []), ["belirsiz", "kart"])
        yt, gem = self.calistir(adet=5)      # sonraki çalıştırmada ne ayrıntısı ne okuması istenir
        self.assertEqual((yt.detay_istekleri, gem.istekler), ([], []))

    def test_kapsam_tablosu_ozete_yazilir(self):
        SahteYT.sayfalar = [["t", "c"]]
        SahteYT.videolar = {"t": self.kartli("t", "RTX 4060", "Terraria"), "c": self.kartli("c", "RTX 4060")}
        Y._yaz(self.yollar["olcumler"], self.cok_videolu(570, "GTX 1650", 3) + self.cok_videolu(990080, "GTX 1650", 1))
        self.calistir(adet=1)       # Terraria okunur (1 video), Cyberpunk bekler
        self.assertIn("| Popülerlik | 0 video | 1 video | 2+ video |", self.rapor)
        for n in (100, 200, 500):
            self.assertIn(f"| ilk {n} | 7 | 2 | 1 |", self.rapor)
        self.assertIn("Bekleyen video: 1 · doymuş oyun diye bekletilen: 0", self.rapor)
        satir = next(x for x in self.rapor.splitlines() if "videosu bulunamayan en popüler" in x)
        self.assertIn("Counter-Strike 2, VALORANT, Rocket League, Stardew Valley, Red Dead Redemption 2, Valheim", satir)
        for ad in ("Terraria", "Cyberpunk", "Dota", "Hogwarts"):
            self.assertNotIn(ad, satir)

    def laptop_kur(self):
        self.bb_onayli()
        zw = "UCYcVUqtQ0Bjl_h9qyWu969Q"
        SahteYT.kanal_sayfalari = {zw: [["m1", "z4060"]], self.BB: [["bb"]]}
        SahteYT.videolar = {"m1": self.kartli("m1", "RTX 3060", "Dota 2"), "bb": blitzz_video("bb"),
                            "z4060": video("z4060", baslik="RTX 4060 Laptop | Cyberpunk 2077 - 1080p")}
        Y._yaz(self.yollar["olcumler"], [self.kabul_olcum(730, g, "dusuk", video_id="x" + g)
                                         for g in ("RTX 3050 Laptop 4GB", "RTX 5050 Laptop")])
        return mock.patch.object(Y, "KANALLAR", {zw: "zWORMz Gaming", self.BB: "Benchmark Blitzz"})

    def test_laptop_payi_once_az_olculen_kart_once(self):
        with self.laptop_kur():
            _, gem = self.calistir(adet=20)
        self.assertEqual(list(dict.fromkeys(v for v, _ in gem.istekler)), ["z4060", "bb", "m1"])
        b = self.oku("butce", {})
        self.assertGreater(b["laptop_saniye"], 0)
        self.assertLess(b["laptop_saniye"], b["saniye"])
        self.assertIn("Laptop payı", self.rapor)

    def test_laptop_payi_dolunca_masaustu_surer(self):
        self.assertEqual(Y.LAPTOP_GUNLUK_SANIYE, Y.GUNLUK_VIDEO_SANIYE // 5)
        with self.laptop_kur():
            Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "istek": 0, "laptop_saniye": Y.LAPTOP_GUNLUK_SANIYE})
            _, gem = self.calistir(adet=1)
        self.assertEqual([v for v, _ in gem.istekler], ["m1"])

    def test_onayli_kanalin_cakismasi_8e_kadar_artirilir(self):
        """Tech Imperium yalnız 3 çakışmayla onaylı: zWORMz'un ölçtüğü oyun + kart + ayar yeniden okunur; 8'de biter."""
        for cakisma, beklenen in ((3, ["t1"]), (Y.CAKISMA_HEDEF, [])):
            Y._yaz(self.yollar["ayar"], {"kalibrasyona_kat": True, "kanallar": {
                self.TI: {"durum": "dogrulandi", "cakisma": cakisma, "medyan_fark": 0.1}}})
            Y._yaz(self.yollar["olcumler"], [self.kabul_olcum(1091500, "GTX 1660 Super", "yuksek")])
            for a in ("butce", "islenen"):
                if os.path.exists(self.yollar[a]):
                    os.remove(self.yollar[a])
            SahteYT.kanal_sayfalari = {"UCYcVUqtQ0Bjl_h9qyWu969Q": [[]], self.TI: [["t1"]]}
            SahteYT.videolar = {"t1": video_bolumlu("t1", [(30, "1080p High")], 200,
                                                    baslik="GTX 1660 Super | Cyberpunk 2077")}
            with mock.patch.object(Y, "KANALLAR", {"UCYcVUqtQ0Bjl_h9qyWu969Q": "zWORMz Gaming",
                                                   self.TI: "Tech Imperium"}):
                _, gem = self.calistir(adet=5)
            self.assertEqual([v for v, _ in gem.istekler], beklenen, cakisma)
            self.assertEqual(self.oku("butce", {})["kanal_dogrulama"], len(beklenen))

    def test_oncelikli_liste_dosyasi(self):
        with open(os.path.join(Y.KLASOR, "oncelikli_oyunlar.json"), encoding="utf-8") as f:
            liste = json.load(f)["oyunlar"]
        with open(os.path.join(GERCEK_KOK, "yayin", "oyunlar.json"), encoding="utf-8") as f:
            adlar = {o["id"]: o["ad"] for o in json.load(f)}
        self.assertEqual(len({x["id"] for x in liste}), len(liste))
        for x in liste:
            self.assertEqual(adlar.get(x["id"]), x["ad"])
        # Minecraft Java, Left 4 Dead 2, Silksong, The Forest, Dying Light, Fallout 4
        self.assertLessEqual({-4, 550, 1030300, 242760, 239140, 377160}, {x["id"] for x in liste})

    # ---- 2026-12-26: elle "kontrol"e alınan kanala istek gitmez; canlı oyunların yeni videoları önce
    def elle_kontrol_kur(self, elle):
        """Tech Imperium'un her okuma yolunda bekleyeni var: arşiv, son 50 video, 503, örneklem, çakışma, yeniden okuma."""
        self.populer_kur(videolu={})
        SahteGemini.kontrolcular_ayar = list(Y.KONTROL_MODELLERI)
        ti = lambda oyun, vid, **ek: {**self.kabul_olcum(oyun, "GTX 1660 Super", "yuksek", kanal=self.TI, video_id=vid),  # noqa: E731
                                      "model": Y.OKUYUCU_MODEL, "kesit": [35, 155], **ek}
        eski = [ti(1091500, "cakisan"), ti(570, "orneklem", ornek="bekliyor"), ti(105600, "yeniden", durum="kontrol"),
                ti(892970, "hafif", durum="kontrol", dogrulama="bekliyor")]
        zw = {**self.kabul_olcum(1091500, "GTX 1660 Super", "yuksek", video_id="zw"), "model": Y.OKUYUCU_MODEL, "kesit": [35, 155]}
        Y._yaz(self.yollar["olcumler"], [zw] + eski)
        Y._yaz(self.yollar["ayar"], {"kalibrasyona_kat": True, "kanallar": {
            self.TI: {"ad": "Tech Imperium", "durum": "kontrol", **({"elle": "kontrol"} if elle else {})}}})
        Y._yaz(self.yollar["hatalar"], {"gecici": {"sayi": 0, "gecici": "2026-12-25"}})
        SahteYT.kanal_sayfalari = {"UCYcVUqtQ0Bjl_h9qyWu969Q": [[]], self.TI: [["arsiv", "populer"]]}
        SahteYT.videolar = {v: video_bolumlu(v, [(30, "1080p High")], 200, baslik=f"GTX 1660 Super | {oyun}")
                            for v, oyun in (("arsiv", "Cyberpunk 2077"), ("populer", "Counter-Strike 2"),
                                            ("gecici", "Hogwarts Legacy"))}
        for v in SahteYT.videolar.values():
            v["snippet"]["channelId"] = self.TI
        with mock.patch.object(Y, "KANALLAR", {"UCYcVUqtQ0Bjl_h9qyWu969Q": "zWORMz Gaming", self.TI: "Tech Imperium"}):
            yt, gem = self.calistir(adet=20)
        return eski, yt, gem

    def test_elle_kontrol_kanalina_hicbir_yoldan_istek_gitmez_olcumleri_kalir(self):
        eski, yt, gem = self.elle_kontrol_kur(elle=True)
        self.assertEqual(gem.istekler, [], "çakışmanın zWORMz tarafı da yeniden okunmaz")
        self.assertFalse({"arsiv", "populer"} & {v for d in yt.detay_istekleri for v in d}, "videolarına bakılmaz")
        self.assertEqual([k for k in self.oku("olcumler", []) if k["kanal"] == self.TI],
                         sorted(eski, key=lambda k: k["video"]), "kayıtlar değişmez")
        self.assertIn("Okuması durdurulan kanal: Tech Imperium — elle", self.rapor)

    def test_elle_kaydi_olmayan_kontrol_kanali_okunmaya_devam_eder(self):
        """Yukarıdaki testin düzeni gerçekten istek doğuruyor: "elle" satırı yoksa kanal her yoldan okunur."""
        _, yt, gem = self.elle_kontrol_kur(elle=False)
        okunan = {v for v, _ in gem.istekler}
        self.assertLessEqual({"populer", "gecici", "orneklem", "yeniden", "hafif"}, okunan)
        self.assertTrue({"cakisan", "zw", "arsiv"} & okunan, "kanal doğrulaması payı")
        self.assertEqual(yt.arama_istekleri, [])

    def test_durdurulan_kanallar_elle_kontrolden_gelir(self):
        Y._yaz(self.yollar["ayar"], {"kanallar": {"a": {"elle": "kontrol"}, "b": {"elle": "dogrulandi"},
                                                  "c": {"durum": "kontrol"}}})
        self.assertEqual(set(Y.durdurulan_kanallar()), {"a"})
        gercek = Y._oku(os.path.join(GERCEK_KOK, "data", "youtube", "ayar.json"), {})
        self.assertEqual(gercek["kanallar"][self.TI].get("elle"), "kontrol", "kullanıcı kararı (2026-12-26)")

    def canli_kur(self, olcumler, videolar):
        """Dota 2 (570) listede "canli". videolar: {kimlik: (kart, oyun, kaç yıl önce)}; ölçümlerin videoları 5 yıllık."""
        yil = Y.datetime.date.today().year
        SahteYT.sayfalar = [list(videolar)]
        SahteYT.videolar = {v: video(v, baslik=f"{kart} | {oyun} - 1080p Low", yayin=f"{yil - once}-01-15T10:00:00Z")
                            for v, (kart, oyun, once) in {**{k["video"]: ("RTX 4060", "Dota 2", 5) for k in olcumler},
                                                          **videolar}.items()}
        Y._yaz(self.yollar["oncelikli"], {"oyunlar": [{"id": 570, "canli": True}]})
        Y._yaz(self.yollar["olcumler"], olcumler)

    def test_canli_oyunun_yeni_videosu_5_yeni_olcume_kadar_once_okunur(self):
        self.canli_kur(self.cok_videolu(570, "GTX 1650", 3), {
            "olcumsuz": ("RTX 4060", "Terraria", 1), "eski": ("RTX 4060", "Dota 2", 5),
            "y1": ("RTX 4060", "Dota 2", 1), "y2": ("RTX 4070", "Dota 2", 1), "y3": ("GTX 1080 Ti", "Dota 2", 1)})
        _, gem = self.calistir(adet=10)
        okunan = [v for v, _ in gem.istekler]
        self.assertEqual(set(okunan[:2]) - {"y1", "y2", "y3"}, set(), "ölçümsüz oyundan önce")
        self.assertEqual(okunan[2], "olcumsuz", "5 yeni ölçümden (2 video, 8 ölçüm) sonra sıra normale döner")
        self.assertEqual(len(okunan), 3, "eski video hiç, Dota 2'nin üçüncü videosu bugün okunmaz (günde oyun başına 2)")
        self.assertNotIn("eski", okunan)
        for ad, yol in self.yollar.items():
            if os.path.exists(yol):
                with open(yol, encoding="utf-8") as f:
                    self.assertNotIn("-01-15", f.read(), f"yayın tarihi {ad} dosyasına yazılmaz")

    def test_canli_oyunun_yeni_videosu_laptop_payindan_once(self):
        self.canli_kur([], {"laptop": ("RTX 4060 Laptop", "Terraria", 1), "yeni": ("RTX 4060", "Dota 2", 1)})
        Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "istek": 0, "populer": Y.POPULER_EN_FAZLA})   # kapsam sırası sınanır
        _, gem = self.calistir(adet=10)
        self.assertEqual([v for v, _ in gem.istekler], ["yeni", "laptop"])
        self.assertIn("son 3 yıldan 5 ölçümün altında: Dota 2 4", self.rapor)

    def test_canli_oyunda_eski_olcum_yeni_videoyu_engellemez(self):
        """Oyun doymuş (11+ video), kart 15+ ölçümlü ve aynı oyun + kart + ayar eski videoda ölçülmüş: yeni video yine okunur."""
        eski = self.cok_videolu(570, "RTX 4060", 15)
        for k, ayar in zip(eski, ("dusuk", "orta", "yuksek", "ultra")):
            k["ayar"] = ayar
        self.canli_kur(eski, {"yeni": ("RTX 4060", "Dota 2", 1)})
        _, gem = self.calistir(adet=10)
        self.assertEqual([(v, len(k)) for v, k in gem.istekler], [("yeni", 4)])

    def test_canli_oyun_icin_arama_harcanmaz_eski_videosu_populer_kotada_okunmaz(self):
        """Kanalların arşivi zaten her çalıştırmada geziliyor; son 50 videoda yeni video varsa okunur."""
        self.populer_kur(videolu={})
        for once, beklenen in ((5, []), (1, ["v"])):
            self.canli_kur(self.cok_videolu(570, "GTX 1650", 1), {"v": ("RTX 4060", "Dota 2", once)})
            Y._yaz(self.yollar["islenen"], [])
            with mock.patch.object(Y.YouTube, "yuklemeler", lambda s, k, en_fazla_sayfa=200: iter(
                    [["v"]] if en_fazla_sayfa == 1 else [])):       # yalnız popüler kotanın baktığı son 50 video
                yt, gem = self.calistir(adet=20)
            self.assertEqual(yt.arama_istekleri, [])
            self.assertEqual([v for v, _ in gem.istekler], beklenen)
            self.assertEqual(list(self.oku("populer", {})["secilen"]), ["570"] if beklenen else [])

    def test_oncelikli_canli_oyun_yeni_olcum_sayisina_gore_kalir(self):
        Y._yaz(self.yollar["oncelikli"], {"oyunlar": [{"id": 730, "canli": True}, {"id": 570, "canli": True}, {"id": 440}]})
        self.assertEqual(Y.CANLI_HEDEF, 5)
        self.assertEqual(Y.oncelikli_oyunlar({730: 9, 570: 1, 440: 2}, {730: 4, 570: 5}), [730])
        self.assertEqual(Y.oncelikli_oyunlar({}, {}), [730, 570, 440])
        self.assertEqual(Y.canli_oyunlar(), {730, 570})

    def test_oncelikli_listede_canli_oyunlar(self):
        liste = Y._oku(os.path.join(Y.KLASOR, "oncelikli_oyunlar.json"), {})["oyunlar"]
        canli = [x["id"] for x in liste if x.get("canli")]
        # Warzone, Apex, Siege, PUBG, Rocket League, League of Legends, Dota 2, VALORANT
        self.assertLessEqual({1938090, 1172470, 359550, 578080, 252950, -2, 570, -1}, set(canli))
        self.assertEqual([x["id"] for x in liste[:len(canli)]], canli, "canlı oyunlar listenin başında")

    # ---- 2026-12-26: çok oyunlu videolar (bölüm = oyun adı; çözünürlük ve ayar ekrandaki etiketten)
    COK = [(0, "Intro, Specs, Stuff"), (60, "Dota 2"), (160, "Cyberpunk 2077"), (260, "Terraria"), (360, "Conclusion & Rocket League")]

    def cok_kur(self, acik=True, bolumler=COK, baslik="RTX 3060 in 2026 - 20 Games Tested!", canli=(570,), **ek):
        """Arşivde tek video ("cok"): çok oyunlu, bir yıllık."""
        yil = Y.datetime.date.today().year - 1
        SahteYT.sayfalar = [["cok"]]
        SahteYT.videolar = {"cok": video_bolumlu("cok", bolumler, 460, baslik=baslik)}
        SahteYT.videolar["cok"]["snippet"]["publishedAt"] = f"{yil}-01-15T10:00:00Z"
        Y._yaz(self.yollar["ayar"], {"kalibrasyona_kat": True, "ram_islemci_duzeltme": "x", "gta5_surum_duzeltme": "x", "kart_surumu_duzeltme": "x",
                                     **({"cok_oyunlu": True} if acik else {}), **ek})
        Y._yaz(self.yollar["oncelikli"], {"oyunlar": [{"id": i, "canli": True} for i in canli]})
        Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "istek": 0, "populer": Y.POPULER_EN_FAZLA})

    @staticmethod
    def etiketli(*etiketler, fps=100):
        """Her istek için sıradaki etiket: bütün anlarda aynı yazı (None: etiket yok)."""
        return [lambda k, e=e: {"bolumler": [{"bolum": i, "okumalar": [{"fps": fps, "etiket": e, "genislik": 100}] * 5}
                                             for i in range(len(k))]} for e in etiketler]

    def test_cok_oyunlu_kapaliyken_istek_gitmez_video_islenmis_sayilmaz(self):
        self.cok_kur(acik=False)
        _, gem = self.calistir(adet=10)
        self.assertEqual(gem.istekler, [])
        self.assertEqual(self.oku("islenen", []), [], "açılınca okunabilsin")
        self.assertIn("çok oyunlu video", self.rapor)

    def test_cok_oyunlu_bolumler_ekrandaki_etiketle_yazilir_canli_oyun_once(self):
        self.cok_kur()
        SahteGemini.cevaplar = self.etiketli("1080p Ultra", "1080p Max", "720p Low", "1080P  LOWEST")
        _, gem = self.calistir(adet=10)
        self.assertEqual(gem.istekler[0], ("cok", [(100, 160)]), "canlı oyunun bölümü (Dota 2) önce")
        k = {x["bas"]: (x["oyun_id"], x["gpu"], x["cpu"], x["cozunurluk"], x["ayar"], x["olcekleme"], x["durum"], x["etiket"])
             for x in self.oku("olcumler", [])}
        self.assertEqual(len(gem.istekler), 4, "oyun başına bir istek")
        self.assertEqual(k[60], (570, "RTX 3060 12GB", "AMD Ryzen 5 7600", 1080, "ultra", "kapali", "otomatik", "1080p Ultra"))
        self.assertEqual(len(k), 3, "720p bölüm kaydedilmez")
        self.assertEqual({x[4] for x in k.values()}, {"ultra", "dusuk"})
        depo = self.oku("cok_oyunlu", {})["cok"]
        self.assertEqual(sorted(depo), ["160", "260", "360", "60"])
        self.assertEqual(sorted(depo.values()), ["1080p değil", "okundu", "okundu", "okundu"])

    def test_cok_oyunlu_elenen_bolum_yeniden_okunmaz_video_biter(self):
        self.cok_kur()
        SahteGemini.cevaplar = self.etiketli(None, "1080p High / DLSS Q", "1080p Low", "1440p Ultra")
        self.calistir(adet=10)
        self.assertEqual(self.oku("islenen", []), [], "bölüm bölüm okunur: bittiğine sonraki planda karar verilir")
        _, gem = self.calistir(adet=10)
        self.assertEqual(gem.istekler, [])
        self.assertEqual(self.oku("islenen", []), ["cok"])

    def test_cok_oyunlu_gecici_hatada_bolum_elenmez(self):
        self.cok_kur(bolumler=self.COK[:4])
        SahteGemini.cevaplar = [Y.GeciciHata("503")] + self.etiketli("1080p Low", "1080p Low")
        self.calistir(adet=10)
        self.assertEqual(len(self.oku("cok_oyunlu", {})["cok"]), 2)
        SahteGemini.cevaplar = self.etiketli("1080p Low")
        _, gem = self.calistir(adet=10)
        self.assertEqual(gem.istekler, [("cok", [(100, 160)])], "geçici hata alan bölüm sonraki çalıştırmada okunur")

    def test_cok_oyunlu_istem_etiket_ister_normal_istem_degismez(self):
        self.cok_kur()
        SahteGemini.cevaplar = self.etiketli("1080p Low")
        _, gem = self.calistir(adet=1)
        self.assertIn('"etiket"', gem.istemler[0])
        self.assertIn('"genislik"', gem.istemler[0])
        self.assertNotRegex(gem.istemler[0], r"(?i)1080p", "örnek etiket kopyalanmasın diye istemde 1080p geçmez")
        SahteYT.sayfalar, SahteYT.videolar["v"] = [["v"]], video("v")
        _, gem = self.calistir(adet=1)
        self.assertNotIn("etiket", gem.istemler[0])

    def test_yanlislikla_islendi_sayilan_cok_oyunlu_video_bir_kez_geri_alinir(self):
        self.cok_kur()
        SahteYT.videolar.update(olculmus=dict(SahteYT.videolar["cok"], id="olculmus"), tek=video("tek"))
        Y._yaz(self.yollar["olcumler"], [self.kabul_olcum(1091500, "GTX 1650", "orta", video_id="olculmus")])
        Y._yaz(self.yollar["islenen"], ["cok", "olculmus", "tek"])
        SahteGemini.cevaplar = self.etiketli(*["1440p Ultra"] * 4)
        _, gem = self.calistir(adet=10)
        self.assertEqual({v for v, _ in gem.istekler}, {"cok"})
        self.assertEqual(self.oku("islenen", []), ["olculmus", "tek"])
        self.assertTrue(self.oku("ayar", {})["cok_oyunlu_geri_alma"])
        self.calistir(adet=10)
        self.assertEqual(self.oku("islenen", []), ["cok", "olculmus", "tek"], "bitince yeniden işlendi; bir daha geri alınmaz")

    def test_cok_oyunlu_video_basligi_ve_tarihi_saklanmaz(self):
        self.cok_kur()
        SahteGemini.cevaplar = self.etiketli("1080p Low", None, "720p Low", "1080p High")
        self.calistir(adet=10)
        for ad, yol in self.yollar.items():
            if os.path.exists(yol):
                with open(yol, encoding="utf-8") as f:
                    metin = f.read()
                for gizli in ("20 Games Tested", "Conclusion", "Intro", "-01-15"):
                    self.assertNotIn(gizli, metin, ad)

    def test_cok_oyunlu_bolum_kontrol_kanalinda_zwormzla_ayni_oyun_ve_kartsa_okunur(self):
        """Etiket okunmadan ayar bilinmez: çakışma ihtimali oyun + kartla aranır."""
        self.cok_kur()
        SahteYT.kanal_sayfalari = {"UCYcVUqtQ0Bjl_h9qyWu969Q": [[]], "UCyeni": [["cok"]]}
        Y._yaz(self.yollar["olcumler"], [self.kabul_olcum(1091500, "RTX 3060 12GB", "ultra", video_id="zw")])
        SahteGemini.cevaplar = self.etiketli("1080p Ultra")
        with mock.patch.object(Y, "KANALLAR", {"UCYcVUqtQ0Bjl_h9qyWu969Q": "zWORMz Gaming", "UCyeni": "Yeni Kanal"}):
            _, gem = self.calistir(adet=10)
        self.assertEqual(gem.istekler, [("cok", [(200, 260)])], "yalnız Cyberpunk bölümü")
        self.assertEqual(self.oku("ayar", {})["kanallar"]["UCyeni"]["cakisma"], 1)

    def test_istek_acmayan_kanalin_basligi_oyun_istegi_olmaz(self):
        """Donanım kanalının "RX 9060 XT | ADRENALIN 2025 Easy Tutorial" başlığı oyun adı değildir."""
        SahteYT.sayfalar = [["d"]]
        SahteYT.videolar = {"d": video("d", baslik="RTX 3060 | Adrenalin 2025 Easy Tutorial")}
        for kapali, istek in (({KANAL}, {}), (set(), {"adrenalin 2025 easy tutorial"})):
            with mock.patch.object(Y, "ISTEK_ACMAYAN", kapali):
                self.calistir()
            self.assertEqual(set(self.oku("istenen", {})), set(istek))

    def test_okumasi_durdurulan_kanala_hic_istek_gitmez(self):
        """Benchmark Blitzz (2026-12-15): elle kontrol başarısız; popüler kota, kanal doğrulaması ve kapsam sırası
        bu kanala istek harcamaz, raporda yazar."""
        Y._yaz(self.yollar["ayar"], {"kalibrasyona_kat": True, "kanallar": {
            self.BB: {"ad": "Benchmark Blitzz", "durum": "kontrol", "laptop": True}}})
        SahteYT.kanal_sayfalari = {"UCYcVUqtQ0Bjl_h9qyWu969Q": [[]], self.BB: [["bb"]]}
        SahteYT.videolar = {"bb": blitzz_video("bb")}
        SahteYT.aramalar = {"Cyberpunk 2077": ["bb"]}
        with mock.patch.object(Y, "KANALLAR", {"UCYcVUqtQ0Bjl_h9qyWu969Q": "zWORMz Gaming", self.BB: "Benchmark Blitzz"}), \
                mock.patch.object(Y, "OKUMASI_DURDURULAN", {self.BB: "elle kontrol başarısız"}), \
                mock.patch.object(Y, "POPULER_EN_AZ", 5):
            yt, gem = self.calistir(adet=5)
        self.assertEqual(gem.istekler, [])
        self.assertNotIn(Y.KANALLAR.get(self.BB, self.BB), [k for k, _ in yt.arama_istekleri])
        self.assertIn("Okuması durdurulan kanal: Benchmark Blitzz — elle kontrol başarısız", self.rapor)
        self.assertNotIn("UCAB89lnjc4d84tWcJ3T01gw", GERCEK_DURDURULAN, "gerçek ayar: Hydrogen'le açıldı")

    def test_bb_gercek_ayar_hydrogen_10_istek_ve_elle_onay(self):
        self.assertEqual(Y.KANAL_MODELLER[self.BB], ("gemini-4-hydrogen", "gemini-3.8-flash"))
        self.assertEqual(Y.KANAL_GUNLUK_ISTEK[self.BB], 10)
        self.assertNotIn(Y.OKUYUCU_MODEL, Y.KANAL_MODELLER[self.BB])
        ayar = Y._oku(os.path.join(GERCEK_KOK, "data", "youtube", "ayar.json"), {})
        self.assertEqual(ayar["kanallar"][self.BB].get("elle"), "dogrulandi")

    def bb_onayli(self):
        Y._yaz(self.yollar["ayar"], {"kalibrasyona_kat": True, "kanallar": {
            self.BB: {"ad": "Benchmark Blitzz", "durum": "dogrulandi", "elle": "dogrulandi", "laptop": True}}})

    def test_bb_yalniz_izinli_modellerle_okunur_gunluk_pay(self):
        self.bb_onayli()
        SahteYT.kanal_sayfalari = {"UCYcVUqtQ0Bjl_h9qyWu969Q": [[]], self.BB: [["bb"]]}
        SahteYT.videolar = {"bb": blitzz_video("bb")}
        Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "istek": 0, "kanal_istek": {self.BB: 9}})
        with mock.patch.object(Y, "KANALLAR", {"UCYcVUqtQ0Bjl_h9qyWu969Q": "zWORMz Gaming", self.BB: "Benchmark Blitzz"}):
            _, gem = self.calistir(adet=5)
            self.assertEqual(gem.kontrol_istekleri, ["bb"], "izinli modellerle (Lite değil)")
            self.assertEqual(len(gem.istekler), 1, "payda 1 istek kaldı: iki gruptan biri")
            self.assertEqual({k["model"] for k in self.oku("olcumler", [])}, {"gemini-4-hydrogen"})
            self.assertNotIn("bb", self.oku("islenen", []), "kalan grup yarın okunur")
            self.assertEqual(self.oku("butce", {})["kanal_istek"][self.BB], 10)
            self.assertIn("Benchmark Blitzz: yalnız gemini-4-hydrogen / gemini-3.8-flash okur (Lite okumaz); bugün 10/10",
                          self.rapor)
            _, gem = self.calistir(adet=5)       # aynı gün: pay dolu
            self.assertEqual(gem.istekler, [])

    def test_kanala_ozel_talimat_isteme_eklenir(self):
        SahteYT.kanal_sayfalari = {"UCYcVUqtQ0Bjl_h9qyWu969Q": [[]], self.BB: [["bb"]]}
        SahteYT.videolar = {"bb": blitzz_video("bb")}
        Y._yaz(self.yollar["ayar"], {"kalibrasyona_kat": True, "kanallar": {
            self.BB: {"ad": "Benchmark Blitzz", "durum": "kontrol", "laptop": True}}})
        with mock.patch.object(Y, "KANALLAR", {"UCYcVUqtQ0Bjl_h9qyWu969Q": "zWORMz Gaming", self.BB: "Benchmark Blitzz"}):
            _, gem = self.calistir(adet=1)
        self.assertTrue(gem.istemler)
        self.assertIn("Read ONLY the value labelled 'FPS'", gem.istemler[0])
        self.assertIn("NEVER report the '1% LOW'", gem.istemler[0])
        import inspect
        self.assertEqual(inspect.signature(Y.Gemini.oku).parameters["ek_istem"].default, "")

    def test_laptop_kanali_okunur_elle_kontrol_listesi_rapora_yazilir(self):
        Y._yaz(self.yollar["ayar"], {"kalibrasyona_kat": True, "kanallar": {
            self.BB: {"ad": "Benchmark Blitzz", "durum": "kontrol", "laptop": True}}})
        SahteYT.kanal_sayfalari = {"UCYcVUqtQ0Bjl_h9qyWu969Q": [[]], self.BB: [["bb"]]}
        SahteYT.videolar = {"bb": blitzz_video("bb")}
        with mock.patch.object(Y, "KANALLAR", {"UCYcVUqtQ0Bjl_h9qyWu969Q": "zWORMz Gaming", self.BB: "Benchmark Blitzz"}):
            _, gem = self.calistir(adet=3)
        self.assertTrue(gem.istekler)
        self.assertIn("Benchmark Blitzz: elle kontrol listesi", self.rapor)
        self.assertIn("https://youtu.be/bb?t=", self.rapor)
        self.assertIn('"elle": "dogrulandi"', self.rapor)

    # ---- laptop kanalı (Benchmark Blitzz): bölüm bölüm kart, TGP, iki kartlı videoda RTX 50 payı
    BB = "UCAB89lnjc4d84tWcJ3T01gw"

    def test_laptop_iki_kartli_video_pay_doluysa_3050_okunur_5050_yarin(self):
        SahteYT.sayfalar, SahteYT.videolar = [["bb"]], {"bb": blitzz_video("bb")}
        Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "istek": 3, "yeni_nesil": 3})
        Y._yaz(self.yollar["ayar"], {"kanallar": {self.BB: {"ad": "Benchmark Blitzz", "durum": "kontrol", "laptop": True,
                                                            "topluluk": {"cakisma": 1, "medyan_fark": 0.04}}}})
        with mock.patch.object(Y, "KANALLAR", {self.BB: "Benchmark Blitzz"}):
            _, gem = self.calistir(adet=3)
            self.assertEqual(len(gem.istekler), 1, "yalnız RTX 3050 grubu; RTX 5050 isteği pay dolu")
            k = self.oku("olcumler", [])
            self.assertEqual({(x["gpu"], x["tgp"], x["cozunurluk"]) for x in k}, {("RTX 3050 Laptop 4GB", 75, 1080)})
            self.assertEqual(sorted(x["ayar"] for x in k), ["dusuk", "orta"])
            self.assertEqual(self.oku("islenen", []), [], "yarım video bitmiş sayılmaz")
            b = self.oku("butce", {})
            self.assertEqual((b["yeni_nesil"], b["istek"], b["gpu_dagilim"]), (3, 4, {"yuksek": 1}))
            self.assertIn("Kart: **RTX 3050 Laptop 4GB + RTX 5050 Laptop** (RTX 3050 Laptop 4GB: 75 W, "
                          "RTX 5050 Laptop: 85 W) · _RTX 50 / RX 9000 bölümleri", self.rapor)
            self.assertIn("Benchmark Blitzz: 1/3 çakışma (topluluk), medyan fark %4 · durum: kontrol", self.rapor)
            ayar = self.oku("ayar", {})["kanallar"][self.BB]
            self.assertEqual((ayar["laptop"], ayar["topluluk"]["cakisma"]), (True, 1), "YouTube FPS bunları silmez")
            # ertesi kota günü: yalnız kalan RTX 5050 bölümleri, sonra video biter
            b["tarih"] = "2026-01-01"
            Y._yaz(self.yollar["butce"], b)
            _, gem = self.calistir(adet=3)
        self.assertEqual(len(gem.istekler), 1)
        self.assertEqual([k_[0] for k_ in gem.istekler[0][1]], [265, 345], "kesit = başlangıç + 5 sn")
        k = [x for x in self.oku("olcumler", []) if x["gpu"] == "RTX 5050 Laptop"]
        self.assertEqual({(x["tgp"], x["ayar"]) for x in k}, {(85, "yuksek"), (85, "ultra")})
        self.assertEqual(self.oku("islenen", []), ["bb"])
        self.assertEqual(self.oku("butce", {})["yeni_nesil"], 1)

    def test_laptop_listede_olmayan_oyun_butce_harcamadan_atlanir_istek_acilmaz(self):
        SahteYT.sayfalar = [["ab"]]
        SahteYT.videolar = {"ab": blitzz_video("ab", baslik="Astro Bot — Native PC Port | RTX 3050, RTX 5050 Laptop")}
        with mock.patch.object(Y, "KANALLAR", {self.BB: "Benchmark Blitzz"}):
            _, gem = self.calistir(adet=3)
        self.assertEqual(gem.istekler, [])
        self.assertEqual(self.oku("istenen", {}), {})
        self.assertIn("oyun listede yok", self.rapor)

    # ---- ekran kartı önceliği: GTX 10/16, RTX 20/30... ×3; RTX 40 ×1.5; RTX 50 / RX 9000 ×0.5 ve günde en fazla 3 istek
    def kartli(self, vid, kart, oyun="Cyberpunk 2077"):
        return video(vid, baslik=f"{kart} | {oyun} - 1080p Low, Medium, High, Ultra")

    @mock.patch.object(Y, "OYUN_GUNLUK_VIDEO", 99)
    def test_kanal_gecisi_ayni_oyunda_yuksek_agirlikli_kart_once(self):
        SahteYT.sayfalar = [["r5", "r4", "g10", "rx9"]]
        SahteYT.videolar = {"r5": self.kartli("r5", "RTX 5070"), "r4": self.kartli("r4", "RTX 4060"),
                            "g10": self.kartli("g10", "GTX 1060"), "rx9": self.kartli("rx9", "RX 9070 XT")}
        _, gem = self.calistir(adet=4)
        self.assertEqual([v for v, _ in gem.istekler], ["g10", "r4", "r5", "rx9"],
                         "×3 -> ×1.5 -> ×0.5 (eşitlikte sayfa sırası)")
        b = self.oku("butce", {})
        self.assertEqual(b["yeni_nesil"], 2)
        self.assertEqual(b["gpu_dagilim"], {"yuksek": 1, "normal": 1, "dusuk": 2})
        self.assertIn("GPU dağılımı bugün: GTX/RTX20-30: 1, RTX40/RX7000: 1, RTX50/RX9000: 2/3", self.rapor)

    @mock.patch.object(Y, "OYUN_GUNLUK_VIDEO", 99)
    def test_gunluk_3_siniri_butce_harcamadan_atlar_ertesi_gun_aday(self):
        ids = ["n1", "n2", "n3", "n4", "n5"]
        SahteYT.sayfalar = [ids + ["eski"]]
        # farklı RTX 50 kartları (aynı oyun + kart + ayar ikinci kez okunmaz)
        SahteYT.videolar = {v: self.kartli(v, k) for v, k in zip(ids, ("RTX 5070", "RTX 5080", "RTX 5060",
                                                                         "RTX 5090", "RTX 5070 Ti"))}
        SahteYT.videolar["eski"] = self.kartli("eski", "RTX 2060", "Hogwarts Legacy")
        Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "istek": 6, "yeni_nesil": 1})
        _, gem = self.calistir(adet=10)
        # kapsam sırası: ölçümsüz Cyberpunk (n1), sonra ölçümsüz Hogwarts (eski), sonra az ölçümlü Cyberpunk
        self.assertEqual([v for v, _ in gem.istekler], ["n1", "eski", "n2"], "1 + 2 = 3; kalan RTX 50 atlanır")
        b = self.oku("butce", {})
        self.assertEqual((b["yeni_nesil"], b["istek"]), (3, 9), "atlanan videolar istek harcamaz")
        self.assertEqual(set(self.oku("islenen", [])), {"eski", "n1", "n2"}, "atlananlar işlenmiş sayılmaz")
        self.assertIn("RTX50/RX9000: 3/3", self.rapor)
        # aynı gün sonraki pencere: pay dolu, hiç RTX 50 isteği gitmez
        _, gem = self.calistir(adet=10)
        self.assertEqual(gem.istekler, [])
        # ertesi kota günü: sayaç sıfırlanır, kalanlar yine aday
        b = self.oku("butce", {})
        b["tarih"] = "2026-01-01"
        Y._yaz(self.yollar["butce"], b)
        _, gem = self.calistir(adet=10)
        self.assertEqual([v for v, _ in gem.istekler], ["n3", "n4", "n5"])

    def test_cpu_videosu_gpu_sinirina_ve_agirligina_takilmaz(self):
        v = CpuVideolari._cpu_video(None, "cv1", bolum_sayisi=2)
        v["snippet"]["description"] = v["snippet"]["description"].replace("RTX 4090", "RTX 5090")
        SahteYT.sayfalar, SahteYT.videolar = [["cv1"]], {"cv1": v}
        Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "istek": 3, "yeni_nesil": 3})
        with mock.patch.object(Y, "KANALLAR", {"UC_CPU": "Testing Games"}), \
                mock.patch.object(Y, "KANAL_TUR", {"UC_CPU": "cpu"}):
            _, gem = self.calistir(adet=3)
        self.assertEqual([v for v, _ in gem.istekler], ["cv1"], "RTX 5090'lı CPU videosu pay dolu olsa da okunur")
        b = self.oku("butce", {})
        self.assertEqual(b["yeni_nesil"], 3, "CPU videosu RTX 50 sayacına yazılmaz")
        self.assertEqual(b["cpu_istek"], 1, "CPU payı kuralı işler")
        self.assertEqual(b["gpu_dagilim"], {"cpu": 1})
        self.assertIn("CPU videosu (sınırsız): 1", self.rapor)

    def test_populer_kotada_yuksek_agirlikli_kart_ve_3_siniri(self):
        """Popüler oyunda da: aynı oyunun adaylarından eski kartın videosu seçilir (kontrol kanalında olsa bile);
        yalnız RTX 50 videosu olan oyun pay doluysa atlanır (video yok yazılmaz, seçilmiş sayılmaz)."""
        self.uc_kanal(kanal_sayfalari={self.ZW: [["zw730", "zw570"]], self.TI: [["ti730"]]})
        SahteYT.videolar.update({
            "zw730": self.kartli("zw730", "RTX 5070", "Counter-Strike 2"),
            "ti730": self.kartli("ti730", "GTX 1650", "Counter-Strike 2"),
            "zw570": self.kartli("zw570", "RTX 5080", "Dota 2")})
        with mock.patch.object(Y, "POPULER_EN_AZ", 2), \
                mock.patch.object(Y, "populer_sirasi", lambda havuz, *a: sorted(havuz, key=lambda o: o["id"] != 730)):
            Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "istek": 3, "yeni_nesil": 3})
            yt, gem = self.calistir(adet=5)
        self.assertEqual([v for v, _ in gem.istekler][:1], ["ti730"], "GTX 1650 (×3) RTX 5070'ten (×0.5) önce")
        self.assertNotIn("zw570", [v for v, _ in gem.istekler])
        self.assertNotIn("zw730", [v for v, _ in gem.istekler])
        depo = self.oku("populer", {})
        self.assertEqual(set(depo["secilen"]), {"730"})
        self.assertIn("yalnız RTX 50 / RX 9000 videosu olan (yarın): Dota 2", self.rapor)
        b = self.oku("butce", {})
        self.assertEqual((b["populer"], b["yeni_nesil"]), (1, 3), "popüler kota sayacı yine işler; pay aşılmaz")
        self.assertIn("Popüler: 1/2-10 okundu (Counter-Strike 2 [Tech Imperium])", self.rapor)

    def populer_aday(self, zw_kart, ti_kart="GTX 1650"):
        """CS2 için zWORMz'da zw_kart (None: video yok), Tech Imperium'da ti_kart videosu; okunan ilk video."""
        self.uc_kanal(kanal_sayfalari={self.ZW: [["zw730"] if zw_kart else []], self.TI: [["ti730"]]})
        if zw_kart:
            SahteYT.videolar["zw730"] = self.kartli("zw730", zw_kart, "Counter-Strike 2")
        SahteYT.videolar["ti730"] = self.kartli("ti730", ti_kart, "Counter-Strike 2")
        with mock.patch.object(Y, "populer_sirasi", lambda havuz, *a: sorted(havuz, key=lambda o: o["id"] != 730)):
            _, gem = self.calistir(adet=1)
        return gem.istekler[0][0]

    def test_populer_onayli_kanal_x3_ya_da_x15_ise_once_o(self):
        self.assertEqual(self.populer_aday("RTX 4060"), "zw730", "onaylı ×1.5, kontrol ×3'ün önünde")

    def test_populer_onayli_kanal_x3_kontrol_x3(self):
        self.assertEqual(self.populer_aday("RTX 2060"), "zw730")

    def test_populer_onayli_kanal_yalniz_x05_ise_kontrol_one_gecer(self):
        self.assertEqual(self.populer_aday("RTX 5070"), "ti730")

    def test_populer_onayli_kanalda_video_yoksa_kontrol(self):
        self.assertEqual(self.populer_aday(None), "ti730")

    def test_populer_ikisi_de_x05_ise_onayli_once(self):
        self.assertEqual(self.populer_aday("RTX 5070", "RX 9070 XT"), "zw730", "eşit ağırlıkta kanal sırası")

    def test_populer_kota_pay_bosken_yeni_nesil_okunur_ust_sinir_10_korunur(self):
        self.uc_kanal(kanal_sayfalari={self.ZW: [["zw570"]]})
        SahteYT.videolar["zw570"] = self.kartli("zw570", "RX 9070 XT", "Dota 2")
        with mock.patch.object(Y, "populer_sirasi", lambda havuz, *a: sorted(havuz, key=lambda o: o["id"] != 570)):
            Y._yaz(self.yollar["butce"], {"tarih": Y.kota_gunu(), "istek": 9, "populer": 9, "yeni_nesil": 2,
                                          "populer_oyunlar": [252950]})
            _, gem = self.calistir(adet=5)
        self.assertEqual([v for v, _ in gem.istekler], ["zw570"])
        b = self.oku("butce", {})
        self.assertEqual((b["populer"], b["yeni_nesil"]), (10, 3))



def http_hata(kod, kota=None):
    govde = {"error": {"message": "busy", "details": [{"violations": [{"quotaId": kota}]}] if kota else []}}
    return Y.urllib.error.HTTPError("https://x", kod, "hata", {}, io.BytesIO(json.dumps(govde).encode()))


def gemini_yaniti(n):
    """n kesitlik geçerli generateContent cevabı."""
    metin = json.dumps(dogru_cevap(range(n)))
    return {"candidates": [{"content": {"parts": [{"text": metin}]}, "finishReason": "STOP"}]}


class OkuyucuVeOrneklem(unittest.TestCase):
    """Okuyucu model (Flash-Lite) + örneklem kontrolü, model sınırları, kapsam sırası (gerçek Gemini._sor, sahte HTTP)."""

    def gemini(self, yanitlar, **kw):
        self.giden = []

        def sahte_istek(url, veri=None, baslik=None, zaman=600):
            self.assertIn("models/", url, "model listesi sorulmamalı (zincir verildi)")
            self.giden.append(url.split("models/")[1].split(":")[0])
            y = yanitlar.pop(0)
            if isinstance(y, Exception):
                raise y
            return y(len(veri["contents"][0]["parts"]) - 1) if callable(y) else y
        for p in (mock.patch.object(Y, "_istek", sahte_istek), mock.patch.object(Y.time, "sleep", lambda s: None)):
            p.start()
            self.addCleanup(p.stop)
        return Y.Gemini("sahte", zincir=[Y.OKUYUCU_MODEL], kontrolcular=Y.KONTROL_MODELLERI, **kw)

    def test_uretim_ayarlari(self):
        self.assertEqual(Y.OKUYUCU_MODEL, "gemini-3.5-flash-lite")
        self.assertEqual(Y.KONTROL_MODELLERI, ("gemini-3.8-flash", "gemini-4-hydrogen"))
        self.assertEqual(Y.MODEL_GUNLUK, {"gemini-3.5-flash-lite": 500, "gemini-3.8-flash": 20, "gemini-4-hydrogen": 20})
        self.assertEqual(Y.GUNLUK_ISTEK, 500)
        # istekler arası bekleme her modelin dakikalık sınırının altında kalır
        self.assertLessEqual(60 / Y.ISTEK_ARASI, min(Y.MODEL_DAKIKA.values()))
        self.assertEqual(Y.ORNEK_FARK, 0.15)

    def test_okuyucu_yalniz_lite_503te_ayni_modelle_tekrar(self):
        gem = self.gemini([http_hata(503), gemini_yaniti])
        gem.oku("v", [{"bas": 30, "son": 120}])
        self.assertEqual(self.giden, [Y.OKUYUCU_MODEL, Y.OKUYUCU_MODEL])
        self.assertEqual(gem.son_model, Y.OKUYUCU_MODEL)
        self.assertEqual(gem.model_istek, {Y.OKUYUCU_MODEL: 2})

    def test_kontrol_modelleri_sirayla_ve_gunluk_sinirlari(self):
        gem = self.gemini([gemini_yaniti, gemini_yaniti],
                          model_hakki={"gemini-3.8-flash": 1, "gemini-4-hydrogen": 1, Y.OKUYUCU_MODEL: 500})
        gem.oku("v", [{"bas": 30, "son": 120}], modeller=gem.kontrolcular)
        gem.oku("v", [{"bas": 30, "son": 120}], modeller=gem.kontrolcular)
        self.assertEqual(self.giden, ["gemini-3.8-flash", "gemini-4-hydrogen"], "3.8 Flash dolunca Hydrogen")
        with self.assertRaises(Y.LimitDoldu) as h:
            gem.oku("v", [{"bas": 30, "son": 120}], modeller=gem.kontrolcular)
        self.assertIn("günlük sınırı", str(h.exception))
        self.assertEqual(gem.model_kalan(Y.OKUYUCU_MODEL), 500, "kontrol istekleri okuyucu hakkından düşmez")

    def test_sayac_her_denemeyi_sayar_ve_aninda_kaydeder(self):
        """Zaman aşımı, 503 ve 5xx denemeleri de günlük sayaca girer (Google hepsini sayar); her denemede kaydedilir."""
        sayac, kayit = {"gemini-3.8-flash": 10}, []
        gem = self.gemini([TimeoutError("timed out"), http_hata(503), http_hata(500), gemini_yaniti],
                          gunluk_sayac=sayac, kaydet=lambda: kayit.append(dict(sayac)))
        with self.assertRaises(Y.GeciciHata):
            gem.oku("v", [{"bas": 30, "son": 120}], modeller=gem.kontrolcular)   # 3.8 Flash zaman aşımı, Hydrogen 503
        gem.oku("v", [{"bas": 30, "son": 120}])                                   # Lite: 500, sonra cevap
        self.assertEqual(sayac, {"gemini-3.8-flash": 11, "gemini-4-hydrogen": 1, Y.OKUYUCU_MODEL: 2})
        self.assertEqual(gem.model_istek, {"gemini-3.8-flash": 1, "gemini-4-hydrogen": 1, Y.OKUYUCU_MODEL: 2})
        self.assertEqual(len(kayit), 4, "her deneme anında kaydedilir")

    def test_429_modeli_gun_icin_dolu_isaretler_sayilmaz(self):
        """Ayrıntısız (ya da günlük) 429: deneme sayılmaz, model o gün dolu, 429 anındaki sayaç saklanır; Hydrogen'e geçilir."""
        sayac, dolu = {"gemini-3.8-flash": 14}, {}
        gem = self.gemini([http_hata(429), gemini_yaniti, gemini_yaniti], gunluk_sayac=sayac, dolu_kaydi=dolu,
                          model_hakki={"gemini-3.8-flash": 6, "gemini-4-hydrogen": 20, Y.OKUYUCU_MODEL: 500})
        gem.oku("v", [{"bas": 30, "son": 120}], modeller=gem.kontrolcular)
        self.assertEqual(self.giden, ["gemini-3.8-flash", "gemini-4-hydrogen"])
        self.assertEqual(sayac["gemini-3.8-flash"], 14, "Google'ın reddettiği istek sayılmaz")
        self.assertEqual(dolu, {"gemini-3.8-flash": 14})
        self.assertEqual(gem.model_kalan("gemini-3.8-flash"), 0)
        gem.oku("v", [{"bas": 30, "son": 120}], modeller=gem.kontrolcular)
        self.assertEqual(self.giden[-1], "gemini-4-hydrogen", "dolu model bir daha denenmez")
        # sonraki çalıştırma: dolu kaydı bütçeden gelir, model hiç denenmez
        gem2 = self.gemini([gemini_yaniti], dolu_kaydi=dolu)
        gem2.oku("v", [{"bas": 30, "son": 120}], modeller=gem2.kontrolcular)
        self.assertEqual(self.giden, ["gemini-4-hydrogen"])

    def test_dakikalik_429_bir_kez_beklenir_tekrarlarsa_dolu(self):
        dakika = "GenerateRequestsPerMinutePerProjectPerModel-FreeTier"
        gem = self.gemini([http_hata(429, dakika), gemini_yaniti], dolu_kaydi={})
        gem.oku("v", [{"bas": 30, "son": 120}])
        self.assertEqual(self.giden, [Y.OKUYUCU_MODEL] * 2)
        self.assertEqual(gem.gunluk_dolu, set())
        gem = self.gemini([http_hata(429, dakika), http_hata(429, dakika)], dolu_kaydi={})
        with self.assertRaises(Y.LimitDoldu):
            gem.oku("v", [{"bas": 30, "son": 120}])
        self.assertEqual(gem.gunluk_dolu, {Y.OKUYUCU_MODEL})

    def test_kontrol_modeli_503te_digerine_gecer(self):
        gem = self.gemini([http_hata(503), gemini_yaniti])
        gem.oku("v", [{"bas": 30, "son": 120}], modeller=gem.kontrolcular)
        self.assertEqual(self.giden, ["gemini-3.8-flash", "gemini-4-hydrogen"])

    def test_ornek_secimi_kararli_ve_dortte_bir(self):
        ids = [f"v{i}" for i in range(2000)]
        secilen = [v for v in ids if Y.ornek_secilir(v)]
        self.assertEqual(secilen, [v for v in ids if Y.ornek_secilir(v)])
        self.assertAlmostEqual(len(secilen) / len(ids), 1 / Y.ORNEK_ORANI, delta=0.03)

    def test_ornek_uygula_yuzde_15(self):
        k = {"fps": 100.0, "durum": "otomatik", "kesit": [35, 155], "ornek": "bekliyor"}
        self.assertEqual(Y.ornek_uygula(dict(k), {"fps": 87.0}, "m"), "tuttu")      # %14,9
        k2 = dict(k)
        self.assertEqual(Y.ornek_uygula(k2, {"fps": 86.0}, "m"), "tutmadi")         # %16,3
        self.assertEqual((k2["durum"], k2["ornek_model"], k2["ornek_fps"]), ("kontrol", "m", 86.0))
        self.assertNotIn("kesit", k2)

    def test_kapsam_anahtari_katmanlari(self):
        """Farklı video sayısı v: öncelikli (v<2), v=0, v=1 (farklı kart önce), 2-5 (az ölçülen kart önce), 6+."""
        def p(oid, kart):
            return {"oyun_id": oid, "gpu": kart, "kartlar": [kart]}
        sira = {1: 0, 2: 50, 3: 10, 4: 5, 5: 1, 6: 20, 7: 99}
        v = {3: 1, 4: 1, 5: 2, 6: 5, 1: 6, 7: 1}
        kart = {"RTX 4060": 40, "RX 6600": 3, "GTX 1650": 3}
        oyun_kart = {4: {"RTX 4060"}, 3: {"RTX 4060"}}
        beklenen = [(7, "RTX 4060"), (2, "RTX 4060"), (4, "RX 6600"), (4, "RTX 4060"), (3, "RX 6600"),
                    (5, "RX 6600"), (6, "GTX 1650"), (5, "RTX 4060"), (6, "RTX 4060"), (1, "RX 6600")]
        adaylar = [p(*x) for x in beklenen]
        random.Random(5).shuffle(adaylar)
        sirali = sorted(adaylar, key=lambda x: Y.kapsam_anahtari(x, v, sira, kart, oyun_kart, oncelikli={7}))
        self.assertEqual([(x["oyun_id"], x["gpu"]) for x in sirali], beklenen)
        self.assertTrue(Y.az_temsil_mi(p(9, "RTX 3050 Laptop 4GB")))
        self.assertTrue(Y.az_temsil_mi(p(9, "GTX 1660 Super")))
        self.assertFalse(Y.az_temsil_mi(p(9, "RTX 4060")))

    def test_kapsam_sayimi_farkli_video_sayar(self):
        temel = {"kanal": Y.TK.REFERANS_KANAL, "durum": "otomatik", "cozunurluk": 1080, "oyun_id": 1, "ayar": "orta"}
        o = [{**temel, "video": "a", "gpu": "X"}, {**temel, "video": "a", "gpu": "X", "ayar": "ultra"},
             {**temel, "video": "b", "gpu": "Y"}, {**temel, "video": "c", "gpu": "Z", "durum": "kontrol"},
             {**temel, "video": "d", "gpu": "Z", "kanal": "onaysiz"}, {**temel, "video": "e", "gpu": "Z", "tur": "cpu"}]
        self.assertEqual(Y.kapsam_sayimi(o, {Y.TK.REFERANS_KANAL}),
                         {"video": {1: 2}, "kart": {"X": 2, "Y": 1}, "oyun_kart": {1: {"X", "Y"}},
                          "kart_video": {(1, "X"): 1, (1, "Y"): 1}})

    def test_bekletme_nedeni(self):
        p = lambda yayin=None, **ek: {"oyun_id": 1, "gpu": "X", "yayin": yayin, **ek}  # noqa: E731
        puan = {"X": 100, "Y": 50, "Z": 30}
        sayim = lambda v, kartlar="XYZ": {"video": {1: v}, "oyun_kart": {1: set(kartlar)}}  # noqa: E731
        n = lambda plan, v: Y.bekletme_nedeni(plan, sayim(v), puan, "2026-12-25")  # noqa: E731
        self.assertEqual((Y.DOYMUS_VIDEO, Y.DOYMUS_KART, Y.ZAYIF_KART, Y.GUCLU_KART), (6, 3, 40, 60))
        self.assertEqual([n(p(), 5), n(p(), 6), n(p(), 11)], [None, "doymus", "doymus"])
        self.assertEqual([n(p("2023-12-24T23:00:00Z"), v) for v in (0, 1, 2)], [None, None, "eski"])
        self.assertIsNone(n(p("2023-12-25T00:00:00Z"), 5), "tam 3 yıl eski sayılmaz")
        self.assertIsNone(n(p("2019-01-01T00:00:00Z", tur="cpu"), 20), "CPU videolarına uygulanmaz")
        c = lambda yayin, cikis: Y.bekletme_nedeni(p(yayin), sayim(0, ""), puan, "2026-12-25", {1: cikis})  # noqa: E731
        self.assertEqual([c("2020-05-31T00:00:00Z", "2020-06-01"), c("2020-06-01T00:00:00Z", "2020-06-01"),
                          c("2020-06-15T00:00:00Z", "2020-06"), c("2020-05-01T00:00:00Z", None),
                          c("2026-07-27T00:00:00Z", "2026-07-28")], ["cikis", None, None, None, None],
                         "yalnız 3 yıldan eski videoda; yeni oyunun erken kopya / beta videosu eskisi gibi okunur")
        self.assertEqual([Y.bekletme_nedeni(p(kartlar=k), sayim(11, "XY"), puan, "2026-12-25") for k in (["X", "Z"], ["X", "Y"])],
                         [None, "kart"], "iki kartlı videoda eksik grubun kartı yeter")

    def test_elle_kontrol_listesi(self):
        olcumler = [{"video": f"v{i}", "kanal": "K", "bas": 100 + i, "oyun_id": 1, "gpu": "RTX 3050 Laptop 4GB",
                     "ayar": "orta", "cozunurluk": 1080, "fps": 50.0 + i, "tarih": f"2026-12-{10 + i}",
                     "model": Y.OKUYUCU_MODEL} for i in range(7)]
        liste = Y.elle_kontrol_listesi(olcumler, "K", {1: "Oyun"})
        self.assertEqual(len(liste), Y.ELLE_KONTROL_SAYISI)
        self.assertTrue(liste[0].startswith("1. https://youtu.be/v6?t=111 — Oyun · RTX 3050 Laptop 4GB · orta · 1080p: **56 FPS**"))
        self.assertIn("bölüm bitene kadar, en çok 2 dk", liste[0])


class LiteKorumasi(unittest.TestCase):
    ZW, TI = "UCYcVUqtQ0Bjl_h9qyWu969Q", "UCTRVJFBQxb-aCNzBQ--g4pg"

    def kontrol(self, kanal, tuttu, tarih="2026-12-15"):
        return {"kanal": kanal, "ornek": "tuttu" if tuttu else "tutmadi", "ornek_tarih": tarih}

    def test_esik_pencere_ve_en_az(self):
        o = ([self.kontrol(self.ZW, i > 0) for i in range(5)]                    # 1/5 = %20: sınırda, kapanmaz
             + [self.kontrol(self.TI, i > 1) for i in range(5)]                  # 2/5 = %40: kapanır
             + [self.kontrol("UCaz", False) for _ in range(4)]                   # 4/4 ama 5'ten az kontrol
             + [self.kontrol(self.ZW, False, "2026-12-08")] * 3                  # 8 gün önce: sayılmaz
             + [{"kanal": self.ZW, "ornek": "bekliyor"}])
        oz = Y.lite_orneklem_ozeti(o, "2026-12-15")
        self.assertEqual(oz[self.ZW], {"kontrol": 5, "farkli": 1, "kapali": False})
        self.assertEqual(oz[self.TI], {"kontrol": 5, "farkli": 2, "kapali": True})
        self.assertFalse(oz["UCaz"]["kapali"])
        self.assertEqual(Y.lite_orneklem_ozeti([self.kontrol(self.ZW, False, "2026-12-09")] * 5, "2026-12-15")[self.ZW]
                         ["kontrol"], 5, "7 günlük pencerenin ilk günü dahil")
        satirlar = Y.lite_orneklem_satirlari(o, "2026-12-15", {self.ZW: "zWORMz", self.TI: "Tech Imperium"})
        self.assertIn("son 7 gün 14 kontrol, 7 fark >%15", satirlar[0])
        self.assertEqual(len(satirlar), 2)
        self.assertIn("⚠️ Lite Tech Imperium kanalında ana okuyucu değil: son 7 günde 2/5", satirlar[1])
        self.assertIn("gemini-3.8-flash + gemini-4-hydrogen", satirlar[1])

    def test_ornek_uygula_tarih_yazar(self):
        k = {"fps": 100.0, "kesit": [1, 2]}
        Y.ornek_uygula(k, {"fps": 99.0}, "m", "2026-12-15")
        self.assertEqual(k["ornek_tarih"], "2026-12-15")


class KanalModelKisiti(unittest.TestCase):
    BB, ZW = "UCAB89lnjc4d84tWcJ3T01gw", "UCYcVUqtQ0Bjl_h9qyWu969Q"

    def kayit(self, model, video="v", kanal=None):
        return {"video": video, "kanal": kanal or self.BB, "bas": 30, "oyun_id": 1091500, "gpu": "RTX 3050 Laptop 4GB",
                "cpu": "Intel Core i5-11400H", "ram": 16, "cozunurluk": 1080, "ayar": "orta", "olcekleme": "kapali",
                "fg": False, "rt": False, "dlss5": False, "fps": 60.0, "durum": "otomatik", "model": model}

    def test_lite_okumasi_onayli_kanalda_kabul_edilmez(self):
        onayli = {self.BB, self.ZW}
        self.assertFalse(Y.kabul_edilen(self.kayit(Y.OKUYUCU_MODEL), onayli))
        self.assertTrue(Y.kabul_edilen(self.kayit("gemini-4-hydrogen"), onayli))
        self.assertTrue(Y.kabul_edilen(self.kayit("gemini-3.8-flash"), onayli))
        self.assertTrue(Y.kabul_edilen(self.kayit(Y.OKUYUCU_MODEL, kanal=self.ZW), onayli), "kısıt yalnız o kanalda")

    def test_kalibrasyona_yalniz_hydrogen_flash_okumalari_girer(self):
        import topluluk_kalibrasyon as TK
        d = tempfile.mkdtemp()
        olcum, ayar = os.path.join(d, "o.json"), os.path.join(d, "a.json")
        Y._yaz(olcum, [self.kayit(Y.OKUYUCU_MODEL, "lite"), self.kayit("gemini-4-hydrogen", "hyd"),
                       self.kayit("gemini-3.8-flash", "fl")])
        Y._yaz(ayar, {"kalibrasyona_kat": True, "kanallar": {self.BB: {"elle": "dogrulandi", "laptop": True}}})
        kararlar = {}
        gruplar = TK.youtube_gruplari(olcum, ayar, kararlar)
        self.assertEqual(sorted(g["video"] for g in gruplar), ["fl", "hyd"])
        self.assertEqual(kararlar.get("lite@30"), "diger")


class ElleKontrol(unittest.TestCase):
    def test_gercek_dosya_ve_satirlar(self):
        s = Y.elle_kontrol_satirlari()
        zw = next(x for x in s if "zWORMz" in x)
        self.assertTrue(zw.startswith("- 2026-12-15 · zWORMz Gaming"))
        self.assertIn("geçti — 143/143, 47/47, 783/840 (fark %-7..%0)", zw)
        bb = next(x for x in s if "Benchmark Blitzz" in x)
        self.assertIn("kaldı — 90/142", bb)


class CeliskiYenidenOkuma(unittest.TestCase):
    """Tahminle çeliştiği için "kontrol"e alınan test (arac/celiski.py) güçlü modelle yeniden okunur"""
    ZW = Y.TK.REFERANS_KANAL

    def k(self, video="v", fps=50.0, **ek):
        return {"video": video, "kanal": self.ZW, "bas": 100, "oyun_id": 1, "gpu": "X", "cpu": "C", "ayar": "ultra", "cozunurluk": 1080,
                "olcekleme": "kapali", "fg": False, "rt": False, "fps": fps, "low1": None, "durum": "kontrol", "tarih": "2026-12-20",
                "model": Y.OKUYUCU_MODEL, "kesit": [105, 200], "celiski": "bekliyor", "not": "tahminle çelişiyor", **ek}

    def gem(self, *fpsler):
        class Gem:
            kontrolcular, istek, son_model, istenen = ["guclu-1", "guclu-2"], 0, None, []

            def oku(self, vid, bolumler, modeller=None, **_):
                self.istek += 1
                self.son_model = modeller[0]
                self.istenen.append((vid, [b["kesit"] for b in bolumler], modeller))
                f = fpsler[self.istek - 1]
                return {"bolumler": [{"bolum": i, "okumalar": [{"fps": f}] * 5 if f else []} for i in range(len(bolumler))]}
        g = Gem()
        g.istenen = []
        return g

    def test_ayni_okuma_dogrular_ve_bir_daha_isaretlenmez(self):
        k, sayac, gem = self.k(), {}, self.gem(54)            # eskisinin %10'u içinde
        self.assertEqual(Y.lite_kontrol_yeniden(gem, [k], sayac, 10), {"v"})
        self.assertEqual((k["durum"], k["celiski"], k["fps"], k["model"]), ("otomatik", "dogrulandi", 50.0, Y.OKUYUCU_MODEL))
        self.assertEqual((k["yeniden_model"], k["yeniden_fps"], sayac["dogrulandi"]), ("guclu-1", 54.0, 1))
        self.assertNotIn("tahminle çelişiyor", k["not"].split("; "))
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, Y.TK.CELISKILER)
            Y._yaz(yol, {"kayitlar": [k]})
            self.assertEqual(Y.TK.celiski_isaretle([k], yol), [])
        self.assertEqual(Y.yeniden_okunacaklar([k]), [])

    def test_farkli_okuma_yeni_degeri_yazar(self):
        """%10'dan farklı: yeni değer geçer, eskisi "onceki_fps"te; yeni değer de çelişirse yeniden işaretlenebilir"""
        for ornek, kalan in (("bekliyor", None), ("tuttu", "tuttu")):
            k, sayac = self.k(ornek=ornek), {}
            Y.lite_kontrol_yeniden(self.gem(130), [k], sayac, 10)
            self.assertEqual((k["durum"], k["fps"], k["onceki_fps"], k["model"]), ("otomatik", 130.0, 50.0, "guclu-1"))
            self.assertNotIn("celiski", k)
            self.assertNotIn("tahminle çelişiyor", k["not"].split("; "))
            self.assertEqual((sayac["degisti"], k.get("ornek")), (1, kalan))

    def test_dogrulanan_test_baska_nedenle_yeniden_okununca_isaretlenmez(self):
        """Yöntem yenilemesi her gün eski testleri yeniden okur: aynı değer (%10 içinde) çıkarsa doğrulama kalır"""
        for fps, kalan in ((54.0, "dogrulandi"), (46.0, "dogrulandi"), (56.0, None), (44.0, None)):
            k = self.k(durum="otomatik", celiski="dogrulandi")
            Y.okuma_yaz(k, {"fps": fps, "low1": None, "okuma": 5, "yayilim": 0.0, "durum": "otomatik"})
            self.assertEqual((k["fps"], k.get("celiski")), (fps, kalan))
        k = self.k()                                          # henüz doğrulanmamış işaret yeni okumayla kalkar
        Y.okuma_yaz(k, {"fps": 50.0, "low1": None, "okuma": 5, "yayilim": 0.0, "durum": "otomatik"})
        self.assertNotIn("celiski", k)

    def test_olcumsuz_kalan_oyunun_testi_once_okunur(self):
        """Bütün testleri çelişen oyun ölçümsüz kalır, tahmini gereksinime döner (Rocket League, 27.12.2026: 780M'de 82 -> 34,
        gerçek 90): önce onlar, içlerinde de en çok testi çelişen"""
        dolu = self.k("dolu", oyun_id=1, tarih="2026-12-26")
        kabul = self.k("kabul", oyun_id=1, durum="otomatik", celiski="dogrulandi")
        tek = self.k("tek", oyun_id=2, tarih="2026-12-25")
        iki = [self.k(v, oyun_id=3, tarih="2026-12-01") for v in ("iki-a", "iki-b")]
        self.assertEqual([k["video"] for k in Y.yeniden_okunacaklar([dolu, kabul, tek, *iki])], ["iki-a", "iki-b", "tek", "dolu"])

    def test_tutarsiz_ya_da_okunamayan_kontrolde_kalir_en_fazla_iki_deneme(self):
        k = self.k(yeniden="tuttu", yeniden_deneme=2)          # önceki yeniden okuma hakkı ayrı sayılır
        for deneme in (1, 2):
            self.assertEqual(Y.yeniden_okunacaklar([k]), [k])
            Y.lite_kontrol_yeniden(self.gem(None), [k], {}, 10)
            self.assertEqual((k["durum"], k["celiski"], k["fps"], k["celiski_deneme"]), ("kontrol", "bekliyor", 50.0, deneme))
        self.assertEqual(Y.yeniden_okunacaklar([k]), [])

    def test_modeller_anlasamazsa_sonsuza_kadar_okunmaz(self):
        k = self.k()
        for fps in (130, 60):
            Y.lite_kontrol_yeniden(self.gem(fps), [k], {}, 10)
            self.assertEqual((k["durum"], k["fps"]), ("otomatik", float(fps)))
            k.update(durum="kontrol", celiski="bekliyor")
        self.assertEqual(Y.yeniden_okunacaklar([k]), [])

    def test_sirada_once_ve_lite_okumaz(self):
        """Uygulamadan bir test çıkardığı için öteki "kontrol"lerden önce; Lite'ın sırasına (kontrol_sirasi) girmez"""
        yalniz = self.k("a", oyun_id=2, celiski=None, tarih="2026-12-27")
        celisen = [self.k("b", model="gemini-3.8-flash"), self.k("c", ornek="tutmadi")]
        self.assertEqual([k["video"] for k in Y.yeniden_okunacaklar([yalniz, *celisen])], ["b", "c", "a"])
        self.assertEqual([k["video"] for k in Y.kontrol_sirasi([yalniz, *celisen], {})], ["a"])

    def test_kesiti_saklanmamis_kayit(self):
        k = self.k(kesit=None)
        yt = CpuTamamla.SahteYT({"v": "bölüm yok"})
        yt.detaylar = lambda ids: [{"id": i, "snippet": {"description": ""}, "contentDetails": {"duration": "PT10M"}} for i in ids]
        gem = self.gem(50)
        Y.lite_kontrol_yeniden(gem, [k, self.k("z", durum="otomatik", celiski=None)], {}, 10, yt)
        self.assertEqual([x[1] for x in gem.istenen], [[(105, 130)]])
        self.assertEqual(k["celiski"], "dogrulandi")

    def test_istek_siniri_korunur(self):
        kayitlar = [self.k(v) for v in "abc"]
        gem = self.gem(50, 50, 50)
        Y.lite_kontrol_yeniden(gem, kayitlar, {}, 2)
        self.assertEqual((gem.istek, [k["celiski"] for k in kayitlar]), (2, ["dogrulandi", "dogrulandi", "bekliyor"]))

    def test_deger_degisince_dogrulama_kalkar(self):
        k = self.k(celiski="dogrulandi", durum="otomatik")
        Y.okuma_yaz(k, {"fps": 90.0, "low1": None, "okuma": 5, "yayilim": 0.0, "durum": "otomatik"})
        self.assertNotIn("celiski", k)


class LiteGurultusu(unittest.TestCase):
    def test_kirpilmis_ortanca(self):
        ok = [{"fps": f} for f in (100, 101, 99, 100, 102, 98, 20)]
        self.assertEqual(Y.degerlendir(ok)["durum"], "kontrol", "kırpmasız: tek uç değer yayılımı bozar")
        d = Y.degerlendir(ok, kirp=True)
        self.assertEqual((d["fps"], d["okuma"], d["durum"]), (100.0, 7, "otomatik"))
        self.assertLessEqual(d["yayilim"], 0.05)
        # 4 okumada kırpılmaz
        self.assertEqual(Y.degerlendir([{"fps": f} for f in (100, 100, 100, 20)], kirp=True)["yayilim"], 0.8)

    def test_yeniden_uygula(self):
        k = {"fps": 100.0, "durum": "kontrol", "model": Y.OKUYUCU_MODEL, "kesit": [1, 2], "not": "ayar sırası tutarsız"}
        self.assertEqual(Y.yeniden_uygula(k, {"fps": 90.0, "durum": "otomatik"}, "gemini-4-hydrogen"), "tuttu")
        self.assertEqual((k["durum"], k["model"], k["yeniden_model"]), ("otomatik", Y.OKUYUCU_MODEL, "gemini-4-hydrogen"))
        k2 = {"fps": 100.0, "durum": "kontrol", "model": Y.OKUYUCU_MODEL}
        self.assertEqual(Y.yeniden_uygula(k2, {"fps": 80.0, "durum": "otomatik"}, "m"), "tutmadi")    # %25
        k3 = {"fps": 100.0, "durum": "kontrol", "model": Y.OKUYUCU_MODEL}
        self.assertEqual(Y.yeniden_uygula(k3, {"fps": 100.0, "durum": "kontrol"}, "m"), "tutmadi")  # kendisi tutarsız
        self.assertEqual(k3["durum"], "kontrol")
        self.assertEqual(Y.yeniden_okunacaklar([k3, {**k3, "yeniden_deneme": 2}, {**k3, "ornek": "tutmadi"}]), [k3])

    def test_kontrol_modeli_kalani(self):
        gem = Y.Gemini("x", zincir=[Y.OKUYUCU_MODEL], kontrolcular=Y.KONTROL_MODELLERI,
                       model_hakki={"gemini-3.8-flash": 20, "gemini-4-hydrogen": 20})
        self.assertEqual(Y.kontrol_modeli_kalani(gem, {}), 40 - Y.ORNEK_GUNLUK - 10 - Y.KANAL_DOGRULAMA_GUNLUK)
        self.assertEqual(Y.kontrol_modeli_kalani(gem, {"ornek_istek": 20, "kanal_istek": {"UCAB89lnjc4d84tWcJ3T01gw": 10},
                                                       "kanal_dogrulama": 4}), 40)


class KismiKilit(unittest.TestCase):
    def k(self, ayar, fps, video="v"):
        return {"video": video, "cozunurluk": 1080, "olcekleme": "kapali", "fg": False, "ayar": ayar, "fps": fps}

    def test_detroit_uc_ayar_59_ultra_45(self):
        ks = [self.k("dusuk", 59.0), self.k("orta", 59.0), self.k("yuksek", 59.0), self.k("ultra", 45.0)]
        self.assertEqual(Y.kismi_kilit_isaretle(ks), 3)
        self.assertEqual([k.get("sinirli", False) for k in ks], [True, True, True, False])
        self.assertIn("FPS kilidi ~60", ks[0]["not"])
        self.assertEqual(Y.kismi_kilit_isaretle(ks), 0, "ikinci kez işaretlemez")

    def test_kilitler_ve_sinirlar(self):
        for kilit in (30, 120, 144):
            ks = [self.k("dusuk", kilit + 1), self.k("orta", kilit - 1), self.k("yuksek", kilit - 20)]
            self.assertEqual(Y.kismi_kilit_isaretle(ks), 2, kilit)
        self.assertEqual(Y.kismi_kilit_isaretle([self.k("dusuk", 62.0), self.k("orta", 58.0)]), 0, "1 FPS dışı")
        self.assertEqual(Y.kismi_kilit_isaretle([self.k("dusuk", 60.0)]), 0, "tek ayar yetmez")
        self.assertEqual(Y.kismi_kilit_isaretle([self.k("dusuk", 60.0, "a"), self.k("orta", 60.0, "b")]), 0,
                         "farklı videolar ayrı")
        self.assertEqual(Y.kismi_kilit_isaretle([self.k("dusuk", 75.0), self.k("orta", 75.0)]), 0, "yaygın kilit değil")

    def test_kilitli_okuma_kalibrasyona_girmez(self):
        import topluluk_kalibrasyon as TK
        d = tempfile.mkdtemp()
        olcum, ayar = os.path.join(d, "o.json"), os.path.join(d, "a.json")
        ks = [{"video": "v", "kanal": "UCYcVUqtQ0Bjl_h9qyWu969Q", "bas": i, "oyun_id": 1, "gpu": "RTX 4060",
               "cpu": "AMD Ryzen 5 7600", "cozunurluk": 1080, "olcekleme": "kapali", "fg": False, "rt": False,
               "ayar": a, "fps": f, "durum": "otomatik"} for i, (a, f) in enumerate((("dusuk", 59.0), ("orta", 60.0),
                                                                                       ("ultra", 45.0)))]
        Y.kismi_kilit_isaretle(ks)
        Y._yaz(olcum, ks)
        Y._yaz(ayar, {"kalibrasyona_kat": True})
        self.assertEqual([g["ayar"] for g in TK.youtube_gruplari(olcum, ayar)], ["ultra"])


class GunlukKapsam(unittest.TestCase):
    def test_kapsam_satirlari(self):
        import gunluk as G
        d = tempfile.mkdtemp()
        oyunlar, butce = os.path.join(d, "oyunlar.json"), os.path.join(d, "butce.json")
        Y._yaz(oyunlar, [{"id": i, "sira": i, "guven": {"olcum": 2} if i % 3 == 0 else {}} for i in range(300)])
        Y._yaz(butce, {"tarih": "2026-12-15", "bekleyen": 1234})
        olcum = os.path.join(d, "olcumler.json")
        Y._yaz(olcum, [{"kanal": "UCYcVUqtQ0Bjl_h9qyWu969Q", "ornek": "tuttu" if i else "tutmadi",
                        "ornek_tarih": "2026-12-15"} for i in range(4)])
        self.assertEqual(G.kapsam_satirlari(oyunlar, butce, olcum_yolu=olcum, bugun="2026-12-15"),
                         ["- Popüler ilk 200 oyunun 67'inde kalibrasyona giren ölçüm var",
                          "- Bekleyen okunacak video: 1234 (YouTube FPS, 2026-12-15)",
                          "- 503 nedeniyle atlanan video: 0",
                          "- Lite örneklem kontrolü: son 7 gün 4 kontrol, 1 fark >%15 (kanal bazında: zWORMz Gaming 1/4)"])
        Y._yaz(butce, {"tarih": "2026-12-15", "kontrol_yeniden_saniye": 600,
                       "kontrol_yeniden": {"okunan": 4, "kabul": 2, "okunamadi": 0, "fark": [10.0, 20.0]}})
        s = G.kapsam_satirlari(oyunlar, butce, olcum_yolu=olcum, bugun="2026-12-15")
        self.assertIn("- Eski 'kontrol' kayıtları (2026-12-15): yeniden okunan 4, kabul edilen 2, okunamayan 0 · kabul "
                      "edilenlerde eski/yeni farkın ortancası %15,0 · 10 dk video", s)


class IsAkislari(unittest.TestCase):
    """YouTube FPS -> Günlük güncelleme tetiği: saat, döngü koruması ve adım çıktıları (metin olarak)."""

    @classmethod
    def setUpClass(cls):
        kok = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".github", "workflows")
        cls.yt = open(os.path.join(kok, "youtube_fps.yml"), encoding="utf-8").read()
        cls.gunluk = open(os.path.join(kok, "gunluk.yml"), encoding="utf-8").read()

    def test_tek_calistirma_sure_siniri_ve_esit_zamanlama(self):
        y = open(os.path.join(Y.KOK, ".github", "workflows", "youtube_fps.yml"), encoding="utf-8").read()
        self.assertIn('python arac/youtube_fps.py "$adet" --sure=200', y)
        self.assertIn("timeout-minutes: 240", y)
        self.assertGreaterEqual(y.count("- cron:"), 6)
        self.assertIn("group: youtube-fps", y)
        self.assertIn("cancel-in-progress: false", y)

    def test_saat_ve_tetikler(self):
        """Tek çalıştırma sınırlara kadar okur; GitHub'ın atladığı saatler için 7 tetik (UTC 08:17 ... 23:17)."""
        cronlar = re.findall(r'cron: "(\d+) (\d+) \* \* \*"', self.yt)
        self.assertEqual(sorted((int(s), int(d)) for d, s in cronlar),
                         [(8, 17), (9, 47), (11, 17), (13, 17), (15, 17), (19, 17), (23, 17)])
        self.assertIn('workflows: ["Günlük güncelleme"]', self.yt, "Günlük güncellemeden sonraki tetik kalmalı")

    def test_dongu_korumasi(self):
        self.assertIn("kaynak=youtube", self.yt)
        self.assertIn("!contains(github.event.workflow_run.display_title, '[youtube]')", self.yt)
        self.assertIn("inputs.kaynak == 'youtube' && 'Günlük güncelleme [youtube]'", self.gunluk)
        self.assertIn("kaynak:", self.gunluk)

    def test_yeni_olcum_cikti_ve_izin(self):
        self.assertIn("id: oku", self.yt)
        self.assertIn("steps.oku.outputs.yeni_olcum != '0'", self.yt)
        self.assertIn("gonderildi=true", self.yt)
        self.assertIn("actions: write", self.yt)

    def test_yeni_oyun_istegi_oyun_istekleri_isini_baslatir(self):
        self.assertIn("steps.oku.outputs.yeni_istek != '0'", self.yt)
        self.assertIn("gh workflow run oyun_istegi.yml", self.yt)
        self.assertIn("git add data/youtube", self.yt, "otomatik istek dosyası data/youtube altında kaydedilir")

    def test_ekli_kanallar_gecerli_uc_kimligi(self):
        self.assertGreaterEqual(len(Y.KANALLAR), 3)
        for cid, ad in Y.KANALLAR.items():
            self.assertRegex(cid, r"^UC[A-Za-z0-9_-]{22}$", ad)
        for cid in Y.KANAL_TUR:
            self.assertIn(cid, Y.KANALLAR)


class Olcekleme(unittest.TestCase):
    def test_bolum_adindan_teknoloji(self):
        def t(*satirlar):
            return Y.olcekleme_teknikleri("\n".join(f"{i}:00 {s}" for i, s in enumerate(satirlar)))
        self.assertEqual(t("1080p Medium DLAA", "1080p Low DLAA"), {"dlss"})
        self.assertEqual(t("1080p Ultra FSR 3.1 Native AA"), {"fsr"})
        self.assertEqual(t("1440p High XeSS 2 Quality", "1080p Ultra DLSS 4 Performance + FG"), {"xess", "dlss"})
        self.assertEqual(t("1080p Ultra DLSS 5"), {"dlss"})
        self.assertEqual(t("1080p Ultra DLAA (DLSS4.5)"), {"dlss"})
        self.assertEqual(t("1080p High TSR", "1080p Low 75% RS"), set(), "TSR ve çözünürlük ölçeği uygulamada yok")
        self.assertEqual(t("Intro - DLSS vs FSR explained", "1080p Ultra"), set(),
                         "benchmark bölümü olmayan satırlar sayılmaz")
        self.assertEqual(Y.olcekleme_teknikleri("Bu videoda DLSS ve FSR yok\nRTX 4060"), set())
        self.assertEqual(Y.olcekleme_teknikleri(None), set())

    def test_kaydet_ilk_videoyu_tutar(self):
        depo = {"5": {"fsr": "eski"}}
        self.assertTrue(Y.olcekleme_kaydet(depo, 5, "yeni", {"fsr", "dlss"}))
        self.assertEqual(depo, {"5": {"fsr": "eski", "dlss": "yeni"}})
        self.assertFalse(Y.olcekleme_kaydet(depo, 5, "baska", {"dlss"}))
        self.assertFalse(Y.olcekleme_kaydet(depo, None, "x", {"dlss"}))
        self.assertFalse(Y.olcekleme_kaydet(depo, 7, "x", set()))
        self.assertNotIn("7", depo)


class KotaGunu(unittest.TestCase):
    def test_pasifik_gece_yarisi(self):
        utc = Y.datetime.timezone.utc
        self.assertEqual(Y.kota_gunu(Y.datetime.datetime(2026, 12, 6, 7, 59, tzinfo=utc)), "2026-12-05")
        self.assertEqual(Y.kota_gunu(Y.datetime.datetime(2026, 12, 6, 8, 17, tzinfo=utc)), "2026-12-06",
                         "YouTube FPS 08:17 UTC'de çalışır: sınır yeni sıfırlanmış olmalı")
        self.assertEqual(Y.kota_gunu(Y.datetime.datetime(2026, 12, 7, 1, 30, tzinfo=utc)), "2026-12-06",
                         "gece 01:17 UTC Günlük güncellemesinden sonraki tetik önceki günün sınırına düşer")


class ModelliGemini(Y.Gemini):
    """Zincir mekanizmasının (ana -> yedek -> hafif) testleri için: calistir'in verdiği okuyucu zinciri ve kontrol
    modelleri yok sayılır (üretimdeki tek modelli okuyucu ayrıca test edilir: OkuyucuVeOrneklem)."""
    def __init__(self, anahtar, model=None, istek_hakki=Y.GUNLUK_ISTEK, gunluk_sayac=None, dolu_kaydi=None,
                 kaydet=None, **_):
        super().__init__(anahtar, model, istek_hakki, gunluk_sayac=gunluk_sayac, dolu_kaydi=dolu_kaydi, kaydet=kaydet)

    def _modeller(self):
        return ["ana", "yedek"], ["hafif"]


class ModelSecimi(unittest.TestCase):
    def test_hafif_model_google_listesinden(self):
        """08.12.2026 hesaptaki liste (ListModels): önizleme, tts, image, omni modelleri alınmaz."""
        adlar = ["gemini-2.5-flash-preview-tts", "gemini-flash-latest", "gemini-flash-lite-latest", "gemini-2.5-flash",
                 "gemini-2.5-flash-lite", "gemini-2.5-flash-image", "gemini-3-flash-preview",
                 "gemini-3.1-flash-lite-preview", "gemini-3.1-flash-lite", "gemini-3.1-flash-lite-image",
                 "gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-omni-1.2-flash", "gemini-3.6-flash",
                 "gemini-3.7-flash", "gemini-3.8-flash", "gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"]
        modeller = [{"name": "models/" + a, "supportedGenerationMethods": ["generateContent"]} for a in adlar]
        modeller.append({"name": "models/gemini-9-flash-lite", "supportedGenerationMethods": ["embedContent"]})
        flash, hafif = Y.Gemini.model_sec(modeller)
        self.assertEqual(flash[:2], ["gemini-3.8-flash", "gemini-3.7-flash"])
        self.assertEqual(hafif[0], "gemini-3.5-flash-lite")
        self.assertNotIn("gemini-3.8-flash-lite-tts", hafif)
        self.assertNotIn("gemini-3.1-flash-lite-preview", hafif)
        self.assertFalse(any("lite" in m for m in flash))

    def test_zincir_ve_yedek_ad(self):
        class Listesiz(Y.Gemini):
            def _modeller(self):
                return [], []
        g = Listesiz("x")
        self.assertEqual(g.zincir, ["gemini-flash-latest", "gemini-flash-lite-latest"], "aynı model iki kez denenmez")


class OncelikliKartlar(unittest.TestCase):
    def test_liste_yeni_parcalardan_dahili_grafik_haric(self):
        yeni = [{"ad": "GT 210", "eklenme": "2026-12-25"}, {"ad": "HD 630", "dahili": True, "eklenme": "2026-12-26"},
                {"ad": "GT 420", "eklenme": "2026-12-26"}, {"ad": "GT 430"}]
        d = Y.kart_listesi({"kartlar": {"GT 210": {"eklenme": "2026-12-25", "deneme": 2}},
                            "biten": {"GT 420": {"neden": "3 video", "tarih": "2026-12-27"}}}, yeni, "2026-12-28")
        self.assertEqual(d["kartlar"], {"GT 210": {"eklenme": "2026-12-25", "deneme": 2},
                                        "GT 430": {"eklenme": "2026-12-28", "deneme": 0}})
        for bozuk in ({}, None, [], {"kartlar": None}):
            self.assertEqual(Y.kart_listesi(bozuk, None, "2026-12-28")["kartlar"], {})

    def test_gercek_dosya(self):
        d = Y._oku(os.path.join(GERCEK_KOK, "data", "youtube", "oncelikli_kartlar.json"), None)
        self.assertTrue(d["aciklama"])
        adlar = {g["ad"] for g in Y._oku(os.path.join(GERCEK_KOK, "yayin", "parcalar.json"), {})["gpu"]}
        self.assertLessEqual(set(d["kartlar"]) | set(d.get("biten", {})), adlar)
        self.assertIn("GT 210", set(d["kartlar"]) | set(d.get("biten", {})))

    def test_onaysiz_olcum_yeniden_okumaya_girmez(self):
        k = {"video": "v", "kanal": "UCx", "oyun_id": 1, "gpu": "GT 210", "model": Y.OKUYUCU_MODEL, "durum": "kontrol", "fps": 9.0}
        self.assertEqual(Y.yeniden_okunacaklar([k]), [k])
        Y.onaysiz_isaretle([k])
        self.assertEqual(Y.yeniden_okunacaklar([k]), [])

    def test_laptop_karti_basliktan(self):
        """Yalnız laptopta olan kartın (M / MX) videosunda "laptop" yazmayabilir; masaüstü adaşı olan kartta yazmalı."""
        esl = Y.Eslestirici(ORNEK_OYUNLAR, {"gpu": [{"ad": "MX450 Laptop", "vram": 2, "laptop": True}, {"ad": "R5 M330 Laptop", "vram": 2, "laptop": True},
                                                    {"ad": "GTX 1650", "vram": 4}, {"ad": "GTX 1650 Laptop", "vram": 4, "laptop": True}], "cpu": []})
        for kart, baslik, uyar in (("MX450 Laptop", "MX450 | Cyberpunk 2077", True), ("R5 M330 Laptop", "Radeon R5 M330 - Dota 2", True),
                                   ("GTX 1650 Laptop", "GTX 1650 | Cyberpunk 2077", False),
                                   ("GTX 1650 Laptop", "GTX 1650 Laptop | Cyberpunk 2077", True),
                                   ("MX450 Laptop", "MX350 | Cyberpunk 2077", False)):
            p = Y.kart_video_plani(video("v", baslik=baslik), "UCx", kart, esl, set())
            self.assertEqual((p["gpu"] == kart and p["durum"] == "oku", p["baslik"]), (uyar, baslik), (kart, baslik))

    def test_puan_onerisi(self):
        """En az 8 kabul edilen, ekran kartının sınırladığı ölçüm tahminden %20'den fazla sapıyorsa öneri; puan değişmez."""
        oyunlar = [{"id": i, "ad": f"O{i}", "min": {"gpu": 5, "cpu": 5, "ram": 4, "vram": 0}, "k": 1.0} for i in range(1, 5)]
        kart = {"ad": "GT 210", "puan": 0.5, "vram": 1}
        parcalar = {"gpu": [kart], "cpu": [{"ad": "C", "puan": 100}]}

        def olcum(i, carpan, **ek):
            t = Y.kart_tahmini(oyunlar[i % 4], kart, parcalar["cpu"][0], 16, "orta")
            return {"video": f"v{i}", "bas": i, "kanal": KANAL, "oyun_id": i % 4 + 1, "gpu": "GT 210", "cpu": "C", "ram": 16,
                    "cozunurluk": 1080, "ayar": "orta", "olcekleme": "kapali", "fps": t * carpan, "durum": "otomatik", **ek}

        def oner(olcumler):
            return Y.puan_onerileri(olcumler, {KANAL}, ["GT 210"], oyunlar, parcalar)

        self.assertEqual(oner([olcum(i, 1.5) for i in range(7)]), [], "7 ölçüm yetmez")
        self.assertEqual(oner([olcum(i, 1.15) for i in range(9)]), [], "%15 sapma önerilmez")
        for ek in ({"durum": "kontrol"}, {"kanal": "UCx"}, {"cozunurluk": 1440}, {"olcekleme": "kalite"}, {"sinirli": True}):
            self.assertEqual(oner([olcum(i, 1.5) for i in range(7)] + [olcum(i, 1.5, **ek) for i in range(7, 12)]), [], ek)
        o, = oner([olcum(i, 1.5) for i in range(8)])
        self.assertEqual((o["ad"], o["puan"], o["olcum"], o["video"], o["sapma"]), ("GT 210", 0.5, 8, 8, 50))
        self.assertAlmostEqual(o["oneri"], 0.5 * 1.5 ** (1 / 0.9), delta=0.01)
        self.assertEqual(kart["puan"], 0.5)
        o, = oner([olcum(i, 0.5) for i in range(8)])
        self.assertEqual(o["sapma"], -50)
        self.assertIn("GT 210", " ".join(Y.kart_satirlari({"kartlar": {}, "biten": {}}, {}, {}, [], [o])))
        self.assertIn("uan önerisi", " ".join(Y.kart_satirlari({"kartlar": {}, "biten": {}}, {}, {}, [], [o])))


class PopulerSecim(unittest.TestCase):
    def havuz(self, *ids):
        return [{"id": i, "ad": str(i), "sira": n} for n, i in enumerate(ids)]

    def test_havuz_siraya_gore_ilk_100(self):
        oyunlar = [{"id": i, "sira": 200 - i} for i in range(150)] + [{"id": -1, "sira": 0}, {"id": 999}]
        h = Y.populer_havuz(oyunlar)
        self.assertEqual(len(h), 100)
        self.assertEqual(h[0]["id"], -1, "Steam dışı (VALORANT) dahil")
        self.assertNotIn(999, [o["id"] for o in h], "sirası olmayan alınmaz")

    def test_agirlik(self):
        """Farklı video sayısına göre: 0, 1, 2-5, 6+."""
        self.assertEqual([Y.populer_agirlik(n) for n in (0, 1, 2, 5, 6, 30)], [8, 4, 2, 2, 1, 1])

    def test_agirlikli_secim_olcumsuz_once(self):
        """Videosu olmayan (ağırlık 8) ile 11+ videolu (ağırlık 1): ilki ~%89 olasılıkla önde."""
        havuz = self.havuz(1, 2)
        onde = sum(Y.populer_sirasi(havuz, {2: 11}, {}, "2026-12-10", random.Random(i))[0]["id"] == 1
                   for i in range(2000))
        self.assertGreater(onde / 2000, 0.84)
        self.assertLess(onde / 2000, 0.94)
        # tek videolu (ağırlık 4) da 11+ videoludan önde gelme eğiliminde
        onde = sum(Y.populer_sirasi(self.havuz(3, 2), {3: 1, 2: 11}, {}, "2026-12-10", random.Random(i))[0]["id"] == 3
                   for i in range(2000))
        self.assertGreater(onde / 2000, 0.75)

    def test_ayni_gun_ayni_sira(self):
        havuz = self.havuz(*range(30))
        a = [o["id"] for o in Y.populer_sirasi(havuz, {}, {}, "2026-12-10")]
        self.assertEqual(a, [o["id"] for o in Y.populer_sirasi(havuz, {}, {}, "2026-12-10")])
        self.assertNotEqual(a, [o["id"] for o in Y.populer_sirasi(havuz, {}, {}, "2026-12-11")])

    def test_7_gun_tekrar_yasagi(self):
        havuz = self.havuz(1, 2, 3, 4)
        depo = {"secilen": {"1": "2026-12-04", "2": "2026-12-03"},      # 6 gün önce: yasak; 7 gün önce: serbest
                "video_yok": {"3": "2026-12-09"}}      # eski dosyada kalmış alan: sıradan çıkarmaz, dosyadan atılır
        ids = {o["id"] for o in Y.populer_sirasi(havuz, {}, depo, "2026-12-10")}
        self.assertEqual(ids, {2, 3, 4})
        self.assertEqual(Y.populer_temizle(depo, "2026-12-10"), {"secilen": {"1": "2026-12-04"}})

    def test_arama_sorgusu_ve_onayli_kanallar(self):
        self.assertEqual(Y.arama_sorgusu("Minecraft: Java Edition 1.8.9 (PvP)"), "Minecraft: Java Edition 1.8.9")
        self.assertEqual(Y.arama_sorgusu("Apex Legends™"), "Apex Legends")
        with tempfile.TemporaryDirectory() as k:
            yol = os.path.join(k, "ayar.json")
            Y._yaz(yol, {"kanallar": {"UCTRVJFBQxb-aCNzBQ--g4pg": {"durum": "dogrulandi"},
                                      "UCYcVUqtQ0Bjl_h9qyWu969Q": {"durum": "dogrulandi"},
                                      "UCueyCLPsCxjk1ZwtAmu6Gvw": {"durum": "dogrulandi"}}})
            self.assertEqual(Y.populer_kanallari(yol), list(Y.KANALLAR))
            Y._yaz(yol, {"kanallar": {"UCTRVJFBQxb-aCNzBQ--g4pg": {"durum": "kontrol"},
                                      "UCueyCLPsCxjk1ZwtAmu6Gvw": {"durum": "kontrol"}}})
            self.assertEqual(Y.populer_kanallari(yol)[0], "UCYcVUqtQ0Bjl_h9qyWu969Q", "referans kanal her zaman önce")
            self.assertEqual(set(Y.populer_kanallari(yol)[1:]), {"UCTRVJFBQxb-aCNzBQ--g4pg", "UCueyCLPsCxjk1ZwtAmu6Gvw",
                                                                 "UCAB89lnjc4d84tWcJ3T01gw", "UClxgKTFDjv90AQ_MYWiB1PA"})
            Y._yaz(yol, {"kanallar": {"UCueyCLPsCxjk1ZwtAmu6Gvw": {"durum": "dogrulandi"}}})
            self.assertEqual(Y.populer_kanallari(yol)[:2], ["UCYcVUqtQ0Bjl_h9qyWu969Q", "UCueyCLPsCxjk1ZwtAmu6Gvw"],
                             "doğrulanan kanal kontrol kanalından önce")

    def test_plan_oyunlari(self):
        self.assertEqual(Y.plan_oyunlari({"oyun_id": 730}), {730})
        self.assertEqual(Y.plan_oyunlari({"oyun_id": None}), set())
        cpu = {"tur": "cpu", "uygun": [{"oyun_id": 730}, {"oyun_id": 570}, {"oyun_id": None}],
               "gruplar": [[{"oyun_id": 570}]]}
        self.assertEqual(Y.plan_oyunlari(cpu), {570}, "okunacak bölümler")
        self.assertEqual(Y.plan_oyunlari(cpu, tum=True), {730, 570})

    def test_kontrol_kanali_olcumu_kalibrasyona_girmez_ama_cakisma_sayilir(self):
        """Mevcut kural: kontrol kanalının ölçümü "otomatik" kalır (çakışma sayacına girer), kanal doğrulanana
        kadar youtube_gruplari'na (k) girmez; 3 uyuşan çakışmada kanal doğrulanır ve ölçümleri k'ya girer."""
        def olcum(kanal, oyun, fps):
            return {"kanal": kanal, "video": kanal + str(oyun), "bas": 30, "oyun_id": oyun, "gpu": "RTX 3060 12GB",
                    "cpu": "AMD Ryzen 7 9800X3D", "ram": 32, "cozunurluk": 1080, "ayar": "ultra",
                    "olcekleme": "kapali", "fg": False, "rt": False, "fps": fps, "durum": "otomatik"}
        zw, ti = "UCYcVUqtQ0Bjl_h9qyWu969Q", "UCTRVJFBQxb-aCNzBQ--g4pg"
        olcumler = [olcum(zw, 730, 300.0), olcum(ti, 730, 310.0)]
        with tempfile.TemporaryDirectory() as k:
            oy, ay = os.path.join(k, "o.json"), os.path.join(k, "a.json")
            Y._yaz(oy, olcumler)
            Y._yaz(ay, {"kalibrasyona_kat": True})
            Y.TK.kanal_durumlarini_kaydet(oy, ay, adlar={zw: "zWORMz Gaming", ti: "Tech Imperium"})
            ayar = Y._oku(ay, {})
            self.assertEqual((ayar["kanallar"][ti]["durum"], ayar["kanallar"][ti]["cakisma"]), ("kontrol", 1))
            self.assertEqual({g["video"] for g in Y.TK.youtube_gruplari(oy, ay)}, {zw + "730"})
            olcumler += [olcum(zw, 570, 100.0), olcum(ti, 570, 104.0), olcum(zw, 440, 200.0), olcum(ti, 440, 195.0)]
            Y._yaz(oy, olcumler)
            Y.TK.kanal_durumlarini_kaydet(oy, ay, adlar={zw: "zWORMz Gaming", ti: "Tech Imperium"})
            self.assertEqual(Y._oku(ay, {})["kanallar"][ti]["durum"], "dogrulandi")
            self.assertIn(ti + "730", {g["video"] for g in Y.TK.youtube_gruplari(oy, ay)})


class HafifDogrulama(unittest.TestCase):
    def kayit(self, **ek):
        k = {"video": "v", "bas": 30, "fps": 100.0, "low1": 70.0, "okuma": 5, "yayilim": 0.1, "durum": "kontrol",
             "dogrulama": "bekliyor", "kesit": [35, 150], "model": "hafif", "not": Y.HAFIF_NOT}
        k.update(ek)
        return k

    def test_yuzde_on_siniri(self):
        for ana, sonuc in ((110.0, "dogrulandi"), (91.0, "dogrulandi"), (89.0, "uyusmadi"), (112.0, "uyusmadi")):
            k = self.kayit()
            d = {"fps": ana, "low1": None, "okuma": 5, "yayilim": 0.05, "durum": "otomatik"}
            self.assertEqual(Y.dogrulama_uygula(k, d, "ana"), sonuc, ana)

    def test_birden_fazla_kart_notu_kontrolde_tutar(self):
        k = self.kayit(**{"not": Y.HAFIF_NOT + "; ekranda birden fazla kart"})
        Y.dogrulama_uygula(k, {"fps": 101.0, "low1": None, "okuma": 5, "yayilim": 0, "durum": "otomatik"}, "ana")
        self.assertEqual((k["durum"], k["not"]), ("kontrol", "ekranda birden fazla kart"))

    def test_ana_modelin_okumasi_tutarsizsa_kontrol(self):
        k = self.kayit()
        Y.dogrulama_uygula(k, {"fps": 102.0, "low1": None, "okuma": 5, "yayilim": 0.4, "durum": "kontrol"}, "ana")
        self.assertEqual((k["dogrulama"], k["durum"]), ("dogrulandi", "kontrol"))

    def test_cpu_paneli_ayri_karsilastirilir(self):
        class Gem:
            model, hafif, son_model, gunluk_dolu = "ana", "hafif", "ana", set()

            def cpu_oku(self, vid, bolumler, cpular, yalniz_ana=False):
                self.cagri = (vid, [Y.kesit(b) for b in bolumler], cpular, yalniz_ana)
                return {"bolumler": [{"bolum": 0, "paneller": [
                    {"cpu": "AMD Ryzen 7 9800X3D", "okumalar": [{"fps": 150}] * 5},
                    {"cpu": "Intel Core i5-12400F", "okumalar": [{"fps": 80}] * 5}]}]}
        olcumler = [self.kayit(tur="cpu", cpu="AMD Ryzen 7 9800X3D", fps=145.0),
                    self.kayit(tur="cpu", cpu="Intel Core i5-12400F", fps=100.0)]
        gem, sayac = Gem(), {"dogrulandi": 0, "uyusmadi": 0, "okunamadi": 0}
        self.assertEqual(Y.dogrula(gem, olcumler, sayac), {"v"})
        self.assertEqual(gem.cagri, ("v", [(35, 150)], ["AMD Ryzen 7 9800X3D", "Intel Core i5-12400F"], True))
        self.assertEqual([k["dogrulama"] for k in olcumler], ["dogrulandi", "uyusmadi"])
        self.assertEqual(olcumler[1]["fps"], 80.0)


class OyunIstegi(unittest.TestCase):
    """"Oyun listede yok" videolarından otomatik oyun isteği."""

    @classmethod
    def setUpClass(cls):
        kok = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cls.esl = Y.Eslestirici(json.load(open(os.path.join(kok, "yayin", "oyunlar.json"), encoding="utf-8")),
                                json.load(open(os.path.join(kok, "yayin", "parcalar.json"), encoding="utf-8")))

    def test_oyun_adi(self):
        beklenen = {
            "RTX 4060 - Hell Let Loose: Vietnam - Is it Optimized?": "hell let loose vietnam",
            "RTX 5080 - Gears Of War: E-Day (Beta) - Good, but needs work!": "gears of war e day",
            "GT 1030 - Silent Hill: Townfall - I got it to 30 FPS!! But at what cost?": "silent hill townfall",
            "RTX 4060 - Samson.... Is it Optimized?? (LOL)": "samson",
            "Godfall - RTX 3070 + i9 10900K - 1080p, 1440p & 4K - Epic Settings": "godfall",
            "COD: Black Ops Cold War BETA - RTX 3080 + i9 10900K - 1080p, 1440p & 4K": "cod black ops cold war",
            "Call of Duty: Warzone - Rebirth Island - RTX 3080 + i9 10900K - 1080p": "call of duty warzone",
            "RTX 5090 - Fatekeeper - HOW IS THIS POSSIBLE????": "fatekeeper",
            "GTX 1650 - STALKER 3: Update 2.0 - Test": "stalker 3",
            # istek açılmaz: konsol, PC'de olmayan, yorum cümlesi, kart yok, oyun bölümü yok
            "RTX 5090 vs PS5 Pro - Death Stranding 2": None,
            "RTX 4060 - GTA 6 - Will it run?": None,
            "AMD has Finally Done it! - FSR 4.1 on the RX 6900 XT Tested in 5 Games!": None,
            "RTX 2070 in late 2026 - Worth Buying 8 Years Later?": None,
            "RX 7900 GRE - FSR 4.1 is a Game Changer!! (1440p Test in 5 Games)": None,
            "Rayman Legends Retold PC Requirements - I'm Sorry, WHAT?": None,
            "Aniimo on the Minimum and Recommended GPUs! (GTX 970, RTX 3060)": None,
            "Warzone : i9 10900K 5.2GHz + 32GB 3200MHz CL16 + RTX 3080 | 1080p Low | 180-190 FPS | Season 1": None,
        }
        for baslik, metin in beklenen.items():
            self.assertEqual(Y.oyun_adi_basliktan(baslik, self.esl), metin, baslik)

    def test_istek_kaydet_30_gunden_eskiyi_atar(self):
        depo = {"eski oyun": "2026-10-01", "godfall": "2026-12-01"}
        self.assertFalse(Y.istek_kaydet(depo, "godfall", "2026-12-08"), "zaten istenmiş: yeni sayılmaz")
        self.assertTrue(Y.istek_kaydet(depo, "fatekeeper", "2026-12-08"))
        self.assertEqual(depo, {"godfall": "2026-12-08", "fatekeeper": "2026-12-08"})


class CevapCoz(unittest.TestCase):
    def test_bos_ya_da_beklenmedik_cevap(self):
        def metinli(t):
            return {"candidates": [{"content": {"parts": [{"text": t}]}}]}
        for r, parca in (({}, "boş cevap"), (None, "cevap gelmedi"), ({"candidates": None}, "boş cevap"),
                         ({"candidates": [None]}, "boş cevap"), ({"candidates": [{"content": None}]}, "boş cevap"),
                         ({"candidates": [{"finishReason": "SAFETY"}]}, "SAFETY"),
                         ({"promptFeedback": {"blockReason": "OTHER"}}, "OTHER"),
                         (metinli("okunamadı"), "boş cevap"), (metinli("{bozuk json}"), "JSON değil"),
                         (metinli('{"bolumler": "yok"}'), "liste değil")):
            with self.assertRaises(Y.GeminiHatasi, msg=r) as h:
                Y.cevap_coz(r)
            self.assertIn(parca, str(h.exception), r)

    def test_sozluk_olmayan_bolumler_atilir(self):
        c = Y.cevap_coz({"candidates": [{"content": {"parts": [{"text": '```json\n{"bolumler": [null, {"bolum": 0}, 3]}\n```'}]}}]})
        self.assertEqual(c["bolumler"], [{"bolum": 0}])
        self.assertEqual(Y.cevap_coz({"candidates": [{"content": {"parts": [{"text": "{}"}]}}]})["bolumler"], [])


class Low1(unittest.TestCase):
    def test_sinirlar(self):
        def low1(fps, low):
            return Y.degerlendir([{"fps": fps, "low1": low}] * 5)
        self.assertIsNone(low1(30, 4)["low1"])
        self.assertIn("şüpheli", low1(30, 4)["not"])
        self.assertIsNone(low1(25, 4)["low1"], "4/25 = 0.16: %20 sınırının altında")
        self.assertIsNone(low1(60, 61)["low1"], "low1 FPS'ten büyük olamaz")
        self.assertEqual(low1(60, 60)["low1"], 60.0)
        self.assertEqual(low1(100, 20)["low1"], 20.0, "tam sınır kabul")
        self.assertIsNone(low1(100, 19.9)["low1"])
        self.assertNotIn("not", low1(60, 45))
        self.assertIsNone(low1(60, None)["low1"])
        self.assertNotIn("not", low1(60, None))

    def test_not_ekle(self):
        k = {}
        Y.not_ekle(k, "a")
        Y.not_ekle(k, "b")
        Y.not_ekle(k, "a")
        self.assertEqual(k["not"], "a; b")


class YanlisOyun(unittest.TestCase):
    """Başka oyunun videosu seri adı, takma ad ya da kısa ad yüzünden listedeki oyuna yazılmaz."""

    @classmethod
    def setUpClass(cls):
        kok = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cls.esl = Y.Eslestirici(json.load(open(os.path.join(kok, "yayin", "oyunlar.json"), encoding="utf-8")),
                                {"gpu": [], "cpu": []})

    def bak(self, beklenen, yayin=None):
        for baslik, oyun in beklenen.items():
            with self.subTest(baslik):
                self.assertEqual(self.esl.oyun_basliktan(baslik, *([yayin] if yayin else [])), oyun)

    def test_addan_sonra_iki_nokta_ve_islemci(self):
        """"Battlefield V : i7 10700K + ..." alt başlık değildir (hatanın kaynağı buydu)."""
        self.bak({
            "Battlefield V : i7 10700K + RX VEGA 64 | 1080p & 1440p | Low & Ultra Settings": 1238810,
            "Battlefield V : R5 3600XT + RTX 2060 | 1080p & 1440p": 1238810,
            "Battlefield V : Ryzen 5 3600 + GTX 1660 Super | 1080p": 1238810,
            "Red Dead Redemption 2 :  i9 10900K + RTX 2080 | 1080p": 1174180})

    def test_yalniz_aramada_kullanilan_takma_adlar_videoda_aranmaz(self):
        """Uygulamadaki aramada "gta san andreas" Definitive Edition'ı bulur; video ise 2004'teki oyunun olabilir"""
        e = Y.Eslestirici([{"id": 1547000, "ad": "Grand Theft Auto: San Andreas – The Definitive Edition",
                            "takma": ["gta san andreas", "san andreas"]},
                           {"id": 1262560, "ad": "Need for Speed Most Wanted", "takma": ["nfs most wanted"]},
                           {"id": 730, "ad": "Counter-Strike 2", "takma": ["csgo", "cs go", "cs", "counter strike go"]}],
                          {"gpu": [], "cpu": []})
        for baslik, oyun in {"GTA San Andreas - GT 730": None, "NFS Most Wanted | GT 1030 - 1080p": None,
                             "GTX 1060 | Counter Strike GO [FX 6350 OC]": None, "CSGO - RTX 3060": 730,
                             "GTA San Andreas Definitive Edition - RTX 3060": None,
                             "Grand Theft Auto: San Andreas – The Definitive Edition - RTX 3060": 1547000}.items():
            self.assertEqual(e.oyun_basliktan(baslik, "2026-12-01"), oyun, baslik)

    def test_devam_numarasi_celisiyorsa_kisa_ada_dusmez(self):
        self.bak({
            "Battlefield 5 - RTX 2060 Super": 1238810, "Red Dead Redemption II - RTX 2080 Ti": 1174180,
            "Battlefield 5: Firestorm - RTX 2060": None, "Red Dead Redemption 3 - RTX 6090": None,
            "FIFA 17 - GTX 1060": None, "GTX 760 | FIFA 16 [FX 6350]": None, "FIFA 2019 - GTX 1060": None,
            "GTA 4 - GTX 1060": None, "F1 2020 - RTX 2060": None, "F1 24 - RTX 4060": None,
            "Battlefield 2042: Season 4 - RTX 3060": None, "Overwatch 1 - GTX 1060": None})

    def test_dogru_eslesenler_ayni_kalir(self):
        self.bak({
            "Battlefield V - RTX 2060": 1238810, "Battlefield 6 - RTX 4060": 2807960,
            "RDR2 - RTX 3060": 1174180, "Counter-Strike 2 - RTX 3060": 730, "Overwatch 2 - RTX 3060": 2357570,
            "Red Dead Redemption - RTX 4060": 2668510, "FC 26 - RTX 4060": 3405690, "F1 25 - RTX 4060": 3059520,
            "RTX 4060 - EA SPORTS FC 27 - 1080p": 4080220, "GTX 480 | GTA 5 - 1080p High Settings!": 3240220,
            "GTX 1650 - Resident Evil 9 Requiem - Playable?": 3764200, "Cyberpunk 2077 - RTX 3060": 1091500,
            "COD: Warzone - RTX 2060 Super + R5 3600XT - 1080p": 1938090, "RTX 3060 - Minecraft 1.21 - 1080p": -4,
            "Rainbow Six Siege : i7 10700K + RX 5700 XT | 1080p": 359550, "GTX 780 | PUBG - S12 - 1080p": 578080,
            "RTX 4060 - Fortnite 60 FPS - 1080p": -3})

    def test_gta5_legacy_ve_enhanced(self):
        """İki GTA V'in takma adları ortak: adın hemen ardından "Legacy" gelirse 271590, gelmezse 3240220"""
        legacy = ("GTA 5 Legacy - RTX 3060", "GTA V: Legacy | GTX 1060 1080p", "GTX 1060 | GTA V (Legacy)",
                  "Grand Theft Auto V Legacy - GTX 1060", "Grand Theft Auto 5 Legacy - GTX 1060",
                  "GTA V Legacy vs Enhanced - RTX 3060")
        yalin = ("GTX 480 | GTA 5 - 1080p High Settings!", "GTA V - RTX 3060", "RTX 3060 - Grand Theft Auto V",
                 "Grand Theft Auto 5 - RTX 3060", "GTA 5 Online RTX 3060")
        enhanced = ("GTA 5 Enhanced - RTX 3060", "GTA V Enhanced Edition | RTX 4060", "GTA 5 Enhanced vs Legacy - RTX 3060",
                    "Grand Theft Auto V Enhanced - GTX 1060")
        beklenen = {**dict.fromkeys(legacy, 271590), **dict.fromkeys(yalin + enhanced, 3240220),
                    "Hogwarts Legacy - RTX 3060": 990080, "GTA 5 vs Hogwarts Legacy - RTX 3060": 990080,
                    "Rogue Legacy 2 - GTX 1060": 1253920, "GTA 4 - GTX 1060": None, "GTA 6 - RTX 5090": None}
        self.bak(beklenen)
        # Listedeki sıradan bağımsız; oyun adıyla arama da aynı kurala uyar
        gta = [{"id": 271590, "ad": "Grand Theft Auto V Legacy", "takma": ["gta 5", "gta v", "gta"]},
               {"id": 3240220, "ad": "Grand Theft Auto V Enhanced", "takma": ["gta 5", "gta v", "gta"]}]
        for liste in (gta, gta[::-1]):
            e = Y.Eslestirici(liste, {"gpu": [], "cpu": []})
            for baslik in legacy + yalin + enhanced:
                self.assertEqual(e.oyun_basliktan(baslik), beklenen[baslik], baslik)
            self.assertEqual([e.oyun_bul(a) for a in ("GTA 5", "GTA", "Grand Theft Auto V", "GTA V Legacy")],
                             [3240220, 3240220, 3240220, 271590])

    def test_ayni_numara_iki_bicimde_yazilmis(self):
        self.bak({"GT 1030 | Battlefield V / 5 - 1080p, 900p, 720p": 1238810,
                  "RX 580 | Red Dead Redemption 2 / II - 1080p All Settings": 1174180})

    def test_listedeki_sayfa_remake_ise(self):
        """Resident Evil 4 (2050650) 2023 remake'idir; eskisi listede "Resident Evil 4 (2005)"."""
        self.bak({"Resident Evil 4 Remake NO DRM Performance Test | RTX 3050 4GB Laptop | 1080P": 2050650,
                  "Resident Evil 4 Remake : GTX 1650 + i3 10100F": 2050650, "Resident Evil 4 - RTX 3060": 2050650,
                  "Resident Evil Requiem : Ryzen 7 9800X3D vs Core i9 14900K | 1080p": 3764200})

    def test_genel_kural_liste_disindaki_numara(self):
        """Liste değişse de kural geçerli: numara takma adın, kısa adın ya da tam adın numarasıyla çelişemez."""
        esl = Y.Eslestirici([{"id": 1, "ad": "Halo"}, {"id": 6, "ad": "Halo 6", "takma": ["master chief"]},
                             {"id": 3, "ad": "Doom Eternal III", "takma": ["doom"]}], {"gpu": [], "cpu": []})
        for baslik, oyun in {"Halo 5 - RTX 3060": None, "Halo V - RTX 3060": None, "Halo VI - RTX 3060": 6,
                             "Halo 6 : i7 10700K": 6, "Halo - RTX 3060": 1, "Halo 6: Firefight - RTX 3060": None,
                             "Master Chief 5 - RTX 3060": None, "Master Chief V - RTX 3060": None,
                             "Doom 17 - RTX 3060": None, "Doom 60 FPS - RTX 3060": 3, "Doom - RTX 3060": 3}.items():
            with self.subTest(baslik):
                self.assertEqual(esl.oyun_basliktan(baslik), oyun)

    def test_seri_adi_baska_oyunun_adiyla_devam_ediyorsa(self):
        self.bak({
            "Call of Duty Black Ops 4 : RADEON VII + Ryzen 9 3900X | 1080P": None,
            # 2022'deki Modern Warfare II, 25.12.2026'daki günlük güncellemeyle listeye girdi
            "RTX 3060 Ti | Call Of Duty Modern Warfare 2 BETA - MAX & Competitive Settings": 3595230,
            # numarası tutan oyunda ":" sonrası serbest sözdür; "Warzone 3" aynı oyunun halk arasındaki adıdır
            "GTX 750 Ti 2GB - Battlefield 6 : The Brokenfield Experience": 2807960,
            "RTX 4060 - Borderlands 4 : The Most Popular GPU is Struggling": 1285190,
            "RTX 4070 - Call of Duty Warzone 3 - EXTREME Settings": 1938090,
            'RTX 2060 6GB - Call Of Duty: Warzone "3" / Season 3': 1938090,
            "RTX 3060 - Call of Duty: Warzone 2.0": 1938090, "RTX 3060 - Call of Duty: Warzone 4": None,
            "Battlefield Hardline - GTX 1060": None, "GTA San Andreas - GTX 1060": None,
            "Call of Duty: Warzone - RTX 3060": 1938090, "Call of Duty - RTX 3060": 1938090})

    def test_eski_surum_yayin_tarihine_gore(self):
        eski_ow, eski_cs = "2022-10-03T23:00:00Z", "2023-09-26T10:00:00Z"
        self.bak({"Overwatch : GTX 1660 SUPER + R7 2700X | 1080P": None, "Overwatch 2 - RTX 3060": 2357570}, eski_ow)
        self.bak({"Overwatch - RTX 3060": 2357570}, "2022-10-04T00:00:00Z")
        # CS:GO'nun kendisi listede (4465480)
        self.bak({"CS:GO : RX 5500 XT | 1080P & 1440P": 4465480, "Intel HD 4000 | CSGO - 1080p, 900p": 4465480,
                  "Counter-Strike 2 - RTX 3060": 730, "CS2 - RTX 3060": self.esl.oyun_basliktan("CS2 - RTX 3060")}, eski_cs)
        self.bak({"CS:GO - RTX 3060": 730}, "2023-09-27T00:00:00Z")
        esl = Y.Eslestirici([{"id": 730, "ad": "Counter-Strike 2", "takma": ["csgo", "cs go"]}], {"gpu": [], "cpu": []})
        self.assertIsNone(esl.oyun_basliktan("CS:GO - RTX 3060", eski_cs), "CS:GO listede yoksa eşleşme yok")

    def test_gta5_enhanced_cikmadan_onceki_video_legacy(self):
        """Enhanced 2025-03-04'te çıktı: başlığında "Enhanced" yazmayan daha eski video Legacy'dir (271590)"""
        yalin = ("GTX 480 | GTA 5 - 1080p High Settings!", "GTA V - RTX 3060", "Grand Theft Auto V : GTX 1660",
                 "Grand Theft Auto 5 - RTX 3060", "GTA 5 Online RTX 3060")
        enhanced = ("GTA 5 Enhanced - RTX 3060", "GTA V (Enhanced) | RTX 4060", "RTX 3060 | GTA 5 PC Enhanced",
                    "Grand Theft Auto V Enhanced - GTX 1060")
        legacy = ("GTA 5 Legacy - RTX 3060", "GTA V Legacy vs Enhanced - RTX 3060")
        self.bak({**dict.fromkeys(yalin + legacy, 271590), **dict.fromkeys(enhanced, 3240220),
                  "Hogwarts Legacy - RTX 3060": 990080, "GTA 4 - GTX 1060": None}, "2025-03-03T23:59:59Z")
        for yayin in ("2025-03-04T00:00:00Z", None):
            self.bak({**dict.fromkeys(yalin + enhanced, 3240220), **dict.fromkeys(legacy, 271590)}, yayin)
        for baslik, baska in (("GTA 5 - RTX 3060", True), ("GTA 5 Enhanced - RTX 3060", False)):
            self.assertEqual(self.esl.baska_oyun(baslik, 3240220, "2024-01-01T00:00:00Z"), baska, baslik)

    def test_yenilenen_oyunun_cikmadan_onceki_videosu_okunmaz(self):
        """The Witcher 3 Remastered (29.09.2026) eski oyunun sayfasında çıktı: daha eski video hangi adla olursa olsun
        eski oyundur, bu oyuna okunmaz"""
        basliklar = ("RTX 3060 - The Witcher 3: Wild Hunt - 1080p", "RTX 4060 - The Witcher 3 Wild Hunt Next Gen!",
                     "GT 1030 - The Witcher 3 Remastered - The Bare Minimum!",
                     "GTX 780 - The Witcher 3: Classic Edition - Old GPU? No Problem!")
        self.bak(dict.fromkeys(basliklar), "2026-09-28T23:59:59Z")
        for yayin in ("2026-09-29T00:00:00Z", None):
            self.bak({**dict.fromkeys(basliklar, 292030), basliklar[-1]: None}, yayin)     # Classic Edition: hep eski sürüm

    def test_video_plani_yayin_tarihini_kullanir(self):
        for yayin, oyun in (("2020-10-10T00:00:00Z", None), ("2024-10-10T00:00:00Z", 2357570)):
            v = {"id": "x", "snippet": {"title": "Overwatch - RTX 3080", "description": "", "publishedAt": yayin},
                 "contentDetails": {"duration": "PT10M"}}
            self.assertEqual(Y.video_plani(v, "UCx", self.esl, set())["oyun_id"], oyun)


class EskiKayitDuzeltme(unittest.TestCase):
    """Yanlış oyuna yazılmış eski kayıtlar ve RAM: oyun_ram_duzelt."""
    OYUNLAR = [{"id": 1, "ad": "Battlefield V"}, {"id": 6, "ad": "Battlefield 6", "takma": ["battlefield"]},
               {"id": 2357570, "ad": "Overwatch 2", "takma": ["overwatch"]},
               {"id": -4, "ad": "Minecraft: Java Edition", "takma": ["minecraft"]},
               {"id": -13, "ad": "Minecraft: Java Edition + Shader", "takma": ["minecraft shaders"]}]

    def duzelt(self, kayitlar, videolar):
        """videolar: {id: (başlık, açıklama, yayın)}."""
        class YT:
            birim = 0
            def detaylar(self, ids):
                self.birim += 1
                return [{"id": i, "snippet": dict(zip(("title", "description", "publishedAt"), videolar[i]))}
                        for i in ids if i in videolar]
        return Y.oyun_ram_duzelt(kayitlar, YT(), Y.Eslestirici(self.OYUNLAR, {"gpu": [], "cpu": []}))

    @staticmethod
    def k(video_id="v", oyun=6, **ek):
        return {"video": video_id, "kanal": Y.TK.REFERANS_KANAL, "bas": 10, "oyun_id": oyun, "gpu": "RTX 2060",
                "ayar": "ultra", "cozunurluk": 1080, "olcekleme": "kapali", "fg": False, "rt": False, "fps": 100.0,
                "ram": 16, "durum": "otomatik", "model": Y.OKUYUCU_MODEL, **ek}

    def test_dogru_oyuna_tasinir(self):
        a = self.k()
        s = self.duzelt([a], {"v": ("Battlefield V : i7 10700K + RTX 2060", "RAM: 16GB", "2020-06-29T00:00:00Z")})
        self.assertEqual((a["oyun_id"], a["durum"]), (1, "otomatik"))
        self.assertEqual([(x["video"], e, y) for x, e, y in s["tasinan"]], [("v", 6, 1)])

    def test_dogru_oyunda_ayni_bolum_varsa_cift_kayit_olmaz(self):
        a, b = self.k(), self.k(oyun=1)
        self.duzelt([a, b], {"v": ("Battlefield V - RTX 2060", "", "2020-06-29T00:00:00Z")})
        self.assertEqual((a["oyun_id"], a["durum"], b["durum"]), (6, "kontrol", "otomatik"))
        self.assertIn(Y.YANLIS_OYUN, a["not"])

    def test_listede_olmayan_oyun_kontrole_alinir_ve_yeniden_kabul_edilmez(self):
        a = self.k(oyun=2357570, ornek="bekliyor", dogrulama="bekliyor", kesit=[10, 90])
        s = self.duzelt([a], {"v": ("Overwatch - RTX 2060", "RAM: 16GB", "2020-10-10T00:00:00Z")})
        self.assertEqual((a["oyun_id"], a["durum"], len(s["kontrol"])), (2357570, "kontrol", 1))
        self.assertIn(Y.YANLIS_OYUN, a["not"])
        self.assertEqual(Y.yeniden_okunacaklar([a]), [])
        self.assertEqual(Y.yalniz_kontrol_kayitlari([a]), set())
        for alan in ("ornek", "dogrulama", "kesit"):
            self.assertNotIn(alan, a, "bekleyen kontrol de kaydı geri açamaz, istek harcamaz")
        # aynı durumda ama notsuz kayıt listelere girer (testin gerçekten notu denediği)
        b = self.k(durum="kontrol")
        self.assertEqual(Y.yeniden_okunacaklar([b]), [b])
        self.assertEqual(Y.yalniz_kontrol_kayitlari([b]), {id(b)})

    def test_emin_olunmayan_ve_dokunulmayacak_kayitlar(self):
        a, b, c, d = self.k("a"), self.k("b", oyun=-13), self.k("c", tur="cpu"), self.k("silinmis")
        eski = [dict(x) for x in (a, b, c, d)]
        s = self.duzelt([a, b, c, d], {"a": ("Some unknown title", "", "2024-01-01T00:00:00Z"),
                                       "b": ("RTX 2060 | Minecraft - 1080p", "", "2024-01-01T00:00:00Z"),
                                       "c": ("Battlefield V - RTX 2060", "", "2024-01-01T00:00:00Z")})
        self.assertEqual([a, b, c, d], eski)
        self.assertEqual([x["video"] for x in s["emin_degil"]], ["a"])

    def test_ram_doldurulur_duzeltilir_none_ise_dokunulmaz(self):
        a, b, c, d = self.k("a", ram=None), self.k("b", ram=32), self.k("c", ram=8), self.k("d")
        bf = "Battlefield 6 - RTX 2060"
        s = self.duzelt([a, b, c, d], {v: (bf, m, "2026-01-01T00:00:00Z") for v, m in
                                       (("a", "RAM: 32GB DDR5"), ("b", "RAM: 16GB DDR4"), ("c", ""), ("d", "RAM: 16GB"))})
        self.assertEqual([x["ram"] for x in (a, b, c, d)], [32, 16, 8, 16])
        self.assertEqual((len(s["ram_dolan"]), len(s["ram_duzelen"]), len(s["ram_yok"])), (1, 1, 1))

    def test_baslik_aciklama_tarih_kayda_yazilmaz(self):
        a, b = self.k("a"), self.k("b", oyun=2357570)
        self.duzelt([a, b], {"a": ("Battlefield V - GIZLI", "RAM: 16GB GIZLI", "2020-06-29T00:00:00Z"),
                             "b": ("Overwatch - GIZLI", "GIZLI", "2020-06-29T00:00:00Z")})
        metin = json.dumps([a, b])
        self.assertNotIn("GIZLI", metin)
        self.assertNotIn("2020-06-29", metin)


class Gta5SurumDuzeltme(unittest.TestCase):
    """Enhanced'a yazılmış eski "GTA 5" ölçümlerinin sürüm ayrımı: gta5_surum_duzelt."""
    ENH, LEG = 3240220, 271590
    ONCE, SONRA = "2025-03-03T23:59:59Z", "2025-03-04T00:00:00Z"
    k = staticmethod(EskiKayitDuzeltme.k)

    class YT:
        """videolar: {id: (başlık, açıklama, yayın)}; listede olmayan video silinmiştir."""
        def __init__(self, videolar):
            self.videolar, self.birim, self.istenen = videolar, 0, []

        def detaylar(self, ids):
            self.birim += 1
            self.istenen.append(list(ids))
            return [{"id": i, "snippet": dict(zip(("title", "description", "publishedAt"), self.videolar[i]))}
                    for i in ids if i in self.videolar]

    def duzelt(self, videolar, kartlar=None, **ek):
        """Her video için bir Enhanced kaydı (kart: varsayılan RTX 2060) -> ({video: kayıt}, sonuç)."""
        kayit = {v: self.k(v, oyun=self.ENH, gpu=(kartlar or {}).get(v, "RTX 2060"), **ek) for v in videolar}
        s = Y.gta5_surum_duzelt(list(kayit.values()), self.YT({v: d for v, d in videolar.items() if d}))
        return kayit, s

    def test_a_baslik_ya_da_aciklama_surumu_soyluyorsa_tarihe_ve_karta_bakilmaz(self):
        kayit, s = self.duzelt({
            "baslik_leg": ("GTA 5 Legacy - RTX 2060", "", self.SONRA),
            "baslik_enh": ("GTA V Enhanced - GTX 480", "", self.SONRA),
            "acik_leg": ("GTA 5 - RTX 2060", "Test\nGame: Grand Theft Auto V Legacy\nRAM: 16GB", self.SONRA),
            "acik_enh": ("GTA 5 - RTX 2060", "GTA V: Enhanced Edition", self.SONRA),
            "acik_enh_eski_kart": ("GTA 5 - GTX 480", "GTA 5 Enhanced", self.SONRA)},
            {"baslik_enh": "GTX 480", "acik_enh_eski_kart": "GTX 480"})
        self.assertEqual({v: (a["oyun_id"], a["durum"]) for v, a in kayit.items()},
                         {"baslik_leg": (self.LEG, "otomatik"), "baslik_enh": (self.ENH, "otomatik"),
                          "acik_leg": (self.LEG, "otomatik"), "acik_enh": (self.ENH, "otomatik"),
                          "acik_enh_eski_kart": (self.ENH, "otomatik")})
        self.assertEqual(({a: len(v) for a, v in s["legacy"].items()}, len(s["enhanced"]), len(s["belirsiz"])),
                         ({"yazı": 2, "tarih": 0, "kart": 0}, 3, 0))

    def test_a_aciklamadaki_belirsiz_yazi_surum_sayilmaz(self):
        """İki sürüm birden, başka oyunun adı, başka videonun bağlantısı ya da alt alta satırlar sürümü söylemez."""
        kayit, _ = self.duzelt({i: ("GTA 5 - RTX 2060", a, self.SONRA) for i, a in enumerate((
            "GTA V Enhanced and GTA V Legacy", "Hogwarts Legacy", "The Witcher 3 Enhanced Edition",
            "GTA V Enhanced: https://youtu.be/xxxxxxxxxxx", "GTA V\nLegacy hardware test", ""))})
        self.assertEqual({(a["oyun_id"], a["durum"]) for a in kayit.values()}, {(self.ENH, "kontrol")})

    def test_b_enhanced_cikmadan_onceki_video_legacy(self):
        kayit, s = self.duzelt({"once": ("GTA 5 - RTX 2060", "", self.ONCE), "sonra": ("GTA 5 - RTX 2060", "", self.SONRA)})
        self.assertEqual([(a["oyun_id"], a["durum"]) for a in kayit.values()], [(self.LEG, "otomatik"), (self.ENH, "kontrol")])
        self.assertEqual(s["legacy"]["tarih"], [kayit["once"]])

    def test_c_directx_12_duzeyi_yetmeyen_kart_legacy(self):
        """Enhanced DirectX 12 düzey 12_0 ister; tarih bilinmese (silinmiş video) bile bu kart Enhanced'ı açamaz."""
        yok = ("GT 210", "9500 GT", "GT 420", "GTS 450", "GTX 480", "GTX 560", "GTX 590", "GT 710", "GT 730 4GB",
               "GTX 650 Ti", "GTX 680 2GB", "GTX 750", "GTX 750 Ti 4GB", "GTX 780 Ti", "HD 5770", "HD 6950", "HD 7770",
               "HD 7970 3GB", "R5 230", "R7 250", "R7 265", "R9 270X 2GB", "R9 280X", "R7 370 4GB", "HD 4000", "HD 4600", "HD 5500")
        var = ("HD 7790", "R7 260X", "R9 285", "R7 360", "R9 290", "R9 380 4GB", "GTX 970", "GTX 980 Ti", "GTX Titan X",
               "GT 1030", "GTX 1050 3GB", "GTX 1650", "RTX 3060 Laptop", "RX 550 4GB", "RX 570 4GB", "HD 530", "HD 630",
               "UHD 630", "Iris Xe", "Radeon Vega 8", "Radeon 780M", "Arc A770 16GB")
        kayit, s = self.duzelt({**{g: ("GTA 5", "", self.SONRA) for g in yok[1:] + var}, yok[0]: None},
                               {g: g for g in yok + var})
        self.assertEqual({g for g, a in kayit.items() if a["oyun_id"] == self.LEG}, set(yok))
        self.assertEqual({g for g, a in kayit.items() if a["durum"] == "kontrol"}, set(var))
        self.assertEqual((len(s["legacy"]["kart"]), len(s["belirsiz"])), (len(yok), len(var)))

    def test_d_belirsiz_kayit_kalibrasyona_girmez_ve_yeniden_okunmaz(self):
        kayit, _ = self.duzelt({"v": ("GTA 5 - RTX 2060", "", self.SONRA)}, ornek="bekliyor", dogrulama="bekliyor",
                               kesit=[10, 90], cpu="AMD Ryzen 5 3600", tarih="2026-12-20")
        a = kayit["v"]
        self.assertEqual((a["oyun_id"], a["durum"], a["not"], a["fps"]), (self.ENH, "kontrol", Y.SURUM_BELIRSIZ, 100.0))
        self.assertEqual((Y.yeniden_okunacaklar([a]), Y.yalniz_kontrol_kayitlari([a])), ([], set()))
        for alan in ("ornek", "dogrulama", "kesit"):
            self.assertNotIn(alan, a, "bekleyen kontrol de kaydı geri açamaz, istek harcamaz")
        with tempfile.TemporaryDirectory() as d:
            o, ay = os.path.join(d, "o.json"), os.path.join(d, "a.json")
            Y._yaz(ay, {"kalibrasyona_kat": True})
            for kayitlar, beklenen in (([a], 0), ([{**a, "durum": "otomatik"}], 1)):
                Y._yaz(o, kayitlar)
                self.assertEqual(len(Y.TK.youtube_gruplari(o, ay)), beklenen)

    def test_tasinan_kaydin_olcumu_ve_baska_oyunlar_degismez(self):
        a, leg, baska = self.k("v", oyun=self.ENH, durum="kontrol", kesit=[5, 65]), self.k("l", oyun=self.LEG), self.k("b", oyun=6)
        once = [dict(x) for x in (a, leg, baska)]
        yt = self.YT({v: ("GTA 5 - GIZLI", "GIZLI", "2020-06-29T00:00:00Z") for v in "vlb"})
        Y.gta5_surum_duzelt([a, leg, baska], yt)
        self.assertEqual([a, leg, baska], [{**once[0], "oyun_id": self.LEG}, once[1], once[2]])
        self.assertEqual(yt.istenen, [["v"]], "yalnız Enhanced kayıtlarının videoları sorulur")

    def test_videolar_ellili_sorulur_cogu_gelmezse_hicbir_kayit_degismez(self):
        videolar = {f"v{i:02}": ("GTA 5", "", self.ONCE) for i in range(64)}
        kayitlar = [self.k(v, oyun=self.ENH, bas=b) for v in videolar for b in (1, 2)]
        yt = self.YT(videolar)
        self.assertEqual(Y.gta5_surum_duzelt(kayitlar, yt)["kota"], 2)
        self.assertEqual([len(x) for x in yt.istenen], [50, 14])
        kayitlar = [self.k(v, oyun=self.ENH) for v in videolar]
        with self.assertRaises(RuntimeError):       # videoların çoğu gelmedi: karar verilmez, sonraki çalıştırmada denenir
            Y.gta5_surum_duzelt(kayitlar, self.YT({v: d for v, d in videolar.items() if v < "v31"}))
        self.assertEqual({(k["oyun_id"], k["durum"]) for k in kayitlar}, {(self.ENH, "otomatik")})

    def test_rapor_satirlari_baslik_aciklama_tarih_icermez(self):
        kayit, s = self.duzelt({"a": ("GTA 5 - GIZLI", "GIZLI", "2020-06-29T00:00:00Z"),
                                "b": ("GTA 5 - GIZLI", "GIZLI", "2025-06-29T00:00:00Z")})
        satir = "\n".join(Y.gta5_surum_satirlari(s))
        self.assertIn("1 ölçüm Legacy'ye taşındı (yazı 0, tarih 1, kart 0)", satir)
        self.assertIn("b@10 (RTX 2060, ultra)", satir)
        for yasak in ("GIZLI", "2020", "2025"):
            self.assertNotIn(yasak, satir + json.dumps(list(kayit.values())))

    def test_elle_duzeltme_komutu_iki_surumu_birbirine_tasimaz(self):
        """Kartına göre Legacy'ye taşınan kaydın başlığı yalın "GTA 5"tir: oyun_ram_duzelt onu Enhanced'a geri almaz."""
        a = self.k("v", oyun=self.LEG, gpu="GTX 480")
        gta = [{"id": self.LEG, "ad": "Grand Theft Auto V Legacy", "takma": ["gta 5"]},
               {"id": self.ENH, "ad": "Grand Theft Auto V Enhanced", "takma": ["gta 5"]}]
        Y.oyun_ram_duzelt([a], self.YT({"v": ("GTX 480 | GTA 5", "", self.SONRA)}), Y.Eslestirici(gta, {"gpu": [], "cpu": []}))
        self.assertEqual((a["oyun_id"], a["durum"]), (self.LEG, "otomatik"))


class EskiSurumIsareti(unittest.TestCase):
    """ESKI_SURUM'daki oyunların kayıtlı ölçümleri: videosu oyun çıkmadan yayımlandıysa "eski_surum" (eski_surum_isaretle)."""
    ONCE, SONRA = "2026-09-28T23:00:00Z", "2026-09-29T00:00:00Z"

    class YT:
        birim = 0

        def __init__(self, yayin):
            self.yayin, self.istenen = yayin, []

        def detaylar(self, ids):
            self.birim += 1
            self.istenen += ids
            return [{"id": i, "snippet": {"title": "GİZLİ BAŞLIK", "description": "", "publishedAt": self.yayin[i]}}
                    for i in ids if i in self.yayin]

    @staticmethod
    def k(video_id, oyun=292030, **ek):
        return {"video": video_id, "kanal": Y.TK.REFERANS_KANAL, "bas": 10, "oyun_id": oyun, "gpu": "RTX 2060", "ayar": "ultra",
                "cozunurluk": 1080, "fps": 100.0, "durum": "otomatik", "tarih": "2026-12-08", **ek}

    def test_yalniz_eski_videonun_kaydi_isaretlenir(self):
        eski, yeni, silinmis, baska = self.k("a"), self.k("b"), self.k("c"), self.k("d", 570)
        ow, ow_yeni, iki = self.k("e", 2357570), self.k("f", 2357570), self.k("a", ayar="dusuk")
        hepsi = [eski, yeni, silinmis, baska, ow, ow_yeni, iki]
        once = [dict(k) for k in hepsi]
        yt = self.YT({"a": self.ONCE, "b": self.SONRA, "d": self.ONCE, "e": "2022-10-03T00:00:00Z", "f": self.ONCE})
        s = Y.eski_surum_isaretle(hepsi, yt)
        self.assertEqual([id(k) for k in s["isaretlenen"]], [id(eski), id(ow), id(iki)])
        self.assertEqual((s["kota"], sorted(yt.istenen)), (1, ["a", "b", "c", "e", "f"]))
        # Kayda yalnız bu alan yazılır (yayın tarihi ve başlık değil), başa: iş sona alan eklerken çakışmasın
        self.assertEqual(hepsi, [{**k, "eski_surum": True} if n in (0, 4, 6) else k for n, k in enumerate(once)])
        self.assertEqual(list(eski)[:4], ["video", "kanal", "eski_surum", "bas"])

    def test_bakilan_oyun_yeniden_sorulmaz(self):
        yt = self.YT({"a": self.ONCE, "e": self.ONCE})
        kayitlar = [self.k("a"), self.k("e", 2357570)]
        self.assertEqual(Y.eski_surum_isaretle(kayitlar, yt, [292030, 730])["isaretlenen"], [])
        self.assertEqual(yt.istenen, ["e"])
        Y.eski_surum_isaretle(kayitlar, yt, sorted(Y.ESKI_SURUM))
        self.assertEqual((yt.istenen, yt.birim), (["e"], 1))

    def test_elli_video_bir_birim_ve_cogu_gelmezse_dokunulmaz(self):
        yayin = {f"v{i:02d}": self.ONCE for i in range(60)}
        self.assertEqual(Y.eski_surum_isaretle([self.k(v) for v in yayin], self.YT(yayin))["kota"], 2)
        kayitlar = [self.k(v) for v in yayin]
        with self.assertRaises(RuntimeError):
            Y.eski_surum_isaretle(kayitlar, self.YT({v: t for v, t in yayin.items() if v < "v29"}))
        self.assertEqual(kayitlar, [self.k(v) for v in yayin])

    def test_isaretli_kayit_yeniden_okunmaz_ve_olculmus_sayilmaz(self):
        k = self.k("a", durum="kontrol", model=Y.OKUYUCU_MODEL)
        self.assertEqual(Y.yeniden_okunacaklar([k]), [k])
        self.assertEqual(Y.yeniden_okunacaklar([{**k, "eski_surum": True}]), [])
        self.assertTrue(Y.kabul_edilen(self.k("a"), {Y.TK.REFERANS_KANAL}))
        self.assertFalse(Y.kabul_edilen(self.k("a", eski_surum=True), {Y.TK.REFERANS_KANAL}))


class Gta5YeniOkuma(unittest.TestCase):
    """Yeni "GTA 5" videosunun sürümü okunmadan önce seçilir; kural tek seferlik düzeltmeninkiyle aynıdır (gta5_surumu)."""
    ENH, LEG = 3240220, 271590
    ONCE, SONRA = "2025-03-03T23:59:59Z", "2025-03-04T00:00:00Z"
    OYUNLAR = [{"id": LEG, "ad": "Grand Theft Auto V Legacy", "takma": ["gta 5"]},
               {"id": ENH, "ad": "Grand Theft Auto V Enhanced", "takma": ["gta 5"]},
               {"id": 1091500, "ad": "Cyberpunk 2077", "takma": []}]
    PARCALAR = {"gpu": [{"ad": "GTX 480", "vram": 1.5}, {"ad": "RTX 2060 6GB", "vram": 6}, {"ad": "RTX 4090", "vram": 24}],
                "cpu": [{"ad": "AMD Ryzen 5 3600"}, {"ad": "AMD Ryzen 5 5600"}]}
    # (başlık, açıklama, yayın tarihi, beklenen oyun; None: sürüm belirsiz)
    DURUMLAR = (
        ("GTA 5 Legacy - RTX 2060", "", SONRA, LEG),
        ("GTA V Legacy vs Enhanced - RTX 2060", "", SONRA, LEG),
        ("GTA V Enhanced - GTX 480", "", SONRA, ENH),
        ("RTX 2060 | GTA 5 1080p Enhanced", "", ONCE, ENH),
        ("GTA 5 - RTX 2060", "Game: Grand Theft Auto V Legacy", SONRA, LEG),
        ("GTA 5 - RTX 2060", "GTA V Enhanced", SONRA, ENH),
        ("GTA 5 - RTX 2060", "GTA V Enhanced", ONCE, ENH),
        ("GTA 5 - RTX 2060", "", ONCE, LEG),
        ("GTA 5 - GTX 480", "", SONRA, LEG),
        ("GTA 5 - RTX 2060", "", SONRA, None),
        ("GTA 5 - RTX 2060", "GTA V Enhanced and GTA V Legacy", SONRA, None))

    @classmethod
    def setUpClass(cls):
        cls.esl = Y.Eslestirici(cls.OYUNLAR, cls.PARCALAR)

    def plan(self, baslik, aciklama="", yayin=SONRA):
        return Y.video_plani(video("v", baslik=baslik, aciklama_basi=aciklama, yayin=yayin), KANAL, self.esl, set())

    def test_yeni_videonun_surumu(self):
        for baslik, aciklama, yayin, oyun in self.DURUMLAR:
            with self.subTest(baslik=baslik, aciklama=aciklama, yayin=yayin):
                p = self.plan(baslik, aciklama, yayin)
                if oyun:
                    self.assertEqual((p["durum"], p["oyun_id"]), ("oku", oyun))
                else:
                    self.assertEqual((p["durum"], p["neden"], p["gruplar"]), ("bitti", Y.SURUM_BELIRSIZ, []))

    def test_tek_seferlik_duzeltme_ayni_karari_verir(self):
        for baslik, aciklama, yayin, oyun in self.DURUMLAR:
            with self.subTest(baslik=baslik, aciklama=aciklama, yayin=yayin):
                k = EskiKayitDuzeltme.k("v", oyun=self.ENH, gpu=self.esl.gpu_basliktan(baslik))
                Y.gta5_surum_duzelt([k], Gta5SurumDuzeltme.YT({"v": (baslik, aciklama, yayin)}))
                self.assertEqual((k["oyun_id"], k["durum"]), (oyun or self.ENH, "otomatik" if oyun else "kontrol"))

    def test_bolum_listesi_olmayan_belirsiz_video_da_okunmaz(self):
        v = {"id": "v", "snippet": {"title": "GTA 5 - RTX 2060", "description": "", "publishedAt": self.SONRA},
             "contentDetails": {"duration": "PT10M"}}
        p = Y.video_plani(v, KANAL, self.esl, set())
        self.assertEqual((p["durum"], p["neden"]), ("bitti", Y.SURUM_BELIRSIZ))

    def test_karti_taninmayan_video_islendi_sayilmaz(self):
        """Kart ileride listeye girerse sürüm karttan kesinleşebilir: video şimdilik atlanır."""
        self.assertEqual(self.plan("GTA 5 - GTX 9999")["durum"], "atla")

    def test_baska_oyun_etkilenmez(self):
        p = self.plan("Cyberpunk 2077 - RTX 2060", "GTA V Legacy")
        self.assertEqual((p["durum"], p["oyun_id"]), ("oku", 1091500))

    def test_islemci_videosunda_yalniz_belirsiz_bolum_okunmaz(self):
        def oyunlar(gpu, bolum="GTA V", yayin=self.SONRA):
            v = {"id": "c", "contentDetails": {"duration": "PT5M"}, "snippet": {
                "title": "Ryzen 5 3600 vs Ryzen 5 5600 - 1080p High", "publishedAt": yayin,
                "description": f"GPU: {gpu}\n0:30 Cyberpunk 2077\n2:00 {bolum}\n3:30 Average FPS"}}
            p = Y.cpu_video_plani(v, "UC_CPU", self.esl, set())
            self.assertEqual(p["durum"], "oku")
            return [b["oyun_id"] for g in p["gruplar"] for b in g]
        self.assertEqual(oyunlar("RTX 4090"), [1091500])
        self.assertEqual(oyunlar("RTX 4090", "GTA V Enhanced"), [1091500, self.ENH])
        self.assertEqual(oyunlar("RTX 4090", yayin=self.ONCE), [1091500, self.LEG])
        self.assertEqual(oyunlar("GTX 480"), [1091500, self.LEG])


class AltBaslik(unittest.TestCase):
    """"Hell Let Loose: Vietnam" listedeki "Hell Let Loose" değildir."""

    @classmethod
    def setUpClass(cls):
        kok = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cls.esl = Y.Eslestirici(json.load(open(os.path.join(kok, "yayin", "oyunlar.json"), encoding="utf-8")),
                                {"gpu": [], "cpu": []})

    def test_gercek_liste(self):
        beklenen = {
            "RTX 4060 - Hell Let Loose: Vietnam - Is it Optimized?": None,
            "GTX 1650 - Hell Let Loose: Vietnam": None,
            "GTX 1650 | Hell Let Loose:Vietnam 1080p Low": None,
            "RTX 4060 - Hell Let Loose - Is it Optimized?": 686810,
            "RTX 4060 | Hell Let Loose 1080p Ultra": 686810,
            "RTX 4060 - Hell Let Loose (2026) Benchmark": 686810,
            "RTX 4060 - Call Of Duty: Modern Warfare 4 - Multiplayer (Competitive & Ultra Settings)": 4435490,
            "RTX 2070 - Red Dead Redemption 2": 1174180,
            # 06.12.2026: ölçekleme desteği denetiminde bulunan yanlış eşleşmeler
            "GTX 960 4GB - Kingdom Come Deliverance 2 - This is Good Optimization!": 1771300,   # II = 2
            "RTX 4060 - Kingdom Come Deliverance - Still Great": 379430,
            "GTX 1660 - Rayman Legends Retold - Minimum Requirements GPU Tested!": 4084710,   # 26.12.2026: listeye girdi
            "Rayman Legends Retold PC Requirements - I'm Sorry, WHAT?": 4084710,
            "RTX 5090 - LEGO Batman: Legacy of the Dark Knight - Runs well, Has some issues": 2215200,   # 31.12.2026: listeye girdi
            "Destroying the RTX 5080 in Minecraft with DLSS 5 and Path Tracing!": None,
            "RTX 3060 - Minecraft - 32 Chunks Tested": -4,            # tek sözcüklü takma ad bölüm başında: geçerli
            "GTX 1060 - Enshrouded - The Minimum Requirements GPU!": 1203620,
            "RTX 2080 - GTA 5 Enhanced with Ray Tracing!": 3240220,
            "RTX 4060 - Battlefield 6 - 1080p Low": 2807960,
            # 08.12.2026: "oyun listede yok" diye atlanan ama listede olanlar (":" kuralı, sürüm ekleri, noktalar)
            "GTX 980 Ti - The Witcher 3 Remastered & Next Gen - 11 Year Old GPU POWERHOUSE!": 292030,
            "GTX 780 - The Witcher 3: Classic Edition - Old GPU? No Problem!": None,     # eski sürüm, tarihe bakılmaz
            "GT 1030 - The Witcher 3 Remastered - The Bare Minimum!": 292030,
            "RTX 4060 - The Witcher 3 Wild Hunt Next Gen!": 292030,
            "RTX 3060 - The Witcher 3: Wild Hunt - 1080p": 292030,
            "GTX 1650 - STALKER 2: Update 2.0 - Why Is It BLUE?!?": 1643320,
            "RTX 5070 - STALKER 2: Update 2.0 - Great Experience!": 1643320,
            "RX 9070 XT - STALKER 2: Update 2.0 - This is Great!": 1643320,
            "RTX 3060 - S.T.A.L.K.E.R. 2: Heart of Chornobyl - 1080p": 1643320,
            "RTX 3060 - STALKER: Shadow of Chernobyl": 4500,
            # gerçekten farklı oyunlar yine eşleşmez
            "RTX 5090 - Hell Let Loose: Vietnam - UE5 Without Stuttering?!": None,
            "RTX 4060 - Hell Let Loose: On the Front - Test": None,
            "RTX 4060 - The Witcher 4 - Trailer": None,
            # 11.12.2026'da listeye girdi (YouTube oyun isteği); devam oyunu Director's Cut (1850570) ile eşleşmez
            "RTX 4060 - Death Stranding 2: On The Beach - Well Optimized?": 3280350,
            "Call of Duty: Warzone - Rebirth Island - RTX 3080 + i9 10900K - 1080p": None,
            "RTX 4060 - Hell Let Loose: Update 15 - Test": 686810,
        }
        for baslik, oyun in beklenen.items():
            self.assertEqual(self.esl.oyun_basliktan(baslik), oyun, baslik)

    def test_devam_numarasi_ve_yeniden_yapim(self):
        esl = Y.Eslestirici([{"id": 1, "ad": "Kingdom Come: Deliverance"},
                             {"id": 2, "ad": "Rayman Legends"}, {"id": 3, "ad": "Halo"},
                             {"id": 4, "ad": "Halo 2"}], {"gpu": [], "cpu": []})
        self.assertIsNone(esl.oyun_basliktan("RTX 4060 - Kingdom Come Deliverance 2 - Test"), "2. oyun listede yok")
        self.assertIsNone(esl.oyun_basliktan("RTX 4060 - Kingdom Come Deliverance II"))
        self.assertIsNone(esl.oyun_basliktan("RTX 4060 - Rayman Legends Retold - Test"))
        self.assertIsNone(esl.oyun_basliktan("RTX 4060 - Rayman Legends Remake"))
        self.assertEqual(esl.oyun_basliktan("RTX 4060 - Rayman Legends - 1080p Ultra"), 2)
        self.assertEqual(esl.oyun_basliktan("RTX 4060 - Halo 2 - Test"), 4, "tam ad listedeyse o seçilir")
        self.assertEqual(esl.oyun_basliktan("RTX 4060 - Halo - Test"), 3)

    def test_tek_sozcuklu_takma_ad_bolum_basinda_olmali(self):
        esl = Y.Eslestirici([{"id": 1, "ad": "Knight Online", "takma": ["knight"]}], {"gpu": [], "cpu": []})
        self.assertIsNone(esl.oyun_basliktan("RTX 5090 - LEGO Batman: Legacy of the Dark Knight - Test"))
        self.assertEqual(esl.oyun_basliktan("RTX 3060 - Knight - 1080p Low"), 1)
        self.assertEqual(esl.oyun_basliktan("RTX 3060 - Knight Online - 1080p Low"), 1)

    def test_tam_ad_listedeyse_o_secilir(self):
        esl = Y.Eslestirici([{"id": 1, "ad": "Hell Let Loose"}, {"id": 2, "ad": "Hell Let Loose: Vietnam"}],
                            {"gpu": [], "cpu": []})
        self.assertEqual(esl.oyun_basliktan("RTX 4060 - Hell Let Loose: Vietnam - Test"), 2)
        self.assertEqual(esl.oyun_basliktan("RTX 4060 - Hell Let Loose - Test"), 1)

    def test_yedek_eslestirme_de_alt_basligi_reddeder(self):
        """Ana döngü reddedince "listedeki adın başı" yedeği (oyun_bul) aynı videoyu geri getirmemeli."""
        esl = Y.Eslestirici([{"id": 1, "ad": "Hell Let Loose"}], {"gpu": [], "cpu": []})
        self.assertIsNone(esl.oyun_basliktan("Hell Let Loose: Vietnam!"))
        self.assertEqual(esl.oyun_basliktan("Hell Let Loose Remastered!"), 1, "ek sözcük ama ':' yok")

    def test_ana_ad_ve_surum_ekleri(self):
        esl = Y.Eslestirici([{"id": 1, "ad": "Kingdom Come: Deliverance"},
                             {"id": 2, "ad": "Call of Duty: Modern Warfare III"},
                             {"id": 3, "ad": "The Witcher 3: Wild Hunt — Remastered"},
                             {"id": 4, "ad": "S.T.A.L.K.E.R. 2: Heart of Chornobyl"},
                             {"id": 5, "ad": "S.T.A.L.K.E.R.: Shadow of Chernobyl"},
                             {"id": 6, "ad": "S.T.A.L.K.E.R.: Call of Pripyat"},
                             {"id": 7, "ad": "Hell Let Loose"}], {"gpu": [], "cpu": []})
        self.assertNotIn("stalker", esl.ana, "3 oyunun ortak ana adı kullanılmaz")
        self.assertEqual(esl.ana["stalker 2"], 4)
        self.assertEqual(esl.ana["the witcher 3"], 3)
        beklenen = {
            "RTX 4060 - Kingdom Come - Test": 1,
            "RTX 4060 - Kingdom Come: Deliverance 2": None,          # ana ad devam kuralını aşmaz
            "RTX 4060 - Call of Duty: Modern Warfare 3": 2,
            "RTX 4060 - Call of Duty: Modern Warfare 4": None,       # kendi adının başı ama başka numara
            "RTX 4060 - Call of Duty: Black Ops 7": None,
            "RTX 4060 - Call of Duty Black Ops 7": None,
            "RTX 4060 - The Witcher 3 Remastered & Next Gen": 3,
            "RTX 4060 - The Witcher 3: Classic Edition": 3,
            "RTX 4060 - The Witcher 3 on GTX 780": 3,
            "RTX 4060 - STALKER 2: Update 2.0": 4,
            "RTX 4060 - Stalker 2 - 1080p": 4,
            "RTX 4060 - STALKER - Test": None,                       # hangi STALKER olduğu belli değil
            "RTX 4060 - Hell Let Loose: Vietnam": None,
            "RTX 4060 - Hell Let Loose: Vietnam!": None,
            "RTX 4060 - Hell Let Loose: Update 15": 7,
            "RTX 4060 - Hell Let Loose: Classic Edition": 7,
        }
        for baslik, oyun in beklenen.items():
            self.assertEqual(esl.oyun_basliktan(baslik), oyun, baslik)

    def test_noktali_kisaltma(self):
        self.assertEqual(Y.normal("S.T.A.L.K.E.R. 2: Heart of Chornobyl"), "stalker 2 heart of chornobyl")
        self.assertEqual(Y.normal("F.E.A.R. 3"), "fear 3")
        self.assertEqual(Y.normal("RTX 4060 - v1.2 Update"), "rtx 4060 v1 2 update", "sürüm numarası birleşmez")
        self.assertEqual(Y.normal("Tom Clancy's The Division"), "tom clancy s the division")

    def test_alt_baslikli(self):
        self.assertTrue(Y.Eslestirici.alt_baslikli("Hell Let Loose: Vietnam", "hell let loose"))
        self.assertTrue(Y.Eslestirici.alt_baslikli("hell let loose™ :  vietnam", "hell let loose"))
        self.assertFalse(Y.Eslestirici.alt_baslikli("Hell Let Loose - Vietnam map", "hell let loose"))
        self.assertFalse(Y.Eslestirici.alt_baslikli("Hell Let Loose:", "hell let loose"))
        self.assertFalse(Y.Eslestirici.alt_baslikli("Call of Duty®: Modern Warfare® 4 - Test",
                                                    "call of duty modern warfare 4"))
        self.assertTrue(Y.Eslestirici.alt_baslikli("Call of Duty: Modern Warfare 4", "call of duty"))
        self.assertFalse(Y.Eslestirici.alt_baslikli("STALKER 2: Update 2.0", "stalker 2"), "sürüm eki alt başlık değil")
        self.assertFalse(Y.Eslestirici.alt_baslikli("The Witcher 3: Classic Edition", "the witcher 3"))
        self.assertFalse(Y.Eslestirici.alt_baslikli("The Witcher 3: Wild Hunt", "the witcher 3",
                                                    ["the witcher 3 wild hunt remastered"]), "kendi adının devamı")
        self.assertTrue(Y.Eslestirici.alt_baslikli("Hell Let Loose: On the Front", "hell let loose"))


class Etiketler(unittest.TestCase):
    def ozet(self, metin):
        e = Y.bolum_etiketi(metin)
        return e and (e["olcekleme"], e["kenar"], Y.kalibrasyona_yarar(e))

    def test_degistirilmis_ayar(self):
        for metin in ("1080p Ultra / Low Textures / SMAA Nx", "1080p Ultra / Low Textures / DLAA", "1080p Low Custom",
                      "1080p Ultra Optimized Settings", "1080p High (Tweaked)", "1080p Ultra / Ultra Textures",
                      "1080p Medium / Optimised", "1080p Low / FSR N / 30 FPS Lock", "1080p Ultra / 60fps cap"):
            e = Y.bolum_etiketi(metin)
            self.assertTrue(e["degisik"], metin)
            self.assertFalse(Y.kalibrasyona_yarar(e), metin)
        for metin in ("1080p Competitive / DLAA", "1080p Custom / RT Off / DLAA"):
            e = Y.bolum_etiketi(metin)
            self.assertFalse(e and Y.kalibrasyona_yarar(e), metin)
        self.assertEqual(self.ozet("1080p Ultra / SMAA Nx"), ("kapali", "fxaa", True))

    def test_cozunurluk_olcegi(self):
        for metin in ("1080p Lowest / 75% RS (810p)", "1080p Lowest / 75% RS (810p) / TSR", "1080p Low / RS 67",
                      "1080p Low / Render Scale 80", "1080p Medium %50", "1080p High (720p)",
                      "1080p High / Resolution Scale", "1080p Low / Dynamic Resolution", "1080p Low / TSR 50%"):
            self.assertEqual(self.ozet(metin)[0], "ozel", metin)
            self.assertFalse(self.ozet(metin)[2], metin)
        self.assertEqual(self.ozet("1080p Low / RS 100%"), ("kapali", "varsayilan", True))
        self.assertEqual(self.ozet("1080p Low / Render Scale 100"), ("kapali", "varsayilan", True))
        self.assertEqual(self.ozet("1440p High (1440p)")[0], "kapali")
        self.assertIsNone(Y.bolum_etiketi("1080p Ultra / Resolution Scale 150"), "süper örnekleme")
        self.assertIsNone(Y.bolum_etiketi("1080p Ultra / 200%"))
        self.assertEqual(self.ozet("1080p Ultra FSR 3.1 Native AA"), ("kapali", "dlaa", True), "3.1 yüzde sanılmasın")

    def test_tsr(self):
        for metin in ("1080p Low / TSR N", "1080p Low / TSR Native", "1080p Low / TSR 100%", "1080p Lowest / TSR",
                      "1080p Low / TSR Native AA", "1080p Low / FSR N", "1080p Low / XeSS N", "1080p Low / FSR3 N"):
            self.assertEqual(self.ozet(metin), ("kapali", "dlaa", True), metin)
        for metin, olc in (("1080p Low / TSR Quality", "kalite"), ("1080p Low / TSR Q", "kalite"),
                           ("1080p Low / TSR Performance", "performans"), ("1080p Low / TSR B", "dengeli"),
                           ("1080p Low / 75% RS / TSR", "ozel"), ("1080p Low / TSR 67%", "ozel")):
            e = Y.bolum_etiketi(metin)
            self.assertEqual(e["olcekleme"], olc, metin)
            self.assertIn(e["olcekleyici"], ("tsr", "rs"), metin)
            self.assertFalse(Y.kalibrasyona_yarar(e), metin)
        self.assertEqual(self.ozet("1080p Low / TAA"), ("kapali", "varsayilan", True))
        self.assertEqual(self.ozet("1080p High / DLAA (DLSS4.5)"), ("kapali", "dlaa", True), "sürüm notu ölçekleme değil")


class MinecraftShader(unittest.TestCase):
    """2026-12-22: "High 1080p Sildurs Extreme" ultra sanılıyor, shader'lı ölçüm shader'sız sayfaya yazılıyordu."""

    def test_paket_adi_ayar_sanilmaz(self):
        for metin, ayar in (("High 1080p Sildurs Extreme", "yuksek"), ("1080p High / Chocapic13 V6 Extreme", "yuksek"),
                            ("1080p HIgh / Sildurs* Vibrant Extreme", "yuksek"), ("High 1080p BSL shaders", "yuksek"),
                            ("1080p High / BSL_v10.0", "yuksek"), ("1080p Low / BSL High", "dusuk"),
                            ("BSL High 1080p Ultra", "ultra"), ("1080p High / MakeUp UltraFast-9.3h", "yuksek"),
                            ("1080p High / Complementary Reimagined_r5.6.1", "yuksek")):
            e = Y.bolum_etiketi(metin, shader=True)
            self.assertEqual((e["ayar"], e["shader"]), (ayar, True), metin)
        for metin in ("1080p Sildurs Extreme", "1080p / Chocapic13 V6 High", "1080p BSL shaders"):
            self.assertIsNone(Y.bolum_etiketi(metin, shader=True), "oyunun ayarı yazmıyor: " + metin)
        for metin in ("1080p High", "1.16.5 / 1080p High", "1080p High / Vanilla", "High 1080p 18 chunks"):
            e = Y.bolum_etiketi(metin, shader=True)
            self.assertEqual((e["ayar"], e["shader"]), ("yuksek", False), metin)
        self.assertTrue(Y.bolum_etiketi("1080p High / Sildurs Extreme VL / 60 FPS cap", shader=True)["degisik"])
        self.assertTrue(Y.bolum_etiketi("High 1080p Complementary shaders, Quadral Textures", shader=True)["degisik"])
        self.assertTrue(Y.bolum_etiketi("1080p High / SEUS PTGI E12 (PATH TRACING)", shader=True)["rt"])

    def test_baska_oyunda_etiket_degismez(self):
        self.assertEqual(Y.bolum_etiketi("1080p Extreme")["ayar"], "ultra")
        self.assertNotIn("shader", Y.bolum_etiketi("1080p Photon Extreme"))

    def plan(self, baslik_oyunu):
        esl = mock.Mock()
        esl.gpu_basliktan.return_value, esl.oyun_basliktan.return_value, esl.tam = "RX 6600", baslik_oyunu, {}
        esl.cpu_bul.return_value = "AMD Ryzen 9 5900X"
        v = {"id": "v", "contentDetails": {"duration": "PT10M"}, "snippet": {"title": "x", "description": "\n".join(
            ["0:00 Intro", "0:28 1080p High", "3:00 1080p High / BSL shaders", "5:00 1080p High / Sildurs Extreme",
             "7:00 1080p Chocapic Extreme"])}}
        return Y.video_plani(v, "UCYcVUqtQ0Bjl_h9qyWu969Q", esl, set())

    def test_bolum_kendi_sayfasina_yazilir(self):
        for baslik_oyunu, duz in ((-4, -4), (-13, -4), (-12, -12), (-11, -11)):
            p = self.plan(baslik_oyunu)
            self.assertEqual([(b["bas"], b["oyun_id"], b["ayar"]) for b in p["uygun"]],
                             [(28, duz, "yuksek"), (180, -13, "yuksek"), (300, -13, "yuksek")])
            gem = mock.Mock(model="m", hafif="h", son_model="m")
            gem.oku.return_value = {"bolumler": [{"bolum": i, "okumalar": [{"t": 1, "fps": f}] * 5}
                                                 for i, f in enumerate((592, 180, 146))]}
            s = Y.video_oku(gem, p, "UCYcVUqtQ0Bjl_h9qyWu969Q", "2026-12-22")
            self.assertEqual([(k["oyun_id"], k["fps"]) for k in s["kayitlar"]], [(duz, 592), (-13, 180), (-13, 146)])
        self.assertNotIn("oyun_id", self.plan(730)["uygun"][0])

    def test_performans_modu_bolumde_ya_da_videoda(self):
        """-4 sayfası modsuz oyunu anlatır. Bölüm adları ve açıklamalar gerçek videolardan (27.12.2026)"""
        for metin, etiketler, bekle in (
                ("GTX 1060 | Minecraft\nMinecraft Java Edition 1.18.2 with optifine tested", ["1080p High"], ["OptiFine"]),
                ("RTX 4060 - Minecraft\n1080p using Fancy settings, Iris & Sodium", ["1080p High / Vanilla"], ["Sodium + Iris"]),
                # açıklamada mod yazmıyor ama shader bölümü var: shader paketi OptiFine ya da Iris olmadan çalışmaz
                ("RTX 3070 - Minecraft", ["1080p High", "1080p BSL shaders"], ["shader paketi", "shader paketi"]),
                ("GTX 750 Ti | Minecraft EP8 - Optifine & Iris mod Tested", ["High 1080p", "High 1080p Complementary", "IRIS 1.17.1 1080p High"],
                 ["OptiFine + Iris", "OptiFine + Iris", "Iris"]),
                # mod yalnız kendi bölümünde yazıyorsa öteki bölümler modsuz
                ("RTX 4060 -- Minecraft Vanilla & Optifine", ["8 chunks -- Low", "Optifine -- 8 chunks"], [None, "OptiFine"]),
                ("Minecraft 1.20 (Vanilla) GTX 1650", ["1080p High"], [None]),
                ("Intel Iris Xe - Minecraft\nGPU: Intel(R) Iris(R) Xe Graphics, Iris Plus 655", ["1080p Low"], [None])):
            self.assertEqual(Y.minecraft_modlari(metin, etiketler), bekle, metin)

    def test_modlu_bolum_isaretlenir(self):
        p = self.plan(-4)
        self.assertEqual([b.get("mod") for b in p["uygun"]], ["shader paketi", None, None], "shader sayfası olduğu gibi kalır")
        self.assertNotIn("mod", self.plan(-12)["uygun"][0], "yalnız güncel sürümün sayfası modsuzdur")
        gem = mock.Mock(model="m", hafif="h", son_model="m")
        gem.oku.return_value = {"bolumler": [{"bolum": i, "okumalar": [{"t": 1, "fps": f}] * 5} for i, f in enumerate((592, 180, 146))]}
        s = Y.video_oku(gem, p, "UCYcVUqtQ0Bjl_h9qyWu969Q", "2026-12-27")
        self.assertEqual([k.get("mod") for k in s["kayitlar"]], ["shader paketi", None, None])
        self.assertTrue(gem.oku.call_args.kwargs["mod"])

    def test_ekranda_gorulen_mod_isaretlenir(self):
        """Açıklamada yazmasa da F3 ekranında, video ayarlarında ya da yazıda görülen mod"""
        esl = mock.Mock()
        esl.gpu_basliktan.return_value, esl.oyun_basliktan.return_value, esl.tam = "RX 6600", -4, {}
        esl.cpu_bul.return_value = "AMD Ryzen 9 5900X"
        v = {"id": "v", "contentDetails": {"duration": "PT10M"}, "snippet": {"title": "x", "description": "0:00 Intro\n0:28 1080p High\n3:00 1080p Low"}}
        p = Y.video_plani(v, "UCYcVUqtQ0Bjl_h9qyWu969Q", esl, set())
        self.assertEqual([b.get("mod") for b in p["uygun"]], [None, None])
        gem = mock.Mock(model="m", hafif="h", son_model="m")
        for gorulen, bekle in (("Sodium 0.6.3", "Sodium"), (None, None), ("none", None), (3, None)):
            gem.oku.return_value = {"bolumler": [{"bolum": 0, "mod": gorulen, "okumalar": [{"t": 1, "fps": 300}] * 5},
                                                 {"bolum": 1, "okumalar": [{"t": 1, "fps": 400}] * 5}]}
            s = Y.video_oku(gem, p, "UCYcVUqtQ0Bjl_h9qyWu969Q", "2026-12-27")
            self.assertEqual([k.get("mod") for k in s["kayitlar"]], [bekle, None], gorulen)

    def test_mod_sorusu_yalniz_minecraftta(self):
        gem = Y.Gemini.__new__(Y.Gemini)
        gem.gonderilen, gem.sure, istemler = 0, 600, []
        gem._sor = lambda vid, istem, **k: istemler.append(istem) or {"bolumler": []}
        b = [{"bas": 10, "son": 100}]
        gem.oku("v", b)
        gem.oku("v", b, mod=True)
        gem.bul_ve_oku("v")
        gem.bul_ve_oku("v", mod=True)
        self.assertEqual(["OptiFine" in i and '"mod"' in i for i in istemler], [False, True, False, True])

    def test_eski_modlu_olcumler_isaretli(self):
        """27.12.2026'dan önce okunan ana sayfa testlerinin hepsi OptiFine ya da Iris + Sodium kurulu videolardan"""
        with open(os.path.join(Y.KLASOR, "olcumler.json"), encoding="utf-8") as f:
            ks = [k for k in json.load(f) if k["oyun_id"] in Y.MINECRAFT_JAVA and k["tarih"] <= "2026-12-27"]
        self.assertGreaterEqual(len([k for k in ks if k["oyun_id"] == -4]), 14)
        self.assertEqual([k["video"] for k in ks if bool(k.get("mod")) != (k["oyun_id"] == -4)], [])

    def test_shaderli_ve_shadersiz_ayni_ayar_ikisi_de_kalir(self):
        def k(bas, oyun, fps, ayar="yuksek"):
            return {"video": "v", "bas": bas, "oyun_id": oyun, "cozunurluk": 1080, "ayar": ayar, "olcekleme": "kapali",
                    "olcekleyici": None, "fg": False, "rt": False, "dlss5": False, "fps": fps, "durum": "otomatik"}
        ks = [k(1, -4, 683), k(2, -13, 114), k(3, -13, 100)]
        self.assertEqual([x["bas"] for x in Y.tekillestir(ks)], [1, 2])
        ks = [k(1, -4, 683), k(2, -13, 114, "dusuk")]
        Y.sira_kontrol(ks)
        self.assertEqual({x["durum"] for x in ks}, {"otomatik"}, "ayrı sayfaların ayar sırası karşılaştırılmaz")

    def test_gercek_olcumler_dogru_sayfada(self):
        """Elle doğru sayfaya taşınan ölçümler. Sonradan listeden çıkan ölçüm (yeniden okuma, elle silme) denetlenmez."""
        with open(os.path.join(Y.KLASOR, "olcumler.json"), encoding="utf-8") as f:
            d = {(k["video"], k["bas"]): (k["oyun_id"], k["ayar"]) for k in json.load(f)}
        for a in (("J8YM0oMiF5o", 1226), ("6JdLONjyeC4", 1665), ("ynXgLszi8rY", 742), ("iNoLPCOTbKk", 795),
                  ("eHW2Iru_YjU", 1037), ("5bJpUNQzVtY", 199), ("8mfs0D1DqiY", 441), ("xMXdS3s3hO8", 1127)):
            self.assertEqual(d.get(a, (-13, "yuksek")), (-13, "yuksek"), a)
        for a in (("8mfs0D1DqiY", 28), ("sT9Xoo25d3Q", 44), ("xMXdS3s3hO8", 52), ("6JdLONjyeC4", 426)):
            self.assertEqual(d.get(a, (-4, "yuksek")), (-4, "yuksek"), a)


class KenarYumusatma(unittest.TestCase):
    def test_etiket(self):
        beklenen = {
            "1080p Ultra": ("varsayilan", "kapali"), "1080p Ultra / TAA": ("varsayilan", "kapali"),
            "1080p Ultra / DLAA": ("dlaa", "kapali"), "1080p Ultra FSR Native AA": ("dlaa", "kapali"),
            "1080p Ultra FSR 3.1 Native AA": ("dlaa", "kapali"), "1080p High XeSS Native AA": ("dlaa", "kapali"),
            "1080p Ultra / FXAA": ("fxaa", "kapali"), "1080p Ultra + SMAA": ("fxaa", "kapali"),
            "1080p Ultra FSR Quality": ("varsayilan", "kalite"), "1080p Ultra DLSS Balanced": ("varsayilan", "dengeli"),
        }
        for metin, (kenar, olc) in beklenen.items():
            e = Y.bolum_etiketi(metin)
            self.assertEqual((e["kenar"], e["olcekleme"]), (kenar, olc), metin)
        self.assertTrue(Y.kalibrasyona_yarar(Y.bolum_etiketi("1080p Ultra FSR Native AA")), "Native AA ölçekleme değil")
        for metin in ("1080p Ultra + MSAA", "1080p Ultra 4x SSAA"):
            self.assertIsNone(Y.bolum_etiketi(metin), metin)

    def test_tekillestir_sirasi(self):
        def k(bas, kenar, fps):
            d = {"video": "v", "bas": bas, "cozunurluk": 1080, "ayar": "ultra", "olcekleme": "kapali",
                 "olcekleyici": None, "fg": False, "rt": False, "dlss5": False, "fps": fps}
            if kenar:
                d["kenar"] = kenar
            return d

        def secilen(*kayitlar):
            sonuc = Y.tekillestir(list(kayitlar))
            self.assertEqual(len(sonuc), 1)
            return sonuc[0]["bas"]

        self.assertEqual(secilen(k(1, "fxaa", 90), k(2, "dlaa", 80), k(3, "varsayilan", 70)), 3)
        self.assertEqual(secilen(k(1, "fxaa", 90), k(2, "dlaa", 80)), 2)
        self.assertEqual(secilen(k(1, "fxaa", 90)), 1)
        self.assertEqual(secilen(k(1, "varsayilan", 60), k(2, "varsayilan", 65)), 2, "aynı sınıfta en yüksek FPS")
        self.assertEqual(secilen(k(1, None, 60), k(2, "fxaa", 90)), 1, "kenar alanı olmayan eski kayıt varsayılan")


class Parcalar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        kok = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cls.oyunlar = json.load(open(os.path.join(kok, "yayin", "oyunlar.json"), encoding="utf-8"))
        cls.parcalar = json.load(open(os.path.join(kok, "yayin", "parcalar.json"), encoding="utf-8"))
        cls.esl = Y.Eslestirici(cls.oyunlar, cls.parcalar)

    def plan(self, aciklama_basi, yayin="2026-01-01T00:00:00Z"):
        return Y.video_plani(video("v", aciklama_basi=aciklama_basi, yayin=yayin), KANAL, self.esl, set())

    def test_islemci(self):
        self.assertEqual(self.plan("CPU: AMD Ryzen 5 7600")["cpu"], "AMD Ryzen 5 7600")
        self.assertEqual(self.plan("Test sistemi")["cpu"], Y.KANAL_ISLEMCI[KANAL], "hiç yazmıyorsa varsayılan")
        self.assertEqual(self.plan("Test sistemi", "2024-11-07T00:00:00Z")["cpu"], Y.KANAL_ISLEMCI[KANAL])
        for yayin in ("2024-11-06T23:59:59Z", "2016-12-27T10:00:00Z", None):
            self.assertIsNone(self.plan("Test sistemi", yayin)["cpu"], "9800X3D çıkmadan önceki video")
        p = self.plan("CPU: Ryzen 9 9999XYZ")
        self.assertIsNone(p["cpu"], "yazıyor ama tanınmıyorsa boş kalmalı")
        self.assertEqual(p["cpu_ham"], "Ryzen 9 9999XYZ")

    def test_numaralar_tamam(self):
        c = lambda *n: {"bolumler": [{"bolum": x} for x in n]}
        self.assertTrue(Y.numaralar_tamam(c(0, 1, 2), 3))
        self.assertTrue(Y.numaralar_tamam(c(2, 0, 1), 3))
        self.assertTrue(Y.numaralar_tamam(c("0", "1"), 2))
        for yanlis in (c(1, 2, 3), c(0, 0, 1), c(0, 1), c(0, 1, 2, 3), c(True, 0), c(0.0, 1), c()):
            self.assertFalse(Y.numaralar_tamam(yanlis, 3), yanlis)
        self.assertFalse(Y.numaralar_tamam({"bolumler": [{"okumalar": []}]}, 1))
        self.assertFalse(Y.numaralar_tamam({"bolumler": ["0"]}, 1))

    def test_yaygin_bellek_anahtarlari_eslesir(self):
        """Her YAYGIN_BELLEK anahtarı gpu_basliktan'ın ürettiği bir kart adına (bellek eki atılmış) karşılık gelmeli."""
        bazlar = {re.sub(r" \d+ ?gb$", "", re.sub(r"\s+", " ", re.sub(r"\blaptop\b", " ", Y._parca_normal(g["ad"]))).strip())
                  for g in self.parcalar["gpu"]}
        self.assertFalse([k for k in Y.YAYGIN_BELLEK if k not in bazlar])


class CpuVideolari(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        kok = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cls.oyunlar = json.load(open(os.path.join(kok, "yayin", "oyunlar.json"), encoding="utf-8"))
        cls.parcalar = json.load(open(os.path.join(kok, "yayin", "parcalar.json"), encoding="utf-8"))
        cls.esl = Y.Eslestirici(cls.oyunlar, cls.parcalar)

    def _cpu_video(self, vid="cpu1", bolum_sayisi=2):
        satirlar = [
            "GPU: NVIDIA GeForce RTX 4090",
            "RAM: 32GB DDR5",
            "0:00 Intro",
        ]
        oyun_adlari = ["Cyberpunk 2077", "Red Dead Redemption 2", "Shadow of the Tomb Raider"]
        t = 30
        for i in range(bolum_sayisi):
            ad = oyun_adlari[i % len(oyun_adlari)]
            satirlar.append(f"{t // 60}:{t % 60:02d} {ad}")
            t += 90
        satirlar.append(f"{t // 60}:{t % 60:02d} Average FPS")
        sure = t + 60
        return {
            "id": vid,
            "snippet": {
                "title": "Ryzen 5 3600 vs Ryzen 5 5600 vs Core i5-12400 - 1080p High",
                "description": "\n".join(satirlar),
            },
            "contentDetails": {"duration": f"PT{sure // 60}M{sure % 60}S"},
        }

    def test_cpular_basliktan_ve_gpu_aciklamadan(self):
        cpular = self.esl.cpular_basliktan("Ryzen 5 5600X vs Ryzen 5 5600 vs Intel Core i5-12400F | 1080p")
        self.assertEqual(cpular, ["AMD Ryzen 5 5600X", "AMD Ryzen 5 5600", "Intel Core i5-12400F"])
        self.assertEqual(self.esl.gpu_aciklamadan("Specs:\nGPU: RTX 4090 24GB\nRAM: 32GB"), "RTX 4090")
        self.assertEqual(self.esl.gpu_aciklamadan("Tested with RX 7900 XTX at 1080p"), "RX 7900 XTX")

    def test_cpu_plani_ve_yan_yana_okuma(self):
        v = self._cpu_video("cv1", bolum_sayisi=2)
        p = Y.cpu_video_plani(v, "UC_CPU", self.esl, set())
        self.assertEqual(p["durum"], "oku")
        self.assertEqual(p["gpu"], "RTX 4090")
        self.assertEqual(len(p["cpular"]), 3)
        self.assertEqual(len(p["uygun"]), 2)

        gem = SahteGemini("sahte")
        SahteGemini.cevaplar = [lambda kesitler: {
            "bolumler": [
                {"bolum": i, "paneller": [
                    {"cpu": "Ryzen 5 3600", "okumalar": [{"fps": 95 + i * 5, "low1": 70}] * 5},
                    {"cpu": "Ryzen 5 5600", "okumalar": [{"fps": 120 + i * 5, "low1": 90}] * 5},
                    {"cpu": "Core i5-12400", "okumalar": [{"fps": 125 + i * 5, "low1": 92}] * 5},
                ]}
                for i in range(len(kesitler))
            ]
        }]
        s = Y.cpu_video_oku(gem, p, "UC_CPU", "2026-12-06", self.esl)
        self.assertIsNone(s["hata"])
        self.assertEqual(len(s["kayitlar"]), 6)
        self.assertTrue(all(k["tur"] == "cpu" and k["grup"] == f"cv1:{k['bas']}" for k in s["kayitlar"]))
        # Aynı videodaki çoklu CPU/oyun kayıtları tekillestir ile korunur ve sira_kontrol bozmaz
        Y.sira_kontrol(s["kayitlar"])
        self.assertEqual(len(Y.tekillestir(s["kayitlar"])), 6)
        self.assertTrue(all(k["durum"] == "otomatik" for k in s["kayitlar"]))

    def test_cpu_hedef_ve_kota_payi(self):
        yetersiz = [{"tur": "cpu", "durum": "otomatik", "oyun_id": i, "cpu": "AMD Ryzen 5 5600"} for i in range(1, 30)]
        self.assertFalse(Y.cpu_hedef_doldu_mu(yetersiz))
        yeterli = [{"tur": "cpu", "durum": "onayli", "oyun_id": (i % 10) + 1, "cpu": "AMD Ryzen 5 5600"}
                   for i in range(Y.CPU_HEDEF_OLCUM)]
        self.assertTrue(Y.cpu_hedef_doldu_mu(yeterli))

        with tempfile.TemporaryDirectory() as td:
            yollar = {ad: os.path.join(td, ad + ".json")
                      for ad in ("olcumler", "islenen", "butce", "hatalar", "olcekleme", "ayar")}
            Y._yaz(yollar["butce"], {
                "tarih": Y.kota_gunu(), "saniye": 0,
                "cpu_saniye": Y.CPU_GUNLUK_SANIYE, "cpu_istek": 0,
            })
            SahteYT.sayfalar = [["cv1"]]
            SahteYT.videolar = {"cv1": self._cpu_video("cv1", bolum_sayisi=2)}
            SahteGemini.cevaplar = []
            with mock.patch.object(Y, "KANALLAR", {"UC_CPU": "Test CPU"}), \
                 mock.patch.object(Y, "KANAL_TUR", {"UC_CPU": "cpu"}), \
                 mock.patch.object(Y, "OLCUMLER", yollar["olcumler"]), \
                 mock.patch.object(Y, "AYAR_DOSYA", yollar["ayar"]), \
                 mock.patch.object(Y, "OLCEKLEME", yollar["olcekleme"]), \
                 mock.patch.object(Y, "ISLENEN", yollar["islenen"]), \
                 mock.patch.object(Y, "BUTCE", yollar["butce"]), \
                 mock.patch.object(Y, "HATALAR", yollar["hatalar"]), \
                 mock.patch.object(Y, "ISTENEN", os.path.join(td, "istenen.json")), \
                 mock.patch.object(Y, "POPULER", os.path.join(td, "populer.json")), \
                 mock.patch.object(Y, "ONCELIKLI_KARTLAR", os.path.join(td, "kartlar.json")), \
                 mock.patch.object(Y, "YENI_PARCALAR", os.path.join(td, "yeni_parcalar.json")), \
                 mock.patch.object(Y, "GENIS", os.path.join(td, "genis_arama.json")), \
                 mock.patch.object(Y, "ONCELIKLI", os.path.join(td, "oncelikli.json")), \
                 mock.patch.object(Y, "COK_OYUNLU", os.path.join(td, "cok_oyunlu.json")), \
                 mock.patch.object(Y, "POPULER_EN_AZ", 0), \
                 mock.patch.object(Y, "YouTube", SahteYT), \
                 mock.patch.object(Y, "Gemini", SahteGemini), \
                 mock.patch.dict(os.environ, {"YT_API_KEY": "sahte", "GEMINI_API_KEY": "sahte"}):
                self.assertEqual(gercek_yollar() - YALNIZ_OKUNAN, set(), "gerçek depoya yazılmaz")
                with contextlib.redirect_stdout(io.StringIO()) as out:
                    Y.calistir(adet=3)
            self.assertEqual(SahteGemini.son.istek, 0, "CPU günlük süre payı dolunca istek atılmamalı")
            self.assertIn("Günlük CPU video payı", out.getvalue())


class GpuOnceligi(unittest.TestCase):
    def test_siniflar(self):
        beklenen = {
            "GTX 1060 6GB": "yuksek", "GTX 1650": "yuksek", "GTX 1660 Super": "yuksek", "GTX 1050 Ti Laptop": "yuksek",
            "RTX 2060 12GB": "yuksek", "RTX 3050 Laptop 4GB": "yuksek", "RTX 3060 12GB": "yuksek",
            "RX 580 8GB": "yuksek", "RX 5700 XT": "yuksek", "RX 6600": "yuksek", "Arc A770 16GB": "yuksek",
            "GTX 960 4GB": "normal", "RTX 4060": "normal", "RTX 4070 Laptop": "normal", "RX 7800 XT": "normal",
            "RTX 5070": "dusuk", "RTX 5090": "dusuk", "RTX 5060 Laptop": "dusuk", "RX 9070 XT": "dusuk",
            "GT 1030": None, "RX 480": None, "Radeon 780M": None, None: None, "": None}
        for kart, sinif in beklenen.items():
            self.assertEqual(Y.gpu_sinifi(kart), sinif, kart)

    def test_agirlik_sirasi_ve_cpu_notr(self):
        a = [Y.gpu_agirligi({"gpu": k}) for k in ("GTX 1060 6GB", "RTX 4060", "GT 1030", "RTX 5070")]
        self.assertEqual(a, [3.0, 1.5, 1.0, 0.5])
        self.assertEqual(Y.gpu_agirligi({"tur": "cpu", "gpu": "RTX 5090"}), 1.0)
        self.assertTrue(Y.yeni_nesil_mi({"gpu": "RX 9070 XT"}))
        self.assertFalse(Y.yeni_nesil_mi({"tur": "cpu", "gpu": "RTX 5090"}))

    def test_ozet_satiri(self):
        b = {"yeni_nesil": 3, "gpu_dagilim": {"yuksek": 9, "normal": 4, "dusuk": 3, "cpu": 2}}
        self.assertEqual(Y.gpu_dagilim_satiri(b), "GPU dağılımı bugün: GTX/RTX20-30: 9, RTX40/RX7000: 4, "
                                                  "RTX50/RX9000: 3/3 · CPU videosu (sınırsız): 2")
        self.assertEqual(Y.gpu_dagilim_satiri({}), "GPU dağılımı bugün: GTX/RTX20-30: 0, RTX40/RX7000: 0, "
                                                   "RTX50/RX9000: 0/3")


class DonanimIncelemesi(unittest.TestCase):
    """Donanım inceleme / karşılaştırma videoları otomatik oyun isteği üretmez."""

    @classmethod
    def setUpClass(cls):
        kok = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cls.esl = Y.Eslestirici(Y._oku(os.path.join(kok, "yayin", "oyunlar.json"), []),
                                Y._oku(os.path.join(kok, "yayin", "parcalar.json"), {}))

    def test_inceleme_videolari_istek_uretmez(self):
        for baslik in ('Playing "GeForce 8800 GTX - 20 Years of a Legend" - So Nostalgic! (5090 Gets Rekt)',
                       "RTX 3060 - GeForce 8800 GTX - 20 Years of a Legend",
                       "RTX 5070 Review - Tested in 25 Games",
                       "RX 9070 XT vs RTX 5070 - Hogwarts Legacy Remastered",
                       "Radeon HD 7970 - 14 Years Later - Still Good?"):
            self.assertIsNone(Y.oyun_adi_basliktan(baslik, self.esl), baslik)

    def test_normal_benchmark_istek_uretir(self):
        self.assertEqual(Y.oyun_adi_basliktan("RTX 4060 - Hollow Cathedral - 1080p Low, Medium, High", self.esl),
                         "hollow cathedral")

    def test_haric_oyun_yayina_girmez_ve_tekrar_eklenmez(self):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "motor"))
        import uygulama_verisi
        self.assertIn(4910040, uygulama_verisi.haric_oyunlar())
        self.assertNotIn(4910040, {o["id"] for o in Y._oku(os.path.join(Y.KOK, "yayin", "oyunlar.json"), [])})
        import gunluk
        self.assertIn(4910040, gunluk.bilinen_oyunlar()[0], "günlük iş bilinen sayar, bir daha eklemez")


class LaptopKanali(unittest.TestCase):
    BB = "UCAB89lnjc4d84tWcJ3T01gw"

    @classmethod
    def setUpClass(cls):
        kok = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cls.parcalar = Y._oku(os.path.join(kok, "yayin", "parcalar.json"), {})
        cls.esl = Y.Eslestirici(Y._oku(os.path.join(kok, "yayin", "oyunlar.json"), []), cls.parcalar)

    def plan(self, **k):
        return Y.video_plani(blitzz_video("bb", **k), self.BB, self.esl, set())

    def test_tablo_kartlari_parcalarda_laptop_ve_agirlik(self):
        laptoplar = {g["ad"] for g in self.parcalar["gpu"] if g.get("laptop")}
        for ad, _ in Y.KANAL_LAPTOP[self.BB].values():
            self.assertIn(ad, laptoplar)
        self.assertEqual(Y.gpu_sinifi("RTX 3050 Laptop 4GB"), "yuksek")
        self.assertEqual(Y.gpu_sinifi("RTX 5050 Laptop"), "dusuk")

    def test_iki_kartli_video_bolum_bolum_kart_tgp_ve_1080p(self):
        p = self.plan()
        self.assertEqual(p["durum"], "oku")
        self.assertEqual(p["kartlar"], ["RTX 3050 Laptop 4GB", "RTX 5050 Laptop"])
        self.assertEqual([(b["bas"], b["gpu"], b["tgp"], b["cozunurluk"], b["ayar"]) for b in p["uygun"]],
                         [(15, "RTX 3050 Laptop 4GB", 75, 1080, "dusuk"), (95, "RTX 3050 Laptop 4GB", 75, 1080, "orta"),
                          (260, "RTX 5050 Laptop", 85, 1080, "yuksek"), (340, "RTX 5050 Laptop", 85, 1080, "ultra")])
        self.assertEqual([[b["bas"] for b in g] for g in p["gruplar"]], [[15, 95], [260, 340]],
                         "bir istekte tek kart; yüksek ağırlıklı (3050) önce")
        self.assertEqual(Y.gpu_agirligi(p), 3.0)
        self.assertFalse(Y.yeni_nesil_mi(p), "yalnız 5050 istekleri sınıra girer")

    def test_1920x1080_notu_yoksa_etiketsiz_bolum_okunmaz(self):
        a = blitzz_video("bb")["snippet"]["description"].replace("1920×1080", "native resolution")
        self.assertEqual(self.plan(aciklama=a)["durum"], "bitti")

    def test_basliktaki_tek_kart_ve_aciklamadaki_test_sistemi(self):
        a = "▶️ 0:15 – Low\n▶️ 1:35 – High\nTested at 1920x1080"
        p = self.plan(baslik="Cyberpunk 2077 | RTX 5050 Laptop - Low vs High", aciklama=a, sure=200)
        self.assertEqual({(b["gpu"], b["tgp"]) for b in p["uygun"]}, {("RTX 5050 Laptop", 85)})
        self.assertTrue(Y.yeni_nesil_mi(p))
        p = self.plan(baslik="Cyberpunk 2077 - Low vs High", aciklama=a + "\nSystem: ASUS TUF F15 (RTX 3050 4GB, 75W)",
                      sure=200)
        self.assertEqual({b["gpu"] for b in p["uygun"]}, {"RTX 3050 Laptop 4GB"})

    def test_kart_yoksa_atlanir(self):
        p = self.plan(baslik="Cyberpunk 2077 - Low vs High", aciklama="▶️ 0:15 – Low\n▶️ 1:35 – High\n1920x1080",
                      sure=200)
        self.assertEqual(p["durum"], "atla", "okunabilir bölüm var ama kart yok: atla (eşleştirme düzelirse tekrar)")
        self.assertIn("ekran kartı bulunamadı", p["neden"])


class IntelCoreNormal(unittest.TestCase):
    """"Core" yazılmadan verilen Intel modelleri eşleşir; Ryzen ve "Core" içeren adların sonucu değişmez."""

    @classmethod
    def setUpClass(cls):
        kok = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cls.esl = Y.Eslestirici(json.load(open(os.path.join(kok, "yayin", "oyunlar.json"), encoding="utf-8")),
                                json.load(open(os.path.join(kok, "yayin", "parcalar.json"), encoding="utf-8")))

    def test_yalin_intel_adlari(self):
        beklenen = {
            "i5-11400H": "Intel Core i5-11400H",
            "i5 11400H": "Intel Core i5-11400H",
            "Intel i5-11400H (6C/12T, Turbo 4.5GHz)": "Intel Core i5-11400H",
            "i5 11400H (6 cores 12 threads @4.5GHz Turbo Boost)": "Intel Core i5-11400H",
            "Intel i7-12700H": "Intel Core i7-12700H",
            "i9 13900HX": "Intel Core i9-13900HX",
            "I9-13900HX": "Intel Core i9-13900HX",
        }
        for metin, ad in beklenen.items():
            with self.subTest(metin=metin):
                self.assertEqual(self.esl.cpu_bul(metin), ad)

    def test_ryzen_ve_core_icerenler_degismez(self):
        for metin in ["Intel Core i7-12700K", "Core i5-11400H", "Intel Core i9-13900HX", "Core i5 11400H",
                      "Intel core i3 6100U 2.3GHz", "AMD Ryzen 7 9800X3D", "Ryzen 9 5950X (PBO2 Curve Optimizer)",
                      "Ryzen 5 7535HS", "Intel Core Ultra 7 155H", ""]:
            with self.subTest(metin=metin):
                self.assertEqual(Y.intel_core_ekle(metin), metin, "metin değişmemeli")
                self.assertEqual(self.esl.cpu_bul(metin), self.esl._parca(self.esl.cpu, metin))

    def test_baska_sayilar_dokunulmaz(self):
        for metin in ["16GB 3200Mhz DDR4", "RTX 3050 4GB (75W TGP)", "pi5-11400", "i5-114", "x i5-11400H-y"]:
            with self.subTest(metin=metin):
                self.assertEqual(Y.intel_core_ekle(metin), metin)


class CpuTamamla(unittest.TestCase):
    """İşlemcisi boş ölçümler açıklama yeniden işlenerek doldurulur; tanınmayan ham metin saklanır."""
    BB = "UCAB89lnjc4d84tWcJ3T01gw"

    class SahteYT:
        def __init__(self, aciklamalar, yayin=None):
            self.aciklamalar, self.birim, self.istenen, self.yayin = aciklamalar, 0, [], yayin or {}

        def detaylar(self, ids):
            self.birim += 1
            self.istenen += list(ids)
            return [{"id": i, "snippet": {"description": self.aciklamalar[i],
                                          "publishedAt": self.yayin.get(i, "2026-01-01T00:00:00Z")}}
                    for i in ids if i in self.aciklamalar]

    @classmethod
    def setUpClass(cls):
        kok = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        cls.esl = Y.Eslestirici([], json.load(open(os.path.join(kok, "yayin", "parcalar.json"), encoding="utf-8")))

    def olcum(self, video, bas=10, **ek):
        return {"video": video, "kanal": self.BB, "bas": bas, "oyun_id": 1, "gpu": "RTX 3050 Laptop 4GB",
                "cpu": None, **ek}

    def test_aciklamadan_doldurma_ve_ham_metin(self):
        zw = next(iter(Y.KANAL_ISLEMCI))
        olcumler = [self.olcum("bb"), self.olcum("bb", 20),
                    self.olcum("bilinmez"),
                    self.olcum("bos", kanal=zw),
                    self.olcum("kayitli", cpu_ham="i7 12700H", cpu_denendi="2026-12-01"),
                    self.olcum("silinmis"),
                    self.olcum("dolu", cpu="AMD Ryzen 5 7600"),
                    {**self.olcum("cpuvid"), "tur": "cpu"}]
        olcumler[3]["kanal"] = zw
        yt = self.SahteYT({"bb": "💻 Laptop Specs:\n🔹 CPU: Intel i5-11400H (6C/12T, Turbo 4.5GHz)\n🔹 RAM: 16GB",
                           "bilinmez": "CPU: Intel Pentium Gold 9999X", "bos": "1080p test"})
        s = Y.cpu_tamamla(olcumler, self.esl, yt, bugun="2026-12-17")
        self.assertEqual([k["cpu"] for k in olcumler[:2]], ["Intel Core i5-11400H"] * 2)
        self.assertNotIn("cpu_ham", olcumler[0])
        self.assertNotIn("cpu_denendi", olcumler[0], "dolan ölçümde işaret kalmaz")
        self.assertEqual(olcumler[2]["cpu_denendi"], "2026-12-17")
        self.assertIsNone(olcumler[2]["cpu"])
        self.assertEqual(olcumler[2]["cpu_ham"], "Intel Pentium Gold 9999X")
        self.assertEqual(olcumler[3]["cpu"], self.esl.cpu_bul(Y.KANAL_ISLEMCI[zw]), "açıklamada yoksa kanal işlemcisi")
        self.assertEqual(olcumler[4]["cpu"], "Intel Core i7-12700H", "kayıtlı ham metin yeniden eşleşir")
        self.assertNotIn("cpu_ham", olcumler[5])
        self.assertEqual(olcumler[5]["cpu_denendi"], "2026-12-17", "açıklaması alınamayan video da denendi sayılır")
        self.assertEqual(olcumler[6]["cpu"], "AMD Ryzen 5 7600")
        self.assertNotIn("cpu_ham", olcumler[7], "CPU videosu (tur=cpu) dokunulmaz")
        self.assertEqual(sorted(yt.istenen), ["bb", "bilinmez", "bos", "silinmis"], "denenmiş olan istenmez")
        self.assertEqual((len(s["doldurulan"]), len(s["taninmayan"]), s["kota"]), (4, 2, 1))
        satir = Y.cpu_tamamla_satiri(s)
        self.assertIn("4 ölçüm dolduruldu", satir)
        self.assertIn('bilinmez ("Intel Pentium Gold 9999X")', satir)
        self.assertIn("silinmis (açıklama alınamadı)", satir)
        # Sonraki çalıştırma: denenmiş hiçbir ölçüm API'ye gitmez, tanınmayanlar yeniden raporlanmaz
        yt2 = self.SahteYT({"bilinmez": "CPU: Intel i5-11400H", "silinmis": "CPU: Intel i5-11400H"})
        s2 = Y.cpu_tamamla(olcumler, self.esl, yt2, bugun="2026-12-18")
        self.assertEqual((yt2.istenen, yt2.birim, s2["taninmayan"], s2["doldurulan"]), ([], 0, [], []))
        self.assertIsNone(Y.cpu_tamamla_satiri(s2))
        self.assertEqual(olcumler[2]["cpu_denendi"], "2026-12-17", "işaret tarihi değişmez")
        # Yeni ölçüm eklenince yalnız o sorgulanır
        olcumler.append(self.olcum("yeni"))
        yt3 = self.SahteYT({"yeni": "CPU: i7 12700H"})
        s3 = Y.cpu_tamamla(olcumler, self.esl, yt3)
        self.assertEqual((yt3.istenen, olcumler[-1]["cpu"]), (["yeni"], "Intel Core i7-12700H"))

    def test_kanal_islemcisi_eski_videoya_yazilmaz(self):
        zw = next(iter(Y.KANAL_ISLEMCI))
        olcumler = [self.olcum("eski", kanal=zw), self.olcum("kayitli", kanal=zw, cpu_ham="", cpu_denendi="2026-12-01")]
        Y.cpu_tamamla(olcumler, self.esl, self.SahteYT({"eski": "1080p test"}, {"eski": "2024-11-06T00:00:00Z"}))
        self.assertEqual([k["cpu"] for k in olcumler], [None, None], "tarihi bilinmeyen kayıtlı boş satır da dolmaz")
        self.assertEqual([k["cpu_ham"] for k in olcumler], ["", ""])

    def test_tek_seferlik_islemci_ve_ram_kontrolu(self):
        zw, on = next(iter(Y.KANAL_ISLEMCI)), "AMD Ryzen 7 9800X3D"
        o = lambda v, gpu, ram, cpu=on, **ek: {**self.olcum(v, kanal=zw), "gpu": gpu, "ram": ram, "cpu": cpu, **ek}  # noqa: E731
        olcumler = [o("xeon", "GTX 1060 6GB", 12), o("yeni", "RTX 4060", 32), o("yazili", "RTX 4060", 32),
                    o("silik", "RTX 4060", 32),
                    o("vram", "GTX 1060 6GB", 6, "Intel Core i9-9900KS"), o("gt", "GT 710", 2, "AMD Ryzen 9 5900X"),
                    o("gercek8", "GTX 750 Ti 4GB", 8, "Intel Core i3-6100"),
                    o("gercek4", "GTX 750 Ti 4GB", 4, "Intel Core i3-6100"),
                    o("silik6", "GTX 1660 Super", 6, "Intel Core i9-9900KS"),
                    o("cok", "RTX 4060 Ti 16GB", 16, "Intel Core i9-9900KS")]
        yt = self.SahteYT({"xeon": "Intel Xeon E3 - 1231 V3\n12GB DDR3", "yeni": "test", "yazili": "CPU: Ryzen 7 9800X3D",
                           "vram": "GPU: ROG GTX 1060 6GB\nRAM: Team XTREEM - 16GB (2 x 8GB)",
                           "gt": "Nvidia GT 710 2GB DDR3\nRAM - 32GB DDR4", "gercek4": "Nvidia GTX 750 Ti 2GB\n4GB DDR4 2133MHz"},
                          {"xeon": "2016-12-27T00:00:00Z", "yazili": "2024-11-06T00:00:00Z"})
        s = Y.tek_seferlik_duzeltme(olcumler, yt, {"GTX 1060 6GB": 6, "GT 710": 1, "GTX 750 Ti 4GB": 4,
                                                   "GTX 1660 Super": 6, "RTX 4060 Ti 16GB": 16, "RTX 4060": 8}, "2026-12-25")
        self.assertEqual({k["video"]: (k["cpu"] == on, k["ram"]) for k in olcumler},
                         {"xeon": (False, 12), "yeni": (True, 32), "yazili": (True, 32), "silik": (True, 32),
                          "vram": (False, None), "gt": (False, None), "gercek8": (False, 8), "gercek4": (False, 4),
                          "silik6": (False, None), "cok": (False, 16)})
        self.assertEqual((olcumler[0]["cpu"], olcumler[0]["cpu_ham"], olcumler[0]["cpu_denendi"]), (None, "", "2026-12-25"))
        self.assertEqual(([k["video"] for k in s["cpu"]], [(k["video"], r) for k, r in s["ram"]]),
                         (["xeon"], [("vram", 6), ("gt", 2), ("silik6", 6)]))
        self.assertNotIn("cok", yt.istenen, "8 GB'tan büyük RAM'e bakılmaz")

    def test_anahtarsiz_yalniz_kayitli_ham_metin(self):
        olcumler = [self.olcum("a"), self.olcum("b", cpu_ham="Intel i9-13900HX")]
        s = Y.cpu_tamamla(olcumler, self.esl, None)
        self.assertIsNone(olcumler[0]["cpu"])
        self.assertEqual(olcumler[1]["cpu"], "Intel Core i9-13900HX")
        self.assertEqual(s["kota"], 0)

    def test_taninmayan_islemci_kalibrasyonda_uyari_olur(self):
        import topluluk_kalibrasyon as TK
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import gunluk
        temel = {"kanal": self.BB, "oyun_id": 1091500, "gpu": "RTX 3050 Laptop 4GB", "ram": 16, "cozunurluk": 1080,
                 "ayar": "orta", "olcekleme": "kapali", "fg": False, "rt": False, "dlss5": False, "fps": 41.0,
                 "durum": "otomatik", "model": "gemini-3.8-flash"}
        d = tempfile.mkdtemp()
        olcum, ayar = os.path.join(d, "o.json"), os.path.join(d, "a.json")
        Y._yaz(olcum, [{**temel, "video": "tamam", "bas": 1, "cpu": "Intel Core i5-11400H"},
                       {**temel, "video": "taninmadi", "bas": 2, "cpu": None, "cpu_ham": "Intel Pentium 9999X"},
                       {**temel, "video": "eski", "bas": 3, "cpu": None},
                       {**temel, "video": "silinmis", "bas": 6, "cpu": None, "cpu_denendi": "2026-12-17"},
                       {**temel, "video": "kilit", "bas": 4, "cpu": None, "sinirli": True},
                       {**temel, "video": "bekliyor", "bas": 5, "cpu": None, "durum": "kontrol"}])
        Y._yaz(ayar, {"kalibrasyona_kat": True, "kanallar": {self.BB: {"elle": "dogrulandi", "laptop": True}}})
        kararlar, uyari = {}, []
        gruplar = TK.youtube_gruplari(olcum, ayar, kararlar, uyari)
        self.assertEqual([g["video"] for g in gruplar], ["tamam"])
        self.assertEqual([(u["video"], u["cpu_ham"]) for u in uyari],
                         [("taninmadi", "Intel Pentium 9999X"), ("eski", None), ("silinmis", None)],
                         "yalnız işlemci yüzünden elenenler; FPS kilidi ve elle kontrol bekleyen uyarı değil")
        self.assertEqual(kararlar["taninmadi@2"], "diger")
        cikti = io.StringIO()
        with contextlib.redirect_stdout(cikti):
            satir = gunluk.cpu_uyari_satiri(uyari)
        self.assertIn("işlemcisi tanınmadığı için k'ya girmeyen 3 YouTube ölçümü", satir)
        self.assertIn("silinmis@6 (açıklama alınamadı)", satir)
        self.assertIn('taninmadi@2 ("Intel Pentium 9999X")', satir)
        self.assertIn("eski@3 (ham metin kayıtlı değil)", satir)
        self.assertEqual(cikti.getvalue().count("::warning"), 3)
        self.assertIn("https://youtu.be/taninmadi?t=2", cikti.getvalue())
        self.assertEqual(gunluk.cpu_uyari_satiri([]), "")


class SistemBilgisi(unittest.TestCase):
    def test_oyun_videosunda_kullanilmayan_bilgisayar_okunmaz(self):
        """Ancient Gameplays'in her açıklamasının sonundaki listeler (2026-12-26); video başka bilgisayarda çekilmiş."""
        for baslik in ("My Main PC (used for GPU testing, not gameplays):", "AMD AM5 PC USED for CPU benchmarking:",
                       "INTEL 12th Gen PC USED for CPU testing:"):
            liste = f"{baslik}\n\n      CPU: AMD Ryzen 7 9800X3D (-15 Curve Optimizer)\n      RAM: 32GB DDR5 6000MHz"
            self.assertEqual(Y.sistem_bilgisi("Testing 40 games!\n\n" + liste), (None, None), baslik)
            self.assertEqual(Y.sistem_bilgisi("CPU: Ryzen 5 7600\nRAM: 16GB DDR5\n\n" + liste), ("Ryzen 5 7600", 16), baslik)
        self.assertEqual(Y.sistem_bilgisi("Mini PC used: GMKtec K11\nCPU: Ryzen 9 8945HS"), ("Ryzen 9 8945HS", None))

    def test_cpu_z_basligi_islemci_satiri_degil(self):
        """T6vKgiXzAAo: "0:00 - CPU-Z - GPU-Z - System Specs" bölüm başlığı okunuyordu; asıl satır sonra gelir."""
        a = ("0:00 - CPU-Z - GPU-Z - System Specs\n1:12 - Cyberpunk 2077\n\nSystem Specs:\n"
             "CPU: Ryzen 9 5950X (PBO2 Curve Optimizer -15 All Cores)\n"
             "CPU Cooler: Corsair H150i PRO -  https://amzn.to/x\nRAM: 32GB DDR4 3600")
        self.assertEqual(Y.sistem_bilgisi(a), ("Ryzen 9 5950X (PBO2 Curve Optimizer -15 All Cores)", 32))
        for satir, beklenen in [("CPU - Z results", None), ("cpu-z: 1.02", None), ("CPU – Z", None),
                                ("CPU - Intel i5-11400H", "Intel i5-11400H"), ("Processor: Ryzen 7 5800H", "Ryzen 7 5800H"),
                                ("🔹 CPU: Intel i5-11400H (6C/12T)", "Intel i5-11400H (6C/12T)"),
                                ("•CPU : i5 11400H (6 cores)", "i5 11400H (6 cores)"),
                                ("CPU: Zen 4 Ryzen 7 7800X3D", "Zen 4 Ryzen 7 7800X3D")]:
            with self.subTest(satir=satir):
                self.assertEqual(Y.sistem_bilgisi(satir)[0], beklenen)

    def test_ram_ekran_kartinin_bellegiyle_karismaz(self):
        for aciklama, beklenen in [
                ("GPU: ASUS ROG STRIX GeForce GTX 1060 6GB\nRAM: Team T-Force XTREEM - 16GB (2 x 8GB) 4133MHz CL18", 16),
                ("RE Village tested on the GT 710 2GB DDR3 at 1920x1080\n◾️ Nvidia GT 710 2GB DDR3 - Asus SL\n"
                 "◾️ RAM - 32GB DDR4 3200MHz (4x8GB CL14)", 32),
                ("◾️ Nvidia GeForce GT 730 2GB DDR3 - Asus Silent\n◽️ 16GB DDR4 3200MHz (2x8GB)", 16),
                ("GPU: XFX RX 5700 8GB GDDR6 DD Ultra\nMemory: 16GB (2 x 8GB) 3600MHz CL14 - https://amzn.to/x", 16),
                ("Nvidia GTX 750 Ti 2GB\n8GB DDR4 2133MHz\nSeagate 1TB HDD", 8),
                ("◾️ RAM: 8GB DDR3L 1600MHz Dual Channel (2x4gb)", 8),
                ("🔹 GPU: RTX 3050 4GB VRAM (75W TGP)\n🔹 RAM: 16GB 3200Mhz DDR4 (2x8GB)", 16),
                ("◽️ 16GB DDR4 3200MHz (Dual Channel / 2GB reserved for VRAM)", 16),
                ("◽️ 16GB (4x4GB) DDR4 2133MHz", 16),
                ("CPU: Ryzen 5 3600\nRAM: G.SKILL - 16GB (2 x 8GB)\n- System Specs - (Recording/Streaming/Editing PC)\n"
                 "CPU: R9 3900X\nRAM: 32GB (4 x 8GB) 3200MHz", 16),      # yalnız test bilgisayarı
                ("TEST PC 1\nRAM - 16GB DDR4\nTEST PC 2\nRAM - 32GB DDR5", None),       # hangisi belli değil
                ("Nvidia GT 710 2GB DDR3 - Asus SL", None), ("GPU: SAPPHIRE Radeon RX 5500 XT - 8GB GDDR6", None),
                ("GTX 1650 + i5 + 16GB DDR4", None),       # kart satırındaki GB sayılmaz
                ("Video Memory Scale = 1.0\nVideo Memory: 8GB\nVideo RAM: 8 GB", None), ("SSD 512GB", None), ("", None)]:
            with self.subTest(aciklama=aciklama):
                self.assertEqual(Y.sistem_bilgisi(aciklama)[1], beklenen)


class YouTubeGeciciHata(unittest.TestCase):
    """Uzun arşiv gezmesinde tek bir geçici YouTube hatası çalıştırmayı düşürmez."""
    def gez(self, hatalar, kod=500):
        """hatalar: {sayfa: kaç kez hata}. Dönüş: (gezilen sayfalar, kota birimi, bekleme sayısı)."""
        kalan = dict(hatalar)

        def istek(adres, **_):
            p = urllib.parse.parse_qs(urllib.parse.urlparse(adres).query)
            i = int(p.get("pageToken", ["0"])[0])
            if kalan.get(i):
                kalan[i] -= 1
                raise urllib.error.HTTPError("https://x", kod, "hata", {}, None)
            return {"items": [{"contentDetails": {"videoId": f"v{i}"}}], **({"nextPageToken": str(i + 1)} if i < 4 else {})}
        yt = Y.YouTube("anahtar")
        with mock.patch.object(Y, "_istek", istek), mock.patch.object(Y.time, "sleep") as bekle, \
                contextlib.redirect_stdout(io.StringIO()):
            return [s[0] for s in yt.yuklemeler("UCx")], yt.birim, bekle.call_count

    def test_gecici_hata_yeniden_denenir(self):
        self.assertEqual(self.gez({2: 2}), (["v0", "v1", "v2", "v3", "v4"], 7, 2))

    def test_kalici_sunucu_hatasinda_o_kanal_o_sayfada_biter(self):
        self.assertEqual(self.gez({2: 99})[0], ["v0", "v1"])

    def test_ilk_sayfa_ve_kota_hatasi_gizlenmez(self):
        for hatalar, kod in (({0: 99}, 500), ({2: 99}, 403)):
            with self.assertRaises(urllib.error.HTTPError):
                self.gez(hatalar, kod)


class CokOyunlu(unittest.TestCase):
    """Bir kartla birçok oyun deneyen videolar: bölüm = oyun adı, ayar ekrandaki etikette."""
    OYUNLAR = ORNEK_OYUNLAR + [
        {"id": 359550, "ad": "Tom Clancy's Rainbow Six Siege", "takma": ["r6", "rainbow six", "siege"], "sira": 20},
        {"id": 578080, "ad": "PUBG: BATTLEGROUNDS", "takma": ["pubg"], "sira": 21},
        {"id": 1938090, "ad": "Call of Duty: Warzone", "takma": ["cod", "call of duty", "warzone", "wz"], "sira": 22},
        {"id": -2, "ad": "League of Legends", "takma": ["lol", "league"], "sira": 23},
        {"id": -4, "ad": "Minecraft: Java Edition", "takma": ["minecraft"], "sira": 24},
        {"id": 1593500, "ad": "God of War", "takma": [], "sira": 25},
        {"id": Y.GTA5_ENHANCED, "ad": "Grand Theft Auto V Enhanced", "takma": ["gta 5"], "sira": 26},
        {"id": Y.GTA5_LEGACY, "ad": "Grand Theft Auto V Legacy", "takma": [], "sira": 27}]
    PARCALAR = {"gpu": ORNEK_PARCALAR["gpu"] + [
        {"ad": a, "vram": v, "laptop": "Laptop" in a, "dahili": not v} for a, v in (
            ("RTX 3050 Laptop 6GB", 6), ("RTX 5070 Laptop", 8), ("RTX 4080 Super", 16), ("GTX Titan Xp", 12),
            ("Radeon 780M", 0), ("Radeon Vega 8", 0), ("Arc Graphics (Core Ultra)", 0), ("Arc 140T", 0), ("UHD 620", 0))],
        "cpu": ORNEK_PARCALAR["cpu"] + [{"ad": "AMD Ryzen 7 8700G", "laptop": False}]
        + [{"ad": a, "laptop": True} for a in ("Intel Core i7-12700H", "AMD Ryzen 7 8745HS")]}
    BOLUMLER = "\n0:00 Intro\n1:00 Dota 2\n2:00 Cyberpunk 2077\n3:00 Valheim\n4:00 Conclusion"

    @classmethod
    def setUpClass(cls):
        cls.esl = Y.Eslestirici(cls.OYUNLAR, cls.PARCALAR)

    def plan(self, baslik, aciklama=None, kanal=KANAL, yayin="2026-06-01T10:00:00Z", olculen=(), depo=None):
        v = {"id": "v", "snippet": {"title": baslik, "publishedAt": yayin,
                                    "description": self.BOLUMLER if aciklama is None else aciklama},
             "contentDetails": {"duration": "PT5M"}}
        return Y.cok_oyunlu_plan(v, kanal, self.esl, set(olculen), depo or {})

    # ---- etiket
    def test_etiket_1080p_ve_on_ayar(self):
        for metin, ayar in (("1080p Ultra", "ultra"), ("1080P MAX", "ultra"), ("1080p Very High", "ultra"), ("1080p Epic", "ultra"),
                            ("1080p High", "yuksek"), ("1080p Medium", "orta"), ("1080p Lowest", "dusuk"),
                            ("1080p Very Low Settings", "dusuk"), ("1920x1080 High", "yuksek"), ("1920x1080 | Max", "ultra"), ("1920x1080 | Extr.", "ultra"),
                            ("1080p Low / 100% RS", "dusuk"),
                            ("1080p Ultra | TAA", "ultra"), ("1080p High Preset, DX12", "yuksek")):
            e, neden = Y.ekran_etiketi(metin)
            self.assertIsNone(neden, metin)
            self.assertEqual((e["cozunurluk"], e["ayar"], e["olcekleme"]), (1080, ayar, "kapali"), metin)

    def test_etiket_kullanilmayanlar(self):
        for metin in ("720p Low", "1440p Ultra", "4K Ultra", "800x450 Lowest", "480p Lowest", "Ultra", "1080p", "1080p Potato",
                      "1080p Lowest / 50% RS", "1080p Ultra / DLSS Q", "1080p Ultra + FSR 4 Quality", "1080p High / XeSS",
                      "1080p Ultra TSR 67%", "1080p High TAAU", "1080p Ultra / FG", "1080p Ultra MFG 4X", "1080p Ultra AFMF2",
                      "1080p Ultra RT", "1080p Ultra Ray Tracing", "1080p Ultra DLSS 5", "1080p Ultra 4x MSAA",
                      "1080p Custom", "1080p Low / High Textures", "1080p Competitive Low", "1080p Ultra / Medium Shadows",
                      "1080p High / Medium", "720p Low / 1080p Low", "1080p Ultra ???abc", "1080p Ultra / Capped 60", ""):
            self.assertIsNone(Y.ekran_etiketi(metin)[0], metin)
            self.assertTrue(Y.ekran_etiketi(metin)[1], metin)

    def test_etiket_bolum_boyunca_ayni_olmali_etiketsiz_an_sayilmaz(self):
        o = lambda *e: [{"fps": 60 + i, "etiket": x, "genislik": 100} for i, x in enumerate(e)]  # noqa: E731
        e, okumalar, metin = Y.etiketli_okuma(o("1080p Ultra", "1080P ULTRA", None, "1080p Max", "1080p Ultra"))
        self.assertEqual((e["ayar"], [x["fps"] for x in okumalar], metin), ("ultra", [60, 61, 63, 64], "1080p Ultra"))
        for okumalar in (o("1080p Ultra", "1080p Ultra", None, None, None), o(*[None] * 5), [], ["bozuk", None],
                         o("1080p Ultra", "1080p Ultra", "1080p Ultra", "1080p Ultra / DLSS Q", "1080p Ultra / DLSS Q"),
                         o("1080p Ultra", "1080p Ultra", "1080p High", "1080p Ultra", "1080p Ultra"),
                         [{"fps": 60, "etiket": 1080, "genislik": 100}] * 5):
            e, kalan, neden = Y.etiketli_okuma(okumalar)
            self.assertEqual((e, kalan), (None, []), okumalar)
            self.assertTrue(neden)

    def test_bolum_adindaki_ayar_etiketle_celisirse_okunmaz(self):
        """"Counter Strike 2 (Low)": ekranda başka ayar yazıyorsa hangisinin doğru olduğu bilinmez."""
        o = [{"fps": 60, "etiket": "1080p Ultra", "genislik": 100}] * 5
        self.assertEqual(Y.etiketli_okuma(o, "ultra")[0]["ayar"], "ultra")
        self.assertEqual(Y.etiketli_okuma(o, "dusuk")[:2], (None, []))
        p = self.plan("RTX 3060 in 2026", "0:00 Dota 2 (Low)\n1:00 Cyberpunk 2077 (Max)\n2:00 Valheim")
        self.assertEqual([x["gruplar"][0][0]["ad_ayar"] for x in p["planlar"]], ["dusuk", "ultra", None])

    def test_kucuk_pencerede_gosterilen_oyun_okunmaz(self):
        """lf6dj9OYKE4 ve s0oM6B0xkWY'nin kapanış konuşmasında Dota 2 küçük pencerede: ekranda 224 ve 128 FPS yazıyor, Lite
        tutarlı biçimde 71 ve 68 okudu, genişliğe %66 ve %57 dedi (2026-12-26). Oyunun ekranı doldurmadığı ya da bunun
        bilinmediği an sayılmaz. Köşedeki kamera görüntüsü engel değildir (genişlik %100)."""
        o = lambda *t: [{"fps": 71, "etiket": "1080p Max", "genislik": x} for x in t]  # noqa: E731
        for okumalar in (o(*[66] * 5), o(*[None] * 5), o(*[True] * 5), o(*["100"] * 5), o(100, 100, 57, 57, 57), [{"fps": 71, "etiket": "1080p Max"}] * 5):
            self.assertEqual(Y.etiketli_okuma(okumalar), (None, [], "oyun küçük pencerede"))
        self.assertEqual(len(Y.etiketli_okuma(o(100, 100, 98.5, 66))[1]), 3)

    def test_etiketin_ustundeki_oyun_logosu_atilir_baska_oyununki_okunmaz(self):
        """zWORMz'da etiketin üstünde oyunun logosu var; Gemini ikisini birlikte yazabiliyor. Başka oyunun logosu varsa okuma
        sonraki bölüme taşmıştır."""
        o = lambda e: [{"fps": 60, "etiket": e, "genislik": 100}] * 5  # noqa: E731
        for metin, ad in (("PUBG\n1080p High", "PUBG & Conclusion"), ("COUNTER STRIKE 2 1080p High", "Counter Strike 2"),
                          ("Dota 2\n1920x1080 High", "Dota 2 (High)"), ("1080p High", "PUBG")):
            self.assertEqual((Y.etiketli_okuma(o(metin), None, ad)[0] or {}).get("ayar"), "yuksek", metin)
        for metin, ad in (("OBLIVION 1080p High", "Counter Strike 2"), ("PUBG 720p High", "PUBG"), ("PUBG 1080p", "PUBG"),
                          ("PUBG 1080p High / DLSS Q", "PUBG"), ("PUBG\n1080p High", None)):
            self.assertIsNone(Y.etiketli_okuma(o(metin), None, ad)[0], metin)
        karisik = o("PUBG 1080p High")[:4] + [{"fps": 74, "etiket": "OBLIVION 1080p High", "genislik": 100}]
        self.assertIsNone(Y.etiketli_okuma(karisik, None, "PUBG")[0])

    # ---- bölüm adı
    def test_bolum_adindaki_oyun(self):
        for ad, oyun in (("Dota 2", 570), ("DOTA 2 & Conclusion", 570), ("Conclusion & PUBG", 578080), ("Conclusion + Valheim", 892970),
                         ("Rainbow 6 Siege", 359550), ("Conclusion & Rainbow 6 Siege", 359550), ("Rainbow Six Siege X", 359550),
                         ('Call Of Duty Warzone "3"', 1938090), ("COD Warzone (3)", 1938090), ("Counter Strike 2 (Low)", 730),
                         ("Conclusion & Valorant Gameplay", -1)):
            self.assertEqual(Y.bolum_adindaki_oyun(ad, self.esl, "2026-06-01")[:2], (oyun, None), ad)

    def test_bolum_adinda_baska_oyun_mod_ya_da_teknik_varsa_okunmaz(self):
        """"Ragnarok" listedeki addan ("Ragnarök") başka yazılır: ilk oyuna ("God of War") yazılmamalı."""
        for ad in ("God Of War Ragnarok", "League Of Legends: Wild Rift", "Valheim VR", "GTA 5 Enhanced with NVE", "Cyberpunk 2077 (FSR4)",
                   "Cyberpunk 2077 / FSR FG", "Cyberpunk 2077 (RT)", "Cyberpunk 2077 AFMF Off", "Dota 2 & Cyberpunk 2077",
                   "Valheim (Mod)", "Dota 2 / 1440p Ultra", "Minecraft"):
            self.assertTrue(Y.bolum_adindaki_oyun(ad, self.esl, "2026-06-01")[1], ad)
        self.assertEqual(Y.bolum_adindaki_oyun("Intro, Specs, Stuff", self.esl, "2026-06-01")[0], None)

    def test_gta5_surumu_belirsiz_bolum_okunmaz(self):
        for ad, yayin, beklenen in (("GTA 5", "2024-01-01", Y.GTA5_LEGACY), ("GTA 5 (Legacy)", "2026-01-01", Y.GTA5_LEGACY),
                                    ("GTA 5 Enhanced", "2026-01-01", Y.GTA5_ENHANCED)):
            self.assertEqual(Y.bolum_adindaki_oyun(ad, self.esl, yayin, "RTX 3060 12GB")[:2], (beklenen, None), ad)
        self.assertEqual(Y.bolum_adindaki_oyun("GTA 5", self.esl, "2026-01-01", "RTX 3060 12GB")[1], Y.SURUM_BELIRSIZ)

    # ---- kart ve işlemci
    def test_kart_basliktan_ya_da_ozellik_satirindan(self):
        for baslik, satirlar, kart, watt in (
                ("RTX 3060 in 2026", "", "RTX 3060 12GB", None),
                ("RTX 3050 Laptop GPU - 18 Games", "◾️ Nvidia GeForce RTX 3050 4GB Laptop GPU - Balance Mode (up to 95W)\n"
                 "🟢 RTX 3050 Laptop Playlist - Soon", "RTX 3050 Laptop 4GB", 95),
                ("Gaming on a Laptop with the RTX 4060!", "◾️ Nvidia GeForce RTX 4060 8GB Laptop GPU", "RTX 4060 Laptop", None),
                ("Small PC (RTX 5070 + 9955HX3D)", "a RTX 5070 Desktop, not a laptop\n◾️ Nvidia GeForce RTX 5070 12GB", "RTX 5070", None),
                ("RTX 5070 Ti 16GB - Review", "◾️ Nvidia GeForce RTX 5070Ti 16GB", "RTX 5070 Ti", None),
                ('TITAN Xp - The Fastest "GTX" Card', "◾️ Nvidia GeForce GTX TITAN Xp 12GB", "GTX Titan Xp", None),
                ("The Radeon 780M in 2026", "◽️ AMD Ryzen 7 8745HS 65W\n◾️ AMD Radeon 780M - 8GB dedicated to VRAM", "Radeon 780M", None),
                ("Tiny PC", "◽️ Intel Core Ultra 9 285H\n◾️ Intel Arc Graphics 140T", "Arc 140T", None),
                ("Tiny PC", "◽️ Intel Core Ultra 9 285H\n◾️ RAM - 32GB", None, None),
                ("RTX 3060 and RTX 4060 in 20 Games", "", None, None),
                ("RTX 5080 Review", "◾️ RTX 5080 16GB\n◾️ Compared to RTX 4080 Super 16GB", None, None),
                ("RTX 3060 Review", "◾️ Nvidia GeForce RTX 4060 8GB", None, None),
                ("Smartphone gaming", "GPU - Mali G57", None, None)):
            self.assertEqual(Y.cok_oyunlu_kart(baslik, satirlar, self.esl), (kart, watt), (baslik, satirlar))

    def test_kartla_uyusmayan_islemci_yazilmaz(self):
        """Ancient Gameplays'in her açıklamasında masaüstü test bilgisayarı yazar; Radeon 8060S / 780M videosunda da."""
        masaustu = "CPU: AMD Ryzen 7 9800X3D\nRAM: 16GB DDR5 6000" + self.BOLUMLER
        for baslik, aciklama, cpu, ham, ram in (
                ("Radeon 780M - 50 GAMES at 1080P", masaustu, None, "", None),
                ("Radeon 780M (Ryzen 7 8700G) - 50 GAMES at 1080P", masaustu, "AMD Ryzen 7 8700G", "AMD Ryzen 7 8700G", None),
                ("RTX 4060 Laptop - 50 GAMES at 1080P", masaustu, None, "", None),
                ("Arc 140T - 50 GAMES at 1080P", masaustu, None, "", None),
                ("UHD 620 - 50 GAMES at 1080P", "CPU: Intel Core i5-12400\nRAM: 16GB" + self.BOLUMLER, "Intel Core i5-12400",
                 "Intel Core i5-12400", 16),
                ("RTX 3060 - 50 GAMES at 1080P", masaustu, "AMD Ryzen 7 9800X3D", "AMD Ryzen 7 9800X3D", 16)):
            p = self.plan(baslik, aciklama)
            self.assertEqual((p["cpu"], p["cpu_ham"], p["ram"]), (cpu, ham, ram), baslik)

    def test_cizgi_satiri_kilitlemez(self):
        """Açıklamalardaki "-----" ayraçları: desen iç içe tekrarlıyken süre her karakterde ikiye katlanıyordu."""
        basla = time.monotonic()
        self.assertEqual(Y.cok_oyunlu_kart("RTX 3060", "-" * 24 + "x\n" + "\u2501 " * 12 + "x", self.esl), ("RTX 3060 12GB", None))
        self.assertLess(time.monotonic() - basla, 0.5)

    def test_kanalin_inceleme_basligindan_oyun_istegi_acilmaz(self):
        self.assertIn("UClxgKTFDjv90AQ_MYWiB1PA", Y.ISTEK_ACMAYAN)

    def test_islemci_varsayilan_yazilmaz(self):
        """Mini bilgisayar / laptop videosunda kanalın masaüstü işlemcisi yazılmamalı."""
        kart = "◾️ Nvidia GeForce RTX 4060 Laptop GPU\n"
        for satir, cpu in (("◽️ Intel Core i7 12700H - Turbo mode (65W)", "Intel Core i7-12700H"), ("◽️ AMD Ryzen 7 8745HS 65W", "AMD Ryzen 7 8745HS"),
                           ("◽️ Intel Core 7 230H", None), ("", None)):
            p = self.plan("RTX 4060 Laptop - 18 Games", kart + satir + self.BOLUMLER)
            self.assertEqual({x["cpu"] for x in p["planlar"]}, {cpu}, satir)
            self.assertIn(p["cpu_ham"], satir)
            self.assertEqual(bool(p["cpu_ham"]), bool(satir), "listede olmayan işlemcinin adı da kayda geçer (cpu_ham)")

    # ---- plan
    def test_oyun_basina_kismi_plan(self):
        p = self.plan("RTX 3060 in 2026 - 3 Games")
        self.assertEqual(p["durum"], "oku")
        self.assertEqual([(x["oyun_id"], x["gpu"], x["kismi"], x["tahmini"], [[b["bas"] for b in g] for g in x["gruplar"]])
                          for x in p["planlar"]],
                         [(570, "RTX 3060 12GB", True, 55, [[60]]), (1091500, "RTX 3060 12GB", True, 55, [[120]]),
                          (892970, "RTX 3060 12GB", True, 55, [[180]])])

    def test_olculen_ve_elenen_bolum_planlanmaz_hepsi_bitince_video_biter(self):
        p = self.plan("RTX 3060 in 2026", olculen={("v", 60)}, depo={"v": {"120": "1080p değil"}})
        self.assertEqual([x["oyun_id"] for x in p["planlar"]], [892970])
        self.assertEqual(self.plan("RTX 3060 in 2026", olculen={("v", 60), ("v", 180)}, depo={"v": {"120": "x"}})["durum"], "bitti")

    def test_ayari_bolum_adinda_yazan_bolum_etiket_beklemez(self):
        p = self.plan("RTX 3060 in 2026", "0:00 Dota 2 1080p Ultra\n1:00 Cyberpunk 2077 1440p High\n2:00 Valheim - 1080p Low\n"
                      "3:00 Terraria (Low)\n4:00 Rocket League 1080p High DLSS Quality")
        self.assertEqual([(x["oyun_id"], x["gruplar"][0][0].get("ayar"), x["gruplar"][0][0].get("etiket_oku", False)) for x in p["planlar"]],
                         [(570, "ultra", False), (892970, "dusuk", False), (105600, None, True)])

    def test_okunmayacak_cok_oyunlu_videolar(self):
        for baslik, durum in (("RTX 3060 - Gameplay Review at 1440p!", "bitti"), ("RTX 3060 - DLSS 4.5 vs 4.0", "bitti"),
                              ("Mini PC + RTX 3060 eGPU Dock", "bitti"), ("Is AFMF 2 Worth Using with a RTX 3060?", "bitti"),
                              ("I Tried GeForce NOW (RTX 5080)", "bitti"), ("VR Gaming on the RTX 3060", "bitti"),
                              ("RTX 3060 SLI - Dual GPU", "bitti"), ("FSR 4.1 on the RTX 3060 Tested at 1080p!", "bitti"), ("Dynamic Frame Generation - RTX 3060", "bitti"),
                              ("RTX 3060 - 65 GAMES at 1080P | Ray Tracing, FSR4, Frame Generation & More!", "oku"),
                              ("Gaming on MediaTek Dimensity 7300", "atla")):
            self.assertEqual(self.plan(baslik)["durum"], durum, baslik)

    def test_tek_oyunlu_video_cok_oyunlu_sayilmaz(self):
        self.assertIsNone(self.plan("RTX 3060 | Cyberpunk 2077", "0:00 1080p Low\n1:00 1080p High\n2:00 1440p Ultra"))
        self.assertIsNone(self.plan("RTX 3060", "0:00 Dota 2\n1:00 Valheim\n2:00 Conclusion"), "en az 3 farklı oyun")

    def test_video_plani_cok_oyunlu_videoyu_bitti_saymaz(self):
        """Eskiden "bitti" sayılıp islenen2.json'a giriyordu; adı başlıkta geçen oyuna da yazılmaz."""
        for baslik in ("RTX 3060 in 2026 - 20 Games", "RTX 3060 - Better than Valheim?"):
            v = video_bolumlu("v", [(60, "Dota 2"), (160, "Cyberpunk 2077 1080p Low"), (260, "Terraria")], 360, baslik=baslik)
            p = Y.video_plani(v, KANAL, self.esl, set())
            self.assertEqual((p["durum"], p["cok_oyunlu"], p["gruplar"]), ("atla", True, []), baslik)

    def test_geri_alma_deneme_okumasi_olan_videoyu_atlamaz(self):
        """Çok oyunlu okumadan gelen ölçüm (deneme dahil) videonun kalan bölümlerini kapatmaz; eski usul ölçülmüş video kalır."""
        v = {"id": "", "snippet": {"title": "RTX 3060 in 2026", "publishedAt": "2026-10-01T00:00:00Z",
                                   "description": "0:00 Dota 2\n1:00 Cyberpunk 2077\n2:00 Valheim"}, "contentDetails": {"duration": "PT3M"}}
        yt = mock.Mock(detaylar=lambda ids: [{**v, "id": i} for i in ids])
        islenen = {"deneme", "eski", "olcumsuz"}
        olcumler = [{"video": "deneme", "cok_oyunlu": True, "deneme": True}, {"video": "eski"}]
        self.assertEqual((Y.cok_oyunlu_geri_al(islenen, olcumler, yt, self.esl), islenen), (2, {"eski"}))

    # ---- bölümler arası kontroller
    def test_farkli_oyunlar_birbiriyle_karsilastirilmaz(self):
        """Kilit ve ayar sırası kontrolü tek oyunun bölümleri içindir: Dota 2 Düşük 59 + Valheim Yüksek 61 kilit değildir."""
        def k(bas, oyun, ayar, fps):
            return {"video": "v", "bas": bas, "oyun_id": oyun, "ayar": ayar, "fps": fps, "cozunurluk": 1080, "olcekleme": "kapali",
                    "fg": False, "durum": "otomatik"}
        kayitlar = [k(0, 570, "dusuk", 59.0), k(60, 892970, "yuksek", 61.0), k(120, 730, "ultra", 240.0)]
        Y.sira_kontrol(kayitlar)
        self.assertEqual([(x["durum"], x.get("sinirli"), x.get("not")) for x in kayitlar], [("otomatik", None, None)] * 3)
        ayni = [k(0, 570, "dusuk", 59.0), k(60, 570, "yuksek", 61.0)]
        self.assertEqual(Y.kismi_kilit_isaretle(ayni), 2)

    def test_oyunu_basliktan_duzelten_komut_cok_oyunlu_kayda_dokunmaz(self):
        yt = mock.Mock(birim=0)
        yt.detaylar = lambda ids: [{"id": i, "snippet": {"title": "RTX 3060 - Better than Valheim?", "description": ""}} for i in ids]
        k = {"video": "v", "bas": 60, "oyun_id": 570, "gpu": "RTX 3060 12GB", "ayar": "dusuk", "durum": "otomatik", "ram": 16}
        kayitlar = [{**k, "cok_oyunlu": True}, {**k, "video": "tek"}]
        Y.oyun_ram_duzelt(kayitlar, yt, self.esl)
        self.assertEqual([x["oyun_id"] for x in kayitlar], [570, 892970])

    # ---- deneme kayıtları
    def test_deneme_kaydi_yeniden_okunup_onaylanmaz(self):
        k = {"video": "a", "kanal": Y.TK.REFERANS_KANAL, "bas": 1, "oyun_id": 1, "gpu": "X", "ayar": "orta", "cozunurluk": 1080, "fps": 60.0,
             "durum": "kontrol", "tarih": "2026-12-26", "model": Y.OKUYUCU_MODEL, "kesit": [6, 100]}
        self.assertEqual(Y.yeniden_okunacaklar([k]), [k])
        self.assertEqual(Y.yeniden_okunacaklar([{**k, "deneme": True}]), [])
        self.assertEqual(Y.yalniz_kontrol_kayitlari([{**k, "deneme": True}]), set())

    # ---- gerçek ayarlar (kullanıcı kararı, 2026-12-26)
    def test_gercek_kanal_ayarlari(self):
        ayar = Y._oku(os.path.join(GERCEK_KOK, "data", "youtube", "ayar.json"), {})
        self.assertEqual(Y.KANALLAR["UClxgKTFDjv90AQ_MYWiB1PA"], "Ancient Gameplays")
        self.assertEqual(ayar["kanallar"]["UCueyCLPsCxjk1ZwtAmu6Gvw"]["elle"], "kontrol", "Testing Games")
        self.assertIn("UCueyCLPsCxjk1ZwtAmu6Gvw", ayar["_elle_notlar"])
        self.assertIn("UCueyCLPsCxjk1ZwtAmu6Gvw", Y.durdurulan_kanallar(os.path.join(GERCEK_KOK, "data", "youtube", "ayar.json")))


def o_(*fps, avg=None, oynanis=True, low1=None):
    """Yeni istemin okumaları: avg tek değer ya da okuma başına liste."""
    avg = avg if isinstance(avg, (list, tuple)) else [avg] * len(fps)
    return [{"t": 10 * i, "oynanis": oynanis, "fps": f, "avg": a, "low1": low1} for i, (f, a) in enumerate(zip(fps, avg))]


class OkumaKalitesi(unittest.TestCase):
    """2026-12-26 okuma testi (12 bölüm, ekrandan doğrulandı): bölüm başındaki 28-52 sn menü, ekrandaki AVG satırı."""
    ZW, BB = Y.TK.REFERANS_KANAL, "UCAB89lnjc4d84tWcJ3T01gw"

    # ---- kesitin başlangıcı
    def test_uzun_bolumde_kesit_menuden_sonra_baslar(self):
        self.assertEqual(Y.kesit({"bas": 47, "son": 211}), (102, 211), "GTA V: menü 52 sn sürüyor")
        self.assertEqual(Y.kesit({"bas": 0, "son": 600}), (55, 55 + Y.BOLUM_EN_FAZLA))
        self.assertEqual(Y.kesit({"bas": 34, "son": 150}), (89, 150), "Rust: 116 sn'lik bölüm, menü 45 sn")

    def test_kisa_bolum_kaybolmaz(self):
        self.assertEqual(Y.kesit({"bas": 596, "son": 686}), (626, 686), "90 sn: son 60 sn okunur")
        self.assertEqual(Y.kesit({"bas": 937, "son": 1002}), (942, 1002))
        self.assertEqual(Y.kesit({"bas": 100, "son": 130}), (105, 130))
        for sure in range(Y.EN_KISA_BOLUM, 400):
            b, s = Y.kesit({"bas": 0, "son": sure})
            self.assertGreaterEqual(s - b, min(sure - 5, 60), sure)

    def test_menusuz_bolum_ve_saklanan_kesit_oldugu_gibi(self):
        self.assertEqual(Y.kesit({"bas": 0, "son": 600, "menusuz": True}), (5, 125))
        self.assertEqual(Y.kesit({"kesit": [35, 155]}), (35, 155))

    def test_kendi_kurali_olan_kanalin_kesiti_degismez(self):
        esl = Y.Eslestirici(ORNEK_OYUNLAR, ORNEK_PARCALAR)
        p = Y.video_plani(blitzz_video("b"), self.BB, esl, set())
        self.assertTrue(p["uygun"])
        self.assertEqual([Y.kesit(b)[0] - b["bas"] for b in p["uygun"]], [5] * len(p["uygun"]))
        p = Y.video_plani(video_bolumlu("z", [(30, "1080p Low")], 400), self.ZW, esl, set())
        self.assertEqual(Y.kesit(p["uygun"][0]), (85, 205))

    def test_eski_kaydin_kesiti_menuden_sonraya_kayar(self):
        k = {"kanal": self.ZW, "bas": 53, "kesit": [58, 178]}
        self.assertEqual(Y.kayit_kesiti(k), (108, 178))
        self.assertEqual(Y.kayit_kesiti({**k, "kesit": [108, 228]}), (108, 228), "yeni kayıt ikinci kez kaymaz")
        self.assertEqual(Y.kayit_kesiti({**k, "kesit": [58, 113]}), (58, 113), "kısa bölüm")
        self.assertEqual(Y.kayit_kesiti({**k, "kanal": self.BB}), (58, 178))
        self.assertEqual(Y.kayit_kesiti({**k, "tur": "cpu"}), (58, 178))

    # ---- istem
    def istem(self, **ek):
        gem = SahteGemini("x")
        gem.oku("v", [{"bas": 0, "son": 100}], **ek)
        return gem.istemler[0]

    def test_istemde_oynanis_ve_avg_istenir(self):
        for istem in (self.istem(), self.istem(etiket=True)):
            for parca in ('"oynanis"', '"avg"', "AVG", "↓", "↑"):
                self.assertIn(parca, istem)
        gem = SahteGemini("x")
        SahteGemini.cevaplar = [lambda ks: {"bolumler": []}]
        gem.bul_ve_oku("v")
        self.assertIn('"oynanis"', gem.istemler[0])
        self.assertEqual(gem.istek, 1, "ek istek yok")

    def test_istem_low_satirlarinin_avg_yazilmasini_yasaklar(self):
        gem = SahteGemini("x")
        SahteGemini.cevaplar = [lambda ks: {"bolumler": []}]
        gem.bul_ve_oku("v")
        for istem in (self.istem(), self.istem(etiket=True), gem.istemler[0]):
            avg = istem[istem.index('Also give "avg"'):istem.index('"low1"')]
            for parca in ("'1% LOW'", "'0.1% LOW'", "NEVER", "null"):
                self.assertIn(parca, avg)

    def avg_bolumleri(self):
        """"avg" alanını anlatan bölüm, istemin gittiği her yoldan: okuma, etiketli okuma, bölüm arama, kontrol modeli"""
        bul = SahteGemini("x")
        SahteGemini.cevaplar = [lambda ks: {"bolumler": []}]
        bul.bul_ve_oku("v")
        kontrol = SahteGemini("x")
        kontrol.kontrolcular = ["gemini-3.8-flash"]
        SahteGemini.cevaplar = [lambda ks: {"bolumler": []}]
        Y.ornek_kontrol(kontrol, [{"video": "v", "bas": 0, "kanal": Y.TK.REFERANS_KANAL, "fps": 100.0, "durum": "otomatik",
                                   "ornek": "bekliyor", "kesit": [5, 65], "tarih": "2026-12-27"}], {}, bugun="2026-12-27")
        for istem in (self.istem(), self.istem(etiket=True), bul.istemler[0], kontrol.istemler[0]):
            yield istem[istem.index('Also give "avg"'):istem.index("List the readings in time order")]

    def test_istem_ortalamanin_butun_yazilislarini_kabul_eder(self):
        """27.12.2026: bazı videolarda "Average", "Avg FPS", "Ortalama" yazıyor; yalnız "AVG" aranınca atlanıyordu"""
        for avg in self.avg_bolumleri():
            kabul = avg[:avg.index("NEVER")]
            for yazilis in ("AVG", "Avg FPS", "FPS Avg", "Average", "Average FPS", "Mean", "Ort.", "Ortalama", "Média", "Media",
                            "Promedio", "Moyenne", "Durchschnitt", "Средний"):
                self.assertIn(f"'{yazilis}'", kabul)
            self.assertIn("in any letter case, with or without dots", kabul)
            self.assertNotIn("labelled AVG", avg, "yalnız AVG yazısını arayan eski cümle")

    def test_istem_ortalama_sayilmayacaklari_yazar(self):
        for avg in self.avg_bolumleri():
            yasak = avg[avg.index("NEVER"):]
            for parca in ("'1% LOW'", "'0.1% LOW'", "'Avg 1% Low'", "'Min'", "'Max'", "frame time in ms", "GPU or CPU usage",
                          "temperature", "watts", "MHz", '"avg" is null', "you must never calculate an average yourself"):
                self.assertIn(parca, yasak)

    def test_kontrol_modeli_de_avg_okur_ve_kayda_yazilir(self):
        """Kontrol modelinin AVG'si ayrı alanda; okuyucunun fps ve avg'si değişmez, ek istek gitmez."""
        for avg, beklenen in ((99, 99.0), (None, None)):
            k = {"video": "v", "bas": 0, "kanal": Y.TK.REFERANS_KANAL, "fps": 100.0, "avg": 101.0, "durum": "otomatik",
                 "ornek": "bekliyor", "kesit": [5, 65], "tarih": "2026-12-27"}
            SahteGemini.cevaplar = [lambda ks: {"bolumler": [{"bolum": 0, "okumalar": o_(97, 98, 99, 98, 97, avg=avg)}]}]  # noqa: B023
            gem = SahteGemini("x")
            gem.kontrolcular = ["gemini-3.8-flash"]
            Y.ornek_kontrol(gem, [k], {}, bugun="2026-12-27")
            self.assertIn('"avg"', gem.istemler[0])
            self.assertEqual(len(gem.istemler), 1)
            self.assertEqual((k["fps"], k["avg"], k["ornek"], k["ornek_avg"]), (100.0, 101.0, "tuttu", beklenen))

    def test_kendi_kurali_olan_kanalin_istemi_degismez(self):
        istem = self.istem(ek_istem=Y.KANAL_ISTEM[self.BB])
        gem = SahteGemini("x")
        SahteGemini.cevaplar = [lambda ks: {"bolumler": []}]
        gem.bul_ve_oku("v", ek_istem=Y.KANAL_ISTEM[self.BB])
        for metin in (istem, gem.istemler[0]):
            self.assertNotIn("oynanis", metin)
            self.assertNotIn('"avg"', metin)
            for yazilis in ("Average", "Ortalama", "Promedio", "Avg 1% Low"):
                self.assertNotIn(yazilis, metin)
        # Kanalın kendi okuma kuralı harfi harfine aynı
        self.assertEqual(Y.KANAL_ISTEM[self.BB], (
            "This channel's overlay (top-left corner) shows the GPU name, then separate lines labelled 'FPS' (current frame "
            "rate), 'AVG' (average), '1% LOW' and '0.1% LOW'; in some videos the order is reversed. Read ONLY the value "
            "labelled 'FPS' (if it is not legible, the value labelled 'AVG'). NEVER report the '1% LOW' or '0.1% LOW' line as "
            "fps; those go to \"low1\" (1% LOW) or are ignored (0.1% LOW). "))

    # ---- menü ve AVG
    def test_menu_anlari_atilir(self):
        """il8dvcAIyvQ@596: menüde 185, oyunda 66-91, AVG 83."""
        d = Y.degerlendir(o_(185, 185, 185, oynanis=False) + o_(66, 72, 91, 71, avg=[83, 82, 82, 83]), kirp=True, oynanis=True)
        self.assertEqual((d["fps"], d["avg"], d["anlik"], d["okuma"], d["durum"]), (83.0, 83.0, 71.5, 4, "otomatik"))
        self.assertIsNone(Y.degerlendir(o_(185, 185, 185, 185, oynanis=False), oynanis=True), "yalnız menü okunmuş")
        self.assertIsNone(Y.degerlendir(o_(185, 185, 185, 185, oynanis=None), oynanis=True), "menü mü oyun mu belli değil")

    def test_avg_uyusmuyorsa_kontrol(self):
        d = Y.degerlendir(o_(185, 185, 185, 185, 185, avg=83), oynanis=True)
        self.assertEqual((d["fps"], d["avg"], d["durum"]), (185.0, 83.0, "kontrol"))
        self.assertIn("AVG", d["not"])

    def test_avg_varsa_dalgali_anlik_okuma_kontrol_degildir(self):
        d = Y.degerlendir(o_(90, 114, 127, 137, 129, avg=[None, 109, 124, 130, 131]), oynanis=True)
        self.assertGreater(d["yayilim"], 0.25)
        self.assertEqual((d["fps"], d["durum"]), (131.0, "otomatik"))

    def test_kesitin_sonundaki_avg_alinir(self):
        """GTX 1060 CS2: AVG ilk saniyelerde 301, sonra 253-266."""
        d = Y.degerlendir(o_(260, 255, 250, 262, 258, avg=[301, 280, 262, 255, 253]), oynanis=True)
        self.assertEqual(d["fps"], 253.0)
        karisik = o_(260, 255, 250, 262, 258, avg=[301, 280, 262, 255, 253])
        self.assertEqual(Y.degerlendir(karisik[::-1], oynanis=True)["fps"], 253.0, "sıra zamana göre")
        d = Y.degerlendir(o_(260, 255, 250, 262, 258, avg=[270, 268, None, None, None]), oynanis=True)
        self.assertNotIn("avg", d, "yalnız baştaki AVG oturmamış olabilir: yok sayılır")
        d = Y.degerlendir(o_(100, 101, 99, avg=100) + o_(300, avg=300, oynanis=False), oynanis=True)
        self.assertEqual(d["fps"], 100.0, "menüdeki AVG sayılmaz")

    def test_avg_yoksa_tutarli_olmali(self):
        d = Y.degerlendir(o_(100, 104, 96, 101, 99), oynanis=True)
        self.assertEqual((d["fps"], d["durum"]), (100.0, "otomatik"))
        self.assertNotIn("avg", d)
        dalgali = o_(100, 110, 92, 101, 99)
        self.assertEqual(Y.degerlendir(dalgali, oynanis=True)["durum"], "kontrol")
        self.assertEqual(Y.degerlendir(dalgali)["durum"], "otomatik", "kendi kuralı olan kanal: eski sınır")

    def test_gecersiz_avg_yok_sayilir(self):
        for a in (0, -5, 5000, "83", True, None):
            self.assertNotIn("avg", Y.degerlendir(o_(100, 104, 96, 101, 99, avg=a), oynanis=True), a)

    def test_video_oku_yeni_alanlar_ve_benchmark_blitzz(self):
        def cevap(kesitler):
            return {"bolumler": [{"bolum": 0, "okumalar": o_(60, 72, 80, 71, 64, avg=70)}]}
        for kanal, beklenen in ((self.ZW, (70.0, 70.0, 2, "otomatik")), (self.BB, (71.0, None, None, "kontrol"))):
            SahteGemini.cevaplar, SahteGemini.modeller = [cevap], []
            b = {"bas": 0, "son": 300, "ad_ham": "1080p Low", **Y.bolum_etiketi("1080p Low")}
            p = {"vid": "v", "sure": 300, "gruplar": [[b]], "oyun_id": 1, "gpu": "RTX 3060 12GB", "cpu": "x", "ram": 16}
            k = Y.video_oku(SahteGemini("x"), p, kanal, "2026-12-27")["kayitlar"][0]
            self.assertEqual((k["fps"], k.get("avg"), k.get("yontem"), k["durum"]), beklenen, kanal)

    # ---- %1 low
    def test_low1_avgye_cok_yakinsa_kaydedilmez(self):
        for low, kalir in ((101, False), (100, False), (95, False), (94, True), (60, True)):
            d = Y.degerlendir(o_(110, 108, 112, 109, 111, avg=100, low1=low), oynanis=True)
            self.assertEqual(d["low1"], float(low) if kalir else None, low)
            self.assertEqual("low1 şüpheli" in d.get("not", ""), not kalir, low)
        d = Y.degerlendir(o_(124, 124, 124, 124, low1=123), oynanis=True)
        self.assertIsNone(d["low1"], "780M CS2: %1 low 123, FPS 124")


class PerformansModu(unittest.TestCase):
    """Fortnite "Performance Mode" ayrı bir çizim yoludur: Epic / Düşük ön ayarı değildir."""

    def test_etiket(self):
        for ad in ("1080p Performance Mode (Epic)", "1080p Low / Performance Mode", "1080p Performance Mode / Low",
                   "1080p Low Settings - Performance Mode (Alpha)", "1080p Max Performance"):
            e = Y.bolum_etiketi(ad)
            self.assertTrue(e["performans_modu"], ad)
            self.assertFalse(Y.kalibrasyona_yarar(e), ad)
            self.assertIsNone(Y.ekran_etiketi(ad)[0], ad)
        for ad in ("1080p Epic", "1080p Ultra DLSS Performance", "1080p Low / RS Ultra Performance", "1080p High FSR 3 Performance Mode"):
            self.assertNotIn("performans_modu", Y.bolum_etiketi(ad), ad)
        self.assertFalse(Y.kalibrasyona_yarar(Y.bolum_etiketi("1080p High FSR 3 Performance Mode")))

    def k(self, bas, ayar, fps, **ek):
        return {"video": "v", "kanal": Y.TK.REFERANS_KANAL, "bas": bas, "oyun_id": -3, "gpu": "RTX 5060", "cpu": "x", "ayar": ayar,
                "fps": fps, "cozunurluk": 1080, "olcekleme": "kapali", "olcekleyici": None, "fg": False, "rt": False,
                "durum": "otomatik", "model": Y.OKUYUCU_MODEL, **ek}

    def test_siralama_ve_tekillestirmede_ayri(self):
        """vHaRX1RhUMU: Performance Mode 279 FPS yüzünden doğru okunan Yüksek (105 FPS) "sıra tutarsız" sayılmıştı."""
        a, p = self.k(26, "yuksek", 105.0), self.k(1335, "ultra", 279.0, performans_modu=True)
        Y.sira_kontrol([a, p])
        self.assertEqual((a["durum"], p["durum"]), ("otomatik", "otomatik"))
        d, p = self.k(26, "dusuk", 105.0), self.k(1335, "dusuk", 279.0, performans_modu=True)
        self.assertEqual(len(Y.tekillestir([d, p])), 2)

    def test_ogrenmeye_ve_yeniden_okumaya_girmez(self):
        d = tempfile.mkdtemp()
        olcum, ayar = os.path.join(d, "o.json"), os.path.join(d, "a.json")
        Y._yaz(olcum, [self.k(26, "yuksek", 105.0), self.k(1335, "ultra", 279.0, performans_modu=True)])
        Y._yaz(ayar, {"kalibrasyona_kat": True, "kanallar": {}})
        self.assertEqual([g["bas"] for g in Y.TK.youtube_gruplari(olcum, ayar)], [26])
        onayli = {Y.TK.REFERANS_KANAL}
        self.assertFalse(Y.kabul_edilen(self.k(1335, "ultra", 279.0, performans_modu=True), onayli))
        self.assertTrue(Y.kabul_edilen(self.k(26, "yuksek", 105.0), onayli))
        p = self.k(1335, "ultra", 279.0, performans_modu=True, durum="kontrol")
        self.assertEqual(Y.yeniden_okunacaklar([p]), [])
        self.assertEqual(Y.kontrol_sirasi([p], {}), [])


class KartSurumu(unittest.TestCase):
    """Başlıkta bellek yazmayan kartın sürümü: önce açıklama, yoksa en yaygın sürüm."""
    PARCALAR = {"cpu": [], "gpu": [{"ad": a, "vram": v, "laptop": "Laptop" in a} for a, v in (
        ("GTX 780 6GB", 6), ("GTX 780 3GB", 3), ("GTX 780 Ti", 3), ("RX 570 8GB", 8), ("RX 570 4GB", 4), ("RX 580 8GB", 8),
        ("RX 580 4GB", 4), ("RTX 3080 12GB", 12), ("RTX 3080 10GB", 10), ("RTX 3080 Laptop 16GB", 16), ("RTX 3080 Laptop 8GB", 8),
        ("RX 550 4GB", 4), ("RX 550 2GB", 2), ("GTX 1660", 6))]}

    @classmethod
    def setUpClass(cls):
        cls.esl = Y.Eslestirici(ORNEK_OYUNLAR, cls.PARCALAR)

    def test_surum(self):
        for baslik, aciklama, kart in (
                ("GTX 780 | PUBG", "PUBG tested on the GeForce GTX 780 3GB graphics card\n◾️ Nvidia GeForce GTX 780 3GB - Asus", "GTX 780 3GB"),
                ("GTX 780 | PUBG", "◾️ Nvidia GeForce GTX 780 6GB", "GTX 780 6GB"),
                ("GTX 780 | PUBG", "", "GTX 780 3GB"),
                ("GTX 780 | PUBG", None, "GTX 780 3GB"),
                ("GTX 780 6GB | PUBG", "◾️ Nvidia GeForce GTX 780 3GB", "GTX 780 6GB"),
                ("GTX 780 Ti | PUBG", "◾️ Nvidia GeForce GTX 780 Ti 3GB", "GTX 780 Ti"),
                ("RX 570 | GTA 5", "◾️ AMD Radeon RX 570 8GB - Gigabyte", "RX 570 8GB"),
                ("RX 570 | GTA 5", "GPU: SAPPHIRE Radeon RX 570 - 8GB GDDR5", "RX 570 8GB"),
                ("RX 570 | GTA 5", "RAM: 8GB DDR4\nGPU: AMD Radeon RX 570", "RX 570 4GB"),
                ("RX 570 | GTA 5", "Compared to RX 570 and RX 580 8GB", "RX 570 4GB"),
                ("RX 570 | GTA 5", "RX 570 4GB playlist https://x.y\n◾️ Radeon RX 570 8GB", "RX 570 8GB"),
                ("RX 570 | GTA 5", "◾️ Radeon RX 570 8GB\nI also have the RX 570 4GB", "RX 570 8GB"),
                ("RX 570 | GTA 5", "RX 570 8GB and RX 570 4GB tested", "RX 570 4GB"),
                ("RTX 3080 | GTA 5", "", "RTX 3080 10GB"),
                ("RTX 3080 | GTA 5", "◾️ RTX 3080 16GB", "RTX 3080 10GB"),
                ("RTX 3080 Laptop | GTA 5", "", "RTX 3080 Laptop 16GB"),
                ("RTX 3080 Laptop | GTA 5", "◾️ Nvidia GeForce RTX 3080 8GB Laptop GPU", "RTX 3080 Laptop 8GB"),
                ("RX 550 | GTA 5", "", "RX 550 4GB"),
                ("GTX 1660 | GTA 5", "◾️ GTX 1660 6GB", "GTX 1660")):
            self.assertEqual(self.esl.gpu_basliktan(baslik, aciklama), kart, (baslik, aciklama))

    def test_plan_aciklamaya_bakar(self):
        v = video("v", baslik="RX 570 | Cyberpunk 2077", aciklama_basi="◾️ AMD Radeon RX 570 8GB\nCPU: AMD Ryzen 5 7600")
        self.assertEqual(Y.video_plani(v, KANAL, self.esl, set())["gpu"], "RX 570 8GB")

    def kayit(self, vid, gpu, bas=30, **ek):
        return {"video": vid, "kanal": Y.TK.REFERANS_KANAL, "bas": bas, "oyun_id": -3, "gpu": gpu, "ayar": "ultra", "durum": "otomatik",
                "fps": 60.0, **ek}

    def test_eski_kayitlar_duzelir(self):
        def yt_(ids):
            return [{"id": i, "snippet": {"title": t, "description": a}} for i, (t, a) in videolar.items() if i in ids]
        videolar = {"a": ("GTX 780 | PUBG", "◾️ GeForce GTX 780 3GB"), "b": ("GTX 780 Ti | PUBG", ""),
                    "c": ("RTX 3080 | Fortnite", "0:30 1080p Performance Mode (Epic)\n2:00 1080p Epic"),
                    "d": ("RX 580 | PUBG", "◾️ GeForce GTX 780 3GB"), "m": ("20 cards", "GTX 780 3GB")}
        yt = mock.Mock(birim=0, detaylar=mock.Mock(side_effect=yt_))
        L = [self.kayit("a", "GTX 780 6GB"), self.kayit("b", "GTX 780 Ti"), self.kayit("c", "RTX 3080 12GB"),
             self.kayit("c", "RTX 3080 12GB", 120), self.kayit("d", "GTX 780 6GB"), self.kayit("m", "GTX 780 6GB", cok_oyunlu=True),
             self.kayit("yok", "GTX 780 6GB"), self.kayit("c", "RTX 3080 12GB", 30, tur="cpu", cpu="x")]
        s = Y.kart_surumu_duzelt(L, yt, self.esl)
        self.assertEqual([k["gpu"] for k in L], ["GTX 780 3GB", "GTX 780 Ti", "RTX 3080 10GB", "RTX 3080 10GB", "GTX 780 6GB",
                                                 "GTX 780 6GB", "GTX 780 6GB", "RTX 3080 12GB"])
        self.assertEqual([(k["video"], eski) for k, eski in s["kart"]], [("a", "GTX 780 6GB"), ("c", "RTX 3080 12GB"), ("c", "RTX 3080 12GB")])
        self.assertEqual([(k["bas"], k["durum"], k["performans_modu"]) for k in s["performans"]], [(30, "kontrol", True)])
        self.assertNotIn("performans_modu", L[3])
        self.assertEqual(Y.kart_surumu_duzelt(L, yt, self.esl)["kart"], [], "ikinci çalıştırma değiştirmez")
        self.assertIn("3 ölçüm", Y.kart_surumu_satirlari(s)[0])

    def test_kendi_kart_tablosu_olan_kanala_dokunulmaz(self):
        k = self.kayit("a", "RTX 3080 Laptop 16GB", kanal="UCAB89lnjc4d84tWcJ3T01gw")
        yt = mock.Mock(birim=0, detaylar=lambda ids: [{"id": "a", "snippet": {"title": "RTX 3080 Laptop", "description": "RTX 3080 8GB Laptop"}}])
        Y.kart_surumu_duzelt([k], yt, self.esl)
        self.assertEqual(k["gpu"], "RTX 3080 Laptop 16GB")


class KontrolSirasi(unittest.TestCase):
    """zWORMz'un eski yöntemle okunmuş "kontrol" kayıtları yeni yöntemle yeniden okunur (ayar.json "kontrol_yeniden")."""
    ZW = Y.TK.REFERANS_KANAL

    def k(self, video, oyun, bas=30, **ek):
        return {"video": video, "kanal": self.ZW, "bas": bas, "oyun_id": oyun, "gpu": "X", "cpu": "x", "ayar": "orta", "cozunurluk": 1080,
                "olcekleme": "kapali", "fg": False, "rt": False, "fps": 185.0, "low1": None, "okuma": 7, "yayilim": 0.0, "durum": "kontrol",
                "tarih": "2026-12-20", "model": Y.OKUYUCU_MODEL, "kesit": [bas + 5, bas + 125], **ek}

    def yt(self, **aciklama):
        return mock.Mock(birim=0, detaylar=lambda ids: [
            {"id": i, "snippet": {"title": "t", "description": aciklama.get(i, "")}, "contentDetails": {"duration": "PT10M"}} for i in ids])

    def test_sira_populer_oyundan_baslar(self):
        o = [self.k("a", 1), self.k("b", 2), self.k("c", 3, durum="otomatik"), self.k("d", 2, yontem=2), self.k("e", 2, kanal="UCx"),
             self.k("f", 2, **{"not": Y.YANLIS_OYUN}), self.k("g", 2, deneme=True), self.k("h", 2, yontem_deneme=2),
             self.k("i", 2, tur="cpu"), self.k("j", 9), self.k("k", 2, **{"not": "ekranda birden fazla kart"})]
        self.assertEqual([k["video"] for k in Y.kontrol_sirasi(o, {1: 50, 2: 3})], ["b", "a", "j"])

    def oku(self, o, cevaplar, saniye=3600, **aciklama):
        SahteGemini.cevaplar, SahteGemini.modeller = list(cevaplar), []
        gem, sayac = SahteGemini("x"), {}
        degisen = Y.kontrol_yeniden_oku(gem, o, sayac, saniye, self.yt(**aciklama), {1: 50, 2: 3})
        return gem, sayac, degisen

    def test_yeni_okuma_eskisinin_yerine_gecer(self):
        k = self.k("a", 1, ornek="bekliyor", **{"not": "ayar sırası tutarsız"})
        c = lambda ks: {"bolumler": [{"bolum": 0, "okumalar": o_(70, 72, 71, 73, 74, avg=83)}]}  # noqa: E731
        gem, sayac, degisen = self.oku([k], [c], a="0:30 1080p Medium\n5:00 1440p Medium")
        self.assertEqual(gem.istekler, [("a", [(85, 205)])], "kesit açıklamadaki bölüm sınırlarından kurulur")
        self.assertEqual((k["fps"], k["avg"], k["yontem"], k["durum"], k["onceki_fps"]), (83.0, 83.0, 2, "otomatik", 185.0))
        self.assertFalse({"kesit", "ornek", "not"} & set(k))
        self.assertEqual((degisen, sayac["okunan"], sayac["kabul"], sayac["fark"]), ({"a"}, 1, 1, [55.1]))
        self.assertEqual(Y.kontrol_sirasi([k], {}), [])

    def test_yeni_okuma_kontrol_cikarsa_eski_kayit_korunur(self):
        eski = self.k("a", 1, ornek="tutmadi", ornek_fps=90.0, **{"not": "örneklem"})
        k = dict(eski)
        c = lambda ks: {"bolumler": [{"bolum": 0, "okumalar": o_(40, 60, 80, 100, 120, 140, 160)}]}  # noqa: E731
        _, sayac, degisen = self.oku([k], [c], a="0:30 1080p Medium\n5:00 1440p Medium")
        self.assertEqual({a: d for a, d in k.items() if a != "yontem_deneme"}, eski)
        self.assertEqual((degisen, sayac["okunan"], sayac.get("kabul", 0), sayac.get("fark", [])), (set(), 1, 0, []))
        self.assertEqual(Y.kontrol_sirasi([k], {}), [], "aynı sonucu verecek okumaya yeniden istek harcanmaz")

    def test_ayar_sirasina_uymayan_yeni_okuma_geri_alinir(self):
        """Kabul edilmiş Düşük 60 iken Orta 83 okunursa: eski kontrol kaydı da kabul edilmiş kayıt da değişmez."""
        kabul = self.k("a", 1, 400, ayar="dusuk", fps=60.0, durum="otomatik")
        k, once = self.k("a", 1), dict(kabul)
        c = lambda ks: {"bolumler": [{"bolum": 0, "okumalar": o_(80, 82, 81, 83, 84, avg=83)}]}  # noqa: E731
        _, sayac, degisen = self.oku([k, kabul], [c], a="0:30 1080p Medium")
        self.assertEqual((kabul, k["fps"], k["durum"], "onceki_fps" in k), (once, 185.0, "kontrol", False))
        self.assertEqual((degisen, sayac["okunan"], sayac.get("kabul", 0)), (set(), 1, 0))

    def test_komsu_eski_kontrol_kaydi_yeni_okumayi_dusurmez(self):
        """Aynı videonun henüz okunmamış (yanlış olabilecek) kontrol kaydı ayar sırası karşılaştırmasına girmez."""
        komsu = self.k("a", 1, 400, ayar="yuksek", fps=185.0, yontem_deneme=2)
        k, once = self.k("a", 1), dict(komsu)
        c = lambda ks: {"bolumler": [{"bolum": 0, "okumalar": o_(80, 82, 81, 83, 84, avg=83)}]}  # noqa: E731
        _, sayac, degisen = self.oku([k, komsu], [c], a="0:30 1080p Medium")
        self.assertEqual((k["fps"], k["durum"], komsu, degisen, sayac["kabul"], sayac["fark"]),
                         (83.0, "otomatik", once, {"a"}, 1, [55.1]))

    def test_sure_bitince_durur(self):
        SahteGemini.cevaplar, SahteGemini.modeller = [], []
        gem = SahteGemini("x")
        Y.kontrol_yeniden_oku(gem, [self.k("a", 1)], {}, 3600, self.yt(a="0:30 1080p Medium"), {}, bitti=lambda: True)
        self.assertEqual(gem.istekler, [])

    def test_rapor_satiri(self):
        b = {"kontrol_yeniden_saniye": 1800, "kontrol_yeniden": {"okunan": 5, "kabul": 3, "okunamadi": 1, "fark": [10.0, 30.0, 20.0]}}
        s = Y.kontrol_yeniden_satiri(b)
        self.assertIn("yeniden okunan 5, kabul edilen 3, okunamayan 1", s)
        self.assertIn("ortancası %20,0", s)
        self.assertIn("30 dk", s)
        self.assertIn("ortancası —", Y.kontrol_yeniden_satiri({"kontrol_yeniden": {"okunan": 2, "kabul": 0, "okunamadi": 0, "fark": []}}))
        self.assertIsNone(Y.kontrol_yeniden_satiri({}))

    def test_butce_ve_okunamayan(self):
        o = [self.k("b", 2), self.k("a", 1)]
        bos = lambda ks: {"bolumler": [{"bolum": 0, "okumalar": []}]}  # noqa: E731
        gem, sayac, degisen = self.oku(o, [bos], saniye=100, a="0:30 1080p Medium", b="0:30 1080p Medium")
        self.assertEqual([v for v, _ in gem.istekler], [], "120 sn'lik kesit 100 sn'lik hakka sığmaz")
        gem, sayac, degisen = self.oku(o, [bos], saniye=130, a="0:30 1080p Medium", b="0:30 1080p Medium")
        self.assertEqual([v for v, _ in gem.istekler], ["b"], "popüler oyun önce, hak bitince durur")
        self.assertEqual((o[0]["yontem_deneme"], o[0]["fps"], degisen), (1, 185.0, set()))

    def test_limit_dolunca_durur(self):
        o = [self.k("b", 2), self.k("a", 1)]
        gem, sayac, _ = self.oku(o, [Y.LimitDoldu("doldu")])
        self.assertEqual((sayac["limit"], len(gem.istekler)), ("doldu", 1))
        self.assertNotIn("yontem_deneme", o[0])

    def test_bolum_listesi_olmayan_video_saklanan_kesitle(self):
        gem, _, _ = self.oku([self.k("a", 1)], [])
        self.assertEqual(gem.istekler, [("a", [(85, 155)])])


class YalnizKontrol(unittest.TestCase):
    """Kabul edilen ölçümü olmayıp yalnız "kontrol" okuması olan oyun, kontrol modelleriyle yeniden okumada önce."""
    ZW = Y.TK.REFERANS_KANAL

    def k(self, video, oyun, tarih, durum="kontrol", model=Y.OKUYUCU_MODEL, **ek):
        return {"video": video, "kanal": self.ZW, "bas": 100, "oyun_id": oyun, "gpu": "X", "ayar": "orta", "cozunurluk": 1080,
                "fps": 60.0, "durum": durum, "tarih": tarih, "model": model, "kesit": [105, 200], **ek}

    def test_yalniz_kontrol_oyunlari_once(self):
        o = [self.k("a", 1, "2026-12-20"), self.k("a2", 1, "2026-12-01", "otomatik"), self.k("b", 2, "2026-12-10"),
             self.k("c", 3, "2026-12-12"), self.k("d", 4, "2026-12-11", model="gemini-3.8-flash"),
             self.k("e", 1, "2026-12-21", model="gemini-3.8-flash"),
             self.k("f", 5, "2026-12-22", ornek="tutmadi"), self.k("g", 6, "2026-12-22", yeniden_deneme=2)]
        self.assertEqual([k["video"] for k in Y.yeniden_okunacaklar(o)], ["c", "d", "b", "a"],
                         "yalnız kontrol okuması olan oyunlar önce (hangi model okuduysa); sonra eskisi gibi yeniler")

    def test_kesiti_olmayan_okuma_30_saniyelik_kesitle_ve_once_diger_modelle(self):
        class Gem:
            kontrolcular, istek, son_model, istenen = ["gemini-3.8-flash", "gemini-4-hydrogen"], 0, None, []

            def oku(self, vid, bolumler, modeller=None, **_):
                self.istek += 1
                self.son_model = modeller[0]
                self.istenen.append((vid, bolumler, modeller))
                return {"bolumler": [{"bolum": i, "okumalar": [{"fps": 60}] * 5} for i in range(len(bolumler))]}
        o = [self.k("p", 218620, "2026-12-14", model="gemini-3.8-flash", kesit=None), self.k("z", 1, "2026-12-15", kesit=None),
             self.k("z2", 1, "2026-12-01", "otomatik")]
        yt = CpuTamamla.SahteYT({"p": "bölüm yok", "z": "bölüm yok"})
        yt.detaylar = lambda ids: [{"id": i, "snippet": {"description": ""}, "contentDetails": {"duration": "PT10M"}} for i in ids]
        gem = Gem()
        Y.lite_kontrol_yeniden(gem, o, {}, 10, yt)
        self.assertEqual(gem.istenen, [("p", [{"kesit": (105, 130)}], ["gemini-4-hydrogen", "gemini-3.8-flash"])])
        self.assertEqual((o[0]["durum"], o[0]["yeniden_model"], o[1]["durum"]), ("otomatik", "gemini-4-hydrogen", "kontrol"))


class MedyaCozunurluk(unittest.TestCase):
    """Gemini'ye giden videonun çözünürlüğü (MEDYA_COZUNURLUK -> generationConfig.mediaResolution)."""
    KESITLER = [(85, 205), (300, 360)]

    def govde(self, **sabit):
        giden = []

        def sahte_istek(url, veri=None, baslik=None, zaman=600):
            giden.append(veri)
            return {**gemini_yaniti(2), "usageMetadata": {"promptTokenCount": 7000, "totalTokenCount": 7100}}
        with mock.patch.object(Y, "_istek", sahte_istek), mock.patch.object(Y.time, "sleep", lambda s: None), \
                (mock.patch.multiple(Y, **sabit) if sabit else contextlib.nullcontext()):
            self.gem = Y.Gemini("sahte", zincir=[Y.OKUYUCU_MODEL])
            self.gem._sor("vid", "istem", kesitler=self.KESITLER)
        return giden[0]

    def test_kapaliyken_govde_bugunkuyle_birebir_ayni(self):
        self.assertIsNone(Y.MEDYA_COZUNURLUK)
        parca = lambda b, s: {"fileData": {"fileUri": "https://www.youtube.com/watch?v=vid"},
                              "videoMetadata": {"fps": 0.2, "startOffset": f"{b}s", "endOffset": f"{s}s"}}
        self.assertEqual(json.dumps(self.govde()), json.dumps({
            "contents": [{"parts": [parca(85, 205), parca(300, 360), {"text": "istem"}]}],
            "generationConfig": {"temperature": 0, "responseMimeType": "application/json"}}))
        self.assertEqual(self.gem.son_kullanim["promptTokenCount"], 7000)

    def test_acikken_yalniz_bu_alan_eklenir(self):
        kapali, acik = self.govde(), self.govde(MEDYA_COZUNURLUK=Y.MEDYA_YUKSEK)
        self.assertEqual(acik["generationConfig"].pop("mediaResolution"), "MEDIA_RESOLUTION_HIGH")
        self.assertEqual(acik, kapali)

    def test_kayitta_medya_yalniz_yuksekte(self):
        okuma = [{"t": i, "oynanis": True, "fps": 60, "avg": None, "low1": None} for i in range(5)]
        k = {"fps": 60.0, "medya": "yuksek"}
        self.assertNotIn("medya", Y.degerlendir(okuma, oynanis=True))
        with mock.patch.object(Y, "MEDYA_COZUNURLUK", Y.MEDYA_YUKSEK):
            d = Y.degerlendir(okuma, oynanis=True)
        self.assertEqual(d["medya"], "yuksek")
        Y.okuma_yaz(k, Y.degerlendir(okuma, oynanis=True))      # varsayılanla yeniden okunan kayıtta alan kalmaz
        self.assertNotIn("medya", k)
        Y.okuma_yaz(k, d)
        self.assertEqual(k["medya"], "yuksek")


class ButceAc(unittest.TestCase):
    def test_yeni_gunde_sifirlanir_ayni_gunde_korunur(self):
        eski = {"tarih": "2026-12-27", "saniye": 100, "istek": 9, "model_dolu": {"m": 3}}
        yeni = Y.butce_ac(dict(eski), "2026-12-28")
        self.assertEqual((yeni["tarih"], yeni["saniye"], yeni["istek"], yeni["model_dolu"]), ("2026-12-28", 0, 0, {}))
        ayni = Y.butce_ac(dict(eski), "2026-12-27")
        self.assertEqual({a: ayni[a] for a in eski}, eski)
        self.assertEqual((ayni["ornek_istek"], ayni["model_istek"], ayni["kanal_istek"]), (0, {}, {}))


class BaskaOyunVeAyar(unittest.TestCase):
    """28.12.2026 denetimi: 25 kayıt yanlış oyuna, 19 kayıt uygulamada olmayan ayarla yazılmıştı."""
    BASKA = {"RX 580 | Watch Dogs Legion - 1080p - All Settings": 243470,
             "Uncharted 4 : A Thief's End | RTX 3050 Laptop": 239160,
             "GTX 1650 Super | COD Black Ops: Cold War / Dirty Bomb mode": 333930,
             "RTX 3060 | Crysis 2 Remastered - 1080p": 108800,
             "Vampire: The Masquerade – Bloodlines 2 | RTX 3050 Laptop": 2600,
             "GTX 1060 | Quake Champions BETA": 2310,
             "GTX 780 - The Witcher 3: Classic Edition - Old GPU? No Problem!": 292030}
    AYNI = {"RX 580 | Watch Dogs - 1080p": 243470, "RX 580 | Watch Dogs 2 - 1080p": 447040, "GTX 1060 | Thief - 1080p": 239160,
            "GTX 1060 | Dirty Bomb": 333930, "GTX 1060 | Quake": 2310, "RTX 3060 | Crysis - 1080p": 17300,
            "RTX 3060 | Can It Run Crysis?? - 1080p": 17300, "RTX 3060 Ti | Can It Run Crysis?? (Remastered) - 1080p": 1715130,
            "RTX 3060 | Crysis 3 Remastered": 2096610,
            "RTX 3060 | Vampire: The Masquerade – Bloodlines": 2600, "RTX 3060 - The Witcher 3 Remastered": 292030,
            "RTX 3060 - Days Gone Remastered": 1259420, "Can the GTX 750 Ti still play Fortnite ??": "Fortnite",
            "RTX 4070 in Starfield - DLSS": "Starfield",
            # adın bir geçişi oyunun kendisiyse öteki geçişler engellemez
            "Thief's Tale | Thief - GTX 1060": 239160}

    @classmethod
    def setUpClass(cls):
        oyunlar = json.load(open(os.path.join(Y.KOK, "yayin", "oyunlar.json"), encoding="utf-8"))
        cls.id = {o["ad"]: o["id"] for o in oyunlar}
        cls.esl = Y.Eslestirici(oyunlar, {"gpu": [], "cpu": []})

    def test_baska_oyunun_videosu_eslesmez(self):
        for baslik, eski in self.BASKA.items():
            self.assertIsNone(self.esl.oyun_basliktan(baslik, "2026-12-01T00:00:00Z"), baslik)
            self.assertTrue(self.esl.baska_oyun(baslik, eski, "2026-12-01T00:00:00Z"), baslik)

    def test_kendi_videosu_eslesir(self):
        for baslik, oyun in self.AYNI.items():
            oyun = self.id.get(oyun, oyun)
            self.assertEqual(self.esl.oyun_basliktan(baslik, "2026-12-01T00:00:00Z"), oyun, baslik)
            self.assertFalse(self.esl.baska_oyun(baslik, oyun, "2026-12-01T00:00:00Z"), baslik)

    def test_surum_numarasi_baska_oyun_degil(self):
        for baslik, oyun in (("Cyberpunk 2077 2.0 on the RTX 3060 Ti!", 1091500), ("GTX 1060 | Dota 2, 7.0 Update | 1080p", 570)):
            self.assertFalse(self.esl.baska_oyun(baslik, oyun), baslik)

    def test_uygulamada_olmayan_ayar_okunmaz(self):
        for metin in ("1080p Ultra Low", "1080p Low / NIS", "1080p Minimum NIS Quality Low", "1080p Low RSR", "1080p Low / Half Res",
                      "1080p Low (interlaced)", "1080p Low Render Resolution", "1080p Low + Graphics Mod", "1080p High mods",
                      "1080p Modded Ultra", "1080p Low / TAA Q", "1080p Low / TAA Quality", "1080p Low TAA B", "1080p Low TAA Balanced",
                      "1080p Low TAA P", "1080p Low TAA (Performance)", "1080p Low TAA UP"):
            self.assertIsNone(Y.bolum_etiketi(metin), metin)

    def test_uygulamadaki_ayar_okunur(self):
        for metin, ayar in (("1080p Ultra NIS N", "ultra"), ("1080p Ultra NIS Native", "ultra"), ("1080p Low TAA", "dusuk"),
                            ("1080p TAA Low", "dusuk"), ("1080p High / TAA / Quality textures", "yuksek"), ("1080p Ultra 4xMSAA", "ultra"),
                            ("1080p Low Performance Mode", "dusuk")):
            e = Y.bolum_etiketi(metin)
            self.assertEqual((e["ayar"], e["olcekleme"]), (ayar, "kapali"), metin)
        self.assertTrue(Y.bolum_etiketi("1080p Low Performance Mode")["performans_modu"])
        self.assertIsNotNone(Y.bolum_etiketi("1080p High / Sodium mod", shader=True), "Minecraft'ta mod ayrı işlenir")

    def test_afmf_kare_uretimidir(self):
        for metin in ("1080p Ultra AFMF", "1080p Ultra / AFMF2", "1080p Ultra AFMF 2"):
            self.assertTrue(Y.bolum_etiketi(metin)["fg"], metin)
        self.assertEqual(open(Y.__file__, encoding="utf-8").read().count("|mfg)"), 0, "iki yerde de aynı ifade")

    def test_ayar_farkli_kayit_yeniden_okunmaz(self):
        k = {"durum": "otomatik", "ornek": "bekliyor", "kesit": [1, 2], "not": "x"}
        Y.oyun_yuzunden_kontrol(k, Y.AYAR_FARKLI)
        self.assertEqual(k, {"durum": "kontrol", "not": "x; ayar uygulamada yok"})
        self.assertTrue(Y.yanlis_oyun_mu(k))


class BulunanBolumZamani(unittest.TestCase):
    """bul_ve_oku: Gemini 11:44'ü 1144 yazınca bölüm 1144. saniye sanılıyordu (55 kayıt)."""

    def zaman(self, sure, *ciftler):
        b = [{"etiket": "1080p Ultra", "bas": bas, **({"son": son} if son is not None else {})} for bas, son in ciftler]
        return [x and (x["bas"], x["son"]) for x in Y.Gemini.bolumler_cevaptan({"bolumler": b}, sure)]

    def test_dakika_saniye_yazilmis_sayi(self):
        self.assertEqual([x[0] for x in self.zaman(986, (14, 218), (224, 438), (444, 707), (715, 914), (1409, 1624))],
                         [14, 144, 284, 435, 849])
        self.assertEqual(self.zaman(986, (1144, None)), [(704, 986)], "süre çevrilmez")

    def test_saniye_oldugu_gibi(self):
        self.assertEqual(self.zaman(400, (30, 200), (205, None)), [(30, 200), (205, 400)])
        self.assertEqual(self.zaman(400, (30, 200), (205, 405)), [(30, 200), (205, 405)], "5 sn taşma olağan")
        self.assertEqual(self.zaman(400, (30, 175), (180, 420)), [(30, 175), (180, 420)], "175 dakika-saniye olamaz")

    def test_metin(self):
        self.assertEqual(self.zaman(5000, ("0:30", "3:20"), ("11:44", None), ("1:02:03", "1:05:00")),
                         [(30, 200), (704, 5000), (3723, 3900)])
        self.assertEqual(self.zaman(400, ("bozuk", "3:20"), ("1:xx", "3:20"), ("30", "200")), [None, None, (30, 200)])

    def test_videonun_sonundan_sonraki_bolum_atilir(self):
        self.assertEqual(self.zaman(400, ("6:40", "7:00"), ("0:30", "2:00"), (475, 480)), [None, (30, 120), None])

    def test_istem_dakika_saniye_ister(self):
        gem, istem = Y.Gemini.__new__(Y.Gemini), []
        gem.gonderilen = gem.sure = 0
        gem._sor = lambda v, i, **k: istem.append(i) or {"bolumler": []}
        gem.bul_ve_oku("v")
        self.assertIn('"bas": "0:30", "son": "3:20"', istem[0])
        self.assertIn("m:ss", istem[0])
        self.assertNotIn("end seconds", istem[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
