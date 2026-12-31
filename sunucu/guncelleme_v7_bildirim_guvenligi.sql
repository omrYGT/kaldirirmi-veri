-- Kaldırır Mı? — sunucu güncellemesi v7: FPS bildirimi güvenliği (uygulama 0.12.3)
-- NE ZAMAN: 0.12.3 mağazalara çıkmadan ÖNCE, Supabase > SQL Editor'da bir kez. Sıra: v6, gunluk_tetik.sql ve parca_istegi.sql'den
-- sonra (en son). Veri silmez, hiçbir fonksiyonu silmez. İkinci kez çalıştırılırsa hata vermez, gizli değer değişmez.
-- 0.12.2 ve öncesi aynen çalışır: fps_bildir4, 3, 2, 1 ve bütün özetlerin imzası, sütunları ve izinleri aynı.
--
-- NEDEN: cihaz kimliğini uygulama üretir, sunucu anahtarı herkese açıktır; bir betik tek bağlantıdan 5 sahte cihazla bir grubu
-- tamamlayabiliyordu. Bu dosyadan sonra:
--   * aynı bağlantıdan (aynı oyun + kart ailesi) gelenler tek oydur,
--   * uydurma değerler (1, 2, 990 ve üstü; tahminin 4 katından uzak) ve güvenilmez cihazlar paylaşılan sonuca girmez,
--   * bütün özetler tek süzgeçten (fps_gecerli) okur, böylece eski uygulama sürümleri de korunur.
-- Kişiye hata dönmez, bildirimi reddedilmez: sessizce sayılmaz. Düzeltir ya da silerse yeniden sayılır.
--
-- DİKKAT: guncelleme_v3_v4_ve_koruma.sql, guncelleme_v5_laptop_dogrulama.sql, guncelleme_v6_cozunurluk.sql ya da
-- parca_istegi.sql bundan sonra yeniden çalıştırılırsa süzgeçsiz hâller geri gelir; ardından bu dosyayı da yeniden çalıştır.

begin;
set local lock_timeout = '10s';   -- tablo meşgulse uygulamayı bekletmesin; hata verirse dosyayı yeniden çalıştır

do $$
begin
  if to_regprocedure('extensions.hmac(bytea,bytea,text)') is null
     or to_regprocedure('extensions.gen_random_bytes(integer)') is null then
    raise exception 'pgcrypto "extensions" şemasında yok; hiçbir şey değiştirilmedi';
  end if;
  if to_regprocedure('cron.schedule(text,text,text)') is null then
    raise exception 'pg_cron yok: önce gunluk_tetik.sql; hiçbir şey değiştirilmedi';
  end if;
end $$;

-- ================================================================================================
-- 1) SÜTUNLAR VE TABLOLAR
-- ================================================================================================
-- tahmin: uygulamanın o koşuldaki tahmini. ag: bağlantının yalnız o oyun + kart ailesi içinde karşılaştırılabilen özeti.
-- İkisi de eski satırlarda ve eski uygulamada (tahmin) boştur.
alter table public.fps_bildirimleri
  add column if not exists tahmin smallint constraint fps_bildirimleri_tahmin_check check (tahmin between 1 and 1000);
alter table public.fps_bildirimleri
  add column if not exists ag text constraint fps_bildirimleri_ag_check check (char_length(ag) <= 16);
create index if not exists fps_bildirimleri_oyun on public.fps_bildirimleri (oyun_id);   -- cihaza göre arama: tekil_v4

-- Özetlerin gizli değeri: bir kez üretilir, hiçbir role açık değildir, hiçbir yere yazdırılmaz.
create table if not exists public.fps_gizli (
  tek boolean primary key default true check (tek),
  deger bytea not null check (octet_length(deger) = 32)
);
insert into public.fps_gizli (deger)
select extensions.gen_random_bytes(32) where not exists (select 1 from public.fps_gizli);

-- Bildirimleri paylaşılan sonuca girmeyen cihazlar (saatte bir yenilenir)
create table if not exists public.fps_guvenilmez (
  cihaz uuid primary key
);

alter table public.fps_gizli enable row level security;
alter table public.fps_guvenilmez enable row level security;

