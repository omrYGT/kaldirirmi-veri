"""
"Açılmaz" kararı (uygulama 0.12.3+: FpsMotoru.acilmaz, site/fps_motoru.acilmaz): kartı ya da işlemcisi oyunun istediği
özelliği desteklemeyen bilgisayarda FPS yerine "Açılmaz" gösterilir.
  1. Tablolar: şartlı her oyun x her kart nesli, şartlı her oyun x her komut seti (veriden üretilir); Python ve Dart.
  2. Elle doğrulanmış örnekler: açılmayanlar ve FPS göstermeye devam edenler.
  3. FPS hesabı hiç değişmez; engellenmeyen her oyunda seviye ve hedef de şartsız kayıtla aynı.
  4. Çelişki denetimi: tahmine katılan bir ölçümün kartı ya da işlemcisi o oyunda "açılmaz" çıkamaz.
  5. Eski biçimli ya da bozuk veri hata vermez, hiçbir şeyi engellemez.
  6. Site: oyun ve kart sayfalarında FPS yerine "Açılmaz"; örnek cümle, soru-cevap ve arama açıklaması açılan kartlardan.
Veri dosyaları ve üretimi: motor/test_acilmama.py. Ağa çıkmaz.  Kullanım:  python site/test_acilmaz.py
"""
import os
import re
import sys
import tempfile
import unittest

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(KOK, k) for k in ("site", "motor")]
import acilmama  # noqa: E402
import fps_motoru as F  # noqa: E402
import test_fps_motoru as E  # noqa: E402
import uret  # noqa: E402

VERI = E._oku(os.path.join(KOK, "data", "acilmama.json"))
KART = {int(a): k for a, k in VERI["kart"].items()}
ISLEMCI = {int(a): k for a, k in VERI["islemci"].items()}
KOMUTLAR = ("yok", "avx", "f16c", None)       # None: eksik yok (AVX2 var) ya da bilinmiyor
GUC = {None: 3, "yok": 0, "avx": 1, "f16c": 2, "avx2": 3}

APEX, ELDEN, FC26, FC27, GHOST, RIVALS = 1172470, 1245620, 3405690, 4080220, 2215430, 2767030
DOOM, SPIDER2, HELLDIVERS, ENSHROUDED, BF6, FF16, FORZA6 = 3017860, 2651280, 553850, 1203620, 2807960, 2515020, 2483190

GUCLU_KART, GUCLU_ISLEMCI = "RTX 5090", "AMD Ryzen 7 9800X3D"
# (oyun, kart, işlemci) -> (kart nedeni, işlemcinin eksik komut seti)
ACILMAZ = [
    ((APEX, "GTX 770 2GB", GUCLU_ISLEMCI), ("dx12", None)),
    ((ELDEN, "GTX 750 Ti 2GB", GUCLU_ISLEMCI), ("dx12", None)),
    ((FC26, "GTX 960M 4GB", GUCLU_ISLEMCI), ("dx12", None)),
    ((RIVALS, "Iris Xe", GUCLU_ISLEMCI), ("dx12", None)),
    ((DOOM, "GTX 1660 Super", GUCLU_ISLEMCI), ("isin", None)),
    ((SPIDER2, "RX 580 8GB", GUCLU_ISLEMCI), ("surum", None)),
    ((GHOST, GUCLU_KART, "Intel Core i7-2600K"), (None, "f16c")),
    ((FC27, GUCLU_KART, "Intel Core i7-3770"), (None, "avx2")),
    ((FC27, "GTX 750 Ti 2GB", "Intel Core i7-3770"), (None, "avx2")),   # FC 27'de kart şartı yok
    ((APEX, "GTX 770 2GB", "Intel Core i7-3770"), ("dx12", None)),
]
ACILIR = [
    (ELDEN, "GT 1030", GUCLU_ISLEMCI), (ELDEN, "Iris Xe", GUCLU_ISLEMCI), (HELLDIVERS, "Iris Xe", GUCLU_ISLEMCI),
    (ENSHROUDED, "GTX 750 Ti 2GB", GUCLU_ISLEMCI), (FC27, "GTX 750 Ti 2GB", GUCLU_ISLEMCI),
    (GHOST, GUCLU_KART, "Intel Core i7-3770"), (BF6, "RX 580 8GB", GUCLU_ISLEMCI), (FF16, "RX 580 8GB", GUCLU_ISLEMCI),
    (SPIDER2, "RX Vega 56", GUCLU_ISLEMCI), (SPIDER2, "GTX 1060 6GB", GUCLU_ISLEMCI), (FORZA6, "GTX 1650", GUCLU_ISLEMCI),
]


