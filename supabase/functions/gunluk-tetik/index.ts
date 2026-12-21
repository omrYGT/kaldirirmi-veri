// Kaldırır Mı? - Günlük güncelleme tetikleyicisi (Supabase Edge Function: "gunluk-tetik")
//
// Supabase'in saati (pg_cron, sunucu/gunluk_tetik.sql) her gün 11:01 ve 19:00'da (Türkiye) tek kullanımlık bir izin
// açıp bu fonksiyonu çağırır. Fonksiyon izni alırsa GitHub'daki kaldirirmi-veri deposunda gunluk.yml'i
// kaynak=zamanli ile çalıştırır (workflow_dispatch API'si; token'da sadece "Actions: write" yeter).
//
// - İzin veritabanında atomik tüketilir (public.gunluk_tetik_al()). Açık izin yoksa hiçbir şey yapılmaz; fonksiyon
//   adresini başkası çağırsa da kendi başına tetikleyemez.
// - GitHub'a gönderilemezse izin geri verilir (gunluk_tetik_birak); veritabanı 5 ve 10 dakika sonra yeniden dener.
// - GitHub token'ı SADECE Supabase'deki "GITHUB_TOKEN" secret'ında durur (oyun-istegi ile aynı); koda, veritabanına,
//   yanıta, loga yazılmaz.
// - JWT doğrulaması kapalı yayınlanır (pg_cron anahtar göndermez): --no-verify-jwt.

const DEPO = "omrYGT/kaldirirmi-veri";
const WORKFLOW = "gunluk.yml";
const DAL = "main";
const SURE_MS = 10_000; // her ağ isteği için; yanıtsız kalan istek izni geri vermeyi engellemesin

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

  /** Yanıt durumunu ve gövdesini döner; ulaşılamazsa durum 0. Hata metni bilerek taşınmaz (anahtar sızmasın). */
  const gonder = async (url: string, headers: Record<string, string>, govde: unknown) => {
    try {
      const y = await o.fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json", ...headers },
        body: JSON.stringify(govde),
        signal: AbortSignal.timeout(SURE_MS),
      });
      return { ok: y.ok, durum: y.status, metin: await y.text() };
    } catch {
      return { ok: false, durum: 0, metin: "" };
    }
  };
  const rpc = (ad: string) => gonder(`${o.supabaseUrl}/rest/v1/rpc/${ad}`, { apikey: o.anahtar! }, {});

  const izin = await rpc("gunluk_tetik_al");
  if (!izin.ok) return yanit(502, { tetiklendi: false, hata: `Veritabanı yanıtı ${izin.durum || "yok"}` });
  if (izin.metin.trim() !== "true") return yanit(200, { tetiklendi: false, neden: "Açık izin yok" });

  const g = await gonder(`https://api.github.com/repos/${DEPO}/actions/workflows/${WORKFLOW}/dispatches`, {
    Authorization: `Bearer ${o.githubToken}`,
    Accept: "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": "kaldirirmi-gunluk-tetik",
  }, { ref: DAL, inputs: { kaynak: "zamanli" } });
  if (!g.ok) {
    const birak = await rpc("gunluk_tetik_birak");
    console.error(`GitHub yanıtı ${g.durum || "yok"}; izin ${birak.ok ? "geri verildi" : "geri VERİLEMEDİ"}`);
    return yanit(502, { tetiklendi: false, hata: `GitHub yanıtı ${g.durum || "yok"}` });
  }
  return yanit(200, { tetiklendi: true });
}

// Testlerde (GUNLUK_TETIK_TEST=1) sunucu başlatılmaz
if (!Deno.env.get("GUNLUK_TETIK_TEST")) Deno.serve((req) => isle(req, ortamdan()));