-- ================================================================================================
-- 2) BAĞLANTI ÖZETİ (ham adres hiçbir yerde saklanmaz)
-- ================================================================================================
-- Çağıranın ağı: IPv4'te adres, IPv6'da /64 (bir ev ya da telefon /64 içinde istediği adresi alabilir). Başlık yoksa
-- (SQL Editor) null.
create or replace function public.istek_agi()
returns text
language plpgsql
stable
security definer
set search_path = ''
as $$
declare
  v_baslik jsonb;
  v_ip text;
  v_adres inet;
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
    return null;
  end if;
  begin
    v_adres := regexp_replace(v_ip, '^::ffff:(\d+\.)', '\1', 'i')::inet;   -- IPv6 biçiminde yazılmış IPv4
  exception when others then
    return lower(v_ip);
  end;
  return case when family(v_adres) = 6 then network(set_masklen(v_adres, 64))::text else host(v_adres) end;
end;
$$;

-- Gizli değerle geri çevrilemeyen özet
create or replace function public.fps_gizli_ozet(p_metin text, p_uzunluk integer)
returns text
language sql
stable
security definer
set search_path = ''
as $$
  select left(encode(extensions.hmac(convert_to(p_metin, 'UTF8'), g.deger, 'sha256'), 'hex'), p_uzunluk)
  from public.fps_gizli g;
$$;

-- Günlük bağlantı sınırı: v3'teki gibi, ama özet md5(adres:tarih) değil (tarih gizli olmadığı için geri bulunabiliyordu)
-- gizli değerle hmac. Eski md5 satırları iki gün içinde kendiliğinden silinir.
create or replace function public.ip_hiz_kontrol(p_tur text, p_sinir integer)
returns boolean
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_ag text := public.istek_agi();
  v_bugun date := (now() at time zone 'utc')::date;
  v_adet integer;
begin
  if v_ag is null then
    return true;
  end if;

  delete from public.istek_sinirlari where gun < v_bugun - 1;

  insert into public.istek_sinirlari as s (gun, tur, ip_ozet, adet)
  values (v_bugun, p_tur, public.fps_gizli_ozet(v_ag || '|' || v_bugun::text, 32), 1)
  on conflict (gun, tur, ip_ozet)
  do update set adet = s.adet + 1
  returning adet into v_adet;

  return v_adet <= p_sinir;
end;
$$;

-- ================================================================================================
-- 3) BİLDİRME: fps_bildir5 = fps_bildir4 + uygulamanın tahmini
-- ================================================================================================
create or replace function public.fps_bildir5(
  p_cihaz uuid, p_oyun_id integer, p_gpu text, p_gpu_watt smallint, p_cpu text, p_ram smallint,
  p_ayar text, p_olcekleme text, p_fps smallint, p_surum text, p_cozunurluk smallint,
  p_harita text default '', p_dlss5 boolean default false, p_tahmin smallint default null)
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_harita text := lower(btrim(coalesce(p_harita, '')));
  v_dlss5 boolean := coalesce(p_dlss5, false);
  v_tahmin smallint := case when p_tahmin between 1 and 1000 then p_tahmin end;   -- geçersiz tahmin bildirimi düşürmesin
  v_ag text;
begin
  if not public.ip_hiz_kontrol('fps_bildir', 120) then
    raise exception 'gunluk_sinir';
  end if;
  if (select count(*) from public.fps_bildirimleri
      where cihaz = p_cihaz and olusturma > now() - interval '1 day') >= 30 then
    raise exception 'gunluk_sinir';
  end if;

  -- Oyun ve kart ailesi özetin içinde: aynı kişi oyunlar arasında izlenemez
  v_ag := public.fps_gizli_ozet(
    public.istek_agi() || '|' || p_oyun_id || '|' || regexp_replace(p_gpu, '\s+\d+(\.\d+)?\s*GB$', '', 'i'), 12);

  insert into public.fps_bildirimleri (
    cihaz, oyun_id, gpu, gpu_watt, cpu, ram, ayar, olcekleme, fps, surum, cozunurluk, harita, dlss5, tahmin, ag
  )
  values (
    p_cihaz, p_oyun_id, p_gpu, p_gpu_watt, p_cpu, p_ram, p_ayar, p_olcekleme, p_fps, p_surum,
    p_cozunurluk, v_harita, v_dlss5, v_tahmin, v_ag
  )
  on conflict (cihaz, oyun_id, gpu, ayar, olcekleme, cozunurluk, harita, dlss5)
  do update set fps = excluded.fps, gpu_watt = excluded.gpu_watt, cpu = excluded.cpu,
                ram = excluded.ram, surum = excluded.surum, tahmin = excluded.tahmin, ag = excluded.ag, olusturma = now();
