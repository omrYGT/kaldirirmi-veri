"""
FPS motorunun üç kopyası aynı sonucu veriyor mu?
  1. site/fps_motoru.py  ile uygulamadaki Dart motoru (lib/motor/fps_motoru.dart)   -> DartIleAyni
  2. motor/topluluk_kalibrasyon.ham_tahmin  ile site/fps_motoru._ham                 -> KalibrasyonIleAyni
     (kalibrasyon oyun katsayısını hesaplarken katsayısız ve tabansız 1080p ham değeri kullanır; Dart gerekmez)
  3. Kalibrasyon alanları (k ve "kalibrasyon" nesnesi {k, kc, guven}; geçersiz değerler dahil) elle doldurulmuş
     kayıtlarla ikisi aynı FPS'i, aynı tahmin kaynağını ("kalibre" / "gereksinim") ve aynı güven bilgisini veriyor mu;
     Overwatch 2 ölçüme yakın mı -> KalibreKayit
  4. Mağazadaki / incelemedeki eski sürümlerin (0.10.2, 0.10.3; kc'yi ve "kalibrasyon" nesnesini bilmez) motoru
     yeni yayında: tahmini "kalibrasyon"suz kayıtla Python motoruyla aynı, rozeti tahminle çelişmiyor, gösterdiği
     YouTube testleri rozetle ve tahminle çelişmiyor; 0.12.1 "kcAyar"lı yayını eskisi gibi okuyor (Python'un eski tavan
     kuralı, F.tavan_kurali); 0.12.2 bugünkü tavan kuralıyla -> EskiSurumUyumu
  5. Tahmin kaynağı (rozet, güven seviyesi, ölçüm sayıları, aralık): uygulamanın kaynakDurumu (lib/motor/
     kaynak_durumu.dart) ile site/fps_motoru.kaynak_durumu her oyunda ve bozuk veri örneklerinde aynı; sitenin rozet
     metni uygulamanın rozet metniyle (app_tr.arb / app_en.arb) aynı -> KaynakDurumuAyni

Uygulamanın motor dosyaları (fps_motoru.dart, modeller.dart) DEĞİŞTİRİLMEDEN geçici bir klasöre kopyalanır ve
saf `dart` ile çalıştırılır. Motor, Flutter'a bağlı ../dil.dart'tan sadece görünen metinler (l10n) alır; hesapta
hiç kullanılmadığı için testte yerine boş bir dil.dart konur. Oyunlar ve parçalar uygulamanın kendi fromJson'uyla
yayin/oyunlar.json ve yayin/parcalar.json'dan okunur.

Karşılaştırılanlar, her oyun ve her PC için:
  * uygulamadaki bütün çözünürlüklerde (Cozunurluk: 720p, 900p, 1080p, 1440p, 4K; eski sürümlerde 1080p, 1440p)
    Düşük / Orta / Yüksek / Ultra FPS (tam sayı, birebir) ve sınırlayan parça
  * akıllı (0), 30, 60 ve 144 FPS hedefinde seviye (Ultra'da rahat ... Kaldırmaz) ve "hedefte" (hedefe en geç
    Düşük'te ulaşılıyor mu)
  * minimum altı (ekran kartı / VRAM minimumun %3'ten fazla altında)
  * açılmaz (FpsMotoru.acilmaz: kart ve işlemci nedeni; ayrıntılı tablolar site/test_acilmaz.py)
  * tahmin kaynağı (FpsMotoru.kaynak = fps_motoru.kaynak) ve rozetin ölçüm sayısı (Oyun.dogrulama = fps_motoru.guven)
PC'ler: sitedeki bütün kartlar, sitenin kullandığı işlemci ve RAM'le (data/site.json) + kenar durumlar
(işlemci sınırı, RAM ve VRAM cezası, laptop watt'ı, dahili grafik).

Karma model (oyunlar.json "karma", parcalar.json "fk"): 1 ve 5, günlük işin yazacağı alanlarla (karmali_yayin); elle
doldurulmuş karma / fk (bozukları dahil) kayıtları 3 ve 5'te; 4'te eski sürümlerin bu alanları yok saydığı görülür.

Kullanım:  python site/test_fps_motoru.py
Uygulama reposu: KALDIRIRMI_UYGULAMA ortam değişkeni, yoksa bu reponun yanındaki ../kaldirirmi.
Uygulama reposu ya da `dart` (Flutter ile gelir) bulunamazsa Dart testi atlanır (başarısız sayılmaz);
kalibrasyon testi her yerde çalışır.
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

BURASI = os.path.dirname(os.path.abspath(__file__))
KOK = os.path.dirname(BURASI)
sys.path.insert(0, BURASI)
sys.path.insert(0, os.path.join(KOK, "motor"))
import acilmama  # noqa: E402
import fps_motoru as F  # noqa: E402
import kanit  # noqa: E402
import parca_uret  # noqa: E402
import topluluk_kalibrasyon as TK  # noqa: E402
import uygulama_verisi  # noqa: E402
import yazili_inceleme  # noqa: E402

UYGULAMA = os.environ.get("KALDIRIRMI_UYGULAMA") or os.path.join(os.path.dirname(KOK), "kaldirirmi")
MOTOR = os.path.join(UYGULAMA, "lib", "motor")
HEDEFLER = (0, 30, 60, 144)          # 0 = akıllı hedef (rekabetçi oyunda 144, diğerlerinde 60)
ESKI_HEDEFLER = (30, 60, 144)        # 0.10.4 ve öncesi akıllı hedefi bilmez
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
    ("GT 210", "Intel Core 2 Duo E8400", 4, None),         # puanı 1'in altında (0,5)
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
      final hedefte = [for (final hp in hedefPc) FpsMotoru.hedefte(o, hp)];
      final ma = FpsMotoru.minimumAlti(o, pc);
      final az = FpsMotoru.acilmaz(o, pc);
      sonuc.add([i, o.id, [for (final c in Cozunurluk.values) c.deger], fps, sinir, seviye,
          FpsMotoru.kaynak(o).name, o.dogrulama?.olcum ?? -1, hedefte, ma == null ? [] : [ma.gpu, ma.vram],
          az == null ? [] : [az.kart?.name ?? '', az.islemci?.name ?? '']]);
    }
  }
  File(a[3]).writeAsStringSync(jsonEncode(sonuc));
}
"""

# 0.12.2 ve öncesi "Açılmaz" kararını ("kartSarti", "islemciSarti", "nesil", "komut") bilmez
DART_SARTSIZ = DART_ANA.replace("      final az = FpsMotoru.acilmaz(o, pc);\n", "").replace(
    ",\n          az == null ? [] : [az.kart?.name ?? '', az.islemci?.name ?? '']]);", "]);")
assert "acilmaz" not in DART_SARTSIZ and "az." not in DART_SARTSIZ

# Eski sürümlerin motoru için (FpsMotoru.kaynak yok): o sürümlerde tahmin, o.k varsa ölçümden (taban yok) sayılır;
# rozet guven.olcum'dan (dogrulamaSeviyesi). -> [..., kaynak ("kalibre" = o.k var), guven.olcum, rozet seviyesi,
# gösterilen YouTube testi sayısı, guven.youtube ("YouTube testleri: n")]
DART_ESKI = DART_SARTSIZ.replace(
    "      final hedefte = [for (final hp in hedefPc) FpsMotoru.hedefte(o, hp)];\n"
    "      final ma = FpsMotoru.minimumAlti(o, pc);\n", "").replace(
    "FpsMotoru.kaynak(o).name, o.dogrulama?.olcum ?? -1, hedefte, ma == null ? [] : [ma.gpu, ma.vram]]);",
    "o.k != null ? 'kalibre' : 'gereksinim', o.dogrulama?.olcum ?? -1, dogrulamaSeviyesi(o.dogrulama).name,\n"
    "          o.kanitlar.length, o.dogrulama?.youtube ?? 0]);")

# Tahmin kaynağı: her oyun için uygulamanın kaynakDurumu (kullanıcı katmanı yok; site de bilmez)
DART_KAYNAK = r"""
import 'dart:convert';
import 'dart:io';

import 'motor/kaynak_durumu.dart';
import 'motor/modeller.dart';

void main(List<String> a) {
  final oyunlar = (jsonDecode(File(a[0]).readAsStringSync()) as List)
      .map((j) => Oyun.fromJson(j as Map<String, dynamic>))
      .toList();
  final sonuc = <List<Object>>[];
  for (final o in oyunlar) {
    final d = kaynakDurumu(o);
    sonuc.add([o.id, d.tur.name, d.ytBulunan, d.ytKatilan, d.kullanici, d.gelistirici,
        d.katilmayanKodlar.toList()..sort(), d.islemciAyarli, d.toplam, d.seviye.name, d.aralikPayi]);
  }
  File(a[1]).writeAsStringSync(jsonEncode(sonuc));
}
"""
KAYNAK_ALANLARI = ("tur", "ytBulunan", "ytKatilan", "kullanici", "gelistirici", "katilmayanKodlar", "islemciAyarli",
                   "toplam", "seviye", "aralik")
assert DART_ESKI != DART_SARTSIZ and "hedefte" not in DART_ESKI and "minimumAlti" not in DART_ESKI

# 0.10.4: FpsMotoru.kaynak var (dogrulamaSeviyesi modeller.dart'tan çıktı), "hedefte" ve minimum altı yok
DART_0104 = DART_SARTSIZ.replace(
    "      final hedefte = [for (final hp in hedefPc) FpsMotoru.hedefte(o, hp)];\n"
    "      final ma = FpsMotoru.minimumAlti(o, pc);\n", "").replace(
    ", hedefte, ma == null ? [] : [ma.gpu, ma.vram]]);", "]);")
assert DART_0104 != DART_SARTSIZ and "hedefte" not in DART_0104 and "minimumAlti" not in DART_0104
# 0.10.4 kalibrasyon nesnesini (kc) okur: yayının tamamıyla karşılaştırılır; rozet alanlarını üretmez
ESKI_SURUCU = {"0.10.4": DART_0104, "0.12.1": DART_SARTSIZ, "0.12.2": DART_SARTSIZ}  # verilmeyen sürümler DART_ESKI ile ve kalibrasyonsuz görünümle

