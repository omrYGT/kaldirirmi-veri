// sunucu/gunluk_tetik.sql'i bellekteki gerçek bir Postgres'te (PGlite) çalıştırıp dener; Supabase'e bağlanmaz.
// pg_cron ve pg_net burada yok: yerlerine aynı adlı küçük taklitler konur (iş listesi ve gönderilen istekler tabloda).
// Kullanım (kaldirirmi-veri klasöründe; ilk çalıştırmada PGlite'ı npm'den indirir):
//   deno test --allow-read --allow-env --allow-net=registry.npmjs.org sunucu/gunluk_tetik_test.ts
import { PGlite } from "npm:@electric-sql/pglite@0.3.14";

const SQL = await Deno.readTextFile(new URL("./gunluk_tetik.sql", import.meta.url));
const ESKI = await Deno.readTextFile(new URL("./oyun_istegi_tetik.sql", import.meta.url));

function esit(a: unknown, b: unknown, mesaj = "") {
  if (JSON.stringify(a) !== JSON.stringify(b)) throw new Error(`${mesaj} beklenen ${JSON.stringify(b)}, gelen ${JSON.stringify(a)}`);
}

const TAKLIT = `
  create role anon; create role authenticated; create role service_role;
  alter default privileges in schema public grant execute on functions to anon, authenticated, service_role;
  alter default privileges in schema public grant all on tables to anon, authenticated, service_role;
  create schema extensions; create schema cron; create schema net;
  create table cron.job (jobid bigint generated always as identity primary key, jobname text unique, schedule text, command text);
  create function cron.schedule(a text, b text, c text) returns bigint language sql as $$
    insert into cron.job (jobname, schedule, command) values (a, b, c)
    on conflict (jobname) do update set schedule = excluded.schedule, command = excluded.command returning jobid $$;
  create function cron.unschedule(j bigint) returns boolean language sql as $$
    delete from cron.job where jobid = j returning true $$;
  create table net.istek (id bigint generated always as identity, url text, body jsonb, headers jsonb);
  create function net.http_post(url text, body jsonb default '{}', params jsonb default '{}', headers jsonb default '{}',
                                timeout_milliseconds int default 5000) returns bigint language sql as $$
    insert into net.istek (url, body, headers) values (url, body, headers) returning id $$;
  create table public.oyun_istekleri (id int, olusturma timestamptz);
`;
const eklentisiz = (s: string) => s.replace(/create extension[^;]*;/gi, "");

async function kur() {
  const db = new PGlite();
  await db.exec(TAKLIT);
  await db.exec(eklentisiz(ESKI));   // canlıda tetikler tablosu bu dosyayla kuruldu
  await db.exec(eklentisiz(SQL));
  const bir = async (s: string) => Object.values((await db.query(s)).rows[0] as Record<string, unknown>)[0];
  return {
    db,
    bir,
    al: () => bir("select public.gunluk_tetik_al()"),
    istek: async () => Number(await bir("select count(*) from net.istek")),
    tekrarVar: async () => Number(await bir("select count(*) from cron.job where jobname = 'gunluk-tekrar'")),
    gecsin: (dk: number) => db.exec(`update public.tetikler set izin = izin - interval '${dk} minutes' where ad = 'gunluk'`),
  };
}

Deno.test("İki kalıcı iş, doğru saatler; SQL yeniden çalışınca çoğalmaz ve açık durum bozulmaz", async () => {
  const { db } = await kur();
  const isler = async () => (await db.query("select jobname, schedule, command from cron.job order by schedule desc")).rows;
  const beklenen = [
    { jobname: "gunluk-ogle", schedule: "1 8 * * *", command: "select public.gunluk_tetikle()" },
    { jobname: "gunluk-aksam", schedule: "0 16 * * *", command: "select public.gunluk_tetikle()" },
  ];
  esit(await isler(), beklenen);
  await db.exec(eklentisiz(SQL));
  await db.exec(eklentisiz(SQL));
  esit(await isler(), beklenen);
  await db.exec(eklentisiz(ESKI));   // eski dosya sonradan çalışsa da sorun olmaz
  esit((await db.query("select ad from public.tetikler order by ad")).rows, [{ ad: "gunluk" }, { ad: "oyun_istegi" }]);
});

Deno.test("Kurulumdan sonra izin kapalı; tetikle bir kez kullanılan izin açar ve fonksiyonu çağırır", async () => {
  const t = await kur();
  esit(await t.al(), false, "tetik gelmeden izin yok");
  await t.db.exec("select public.gunluk_tetikle()");
  esit((await t.db.query("select url, body, headers from net.istek")).rows, [{
    url: "https://esripzpafrwdqnhotfaq.supabase.co/functions/v1/gunluk-tetik", body: {},
    headers: { "Content-Type": "application/json" },
  }]);
  esit([await t.al(), await t.al()], [true, false], "ikinci çağrı izin alamaz");
});

Deno.test("10 dakikadan eski izin geçersiz", async () => {
  const t = await kur();
  await t.db.exec("select public.gunluk_tetikle()");
  await t.gecsin(9);
  await t.db.exec("begin");
  esit(await t.al(), true, "9 dakika");
  await t.db.exec("rollback");
  await t.gecsin(2);
  esit(await t.al(), false, "11 dakika");
});

