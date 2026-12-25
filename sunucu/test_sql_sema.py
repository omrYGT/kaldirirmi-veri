"""
sunucu/*.sql statik kontrolü (veritabanına bağlanmaz).
Her "on conflict (...)" hedefi, kurulum sırasında o dosyaya kadar (o dosya dahil) tanımlanmış bir
unique / primary key kısıtıyla ya da benzersiz indeksle aynı sütun kümesi olmalı; yoksa Postgres her çağrıda
"there is no unique or exclusion constraint matching the ON CONFLICT specification" hatası verir
(tahmin_oyla, 5-7 Aralık 2026). fps_bildirimleri'nin v3'teki gibi bütün eski unique kısıtları silinip yenisi
eklendiğinde eskiler sayılmaz.
Kullanım:  python sunucu/test_sql_sema.py
"""
import os
import re
import unittest

KLASOR = os.path.dirname(os.path.abspath(__file__))
SIRA = ("kurulum.sql", "guncelleme_v2_cozunurluk.sql", "guncelleme_v3_v4_ve_koruma.sql", "oyun_istegi_tetik.sql",
        "guncelleme_v5_laptop_dogrulama.sql", "gunluk_tetik.sql", "parca_istegi.sql")


def _yorumsuz(metin):
    return re.sub(r"--[^\n]*", "", metin)


def _kume(sutunlar):
    return frozenset(s.strip().lower() for s in sutunlar.split(","))


def _bloklar(metin):
    """create table ...( ... ); blokları: {tablo: gövde}"""
    sonuc = {}
    for m in re.finditer(r"create table if not exists public\.(\w+)\s*\((.*?)\n\);", metin, re.S | re.I):
        sonuc[m.group(1)] = m.group(2)
    return sonuc


def benzersizler(metin, onceki):
    """Bu dosya çalıştıktan sonra her tablonun benzersiz sütun kümeleri (onceki: önceki dosyalardan)."""
    tablolar = {t: set(v) for t, v in onceki.items()}
    for tablo, govde in _bloklar(metin).items():
        if tablo in tablolar:       # "if not exists": tablo varsa tanım uygulanmaz
            continue
        tablolar[tablo] = {_kume(m.group(1)) for m in re.finditer(r"(?:unique|primary key)\s*\(([^)]*)\)", govde, re.I)}
        for s in re.finditer(r"^\s*(\w+)\s[^,\n]*\bprimary key\b(?!\s*\()", govde, re.I | re.M):
            tablolar[tablo].add(frozenset({s.group(1).lower()}))     # sütun düzeyinde: "ad text primary key"
    # v2 / v3: bütün unique kısıtlarını silen döngü + yeni kısıt
    for m in re.finditer(r"conrelid = 'public\.(\w+)'::regclass and contype = 'u'", metin):
        tablolar[m.group(1)] = {k for k in tablolar.get(m.group(1), set()) if k == frozenset({"id"})}
    for m in re.finditer(r"alter table public\.(\w+)\s+add constraint \w+\s+unique\s*\(([^)]*)\)", metin, re.I):
        tablolar.setdefault(m.group(1), set()).add(_kume(m.group(2)))
    for m in re.finditer(r"create unique index (?:if not exists )?\w+ on public\.(\w+)\s*\(([^)]*)\)", metin, re.I):
        tablolar.setdefault(m.group(1), set()).add(_kume(m.group(2)))
    return tablolar


def cakismalar(metin):
    """[(tablo, sütun kümesi)] her insert ... on conflict (...) için"""
    sonuc = []
    for m in re.finditer(r"insert into public\.(\w+)(?:\s+as\s+\w+)?\s*\(.*?on conflict\s*\(([^)]*)\)", metin, re.S | re.I):
        sonuc.append((m.group(1), _kume(m.group(2))))
    return sonuc


class OnConflict(unittest.TestCase):
    def test_her_on_conflict_hedefi_bir_benzersiz_kisitla_eslesir(self):
        tablolar = {}
        bulunan = 0
        for ad in SIRA:
            metin = _yorumsuz(open(os.path.join(KLASOR, ad), encoding="utf-8").read())
            tablolar = benzersizler(metin, tablolar)
            for tablo, kume in cakismalar(metin):
                bulunan += 1
                self.assertIn(kume, tablolar.get(tablo, set()), f"{ad}: {tablo} on conflict {sorted(kume)}")
        self.assertGreaterEqual(bulunan, 6)

    def test_tahmin_oyla_cihaz_oyun_basina_tek_oy(self):
        metin = _yorumsuz(open(os.path.join(KLASOR, "guncelleme_v3_v4_ve_koruma.sql"), encoding="utf-8").read())
        self.assertIn(("tahmin_oylari", frozenset({"cihaz", "oyun_id"})), cakismalar(metin))
        guncelle = re.search(r"on conflict \(cihaz, oyun_id\)\s*do update set(.*?);", metin, re.S).group(1)
        for alan in ("gpu", "cpu", "ram", "ayar", "cozunurluk", "tahmin_fps", "oy", "surum", "olusturma"):
            self.assertRegex(guncelle, rf"\b{alan} = ", alan)

    def test_eski_hata_yakalanir(self):
        """Düzeltmeden önceki hâl (tablo zaten (cihaz, oyun_id) ile varken 5 sütunlu hedef) yakalanmalı."""
        onceki = {"tahmin_oylari": {frozenset({"id"}), frozenset({"cihaz", "oyun_id"})}}
        eski = ("create table if not exists public.tahmin_oylari (\n  id bigint primary key,\n"
                "  unique (cihaz, oyun_id, gpu, ayar, cozunurluk)\n);\n"
                "insert into public.tahmin_oylari (cihaz) values (1) on conflict (cihaz, oyun_id, gpu, ayar, cozunurluk) do nothing;")
        tablolar = benzersizler(eski, onceki)
        (tablo, kume), = cakismalar(eski)
        self.assertNotIn(kume, tablolar[tablo])