end;
$$;

-- Eski uygulamalar (fps_bildir3, 2 ve 1 de bunu çağırır): aynı yol, tahminsiz
create or replace function public.fps_bildir4(
  p_cihaz uuid, p_oyun_id integer, p_gpu text, p_gpu_watt smallint, p_cpu text, p_ram smallint,
  p_ayar text, p_olcekleme text, p_fps smallint, p_surum text, p_cozunurluk smallint,
  p_harita text default '', p_dlss5 boolean default false)
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  perform public.fps_bildir5(p_cihaz, p_oyun_id, p_gpu, p_gpu_watt, p_cpu, p_ram,
                             p_ayar, p_olcekleme, p_fps, p_surum, p_cozunurluk, p_harita, p_dlss5, null);
end;
$$;

-- ================================================================================================
-- 4) TEK SÜZGEÇ
-- ================================================================================================
-- Her satırın değerlendirmesi. p_oyun_id null: bütün oyunlar. kotu (paylaşılan sonuca girmez):
--   * FPS 2 ve altı ya da 990 ve üstü; tahmin varsa ve ölçüm onun 4 katı ile dörtte biri arasındaysa kötü değildir.
--   * "uçuk": ölçüm / tahmin 4'ten büyük ya da 1/4'ten küçük. Tahmini gerçekten yanlış oyunda (Minecraft) dürüst kişi
--     elenmesin diye, oyunun en az 8 cihazdan tahminli bildirimi varsa oyunun ortanca oranına göre de uzak olmalıdır.
--     Ortancaya bölmek yalnız satır KURTARIR, elemez: yoksa 8 sahte cihaz ortancayı kaydırıp dürüst grupları silebilirdi.
create or replace function public.fps_degerlendir(p_oyun_id integer)
returns table (
  id bigint, olusturma timestamptz, cihaz uuid, ag text, oyun_id integer, gpu text, aile text, gpu_watt smallint, cpu text,
  ram smallint, ayar text, olcekleme text, cozunurluk smallint, harita text, dlss5 boolean, fps smallint, kotu boolean
)
language sql
stable
security definer
set search_path = ''
as $$
  with x as (
    select b.*, regexp_replace(b.gpu, '\s+\d+(\.\d+)?\s*GB$', '', 'i') as aile, b.fps::float8 / b.tahmin as oran
    from public.fps_bildirimleri b
    where b.oyun_id = any (case when p_oyun_id is null then array(select distinct h.oyun_id from public.fps_bildirimleri h)
                                else array[p_oyun_id] end)
  ), oyun as (
    select t.oyun_id, percentile_cont(0.5) within group (order by t.oran) as ortanca
    from (select distinct on (x.oyun_id, x.cihaz) x.oyun_id, x.oran from x where x.oran is not null
          order by x.oyun_id, x.cihaz, x.olusturma desc, x.id desc) t
    group by t.oyun_id
    having count(*) >= 8
  )
  select x.id, x.olusturma, x.cihaz, x.ag, x.oyun_id, x.gpu, x.aile, x.gpu_watt, x.cpu,
         x.ram, x.ayar, x.olcekleme, x.cozunurluk, x.harita, x.dlss5, x.fps,
         case when x.oran between 0.25 and 4 then false
              when x.fps <= 2 or x.fps >= 990 then true
              when x.oran is null then false
              else coalesce(x.oran / o.ortanca not between 0.25 and 4, true) end
  from x left join oyun o on o.oyun_id = x.oyun_id;
$$;

