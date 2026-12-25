-- Kaldırır Mı? — ortak FPS bildirimleri (v1)
-- NOT: Yeni (sıfırdan) kurulumda önce bu dosyayı, sonra guncelleme_v2_cozunurluk.sql dosyasını çalıştır.
-- Uygulama tabloya doğrudan erişemez; sadece aşağıdaki 4 fonksiyonu çağırabilir.
-- Veri silmez; ama guncelleme_v3_v4_ve_koruma.sql uygulanmış veritabanında TEKRAR ÇALIŞTIRMA: fps_bildir'i
-- 5 sütunlu "on conflict" ile geri yazar, tablodaki 8 sütunlu benzersiz kısıtla eşleşmez ve her çağrı hata verir.
-- Yanlışlıkla çalıştırılırsa ardından guncelleme_v2_cozunurluk.sql değil, doğrudan v3 dosyasını çalıştır.

create table if not exists public.fps_bildirimleri (
  id bigint generated always as identity primary key,
  olusturma timestamptz not null default now(),
  cihaz uuid not null,                      -- uygulama kurulumuna özel rastgele kimlik (kişisel bilgi değil)
  oyun_id integer not null,
  gpu text not null check (char_length(gpu) between 2 and 80),
  gpu_watt smallint check (gpu_watt between 10 and 250),
  cpu text not null check (char_length(cpu) between 2 and 80),
  ram smallint not null check (ram between 2 and 256),
  ayar text not null check (ayar in ('dusuk', 'orta', 'yuksek', 'ultra')),
  olcekleme text not null check (olcekleme in ('kapali', 'kalite', 'dengeli', 'performans', 'ultraPerformans')),
  fps smallint not null check (fps between 1 and 1000),
  surum text check (char_length(surum) <= 20),
  unique (cihaz, oyun_id, gpu, ayar, olcekleme)
);

create index if not exists fps_bildirimleri_oyun on public.fps_bildirimleri (oyun_id);

alter table public.fps_bildirimleri enable row level security;
revoke all on table public.fps_bildirimleri from anon, authenticated;

-- 1) Bildirim gönder (aynı cihaz aynı oyun+kart+ayar için tekrar gönderirse eskisinin üzerine yazılır)
create or replace function public.fps_bildir(
  p_cihaz uuid, p_oyun_id integer, p_gpu text, p_gpu_watt smallint, p_cpu text, p_ram smallint,
  p_ayar text, p_olcekleme text, p_fps smallint, p_surum text)
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  if (select count(*) from public.fps_bildirimleri
      where cihaz = p_cihaz and olusturma > now() - interval '1 day') >= 30 then
    raise exception 'gunluk_sinir';
  end if;
  insert into public.fps_bildirimleri (cihaz, oyun_id, gpu, gpu_watt, cpu, ram, ayar, olcekleme, fps, surum)
  values (p_cihaz, p_oyun_id, p_gpu, p_gpu_watt, p_cpu, p_ram, p_ayar, p_olcekleme, p_fps, p_surum)
  on conflict (cihaz, oyun_id, gpu, ayar, olcekleme)
  do update set fps = excluded.fps, gpu_watt = excluded.gpu_watt, cpu = excluded.cpu,
                ram = excluded.ram, surum = excluded.surum, olusturma = now();
end;
$$;

-- 2) Bir oyunun özeti. Aynı kartın farklı VRAM sürümleri (ör. RTX 3050 Laptop 4GB / 6GB) bir "aile" sayılır.
--    Ailede aynı ayar + ölçekleme için en az 3 farklı cihazdan veri varsa, ailedeki her kartın
--    ortanca FPS'i ayrı ayrı döner; uygulama bunları kartlar arası güç farkına göre ölçekleyip birleştirir.
create or replace function public.fps_ozeti(p_oyun_id integer)
returns table (gpu text, ayar text, olcekleme text, fps_ortanca real, cihaz_sayisi integer)
language sql
stable
security definer
set search_path = ''
as $$
  with b as (
    select x.gpu, x.ayar, x.olcekleme, x.fps, x.cihaz,
           regexp_replace(x.gpu, '\s+\d+(\.\d+)?\s*GB$', '', 'i') as aile
    from public.fps_bildirimleri x
    where x.oyun_id = p_oyun_id
  ), yeterli as (
    select b.aile, b.ayar, b.olcekleme
    from b
    group by b.aile, b.ayar, b.olcekleme
    having count(distinct b.cihaz) >= 3
  )
  select b.gpu, b.ayar, b.olcekleme,
         (percentile_cont(0.5) within group (order by b.fps))::real,
         count(distinct b.cihaz)::integer
  from b
  join yeterli y on y.aile = b.aile and y.ayar = b.ayar and y.olcekleme = b.olcekleme
  group by b.gpu, b.ayar, b.olcekleme;
$$;

-- 3) Kullanıcının kendi verilerini silmesi (Hakkında > Verilerimi sil)
--    tahmin_oylari ve oyun_istekleri tablolarını v3 dosyası kurar; varsa onlar da silinir. Böylece bu dosya
--    yanlışlıkla yeniden çalıştırılırsa v3'teki fps_sil ile çelişmez.
create or replace function public.fps_sil(p_cihaz uuid)
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  delete from public.fps_bildirimleri where cihaz = p_cihaz;
  if to_regclass('public.tahmin_oylari') is not null then
    delete from public.tahmin_oylari where cihaz = p_cihaz;
  end if;
  if to_regclass('public.oyun_istekleri') is not null then
    delete from public.oyun_istekleri where cihaz = p_cihaz;
  end if;
  if to_regclass('public.parca_istekleri') is not null then
    delete from public.parca_istekleri where cihaz = p_cihaz;
  end if;
end;
$$;

-- 4) Kullanıcının bir oyundaki ölçümünü silmesi
create or replace function public.fps_sil_oyun(p_cihaz uuid, p_oyun_id integer)
returns void
language sql
security definer
set search_path = ''
as $$
  delete from public.fps_bildirimleri where cihaz = p_cihaz and oyun_id = p_oyun_id;
$$;

revoke all on function public.fps_bildir(uuid, integer, text, smallint, text, smallint, text, text, smallint, text) from public;
revoke all on function public.fps_ozeti(integer) from public;
revoke all on function public.fps_sil(uuid) from public;
revoke all on function public.fps_sil_oyun(uuid, integer) from public;
grant execute on function public.fps_bildir(uuid, integer, text, smallint, text, smallint, text, text, smallint, text) to anon, authenticated;
grant execute on function public.fps_ozeti(integer) to anon, authenticated;
grant execute on function public.fps_sil(uuid) to anon, authenticated;
grant execute on function public.fps_sil_oyun(uuid, integer) to anon, authenticated;
