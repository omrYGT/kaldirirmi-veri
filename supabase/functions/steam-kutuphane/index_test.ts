// Kullanım (kaldirirmi-veri klasöründe):
//   STEAM_KUTUPHANE_TEST=1 deno test --allow-env supabase/functions/steam-kutuphane/index_test.ts
import { DAKIKA_SINIRI, girdiCoz, isle, kayitSayisi, type Ortam, sinirlariSifirla } from "./index.ts";

function esit(a: unknown, b: unknown, mesaj = "") {
  if (JSON.stringify(a) !== JSON.stringify(b)) throw new Error(`${mesaj} beklenen ${JSON.stringify(b)}, gelen ${JSON.stringify(a)}`);
}

const ID = "76561198000000001";

type Ayar = {
  ozelAd?: Record<string, string>; // ad -> steamid
  sahip?: unknown; // GetOwnedGames response
  istek?: unknown; // GetWishlist response
  steamDurum?: number;
};

/** Sahte Steam: çağrılar kaydedilir */
function ortam(a: Ayar = {}, ek: Partial<Ortam> = {}) {
  const cagrilar: URL[] = [];
  const sahte = (async (url: string | URL | Request) => {
    const u = new URL(String(url));
    cagrilar.push(u);
    if (a.steamDurum) return new Response("", { status: a.steamDurum });
    const j = (x: unknown) => new Response(JSON.stringify({ response: x }), { status: 200 });
    if (u.pathname === "/ISteamUser/ResolveVanityURL/v1/") {
      const id = a.ozelAd?.[u.searchParams.get("vanityurl")!];
      return j(id ? { steamid: id, success: 1 } : { success: 42, message: "No match" });
    }
    if (u.pathname === "/IPlayerService/GetOwnedGames/v1/") return j(a.sahip ?? { game_count: 2, games: [{ appid: 730 }, { appid: 570 }] });
    if (u.pathname === "/IWishlistService/GetWishlist/v1/") return j(a.istek ?? { items: [{ appid: 1091500, priority: 1 }] });
    throw new Error("beklenmeyen adres " + u.pathname);
  }) as typeof fetch;
  return { o: { steamAnahtari: "ANAHTAR_GIZLI", fetch: sahte, simdi: () => 1_000_000, ...ek } as Ortam, cagrilar };
}

const istek = (girdi: unknown, ip = "1.2.3.4") =>
  new Request("https://p.supabase.co/functions/v1/steam-kutuphane", {
    method: "POST",
    headers: { "x-forwarded-for": ip, "Content-Type": "application/json" },
    body: JSON.stringify({ girdi }),
  });

Deno.test("Girdi: SteamID64, profil linki, özel ad linki ve özel ad", () => {
  esit(girdiCoz(ID), { steamid: ID });
  esit(girdiCoz(`https://steamcommunity.com/profiles/${ID}/`), { steamid: ID });
  esit(girdiCoz(`steamcommunity.com/profiles/${ID}?l=turkish`), { steamid: ID });
  esit(girdiCoz("https://steamcommunity.com/id/gabelogannewell"), { ozelAd: "gabelogannewell" });
  esit(girdiCoz("  omer_99 "), { ozelAd: "omer_99" });
  esit(girdiCoz("12345"), null); // SteamID64 değil
  esit(girdiCoz("https://steamcommunity.com/profiles/abc"), null);
  esit(girdiCoz("https://example.com/id/x"), null);
  esit(girdiCoz("a b"), null);
  esit(girdiCoz(42), null);
});

Deno.test("SteamID ile: sadece appid listeleri döner (SteamID yanıtta yok)", async () => {
  sinirlariSifirla();
  const { o, cagrilar } = ortam();
  const y = await isle(istek(ID), o);
  esit(y.status, 200);
  const g = await y.json();
  esit(g, { sahip: [730, 570], istek: [1091500] });
  esit(JSON.stringify(g).includes(ID), false);
  esit(cagrilar.map((u) => u.pathname), ["/IPlayerService/GetOwnedGames/v1/", "/IWishlistService/GetWishlist/v1/"]);
  esit(cagrilar[0].searchParams.get("key"), "ANAHTAR_GIZLI");
  esit(cagrilar[1].searchParams.has("key"), false); // istek listesi anahtarsız
  esit(cagrilar[0].searchParams.get("include_played_free_games"), "1");
});

