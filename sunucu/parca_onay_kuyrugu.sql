-- Kaldırır Mı? - Onay bekleyen parça istekleri (son 90 gün). Yalnız okur, hiçbir şeyi değiştirmez.
-- Supabase > SQL Editor'e yapıştırıp çalıştırın. Kişisel veri göstermez: tür, sadeleştirilmiş ad, kaç kişi istedi.
-- "(ad okunamadı)": yazılan şey bir parça adına benzemiyor.
select
  tur as "tür",
  coalesce(nullif(sade, ''), nullif(alg_sade, ''), '(ad okunamadı)') as "parça",
  count(distinct cihaz) as "kişi"
from public.parca_istekleri
where durum = 'kuyrukta' and olusturma > now() - interval '90 days'
group by 1, 2
order by 3 desc, 2;
