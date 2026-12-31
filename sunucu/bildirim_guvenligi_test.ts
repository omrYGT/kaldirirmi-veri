// sunucu/guncelleme_v7_bildirim_guvenligi.sql'i, canlıdaki öteki dosyalarla aynı sırada, bellekteki gerçek bir Postgres'te
// (PGlite + pgcrypto) çalıştırıp saldırı denemeleri yapar; Supabase'e bağlanmaz. pg_cron ve pg_net yerine küçük taklitler konur.
// Kullanım (kaldirirmi-veri klasöründe; ilk çalıştırmada PGlite'ı npm'den indirir):
//   deno test --allow-read --allow-env --allow-net=registry.npmjs.org sunucu/bildirim_guvenligi_test.ts
import { PGlite } from "npm:@electric-sql/pglite@0.6.3";
import { pgcrypto } from "npm:@electric-sql/pglite@0.6.3/contrib/pgcrypto";

const oku = (ad: string) => Deno.readTextFileSync(new URL("./" + ad, import.meta.url)).replace(/create extension[^;]*;/gi, "");
const ONCEKI = ["kurulum.sql", "guncelleme_v2_cozunurluk.sql", "guncelleme_v3_v4_ve_koruma.sql", "oyun_istegi_tetik.sql",
  "guncelleme_v5_laptop_dogrulama.sql", "guncelleme_v6_cozunurluk.sql", "gunluk_tetik.sql", "parca_istegi.sql"];
