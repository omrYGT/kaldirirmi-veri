# Kaldırır Mı? · Oyun verisi ve araçlar

Bu depoda Kaldırır Mı? Android uygulamasının oyun listesi ve bu listeyi üreten araçlar var. Uygulamanın Flutter kodu burada değil, geliştiricinin bilgisayarında duruyor.

**Bu depoda gizli bilgi yok ve hiçbir zaman olmamalı.** Supabase gizli anahtarı, IGDB/Twitch Client Secret, yükleme anahtarı (upload-keystore.jks), key.properties ve şifreler buraya asla konmaz. İş akışındaki Supabase anahtarı, uygulamanın içinde de bulunan herkese açık (publishable) anahtardır.

## Uygulama nereden indiriyor?

Uygulama en fazla 12 saatte bir `yayin/surum.json` dosyasına bakar. Sürüm numarası telefondakinden büyükse `yayin/oyunlar.json` ve `yayin/parcalar.json` dosyalarını indirir. İnternet yoksa uygulamanın içindeki liste kullanılır.

## Günlük iş

`.github/workflows/gunluk.yml` her gün Türkiye saatiyle 11:01 ve 19:00'da `arac/gunluk.py` betiğini çalıştırır. Saati Supabase tutar (`sunucu/gunluk_tetik.sql`); GitHub'ın kendi zamanlaması (12:37 ve 20:37) yalnız yedektir:

1. Supabase'e küçük bir sorgu atar. Böylece ücretsiz plandaki proje duraklatılmaz.
2. Steam'in "Yeni çıkanlar" ve "Çok satanlar" listelerine, SteamSpy'ın son iki haftanın en çok oynananlar listesine bakar. Listede olmayan ve yeterince ilgi gören oyunları `data/gunluk_oyunlar.json` dosyasına ekler.
3. DLSS / FSR destek listesini yeniden eşleştirir.
4. `yayin/oyunlar.json`, `yayin/parcalar.json` ve `yayin/surum.json` dosyalarını yeniler. Listeler değişmediyse sürüm de değişmez.
5. Gereksinimlerde geçip listemizde olmayan parçaları `data/rapor/eksik_parcalar.json` dosyasına yazar.

## Yeni parça eklemek

