// sunucu/parca_istegi.sql'i, canlıdaki öteki dosyalarla aynı sırada, bellekteki gerçek bir Postgres'te (PGlite) çalıştırıp
// dener; Supabase'e bağlanmaz. pg_cron ve pg_net yerine küçük taklitler konur.
// Kullanım (kaldirirmi-veri klasöründe; ilk çalıştırmada PGlite'ı npm'den indirir):
//   deno test --allow-read --allow-env --allow-net=registry.npmjs.org sunucu/parca_istegi_test.ts
import { PGlite } from "npm:@electric-sql/pglite@0.3.14";

const oku = (ad: string) => Deno.readTextFileSync(new URL("./" + ad, import.meta.url)).replace(/create extension[^;]*;/gi, "");
const ONCEKI = ["kurulum.sql", "guncelleme_v2_cozunurluk.sql", "guncelleme_v3_v4_ve_koruma.sql", "oyun_istegi_tetik.sql",
  "guncelleme_v5_laptop_dogrulama.sql", "gunluk_tetik.sql"];
const SQL = oku("parca_istegi.sql");
const KUYRUK = oku("parca_onay_kuyrugu.sql");
const ORNEK = JSON.parse(oku("parca_sade_ornek.json")) as { tur: string; metin: string; sade: string; laptop: boolean }[];

function esit(a: unknown, b: unknown, mesaj = "") {
  if (JSON.stringify(a) !== JSON.stringify(b)) throw new Error(`${mesaj} beklenen ${JSON.stringify(b)}, gelen ${JSON.stringify(a)}`);
}

const TAKLIT = `
  create role anon; create role authenticated; create role service_role;
  grant usage on schema public to anon, authenticated, service_role;
  alter default privileges in schema public grant execute on functions to anon, authenticated, service_role;
  alter default privileges in schema public grant all on tables to anon, authenticated, service_role;
  create schema extensions; create schema cron; create schema net;
  create table cron.job (jobid bigint generated always as identity primary key, jobname text unique, schedule text, command text);
  create function cron.schedule(a text, b text, c text) returns bigint language sql as $$
    insert into cron.job (jobname, schedule, command) values (a, b, c)
    on conflict (jobname) do update set schedule = excluded.schedule returning jobid $$;
  create function cron.unschedule(j bigint) returns boolean language sql as $$ delete from cron.job where jobid = j returning true $$;
  create table net.istek (id bigint generated always as identity, url text);
  create function net.http_post(url text, body jsonb default '{}', params jsonb default '{}', headers jsonb default '{}',
                                timeout_milliseconds int default 5000) returns bigint language sql as $$
    insert into net.istek (url) values (url) returning id $$;
`;
const A = "11111111-2222-4333-8444-555555555555";
const B = "aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee";

async function kur() {
  const db = new PGlite();
  await db.exec(TAKLIT);
  for (const ad of ONCEKI) await db.exec(oku(ad));
  await db.exec(`insert into public.oyun_istekleri (cihaz, metin) values ('${A}', 'eski istek');
                 update public.tetikler set son = now() - interval '2 hours'`);
  await db.exec(SQL);
  const satir = async (s: string, p: unknown[] = []) => (await db.query(s, p)).rows as Record<string, unknown>[];
  const bir = async (s: string, p: unknown[] = []) => Object.values((await satir(s, p))[0])[0];
  return {
    db, satir, bir,
    iste: (cihaz: string | null, tur: string | null, metin: string | null, alg: string | null = null) =>
      bir("select public.parca_iste($1, $2, $3, $4)", [cihaz, tur, metin, alg]),
    say: async (t = "parca_istekleri") => Number(await bir(`select count(*) from public.${t}`)),
    hata: async (s: string) => {
      try { await db.exec(s); } catch (e) { return String(e); }
      return "";
    },
  };
}

