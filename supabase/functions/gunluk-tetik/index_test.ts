// Kullanım (kaldirirmi-veri klasöründe):
//   GUNLUK_TETIK_TEST=1 deno test --allow-env supabase/functions/gunluk-tetik/index_test.ts
import { isle, type Ortam } from "./index.ts";

function esit(a: unknown, b: unknown, mesaj = "") {
  if (JSON.stringify(a) !== JSON.stringify(b)) throw new Error(`${mesaj} beklenen ${JSON.stringify(b)}, gelen ${JSON.stringify(a)}`);
}

type Cagri = { url: string; init?: RequestInit };
const AL = "https://proje.supabase.co/rest/v1/rpc/gunluk_tetik_al";
const BIRAK = "https://proje.supabase.co/rest/v1/rpc/gunluk_tetik_birak";
const GITHUB = "https://api.github.com/repos/omrYGT/kaldirirmi-veri/actions/workflows/gunluk.yml/dispatches";

/** Sahte ağ: veritabanı izni ve GitHub yanıtı ayarlanır, bütün çağrılar kaydedilir. */
function ortam(izin: unknown, githubDurum = 204, ek: Partial<Ortam> = {}) {
  const cagrilar: Cagri[] = [];
  const sahte = (async (url: string | URL | Request, init?: RequestInit) => {
    const u = String(url);
    cagrilar.push({ url: u, init });
    if (u === AL) return new Response(JSON.stringify(izin), { status: 200 });
    if (u === BIRAK) return new Response(null, { status: 204 });
    if (u === GITHUB) {
      if (githubDurum < 0) throw new Error("ağ yok ghp_GIZLI");
      return new Response(null, { status: githubDurum });
    }
    throw new Error("beklenmeyen adres " + u);
  }) as typeof fetch;
  const o: Ortam = { githubToken: "ghp_GIZLI", supabaseUrl: "https://proje.supabase.co", anahtar: "sb_secret_X", fetch: sahte, ...ek };
  return { o, cagrilar };
}

const post = () => new Request("https://proje.supabase.co/functions/v1/gunluk-tetik", { method: "POST", body: "{}" });

/** isle() çalışırken konsola yazılan her şeyi toplar. */
async function konsolla(is: () => Promise<Response>): Promise<[Response, string]> {
  const asil = { ...console };
  const satirlar: string[] = [];
  for (const ad of ["log", "info", "warn", "error", "debug"] as const) {
    console[ad] = (...a: unknown[]) => void satirlar.push(a.map(String).join(" "));
  }
  try {
    return [await is(), satirlar.join("\n")];
  } finally {
    Object.assign(console, asil);
  }
}

Deno.test("İzin varsa gunluk.yml kaynak=zamanli ile başlatılır", async () => {
  const { o, cagrilar } = ortam(true);
  const y = await isle(post(), o);
  esit(y.status, 200);
  esit(await y.json(), { tetiklendi: true });
  esit(cagrilar.map((c) => c.url), [AL, GITHUB]);
  // Veritabanına gizli anahtar sadece apikey başlığında (Authorization yok)
  const db = new Headers(cagrilar[0].init!.headers);
  esit([db.get("apikey"), db.get("authorization")], ["sb_secret_X", null]);
  const gh = new Headers(cagrilar[1].init!.headers);
  esit([gh.get("authorization"), gh.get("x-github-api-version")], ["Bearer ghp_GIZLI", "2022-11-28"]);
  esit(cagrilar[1].init!.method, "POST");
  esit(JSON.parse(String(cagrilar[1].init!.body)), { ref: "main", inputs: { kaynak: "zamanli" } });
});

Deno.test("İzin yoksa (kullanılmış, süresi geçmiş) GitHub'a hiç gidilmez", async () => {
  for (const izin of [false, null, "true"]) {
    const { o, cagrilar } = ortam(izin);
    const y = await isle(post(), o);
    esit(y.status, 200);
    esit((await y.json()).tetiklendi, false);
    esit(cagrilar.map((c) => c.url), [AL]);
  }
});

Deno.test("GitHub kabul etmezse ya da ulaşılamazsa izin geri verilir; anahtarlar yanıtta ve logda görünmez", async () => {
  for (const durum of [401, 404, 500, -1]) {
    const { o, cagrilar } = ortam(true, durum);
    const [y, log] = await konsolla(() => isle(post(), o));
    const metin = await y.text() + log;
    esit(y.status, 502);
    esit(cagrilar.map((c) => c.url), [AL, GITHUB, BIRAK]);
    if (metin.includes("ghp_") || metin.includes("sb_secret")) throw new Error("anahtar göründü: " + metin);
  }
});

Deno.test("Yanıt vermeyen GitHub isteği süre sınırıyla kesilir (yoksa izin geri verilemezdi)", async () => {
  const { o, cagrilar } = ortam(true);
  await isle(post(), o);
  if (!(cagrilar[1].init!.signal instanceof AbortSignal)) throw new Error("süre sınırı yok");
});

Deno.test("Sadece POST; ayar eksikse çalışmaz ve izin harcanmaz", async () => {
  const { o, cagrilar } = ortam(true);
  esit((await isle(new Request("https://x/", { method: "GET" }), o)).status, 405);
  esit((await isle(post(), { ...o, githubToken: undefined })).status, 500);
  esit((await isle(post(), { ...o, anahtar: undefined })).status, 500);
  esit(cagrilar.length, 0);
});

Deno.test("Veritabanı hata verirse ya da ulaşılamazsa tetiklenmez", async () => {
  const { o } = ortam(true);
  const bozuk = (async () => new Response("x", { status: 500 })) as typeof fetch;
  esit((await isle(post(), { ...o, fetch: bozuk })).status, 502);
  const yok = (async () => { throw new Error("ağ yok"); }) as typeof fetch;
  esit((await isle(post(), { ...o, fetch: yok })).status, 502);
});
