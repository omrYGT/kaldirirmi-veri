// sunucu/guncelleme_v8_pro_ilgi.sql'i, canlıdaki öteki dosyalarla aynı sırada, bellekteki gerçek bir Postgres'te (PGlite +
// pgcrypto) çalıştırıp dener; Supabase'e bağlanmaz. pg_cron ve pg_net yerine küçük taklitler konur.
// Kullanım (kaldirirmi-veri klasöründe; ilk çalıştırmada PGlite'ı npm'den indirir):
//   deno test --allow-read --allow-env --allow-net=registry.npmjs.org sunucu/pro_ilgi_test.ts
import { PGlite } from "npm:@electric-sql/pglite@0.6.3";
import { pgcrypto } from "npm:@electric-sql/pglite@0.6.3/contrib/pgcrypto";

const oku = (ad: string) => Deno.readTextFileSync(new URL("./" + ad, import.meta.url)).replace(/create extension[^;]*;/gi, "");
const V7 = "guncelleme_v7_bildirim_guvenligi.sql";
const ONCEKI = ["kurulum.sql", "guncelleme_v2_cozunurluk.sql", "guncelleme_v3_v4_ve_koruma.sql", "oyun_istegi_tetik.sql",
  "guncelleme_v5_laptop_dogrulama.sql", "guncelleme_v6_cozunurluk.sql", "gunluk_tetik.sql", "parca_istegi.sql"];