Deno.test("Başarılıysa yeniden denenmez; geçici iş kalkar", async () => {
  const t = await kur();
  await t.db.exec("select public.gunluk_tetikle()");
  esit([await t.al(), await t.tekrarVar()], [true, 1]);
  await t.db.exec("select public.gunluk_tekrar()");
  esit([await t.istek(), await t.tekrarVar(), await t.al()], [1, 0, false]);
});

Deno.test("GitHub'a gönderilemezse izin geri verilir, iki kez daha denenir, sonra durur", async () => {
  const t = await kur();
  await t.db.exec("select public.gunluk_tetikle()");
  esit(await t.al(), true);
  await t.db.exec("select public.gunluk_tetik_birak()");
  await t.gecsin(5);
  await t.db.exec("select public.gunluk_tekrar()");            // +5 dk
  esit([await t.istek(), await t.tekrarVar(), await t.al()], [2, 1, true]);
  await t.db.exec("select public.gunluk_tetik_birak()");
  await t.gecsin(5);
  await t.db.exec("select public.gunluk_tekrar()");            // +10 dk: son deneme
  esit([await t.istek(), await t.tekrarVar(), await t.al()], [3, 0, true]);
  await t.db.exec("select public.gunluk_tetik_birak()");
  await t.db.exec("select public.gunluk_tekrar()");            // elle çağrılsa da dördüncü deneme yok
  esit(await t.istek(), 3);
});

Deno.test("Fonksiyona hiç ulaşılamadıysa (izin kullanılmadı) da yeniden denenir; ikincisi başarılıysa durur", async () => {
  const t = await kur();
  await t.db.exec("select public.gunluk_tetikle()");
  await t.gecsin(5);
  await t.db.exec("select public.gunluk_tekrar()");
  esit([await t.istek(), await t.al()], [2, true]);
  await t.db.exec("select public.gunluk_tekrar()");
  esit([await t.istek(), await t.tekrarVar()], [2, 0]);
});

Deno.test("Geri verilen iznin süresi uzamaz", async () => {
  const t = await kur();
  await t.db.exec("select public.gunluk_tetikle()");
  await t.gecsin(9);
  esit(await t.al(), true);
  await t.db.exec("select public.gunluk_tetik_birak()");
  await t.gecsin(2);
  esit(await t.al(), false);
});

Deno.test("Yeniden deneme saatleri: 5 ve 10 dakika sonrası (UTC); saat ve gün dönümünde de doğru", async () => {
  const t = await kur();
  const plan = (z: string) => t.bir(`select public.gunluk_tekrar_plani('${z}'::timestamptz)`);
  esit(await plan("2026-12-22 08:01:00+00"), "6,11 8,8 * * *");
  esit(await plan("2026-12-22 19:00:00+03"), "5,10 16,16 * * *");
  esit(await plan("2026-12-22 08:53:20+00"), "58,3 8,9 * * *");
  esit(await plan("2026-12-22 23:57:00+00"), "2,7 0,0 * * *");
  await t.db.exec("select public.gunluk_tetikle()");
  esit((await t.db.query("select schedule = public.gunluk_tekrar_plani(now()) or schedule = public.gunluk_tekrar_plani(now() - interval '1 minute') as d, command from cron.job where jobname = 'gunluk-tekrar'")).rows,
    [{ d: true, command: "select public.gunluk_tekrar()" }]);
});

Deno.test("Yetkiler: al / birak yalnız service_role; diğerleri hiçbir uygulama rolüne açık değil; tablo kapalı", async () => {
  const t = await kur();
  const yetki = async (rol: string, f: string) => await t.bir(`select has_function_privilege('${rol}', 'public.${f}', 'execute')`);
  for (const f of ["gunluk_tetik_al()", "gunluk_tetik_birak()"]) {
    esit([await yetki("anon", f), await yetki("authenticated", f), await yetki("service_role", f)], [false, false, true], f);
  }
  for (const f of ["gunluk_tetikle()", "gunluk_tekrar()", "gunluk_tetik_gonder()", "gunluk_tekrar_plani(timestamptz)"]) {
    esit([await yetki("anon", f), await yetki("authenticated", f), await yetki("service_role", f)], [false, false, false], f);
  }
  const sayi = await t.bir("select count(*)::int from pg_proc where pronamespace = 'public'::regnamespace and proname like 'gunluk%'");
  esit(sayi, 6, "yukarıda sınanmayan fonksiyon kalmamalı");
  esit(await t.bir("select has_table_privilege('anon', 'public.tetikler', 'select') or has_table_privilege('authenticated', 'public.tetikler', 'update')"), false);
});

Deno.test("Oyun isteği tetiği etkilenmez", async () => {
  const t = await kur();
  await t.db.exec("select public.gunluk_tetikle()");
  await t.al();
  esit(await t.bir("select son = '-infinity' from public.tetikler where ad = 'oyun_istegi'"), true);
  await t.db.exec("insert into public.oyun_istekleri values (1, now())");
  esit(await t.bir("select public.oyun_istegi_tetik_al()"), true);
});