# Yayındaki eski sürümlerin (0.10.2, 0.10.3, 0.10.4, 0.12.1, 0.12.2) uygulama deposundaki commit'leri
ESKI_SURUMLER = {"0.10.2": "cca49e7", "0.10.3": "cb9e4f1", "0.10.4": "237001f", "0.12.1": "c4ef9f9", "0.12.2": "4a18998"}
KARMA_BILEN = {"0.12.1", "0.12.2"}   # "karma" / "fk"yi okur; seviye, "hedefte" ve minimum altı bugünkü kuralla
YENI_TAVAN = {"0.12.2"}              # işlemci tavanının ayar çarpanını ve "kcAyar"ı bilir (F.TAVAN_AYAR)

# Motor, ../dil.dart'tan sadece l10n'u kullanır (enum etiketleri, Seviye adları gibi görünen metinler).
DART_DIL = """// Test için boş dil dosyası: hesaplarda l10n hiç çağrılmaz; çağrılırsa test hata verir.
dynamic get l10n => throw UnsupportedError('l10n testte yok');
"""


def _oku(yol):
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


def karmasiz(oyunlar, parcalar):
    """Karma / fk alanlarını bilmeyen sürümün gördüğü (oyunlar, parcalar)"""
    return ([{a: v for a, v in o.items() if a != "karma"} for o in oyunlar],
            {**parcalar, "gpu": [{a: v for a, v in g.items() if a != "fk"} for g in parcalar["gpu"]]})


def sartsiz(oyunlar):
    """"Açılmaz" şartlarını bilmeyen sürümün gördüğü oyunlar"""
    return [{a: v for a, v in o.items() if a not in ("kartSarti", "islemciSarti")} for o in oyunlar]


def karmali_yayin():
    """yayin/ (oyunlar, parcalar), günlük işin data/karma_katsayilari.json'dan yazacağı "karma" ve "fk", data/acilmama.json
    ve data/parca_nesli.json'dan yazacağı "Açılmaz" alanlarıyla (aynı işlevler). Böylece eşitlik, alanlar yayına henüz yazılmamışken de gerçek karma verisiyle denetlenir. kc'li oyunda
    "kcAyar" yayında henüz yoksa örnek değerle (Düşük'te ölçülmüş gibi: kc / 1,1). Yazılı incelemelerin çarpanı ("yazili"
    işaretli "ek") data/yazili_incelemeler.json'dan yeniden hesaplanır."""
    oyunlar, p = karmasiz(_oku(os.path.join(KOK, "yayin", "oyunlar.json")),
                          _oku(os.path.join(KOK, "yayin", "parcalar.json")))
    karma = TK.karma_oku()
    parca_uret.fk_ekle(p["gpu"], karma["kart"])
    uygulama_verisi.karma_ekle(oyunlar, karma["oyun"], kanit.guven_olcutleri())
    oyunlar = sartsiz(oyunlar)
    acilmama.oyunlara_ekle(oyunlar)
    acilmama.parcalara_ekle(p["gpu"], p["cpu"])
    temeller = TK.yazili_temelleri()     # işlemci tavanı kaydı olan oyunda çarpan o kaydın üstüne yazılır
    oyunlar = [{**{a: v for a, v in o.items() if a != "ek"}, **({"ek": temeller[o["id"]]} if o["id"] in temeller else {})}
               if (o.get("ek") or {}).get("yazili") or o["id"] in temeller else o for o in oyunlar]
    yazili_inceleme.oyunlara_ekle(oyunlar, p)
    for o in oyunlar:
        kal = o.get("kalibrasyon") or {}
        if kal.get("kc", 1) > 1:
            kal.setdefault("kcAyar", max(1, round(kal["kc"] / 1.1, 3)))
    return oyunlar, p


def durumlar(hedefler=HEDEFLER):
    """[{gpu, cpu, ram, watt, hedefler}] — önce sitedeki kartlar (uret.py'deki işlemci seçimiyle), sonra kenar durumlar."""
    import uret  # site/uret.py; sitenin hangi kartı hangi işlemciyle hesapladığı orada
    site = uret.Site(os.path.join(tempfile.gettempdir(), "kaldirirmi_site_test_kullanilmaz"))
    liste = [{"gpu": k["ad"], "cpu": k["cpu"], "ram": int(site.ayar["ram"]), "watt": site.gpu[k["ad"]].get("watt")}
             for k in site.kartlar]
    liste += [{"gpu": g, "cpu": c, "ram": r, "watt": w} for g, c, r, w in KENAR_DURUMLAR]
    for d in liste:
        d["hedefler"] = list(hedefler)
    return liste


def dart_hazir():
    """Dart testi çalışabilir mi: (dart yolu) ya da SkipTest."""
    dart = shutil.which("dart")
    if not os.path.isfile(os.path.join(MOTOR, "fps_motoru.dart")):
        raise unittest.SkipTest(f"uygulama reposu bulunamadı: {UYGULAMA} (KALDIRIRMI_UYGULAMA ile verilebilir)")
    if not dart:
        raise unittest.SkipTest("dart bulunamadı (Flutter'ın bin klasörü PATH'te olmalı)")
    return dart


def dart_calistir(dart, oyunlar, parcalar, durum_listesi, motor=None, ana=DART_ANA):
    """Uygulamanın Dart motorunu verilen kayıtlarla, her durum (PC) için çalıştırır. motor: {dosya adı: içerik}
    (eski sürümün motoru; yoksa uygulama deposundaki güncel dosyalar).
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
        for ad, veri in (("durumlar", durum_listesi), ("oyunlar", oyunlar), ("parcalar", parcalar)):
            with open(os.path.join(gecici, ad + ".json"), "w", encoding="utf-8") as f:
                json.dump(veri, f)
        cikti = os.path.join(gecici, "dart_sonuc.json")
        r = subprocess.run([dart, "run", os.path.join(lib, "ana.dart"),
                            os.path.join(gecici, "oyunlar.json"), os.path.join(gecici, "parcalar.json"),
                            os.path.join(gecici, "durumlar.json"), cikti],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
        if r.returncode != 0:
            raise AssertionError(f"Dart motoru çalışmadı (kod {r.returncode}). Motor yeni bir dosyaya bağlanmış "
                                 f"olabilir; testteki kopyalanan dosya listesine ekle.\n{r.stdout}\n{r.stderr}")
        return _oku(cikti)


def dart_kaynak_calistir(dart, oyunlar_yol):
    """Uygulamanın kaynakDurumu'nu (fps_motoru.dart, modeller.dart, kaynak_durumu.dart; değiştirilmeden) her oyun için
    çalıştırır. -> {oyun id: {KAYNAK_ALANLARI}}"""
    with tempfile.TemporaryDirectory(prefix="kaynak_esitlik_") as gecici:
        lib = os.path.join(gecici, "lib")
        os.makedirs(os.path.join(lib, "motor"))
        for ad in ("fps_motoru.dart", "modeller.dart", "kaynak_durumu.dart"):
            shutil.copyfile(os.path.join(MOTOR, ad), os.path.join(lib, "motor", ad))
        with open(os.path.join(lib, "dil.dart"), "w", encoding="utf-8") as f:
            f.write(DART_DIL)
        with open(os.path.join(lib, "ana.dart"), "w", encoding="utf-8") as f:
            f.write(DART_KAYNAK)
        cikti = os.path.join(gecici, "kaynak.json")
        r = subprocess.run([dart, "run", os.path.join(lib, "ana.dart"), oyunlar_yol, cikti],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
        if r.returncode != 0:
            raise AssertionError(f"Dart kaynakDurumu çalışmadı (kod {r.returncode}).\n{r.stdout}\n{r.stderr}")
        return {x[0]: dict(zip(KAYNAK_ALANLARI, x[1:])) for x in _oku(cikti)}


def _olcum(g):
    """Rozetin ölçüm sayısı (Dart Dogrulama.coz): sözlük değilse -1, pozitif sayı değilse 0."""
    if not isinstance(g, dict):
        return -1
    n = g.get("olcum")
    return round(n) if F._sayi(n) and n > 0 else 0


def seviye_eski(o, pc, hedef=60):
    """0.10.4 ve önceki sürümlerin seviyesi: Orta eşiği hedefin 50/60'ı (uygulamanın kendi kuralı; veri değişmedi)."""
    h = F.etkin_hedef(o, hedef)
    f = {a: F.tahmin(o, pc, a)[0] for a in F.AYAR_SIRA}
    if f["ultra"] >= F.rahat_esigi(h):
        return "ultra"
    if f["yuksek"] >= F.rahat_esigi(h):
        return "yuksek"
    if f["orta"] >= h * 50 / 60:
        return "orta"
    if f["dusuk"] >= 28:
        return "dusuk"
    return "kaldirmaz"


def karsilastir(dart_sonuc, oyunlar, durum_listesi, gpu, cpu, seviye=F.seviye, ek=True):
    """Dart sonuçlarını Python motoruyla karşılaştırır. seviye: Python'daki seviye kuralı (eski sürümler için
    seviye_eski); ek: "hedefte" ve minimum altı da karşılaştırılsın mı (eski sürümler bilmez).
    -> (karşılaştırma sayısı, farklar)"""
    oyun = {o["id"]: o for o in oyunlar}
    pcler = [F.pc_olustur(gpu[d["gpu"]], cpu[d["cpu"]], d["ram"], d["watt"], d.get("tek", False)) for d in durum_listesi]
    farklar, sayi = [], 0
    for i, oyun_id, cozler, d_fps, d_sinir, d_seviye, d_kaynak, d_olcum, *kalan in dart_sonuc:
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
            p_sev = seviye(o, pc, hedef)
            if p_sev != d_sev:
                farklar.append(f"{o['ad']} ({oyun_id}) | {d['gpu']} + {d['cpu']}, {d['ram']} GB | "
                               f"hedef {hedef} seviye: Dart {d_sev}, Python {p_sev}")
            sayi += 1
        if ek:
            d_hedefte, d_min = kalan[0], kalan[1]
            for hedef, d_h in zip(d["hedefler"], d_hedefte):
                p_h = F.hedefte(o, pc, hedef)
                if p_h != d_h:
                    farklar.append(f"{o['ad']} ({oyun_id}) | {d['gpu']} + {d['cpu']} | hedef {hedef} hedefte: "
                                   f"Dart {d_h}, Python {p_h}")
                sayi += 1
            p_min = list(F.minimum_alti(o, pc) or [])
            if p_min != d_min:
                farklar.append(f"{o['ad']} ({oyun_id}) | {d['gpu']} + {d['cpu']} | minimum altı: Dart {d_min}, "
                               f"Python {p_min}")
            sayi += 1
            if len(kalan) > 2:   # "Açılmaz" nedenleri (0.12.3+)
                az = F.acilmaz(o, pc)
                p_az = [az["kart"] or "", az["islemci"] or ""] if az else []
                if p_az != kalan[2]:
                    farklar.append(f"{o['ad']} ({oyun_id}) | {d['gpu']} + {d['cpu']} | açılmaz: Dart {kalan[2]}, Python {p_az}")
                sayi += 1
    return sayi, farklar


