-- Kaldırır Mı? - Parça isteği (ekran kartı / işlemci): "listede yok" diyen kullanıcının isteği
-- Supabase > SQL Editor'de bir kez çalıştırılır. Tekrar çalıştırmak zararsızdır; var olan veriyi silmez.
-- Önce kurulum.sql, guncelleme_v3_v4_ve_koruma.sql, oyun_istegi_tetik.sql ve gunluk_tetik.sql (pg_cron'u kurar)
-- çalışmış olmalı (canlıda çalıştı). guncelleme_v7_bildirim_guvenligi.sql uygulanmışsa ardından onu yeniden çalıştır.
--
-- Akış: uygulama parca_iste() ile public.parca_istekleri'ne satır yazar -> oyun isteğiyle AYNI 30 dakikalık sıra ve
-- aynı Edge Function -> oyun_istegi.yml -> arac/parca_istegi.py parca_istekleri_ozeti()'ni okur, parça katalogda kesin
-- varsa listeye ekler ve sonucu parca_sonuc_yaz() ile buraya bildirir. Onay bekleyenler: parca_onay_kuyrugu.sql.
-- 30 dakikalık bekleme sırasında gelen istekleri (oyun ve parça) 5 dakikalık "istek-kontrol" işi süre dolunca başlatır.
--
-- GİZLİLİK: yazılan metin ve cihaz kimliği yalnız bu tabloda durur. Dışarı (özet) yalnız sadeleştirilmiş parça adı ve
-- kişi sayısı çıkar; parça adına benzemeyen metin hiç çıkmaz.

create table if not exists public.parca_istekleri (
  id         bigint generated always as identity primary key,
  olusturma  timestamptz not null default now(),
  cihaz      uuid not null,
  tur        text not null check (tur in ('gpu', 'cpu')),
  metin      text not null check (char_length(metin) between 2 and 80),
  algilanan  text check (char_length(algilanan) <= 120),   -- uygulamanın bilgisayarda algıladığı ad
  sade       text not null default '',                     -- metnin sadeleştirilmişi; parça adına benzemiyorsa ''
  laptop     boolean not null default false,
  alg_sade   text not null default '',
  alg_laptop boolean not null default false,
  durum      text not null default 'bekliyor' check (durum in ('bekliyor', 'listede', 'eklendi', 'kuyrukta'))
);
create index if not exists parca_istekleri_olusturma on public.parca_istekleri (olusturma desc);
create index if not exists parca_istekleri_cihaz on public.parca_istekleri (cihaz, olusturma desc);

-- RLS açık ve politika yok: uygulama (anon) tabloyu doğrudan okuyamaz, yazamaz.
alter table public.parca_istekleri enable row level security;
revoke all on table public.parca_istekleri from anon, authenticated;

-- ------------------------------------------------------------------------------------------------
-- Sadeleştirme: arac/parca_istegi.py'deki KURALLAR ile AYNI kurallar, aynı sırayla. İkisi de
-- sunucu/parca_sade_ornek.json'daki örneklerle denenir; biri değişirse öteki de değişmeli.
-- "NVIDIA GeForce RTX 3060 Ti 8GB" -> "rtx3060ti"
-- ------------------------------------------------------------------------------------------------
create or replace function public.parca_harf(p_metin text)
returns text
language sql
immutable
set search_path = ''
as $$
  select translate(coalesce(p_metin, ''), 'ABCDEFGHIJKLMNOPQRSTUVWXYZıİşŞğĞüÜöÖçÇ',
                                          'abcdefghijklmnopqrstuvwxyziissgguuoocc');
$$;

create or replace function public.parca_sade(p_tur text, p_metin text)
returns text
language plpgsql
immutable
set search_path = ''
as $$
declare
  m text := public.parca_harf(p_metin);
  k text[];
  kurallar text[];
begin
  if p_tur = 'gpu' then
    kurallar := array[
      ['\((r|tm|c)\)', ' '],
      ['[^a-z0-9]+', ' '],
      ['\ymax q\y', 'maxq'],
      ['\y(nvidia|geforce|radeon|intel|amd)+', ' '],
      ['\y\d{1,5} ?[gm]b\y', ' '],
      ['\y(\d{1,2}g|\d{2,3} ?bit|g?ddr\d?[a-z]?)\y', ' '],
      ['\y(\d*00) series\y', '\1series'],
      ['\y(laptop|notebook|dizustu|mobile)[a-z]*\y', ' '],
      ['\y(ati|tm|graphics|graphic|gpu|vga|ekran|karti|kart|with|design|series|msi|asus|gigabyte|zotac|palit|evga'
       || '|sapphire|xfx|powercolor|pny|gainward|inno3d|asrock|galax|colorful|sparkle|afox|ventus|gaming|dual|tuf|rog'
       || '|strix|eagle|aorus|windforce|twin|oc|phoenix|pulse|nitro|red|devil|challenger|jetstream|trio|suprim|aero'
       || '|mech|armor|amp|trinity|founders|edition)\y', ' '],
      ['\yrx vega\y', 'vega'],
      [' +', '']];
  else
    kurallar := array[
      ['\((r|tm|c)\)', ' '],
      ['@.*$', ' '],
      ['\y(with|radeon)\y.*$', ' '],
      ['\d+([.,]\d+)? ?[gm]hz\y', ' '],
      ['\y\d{1,2}(th|st|nd|rd|\.)? (gen|nesil)\y', ' '],
      ['[^a-z0-9]+', ' '],
      ['\y(intel|amd)+', ' '],
      ['\y(\d{1,2}|dual|triple|quad|six|eight|twelve|sixteen) ?core\y', ' '],
      ['\ycore(i[3579]|2|ultra)', ' \1'],
      ['\y(laptop|notebook|dizustu|mobile)[a-z]*\y', ' '],
      ['\y(processor|cpu|apu|islemci|islemcisi|core|cores|tm)\y', ' '],
      [' +', ' '],
      ['\y(i[357]) x (9[24]0)\y', '\1 \2xm'],
      ['\y(i[357]) ([qul]) (\d{3})\y', '\1 \3\2m'],
      ['\y(i[357]) ([mksx]) (\d{3})\y', '\1 \3\2'],
      [' +', '']];
  end if;
  foreach k slice 1 in array kurallar loop
    m := regexp_replace(m, k[1], k[2], 'g');
  end loop;
  return m;
end;
$$;

create or replace function public.parca_laptop_mu(p_metin text)
returns boolean
language sql
immutable
set search_path = ''
as $$
  select regexp_replace(public.parca_harf(p_metin), '[^a-z0-9]+', ' ', 'g')
         ~ '\y(laptop|notebook|dizustu|mobile)[a-z]*\y';
$$;

-- Sadeleştirilmiş metin bir parça adına benziyor mu? Benzemiyorsa '' döner (dışarı hiç çıkmaz): uzun sayı (telefon,
-- kimlik no), bilinen seri adları dışında 4'ten çok harf (kişi adı, cümle) kabul edilmez.
create or replace function public.parca_adi(p_sade text)
returns text
language sql
immutable
set search_path = ''
as $$
  select case when p_sade ~ '^[a-z0-9]{3,32}$'
      and regexp_replace(p_sade, '^(i[3579]|(pro)?a1[02]|athlon64)', '') !~ '\d{6}'
      and ((p_sade ~ '\d.*\d' and char_length(x.harf) <= 4) or (x.serisiz <> p_sade and char_length(x.harf) <= 2))
    then p_sade else '' end
  from (select s.serisiz, regexp_replace(s.serisiz, '\d', '', 'g') as harf
        from (select regexp_replace(p_sade, '(^|\d)(maxq|mobility|titan|black|super|rtx|gtx|gts|gt|rx|hd|uhd|vega|iris'
          || '|boost|pascal|k?f?plus|pro|xe|xp|arc|series|fury|nano|vii|mx|ti|xt|threadripper|ryzen|athlon|phenom|pentium|celeron'
          || '|sempron|turion|xeon|ultra|atom|quad|duo|solo|gold|silver|extreme|fx|ii|ai|hx|max|neo|micro)+', '\1', 'g') as serisiz) s) x;
$$;

-- ------------------------------------------------------------------------------------------------
-- İstek kaydı. Yanıt, günlük sınır ve metin denetimi oyun_iste ile aynı: true = alındı (aynı istek 7 gün içinde
-- tekrarlanırsa yeni satır açılmaz), false = geçersiz metin ya da sınır doldu.
-- ------------------------------------------------------------------------------------------------
create or replace function public.parca_iste(p_cihaz text, p_tur text, p_metin text, p_algilanan text default null)
returns boolean
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_metin text := regexp_replace(btrim(coalesce(p_metin, '')), '\s+', ' ', 'g');
  v_alg text := nullif(left(regexp_replace(btrim(coalesce(p_algilanan, '')), '\s+', ' ', 'g'), 120), '');
  v_cihaz uuid;
  v_sade text;
  v_alg_sade text;
begin
  if p_tur is null or p_tur not in ('gpu', 'cpu') then
    return false;
  end if;
  if char_length(v_metin) < 2 or char_length(v_metin) > 80 then
    return false;
  end if;
  if coalesce(p_cihaz, '') !~* '^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$' then
    return false;
  end if;
  v_cihaz := p_cihaz::uuid;
  if not public.ip_hiz_kontrol('parca_iste', 30) then
    return false;
  end if;
  if (select count(*) from public.parca_istekleri
      where cihaz = v_cihaz and olusturma > now() - interval '1 day') >= 10 then
    return false;
  end if;
  if exists (
    select 1 from public.parca_istekleri
    where cihaz = v_cihaz and tur = p_tur and lower(metin) = lower(v_metin) and olusturma > now() - interval '7 days'
  ) then
    return true;
  end if;

  v_sade := public.parca_adi(public.parca_sade(p_tur, v_metin));
  v_alg_sade := public.parca_adi(public.parca_sade(p_tur, v_alg));
  insert into public.parca_istekleri (cihaz, tur, metin, algilanan, sade, laptop, alg_sade, alg_laptop, durum)
  values (v_cihaz, p_tur, v_metin, v_alg,
          v_sade, v_sade <> '' and public.parca_laptop_mu(v_metin),
          v_alg_sade, v_alg_sade <> '' and public.parca_laptop_mu(v_alg),
          case when v_sade = '' and v_alg_sade = '' then 'kuyrukta' else 'bekliyor' end);
  return true;
end;
$$;

-- arac/parca_istegi.py okur (herkese açık anahtarla): yalnız sadeleştirilmiş ad ve kişi sayısı.
create or replace function public.parca_istekleri_ozeti(p_gun integer default 30)
returns table (tur text, sade text, laptop boolean, alg_sade text, alg_laptop boolean, kisi integer)
language sql
stable
security definer
set search_path = ''
as $$
  select x.tur, x.sade, x.laptop, x.alg_sade, x.alg_laptop, count(distinct x.cihaz)::integer
  from public.parca_istekleri x
  where x.olusturma > now() - make_interval(days => least(greatest(coalesce(p_gun, 30), 1), 90))
    and (x.sade <> '' or x.alg_sade <> '')
  group by x.tur, x.sade, x.laptop, x.alg_sade, x.alg_laptop
  order by count(distinct x.cihaz) desc, max(x.olusturma) desc
  limit 500;
$$;

-- arac/parca_istegi.py her istek için sonucu yazar (listede / eklendi / kuyrukta). Yeni gizli anahtar istenmediği için
-- herkese açık anahtarla çağrılır: hiçbir şey okutmaz ve silmez, yalnız "durum" alanını değiştirir; dışarıdan
-- bozulsa bile sonraki çalıştırma son 30 günün durumlarını yeniden yazar. Dönüş: değişen satır sayısı.
create or replace function public.parca_sonuc_yaz(p_sonuclar jsonb)
returns integer
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_sayi integer;
begin
  if p_sonuclar is null or jsonb_typeof(p_sonuclar) <> 'array' or jsonb_array_length(p_sonuclar) > 500 then
    return 0;
  end if;
  if not public.ip_hiz_kontrol('parca_sonuc', 60) then
    return 0;
  end if;
  update public.parca_istekleri i set durum = s.sonuc
  from (
    select distinct on (e ->> 'tur', e ->> 'sade', e ->> 'laptop', e ->> 'alg_sade', e ->> 'alg_laptop')
      e ->> 'tur' as tur, e ->> 'sade' as sade, e ->> 'laptop' as laptop, e ->> 'alg_sade' as alg_sade,
      e ->> 'alg_laptop' as alg_laptop, e ->> 'sonuc' as sonuc
    from jsonb_array_elements(p_sonuclar) e
    where e ->> 'sonuc' in ('listede', 'eklendi', 'kuyrukta')
  ) s
  where i.tur = s.tur and i.sade = s.sade and i.laptop::text = s.laptop
    and i.alg_sade = s.alg_sade and i.alg_laptop::text = s.alg_laptop
    and (i.sade <> '' or i.alg_sade <> '')
    and i.olusturma > now() - interval '90 days'
    and i.durum <> s.sonuc;
  get diagnostics v_sayi = row_count;
  return v_sayi;
end;
$$;

-- ------------------------------------------------------------------------------------------------
-- Tetikleme: yeni Edge Function ve gizli anahtar yok. Oyun isteğinin 30 dakikalık sırası parça isteğini de sayar
-- (aynı tanım oyun_istegi_tetik.sql'de de var; hangisi sonra çalışırsa çalışsın sonuç aynı).
-- ------------------------------------------------------------------------------------------------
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

drop trigger if exists oyun_istegi_bildir on public.parca_istekleri;
create trigger oyun_istegi_bildir
  after insert on public.parca_istekleri
  for each row execute function public.oyun_istegi_bildir();

-- Bekleyen istek kontrolü (pg_cron, 5 dakikada bir). oyun_istegi_bildir 30 dakika dolmadan gelen isteği çağırmaz; o istek
-- yeni bir istek gelene kadar beklemesin diye süre dolunca Edge Function buradan çağrılır. Koşul oyun_istegi_tetik_al ile
-- aynıdır ama sıra burada ALINMAZ ("son" değişmez): onu Edge Function alır.
create or replace function public.istek_bekleyen_tetikle()
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  if exists (
    select 1 from public.tetikler t
    where t.ad = 'oyun_istegi' and t.son <= now() - interval '30 minutes'
      and (exists (select 1 from public.oyun_istekleri i
                   where i.olusturma > greatest(t.son, now() - interval '24 hours'))
           or exists (select 1 from public.parca_istekleri p
                      where p.olusturma > greatest(t.son, now() - interval '24 hours')))
  ) then
    perform net.http_post(
      url := 'https://esripzpafrwdqnhotfaq.supabase.co/functions/v1/oyun-istegi',
      body := '{}'::jsonb,
      headers := jsonb_build_object('Content-Type', 'application/json'),
      timeout_milliseconds := 5000
    );
  end if;
exception when others then
  raise warning 'oyun-istegi çağrılamadı: %', sqlerrm;
end;
$$;

-- ------------------------------------------------------------------------------------------------
-- "Verilerimi sil" parça isteklerini de siler (aynı tablolar kurulum.sql ve guncelleme_v3_v4_ve_koruma.sql'de de)
-- ------------------------------------------------------------------------------------------------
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
  delete from public.parca_istekleri where cihaz = p_cihaz;
end;
$$;

-- ------------------------------------------------------------------------------------------------
-- İzinler
-- ------------------------------------------------------------------------------------------------
revoke all on function public.parca_harf(text) from public, anon, authenticated;
revoke all on function public.parca_sade(text, text) from public, anon, authenticated;
revoke all on function public.parca_laptop_mu(text) from public, anon, authenticated;
revoke all on function public.parca_adi(text) from public, anon, authenticated;
revoke all on function public.oyun_istegi_tetik_al() from public, anon, authenticated;
revoke all on function public.istek_bekleyen_tetikle() from public, anon, authenticated, service_role;
revoke all on function public.parca_iste(text, text, text, text) from public;
revoke all on function public.parca_istekleri_ozeti(integer) from public;
revoke all on function public.parca_sonuc_yaz(jsonb) from public;
revoke all on function public.fps_sil(uuid) from public;

grant execute on function public.oyun_istegi_tetik_al() to service_role;
grant execute on function public.parca_iste(text, text, text, text) to anon, authenticated;
grant execute on function public.parca_istekleri_ozeti(integer) to anon, authenticated;
grant execute on function public.parca_sonuc_yaz(jsonb) to anon, authenticated;
grant execute on function public.fps_sil(uuid) to anon, authenticated;

-- 5 dakikada bir. Aynı adla yeniden kurulan iş güncellenir, çoğalmaz. Günlük işlere dokunulmaz.
select cron.schedule('istek-kontrol', '*/5 * * * *', 'select public.istek_bekleyen_tetikle()');

notify pgrst, 'reload schema';