Deno.test("Sadeleştirme: arac/parca_istegi.py ile aynı örnekler aynı sonucu verir", async () => {
  const t = await kur();
  for (const x of ORNEK) {
    esit((await t.satir("select public.parca_sade($1, $2) as sade, public.parca_laptop_mu($2) as laptop", [x.tur, x.metin]))[0],
      { sade: x.sade, laptop: x.laptop }, x.metin);
  }
});

Deno.test("Parça adı süzgeci: gerçek model adları geçer; kişi adı, telefon, kimlik no ve cümle geçmez", async () => {
  const t = await kur();
  const bak = async (tur: string, metin: string) => await t.bir("select public.parca_adi(public.parca_sade($1, $2))", [tur, metin]) !== "";
  for (const x of [["cpu", "AMD A10-5800K"], ["cpu", "AMD PRO A12-9800E"], ["cpu", "i5-13500H"], ["cpu", "AMD Ryzen AI 9 HX PRO 370"],
    ["cpu", "AMD Ryzen AI Max+ 395"], ["cpu", "Core 2 Solo SU3300"], ["cpu", "Athlon 64 3200+"], ["cpu", "Core 2 Quad Q9550"],
    ["cpu", "ryzn 5 5600"], ["gpu", "GTX Titan Black"], ["gpu", "ATI Mobility Radeon HD 5470"], ["gpu", "Intel Iris Xe"], ["gpu", "m330"]]) {
    esit(await bak(x[0], x[1]), true, x[1]);
  }
  for (const x of ["Fatih123", "ahmet yılmaz 42", "0532 123 45 67", "05321234567", "12345678901", "a@b.com", "ankara çankaya 5. sokak no 12",
    "kartımı bulamadım 2 gündür", "merhaba", ""]) {
    esit([await bak("gpu", x), await bak("cpu", x)], [false, false], x);
  }
});

Deno.test("Yanıtlar oyun_iste ile aynı: geçerli istek true, geçersiz metin / tür / cihaz false", async () => {
  const t = await kur();
  esit(await t.iste(A, "gpu", "  GeForce   GT 420 ", "NVIDIA GeForce GT 420"), true);
  esit(await t.satir("select tur, metin, sade, alg_sade, durum from public.parca_istekleri"),
    [{ tur: "gpu", metin: "GeForce GT 420", sade: "gt420", alg_sade: "gt420", durum: "bekliyor" }]);
  for (const [c, tur, m] of [[A, "gpu", "x"], [A, "gpu", "x".repeat(81)], [A, "gpu", null], [A, "ram", "gt 420"], [A, null, "gt 420"],
    ["cihaz", "gpu", "gt 420"], [null, "gpu", "gt 420"], ["", "gpu", "gt 420"]] as const) {
    esit(await t.iste(c, tur, m), false, `${c} ${tur} ${m}`);
  }
  esit(await t.say(), 1);
});

Deno.test("Aynı isteğin tekrarı satır eklemez; cihaz günde en çok 10, IP günde en çok 30 istek", async () => {
  const t = await kur();
  esit([await t.iste(A, "gpu", "GT 420"), await t.iste(A, "gpu", "gt 420"), await t.iste(A, "cpu", "gt 420")], [true, true, true]);
  esit(await t.say(), 2, "aynı metin öteki türde ayrı istek");
  for (let i = 0; i < 8; i++) esit(await t.iste(A, "gpu", `kart ${i}00`), true);
  esit(await t.iste(A, "gpu", "onbirinci"), false, "günlük sınır");
  esit(await t.iste(B, "gpu", "gt 420"), true, "başka cihaz");
  await t.db.exec(`update public.parca_istekleri set olusturma = now() - interval '8 days'`);
  esit([await t.iste(A, "gpu", "gt 420"), await t.say()], [true, 12], "7 günden sonra yeniden sayılır");
  await t.db.exec(`select set_config('request.headers', '{"cf-connecting-ip":"203.0.113.9"}', false)`);
  const y = [];
  for (let i = 0; i < 31; i++) y.push(await t.iste(`11111111-2222-4333-8444-5555555550${String(i).padStart(2, "0")}`, "gpu", "gt 430"));
  esit([y.filter((x) => x).length, y[30]], [30, false]);
});

