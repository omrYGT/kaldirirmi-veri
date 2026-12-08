# Steam / Epic'ten içe aktarma

Uygulamada Oyunlar ekranındaki "Kütüphanem" ve "İstek listem" filtrelerinde iki düğme var:
"Steam'den içe aktar" ve (sadece Windows'ta) "Epic'ten içe aktar".

| Kaynak | Nereden | İnternet | Sunucumuz |
|---|---|---|---|
| Steam: sahip olunan oyunlar ve istek listesi | `steam-kutuphane` Edge Function üzerinden Steam Web API | gerekir | evet (kimlik saklanmaz) |
| Steam: bu bilgisayarda kurulu oyunlar (Windows) | `loginusers.vdf`, `libraryfolders.vdf`, `appmanifest_*.acf` | gerekmez | hayır |
| Epic: bu bilgisayarda kurulu oyunlar (Windows) | `C:\ProgramData\Epic\EpicGamesLauncher\Data\Manifests\*.item` | gerekmez | hayır |

Epic hesabına giriş ya da oturum bilgisi kullanılmaz. Listede olmayan oyunlar `oyun_iste` ile istenir:
Steam oyunları `steam:<appid>` metniyle (günlük iş `arac/gunluk.py` bunu arama yapmadan appid olarak alır),
Epic oyunları adlarıyla.

## Steam Aile

Steam'in aile kütüphanesi için resmi API'si yok; belgelenmemiş uç nokta oturum çerezi istiyor ve
**kullanılmıyor**. Bunun yerine Kütüphanem'de "Aile üyesi ekle" ile en fazla 5 üyenin profil linki / özel adı
eklenir; her biri aynı `steam-kutuphane` fonksiyonuyla çekilir (sadece sahip olunan oyunlar) ve "Aile" rozetiyle
birleştirilir. Üyeler sadece cihazda saklanır. Profili gizli üye "Profil gizli" uyarısı alır, diğerleri yine gelir.
Fonksiyonda değişiklik yok. Windows'ta aile paylaşımıyla kurulan oyunların `appmanifest` dosyası normal oyunlarla
aynıdır (sadece `LastOwner` başka hesaptır), bu yüzden onlar da "kurulu" sayılır.

## Edge Function: `steam-kutuphane`

- Girdi (POST, JSON): `{"girdi": "<SteamID64 | profil linki | özel ad>"}`
- Özel ad (`steamcommunity.com/id/<ad>` ya da sadece ad) `ISteamUser/ResolveVanityURL/v1` ile çözülür.
- Sahip olunan oyunlar: `IPlayerService/GetOwnedGames/v1` (`include_played_free_games=1`, `include_appinfo=0`).
- İstek listesi: `IWishlistService/GetWishlist/v1` (Valve'ın güncel resmi uç noktası; eski
  `store.steampowered.com/wishlist/.../wishlistdata` adresi kaldırıldı, kullanılmıyor).
- Cevap: `200 {"sahip": [appid...] | null, "istek": [appid...]}`. `sahip: null` = profilde "Oyun ayrıntıları" gizli.
- Hatalar (`{"hata": kod}`):

| HTTP | kod | Anlamı |
|---|---|---|
| 400 | `girdi_gecersiz` | SteamID64, profil linki ya da özel ad değil |
| 404 | `bulunamadi` | Özel ad bir profile karşılık gelmiyor |
| 403 | `profil_gizli` | Oyun ayrıntıları gizli ve istek listesi boş/gizli (Steam ikisini ayırmıyor) |
| 429 | `sinir` | Aynı IP'den dakikada 10'dan fazla istek |
| 405 | `yontem` | POST değil |
| 500 | `ayar_eksik` | `STEAM_API_KEY` secret'ı eklenmemiş |
| 502 | `steam_hatasi` | Steam cevap vermedi ya da hata verdi |

- Gizlilik: SteamID, girdi ve liste hiçbir yerde saklanmaz ve loglanmaz (fonksiyonda `console` çağrısı yok,
  testi var). Girdi URL'de değil POST gövdesinde gider; Supabase'in istek kayıtlarına düşmez.
- Sınır: IP başına dakikada 10 istek. Sayaç bellekte, IP'nin SHA-256 özetiyle tutulur (IP'nin kendisi değil).
  Supabase birden çok kopya (isolate) çalıştırabildiği için sınır yaklaşıktır; kötüye kullanıma karşı yeter.
- Testler: `STEAM_KUTUPHANE_TEST=1 deno test --allow-env supabase/functions/steam-kutuphane/index_test.ts`

## Yayınlama (Ömer)

1. **Steam Web API anahtarı al:** <https://steamcommunity.com/dev/apikey> → Domain Name: `kaldirirmi` →
   şartları kabul et → **Register**. Anahtar sadece bu sayfada görünür; kimseyle paylaşma.
2. **Anahtarı Supabase'e ekle:** Supabase Dashboard → projen → **Edge Functions** → **Secrets** →
   **Add new secret** → Name: `STEAM_API_KEY`, Value: anahtar → **Save**.
   (Terminalden `supabase secrets set` de olur ama anahtar komut geçmişine yazılır; Dashboard daha güvenli.)
3. **Fonksiyonu yayınla** (bu depo klasöründe, Supabase CLI ile giriş yapılmışken):

   ```
   supabase functions deploy steam-kutuphane --no-verify-jwt --project-ref esripzpafrwdqnhotfaq
   ```

   `--no-verify-jwt` gerekli: uygulamada kullanıcı girişi yok, istek publishable anahtarla gelir
   (`oyun-istegi` de böyle).