# Uygulamanın kart tanıma (donanim_eslestir.dart), "Hangi kartla oynarım?" (kart_bul.dart) ve Yükselt
# (yukseltme_listesi.dart) kodu
DART_KART = r"""
import 'dart:convert';
import 'dart:io';

import 'motor/donanim_eslestir.dart';
import 'motor/fps_motoru.dart';
import 'motor/kart_bul.dart';
import 'motor/modeller.dart';
import 'motor/yukseltme_listesi.dart';

void main(List<String> a) {
  final p = jsonDecode(File(a[0]).readAsStringSync()) as Map<String, dynamic>;
  List<Parca> liste(String t) => [for (final j in p[t] as List) Parca.fromJson(j as Map<String, dynamic>)];
  final gpu = liste('gpu'), cpu = liste('cpu');
  final eski = (p['eskiAdlar'] as Map<String, dynamic>).map((k, v) => MapEntry(k, v as String));
  final elle = (p['elleEskiAdlar'] as Map<String, dynamic>).map((k, v) => MapEntry(k, v as String));
  final oyunlar = [for (final j in jsonDecode(File(a[1]).readAsStringSync()) as List) Oyun.fromJson(j as Map<String, dynamic>)];
  final adlar = (jsonDecode(File(a[2]).readAsStringSync()) as List).cast<String>();
  final kart = gpu.firstWhere((g) => g.ad == 'GT 210'), c = cpu.firstWhere((c) => c.ad == 'AMD Ryzen 5 5600');
  final bul = [];
  for (final o in oyunlar) {
    final s = kartBul(oyunlar: [o], kartlar: gpu, laptop: false, ayar: Ayar.dusuk, cozunurluk: Cozunurluk.fhd, hedef: 60,
        cpuSec: (_) => c, ram: 8, mevcut: Pc(gpu: kart, cpu: c, ram: 8), kendiSistemi: true);
    bul.add([o.id, s.mevcut!.enDusuk, s.mevcut!.enDusukOran.isFinite, s.mevcutYetiyor, s.yeterli?.kart.ad]);
  }
  // Yükselt: GT 210 -> daha güçlü kart ve tersi; üç sıralama ve özet
  int fps(Oyun o, Parca g) => FpsMotoru.tahmin(o, Pc(gpu: g, cpu: c, ram: 8), ayar: Ayar.dusuk).fps;
  final yeni = gpu.firstWhere((g) => g.ad == 'GTX 1650');
  final yukselt = [for (final o in oyunlar) FpsDegisimi(o, fps(o, kart), fps(o, yeni))];
  final dusur = [for (final d in yukselt) FpsDegisimi(d.oyun, d.sonra, d.once)];
  File(a[3]).writeAsStringSync(jsonEncode({
    'yukselt': [for (final d in yukselt) [d.once, d.sonra, d.oran.isFinite, d.yon.name]],
    'dusur': [for (final d in dusur) [d.oran.isFinite && d.oran >= -1, d.yon.name]],
    'siralama': [for (final s in YukseltSiralamasi.values) yukseltListesi(yukselt, siralama: s).length],
    'medyan': populerMedyan(oyunlar, (o) => fps(o, kart)),
    'cpu': {for (final x in (p['cpuAdlari'] as List).cast<String>()) x: cpuEslestir(x, cpu, eskiAdlar: eski)?.ad},
    'cpuOnce': {for (final x in (p['cpuAdlari'] as List).cast<String>()) x: cpuEslestir(x, cpu, eskiAdlar: elle)?.ad},
    'ad': {for (final x in adlar) x: gpuEslestir(x, gpu, eskiAdlar: eski)?.ad},
    'once': {for (final x in adlar) x: gpuEslestir(x, gpu, eskiAdlar: elle)?.ad},
    'puan': kart.puan, 'tekrar': enIyiGpu(['NVIDIA GeForce 210'], gpu, eskiAdlar: eski)?.ad, 'bul': bul}));
}
"""


