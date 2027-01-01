-- Kaldırır Mı? — sunucu güncellemesi v8: "Pro çıkınca haber ver" diyenlerin anonim sayısı (uygulama 0.12.3)
-- NE ZAMAN: guncelleme_v7_bildirim_guvenligi.sql'den SONRA, 0.12.3 mağazalara çıkmadan ÖNCE, Supabase > SQL Editor'da bir kez.
-- Veri silmez. İkinci kez çalıştırılırsa hata vermez, sayılanlar durur. Bu dosya çalışmadan da uygulamadaki özellik çalışır;
-- yalnız sayım yapılamaz.
--
-- DİKKAT: v7 yeniden çalıştırılırsa bu da çalıştırılmalı. v7 (ve kurulum.sql, guncelleme_v3_v4_ve_koruma.sql, parca_istegi.sql)
-- fps_sil'i pro_ilgi'yi bilmeyen hâline döndürür; "Verilerimi sil" o zaman bu satırı silmez.
--
-- GİZLİLİK: yalnız rastgele cihaz kimliği, platform ve zaman saklanır. E-posta, ad, IP, donanım yok. Kullanıcı isteği
-- kapatınca ya da verilerini silince satır silinir. Bildirimi sunucu göndermez; bu tablo yalnız sayı içindir.

begin;
set local lock_timeout = '10s';

do $$
begin
  if to_regprocedure('public.fps_gizli_ozet(text,integer)') is null or to_regclass('public.fps_guvenilmez') is null then
    raise exception 'önce guncelleme_v7_bildirim_guvenligi.sql; hiçbir şey değiştirilmedi';
  end if;
end $$;

-- ================================================================================================
-- 1) TABLO: cihaz başına tek satır
-- ================================================================================================
create table if not exists public.pro_ilgi (
  cihaz uuid primary key,
  platform text not null check (platform in ('android', 'windows')),
  zaman timestamptz not null default now()
);

-- RLS açık ve politika yok: tablo doğrudan okunamaz, yazılamaz.
alter table public.pro_ilgi enable row level security;
revoke all on table public.pro_ilgi from public, anon, authenticated, service_role;

-- ================================================================================================
-- 2) AÇ / KAPAT: açıkken satırı ekler (aynı cihaz iki kez sayılmaz), kapalıyken siler (silmede sınır yok)
-- ================================================================================================
create or replace function public.pro_ilgi_ayarla(p_cihaz uuid, p_platform text, p_acik boolean)
returns void
language plpgsql
security definer
set search_path = ''
as $$
begin
  if p_acik then
    if not public.ip_hiz_kontrol('pro_ilgi', 30) then
      raise exception 'gunluk_sinir';
    end if;
    insert into public.pro_ilgi (cihaz, platform) values (p_cihaz, p_platform)
    on conflict (cihaz) do nothing;
  else
    delete from public.pro_ilgi where cihaz = p_cihaz;
  end if;
end;
$$;

revoke all on function public.pro_ilgi_ayarla(uuid, text, boolean) from public, anon, authenticated, service_role;
grant execute on function public.pro_ilgi_ayarla(uuid, text, boolean) to anon, authenticated;

-- ================================================================================================
-- 3) SİLME (Hakkında > Verilerimi sil): v7'deki tanım + son satır. İzinleri değişmez.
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
  delete from public.pro_ilgi where cihaz = p_cihaz;
end;
$$;

commit;

-- Sunucunun fonksiyon listesini hemen yenilemesi için
notify pgrst, 'reload schema';

-- ================================================================================================
-- 4) KAÇ KİŞİ İLGİLENİYOR: aşağıdaki sorguyu (/* ile */ arasını) SQL Editor'a yapıştır. Yalnız okur, cihaz kimliği göstermez.
-- ================================================================================================
/* SAYI
select coalesce(platform, 'toplam') as platform, count(*) as kisi
from public.pro_ilgi
group by grouping sets ((), (platform))
order by grouping(platform) desc, platform;
*/
