"""
0.10.0 veri hazırlığı testleri: kanıtlı FPS, Steam bilgisi, FPS aralığı / %1 low, kalıcı parça numaraları.
Ağa çıkılmaz (Steam yanıtları sahte). Kullanım:  python motor/test_veri_010.py
"""
import contextlib
import functools
import hashlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import unittest.mock
import urllib.parse
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kanit  # noqa: E402
import parca_no  # noqa: E402
import parca_uret  # noqa: E402
import parcalar  # noqa: E402
import steam_ek  # noqa: E402
import topluluk_kalibrasyon  # noqa: E402
import uygulama_verisi  # noqa: E402
import yazili_inceleme  # noqa: E402
import gunluk  # noqa: E402  (arac/; kanit yolu ekler)
import youtube_fps  # noqa: E402

ZWORMZ = "UCYcVUqtQ0Bjl_h9qyWu969Q"
YENI_ALANLAR = {"kanit", "steam", "aralik", "lowOran", "fpsKilidi", "rekabetci", "karma", "kartSarti", "islemciSarti"}


def tam_kanit(o):
    """Oyunun tam YouTube test listesi: "kalibrasyon.kanit" (varsa), yoksa üst düzey "kanit" (uygulama Oyun.fromJson)"""
    kal = o.get("kalibrasyon")
    return kal["kanit"] if isinstance(kal, dict) and isinstance(kal.get("kanit"), list) else o.get("kanit", [])


def oku(yol):
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


# Kural A'nın almadığı üç boyutlu oyunlar (uygulama_verisi.HAFIF_DISI ile aynı olmalı: HafifOyunlar)
UC_BOYUTLU = {1971650, 2066020, 769950, 35720, 35700, 423230, 314660, 250320, 557340, 1046930, 489520, 880940, 1455840, 1258080}


def hafif_mi(o):
    """Kural A'nın bağımsız yazımı: oyun kendiliğinden "ek": {"gpu": 1.6} alır mı (yayındaki satırdan; "ek"ine bakılmaz)"""
    kal = o.get("kalibrasyon") or {}
    if "k" in o or "karma" in o or "k" in kal or "kc" in kal or o["id"] in UC_BOYUTLU:
        return False
    hafif = ("metroidvania pixel_graphics 2d_platformer side_scroller card_game deckbuilding roguelike_deckbuilder hand_drawn "
             "board_game idler visual_novel bullet_hell").split()
    agir = ("first_person third_person third_person_shooter fps 3d_platformer realistic vr automobile_sim flight racing driving "
            "open_world_survival_craft immersive_sim walking_simulator massively_multiplayer mmorpg voxel cinematic space "
            "character_action_game spectacle_fighter 2d_fighter fighting").split()
    e = o.get("etiket") or []
    return any(x in e for x in hafif) and not any(x in e for x in agir) and ((o.get("min") or {}).get("gpu") or 0) <= 20


def olcum(**k):
    o = {"video": "vid1", "kanal": ZWORMZ, "bas": 30, "oyun_id": 100, "gpu": "RTX 4060", "cpu": "AMD Ryzen 7 9800X3D",
         "ram": 32, "cozunurluk": 1080, "ayar": "ultra", "olcekleme": "kapali", "olcekleyici": None, "fg": False,
         "rt": False, "fps": 100.0, "low1": 80.0, "durum": "otomatik", "tarih": "2026-12-01", "baslik": "Video adı"}
    o.update(k)
    return o


@contextlib.contextmanager
def gunluk_hat(klasor, olcumler=None, elle=(), ayar=None):
    """Günlük işin sırası geçici klasörde: ölçümler -> topluluk_kalibrasyon.calistir -> (blok içinde)
    uygulama_verisi.main. Üretim, data/'daki son günlük güncellemenin katsayılarını değil bu ölçümlerden hesaplananları
    okur: YouTube işi yeni ölçüm kaydedip günlük güncelleme henüz çalışmamışken de ölçüm ile katsayı tutarlıdır.
    olcumler: sabit örnek ölçümler (elle: yanlarındaki elle okumalar); None ise data/youtube/olcumler.json ve
    elle_okumalar.json (kullanıcı grupları son bilinenlerden)."""
    TK = topluluk_kalibrasyon
    yol = {ad: os.path.join(klasor, "hat_" + ad + ".json")
           for ad in ("ayar", "katsayi", "cpu", "kilit", "karar", "son", "karma")}
    yamalar = []
    if olcumler is None:
        for ad, asil in (("katsayi", TK.CIKTI), ("son", TK.SON_OZET)):
            if os.path.exists(asil):
                shutil.copyfile(asil, yol[ad])
    else:
        yol["olcumler"], yol["elle"] = os.path.join(klasor, "olcumler.json"), os.path.join(klasor, "elle_okumalar.json")
        for ad, veri in (("olcumler", olcumler), ("elle", list(elle)), ("ayar", ayar or {"kalibrasyona_kat": True})):
            with open(yol[ad], "w", encoding="utf-8") as f:
                json.dump(veri, f)
        yamalar += [mock.patch.object(TK, "youtube_gruplari",
                                      functools.partial(TK.youtube_gruplari, yol["olcumler"], yol["ayar"])),
                    mock.patch.object(kanit, "olcumleri_oku", functools.partial(kanit.olcumleri_oku, yol["olcumler"]))]
    yamalar += [mock.patch.object(TK, ad, functools.partial(getattr(TK, ad), yol["katsayi"]))
                for ad in ("katsayilar", "tavanli_kalibrasyonlar", "guven_bilgisi", "harita_katsayilari")]
    yamalar.append(mock.patch.object(TK, "kararlari_oku", functools.partial(TK.kararlari_oku, yol["karar"])))
    yamalar.append(mock.patch.object(TK, "karma_oku", functools.partial(TK.karma_oku, yol["karma"])))
    with contextlib.ExitStack() as s:
        for p in yamalar:
            s.enter_context(p)
        TK.calistir(lambda: None if olcumler is None else [], os.path.join(TK.KOK, "yayin"), cikti=yol["katsayi"],
                    cpu_cikti=yol["cpu"], son_ozet=yol["son"], kilit_cikti=yol["kilit"], kararlar_cikti=yol["karar"],
                    karma_cikti=yol["karma"])
        yield


class OnaysizTahmineKapali(unittest.TestCase):
    """ayar.json "genis_arama.tahmine_kat" false: gerçek ölçümlere girebilecek onaysız okumalar eklense de katsayılar, kararların
    geri kalanı ve yayin/ birebir aynı kalır; true iken aynı okumalar tahmine girer (deneme gerçekten bir şey ölçüyor)."""

    def uret(self, ek, kat):
        olcumler, elle = (oku(os.path.join(uygulama_verisi.KOK, "data", "youtube", a)) for a in ("olcumler.json", "elle_okumalar.json"))
        olcumler = [k for k in olcumler if not k.get("onaysiz")]     # gerçek onaysız okumalar deneyi bozmasın
        asil = oku(os.path.join(uygulama_verisi.KOK, "data", "youtube", "ayar.json"))
        with tempfile.TemporaryDirectory() as g, contextlib.redirect_stdout(io.StringIO()), \
                gunluk_hat(g, olcumler + ek, elle, {**asil, "genis_arama": {"acik": True, "tahmine_kat": kat}}):
            uygulama_verisi.main(g)
            cikti = {}
            for ad in ("oyunlar.json", "hat_katsayi.json", "hat_karma.json", "hat_cpu.json", "hat_kilit.json", "hat_karar.json"):
                with open(os.path.join(g, ad), "rb") as f:
                    cikti[ad] = f.read()
        return cikti

    def test_kapaliyken_yayin_ve_katsayilar_birebir_ayni(self):
        oyunlar = oku(os.path.join(uygulama_verisi.KOK, "yayin", "oyunlar.json"))
        olculen = {k["oyun_id"] for k in kanit.olcumleri_oku()}
        o = next(o for o in oyunlar if o["id"] not in olculen and "k" not in o and not o.get("fpsKilidi") and not o.get("ek")
                 and (o.get("oner") or {}).get("gpu", 0) > 60 and (o.get("oner") or {}).get("cpu", 0) < 80)
        parca = oku(os.path.join(uygulama_verisi.KOK, "yayin", "parcalar.json"))
        TK, cpu = topluluk_kalibrasyon, next(c for c in parca["cpu"] if c["ad"] == "AMD Ryzen 7 9800X3D")

        def kayit(gpu, video, kanal):
            g = next(x for x in parca["gpu"] if x["ad"] == gpu)
            t = TK.gpu_tahmini(o, TK.pc_olustur(g, cpu, 16, None), "yuksek")[0]
            return olcum(video=video, kanal="UC" + kanal, kanal_adi=kanal, onaysiz=True, durum="kontrol", okuma_onayi="avg",
                         oyun_id=o["id"], gpu=gpu, cpu=cpu["ad"], ram=16, ayar="yuksek", fps=round(t * 1.2, 1))
        ek = [kayit("GTX 1650", "onaysizVid1", "Kanal A"), kayit("RTX 3060 12GB", "onaysizVid2", "Kanal B")]
        once, kapali, acik = self.uret([], False), self.uret(ek, False), self.uret(ek, True)
        karar = {ad: json.loads(c.pop("hat_karar.json")) for ad, c in (("once", once), ("kapali", kapali), ("acik", acik))}
        self.assertEqual(karar["kapali"], {**karar["once"], "onaysizVid1@30": "kanal", "onaysizVid2@30": "kanal"})
        for ad, icerik in once.items():
            self.assertTrue(icerik == kapali[ad], f"{ad} değişti")      # assertEqual megabaytlarca fark yazardı
        yeni = {x["id"]: x for x in json.loads(acik["oyunlar.json"])}
        eski = {x["id"]: x for x in json.loads(once["oyunlar.json"])}
        self.assertEqual([i for i in eski if eski[i] != yeni[i]], [o["id"]], "açıkken yalnız o oyunun kaydı değişir")
        self.assertGreater(yeni[o["id"]]["k"], 1)
        self.assertEqual({x["kanal"] for x in tam_kanit(yeni[o["id"]])}, {"Kanal A", "Kanal B"})
        self.assertEqual(once["hat_karma.json"], acik["hat_karma.json"], "kart düzeltmesi ve ayar çarpanları aynı")


class FifaTakmaVeSira(unittest.TestCase):
    def test_fc27_takma_adlari(self):
        self.assertEqual(uygulama_verisi.TAKMA[4080220], ["fifa", "fifa27", "fc27", "eafc"])

    def test_elle_once_al(self):
        out = [{'id': i} for i in (1, 3405690, 2, 4080220, 5)]
        self.assertEqual([o['id'] for o in uygulama_verisi.elle_once_al(out)], [1, 4080220, 3405690, 2, 5])
        zaten = [{'id': 4080220}, {'id': 3405690}]
        self.assertEqual([o['id'] for o in uygulama_verisi.elle_once_al(zaten)], [4080220, 3405690])
        self.assertEqual([o['id'] for o in uygulama_verisi.elle_once_al([{'id': 4080220}])], [4080220])

    def test_yayinda_fifa_aramasi(self):
        oyunlar = json.load(open(os.path.join(os.path.dirname(__file__), '..', 'yayin', 'oyunlar.json'), encoding='utf-8'))
        oyunlar = oyunlar['oyunlar'] if isinstance(oyunlar, dict) else oyunlar
        fifa = [o['id'] for o in sorted(oyunlar, key=lambda o: o['sira']) if 'fifa' in o.get('takma', [])]
        self.assertEqual(fifa[:2], [4080220, 3405690])


class Kanit(unittest.TestCase):
    def test_alanlar_ve_kanal_adi(self):
        k = kanit.kanitlar([olcum(fps=113.6, low1=96.4)])[100]
        self.assertEqual(k, [{"v": "vid1", "t": 30, "kanal": "zWORMz Gaming", "gpu": "RTX 4060",
                              "cpu": "AMD Ryzen 7 9800X3D", "coz": 1080, "ayar": "ultra", "fps": 114, "low1": 96}])

    def test_video_basligi_saklanmaz(self):
        k = kanit.kanitlar([olcum()])[100][0]
        self.assertNotIn("baslik", k)
        self.assertNotIn("title", json.dumps(k))

    def test_sadece_otomatik_ve_onayli(self):
        d = kanit.kanitlar([olcum(durum="kontrol", gpu="A"), olcum(durum="otomatik", gpu="B"),
                            olcum(durum="onayli", gpu="C"), olcum(durum="red", gpu="D")])
        self.assertEqual(sorted(x["gpu"] for x in d[100]), ["B", "C"])

    def test_olcekleme_fg_rt_acik_olanlar_katilmaz(self):
        d = kanit.kanitlar([olcum(olcekleme="kalite"), olcum(fg=True, bas=40), olcum(rt=True, bas=50),
                            olcum(dlss5=True, bas=60), olcum(performans_modu=True, bas=70)])
        self.assertEqual(d, {})

    def test_ayni_kart_ve_ayarda_en_yenisi(self):
        d = kanit.kanitlar([olcum(video="eski", tarih="2026-10-01", fps=90),
                            olcum(video="yeni", tarih="2026-12-01", fps=95),
                            olcum(video="orta", tarih="2026-11-01", fps=92),
                            olcum(video="eski", tarih="2026-10-01", ayar="dusuk", fps=150)])
        self.assertEqual([(x["v"], x["ayar"]) for x in d[100]], [("yeni", "ultra"), ("eski", "dusuk")])

    def test_oyun_basina_en_fazla_12_en_yeniler(self):
        liste = [olcum(gpu=f"Kart {i}", tarih=f"2026-11-{i + 1:02d}") for i in range(20)]
        d = kanit.kanitlar(liste)[100]
        self.assertEqual(len(d), 12)
        self.assertEqual(d[0]["gpu"], "Kart 19")
        self.assertEqual(d[-1]["gpu"], "Kart 8")

    def test_low1_yoksa_alan_yazilmaz(self):
        self.assertNotIn("low1", kanit.kanitlar([olcum(low1=None)])[100][0])

    def test_oyunlar_ayri(self):
        d = kanit.kanitlar([olcum(oyun_id=1), olcum(oyun_id=2)])
        self.assertEqual(set(d), {1, 2})

    def test_dislanan_olcum_katilanin_yerini_almaz(self):
        """17.12.2026 Fortnite: doğrulanmamış kanalın (dis: kanal) daha yeni okuması aynı kart / çözünürlük / ayardaki
        kalibrasyona giren okumayı listeden düşürüyordu; guven.youtube 4, katılan test 3 görünüyordu."""
        liste = [olcum(video="zw", bas=813, ayar="dusuk", tarih="2026-12-16", fps=181),
                 olcum(video="ti", bas=12, ayar="dusuk", tarih="2026-12-17", fps=202),
                 olcum(video="ti", bas=306, ayar="yuksek", tarih="2026-12-17", fps=90)]
        d = kanit.kanitlar(liste, {"zw@813": "k", "ti@12": "kanal", "ti@306": "kanal"})[100]
        self.assertEqual([(x["v"], x["t"], x.get("dis")) for x in d], [("ti", 306, "kanal"), ("zw", 813, None)])

    def test_katilan_olcumler_ayni_anahtarda_da_hepsi_listede(self):
        """Kalibrasyona giren her ölçüm guven.youtube'da sayılır: aynı kart + ayardaki iki katılan da listelenir."""
        liste = [olcum(video="a", tarih="2026-12-01"), olcum(video="b", tarih="2026-12-02"),
                 olcum(video="c", tarih="2026-12-03", durum="otomatik")]
        d = kanit.kanitlar(liste, {"a@30": "k", "b@30": "kc", "c@30": "cpu"})[100]
        self.assertEqual([(x["v"], x.get("dis")) for x in d], [("b", None), ("a", None)])

    def test_12_siniri_once_katilanlar(self):
        liste = ([olcum(video=f"d{i}", gpu=f"D {i}", tarih="2026-12-10") for i in range(10)]
                 + [olcum(video=f"k{i}", gpu=f"K {i}", tarih="2026-11-01") for i in range(5)])
        kararlar = {**{f"d{i}@30": "kanal" for i in range(10)}, **{f"k{i}@30": "k" for i in range(5)}}
        d = kanit.kanitlar(liste, kararlar)[100]
        self.assertEqual(len(d), 12)
        self.assertEqual(sum("dis" not in x for x in d), 5)

    def test_tahminden_uzak_katilmayan_test_gizlenir(self):
        """Dota 2, RTX 3050 Laptop (27.12.2026): 219 FPS'lik tahminin altında "GTX 1060, Ultra, 105, tahmine katılmadı" yazıyordu"""
        liste = [olcum(video="yeni", gpu="A", tarih="2026-12-10", fps=40), olcum(video="eski", gpu="A", tarih="2026-12-01", fps=95),
                 olcum(video="tek", gpu="B", fps=40), olcum(video="giren", gpu="C", fps=40),
                 olcum(video="uzak", gpu="C", tarih="2026-12-10", fps=41), olcum(video="yakin", gpu="D", fps=80)]
        kararlar = {f"{v}@30": "cpu" for v in ("yeni", "eski", "tek", "uzak", "yakin")} | {"giren@30": "k"}
        gizlenen = []
        d = kanit.kanitlar(liste, kararlar, uzak=lambda k: 100 if k["fps"] < 50 else None, gizlenen=gizlenen)[100]
        self.assertEqual({x["v"]: x.get("dis") for x in d}, {"eski": "cpu", "giren": None, "yakin": "cpu"},
                         "katılan hep görünür; uzak olanın yerine aynı kartın tahmine yakın eski testi geçer")
        self.assertEqual([(k["video"], t) for k, t in gizlenen], [("yeni", 100), ("tek", 100)], "yerine katılan test görünen sayılmaz")

    def test_modlu_test_kalibrasyon_birakana_kadar_gorunur(self):
        """Modlu Minecraft testi listede yok; ama kalibrasyon onu hâlâ sayıyorsa (işaretten sonra günlük iş henüz çalışmadı)
        güven sayısı ile liste çelişmesin, yoksa oyun listesi hiç yazılamaz"""
        modlu = [olcum(oyun_id=-4, mod="OptiFine")]
        for karar, bekle in (("k", 1), ("kc", 1), ("mod", 0), ("diger", 0), (None, 0)):
            kararlar = {"baska@1": "k", **({"vid1@30": karar} if karar else {})}
            self.assertEqual(len(kanit.kanitlar(modlu, kararlar).get(-4, [])), bekle, karar)

    def test_eski_surum_testi_kalibrasyon_birakana_kadar_gorunur(self):
        """Yenilenen oyunun (The Witcher 3 Remastered) eski sürümünden test listede yok; "mod"daki gibi, kalibrasyon onu hâlâ
        sayıyorsa o gün görünür kalır"""
        eski = [olcum(oyun_id=292030, eski_surum=True)]
        for karar, bekle in (("k", 1), ("kc", 1), ("diger", 0), (None, 0)):
            kararlar = {"baska@1": "k", **({"vid1@30": karar} if karar else {})}
            self.assertEqual(len(kanit.kanitlar(eski, kararlar).get(292030, [])), bekle, karar)
        uc = [olcum(video=v, fps=100, low1=50) for v in "abc"]
        self.assertEqual(kanit.low_oranlari(uc)[0], {100: 0.5})
        self.assertEqual(kanit.low_oranlari(uc + [olcum(video=v, fps=100, low1=90, eski_surum=True) for v in "defg"]), ({100: 0.5}, 0.5))

    def test_uzaklik_denetimi(self):
        """Yayınlanan tahminle aynı kart, işlemci, RAM ve ayar; oran iki yönde de 1,5"""
        oyun = {"id": 100, "min": {"gpu": 20.0, "cpu": 20.0, "ram": 8.0}, "oner": {"gpu": 50.0, "cpu": 50.0, "ram": 16.0}}
        parcalar = {"gpu": [{"ad": "G", "puan": 100.0, "vram": 8}], "cpu": [{"ad": "C", "puan": 20.0}], "eskiAdlar": {"Eski G": "G"}}
        uzak = kanit.uzaklik_denetimi([oyun], parcalar)
        k = olcum(gpu="G", cpu="C", ayar="yuksek", ram=16)   # Yüksek: işlemci tavanı iki kuralda da aynı (F.TAVAN_AYAR 1,0)
        self.assertEqual([uzak({**k, "fps": f}) for f in (26, 27, 40, 60, 61)], [40, None, None, None, 40])     # işlemci tavanı 40
        self.assertEqual(uzak({**k, "gpu": "Eski G", "fps": 100}), 40)
        kart = kanit.F.tahmin(oyun, kanit.F.pc_olustur(parcalar["gpu"][0], {"puan": 999.0}), "yuksek")[0]
        self.assertGreater(kart, 60)
        self.assertIsNone(uzak({**k, "cpu": None, "fps": kart}), "işlemcisi bilinmeyen testte işlemci tavanı sayılmaz")
        self.assertEqual(uzak({**k, "cpu": None, "fps": 40}), kart)
        self.assertEqual(uzak({**k, "cpu": "listede yok", "fps": 40}), kart)
        self.assertEqual(uzak({**k, "ram": 8, "fps": 60}), 35)                       # önerilenin altındaki RAM tahmini düşürür
        for ek in ({"cozunurluk": 2160}, {"gpu": "listede yok"}, {"oyun_id": 5}, {"ayar": None}):
            self.assertIsNone(uzak({**k, "fps": 5, **ek}), ek)                       # karşılaştırılacak tahmin yok: gizlenmez

    def test_kalibrasyonda_kullanilmayan_kanit_isaretlenir(self):
        """14.12.2026: "dis" = tahmine katılmama nedeni; k / kc'ye katılan ya da kararı bilinmeyen ölçümde yok."""
        liste = [olcum(video=v, bas=i, gpu=f"Kart {i}") for i, v in enumerate("abcdef")]
        kararlar = {"a@0": "k", "b@1": "kc", "c@2": "cpu", "d@3": "kanal", "e@4": "tuhaf"}
        d = {x["v"]: x.get("dis") for x in kanit.kanitlar(liste, kararlar)[100]}
        self.assertEqual(d, {"a": None, "b": None, "c": "cpu", "d": "kanal", "e": "diger", "f": None})
        self.assertNotIn("dis", json.dumps(kanit.kanitlar(liste)))          # kararsız: eski biçim
        self.assertEqual([kanit.dis_kodu(x) for x in (None, "k", "kc", "coz", "x")], [None, None, None, "coz", "diger"])