class VerilerimiSil(unittest.TestCase):
    def test_her_fps_sil_tanimi_cihazin_butun_tablolarini_siler(self):
        """fps_sil birden çok dosyada tanımlı; hangisi en son çalışırsa çalışsın aynı tabloları silmeli."""
        tanimli = []
        for ad in SIRA:
            metin = _yorumsuz(open(os.path.join(KLASOR, ad), encoding="utf-8").read())
            for m in re.finditer(r"function public\.fps_sil\(p_cihaz uuid\).*?\$\$(.*?)\$\$", metin, re.S):
                tanimli.append(ad)
                silinen = re.findall(r"delete from public\.(\w+) where cihaz = p_cihaz;", m.group(1))
                self.assertEqual(sorted(silinen), ["fps_bildirimleri", "oyun_istekleri", "parca_istekleri", "tahmin_oylari"], ad)
        self.assertEqual(tanimli, ["kurulum.sql", "guncelleme_v3_v4_ve_koruma.sql", "parca_istegi.sql"])


class ParcaIstegi(unittest.TestCase):
    """Davranışı gerçek Postgres'te sınanır: sunucu/parca_istegi_test.ts (deno). Burada metin kuralları."""

    def setUp(self):
        with open(os.path.join(KLASOR, "parca_istegi.sql"), encoding="utf-8") as f:
            self.metin = _yorumsuz(f.read())

    def test_her_fonksiyonun_izni_kapatilip_yalniz_gerekenler_acilir(self):
        adlar = re.findall(r"create or replace function public\.(\w+)\(", self.metin)
        self.assertEqual(self.metin.count("set search_path = ''"), len(adlar))
        for ad in adlar:
            self.assertRegex(self.metin, rf"revoke all on function public\.{ad}\([^)]*\) from public")
        acik = re.findall(r"grant execute on function public\.(\w+)\([^)]*\) to anon", self.metin)
        self.assertEqual(sorted(acik), ["fps_sil", "parca_iste", "parca_istekleri_ozeti", "parca_sonuc_yaz"])

    def test_bekleyen_istek_isi(self):
        """Tek cron işi; işlevi kimse dışarıdan çağıramaz; yeni Edge Function yok (yalnız mevcut "oyun-istegi")"""
        self.assertEqual(re.findall(r"cron\.\w+\([^)]*", self.metin),
                         ["cron.schedule('istek-kontrol', '*/5 * * * *', 'select public.istek_bekleyen_tetikle("])
        self.assertIn("revoke all on function public.istek_bekleyen_tetikle() from public, anon, authenticated, service_role;",
                      self.metin)
        self.assertEqual(re.findall(r"functions/v1/([\w-]+)", self.metin), ["oyun-istegi"])

    def test_gizli_anahtar_yeni_tablo_silme_yok(self):
        self.assertNotRegex(self.metin, r"ghp_|github_pat_|sb_secret_|eyJ|Bearer|api\.github\.com")
        self.assertNotRegex(self.metin.lower(), r"drop table|truncate|drop column")

    def test_tetik_islevi_iki_dosyada_ayni(self):
        def al(metin):
            return re.search(r"function public\.oyun_istegi_tetik_al\(\).*?\$\$;", metin, re.S).group(0)
        with open(os.path.join(KLASOR, "oyun_istegi_tetik.sql"), encoding="utf-8") as f:
            self.assertEqual(al(_yorumsuz(f.read())), al(self.metin))


class GunlukTetik(unittest.TestCase):
    """gunluk_tetik.sql'in davranışı gerçek Postgres'te sınanır: sunucu/gunluk_tetik_test.ts (deno). Burada metin kuralları."""

    def setUp(self):
        with open(os.path.join(KLASOR, "gunluk_tetik.sql"), encoding="utf-8") as f:
            self.metin = _yorumsuz(f.read())

    def test_iki_kalici_is_ve_saatleri(self):
        isler = re.findall(r"^select cron\.schedule\('([^']+)', '([^']+)'", self.metin, re.M)
        self.assertEqual([s for _, s in isler], ["1 8 * * *", "0 16 * * *"])
        self.assertEqual(len({ad for ad, _ in isler}), 2)

    def test_her_fonksiyon_kapali_ve_arama_yolu_bos(self):
        adlar = re.findall(r"create or replace function public\.(\w+)\(", self.metin)
        self.assertIn("gunluk_tetikle", adlar)
        self.assertEqual(self.metin.count("set search_path = ''"), len(adlar))
        for ad in adlar:
            self.assertRegex(self.metin, rf"revoke all on function public\.{ad}\([^)]*\) from public, anon, authenticated")

    def test_gizli_anahtar_yok(self):
        self.assertNotRegex(self.metin, r"ghp_|github_pat_|sb_secret_|eyJ|Bearer|api\.github\.com")


if __name__ == "__main__":
    unittest.main(verbosity=2)
