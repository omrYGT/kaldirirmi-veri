-- Kaldırır Mı? — sunucu güncellemesi v3 + v4, kalibrasyon, oylama, oyun istekleri ve IP hız sınırı
-- Sıfırdan kurulumda sıra:
--   1. kurulum.sql
--   2. guncelleme_v2_cozunurluk.sql
--   3. guncelleme_v3_v4_ve_koruma.sql  (bu dosya)
--   4. oyun_istegi_tetik.sql, guncelleme_v5_laptop_dogrulama.sql, guncelleme_v6_cozunurluk.sql, sonra gunluk_tetik.sql,
--      parca_istegi.sql ve en son guncelleme_v7_bildirim_guvenligi.sql
-- Mevcut canlı veritabanında doğrudan çalıştırmak güvenlidir (var olan tabloları ve verileri silmez). Ama fps_ozeti4, 3 ve
-- 2'yi çözünürlük süzgeci olmadan geri yazar: v6 uygulanmışsa ardından guncelleme_v6_cozunurluk.sql'i, en son da
-- guncelleme_v7_bildirim_guvenligi.sql'i yeniden çalıştır (yoksa sahte bildirim süzgeci devre dışı kalır).

-- ================================================================================================
-- 1) GİZLİLİK DOSTU GÜNLÜK IP HIZ SINIRI (ham IP saklanmaz, sadece günlük tuzlu özet tutulur)
-- ================================================================================================
create table if not exists public.istek_sinirlari (
  gun date not null default (now() at time zone 'utc')::date,
  tur text not null,
  ip_ozet text not null,
  adet integer not null default 1,
  primary key (gun, tur, ip_ozet)
);

alter table public.istek_sinirlari enable row level security;
revoke all on table public.istek_sinirlari from anon, authenticated;

-- Çağrıyı yapan IP'nin o günkü özetini sayar; sınırı aşmadıysa true, aştıysa false döner.
-- SQL Editor gibi başlıksız iç çağrılarda (IP yoksa) true döner.
create or replace function public.ip_hiz_kontrol(p_tur text, p_sinir integer)
returns boolean
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_baslik jsonb;
  v_ip text;
  v_bugun date := (now() at time zone 'utc')::date;
  v_ozet text;
  v_adet integer;
begin
  begin
    v_baslik := coalesce(nullif(current_setting('request.headers', true), ''), '{}')::jsonb;
  exception when others then
    v_baslik := '{}'::jsonb;
  end;

  v_ip := nullif(btrim(split_part(
    coalesce(v_baslik->>'cf-connecting-ip', v_baslik->>'x-forwarded-for', ''), ',', 1
  )), '');

  if v_ip is null then
    return true;
  end if;

  delete from public.istek_sinirlari where gun < v_bugun - 1;
  v_ozet := md5(v_ip || ':' || v_bugun::text);

  insert into public.istek_sinirlari as s (gun, tur, ip_ozet, adet)
  values (v_bugun, p_tur, v_ozet, 1)
  on conflict (gun, tur, ip_ozet)
  do update set adet = s.adet + 1
  returning adet into v_adet;

  return v_adet <= p_sinir;
end;
$$;

revoke all on function public.ip_hiz_kontrol(text, integer) from public, anon, authenticated;

-- ================================================================================================
-- 2) FPS BİLDİRİMLERİ v3 (harita) + v4 (dlss5) SÜTUNLARI VE FONKSİYONLARI
-- ================================================================================================
alter table public.fps_bildirimleri add column if not exists harita text not null default '';
alter table public.fps_bildirimleri add column if not exists dlss5 boolean not null default false;

alter table public.fps_bildirimleri drop constraint if exists fps_bildirimleri_harita_check;
alter table public.fps_bildirimleri
  add constraint fps_bildirimleri_harita_check check (char_length(harita) <= 40 and harita ~ '^[a-z0-9_-]*$');

do $$
declare k text;
begin
  for k in select conname from pg_constraint
           where conrelid = 'public.fps_bildirimleri'::regclass and contype = 'u'
  loop
    execute format('alter table public.fps_bildirimleri drop constraint %I', k);
  end loop;
end $$;

alter table public.fps_bildirimleri
  add constraint fps_bildirimleri_tekil_v4
  unique (cihaz, oyun_id, gpu, ayar, olcekleme, cozunurluk, harita, dlss5);

