# Kaldırır Mı? (Veri Hattı ve Web Sitesi) — Antigravity Proje Kuralları

## Kullanıcı
- Ömer, yeni başlayan bir geliştirici. Bütün cevaplar **Türkçe**, kısa ve adım adım olsun.
- İngilizce arayüzlü sitelerde (GitHub, Play Console, Partner Center) düğme adlarını İngilizce yaz.

## Güvenlik ve Çalışma Kuralları — Kesin Kurallar
- key.properties, *.jks ve kaldirirmi_anahtar klasörü asla okunmaz, loglanmaz, paylaşılmaz.
- Gizli anahtarlar (Supabase service_role, IGDB/Twitch, DeepL, YouTube, Gemini, GitHub token) koda veya sohbete yazılmaz.
- Kullanıcıya açıkça sormadan dosya silme, git push, mağaza gönderimi ve Supabase migration çağrısı yapılmaz.
- SEMA 1 yapısı bozulmaz; yeni alanlar yalnızca isteğe bağlı eklenir.
- FPS motoru 3 kopya (Dart, Python, topluluk_kalibrasyon) her zaman eşitlik testiyle doğrulanır.
- Testler `python arac/testleri_calistir.py` ile çalıştırılır: bütün test dosyalarını çalıştırır ve testlerden önce
  ve sonra `git status`'un temiz olduğunu denetler (test repodaki bir veri dosyasını değiştirirse başarısız olur).

> Not: Bu depoda gizli bilgi yoktur ve hiçbir zaman olmamalıdır. Supabase *publishable* anahtarı herkese açıktır.

## Proje
- Bu çalışma alanında iki depo vardır: `C:\src\kaldirirmi` (Flutter uygulaması) ve `C:\src\kaldirirmi-veri` (veri hattı ve web sitesi).
- Bu depo oyun/parça listelerini, kalibrasyon verilerini, web sitesini (`site/`) ve Supabase SQL dosyalarını (`sunucu/`, `supabase/`) içerir.
- Günlük iş (`.github/workflows/gunluk.yml` → `arac/gunluk.py`) `yayin/` altındaki JSON dosyalarını günceller; Flutter uygulaması bu dosyaları indirir.
