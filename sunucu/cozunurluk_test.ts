// sunucu/guncelleme_v6_cozunurluk.sql'i, canlıdaki öteki dosyalarla aynı sırada, bellekteki gerçek bir Postgres'te (PGlite)
// çalıştırıp dener; Supabase'e bağlanmaz.
// Kullanım (kaldirirmi-veri klasöründe; ilk çalıştırmada PGlite'ı npm'den indirir):
//   deno test --allow-read --allow-env --allow-net=registry.npmjs.org sunucu/cozunurluk_test.ts
import { PGlite } from "npm:@electric-sql/pglite@0.3.14";

const oku = (ad: string) => Deno.readTextFileSync(new URL("./" + ad, import.meta.url));
const ONCEKI = ["kurulum.sql", "guncelleme_v2_cozunurluk.sql", "guncelleme_v3_v4_ve_koruma.sql",
  "guncelleme_v5_laptop_dogrulama.sql"];
const SQL = oku("guncelleme_v6_cozunurluk.sql");
const KONTROL = SQL.match(/\/\* KONTROL\r?\n([\s\S]*?)\*\//)![1];
const ESKILER = ["fps_ozeti4", "fps_ozeti3", "fps_ozeti2", "fps_ozeti"];
const BILDIR = "fps_bildirimleri_cozunurluk_check", OY = "tahmin_oylari_cozunurluk_check";

function esit(a: unknown, b: unknown, mesaj = "") {
  if (JSON.stringify(a) !== JSON.stringify(b)) throw new Error(`${mesaj} beklenen ${JSON.stringify(b)}, gelen ${JSON.stringify(a)}`);
}
function dogru(x: boolean, mesaj: string) {
  if (!x) throw new Error(mesaj);
}

// Supabase'in rolleri ve varsayılan izinleri: yeni fonksiyon üç role de kendiliğinden açılır
const TAKLIT = `
  create role anon; create role authenticated; create role service_role; create role baska;
  grant usage on schema public to anon, authenticated, service_role, baska;
  alter default privileges in schema public grant execute on functions to anon, authenticated, service_role;
  alter default privileges in schema public grant all on tables to anon, authenticated, service_role;
`;
const cihaz = (n: number) => `00000000-0000-4000-8000-${String(n).padStart(12, "0")}`;

async function kur(v6 = true) {
  const db = new PGlite();
  await db.exec(TAKLIT);
  for (const ad of ONCEKI) await db.exec(oku(ad));
  const satir = async (s: string, p: unknown[] = []) => (await db.query(s, p)).rows as Record<string, unknown>[];
  const t = {
    db, satir,
    hata: async (s: string) => {
      try { await db.exec(s); } catch (e) { return String(e); }
      return "";
    },
    /** Uygulama gibi, anon rolüyle fps_bildir4 */
    bildir: async (n: number, fps: number, coz: number, ek: { gpu?: string; harita?: string; dlss5?: boolean; oyun?: number } = {}) => {
      await db.exec("set role anon");
      try {
        await db.query("select public.fps_bildir4($1,$2,$3,null,'AMD Ryzen 5 5600',16::smallint,'yuksek','kapali',$4,'0.12.3',$5,$6,$7)",
          [cihaz(n), ek.oyun ?? 730, ek.gpu ?? "RTX 3060 12GB", fps, coz, ek.harita ?? "", ek.dlss5 ?? false]);
        return "";
      } catch (e) {
        return String(e);
      } finally {
        await db.exec("reset role");
      }
    },
    ozet: async (ad: string, rol = "anon", oyun = 730) => {
      await db.exec(`set role ${rol}`);
      try {
        return (await satir(`select * from public.${ad}($1)`, [oyun])).map((r) => JSON.stringify(r)).sort();
      } finally {
        await db.exec("reset role");
      }
    },
    izinler: async (ad: string) =>
      (await satir(`select coalesce(r.rolname, 'PUBLIC') as rol from pg_proc p cross join lateral aclexplode(p.proacl) a
                    left join pg_roles r on r.oid = a.grantee where p.oid = $1::regprocedure order by 1`, [`public.${ad}(integer)`]))
        .map((r) => r.rol),
    kisit: async (ad: string) =>
      (await satir("select pg_get_constraintdef(oid) as d, convalidated as v from pg_constraint where conname = $1", [ad]))[0],
  };
  // Eski sürümlerin bildirimleri: 1080p ve 1440p, haritalı / haritasız, DLSS 5'li, kardeş kart, 2 kişilik (yetersiz) grup
  for (let n = 1; n <= 4; n++) {
    for (const coz of [1080, 1440]) {
      esit(await t.bildir(n, coz === 1080 ? 90 + n : 60 + n, coz), "");
      esit(await t.bildir(n, 80 + n, coz, { harita: "mirage" }), "");
      esit(await t.bildir(n, 50 + n, coz, { dlss5: true }), "");
    }
    esit(await t.bildir(n + 10, 70 + n, 1080, { gpu: "RTX 3060 8GB" }), "");
    if (n < 3) esit(await t.bildir(n + 20, 40, 1080, { gpu: "GTX 1650" }), "");
  }
  if (v6) await db.exec(SQL);
  return t;
}

Deno.test("Bugünkü sorun: v6'dan önce 4K bildirimi eski özetlere giriyor, 720p reddediliyor", async () => {
  const t = await kur(false);
  for (let n = 1; n <= 3; n++) esit(await t.bildir(n, 30, 2160), "");
  dogru((await t.ozet("fps_ozeti4")).some((s) => s.includes('"cozunurluk":2160')), "4K satırı bekleniyordu");
  dogru((await t.bildir(1, 100, 720)).includes(BILDIR), "720p reddedilmeliydi");
});

Deno.test("Eski özetlerin bugünkü çıktıları ve izinleri değişmez", async () => {
  const once = await kur(false), sonra = await kur();
  for (const ad of [...ESKILER]) {
    const a = await once.ozet(ad);
    dogru(a.length > 0, `${ad} boş`);
    esit(await sonra.ozet(ad), a, ad);
    esit(await sonra.izinler(ad), await once.izinler(ad), ad);
  }
  esit(await sonra.satir("select * from public.kalibrasyon_ozeti(3) order by gpu, harita"),
    await once.satir("select * from public.kalibrasyon_ozeti(3) order by gpu, harita"));
  esit(await sonra.ozet("fps_ozeti5"), await once.ozet("fps_ozeti4"), "yeni çözünürlük yokken fps_ozeti5");
});

Deno.test("Yeni çözünürlükler yalnız fps_ozeti5'te; eski özetler ve kalibrasyon etkilenmez", async () => {
  const t = await kur();
  const once = await Promise.all(ESKILER.map((ad) => t.ozet(ad)));
  const kalOnce = await t.satir("select * from public.kalibrasyon_ozeti(3) order by gpu, harita");
  for (const coz of [720, 900, 2160]) for (let n = 1; n <= 3; n++) esit(await t.bildir(n, 1 + coz % 1000, coz), "", `${coz}`);
  esit(await Promise.all(ESKILER.map((ad) => t.ozet(ad))), once);
  esit(await t.satir("select * from public.kalibrasyon_ozeti(3) order by gpu, harita"), kalOnce);
  const yeni = (await t.ozet("fps_ozeti5")).map((s) => JSON.parse(s));
  esit([...new Set(yeni.map((r) => r.cozunurluk))].sort((a, b) => a - b), [720, 900, 1080, 1440, 2160]);
  const dort = yeni.find((r) => r.cozunurluk === 2160)!;
  esit([dort.gpu, dort.fps_ortanca, dort.cihaz_sayisi, dort.harita, dort.dlss5], ["RTX 3060 12GB", 161, 3, "", false]);
});

Deno.test("Kısıt: beş çözünürlük kabul, ötekiler red; ikisi de doğrulanmış", async () => {
  const t = await kur();
  for (const coz of [720, 900, 1080, 1440, 2160]) esit(await t.bildir(50, 60, coz), "", `${coz}`);
  for (const coz of [0, 768, 1200, 4320]) dogru((await t.bildir(51, 60, coz)).includes(BILDIR), `${coz} reddedilmeliydi`);
  for (const ad of [BILDIR, OY]) esit((await t.kisit(ad)).v, true, ad);
  await t.db.exec("set role anon");
  for (const coz of [720, 900, 2160]) {
    await t.db.query("select public.tahmin_oyla($1,730,'RTX 3060','AMD Ryzen 5 5600',16::smallint,'yuksek',$2,60::smallint,0::smallint,'0.12.3')",
      [cihaz(60), coz]);
  }
  await t.db.exec("reset role");
});

Deno.test("fps_ozeti5 izinleri fps_ozeti4 ile aynı; PUBLIC ve başka rol çağıramaz", async () => {
  const t = await kur();
  esit(await t.izinler("fps_ozeti5"), await t.izinler("fps_ozeti4"));
  esit((await t.izinler("fps_ozeti5")).includes("PUBLIC"), false);
  dogru((await t.ozet("fps_ozeti5", "anon")).length > 0, "anon okuyabilmeli");
  let red = "";
  try { await t.ozet("fps_ozeti5", "baska"); } catch (e) { red = String(e); }
  dogru(red.includes("permission denied"), `başka rol: ${red}`);
  const ayar = await t.satir(`select prosecdef, proconfig, provolatile, pg_get_function_result(oid) as r, pg_get_function_arguments(oid) as a
    from pg_proc where proname in ('fps_ozeti4', 'fps_ozeti5')`);
  esit(ayar[0], ayar[1]);
});

Deno.test("fps_ozeti4'ün izni daralmışsa fps_ozeti5 de dar; anon yoksa hiçbir şey değişmez", async () => {
  const dar = await kur(false);
  await dar.db.exec("revoke execute on function public.fps_ozeti4(integer) from service_role");
  await dar.db.exec(SQL);
  esit(await dar.izinler("fps_ozeti5"), await dar.izinler("fps_ozeti4"));
  esit((await dar.izinler("fps_ozeti5")).includes("service_role"), false);

  const yok = await kur(false);
  const once = await yok.kisit(BILDIR);
  await yok.db.exec("revoke execute on function public.fps_ozeti4(integer) from anon");
  dogru((await yok.hata(SQL)).includes("anon izni"), "hata bekleniyordu");
  await yok.hata("rollback");
  esit(await yok.kisit(BILDIR), once);
  esit((await yok.satir("select to_regprocedure('public.fps_ozeti5(integer)')::text as f"))[0].f, null);
});

Deno.test("İkinci ve üçüncü çalıştırma hata vermez, sonuç aynı", async () => {
  const t = await kur();
  for (let n = 1; n <= 3; n++) await t.bildir(n, 30, 2160);
  const hal = async () => [await t.ozet("fps_ozeti5"), await t.ozet("fps_ozeti4"), await t.izinler("fps_ozeti5"), await t.kisit(BILDIR), await t.kisit(OY)];
  const once = await hal();
  await t.db.exec(SQL);
  await t.db.exec(SQL);
  esit(await hal(), once);
});

Deno.test("Kontrol sorgusu: v6'dan sonra hepsi TAMAM, önce HATA; yazma içermez", async () => {
  dogru(!/\b(insert|update|delete|alter|create|drop|grant|revoke)\b/i.test(KONTROL), "yalnız okumalı");
  const t = await kur();
  for (let n = 1; n <= 3; n++) await t.bildir(n, 30, 2160);
  const r = await t.satir(KONTROL);
  esit(r.map((x) => [x.kontrol, x.ad, x.durum]), [
    ["1 kisit", "fps_bildirimleri." + BILDIR, "TAMAM"], ["1 kisit", "tahmin_oylari." + OY, "TAMAM"],
    ...["fps_ozeti2", "fps_ozeti3", "fps_ozeti4", "fps_ozeti5"].map((ad) => ["2 izin", ad, "TAMAM"]),
    ...["fps_ozeti2", "fps_ozeti3", "fps_ozeti4"].map((ad) => ["3 suzgec", ad, "TAMAM"]),
  ], JSON.stringify(r));
  const eski = await kur(false);
  await eski.db.exec("create function public.fps_ozeti5(integer) returns int language sql as 'select 1'");
  const e = await eski.satir(KONTROL);
  dogru(e.filter((x) => x.durum === "HATA").length >= 6, JSON.stringify(e));
});