create or replace function public.fps_bildir4(
  p_cihaz uuid, p_oyun_id integer, p_gpu text, p_gpu_watt smallint, p_cpu text, p_ram smallint,
  p_ayar text, p_olcekleme text, p_fps smallint, p_surum text, p_cozunurluk smallint,
  p_harita text default '', p_dlss5 boolean default false)
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_harita text := lower(btrim(coalesce(p_harita, '')));
  v_dlss5 boolean := coalesce(p_dlss5, false);
begin
  if not public.ip_hiz_kontrol('fps_bildir', 120) then
    raise exception 'gunluk_sinir';
  end if;
  if (select count(*) from public.fps_bildirimleri
      where cihaz = p_cihaz and olusturma > now() - interval '1 day') >= 30 then
    raise exception 'gunluk_sinir';
  end if;

  insert into public.fps_bildirimleri (
    cihaz, oyun_id, gpu, gpu_watt, cpu, ram, ayar, olcekleme, fps, surum, cozunurluk, harita, dlss5
  )
  values (
    p_cihaz, p_oyun_id, p_gpu, p_gpu_watt, p_cpu, p_ram, p_ayar, p_olcekleme, p_fps, p_surum,
    p_cozunurluk, v_harita, v_dlss5
  )
  on conflict (cihaz, oyun_id, gpu, ayar, olcekleme, cozunurluk, harita, dlss5)
  do update set fps = excluded.fps, gpu_watt = excluded.gpu_watt, cpu = excluded.cpu,
                ram = excluded.ram, surum = excluded.surum, olusturma = now();
end;
$$;

create or replace function public.fps_bildir3(
  p_cihaz uuid, p_oyun_id integer, p_gpu text, p_gpu_watt smallint, p_cpu text, p_ram smallint,
  p_ayar text, p_olcekleme text, p_fps smallint, p_surum text, p_cozunurluk smallint,
  p_harita text default '')
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  perform public.fps_bildir4(p_cihaz, p_oyun_id, p_gpu, p_gpu_watt, p_cpu, p_ram,
                             p_ayar, p_olcekleme, p_fps, p_surum, p_cozunurluk, p_harita, false);
end;
$$;

create or replace function public.fps_bildir2(
  p_cihaz uuid, p_oyun_id integer, p_gpu text, p_gpu_watt smallint, p_cpu text, p_ram smallint,
  p_ayar text, p_olcekleme text, p_fps smallint, p_surum text, p_cozunurluk smallint)
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  perform public.fps_bildir4(p_cihaz, p_oyun_id, p_gpu, p_gpu_watt, p_cpu, p_ram,
                             p_ayar, p_olcekleme, p_fps, p_surum, p_cozunurluk, '', false);
end;
$$;

create or replace function public.fps_bildir(
  p_cihaz uuid, p_oyun_id integer, p_gpu text, p_gpu_watt smallint, p_cpu text, p_ram smallint,
  p_ayar text, p_olcekleme text, p_fps smallint, p_surum text)
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  perform public.fps_bildir4(p_cihaz, p_oyun_id, p_gpu, p_gpu_watt, p_cpu, p_ram,
                             p_ayar, p_olcekleme, p_fps, p_surum, 1080::smallint, '', false);
end;
$$;

create or replace function public.fps_ozeti4(p_oyun_id integer)
returns table (
  gpu text, ayar text, olcekleme text, cozunurluk smallint, harita text, dlss5 boolean,
  fps_ortanca real, cihaz_sayisi integer
)
language sql
stable
security definer
set search_path = ''
as $$
  with b as (
    select x.gpu, x.ayar, x.olcekleme, x.cozunurluk, x.harita, x.dlss5, x.fps, x.cihaz,
           regexp_replace(x.gpu, '\s+\d+(\.\d+)?\s*GB$', '', 'i') as aile
    from public.fps_bildirimleri x
    where x.oyun_id = p_oyun_id
  ), yeterli as (
    select b.aile, b.ayar, b.olcekleme, b.cozunurluk, b.harita, b.dlss5
    from b
    group by b.aile, b.ayar, b.olcekleme, b.cozunurluk, b.harita, b.dlss5
    having count(distinct b.cihaz) >= 3
  )
  select b.gpu, b.ayar, b.olcekleme, b.cozunurluk, b.harita, b.dlss5,
         (percentile_cont(0.5) within group (order by b.fps))::real,
         count(distinct b.cihaz)::integer
  from b
  join yeterli y on y.aile = b.aile and y.ayar = b.ayar and y.olcekleme = b.olcekleme
                and y.cozunurluk = b.cozunurluk and y.harita = b.harita and y.dlss5 = b.dlss5
  group by b.gpu, b.ayar, b.olcekleme, b.cozunurluk, b.harita, b.dlss5;