class ElleOkumaKaniti(unittest.TestCase):
    """data/youtube/elle_okumalar.json kayıtları da kanıt olarak görünür (kanal adı, kart, ayar, video)."""
    ELLE = {"video": "elle1", "bas": 36, "oyun_id": 100, "gpu": "GTX 1650", "cpu": "Intel Core i5-14400F", "ram": 32,
            "cozunurluk": 1080, "ayar": "ultra", "olcekleme": "kapali", "fg": False, "rt": False, "fps": 204.6, "low1": None,
            "durum": "onayli", "tarih": "2026-12-27", "kanal_adi": "Panda Benchmarks"}

    def oku(self, olcumler, elle):
        with tempfile.TemporaryDirectory() as d:
            for ad, veri in (("olcumler", olcumler), ("elle_okumalar", elle)):
                with open(os.path.join(d, ad + ".json"), "w", encoding="utf-8") as f:
                    json.dump(veri, f)
            return kanit.olcumleri_oku(os.path.join(d, "olcumler.json"))

    def test_kanitta_gorunur(self):
        d = kanit.kanitlar(self.oku([olcum(oyun_id=5)], [self.ELLE]), {"elle1@36": "k", "vid1@30": "k"})
        self.assertEqual(d[100], [{"v": "elle1", "t": 36, "kanal": "Panda Benchmarks", "gpu": "GTX 1650",
                                   "cpu": "Intel Core i5-14400F", "coz": 1080, "ayar": "ultra", "fps": 205}])
        self.assertIn(5, d)

    def test_kullanilmayan_okuma_isaretlenir(self):
        d = kanit.kanitlar(self.oku([], [self.ELLE]), {"elle1@36": "diger"})
        self.assertEqual(d[100][0]["dis"], "diger")

    def test_kalibrasyon_henuz_karar_vermediyse_gosterilmez(self):
        """Yeni eklenen okuma, ilk günlük işe kadar (oyun isteği işi listeyi daha önce de yazar) güven sayısında yok:
        katılmış gibi gösterilirse sayılar çelişir ve liste hiç yazılmaz."""
        self.assertNotIn(100, kanit.kanitlar(self.oku([], [self.ELLE]), {"baska@1": "k"}))
        self.assertNotIn(100, kanit.kanitlar(self.oku([], [self.ELLE]), {}))

    def test_onaysiz_olcum_ancak_tahmine_girince_gorunur(self):
        """Geniş aramayla bulunan kanal ("onaysiz"): adı kanal kimliği değil "kanal_adi"; aynı video elle okunduysa elle okuma"""
        o = olcum(video="yab", kanal="UCyabanci", kanal_adi="Yabancı Kanal", onaysiz=True, durum="kontrol", okuma_onayi="avg")
        for karar in ("kanal", "cpu", "diger", None):
            self.assertNotIn(100, kanit.kanitlar(self.oku([o], []), {"x@1": "k", **({"yab@30": karar} if karar else {})}), karar)
        for karar in ("k", "kc"):
            d = kanit.kanitlar(self.oku([o], []), {"yab@30": karar})[100]
            self.assertEqual([(x["v"], x["kanal"], "dis" in x) for x in d], [("yab", "Yabancı Kanal", False)])
        ayni = {**o, "video": "elle1", "bas": 36, "fps": 999.0}
        self.assertEqual([x["fps"] for x in kanit.kanitlar(self.oku([ayni], [self.ELLE]), {"elle1@36": "k"})[100]], [205])
        self.assertEqual(kanit.low_oranlari([o] * 5), ({}, kanit.VARSAYILAN_LOW), "%1 low oranına katılmaz")

    def test_ayni_video_bir_kez(self):
        oto = olcum(video="elle1", bas=90)
        self.assertEqual(self.oku([oto], [self.ELLE]), [oto])


class TavanDuzeltmesi(unittest.TestCase):
    """27.12.2026'da düzeltilen 7, 01.01.2027'de düzeltilen 3 oyun (data/gereksinim_duzeltme.json): düzeltme tahmini indirir ama kimseyi haksız yere
    "Kaldırmaz"a düşürmez. Bütün hat, düzeltmelerle ve onlarsız."""
    OYUNLAR = (570, 289070, 49520, 304930, 264710, 255710, 1030300, 949230, 1142710, 364360)

    def test_minimumu_karsilayan_hicbir_sistem_28in_altina_inmez(self):
        sys.path.insert(0, os.path.join(uygulama_verisi.KOK, "site"))
        import fps_motoru as F
        TK = topluluk_kalibrasyon
        hepsi = TK.gereksinim_duzeltmeleri()
        eski = {a: ek for a, ek in hepsi.items() if a not in self.OYUNLAR}
        (once, g0, _), (sonra, g1, cpu) = (ElleOkumaHatti.hat(oku(TK.YT_OLCUMLER), oku(TK.ELLE_OKUMALAR), c) for c in (eski, hepsi))
        islemciler = {c["puan"]: c for c in cpu.values()}.values()          # aynı puan aynı tahmin
        inen, bakilan = [], 0
        for a in self.OYUNLAR:
            for ad, g in g1.items():
                for c in islemciler:
                    for ram in (8, 16):
                        pc = F.pc_olustur(g, c, ram)
                        if F.karsilar(pc, F._gereksinim(once[a].get("min"))):
                            bakilan += 1
                            f = F.tahmin(sonra[a], pc, "dusuk")[0]
                            if f < 28 <= F.tahmin(once[a], F.pc_olustur(g0[ad], c, ram), "dusuk")[0]:
                                inen.append((once[a]["ad"], ad, c["ad"], ram, f))
        self.assertGreater(bakilan, 100000)
        self.assertEqual(inen, [])


