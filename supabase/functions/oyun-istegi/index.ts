// Kaldırır Mı? - Oyun isteği tetikleyicisi (Supabase Edge Function: "oyun-istegi")
//
// Uygulamadan yeni bir oyun isteği kaydedilince veritabanı tetikleyicisi (sunucu/oyun_istegi_tetik.sql) bu fonksiyonu
// çağırır. Fonksiyon, son tetiklemeden bu yana 30 dakika geçtiyse GitHub'daki kaldirirmi-veri deposunda
// .github/workflows/oyun_istegi.yml'i çalıştırır (workflow_dispatch API'si).
// Neden repository_dispatch değil: GitHub'da repository_dispatch için token'a "Contents: write" gerekir (depoya kod
// yazabilir). workflow_dispatch API'si ise sadece "Actions: write" ister; token'ın yetkisi böylece en dar kalır.
// Workflow repository_dispatch ("oyun_istegi") ile de çalışır; ileride Contents yetkili bir araç kullanılırsa diye.
//
// - 30 dakika sınırı veritabanında, tek adımda (atomik) kontrol edilir: public.tetikler tablosu,
//   public.oyun_istegi_tetik_al() fonksiyonu. Fonksiyon adresini başkası çağırsa da 30 dakikada en fazla bir
//   tetikleme olur. GitHub'a gönderilemezse süre geri alınır (bir sonraki istek yeniden dener).
// - GitHub token'ı SADECE Supabase'deki "GITHUB_TOKEN" secret'ında durur; koda, veritabanına, yanıta, loga yazılmaz.
//   Token yalnızca bu depo için "Actions: write" yetkili fine-grained token olmalı.
// - Veritabanına Supabase'in kendiliğinden verdiği gizli anahtarla (SUPABASE_SECRET_KEYS, yoksa eski
//   SUPABASE_SERVICE_ROLE_KEY) "apikey" başlığıyla bağlanılır.
// - JWT doğrulaması kapalı yayınlanır (veritabanı tetikleyicisi anahtar göndermez): --no-verify-jwt.

const DEPO = "omrYGT/kaldirirmi-veri";
const WORKFLOW = "oyun_istegi.yml";
const DAL = "main";

export type Ortam = {
  githubToken?: string;
  supabaseUrl?: string;
  anahtar?: string; // Supabase gizli anahtarı (sadece veritabanı fonksiyonlarını çağırmak için)
  fetch: typeof fetch;
};

/** Ayarları Supabase'in ortam değişkenlerinden okur. */
export function ortamdan(): Ortam {
  let anahtar: string | undefined;
  try {
    anahtar = JSON.parse(Deno.env.get("SUPABASE_SECRET_KEYS") ?? "{}")["default"];
  } catch {
    anahtar = undefined;
  }
  return {
    githubToken: Deno.env.get("GITHUB_TOKEN"),
    supabaseUrl: Deno.env.get("SUPABASE_URL"),
    anahtar: anahtar ?? Deno.env.get("SUPABASE_SERVICE_ROLE_KEY"),
    fetch,
  };
}

function yanit(durum: number, govde: Record<string, unknown>): Response {
  return new Response(JSON.stringify(govde), { status: durum, headers: { "Content-Type": "application/json" } });
}

export async function isle(req: Request, o: Ortam): Promise<Response> {
  if (req.method !== "POST") return yanit(405, { hata: "Sadece POST" });
  if (!o.githubToken || !o.supabaseUrl || !o.anahtar) return yanit(500, { hata: "Ayar eksik (GITHUB_TOKEN?)" });

  const rpc = (ad: string) =>
    o.fetch(`${o.supabaseUrl}/rest/v1/rpc/${ad}`, {
      method: "POST",
      headers: { apikey: o.anahtar!, "Content-Type": "application/json" },
      body: "{}",
    });

  // 30 dakika dolduysa sırayı al (veritabanında atomik: aynı anda gelen iki istekten sadece biri alır)
  const izin = await rpc("oyun_istegi_tetik_al");
  if (!izin.ok) return yanit(502, { tetiklendi: false, hata: `Veritabanı yanıtı ${izin.status}` });
  if ((await izin.json()) !== true) {
    return yanit(200, { tetiklendi: false, neden: "Son 30 dakikada zaten tetiklendi" });
  }

  let durum = 0;
  try {
    const g = await o.fetch(`https://api.github.com/repos/${DEPO}/actions/workflows/${WORKFLOW}/dispatches`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${o.githubToken}`,
        Accept: "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "kaldirirmi-oyun-istegi",
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ ref: DAL }),
    });
    durum = g.status;
    await g.body?.cancel();
  } catch {
    durum = 0;
  }
  if (durum !== 204) {
    // Gönderilemedi: süreyi geri al, bir sonraki istek yeniden denesin
    await rpc("oyun_istegi_tetik_birak").catch(() => undefined);
    return yanit(502, { tetiklendi: false, hata: `GitHub yanıtı ${durum || "yok"}` });
  }
  return yanit(200, { tetiklendi: true });
}

// Testlerde (OYUN_ISTEGI_TEST=1) sunucu başlatılmaz
if (!Deno.env.get("OYUN_ISTEGI_TEST")) Deno.serve((req) => isle(req, ortamdan()));
