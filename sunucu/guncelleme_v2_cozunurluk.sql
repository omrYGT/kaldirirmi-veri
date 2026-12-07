-- Kaldırır Mı? — sunucu güncellemesi v2: çözünürlük (1080p / 1440p)
-- v0.5.0 Play'e yüklenmeden önce Supabase > SQL Editor'da BİR KEZ çalıştırılır.
-- Var olan ölçümler silinmez; hepsi 1080p olarak işaretlenir. guncelleme_v3_v4_ve_koruma.sql uygulanmış
-- veritabanında TEKRAR ÇALIŞTIRMA: benzersiz kısıtı 6 sütuna indirir, fps_bildir4'ün 8 sütunlu "on conflict"i
-- eşleşmez. Yanlışlıkla çalıştırılırsa ardından v3 dosyasını yeniden çalıştır (kısıtı ve fonksiyonları onarır).
-- Eski uygulama (v0.4.0) çalışmaya devam eder: onun gönderdiği ölçümler 1080p olarak kaydedilir.

-- 1) Tabloya çözünürlük sütunu (eski ölçümler 1080p sayılır)
alter table public.fps_bildirimleri add column if not exists cozunurluk smallint not null default 1080;
alter table public.fps_bildirimleri drop constraint if exists fps_bildirimleri_cozunurluk_check;
alter table public.fps_bildirimleri
  add constraint fps_bildirimleri_cozunurluk_check check (cozunurluk in (1080, 1440, 2160));

-- 2) Aynı cihaz, aynı oyun/kart/ayar/ölçekleme için 1080p ve 1440p ölçümünü ayrı ayrı saklayabilsin:
--    eski tekillik kuralı kaldırılır, çözünürlüğü de içeren yenisi eklenir.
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
  add constraint fps_bildirimleri_tekil unique (cihaz, oyun_id, gpu, ayar, olcekleme, cozunurluk);

-- 3) Yeni bildirim fonksiyonu (v0.5.0 ve sonrası): çözünürlükle birlikte kaydeder
create or replace function public.fps_bildir2(
  p_cihaz uuid, p_oyun_id integer, p_gpu text, p_gpu_watt smallint, p_cpu text, p_ram smallint,
  p_ayar text, p_olcekleme text, p_fps smallint, p_surum text, p_cozunurluk smallint)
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
  insert into public.fps_bildirimleri (cihaz, oyun_id, gpu, gpu_watt, cpu, ram, ayar, olcekleme, fps, surum, cozunurluk)
  values (p_cihaz, p_oyun_id, p_gpu, p_gpu_watt, p_cpu, p_ram, p_ayar, p_olcekleme, p_fps, p_surum, p_cozunurluk)
  on conflict (cihaz, oyun_id, gpu, ayar, olcekleme, cozunurluk)
  do update set fps = excluded.fps, gpu_watt = excluded.gpu_watt, cpu = excluded.cpu,
                ram = excluded.ram, surum = excluded.surum, olusturma = now();
end;
$$;

-- 4) Eski bildirim fonksiyonu (v0.4.0 kullanıyor): aynı kalır, ölçümü 1080p olarak kaydeder
create or replace function public.fps_bildir(
  p_cihaz uuid, p_oyun_id integer, p_gpu text, p_gpu_watt smallint, p_cpu text, p_ram smallint,
  p_ayar text, p_olcekleme text, p_fps smallint, p_surum text)
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  perform public.fps_bildir2(p_cihaz, p_oyun_id, p_gpu, p_gpu_watt, p_cpu, p_ram,
                             p_ayar, p_olcekleme, p_fps, p_surum, 1080::smallint);
end;
$$;

-- 5) Yeni özet fonksiyonu (v0.5.0 ve sonrası): gruplar çözünürlüğe göre de ayrılır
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
    where x.oyun_id = p_oyun_id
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

-- 6) Eski özet fonksiyonu (v0.4.0 kullanıyor): sadece 1080p ölçümlerini döndürür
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
    where x.oyun_id = p_oyun_id and x.cozunurluk = 1080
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

-- 7) İzinler: uygulama (anon) sadece bu fonksiyonları çağırabilir, tabloya doğrudan erişemez
revoke all on function public.fps_bildir2(uuid, integer, text, smallint, text, smallint, text, text, smallint, text, smallint) from public;
revoke all on function public.fps_ozeti2(integer) from public;
grant execute on function public.fps_bildir2(uuid, integer, text, smallint, text, smallint, text, text, smallint, text, smallint) to anon, authenticated;
grant execute on function public.fps_ozeti2(integer) to anon, authenticated;

-- 8) Sunucunun fonksiyon listesini hemen yenilemesi için
notify pgrst, 'reload schema';