$$;

create or replace function public.fps_ozeti3(p_oyun_id integer)
returns table (
  gpu text, ayar text, olcekleme text, cozunurluk smallint, harita text,
  fps_ortanca real, cihaz_sayisi integer
)
language sql
stable
security definer
set search_path = ''
as $$
  with b as (
    select x.gpu, x.ayar, x.olcekleme, x.cozunurluk, x.harita, x.fps, x.cihaz,
           regexp_replace(x.gpu, '\s+\d+(\.\d+)?\s*GB$', '', 'i') as aile
    from public.fps_bildirimleri x
    where x.oyun_id = p_oyun_id and not x.dlss5
  ), yeterli as (
    select b.aile, b.ayar, b.olcekleme, b.cozunurluk, b.harita
    from b
    group by b.aile, b.ayar, b.olcekleme, b.cozunurluk, b.harita
    having count(distinct b.cihaz) >= 3
  )
  select b.gpu, b.ayar, b.olcekleme, b.cozunurluk, b.harita,
         (percentile_cont(0.5) within group (order by b.fps))::real,
         count(distinct b.cihaz)::integer
  from b
  join yeterli y on y.aile = b.aile and y.ayar = b.ayar and y.olcekleme = b.olcekleme
                and y.cozunurluk = b.cozunurluk and y.harita = b.harita
  group by b.gpu, b.ayar, b.olcekleme, b.cozunurluk, b.harita;
$$;

create or replace function public.fps_ozeti2(p_oyun_id integer)
returns table (gpu text, ayar text, olcekleme text, cozunurluk smallint, fps_ortanca real, cihaz_sayisi integer)
language sql
stable
security definer
set search_path = ''
as $$
  with b as (
    select x.gpu, x.ayar, x.olcekleme, x.cozunurluk, x.fps, x.cihaz,
           regexp_replace(x.gpu, '\s+\d+(\.\d+)?\s*GB$', '', 'i') as aile
    from public.fps_bildirimleri x
    where x.oyun_id = p_oyun_id and x.harita = '' and not x.dlss5
  ), yeterli as (
    select b.aile, b.ayar, b.olcekleme, b.cozunurluk
    from b
    group by b.aile, b.ayar, b.olcekleme, b.cozunurluk
    having count(distinct b.cihaz) >= 3
  )
  select b.gpu, b.ayar, b.olcekleme, b.cozunurluk,
         (percentile_cont(0.5) within group (order by b.fps))::real,
         count(distinct b.cihaz)::integer
  from b
  join yeterli y on y.aile = b.aile and y.ayar = b.ayar and y.olcekleme = b.olcekleme
                and y.cozunurluk = b.cozunurluk
  group by b.gpu, b.ayar, b.olcekleme, b.cozunurluk;
$$;

-- ================================================================================================
-- 3) TOPLULUK KALİBRASYON ÖZETİ (arac/gunluk.py -> motor/topluluk_kalibrasyon.py)
-- ================================================================================================
create or replace function public.kalibrasyon_ozeti(p_en_az integer default 5)
returns table (
  oyun_id integer, gpu text, gpu_watt smallint, cpu text, ram smallint,
  ayar text, harita text, fps real, cihaz_sayisi integer
)
language sql
stable
security definer
set search_path = ''
as $$
  select
    x.oyun_id,
    x.gpu,
    (percentile_cont(0.5) within group (order by x.gpu_watt))::smallint as gpu_watt,
    mode() within group (order by x.cpu) as cpu,
    (percentile_cont(0.5) within group (order by x.ram))::smallint as ram,
    x.ayar,
    x.harita,
    (percentile_cont(0.5) within group (order by x.fps))::real as fps,
    count(distinct x.cihaz)::integer as cihaz_sayisi
  from public.fps_bildirimleri x
  where x.cozunurluk = 1080
    and x.olcekleme = 'kapali'
    and not x.dlss5
  group by x.oyun_id, x.gpu, x.ayar, x.harita
  having count(distinct x.cihaz) >= greatest(coalesce(p_en_az, 5), 3);
$$;

