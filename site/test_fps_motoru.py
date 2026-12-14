"""
FPS motorunun üç kopyası aynı sonucu veriyor mu?
  1. site/fps_motoru.py  ile uygulamadaki Dart motoru (lib/motor/fps_motoru.dart)   -> DartIleAyni
  2. motor/topluluk_kalibrasyon.ham_tahmin  ile site/fps_motoru._ham                 -> KalibrasyonIleAyni
     (kalibrasyon oyun katsayısını hesaplarken katsayısız ve tabansız 1080p ham değeri kullanır; Dart gerekmez)
  3. Kalibrasyon alanları (k ve "kalibrasyon" nesnesi {k, kc, guven}; geçersiz değerler dahil) elle doldurulmuş
     kayıtlarla ikisi aynı FPS'i, aynı tahmin kaynağını ("kalibre" / "gereksinim") ve aynı güven bilgisini veriyor mu;
     Overwatch 2 ölçüme yakın mı -> KalibreKayit
  4. Mağazadaki / incelemedeki eski sürümlerin (0.10.2, 0.10.3; kc'yi ve "kalibrasyon" nesnesini bilmez) motoru
     yeni yayında: tahmini "kalibrasyon"suz kayıtla Python motoruyla aynı, rozeti tahminle çelişmiyor -> EskiSurumUyumu

Uygulamanın motor dosyaları (fps_motoru.dart, modeller.dart) DEĞİŞTİRİLMEDEN geçici bir klasöre kopyalanır ve
saf `dart` ile çalıştırılır. Motor, Flutter'a bağlı ../dil.dart'tan sadece görünen metinler (l10n) alır; hesapta
hiç kullanılmadığı için testte yerine boş bir dil.dart konur. Oyunlar ve parçalar uygulamanın kendi fromJson'uyla
yayin/oyunlar.json ve yayin/parcalar.json'dan okunur.

Karşılaştırılanlar, her oyun ve her PC için:
  * 1080p ve 1440p'de Düşük / Orta / Yüksek / Ultra FPS (tam sayı, birebir) ve sınırlayan parça
  * 30, 60 ve 144 FPS hedefinde seviye (Ultra'da rahat ... Kaldırmaz)
  * tahmin kaynağı (FpsMotoru.kaynak = fps_motoru.kaynak) ve rozetin ölçüm sayısı (Oyun.dogrulama = fps_motoru.guven)
PC'ler: sitedeki bütün kartlar, sitenin kullandığı işlemci ve RAM'le (data/site.json) + kenar durumlar
(işlemci sınırı, RAM ve VRAM cezası, laptop watt'ı, dahili grafik).

Kullanım:  python site/test_fps_motoru.py
Uygulama reposu: KALDIRIRMI_UYGULAMA ortam değişkeni, yoksa bu reponun yanındaki ../kaldirirmi.
Uygulama reposu ya da `dart` (Flutter ile gelir) bulunamazsa Dart testi atlanır (başarısız sayılmaz);
kalibrasyon testi her yerde çalışır.
"""
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

BURASI = os.path.dirname(os.path.abspath(__file__))
KOK = os.path.dirname(BURASI)
sys.path.insert(0, BURASI)
sys.path.insert(0, os.path.join(KOK, "motor"))
import fps_motoru as F  # noqa: E402
import topluluk_kalibrasyon as TK  # noqa: E402

UYGULAMA = os.environ.get("KALDIRIRMI_UYGULAMA") or os.path.join(os.path.dirname(KOK), "kaldirirmi")
MOTOR = os.path.join(UYGULAMA, "lib", "motor")
HEDEFLER = (30, 60, 144)
SINIR_ADI = {"ekranKarti": "gpu", "islemci": "cpu", "ram": "ram"}