class Gt210Uygulama(unittest.TestCase):
    """0,5 puanlı GT 210, uygulamanın kendi koduyla: okunuyor, Windows adıyla tanınıyor, "Hangi kart?" hesabı çalışıyor"""
    TANINAN = ("NVIDIA GeForce 210", "NVIDIA GeForce 210 ", "GeForce 210", "GT 210", "NVIDIA GeForce GT 210")
    BASKA = ("AMD Radeon R9 210", "AMD Radeon R5 210", "NVIDIA GeForce MX210", "NVIDIA GeForce 210M", "AMD Radeon 210M",
             "NVIDIA GeForce GT 210M", "NVIDIA GeForce 2100", "NVIDIA GeForce GTX 1210", "Intel(R) UHD Graphics 210")
    # Veriyle düzelmez: gpuEslestir markayı atıp dahili "Radeon 840M"i birebir bulur, eskiAdlar'a hiç bakmaz. Uygulama
    # düzelince doğru sonuç ("840M") da geçer; bu ad için başka sonuç, başka kart için hiçbir hata kabul edilmez
    UYGULAMA_BEKLEYEN = {"NVIDIA GeForce 840M": "Radeon 840M"}

    # Bilgisayarların bildirdiği işlemci adı -> listedeki ad. Uygulama 0.12.1'in atamadığı ekler ("w/ Radeon 780M
    # Graphics", "Eight-Core Processor", "Radeon R7, 10 Compute Cores 4C+6G") eskiAdlar'dan bulunur
    ISLEMCILER = {"AMD Ryzen 5 7500X3D 6-Core Processor": "AMD Ryzen 5 7500X3D",
                  "AMD A8-7650K Radeon R7, 10 Compute Cores 4C+6G": "AMD A8-7650K",
                  "AMD Ryzen 7 7445HS w/ Radeon 740M Graphics": "AMD Ryzen 7 7445HS",
                  "AMD A8-7650K": "AMD A8-7650K",
                  "AMD Ryzen 7 170 with Radeon Graphics": "AMD Ryzen 7 170",
                  "AMD Ryzen 7 1700": "AMD Ryzen 7 1700",
                  "AMD Ryzen 7 7445HS with Radeon Graphics": "AMD Ryzen 7 7445HS",
                  "Intel(R) Core(TM) i5-3337U CPU @ 1.80GHz": "Intel Core i5-3337U",
                  "Intel(R) Core(TM) i3-5005U CPU @ 2.00GHz": "Intel Core i3-5005U"}
    # Listedeki öteki AMD işlemcilerin gerçek adları (kaynaklar: data/amd_adlari.json)
    AMD_ADLARI = """
        AMD FX(tm)-9590 Eight-Core Processor | AMD FX(tm)-9370 Eight-Core Processor | AMD FX(tm)-8370 Eight-Core Processor
        AMD FX(tm)-8350 Eight-Core Processor | AMD FX(tm)-8320 Eight-Core Processor | AMD FX(tm)-8320E Eight-Core Processor
        AMD FX(tm)-8150 Eight-Core Processor | AMD FX(tm)-8120 Eight-Core Processor | AMD FX(tm)-6350 Six-Core Processor
        AMD FX(tm)-6300 Six-Core Processor | AMD FX(tm)-6100 Six-Core Processor | AMD FX(tm)-4350 Quad-Core Processor
        AMD FX(tm)-4300 Quad-Core Processor | AMD FX(tm)-4100 Quad-Core Processor
        AMD Athlon(tm) X4 860K Quad Core Processor
        AMD Ryzen 3 1200 Quad-Core Processor | AMD Ryzen 3 1300X Quad-Core Processor | AMD Ryzen 5 1400 Quad-Core Processor
        AMD Ryzen 5 1500X Quad-Core Processor | AMD Ryzen 5 1600 Six-Core Processor | AMD Ryzen 5 1600X Six-Core Processor
        AMD Ryzen 7 1700 Eight-Core Processor | AMD Ryzen 7 1700X Eight-Core Processor | AMD Ryzen 7 1800X Eight-Core Processor
        AMD Ryzen 5 2500X Quad-Core Processor | AMD Ryzen 5 2600 Six-Core Processor | AMD Ryzen 5 2600X Six-Core Processor
        AMD Ryzen 7 2700 Eight-Core Processor | AMD Ryzen 7 2700X Eight-Core Processor
        AMD A10-9700 RADEON R7, 10 COMPUTE CORES 4C+6G | AMD A10-7850K Radeon R7, 12 Compute Cores 4C+8G
        AMD A10-7850K APU with Radeon(TM) R7 Graphics | AMD A8-7600 Radeon R7, 10 Compute Cores 4C+6G
        AMD A6-7400K Radeon R5, 6 Compute Cores 2C+4G
        AMD Ryzen 5 8500G w/ Radeon 740M Graphics | AMD Ryzen 5 8600G w/ Radeon 760M Graphics
        AMD Ryzen 7 8700G w/ Radeon 780M Graphics | AMD Ryzen 5 7640U w/ Radeon 760M Graphics
        AMD Ryzen 7 7840U w/ Radeon 780M Graphics | AMD Ryzen 5 7640HS w/ Radeon 760M Graphics
        AMD Ryzen 7 7840HS w/ Radeon 780M Graphics | AMD Ryzen 9 7940HS w/ Radeon 780M Graphics
        AMD Ryzen 5 8540U w/ Radeon 740M Graphics | AMD Ryzen 5 8640U w/ Radeon 760M Graphics
        AMD Ryzen 7 8840U w/ Radeon 780M Graphics | AMD Ryzen 5 8640HS w/ Radeon 760M Graphics
        AMD Ryzen 5 8645HS w/ Radeon 760M Graphics | AMD Ryzen 7 8845HS w/ Radeon 780M Graphics
        AMD Ryzen 9 8945HS w/ Radeon 780M Graphics | AMD Ryzen AI 5 330 w/ Radeon 820M | AMD Ryzen AI 5 340 w/ Radeon 840M
        AMD Ryzen AI 7 350 w/ Radeon 860M | AMD Ryzen AI 9 365 w/ Radeon 880M | AMD Ryzen AI 9 HX 370 w/ Radeon 890M
        AMD Ryzen AI 9 HX 375 w/ Radeon 890M | AMD RYZEN AI MAX 385 w/ Radeon 8050S | AMD RYZEN AI MAX 390 w/ Radeon 8050S
        AMD RYZEN AI MAX+ 395 w/ Radeon 8060S"""
    ISLEMCILER.update({a.strip(): a.strip() for a in re.split(r"\||\n", AMD_ADLARI) if a.strip()})
    # Beklenen ad: ekten önceki bölüm ("AMD FX(tm)-8350 Eight-Core Processor" -> "AMD FX-8350")
    ISLEMCILER = {a: re.sub(r" (w/ |APU with|Radeon R|(Quad|Six|Eight)[- ]Core).*", "", b.replace("(tm)", ""), flags=re.I)
                  .replace("RYZEN AI MAX", "Ryzen AI Max") for a, b in ISLEMCILER.items()}
    ISLEMCILER.update({"AMD Custom APU 0405": "Steam Deck APU", "AMD Custom APU 0932": "Steam Deck APU"})

    @staticmethod
    def windows_adi(g):
        """Windows'un bildirdiği ad: marka eklenir, bellek ("2GB") yazılmaz"""
        ad = re.sub(r" [\d.]+GB$", "", g["ad"])
        if g["marka"] == "Intel":
            return "Intel(R) " + ad.replace("Arc ", "Arc(TM) ") + " Graphics"
        return {"NVIDIA": "NVIDIA GeForce ", "AMD": "AMD Radeon "}[g["marka"]] + re.sub("^Radeon ", "", ad)
    @classmethod
    def setUpClass(cls):
        dart = dart_hazir()
        cls.oyunlar, p = _oku(os.path.join(KOK, "yayin", "oyunlar.json")), _oku(os.path.join(KOK, "yayin", "parcalar.json"))
        cls.gpu = {g["ad"]: g for g in p["gpu"]}
        if "GT 210" not in cls.gpu:
            raise AssertionError("GT 210 yayin/parcalar.json'da yok")
        cls.cpu = {c["ad"]: c for c in p["cpu"]}
        cls.laptop = [g for g in p["gpu"] if g["laptop"] and not g.get("dahili") and "laptop" not in g["ad"].lower()]
        # Listedeki işlemcilerin adı ve uygulamanın kendisinin tanıdığı Windows biçimleri
        cls.cpu_adlari = sorted({a for c in p["cpu"] for a in (
            (c["ad"], c["ad"].replace("Core ", "Core(TM) ").replace("Intel ", "Intel(R) ") + " CPU @ 2.00GHz",
             "13th Gen " + c["ad"].replace("Core ", "Core(TM) ").replace("Intel ", "Intel(R) ")) if c["marka"] == "Intel" else
            (c["ad"], c["ad"] + " with Radeon Graphics", c["ad"] + " with Radeon Vega Mobile Gfx", c["ad"] + " 6-Core Processor",
             c["ad"] + " Processor", c["ad"] + " 16-Core Processor"))}
            | {"AMD Ryzen 7", "AMD Radeon", "Intel(R) N100", "AMD Ryzen 7 7840", "Intel(R) Xeon(R) CPU E3-1230 v3 @ 3.30GHz"})
        cls.uretilen = {a: b for a, b in p["eskiAdlar"].items() if b in cls.cpu}
        p = {**p, "elleEskiAdlar": {a: b for a, b in p["eskiAdlar"].items() if a in parca_uret.ESKI_ADLAR},
             "cpuAdlari": [*cls.ISLEMCILER, *cls.cpu_adlari, *cls.uretilen]}
        butun = sorted({a for g in p["gpu"] for a in (g["ad"], cls.windows_adi(g), cls.windows_adi(g) + " Laptop GPU")}
                       | set(p["eskiAdlar"]))
        with tempfile.TemporaryDirectory(prefix="gt210_") as d:
            lib = os.path.join(d, "lib")
            os.makedirs(os.path.join(lib, "motor"))
            for ad in ("fps_motoru.dart", "modeller.dart", "donanim_eslestir.dart", "kart_bul.dart", "yukseltme_listesi.dart"):
                shutil.copyfile(os.path.join(MOTOR, ad), os.path.join(lib, "motor", ad))
            yol = [os.path.join(d, x) for x in ("p.json", "o.json", "a.json", "sonuc.json")]
            for y, v in ((os.path.join(lib, "dil.dart"), DART_DIL), (os.path.join(lib, "ana.dart"), DART_KART),
                         (yol[0], json.dumps(p)), (yol[1], json.dumps(cls.oyunlar)),
                         (yol[2], json.dumps([*cls.TANINAN, *cls.BASKA, *butun]))):
                with open(y, "w", encoding="utf-8") as f:
                    f.write(v)
            r = subprocess.run([dart, "run", os.path.join(lib, "ana.dart"), *yol], capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=600)
            if r.returncode != 0:
                raise AssertionError(f"Dart kart kodu çalışmadı (kod {r.returncode}).\n{r.stdout}\n{r.stderr}")
            cls.sonuc = _oku(yol[3])

    def test_okunur_ve_taninir(self):
        self.assertEqual((self.sonuc["puan"], self.sonuc["tekrar"]), (0.5, "GT 210"))
        for ad in self.TANINAN:
            self.assertEqual(self.sonuc["ad"][ad], "GT 210", ad)

    def test_baska_210_taninmaz(self):
        for ad in self.BASKA:
            self.assertNotEqual(self.sonuc["ad"][ad], "GT 210", ad)

    def test_laptop_karti_windows_adiyla_taninir(self):
        """Windows bu kartlara "Laptop" demez ("NVIDIA GeForce MX450"). Sonradan eklenen laptop kartları da denenir"""
        self.assertGreaterEqual(len(self.laptop), 61)
        modeller, yanlis = {}, {}
        for g in self.laptop:
            modeller.setdefault(self.windows_adi(g), []).append(g)
        for ad, surumler in modeller.items():
            # Bellek sürümü birden çoksa yaygın olan (işaretlisi yoksa elle seçilen, o da yoksa listedeki ilki)
            elle = parca_uret.ESKI_ADLAR.get(re.sub(r" [\d.]+GB$", "", surumler[0]["ad"]))
            dogru = next((g["ad"] for g in surumler if g.get("yaygin")), elle or surumler[0]["ad"])
            if self.sonuc["ad"][ad] not in (dogru, self.UYGULAMA_BEKLEYEN.get(ad, dogru)):
                yanlis[ad] = self.sonuc["ad"][ad]
        self.assertEqual(yanlis, {})

    def test_bulunan_kartin_sonucu_degismedi(self):
        """Kendiliğinden üretilen adlar yalnız bulunamayanları bulur; elle yazılan tabloyla bulunan kart aynı kalır"""
        degisen = {a: (x, self.sonuc["ad"][a]) for a, x in self.sonuc["once"].items() if x and self.sonuc["ad"][a] != x}
        self.assertEqual(degisen, {})
        self.assertGreater(sum(1 for x in self.sonuc["once"].values() if x), 300)

    def test_hangi_kart(self):
        """Her oyunda sonuç sonlu, en az 1 FPS ve site motoruyla aynı"""
        self.assertEqual(len(self.sonuc["bul"]), len(self.oyunlar))
        pc = F.pc_olustur(self.gpu["GT 210"], self.cpu["AMD Ryzen 5 5600"], 8)
        for o, (oyun_id, fps, sonlu, yetiyor, _) in zip(self.oyunlar, self.sonuc["bul"]):
            self.assertEqual((oyun_id, sonlu), (o["id"], True))
            self.assertGreaterEqual(fps, 1, o["ad"])
            self.assertEqual(fps, F.tahmin(o, pc, "dusuk")[0], o["ad"])
            self.assertEqual(yetiyor, fps >= F.rahat_esigi(F.etkin_hedef(o, 60)), o["ad"])

    def test_yukselt(self):
        """Yükselt: 0 FPS'ten başlayan ("sonsuz artış") satır yok, daha güçlü kartta hiçbir oyun düşmüyor"""
        self.assertEqual(self.sonuc["siralama"], [len(self.oyunlar)] * 3)
        for o, (once, sonra, sonlu, yon), (geri_sonlu, geri) in zip(self.oyunlar, self.sonuc["yukselt"], self.sonuc["dusur"]):
            self.assertGreaterEqual(once, 1, o["ad"])
            self.assertGreaterEqual(sonra, once, o["ad"])
            self.assertTrue(sonlu and geri_sonlu, o["ad"])
            self.assertIn((yon, geri), (("artis", "dusus"), ("notr", "notr")), o["ad"])
        self.assertGreaterEqual(self.sonuc["medyan"], 1)

    def test_islemci_windows_adiyla_taninir(self):
        self.assertGreater(len(self.ISLEMCILER), 60)
        self.assertEqual({a: self.sonuc["cpu"][a] for a in self.ISLEMCILER}, self.ISLEMCILER)

    def test_uretilen_islemci_adlari(self):
        """eskiAdlar'daki her işlemci adı kendi işlemcisini bulur; "Graphics" yazmayan "w/" adı da var"""
        self.assertEqual({a: self.sonuc["cpu"][a] for a in self.uretilen}, self.uretilen)
        for a in self.uretilen:
            if re.search(r" w/ Radeon \d", a):
                self.assertIn(a.removesuffix(" Graphics"), self.uretilen)
                self.assertIn(a.removesuffix(" Graphics") + " Graphics", self.uretilen)

    def test_bulunan_islemcinin_sonucu_degismedi(self):
        """Üretilen adlar yalnız bulunamayanları bulur; Intel'de hiçbir sonuç değişmez"""
        once, simdi = self.sonuc["cpuOnce"], self.sonuc["cpu"]
        self.assertEqual({a: (x, simdi[a]) for a, x in once.items() if x and simdi[a] != x}, {})
        self.assertEqual({a: (once[a], simdi[a]) for a in self.cpu_adlari if once[a] != simdi[a]}, {})
        self.assertGreater(sum(1 for a in self.cpu_adlari if a.startswith(("Intel", "13th")) and simdi[a]), 500)