Deno.test("Uygulama (anon) tabloyu okuyamaz, yazamaz; yalnız izinli işlevleri çağırır", async () => {
  const t = await kur();
  await t.db.exec("set role anon");
  for (const s of ["select * from public.parca_istekleri", "delete from public.parca_istekleri",
    `insert into public.parca_istekleri (cihaz, tur, metin) values ('${A}', 'gpu', 'gt 420')`,
    "update public.parca_istekleri set durum = 'listede'", "select public.oyun_istegi_tetik_al()"]) {
    if (!(await t.hata(s)).includes("permission denied")) throw new Error("izin verildi: " + s);
  }
  esit(await t.iste(A, "gpu", "gt 420"), true);
  esit((await t.satir("select * from public.parca_istekleri_ozeti(30)")).length, 1);
  await t.db.exec("reset role");
  esit(await t.bir("select relrowsecurity from pg_class where relname = 'parca_istekleri'"), true);
});

Deno.test("Özet yalnız sadeleştirilmiş parça adı ve kişi sayısı verir; parça adına benzemeyen metin hiç çıkmaz", async () => {
  const t = await kur();
  await t.iste(A, "gpu", "NVIDIA GeForce GT 420");
  await t.iste(B, "gpu", "gt420");
  await t.iste(A, "gpu", "adım Ahmet Yılmaz 05321234567");
  await t.iste(A, "gpu", "ekran kartım yok", "AMD Radeon R5 M330");
  await t.iste(A, "gpu", "'; drop table public.parca_istekleri; --");
  await t.iste(B, "cpu", "a@b.com i5 750");
  await t.iste(B, "gpu", "titan z");
  esit(await t.satir("select * from public.parca_istekleri_ozeti(30) order by tur, sade"), [
    { tur: "gpu", sade: "", laptop: false, alg_sade: "r5m330", alg_laptop: false, kisi: 1 },
    { tur: "gpu", sade: "gt420", laptop: false, alg_sade: "", alg_laptop: false, kisi: 2 },
    { tur: "gpu", sade: "titanz", laptop: false, alg_sade: "", alg_laptop: false, kisi: 1 },
  ]);
  esit(await t.say(), 7);
});

Deno.test("Sonuç yazma ve onay kuyruğu: tür, sadeleştirilmiş ad, kişi sayısı", async () => {
  const t = await kur();
  await t.iste(A, "gpu", "gt 430"); await t.iste(B, "gpu", "GeForce GT 430"); await t.iste(A, "gpu", "gt 420");
  await t.iste(A, "gpu", "adım Ahmet Yılmaz");
  const s = (sade: string, sonuc: string) => ({ tur: "gpu", sade, laptop: false, alg_sade: "", alg_laptop: false, sonuc });
  await t.db.exec("set role anon");
  esit(await t.bir("select public.parca_sonuc_yaz($1::jsonb)", [JSON.stringify([s("gt430", "kuyrukta"), s("gt420", "eklendi"),
    s("gt430", "silindi"), { tur: 5 }, "x"])]), 3, "yalnız geçerli sonuçlar");
  esit(await t.bir("select public.parca_sonuc_yaz('{}'::jsonb)"), 0);
  esit(await t.bir("select public.parca_sonuc_yaz(null)"), 0);
  await t.db.exec("reset role");
  const kuyruk = await t.satir(KUYRUK);
  esit(kuyruk.map((x) => Object.values(x).map(String)), [["gpu", "gt430", "2"], ["gpu", "(ad okunamadı)", "1"]]);
  const once = await t.say();
  await t.satir(KUYRUK);
  esit(await t.say(), once);
  if (/\b(insert|update|delete|drop|alter|create|cihaz|metin)\b/i.test(KUYRUK.replace(/--[^\n]*/g, "").replace("distinct cihaz", ""))) {
    throw new Error("kuyruk sorgusu yalnız okumalı, kişisel alan göstermemeli");
  }
});

