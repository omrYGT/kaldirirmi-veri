-- Kaldırır Mı? - Oyun isteği gelince GitHub'daki "Oyun istekleri" işini tetikleme (en fazla 30 dakikada bir)
-- Supabase > SQL Editor'de bir kez çalıştırılır. Tekrar çalıştırmak zararsızdır.
--
-- Akış: uygulama oyun_iste() ile public.oyun_istekleri'ne yeni satır yazar
--   -> tetikleyici (oyun_istegi_bildir) pg_net ile Edge Function'ı "oyun-istegi" çağırır (istek kaydını bekletmez)
--   -> Edge Function oyun_istegi_tetik_al() ile 30 dakikalık sırayı alırsa GitHub'da oyun_istegi.yml'i çalıştırır.
-- GitHub token'ı burada YOK: sadece Edge Function'ın "GITHUB_TOKEN" secret'ında durur.

-- pg_net: veritabanından arka planda HTTP isteği (Supabase'in resmî eklentisi). "extensions" şemasına kurulur
-- (public'e kurulursa Supabase güvenlik denetimi uyarır). Fonksiyonları her durumda "net" şemasındadır.
create extension if not exists pg_net with schema extensions;

-- Son tetikleme zamanları. RLS açık ve politika yok: uygulama (anon) okuyamaz, yazamaz.
create table if not exists public.tetikler (
  ad  text primary key,
  son timestamptz not null default '-infinity'
);
alter table public.tetikler enable row level security;
revoke all on table public.tetikler from anon, authenticated;
insert into public.tetikler (ad) values ('oyun_istegi') on conflict (ad) do nothing;

-- 30 dakika dolduysa VE son tetiklemeden bu yana gerçekten yeni bir oyun isteği geldiyse sırayı alır
-- (son = şimdi) ve true döner; aksi halde false. Tek UPDATE: aynı anda gelen iki çağrıdan sadece biri true alır
-- ve veritabanına yeni istek düşmeden dışarıdan yapılan çağrılar GitHub Actions'ı tetikleyemez.
-- Parça istekleri de sayılır (tablo sunucu/parca_istegi.sql ile gelir; o dosyadaki tanımın aynısı).
-- Sadece Edge Function (gizli anahtar, service_role) çağırabilir.
create or replace function public.oyun_istegi_tetik_al()
returns boolean
language plpgsql
security definer
set search_path = ''
as $$
begin
  if to_regclass('public.parca_istekleri') is null then
    update public.tetikler t set son = now()
    where t.ad = 'oyun_istegi' and t.son <= now() - interval '30 minutes'
      and exists (select 1 from public.oyun_istekleri i
                  where i.olusturma > greatest(t.son, now() - interval '24 hours'));
  else
    update public.tetikler t set son = now()
    where t.ad = 'oyun_istegi' and t.son <= now() - interval '30 minutes'
      and (exists (select 1 from public.oyun_istekleri i
                   where i.olusturma > greatest(t.son, now() - interval '24 hours'))
           or exists (select 1 from public.parca_istekleri p
                      where p.olusturma > greatest(t.son, now() - interval '24 hours')));
  end if;
  return found;
end;
$$;

-- GitHub'a gönderilemediyse sırayı 31 dakika geriye alır (son 24 saatteki gerçek istek hâlâ beklediği için
-- bir sonraki deneme hemen çalışabilir, ama eski kayıtlardan sahte tetikleme olmaz).
create or replace function public.oyun_istegi_tetik_birak()
returns void
language sql
security definer
set search_path = ''
as $$
  update public.tetikler set son = now() - interval '31 minutes' where ad = 'oyun_istegi';
$$;

revoke all on function public.oyun_istegi_tetik_al() from public, anon, authenticated;
revoke all on function public.oyun_istegi_tetik_birak() from public, anon, authenticated;
grant execute on function public.oyun_istegi_tetik_al() to service_role;
grant execute on function public.oyun_istegi_tetik_birak() to service_role;

-- Yeni istek satırında Edge Function'ı çağırır. 30 dakika dolmadıysa hiç çağırmaz (asıl kontrol yine
-- fonksiyonda, atomik). Hata olursa (pg_net yoksa vb.) istek kaydı ASLA bozulmaz.
create or replace function public.oyun_istegi_bildir()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  if exists (select 1 from public.tetikler
             where ad = 'oyun_istegi' and son > now() - interval '30 minutes') then
    return null;
  end if;
  perform net.http_post(
    url := 'https://esripzpafrwdqnhotfaq.supabase.co/functions/v1/oyun-istegi',
    body := '{}'::jsonb,
    headers := jsonb_build_object('Content-Type', 'application/json'),
    timeout_milliseconds := 5000
  );
  return null;
exception when others then
  return null;
end;
$$;
revoke all on function public.oyun_istegi_bildir() from public, anon, authenticated;

drop trigger if exists oyun_istegi_bildir on public.oyun_istekleri;
create trigger oyun_istegi_bildir
  after insert on public.oyun_istekleri
  for each row execute function public.oyun_istegi_bildir();