-- Paylaşılan sonuca giren satırlar: kötü olmayanlar, güvenilmez cihazlar hariç, grup (oyun + kart ailesi + ayar + ölçekleme +
-- çözünürlük + harita + DLSS 5) başına cihaz başına ve bağlantı başına en yeni tek satır. Yani her satır bir oydur.
-- p_oyun_id null: bütün oyunlar. Bütün özetler YALNIZ buradan okur.
create or replace function public.fps_gecerli(p_oyun_id integer)
returns table (
  id bigint, olusturma timestamptz, cihaz uuid, ag text, oyun_id integer, gpu text, aile text, gpu_watt smallint, cpu text,
  ram smallint, ayar text, olcekleme text, cozunurluk smallint, harita text, dlss5 boolean, fps smallint
)
language sql
stable
security definer
set search_path = ''
as $$
  with cihaz_tek as (
    select distinct on (d.oyun_id, d.aile, d.ayar, d.olcekleme, d.cozunurluk, d.harita, d.dlss5, d.cihaz) d.*
    from public.fps_degerlendir(p_oyun_id) d
    where not d.kotu and not exists (select 1 from public.fps_guvenilmez g where g.cihaz = d.cihaz)
    order by d.oyun_id, d.aile, d.ayar, d.olcekleme, d.cozunurluk, d.harita, d.dlss5, d.cihaz, d.olusturma desc, d.id desc
  )
  select distinct on (c.oyun_id, c.aile, c.ayar, c.olcekleme, c.cozunurluk, c.harita, c.dlss5, coalesce(c.ag, c.cihaz::text))
         c.id, c.olusturma, c.cihaz, c.ag, c.oyun_id, c.gpu, c.aile, c.gpu_watt, c.cpu,
         c.ram, c.ayar, c.olcekleme, c.cozunurluk, c.harita, c.dlss5, c.fps
  from cihaz_tek c
  order by c.oyun_id, c.aile, c.ayar, c.olcekleme, c.cozunurluk, c.harita, c.dlss5, coalesce(c.ag, c.cihaz::text),
           c.olusturma desc, c.id desc;
$$;

-- Güvenilmez cihaz: en az iki farklı oyunda kötü bildirimi ya da en az üç farklı kart ailesi olan. Liste burada baştan
-- hesaplanır; düzelten cihaz kendiliğinden çıkar. p_cihaz verilirse yalnız o cihaz (fps_sil_oyun).
create or replace function public.fps_guvenilmez_yenile(p_cihaz uuid default null)
returns void
language sql
security definer
set search_path = ''
as $$
  with h as materialized (
    select d.cihaz
    from (select null::integer as oyun_id where p_cihaz is null
          union all
          select distinct b.oyun_id from public.fps_bildirimleri b where b.cihaz = p_cihaz) o
    cross join lateral public.fps_degerlendir(o.oyun_id) d
    where p_cihaz is null or d.cihaz = p_cihaz
    group by d.cihaz
    having count(distinct d.oyun_id) filter (where d.kotu) >= 2 or count(distinct d.aile) >= 3
  ), cikan as (
    delete from public.fps_guvenilmez g
    where (p_cihaz is null or g.cihaz = p_cihaz) and not exists (select 1 from h where h.cihaz = g.cihaz)
  )
  insert into public.fps_guvenilmez (cihaz) select h.cihaz from h on conflict (cihaz) do nothing;
$$;

-- ================================================================================================
-- 5) ÖZETLER: imzalar ve sütunlar aynı; kaynak fps_gecerli, cihaz_sayisi = oy sayısı, eşik 3 oy (kart ailesinde)
-- ================================================================================================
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
  select b.gpu, b.ayar, b.olcekleme, b.cozunurluk, b.harita, b.dlss5,
         (percentile_cont(0.5) within group (order by b.fps))::real, count(*)::integer
  from (select x.*, count(*) over (partition by x.aile, x.ayar, x.olcekleme, x.cozunurluk, x.harita, x.dlss5) as aile_oy
        from public.fps_gecerli(p_oyun_id) x) b
  where b.aile_oy >= 3
  group by b.gpu, b.ayar, b.olcekleme, b.cozunurluk, b.harita, b.dlss5;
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
  select b.gpu, b.ayar, b.olcekleme, b.cozunurluk, b.harita, b.dlss5,
         (percentile_cont(0.5) within group (order by b.fps))::real, count(*)::integer
  from (select x.*, count(*) over (partition by x.aile, x.ayar, x.olcekleme, x.cozunurluk, x.harita, x.dlss5) as aile_oy
        from public.fps_gecerli(p_oyun_id) x
        where x.cozunurluk in (1080, 1440)) b
  where b.aile_oy >= 3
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
  select b.gpu, b.ayar, b.olcekleme, b.cozunurluk, b.harita,
         (percentile_cont(0.5) within group (order by b.fps))::real, count(*)::integer
  from (select x.*, count(*) over (partition by x.aile, x.ayar, x.olcekleme, x.cozunurluk, x.harita) as aile_oy
        from public.fps_gecerli(p_oyun_id) x
        where not x.dlss5 and x.cozunurluk in (1080, 1440)) b
  where b.aile_oy >= 3
  group by b.gpu, b.ayar, b.olcekleme, b.cozunurluk, b.harita;
