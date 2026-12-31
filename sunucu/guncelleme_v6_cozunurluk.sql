-- Kaldırır Mı? — sunucu güncellemesi v6: 720p, 900p ve 4K bildirimleri (uygulama 0.12.3)
-- NE ZAMAN: 0.12.3 mağazalara çıkmadan ÖNCE, Supabase > SQL Editor'da bir kez. Sıra: v3 ve v5 dosyalarından sonra.
-- Veri silmez, hiçbir fonksiyonu silmez. İkinci kez çalıştırılırsa hata vermez, sonuç aynı kalır.
--
-- NEDEN: 0.12.2 ve öncesi tanımadığı her çözünürlüğü 1080p sayar. fps_ozeti4, 3 ve 2 çözünürlüğe göre süzmediği için
-- 0.12.3'ün 720p ya da 4K bildirimleri eski sürümlerde 1080p ölçümü gibi görünür, tahminleri bozardı. Bu dosyadan sonra:
--   * eski üç özet yalnız 1080p ve 1440p döndürür (imzaları ve bugünkü çıktıları aynı),
--   * 0.12.3 bütün çözünürlükleri yeni fps_ozeti5'ten okur,
--   * tablo 720, 900, 1080, 1440 ve 2160 dışında çözünürlük kabul etmez.
-- fps_bildir4 ve fps_bildir3 değişmez. fps_ozeti (1080p), kalibrasyon_ozeti ve laptop_dogrulama_ozeti zaten yalnız 1080p.
--
-- DİKKAT: guncelleme_v3_v4_ve_koruma.sql bundan sonra yeniden çalıştırılırsa eski özetler süzgeçsiz hâline döner;
-- ardından bu dosyayı da yeniden çalıştır. Bu dosya yeniden çalıştırılırsa ardından guncelleme_v7_bildirim_guvenligi.sql.

-- ================================================================================================
-- 1) Tek işlem: süzgeçler, yeni özet, izinler ve kısıt birlikte devreye girer (biri olmazsa hiçbiri olmaz)
-- ================================================================================================
begin;
set local lock_timeout = '10s';   -- tablo meşgulse uygulamayı bekletmesin; hata verirse dosyayı yeniden çalıştır

-- Eski özetler: v3 dosyasındaki tanımların aynısı + "x.cozunurluk in (1080, 1440)".
-- create or replace: imza aynı kaldığı için izinler korunur.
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
    where x.oyun_id = p_oyun_id and x.cozunurluk in (1080, 1440)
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
    where x.oyun_id = p_oyun_id and not x.dlss5 and x.cozunurluk in (1080, 1440)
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
    where x.oyun_id = p_oyun_id and x.harita = '' and not x.dlss5 and x.cozunurluk in (1080, 1440)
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

-- Yeni özet (uygulama 0.12.3 ve sonrası): fps_ozeti4 ile aynı biçim, bütün çözünürlükler
create or replace function public.fps_ozeti5(p_oyun_id integer)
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

-- İzinler: PostgreSQL yeni fonksiyonu herkese (PUBLIC), Supabase ayrıca kendi rollerine açar. Önce hepsi kapatılır,
-- sonra fps_ozeti4'ü bugün çağırabilen roller (anon dahil) aynen eklenir.
revoke execute on function public.fps_ozeti5(integer) from public;
do $$
declare v_rol text;
begin
  for v_rol in
    select r.rolname
    from pg_catalog.pg_proc p
    cross join lateral pg_catalog.aclexplode(p.proacl) a
    join pg_catalog.pg_roles r on r.oid = a.grantee
    where p.oid = 'public.fps_ozeti5(integer)'::regprocedure and a.grantee <> p.proowner
  loop
    execute format('revoke all on function public.fps_ozeti5(integer) from %I', v_rol);
  end loop;
  for v_rol in
    select r.rolname
    from pg_catalog.pg_proc p
    cross join lateral pg_catalog.aclexplode(p.proacl) a
    join pg_catalog.pg_roles r on r.oid = a.grantee
    where p.oid = 'public.fps_ozeti4(integer)'::regprocedure and a.grantee <> p.proowner
      and a.privilege_type = 'EXECUTE'
  loop
    execute format('grant execute on function public.fps_ozeti5(integer) to %I', v_rol);
  end loop;
  -- Uygulama hesapsız (anon) çalışır: bu izin yoksa özellik çalışmaz. Her şey geri alınsın.
  if not has_function_privilege('anon', 'public.fps_ozeti5(integer)', 'execute') then
    raise exception 'fps_ozeti5: anon izni verilemedi (fps_ozeti4''un izinlerine bak)';
  end if;
end $$;