class DartIleAyni(unittest.TestCase):
    maxDiff = None

    @classmethod
    def setUpClass(cls):
        dart = dart_hazir()
        cls.oyunlar, p = karmali_yayin()
        cls.gpu = {g["ad"]: g for g in p["gpu"]}
        cls.cpu = {c["ad"]: c for c in p["cpu"]}
        cls.durumlar = durumlar()
        cls.dart_sonuc = dart_calistir(dart, cls.oyunlar, p, cls.durumlar)

    def test_gercek_karma_verisi_var(self):
        """Eşitlik karma alanlarını gerçekten deniyor: oyunların ve kartların anlamlı bir bölümünde tahmin değişiyor"""
        karmali = [o for o in self.oyunlar if "karma" in o]
        self.assertGreater(len(karmali), 100)
        self.assertGreater(sum(1 for g in self.gpu.values() if g["fk"] != 1.0), 50)
        pc = F.pc_olustur(self.gpu["GTX 1650"], self.cpu["AMD Ryzen 5 5600"], 16)
        degisen = sum(1 for o in karmali if F.tahmin(o, pc, "dusuk") != F.tahmin({**o, "karma": None}, pc, "dusuk"))
        self.assertGreater(degisen, len(karmali) / 2)

    def test_yazili_inceleme_carpanlari_var(self):
        """Eşitlik yazılı incelemelerin çarpanını da deniyor: çarpan Python'da tahmini değiştirir, kaynağı değiştirmez"""
        yazili = [o for o in self.oyunlar if (o.get("ek") or {}).get("yazili")]
        if not yazili:
            self.skipTest("yazılı incelemeyle düzeltilen oyun yok")
        pc = F.pc_olustur(self.gpu["GTX 1060 6GB"], self.cpu["AMD Ryzen 5 5600"], 16)
        for o in yazili:
            eksiz = {a: v for a, v in o.items() if a != "ek"}
            self.assertEqual(F.kaynak_durumu(o), F.kaynak_durumu(eksiz), o["ad"])
        self.assertTrue(any(F.tahmin(o, pc) != F.tahmin({**o, "ek": None}, pc) for o in yazili))

    def test_her_oyun_her_pc(self):
        self.assertEqual(len(self.dart_sonuc), len(self.durumlar) * len(self.oyunlar))
        sayi, farklar = karsilastir(self.dart_sonuc, self.oyunlar, self.durumlar, self.gpu, self.cpu)
        print(f"\n{len(self.oyunlar)} oyun x {len(self.durumlar)} PC: {sayi} karşılaştırma, {len(farklar)} fark",
              file=sys.stderr)
        if farklar:   # assertFalse değil: o, listenin tamamını mesaja basar
            self.fail(f"{len(farklar)} fark (ilk 25):\n" + "\n".join(farklar[:25]))


class GtaLegacyKilidi(unittest.TestCase):
    """GTA V Legacy yayında 188 FPS'e kilitli: uygulama (Dart) ve site (Python) kilidi aynı uygular; güçlü PC'de ikisi
    de tam 188 gösterir, zayıf PC'nin tahmini değişmez. Enhanced (3240220) kilitli değildir."""
    LEGACY, ENHANCED, KILIT = 271590, 3240220, 188

    @classmethod
    def setUpClass(cls):
        yayin, cls.parcalar = karmali_yayin()
        cls.oyun = {o["id"]: o for o in yayin if o["id"] in (cls.LEGACY, cls.ENHANCED)}
        cls.kilitsiz = {**{a: v for a, v in cls.oyun[cls.LEGACY].items() if a != "fpsKilidi"}, "id": -cls.LEGACY}
        cls.gpu = {g["ad"]: g for g in cls.parcalar["gpu"]}
        cls.cpu = {c["ad"]: c for c in cls.parcalar["cpu"]}
        cls.durumlar = durumlar()

    def test_yayinda_yalniz_legacy_kilitli(self):
        self.assertEqual(self.oyun[self.LEGACY].get("fpsKilidi"), self.KILIT)
        self.assertNotIn("fpsKilidi", self.oyun[self.ENHANCED])

    def test_site_motoru_tam_kilitte_keser(self):
        kesilen = ayni = 0
        for d in self.durumlar:
            pc = F.pc_olustur(self.gpu[d["gpu"]], self.cpu[d["cpu"]], d["ram"], d["watt"])
            for coz in (1080, 1440):
                for ayar in F.AYAR_SIRA:
                    ham, fps = (F.tahmin(o, pc, ayar, coz)[0] for o in (self.kilitsiz, self.oyun[self.LEGACY]))
                    self.assertEqual(fps, min(ham, self.KILIT), (d, coz, ayar))
                    kesilen += ham > self.KILIT
                    ayni += ham <= self.KILIT
        self.assertGreater(kesilen, 50)
        self.assertGreater(ayni, 50)

    def test_uygulama_ve_site_ayni(self):
        oyunlar = [self.oyun[self.LEGACY], self.kilitsiz]
        sonuc = dart_calistir(dart_hazir(), oyunlar, self.parcalar, self.durumlar)
        sayi, farklar = karsilastir(sonuc, oyunlar, self.durumlar, self.gpu, self.cpu)
        print(f"\nGTA V Legacy kilidi: {sayi} karşılaştırma, {len(farklar)} fark", file=sys.stderr)
        self.assertEqual(farklar[:10], [])
        en_cok = {i: max(max(s[3]) for s in sonuc if s[1] == i) for i in (self.LEGACY, -self.LEGACY)}
        self.assertEqual(en_cok[self.LEGACY], self.KILIT, "Dart motoru kilidi aşmaz ve ona ulaşır")
        self.assertGreater(en_cok[-self.LEGACY], self.KILIT, "kilit gerçekten kesiyor")


class GereksinimDuzeltmesi(unittest.TestCase):
    """data/gereksinim_duzeltme.json'daki oyunlar düzeltmeli ve düzeltmesiz: uygulama (Dart) ve site (Python) aynı FPS'i
    verir. "tavan" yalnız işlemci sınırlı tahmini indirir (oranın kendisi: motor/test_topluluk_kalibrasyon.py)."""

    def test_uygulama_ve_site_ayni(self):
        duzeltme = TK.gereksinim_duzeltmeleri()
        yayin, p = karmali_yayin()
        oyunlar = []
        for o in yayin:
            if o["id"] in duzeltme:
                duz = {a: v for a, v in o.items() if a != "ek"}
                oyunlar += [{**duz, "ek": duzeltme[o["id"]]}, {**duz, "id": o["id"] * 1000 + 1}]
        self.assertEqual(len(oyunlar), 2 * len(duzeltme))
        gpu, cpu = ({x["ad"]: x for x in p[t]} for t in ("gpu", "cpu"))
        d = durumlar()
        sayi, farklar = karsilastir(dart_calistir(dart_hazir(), oyunlar, p, d), oyunlar, d, gpu, cpu)
        print(f"\ngereksinim düzeltmesi: {sayi} karşılaştırma, {len(farklar)} fark", file=sys.stderr)
        self.assertEqual(farklar[:10], [])