$$;

create or replace function public.fps_ozeti2(p_oyun_id integer)
returns table (gpu text, ayar text, olcekleme text, cozunurluk smallint, fps_ortanca real, cihaz_sayisi integer)
language sql
stable
security definer
set search_path = ''
as $$
  select b.gpu, b.ayar, b.olcekleme, b.cozunurluk,
         (percentile_cont(0.5) within group (order by b.fps))::real, count(*)::integer
  from (select x.*, count(*) over (partition by x.aile, x.ayar, x.olcekleme, x.cozunurluk) as aile_oy
        from public.fps_gecerli(p_oyun_id) x
        where x.harita = '' and not x.dlss5 and x.cozunurluk in (1080, 1440)) b
  where b.aile_oy >= 3
  group by b.gpu, b.ayar, b.olcekleme, b.cozunurluk;
$$;

-- fps_ozeti (0.4.0) ve laptop özeti haritaları birleştirir: aynı kişinin birkaç haritası da tek oy olsun diye oylar yeniden
-- (önce cihaz, sonra bağlantı başına) teke indirilir.
create or replace function public.fps_ozeti(p_oyun_id integer)
returns table (gpu text, ayar text, olcekleme text, fps_ortanca real, cihaz_sayisi integer)
language sql
stable
security definer
set search_path = ''
as $$
  with cihaz_tek as (
    select distinct on (x.aile, x.ayar, x.olcekleme, x.cihaz) x.*
    from public.fps_gecerli(p_oyun_id) x
    where x.cozunurluk = 1080
    order by x.aile, x.ayar, x.olcekleme, x.cihaz, x.olusturma desc, x.id desc
  ), oy as (
    select distinct on (c.aile, c.ayar, c.olcekleme, coalesce(c.ag, c.cihaz::text)) c.*
    from cihaz_tek c
    order by c.aile, c.ayar, c.olcekleme, coalesce(c.ag, c.cihaz::text), c.olusturma desc, c.id desc
  )
  select b.gpu, b.ayar, b.olcekleme, (percentile_cont(0.5) within group (order by b.fps))::real, count(*)::integer
  from (select oy.*, count(*) over (partition by oy.aile, oy.ayar, oy.olcekleme) as aile_oy from oy) b
  where b.aile_oy >= 3
  group by b.gpu, b.ayar, b.olcekleme;
$$;

create or replace function public.laptop_dogrulama_ozeti(p_en_az integer default 2,
                                                          p_watt_min smallint default null,
                                                          p_watt_max smallint default null)
returns table (oyun_id integer, gpu text, ayar text, fps real, cihaz_sayisi integer)
language sql
stable
security definer
set search_path = ''
as $$
  with cihaz_tek as (
    select distinct on (x.oyun_id, x.gpu, x.ayar, x.cihaz) x.*
    from public.fps_gecerli(null) x
    where x.gpu ilike '%laptop%'
      and x.cozunurluk = 1080
      and x.olcekleme = 'kapali'
      and not x.dlss5
      and (x.gpu_watt is null or ((p_watt_min is null or x.gpu_watt >= p_watt_min)
                                  and (p_watt_max is null or x.gpu_watt <= p_watt_max)))
    order by x.oyun_id, x.gpu, x.ayar, x.cihaz, x.olusturma desc, x.id desc
  ), oy as (
    select distinct on (c.oyun_id, c.gpu, c.ayar, coalesce(c.ag, c.cihaz::text)) c.*
    from cihaz_tek c
    order by c.oyun_id, c.gpu, c.ayar, coalesce(c.ag, c.cihaz::text), c.olusturma desc, c.id desc
  )
  select oy.oyun_id, oy.gpu, oy.ayar, (percentile_cont(0.5) within group (order by oy.fps))::real, count(*)::integer
  from oy
  group by oy.oyun_id, oy.gpu, oy.ayar
  having count(*) >= greatest(coalesce(p_en_az, 2), 2);
$$;

