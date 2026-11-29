# Kaldırır Mı? · Oyun verisi ve araçlar

Bu depoda Kaldırır Mı? Android uygulamasının oyun listesi ve bu listeyi üreten araçlar var. Uygulamanın Flutter kodu burada değil, geliştiricinin bilgisayarında duruyor.

**Bu depoda gizli bilgi yok ve hiçbir zaman olmamalı.** Supabase gizli anahtarı, IGDB/Twitch Client Secret, yükleme anahtarı (upload-keystore.jks), key.properties ve şifreler buraya asla konmaz. İş akışındaki Supabase anahtarı, uygulamanın içinde de bulunan herkese açık (publishable) anahtardır.

## Uygulama nereden indiriyor?

Uygulama en fazla 12 saatte bir `yayin/surum.json` dosyasına bakar. Sürüm numarası telefondakinden büyükse `yayin/oyunlar.json` dosyasını indirir. İnternet yoksa uygulamanın içindeki liste kullanılır.

## Günlük iş

`.github/workflows/gunluk.yml` her gün Türkiye saatiyle 04:17'de `arac/gunluk.py` betiğini çalıştırır:

1. Supabase'e küçük bir sorgu atar. Böylece ücretsiz plandaki proje duraklatılmaz.
2. Steam'in "Yeni çıkanlar" ve "Çok satanlar" listelerine, SteamSpy'ın son iki haftanın en çok oynananlar listesine bakar. Listede olmayan ve yeterince ilgi gören oyunları `data/gunluk_oyunlar.json` dosyasına ekler.
3. DLSS / FSR destek listesini yeniden eşleştirir.
4. `yayin/oyunlar.json` ve `yayin/surum.json` dosyalarını yeniler. Liste değişmediyse sürüm de değişmez.

İşin sonucunu görmek için **Actions** sekmesine gir. Elle çalıştırmak için de oradan **Günlük güncelleme > Run workflow**'a bas.

GitHub, 60 gün boyunca hiçbir değişiklik olmayan depolarda zamanlanmış işleri durdurur. Günlük iş yeni oyun buldukça depoya yazdığı için bu normalde olmaz. Olursa Actions sekmesinden işi yeniden açman yeterli.

## Klasörler

| Klasör / dosya | Ne işe yarar |
| --- | --- |
| `yayin/` | Uygulamanın indirdiği liste (`oyunlar.json`) ve sürüm bilgisi (`surum.json`) |
| `arac/gunluk.py` | Günlük iş |
| `motor/uygulama_verisi.py` | Oyun listelerini birleştirir, uygulamanın okuduğu listeyi üretir (`--cikti klasör`) |
| `motor/parcalar.py`, `motor/parca_uret.py` | Gereksinimlerdeki donanım adlarını eşleştirir, parça listesini üretir |
| `motor/olcekleme_eslestir.py` | DLSS / FSR / XeSS destek listelerini oyunlarla eşleştirir |
| `data/` | Steam oyunları, elle eklenen oyunlar, günlük işin bulduğu oyunlar, oyun katsayıları, popülerlik, ölçekleme listeleri |
| `kalibrasyon/` | RTX 3050 Laptop ölçümleri ve oyun katsayısı hesabı |
| `sunucu/` | Supabase tablo ve fonksiyonları (SQL) |
| `magaza/` | Mağaza metinleri ve görsel üreten betikler. Görsellerin kendisi zip yedeğinde |
| `steam_veri.py`, `steamspy_istatistik.py`, `igdb_kapak.py` | Büyük veri toplama betikleri (elle çalıştırılır) |

## Uygulamaya yeni liste koymak

Yeni bir uygulama sürümü yayınlanırken `yayin/oyunlar.json` ve `yayin/surum.json`, Flutter projesindeki `assets/data/` klasörüne kopyalanır. Böylece uygulamanın içindeki liste de güncel olur.