def pc(nesil=None, komut=None):
    g, c = {"puan": 60.0, "vram": 8}, {"puan": 100.0}
    return F.pc_olustur({**g, **({"nesil": nesil} if nesil else {})}, {**c, **({"komut": komut} if komut else {})})


def bekle(o, nesil, komut):
    """Karar kuralının motordan bağımsız yazılışı, doğrudan data/acilmama.json'dan"""
    kart = KART[o]["neden"] if o in KART and nesil in KART[o]["acilmaz"] else None
    islemci = ISLEMCI[o] if o in ISLEMCI and GUC[komut] < GUC[ISLEMCI[o]] else None
    return {"kart": kart, "islemci": islemci} if kart or islemci else None


class Ortak(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.oyunlar, cls.parcalar = E.karmali_yayin()
        cls.oyun = {o["id"]: o for o in cls.oyunlar}
        cls.gpu = {g["ad"]: g for g in cls.parcalar["gpu"]}
        cls.cpu = {c["ad"]: c for c in cls.parcalar["cpu"]}
        cls.sartli = [o for o in cls.oyunlar if o["id"] in KART or o["id"] in ISLEMCI]

    def yap(self, kart, islemci, ram=16):
        return F.pc_olustur(self.gpu[kart], self.cpu[islemci], ram)


class Tablo(Ortak):
    def test_27_oyun_11_nesil(self):
        self.assertEqual((len(KART), len(acilmama.NESILLER)), (27, 11))
        engelli = 0
        for o in KART:
            for nesil in acilmama.NESILLER:
                b = bekle(o, nesil, None)
                self.assertEqual(F.acilmaz(self.oyun[o], pc(nesil)), b, (self.oyun[o]["ad"], nesil))
                engelli += b is not None
            self.assertIsNone(F.acilmaz(self.oyun[o], pc("yeni")), self.oyun[o]["ad"])
            self.assertIsNone(F.acilmaz(self.oyun[o], pc()), self.oyun[o]["ad"])     # nesli bilinmeyen kart
        self.assertEqual(engelli, sum(len(k["acilmaz"]) for k in KART.values()))

    def test_12_oyun_4_komut(self):
        self.assertEqual(len(ISLEMCI), 12)
        for o, gereken in ISLEMCI.items():
            for komut in KOMUTLAR:
                b = bekle(o, None, komut)
                self.assertEqual(F.acilmaz(self.oyun[o], pc(None, komut)), b, (self.oyun[o]["ad"], komut))
            self.assertIsNotNone(F.acilmaz(self.oyun[o], pc(None, "yok")), self.oyun[o]["ad"])
            self.assertEqual(F.acilmaz(self.oyun[o], pc(None, "f16c")) is not None, gereken == "avx2", self.oyun[o]["ad"])

    def test_iki_neden_birlikte(self):
        ikisi = [o for o in KART if o in ISLEMCI]
        self.assertEqual(len(ikisi), 3)
        for o in ikisi:
            nesil = KART[o]["acilmaz"][0]
            self.assertEqual(F.acilmaz(self.oyun[o], pc(nesil, "yok")), {"kart": KART[o]["neden"], "islemci": ISLEMCI[o]})

    def test_engelde_seviye_ve_hedef(self):
        """Çok güçlü bir kart ve en düşük hedefte bile: Kaldırmaz, hedefte değil"""
        for o in self.sartli:
            g = {"puan": 900.0, "vram": 32, "nesil": KART[o["id"]]["acilmaz"][0] if o["id"] in KART else "yeni"}
            p = F.pc_olustur(g, {"puan": 300.0, "komut": "yok"}, 64)
            self.assertGreater(F.tahmin(o, p, "dusuk")[0], 28, o["ad"])
            for hedef in E.HEDEFLER:
                self.assertEqual((F.seviye(o, p, hedef), F.hedefte(o, p, hedef)), ("kaldirmaz", False), o["ad"])

    def test_dart_ile_ayni(self):
        """Her nesilden bir kart ve her komut setinden bir işlemci, gerçek parçalarla; şartlı oyunlar ve ilk 30 oyun"""
        nesil, komut = acilmama.parca_alanlari()
        kart = {n: next(a for a in self.gpu if nesil.get(a) == n) for n in acilmama.NESILLER}
        islemci = {k: next(a for a in self.cpu if komut.get(a) == k) for k in KOMUTLAR}
        durumlar = [{"gpu": g, "cpu": c, "ram": 16, "watt": None, "hedefler": list(E.HEDEFLER)}
                    for g in [*kart.values(), "MX570"] for c in islemci.values()]
        ids = {o["id"] for o in self.sartli}
        oyunlar = self.sartli + sorted((o for o in self.oyunlar if o["id"] not in ids), key=lambda o: o["sira"])[:30]
        sonuc = E.dart_calistir(E.dart_hazir(), oyunlar, self.parcalar, durumlar)
        sayi, farklar = E.karsilastir(sonuc, oyunlar, durumlar, self.gpu, self.cpu)
        print(f"\naçılmaz: {sayi} karşılaştırma, {len(farklar)} fark", file=sys.stderr)
        self.assertEqual(farklar[:10], [])
        for i, oyun_id, *_, az in sonuc:
            d = durumlar[i]
            b = bekle(oyun_id, nesil.get(d["gpu"]), komut.get(d["cpu"]))
            self.assertEqual(az, [b["kart"] or "", b["islemci"] or ""] if b else [], (self.oyun[oyun_id]["ad"], d))


class Ornekler(Ortak):
    def test_acilmaz(self):
        for (o, g, c), neden in ACILMAZ:
            p, ad = self.yap(g, c), (self.oyun[o]["ad"], g, c)
            az = F.acilmaz(self.oyun[o], p)
            self.assertIsNotNone(az, ad)
            self.assertEqual((az["kart"], az["islemci"]), neden, ad)
            self.assertEqual((F.seviye(self.oyun[o], p), F.hedefte(self.oyun[o], p)), ("kaldirmaz", False), ad)
        for g in self.gpu:      # i7-3770 ile FC 27: kart ne olursa olsun
            self.assertIsNotNone(F.acilmaz(self.oyun[FC27], self.yap(g, "Intel Core i7-3770")), g)

    def test_fps_gostermeye_devam_eder(self):
        for o, g, c in ACILIR:
            self.assertIsNone(F.acilmaz(self.oyun[o], self.yap(g, c)), (self.oyun[o]["ad"], g, c))
        mx570 = self.yap("MX570", GUCLU_ISLEMCI)
        self.assertEqual([o["ad"] for o in self.oyunlar if F.acilmaz(o, mx570)], [])

    def test_parca_degisince_karar_degisir(self):
        o = self.oyun[APEX]
        self.assertIsNotNone(F.acilmaz(o, self.yap("GTX 770 2GB", GUCLU_ISLEMCI)))
        self.assertIsNone(F.acilmaz(o, self.yap("GTX 1060 6GB", GUCLU_ISLEMCI)))
        f = self.oyun[FC27]     # engel işlemcide: yalnız kart değiştirmek açmaz
        self.assertIsNotNone(F.acilmaz(f, self.yap(GUCLU_KART, "Intel Core i7-3770")))
        self.assertIsNone(F.acilmaz(f, self.yap("GTX 750 Ti 2GB", GUCLU_ISLEMCI)))


class DegismeyenSonuclar(Ortak):
    def test_fps_ayni_ve_oteki_oyunlarda_her_sey_ayni(self):
        """Şart alanları olmayan kayıtla (bugünkü yayın) karşılaştırma: her PC, her oyun"""
        sade = {o["id"]: o for o in E.sartsiz(self.oyunlar)}
        engelli = 0
        for d in E.durumlar():
            p = F.pc_olustur(self.gpu[d["gpu"]], self.cpu[d["cpu"]], d["ram"], d["watt"])
            for o in self.sartli:
                s = sade[o["id"]]
                for ayar in F.AYAR_SIRA:
                    self.assertEqual(F.tahmin(o, p, ayar), F.tahmin(s, p, ayar), (o["ad"], d))
                self.assertIsNone(F.acilmaz(s, p))
                if F.acilmaz(o, p):
                    engelli += 1
                    continue
                self.assertEqual((F.seviye(o, p), F.hedefte(o, p)), (F.seviye(s, p), F.hedefte(s, p)), (o["ad"], d))
        self.assertGreater(engelli, 50)

    def test_otuz_alti_oyunun_disinda_karar_yok(self):
        self.assertEqual(len(self.sartli), 36)
        ids = {o["id"] for o in self.sartli}
        self.assertEqual({o["id"] for o in self.oyunlar if "kartSarti" in o or "islemciSarti" in o}, ids)
        zayif = pc("nv_kepler", "yok")
        self.assertEqual([o["ad"] for o in self.oyunlar if o["id"] not in ids and F.acilmaz(o, zayif)], [])


class Celiski(Ortak):
    """Tahmine katılan bir ölçüm, "açılmaz" dediğimiz kart ya da işlemciyle alınmış olamaz. Yeni bir ölçüm burada
    takılırsa ya ölçüm yanlış okunmuştur ya da data/acilmama.json'daki şart yanlıştır (otomatik düzeltilmez)."""
    ESKI_APEX = "_QNzEsJ0zws"

    def celisen(self, kayitlar):
        l = []
        for k in kayitlar:
            o, g, c = self.oyun.get(k.get("oyun_id")), self.gpu.get(k.get("gpu")), self.cpu.get(k.get("cpu"))
            if k.get("durum") not in ("otomatik", "onayli") or not o:
                continue
            if F.acilmaz(o, F.pc_olustur(g or {"puan": 1.0}, c or {"puan": 1.0})):
                l.append((o["ad"], k.get("gpu"), k.get("cpu"), k.get("video"), k.get("bas")))
        return l

    def test_olcumler(self):
        olcum = E._oku(os.path.join(KOK, "data", "youtube", "olcumler.json"))
        self.assertGreater(sum(k.get("durum") in ("otomatik", "onayli") for k in olcum), 500)
        self.assertEqual(self.celisen(olcum), [])
        # Bilinen tek istisna: Apex Legends, DirectX 11 kaldırılmadan önceki sürüm; hesaptan çıkarıldı
        apex = [k for k in olcum if k.get("video") == self.ESKI_APEX and k["oyun_id"] == APEX]
        eski = [k for k in apex if k.get("not") == "eski sürüm, artık açılmıyor"]
        self.assertEqual(sorted(k["bas"] for k in eski), [286, 647])
        self.assertEqual({k["durum"] for k in apex}, {"kontrol"})
        self.assertEqual(len(self.celisen([{**k, "durum": "otomatik"} for k in eski])), 2)      # denetim gerçekten yakalıyor

    def test_elle_okumalar(self):
        okuma = E._oku(os.path.join(KOK, "data", "youtube", "elle_okumalar.json"))
        kayitlar = okuma if isinstance(okuma, list) else next(v for v in okuma.values() if isinstance(v, list))
        self.assertGreater(len(kayitlar), 500)
        self.assertEqual(self.celisen([{"durum": "onayli", **k} for k in kayitlar]), [])


class EskiVeri(Ortak):
    def test_eksik_ya_da_bozuk_alan_engellemez(self):
        o = {a: v for a, v in self.oyun[APEX].items() if a != "kartSarti"}
        p = pc("nv_kepler", "yok")
        for ek in ({}, {"kartSarti": None}, {"kartSarti": "nv_kepler"}, {"kartSarti": []}, {"kartSarti": {}},
                   {"kartSarti": {"neden": "dx12"}}, {"kartSarti": {"neden": "dx12", "acilmaz": "nv_kepler"}},
                   {"kartSarti": {"neden": "dx12", "acilmaz": []}}, {"kartSarti": {"neden": 5, "acilmaz": ["nv_kepler"]}},
                   {"kartSarti": {"acilmaz": ["nv_kepler"]}}, {"kartSarti": {"neden": "dx12", "acilmaz": [None, 3]}},
                   {"islemciSarti": None}, {"islemciSarti": "avx512"}, {"islemciSarti": 2}, {"islemciSarti": ["avx"]},
                   {"islemciSarti": "yok"}):
            self.assertIsNone(F.acilmaz({**o, **ek}, p), ek)
        # Bu sürümün tanımadığı neden yine engeller; genel metinle ("surum") gösterilir
        self.assertEqual(F.acilmaz({**o, "kartSarti": {"neden": "yeni_neden", "acilmaz": ["nv_kepler"]}}, p),
                         {"kart": "surum", "islemci": None})
        bozuk = F.pc_olustur({"puan": 9, "nesil": 7}, {"puan": 9, "komut": "sse9"})
        eksik = {a: v for a, v in F.pc_olustur({"puan": 9}, {"puan": 9}).items() if a not in ("nesil", "komut")}
        for p in (bozuk, eksik):
            self.assertEqual([x["ad"] for x in self.sartli if F.acilmaz(x, p)], [])

    def test_dart_ile_ayni(self):
        """Aynı bozuk kayıtlar uygulamanın fromJson'uyla da okunur"""
        temel = {a: v for a, v in self.oyun[APEX].items() if a not in ("kartSarti", "islemciSarti")}
        ekler = [{}, {"kartSarti": None}, {"kartSarti": "x"}, {"kartSarti": []}, {"kartSarti": {}}, {"kartSarti": {"neden": "dx12"}},
                 {"kartSarti": {"neden": "dx12", "acilmaz": "nv_kepler"}}, {"kartSarti": {"neden": 5, "acilmaz": ["nv_kepler"]}},
                 {"kartSarti": {"acilmaz": ["nv_kepler"]}}, {"kartSarti": {"neden": "dx12", "acilmaz": [None, 3, "nv_kepler"]}},
                 {"kartSarti": {"neden": "yeni_neden", "acilmaz": ["nv_kepler"]}}, {"islemciSarti": None}, {"islemciSarti": 2},
                 {"islemciSarti": "avx512"}, {"islemciSarti": ["avx"]}, {"islemciSarti": "yok"}, {"islemciSarti": "avx"}]
        oyunlar = [{**temel, **ek, "id": i + 1} for i, ek in enumerate(ekler)]
        g, c = self.gpu["GTX 770 2GB"], self.cpu["Intel Pentium G4560"]
        p = {"gpu": [g, {**g, "ad": "bozuk nesil", "nesil": 7}, {**g, "ad": "yeni nesil", "nesil": "nv_2030"}],
             "cpu": [c, {**c, "ad": "bozuk komut", "komut": 3}, {**c, "ad": "yeni komut", "komut": "sse9"}]}
        durumlar = [{"gpu": a["ad"], "cpu": b["ad"], "ram": 16, "watt": None, "hedefler": [60]} for a in p["gpu"] for b in p["cpu"]]
        sonuc = E.dart_calistir(E.dart_hazir(), oyunlar, p, durumlar)
        _, farklar = E.karsilastir(sonuc, oyunlar, durumlar, {a["ad"]: a for a in p["gpu"]}, {b["ad"]: b for b in p["cpu"]})
        self.assertEqual(farklar[:10], [])
        self.assertEqual(sum(1 for s in sonuc if s[-1]), 3 * 2 + 3)     # kart: 2 kayıt x 3 işlemci; işlemci: 1 kayıt x 3 kart


class Site(unittest.TestCase):
    """Sitedeki sayfalar (site/uret.py), sitenin kendi kartlarıyla"""
    @classmethod
    def setUpClass(cls):
        cls.site = s = uret.Site(os.path.join(tempfile.gettempdir(), "kullanilmaz"))
        for o in s.oyunlar:
            if o["id"] in KART:
                o["kartSarti"] = {a: KART[o["id"]][a] for a in ("neden", "acilmaz")}
            if o["id"] in ISLEMCI:
                o["islemciSarti"] = ISLEMCI[o["id"]]
        cls.oyun = {o["id"]: o for o in s.oyunlar}
        cls.sartli = [o for i, o in cls.oyun.items() if i in KART or i in ISLEMCI]

    def satirlar(self, sayfa):
        """{ilk hücredeki ad: satırın geri kalanı}"""
        govde = sayfa.split('<table class="tablo">')[1].split("</tbody>")[0].split("<tbody>")[1]
        return {uret.html.unescape(re.search(r">([^<]+)</a>", s).group(1)): s.split("</td>", 1)[1]
                for s in govde.split("<tr>")[1:]}

    def test_oyun_sayfasi(self):
        kapanan = 0
        for o in self.sartli:
            for dil, acilmaz in (("tr", "Açılmaz"), ("en", "Won't launch")):
                sayfa = self.site.oyun_sayfasi(o, dil, [])[2]
                satir = self.satirlar(sayfa)
                self.assertEqual(len(satir), len(self.site.kartlar))
                kapali = {k["ad"] for k in self.site.kartlar if F.acilmaz(o, k["pc"])}
                for ad, s in satir.items():
                    if ad in kapali:
                        self.assertEqual(s, f'<td class="f k" colspan="5">{acilmaz}</td></tr>', (o["ad"], ad))
                    else:
                        self.assertEqual(len(re.findall(r'<td class="f [yak]">\d+\+?', s)), 5, (o["ad"], ad))
                self.assertEqual(uret.M[dil]["acilmaz_not"] in sayfa, bool(kapali), o["ad"])
                # Arama sonucundaki açıklama yalnız FPS gösterilen kartları sayar
                aciklama = re.search(r'<meta name="description" content="([^"]*)"', sayfa).group(1)
                self.assertRegex(aciklama, rf"\b{len(self.site.kartlar) - len(kapali)} (ekran kartında|graphics cards)")
                kapanan += len(kapali)
        self.assertGreater(kapanan, 40)

    def test_ornek_acilan_karttan(self):
        """Örnek cümle, açıklama ve soru-cevap hiçbir zaman açılmayan kartın FPS'ini yazmaz"""
        doom, tum = self.oyun[DOOM], self.site.kartlar
        self.addCleanup(setattr, self.site, "kartlar", tum)
        self.site.kartlar = [k for k in tum if k["ad"] in ("GTX 1050 Ti", "GTX 1650", "GTX 1660 Super", "RTX 2060 6GB")]
        for dil in ("tr", "en"):
            sayfa = self.site.oyun_sayfasi(doom, dil, [])[2]
            tablo = sayfa.split("</table>")[0].split('<table class="tablo">')[1]
            for ad in ("GTX 1050 Ti", "GTX 1650", "GTX 1660 Super"):
                self.assertNotIn(ad, sayfa.replace(tablo, ""), ad)
            self.assertIn("RTX 2060 6GB", sayfa.replace(tablo, ""))
        # Örnek bulunabilsin: her oyun sitedeki kartların en az birinde açılır
        for o in self.sartli:
            self.assertTrue(any(F.acilmaz(o, k["pc"]) is None for k in tum), o["ad"])

    def test_kart_sayfasi(self):
        k = next(k for k in self.site.kartlar if k["ad"] == "Iris Xe")
        for dil, acilmaz in (("tr", "Açılmaz"), ("en", "Won't launch")):
            sayfa = self.site.kart_sayfasi(k, dil)[2]
            satir = self.satirlar(sayfa)
            self.assertEqual(satir["Marvel Rivals"], f'<td class="f k" colspan="5">{acilmaz}</td></tr>')
            self.assertNotIn(acilmaz, satir["ELDEN RING"])
            self.assertIn(uret.M[dil]["acilmaz_not"], sayfa)
        # Açılmayan oyun "Kaldırmaz" sayacına girer, "Rahat oynar"a girmez
        say = [int(n) for n in re.findall(r'<strong class="f [yak]">(\d+)</strong>', self.site.kart_sayfasi(k, "tr")[2])]
        self.assertEqual(sum(say), len(self.site.oyunlar))
        self.assertEqual(say[2], sum(1 for o in self.site.oyunlar if F.seviye(o, k["pc"]) == "kaldirmaz"))
        # Hiçbir popüler oyunu kapanmayan kartta not yok
        k = next(k for k in self.site.kartlar if k["ad"] == "RTX 4060")
        self.assertNotIn(uret.M["tr"]["acilmaz_not"], self.site.kart_sayfasi(k, "tr")[2])

    def test_ana_sayfada_acilmayan_ornek_yok(self):
        """Canlı örnek, "parça parça kur" ve popüler tablo FPS çizer: buradaki oyunlar o kartlarda açılmalı"""
        s = self.site
        for i in uret.CANLI_OYUNLAR + (uret.KUR_OYUN,):
            for ad in uret.CANLI_KARTLAR + (uret.KUR_KART,):
                self.assertIsNone(F.acilmaz(self.oyun[i], s.kart_bul(ad)["pc"]), (i, ad))
        for o in s.oyunlar[:uret.ANA_TABLO_OYUN]:
            self.assertIsNone(F.acilmaz(o, s.kart_bul(uret.TABLO_KART)["pc"]), o["ad"])

    def test_sartsiz_oyunun_sayfasi_ayni(self):
        o = next(o for o in self.site.oyunlar if o["id"] not in KART and o["id"] not in ISLEMCI)
        for dil in ("tr", "en"):
            sayfa = self.site.oyun_sayfasi(o, dil, [])[2]
            self.assertNotIn(uret.M[dil]["acilmaz"], sayfa)
            self.assertNotIn('colspan="5"', sayfa)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    unittest.main()