Deno.test("Parça isteği de 30 dakikalık sıraya girer ve aynı Edge Function'ı çağırır", async () => {
  const t = await kur();
  await t.db.exec("update public.oyun_istekleri set olusturma = now() - interval '3 days'; delete from net.istek");
  esit(await t.bir("select public.oyun_istegi_tetik_al()"), false, "yeni istek yok");
  await t.iste(A, "gpu", "gt 420");
  esit(await t.satir("select url from net.istek"), [{ url: "https://esripzpafrwdqnhotfaq.supabase.co/functions/v1/oyun-istegi" }]);
  esit([await t.bir("select public.oyun_istegi_tetik_al()"), await t.bir("select public.oyun_istegi_tetik_al()")], [true, false]);
  await t.iste(A, "gpu", "gt 430");
  esit(Number(await t.bir("select count(*) from net.istek")), 1, "30 dakika dolmadan çağrılmaz");
  // Oyun isteği tetiği eskisi gibi
  await t.db.exec("delete from public.parca_istekleri; update public.tetikler set son = now() - interval '31 minutes' where ad = 'oyun_istegi'");
  esit(await t.bir("select public.oyun_istegi_tetik_al()"), false);
  await t.bir("select public.oyun_iste($1, 'yeni oyun')", [B]);
  esit(await t.bir("select public.oyun_istegi_tetik_al()"), true);
});

const ADRES = "https://esripzpafrwdqnhotfaq.supabase.co/functions/v1/oyun-istegi";

/** Bekleyen istek kontrolü: kontrol = pg_cron'daki komutun kendisi; al = Edge Function'ın sırayı alması; gecsin = zaman */
async function kontrolKur() {
  const t = await kur();
  await t.db.exec("delete from public.oyun_istekleri; delete from net.istek");
  const komut = String(await t.bir("select command from cron.job where jobname = 'istek-kontrol'"));
  return {
    ...t,
    kontrol: () => t.db.exec(komut),
    al: () => t.bir("select public.oyun_istegi_tetik_al()"),
    cagri: async () => (await t.satir("select url from net.istek order by id")).map((x) => x.url),
    gecsin: (dk: number) => t.db.exec(`update public.tetikler set son = son - interval '${dk} minutes' where ad = 'oyun_istegi';
      update public.oyun_istekleri set olusturma = olusturma - interval '${dk} minutes';
      update public.parca_istekleri set olusturma = olusturma - interval '${dk} minutes'`),
  };
}

for (const [ad, iste] of [
  ["oyun", (t) => t.bir("select public.oyun_iste($1, 'bekleyen oyun')", [B])],
  ["parça", (t) => t.iste(B, "gpu", "gt 430")],
] as [string, (t: Awaited<ReturnType<typeof kontrolKur>>) => Promise<unknown>][]) {
  Deno.test(`Bekleyen istek kontrolü: bekleme sırasında gelen ${ad} isteği 30 dakika dolunca bir kez tetiklenir`, async () => {
    const t = await kontrolKur();
    await t.db.exec("update public.tetikler set son = now() where ad = 'oyun_istegi'");   // az önce başka istek işlendi
    await t.gecsin(1);
    esit([await iste(t), await t.cagri()], [true, []], "bekleme sırasında çağrı yok");
    await t.kontrol();
    await t.gecsin(28);
    await t.kontrol();
    esit(await t.cagri(), [], "29. dakika");
    await t.gecsin(1);
    const son = await t.bir("select son from public.tetikler where ad = 'oyun_istegi'");
    await t.kontrol();
    esit(await t.cagri(), [ADRES], "30. dakika");
    esit(await t.bir("select son from public.tetikler where ad = 'oyun_istegi'"), son, "sırayı kontrol almaz");
    esit(await t.al(), true, "sıra Edge Function'a kalır");
    for (const dk of [0, 5, 31, 60, 24 * 60]) {
      await t.gecsin(dk);
      await t.kontrol();
    }
    esit((await t.cagri()).length, 1, "işlenmiş istek yeniden tetiklemez");
  });
}

