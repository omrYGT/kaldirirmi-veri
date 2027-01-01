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
        "guncelleme_v5_laptop_dogrulama.sql", "guncelleme_v6_cozunurluk.sql", "gunluk_tetik.sql", "parca_istegi.sql",
        "guncelleme_v7_bildirim_guvenligi.sql", "guncelleme_v8_pro_ilgi.sql")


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
    for m in re.finditer(r"insert into public\.(\w+)(?:\s+as\s+\w+)?\s*\([^;]*?on conflict\s*\(([^)]*)\)", metin, re.I):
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
                # Tabloyu kuran dosyadan önce tanımlananlar onu bilemez
                yeni = {"guncelleme_v7_bildirim_guvenligi.sql": ["fps_guvenilmez"],
                        "guncelleme_v8_pro_ilgi.sql": ["fps_guvenilmez", "pro_ilgi"]}.get(ad, [])
                self.assertEqual(sorted(silinen),
                                 sorted(["fps_bildirimleri", "oyun_istekleri", "parca_istekleri", "tahmin_oylari"] + yeni), ad)
        self.assertEqual(tanimli, ["kurulum.sql", "guncelleme_v3_v4_ve_koruma.sql", "parca_istegi.sql",
                                   "guncelleme_v7_bildirim_guvenligi.sql", "guncelleme_v8_pro_ilgi.sql"])


class Cozunurluk(unittest.TestCase):
    """guncelleme_v6_cozunurluk.sql'in davranışı gerçek Postgres'te sınanır: sunucu/cozunurluk_test.ts (deno). Burada metin."""
    SUZGEC = " and x.cozunurluk in (1080, 1440)"

    def setUp(self):
        self.v3, self.v6 = (_yorumsuz(open(os.path.join(KLASOR, ad), encoding="utf-8").read())
                            for ad in ("guncelleme_v3_v4_ve_koruma.sql", "guncelleme_v6_cozunurluk.sql"))

    @staticmethod
    def tanim(metin, ad):
        (t,) = re.findall(rf"create or replace function public\.{ad}\(.*?\$\$.*?\$\$;", metin, re.S)
        return t

    def test_eski_ozetler_yalniz_suzgec_kadar_degisir(self):
        for ad in ("fps_ozeti4", "fps_ozeti3", "fps_ozeti2"):
            yeni = self.tanim(self.v6, ad)
            self.assertEqual(yeni.count(self.SUZGEC), 1, ad)
            self.assertEqual(yeni.replace(self.SUZGEC, ""), self.tanim(self.v3, ad), ad)

    def test_fps_ozeti5_fps_ozeti4_ile_ayni_bicimde_ve_suzgecsiz(self):
        self.assertEqual(self.tanim(self.v6, "fps_ozeti5").replace("fps_ozeti5", "fps_ozeti4"), self.tanim(self.v3, "fps_ozeti4"))

    def test_kisit_izin_ve_yenileme(self):
        islem = re.search(r"\bbegin;(.*?)\bcommit;", self.v6, re.S)
        for tablo in ("fps_bildirimleri", "tahmin_oylari"):
            ad = f"{tablo}_cozunurluk_check"
            self.assertRegex(islem.group(1), rf"drop constraint if exists {ad};\s*alter table public\.{tablo}\s+add constraint {ad}\s+"
                                             r"check \(cozunurluk in \(720, 900, 1080, 1440, 2160\)\) not valid;")
            self.assertIn(f"alter table public.{tablo} validate constraint {ad};", self.v6[islem.end():])
        self.assertIn("revoke execute on function public.fps_ozeti5(integer) from public;", islem.group(1))
        self.assertIn("notify pgrst, 'reload schema';", self.v6[islem.end():])
        self.assertNotRegex(self.v6.lower(), r"drop function|drop table|truncate|delete from|drop column")