-- Kabul edilen çözünürlükler. "not valid": eski satırlar bu kilit altında taranmaz, aşağıda ayrıca doğrulanır.
alter table public.fps_bildirimleri drop constraint if exists fps_bildirimleri_cozunurluk_check;
alter table public.fps_bildirimleri
  add constraint fps_bildirimleri_cozunurluk_check
  check (cozunurluk in (720, 900, 1080, 1440, 2160)) not valid;

-- "Tahmin doğru muydu?" cevabı da çözünürlüğü yazar; aynı kısıt orada da vardı (720p ve 900p cevapları reddedilirdi).
alter table public.tahmin_oylari drop constraint if exists tahmin_oylari_cozunurluk_check;
alter table public.tahmin_oylari
  add constraint tahmin_oylari_cozunurluk_check
  check (cozunurluk in (720, 900, 1080, 1440, 2160)) not valid;

commit;

-- ================================================================================================
-- 2) Eski satırların doğrulanması (yazmayı durdurmaz)
-- ================================================================================================
alter table public.fps_bildirimleri validate constraint fps_bildirimleri_cozunurluk_check;
alter table public.tahmin_oylari validate constraint tahmin_oylari_cozunurluk_check;

-- Sunucunun fonksiyon listesini hemen yenilemesi için
notify pgrst, 'reload schema';

-- ================================================================================================
-- 3) KONTROL: dosyayı çalıştırdıktan sonra aşağıdaki sorguyu (/* ile */ arasını) SQL Editor'a yapıştır. Yalnız okur.
--    Her satırın "durum" sütununda TAMAM yazmalı.
-- ================================================================================================
/* KONTROL
with f(ad) as (values ('fps_ozeti5'), ('fps_ozeti4'), ('fps_ozeti3'), ('fps_ozeti2')),
p as (
  select f.ad, p.oid, p.prosecdef, p.proconfig, pg_get_functiondef(p.oid) as tanim
  from f left join pg_proc p on p.oid = to_regprocedure('public.' || f.ad || '(integer)')
),
oyun as (select distinct oyun_id from public.fps_bildirimleri),
donen as (
  select 'fps_ozeti4' as ad, o4.cozunurluk from oyun cross join lateral public.fps_ozeti4(oyun.oyun_id) o4
  union all select 'fps_ozeti3', o3.cozunurluk from oyun cross join lateral public.fps_ozeti3(oyun.oyun_id) o3
  union all select 'fps_ozeti2', o2.cozunurluk from oyun cross join lateral public.fps_ozeti2(oyun.oyun_id) o2
)
select '1 kisit' as kontrol, c.conrelid::regclass::text || '.' || c.conname as ad,
       pg_get_constraintdef(c.oid) as sonuc,
       case when c.convalidated and pg_get_constraintdef(c.oid) ~ '720.*900.*1080.*1440.*2160'
            then 'TAMAM' else 'HATA' end as durum
from pg_constraint c
where c.contype = 'c' and pg_get_constraintdef(c.oid) like '%cozunurluk%'
  and c.conrelid in ('public.fps_bildirimleri'::regclass, 'public.tahmin_oylari'::regclass)
union all
select '2 izin', p.ad,
       'herkes ' || has_function_privilege('public', p.oid, 'execute')
         || ', anon ' || has_function_privilege('anon', p.oid, 'execute')
         || ', authenticated ' || has_function_privilege('authenticated', p.oid, 'execute')
         || ', service_role ' || has_function_privilege('service_role', p.oid, 'execute')
         || ', security definer ' || p.prosecdef || ', ' || array_to_string(p.proconfig, ' '),
       case when p.oid is not null and has_function_privilege('anon', p.oid, 'execute')
                 and not has_function_privilege('public', p.oid, 'execute')
                 and p.prosecdef and p.proconfig = array['search_path=""']
                 and has_function_privilege('authenticated', p.oid, 'execute')
                     = has_function_privilege('authenticated', 'public.fps_ozeti4(integer)', 'execute')
                 and has_function_privilege('service_role', p.oid, 'execute')
                     = has_function_privilege('service_role', 'public.fps_ozeti4(integer)', 'execute')
            then 'TAMAM' else 'HATA' end
from p
union all
select '3 suzgec', p.ad,
       'dondurdugu cozunurlukler: '
         || coalesce((select string_agg(distinct d.cozunurluk::text, ', ') from donen d where d.ad = p.ad), 'veri yok'),
       case when p.tanim like '%x.cozunurluk in (1080, 1440)%'
                 and not exists (select 1 from donen d where d.ad = p.ad and d.cozunurluk not in (1080, 1440))
            then 'TAMAM' else 'HATA' end
from p where p.ad <> 'fps_ozeti5'
order by 1, 2;
*/