Deno.test("Bekleyen istek kontrolü: istek yoksa ya da 24 saatten eskiyse hiç çağrı yapılmaz", async () => {
  const t = await kontrolKur();
  for (const dk of [0, 31, 3000]) {
    await t.gecsin(dk);
    await t.kontrol();
  }
  await t.db.exec(`update public.tetikler set son = '-infinity' where ad = 'oyun_istegi'`);
  await t.kontrol();
  esit(await t.cagri(), [], "hiç istek yok");
  await t.db.exec(`insert into public.oyun_istekleri (cihaz, metin) values ('${A}', 'eski oyun');
    insert into public.parca_istekleri (cihaz, tur, metin) values ('${A}', 'gpu', 'gt 430'); delete from net.istek`);
  await t.gecsin(24 * 60 + 1);
  await t.kontrol();
  esit(await t.cagri(), [], "24 saatten eski");
});

Deno.test("Bekleyen istek kontrolü: GitHub'a gönderilemezse sonraki kontrolde yeniden denenir", async () => {
  const t = await kontrolKur();
  await t.iste(A, "gpu", "gt 420");   // tetikleyici hemen çağırır (1)
  esit(await t.al(), true);
  await t.db.exec("select public.oyun_istegi_tetik_birak()");
  await t.gecsin(5);
  await t.kontrol();
  esit([(await t.cagri()).length, await t.al()], [2, true]);
});

Deno.test("Bekleyen istek kontrolü: tek cron işi, günlük işler aynı; dışarıdan çağrılamaz, hata işi düşürmez", async () => {
  const t = await kontrolKur();
  const isler = () => t.satir("select jobname, schedule, command from cron.job order by jobname");
  const beklenen = [
    { jobname: "gunluk-aksam", schedule: "0 16 * * *", command: "select public.gunluk_tetikle()" },
    { jobname: "gunluk-ogle", schedule: "1 8 * * *", command: "select public.gunluk_tetikle()" },
    { jobname: "istek-kontrol", schedule: "*/5 * * * *", command: "select public.istek_bekleyen_tetikle()" },
  ];
  esit(await isler(), beklenen);
  await t.db.exec(SQL);
  await t.db.exec(SQL);
  esit(await isler(), beklenen, "yeniden çalışınca");
  for (const rol of ["anon", "authenticated", "service_role"]) {
    await t.db.exec(`set role ${rol}`);
    if (!(await t.hata("select public.istek_bekleyen_tetikle()")).includes("permission denied")) throw new Error("izin verildi: " + rol);
    await t.db.exec("reset role");
  }
  esit(await t.satir(`select prosecdef, proconfig from pg_proc where proname = 'istek_bekleyen_tetikle'`),
    [{ prosecdef: true, proconfig: ['search_path=""'] }]);
  await t.iste(A, "gpu", "gt 420");
  await t.db.exec("drop function net.http_post");
  await t.kontrol();
});

Deno.test("Verilerimi sil; betikler yeniden çalıştırılınca da silme, sıra ve veriler bozulmaz", async () => {
  const t = await kur();
  await t.iste(A, "gpu", "gt 420"); await t.iste(B, "gpu", "gt 430");
  await t.db.exec(SQL);
  esit([await t.say(), await t.say("oyun_istekleri")], [2, 1]);
  for (const ad of [...ONCEKI]) await t.db.exec(oku(ad));   // eski dosyalar sonradan yeniden çalışsa da
  await t.db.exec("update public.oyun_istekleri set olusturma = now() - interval '3 days'; update public.tetikler set son = now() - interval '2 hours'");
  esit(await t.bir("select public.oyun_istegi_tetik_al()"), true);
  await t.db.exec(`set role anon; select public.fps_sil('${A}'); reset role`);
  esit(await t.satir("select sade from public.parca_istekleri"), [{ sade: "gt430" }]);
  esit(await t.say("oyun_istekleri"), 0);
});
