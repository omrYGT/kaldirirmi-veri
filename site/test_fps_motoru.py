"""
FPS motorunun üç kopyası aynı sonucu veriyor mu?
  1. site/fps_motoru.py  ile uygulamadaki Dart motoru (lib/motor/fps_motoru.dart)   -> DartIleAyni
  2. motor/topluluk_kalibrasyon.ham_tahmin  ile site/fps_motoru._ham                 -> KalibrasyonIleAyni
     (kalibrasyon oyun katsayısını hesaplarken katsayısız ve tabansız 1080p ham değeri kullanır; Dart gerekmez)

Uygulamanın motor dosyaları (fps_motoru.dart, modeller.dart) DEĞİŞTİRİLMEDEN geçici bir klasöre kopyalanır ve
saf `dart` ile çalıştırılır. Motor, Flutter'a bağlı ../dil.dart'tan sadece görünen metinler (l10n) alır; hesapta
hiç kullanılmadığı için testte yerine boş bir dil.dart konur. Oyunlar ve parçalar uygulamanın kendi fromJson'uyla
yayin/oyunlar.json ve yayin/parcalar.json'dan okunur.

Karşılaştırılanlar, her oyun ve her PC için:
  * 1080p ve 1440p'de Düşük / Orta / Yüksek / Ultra FPS (tam sayı, birebir) ve sınırlayan parça
  * 30, 60 ve 144 FPS hedefinde seviye (Ultra'da rahat ... Kaldırmaz)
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
      sonuc.add([i, o.id, [for (final c in Cozunurluk.values) c.deger], fps, sinir, seviye]);
    }
  }
  File(a[3]).writeAsStringSync(jsonEncode(sonuc));
}
"""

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


class DartIleAyni(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        cls.dart = shutil.which("dart")
        if not os.path.isfile(os.path.join(MOTOR, "fps_motoru.dart")):
            raise unittest.SkipTest(f"uygulama reposu bulunamadı: {UYGULAMA} (KALDIRIRMI_UYGULAMA ile verilebilir)")
        if not cls.dart:
            raise unittest.SkipTest("dart bulunamadı (Flutter'ın bin klasörü PATH'te olmalı)")
        cls.oyunlar = _oku(os.path.join(KOK, "yayin", "oyunlar.json"))
        p = _oku(os.path.join(KOK, "yayin", "parcalar.json"))
        cls.gpu = {g["ad"]: g for g in p["gpu"]}
        cls.cpu = {c["ad"]: c for c in p["cpu"]}
        cls.durumlar = durumlar()
        with tempfile.TemporaryDirectory(prefix="fps_esitlik_") as gecici:
            lib = os.path.join(gecici, "lib")
            os.makedirs(os.path.join(lib, "motor"))
            for ad in ("fps_motoru.dart", "modeller.dart"):
                shutil.copyfile(os.path.join(MOTOR, ad), os.path.join(lib, "motor", ad))
            with open(os.path.join(lib, "dil.dart"), "w", encoding="utf-8") as f:
                f.write(DART_DIL)
            with open(os.path.join(lib, "ana.dart"), "w", encoding="utf-8") as f:
                f.write(DART_ANA)
            with open(os.path.join(gecici, "durumlar.json"), "w", encoding="utf-8") as f:
                json.dump(cls.durumlar, f)
            cikti = os.path.join(gecici, "dart_sonuc.json")
            r = subprocess.run([cls.dart, "run", os.path.join(lib, "ana.dart"),
                                os.path.join(KOK, "yayin", "oyunlar.json"), os.path.join(KOK, "yayin", "parcalar.json"),
                                os.path.join(gecici, "durumlar.json"), cikti],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
            if r.returncode != 0:
                raise AssertionError(f"Dart motoru çalışmadı (kod {r.returncode}). Motor yeni bir dosyaya bağlanmış "
                                     f"olabilir; testteki kopyalanan dosya listesine ekle.\n{r.stdout}\n{r.stderr}")
            cls.dart_sonuc = _oku(cikti)

    def test_her_oyun_her_pc(self):
        self.assertEqual(len(self.dart_sonuc), len(self.durumlar) * len(self.oyunlar))
        oyun = {o["id"]: o for o in self.oyunlar}
        pcler = [F.pc_olustur(self.gpu[d["gpu"]], self.cpu[d["cpu"]], d["ram"], d["watt"]) for d in self.durumlar]
        farklar, sayi = [], 0
        for i, oyun_id, cozler, d_fps, d_sinir, d_seviye in self.dart_sonuc:
            o, pc, d = oyun[oyun_id], pcler[i], self.durumlar[i]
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
        print(f"\n{len(self.oyunlar)} oyun x {len(self.durumlar)} PC: {sayi} karşılaştırma, {len(farklar)} fark",
              file=sys.stderr)
        if farklar:   # assertFalse değil: o, listenin tamamını mesaja basar
            self.fail(f"{len(farklar)} fark (ilk 25):\n" + "\n".join(farklar[:25]))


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
                o_ksiz = {**o, "k": None}   # kalibrasyon katsayıyı kendisi bulur; ham değerde k yok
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