-- Herkesin tahminini değiştiren özet: oy sayısına ek olarak en az üç farklı gün (toplu gelen bildirim giremesin)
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
    count(*)::integer as cihaz_sayisi
  from public.fps_gecerli(null) x
  where x.cozunurluk = 1080
    and x.olcekleme = 'kapali'
    and not x.dlss5
  group by x.oyun_id, x.gpu, x.ayar, x.harita
  having count(*) >= greatest(coalesce(p_en_az, 5), 3)
     and count(distinct (x.olusturma at time zone 'utc')::date) >= 3;
$$;

-- ================================================================================================
-- 6) SİLME (Hakkında > Verilerimi sil; oyun sayfasında ölçümü sil): bağlantı özeti satırla birlikte silinir
-- ================================================================================================
create or replace function public.fps_sil(p_cihaz uuid)
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  delete from public.fps_bildirimleri where cihaz = p_cihaz;
  delete from public.fps_guvenilmez where cihaz = p_cihaz;
  delete from public.tahmin_oylari where cihaz = p_cihaz;
  delete from public.oyun_istekleri where cihaz = p_cihaz;
  delete from public.parca_istekleri where cihaz = p_cihaz;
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
  -- Listedeyse yeniden bakılır: uydurmaları kalmadıysa hemen çıkar, kaldıysa listede durur
  if exists (select 1 from public.fps_guvenilmez where cihaz = p_cihaz) then
    perform public.fps_guvenilmez_yenile(p_cihaz);
  end if;
end;
$$;

-- ================================================================================================
-- 7) İZİNLER: Supabase yeni tablo ve fonksiyonları kendi rollerine kendiliğinden açar; hepsi kapatılır
-- ================================================================================================
revoke all on table public.fps_gizli, public.fps_guvenilmez from public, anon, authenticated, service_role;
revoke all on function public.istek_agi() from public, anon, authenticated, service_role;
revoke all on function public.fps_gizli_ozet(text, integer) from public, anon, authenticated, service_role;
revoke all on function public.fps_degerlendir(integer) from public, anon, authenticated, service_role;
revoke all on function public.fps_gecerli(integer) from public, anon, authenticated, service_role;
revoke all on function public.fps_guvenilmez_yenile(uuid) from public, anon, authenticated, service_role;
revoke all on function public.fps_bildir5(uuid, integer, text, smallint, text, smallint, text, text, smallint, text, smallint, text, boolean, smallint) from public, anon, authenticated, service_role;
grant execute on function public.fps_bildir5(uuid, integer, text, smallint, text, smallint, text, text, smallint, text, smallint, text, boolean, smallint) to anon, authenticated;

-- ================================================================================================
-- 8) SAATLİK İŞ (aynı adla ikinci kez kurulmaz) ve ilk liste
-- ================================================================================================
do $$
begin
  if not exists (select 1 from cron.job where jobname = 'fps-guvenilmez') then
    perform cron.schedule('fps-guvenilmez', '17 * * * *', 'select public.fps_guvenilmez_yenile()');
  end if;
end $$;
select public.fps_guvenilmez_yenile();

commit;

-- Sunucunun fonksiyon listesini hemen yenilemesi için
notify pgrst, 'reload schema';

