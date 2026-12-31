-- Kaldırır Mı? - v5: laptop YouTube kanallarının topluluk doğrulaması
-- Sıra: kurulum.sql -> guncelleme_v2_cozunurluk.sql -> guncelleme_v3_v4_ve_koruma.sql -> oyun_istegi_tetik.sql -> bu dosya
-- guncelleme_v7_bildirim_guvenligi.sql uygulanmışsa bu dosyadan sonra onu yeniden çalıştır (süzgeç orada).
--
-- laptop_dogrulama_ozeti: SADECE laptop kartlarının toplu verisi. Oyun + kart + ayar için 1080p, ölçeklemesiz,
-- DLSS 5 kapalı bildirimlerin ortanca FPS'i ve cihaz sayısı; en az p_en_az (en az 2) farklı cihaz.
-- Tek tek bildirimler, cihaz kimlikleri, işlemci / RAM / watt gelmez. Günlük güncelleme (arac/gunluk.py)
-- bununla laptop kanallarının (ör. Benchmark Blitzz) ölçümlerini karşılaştırır; depoya yalnız çakışma sayısı ve
-- medyan fark yazılır.
-- TGP: p_watt_min / p_watt_max verilirse watt'ı yazılı bildirim bu aralıkta olmalı; watt'ı boş bildirimler
-- (kullanıcı "Bilmiyorum" demiş) her zaman dahildir. Günlük, kart başına test laptopunun TGP aralığıyla çağırır.

drop function if exists public.laptop_dogrulama_ozeti(integer);

create or replace function public.laptop_dogrulama_ozeti(p_en_az integer default 2,
                                                          p_watt_min smallint default null,
                                                          p_watt_max smallint default null)
returns table (oyun_id integer, gpu text, ayar text, fps real, cihaz_sayisi integer)
language sql
stable
security definer
set search_path = ''
as $$
  select
    x.oyun_id,
    x.gpu,
    x.ayar,
    (percentile_cont(0.5) within group (order by x.fps))::real as fps,
    count(distinct x.cihaz)::integer as cihaz_sayisi
  from public.fps_bildirimleri x
  where x.gpu ilike '%laptop%'
    and x.cozunurluk = 1080
    and x.olcekleme = 'kapali'
    and not x.dlss5
    and (x.gpu_watt is null or ((p_watt_min is null or x.gpu_watt >= p_watt_min)
                                and (p_watt_max is null or x.gpu_watt <= p_watt_max)))
  group by x.oyun_id, x.gpu, x.ayar
  having count(distinct x.cihaz) >= greatest(coalesce(p_en_az, 2), 2);
$$;

revoke all on function public.laptop_dogrulama_ozeti(integer, smallint, smallint) from public;
grant execute on function public.laptop_dogrulama_ozeti(integer, smallint, smallint) to anon, authenticated;

notify pgrst, 'reload schema';