class BildirimGuvenligi(unittest.TestCase):
    """guncelleme_v7_bildirim_guvenligi.sql'in davranışı ve saldırı denemeleri gerçek Postgres'te sınanır:
    sunucu/bildirim_guvenligi_test.ts (deno). Burada metin kuralları."""
    IC = ("istek_agi", "fps_gizli_ozet", "fps_degerlendir", "fps_gecerli", "fps_guvenilmez_yenile")
    OZETLER = ("fps_ozeti", "fps_ozeti2", "fps_ozeti3", "fps_ozeti4", "fps_ozeti5", "kalibrasyon_ozeti", "laptop_dogrulama_ozeti")

    def setUp(self):
        with open(os.path.join(KLASOR, "guncelleme_v7_bildirim_guvenligi.sql"), encoding="utf-8") as f:
            self.ham = f.read()
        self.metin = re.sub(r"/\*.*?\*/", "", _yorumsuz(self.ham), flags=re.S)

    def test_butun_ozetler_yalniz_tek_suzgecten_okur(self):
        for ad in self.OZETLER:
            (t,) = re.findall(rf"create or replace function public\.{ad}\(.*?\$\$(.*?)\$\$;", self.metin, re.S)
            self.assertIn("from public.fps_gecerli(", t, ad)
            self.assertNotIn("fps_bildirimleri", t, ad)

    def test_her_fonksiyon_kilitli_ve_ic_olanlar_kapali(self):
        adlar = re.findall(r"create or replace function public\.(\w+)\(", self.metin)
        self.assertEqual(self.metin.count("security definer\nset search_path = ''"), len(adlar))
        for ad in self.IC + ("fps_bildir5",):
            self.assertRegex(self.metin, rf"revoke all on function public\.{ad}\([^)]*\) from public, anon, authenticated, service_role;")
        self.assertEqual(re.findall(r"grant execute on function public\.(\w+)", self.metin), ["fps_bildir5"])
        self.assertIn("revoke all on table public.fps_gizli, public.fps_guvenilmez from public, anon, authenticated, service_role;", self.metin)

    def test_tek_islem_silme_yok_gizli_deger_dosyada_yok(self):
        govde = re.search(r"^begin;(.*?)^commit;(.*)", self.metin, re.S | re.M)
        self.assertIn("set local lock_timeout", govde.group(1))
        self.assertEqual(govde.group(2).split(), ["notify", "pgrst,", "'reload", "schema';"])
        self.assertNotRegex(self.metin.lower(), r"\bdrop\b|\btruncate\b|create extension")
        self.assertNotRegex(self.ham, r"md5\(v_|[0-9a-f]{32}|returning deger|raise notice")


class ProIlgi(unittest.TestCase):
    """guncelleme_v8_pro_ilgi.sql'in davranışı gerçek Postgres'te sınanır: sunucu/pro_ilgi_test.ts (deno). Burada metin kuralları."""

    def setUp(self):
        def oku(ad):
            with open(os.path.join(KLASOR, ad), encoding="utf-8") as f:
                return f.read()
        self.ham = oku("guncelleme_v8_pro_ilgi.sql")
        self.metin = re.sub(r"/\*.*?\*/", "", _yorumsuz(self.ham), flags=re.S)
        self.v7 = _yorumsuz(oku("guncelleme_v7_bildirim_guvenligi.sql"))

    def test_fps_sil_v7_ile_ayni_yalniz_bir_satir_fazla(self):
        ek = "  delete from public.pro_ilgi where cihaz = p_cihaz;\n"
        yeni = Cozunurluk.tanim(self.metin, "fps_sil")
        self.assertEqual(yeni.count(ek), 1)
        self.assertEqual(yeni.replace(ek, ""), Cozunurluk.tanim(self.v7, "fps_sil"))

    def test_basligi_ve_tek_islem(self):
        self.assertIn("v7 yeniden çalıştırılırsa bu da çalıştırılmalı", self.ham.split("begin;")[0])
        self.assertEqual((self.metin.count("\nbegin;"), self.metin.count("\ncommit;")), (1, 1))
        self.assertIn("notify pgrst, 'reload schema';", self.metin.split("\ncommit;")[1])
        self.assertNotRegex(self.metin.lower(), r"drop |truncate")

    def test_disariya_yalniz_ayarla_acik_sayi_veren_islev_yok(self):
        self.assertEqual(re.findall(r"create or replace function public\.(\w+)\(", self.metin), ["pro_ilgi_ayarla", "fps_sil"])
        self.assertEqual(self.metin.count("set search_path = ''"), 2)
        self.assertEqual(re.findall(r"grant [^;]*;", self.metin),
                         ["grant execute on function public.pro_ilgi_ayarla(uuid, text, boolean) to anon, authenticated;"])
        for ad in ("table public.pro_ilgi", "function public.pro_ilgi_ayarla(uuid, text, boolean)"):
            self.assertIn(f"revoke all on {ad} from public, anon, authenticated, service_role;", self.metin)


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