-- ================================================================================================
-- 9) KONTROL: dosyayı çalıştırdıktan sonra aşağıdaki sorguyu (/* ile */ arasını) SQL Editor'a yapıştır. Yalnız okur.
--    "durum" sütununda TAMAM ya da BILGI yazmalı, HATA olmamalı. Cihaz kimliği ve gizli değer göstermez.
-- ================================================================================================
/* KONTROL
with ic(ad) as (values ('istek_agi()'), ('fps_gizli_ozet(text,integer)'), ('fps_degerlendir(integer)'), ('fps_gecerli(integer)'),
                       ('fps_guvenilmez_yenile(uuid)')),
dis(ad) as (
  select p.oid::regprocedure::text from pg_proc p
  where p.pronamespace = 'public'::regnamespace
    and p.proname in ('fps_bildir', 'fps_bildir2', 'fps_bildir3', 'fps_bildir4', 'fps_bildir5')
),
ozet(ad) as (values ('fps_ozeti(integer)'), ('fps_ozeti2(integer)'), ('fps_ozeti3(integer)'), ('fps_ozeti4(integer)'),
                    ('fps_ozeti5(integer)'), ('kalibrasyon_ozeti(integer)'), ('laptop_dogrulama_ozeti(integer,smallint,smallint)')),
f as (
  select 'ic' as tur, ic.ad, to_regprocedure('public.' || ic.ad) as oid from ic
  union all select 'dis', dis.ad, to_regprocedure(case when dis.ad like 'public.%' then dis.ad else 'public.' || dis.ad end) from dis
  union all select 'dis', ozet.ad, to_regprocedure('public.' || ozet.ad) from ozet
),
satir as (
  select d.*, d.kotu or exists (select 1 from public.fps_guvenilmez g where g.cihaz = d.cihaz) as elenen
  from public.fps_degerlendir(null) d
)
select '1 izin' as kontrol, f.ad as ad,
       'herkes ' || has_function_privilege('public', f.oid, 'execute') || ', anon ' || has_function_privilege('anon', f.oid, 'execute')
         || ', service_role ' || has_function_privilege('service_role', f.oid, 'execute') as sonuc,
       case when f.oid is not null and p.prosecdef and p.proconfig = array['search_path=""']
                 and not has_function_privilege('public', f.oid, 'execute')
                 and has_function_privilege('anon', f.oid, 'execute') = (f.tur = 'dis')
                 and (f.tur = 'dis' or not (has_function_privilege('authenticated', f.oid, 'execute')
                                            or has_function_privilege('service_role', f.oid, 'execute')))
            then 'TAMAM' else 'HATA' end as durum
from f left join pg_proc p on p.oid = f.oid
union all
select '2 tablo', t.ad, 'kapali, satir guvenligi ' || c.relrowsecurity,
       case when c.relrowsecurity and not exists (
                   select 1 from unnest(array['anon', 'authenticated', 'service_role']) r(rol)
                   where has_table_privilege(r.rol, c.oid, 'select, insert, update, delete'))
            then 'TAMAM' else 'HATA' end
from (values ('fps_gizli'), ('fps_guvenilmez')) t(ad) left join pg_class c on c.oid = to_regclass('public.' || t.ad)
union all
select '3 suzgec', ozet.ad, 'yalniz fps_gecerli',
       case when pg_get_functiondef(to_regprocedure('public.' || ozet.ad)) like '%public.fps_gecerli(%'
                 and pg_get_functiondef(to_regprocedure('public.' || ozet.ad)) not like '%fps_bildirimleri%'
            then 'TAMAM' else 'HATA' end
from ozet
union all
select '4 saatlik is', 'fps-guvenilmez', count(*) || ' is', case when count(*) = 1 and bool_and(j.active) then 'TAMAM' else 'HATA' end
from cron.job j where j.jobname = 'fps-guvenilmez'
union all
select '5 gizli deger', 'fps_gizli', count(*) || ' satir', case when count(*) = 1 then 'TAMAM' else 'HATA' end from public.fps_gizli
union all
select '6 sayi', 'guvenilmez cihaz', count(*)::text, 'BILGI' from public.fps_guvenilmez
union all
select '6 sayi', 'elenen bildirim', count(*) filter (where satir.elenen) || ' / ' || count(*), 'BILGI' from satir
order by 1, 2;
*/

-- 10) KAYBOLAN GRUPLAR (isteğe bağlı, yalnız okur): v7'den önce oyun sayfasında görünüp artık görünmeyen gruplar.
--     Dürüst görünen bir grup (ör. CS2 RTX 3050 Laptop) burada olmamalı.
/* KAYBOLAN
with once as (
  select d.oyun_id, d.aile, d.ayar, d.olcekleme, d.cozunurluk, d.harita, d.dlss5, count(distinct d.cihaz) as cihaz,
         percentile_cont(0.5) within group (order by d.fps) as eski_ortanca
  from public.fps_degerlendir(null) d group by 1, 2, 3, 4, 5, 6, 7 having count(distinct d.cihaz) >= 3
), simdi as (
  select g.oyun_id, g.aile, g.ayar, g.olcekleme, g.cozunurluk, g.harita, g.dlss5, count(*) as oy
  from public.fps_gecerli(null) g group by 1, 2, 3, 4, 5, 6, 7
)
select o.oyun_id, o.aile as kart, o.ayar, o.olcekleme, o.cozunurluk, o.harita, o.eski_ortanca, o.cihaz, coalesce(s.oy, 0) as kalan_oy
from once o left join simdi s using (oyun_id, aile, ayar, olcekleme, cozunurluk, harita, dlss5)
where coalesce(s.oy, 0) < 3
order by o.cihaz desc, o.oyun_id;
*/
