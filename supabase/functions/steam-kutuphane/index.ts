// Kaldırır Mı? - Steam kütüphanesi ve istek listesi (Supabase Edge Function: "steam-kutuphane")
//
// Uygulama "Steam'den içe aktar" deyince bu fonksiyonu çağırır. Girdi: SteamID64, profil linki
// (steamcommunity.com/profiles/<id> ya da steamcommunity.com/id/<ad>) ya da özel profil adı.
// Çıktı: SADECE appid listeleri  {"sahip": [..] | null, "istek": [..]}
//   sahip null: profilin "Oyun ayrıntıları" gizli (istek listesi yine dönebilir).
//
// Steam Web API (Valve):
//   ISteamUser/ResolveVanityURL/v1        özel ad -> SteamID64            (anahtar gerekir)
//   IPlayerService/GetOwnedGames/v1       sahip olunan oyunlar            (anahtar gerekir)
//   IWishlistService/GetWishlist/v1       istek listesi                   (güncel uç nokta; eski
//                                         store.steampowered.com/wishlist/.../wishlistdata 2024'te kaldırıldı)
// Gizli profilde GetOwnedGames {"response":{}} döner (oyun sayısı yok); boş kütüphane {"game_count":0}.
// GetWishlist gizli ya da boş listede aynı cevabı verir ({"response":{}}); ikisi ayırt edilemez.
//
// Gizlilik: SteamID / link / liste hiçbir yere kaydedilmez ve loglanmaz (console.* yok; hata mesajlarında
// adres ve anahtar yok). Steam'e sadece liste almak için iletilir.
// Anahtar: Supabase secret "STEAM_API_KEY"; koda, yanıta, loga yazılmaz.
// Sınır: IP başına dakikada 10 istek (fonksiyon örneği içinde, bellekte; IP'nin kendisi değil özeti tutulur).
// JWT doğrulaması kapalı yayınlanır (uygulama publishable anahtar gönderir, JWT değil): --no-verify-jwt.

export type Ortam = {
  steamAnahtari?: string;
  fetch: typeof fetch;
  simdi: () => number;
};

export function ortamdan(): Ortam {
  return { steamAnahtari: Deno.env.get("STEAM_API_KEY"), fetch, simdi: Date.now };
}

const API = "https://api.steampowered.com";
export const DAKIKA_SINIRI = 10;

/** Hata kodları (uygulama bunlara göre mesaj gösterir) */
export type HataKodu =
  | "girdi_gecersiz" // SteamID / link / ad okunamadı
  | "bulunamadi" // özel ad hiçbir profile ait değil
  | "profil_gizli" // oyun ayrıntıları gizli ve istek listesi boş/gizli: alınacak bir şey yok
  | "sinir" // IP başına dakikada 10 istek
  | "steam_hatasi" // Steam'e ulaşılamadı ya da beklenmeyen cevap
  | "ayar_eksik"; // STEAM_API_KEY yok

function yanit(durum: number, govde: Record<string, unknown>): Response {
  return new Response(JSON.stringify(govde), {
    status: durum,
    headers: { "Content-Type": "application/json", "Cache-Control": "no-store" },
  });
}
const hata = (durum: number, kod: HataKodu) => yanit(durum, { hata: kod });