class KalibreKayit(unittest.TestCase):
    """Kalibrasyon alanları elle doldurulmuş kayıtlar: Dart ile Python aynı FPS'i, aynı kaynağı ve aynı güveni verir.
    Geçerli "kalibrasyon" nesnesi (sözlük, k > 0, 1 <= kc <= 10) üst düzey k / guven'in yerine geçer; bozuksa
    tamamı yok sayılır. k ya da geçerli nesne varsa "kalibre", yoksa "gereksinim". Üst düzey "kc" okunmaz."""
    OW2 = 2357570
    OW2_PC = {"gpu": "RTX 3050 8GB", "cpu": "AMD Ryzen 7 5700G", "ram": 16, "watt": None}
    KAL = {"k": 1.276, "kc": 2.607, "guven": {"olcum": 2, "kullanici": 0, "youtube": 2, "elle": False},
           "aralik": 0.12}
    KARMA = {"k": 1.083, "ayar": {"dusuk": 1.325, "orta": 1.097, "yuksek": 1.05, "ultra": 0.839}, "yuksek": True}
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
        # Karma model (motor/karma_model.py): 16-22 geçerli, sonrası bozuk (nesnenin tamamı yok sayılır)
        ({"k": 1.276, "karma": KARMA}, "kalibre"),                                  # 16 karma.k üst düzey k'yi ezer
        ({"kalibrasyon": KAL, "karma": KARMA}, "kalibre"),                          # 17 kc kalibrasyondan, k karmadan
        ({"karma": KARMA}, "kalibre"),                                              # 18 k yokken de kalibre
        ({"k": 1.1, "karma": {"k": 1, "ayar": {"dusuk": 4, "orta": 1, "yuksek": 1, "ultra": 0.3}}}, "kalibre"),  # 19
        ({"k": 1.1, "ek": {"gpu": 0.8, "tum": 1.3}, "karma": KARMA}, "kalibre"),     # 20 karma varsa ek'li oyunda da fk
        ({"ek": {"gpu": 0.8}}, "gereksinim"),                                       # 21 ek varsa fk uygulanmaz
        ({"ek": {"tum": 1.3}}, "gereksinim"),                                       # 22
        ({"karma": {**KARMA, "k": 0}}, "gereksinim"),                               # 23
        ({"karma": {**KARMA, "k": "1.1"}}, "gereksinim"),                           # 24
        ({"karma": {**KARMA, "k": True}}, "gereksinim"),                            # 25
        ({"karma": {"k": 1.083}}, "gereksinim"),                                    # 26 ayar yok
        ({"karma": {"k": 1.083, "ayar": [1.3, 1.1, 1.0, 0.8]}}, "gereksinim"),       # 27
        ({"karma": {"k": 1.083, "ayar": {"dusuk": 1.3, "orta": 1.1, "yuksek": 1.0}}}, "gereksinim"),      # 28
        ({"k": 1.1, "karma": {"k": 1.083, "ayar": {**KARMA["ayar"], "orta": 1.4}}}, "kalibre"),           # 29 sıra bozuk
        ({"k": 1.1, "karma": {"k": 1.083, "ayar": {**KARMA["ayar"], "ultra": 0.29}}}, "kalibre"),         # 30
        ({"k": 1.1, "karma": {"k": 1.083, "ayar": {**KARMA["ayar"], "dusuk": 4.01}}}, "kalibre"),         # 31
        ({"k": 1.1, "karma": {"k": 1.083, "ayar": {**KARMA["ayar"], "yuksek": True}}}, "kalibre"),        # 32
        ({"karma": "x"}, "gereksinim"),                                             # 33
        # kcAyar (0.12.2): geçerliyse (1-10 sayı) tavanda kc'nin yerine; yok ya da bozuksa kc
        ({"kalibrasyon": {**KAL, "kcAyar": 1.4}}, "kalibre"),                       # 34
        ({"kalibrasyon": {**KAL, "kcAyar": 1}, "karma": KARMA}, "kalibre"),         # 35
        ({"kalibrasyon": {**KAL, "kcAyar": 0.99}}, "kalibre"),                      # 36
        ({"kalibrasyon": {**KAL, "kcAyar": 10.01}}, "kalibre"),                     # 37
        ({"kalibrasyon": {**KAL, "kcAyar": "1.4"}}, "kalibre"),                     # 38
        ({"kalibrasyon": {**KAL, "kcAyar": True}}, "kalibre"),                      # 39
        ({"kalibrasyon": {**KAL, "kcAyar": None}}, "kalibre"),                      # 40
        ({"kalibrasyon": {"k": 1.276, "kc": 0.5, "kcAyar": 1.4}}, "gereksinim"),    # 41 nesne geçersiz
        ({"kcAyar": 1.4}, "gereksinim"),                                            # 42 üst düzeyde okunmaz
    ]
    # Bozuk ya da sınır dışı fk 1 sayılır (Dart: 0,7-1,4 arası sayı)
    FKLER = [(0.7, 0.7), (1.4, 1.4), (1, 1.0), (0.69, 1.0), (1.41, 1.0), ("1.1", 1.0), (True, 1.0), (None, 1.0)]

    @classmethod
    def setUpClass(cls):
        yayin = _oku(os.path.join(KOK, "yayin", "oyunlar.json"))
        _, p = karmali_yayin()
        p["gpu"] += [{**next(g for g in p["gpu"] if g["ad"] == "RTX 4060"), "ad": f"FK {i}", "fk": fk}
                     for i, (fk, _) in enumerate(cls.FKLER)]
        cls.parcalar = p
        cls.gpu = {g["ad"]: g for g in p["gpu"]}
        cls.cpu = {c["ad"]: c for c in p["cpu"]}
        temel = [o for o in yayin if o["id"] == cls.OW2]
        temel += [o for o in yayin if (o.get("oner") or {}).get("cpu") and o["id"] != cls.OW2][:15]
        cls.oyunlar = []
        for o in temel:
            for i, (ek, _) in enumerate(cls.TURLER):
                kayit = {a: v for a, v in o.items() if a not in ("k", "kc", "guven", "kalibrasyon", "karma", "ek", "fpsKilidi")}
                kayit.update(ek)
                kayit["id"] = o["id"] * 100 + i
                cls.oyunlar.append(kayit)
        cls.durumlar = [{**cls.OW2_PC, "hedefler": list(HEDEFLER)}] + \
            [{"gpu": g, "cpu": c, "ram": r, "watt": w, "hedefler": list(HEDEFLER)} for g, c, r, w in KENAR_DURUMLAR
             + [(f"FK {i}", "AMD Ryzen 7 9800X3D", 16, None) for i in range(len(cls.FKLER))]]

    def test_fk_ve_karma_kurallari(self):
        """Uygulamadaki kurallar (4fd9e9b), Dart'sız: fk yalnız karma varken ya da hiçbir katsayı yokken; yalnız kart
        tarafında; karma.k ve oyuna özel ayar çarpanları k'nin ve genel çarpanların yerine."""
        o = {"id": 1, "ad": "x", "min": {}, "oner": {"gpu": 100}}
        kart = {"puan": 100, "vram": 0}
        def fps(ek, ayar="yuksek", fk=1.2, oyun=o):
            return F._ham({**oyun, **ek}, F.pc_olustur({**kart, "fk": fk}, {"puan": 100}), ayar, 1080)[0]
        self.assertEqual([F.pc_olustur({**kart, "fk": a}, {"puan": 1})["fk"] for a, _ in self.FKLER], [b for _, b in self.FKLER])
        self.assertEqual(F.pc_olustur(kart, {"puan": 1})["fk"], 1.0)
        taban = fps({}, fk=1.0)
        self.assertEqual(fps({}), taban * 1.2)
        for ek in ({"k": 1.1}, {"kalibrasyon": {"k": 1.1, "kc": 2}}, {"ek": {"gpu": 0.8}}, {"ek": {"tum": 1.3}}):
            self.assertEqual(fps(ek), fps(ek, fk=1.0), ek)
        self.assertEqual(fps({"ek": {"gpu": 1.0, "tum": 1.0}}), taban * 1.2)
        for ayar, c in self.KARMA["ayar"].items():
            self.assertAlmostEqual(fps({"k": 3.0, "karma": self.KARMA}, ayar), taban * 1.083 * 1.2 * c)
        # işlemci sınırında fk'nin etkisi yok
        cpulu = {**o, "oner": {"gpu": 10, "cpu": 200}}
        self.assertEqual(fps({}, oyun=cpulu), fps({}, fk=1.0, oyun=cpulu))
        # puan ve gereksinim karşılaştırması fk'den etkilenmez
        zayif = F.pc_olustur({**kart, "fk": 1.4}, {"puan": 100})
        self.assertEqual(zayif["gpu"], 100)
        self.assertEqual(F.minimum_alti({"min": {"gpu": 130}}, zayif), (True, False))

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
        sonuc = dart_calistir(dart, self.oyunlar, self.parcalar, self.durumlar)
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
    OW2_ORNEK = -2357570
    OW2_KANIT = [{"v": "HHvKIoDgYwA", "t": t, "kanal": "zWORMz Gaming", "gpu": "RTX 3050 8GB",
                  "cpu": "AMD Ryzen 7 5700G", "coz": 1080, "ayar": ayar, "fps": fps, "low1": low1}
                 for t, ayar, fps, low1 in ((40, "ultra", 151, 116), (657, "dusuk", 377, 257))]

    @classmethod
    def setUpClass(cls):
        cls.dart = dart_hazir()
        cls.yayin, cls.parcalar = karmali_yayin()
        # Overwatch 2'nin sabit örneği: gereksinimleri yayından, kalibrasyonu 14.12.2026'daki iki ölçümden (yayındaki
        # kaydı her yeni ölçümde değişir)
        cls.ow2 = [{**{a: v for a, v in o.items() if a not in ("k", "kc", "guven", "kanit", "kalibrasyon", "karma",
                                                                "fpsKilidi")},
                    "id": cls.OW2_ORNEK, "kalibrasyon": {**KalibreKayit.KAL, "kanit": cls.OW2_KANIT}}
                   for o in cls.yayin if o["id"] == cls.OW2]
        cls.oyunlar = cls.yayin + cls.ow2
        cls.gpu = {g["ad"]: g for g in cls.parcalar["gpu"]}
        cls.cpu = {c["ad"]: c for c in cls.parcalar["cpu"]}
        cls.durumlar = [{**KalibreKayit.OW2_PC, "hedefler": list(ESKI_HEDEFLER)}] + durumlar(ESKI_HEDEFLER)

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
        # Eski sürümler "karma" ve "fk" alanlarını okumaz: Python tarafı alansız kayıtla hesaplar
        # 0.12.2 öncesinde işlemci tavanı ayara göre değişmez ve "kcAyar" okunmaz: Python eski tavan kuralıyla
        # "Açılmaz" şartlarını da okumaz: o oyunlarda bugünkü gibi FPS ve seviye gösterir
        # (0.12.2 ikisini de bilir, yalnız "Açılmaz" şartlarını bilmez)
        yeni_oyunlar = sartsiz(F.tavan_kurali(self.oyunlar, False))
        self.assertGreater(sum("kcAyar" in (o.get("kalibrasyon") or {}) for o in yeni_oyunlar), 20)
        yayin_gorunumu, p = karmasiz(yeni_oyunlar, self.parcalar)
        eski_gorunum = [{a: v for a, v in o.items() if a != "kalibrasyon"} for o in yayin_gorunumu]
        kalibrasyonlu = {o["id"] for o in self.oyunlar if "kalibrasyon" in o}
        # 0.12.3 öncesinde laptop watt üssü 0,33'tü
        for surum, ref in ESKI_SURUMLER.items():
            with self.subTest(surum=surum), mock.patch.object(F, "WATT_USSU", 0.33):
                yeni_kc, karma_bilen = surum in ESKI_SURUCU, surum in KARMA_BILEN
                gpu = {g["ad"]: g for g in (self.parcalar if karma_bilen else p)["gpu"]}
                sonuc = dart_calistir(self.dart, self.oyunlar, self.parcalar, self.durumlar,
                                      motor=self.motor(ref), ana=ESKI_SURUCU.get(surum, DART_ESKI))
                self.assertEqual(len(sonuc), len(self.durumlar) * len(self.oyunlar))
                sayi, farklar = karsilastir(
                    sonuc, sartsiz(self.oyunlar) if surum in YENI_TAVAN else yeni_oyunlar if karma_bilen else yayin_gorunumu if yeni_kc else eski_gorunum, self.durumlar, gpu,
                    self.cpu, seviye=F.seviye if karma_bilen else seviye_eski, ek=karma_bilen)
                print(f"\n{surum} ({ref}) yeni yayında: {sayi} karşılaştırma, {len(farklar)} fark", file=sys.stderr)
                if farklar:
                    self.fail(f"{surum}: {len(farklar)} fark (ilk 25):\n" + "\n".join(farklar[:25]))
                if yeni_kc:
                    continue
                celiski = sorted({(s[1], s[8]) for s in sonuc if s[8] != "tahmini" and s[6] != "kalibre"})
                self.assertEqual(celiski, [], f"{surum}: rozet ölçüm sayıyor ama tahmin ölçümsüz")
                # Gösterilen YouTube testleri: tahmin ölçümsüzse hiç yok ("ölçüm yok" yanında test görünmez) ve
                # "YouTube testleri: n" sayısından fazla değil (o sürümler testin katılmama notunu bilmez)
                testli_olcumsuz = sorted({s[1] for s in sonuc if s[9] > 0 and s[6] != "kalibre"})
                self.assertEqual(testli_olcumsuz, [], f"{surum}: ölçümsüz tahminin yanında YouTube testi")
                fazla_test = sorted({(s[1], s[9], s[10]) for s in sonuc if s[9] > s[10]})
                self.assertEqual(fazla_test, [], f"{surum}: gösterilen test > YouTube testleri sayısı")
                ow2 = [s for s in sonuc if s[0] == 0 and s[1] == self.OW2_ORNEK]
                if ow2:
                    _, _, cozler, fps, sinir, _, kaynak, olcum, rozet, kanit_sayisi, _ = ow2[0]
                    self.assertEqual((kaynak, olcum, rozet), ("gereksinim", -1, "tahmini"))
                    self.assertEqual(kanit_sayisi, 0)   # eskiden "Tahmini" yanında 2 test görünüyordu
                    i1080 = cozler.index(1080) * len(F.AYAR_SIRA)
                    self.assertEqual(fps[i1080:i1080 + 4], [145, 145, 145, 123])    # Düşük .. Ultra
                print(f"{surum}: kalibrasyon nesneli {len(kalibrasyonlu)} oyun eski anlamla okundu", file=sys.stderr)

    def test_ust_duzey_kanit_eski_kurala_gore(self):
        """Üst düzey "kanit" eski sürüm kuralıyla süzülür (motor/uygulama_verisi.eski_surum_kanitlari): üst düzeyde k
        yoksa boş; varsa yalnız "dis"siz testler, en fazla guven.youtube kadar. Tam liste "kalibrasyon.kanit"te ve yeni
        sürüm onu okur (fps_motoru.kanitlar)."""
        for o in self.yayin:
            ust = o.get("kanit") or []
            if "k" not in o:
                self.assertEqual(ust, [], o["ad"])
            self.assertFalse([x for x in ust if "dis" in x], o["ad"])
            self.assertLessEqual(len(ust), (o.get("guven") or {}).get("youtube", 0), o["ad"])
            tam = F.kanitlar(o)
            kal = o.get("kalibrasyon") or {}
            if "kanit" in kal:
                self.assertNotEqual(kal["kanit"], ust, o["ad"])   # yalnız farklıysa yazılır
                self.assertEqual([x["v"] for x in tam], [x["v"] for x in kal["kanit"]], o["ad"])
            for x in ust:                                         # eski sürümün testi tam listede de var
                self.assertIn((x["v"], x.get("t")), {(y["v"], y.get("t")) for y in tam}, o["ad"])

    def test_yeni_surum_ow2_kalibre(self):
        if not self.ow2:
            self.skipTest("Overwatch 2 listede yok")
        o = self.ow2[0]
        pc = F.pc_olustur(self.gpu["RTX 3050 8GB"], self.cpu["AMD Ryzen 7 5700G"], 16)
        self.assertEqual(F.kaynak(o), "kalibre")
        self.assertLess(abs(F.tahmin(o, pc, "ultra")[0] - 151) / 151, 0.10)
        self.assertGreaterEqual(F.guven(o)["youtube"], 2)