const SQL = oku("guncelleme_v7_bildirim_guvenligi.sql");
const KONTROL = SQL.match(/\/\* KONTROL\r?\n([\s\S]*?)\*\//)![1];
const KAYBOLAN = SQL.match(/\/\* KAYBOLAN\r?\n([\s\S]*?)\*\//)![1];
const OZETLER = ["fps_ozeti5", "fps_ozeti4", "fps_ozeti3", "fps_ozeti2", "fps_ozeti"];
const IC_FONKSIYONLAR = ["istek_agi()", "fps_gizli_ozet(text,integer)", "fps_degerlendir(integer)", "fps_gecerli(integer)",
  "fps_guvenilmez_yenile(uuid)"];
const CS2 = 730, VALORANT = 900001, BEDROCK = 900002, OYUN3 = 900003;
const LAPTOP = "RTX 3050 Laptop 4GB";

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
  -- Bilerek adı denetlemez: v7 aynı adlı işi kendisi iki kez kurmamalı
  create function cron.schedule(a text, b text, c text) returns bigint language sql as $$
    insert into cron.job (jobname, schedule, command) values (a, b, c) returning jobid $$;
  create function cron.unschedule(j bigint) returns boolean language sql as $$ delete from cron.job where jobid = j returning true $$;
  create function net.http_post(url text, body jsonb default '{}', params jsonb default '{}', headers jsonb default '{}',
                                timeout_milliseconds int default 5000) returns bigint language sql as $$ select 1::bigint $$;
`;
const cihaz = (n: number) => `00000000-0000-4000-8000-${String(n).padStart(12, "0")}`;
type Ek = { oyun?: number; gpu?: string; ayar?: string; coz?: number; harita?: string; dlss5?: boolean; watt?: number; gun?: number };
type Satir = Record<string, unknown>;

async function kur(v7 = true) {
  const db = new PGlite({ extensions: { pgcrypto } });
  await db.exec(TAKLIT);
  for (const ad of ONCEKI) await db.exec(oku(ad));
  if (v7) await db.exec(SQL);
  const satir = async (s: string, p: unknown[] = []) => (await db.query(s, p)).rows as Satir[];
  const bir = async (s: string, p: unknown[] = []) => Object.values((await satir(s, p))[0])[0];
  /** Uygulama gibi: anon rolü ve Cloudflare'in yazdığı bağlantı adresiyle çağırır; hata metnini döner */
  const anon = async (ip: string | null, sorgu: string, p: unknown[] = []) => {
    await db.query("select set_config('request.headers', $1, false)", [ip == null ? "" : JSON.stringify({ "cf-connecting-ip": ip })]);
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
  const geri = async (n: number, e: Ek) => {
    if (e.gun) {
      await db.query("update public.fps_bildirimleri set olusturma = now() - make_interval(days => $1) where cihaz = $2 and oyun_id = $3",
        [e.gun, cihaz(n), e.oyun ?? CS2]);
    }
  };
  const t = {
    db, satir, bir, anon,
    hata: async (s: string) => {
      try { await db.exec(s); } catch (e) { return String(e); }
      return "";
    },
    /** Yeni uygulama: fps_bildir5, tahminle */
    bildir: async (n: number, ip: string | null, fps: number, tahmin: number | null, e: Ek = {}) => {
      const h = await anon(ip, "select public.fps_bildir5($1,$2,$3,$4,'AMD Ryzen 5 5600',16::smallint,$5,'kapali',$6,'0.12.3',$7,$8,$9,$10)",
        [cihaz(n), e.oyun ?? CS2, e.gpu ?? LAPTOP, e.watt ?? null, e.ayar ?? "yuksek", fps, e.coz ?? 1080, e.harita ?? "", e.dlss5 ?? false, tahmin]);
      await geri(n, e);
      return h;
    },
    /** Eski uygulama (0.12.2): fps_bildir4, tahminsiz */
    bildir4: async (n: number, ip: string | null, fps: number, e: Ek = {}) => {
      const h = await anon(ip, "select public.fps_bildir4($1,$2,$3,$4,'AMD Ryzen 5 5600',16::smallint,$5,'kapali',$6,'0.12.2',$7,$8,$9)",
        [cihaz(n), e.oyun ?? CS2, e.gpu ?? LAPTOP, e.watt ?? null, e.ayar ?? "yuksek", fps, e.coz ?? 1080, e.harita ?? "", e.dlss5 ?? false]);
      await geri(n, e);
      return h;
    },
    ozet: async (ad = "fps_ozeti5", oyun = CS2) => {
      await db.exec("set role anon");
      try {
        return await satir(`select * from public.${ad}($1) order by 1, 2, 3, 4, 5`, [oyun]);
      } finally {
        await db.exec("reset role");
      }
    },
    /** [[kart, FPS, oy], ...] */
    gruplar: async (oyun = CS2, ad = "fps_ozeti5") => (await t.ozet(ad, oyun)).map((r) => [r.gpu, r.fps_ortanca, r.cihaz_sayisi]),
    kalibrasyon: async (enAz: number | null = null) =>
      await satir("select oyun_id, gpu, fps, cihaz_sayisi from public.kalibrasyon_ozeti($1) order by 1, 2, ayar, harita", [enAz ?? 5]),
    /** Saatlik pg_cron işinin çalıştırdığı komut */
    saatlik: async () => await db.exec((await satir("select command from cron.job where jobname = 'fps-guvenilmez'"))[0].command as string),
    guvenilmez: async () => Number(await bir("select count(*) from public.fps_guvenilmez")),
  };
  return t;
}

Deno.test("1. Tek bağlantıdan 20 sahte cihaz 999 yazar: tek oy, grup görünmez (eski ve yeni fonksiyonla)", async () => {
  const t = await kur();
  for (let n = 1; n <= 20; n++) {
    // tahmin 500: sunucunun uç değer süzgecinden geçer; geriye yalnız "aynı bağlantı = tek oy" kuralı kalır
    esit(await t.bildir(n, "203.0.113.7", 999, 500), "");
    esit(await t.bildir4(n + 100, "203.0.113.7", 400, { ayar: "orta" }), "");
  }
  esit(await t.ozet(), []);
  esit(await t.satir("select ayar, count(*)::int as oy from public.fps_gecerli($1) group by 1 order by 1", [CS2]),
    [{ ayar: "orta", oy: 1 }, { ayar: "yuksek", oy: 1 }]);
  esit(await t.kalibrasyon(3), []);
});

Deno.test("1b. IPv6: aynı /64 içinden gelen farklı adresler tek oy; farklı /64 ayrı oy", async () => {
  const t = await kur();
  for (let n = 1; n <= 5; n++) esit(await t.bildir(n, `2001:db8:1:2:${n}::${n}`, 90, 80), "");
  esit(await t.gruplar(), []);
  esit(await t.bildir(6, "2001:db8:1:3::1", 92, 80), "");
  esit(await t.bildir(7, "2001:db8:1:4::1", 94, 80), "");
  esit(await t.gruplar(), [[LAPTOP, 92, 3]]);
});

Deno.test("1c. Aynı cihazın iki bağlantıdan ve kartın iki sürümünden bildirimi de tek oydur; en yeni satır sayılır", async () => {
  const t = await kur();
  esit(await t.bildir(1, "198.51.100.1", 60, 80, { gun: 2 }), "");
  esit(await t.bildir(1, "198.51.100.2", 100, 80, { gpu: "RTX 3050 Laptop 6GB" }), "");
  esit(await t.bildir(2, "198.51.100.3", 90, 80), "");
  esit(await t.ozet(), [], "iki kişi yetmez");
  esit(await t.bildir(3, "198.51.100.4", 92, 80), "");
  // 1 numaralı cihazın gun'ü iki satırına da uygulandı; en yeni kayıt (6GB) sayılır
  esit(await t.gruplar(), [[LAPTOP, 91, 2], ["RTX 3050 Laptop 6GB", 100, 1]]);
});

Deno.test("2. Üç bağlantıdan üç cihaz 999 yazar: gerçek ya da boş tahminle elenir", async () => {
  for (const tahmin of [80, null]) {
    const t = await kur();
    for (let n = 1; n <= 3; n++) esit(await t.bildir(n, `203.0.113.${n}`, 999, tahmin), "");
    for (const ad of OZETLER) esit(await t.ozet(ad), [], `${ad}, tahmin ${tahmin}`);
  }
  // Tahmin de uydurulursa sunucu bilemez; uygulamadaki toplulukMakul (8 oydan az, 3 kattan uzak) gizler
  const t = await kur();
  for (let n = 1; n <= 3; n++) esit(await t.bildir(n, `203.0.113.${n}`, 999, 900), "");
  esit(await t.gruplar(), [[LAPTOP, 999, 3]]);
});

Deno.test("2b. Uç değerler: 1, 2 ve 990 üstü tahminsiz girmez; tahminin dört katı içindeyse girer; sınırlar", async () => {
  const t = await kur();
  const girer = async (fps: number, tahmin: number | null) => {
    await t.db.exec("truncate public.fps_bildirimleri");
    esit(await t.bildir(1, "192.0.2.1", fps, tahmin), "");
    return Number(await t.bir("select count(*) from public.fps_gecerli($1)", [CS2])) === 1;
  };
  for (const [fps, tahmin, beklenen] of [[2, null, false], [3, null, true], [989, null, true], [990, null, false],
    [2, 8, true], [2, 9, false], [990, 248, true], [990, 247, false], [320, 80, true], [321, 80, false], [20, 80, true], [19, 80, false]] as const) {
    esit(await girer(fps, tahmin), beklenen, `fps ${fps}, tahmin ${tahmin}:`);
  }
});

Deno.test("3. Beş bağlantı aynı gün tahminin iki katını yazar: kalibrasyona girmez; üç farklı günde girer", async () => {
  const t = await kur();
  for (let n = 1; n <= 5; n++) esit(await t.bildir(n, `203.0.113.${n}`, 160, 80), "");
  esit(await t.kalibrasyon(), []);
  esit(await t.gruplar(), [[LAPTOP, 160, 5]], "oyun sayfasında görünür");
  await t.db.query("update public.fps_bildirimleri set olusturma = now() - interval '1 day' where cihaz = $1", [cihaz(1)]);
  esit(await t.kalibrasyon(), [], "iki gün yetmez");
  await t.db.query("update public.fps_bildirimleri set olusturma = now() - interval '2 days' where cihaz = $1", [cihaz(2)]);
  esit(await t.kalibrasyon(), [{ oyun_id: CS2, gpu: LAPTOP, fps: 160, cihaz_sayisi: 5 }]);
  esit(await t.kalibrasyon(6), [], "istenen en az sayı oy sayısıdır");
});

Deno.test("3b. Kalibrasyonda da aynı bağlantı tek oy: 5 cihaz, 3 gün ama 2 bağlantı", async () => {
  const t = await kur();
  for (let n = 1; n <= 5; n++) esit(await t.bildir(n, `203.0.113.${n % 2}`, 90, 80, { gun: n }), "");
  esit(await t.kalibrasyon(3), []);
});

Deno.test("4. İki oyunda uçuk yazan cihazın üçüncü oyundaki makul bildirimi sayılmaz; düzeltince ya da silince sayılır", async () => {
  const t = await kur();
  for (let n = 1; n <= 3; n++) esit(await t.bildir(n, `198.51.100.${n}`, 88 + n, 80, { oyun: OYUN3 }), "");
  esit(await t.gruplar(OYUN3), [[LAPTOP, 90, 3]]);
  esit(await t.bildir(3, "198.51.100.3", 900, 80), "", "bildirim reddedilmez");
  esit(await t.bildir(3, "198.51.100.3", 1, null, { oyun: VALORANT }), "");
  await t.saatlik();
  esit(await t.guvenilmez(), 1);
  esit(await t.gruplar(OYUN3), [], "güvenilmez cihaz sayılmaz");
  // Düzeltti: aynı oyun + kart + ayar yeniden gönderilir
  esit(await t.bildir(3, "198.51.100.3", 95, 80), "");
  await t.saatlik();
  esit([await t.guvenilmez(), await t.gruplar(OYUN3)], [0, [[LAPTOP, 90, 3]]]);
  // Yine uçuk; bu kez o oyundaki ölçümünü siler: saatlik iş beklenmez
  esit(await t.bildir(3, "198.51.100.3", 900, 80), "");
  await t.saatlik();
  esit(await t.guvenilmez(), 1);
  esit(await t.anon(null, "select public.fps_sil_oyun($1, $2)", [cihaz(3), OYUN3]), "");
  esit(await t.guvenilmez(), 1, "uçukları duruyor: ilgisiz oyunu silmek aklamaz");
  esit(await t.anon(null, "select public.fps_sil_oyun($1, $2)", [cihaz(3), CS2]), "");
  esit(await t.guvenilmez(), 0);
});

Deno.test("4b. Üç farklı kart ailesi bildiren cihaz sayılmaz; aynı kartın iki sürümü tek ailedir; fps_sil listeyi de temizler", async () => {
  const t = await kur();
  for (const [i, gpu] of ["RTX 3050 Laptop 4GB", "RTX 3050 Laptop 6GB", "RTX 4060"].entries()) {
    esit(await t.bildir(1, "192.0.2.1", 90 + i, 80, { gpu }), "");
  }
  await t.saatlik();
  esit(await t.guvenilmez(), 0);
  esit(await t.bildir(1, "192.0.2.1", 90, 80, { gpu: "RTX 5090" }), "");
  await t.saatlik();
  esit([await t.guvenilmez(), await t.bir("select count(*)::int from public.fps_gecerli($1)", [CS2])], [1, 0]);
  esit(await t.anon(null, "select public.fps_sil($1)", [cihaz(1)]), "");
  esit([await t.guvenilmez(), await t.bir("select count(*)::int from public.fps_bildirimleri")], [0, 0]);
});

Deno.test("5. Minecraft'ta herkes tahminin 3-6 katını yazar: 8 oydan sonra dürüst kişiler elenmez, grup görünür", async () => {
  const t = await kur();
  const fpsler = [300, 340, 380, 420, 460, 500, 540, 600];   // tahmin 100
  for (const [i, fps] of fpsler.slice(0, 7).entries()) {
    esit(await t.bildir(i + 1, `198.51.100.${i + 1}`, fps, 100, { oyun: BEDROCK, gpu: "RTX 5090" }), "");
  }
  esit(await t.gruplar(BEDROCK), [["RTX 5090", 340, 3]], "8 cihazdan önce yalnız 4 katın içindekiler");
  esit(await t.bildir(8, "198.51.100.8", fpsler[7], 100, { oyun: BEDROCK, gpu: "RTX 5090" }), "");
  esit(await t.gruplar(BEDROCK), [["RTX 5090", 440, 8]]);
  // Aynı oyunda uydurma değer yine elenir (ortancanın dört katından uzak)
  esit(await t.bildir(9, "198.51.100.9", 25, 100, { oyun: BEDROCK, gpu: "RTX 5090", ayar: "orta" }), "");
  esit(await t.bildir(10, "198.51.100.10", 20, 100, { oyun: BEDROCK, gpu: "RTX 5090", ayar: "orta" }), "");
  esit(await t.satir("select fps from public.fps_gecerli($1) where ayar = 'orta'", [BEDROCK]), [{ fps: 25 }]);
});

Deno.test("5b. Oyunun ortanca oranı sahte bildirimlerle kaydırılıp dürüst gruplar silinemez", async () => {
  const t = await kur();
  for (let n = 1; n <= 5; n++) {
    for (const oyun of [CS2, OYUN3]) esit(await t.bildir(n, `198.51.100.${n}`, 88 + n, 90, { oyun }), "");
  }
  const once = [await t.gruplar(CS2), await t.gruplar(OYUN3)];
  // Tek bağlantı, 40 sahte cihaz, hepsi farklı kart adı ve uydurma tahmin: oran 100
  for (let n = 1; n <= 40; n++) {
    for (const oyun of [CS2, OYUN3]) esit(await t.bildir(100 + n, "203.0.113.7", 200, 2, { oyun, gpu: `Sahte Kart ${n}` }), "");
  }
  await t.saatlik();
  esit([await t.gruplar(CS2), await t.gruplar(OYUN3)], once);
  esit(await t.bir("select count(*)::int from public.fps_guvenilmez g where g.cihaz::text like '%00000000000_'"), 0, "dürüst cihaz listeye girdi");
});

Deno.test("6. Tek oyunda büyük fark dürüst olabilir: cihaz güvenilmez sayılmaz, öteki oyunu sayılır", async () => {
  const t = await kur();
  esit(await t.bildir(1, "198.51.100.1", 450, 90, { oyun: BEDROCK }), "");
  esit(await t.bildir(1, "198.51.100.1", 470, 90, { oyun: BEDROCK, ayar: "orta" }), "");
  for (let n = 1; n <= 3; n++) esit(await t.bildir(n, `198.51.100.${n}`, 88 + n, 80), "");
  await t.saatlik();
  esit([await t.guvenilmez(), await t.gruplar()], [0, [[LAPTOP, 90, 3]]]);
});

Deno.test("7. Aynı evden iki dürüst kişi iki farklı oyunda: ikisi de sayılır; özetler oyunlar arasında eşleştirilemez", async () => {
  const t = await kur();
  for (const [oyun, ilk] of [[CS2, 1], [OYUN3, 2]]) {
    esit(await t.bildir(ilk, "192.0.2.50", 90, 80, { oyun }), "");
    for (let n = 1; n <= 2; n++) esit(await t.bildir(ilk * 10 + n, `198.51.100.${ilk * 10 + n}`, 90 + n, 80, { oyun }), "");
    esit(await t.gruplar(oyun), [[LAPTOP, 91, 3]]);
  }
  // Aynı oyunda başka kart ailesi de başka özet; aynı oyun + aile aynı özet
  esit(await t.bildir(1, "192.0.2.50", 150, 140, { gpu: "RTX 5060" }), "");
  esit(await t.bildir(3, "192.0.2.50", 90, 80, { gpu: "RTX 3050 Laptop 6GB" }), "");
  const ag = async (n: number, oyun: number, gpu: string) =>
    await t.bir("select ag from public.fps_bildirimleri where cihaz = $1 and oyun_id = $2 and gpu = $3", [cihaz(n), oyun, gpu]) as string;
  const a = await ag(1, CS2, LAPTOP);
  dogru(/^[0-9a-f]{12}$/.test(a), `özet biçimi: ${a}`);
  esit(await ag(3, CS2, "RTX 3050 Laptop 6GB"), a);
  dogru(await ag(2, OYUN3, LAPTOP) !== a, "oyunlar arasında aynı özet");
  dogru(await ag(1, CS2, "RTX 5060") !== a, "kart aileleri arasında aynı özet");
});

Deno.test("8. Eski uygulama aynen çalışır; bugünkü dürüst grupların çıktısı değişmez", async () => {
  const veri = async (t: Awaited<ReturnType<typeof kur>>) => {
    for (let n = 1; n <= 6; n++) {
      const ip = `198.51.100.${n}`;
      esit(await t.bildir4(n, ip, 100 + n, { gun: n }), "");                                   // CS2, RTX 3050 Laptop
      esit(await t.bildir4(n, ip, 80 + n, { harita: "mirage", gun: n }), "");
      esit(await t.bildir4(n + 10, ip, 300 + n, { oyun: VALORANT, gpu: "RTX 5060", gun: n }), "");
      esit(await t.bildir4(n + 10, ip, 200 + n, { oyun: VALORANT, gpu: "RTX 5060", coz: 1440, dlss5: true, gun: n }), "");
    }
  };
  const cikti = async (t: Awaited<ReturnType<typeof kur>>) => [
    ...await Promise.all(OZETLER.flatMap((ad) => [t.ozet(ad, VALORANT)])),
    ...await Promise.all(OZETLER.slice(0, 4).map((ad) => t.ozet(ad))),
    await t.satir("select * from public.kalibrasyon_ozeti(5) order by oyun_id, harita"),
  ];
  const once = await kur(false);
  await veri(once);
  const beklenen = await cikti(once);
  dogru(JSON.stringify(beklenen).includes(LAPTOP) && beklenen.every((x) => (x as Satir[]).length > 0), JSON.stringify(beklenen));
  // a) canlıdaki gibi: satırlar v7'den önce yazılmış (ag ve tahmin boş)
  await once.db.exec(SQL);
  esit(await cikti(once), beklenen, "eski satırlar:");
  // b) v7'den sonra eski uygulamadan gelen satırlar
  const sonra = await kur();
  await veri(sonra);
  esit(await cikti(sonra), beklenen, "eski uygulamanın yeni satırları:");
  esit(await sonra.bir("select count(*)::int from public.fps_bildirimleri where tahmin is not null"), 0);
  esit(await sonra.bir("select count(*)::int from public.fps_bildirimleri where ag is null"), 0);
});

Deno.test("8b. Haritaları birleştiren özetlerde (fps_ozeti, laptop) kişi başına tek satır", async () => {
  const t = await kur();
  for (let n = 1; n <= 3; n++) {
    esit(await t.bildir(n, `198.51.100.${n}`, 80 + n, 80, { gun: 1 }), "");
    for (const harita of ["mirage", "nuke", "dust2"]) if (n === 1) esit(await t.bildir(n, "198.51.100.1", 140, 80, { harita }), "");
  }
  esit(await t.gruplar(CS2, "fps_ozeti"), [[LAPTOP, 83, 3]]);
  esit(await t.satir("select gpu, fps, cihaz_sayisi from public.laptop_dogrulama_ozeti(2)"), [{ gpu: LAPTOP, fps: 83, cihaz_sayisi: 3 }]);
  // Aynı bağlantıdan iki cihaz laptop özetinde de tek oy
  await t.db.exec("truncate public.fps_bildirimleri");
  for (let n = 1; n <= 2; n++) esit(await t.bildir(n, "198.51.100.1", 80 + n, 80, { harita: n === 1 ? "mirage" : "nuke" }), "");
  esit(await t.satir("select * from public.laptop_dogrulama_ozeti(2)"), []);
});

Deno.test("8c. fps_bildir5: geçersiz tahmin bildirimi düşürmez; yeni değer eskisinin tahminini de değiştirir; sınırlar aynı", async () => {
  const t = await kur();
  const tahmin = () => t.bir("select tahmin from public.fps_bildirimleri where cihaz = $1", [cihaz(1)]);
  esit(await t.bildir(1, "192.0.2.1", 90, 80), "");
  esit(await tahmin(), 80);
  esit(await t.bildir(1, "192.0.2.1", 90, 0), "");
  esit(await tahmin(), null);
  esit(await t.bildir(1, "192.0.2.1", 90, 80), "");
  esit(await t.bildir4(1, "192.0.2.1", 95), "");
  esit(await tahmin(), null, "eski fonksiyon tahmini boşaltır");
  dogru((await t.bildir(1, "192.0.2.1", 1001, 80)).includes("fps_check"), "1001 FPS reddedilmeliydi");
  // Cihaz 30 / gün
  for (let n = 1; n <= 29; n++) esit(await t.bildir(1, "192.0.2.1", 90, 80, { oyun: 1000 + n }), "", `${n}`);
  dogru((await t.bildir(1, "192.0.2.9", 90, 80, { oyun: 5000 })).includes("gunluk_sinir"), "cihaz sınırı");
  // Bağlantı 120 / gün (fps_bildir4 ve 5 aynı sayaç)
  for (let n = 1; n <= 120; n++) esit(await (n % 2 ? t.bildir(200 + n, "192.0.2.77", 90, 80) : t.bildir4(200 + n, "192.0.2.77", 90)), "", `${n}`);
  dogru((await t.bildir(999, "192.0.2.77", 90, 80)).includes("gunluk_sinir"), "bağlantı sınırı");
});

Deno.test("9. İkinci çalıştırma hata vermez, gizli değer ve iş sayısı değişmez; anon içeriyi okuyamaz", async () => {
  const t = await kur();
  for (let n = 1; n <= 3; n++) esit(await t.bildir(n, `198.51.100.${n}`, 90, 80), "");
  const hal = async () => [
    await t.bir("select md5(encode(deger, 'hex')) from public.fps_gizli"), await t.bir("select count(*)::int from public.fps_gizli"),
    await t.satir("select jobname, schedule, command from cron.job order by jobid"), await t.gruplar(),
    await t.satir("select conname, convalidated from pg_constraint where conrelid = 'public.fps_bildirimleri'::regclass order by 1"),
  ];
  const once = await hal();
  await t.db.exec(SQL);
  await t.db.exec(SQL);
  esit(await hal(), once);
  esit((await t.satir("select jobname from cron.job where jobname = 'fps-guvenilmez'")).length, 1);
  esit(await t.bir("select octet_length(deger) from public.fps_gizli"), 32);

  for (const rol of ["anon", "authenticated", "service_role"]) {
    for (const f of IC_FONKSIYONLAR) {
      esit(await t.bir("select has_function_privilege($1, $2, 'execute')", [rol, `public.${f}`]), false, `${rol} ${f}`);
    }
    for (const tablo of ["fps_gizli", "fps_guvenilmez"]) {
      esit(await t.bir("select has_table_privilege($1, $2, 'select, insert, update, delete')", [rol, `public.${tablo}`]), false, `${rol} ${tablo}`);
    }
  }
  for (const s of ["select * from public.fps_gizli", "select * from public.fps_guvenilmez", "select * from public.fps_bildirimleri",
    "select * from public.fps_gecerli(730)", "select * from public.fps_degerlendir(730)", "select public.fps_gizli_ozet('a', 12)",
    "select public.istek_agi()", "select public.fps_guvenilmez_yenile()"]) {
    dogru((await t.anon("192.0.2.1", s)).includes("permission denied"), s);
  }
  esit(await t.satir("select relname from pg_class where relname in ('fps_gizli', 'fps_guvenilmez') and not relrowsecurity"), []);
});

Deno.test("9b. Dışa açık fonksiyonların imzası, dönüş sütunları ve izinleri aynı; yenisi fps_bildir4 kadar açık", async () => {
  const imzalar = async (t: Awaited<ReturnType<typeof kur>>, haric: string[] = []) =>
    (await t.satir(`select p.proname, pg_get_function_arguments(p.oid) as arg, pg_get_function_result(p.oid) as donus, p.prosecdef, p.proconfig,
        p.provolatile, (select string_agg(coalesce(r.rolname, 'PUBLIC'), ',' order by r.rolname) from aclexplode(p.proacl) a
                        left join pg_roles r on r.oid = a.grantee) as izin
      from pg_proc p where p.pronamespace = 'public'::regnamespace order by p.proname, 2`)).filter((r) => !haric.includes(r.proname as string));
  const once = await imzalar(await kur(false));
  const t = await kur();
  esit(await imzalar(t, ["fps_bildir5", ...IC_FONKSIYONLAR.map((f) => f.split("(")[0])]), once);
  const f = (await imzalar(t)).filter((r) => ["fps_bildir4", "fps_bildir5"].includes(r.proname as string));
  esit([f[1].arg, f[1].donus, f[1].prosecdef, f[1].proconfig], [f[0].arg + ", p_tahmin smallint DEFAULT NULL::smallint", f[0].donus, true, ['search_path=""']]);
  esit(await t.satir("select has_function_privilege('anon', p.oid, 'execute') as a, has_function_privilege('public', p.oid, 'execute') as p from pg_proc p where proname = 'fps_bildir5'"),
    [{ a: true, p: false }]);
});

Deno.test("Günlük bağlantı sayacı: ham adres ve tarihten hesaplanabilen md5 yok; IPv6'da /64 ortak sayılır", async () => {
  const t = await kur();
  esit(await t.bildir(1, "192.0.2.1", 90, 80), "");
  for (const son of [1, 2]) esit(await t.bildir(son + 1, `2001:db8:9:9::${son}`, 90, 80), "");
  const satirlar = await t.satir("select ip_ozet, adet, ip_ozet = md5('192.0.2.1:' || gun::text) as md5 from public.istek_sinirlari order by adet");
  esit(satirlar.map((r) => [r.adet, r.md5]), [[1, false], [2, false]]);
  dogru(satirlar.every((r) => /^[0-9a-f]{32}$/.test(r.ip_ozet as string)), JSON.stringify(satirlar));
  const hepsi = JSON.stringify([await t.satir("select * from public.fps_bildirimleri"), await t.satir("select * from public.istek_sinirlari")]);
  dogru(!hepsi.includes("192.0.2.1") && !hepsi.includes("2001:db8"), "ham adres saklanmış");
});

Deno.test("Ön koşul yoksa hiçbir şey değişmez: pgcrypto başka şemada", async () => {
  const t = await kur(false);
  await t.db.exec("create schema baska; alter extension pgcrypto set schema baska");
  dogru((await t.hata(SQL)).includes("pgcrypto"), "hata bekleniyordu");
  await t.hata("rollback");
  esit(await t.satir("select to_regclass('public.fps_gizli')::text as g, to_regprocedure('public.fps_gecerli(integer)')::text as f"), [{ g: null, f: null }]);
  esit(await t.bildir4(1, "192.0.2.1", 90), "", "eski yol çalışmaya devam eder");
});

Deno.test("Hız: 60.000 bildirimle oyun özeti ve saatlik iş kısa sürer", async () => {
  const t = await kur();
  await t.db.exec(`insert into public.fps_bildirimleri (cihaz, oyun_id, gpu, cpu, ram, ayar, olcekleme, fps, surum, tahmin, ag)
    select ('00000000-0000-4000-9000-' || lpad((i / 3)::text, 12, '0'))::uuid, 1000 + i % 600, 'Kart ' || (i / 3) % 40, 'AMD Ryzen 5 5600', 16,
           'yuksek', 'kapali', 60 + i % 50, '0.12.3', 80, substr(md5(i::text), 1, 12) from generate_series(1, 60000) i; analyze public.fps_bildirimleri`);
  const sure = async (f: () => Promise<unknown>) => {
    const b = performance.now();
    await f();
    return performance.now() - b;
  };
  await t.ozet("fps_ozeti5", 1001);
  const ozet = await sure(() => t.ozet("fps_ozeti5", 1002)), is = await sure(() => t.saatlik()), kal = await sure(() => t.kalibrasyon());
  console.log(`   özet ${ozet.toFixed(0)} ms, saatlik iş ${is.toFixed(0)} ms, kalibrasyon ${kal.toFixed(0)} ms`);
  dogru(ozet < 150, `fps_ozeti5 ${ozet} ms`);
  dogru(is < 10000 && kal < 10000, `saatlik ${is} ms, kalibrasyon ${kal} ms`);
});

Deno.test("Kontrol sorgusu: v7'den sonra HATA yok, yalnız okur, kimlik ve gizli değer göstermez", async () => {
  for (const s of [KONTROL, KAYBOLAN]) {   // tırnak içindeki izin adları ('select, insert, ...') hariç
    dogru(!/\b(insert|update|delete|alter|create|drop|grant|revoke|truncate)\b/i.test(s.replace(/'[^']*'/g, "''")), "yalnız okumalı");
  }
  const t = await kur();
  for (let n = 1; n <= 3; n++) esit(await t.bildir(n, `198.51.100.${n}`, 90, 80), "");
  for (const oyun of [CS2, OYUN3]) esit(await t.bildir(4, "198.51.100.4", 999, 80, { oyun }), "");
  await t.saatlik();
  const r = await t.satir(KONTROL);
  dogru(r.length >= 15 && r.every((x) => x.durum === "TAMAM" || x.durum === "BILGI"), JSON.stringify(r, null, 1));
  const bilgi = Object.fromEntries(r.filter((x) => x.durum === "BILGI").map((x) => [x.ad, x.sonuc]));
  esit([bilgi["guvenilmez cihaz"], bilgi["elenen bildirim"]], ["1", "2 / 5"]);
  const metin = JSON.stringify(r), gizli = await t.bir("select encode(deger, 'hex') from public.fps_gizli") as string;
  dogru(!metin.includes(gizli) && !metin.includes("0000-4000-8000"), "kimlik ya da gizli değer görünüyor");
  // Uydurma grup "kaybolan"da görünür, dürüst grup görünmez
  for (let n = 11; n <= 13; n++) esit(await t.bildir(n, `203.0.113.${n}`, 999, null, { oyun: BEDROCK, gpu: "RTX 5090" }), "");
  const k = await t.satir(KAYBOLAN);
  esit(k.map((x) => [x.oyun_id, x.kart, x.eski_ortanca, Number(x.cihaz), Number(x.kalan_oy)]), [[BEDROCK, "RTX 5090", 999, 3, 0]]);
  await t.db.exec("grant execute on function public.fps_gecerli(integer) to anon; grant select on public.fps_gizli to service_role");
  esit((await t.satir(KONTROL)).filter((x) => x.durum === "HATA").length, 2);
});