4. **Dene** (Valve'ın herkese açık deneme hesabıyla; `<publishable>` yerine uygulamadaki publishable anahtar):

   ```
   curl -X POST https://esripzpafrwdqnhotfaq.supabase.co/functions/v1/steam-kutuphane \
     -H "apikey: <publishable>" -H "Content-Type: application/json" \
     -d '{"girdi":"76561197960287930"}'
   ```

   Beklenen: `{"sahip":[...],"istek":[...]}` ya da profil gizliyse `{"hata":"profil_gizli"}`.
   `{"hata":"ayar_eksik"}` gelirse 2. adım eksik. Kendi profil linkinle de dene.
5. Uygulamada: Oyunlar → Kütüphanem → **Steam'den içe aktar**. Fonksiyon yayınlanmadan önce uygulama
   "Steam'e şu an ulaşılamıyor" der, çökmez.

## Gizlilik politikasına eklenecek bölüm

### Türkçe

**Steam ve Epic'ten içe aktarma (isteğe bağlı)**

"Steam'den içe aktar"ı kullanırsan girdiğin Steam profil linki, SteamID'n ya da profil adın, sahip olduğun
oyunların ve istek listenin alınması için sunucumuz (Supabase) üzerinden Valve'ın Steam Web API'sine iletilir.
Sunucumuz bu kimliği ve gelen listeyi saklamaz, kaydetmez ve başka hiçbir amaçla kullanmaz. Kötüye kullanımı
önlemek için IP adresinin tek yönlü özeti en fazla bir dakika bellekte tutulur. Gelen liste yalnızca oyun
numaralarından oluşur ve sadece cihazında saklanır; Ayarlar → "İçe aktarılan listeyi sil" ile silebilirsin.
Steam istek listendeki oyunlar uygulamadaki İstek listem'e eklenir ve silme işlemiyle oradan da çıkarılır.
Aile üyesi eklersen, girdiğin profil linkleri yalnızca cihazında saklanır ve oyun listelerini almak için aynı
şekilde sunucumuz üzerinden Steam'e iletilir; sunucumuz bunları saklamaz.

Windows'ta uygulama, bilgisayarındaki Steam ve Epic Games Launcher dosyalarından kurulu oyunları ve en son
giriş yapılan Steam hesabının kimliğini ve görünen adını okur. Bu bilgiler bilgisayarından çıkmaz; Steam kimliği
yalnızca sen "Evet, bu hesap" dersen yukarıdaki gibi listeyi almak için kullanılır. Epic hesabına giriş ya da
oturum bilgisi kullanılmaz.

Listemizde olmayan oyunları istediğinde, oyunun Steam numarası (ör. `steam:1091500`) ya da Epic'teki adı,
"Oyunu iste" özelliğindeki gibi cihazına özel rastgele kimlikle birlikte gönderilir.

### English

**Importing from Steam and Epic (optional)**

If you use "Import from Steam", the Steam profile link, SteamID or profile name you enter is passed through our
server (Supabase) to Valve's Steam Web API to get the games you own and your wishlist. Our server does not store,
log or use this ID or the returned list for any other purpose. To prevent abuse, a one-way hash of your IP
address is kept in memory for at most one minute. The returned list contains only game numbers and is stored only
on your device; you can delete it in Settings → "Delete imported list". Games from your Steam wishlist are added
to My wishlist in the app and are removed from it when you delete the imported list.
If you add family members, the profile links you enter are stored only on your device and are passed through
our server to Steam in the same way to get their game lists; our server does not store them.

On Windows, the app reads installed games and the ID and display name of the most recently signed-in Steam
account from Steam and Epic Games Launcher files on your computer. This information does not leave your computer;
the Steam ID is used to get your list as described above only if you choose "Yes, this account". No Epic account
sign-in or session information is used.

When you request games that are not in our list, the game's Steam number (e.g. `steam:1091500`) or its Epic name
is sent together with the random device ID, as with the "Request game" feature.

## Google Play "Data safety" formu için önerilen cevaplar

Sadece bu özelliğin eklediği satır; diğer satırlar (FPS ölçümleri, oyun isteği) olduğu gibi kalır.

- **Data types → Personal info → User IDs:** işaretle (Steam ID / profil linki).
  - **Is this data collected, shared, or both?** → **Collected** (Shared değil: Steam'e kullanıcının kendi
    isteğiyle, kendi listesini almak için gidiyor; Google'ın "user-initiated action" istisnası).
  - **Is this data processed ephemerally?** → **Yes** (saklanmıyor).
  - **Is this data required for your app, or can users choose whether it's collected?** →
    **Users can choose whether this data is collected** (isteğe bağlı özellik).
  - **Why is this user data collected?** → **App functionality**.
- **App activity → Installed apps:** işaretleme. Kurulu oyun okuma sadece Windows'ta ve bilgisayardan çıkmıyor;
  Android'de yok.
- İçe aktarılan oyun listesi cihazdan gönderilmediği için ayrı bir veri türü değildir.
- **Is all of the user data collected by your app encrypted in transit?** → **Yes** (HTTPS).
- **Do you provide a way for users to request that their data is deleted?** → mevcut cevap kalır
  (Steam kimliği zaten saklanmıyor; cihazdaki liste Ayarlar'dan silinir).

Microsoft Store'da ayrı bir veri formu yok; gizlilik politikası adresindeki metin güncellenmeli.