Yeni çıkan bir ekran kartı ya da işlemci `data/yeni_parcalar.json` dosyasına eklenir. Ertesi günkü iş onu hem oyun gereksinimlerinin eşleştirmesine hem de uygulamanın parça listesine (PC'm ekranı) ekler. Dosyanın başındaki açıklama alanları anlatıyor. Bilerek eklenmeyen eski ya da hatalı adlar `yoksay` listesine yazılır, raporda bir daha görünmez.

Uygulamadan istenen parça da kendiliğinden eklenebilir: istek Supabase'e yazılır (`sunucu/parca_istegi.sql`), oyun istekleriyle aynı iş (`oyun_istegi.yml`) içinde `arac/parca_istegi.py` onu işler. Parça `data/parca_katalogu.json`'da kesin eşleşirse listeye geçer. Kaynakları uyuşmayan (`"onay": true`) ya da tanınmayan parça eklenmez, Supabase'de bekler; sırayı `sunucu/parca_onay_kuyrugu.sql` gösterir. Kullanıcının yazdığı metin depoya ve loglara yazılmaz. Böyle eklenen parça oyunların gereksinim puanlarını değiştirmez.

Onay bekleyen bir parçayı eklemek için katalogdaki kaydı `"onay": false` yap: sonraki istekte listeye geçer. Yeni ekran kartının FPS videolarını YouTube işi arar (`data/youtube/oncelikli_kartlar.json`).

İşin sonucunu görmek için **Actions** sekmesine gir. Elle çalıştırmak için de oradan **Günlük güncelleme > Run workflow**'a bas.

GitHub, 60 gün boyunca hiçbir değişiklik olmayan depolarda zamanlanmış işleri durdurur. Günlük iş yeni oyun buldukça depoya yazdığı için bu normalde olmaz. Olursa Actions sekmesinden işi yeniden açman yeterli.

## Elle FPS okuması eklemek

Tahmini gerçek testten uzak olan oyuna YouTube videosundan okuduğun değer `data/youtube/elle_okumalar.json`'a bir satır olarak eklenir (alanlar dosyadaki diğer satırlarla aynı; video başlığı, açıklaması ve yayın tarihi yazılmaz). Oyunun **en az iki farklı kart ve iki farklı kanaldan** okuması olmalı, yoksa o oyunun okumaları hiç kullanılmaz. Test 1080p olmalı; ölçekleme, kare üretme ve ışın izleme kapalı olmalı. **AVG kuralı:** ekranda AVG varsa AVG yazılır, yoksa aynı ayardaki okumaların aritmetik ortalaması. Okumalar tahmini **düşürüyorsa** bir şart daha var: Düşük ya da Orta ayarda ve puanı 35'in altında zayıf bir kartla (ör. UHD 630, Radeon 610M) en az bir okuma; güçlü kartla düşürülen oyun zayıf bilgisayarda haksız yere "Kaldırmaz"a düşebiliyor. Kart ve işlemci adı `yayin/parcalar.json`'daki adla birebir aynı yazılır. Aynı video `olcumler.json`'da da varsa elle okuma sayılmaz. Okumalar iki kart ve iki kanalla tahminin 2,2 katından fazlaysa geliştiricinin yazdığı ekran kartı yanıltıcıdır: oyuna `data/gereksinim_duzeltme.json`'da başlangıç çarpanı (`gpu`) verilebilir. Yazılan işlemci çok eskiyse tahmin güçlü kartlarda bütün ayarlarda aynı ve gerçeğin 2-3 katı çıkar; o zaman aynı dosyaya `tavan` yazılır (kurallar dosyanın başında). Yeni değerler bir sonraki günlük işten sonra yayına girer.

## Ölçümsüz oyunları bütün YouTube'da aramak

YouTube işi hiç ölçümü olmayan ya da tek videosu olan oyunları her gün bütün YouTube'da arar (günde en fazla 20 oyun). Ayarı `data/youtube/ayar.json`'daki `genis_arama`:

- `"acik"`: `false` yapılırsa arama durur.
- `"tahmine_kat"`: `false` iken bulunan ölçümler yalnız toplanır, uygulamadaki tahminler değişmez. `true` yapılınca **en az iki farklı kart ve iki farklı kanaldan** okunan ve kanalları birbirinden en çok %25 ayrı olan oyunların tahminine girer.

Sonuçlar her çalıştırmanın Actions özetinde, **Öncelik** başlığının altındadır: aranan ve bulunamayan oyunlar, kabul edilen ölçüm, çelişen oyunlar, ölçümsüz oyun sayısının düne göre farkı.

## Klasörler

| Klasör / dosya | Ne işe yarar |
| --- | --- |
| `yayin/` | Uygulamanın indirdiği oyun listesi (`oyunlar.json`), parça listesi (`parcalar.json`) ve sürüm bilgisi (`surum.json`) |
| `data/yeni_parcalar.json` | Sonradan eklenen ekran kartları ve işlemciler |
| `data/parca_katalogu.json` | Listemizde olmayan parçalar: istenince kendiliğinden eklenir ya da onay bekler |
| `data/kart_ozellik.json` | Masaüstü kartların güç tüketimi, önerilen güç kaynağı, PCIe, sürücü durumu ve teknoloji kuralları; yalnız elle değişir, günlük iş değiştirmez |
| `data/kart_fiyat.json` | Masaüstü kartların yaklaşık TL fiyat aralığı; isteğe bağlı mağaza adı ve ürün adresi; elle girilir, günlük iş değiştirmez |
| `data/amd_adlari.json` | AMD işlemcilerin Windows'ta görünen adları ("w/ Radeon 780M Graphics", "Eight-Core Processor"); uygulama işlemciyi bu adlarla tanır. Parça isteğiyle otomatik eklenip adı burada olmayanlar `data/rapor/parca_istegi.json` içinde `windows_adi_eksik` listesinde ve iş özetinde görünür |
| `data/cikis_duzeltme.json` | Elle doğrulanmış çıkış tarihleri; Steam'in tarihini ezer, günlük iş değiştirmez |
| `data/youtube/elle_okumalar.json` | Elle okunan FPS testleri ("Elle FPS okuması eklemek"); günlük iş değiştirmez |
| `data/youtube/genis_arama.json` | Geniş aramanın durumu ("Ölçümsüz oyunları bütün YouTube'da aramak"); YouTube işi yazar |
| `data/youtube/celiskiler.json` | Tahminle 1,8 kattan fazla çelişen testler (`arac/celiski.py`). Günlük iş yazar; bu testler doğrulanana kadar hesaba girmez, YouTube işi onları güçlü modelle yeniden okur |
| `data/gereksinim_duzeltme.json` | Gereksinimi yanıltıcı oyunların ekran kartı çarpanı ve işlemci tavanı düzeltmesi; günlük iş değiştirmez |
| `data/yazili_incelemeler.json` | YouTube testi olmayan oyunlar için donanım sitelerinin ölçümleri (zayıf ağırlıkla tek çarpan, `motor/yazili_inceleme.py`; deneme: `arac/yazili_deneme.py`); günlük iş değiştirmez |
| `data/low_incelemeler.json` | Yazılı incelemelerin %1 low / ortalama FPS oranları; yalnız `lowOran`'a girer, günlük iş değiştirmez |
| `data/rapor/eksik_parcalar.json` | Günlük işin raporu: tanınmayan parçalar ve okunamayan gereksinimler |
| `arac/gunluk.py` | Günlük iş |
| `arac/oyun_istegi.py`, `arac/parca_istegi.py` | Uygulamadan gelen oyun ve parça istekleri |
| `arac/youtube_fps.py` | YouTube videolarından FPS ölçümü |
| `arac/okuma_denemesi.py` | Elle başlatılan deneme: FPS sayacı yüksek çözünürlükte daha doğru okunuyor mu? Sonucu hesaba girmez |
| `arac/yama_farki.py` | Elle başlatılan ölçüm (Actions > **Yama farkı** > Run workflow): büyük yamadan önce ve sonra çekilmiş testler farklı mı? Sonucu `data/rapor/yama_farki.md`; hesaba girmez |
| `motor/uygulama_verisi.py` | Oyun listelerini birleştirir, uygulamanın okuduğu listeyi üretir (`--cikti klasör`) |
| `motor/parcalar.py`, `motor/parca_uret.py` | Gereksinimlerdeki donanım adlarını eşleştirir, parça listesini üretir |
| `motor/olcekleme_eslestir.py` | DLSS / FSR / XeSS destek listelerini oyunlarla eşleştirir |
| `data/` | Steam oyunları, elle eklenen oyunlar, günlük işin bulduğu oyunlar, oyun katsayıları, popülerlik, ölçekleme listeleri |
| `kalibrasyon/` | RTX 3050 Laptop ölçümleri ve oyun katsayısı hesabı |
| `sunucu/` | Supabase tablo ve fonksiyonları (SQL) |
| `magaza/` | Mağaza metinleri ve görsel üreten betikler. Görsellerin kendisi zip yedeğinde |
| `steam_veri.py`, `steamspy_istatistik.py`, `igdb_kapak.py` | Büyük veri toplama betikleri (elle çalıştırılır) |

## Her yayından sonra

Uygulamanın yeni bir sürümü mağazaya (Play / Microsoft Store) çıktıktan sonra:

- [ ] `yayin/uygulama.json`: iki platformda da `"son"` yeni sürüm olsun (`"enAz"` sadece eski sürümler zorla güncellenecekse değişir). Güncellenmezse Windows'ta ve Play dışı kurulumlarda "yeni sürüm var" şeridi çıkmaz.
  - Pro çıkınca, yeni sürüm iki mağazada da yayındayken aynı dosyaya `"pro": "cikti"` eklenir: "Pro çıkınca haber ver" diyenlere bir kez haber gider (geri alınamaz).
- [ ] `data/surum_notlari.json`: yeni sürümün `{"baslik", "ozet"}` kaydı olsun. Günlük iş duyuruyu buradan `data/duyurular.json`'a ekler (diğer diller `data/surum_haberleri/`'nden gelir); kayıt yoksa raporda "Sürüm notu eksik" uyarısı çıkar. Elle silinen sürüm duyurusu (`data/surum_duyurusu.json`'da görülmüş) tekrar eklenmez.
- [ ] `data/surum_haberleri/X-Y-Z.json` ve `yayin/duyuru/X-Y-Z/`: haberin 7 dilde metni, kapağı ve görselleri. Görselleri `python arac/haber_gorseli/uret.py X.Y.Z` üretir. Eksikse haber düz özetle görünür, raporda "Sürüm haberi görseli eksik" uyarısı çıkar.
- [ ] Sembol yedeği: Flutter projesindeki `semboller/<sürüm>/` klasörü (`--split-debug-info` çıktısı) depoya girmez; yedeklenmezse yayındaki sürümün çökme kayıtları `flutter symbolize` ile okunamaz.

## Uygulamaya yeni liste koymak

Yeni bir uygulama sürümü yayınlanırken `yayin/` klasöründeki üç dosya, Flutter projesindeki `assets/data/` klasörüne kopyalanır. Böylece uygulamanın içindeki liste de güncel olur.