-- ================================================================================================
-- 4) TAHMİN OYLAMA ("Tahmin doğru muydu?" -> lib/sunucu.dart tahmin_oyla)
-- ================================================================================================
create table if not exists public.tahmin_oylari (
  id bigint generated always as identity primary key,
  olusturma timestamptz not null default now(),
  cihaz uuid not null,
  oyun_id integer not null,
  gpu text not null check (char_length(gpu) between 2 and 80),
  cpu text not null check (char_length(cpu) between 2 and 80),
  ram smallint not null check (ram between 2 and 256),
  ayar text not null check (ayar in ('dusuk', 'orta', 'yuksek', 'ultra')),
  cozunurluk smallint not null default 1080 check (cozunurluk in (1080, 1440, 2160)),
  tahmin_fps smallint not null check (tahmin_fps between 1 and 1000),
  oy smallint not null check (oy in (-1, 0, 1)),
  surum text check (char_length(surum) <= 20),
  -- Bir cihazın bir oyuna tek oyu olur (canlı tablodaki benzersiz indeksle aynı). 07.12.2026'ya kadar burada
  -- (cihaz, oyun_id, gpu, ayar, cozunurluk) yazıyordu; tablo zaten var olduğu için uygulanmadı ve
  -- tahmin_oyla'nın "on conflict" hedefi hiçbir indeksle eşleşmedi (5 Aralık'tan beri bütün oylar 400 aldı).
  unique (cihaz, oyun_id)
);

-- Tablo bu dosyadan önce başka bir tanımla kurulduysa: (cihaz, oyun_id) benzersiz indeksi yoksa ekle.
-- "on conflict (cihaz, oyun_id)" bu indekse dayanır; varsa ikinci bir kopya açılmaz.
do $$
begin
  if not exists (
    select 1
    from pg_index i
    where i.indrelid = 'public.tahmin_oylari'::regclass
      and i.indisunique
      and i.indpred is null
      and (select array_agg(a.attname::text order by k.sira)
           from unnest(i.indkey::smallint[]) with ordinality as k(attnum, sira)
           join pg_attribute a on a.attrelid = i.indrelid and a.attnum = k.attnum)
          in (array['cihaz', 'oyun_id'], array['oyun_id', 'cihaz'])
  ) then
    create unique index tahmin_oylari_cihaz_oyun_tekil on public.tahmin_oylari (cihaz, oyun_id);
  end if;
end $$;

alter table public.tahmin_oylari enable row level security;
revoke all on table public.tahmin_oylari from anon, authenticated;

create or replace function public.tahmin_oyla(
  p_cihaz uuid, p_oyun_id integer, p_gpu text, p_cpu text, p_ram smallint,
  p_ayar text, p_cozunurluk smallint, p_tahmin_fps smallint, p_oy smallint, p_surum text)
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  if not public.ip_hiz_kontrol('tahmin_oyla', 180) then
    raise exception 'gunluk_sinir';
  end if;
  if (select count(*) from public.tahmin_oylari
      where cihaz = p_cihaz and olusturma > now() - interval '1 day') >= 60 then
    raise exception 'gunluk_sinir';
  end if;

  insert into public.tahmin_oylari (
    cihaz, oyun_id, gpu, cpu, ram, ayar, cozunurluk, tahmin_fps, oy, surum
  )
  values (
    p_cihaz, p_oyun_id, p_gpu, p_cpu, p_ram, p_ayar, p_cozunurluk, p_tahmin_fps, p_oy, p_surum
  )
  on conflict (cihaz, oyun_id)
  do update set gpu = excluded.gpu, cpu = excluded.cpu, ram = excluded.ram, ayar = excluded.ayar,
                cozunurluk = excluded.cozunurluk, tahmin_fps = excluded.tahmin_fps,
                oy = excluded.oy, surum = excluded.surum, olusturma = now();
end;
$$;

-- ================================================================================================
-- 5) OYUN İSTEKLERİ ("Oyun iste" -> lib/sunucu.dart oyun_iste, arac/gunluk.py oyun_istekleri_ozeti)
-- ================================================================================================
create table if not exists public.oyun_istekleri (
  id bigint generated always as identity primary key,
  olusturma timestamptz not null default now(),
  cihaz uuid not null,
  metin text not null check (char_length(metin) between 2 and 80)
);

create index if not exists oyun_istekleri_olusturma on public.oyun_istekleri (olusturma desc);