# Sitedeki kartlara ek olarak motorun her dalını çalıştıran PC'ler: (ekran kartı, işlemci, RAM, watt)
KENAR_DURUMLAR = [
    ("RTX 4070", "AMD FX-4300", 8, None),                  # işlemci sınırı + önerilenin altında RAM
    ("GTX 1050 2GB", "Intel Core i5-4460", 4, None),       # minimum RAM ve VRAM altı
    ("RX 6500 XT 4GB", "Intel Core i3-10100F", 12, None),  # 16 GB altı RAM cezası, 1440p VRAM eki
    ("RTX 4060 Laptop", "Intel Core i5-12450H", 16, 60),   # laptop kartı düşük watt'ta
    ("RTX 3050 Laptop 4GB", "AMD Ryzen 5 5600H", 16, 95),  # laptop kartı tipik watt'ın üstünde
    ("Iris Xe", "Intel Core i5-1235U", 8, None),           # dahili grafik (VRAM 0)
    ("RTX 5090", "AMD Ryzen 7 9800X3D", 64, None),         # çok güçlü: 999 sınırı ve işlemci tavanı
]

DART_ANA = r"""
import 'dart:convert';
import 'dart:io';

import 'motor/fps_motoru.dart';
import 'motor/modeller.dart';

void main(List<String> a) {
  final oyunlar = (jsonDecode(File(a[0]).readAsStringSync()) as List)
      .map((j) => Oyun.fromJson(j as Map<String, dynamic>))
      .toList();
  final p = jsonDecode(File(a[1]).readAsStringSync()) as Map<String, dynamic>;
  Map<String, Parca> tablo(String tur) =>
      {for (final j in p[tur] as List) j['ad'] as String: Parca.fromJson(j as Map<String, dynamic>)};
  final gpu = tablo('gpu'), cpu = tablo('cpu');
  final durumlar = jsonDecode(File(a[2]).readAsStringSync()) as List;
  final sonuc = <List<Object>>[];
  for (var i = 0; i < durumlar.length; i++) {
    final d = durumlar[i] as Map<String, dynamic>;
    final g = gpu[d['gpu']]!, c = cpu[d['cpu']]!;
    Pc pcYap(int hedef) =>
        Pc(gpu: g, cpu: c, ram: d['ram'] as int, watt: d['watt'] as int?, laptop: g.laptop, hedefFps: hedef);
    final pc = pcYap(60);
    final hedefPc = [for (final h in (d['hedefler'] as List)) pcYap(h as int)];
    for (final o in oyunlar) {
      final fps = <int>[], sinir = <String>[];
      for (final coz in Cozunurluk.values) {
        for (final ayar in Ayar.values) {
          final t = FpsMotoru.tahmin(o, pc, ayar: ayar, cozunurluk: coz);
          fps.add(t.fps);
          sinir.add(t.sinirlayan.name);
        }
      }
      final seviye = [for (final hp in hedefPc) FpsMotoru.seviye(o, hp).name];
      sonuc.add([i, o.id, [for (final c in Cozunurluk.values) c.deger], fps, sinir, seviye,
          FpsMotoru.kaynak(o).name, o.dogrulama?.olcum ?? -1]);
    }
  }
  File(a[3]).writeAsStringSync(jsonEncode(sonuc));
}
"""

# Eski sürümlerin motoru için (FpsMotoru.kaynak yok): o sürümlerde tahmin, o.k varsa ölçümden (taban yok) sayılır;
# rozet guven.olcum'dan (dogrulamaSeviyesi). -> [..., kaynak ("kalibre" = o.k var), guven.olcum, rozet seviyesi]
DART_ESKI = DART_ANA.replace(
    "FpsMotoru.kaynak(o).name, o.dogrulama?.olcum ?? -1]);",
    "o.k != null ? 'kalibre' : 'gereksinim', o.dogrulama?.olcum ?? -1, dogrulamaSeviyesi(o.dogrulama).name]);")
assert DART_ESKI != DART_ANA

# Mağazadaki (0.10.2) ve incelemedeki (0.10.3) sürümlerin uygulama deposundaki commit'leri
ESKI_SURUMLER = {"0.10.2": "cca49e7", "0.10.3": "cb9e4f1"}

# Motor, ../dil.dart'tan sadece l10n'u kullanır (enum etiketleri, Seviye adları gibi görünen metinler).
DART_DIL = """// Test için boş dil dosyası: hesaplarda l10n hiç çağrılmaz; çağrılırsa test hata verir.
dynamic get l10n => throw UnsupportedError('l10n testte yok');
"""


def _oku(yol):
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


