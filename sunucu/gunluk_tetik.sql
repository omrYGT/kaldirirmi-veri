-- Kaldırır Mı? - "Günlük güncelleme"yi her gün 11:01 ve 19:00'da (Türkiye) başlatma
-- Supabase > SQL Editor'de bir kez çalıştırılır. Tekrar çalıştırmak zararsızdır (işler çoğalmaz).
-- ÖNCE "gunluk-tetik" Edge Function'ı yayınlanmış olmalı.
--
-- Neden: GitHub'ın kendi zamanlaması (schedule) saatlerce gecikebiliyor. Saati Supabase tutar, GitHub yalnız çalıştırır.
-- Akış: pg_cron -> gunluk_tetikle(): tek kullanımlık izin açar, pg_net ile Edge Function'ı "gunluk-tetik" çağırır
--   -> Edge Function gunluk_tetik_al() ile izni tüketir ve GitHub'da gunluk.yml'i başlatır (kaynak=zamanli)
--   -> GitHub'a gönderilemezse gunluk_tetik_birak() izni geri verir; 5 ve 10 dakika sonra yeniden denenir.
-- Fonksiyon adresini başkası çağırsa da açık izin olmadan hiçbir şey olmaz.
-- GitHub token'ı burada YOK: sadece Edge Function'ın "GITHUB_TOKEN" secret'ında durur.

-- pg_cron: veritabanının saati. Yalnız kurulu değilse kurulur (izinler Supabase'in kurulum belgesindeki gibi).
do $$
begin
  if not exists (select 1 from pg_extension where extname = 'pg_cron') then
    create extension pg_cron with schema pg_catalog;
    grant usage on schema cron to postgres;
    grant all privileges on all tables in schema cron to postgres;
  end if;
end;
$$;
create extension if not exists pg_net with schema extensions;

-- Tablo oyun_istegi_tetik.sql ile aynı (varsa dokunulmaz). RLS açık ve politika yok: uygulama okuyamaz, yazamaz.
create table if not exists public.tetikler (
  ad  text primary key,
  son timestamptz not null default '-infinity'
);
alter table public.tetikler enable row level security;
revoke all on table public.tetikler from anon, authenticated;
alter table public.tetikler add column if not exists izin timestamptz;                       -- iznin açıldığı an
alter table public.tetikler add column if not exists izin_acik boolean not null default false;  -- henüz kullanılmadı
alter table public.tetikler add column if not exists kalan smallint not null default 0;      -- kalan yeniden deneme
insert into public.tetikler (ad) values ('gunluk') on conflict (ad) do nothing;

-- İzni tüketir: açık ve en fazla 10 dakikalıksa kapatıp true döner. Tek UPDATE: aynı anda gelen iki çağrıdan
-- sadece biri true alır. Sadece Edge Function (gizli anahtar, service_role) çağırabilir.
create or replace function public.gunluk_tetik_al()
returns boolean
language sql
security definer
set search_path = ''
as $$
  with alinan as (
    update public.tetikler set izin_acik = false, son = now()
    where ad = 'gunluk' and izin_acik and izin > now() - interval '10 minutes'
    returning 1
  )
  select exists (select 1 from alinan);
$$;

-- GitHub'a gönderilemediyse izni geri verir. Açılış anı değişmez: 10 dakikalık süre uzamaz.
create or replace function public.gunluk_tetik_birak()
returns void
language sql
security definer
set search_path = ''
as $$
  update public.tetikler set izin_acik = true where ad = 'gunluk';
$$;

-- Edge Function'ı çağırır. pg_net isteği işlem bitince (izin kaydedildikten sonra) yola çıkar. Hata olursa izin ve
-- yeniden deneme bozulmaz, yalnız uyarı yazılır.
create or replace function public.gunluk_tetik_gonder()
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  perform net.http_post(
    url := 'https://esripzpafrwdqnhotfaq.supabase.co/functions/v1/gunluk-tetik',
    body := '{}'::jsonb,
    headers := jsonb_build_object('Content-Type', 'application/json'),
    timeout_milliseconds := 30000
  );
exception when others then
  raise warning 'gunluk-tetik çağrılamadı: %', sqlerrm;
end;
$$;

-- Verilen andan 5 ve 10 dakika sonrasının cron yazımı (UTC). Örnek: 08:01 -> "6,11 8,8 * * *"
create or replace function public.gunluk_tekrar_plani(an timestamptz)
returns text
language sql
immutable
set search_path = ''
as $$
  select format('%s,%s %s,%s * * *',
    extract(minute from b)::int, extract(minute from o)::int, extract(hour from b)::int, extract(hour from o)::int)
  from (select (an + interval '5 minutes') at time zone 'UTC' as b,
               (an + interval '10 minutes') at time zone 'UTC' as o) t;
$$;

-- Yeniden deneme (geçici "gunluk-tekrar" işi). İzin hâlâ açıksa önceki deneme başarısızdır: izni tazeleyip yeniden
-- çağırır. İzin kullanıldıysa (başarılı) ya da deneme hakkı bittiyse geçici işi siler.
create or replace function public.gunluk_tekrar()
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  hak smallint;
begin
  update public.tetikler set izin = now(), kalan = kalan - 1
  where ad = 'gunluk' and izin_acik and kalan > 0
  returning kalan into hak;
  if found then
    perform public.gunluk_tetik_gonder();
  end if;
  if coalesce(hak, 0) = 0 then
    perform cron.unschedule(jobid) from cron.job where jobname = 'gunluk-tekrar';
  end if;
end;
$$;

-- Günlük tetik: izni açar, iki yeniden denemeyi kurar, Edge Function'ı çağırır.
create or replace function public.gunluk_tetikle()
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  update public.tetikler set izin = now(), izin_acik = true, kalan = 2 where ad = 'gunluk';
  perform cron.schedule('gunluk-tekrar', public.gunluk_tekrar_plani(now()), 'select public.gunluk_tekrar()');
  perform public.gunluk_tetik_gonder();
end;
$$;

-- Uygulama rolleri hiçbirini çağıramaz; service_role yalnız al / birak. Diğerlerini pg_cron (postgres) çalıştırır.
revoke all on function public.gunluk_tetik_al() from public, anon, authenticated;
revoke all on function public.gunluk_tetik_birak() from public, anon, authenticated;
grant execute on function public.gunluk_tetik_al() to service_role;
grant execute on function public.gunluk_tetik_birak() to service_role;
revoke all on function public.gunluk_tetik_gonder() from public, anon, authenticated, service_role;
revoke all on function public.gunluk_tekrar_plani(timestamptz) from public, anon, authenticated, service_role;
revoke all on function public.gunluk_tekrar() from public, anon, authenticated, service_role;
revoke all on function public.gunluk_tetikle() from public, anon, authenticated, service_role;

-- Saatler UTC (Türkiye = UTC+3, yaz saati yok). Aynı adla yeniden kurulan iş güncellenir, çoğalmaz.
select cron.schedule('gunluk-ogle', '1 8 * * *', 'select public.gunluk_tetikle()');     -- 11:01 Türkiye
select cron.schedule('gunluk-aksam', '0 16 * * *', 'select public.gunluk_tetikle()');   -- 19:00 Türkiye