alter table public.oyun_istekleri enable row level security;
revoke all on table public.oyun_istekleri from anon, authenticated;

create or replace function public.oyun_iste(p_cihaz uuid, p_metin text)
returns boolean
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_metin text := regexp_replace(btrim(coalesce(p_metin, '')), '\s+', ' ', 'g');
begin
  if char_length(v_metin) < 2 or char_length(v_metin) > 80 then
    return false;
  end if;
  if not public.ip_hiz_kontrol('oyun_iste', 30) then
    return false;
  end if;
  if (select count(*) from public.oyun_istekleri
      where cihaz = p_cihaz and olusturma > now() - interval '1 day') >= 10 then
    return false;
  end if;
  -- Aynı cihaz aynı oyunu son 7 günde zaten istediyse tekrar satır eklemeden kabul edilmiş say
  if exists (
    select 1 from public.oyun_istekleri
    where cihaz = p_cihaz and lower(metin) = lower(v_metin) and olusturma > now() - interval '7 days'
  ) then
    return true;
  end if;

  insert into public.oyun_istekleri (cihaz, metin) values (p_cihaz, v_metin);
  return true;
end;
$$;

drop function if exists public.oyun_istekleri_ozeti(integer);
create or replace function public.oyun_istekleri_ozeti(p_gun integer default 30)
returns table (metin text, kisi integer)
language sql
stable
security definer
set search_path = ''
as $$
  select
    lower(x.metin) as metin,
    count(distinct x.cihaz)::integer as kisi
  from public.oyun_istekleri x
  where x.olusturma > now() - make_interval(days => least(greatest(coalesce(p_gun, 30), 1), 90))
  group by lower(x.metin)
  order by count(distinct x.cihaz) desc, max(x.olusturma) desc
  limit 500;
$$;

-- Kullanıcının verilerini silme fonksiyonları oyları da temizlesin (fps_sil oyun isteklerini de)
create or replace function public.fps_sil(p_cihaz uuid)
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  delete from public.fps_bildirimleri where cihaz = p_cihaz;
  delete from public.tahmin_oylari where cihaz = p_cihaz;
  delete from public.oyun_istekleri where cihaz = p_cihaz;
  if to_regclass('public.parca_istekleri') is not null then   -- parca_istegi.sql ile gelir
    delete from public.parca_istekleri where cihaz = p_cihaz;
  end if;
end;
$$;

create or replace function public.fps_sil_oyun(p_cihaz uuid, p_oyun_id integer)
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  delete from public.fps_bildirimleri where cihaz = p_cihaz and oyun_id = p_oyun_id;
  delete from public.tahmin_oylari where cihaz = p_cihaz and oyun_id = p_oyun_id;
end;
$$;

-- ================================================================================================
-- 6) İZİNLER
-- ================================================================================================
revoke all on function public.fps_bildir4(uuid, integer, text, smallint, text, smallint, text, text, smallint, text, smallint, text, boolean) from public;
revoke all on function public.fps_bildir3(uuid, integer, text, smallint, text, smallint, text, text, smallint, text, smallint, text) from public;
revoke all on function public.fps_ozeti4(integer) from public;
revoke all on function public.fps_ozeti3(integer) from public;
revoke all on function public.kalibrasyon_ozeti(integer) from public;
revoke all on function public.tahmin_oyla(uuid, integer, text, text, smallint, text, smallint, smallint, smallint, text) from public;
revoke all on function public.oyun_iste(uuid, text) from public;
revoke all on function public.oyun_istekleri_ozeti(integer) from public;

grant execute on function public.fps_bildir4(uuid, integer, text, smallint, text, smallint, text, text, smallint, text, smallint, text, boolean) to anon, authenticated;
grant execute on function public.fps_bildir3(uuid, integer, text, smallint, text, smallint, text, text, smallint, text, smallint, text) to anon, authenticated;
grant execute on function public.fps_ozeti4(integer) to anon, authenticated;
grant execute on function public.fps_ozeti3(integer) to anon, authenticated;
grant execute on function public.kalibrasyon_ozeti(integer) to anon, authenticated;
grant execute on function public.tahmin_oyla(uuid, integer, text, text, smallint, text, smallint, smallint, smallint, text) to anon, authenticated;
grant execute on function public.oyun_iste(uuid, text) to anon, authenticated;
grant execute on function public.oyun_istekleri_ozeti(integer) to anon, authenticated;

notify pgrst, 'reload schema';