def durumlar():
    """[{gpu, cpu, ram, watt, hedefler}] — önce sitedeki kartlar (uret.py'deki işlemci seçimiyle), sonra kenar durumlar."""
    import uret  # site/uret.py; sitenin hangi kartı hangi işlemciyle hesapladığı orada
    site = uret.Site(os.path.join(tempfile.gettempdir(), "kaldirirmi_site_test_kullanilmaz"))
    liste = [{"gpu": k["ad"], "cpu": k["cpu"], "ram": int(site.ayar["ram"]), "watt": site.gpu[k["ad"]].get("watt")}
             for k in site.kartlar]
    liste += [{"gpu": g, "cpu": c, "ram": r, "watt": w} for g, c, r, w in KENAR_DURUMLAR]
    for d in liste:
        d["hedefler"] = list(HEDEFLER)
    return liste


def dart_hazir():
    """Dart testi çalışabilir mi: (dart yolu) ya da SkipTest."""
    dart = shutil.which("dart")
    if not os.path.isfile(os.path.join(MOTOR, "fps_motoru.dart")):
        raise unittest.SkipTest(f"uygulama reposu bulunamadı: {UYGULAMA} (KALDIRIRMI_UYGULAMA ile verilebilir)")
    if not dart:
        raise unittest.SkipTest("dart bulunamadı (Flutter'ın bin klasörü PATH'te olmalı)")
    return dart