def uygulama_eski_guven_kurali():
    """Uygulama 22.12.2026 kuralından önceki sürümde mi (kaynak_durumu.dart: cokOlcumAraligi = 0.08)? 0.11.1'de sabit
    değişince geçiş kendiliğinden biter ve seviye + aralık yeniden birebir karşılaştırılır."""
    with open(os.path.join(MOTOR, "kaynak_durumu.dart"), encoding="utf-8") as f:
        return "const cokOlcumAraligi = 0.08;" in f.read()


def eski_seviye_aralik(p):
    """0.11.0 ve öncesinin seviyesi ve aralığı (diğer alanlar iki kuralda da aynı)"""
    if p["tur"] == "gereksinim":
        return {"seviye": "dusuk", "aralik": 0.20}
    return {"seviye": "yuksek", "aralik": 0.08} if p["toplam"] >= 5 else {"seviye": "orta", "aralik": 0.12}


def _icu(metin, n):
    """ARB'deki basit ICU çoğulu: "{n, plural, =1{...} one{...} other{...}}" ya da düz metin; {n} yerine sayı."""
    import re
    m = re.fullmatch(r"\{n, plural, (.*)\}", metin)
    if m:
        secenek = dict(re.findall(r"(=1|one|other)\{((?:[^{}]|\{n\})*)\}", m.group(1)))
        tekil = secenek.get("=1", secenek.get("one"))
        metin = tekil if n == 1 and tekil is not None else secenek["other"]
    return metin.replace("{n}", str(n))