/** Girdiyi çözer: {steamid} ya da {ozelAd}; okunamazsa null. */
export function girdiCoz(metin: unknown): { steamid: string } | { ozelAd: string } | null {
  if (typeof metin !== "string") return null;
  const s = metin.trim();
  if (s.length === 0 || s.length > 200) return null;
  const id = (x: string) => (/^7656119\d{10}$/.test(x) ? { steamid: x } : null);
  if (/^\d+$/.test(s)) return id(s);
  const link = s.match(/^(?:https?:\/\/)?(?:www\.)?steamcommunity\.com\/(profiles|id)\/([^/?#\s]+)\/?(?:[?#].*)?$/i);
  if (link) {
    if (link[1].toLowerCase() === "profiles") return id(link[2]);
    return /^[A-Za-z0-9_-]{2,32}$/.test(link[2]) ? { ozelAd: link[2] } : null;
  }
  return /^[A-Za-z0-9_-]{2,32}$/.test(s) ? { ozelAd: s } : null;
}

// --- Hız sınırı (dakikada 10, IP özeti başına) --------------------------------------------------------------
const kayitlar = new Map<string, number[]>();

async function ozet(ip: string): Promise<string> {
  const b = await crypto.subtle.digest("SHA-256", new TextEncoder().encode("kaldirirmi:" + ip));
  return Array.from(new Uint8Array(b).slice(0, 12), (x) => x.toString(16).padStart(2, "0")).join("");
}

/** Bu IP bu dakika içinde sınırı aştı mı? Aşmadıysa isteği sayar. */
export async function sinirAsildi(ip: string, simdi: number): Promise<boolean> {
  const k = await ozet(ip);
  const once = simdi - 60_000;
  // Süresi dolan (bir dakikadan eski) kayıtlar her istekte atılır: IP özeti en fazla bir dakika bellekte kalır
  for (const [a, v] of kayitlar) if (!v.some((t) => t > once)) kayitlar.delete(a);
  const l = (kayitlar.get(k) ?? []).filter((t) => t > once);
  if (l.length >= DAKIKA_SINIRI) {
    kayitlar.set(k, l);
    return true;
  }
  l.push(simdi);
  kayitlar.set(k, l);
  return false;
}

/** Testler için */
export function sinirlariSifirla() {
  kayitlar.clear();
}

/** Testler için: bellekte tutulan IP özeti sayısı */
export function kayitSayisi(): number {
  return kayitlar.size;
}

function istemciIp(req: Request): string {
  const h = req.headers;
  return (h.get("cf-connecting-ip") ?? h.get("x-forwarded-for")?.split(",")[0] ?? h.get("x-real-ip") ?? "").trim() ||
    "bilinmiyor";
}

class SteamHatasi extends Error {}

async function steamJson(o: Ortam, yol: string, param: Record<string, string>): Promise<Record<string, unknown>> {
  const u = new URL(API + yol);
  for (const [k, v] of Object.entries(param)) u.searchParams.set(k, v);
  let r: Response;
  try {
    r = await o.fetch(u, { headers: { Accept: "application/json" }, signal: AbortSignal.timeout(10_000) });
  } catch {
    throw new SteamHatasi(); // ayrıntı yok: adres anahtar ve SteamID içerir
  }
  if (!r.ok) {
    await r.body?.cancel();
    throw new SteamHatasi();
  }
  try {
    const j = await r.json();
    return (j && typeof j === "object" ? (j as Record<string, unknown>).response ?? {} : {}) as Record<string, unknown>;
  } catch {
    throw new SteamHatasi();
  }
}

const appidler = (l: unknown): number[] =>
  Array.isArray(l)
    ? [...new Set(l.map((x) => (x && typeof x === "object" ? Number((x as Record<string, unknown>).appid) : NaN))
      .filter((n) => Number.isInteger(n) && n > 0))]
    : [];

export async function isle(req: Request, o: Ortam): Promise<Response> {
  if (req.method !== "POST") return yanit(405, { hata: "yontem" });
  if (await sinirAsildi(istemciIp(req), o.simdi())) return hata(429, "sinir");
  if (!o.steamAnahtari) return hata(500, "ayar_eksik");

  let govde: unknown;
  try {
    govde = await req.json();
  } catch {
    return hata(400, "girdi_gecersiz");
  }
  const g = girdiCoz((govde as Record<string, unknown> | null)?.girdi);
  if (!g) return hata(400, "girdi_gecersiz");

  try {
    let steamid: string;
    if ("steamid" in g) {
      steamid = g.steamid;
    } else {
      const v = await steamJson(o, "/ISteamUser/ResolveVanityURL/v1/", { key: o.steamAnahtari, vanityurl: g.ozelAd });
      if (v.success !== 1 || typeof v.steamid !== "string") return hata(404, "bulunamadi");
      steamid = v.steamid;
    }
    const [sahipC, istekC] = await Promise.all([
      steamJson(o, "/IPlayerService/GetOwnedGames/v1/", {
        key: o.steamAnahtari,
        steamid,
        include_played_free_games: "1",
        include_appinfo: "0",
      }),
      steamJson(o, "/IWishlistService/GetWishlist/v1/", { steamid }),
    ]);
    // Gizli profil: oyun sayısı hiç yok (boş kütüphanede game_count: 0 gelir)
    const sahip = typeof sahipC.game_count === "number" ? appidler(sahipC.games) : null;
    const istek = appidler(istekC.items);
    if (sahip === null && istek.length === 0) return hata(403, "profil_gizli");
    return yanit(200, { sahip, istek });
  } catch (e) {
    if (e instanceof SteamHatasi) return hata(502, "steam_hatasi");
    return hata(502, "steam_hatasi");
  }
}

// Testlerde (STEAM_KUTUPHANE_TEST=1) sunucu başlatılmaz
if (!Deno.env.get("STEAM_KUTUPHANE_TEST")) Deno.serve((req) => isle(req, ortamdan()));