const SQL = oku("guncelleme_v8_pro_ilgi.sql");
const SAYI = SQL.match(/\/\* SAYI\r?\n([\s\S]*?)\*\//)![1];

function esit(a: unknown, b: unknown, mesaj = "") {
  if (JSON.stringify(a) !== JSON.stringify(b)) throw new Error(`${mesaj} beklenen ${JSON.stringify(b)}, gelen ${JSON.stringify(a)}`);
}
function dogru(x: boolean, mesaj: string) {
  if (!x) throw new Error(mesaj);
}

const TAKLIT = `
  create role anon; create role authenticated; create role service_role;
  grant usage on schema public to anon, authenticated, service_role;
  alter default privileges in schema public grant execute on functions to anon, authenticated, service_role;
  alter default privileges in schema public grant all on tables to anon, authenticated, service_role;
  create schema extensions; create schema cron; create schema net;
  create extension pgcrypto with schema extensions;
  create table cron.job (jobid bigint generated always as identity primary key, jobname text, schedule text, command text,
                         active boolean not null default true);
  create function cron.schedule(a text, b text, c text) returns bigint language sql as $$
    insert into cron.job (jobname, schedule, command) values (a, b, c) returning jobid $$;
  create function cron.unschedule(j bigint) returns boolean language sql as $$ delete from cron.job where jobid = j returning true $$;
  create function net.http_post(url text, body jsonb default '{}', params jsonb default '{}', headers jsonb default '{}',
                                timeout_milliseconds int default 5000) returns bigint language sql as $$ select 1::bigint $$;
`;
const cihaz = (n: number) => `00000000-0000-4000-8000-${String(n).padStart(12, "0")}`;
type Satir = Record<string, unknown>;

async function kur(dosyalar = [...ONCEKI, V7, "guncelleme_v8_pro_ilgi.sql"]) {
  const db = new PGlite({ extensions: { pgcrypto } });
  await db.exec(TAKLIT);
  for (const ad of dosyalar) await db.exec(oku(ad));
  const satir = async (s: string) => (await db.query(s)).rows as Satir[];
  /** Uygulama gibi: anon rolü ve Cloudflare'in yazdığı bağlantı adresiyle çağırır; hata metnini döner */
  const anon = async (ip: string, sorgu: string, p: unknown[] = []) => {
    await db.query("select set_config('request.headers', $1, false)", [JSON.stringify({ "cf-connecting-ip": ip })]);
    await db.exec("set role anon");
    try {
      await db.query(sorgu, p);
      return "";
    } catch (e) {
      return String(e);
    } finally {
      await db.exec("reset role; select set_config('request.headers', '', false)");
    }
  };
  return {
    db, satir, anon,
    ayarla: (n: number, acik: boolean, { platform = "android", ip = "198.51.100.1" } = {}) =>
      anon(ip, "select public.pro_ilgi_ayarla($1, $2, $3)", [cihaz(n), platform, acik]),
    /** Dosyanın sonundaki sorgu: [[platform, kişi], ...] */
    sayi: async () => (await satir(SAYI)).map((r) => [r.platform, Number(r.kisi)]),
  };
}

Deno.test("Aç / kapat: aynı cihaz bir kez sayılır, kapatınca satır silinir; sayı sorgusu toplam ve platforma göre", async () => {
  const t = await kur();
  esit(await t.sayi(), [["toplam", 0]]);
  for (const [n, platform] of [[1, "android"], [1, "android"], [2, "android"], [3, "windows"]] as [number, string][]) {
    esit(await t.ayarla(n, true, { platform }), "");
  }
  esit(await t.sayi(), [["toplam", 3], ["android", 2], ["windows", 1]]);
  esit(await t.ayarla(1, false), "");
  esit(await t.ayarla(1, false), "", "olmayan satırı silmek hata değil");
  esit(await t.sayi(), [["toplam", 2], ["android", 1], ["windows", 1]]);
});

Deno.test("Yalnız cihaz, platform ve zaman saklanır; bilinmeyen platform ve boş kimlik yazılmaz", async () => {
  const t = await kur();
  esit((await t.satir("select column_name as ad from information_schema.columns where table_name = 'pro_ilgi' order by 1")).map((r) => r.ad),
    ["cihaz", "platform", "zaman"]);
  dogru((await t.ayarla(1, true, { platform: "ios" })).includes("pro_ilgi_platform_check"), "platform");
  dogru((await t.anon("198.51.100.1", "select public.pro_ilgi_ayarla(null, 'android', true)")).includes("null value"), "kimlik");
  esit(await t.sayi(), [["toplam", 0]]);
});

Deno.test("Tablo doğrudan okunamaz ve yazılamaz; işlev security definer, arama yolu boş, yalnız uygulamaya açık", async () => {
  const t = await kur();
  for (const s of ["select * from public.pro_ilgi", "delete from public.pro_ilgi",
    `insert into public.pro_ilgi (cihaz, platform) values ('${cihaz(1)}', 'android')`]) {
    dogru((await t.anon("198.51.100.1", s)).includes("permission denied"), s);
  }
  esit(await t.satir(`select c.relrowsecurity as rls, (select count(*)::int from pg_policies where tablename = 'pro_ilgi') as politika
    from pg_class c where c.oid = 'public.pro_ilgi'::regclass`), [{ rls: true, politika: 0 }]);
  esit(await t.satir(`select p.prosecdef as definer, p.proconfig as ayar, has_function_privilege('public', p.oid, 'execute') as herkes,
      has_function_privilege('anon', p.oid, 'execute') as anon, has_function_privilege('service_role', p.oid, 'execute') as servis
    from pg_proc p where p.proname = 'pro_ilgi_ayarla'`),
    [{ definer: true, ayar: ['search_path=""'], herkes: false, anon: true, servis: false }]);
});

Deno.test("Bir bağlantıdan günde 30 açma; kapatmada ve öteki bağlantılarda sınır yok", async () => {
  const t = await kur();
  for (let n = 1; n <= 30; n++) esit(await t.ayarla(n, true), "");
  dogru((await t.ayarla(31, true)).includes("gunluk_sinir"), "31. açma");
  esit(await t.ayarla(31, true, { ip: "198.51.100.2" }), "");
  for (let n = 1; n <= 31; n++) esit(await t.ayarla(n, false), "");
  esit(await t.sayi(), [["toplam", 0]]);
});

Deno.test("Verilerimi sil: yalnız o cihazın satırı gider; izinleri v7'deki gibi", async () => {
  const t = await kur();
  const izin = "select proacl::text as izin, prosecdef, proconfig from pg_proc where proname = 'fps_sil'";
  esit(await t.satir(izin), await (await kur([...ONCEKI, V7])).satir(izin));
  await t.ayarla(1, true);
  await t.ayarla(2, true);
  esit(await t.anon("198.51.100.1", "select public.fps_sil($1)", [cihaz(1)]), "");
  esit((await t.satir("select cihaz from public.pro_ilgi")).map((r) => r.cihaz), [cihaz(2)]);
});

Deno.test("Yeniden çalıştırılabilir: satırlar durur; v7 yoksa hiçbir şey değişmeden durur", async () => {
  const t = await kur();
  await t.ayarla(1, true);
  await t.db.exec(oku(V7));
  await t.db.exec(SQL);
  await t.db.exec(SQL);
  esit(await t.sayi(), [["toplam", 1], ["android", 1]]);
  await t.anon("198.51.100.1", "select public.fps_sil($1)", [cihaz(1)]);
  esit(await t.sayi(), [["toplam", 0]], "v7'den sonra v8 yeniden çalışınca silme yine tam");

  const eksik = await kur(ONCEKI);
  let hata = "";
  try { await eksik.db.exec(SQL); } catch (e) { hata = String(e); }
  dogru(hata.includes("v7"), hata);
  await eksik.db.exec("rollback");
  esit(await eksik.satir("select to_regclass('public.pro_ilgi')::text as t"), [{ t: null }]);
});