class KaynakDurumuAyni(unittest.TestCase):
    """Tahmin kaynağı uygulama ile sitede aynı: Dart kaynakDurumu = Python kaynak_durumu (her oyun + bozuk veri
    örnekleri); sitenin rozeti uygulamanın rozet metniyle (TR, EN) aynı. Tasarım: k ya da kc yoksa guven sayıları yok
    sayılır; test listesi varsa katılan test sayısı listeden gelir; seviye ve aralık toplam ölçümden."""
    maxDiff = None
    TEST = {"v": "abcDEF12345", "t": 60, "kanal": "K", "gpu": "RTX 3060 12GB", "cpu": "Intel Core i5-12400F",
            "coz": 1080, "ayar": "yuksek", "fps": 70}
    KAL = KalibreKayit.KAL

    @classmethod
    def ornekler(cls):
        t, karma = cls.TEST, KalibreKayit.KARMA
        def test(i, **ek):
            return {**t, "v": f"vid{i:08d}", **ek}
        return [
            ({}, "gereksinim"),
            ({"k": 1.1}, "sayisiz"),
            ({"k": 1.1, "guven": {"olcum": 1, "youtube": 1}, "kanit": [test(1)]}, "youtube, tekil"),
            ({"guven": {"olcum": 3, "youtube": 3}, "kanit": [test(1), test(2), test(3)]}, "X1 guven var k yok"),
            ({"k": 1.1, "guven": {"olcum": 2, "youtube": 2}, "kanit": [test(1, dis="cpu"), test(2, dis="coz")]},
             "X2 testlerin hepsi katılmadı"),
            ({"k": 1.1, "guven": {"olcum": 6, "youtube": 2}, "kanit": [test(1), test(2)]}, "X3 olcum parçalarla uyuşmuyor"),
            ({"aralik": 0.08, "guven": {"olcum": 5, "youtube": 5}}, "X4 dar aralık ölçümsüz"),
            ({"k": 1.1, "guven": {"olcum": 1, "youtube": 1}, "kanit": [test(1), test(2), test(3)]}, "liste > guven"),
            ({"k": 1.1, "guven": {"olcum": 4, "youtube": 2, "kullanici": 1, "elle": True}}, "karışık"),
            ({"k": 1.1, "guven": {"kullanici": 3}}, "kullanıcı"),
            ({"k": 1.1, "guven": {"elle": True}}, "geliştirici"),
            ({"k": 1.1, "guven": {"kullanici": 1}}, "kullanıcı, tekil"),
            ({"k": 1.1, "guven": {"youtube": 1, "elle": True}}, "youtube + geliştirici"),
            ({"k": 1.1, "guven": {"olcum": 1, "youtube": 1}, "kanit": [test(1), test(2, dis="cpu"), test(3, dis="coz")]},
             "tek katılan, 2 katılmayan"),
            ({"k": 1.1, "guven": {"youtube": 2}}, "iki test"),
            ({"kalibrasyon": {**cls.KAL, "guven": {"olcum": 1, "youtube": 1}}}, "kc, tekil"),
            ({"k": 1.1, "guven": {"youtube": 2.5, "kullanici": -1, "elle": 1}}, "yarım sayı, negatif, elle 1"),
            ({"k": 1.1, "guven": "x", "kanit": "x"}, "bozuk guven ve kanit"),
            ({"k": 1.1, "kanit": [test(1), {"v": "x"}, test(2, fps=0), 5, test(3, dis=""), test(4, gpu="")]},
             "bozuk testler atlanır, boş dis katılmış"),
            ({"kanit": [test(1)], "kalibrasyon": {"kanit": [test(1), test(2, dis="kanal")]}}, "yalnız kalibrasyon.kanit"),
            ({"k": 1.1, "guven": {"youtube": 1}, "kanit": [test(1)],
              "kalibrasyon": {**cls.KAL, "kanit": [test(1), test(2), test(3, dis="cpu")]}}, "kc + tam liste"),
            ({"k": 1.1, "kanit": [test(1)], "kalibrasyon": {"kanit": "x"}}, "kalibrasyon.kanit liste değil"),
            ({"kalibrasyon": {"k": 1.2, "kc": 0.5, "kanit": [test(1)]}}, "geçersiz kc, liste yine okunur"),
            ({"kalibrasyon": cls.KAL}, "kc, testsiz"),
            ({"k": 1.1, "guven": {"youtube": 7, "yuksek": True}}, "yüksek"),
            ({"k": 1.1, "guven": {"youtube": 7}}, "çok ölçüm, işaret yok"),
            ({"k": 1.1, "guven": {"youtube": 7, "yuksek": 1}}, "çok ölçüm, bozuk işaret"),
            ({"k": 1.1, "guven": {"youtube": 4, "yuksek": True}}, "az ölçüm, işaret var"),
            ({"guven": {"youtube": 7, "yuksek": True}}, "ölçümsüz, işaret var"),
            ({"k": 1.1, "guven": {"olcum": 28, "youtube": 28}, "kanit": [test(i) for i in range(1, 13)]},
             "kesik liste (12), guven 28"),
            ({"k": 1.1, "guven": {"olcum": 20, "youtube": 20},
              "kanit": [test(i) for i in range(1, 11)] + [test(11, dis="cpu"), test(12, dis="kanal")]},
             "kesik liste, 2 katılmayan"),
            ({"k": 1.1, "guven": {"olcum": 12, "youtube": 12}, "kanit": [test(i) for i in range(1, 13)]},
             "tam 12, guven 12"),
            ({"k": 1.1, "guven": {"olcum": 9, "youtube": 9}, "kanit": [test(i) for i in range(1, 6)]},
             "kısa liste < guven: liste esas"),
            ({"k": 1.1, "guven": {"youtube": 7}, "karma": {**karma, "yuksek": True}}, "karma yüksek"),
            ({"k": 1.1, "guven": {"youtube": 7, "yuksek": True}, "karma": {**karma, "yuksek": False}},
             "karma yüksek değil, guven yüksek"),
            ({"k": 1.1, "guven": {"youtube": 7, "yuksek": True}, "karma": {**karma, "k": 0}}, "bozuk karma, guven yüksek"),
            ({"k": 1.1, "guven": {"youtube": 7, "yuksek": True}, "karma": {**karma, "yuksek": 1}}, "karma yüksek 1"),
            ({"k": 1.1, "guven": {"youtube": 4}, "karma": {**karma, "yuksek": True}}, "karma yüksek, az ölçüm"),
            ({"karma": {**karma, "yuksek": True}}, "yalnız karma"),
        ]

    @classmethod
    def setUpClass(cls):
        cls.yayin = karmali_yayin()[0]
        temel = next(o for o in cls.yayin if (o.get("oner") or {}).get("cpu"))
        sade = {a: v for a, v in temel.items() if a not in ("k", "guven", "kanit", "kalibrasyon", "karma", "aralik")}
        cls.sentetik = [{**sade, **ek, "id": -900000 - i, "ad": ad} for i, (ek, ad) in enumerate(cls.ornekler())]

    def test_dart_ile_ayni(self):
        dart = dart_hazir()
        if not os.path.isfile(os.path.join(MOTOR, "kaynak_durumu.dart")):
            self.skipTest("uygulamada kaynak_durumu.dart yok")
        farklar = []
        eski_kural = uygulama_eski_guven_kurali()
        if eski_kural:
            print("\nUYARI: uygulama hâlâ eski güven kuralında (±%8 / ±%12 / ±%20, 5+ ölçüm = Yüksek): seviye ve aralık "
                  "0.11.1'e kadar eski kurala göre denetleniyor", file=sys.stderr)
        for ad, oyunlar in (("yayin", self.yayin), ("sentetik", self.sentetik)):
            with tempfile.TemporaryDirectory(prefix="kaynak_") as d:
                yol = os.path.join(d, "oyunlar.json")
                with open(yol, "w", encoding="utf-8") as f:
                    json.dump(oyunlar, f)
                dart_sonuc = dart_kaynak_calistir(dart, yol)
            self.assertEqual(len(dart_sonuc), len(oyunlar))
            for o in oyunlar:
                p = {a: F.kaynak_durumu(o)[a] for a in KAYNAK_ALANLARI}
                if eski_kural:
                    p.update(eski_seviye_aralik(p))
                if p != dart_sonuc[o["id"]]:
                    farklar.append(f"{ad} {o['ad']} ({o['id']}): Dart {dart_sonuc[o['id']]}, Python {p}")
            print(f"\nkaynak durumu ({ad}): {len(oyunlar)} oyun, {len(farklar)} fark", file=sys.stderr)
        if farklar:
            self.fail(f"{len(farklar)} fark (ilk 25):\n" + "\n".join(farklar[:25]))

    def test_sentetik_beklenen(self):
        """Tasarım kuralları (Dart'sız da çalışır)"""
        kd = {o["ad"]: F.kaynak_durumu(o) for o in self.sentetik}
        self.assertEqual(kd["X1 guven var k yok"]["tur"], "gereksinim")
        self.assertEqual((kd["X1 guven var k yok"]["toplam"], kd["X1 guven var k yok"]["katilmayanKodlar"]), (0, ["diger"]))
        self.assertEqual((kd["X2 testlerin hepsi katılmadı"]["tur"], kd["X2 testlerin hepsi katılmadı"]["ytKatilan"]),
                         ("sayisiz", 0))
        self.assertEqual(kd["X3 olcum parçalarla uyuşmuyor"]["toplam"], 2)
        self.assertEqual(kd["X3 olcum parçalarla uyuşmuyor"]["aralik"], F.AZ_OLCUM_ARALIGI)
        self.assertEqual(kd["X4 dar aralık ölçümsüz"]["aralik"], F.VARSAYILAN_ARALIK)
        self.assertEqual((kd["liste > guven"]["ytKatilan"], kd["liste > guven"]["seviye"]), (3, "orta"))
        self.assertEqual((kd["karışık"]["tur"], kd["karışık"]["toplam"]), ("karisik", 4))
        self.assertEqual(kd["yarım sayı, negatif, elle 1"]["ytKatilan"], 3)      # Dart round(2.5) = 3
        self.assertEqual(kd["yarım sayı, negatif, elle 1"]["gelistirici"], 0)    # elle yalnız true
        # Liste 12'de kesildiyse gerçek sayı guven'deki; kesilmediyse liste esas
        k28 = kd["kesik liste (12), guven 28"]
        self.assertEqual((k28["ytKatilan"], k28["ytBulunan"], k28["toplam"], k28["seviye"]), (28, 28, 28, "orta"))
        k20 = kd["kesik liste, 2 katılmayan"]
        self.assertEqual((k20["ytKatilan"], k20["ytBulunan"], k20["katilmayanKodlar"]), (20, 22, ["cpu", "kanal"]))
        self.assertEqual(kd["tam 12, guven 12"]["toplam"], 12)
        self.assertEqual(kd["kısa liste < guven: liste esas"]["toplam"], 5)
        self.assertEqual(kd["bozuk testler atlanır, boş dis katılmış"]["ytKatilan"], 2)
        self.assertEqual(kd["yalnız kalibrasyon.kanit"]["ytBulunan"], 2)
        self.assertEqual(kd["kc + tam liste"]["ytKatilan"], 2)
        self.assertTrue(kd["kc + tam liste"]["islemciAyarli"])
        self.assertEqual(kd["kalibrasyon.kanit liste değil"]["ytKatilan"], 1)
        self.assertEqual((F.COK_OLCUM_ARALIGI, F.AZ_OLCUM_ARALIGI, F.VARSAYILAN_ARALIK), (0.20, 0.25, 0.40))
        self.assertEqual((kd["yüksek"]["seviye"], kd["yüksek"]["aralik"]), ("yuksek", F.COK_OLCUM_ARALIGI))
        for ad, seviye, aralik in (("çok ölçüm, işaret yok", "orta", F.COK_OLCUM_ARALIGI),
                                   ("çok ölçüm, bozuk işaret", "orta", F.COK_OLCUM_ARALIGI),
                                   ("az ölçüm, işaret var", "orta", F.AZ_OLCUM_ARALIGI),
                                   ("ölçümsüz, işaret var", "dusuk", F.VARSAYILAN_ARALIK),
                                   ("karma yüksek", "yuksek", F.COK_OLCUM_ARALIGI),
                                   ("karma yüksek değil, guven yüksek", "orta", F.COK_OLCUM_ARALIGI),
                                   ("bozuk karma, guven yüksek", "yuksek", F.COK_OLCUM_ARALIGI),
                                   ("karma yüksek 1", "orta", F.COK_OLCUM_ARALIGI),
                                   ("karma yüksek, az ölçüm", "orta", F.AZ_OLCUM_ARALIGI),
                                   ("yalnız karma", "orta", F.AZ_OLCUM_ARALIGI)):
            self.assertEqual((kd[ad]["seviye"], kd[ad]["aralik"]), (seviye, aralik), ad)
        # Tek ölçüm (geliştiricininki değilse) ölçümsüz gibi temkinli; k ve kaynak türü aynı kalır
        for ad, tek, seviye, aralik in (("youtube, tekil", True, "dusuk", F.VARSAYILAN_ARALIK),
                                        ("kullanıcı, tekil", True, "dusuk", F.VARSAYILAN_ARALIK),
                                        ("tek katılan, 2 katılmayan", True, "dusuk", F.VARSAYILAN_ARALIK),
                                        ("kc, tekil", True, "dusuk", F.VARSAYILAN_ARALIK),
                                        ("geliştirici", False, "orta", F.AZ_OLCUM_ARALIGI),
                                        ("youtube + geliştirici", False, "orta", F.AZ_OLCUM_ARALIGI),
                                        ("iki test", False, "orta", F.AZ_OLCUM_ARALIGI),
                                        ("sayisiz", False, "orta", F.AZ_OLCUM_ARALIGI),
                                        ("gereksinim", False, "dusuk", F.VARSAYILAN_ARALIK)):
            self.assertEqual((kd[ad]["tekOlcum"], kd[ad]["seviye"], kd[ad]["aralik"]), (tek, seviye, aralik), ad)
        self.assertEqual(kd["youtube, tekil"]["tur"], "youtube")
        for o in self.yayin:   # ölçümlü oyunda verideki aralık (yeni sürümün okuduğu) aynı kuraldan (motor/kanit.py)
            kd = F.kaynak_durumu(o)
            etkin = (F._kal(o) or o).get("aralik")
            if kd["tur"] != "gereksinim" and etkin is not None:
                self.assertEqual(kd["aralik"], etkin, o["ad"])

    def test_site_rozeti_uygulamayla_ayni(self):
        import uret
        anahtar = {"gereksinim": "rozetTahmini", "sayisiz": "rozetSayisiz", "youtube": "rozetYoutubeN",
                   "gelistirici": "rozetGelistirici", "kullanici": "rozetOyuncuN", "karisik": "rozetOlcumN"}
        sayi = {"youtube": "ytKatilan", "kullanici": "kullanici", "karisik": "toplam"}
        for dil in uret.DILLER:
            yol = os.path.join(UYGULAMA, "lib", "l10n", f"app_{dil}.arb")
            if not os.path.isfile(yol):
                self.skipTest(f"uygulamanın dil dosyası yok: {yol}")
            arb = _oku(yol)
            for o in self.yayin + self.sentetik:
                kd = F.kaynak_durumu(o)
                n = kd[sayi[kd["tur"]]] if kd["tur"] in sayi else 0
                a = anahtar[kd["tur"]]
                if kd["tekOlcum"]:   # uygulamanın rozetMetni ile aynı seçim
                    a = "rozetTekTest" if kd["ytKatilan"] > 0 else "rozetTekBildirim"
                self.assertEqual(uret.rozet_metni(kd, uret.M[dil]), _icu(arb[a], n),
                                 f"{dil} {o['ad']}")
            for tur, kalip in uret.M[dil]["rozet"].items():   # tekil / çoğul: 1 ve 2 ölçüm
                if isinstance(kalip, tuple):
                    for n in (1, 2):
                        kd = {"tur": tur, "ytKatilan": n, "kullanici": n, "toplam": n}
                        self.assertEqual(uret.rozet_metni(kd, uret.M[dil]), _icu(arb[anahtar[tur]], n), (dil, tur, n))


class KalibrasyonIleAyni(unittest.TestCase):
    """topluluk_kalibrasyon.ham_tahmin == site/fps_motoru._ham (oyun katsayısı k olmadan, 1080p, taban yok)."""

    def test_ham_tahmin(self):
        oyunlar, p = karmasiz(*karmali_yayin())   # kart düzeltmesi ve karma da katsayıdır; kalibrasyon katsayısız hesaplar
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