class ElleOkumaHatti(unittest.TestCase):
    """Günlük işin hattı gerçek elle okumalarla (27.12.2026). Okunan oyunların otomatik ölçümleri çıkarılır: "önce" =
    ölçümsüz, çarpansız oyun; yarın gelecek bir otomatik ölçüm karşılaştırmayı bozmasın."""
    # Okumaları tahminin üstünde olan 22 oyun: hiçbir kartta ve ayarda tahmin düşmemeli
    YUKSELEN = (3241660, 739630, 108600, 3164500, 548430, 3405690, 4080220, 1599340, -9, 2073620, 3527290, -7, 236390, 1172620,
                1966720, 275850, 632360, 601150, 1407200, 379720, 304390, 1167630)
    KARTLAR = ("UHD 620", "UHD 630", "Radeon 610M", "GT 1030", "GTX 1050 Ti")

    @classmethod
    def setUpClass(cls):
        TK = topluluk_kalibrasyon
        cls.okumalar = oku(TK.ELLE_OKUMALAR)
        okunan = {k["oyun_id"] for k in cls.okumalar}
        olcumler = [k for k in oku(TK.YT_OLCUMLER) if k.get("oyun_id") not in okunan
                    and k.get("video") not in {x["video"] for x in cls.okumalar}]
        cls.once = cls.hat(olcumler, [], {})
        cls.sonra = cls.hat(olcumler, cls.okumalar, TK.gereksinim_duzeltmeleri())

    @staticmethod
    def hat(olcumler, elle, carpanlar):
        """-> ({id: oyun}, {ad: kart}, {ad: işlemci}): iki kez üretilir, ikincisi birinciyle aynı olmalı"""
        TK, cikti = topluluk_kalibrasyon, []
        with mock.patch.object(TK, "gereksinim_duzeltmeleri", lambda *a: carpanlar), contextlib.redirect_stdout(io.StringIO()):
            for _ in range(2):
                with tempfile.TemporaryDirectory() as d, gunluk_hat(d, olcumler, elle):
                    uygulama_verisi.main(d)
                    oyunlar = oku(os.path.join(d, "oyunlar.json"))
                    parca_uret.yaz(d, no_yol=os.path.join(d, "no.json"))
                    p = oku(os.path.join(d, "parcalar.json"))
                cikti.append(oyunlar)
        assert cikti[0] == cikti[1]
        return {o["id"]: o for o in oyunlar}, {g["ad"]: g for g in p["gpu"]}, {c["ad"]: c for c in p["cpu"]}

    def test_okumalar_kanitta_ve_guven_sayisinda(self):
        oyunlar = self.sonra[0]
        self.assertEqual(uygulama_verisi.guven_kanit_tutarsizliklari(oyunlar.values()), [])
        uzak = kanit.uzaklik_denetimi(oyunlar.values(), {"gpu": list(self.sonra[1].values()), "cpu": list(self.sonra[2].values())})
        gizli = []
        for k in self.okumalar:
            liste = tam_kanit(oyunlar[k["oyun_id"]])
            x = next((x for x in liste if (x["v"], x["t"]) == (k["video"], k["bas"])), None)
            if x is None and sum("dis" not in y for y in liste) >= kanit.EN_FAZLA_KANIT:
                continue                  # liste dolu: tahmine katılan okuma da sığmayabilir (sayısı "guven"de)
            if x is None:                 # tahmine katılmayıp tahminden uzak olan (kanit.uzaklik_denetimi)
                self.assertTrue(uzak(k), k)
                gizli.append(k)
            else:
                self.assertEqual((x["kanal"], x["gpu"], x["ayar"]), (k["kanal_adi"], k["gpu"], k["ayar"]))
        self.assertLess(len(gizli), max(5, len(self.okumalar) // 100), gizli)

    def test_carpan_ek_alaninda_ve_karma_yazilir(self):
        """Çarpan eski sürümlerin de okuduğu "ek"te; karma çarpanlı oyuna da yazılır (sürüm farkı olan "ek"e yazılmaz)"""
        oyunlar, carpanlar = self.sonra[0], topluluk_kalibrasyon.gereksinim_duzeltmeleri()
        self.assertTrue(carpanlar)
        olculen = set()
        for a, ek in carpanlar.items():
            if oyunlar[a]["ek"].get("yazili"):      # üstüne yazılı inceleme çarpanı hesaplanan (YaziliIncelemeHatti)
                self.assertEqual((ek, oyunlar[a]["ek"]["tum"]), (topluluk_kalibrasyon.yazili_temelleri().get(a), ek["tum"]), a)
            else:
                self.assertEqual(oyunlar[a]["ek"], ek, a)
            if "k" in oyunlar[a] or "kc" in oyunlar[a].get("kalibrasyon", {}):   # yalnız tavana dayanan testi olan oyunda k yok
                olculen.add(a)
            self.assertEqual("karma" in oyunlar[a], a in olculen, a)
        self.assertGreater(len(olculen), 5)
        # Başka hiçbir oyuna "ek" yazılmaz. Minecraft ailesinde okumalardan önce yalnız elle yazılan fark durur, sonra ona ana
        # sayfanın k / kc'si katılır (temel_eki)
        TK = topluluk_kalibrasyon
        temeller = TK.surum_temelleri()
        aile = {*temeller, *temeller.values()}
        elle = {o["id"]: o.get("ek") for o in TK.surum_farklari([{"id": a} for a in aile])}
        for hat in (self.once[0], oyunlar):
            self.assertEqual({a for a, o in hat.items() if "ek" in o and a not in carpanlar and not hafif_mi(o)
                              and not o["ek"].get("yazili")}, aile)
        self.assertEqual({a: self.once[0][a]["ek"] for a in aile}, elle)
        tum = oyunlar[-4]["ek"]["tum"]
        for a in aile:
            self.assertAlmostEqual(oyunlar[a]["ek"]["gpu"] / elle[a]["gpu"], oyunlar[-4]["ek"]["gpu"] / elle[-4]["gpu"], delta=0.002)
            self.assertAlmostEqual(oyunlar[a]["ek"]["tum"], elle[a].get("tum", 1.0) * tum, places=2)

    def test_yukselen_oyunlarda_hicbir_tahmin_dusmez(self):
        """Eski sürümler (karma, fk ve kalibrasyon nesnesini okumaz) ve yeni sürüm"""
        sys.path.insert(0, os.path.join(uygulama_verisi.KOK, "site"))
        import fps_motoru as F
        kartlar = list(dict.fromkeys(self.KARTLAR + tuple(k["gpu"] for k in self.okumalar)))
        dusen, sayi = [], 0
        for eski in (False, True):
            atla = ("karma", "kalibrasyon") if eski else ()
            for a in self.YUKSELEN:
                once, sonra = ({x: v for x, v in y[0][a].items() if x not in atla} for y in (self.once, self.sonra))
                self.assertGreater(len([k for k in self.okumalar if k["oyun_id"] == a]), 1, a)
                for kart in kartlar:
                    for islemci in ("Intel Core i5-8250U", "Intel Core i5-10400F", "AMD Ryzen 7 7800X3D"):
                        for ram in (8, 16):
                            pc = [F.pc_olustur({**y[1][kart], **({"fk": 1.0} if eski else {})}, y[2][islemci], ram)
                                  for y in (self.once, self.sonra)]
                            for ayar in F.AYAR_SIRA:
                                e, s = F.tahmin(once, pc[0], ayar)[0], F.tahmin(sonra, pc[1], ayar)[0]
                                sayi += 1
                                if s < e:
                                    dusen.append((once["ad"], kart, islemci, ram, ayar, e, s))
        self.assertGreater(sayi, 10000)
        self.assertEqual(dusen, [])


class GuvenKanitTutarliligi(unittest.TestCase):
    """Uygulamanın varsayımı: guven.youtube (kalibrasyon.guven varsa o) = "dis"siz test sayısı (en fazla 12)."""

    def test_yayindaki_butun_oyunlarda_tutarli(self):
        oyunlar = oku(os.path.join(uygulama_verisi.KOK, "yayin", "oyunlar.json"))
        self.assertEqual(uygulama_verisi.guven_kanit_tutarsizliklari(oyunlar), [])

    def test_tutarsizlik_bulunur(self):
        fortnite = {"id": -3, "ad": "Fortnite", "guven": {"youtube": 4}, "kanit": [{"v": "a"}],
                    "kalibrasyon": {"kanit": [{"v": "a"}, {"v": "b"}, {"v": "c"}, {"v": "t", "dis": "kanal"}]}}
        kc = {"id": 1, "ad": "X", "guven": {"youtube": 1}, "kanit": [{"v": "a"}],
              "kalibrasyon": {"guven": {"youtube": 2}, "kanit": [{"v": "a"}, {"v": "b"}]}}
        cok = {"id": 2, "ad": "Y", "guven": {"youtube": 15}, "kanit": [{"v": str(i)} for i in range(12)]}
        self.assertEqual(uygulama_verisi.guven_kanit_tutarsizliklari([fortnite, kc, cok, {"id": 3, "ad": "Z"}]),
                         [(-3, "Fortnite", 4, 3)])

    def test_tutarsizsa_yayin_yazilmaz(self):
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(uygulama_verisi, "guven_kanit_tutarsizliklari",
                                   lambda out: [(-3, "Fortnite", 4, 3)]), \
                    contextlib.redirect_stdout(io.StringIO()) as cikti:
                rapor = uygulama_verisi.main(d)
            self.assertFalse(os.path.exists(os.path.join(d, "oyunlar.json")))
            self.assertFalse(os.path.exists(os.path.join(d, "surum.json")))
            self.assertIn("UYARI", cikti.getvalue())
            self.assertEqual(rapor["guven_tutarsiz"], [{"id": -3, "ad": "Fortnite", "guven": 4, "katilan": 3}])


class TemelSurum(unittest.TestCase):
    """Minecraft sürümleri (data/elle_oyunlar.json "temel": -4): ana oyunun k ve kc'si sürümün "ek"ine eklenir."""

    @staticmethod
    def _site():
        import importlib.util
        yol = os.path.join(uygulama_verisi.KOK, "site", "fps_motoru.py")
        spec = importlib.util.spec_from_file_location("site_fps_motoru", yol)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m

    def test_k_ve_kc_eke_eklenir(self):
        out = [{"id": -4, "k": 1.5, "kalibrasyon": {"k": 2.0, "kc": 4.0, "kcAyar": 3.6}},   # kcAyar kalsaydı iki kez çarpılırdı
               {"id": -11, "ek": {"tum": 2.2}}, {"id": -13, "ek": {"gpu": 0.35}},
               {"id": -14, "ek": {"tum": 1.4}, "k": 1.1},   # kendi ölçümü de var: fark yine ana oyunun üstüne
               {"id": -15, "kalibrasyon": {"kanit": []}}]    # yalnız test listesi: ölçüm sayılmaz
        uygulama_verisi.temel_katsayilari(out, {-11: -4, -13: -4, -14: -4, -15: -4, -16: -4, -17: -99})
        o = {x["id"]: x for x in out}
        self.assertEqual(o[-11]["ek"], {"gpu": 0.5, "tum": 8.8})
        self.assertEqual(o[-13]["ek"], {"gpu": 0.175, "tum": 4.0})
        self.assertEqual((o[-14]["ek"], o[-14]["k"]), ({"gpu": 0.5, "tum": 5.6}, 1.1))
        self.assertEqual(o[-15]["ek"], {"gpu": 0.5, "tum": 4.0})
        for x in out[1:]:
            self.assertNotIn("kc", x)
            self.assertNotIn("guven", x)
        # Ana oyunun kc'si de "ek"e taşınır (kc'yi okumayan 0.10.3 ve öncesi aynı FPS'i görsün, sıra bozulmasın)
        self.assertEqual(o[-4], {"id": -4, "k": 1.0, "ek": {"gpu": 0.5, "tum": 4.0},
                                 "kalibrasyon": {"k": 1.0, "kc": 1.0}})

    def test_gecersiz_kalibrasyonda_ust_k_kc_yok(self):
        out = [{"id": 1, "k": 1.5, "kalibrasyon": {"k": 2.0, "kc": 0.5}}, {"id": 2, "ek": {"tum": 2.0}},
               {"id": 3, "kalibrasyon": {"k": 1.0, "kc": 1.0}}, {"id": 4, "ek": {"tum": 1.0}}]
        uygulama_verisi.temel_katsayilari(out, {2: 1, 4: 3})
        self.assertEqual(out[1]["ek"], {"gpu": 1.5, "tum": 2.0})
        self.assertNotIn("ek", out[3])   # katsayılar 1: "ek" kalkar

    def test_elle_oyunlarda_uc_minecraft_surumu(self):
        elle = oku(os.path.join(uygulama_verisi.KOK, "data", "elle_oyunlar.json"))
        self.assertEqual(sorted(o["appid"] for o in elle if o.get("temel") == -4), [-13, -12, -11])

    # 2026-12-22'de yayında katsayıya giren ölçümler (sabit: yeni ölçüm gelince test değişmesin)
    MINECRAFT = [olcum(oyun_id=i, video=v, bas=b, gpu=g, cpu=c, ayar="yuksek", fps=f, low1=None) for i, v, b, g, c, f in (
        (-4, "xMXdS3s3hO8", 52, "RTX 3070", "AMD Ryzen 7 5800X3D", 746.0),
        (-13, "ynXgLszi8rY", 742, "GTX 1080", "AMD Ryzen 9 5900X", 145.0),
        (-13, "eHW2Iru_YjU", 1037, "RX 570 4GB", "AMD Ryzen 9 5900X", 62.0),
        (-13, "J8YM0oMiF5o", 1226, "GTX 1050 Ti", "AMD Ryzen 9 5900X", 96.0),
        (-13, "6JdLONjyeC4", 1665, "GTX 1060 6GB", "AMD Ryzen 9 5900X", 114.0),
        (-13, "5bJpUNQzVtY", 199, "RX 6900 XT", "AMD Ryzen 9 5900X", 442.0))]

    def test_minecraft_sirasi_ve_rozet(self):
        """1.8.9 > 1.12-1.17 > güncel > Shader (her PC'de); ana oyunun ölçüm sayısı sürüme taşınmaz. Satırlar sabit
        ölçümlerden (MINECRAFT) günlük işin hattıyla üretilir."""
        F = self._site()
        with tempfile.TemporaryDirectory() as g, contextlib.redirect_stdout(io.StringIO()), \
                gunluk_hat(g, self.MINECRAFT):
            uygulama_verisi.main(g)
            uretilen = {o["id"]: o for o in oku(os.path.join(g, "oyunlar.json"))}
        elle = {o["appid"]: o for o in oku(os.path.join(uygulama_verisi.KOK, "data", "elle_oyunlar.json"))}
        self.assertEqual({elle[i]["temel"] for i in (-11, -12, -13)}, {-4})
        o = {i: uretilen[i] for i in (-4, -11, -12, -13)}
        parcalar = oku(os.path.join(uygulama_verisi.KOK, "yayin", "parcalar.json"))
        gpu = {p["ad"]: p for p in parcalar["gpu"]}
        cpu = {p["ad"]: p for p in parcalar["cpu"]}
        pcler = [{"gpu": 100, "cpu": 100, "ram": 16.0, "vram": 8.0},
                 F.pc_olustur(gpu["RTX 3060 12GB"], cpu["AMD Ryzen 5 5600"]),
                 F.pc_olustur(gpu["GTX 1650"], cpu["Intel Core i5-9400F"]),
                 F.pc_olustur(gpu["RTX 4070"], cpu["AMD Ryzen 7 7800X3D"])]
        # Sıra her kart + işlemci birleşiminde, üretilen satırlarla da korunur (999 FPS sınırında eşit olabilir);
        # "kalibrasyon"u okumayan 0.10.3 ve öncesinde de.
        eski = {i: {a: v for a, v in o[i].items() if a != "kalibrasyon"} for i in (-11, -12, -4, -13)}
        for surum, satirlar in (("yeni", o), ("0.10.3", eski)):
            for g in parcalar["gpu"][::9]:
                for c in parcalar["cpu"][::23]:
                    for coz in (1080, 1440):
                        fps = [F.tahmin(satirlar[i], F.pc_olustur(g, c), "yuksek", coz)[0]
                               for i in (-11, -12, -4, -13)]
                        self.assertEqual(fps, sorted(fps, reverse=True),
                                         f"{surum}: {g['ad']} + {c['ad']} {coz}p: {fps}")
        for pc in pcler:
            for ayar in F.AYAR_SIRA:
                fps = [F.tahmin(o[i], pc, ayar)[0] for i in (-11, -12, -4, -13)]
                self.assertEqual(fps, sorted(fps, reverse=True), f"{pc} {ayar}: {fps}")
                self.assertTrue(fps[0] > fps[1] or fps[1] == 999, f"{pc} {ayar}: {fps}")     # 999: motorun üst sınırı
                self.assertGreater(fps[2], fps[3], f"{pc} {ayar}: {fps}")
        self.assertNotEqual(F.kaynak_durumu(o[-4])["tur"], "gereksinim")
        for i in (-11, -12, -13):   # kendi ölçümü olan sürüm (2026-12-22: shader'lı testler -13'te) kendi sayısını gösterir
            d = F.kaynak_durumu(o[i])
            kendi = ((F._kal(o[i]) or o[i]).get("guven") or {}).get("olcum", 0)
            self.assertEqual((d["tur"] == "gereksinim", d["toplam"]), (kendi == 0, kendi), i)
        self.assertEqual({i: F.kaynak_durumu(o[i])["toplam"] for i in o}, {-4: 1, -11: 0, -12: 0, -13: 5})

    def test_modlu_testler_hesapta_ve_kanitta_yok(self):
        """-4 sayfası modsuz oyunu anlatır: Sodium / Iris / OptiFine kurulu test kayıtta kalır, kararı "mod" olur"""
        modlu = [{**k, "mod": "OptiFine"} if k["oyun_id"] == -4 else k for k in self.MINECRAFT]
        with tempfile.TemporaryDirectory() as g, contextlib.redirect_stdout(io.StringIO()), gunluk_hat(g, modlu):
            uygulama_verisi.main(g)
            o = {x["id"]: x for x in oku(os.path.join(g, "oyunlar.json"))}
            self.assertEqual(topluluk_kalibrasyon.kararlari_oku()["xMXdS3s3hO8@52"], "mod")
        self.assertEqual((tam_kanit(o[-4]), len(tam_kanit(o[-13]))), ([], 5))
        self.assertNotIn("guven", o[-4])

    def test_minecraft_baslangic_carpani(self):
        """Modsuz iki okuma gereksinimden çıkan tahminin 4-6 katı (27.12.2026): gpu 4,0. Çarpan 1.8.9 ve 1.12-1.17'ye de
        geçer; shader sayfası bugünkü sayılarında kalır. Günlük iş art arda çalışınca çarpan üst üste binmez."""
        F, TK = self._site(), topluluk_kalibrasyon
        elle = {o["appid"]: o.get("ek") for o in oku(TK.ELLE_OYUNLAR)}
        self.assertEqual({i: elle[i] for i in (-4, -11, -12, -13)},
                         {-4: {"gpu": 4.0}, -11: {"gpu": 4.0, "tum": 2.2}, -12: {"gpu": 4.0, "tum": 1.4}, -13: {"gpu": 0.62}})
        gunler = []
        olcumler, okumalar = ([k for k in oku(y) if k["oyun_id"] in elle and elle[k["oyun_id"]]]
                              for y in (TK.YT_OLCUMLER, TK.ELLE_OKUMALAR))
        with tempfile.TemporaryDirectory() as g, contextlib.redirect_stdout(io.StringIO()), gunluk_hat(g, olcumler, okumalar):
            cikti = {a: os.path.join(g, f"hat_{ad}.json") for a, ad in (
                ("cikti", "katsayi"), ("cpu_cikti", "cpu"), ("son_ozet", "son"), ("kilit_cikti", "kilit"),
                ("kararlar_cikti", "karar"), ("karma_cikti", "karma"))}
            for _ in range(3):        # her gün dünkü yayının üstüne: ilk tur -> kalibrasyon -> son tur
                uygulama_verisi.main(g)
                parca_uret.yaz(g, no_yol=os.path.join(g, "no.json"))
                TK.calistir(lambda: [], g, bugun="2026-12-27", **cikti)
                uygulama_verisi.main(g)
                gunler.append({o["id"]: o for o in oku(os.path.join(g, "oyunlar.json"))})
            p = oku(os.path.join(g, "parcalar.json"))
        aile = [[gun[i] for i in (-4, -11, -12, -13)] for gun in gunler]
        self.assertEqual(aile[0], aile[1])
        self.assertEqual(aile[1], aile[2])
        gpu, cpu = ({x["ad"]: x for x in p[t]} for t in ("gpu", "cpu"))
        for oyun, kart, islemci, ram, ayar, bekle in (
                (-4, "RTX 4060", "AMD Ryzen 7 5800X", 16, "yuksek", 540), (-4, "GTX 1650", "Intel Core i3-10100F", 16, "ultra", 161),
                (-4, "GT 1030", "AMD Ryzen 9 5900X", 16, "yuksek", 76), (-4, "UHD 630", "Intel Core i5-10400", 8, "dusuk", 48),
                (-13, "GTX 1060 6GB", "AMD Ryzen 9 5900X", 16, "yuksek", 103)):
            fps = F.tahmin(gunler[0][oyun], F.pc_olustur(gpu[kart], cpu[islemci], ram), ayar)[0]
            self.assertAlmostEqual(fps, bekle, delta=0.05 * bekle, msg=f"{oyun} {kart} {ayar}")

    def test_minecraft_sayfalari_yuksek_guven_almaz(self):
        """Sürümlü oyun ailesi (ana oyun + sürümleri) ölçütler geçse de "Güven: Yüksek" almaz: FPS sürüme, moda ve
        shader paketine göre çok değişir."""
        yayin = {o["id"]: o for o in oku(os.path.join(uygulama_verisi.KOK, "yayin", "oyunlar.json"))}
        with tempfile.TemporaryDirectory() as g, contextlib.redirect_stdout(io.StringIO()), gunluk_hat(g), \
                unittest.mock.patch.object(kanit, "guven_olcutleri", lambda *a: {str(i): {"hata": 1.0, "video": 9}
                                                                                 for i in yayin}), \
                unittest.mock.patch.object(kanit, "YUKSEK_OLCUM", 1):
            uygulama_verisi.main(g)
            uretilen = {o["id"]: o for o in oku(os.path.join(g, "oyunlar.json"))}

        def yuksek(o):
            return bool((o.get("guven") or {}).get("yuksek") or
                        ((o.get("kalibrasyon") or {}).get("guven") or {}).get("yuksek"))
        self.assertTrue(yuksek(uretilen[1091500]), "ölçüt sahtesi çalışıyor")
        for i in (-4, -11, -12, -13):
            self.assertFalse(yuksek(uretilen[i]), i)
            self.assertFalse(yuksek(yayin[i]), i)


class AralikVeLow(unittest.TestCase):
    def test_aralik(self):
        """Tek ölçüm ölçümsüz gibi (±%40); geliştiricinin kendi ölçümüyse ±%25"""
        self.assertEqual([kanit.aralik(n) for n in (None, 0, 1, 2, 4, 5, 30)], [0.40, 0.40, 0.40, 0.25, 0.25, 0.20, 0.20])
        self.assertEqual([kanit.aralik(n, True) for n in (1, 2, 4, 5)], [0.25, 0.25, 0.25, 0.20])

    def test_kalibrasyon_nesnesinin_araligi(self):
        for youtube, elle, beklenen in ((1, False, 0.40), (0, True, 0.25), (1, True, 0.25), (2, False, 0.25), (5, False, 0.20)):
            n = uygulama_verisi.kalibrasyon_nesnesi({"k": 1.2, "kc": 2.0, "youtube": youtube}, elle)
            self.assertEqual((n["k"], n["kc"], n["aralik"]), (1.2, 2.0, beklenen), (youtube, elle))
            self.assertNotIn("kcAyar", n)
        n = uygulama_verisi.kalibrasyon_nesnesi({"k": 1.2, "kc": 2.0, "kcAyar": 1.8, "youtube": 1}, False)
        self.assertEqual((n["kc"], n["kcAyar"]), (2.0, 1.8))

    def test_yuksek_guven_kurali(self):
        """en az 5 ölçüm, 3 video ve geri test medyan hatası en çok %15"""
        iyi = {"hata": 15.0, "video": 3}
        self.assertTrue(kanit.yuksek_guven(5, iyi))
        for olcum_, olcut in ((4, iyi), (None, iyi), (9, {"hata": 15.1, "video": 8}), (9, {"hata": 5, "video": 2}),
                              (9, None), (9, {}), (9, {"hata": None, "video": 5}), (9, "bozuk")):
            self.assertFalse(kanit.yuksek_guven(olcum_, olcut), (olcum_, olcut))

    def test_olcutler_dosyasi_yoksa_bos(self):
        self.assertEqual(kanit.guven_olcutleri(os.path.join("yok", "yok.json")), {})

    def test_low_az_gozlem_genele_yakin_cok_gozlem_kendine(self):
        """oran = (n x gözlemlerin ortancası + 3 x genel) / (n + 3); video = tek gözlem, 0 gözlemde kayıt yok"""
        genelci = [olcum(oyun_id=200, video=f"g{i}", low1=75, fps=100) for i in range(99)]
        for n, bekle in ((0, None), (1, 0.69), (3, 0.62), (12, 0.55)):
            oyun, genel = kanit.low_oranlari(genelci + [olcum(video=f"v{i}", low1=50, fps=100) for i in range(n)])
            self.assertEqual((oyun.get(100), genel), (bekle, 0.75), n)      # 0,6875 / 0,625 / 0,55

    def test_low_ayni_videonun_olcumleri_tek_gozlem(self):
        genelci = [olcum(oyun_id=200, video=f"g{i}", low1=75, fps=100) for i in range(99)]
        bes = [olcum(bas=i, low1=x, fps=100) for i, x in enumerate((50, 50, 50, 90, 90))]
        self.assertEqual(kanit.low_oranlari(genelci + bes)[0][100], kanit.low_oranlari(genelci + bes[:1])[0][100])
        # Başka video ikinci gözlemdir: (2 x 0,60 + 3 x 0,75) / 5
        self.assertEqual(kanit.low_oranlari(genelci + bes + [olcum(video="b", low1=70, fps=100)])[0][100], 0.69)

    def test_low_yazili_inceleme_tek_gozlem(self):
        genelci = [olcum(oyun_id=200, video=f"g{i}", low1=75, fps=100) for i in range(99)]
        oyun, genel = kanit.low_oranlari(genelci + [olcum(low1=50, fps=100)], {100: [0.7], 300: [0.9, 0.8]})
        self.assertEqual((oyun[100], oyun[300], genel), (0.69, 0.79, 0.75))      # (2x0,60+2,25)/5, (2x0,85+2,25)/5

    def test_low_incelemeler_dosyasi(self):
        with tempfile.TemporaryDirectory() as d:
            yol = os.path.join(d, "x.json")
            self.assertEqual(kanit.low_incelemeler(yol), {})
            for bozuk in ("{", "[]", "null", '{"oyunlar": 5}', '{"oyunlar": [5, {"appid": 1}, {"appid": "2", "oranlar": {"A": 0.8}},'
                          ' {"appid": 3, "oranlar": {"A": "0.8", "B": true, "C": 0, "D": 1.7}}]}'):
                with open(yol, "w", encoding="utf-8") as f:
                    f.write(bozuk)
                self.assertEqual(kanit.low_incelemeler(yol), {}, bozuk)
        gercek = kanit.low_incelemeler()
        self.assertEqual((len(gercek), sorted(gercek[3606480])), (19, [0.75, 0.751, 0.756]))

    def test_hic_olcum_yoksa_075(self):
        self.assertEqual(kanit.low_oranlari([]), ({}, 0.75))
        self.assertEqual(kanit.low_oranlari([olcum(low1=None), olcum(durum="kontrol")]), ({}, 0.75))

    def test_sikistirma(self):
        oyun, genel = kanit.low_oranlari([olcum(low1=10, bas=i) for i in range(3)])
        self.assertEqual((oyun[100], genel), (0.4, 0.4))
        oyun, genel = kanit.low_oranlari([olcum(low1=99, bas=i) for i in range(3)])
        self.assertEqual((oyun[100], genel), (0.95, 0.95))

    def test_kare_uretimi_acik_olcum_katilmaz(self):
        oyun, genel = kanit.low_oranlari([olcum(fg=True, low1=30)])
        self.assertEqual((oyun, genel), ({}, 0.75))


def oge(appid, inceleme=1000, olumlu=92, kategoriler=(2, 1, 36, 38), basari=1):
    """GetItems store_items öğesi."""
    if basari != 1:
        return {"appid": 0, "id": appid, "success": basari, "visible": False}
    o = {"appid": appid, "id": appid, "success": 1, "visible": True,
         "categories": {"supported_player_categoryids": [k for k in kategoriler if k in (1, 2, 9, 24, 36, 37, 38, 39)],
                        "feature_categoryids": [k for k in kategoriler if k not in (1, 2, 9, 24, 36, 37, 38, 39)]}}
    if inceleme is not None:
        o["reviews"] = {"summary_filtered": {"review_count": inceleme, "percent_positive": olumlu}}
    return o


def istenen_idler(url):
    istek = json.loads(urllib.parse.unquote(url.split("input_json=")[1]))
    return [i["appid"] for i in istek["ids"]]


class SahteSteam:
    def __init__(self, hatali=(), cevapsiz=False):
        self.istekler = []
        self.hatali = set(hatali)
        self.cevapsiz = cevapsiz

    def __call__(self, url):
        self.istekler.append(url)
        if self.cevapsiz:
            return None
        return {"response": {"store_items": [oge(a) for a in istenen_idler(url) if a not in self.hatali]}}

    def sorulanlar(self):
        return [a for u in self.istekler for a in istenen_idler(u)]


class Steam(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory()
        self.addCleanup(self.gecici.cleanup)
        self.yol = os.path.join(self.gecici.name, "steam_ek.json")
        self.beklemeler = []

    def guncelle(self, idler, bugun, steam, **k):
        return steam_ek.guncelle(idler, bugun, steam, yol=self.yol, bekle=self.beklemeler.append,
                                 saat=lambda: 0, **k)

    def test_modlar(self):
        self.assertEqual(steam_ek.modlar([2]), ["tek"])
        self.assertEqual(steam_ek.modlar([2, 1, 36, 38, 39]), ["tek", "cok", "coop", "yerel"])
        self.assertEqual(steam_ek.modlar([1, 9, 24, 39]), ["yerel"])       # sadece yerel çok oyunculu
        self.assertEqual(steam_ek.modlar([1, 9]), ["cok", "coop"])         # genel etiketler, yerel yok
        self.assertEqual(steam_ek.modlar([24, 37]), [])                    # yerel ama sadece PvP
        self.assertEqual(steam_ek.modlar([]), [])

    def test_oge_kaydi(self):
        g = "2026-12-05"
        self.assertEqual(steam_ek.oge_kaydi(oge(730, 154000, 92, (2, 1, 36, 38, 39)), g),
                         {"tarih": g, "inceleme": 154000, "olumlu": 92, "mod": ["tek", "cok", "coop", "yerel"]})
        self.assertEqual(steam_ek.oge_kaydi(oge(5, None, kategoriler=(2,)), g), {"tarih": g, "inceleme": 0, "mod": ["tek"]})
        self.assertEqual(steam_ek.oge_kaydi(oge(5, 0, 0, ()), g), {"tarih": g, "inceleme": 0, "mod": []})
        self.assertEqual(steam_ek.oge_kaydi(oge(9, basari=15), g), {"tarih": g, "inceleme": 0, "mod": []})
        # filtered yoksa unfiltered
        o = oge(7, None)
        o["reviews"] = {"summary_unfiltered": {"review_count": 50, "percent_positive": 80}}
        self.assertEqual(steam_ek.oge_kaydi(o, g)["inceleme"], 50)

    def test_gercek_yanit(self):
        # 2026-12-05'te GetItems'ın GRID Legends için döndürdüğü öğe (kısaltılmış). Genel "Co-op" (9) yanında
        # bölünmüş ekran (24) olduğu için co-op yerel sayılır (bkz. modlar)
        o = {"item_type": 0, "id": 1307710, "success": 1, "visible": True, "name": "GRID Legends", "appid": 1307710,
             "type": 0, "categories": {"supported_player_categoryids": [2, 1, 49, 36, 37, 9, 24],
                                       "feature_categoryids": [22, 29, 23, 35],
                                       "controller_categoryids": [28, 18]},
             "reviews": {"summary_filtered": {"review_count": 3012, "percent_positive": 76, "review_score": 6,
                                              "review_score_label": "Mostly Positive"}}}
        k = steam_ek.toplu_sor([1307710], "2026-12-05", lambda u: {"response": {"store_items": [o]}})
        self.assertEqual(k, {1307710: {"tarih": "2026-12-05", "inceleme": 3012, "olumlu": 76,
                                       "mod": ["tek", "cok"]}})

    def test_istek_adresi(self):
        url = steam_ek.istek_adresi([730, 570])
        self.assertTrue(url.startswith("https://api.steampowered.com/IStoreBrowseService/GetItems/v1/?input_json="))
        istek = json.loads(urllib.parse.unquote(url.split("input_json=")[1]))
        self.assertEqual(istek["ids"], [{"appid": 730}, {"appid": 570}])
        self.assertTrue(istek["data_request"]["include_reviews"])

    def test_kayit_ve_cikti(self):
        sonuc = self.guncelle([730], "2026-12-05", SahteSteam())
        self.assertEqual(sonuc["yeni"], 1)
        self.assertEqual(steam_ek.bilgiler(self.yol), {"730": {"olumlu": 92, "inceleme": 1000,
                                                               "mod": ["tek", "cok", "coop"]}})

    def test_eksi_numarali_oyun_sorulmaz(self):
        steam = SahteSteam()
        self.guncelle([-5, -1, 730], "2026-12-05", steam)
        self.assertEqual(steam.sorulanlar(), [730])

    def test_paketler_ve_aralarinda_bekleme(self):
        steam = SahteSteam()
        self.assertEqual(self.guncelle(list(range(1, 121)), "2026-12-05", steam)["yeni"], 120)
        self.assertEqual([len(istenen_idler(u)) for u in steam.istekler], [50, 50, 20])
        self.assertEqual(len(self.beklemeler), 2)
        self.assertTrue(all(b >= 1 for b in self.beklemeler))

    def test_gunluk_sinir(self):
        steam = SahteSteam()
        self.assertEqual(self.guncelle(list(range(1, 201)), "2026-12-05", steam, en_fazla=150)["yeni"], 150)
        # Aynı gün ikinci çalıştırma (iş günde iki kez çalışır): hak bitti
        self.assertEqual(self.guncelle(list(range(1, 201)), "2026-12-05", steam, en_fazla=150)["sorulan"], 0)
        # Ertesi gün kalan 50 oyun
        self.assertEqual(self.guncelle(list(range(1, 201)), "2026-12-06", steam, en_fazla=150)["yeni"], 50)
        self.assertEqual(len(steam.sorulanlar()), 200)

    def test_30_gun_onbellek(self):
        steam = SahteSteam()
        self.guncelle([730], "2026-11-01", steam)
        self.guncelle([730], "2026-11-30", steam)     # 29 gün: sorulmaz
        self.assertEqual(len(steam.istekler), 1)
        self.guncelle([730], "2026-12-01", steam)     # 30 gün: yenilenir
        self.assertEqual(len(steam.istekler), 2)
        self.assertEqual(oku(self.yol)["oyunlar"]["730"]["tarih"], "2026-12-01")

    def test_once_hic_sorulmamislar_sonra_en_eskiler(self):
        steam = SahteSteam()
        self.guncelle([1], "2026-10-01", steam)
        self.guncelle([2], "2026-10-05", steam)
        steam.istekler.clear()
        self.guncelle([2, 1, 3], "2026-12-05", steam, en_fazla=2)
        self.assertEqual(steam.sorulanlar(), [3, 1])

    def test_yeni_cikanlar_her_gun_yenilenir(self):
        steam = SahteSteam()
        self.guncelle([1, 2], "2026-12-01", steam)
        steam.istekler.clear()
        self.guncelle([1, 2], "2026-12-01", steam, taze={1})   # aynı gün ikinci çalışma: yeniden sorulmaz
        self.assertEqual(steam.sorulanlar(), [])
        self.guncelle([1, 2], "2026-12-02", steam, taze={1})   # ertesi gün: yalnız yeni çıkan
        self.assertEqual(steam.sorulanlar(), [1])
        self.assertEqual(oku(self.yol)["oyunlar"]["1"]["tarih"], "2026-12-02")
        self.assertEqual(oku(self.yol)["oyunlar"]["2"]["tarih"], "2026-12-01")

    def test_yeni_cikanlar_once_hic_sorulmamislardan_sonra(self):
        steam = SahteSteam()
        self.guncelle([1, 2], "2026-10-01", steam)
        steam.istekler.clear()
        self.guncelle([1, 2, 3], "2026-12-05", steam, taze={2}, en_fazla=2)
        self.assertEqual(steam.sorulanlar(), [3, 2])   # 3 hiç sorulmamış, 2 yeni çıkan; 1 (eski) sırada bekler

    def test_yeni_cikanlar_listesi(self):
        oyunlar = [{"id": 1, "cikis": "2026-12-01"}, {"id": 2, "cikis": "2026-11-01"},
                   {"id": 3, "cikis": "2026-12-20"}, {"id": 4}, {"id": 5, "cikis": "bozuk"},
                   {"id": -6, "cikis": "2026-12-10"}, {"id": 7, "cikis": "2026-11-18"}, {"id": 8, "cikis": "2026-11-17"}]
        self.assertEqual(steam_ek.yeni_cikanlar(oyunlar, "2026-12-18"), {1, 7})   # 30 gün dahil; Steam dışı yok
        self.assertEqual(steam_ek.yeni_cikanlar(oyunlar, "bozuk"), set())

    def test_hata_onbellege_yazilmaz(self):
        sonuc = self.guncelle([1, 2], "2026-12-05", SahteSteam(hatali={1}))
        self.assertEqual((sonuc["yeni"], sonuc["hata"]), (1, 1))
        self.assertEqual(set(steam_ek.bilgiler(self.yol)), {"2"})
        sonuc = self.guncelle([3, 4], "2026-12-05", SahteSteam(cevapsiz=True))
        self.assertEqual((sonuc["yeni"], sonuc["hata"]), (0, 2))
        self.assertEqual(set(steam_ek.bilgiler(self.yol)), {"2"})

    def test_magazada_olmayan_oyun_bos_modla_kaydedilir(self):
        self.guncelle([9], "2026-12-05", lambda u: {"response": {"store_items": [oge(9, basari=15)]}})
        self.assertEqual(steam_ek.bilgiler(self.yol), {"9": {"inceleme": 0, "mod": []}})

    def test_sure_siniri(self):
        zaman = iter(range(0, 10000, 100))
        steam = SahteSteam()
        sonuc = steam_ek.guncelle(list(range(1, 500)), "2026-12-05", steam, yol=self.yol,
                                  bekle=lambda s: None, saat=lambda: next(zaman), sure_siniri=250)
        self.assertLess(sonuc["sorulan"], 499)
        self.assertLess(len(steam.istekler), 10)

    def test_inceleme_sayilari_once_onbellek(self):
        steam = SahteSteam()
        self.guncelle([1, 2], "2026-12-01", steam)
        steam.istekler.clear()
        # İkisi de önbellekte: Steam'e hiç gidilmez
        self.assertEqual(steam_ek.inceleme_sayilari([1, 2], "2026-12-05", steam, yol=self.yol), {1: 1000, 2: 1000})
        self.assertEqual(steam.istekler, [])
        # Önbellekte olmayan tek istekte sorulur ve önbelleğe yazılır
        self.assertEqual(steam_ek.inceleme_sayilari([1, 3, 4], "2026-12-05", steam, yol=self.yol),
                         {1: 1000, 3: 1000, 4: 1000})
        self.assertEqual(steam.sorulanlar(), [3, 4])
        self.assertEqual(oku(self.yol)["oyunlar"]["3"]["tarih"], "2026-12-05")
        # Steam yanıt vermezse alınamayan sonuçta olmaz
        self.assertEqual(steam_ek.inceleme_sayilari([1, 5], "2026-12-05", SahteSteam(cevapsiz=True), yol=self.yol),
                         {1: 1000})


class ParcaNo(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory()
        self.addCleanup(self.gecici.cleanup)
        self.yol = os.path.join(self.gecici.name, "parca_no.json")

    def numarala(self, gpu, cpu=(), eski=None):
        g = [{"ad": a} for a in gpu]
        c = [{"ad": a} for a in cpu]
        parca_no.numarala(g, c, eski or {}, self.yol)
        return {p["ad"]: p["no"] for p in g}, {p["ad"]: p["no"] for p in c}

    def test_ilk_numaralar(self):
        g, c = self.numarala(["A", "B"], ["X", "Y", "Z"])
        self.assertEqual(g, {"A": 1, "B": 2})
        self.assertEqual(c, {"X": 1, "Y": 2, "Z": 3})

    def test_sira_degisince_numara_degismez(self):
        self.numarala(["A", "B", "C"])
        g, _ = self.numarala(["C", "A", "B"])
        self.assertEqual(g, {"A": 1, "B": 2, "C": 3})

    def test_yeni_parca_en_buyuk_arti_bir(self):
        self.numarala(["A", "B", "C"])
        g, _ = self.numarala(["YENI", "A", "B", "C"])     # listenin başına eklense de
        self.assertEqual(g["YENI"], 4)
        self.assertEqual((g["A"], g["B"], g["C"]), (1, 2, 3))

    def test_cikan_parcanin_numarasi_tekrar_kullanilmaz(self):
        self.numarala(["A", "B", "C"])
        self.numarala(["A", "B"])                         # C listeden çıktı
        g, _ = self.numarala(["A", "B", "D"])
        self.assertEqual(g["D"], 4)
        self.assertEqual(oku(self.yol)["gpu"]["C"], 3)   # kaydı silinmez
        g, _ = self.numarala(["A", "B", "C", "D"])        # C geri gelirse eski numarası
        self.assertEqual(g["C"], 3)

    def test_yayinda_iki_parca_ayni_numarayi_almaz(self):
        """Yayındaki her numara tek parçanın ve kayıt dosyasındakiyle aynı. Kayıtta aynı numara yalnız yeniden adlandırmada
        olur: ikisinden en çok biri listededir. GeForce 820M: 375 canlıda HD 615'e verildi, 820M sonraki boş numarayı aldı."""
        kayit = oku(parca_no.DOSYA)
        yayin = oku(os.path.join(uygulama_verisi.KOK, "yayin", "parcalar.json"))
        for tur in ("gpu", "cpu"):
            sahip = {}
            for p in yayin[tur]:
                self.assertNotIn(p["no"], sahip, f"{p['ad']} ile {sahip.get(p['no'])} aynı numarada")
                sahip[p["no"]] = p["ad"]
                self.assertEqual(kayit[tur][p["ad"]], p["no"])
        no = {p["ad"]: p["no"] for p in yayin["gpu"]}
        self.assertEqual((no["Radeon 820M"], no["HD 615"], no["GT 130M"], no["820M"]), (374, 375, 382, 383))

    def test_yeniden_adlandirma_ayni_numara(self):
        self.numarala(["RTX 4090", "RTX 3060", "RTX 3050"])
        g, _ = self.numarala(["RTX 4090", "RTX 3060 12GB", "RTX 3050"], eski={"RTX 3060": "RTX 3060 12GB"})
        self.assertEqual(g, {"RTX 4090": 1, "RTX 3060 12GB": 2, "RTX 3050": 3})
        # Sonraki çalıştırmalarda da aynı kalır, yeni parça yine en büyük + 1
        g, _ = self.numarala(["RTX 5090", "RTX 4090", "RTX 3060 12GB", "RTX 3050"], eski={"RTX 3060": "RTX 3060 12GB"})
        self.assertEqual(g, {"RTX 5090": 4, "RTX 4090": 1, "RTX 3060 12GB": 2, "RTX 3050": 3})

    def test_eski_ad_listede_duruyorsa_numara_kopyalanmaz(self):
        self.numarala(["A"])
        g, _ = self.numarala(["A", "A2"], eski={"A": "A2"})
        self.assertEqual(g, {"A": 1, "A2": 2})

    def test_var_olan_numaralar_hic_degismez(self):
        self.numarala(["A", "B"], ["X"])
        once = oku(self.yol)
        self.numarala(["Q", "B", "A", "R"], ["Y", "X"], eski={"A": "Q"})
        sonra = oku(self.yol)
        for tur in ("gpu", "cpu"):
            for ad, no in once[tur].items():
                self.assertEqual(sonra[tur][ad], no)
        nolar = list(sonra["gpu"].values())
        self.assertEqual(len(nolar), len(set(nolar)))   # "A" hâlâ listede: Q yeni numara alır

    def test_gercek_parca_listesi(self):
        yol = os.path.join(self.gecici.name, "yayin")
        no_yol = os.path.join(self.gecici.name, "no.json")
        parca_uret.yaz(yol, no_yol=no_yol)
        p = oku(os.path.join(yol, "parcalar.json"))
        for tur in ("gpu", "cpu"):
            nolar = [x["no"] for x in p[tur]]
            self.assertTrue(all(isinstance(n, int) and n > 0 for n in nolar))
            self.assertEqual(len(nolar), len(set(nolar)))
        # Bir kart listeden çıkıp yeni adla dönerse (eskiAdlar) numarası korunur
        kayit = oku(no_yol)
        kart = p["gpu"][5]["ad"]
        kayit["gpu"]["Eski " + kart] = kayit["gpu"].pop(kart)
        with open(no_yol, "w", encoding="utf-8") as f:
            json.dump(kayit, f)
        eski = dict(parca_uret.ESKI_ADLAR)
        parca_uret.ESKI_ADLAR["Eski " + kart] = kart
        try:
            parca_uret.yaz(yol, no_yol=no_yol)
        finally:
            parca_uret.ESKI_ADLAR.clear()
            parca_uret.ESKI_ADLAR.update(eski)
        p2 = oku(os.path.join(yol, "parcalar.json"))
        self.assertEqual(p2["gpu"][5]["no"], p["gpu"][5]["no"])
        self.assertEqual([x["no"] for x in p2["cpu"]], [x["no"] for x in p["cpu"]])

    def test_elle_duzeltilen_islemci_puanlari(self):
        puan = {c["ad"]: c["puan"] for c in parca_uret.cpular()}
        self.assertEqual(puan["Intel Core i7-8086K"], 83)
        self.assertGreater(puan["Intel Core i7-8086K"], puan["Intel Core i7-8700K"])   # aynı çip, daha yüksek saat hızı
        self.assertEqual(puan["AMD Ryzen 7 5800"], 108)
        self.assertEqual(puan["AMD Ryzen 9 5900XT"], 113)

    def test_olcumle_duzeltilen_islemci_puanlari(self):
        """Seçilen işlemcinin puanı değişir; oyun gereksinimlerindeki puanı ve öbür işlemciler değişmez, sıralama bozulmaz"""
        beklenen = {"AMD Ryzen 5 5500": (100, 90), "Intel Core i5-14600K": (134, 142), "Intel Core i5-14600KF": (134, 142),
                    "Intel Core i5-13600K": (131, 138), "Intel Core i5-13600KF": (131, 138), "AMD Ryzen 5 3600": (76, 79),
                    "AMD Ryzen 5 3600X": (78, 80), "AMD Ryzen 5 3600XT": (79, 81)}
        self.assertEqual(parca_uret.ISLEMCI_OLCUM, {ad: yeni for ad, (_, yeni) in beklenen.items()})
        yol = parca_uret.yaz(os.path.join(self.gecici.name, "yayin"), no_yol=os.path.join(self.gecici.name, "no.json"))
        eski = {c["ad"]: c["puan"] for c in parca_uret.cpular()}
        for liste in (oku(yol)["cpu"], uygulama_verisi.parca_listesi()["cpu"]):
            puan = {c["ad"]: c["puan"] for c in liste}
            self.assertEqual({ad: (eski[ad], p) for ad, p in puan.items() if p != eski[ad]}, beklenen)
            for sira in (("AMD Ryzen 5 3600", "AMD Ryzen 5 3600X", "AMD Ryzen 5 3600XT", "AMD Ryzen 7 3700X"),
                         ("Intel Core i5-13600", "Intel Core i5-13600K", "Intel Core i5-14600K", "Intel Core i7-12700K",
                          "Intel Core i7-13700K"), ("AMD Ryzen 5 5600G", "AMD Ryzen 5 5500", "AMD Ryzen 5 5600")):
                self.assertEqual([puan[a] for a in sira], sorted(puan[a] for a in sira), sira)
        for ad, (gereksinim, _) in beklenen.items():
            kisa = ad.replace("Intel Core ", "").replace("AMD ", "").upper()
            self.assertEqual(parcalar.CPU[kisa], gereksinim, "gereksinim eşleştirme puanı değişmez")

    def test_referans_sistem_site_jsondan(self):
        # Gerçek site.json: referans işlemciler parça listesinde olmalı, parcalar.json'a yazılır
        yol = os.path.join(self.gecici.name, "yayin")
        parca_uret.yaz(yol, no_yol=os.path.join(self.gecici.name, "no.json"))
        p = oku(os.path.join(yol, "parcalar.json"))
        site = oku(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "site.json"))
        r = p["referans"]
        self.assertEqual(r["masaustu"], site["islemci_masaustu"])
        self.assertEqual(r["laptop"], site["islemci_laptop"])
        self.assertEqual(r["ram"], site["ram"])
        adlar = {c["ad"] for c in p["cpu"]}
        self.assertTrue({r["masaustu"], r["laptop"], r.get("ust", r["masaustu"])} <= adlar)
        # Listede olmayan işlemci ya da dosya yoksa alan yazılmaz
        sahte = os.path.join(self.gecici.name, "site.json")
        with open(sahte, "w", encoding="utf-8") as f:
            json.dump({"islemci_masaustu": "Yok 9999", "islemci_laptop": r["laptop"]}, f)
        self.assertIsNone(parca_uret.referans_sistem(adlar, sahte))
        self.assertIsNone(parca_uret.referans_sistem(adlar, os.path.join(self.gecici.name, "yok.json")))


class YayinDosyalari(unittest.TestCase):
    """Yeni alanlar isteğe bağlı; var olan alanlar ve SEMA değişmez."""

    @classmethod
    def setUpClass(cls):
        cls.gecici = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.gecici.cleanup)
        parca_uret.yaz(cls.gecici.name, no_yol=os.path.join(cls.gecici.name, "no.json"))
        cls.enterClassContext(gunluk_hat(cls.gecici.name))
        parca_uret.yaz(cls.gecici.name, no_yol=os.path.join(cls.gecici.name, "no.json"))     # bu ölçümlerin fk'siyle
        cls.rapor = uygulama_verisi.main(cls.gecici.name)
        cls.oyunlar = oku(os.path.join(cls.gecici.name, "oyunlar.json"))
        cls.surum = oku(os.path.join(cls.gecici.name, "surum.json"))

    def test_sema_1(self):
        self.assertEqual(self.surum["sema"], 1)
        self.assertEqual(uygulama_verisi.VERI_SEMASI, 1)

    def test_her_oyunda_aralik_ve_low(self):
        for o in self.oyunlar:
            self.assertIn(o["aralik"], (0.20, 0.25, 0.40))
            self.assertTrue(0.4 <= o["lowOran"] <= 0.95)
            for g, aralik in ((o.get("guven"), o["aralik"]),
                              ((o.get("kalibrasyon") or {}).get("guven"), (o.get("kalibrasyon") or {}).get("aralik"))):
                if aralik is not None:
                    self.assertEqual(aralik, kanit.aralik((g or {}).get("olcum", 0), (g or {}).get("elle", False)), o["ad"])

    def test_yuksek_guven_alani(self):
        """guven.yuksek isteğe bağlı: yalnız kuralı geçen oyunda ve yeni sürümün okuduğu guven sözlüğünde (true)"""
        olcut, sayi = kanit.guven_olcutleri(), 0
        for o in self.oyunlar:
            kal = o.get("kalibrasyon") or {}
            etkin = kal.get("guven") or o.get("guven") or {}
            bekle = (kanit.yuksek_guven(etkin.get("olcum"), olcut.get(str(o["id"])))
                     and o["id"] not in (-4, -11, -12, -13))   # sürümlü oyun ailesi almaz
            self.assertEqual(etkin.get("yuksek"), True if bekle else None, o["ad"])
            if kal.get("guven"):
                self.assertNotIn("yuksek", o.get("guven") or {}, o["ad"])
            sayi += bekle
        self.assertGreater(sayi, 5)

    def test_eksi_numarali_oyunda_steam_yok(self):
        self.assertTrue(any(o["id"] < 0 for o in self.oyunlar))
        self.assertFalse([o["id"] for o in self.oyunlar if o["id"] < 0 and "steam" in o])

    def test_kanit_bicimi(self):
        for o in self.oyunlar:
            for k in o.get("kanit", []) + (o.get("kalibrasyon") or {}).get("kanit", []):
                self.assertTrue({"v", "t", "kanal", "gpu", "fps"} <= set(k) <= {"v", "t", "kanal", "gpu", "cpu", "coz",
                                                                                 "ayar", "fps", "low1", "dis"})
                self.assertIn(k.get("dis", "cpu"), kanit.DIS_KODLARI)
            self.assertLessEqual(len(tam_kanit(o)), 12)

    def test_tahminle_celisen_kanit_yayinda_yok(self):
        """"dis"li her test yayınlanan tahmine 1,5 kattan yakın; gizlenenler günlük rapor için döner, katılanlar durur"""
        uzak = kanit.uzaklik_denetimi(self.oyunlar, {**oku(os.path.join(self.gecici.name, "parcalar.json"))})
        ram = {(k["video"], k.get("bas") or 0, k["gpu"], k.get("ayar")): k.get("ram") for k in kanit.olcumleri_oku()}
        disli = 0
        for o in self.oyunlar:
            for x in tam_kanit(o):
                if "dis" in x:
                    disli += 1
                    k = {"oyun_id": o["id"], "gpu": x["gpu"], "cpu": x.get("cpu"), "ram": ram[x["v"], x["t"], x["gpu"], x.get("ayar")],
                         "cozunurluk": x.get("coz"), "ayar": x.get("ayar"), "fps": x["fps"]}
                    self.assertIsNone(uzak(k), (o["ad"], x))
        self.assertGreater(disli, 50)
        self.assertEqual(uygulama_verisi.guven_kanit_tutarsizliklari(self.oyunlar), [])
        self.assertTrue(self.rapor["gizlenen_kanit"])
        gorunen = {(o["id"], x["v"], x["t"], x["gpu"], x.get("ayar")) for o in self.oyunlar for x in tam_kanit(o)}
        for g in self.rapor["gizlenen_kanit"]:
            self.assertEqual(set(g), {"id", "ad", "video", "bas", "gpu", "ayar", "fps", "tahmin"})
            self.assertGreater(max(g["fps"] / g["tahmin"], g["tahmin"] / g["fps"]), 1.5)
            self.assertNotIn((g["id"], g["video"], g["bas"], g["gpu"], g["ayar"]), gorunen)

    def test_yazili_incelemeler_yalniz_low_oranini_degistirir(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(kanit, "low_incelemeler", dict), \
                contextlib.redirect_stdout(io.StringIO()):
            shutil.copytree(self.gecici.name, d, dirs_exist_ok=True)
            uygulama_verisi.main(d)
            dosyasiz = {o["id"]: o for o in oku(os.path.join(d, "oyunlar.json"))}
        degisen = {o["id"] for o in self.oyunlar if o != dosyasiz[o["id"]]}
        self.assertTrue(degisen)
        self.assertLessEqual(degisen, set(kanit.low_incelemeler()))
        for o in self.oyunlar:
            self.assertEqual({**o, "lowOran": 0}, {**dosyasiz[o["id"]], "lowOran": 0}, o["ad"])

    def test_yazili_inceleme_carpani_yalniz_kendi_oyunlarini_degistirir(self):
        """data/yazili_incelemeler.json olmadan üretilen listeyle: öteki bütün oyunlar birebir aynı; düzeltilen oyunda yalnız "ek"
        ve (tahmine katılmayan testler tahmine uzaklığına göre gizlendiği için) test listesi değişir. Rozet, güven, aralık aynı."""
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()) as c, \
                mock.patch.object(yazili_inceleme, "oku", functools.partial(yazili_inceleme.oku, os.path.join(d, "yok.json"))):
            shutil.copytree(self.gecici.name, d, dirs_exist_ok=True)
            uygulama_verisi.main(d)
            dosyasiz = {o["id"]: o for o in oku(os.path.join(d, "oyunlar.json"))}
        self.assertIn("UYARI: yok.json okunamadı", c.getvalue())
        self.assertEqual(len(dosyasiz), len(self.oyunlar))

        def sade(o):
            kal = {a: v for a, v in (o.get("kalibrasyon") or {}).items() if a != "kanit"}
            return {**{a: v for a, v in o.items() if a not in ("ek", "kalibrasyon")}, **({"kalibrasyon": kal} if kal else {})}
        duzeltilen, temeller = set(), topluluk_kalibrasyon.yazili_temelleri()
        for o in self.oyunlar:
            eski, temel = dosyasiz[o["id"]], temeller.get(o["id"])
            if not (o.get("ek") or {}).get("yazili"):
                self.assertEqual(o, eski, o["ad"])
                continue
            duzeltilen.add(o["id"])
            self.assertEqual(eski.get("ek"), temel, o["ad"])
            temel = temel or {"gpu": 1.0}
            self.assertEqual(sade(o), sade(eski), o["ad"])
            self.assertEqual((o["ek"], kanit.F.kaynak(o), o["aralik"]),
                             ({**temel, "gpu": o["ek"]["gpu"], "yazili": True}, "gereksinim", 0.4), o["ad"])
            self.assertTrue(0.4 <= o["ek"]["gpu"] / temel["gpu"] <= 2.5, o["ad"])
            self.assertFalse({"k", "karma", "guven", "kanit"} & set(o), o["ad"])
        self.assertLessEqual(duzeltilen, set(yazili_inceleme.oku()))
        self.assertLessEqual(duzeltilen & set(topluluk_kalibrasyon.gereksinim_duzeltmeleri()), set(temeller))

    def test_ust_duzey_kanit_eski_surum_kurali(self):
        """kc'yi, "kalibrasyon"u ve "dis"i bilmeyen sürümler (0.10.3 ve öncesi) üst düzey "kanit"i notsuz gösterir:
        üst düzeyde k yoksa boş; varsa yalnız tahmine katılan testler, en fazla guven.youtube kadar. Tam liste (farklıysa)
        "kalibrasyon.kanit"te. (Uygulama ve site bu listeyi okur; eski sürüm görünümü: site/test_fps_motoru.py)"""
        f = uygulama_verisi.eski_surum_kanitlari
        tam = [{"v": "a"}, {"v": "b", "dis": "cpu"}, {"v": "c"}, {"v": "d"}]
        self.assertEqual(f(tam, False, 3), [])
        self.assertEqual(f(tam, True, 2), [{"v": "a"}, {"v": "c"}])
        self.assertEqual(f(tam, True, 0), [])
        self.assertEqual(f([{"v": "b", "dis": "coz"}], True, 1), [])
        for o in self.oyunlar:
            ust = o.get("kanit", [])
            self.assertEqual(ust, f(tam_kanit(o), "k" in o, (o.get("guven") or {}).get("youtube", 0)), o["ad"])
            if "kanit" in (o.get("kalibrasyon") or {}):
                self.assertNotEqual(o["kalibrasyon"]["kanit"], ust, o["ad"])

    def test_rekabetci_alani(self):
        """0.10.5+: isteğe bağlı "rekabetci": yalnız true yazılır (motor/rekabetci.py, data/rekabetci.json)"""
        r = {o["id"] for o in self.oyunlar if "rekabetci" in o}
        self.assertTrue(all(o["rekabetci"] is True for o in self.oyunlar if "rekabetci" in o))
        self.assertTrue({730, 2357570} <= r)          # Counter-Strike 2 (kural), Overwatch 2 (ekle)
        self.assertNotIn(1085660, r)                  # Destiny 2 (cikar)
        self.assertNotIn(1790600, r)                  # Sparking! ZERO (kilit belirsiz)

    def test_var_olan_alanlar_degismez(self):
        yayin = os.path.join(uygulama_verisi.KOK, "yayin", "oyunlar.json")
        eski = {o["id"]: o for o in oku(yayin)}

        # Sürüm satırlarının "ek"i ana oyunun k / kc'sini de içerir (temel_katsayilari): ana oyun ölçüldükçe değişir
        temelli = {i for o in oku(os.path.join(uygulama_verisi.KOK, "data", "elle_oyunlar.json"))
                   if o.get("temel") is not None for i in (o["appid"], o["temel"])}
        # Gereksinim çarpanı (data/gereksinim_duzeltme.json) yayına ertesi günlük işte girer
        # Kalan "ek"ler yalnız hafif_ekle'nin (HafifOyunlar) ve yazılı incelemelerin (YaziliIncelemeHatti) yazdığı
        carpanlar, yazili = topluluk_kalibrasyon.gereksinim_duzeltmeleri(), yazili_inceleme.oku()
        temeller = topluluk_kalibrasyon.yazili_temelleri()
        for o in self.oyunlar:
            if (o.get("ek") or {}).get("yazili"):
                self.assertIn(o["id"], set(yazili) - (set(carpanlar) - set(temeller)) - temelli, o["ad"])
            elif o["id"] not in temelli:
                bekle = carpanlar.get(o["id"]) or (topluluk_kalibrasyon.HAFIF_EK if hafif_mi(o) else None)
                self.assertEqual(o.get("ek"), bekle, o["ad"])

        # Ölçümden gelen alanlar da her yeni ölçümde değişir: yayındakiyle değil, aşağıda hesaplanan katsayıyla karşılaştırılır
        olcumden = {"k", "guven", "kalibrasyon"}

        # Kart puanı değişince (motor/parca_uret.py) gereksinimdeki kart puanı da yayına ertesi günlük işte girer
        yeni_puan, eski_puan = ({g["ad"]: g["puan"] for g in oku(os.path.join(d, "parcalar.json"))["gpu"]}
                                for d in (self.gecici.name, os.path.dirname(yayin)))
        puan_degisti = any(yeni_puan.get(a, p) != p for a, p in eski_puan.items())

        # Yeni takma ad (uygulama_verisi.TAKMA, motor/arama_takma.py) yayına ertesi günlük işte girer; yayındaki ad kaybolmaz
        for o in self.oyunlar:
            self.assertLessEqual(set(eski.get(o["id"], {}).get("takma", [])), set(o["takma"]), o["ad"])
        # Listeye oyun girince sonrakilerin sıra numarası kayar (yayına ertesi günlük işte girer): göreli sıra aynı kalmalı
        yeni_id = {o["id"] for o in self.oyunlar}
        self.assertEqual([o["id"] for o in sorted(self.oyunlar, key=lambda o: o["sira"]) if o["id"] in eski],
                         [o["id"] for o in sorted(eski.values(), key=lambda o: o["sira"]) if o["id"] in yeni_id])

        def sade(o):
            s = {k: v for k, v in o.items()
                 if k not in YENI_ALANLAR | olcumden | {"takma", "sira", "ek"}}      # "ek" yukarıda denetlendi
            s["min"] = {a: v for a, v in s["min"].items() if a != "dahili"}   # isteğe bağlı alan (site/test_dahili_grafik.py)
            if puan_degisti:
                s.update({a: {**s[a], "gpu": None} for a in ("min", "oner") if s.get(a)})
            return s
        for o in self.oyunlar:
            if o["id"] in eski:
                self.assertEqual(sade(o), sade(eski[o["id"]]), o["ad"])
        k = {**oku(os.path.join(uygulama_verisi.KOK, "data", "oyun_katsayilari.json")),
             **topluluk_kalibrasyon.katsayilar()}
        olculen = topluluk_kalibrasyon.guven_bilgisi()
        for o in self.oyunlar:
            if o["id"] == -4:   # sürümlü ana oyun: katsayısı "ek"te (test_kalibrasyon_nesnesi_eski_surumleri_degistirmez)
                continue
            self.assertEqual(o.get("k"), k.get(str(o["id"])), o["ad"])
            g, t = o.get("guven") or {}, olculen.get(str(o["id"])) or {}
            self.assertEqual((g.get("youtube", 0), g.get("kullanici", 0)), (t.get("youtube", 0), t.get("kullanici", 0)), o["ad"])

    def test_youtube_olcumu_tahmine_katilan_oyun_kalibre(self):
        """Hat regresyonu (Overwatch 2, 14.12.2026): kanıtı tahmine katılmış (dis yok) her oyun kc'yi bilen sürümde
        kalibre (k ya da "kalibrasyon" nesnesi) ve güven bilgisi ölçümleri sayıyor; k ya da kc kararı verilmiş her
        ölçümün oyunu kalibre. Böylece "Benzer sistemde gerçek test" satırı ile "Tahmini · sistem
        gereksinimlerinden" rozeti aynı anda görünmez."""
        def etkin(o):
            kal = o.get("kalibrasyon")
            return (kal["k"], kal["guven"]) if kal and "kc" in kal else (o.get("k"), o.get("guven"))
        by_id = {o["id"]: o for o in self.oyunlar}
        for o in self.oyunlar:
            k, guven = etkin(o)
            katilan = [x for x in tam_kanit(o) if "dis" not in x]
            if katilan:
                self.assertIsNotNone(k, o["ad"])
                self.assertGreaterEqual((guven or {}).get("youtube", 0), len(katilan), o["ad"])
        kararlar = topluluk_kalibrasyon.kararlari_oku()
        self.assertTrue(kararlar)
        for x in kanit.olcumleri_oku():
            if kararlar.get(f"{x.get('video')}@{x.get('bas') or 0}") in ("k", "kc") and x["oyun_id"] in by_id:
                self.assertIsNotNone(etkin(by_id[x["oyun_id"]])[0], x)

    def test_kalibrasyon_nesnesi_eski_surumleri_degistirmez(self):
        """İşlemci tavanı düzeltmesi (kc) yalnız isteğe bağlı "kalibrasyon" nesnesinde durur; kc'yi okumayan sürümlerin
        (0.10.2, 0.10.3) okuduğu üst alanlar (k, guven, aralik, haritalar) 14.12.2026 öncesi kuralın anlamını korur:
        rozetin dayandığı ölçüm sayısı (guven.olcum) varsa tahmini düzelten k da var."""
        katsayilar = topluluk_kalibrasyon.katsayilar()       # kc'li oyunda eski kuralın k'sı
        tavanli = topluluk_kalibrasyon.tavanli_kalibrasyonlar()
        kalibrasyonlu = {str(o["id"]) for o in self.oyunlar if "kc" in (o.get("kalibrasyon") or {})}
        self.assertEqual(kalibrasyonlu, set(tavanli) & {str(o["id"]) for o in self.oyunlar})
        for o in self.oyunlar:
            self.assertNotIn("kc", o, o["ad"])
            if (o.get("guven") or {}).get("olcum", 0) >= 1:
                self.assertIn("k", o, o["ad"])
            kal = o.get("kalibrasyon")
            if kal is None or "kc" not in kal:   # kc'siz nesnede yalnız tam test listesi olur
                self.assertTrue(kal is None or set(kal) == {"kanit"}, o["ad"])
                continue
            t = tavanli[str(o["id"])]
            if o["id"] == -4:    # sürümlü ana oyun (Minecraft): k / kc bütün sürümlerin okuduğu "ek"te
                self.assertEqual((kal["k"], kal["kc"], o.get("k", 1.0)), (1.0, 1.0, 1.0))
                self.assertNotIn("kcAyar", kal)
                elle = topluluk_kalibrasyon.surum_farklari([{"id": -4}])[0].get("ek")   # başlangıç çarpanı
                self.assertEqual(o["ek"], topluluk_kalibrasyon.temel_eki(elle, t["k"], t["kc"]))
            else:
                self.assertEqual((kal["k"], kal["kc"], kal.get("kcAyar")), (t["k"], t["kc"], t.get("kcAyar")), o["ad"])
                self.assertTrue(kal["k"] > 0 and 1 < kal["kc"] <= 10, o["ad"])
            g = kal["guven"]
            self.assertEqual((g["kullanici"], g["youtube"]), (t["kullanici"], t["youtube"]), o["ad"])
            self.assertEqual(g["olcum"], g["kullanici"] + g["youtube"] + (1 if g["elle"] else 0), o["ad"])
            self.assertTrue(0 < kal["aralik"] < 1, o["ad"])
            if str(o["id"]) in katsayilar and o["id"] != -4:
                self.assertEqual(o.get("k"), katsayilar[str(o["id"])], o["ad"])
            for h in kal.get("haritalar", {}):
                self.assertIn(h, {x["id"] for x in o.get("haritalar", [])}, o["ad"])

    def test_fps_kilidi_alani(self):
        by_id = {o["id"]: o for o in self.oyunlar}
        self.assertEqual(by_id[413150].get("fpsKilidi"), 60)   # Stardew Valley
        self.assertEqual(by_id[391540].get("fpsKilidi"), 30)   # Undertale
        self.assertEqual(by_id[381210].get("fpsKilidi"), 120)  # Dead by Daylight
        self.assertEqual(by_id[-6].get("fpsKilidi"), 240)      # Roblox: oyunun kendi menüsündeki en yüksek değer
        self.assertNotIn("fpsKilidi", by_id[730])              # Counter-Strike 2
        for o in self.oyunlar:
            if "fpsKilidi" in o:
                self.assertIsInstance(o["fpsKilidi"], int)
                self.assertGreater(o["fpsKilidi"], 0)



class Overwatch2(unittest.TestCase):
    def test_overwatch2_sabit_olcumlerle(self):
        """Hat regresyonunun (14.12.2026) iki gerçek ölçümü sabit örnek olarak: ikisi de eski işlemci tavanını aşıyor."""
        olcumler = [olcum(oyun_id=2357570, video="HHvKIoDgYwA", bas=bas, gpu="RTX 3050 8GB", cpu="AMD Ryzen 7 5700G",
                          ram=16, ayar=ayar, fps=fps, low1=low1)
                    for bas, ayar, fps, low1 in ((40, "ultra", 151.0, 116.0), (657, "dusuk", 377.0, 257.0))]
        with tempfile.TemporaryDirectory() as g, contextlib.redirect_stdout(io.StringIO()), gunluk_hat(g, olcumler):
            uygulama_verisi.main(g)
            ow2 = next(o for o in oku(os.path.join(g, "oyunlar.json")) if o["id"] == 2357570)
        self.assertGreater(ow2["kalibrasyon"]["k"], 1.1)
        self.assertGreater(ow2["kalibrasyon"]["kc"], 2.5)
        self.assertAlmostEqual(ow2["kalibrasyon"]["kcAyar"], ow2["kalibrasyon"]["kc"] / 1.1, places=2)   # Düşük 377
        self.assertEqual(ow2["kalibrasyon"]["guven"]["youtube"], 2)
        self.assertEqual(len(tam_kanit(ow2)), 2)
        self.assertFalse([x for x in tam_kanit(ow2) if "dis" in x])
        self.assertNotIn("kanit", ow2)   # eski sürümde ölçümsüz: üst düzeyde test yok
        self.assertNotIn("k", ow2)       # eski sürümde "Tahmini", eskisi gibi
        self.assertNotIn("guven", ow2)


class KarmaAlani(unittest.TestCase):
    """25.12.2026+: isteğe bağlı oyunlar.json "karma" ve parcalar.json "fk" (data/karma_katsayilari.json)."""
    AYAR = {"dusuk": 1.6, "orta": 1.2, "yuksek": 1.0, "ultra": 0.8}
    M = {"k": 1.2, "ayar": AYAR}
    G5 = {"olcum": 5, "kullanici": 0, "youtube": 5, "elle": False}
    IYI = {"hata": 40.0, "karma_hata": 15.0, "video": 3}

    def ekle(self, o, karma=None, olcut=None):
        oyunlar = [{"id": 1, "ad": "A", **o}]
        uygulama_verisi.karma_ekle(oyunlar, {"1": self.M} if karma is None else karma, {"1": olcut or self.IYI})
        return oyunlar[0].get("karma")

    def test_yalniz_k_ya_da_kc_li_ve_eksiz_oyuna(self):
        self.assertEqual(self.ekle({"k": 1.1, "guven": self.G5}), {**self.M, "yuksek": True})
        self.assertEqual(self.ekle({"kalibrasyon": {"k": 1.1, "kc": 1.5, "guven": self.G5}}), {**self.M, "yuksek": True})
        self.assertIsNone(self.ekle({}))                                           # ölçümsüz
        self.assertIsNone(self.ekle({"kalibrasyon": {"kanit": []}}))               # yalnız test listesi
        self.assertIsNone(self.ekle({"k": 1.1, "guven": self.G5, "ek": {"tum": 1.4}}))
        with mock.patch.object(topluluk_kalibrasyon, "gereksinim_duzeltmeleri", lambda *a: {1: {"gpu": 4.0}}):
            # "ek" sürüm farkı değil gereksinim çarpanı: k ve karma onun üstüne öğrenildi
            self.assertEqual(self.ekle({"k": 1.1, "guven": self.G5, "ek": {"gpu": 4.0}}), {**self.M, "yuksek": True})
        self.assertIsNone(self.ekle({"k": 1.1, "guven": self.G5}, karma={}))       # karma öğrenilmemiş

    def test_yuksek_kurali(self):
        """en az 5 ölçüm, en az 3 video, karma_hata en çok %15; bugünkü modelin "hata"sına bakılmaz"""
        for guven, olcut, bekle in ((self.G5, self.IYI, True), ({**self.G5, "olcum": 4}, self.IYI, False),
                                    (self.G5, {**self.IYI, "video": 2}, False),
                                    (self.G5, {**self.IYI, "karma_hata": 15.1}, False),
                                    (self.G5, {"hata": 1.0, "video": 9}, False)):
            self.assertIs(self.ekle({"k": 1.1, "guven": guven}, olcut=olcut)["yuksek"], bekle, (guven, olcut))
        # işlemci tavanı düzeltilen oyunda yeni sürümün okuduğu guven (kalibrasyon.guven) sayılır
        o = {"k": 1.1, "guven": {**self.G5, "olcum": 2}, "kalibrasyon": {"k": 1.1, "kc": 1.5, "guven": self.G5}}
        self.assertIs(self.ekle(o)["yuksek"], True)


class HafifOyunlar(unittest.TestCase):
    """30.12.2026: ölçümsüz iki boyutlu / hafif oyuna kendiliğinden "ek": {"gpu": 1.6}; ölçüm gelince kalkar."""
    EK = {"gpu": 1.6}

    def ek(self, surumlu=(), **alan):
        o = {"id": 1, "ad": "A", "min": {"gpu": 10}, "etiket": ["metroidvania", "difficult"], **alan}
        uygulama_verisi.hafif_ekle([o], surumlu)
        return o.get("ek")

    def test_kosullar(self):
        self.assertEqual(topluluk_kalibrasyon.HAFIF_EK, self.EK)
        self.assertEqual(self.ek(), self.EK)
        self.assertEqual(self.ek(min={"gpu": 20}), self.EK)
        self.assertEqual(self.ek(min={"cpu": 5}), self.EK)                     # minimum kartı bilinmiyor
        self.assertEqual(self.ek(kalibrasyon={"kanit": []}), self.EK)          # yalnız test listesi: ölçüm sayılmaz
        for alan in ({"min": {"gpu": 20.1}}, {"etiket": ["difficult"]}, {"etiket": []}, {"etiket": None},
                     {"etiket": ["pixel_graphics", "first_person"]}, {"etiket": ["voxel", "pixel_graphics"]},
                     {"k": 1.0}, {"kalibrasyon": {"k": 1.0, "kc": 1.0}},
                     {"karma": {"k": 1.1, "ayar": KarmaAlani.AYAR, "yuksek": False}}, {"surumlu": {1}}):
            self.assertIsNone(self.ek(**alan), alan)

    def test_uc_boyutlu_oyunlar_almaz(self):
        self.assertEqual(uygulama_verisi.HAFIF_DISI, UC_BOYUTLU)
        yayin = [{a: v for a, v in o.items() if a != "ek" or v != self.EK}
                 for o in oku(os.path.join(topluluk_kalibrasyon.KOK, "yayin", "oyunlar.json"))]
        self.assertLessEqual(UC_BOYUTLU, {o["id"] for o in yayin})
        alan = {}
        for ad, haric in (("listesiz", set()), ("listeli", UC_BOYUTLU)):
            liste = [dict(o) for o in yayin]
            with mock.patch.object(uygulama_verisi, "HAFIF_DISI", haric):
                uygulama_verisi.hafif_ekle(liste)
            alan[ad] = {o["id"] for o in liste if o.get("ek") == self.EK}
        self.assertFalse(alan["listeli"] & UC_BOYUTLU)
        self.assertEqual(alan["listesiz"] - alan["listeli"], alan["listesiz"] & UC_BOYUTLU)   # başka oyun etkilenmez

    def test_elle_yazilan_ek_degismez(self):
        self.assertEqual(self.ek(ek={"gpu": 0.9}), {"gpu": 0.9})
        self.assertEqual(self.ek(ek={"tum": 1.4}), {"tum": 1.4})

    def test_olcum_gelince_kalkar_ve_hesaba_karismaz(self):
        """Yayında "ek"i olan oyuna ölçüm gelir: k "ek" hiç yokmuş gibi hesaplanır, yeni listede "ek" yoktur."""
        yayin = oku(os.path.join(topluluk_kalibrasyon.KOK, "yayin", "oyunlar.json"))
        hedef = next(o["id"] for o in yayin if hafif_mi(o) and o["min"].get("gpu") and not o.get("fpsKilidi"))
        olcumler = [olcum(oyun_id=hedef, video=f"hafif{i}", gpu=g, fps=f) for i, (g, f) in
                    enumerate((("GTX 1650", 150.0), ("GTX 1060 6GB", 210.0), ("RTX 3060", 320.0)))]
        sonuc = []
        for ek in (None, self.EK):
            liste = [{**{a: v for a, v in o.items() if a != "ek"}, **({"ek": ek} if ek else {})} if o["id"] == hedef else o
                     for o in yayin]
            with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
                kok = os.path.join(d, "kok")
                os.makedirs(os.path.join(kok, "yayin"))
                with open(os.path.join(kok, "yayin", "oyunlar.json"), "w", encoding="utf-8") as f:
                    json.dump(liste, f)
                shutil.copy(os.path.join(topluluk_kalibrasyon.KOK, "yayin", "parcalar.json"), os.path.join(kok, "yayin"))
                with mock.patch.object(topluluk_kalibrasyon, "KOK", kok), gunluk_hat(d, olcumler):
                    uygulama_verisi.main(d)
                sonuc.append(next(o for o in oku(os.path.join(d, "oyunlar.json")) if o["id"] == hedef))
        self.assertEqual(sonuc[0], sonuc[1])
        self.assertIn("k", sonuc[1])
        self.assertNotIn("ek", sonuc[1])


class YaziliIncelemeHatti(unittest.TestCase):
    """01.01.2027: yazılı incelemelerin çarpanı günlük hatta (kuralın kendisi: motor/test_yazili_inceleme.py)."""

    def test_olcum_gelince_kalkar_ve_hesaba_karismaz(self):
        """Oyun gerçek test kazanır: yazılı inceleme satırları olsa da olmasa da, yayında çarpanı dursa da durmasa da katsayılar
        (k, kc, karma, fk) ve yeni liste aynıdır; "ek" kalkar."""
        yayin = [{a: v for a, v in o.items() if a != "ek" or not v.get("yazili")}
                 for o in oku(os.path.join(topluluk_kalibrasyon.KOK, "yayin", "oyunlar.json"))]
        parcalar = oku(os.path.join(topluluk_kalibrasyon.KOK, "yayin", "parcalar.json"))

        def satirlari(o):      # iki kartta da tahminin 1,5 katı ölçülmüş
            s = [{"oyun_id": o["id"], "gpu": g, "cpu": "AMD Ryzen 5 5600", "coz": 1080, "ayar": "yuksek", "fps": 1, "kaynak": "S"}
                 for g in ("GTX 1650", "GTX 1060 6GB")]
            return [{**x, "fps": 1.5 * kanit.F.tahmin(o, y["pc"])[0]} for x, y in zip(s, yazili_inceleme.olcumlere_cevir(s, parcalar))]
        oyun = next(o for o in yayin if yazili_inceleme.uygun(o) and not hafif_mi(o)
                    and yazili_inceleme.carpan(o, yazili_inceleme.olcumlere_cevir(satirlari(o), parcalar)))
        hedef, satirlar = oyun["id"], {oyun["id"]: satirlari(oyun)}
        testler = [olcum(oyun_id=hedef, video=f"yazili{i}", gpu=g, fps=f) for i, (g, f) in
                   enumerate((("GTX 1650", 60.0), ("GTX 1060 6GB", 84.0), ("RTX 3060", 130.0)))]
        sonuc = []
        for olcumler, ek, yazili in (([], None, satirlar), (testler, None, {}), (testler, None, satirlar),
                                     (testler, {"gpu": 0.5, "yazili": True}, satirlar)):
            with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
                kok = os.path.join(d, "kok")
                os.makedirs(os.path.join(kok, "yayin"))
                with open(os.path.join(kok, "yayin", "oyunlar.json"), "w", encoding="utf-8") as f:
                    json.dump([{**o, "ek": ek} if ek and o["id"] == hedef else o for o in yayin], f)
                shutil.copy(os.path.join(topluluk_kalibrasyon.KOK, "yayin", "parcalar.json"), os.path.join(kok, "yayin"))
                with mock.patch.object(topluluk_kalibrasyon, "KOK", kok), mock.patch.object(yazili_inceleme, "oku", lambda y=yazili: y), \
                        gunluk_hat(d, olcumler):
                    uygulama_verisi.main(d)
                sonuc.append((next(o for o in oku(os.path.join(d, "oyunlar.json")) if o["id"] == hedef),
                              oku(os.path.join(d, "hat_katsayi.json")), oku(os.path.join(d, "hat_karma.json"))))
        testsiz, *testli = sonuc
        self.assertAlmostEqual(testsiz[0]["ek"]["gpu"], 1.5 ** 0.6, delta=0.02)
        self.assertEqual(("k" in testsiz[0], testsiz[1]), (False, {}))
        self.assertEqual(testli[0], testli[1])
        self.assertEqual(testli[0], testli[2])
        self.assertIn("k", testli[0][0])
        self.assertNotIn("ek", testli[0][0])

    def test_tavan_kaydiyla_birlikte(self):
        """Cities: Skylines II: yazılı çarpan işlemci tavanı kaydının üstüne yazılır, yayına tek "ek" çıkar. Yayında kayıt henüz
        yokken başlayan iki gün aynı sonucu verir; ekran kartı sınırındaki tahmin en çok %3 değişir. Far Cry 4 aynen kalır."""
        TK, F, cities = topluluk_kalibrasyon, kanit.F, 949230
        kayitlar = TK.gereksinim_duzeltmeleri()
        gunler = []
        with tempfile.TemporaryDirectory() as d, contextlib.redirect_stdout(io.StringIO()):
            yayin = os.path.join(d, "kok", "yayin")
            os.makedirs(yayin)
            oyunlar = [{**o, "ek": {"gpu": 0.477, "yazili": True}} if o["id"] == cities else
                       {a: v for a, v in o.items() if a != "ek" or o["id"] not in kayitlar}
                       for o in oku(os.path.join(TK.KOK, "yayin", "oyunlar.json"))]
            with open(os.path.join(yayin, "oyunlar.json"), "w", encoding="utf-8") as f:
                json.dump(oyunlar, f)
            shutil.copy(os.path.join(TK.KOK, "yayin", "surum.json"), yayin)
            no = os.path.join(d, "no.json")
            parca_uret.yaz(yayin, no_yol=no)
            for gun in ("1", "2"):
                g = os.path.join(d, gun)
                os.makedirs(g)
                with mock.patch.object(TK, "KOK", os.path.join(d, "kok")), gunluk_hat(g):
                    parca_uret.yaz(yayin, no_yol=no)
                    uygulama_verisi.main(yayin)
                gunler.append([oku(os.path.join(yayin, "oyunlar.json"))] +
                              [oku(os.path.join(g, f"hat_{a}.json")) for a in ("katsayi", "karma", "karar", "cpu")])
            p = oku(os.path.join(yayin, "parcalar.json"))
        self.assertEqual(gunler[0], gunler[1])
        son = {o["id"]: o for o in gunler[1][0]}
        o, temel = son[cities], TK.yazili_temelleri()[cities]
        self.assertEqual((set(o["ek"]), o["ek"]["tum"], o["ek"]["yazili"]), ({"gpu", "tum", "yazili"}, 0.62, True))
        self.assertEqual(son[298110]["ek"], kayitlar[298110])
        # Tavan kaydı olmadan bulunacak çarpanla karşılaştırma
        eski = {a: v for a, v in o.items() if a != "ek"}
        with mock.patch.object(TK, "yazili_temelleri", dict):
            yazili_inceleme.oyunlara_ekle([eski], p)
        self.assertEqual(set(eski["ek"]), {"gpu", "yazili"})
        kart, islemci = 0, 0
        for g in p["gpu"]:
            for c in p["cpu"][::10]:
                for ayar in F.AYAR:
                    pc = F.pc_olustur(g, c, 16)
                    (a, _), (b, sinir) = (F._ham(x, pc, ayar, 1080)[:2] for x in (eski, o))
                    if sinir == "cpu":
                        islemci += b < a * 0.97
                        self.assertLess(b, a * 1.002)        # sınırda çarpanın yuvarlama payı
                    else:
                        kart += 1
                        self.assertAlmostEqual(b / a, 1, delta=0.03)
        self.assertGreater(min(kart, islemci), 100)


class KarmaGunluk(unittest.TestCase):
    """Günlük işin iki turu (ve oyun isteği işi) gerçek veriyle: alanlar her üretimde yeniden yazılır, var olan alanlar
    aynen kalır, sha256 iki dosyanın son halinden."""

    def setUp(self):
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.d = gecici.name
        self.yayin = os.path.join(self.d, "yayin")
        no = shutil.copy(parca_no.DOSYA, self.d)     # listeye yeni parça girince numarası gerçek dosyaya yazılmasın
        for y in (mock.patch.multiple(gunluk, YAYIN=self.yayin, DATA=self.d),
                  mock.patch.object(parca_no, "DOSYA", no),
                  mock.patch.object(gunluk.olcekleme_eslestir, "main"),
                  contextlib.redirect_stdout(io.StringIO())):
            self.enterContext(y)
        self.enterContext(gunluk_hat(self.d))
        self.karma = topluluk_kalibrasyon.karma_oku()

    def uret(self, karma=None):
        """İki tur -> (oyunlar {id: kayıt}, gpu {ad: kayıt}, surum)"""
        with mock.patch.object(topluluk_kalibrasyon, "karma_oku", lambda *a: self.karma if karma is None else karma):
            gunluk.oyun_listesini_yaz()
            gunluk.oyun_listesini_yaz(kalibrasyon_sonra=True)
        return self.oku()

    def oku(self):
        return ({o["id"]: o for o in oku(os.path.join(self.yayin, "oyunlar.json"))},
                {g["ad"]: g for g in oku(os.path.join(self.yayin, "parcalar.json"))["gpu"]},
                oku(os.path.join(self.yayin, "surum.json")))

    def ozet_dogru(self):
        with open(os.path.join(self.yayin, "oyunlar.json"), "rb") as a, \
                open(os.path.join(self.yayin, "parcalar.json"), "rb") as b:
            ozet = hashlib.sha256(a.read() + b"\n" + b.read()).hexdigest()
        self.assertEqual(oku(os.path.join(self.yayin, "surum.json"))["sha256"], ozet)

    def test_alanlar_yazilir_var_olanlar_degismez(self):
        oyunlar, gpu, surum = self.uret()
        self.ozet_dogru()
        self.assertEqual(surum["sema"], 1)
        self.assertEqual({a: g.get("fk") for a, g in gpu.items()}, self.karma["kart"])
        karmali = {i: o["karma"] for i, o in oyunlar.items() if "karma" in o}
        self.assertGreater(len(karmali), 100)
        for i, o in oyunlar.items():
            kalibre = "k" in o or "kc" in (o.get("kalibrasyon") or {})
            surum_farki = "ek" in o and i not in topluluk_kalibrasyon.gereksinim_duzeltmeleri()
            bekle = kalibre and not surum_farki and str(i) in self.karma["oyun"]
            self.assertEqual("karma" in o, bekle, o["ad"])
            if bekle:
                self.assertEqual({a: o["karma"][a] for a in ("k", "ayar")}, self.karma["oyun"][str(i)], o["ad"])
                self.assertIsInstance(o["karma"]["yuksek"], bool)
        self.assertFalse({-4, -11, -12, -13} & set(karmali))
        # karmasız üretim: karma / fk dışında her alan birebir aynı (eski sürümler onları okur)
        oyunlar0, gpu0, _ = self.uret({"kart": {}, "oyun": {}})
        self.ozet_dogru()
        self.assertFalse([o for o in oyunlar0.values() if "karma" in o] + [g for g in gpu0.values() if "fk" in g])
        # tahmine katılmayan testlerin görünmesi tahmine (karmaya) bağlıdır; katılanlar aynı
        def sade(o):
            return {**{a: v for a, v in o.items() if a not in ("karma", "kalibrasyon")},
                    "kal": {a: v for a, v in (o.get("kalibrasyon") or {}).items() if a != "kanit"},
                    "katilan": [x for x in tam_kanit(o) if "dis" not in x]}
        self.assertEqual({i: sade(o) for i, o in oyunlar0.items()}, {i: sade(o) for i, o in oyunlar.items()})
        self.assertEqual(gpu0, {i: {a: v for a, v in g.items() if a != "fk"} for i, g in gpu.items()})

    def test_her_gun_yeniden_yazilir(self):
        _, _, s1 = self.uret()
        kart = {**self.karma["kart"], "GTX 1650": 1.111}
        oyun = {a: v for a, v in self.karma["oyun"].items() if a != "1091500"}
        self.assertIn("1091500", self.karma["oyun"])
        oyunlar, gpu, s2 = self.uret({"kart": kart, "oyun": oyun})
        self.assertNotIn("karma", oyunlar[1091500])          # ölçümü kalmayan oyundan silindi
        self.assertEqual(gpu["GTX 1650"]["fk"], 1.111)
        self.assertGreater(s2["surum"], s1["surum"])
        self.ozet_dogru()
        _, _, s3 = self.uret({"kart": kart, "oyun": oyun})    # değişmediyse sürüm aynı
        self.assertEqual(s3, s2)

    def test_liste_yazilmazsa_parcalar_da_eski_kalir(self):
        """Güven tutarsızlığında oyunlar.json / surum.json yazılmaz: parcalar.json da yayındaki hale döner, yoksa sha256
        tutmaz (uygulama listeyi indirmez) ve yeni fk eski karma ile karışırdı."""
        self.uret()
        with open(os.path.join(self.yayin, "parcalar.json"), "rb") as f:
            once = f.read()
        yeni = {"kart": {**self.karma["kart"], "GTX 1650": 1.111}, "oyun": self.karma["oyun"]}
        hata = [(1, "x", 2, 1)]
        for turlar in ([hata, hata], [[], hata]):
            with self.subTest(turlar=turlar), \
                    mock.patch.object(uygulama_verisi, "guven_kanit_tutarsizliklari", side_effect=turlar):
                if not turlar[0]:      # ilk tur yazdı: yayındaki hal artık onunki
                    with mock.patch.object(topluluk_kalibrasyon, "karma_oku", lambda *a: self.karma):
                        gunluk.oyun_listesini_yaz()
                    with mock.patch.object(topluluk_kalibrasyon, "karma_oku", lambda *a: yeni):
                        gunluk.oyun_listesini_yaz(kalibrasyon_sonra=True)
                else:
                    self.uret(yeni)
                with open(os.path.join(self.yayin, "parcalar.json"), "rb") as f:
                    self.assertEqual(f.read(), once)
                self.ozet_dogru()

    def test_gizlenen_kanitlar_raporda(self):
        self.uret()
        self.assertTrue(gunluk.GIZLENEN_KANIT)
        self.assertNotIn("gizlenen_kanit", oku(os.path.join(self.d, "rapor", "eksik_parcalar.json")))
        x = {"id": 570, "ad": "Dota 2", "video": "v", "bas": 0, "gpu": "GTX 1060 6GB", "ayar": "ultra", "fps": 105.0, "tahmin": 192}
        self.assertEqual(gunluk.gizlenen_kanit_satiri([]), "- Tahminle çeliştiği için uygulamada gösterilmeyen test: 0")
        self.assertEqual(gunluk.gizlenen_kanit_satiri([x]), "- Tahminle çeliştiği için uygulamada gösterilmeyen test: 1 "
                         "(Dota 2, GTX 1060 6GB, Ultra: test 105, tahmin 192)")

    def test_celiski_denetimi_listeyi_durdurmaz(self):
        with mock.patch.object(gunluk.celiski, "gunluk", side_effect=OSError("x")):
            self.assertEqual(gunluk.celiski_satirlari(), ["- Çelişki denetimi: yapılamadı (x)"])
        with mock.patch.object(gunluk.celiski, "gunluk", lambda: {"celisen": [], "aday": []}):
            self.assertEqual(gunluk.celiski_satirlari(), ["- Çelişki denetimi: tahminle çelişen yeni test yok"])

    def test_rapor_satiri(self):
        self.assertEqual(gunluk.karma_satiri({"karma": 160, "karma_kullanici": []}), "\n- Karma model: 160 oyun")
        s = gunluk.karma_satiri({"karma": 159, "karma_kullanici": ["1091500"]})
        self.assertIn("UYARI", s)
        self.assertIn("1091500", s)
        self.assertEqual(gunluk.karma_satiri({"durum": "eski katsayılar korundu", "oyun": None}), "")

    def test_kullanici_grubu_satiri_yalniz_sayi(self):
        self.assertEqual(gunluk.kullanici_grubu_satiri({"kullanici_grup": {"gelen": 41, "giren": 12, "uzak": 7}}),
                         "\n- Kullanıcı grupları: gelen 41, k'ya giren 12, tahminden uzak olduğu için elenen 7")
        self.assertEqual(gunluk.kullanici_grubu_satiri({"durum": "eski katsayılar korundu", "oyun": None}), "")

    def test_kanal_degisim_satiri(self):
        self.assertEqual(gunluk.kanal_degisim_satiri({"kanal_degisen": []}), "")
        self.assertEqual(gunluk.kanal_degisim_satiri({"durum": "eski katsayılar korundu", "oyun": None}), "")
        self.assertEqual(gunluk.kanal_degisim_satiri({"kanal_degisen": [
            {"kanal": "UCa", "ad": "Tech Imperium", "durum": "kontrol", "sayi": 380},
            {"kanal": "UCb", "ad": "Yeni", "durum": "dogrulandi", "sayi": 12}]}),
            "\n- ⚠️ Kanal durumu değişti: Tech Imperium, 380 ölçüm çıktı"
            "\n- ⚠️ Kanal durumu değişti: Yeni, 12 ölçüm girdi")


class GuncelKartlar(unittest.TestCase):
    """"guncel": uygulamanın yükseltme önerisi ve hızlı çiplerinde sunulan, yeni satılan masaüstü kartlar."""
    KALKAN = {"RTX 4070", "RTX 4070 Super", "RX 7600 XT", "RX 7700 XT", "RX 7800 XT", "RX 7900 GRE", "RX 7900 XT",
              "RX 7900 XTX", "RX 6750 XT", "RX 6650 XT", "Arc A750"}

    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as g:
            with contextlib.redirect_stdout(io.StringIO()):
                yol = parca_uret.yaz(g, no_yol=os.path.join(g, "no.json"))
            with open(yol, encoding="utf-8") as f:
                cls.kartlar = [k for k in json.load(f)["gpu"] if not k.get("laptop") and not k.get("dahili")]
        cls.guncel = [k for k in cls.kartlar if k.get("guncel")]

    def test_onerilerden_cikarilan_kartlar_guncel_degil(self):
        adlar = {k["ad"] for k in self.guncel}
        self.assertEqual(adlar & self.KALKAN, set())
        self.assertLessEqual({"Arc B570", "Arc B580", "RTX 5070", "RX 9070 XT"}, adlar)
        self.assertLessEqual(self.KALKAN, {k["ad"] for k in self.kartlar}, "kartlar listede seçilebilir kalır")

    def test_hizli_cipte_onerisiz_kart_kalmaz(self):
        """Uygulamadaki çip kuralı (yukselt.dart): güncel, belleği az olmayan, en az %25 güçlü kart. En güçlü iki
        kartın üstünde kart olmadığı için onlarda çip hiç yoktu."""
        cipsiz = {k["ad"] for k in self.kartlar
                  if not any(g["vram"] >= k["vram"] and g["puan"] >= k["puan"] * 1.25 for g in self.guncel)}
        self.assertEqual(cipsiz, {"RTX 5090", "RTX 4090"})

    def test_yayindaki_isaretler_uretilenle_ayni(self):
        with open(os.path.join(uygulama_verisi.KOK, "yayin", "parcalar.json"), encoding="utf-8") as f:
            yayin = {k["ad"] for k in json.load(f)["gpu"] if k.get("guncel")}
        self.assertEqual(yayin, {k["ad"] for k in self.guncel})


class KartPuanlari(unittest.TestCase):
    """27.12.2026'da düzeltilen 31 kart puanı (dahili, laptop ve eski / yeni masaüstü kartlar; dayanak: Notebookcheck,
    3DCenter, Gamers Nexus, PCGH). Puan yazıldığı her yerde aynı."""
    PUAN = {"Radeon 890M": 35, "Radeon 880M": 33, "Radeon 780M": 32, "Radeon 760M": 26, "Radeon 740M": 16,
            "Radeon 860M": 27, "Radeon 840M": 17, "Radeon 820M": 9, "Radeon 680M": 27, "Radeon 660M": 18,
            "Arc 140V (Lunar Lake)": 35, "Arc 140T": 35, "Arc 130V (Lunar Lake)": 29, "Arc 130T": 29,
            "Arc Graphics (Core Ultra)": 28, "GTX 1650 Laptop": 36, "RTX 2050 Laptop": 35, "MX150": 11, "MX250": 11.5,
            "MX330": 11.5, "MX350": 16, "MX450": 18.5, "MX550": 20, "GTX 860M": 14, "GTX 850M": 11, "GTX Titan Xp": 112,
            "GTX Titan X": 62, "RTX 5060": 141, "RX 7600": 116, "RX 7600 XT": 122, "RX 7650 GRE": 122}

    def test_uygulama_listesi(self):
        kart = {g["ad"]: g["puan"] for g in parca_uret.gpular()}
        self.assertEqual({a: kart[a] for a in self.PUAN}, self.PUAN)

    def test_gereksinim_tablosu_ayni_puani_kullanir(self):
        """parcalar.py (gereksinim metinlerinin okunduğu tablo) aynı adı taşıyan kartta aynı puanda"""
        ortak = {a: parcalar.GPU[a.upper()][0] for a in self.PUAN if a.upper() in parcalar.GPU}
        self.assertGreater(len(ortak), 15)
        self.assertEqual(ortak, {a: self.PUAN[a] for a in ortak})
        # Aynı kartı anlatan yazılışlar: "RX 7000 serisi" (en zayıfı RX 7600), "GTX 860" (GTX 860M)
        self.assertEqual((parcalar.GPU["RX 7000"][0], parcalar.GPU["GTX 860"][0]), (116, 14))


class IslemciAlternatifi(unittest.TestCase):
    """'A or B' işlemci alternatiflerinde en zayıfı referans alınır (her biri yeterli). Ekran kartında geometrik
    ortalama sürüyor."""

    def test_en_zayif(self):
        self.assertEqual(parcalar.islemci_alternatifi([131, 175]), 131)
        self.assertEqual(parcalar.islemci_alternatifi([60]), 60)
        self.assertIsNone(parcalar.islemci_alternatifi([]))

    def test_cyberpunk_onerilen(self):
        r = parcalar.gereksinim_cozumle({"islemci": "Core i7-12700 or Ryzen 7 7800X3D",
                                         "ekran_karti": "GeForce RTX 2060 SUPER or Radeon RX 5700 XT"})
        i7 = dict((a, p) for a, p, _ in parcalar.cpu_bul("Core i7-12700"))
        self.assertEqual(r["cpu"], min(i7.values()))   # i7-12700, 7800X3D değil
        self.assertLess(r["cpu"], 151)                  # eskiden geometrik ortalama: 151.4
        # Ekran kartı alternatifleri değişmedi: geometrik ortalama
        g = [p for _, p in parcalar.gpu_bul("GeForce RTX 2060 SUPER or Radeon RX 5700 XT")]
        self.assertEqual(r["gpu"], parcalar.alternatif_ortalamasi(g))


class TaninmayanIslemciler(unittest.TestCase):
    """27.12.2026: onaylı kanal testleri yalnız işlemcisi listede olmadığı için tahmine katılmıyordu"""
    OKUNAN = {"Ryzen 9 3900XT - 12C/24T (Stock) - https://amzn.to/3gZIBmE": "AMD Ryzen 9 3900XT",
              "Intel Core i9 12900HK - 38W": "Intel Core i9-12900HK",
              "Intel Core 7 230H - Turbo Mode (up to 90W)": "Intel Core 7 230H",
              "Intel core i3 6100U 2.3GHz (mobile skylake)": "Intel Core i3-6100U"}

    def test_videodaki_adla_taninir(self):
        esl = youtube_fps.Eslestirici([], {"gpu": [], "cpu": parca_uret.cpular()})
        self.assertEqual({m: esl.cpu_bul(m) for m in self.OKUNAN}, self.OKUNAN)

    def test_puan_komsularinin_arasinda(self):
        p = {c["ad"]: c["puan"] for c in parca_uret.cpular()}
        for alt, ad, ust in (("AMD Ryzen 9 3900X", "AMD Ryzen 9 3900XT", "AMD Ryzen 9 5900X"),
                             ("Intel Core i7-12700H", "Intel Core i9-12900HK", "Intel Core i9-12900HX"),
                             ("Intel Core i9-12900H", "Intel Core i9-12900HK", "Intel Core i9-12900H"),   # aynı çip, çarpanı açık
                             ("Intel Core 5 220H", "Intel Core 7 230H", "Intel Core 7 240H"),
                             ("Intel Core i3-7020U", "Intel Core i3-6100U", "Intel Core i5-6200U")):
            self.assertLessEqual(p[alt], p[ad], ad)
            self.assertLessEqual(p[ad], p[ust], ad)

    def test_katalogda_ikinci_kopyasi_yok_ve_gereksinim_puani_degismez(self):
        katalog = oku(os.path.join(uygulama_verisi.KOK, "data", "parca_katalogu.json"))["cpu"]
        self.assertEqual([c["ad"] for c in katalog if c["ad"] in self.OKUNAN.values()], [])
        yeni = {c["ad"]: c for c in parca_uret.yeni_parcalar()["cpu"]}
        for ad in self.OKUNAN.values():
            self.assertTrue(yeni[ad]["katalog"], "sonradan eklenen parça yayındaki gereksinimleri değiştirmez")


class ParcaVeGereksinimDuzeltmeleri(unittest.TestCase):
    def test_eksik_gpu_ve_cpu_taninir(self):
        parcalar.OLAYLAR.clear()
        self.assertEqual(parcalar.gpu_bul("Radeon RX 9060")[0][0], "RX 9060")
        self.assertEqual(parcalar.gpu_bul("AMD Radeon VEGA64")[0][0], "VEGA 64")
        self.assertEqual(parcalar.gpu_bul("GeForce 6600GT / 7800GTX")[0][0], "6600 GT")
        self.assertEqual(parcalar.gpu_bul("Intel UHD Graphics 610")[0][0], "UHD 610")
        self.assertEqual(parcalar.gpu_bul("GeForce 7600 GT (256 MB)")[0][0], "7600 GT")
        self.assertEqual(parcalar.gpu_bul("GeForce 8800 GTS (512 MB)")[0][0], "8800 GTS")
        self.assertEqual(parcalar.gpu_bul("1GB of VRAM: Intel HD 3000 GPU / AMD HD 5450 / Nvidia 9400 GT"),
                         [("HD 3000", 1.5), ("HD 5450", 1), ("9400 GT", 1.5)])
        self.assertEqual(parcalar.gpu_bul("nVidia GeForce 780/970/1050 or AMD Radeon 7950/280/470 (3 GB VRAM)"),
                         [("GTX 780", 35), ("GTX 970", 45), ("GTX 1050", 23), ("RX 470", 42), ("R9 280", 28), ("HD 7950", 28)])
        self.assertFalse([o for o in parcalar.OLAYLAR if o[1] == "taninmadi"])

        self.assertEqual(parcalar.cpu_bul("Intel Core i3-5050U")[0][0], "I3-5050U")
        self.assertEqual(parcalar.cpu_bul("Intel Core i5-5300U")[0][0], "I5-5300U")
        self.assertEqual(parcalar.cpu_bul("Intel Core i3")[0][:2], ("I3", 40))
        self.assertEqual(parcalar.cpu_bul("Intel Celeron / AMD Phenom"), [("PHENOM", 20, True), ("CELERON", 18, True)])

    def test_64_bit_notu_islemci_sanilmaz(self):
        alan = uygulama_verisi.alanlari_ayir(
            "Minimum:\nRequires a 64-bit processor and operating system\nMemory: 8 GB RAM\nGraphics: GeForce GTX 1050"
        )
        self.assertNotIn("islemci", alan)

    def test_kanit_cpu_olcumlerini_dislar(self):
        kayitlar = [
            olcum(bas=10, gpu="RTX 4090", cpu="Ryzen 5 5600", tur="cpu", grup="vid1:10", fps=180),
            olcum(bas=20, gpu="RTX 4060", fps=100),
        ]
        self.assertEqual(len(kanit.kanitlar(kayitlar)[100]), 1)
        self.assertEqual(kanit.kanitlar(kayitlar)[100][0]["gpu"], "RTX 4060")
        oyun, _ = kanit.low_oranlari([olcum(bas=10, tur="cpu", low1=50, fps=100),
                                      olcum(bas=20, low1=80, fps=100)])
        self.assertEqual(oyun, {100: 0.8})      # yalnız ikinci ölçüm: 0,65 olsaydı işlemci ölçümü sayılmış olurdu


class Gt210(unittest.TestCase):
    """GeForce 210 (GT 210): 1'in altında puanlı ilk kart. Windows "NVIDIA GeForce 210" bildirir (eskiAdlar; uygulamanın
    eşleştirmesi: site/test_fps_motoru.py Gt210Uygulama)."""

    @classmethod
    def setUpClass(cls):
        cls.gecici = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.gecici.cleanup)
        with contextlib.redirect_stdout(io.StringIO()):
            cls.uretilen = oku(parca_uret.yaz(cls.gecici.name, no_yol=os.path.join(cls.gecici.name, "no.json")))

    def adlar(self, metin):
        parcalar.OLAYLAR.clear()
        return [a for a, _ in parcalar.gpu_bul(metin)]

    def test_kayit_ve_eski_ad(self):
        yayin = oku(os.path.join(uygulama_verisi.KOK, "yayin", "parcalar.json"))
        for p in (self.uretilen, yayin):
            g = [x for x in p["gpu"] if x["ad"] == "GT 210"]
            self.assertEqual(len(g), 1)
            self.assertEqual({a: g[0][a] for a in ("marka", "puan", "vram", "laptop")},
                             {"marka": "NVIDIA", "puan": 0.5, "vram": 1, "laptop": False})
            self.assertEqual(p["eskiAdlar"].get("GeForce 210"), "GT 210")

    def test_yayindaki_numara(self):
        """Yeni kart en büyük + 1 (363) aldı; öbür kartların 1-362 numaraları yerinde"""
        no = oku(parca_no.DOSYA)["gpu"]
        self.assertEqual(no["GT 210"], 363)
        self.assertEqual(sorted(v for a, v in no.items() if v <= 362), list(range(1, 363)))
        yayin = {g["ad"]: g["no"] for g in oku(os.path.join(uygulama_verisi.KOK, "yayin", "parcalar.json"))["gpu"]}
        self.assertEqual(yayin, {a: no[a] for a in yayin})

    def test_zayif_kart_listenin_basina_gelmez(self):
        """Yeni kartlar listenin başına eklenir (en güncel üstte); markasının en zayıfı olan eski kart, o markanın aynı
        türdeki kartlarının sonuna"""
        ad = [g["ad"] for g in self.uretilen["gpu"]]
        self.assertEqual(ad[0], "RTX 5090")
        nv = [(g["ad"], g["puan"]) for g in self.uretilen["gpu"] if g["marka"] == "NVIDIA" and not g["laptop"]]
        self.assertEqual(nv[-1][0], "GT 210")
        self.assertEqual(ad[ad.index("GTS 450"):ad.index("GT 210") + 1], [a for a, _ in nv[-(ad.index("GT 210") - ad.index("GTS 450") + 1):]])
        # Aradaki kartlar (parça isteğiyle gelenler) güçlüden zayıfa
        son = [p for _, p in nv[[a for a, _ in nv].index("GTS 450"):]]
        self.assertEqual(son, sorted(son, reverse=True))
        temel = [{"ad": "A", "marka": "NVIDIA", "puan": 100, "laptop": False}]
        yeni = parca_uret._yenileri_ekle(temel, [{"ad": "Y", "marka": "NVIDIA", "puan": 150}], True)
        self.assertEqual([x["ad"] for x in yeni], ["Y", "A"])

    def test_gereksinim_metninde_taninir(self):
        for m in ("GeForce 210", "NVIDIA GeForce 210 1GB", "GeForce 210 590Mhz", "GT 210", "nVidia GT210"):
            self.assertEqual(self.adlar(m), ["GT 210"], m)

    def test_baska_210_bu_karta_eslesmez(self):
        for m in ("R9 210", "AMD Radeon R9 210", "Radeon R5 210", "AMD Radeon 210", "RX 210", "HD 210", "MX210",
                  "GeForce MX210", "NVIDIA GeForce MX 210", "GeForce 210M", "GeForce 210 M", "GT 210M", "Radeon 210M",
                  "Intel UHD Graphics 210", "Arc A210", "210 MB", "210 GB available space", "NVIDIA 210 MB VRAM",
                  "GeForce 210 MB", "NVIDIA 210.40 driver", "GeForce driver 210", "NVIDIA 210 W", "NVIDIA 210W",
                  "GTX 1060/210 W", "GeForce 2100", "GeForce GTX 1210", "DirectX 11, 210 FPS"):
            self.assertNotIn("GT 210", self.adlar(m), m)

    def test_gercek_metinlerde_yalniz_geforce_210(self):
        """Listedeki bütün oyunların gereksinim yazılarında kart yalnız açıkça yazıldığında bulunur"""
        for o in oku(os.path.join(uygulama_verisi.KOK, "yayin", "oyunlar.json")):
            for a in ("minYazi", "onerYazi"):
                m = (o.get(a) or {}).get("ekran_karti") or ""
                if "GT 210" in self.adlar(m):
                    self.assertRegex(m.upper(), r"(GEFORCE|GT)\s?210\b", o["ad"])


if __name__ == "__main__":
    unittest.main()