Deno.test("Özel ad ResolveVanityURL ile çözülür; bulunamazsa 'bulunamadi'", async () => {
  sinirlariSifirla();
  const { o, cagrilar } = ortam({ ozelAd: { omer: ID } });
  esit((await isle(istek("https://steamcommunity.com/id/omer/"), o)).status, 200);
  esit(cagrilar[0].searchParams.get("vanityurl"), "omer");
  const y = await isle(istek("yok_boyle"), o);
  esit([y.status, (await y.json()).hata], [404, "bulunamadi"]);
});

Deno.test("Gizli profil: oyun ayrıntıları gizli ve istek listesi boş/gizliyse 'profil_gizli'", async () => {
  sinirlariSifirla();
  const y = await isle(istek(ID), ortam({ sahip: {}, istek: {} }).o);
  esit([y.status, (await y.json()).hata], [403, "profil_gizli"]);
  // Oyunlar gizli ama istek listesi açık: istek listesi döner, sahip null
  const y2 = await isle(istek(ID), ortam({ sahip: {} }).o);
  esit([y2.status, await y2.json()], [200, { sahip: null, istek: [1091500] }]);
  // Boş kütüphane gizli sayılmaz
  const y3 = await isle(istek(ID), ortam({ sahip: { game_count: 0 }, istek: {} }).o);
  esit([y3.status, await y3.json()], [200, { sahip: [], istek: [] }]);
});

Deno.test("Hatalı girdi 400; Steam'e ulaşılamazsa 502 ve hata metninde anahtar/SteamID yok", async () => {
  sinirlariSifirla();
  const { o, cagrilar } = ortam();
  esit((await isle(istek("a b"), o)).status, 400);
  esit(cagrilar.length, 0);
  const y = await isle(istek(ID), ortam({ steamDurum: 500 }).o);
  const metin = await y.text();
  esit(y.status, 502);
  esit(metin.includes("ANAHTAR") || metin.includes(ID), false);
  const ag = ortam({}, { fetch: (() => Promise.reject(new Error(`ağ yok ${ID} ANAHTAR_GIZLI`))) as typeof fetch }).o;
  const y2 = await isle(istek(ID), ag);
  const m2 = await y2.text();
  esit([y2.status, m2.includes("ANAHTAR") || m2.includes(ID)], [502, false]);
});

Deno.test("IP başına dakikada 10 istek; dakika dolunca yeniden açılır; başka IP etkilenmez", async () => {
  sinirlariSifirla();
  let t = 1_000_000;
  const { o } = ortam({}, { simdi: () => t });
  for (let i = 0; i < DAKIKA_SINIRI; i++) esit((await isle(istek(ID, "9.9.9.9"), o)).status, 200, `istek ${i}`);
  const y = await isle(istek(ID, "9.9.9.9"), o);
  esit([y.status, (await y.json()).hata], [429, "sinir"]);
  esit((await isle(istek(ID, "8.8.8.8"), o)).status, 200);
  t += 60_001;
  esit((await isle(istek(ID, "9.9.9.9"), o)).status, 200);
  esit(kayitSayisi(), 1); // 8.8.8.8'in bir dakikadan eski kaydı silindi
});

Deno.test("Anahtar yoksa 500 'ayar_eksik'; sadece POST", async () => {
  sinirlariSifirla();
  const y = await isle(istek(ID), ortam({}, { steamAnahtari: undefined }).o);
  esit([y.status, (await y.json()).hata], [500, "ayar_eksik"]);
  esit((await isle(new Request("https://p/x"), ortam().o)).status, 405);
});

Deno.test("Hiçbir şey loglanmaz (SteamID ve liste)", async () => {
  sinirlariSifirla();
  const yazilan: unknown[] = [];
  const eski = { log: console.log, error: console.error, warn: console.warn, info: console.info, debug: console.debug };
  for (const k of Object.keys(eski) as (keyof typeof eski)[]) console[k] = (...a: unknown[]) => yazilan.push(a);
  try {
    await isle(istek(ID), ortam().o);
    await isle(istek(ID), ortam({ sahip: {}, istek: {} }).o);
    await isle(istek(ID), ortam({ steamDurum: 500 }).o);
  } finally {
    Object.assign(console, eski);
  }
  esit(yazilan.length, 0);
});