def dart_calistir(dart, oyunlar_yol, durum_listesi, motor=None, ana=DART_ANA):
    """Uygulamanın Dart motorunu oyunlar_yol'daki kayıtlarla, her durum (PC) için çalıştırır. motor: {dosya adı:
    içerik} (eski sürümün motoru; yoksa uygulama deposundaki güncel dosyalar).
    -> [[durum no, oyun id, çözünürlükler, fps'ler, sınırlayanlar, seviyeler, kaynak, guven.olcum, ...], ...]"""
    with tempfile.TemporaryDirectory(prefix="fps_esitlik_") as gecici:
        lib = os.path.join(gecici, "lib")
        os.makedirs(os.path.join(lib, "motor"))
        for ad in ("fps_motoru.dart", "modeller.dart"):
            if motor is None:
                shutil.copyfile(os.path.join(MOTOR, ad), os.path.join(lib, "motor", ad))
            else:
                with open(os.path.join(lib, "motor", ad), "w", encoding="utf-8") as f:
                    f.write(motor[ad])
        with open(os.path.join(lib, "dil.dart"), "w", encoding="utf-8") as f:
            f.write(DART_DIL)
        with open(os.path.join(lib, "ana.dart"), "w", encoding="utf-8") as f:
            f.write(ana)
        with open(os.path.join(gecici, "durumlar.json"), "w", encoding="utf-8") as f:
            json.dump(durum_listesi, f)
        cikti = os.path.join(gecici, "dart_sonuc.json")
        r = subprocess.run([dart, "run", os.path.join(lib, "ana.dart"),
                            oyunlar_yol, os.path.join(KOK, "yayin", "parcalar.json"),
                            os.path.join(gecici, "durumlar.json"), cikti],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
        if r.returncode != 0:
            raise AssertionError(f"Dart motoru çalışmadı (kod {r.returncode}). Motor yeni bir dosyaya bağlanmış "
                                 f"olabilir; testteki kopyalanan dosya listesine ekle.\n{r.stdout}\n{r.stderr}")
        return _oku(cikti)


def _olcum(g):
    """Rozetin ölçüm sayısı (Dart Dogrulama.coz): sözlük değilse -1, pozitif sayı değilse 0."""
    if not isinstance(g, dict):
        return -1
    n = g.get("olcum")
    return round(n) if F._sayi(n) and n > 0 else 0


def karsilastir(dart_sonuc, oyunlar, durum_listesi, gpu, cpu):
    """Dart sonuçlarını Python motoruyla karşılaştırır. -> (karşılaştırma sayısı, farklar)"""
    oyun = {o["id"]: o for o in oyunlar}
    pcler = [F.pc_olustur(gpu[d["gpu"]], cpu[d["cpu"]], d["ram"], d["watt"]) for d in durum_listesi]
    farklar, sayi = [], 0
    for i, oyun_id, cozler, d_fps, d_sinir, d_seviye, d_kaynak, d_olcum, *_ in dart_sonuc:
        o, pc, d = oyun[oyun_id], pcler[i], durum_listesi[i]
        if F.kaynak(o) != d_kaynak:
            farklar.append(f"{o['ad']} ({oyun_id}) kaynak: Dart {d_kaynak}, Python {F.kaynak(o)}")
        if _olcum(F.guven(o)) != d_olcum:
            farklar.append(f"{o['ad']} ({oyun_id}) guven.olcum: Dart {d_olcum}, Python {_olcum(F.guven(o))}")
        sayi += 2
        n = 0
        for coz in cozler:
            for ayar in F.AYAR_SIRA:
                p_fps, p_sinir = F.tahmin(o, pc, ayar, coz)
                if (p_fps, p_sinir) != (d_fps[n], SINIR_ADI[d_sinir[n]]):
                    farklar.append(f"{o['ad']} ({oyun_id}) | {d['gpu']} + {d['cpu']}, {d['ram']} GB | {coz}p {ayar}:"
                                   f" Dart {d_fps[n]} {SINIR_ADI[d_sinir[n]]}, Python {p_fps} {p_sinir}")
                n += 1
                sayi += 1
        for hedef, d_sev in zip(d["hedefler"], d_seviye):
            p_sev = F.seviye(o, pc, hedef)
            if p_sev != d_sev:
                farklar.append(f"{o['ad']} ({oyun_id}) | {d['gpu']} + {d['cpu']}, {d['ram']} GB | "
                               f"hedef {hedef} seviye: Dart {d_sev}, Python {p_sev}")
            sayi += 1
    return sayi, farklar


class DartIleAyni(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        dart = dart_hazir()
        cls.oyunlar = _oku(os.path.join(KOK, "yayin", "oyunlar.json"))
        p = _oku(os.path.join(KOK, "yayin", "parcalar.json"))
        cls.gpu = {g["ad"]: g for g in p["gpu"]}
        cls.cpu = {c["ad"]: c for c in p["cpu"]}
        cls.durumlar = durumlar()
        cls.dart_sonuc = dart_calistir(dart, os.path.join(KOK, "yayin", "oyunlar.json"), cls.durumlar)

    def test_her_oyun_her_pc(self):
        self.assertEqual(len(self.dart_sonuc), len(self.durumlar) * len(self.oyunlar))
        sayi, farklar = karsilastir(self.dart_sonuc, self.oyunlar, self.durumlar, self.gpu, self.cpu)
        print(f"\n{len(self.oyunlar)} oyun x {len(self.durumlar)} PC: {sayi} karşılaştırma, {len(farklar)} fark",
              file=sys.stderr)
        if farklar:   # assertFalse değil: o, listenin tamamını mesaja basar
            self.fail(f"{len(farklar)} fark (ilk 25):\n" + "\n".join(farklar[:25]))


class KalibreKayit(unittest.TestCase):
    """Kalibrasyon alanları elle doldurulmuş kayıtlar: Dart ile Python aynı FPS'i, aynı kaynağı ve aynı güveni verir.
    Geçerli "kalibrasyon" nesnesi (sözlük, k > 0, 1 <= kc <= 10) üst düzey k / guven'in yerine geçer; bozuksa
    tamamı yok sayılır. k ya da geçerli nesne varsa "kalibre", yoksa "gereksinim". Üst düzey "kc" okunmaz."""
    OW2 = 2357570
    OW2_PC = {"gpu": "RTX 3050 8GB", "cpu": "AMD Ryzen 7 5700G", "ram": 16, "watt": None}
    KAL = {"k": 1.276, "kc": 2.607, "guven": {"olcum": 2, "kullanici": 0, "youtube": 2, "elle": False},
           "aralik": 0.12}
    # (eklenen alanlar, beklenen kaynak)
    TURLER = [
        ({}, "gereksinim"),                                                         # 0
        ({"k": 1.276}, "kalibre"),                                                  # 1 yalnız k
        ({"kalibrasyon": KAL}, "kalibre"),                                          # 2 Overwatch 2'nin yayını
        ({"k": 0.9, "guven": {"olcum": 1, "youtube": 1}, "kalibrasyon": KAL}, "kalibre"),  # 3 nesne üst düzeyi ezer
        ({"k": 0.8, "kalibrasyon": {"k": 1.0, "kc": 1.0}}, "kalibre"),              # 4
        ({"kalibrasyon": {"k": 1.276, "kc": 0.5}}, "gereksinim"),                   # 5 geçersiz kc
        ({"kalibrasyon": {"k": 1.276, "kc": 11}}, "gereksinim"),                    # 6
        ({"kalibrasyon": {"k": 1.276, "kc": "2"}}, "gereksinim"),                   # 7
        ({"kalibrasyon": {"k": 1.276, "kc": True}}, "gereksinim"),                  # 8
        ({"kalibrasyon": {"kc": 2.607}}, "gereksinim"),                             # 9 k yok
        ({"k": 0.9, "guven": {"olcum": 1, "youtube": 1}, "kalibrasyon": {"k": 0, "kc": 2.607}}, "kalibre"),  # 10
        ({"kalibrasyon": "x"}, "gereksinim"),                                       # 11 sözlük değil
        ({"k": 1.1, "kalibrasyon": {"k": 1.1, "kc": 10}}, "kalibre"),               # 12
        ({"kalibrasyon": {"k": True, "kc": 2}}, "gereksinim"),                      # 13
        ({"kc": 2.607}, "gereksinim"),                                              # 14 üst düzey kc okunmaz
        ({"guven": {"olcum": 1}, "kalibrasyon": {"k": 1.276, "kc": 2.607, "guven": "bozuk"}}, "kalibre"),  # 15
    ]

    @classmethod
    def setUpClass(cls):
        yayin = _oku(os.path.join(KOK, "yayin", "oyunlar.json"))
        p = _oku(os.path.join(KOK, "yayin", "parcalar.json"))
        cls.gpu = {g["ad"]: g for g in p["gpu"]}
        cls.cpu = {c["ad"]: c for c in p["cpu"]}
        temel = [o for o in yayin if o["id"] == cls.OW2]
        temel += [o for o in yayin if (o.get("oner") or {}).get("cpu") and o["id"] != cls.OW2][:15]
        cls.oyunlar = []
        for o in temel:
            for i, (ek, _) in enumerate(cls.TURLER):
                kayit = {a: v for a, v in o.items() if a not in ("k", "kc", "guven", "kalibrasyon", "fpsKilidi")}
                kayit.update(ek)
                kayit["id"] = o["id"] * 100 + i
                cls.oyunlar.append(kayit)
        cls.durumlar = [{**cls.OW2_PC, "hedefler": list(HEDEFLER)}] + \
            [{"gpu": g, "cpu": c, "ram": r, "watt": w, "hedefler": list(HEDEFLER)} for g, c, r, w in KENAR_DURUMLAR]

    def ow2(self, i):
        return next(o for o in self.oyunlar if o["id"] == self.OW2 * 100 + i)

    def test_python_kaynak_ve_olcume_yakinlik(self):
        if not any(o["id"] // 100 == self.OW2 for o in self.oyunlar):
            self.skipTest("Overwatch 2 listede yok")
        self.assertEqual([F.kaynak(self.ow2(i)) for i in range(len(self.TURLER))], [b for _, b in self.TURLER])
        pc = F.pc_olustur(self.gpu["RTX 3050 8GB"], self.cpu["AMD Ryzen 7 5700G"], 16)
        # Ölçüm (zWORMz, HHvKIoDgYwA): Ultra 151 FPS. k ve kc birlikte ölçüme %10 içinde yaklaşır;
        # tek başına k işlemci tavanını (~145) aşamaz.
        ultra, sinir = F.tahmin(self.ow2(2), pc, "ultra")
        self.assertLess(abs(ultra - 151) / 151, 0.10, ultra)
        self.assertEqual(sinir, "gpu")
        self.assertLess(F.tahmin(self.ow2(1), pc, "ultra")[0], 151)
        self.assertEqual(F.tahmin(self.ow2(1), pc, "ultra")[1], "cpu")
        self.assertLess(F.tahmin(self.ow2(0), pc, "ultra")[0], ultra)
        for ayar in F.AYAR_SIRA:   # nesne üst düzey k'yi ezer
            self.assertEqual(F.tahmin(self.ow2(3), pc, ayar), F.tahmin(self.ow2(2), pc, ayar))
        self.assertEqual(F.guven(self.ow2(3)), self.KAL["guven"])
        self.assertEqual(F.guven(self.ow2(10)), {"olcum": 1, "youtube": 1})   # bozuk nesne: üst düzey
        self.assertEqual(F.guven(self.ow2(15)), {"olcum": 1})                 # nesnede bozuk guven: üst düzey
        self.assertEqual(F.tahmin(self.ow2(10), pc, "ultra"), F.tahmin({**self.ow2(10), "kalibrasyon": None},
                                                                        pc, "ultra"))

    def test_dart_ile_ayni(self):
        dart = dart_hazir()
        with tempfile.TemporaryDirectory(prefix="fps_kalibre_") as d:
            yol = os.path.join(d, "oyunlar.json")
            with open(yol, "w", encoding="utf-8") as f:
                json.dump(self.oyunlar, f)
            sonuc = dart_calistir(dart, yol, self.durumlar)
        self.assertEqual(len(sonuc), len(self.oyunlar) * len(self.durumlar))
        sayi, farklar = karsilastir(sonuc, self.oyunlar, self.durumlar, self.gpu, self.cpu)
        print(f"\nkalibre kayıtlar: {sayi} karşılaştırma, {len(farklar)} fark", file=sys.stderr)
        if farklar:
            self.fail(f"{len(farklar)} fark (ilk 25):\n" + "\n".join(farklar[:25]))
        kaynak = {(s[0], s[1]): s[6] for s in sonuc}
        if any(o["id"] // 100 == self.OW2 for o in self.oyunlar):
            self.assertEqual([kaynak[(0, self.OW2 * 100 + i)] for i in range(len(self.TURLER))],
                             [b for _, b in self.TURLER])


class EskiSurumUyumu(unittest.TestCase):
    """kc'yi ve "kalibrasyon" nesnesini bilmeyen sürümler (mağazadaki 0.10.2, incelemedeki 0.10.3) yeni yayını
    okuyunca: motorları (uygulama deposundaki o commit'lerin fps_motoru.dart / modeller.dart'ı) "kalibrasyon"suz
    kayıtla Python motoruyla aynı tahmini verir (yeni alan eski sürümün sonucunu değiştirmez) ve rozet tahminle
    çelişmez: rozet ölçüm sayıyorsa (Doğrulanmış / Kısmen / YouTube kalibre) o sürümde tahmin de ölçümden (o.k)
    gelir. Overwatch 2: eski sürümde eskisi gibi "Tahmini" ve düzeltilmemiş tahmin (Ultra ~123); yeni sürümde
    kalibre (Ultra ~157, ölçüm 151)."""
    OW2 = 2357570

    @classmethod
    def setUpClass(cls):
        cls.dart = dart_hazir()
        cls.yayin = _oku(os.path.join(KOK, "yayin", "oyunlar.json"))
        p = _oku(os.path.join(KOK, "yayin", "parcalar.json"))
        cls.gpu = {g["ad"]: g for g in p["gpu"]}
        cls.cpu = {c["ad"]: c for c in p["cpu"]}
        cls.durumlar = [{**KalibreKayit.OW2_PC, "hedefler": list(HEDEFLER)}] + durumlar()

    def motor(self, ref):
        dosyalar = {}
        for ad in ("fps_motoru.dart", "modeller.dart"):
            r = subprocess.run(["git", "-C", UYGULAMA, "show", f"{ref}:lib/motor/{ad}"], capture_output=True,
                               text=True, encoding="utf-8", errors="replace")
            if r.returncode != 0:
                self.skipTest(f"uygulama deposunda {ref} yok: {r.stderr.strip()}")
            dosyalar[ad] = r.stdout
        return dosyalar

    def test_eski_surumler(self):
        eski_gorunum = [{a: v for a, v in o.items() if a != "kalibrasyon"} for o in self.yayin]
        kalibrasyonlu = {o["id"] for o in self.yayin if "kalibrasyon" in o}
        for surum, ref in ESKI_SURUMLER.items():
            with self.subTest(surum=surum):
                sonuc = dart_calistir(self.dart, os.path.join(KOK, "yayin", "oyunlar.json"), self.durumlar,
                                      motor=self.motor(ref), ana=DART_ESKI)
                self.assertEqual(len(sonuc), len(self.durumlar) * len(self.yayin))
                sayi, farklar = karsilastir(sonuc, eski_gorunum, self.durumlar, self.gpu, self.cpu)
                print(f"\n{surum} ({ref}) yeni yayında: {sayi} karşılaştırma, {len(farklar)} fark", file=sys.stderr)
                if farklar:
                    self.fail(f"{surum}: {len(farklar)} fark (ilk 25):\n" + "\n".join(farklar[:25]))
                celiski = sorted({(s[1], s[8]) for s in sonuc if s[8] != "tahmini" and s[6] != "kalibre"})
                self.assertEqual(celiski, [], f"{surum}: rozet ölçüm sayıyor ama tahmin ölçümsüz")
                ow2 = [s for s in sonuc if s[0] == 0 and s[1] == self.OW2]
                if ow2:
                    _, _, cozler, fps, sinir, _, kaynak, olcum, rozet = ow2[0]
                    self.assertEqual((kaynak, olcum, rozet), ("gereksinim", -1, "tahmini"))
                    i1080 = cozler.index(1080) * len(F.AYAR_SIRA)
                    self.assertEqual(fps[i1080:i1080 + 4], [145, 145, 145, 123])    # Düşük .. Ultra
                print(f"{surum}: kalibrasyon nesneli {len(kalibrasyonlu)} oyun eski anlamla okundu", file=sys.stderr)

    def test_yeni_surum_ow2_kalibre(self):
        o = next((o for o in self.yayin if o["id"] == self.OW2), None)
        if o is None or "kalibrasyon" not in o:
            self.skipTest("Overwatch 2 yayında kalibrasyonlu değil")
        pc = F.pc_olustur(self.gpu["RTX 3050 8GB"], self.cpu["AMD Ryzen 7 5700G"], 16)
        self.assertEqual(F.kaynak(o), "kalibre")
        self.assertLess(abs(F.tahmin(o, pc, "ultra")[0] - 151) / 151, 0.10)
        self.assertGreaterEqual(F.guven(o)["youtube"], 2)


class KalibrasyonIleAyni(unittest.TestCase):
    """topluluk_kalibrasyon.ham_tahmin == site/fps_motoru._ham (oyun katsayısı k olmadan, 1080p, taban yok)."""

    def test_ham_tahmin(self):
        oyunlar = _oku(os.path.join(KOK, "yayin", "oyunlar.json"))
        p = _oku(os.path.join(KOK, "yayin", "parcalar.json"))
        gpu = {g["ad"]: g for g in p["gpu"]}
        cpu = {c["ad"]: c for c in p["cpu"]}
        farklar, sayi = [], 0
        for d in durumlar():
            g, c = gpu[d["gpu"]], cpu[d["cpu"]]
            pc_site = F.pc_olustur(g, c, d["ram"], d["watt"])
            pc_kal = TK.pc_olustur(g, c, d["ram"], d["watt"])
            for o in oyunlar:
                o_ksiz = {**o, "k": None, "kalibrasyon": None}   # katsayıları kalibrasyon kendisi bulur
                for ayar in F.AYAR_SIRA:
                    s_fps, s_sinir, _ = F._ham(o_ksiz, pc_site, ayar, 1080)
                    k_fps, k_sinir = TK.ham_tahmin(o, pc_kal, ayar)
                    sayi += 1
                    if not math.isclose(s_fps, k_fps, rel_tol=1e-9) or s_sinir != k_sinir.lower():
                        farklar.append(f"{o['ad']} ({o['id']}) | {d['gpu']} + {d['cpu']}, {d['ram']} GB | {ayar}: "
                                       f"site {s_fps:.4f} {s_sinir}, kalibrasyon {k_fps:.4f} {k_sinir.lower()}")
        print(f"\nham_tahmin: {sayi} karşılaştırma, {len(farklar)} fark", file=sys.stderr)
        if farklar:
            self.fail(f"{len(farklar)} fark (ilk 25):\n" + "\n".join(farklar[:25]))


if __name__ == "__main__":
    unittest.main(verbosity=2)
