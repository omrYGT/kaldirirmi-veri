// Kullanım (kaldirirmi-veri klasöründe):
//   OYUN_ISTEGI_TEST=1 deno test --allow-env supabase/functions/oyun-istegi/index_test.ts
import { isle, type Ortam } from "./index.ts";

function esit(a: unknown, b: unknown, mesaj = "") {
  if (JSON.stringify(a) !== JSON.stringify(b)) throw new Error(`${mesaj} beklenen ${JSON.stringify(b)}, gelen ${JSON.stringify(a)}`);
}

type Cagri = { url: string; init?: RequestInit };

/** Sahte ağ: veritabanı izni ve GitHub yanıtı ayarlanır, bütün çağrılar kaydedilir. */
function ortam(izin: unknown, githubDurum = 204, ek: Partial<Ortam> = {}) {
  const cagrilar: Cagri[] = [];
  const sahte = (async (url: string | URL | Request, init?: RequestInit) => {
    const u = String(url);
    cagrilar.push({ url: u, init });
    if (u.endsWith("/rpc/oyun_istegi_tetik_al")) return new Response(JSON.stringify(izin), { status: 200 });
    if (u.endsWith("/rpc/oyun_istegi_tetik_birak")) return new Response("null", { status: 200 });
    if (u.startsWith("https://api.github.com/")) {
      if (githubDurum < 0) throw new Error("ağ yok");
      return new Response(null, { status: githubDurum });
    }
    throw new Error("beklenmeyen adres " + u);
  }) as typeof fetch;
  const o: Ortam = { githubToken: "ghp_GIZLI", supabaseUrl: "https://proje.supabase.co", anahtar: "sb_secret_X", fetch: sahte, ...ek };
  return { o, cagrilar };
}

const post = () => new Request("https://proje.supabase.co/functions/v1/oyun-istegi", { method: "POST", body: "{}" });

Deno.test("30 dakika dolduysa GitHub'da oyun_istegi.yml çalıştırılır (workflow_dispatch: sadece Actions: write)", async () => {
  const { o, cagrilar } = ortam(true);
  const y = await isle(post(), o);
  esit(y.status, 200);
  esit(await y.json(), { tetiklendi: true });
  esit(cagrilar.map((c) => c.url), [
    "https://proje.supabase.co/rest/v1/rpc/oyun_istegi_tetik_al",
    "https://api.github.com/repos/omrYGT/kaldirirmi-veri/actions/workflows/oyun_istegi.yml/dispatches",
  ]);
  // Veritabanına gizli anahtar sadece apikey başlığında (Authorization yok)
  const db = new Headers(cagrilar[0].init!.headers);
  esit([db.get("apikey"), db.get("authorization")], ["sb_secret_X", null]);
  const gh = new Headers(cagrilar[1].init!.headers);
  esit(gh.get("authorization"), "Bearer ghp_GIZLI");
  esit(gh.get("x-github-api-version"), "2022-11-28");
  esit(JSON.parse(String(cagrilar[1].init!.body)), { ref: "main" });
});

Deno.test("Son 30 dakikada tetiklendiyse GitHub'a hiç gidilmez", async () => {
  const { o, cagrilar } = ortam(false);
  const y = await isle(post(), o);
  esit(y.status, 200);
  esit((await y.json()).tetiklendi, false);
  esit(cagrilar.length, 1);
});

Deno.test("GitHub kabul etmezse ya da ulaşılamazsa süre geri alınır; token yanıtta görünmez", async () => {
  for (const durum of [401, 404, -1]) {
    const { o, cagrilar } = ortam(true, durum);
    const y = await isle(post(), o);
    const metin = await y.text();
    esit(y.status, 502);
    esit(cagrilar.at(-1)!.url, "https://proje.supabase.co/rest/v1/rpc/oyun_istegi_tetik_birak");
    if (metin.includes("ghp_GIZLI") || metin.includes("sb_secret_X")) throw new Error("anahtar yanıtta: " + metin);
  }
});

Deno.test("Sadece POST; ayar eksikse çalışmaz", async () => {
  const { o, cagrilar } = ortam(true);
  esit((await isle(new Request("https://x/", { method: "GET" }), o)).status, 405);
  esit((await isle(post(), { ...o, githubToken: undefined })).status, 500);
  esit((await isle(post(), { ...o, anahtar: undefined })).status, 500);
  esit(cagrilar.length, 0);
});

Deno.test("Veritabanı hata verirse tetiklenmez", async () => {
  const { o } = ortam(true);
  const bozuk = (async () => new Response("x", { status: 500 })) as typeof fetch;
  const y = await isle(post(), { ...o, fetch: bozuk });
  esit(y.status, 502);
});
