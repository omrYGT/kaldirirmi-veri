"""
Kaldırır Mı? - YouTube benchmark videolarından FPS okuma
--------------------------------------------------------
1. YouTube Data API (resmi, YT_API_KEY): kanalın yüklemelerini yeniden eskiye 50'şer sayfa, arşivin
   sonuna kadar gezer (güvenlik sınırı 200 sayfa; günlük YouTube kotasının %60'ı aşılacaksa 40 sayfa). İşlenmiş
   ve kalıcı atlanan videoların ayrıntısı istenmez; yeterli video
   okununca gezme durur. Başlıktan oyun ve ekran kartı (bellek sürümü dahil, ör. "6GB"), açıklamadaki
   bölümlerden (chapter) çözünürlük ve ayar, açıklamadan işlemci ve RAM çıkarılır. Açıklamada hiç işlemci
   yazmıyorsa kanalın test işlemcisi yalnız o işlemci çıktıktan sonra yayımlanan videoda kullanılır; daha eski
   videoda ve yazıyor ama tanınmıyorsa işlemci boş kalır. RAM önce "RAM:" / "Memory:" satırından okunur; ekran kartı
   satırındaki GB ve GDDR sayılmaz, emin olunmazsa boş kalır.
2. Sadece kalibrasyona yarayan ve en az 30 sn süren bölümler okunur (1080p; ölçekleme, FG, RT ve DLSS 5
   kapalı; ön ayarı değiştirilmemiş: "Low Textures", "Custom", "Competitive", FPS kilidi vb. yok). Doğaldan düşük
   çözünürlük ölçeği ("75% RS", "(810p)") ve modlu/ölçekli TSR ölçekleme sayılır; yalın TSR, "TSR N/Native/100%",
   "FSR N", "XeSS N" doğal çözünürlükte AA'dır (DLAA sınıfı). Açıklamada bölüm listesi var ama hiçbiri uygun değilse
   istek harcanmaz. Gemini API (GEMINI_API_KEY) videonun YouTube linkini alır, video indirilmez. Bölümler 6'şarlı
   gruplar halinde gider: her grup TEK istektir, gruptaki her bölüm ayrı bir video kesitidir (ücretsiz
   katman: model başına günde 20 istek). Açıklamada bölüm listesi yoksa bölümleri Gemini kendisi bulur (yine
   tek istek); bulduğu bölümlerden de 30 sn'den kısa olanların ölçümü tutulmaz.
   "Performance Mode" (Fortnite) ayrı bir çizim yoludur: kayda "performans_modu" yazılır, k'ya, karma modele, kanıtlara
   ve geri teste girmez.
   Kart başlıktan okunur; başlıkta bellek yazmıyorsa sürüm açıklamadaki kart satırından ("GTX 780 3GB"), o da yoksa
   YAYGIN_BELLEK'ten alınır.
3. Kesit uzun bölümde menüden sonra (bölümün 55. saniyesi) başlar, kısa bölümde en az 60 sn kalacak kadar öne gelir.
   Her kesitte FPS sayacı (MSI Afterburner / RTSS) 5 (Lite: 7) farklı anda okunur; aynı istekte her anın oynanış mı menü
   mü olduğu ve ekrandaki AVG de istenir (2026-12-26, kayıtta "yontem": 2; 2026-12-27'den beri "Average", "Avg FPS",
   "Ortalama" gibi yazılışlar da AVG sayılır, OYNANIS_ISTEM). Menü anları atılır. Kesitin sonundaki AVG
   anlık okumaların ortancasıyla %15 içinde uyuşuyorsa FPS odur ("avg"; ortanca "anlik"te), uyuşmuyorsa ölçüm "kontrol"
   olur. AVG yoksa ortanca alınır, okumalar %15'ten çok yayılıyorsa "kontrol" olur. CPU videolarında ve kendi okuma kuralı
   olan kanalda (KANAL_ISTEM: Benchmark Blitzz) kesit, istem ve %25 yayılım sınırı eskisi gibidir.
   Ekranda varsa %1 low da okunur (0.1% low değil) ve isteğe bağlı "low1" alanına yazılır; FPS'ten büyük, FPS'in %20'sinden
   küçük ya da AVG'nin (yoksa FPS'in) %95'inden büyükse kaydedilmez, ölçüme not düşülür.
   Başlıkta oyun adından sonra ":" ve ek sözcük geliyorsa ("Hell Let Loose: Vietnam") ve o tam ad listede yoksa
   video listedeki oyuna eşleştirilmez (ayrı bir oyun olabilir); sürüm/güncelleme eki ise ("STALKER 2: Update 2.0",
   "The Witcher 3: Classic Edition") aynı oyundur. Noktalı kısaltmalar birleşir ("S.T.A.L.K.E.R." = "STALKER");
   tek oyuna ait ana ad ("The Witcher 3", listede "The Witcher 3: Wild Hunt — Remastered") da kabul edilir. Aynı ayar sadece kenar yumuşatması farklı birkaç kez ölçüldüyse önce TAA /
   varsayılan, yoksa DLAA / Native AA, en son FXAA / SMAA tutulur. Gemini'nin cevabındaki bölüm numaraları
   tam olarak 0..n-1 değilse okumalar yanlış bölüme yazılabilir: videonun o çalıştırmadaki bütün ölçümleri
   reddedilir.
4. Video, bütün uygun bölümleri okununca "işlendi" sayılır; yarım kalan video sonraki çalıştırmada ölçülmemiş
   bölümlerinden devam eder. Başarısız okumalar sayılır; 3. başarısızlıkta video kalıcı olarak atlanır.
   Gemini'nin sınırı dolması başarısızlık sayılmaz. Bir istek geçici hatada (503 vb.) sırayla ana, yedek ve hafif
   (Flash-Lite) modelle denenir. Hafif modelin okuması "kontrol" kalır (k'ya girmez, dogrulama="bekliyor"); ana
   model müsait olunca aynı kesit yeniden okunur: %10 içinde uyuşursa "otomatik", uyuşmazsa ana modelin okuması
   kalır. Üçü de olmazsa video "geçici" işaretlenir, çalıştırma (pencere) devre kesiciyle
   durur ve video sonraki pencerede önce denenir. Bir kota gününde bütün pencereler toplam en fazla 20 istek atar.
   Boş ya da beklenmedik cevap başarısızlık sayılır ve sonraki videoya geçilir. Raporun sonunda Gemini'ye giden
   istek sayısı (başarılılar ayrı) yazar.
5. Ekran kartı bulunan ama oyunu listede olmayan videonun oyun adı otomatik oyun isteği olur
   (data/youtube/oyun_istekleri.json -> arac/gunluk.py istenen_oyunlar; konsol videoları ve GTA 6 hariç). Oyun
   Steam'de bulunup eklenince video sonraki çalıştırmada okunur; bulunamazsa istek sessizce düşer.
6. Popüler oyun kotası: günlük isteğin en az 5, en fazla 10'u "sira"sı en iyi 100 oyuna (Steam dışı dahil).
   Her pencere önce bu kotayı (en az 5) doldurur: oyunlar ağırlıklı rastgele seçilir (kabul edilen videosu olmayan
   en önde, çok videolu en geride; 7 gün tekrar seçilmez). Yalnız kanalların son 50 videosuna bakılır (2 birim); arama
   hakkı 2026-12-29'dan beri geniş aramanındır (13). Sıra önce onaylı kanal (zWORMz), sonra "kontrol"
   kanalları (kanal doğrulanana kadar ölçümleri k'ya girmez, çakışmaları doğrulama sayacına yazılır). Seçilen oyunlar
   data/youtube/populer.json'dadır. Diğer kurallar (hafif
   model "kontrol", kanal doğrulaması, cpu_sinirli / kilit_sinirli) aynen geçerlidir.

7. Okuyucu model ve örneklem kontrolü (2026-12-15): okumaları OKUYUCU_MODEL (gemini-3.5-flash-lite, günde 500 istek)
   yapar; sınamada 3.8 Flash'ın okuduğu 29 bölümde medyan fark %4,2 çıktı. Videoların her ORNEK_ORANI'ndan biri
   (video kimliğinin özetiyle, kararlı) örneklem kontrolüne girer: aynı kesitler KONTROL_MODELLERI (3.8 Flash, sonra
   4 Hydrogen; her biri günde 20) ile yeniden okunur, fark %15'i aşarsa kayıt "kontrol" olur. Modellerin günlük
   sınırları MODEL_GUNLUK'te; istekler arası ISTEK_ARASI (15 sn) bütün modellerin dakikalık sınırının altında kalır.
   Her kayıtta "model" okuyan modeldir; örneklemde "ornek", "ornek_model", "ornek_fps", "ornek_avg", "ornek_fark", "ornek_tarih".
   Koruma: bir kanalda son LITE_KORUMA_GUN gündeki örneklem kontrollerinin (en az LITE_KORUMA_EN_AZ kontrol)
   %LITE_KORUMA_ORAN'ından fazlası %15'ten farklıysa o kanalda Lite ana okuyucu olmaz: kanalın videoları kontrol
   modelleriyle (3.8 Flash + Hydrogen bütçesi) okunur; Günlük raporda uyarı çıkar (lite_orneklem_ozeti).
8. Okuma sırası (kapsam): onaylı kanalların bütün bekleyen videoları tek listede, oyunun FARKLI VİDEO sayısına (v) göre
   sıralanır. v = kabul edilen otomatik ölçümler + kalibrasyona giren elle okumalar (elle_okumalar.json); aynı video bir
   kez sayılır, bütün öncelik kuralları ve Actions özeti bunu kullanır. Sıra: öncelikli listede "canli" olan (sürekli güncellenen) ve son 3 yıldan
   kabul edilen ölçümü CANLI_HEDEF'ten az oyunların yeni videoları; öncelikli listedeki v<2 oyunlar; v=0 (popülerlik sırasıyla); v=1
   (popülerlik sırasıyla, ilk videodakinden farklı kart önce); v 2-5 (kabul edilen ölçümü az olan kart, o karttan az
   videosu olan oyun, sonra popülerlik); v 6+ yalnız eksik kart grubu için. v >= DOYMUS_VIDEO (6) ve en az 3 farklı kart,
   biri zayıf (< 40 puan) biri güçlü (>= 60) ise oyun "doymuş"tur: yeni videosu okunmaz. Kart çeşidi eksikse yalnız eksik
   gruptan kart okunur. Ölçümü gereken kartın (öncelikli ya da az temsil edilen) başka videosu yoksa doymuş oyundan en
   fazla DOYMUS_KART_VIDEO video okunur. "canli" oyun bunlara takılmaz. Bir günde aynı oyundan en fazla OYUN_GUNLUK_VIDEO video.
   Doymuş oyunun videoları, v>=2 oyunun 3 yıldan eski videoları ve oyunun çıkışından önce yayımlanmış bu
   kadar eski videolar (serinin eski oyunu: "FIFA 17" -> FC 27) okunmaz, bekleyende kalır (işlendi sayılmaz; yayın tarihi hiçbir dosyaya yazılmaz). Sıra her okumadan sonra yeniden hesaplanır. Onaylı kanalda
   oyun + kart + ayarı daha önce ölçülmüş bölüm ikinci kez okunmaz.
9. Kanal doğrulaması: "kontrol"deki kanallara günde KANAL_DOGRULAMA_GUNLUK istek ayrılır. Laptop olmayan kanalda
   yalnız zWORMz'un kabul edilen ölçümleriyle çakışacak bölümler okunur (3 çakışma, %15 kuralı); laptop kanalında
   (zWORMz'la çakışamaz) popüler oyunlar okunur ve raporda elle kontrol listesi çıkar (data/youtube/ayar.json'da
   kanalın kaydına "elle": "dogrulandi" yazılınca kanalın ölçümleri kalibrasyona girer). "elle": "kontrol" yazılan
   kanala hiçbir yoldan istek harcanmaz (arşiv, popüler arama, çakışma, örneklem, yeniden okuma); ölçümleri durur.
10. Öncelikli kartlar: data/yeni_parcalar.json'a eklenen ekran kartı data/youtube/oncelikli_kartlar.json'a girer.
   Mevcut kanallarda okunabilir videosu varsa kapsam sırasında en önce o okunur; yoksa bütün YouTube'da aranır (günde
   en fazla KART_GUNLUK_ARAMA kart, kart başına 1 search.list; geniş aramanın hakkından harcanmaz). Listemizde
   olmayan kanalın ölçümü "onaysiz" işaretlenir ve hep "kontrol" kalır; tahmine girişi 13. maddede.
   Bulunamayan kart VIDEO_YOK_GUN gün aranmaz, KART_EN_FAZLA_DENEME denemede düşer; kabul edilen ölçümü
   KART_HEDEF_VIDEO farklı videodan gelince listeden çıkar.
11. Çok oyunlu videolar ("bir kart, 20 oyun"; bölüm = oyun adı): yalnız ayar.json'da "cok_oyunlu": true ise okunur. Oyun
   bölüm adından, kart başlıktan / özellik satırından, çözünürlük ve ayar ekrandaki etiketten alınır; etiket net değilse,
   oyun küçük pencerede gösteriliyorsa (kapanış konuşması), 1080p değilse ya da ölçekleme / FG / RT / karışık ayar yazıyorsa bölüm elenir (tahmin yok). Her oyun ayrı plan olarak
   8. maddedeki sıraya girer. Bütçe sınırları aynıdır.

12. Eski "kontrol" kayıtları: ayar.json'da "kontrol_yeniden": true ise zWORMz'un eski yöntemle okunmuş "kontrol" kayıtları
   popüler oyundan başlayarak yeni yöntemle yeniden okunur. Yeni videoların günlük payından (GUNLUK_VIDEO_SANIYE)
   harcamaz: onlar bitince ya da payları dolunca başlar, KONTROL_TAVAN'a kadar kalan süreyi (günde en fazla
   KONTROL_YENIDEN_SANIYE: 30 dk) kullanır. Doymuş oyunların kaydı okunmaz, tahminden 1,5 kattan uzak kayıtlar önce. Yalnız kabul edilen ("otomatik") yeni okuma eskisinin yerine geçer, eski değer
   "onceki_fps"te kalır; yeni okuma da "kontrol" çıkarsa eski kayıt korunur ve bir daha okunmaz.

13. Geniş arama (2026-12-29, ayar.json "genis_arama": {"acik": true}): v=0, sonra v=1 oyunlar popülerlik sırasıyla bütün
   YouTube'da aranır (günde en fazla GUNLUK_ARAMA oyun, oyun başına 1 search.list). FPS kilidi olan ve her kartta HAFIF_FPS
   üstü tahmin edilen oyunlar en sonda; aranan oyun VIDEO_YOK_GUN gün, onaylı kanalda bekleyen videosu olan ya da okumaları
   zaten yeterli / çelişen oyun hiç aranmaz. Bir aramadan en fazla GENIS_VIDEO video: hepsi farklı kanaldan, mümkünse biri
   zayıf biri güçlü kart. Video şartları genis_plani'nda; YASAK_KANALLAR ve elle okunan videolar okunmaz. Günlük 7 saatin
   GENIS_GUNLUK_SANIYE'si (3,5 saat) önce bu işindir, kullanmadığı süre 8. maddedeki sıraya kalır.
   Ölçümler "onaysiz" işaretli ve "kontrol" kalır. Okuma ekrandaki AVG ile doğrulanır ("okuma_onayi": "avg"); AVG yoksa kontrol
   modeli aynı kesiti okur, %15 içindeyse "model", değilse "tutmadi" (günde en fazla GENIS_KONTROL_GUNLUK istek). Doğrulanan
   ölçüm tahmine yalnız "tahmine_kat": true iken ve motor/topluluk_kalibrasyon.py'nin "Onaysız ölçümler" kuralıyla girer
   (2 kart, 2 kanal, kanallar arası en çok %25 fark); fk'ye, genel ayar çarpanlarına ve kanal onayına hiç girmez.

Kalıcı olarak sadece kendi çıkardığımız sayılar ve video kimliği saklanır (YouTube API kuralları:
başlık/açıklama gibi ham veri kalıcı saklanmaz). Başlıklar sadece çalıştırma raporunda görünür.

Çıktılar:
  data/youtube/olcumler.json   ölçümler (video + bölüm başına bir kayıt)
  data/youtube/islenen2.json   bitmiş video kimlikleri (tekrar işlenmesin)
  data/youtube/hatalar.json    başarısız okumalar: {video: {"sayi", "son", "neden", "gecici"}}; sayi 3 = kalıcı
                               atla; "gecici" (503 günü) = sonraki pencerede önce dene (başarısızlık sayılmaz)
  data/youtube/butce.json      Gemini'nin günlük sayaçları (video süresi, istek; "dolu" = bugün bitti)
  data/youtube/oyun_istekleri.json  listede olmayan oyunlar için otomatik istekler {ad: son görülme günü}
  data/youtube/oncelikli_kartlar.json  yeni eklenen kartların arama durumu (yalnız bu betik yazar)
  data/youtube/cok_oyunlu.json  çok oyunlu videoların bakılmış bölümleri: {video: {bölüm saniyesi: "okundu" | elenme nedeni}}
  data/youtube/genis_arama.json  geniş aramanın durumu: aranan oyunlar, okunmayı bekleyen videolar, çelişen oyunlar, günlük
                               ölçümsüz oyun sayıları (yalnız bu betik yazar)
Kullanım: python arac/youtube_fps.py [video_sayisi]      (varsayılan 3)
"""
import datetime
import hashlib
import json
import os
import random
import re
import statistics
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KOK, "motor"))
import topluluk_kalibrasyon as TK  # noqa: E402  (kanal doğrulaması)
from arama_takma import ARAMA_TAKMA  # noqa: E402

KLASOR = os.path.join(KOK, "data", "youtube")
AYAR_DOSYA = os.path.join(KLASOR, "ayar.json")
OLCUMLER = os.path.join(KLASOR, "olcumler.json")
ISLENEN = os.path.join(KLASOR, "islenen2.json")
BUTCE = os.path.join(KLASOR, "butce.json")
OLCEKLEME = os.path.join(KLASOR, "olcekleme.json")
HATALAR = os.path.join(KLASOR, "hatalar.json")
COK_OYUNLU = os.path.join(KLASOR, "cok_oyunlu.json")
GENIS = os.path.join(KLASOR, "genis_arama.json")

# Kanal kimlikleri (isimle değil kimlikle eşleşir; kopya kanallar karışmasın)
KANALLAR = {
    "UCYcVUqtQ0Bjl_h9qyWu969Q": "zWORMz Gaming",
    "UCTRVJFBQxb-aCNzBQ--g4pg": "Tech Imperium",
    "UCueyCLPsCxjk1ZwtAmu6Gvw": "Testing Games",
    "UCAB89lnjc4d84tWcJ3T01gw": "Benchmark Blitzz",
    "UClxgKTFDjv90AQ_MYWiB1PA": "Ancient Gameplays",
}
# Donanım inceleme kanalları: başlıktaki bölüm oyun adı değildir ("RX 9060 XT | ADRENALIN 2025 Easy Tutorial"), oyun
# isteği açılmaz
ISTEK_ACMAYAN = {"UClxgKTFDjv90AQ_MYWiB1PA"}
# Laptop kanalları: test bilgisayarlarının kartları (açıklama / başlıkta geçen numara -> parcalar.json Laptop adı,
# TGP watt). Kart açıklamadaki başlık satırından ("Rtx 3050 4GB Laptop") sonraki bölümlere yazılır; bir videoda iki
# kart olabilir. Doğrulama yolu (topluluk) data/youtube/ayar.json'daki "laptop": true ile seçilir.
KANAL_LAPTOP = {
    "UCAB89lnjc4d84tWcJ3T01gw": {"3050": ("RTX 3050 Laptop 4GB", 75), "5050": ("RTX 5050 Laptop", 85)},
}
# Kanala özel okuma talimatı (ekran düzeni). Benchmark Blitzz (2026-12-15 elle kontrol): sol üstte kart adı, sonra
# FPS (anlık), AVG, 1% LOW, 0.1% LOW satırları (bazı videolarda ters sırada); Lite 1% LOW'u okuyordu (~%35 düşük).
KANAL_ISTEM = {
    "UCAB89lnjc4d84tWcJ3T01gw": (
        "This channel's overlay (top-left corner) shows the GPU name, then separate lines labelled 'FPS' (current "
        "frame rate), 'AVG' (average), '1% LOW' and '0.1% LOW'; in some videos the order is reversed. Read ONLY the "
        "value labelled 'FPS' (if it is not legible, the value labelled 'AVG'). NEVER report the '1% LOW' or "
        "'0.1% LOW' line as fps; those go to \"low1\" (1% LOW) or are ignored (0.1% LOW). "),
}
# Okuması durdurulan kanallar: hiçbir okuma yolunda (popüler kota, kanal doğrulaması, kapsam sırası) Gemini'ye
# gönderilmez ({kanal: neden}). Benchmark Blitzz 2026-12-15'te durduruldu, aynı gün Hydrogen'e geçince açıldı.
# ayar.json'da "elle": "kontrol" yazılan kanal da durdurulmuş sayılır (durdurulan_kanallar).
OKUMASI_DURDURULAN = {}
# Yalnız belirli modellerle okunan kanallar (sırayla; ilki ana, sonraki yedek) ve günlük istek payları. Bu kanallarda
# okuyucu model (Lite) hiç okumaz; onayları da yalnız bu modellerin okumaları için geçerli (topluluk_kalibrasyon).
# Benchmark Blitzz: Hydrogen'in günlük 20 isteğinin en fazla 10'u bu kanala, kalanı örneklem kontrolüne.
KANAL_MODELLER = TK.KANAL_IZINLI_MODELLER
KANAL_GUNLUK_ISTEK = {"UCAB89lnjc4d84tWcJ3T01gw": 10}
FHD_NOTU = re.compile(r"\b1920\s*[x×]\s*1080\b", re.I)   # "benchmarked at 1920×1080": etiketsiz bölümler 1080p
# Kanal türü: listede yoksa "gpu"; CPU karşılaştırma kanalları için "cpu"
KANAL_TUR = {
    "UCueyCLPsCxjk1ZwtAmu6Gvw": "cpu",
}
# Açıklamada işlemci yazmıyorsa kanalın test bilgisayarındaki işlemci (zWORMz'un yeni videolarında hep bu); yalnız
# işlemcinin çıktığı günden (KANAL_ISLEMCI_BASLANGIC) sonra yayımlanan videoda
KANAL_ISLEMCI = {"UCYcVUqtQ0Bjl_h9qyWu969Q": "AMD Ryzen 7 9800X3D"}
KANAL_ISLEMCI_BASLANGIC = "2024-11-07"
GUNLUK_VIDEO_SANIYE = 7 * 3600     # ücretsiz katman 8 saat; 1 saat pay
CPU_GUNLUK_SANIYE = 2 * 3600       # CPU videoları için günlük en fazla 2 saat video (toplam 7 saati aşmaz)
CPU_GUNLUK_ISTEK = 6               # CPU videoları için günlük en fazla 6 Gemini isteği
CPU_HEDEF_OLCUM = 30               # Bu hedefe (30+ ölçüm, 10+ oyun) ulaşınca CPU payı durur
CPU_HEDEF_OYUN = 10
KARE_HIZI = 0.2                    # Gemini'ye saniyede 0.2 kare (5 sn'de bir): FPS sayacı için yeterli, 5 kat az veri
BOLUM_EN_FAZLA = 120               # bir bölümün en fazla 2 dakikası gönderilir
# Bölüm başındaki menü (2026-12-26, ekrandan bakılan 12 bölüm: oyun 9-55 sn sonra başlıyor): kesit MENU_SONU sn sonra
# başlar; kısa bölümde en az EN_AZ_KESIT sn kalacak kadar öne gelir, 65 sn ve altında eskisi gibi 5 sn sonra başlar.
MENU_SONU = 55
EN_AZ_KESIT = 60
EN_KISA_BOLUM = 30                 # bundan kısa bölümler Gemini'ye hiç gönderilmez
ISTEK_ARASI = 15                   # istekler arası bekleme (dakikalık sınır)
ISTEK_BASI_BOLUM = 6               # bir Gemini isteğinde en fazla bu kadar bölüm (kesit); fazlası sonraki istekte
EN_FAZLA_SAYFA = 200               # güvenlik sınırı: kanal arşivinde en fazla 200 x 50 video (liste bitince durur)
KISA_SAYFA = 40                    # günlük YouTube kotası payı tam gezmeye yetmezse kanal başına bu kadar sayfa
# YouTube Data API günlük kotası 10.000 birim; en fazla %60'ı kullanılır. Bir tam gezme (2026-12-26): 112 sayfa
# (zWORMz 82, Ancient Gameplays 24, Benchmark Blitzz 6; elle "kontrol" olan Tech Imperium ve Testing Games gezilmez)
# + sayfa başına en çok 1 ayrıntı isteği + küçük işler = en çok ~240 birim; günde 9 çalıştırma + 20 oyun araması +
# 5 kart araması (arama ve ayrıntıları 101'er birim) = en çok ~4700 birim.
YT_GUNLUK_BIRIM = 6000
TAM_GEZME_BIRIM = 400              # bir tam gezme için ayrılan pay (~320 + büyüme payı)
EN_FAZLA_HATA = 3                  # bu kadar başarısız okumadan sonra video kalıcı olarak atlanır
EN_FAZLA_DENEME = 3                # bir istek geçici hatada (503 vb.) en fazla bu kadar denenir (ana, yedek, hafif model)
ARA_KAYIT = 10                     # uzun çalıştırmada her bu kadar videodan sonra dosyalar ara kaydedilir
ARDISIK_503_SINIR = 8              # arka arkaya bu kadar geçici hata (503 / 5xx / zaman aşımı) olursa çalıştırma durur
BEKLE_503 = (60, 120)              # geçici hatalı video atlanınca beklenen süre (sn, rastgele)
EN_FAZLA_GECICI = 1                # devre kesici: bir video bütün modellerde geçici hata alırsa pencere durur; kalan
                                   # günlük hak sonraki pencerelere kalır, video "geçici" işaretlenip önce denenir
# Popüler oyun kotası: günlük istek bütçesinin en az POPULER_EN_AZ, en fazla POPULER_EN_FAZLA'sı "sira"sı en iyi
# POPULER_HAVUZ oyuna. Her pencere önce bu kotayı (en az) doldurmaya çalışır; en fazlaya ulaşınca o gün havuzdaki
# oyunların videoları okunmaz. Oyunlar ağırlıklı rastgele seçilir (YouTube ölçümü az olan önce), 7 gün tekrar
# seçilmez; yalnız kanalların son 50 videosuna bakılır (arama yok).
POPULER = os.path.join(KLASOR, "populer.json")
ONCELIKLI = os.path.join(KLASOR, "oncelikli_oyunlar.json")   # ölçümü az popüler oyunlar: hepsinden önce okunur
ONCELIKLI_KARTLAR = os.path.join(KLASOR, "oncelikli_kartlar.json")   # yeni eklenen kartlar: videosu aranır
YENI_PARCALAR = os.path.join(KOK, "data", "yeni_parcalar.json")
KART_GUNLUK_ARAMA = 5              # günde en fazla bu kadar kart için search.list (GUNLUK_ARAMA'dan ayrı, kart başına 1)
KART_GUNLUK_ISTEK = 10             # onaysız kanallardaki kart videolarına günde en fazla bu kadar Gemini isteği
KART_HEDEF_VIDEO = 3               # kabul edilen ölçümü bu kadar farklı videodan gelen kart listeden çıkar
KART_EN_FAZLA_DENEME = 3           # video bu kadar aramada bulunamazsa kart listeden düşer
KART_VIDEO_SANIYE = 20 * 60        # onaysız kanalda bundan uzun video okunmaz (günlük video süresi korunur)
KART_ONERI_OLCUM = 8               # puan önerisi için en az bu kadar kabul edilen ölçüm
KART_ONERI_FARK = 0.20             # ve tahminden ortanca sapma bundan büyük olmalı
POPULER_HAVUZ = 100
POPULER_EN_AZ = 5
POPULER_EN_FAZLA = 10
POPULER_TEKRAR_GUN = 7
VIDEO_YOK_GUN = 14
ARAMA_BIRIM = 100                  # YouTube Data API search.list maliyeti
GUNLUK_ARAMA = 20                  # geniş aramada günde en fazla bu kadar oyun, oyun başına 1 search.list (2000 birim)
# Geniş arama (13. madde): v < AZ_VIDEO olan oyunlar bütün YouTube'da
GENIS_GUNLUK_SANIYE = GUNLUK_VIDEO_SANIYE // 2     # günlük video süresinin önce bu işe ayrılan payı (3,5 saat)
GENIS_SONUC = 50                   # bir aramadan bakılan sonuç (search.list'in en çoğu; birimi değiştirmez)
GENIS_VIDEO = 3                    # bir aramadan en fazla bu kadar video, hepsi farklı kanaldan
OLCUMSUZ_ILK = (100, 200, 500)     # Actions özeti: en popüler kaç oyunda ölçümü olmayanlar sayılır
OLCUMSUZ_GUN = 30                  # günlük sayılar bu kadar gün tutulur (genis_arama.json "olcumsuz")
GENIS_VIDEO_SANIYE = 40 * 60       # bundan uzun video okunmaz
SHORTS_SANIYE = 180                # YouTube Shorts'un en uzunu; bu ve altındaki videolara bakılmaz
GENIS_KONTROL_GUNLUK = 10          # onaysız okumaların doğrulanmasına günde en fazla bu kadar 3.8 Flash / Hydrogen isteği
HAFIF_FPS, HAFIF_KART = 200, 20    # her kartta (HAFIF_KART puanın altı hariç) bunun üstünde tahmin edilen oyun en son aranır
# Hiçbir aramada okunmayan kanallar (adıyla; kopya kanallar da): kapalı olanlar ve elle listede yasak olanlar
YASAK_KANALLAR = ("Tech Imperium", "Testing Games", "Hardware Tested", "QualityTechSG", "Jansn Benchmarks")
# Ekran kartı önceliği: eski/orta nesil kartların ölçümleri çoğalsın, en yeni nesil azalsın (tamamen kesilmeden).
# CPU karşılaştırma videoları (KANAL_TUR "cpu") bu ağırlığa ve üst sınıra takılmaz; CPU payı kurallarıyla okunur.
GPU_AGIRLIK = {"yuksek": 3.0, "normal": 1.5, "dusuk": 0.5, None: 1.0}
YENI_NESIL_GUNLUK = 3              # günlük Gemini isteklerinin en fazla bu kadarı RTX 50 / RX 9000 videolarına
HAFIF_FARK = 0.10                  # hafif model okuması ana modelinkinden en fazla bu kadar farklıysa doğrulanır
EN_FAZLA_DOGRULAMA = 2             # ana model bölümü bu kadar denemede okuyamazsa doğrulama bırakılır ("kontrol" kalır)
HAFIF_NOT = "hafif model okuması, ana modelle doğrulanacak"
# Lite gürültüsü (2026-12-17: Lite okumalarının %43'ü 5 örnekteki yayılım yüzünden "kontrol"dü): Lite bölüm başına
# LITE_AN_SAYISI anda okur; en büyük ve en küçük değer atılır, ortanca ve yayılım kalanlardan hesaplanır (aynı istek).
LITE_AN_SAYISI = 7
KIRPMA = 1                         # her uçtan atılan değer sayısı (en az 2 * KIRPMA + 3 okuma varsa)
# Modeller ve sınırları (AI Studio, 2026-12-15): günlük istek ve dakikalık istek. Okuyucu model bütün okumaları yapar;
# kontrol modelleri yalnız örneklem kontrolü ve eski hafif model okumalarının doğrulaması için.
OKUYUCU_MODEL = "gemini-3.5-flash-lite"
KONTROL_MODELLERI = ("gemini-3.8-flash", "gemini-4-hydrogen")
MODEL_GUNLUK = {"gemini-3.5-flash-lite": 500, "gemini-3.8-flash": 20, "gemini-4-hydrogen": 20}
MODEL_DAKIKA = {"gemini-3.5-flash-lite": 15, "gemini-3.8-flash": 5, "gemini-4-hydrogen": 5}
GUNLUK_ISTEK = MODEL_GUNLUK[OKUYUCU_MODEL]   # bütün pencereler toplamı: okuyucu modelin günlük isteği
ORNEK_ORANI = 4                    # her 4 videodan biri örneklem kontrolüne (video kimliğinin özetiyle, kararlı)
ORNEK_FARK = 0.15                  # örneklem kontrolünde fark bundan büyükse kayıt "kontrol"
ORNEK_PENCERE_ISTEK = 20           # bir çalıştırmada en fazla bu kadar örneklem kontrol isteği
ORNEK_GUNLUK = 20                  # örneklem kontrolüne günde en fazla bu kadar istek (3.8 Flash + Hydrogen'den)
YENIDEN_EN_FAZLA_DENEME = 2        # Lite'ın "kontrol" okuması kontrol modelleriyle en fazla bu kadar yeniden okunur
LITE_KORUMA_GUN = 7                # Lite koruması: son bu kadar gündeki örneklem kontrolleri
LITE_KORUMA_ORAN = 0.20            # kanalda kontrollerin bundan fazlası >%15 farklıysa Lite o kanalı okumaz
LITE_KORUMA_EN_AZ = 5              # karar için kanalda en az bu kadar kontrol (tek kötü kontrol kanalı kapatmasın)
# Öncelik, kabul edilen ölçümü olan FARKLI VİDEO sayısına (v) göre (geri test: 1 başka videoyla hata ~%24, 2 ve
# üstünde ~%15, 11 ve üstünde yine ~%15; aynı videonun öteki ölçümleri tahmini iyileştirmiyor)
AZ_VIDEO = 2                       # v bundan azsa oyunun videosu yetersiz: öncelikli oyun listeden bunda düşer
DOYMUS_VIDEO = 6                   # v bu kadar olunca oyunun yalnız eksik kart grubundan videosu okunur; eksik yoksa "doymuş"
DOYMUS_KART = 3                    # doymuş oyunda en az bu kadar farklı kart: biri zayıf, biri güçlü
ZAYIF_KART, GUCLU_KART = 40, 60    # puanı bunun altındaki kart zayıf; bu ve üstündeki güçlü
OYUN_GUNLUK_VIDEO = 2              # bir günde aynı oyundan en fazla bu kadar video (geniş aramanın üçüncüsü ertesi gün)
DOYMUS_KART_VIDEO = 3              # ölçümü gereken kartın doymuş oyunlardan en fazla bu kadar videosu okunur
ESKI_VIDEO_YIL = 3                 # bundan eski video yalnız v < AZ_VIDEO olan oyun için okunur
CANLI_HEDEF = 5                    # "canli" öncelikli oyun: son ESKI_VIDEO_YIL yıldan kabul edilen ölçümü bundan azsa öncelikli
VIDEOSUZ_LISTE = 30                # özette onaylı kanallarda uygun videosu bulunamayan en popüler bu kadar oyun
AZ_TEMSIL = ("RX 6600", "GTX 1660 Super", "RTX 2060 6GB", "RTX 2060 12GB", "RTX 2060 Super", "RTX 3070")
KANAL_DOGRULAMA_GUNLUK = 4         # "kontrol"deki kanalların okunmasına günde en fazla bu kadar istek
CAKISMA_HEDEF = 8                  # onaylı kanalın (Tech Imperium) zWORMz çakışması buna ulaşana kadar aynı paydan artırılır
LAPTOP_GUNLUK_SANIYE = GUNLUK_VIDEO_SANIYE // 5   # günlük sürenin %20'si önce laptop kartlarına (videosu yoksa masaüstüne)
ELLE_KONTROL_SAYISI = 5            # laptop kanalı için rapordaki elle kontrol listesinin uzunluğu
ISTEK_SAYFA = 2                    # listede olmayan oyun isteği yalnız kanalın son bu kadar sayfasındaki videolardan
KONTROL_YENIDEN_SANIYE = 30 * 60   # referans kanalın eski "kontrol" kayıtlarının yeni yöntemle okunmasına günde en fazla
KONTROL_TAVAN = 8 * 3600 - 600     # yeni videolar + yeniden okuma: ücretsiz katmanın 8 saatlik sınırı, 10 dk pay
OKUMA_YONTEMI = 2                  # kayıttaki "yontem": menü anları atılmış, ekrandaki AVG'ye bakılmış okuma
AVG_FARK = 0.15                    # AVG ile anlık ortanca bundan fazla farklıysa "kontrol" (doğrulanan bölümlerde en çok %14)
AVGSIZ_YAYILIM = 0.15              # AVG yazmayan bölümde okumalar en fazla bu kadar yayılabilir (örneklem kontrolü: bunun
                                   # altında 62 okumanın 2'si, üstünde 53'ün 10'u yanlış)
LOW1_ALT_ORAN = 0.20              # low1 < fps x bu oran ya da low1 > fps ise okuma hatası sayılır, kaydedilmez
LOW1_UST_ORAN = 0.95               # AVG'ye bundan yakın %1 low da (doğrulanan bölümlerde en yükseği 0.87)
OYNANIS_ISTEM = ("For EVERY reading also give \"oynanis\": true if actual gameplay is on screen at that moment, false if it "
                 "is a menu, a graphics settings screen, a lobby, an inventory or a loading screen (the FPS shown there is "
                 "not the game's). Also give \"avg\": the average FPS the overlay shows at that same moment, on the line "
                 "labelled as the average. Accept any of these labels, in any letter case, with or without dots: 'AVG', "
                 "'Avg FPS', 'FPS Avg', 'Average', 'Average FPS', 'Mean', 'Ort.', 'Ortalama', 'Média', 'Media', 'Promedio', "
                 "'Moyenne', 'Durchschnitt', 'Средний'. NEVER put any of these in \"avg\": the '1% LOW' line, the '0.1% LOW' "
                 "line, 'Avg 1% Low' or any other label with a percentage low, 'Min', 'Max', a frame time in ms, an average "
                 "of GPU or CPU usage, temperature, power in watts or clock speed in MHz, or any other number. If no value "
                 "on screen has one of these average labels, \"avg\" is null: values marked with ↓ or ↑ are the lowest and "
                 "highest FPS, not the average, and you must never calculate an average yourself. List the "
                 "readings in time order and take the last one within the final 5 seconds of the clip. ")
LOW1_ISTEM = ("At the same moments also read the '1% low' value if the overlay shows it and put it in \"low1\". "
              "Use the 1% low, NOT the 0.1% low (if only 0.1% low is shown, use null). ")
# Minecraft: modsuz sayfaya modlu test yazılmasın (minecraft_modlari açıklamada yazanı bulur, bu ekranda görüneni)
MOD_ISTEM = ("This is Minecraft: for each clip also give \"mod\": the name if 'Sodium', 'Iris' or 'OptiFine' is written anywhere "
             "on screen during that clip (F3 debug screen, video settings menu, title screen or a text label), otherwise null. ")
MOD_ORNEK = '"mod": null, '
# Çok oyunlu videolar: etiketin biçimi anlatılır, kullanılabilir bir örnek verilmez (model örneği kopyalamasın)
ETIKET_ISTEM = ("In this video every clip is a different game, and a text label on screen (usually in a corner, near the "
                "game's logo) states the resolution and graphics settings of that test. For EVERY reading also copy that "
                "label into \"etiket\", character by character as it appears at that moment, including every extra word, "
                "number or percentage on it (upscaler, render scale, textures, frame generation, ray tracing). Leave out "
                "the game's name and logo. If there is no such label at that moment, or any part of it is not clearly "
                "legible, use null. Never infer it from image quality, from a settings menu or from another clip. "
                "Also give \"genislik\" for every reading: how wide the gameplay picture is at that moment, as a percentage "
                "of the width of the whole video frame. If gameplay reaches both the left and the right edge of the frame it "
                "is 100, even when a webcam picture of the presenter covers one corner of it. If the presenter's room is the "
                "background and the gameplay is an inset picture, it is less than 100 (for example 60). ")
TAM_GENISLIK = 95       # etiketli okumada oyun görüntüsü karenin en az bu yüzdesi kadar geniş olmalı
# Gemini'ye giden videonun çözünürlüğü (generationConfig.mediaResolution; bütün çok kipli modellerde geçerli). None: alan
# gönderilmez (bugünkü davranış). Gemini 3 ve 4'te kare başına varsayılan 70, MEDYA_YUKSEK 280 token. Kaynak:
# https://ai.google.dev/gemini-api/docs/generate-content/media-resolution — açılmadan önce arac/okuma_denemesi.py ölçer.
MEDYA_YUKSEK = "MEDIA_RESOLUTION_HIGH"
MEDYA_COZUNURLUK = None
YT = "https://www.googleapis.com/youtube/v3/"
GEM = "https://generativelanguage.googleapis.com/v1beta/"


# ------------------------------------------------------------------ yardımcılar
def bekle_503():
    """Geçici hatalı video atlandıktan sonra bekleme (model yoğunluğu geçsin)."""
    time.sleep(random.uniform(*BEKLE_503))


def _istek(url, veri=None, baslik=None, zaman=600):
    req = urllib.request.Request(url, data=json.dumps(veri).encode() if veri is not None else None,
                                 headers={"Content-Type": "application/json", **(baslik or {})})
    with urllib.request.urlopen(req, timeout=zaman) as r:
        return json.loads(r.read().decode("utf-8"))


def _oku(yol, bos):
    try:
        return json.load(open(yol, encoding="utf-8"))
    except (OSError, ValueError):
        return bos


def _yaz(yol, veri):
    os.makedirs(os.path.dirname(yol), exist_ok=True)
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=1)


def _kucuk(s):
    """Küçük harf, ™/® yok; noktalı kısaltmalar birleşir: "S.T.A.L.K.E.R. 2" -> "stalker 2" (başlıklarda çoğunlukla
    noktasız yazılır), "F.E.A.R." -> "fear"."""
    s = (s or "").lower().replace("™", "").replace("®", "").replace("’", "'")
    return re.sub(r"(?<![a-z0-9])(?:[a-z]\.){2,}[a-z]?(?![a-z0-9])", lambda m: m.group(0).replace(".", ""), s)


def normal(s):
    return re.sub(r"[^a-z0-9]+", " ", _kucuk(s)).strip()


ROMA = {"ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6", "vii": "7", "viii": "8", "ix": "9", "x": "10"}
RAKAM_ROMA = {v: k for k, v in ROMA.items()}
# Oyun adından hemen sonra gelince başka (devam / yeniden yapım) oyunu gösteren sözcük: "Kingdom Come Deliverance 2",
# "Rayman Legends Retold", "Watch Dogs Legion", "Quake Champions". O tam ad listede yoksa video listedeki oyuna eşleştirilmez.
DEVAM = re.compile(r"[2-9]|ii|iii|iv|vi|vii|viii|ix|remake|retold|reforged|reborn|rebirth|legion|champions")
# Yenilemesi (Remastered) Steam'de ayrı sayfa olan oyunlar: Crysis, Crysis 2. Genel kural değildir; Days Gone ve The
# Witcher 3'ün yenilemesi aynı sayfadadır.
YENILEMESI_AYRI = {17300, 108800}
# Oyun adından sonra gelince AYNI oyunu gösteren ekler (sürüm, güncelleme, test sözcükleri): "The Witcher 3:
# Classic Edition", "STALKER 2: Update 2.0", "The Witcher 3 Remastered & Next Gen". ":" kuralı bunlarda işlemez.
# normal() metnin başına uygulanır. "Hell Let Loose: Vietnam" gibi gerçek alt başlıklar bu listede yoktur.
EK = re.compile(
    r"(?:remaster(?:ed)?|next ?gen(?:eration)?|classic|enhanced|definitive|complete|ultimate|deluxe|goty"
    r"|game of the year|director s cut|directors cut|anniversary|edition|update|patch|version|v ?\d+|\d+ \d+"
    r"|ray ?tracing|rt|path ?tracing|dlss|fsr|xess|benchmark|tested|test|gameplay|performance|fps|pc|beta|demo"
    r"|(?:on|at|in|with) (?:the |a |an )?(?:rtx|gtx|gt|rx|arc|radeon|geforce|intel|amd|nvidia|pc|\d)"
    r"|max(?:ed)?|ultra|low|medium|high|epic|settings|vs|\d{3,4}p|4k|rtx|gtx|rx|arc|is it|can"
    # test sistemi: "Battlefield V : i7 10700K + RX VEGA 64" (alt başlık sanılırsa tam ad reddedilir, kısa ad seçilir)
    r"|i[3579]|r[3579]|ryzen|core i[3579]|core ultra|xeon|threadripper|pentium|celeron|athlon|fx \d+|apu|uhd|iris"
    r"|vega \d+|nvidia|geforce|amd|radeon|intel)"
    r"(?: |$)")
# Oyun adından hemen sonraki devam numarası ("Battlefield 5", "FIFA 17", "Halo VI"); ondalık sürüm ("Minecraft 1.21"),
# "4K", "1080p" ve sayılan şeyler ("60 FPS", "5 GPUs") değildir.
NUMARA = re.compile(r"(?:\s+|-)(\d{1,4}|ii|iii|iv|v|vi|vii|viii|ix)(?![\w%]|[.,]\d)"
                    r"(?!\s*(?:fps|hz|gb|gpus?|cpus?|cards?|games?|settings|presets?|years?|players?|maps?|tests?)\b)")
# Bir serinin genel adı olan takma adlar: uygulamadaki aramada en yeni oyunu bulur ("battlefield" -> Battlefield 6),
# video başlığında ise arkasından serinin başka oyununun adı gelebilir ("Call of Duty Black Ops 4").
# 4 harften kısa adlar ("gta", "cod", "f1") başlıkta zaten aranmaz.
SERI_ADLARI = {"battlefield", "fifa", "ea fc", "eafc", "call of duty", "red dead", "borderlands",
               "assassins creed", "formula 1", "kingdom come", "outer worlds", "euro truck"}
REMAKE = {883710, 952060, 2050650}      # sayfanın kendisi remake (Resident Evil 2, 3, 4): "... Remake" aynı oyundur
# Adında numara olmayan ama numarayla da anılan oyunlar ("Warzone 2.0", "Warzone 3": aynı oyunun yeni sezonları)
EK_NUMARA = {1938090: {2, 3}}
# Listede iki GTA V var ve takma adları ortak: "GTA 5" Enhanced'dır, ancak adın ardından "Legacy" gelirse ya da video
# Enhanced çıkmadan yayımlandıysa (ESKI_SURUM; başlıkta "Enhanced" yazmıyorsa) Legacy'dir
GTA5_ENHANCED, GTA5_LEGACY = 3240220, 271590
GTA5_ADLARI = ("gta 5", "gta v", "grand theft auto 5", "grand theft auto v")
# {oyun: (çıkış günü, önceki oyunun kimliği ya da None, iki oyunun ortak adları)}: çıkıştan önce yayımlanan videoda
# ortak ad önceki oyundur. Ortak adlar None: yenileme eski oyunun sayfasında çıktı, bütün adlar ortaktır. Yeni eklenen
# oyunun kayıtlı ölçümlerine YouTube işi bir kez bakar (eski_surum_isaretle).
WITCHER3 = 292030
ESKI_SURUM = {2357570: ("2022-10-04", None, {"overwatch"}),          # Overwatch (listede yok)
              730: ("2023-09-27", 4465480, {"csgo", "cs go"}),   # Counter-Strike: Global Offensive
              GTA5_ENHANCED: ("2025-03-04", GTA5_LEGACY, set(GTA5_ADLARI)),
              # The Witcher 3 Remastered. Elle katsayısı da yok (oyun_katsayilari.json): 2,031 eski oyunda ölçülmüştü
              WITCHER3: ("2026-09-29", None, None)}


def roma_rakam(n):
    """normal() adındaki Roma rakamlarını (ilk sözcük hariç) rakama çevirir: "kingdom come deliverance ii" ->
    "kingdom come deliverance 2" (başlıklarda çoğunlukla rakamla yazılır)."""
    t = n.split()
    return " ".join(t[:1] + [ROMA.get(x, x) for x in t[1:]])


def sure_saniye(iso):
    """PT1H2M3S -> 3723"""
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m:
        return 0
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + s


def zaman_saniye(t):
    p = [int(x) for x in t.split(":")]
    return p[0] * 3600 + p[1] * 60 + p[2] if len(p) == 3 else p[0] * 60 + p[1]


# ------------------------------------------------------------------ etiketleme (başlık + açıklama)
COZ = [(r"\b(2160p|4k)\b", 2160), (r"\b1440p\b", 1440), (r"\b1080p\b", 1080), (r"\b(900p|720p)\b", None)]
AYAR = [  # sıra önemli: önce uzun ifadeler
    (r"\b(very high|v\.? ?high|vhigh)\b", "cok_yuksek"),
    (r"\b(ultra|epic|max(imum)?|extreme|insane|cinematic)\b", "ultra"),
    (r"\bhigh\b", "yuksek"),
    (r"\b(medium|med|original|normal)\b", "orta"),
    (r"\b(low|lowest|very low)\b", "dusuk"),
]
OLCEK = [(r"\bdlss ?\d?(\.\d)?\b", "dlss"), (r"\bfsr ?\d?(\.\d)?\b", "fsr"), (r"\bxess ?\d?\b", "xess"),
         (r"\btsr\b", "tsr")]
OLCEK_MOD = [(r"ultra ?performance|\bup\b", "ultraPerformans"), (r"performance|\bp\b", "performans"),
             (r"balanced|\bb\b", "dengeli"), (r"quality|\bq\b", "kalite")]
BOLUM_RE = [re.compile(r"^\s*(\d{1,2}:\d{2}(?::\d{2})?)\s*[-–—:|]?\s*(.+?)\s*$"),     # 0:28 1080p Low
            re.compile(r"^\s*(.+?)\s*[-–—|]\s*(\d{1,2}:\d{2}(?::\d{2})?)\s*$")]    # 1080p Low - 0:28


# Doğal çözünürlükte çalışan yapay zekâ / üretici AA'sı: ölçekleme DEĞİLDİR ("FSR 3.1 Native AA", "DLSS Native AA",
# kısaltmalarıyla "FSR N", "XeSS N", "TSR N", "TSR 100%")
NATIVE_AA = r"\b(?:fsr|xess|dlss|tsr) ?\d?(?:\.\d)? ?(?:native(?: ?aa)?|n(?![\w%])|100 ?%)"
# Ön ayar değiştirilmiş (dokular, özel / rekabetçi ayarlar) ya da FPS sınırlanmış bölümler: ölçüm ön ayarı temsil etmez
DEGISIK = (r"\b(textures?|custom|optimi[sz]ed|competitive|tweaked|modified|mixed|locked|capped)\b"
           r"|fps ?(lock|cap|limit)")
# Aynı videoda aynı ayar birden fazla kenar yumuşatmayla ölçüldüyse hangisinin kalacağı (küçük olan önce)
KENAR_SIRA = {"varsayilan": 0, "dlaa": 1, "fxaa": 2}
# Bölüm adında geçen ve oyunun desteklediğini gösteren ölçekleme teknolojileri (uygulamadaki "olc" değerleri).
# DLAA ve DLSS 5 de DLSS desteğidir; "FSR Native AA" FSR desteğidir. TSR / RSR / çözünürlük ölçeği uygulamada yok.
TEKNIK = (("dlss", r"\bdlss ?\d?(?:\.\d)?\b|\bdlaa\b"), ("fsr", r"\bfsr ?\d?(?:\.\d)?\b"),
          ("xess", r"\bxess ?\d?(?:\.\d)?\b"))


# Fortnite "Performance Mode" (ve "Max Performance" gibi adlar) ayrı bir çizim yolu / hazır ayardır; "Epic" ya da "Low"
# ön ayarı değildir. Ölçekleyicinin modu ("DLSS Performance", "RS Ultra Performance") bu değildir.
PERFORMANS_MODU = re.compile(r"\bperformance mode\b|\bmax(?:imum)? performance\b")
OLCEK_PERFORMANS = re.compile(r"\b(?:dlss|fsr|xess|tsr|rs)\b[\s\d.()/:-]*(?:ultra[\s-]*)?performance(?: mode)?")


def kenar_sinifi(m):
    """Bölüm etiketindeki kenar yumuşatma (küçük harfli metin):
    "varsayilan" = TAA ya da hiç yazmıyor (oyunun varsayılanı) · "dlaa" = DLAA / FSR-XeSS-TSR Native AA, yalın TSR ·
    "fxaa" = FXAA / SMAA / AA kapalı (hafif, FPS'i varsayılandan yüksek gösterir). MSAA/SSAA hiç okunmaz.
    Ölçekli TSR'nin sınıfı önemsizdir: ölçekleme sayıldığı için zaten kalibrasyona girmez."""
    if re.search(r"\btaa\b", m):
        return "varsayilan"
    if re.search(NATIVE_AA + r"|\bnative ?aa\b|\bdlaa\b|\btsr\b", m):
        return "dlaa"
    if re.search(r"\b(fxaa|smaa|no aa|aa off)\b|anti-?aliasing:? off", m):
        return "fxaa"
    return "varsayilan"


def cozunurluk_olcegi(m, coz):
    """Çözünürlük ölçeği: "dogal", "dusuk" (doğaldan az çizer: "75% RS", "render scale", "(810p)") ya da "ust"
    (doğaldan fazla: "resolution scale 150", süper örnekleme)."""
    yuzde = [int(x) for g in re.findall(
        r"(?:render|resolution|res) ?scale:? ?(\d{2,3})\b|\brs ?(\d{2,3})\b|(?<![\w.])(\d{2,3}) ?%|%(\d{2,3})\b", m)
        for x in g if x]
    if any(y > 100 for y in yuzde):
        return "ust"
    if any(y < 100 for y in yuzde):
        return "dusuk"
    if yuzde:
        return "dogal"   # "RS 100%", "TSR 100%"
    if re.search(r"\b(?:render|resolution|res) ?scal(?:e|ing)\b|\brs\b|\bdrs\b|dynamic res", m):
        return "dusuk"   # ölçek yazıyor ama oranı yok: doğal sayılmaz
    icteki = [int(x) for x in re.findall(r"\((\d{3,4})p\)", m)]
    return "dusuk" if any(x < coz for x in icteki) else "dogal"


# Minecraft Java sayfaları. Aynı videoda shader'lı ve shader'sız bölümler olur: shader'lı bölüm shader sayfasına,
# shader'sız bölüm (video shader sayfasıyla eşleştiyse) ana sayfaya yazılır.
MINECRAFT_JAVA = (-4, -11, -12, -13)
MINECRAFT_ANA, MINECRAFT_SHADER = -4, -13
# Bölüm adındaki shader paketi ve ondan sonraki sürüm / profil sözcükleri ("Sildurs* Vibrant Extreme", "Chocapic13 V6
# High"): oyunun ayarı değildir. "/", "|", ",", " - " ya da çözünürlükte biter.
SHADER_PAKET = re.compile(
    r"(?<![a-z])(?:bsl|chocapic|complementary|seus|sildur'?s?|continuum|kappa|lagless|project ?luma|nostalgia|bliss"
    r"|makeup|photon|rethinking[- ]voxels|solas|shaders?)(?![a-z]).*?(?=[/|,]|\s[-–—]\s|\b(?:\d{3,4}p|4k)\b|$)")


def bolum_oyunu(p, b):
    """Bölümün ölçümünün yazılacağı oyun: Minecraft bölümünde bölümün kendi sayfası, yoksa videonun oyunu."""
    return b.get("oyun_id") or p["oyun_id"]


def minecraft_sayfasi(oyun_id, b):
    return MINECRAFT_SHADER if b.get("shader") else MINECRAFT_ANA if oyun_id == MINECRAFT_SHADER else oyun_id


# Kare hızını katlayan Minecraft modları. Intel'in "Iris Xe", "Iris Plus" kartları mod değildir.
PERFORMANS_MODLARI = {"Sodium": r"\bsodium\b", "OptiFine": r"\boptifine\b",
                      "Iris": r"(?<!intel )(?<!intel\(r\) )\biris\b(?!\W*(?:r\b|xe|plus|pro|graphics|\d{3}\b))"}


def performans_modlari(metin):
    """Metinde geçen modlar: "Sodium + Iris" ya da None"""
    return " + ".join(ad for ad, r in PERFORMANS_MODLARI.items() if re.search(r, metin, re.I)) or None


def minecraft_modlari(metin, etiketler):
    """Her bölüm adı için videoda kurulu performans modu ya da None. metin: başlık + açıklama (bölüm satırları hariç).
    Shader bölümü olan videonun shader'sız bölümü de modludur (shader paketi OptiFine ya da Iris olmadan çalışmaz; böyle
    videodaki "Vanilla" yalnız "shader'sız" demektir). Mod yalnız bazı bölüm adlarında yazıyorsa ötekiler modsuzdur."""
    genel, kendi = performans_modlari(metin), [performans_modlari(e) for e in etiketler]
    if any(SHADER_PAKET.search(e.lower()) for e in etiketler):
        genel = genel or "shader paketi"
    elif any(kendi):
        genel = None
    return [m or genel for m in kendi]


# Uygulamadaki dört ön ayara uymayan bölümler: ölçeklemeli ya da değiştirilmiş görüntü. "NIS N / Native" doğal çözünürlüktür;
# yalın "TAA" kenar yumuşatmadır, modlusu ("TAA Quality") Ubisoft'un ölçeklemesidir. MOD: Minecraft'ta ayrı işlenir.
UYGULAMADA_YOK = re.compile(r"\bultra[ -]low\b|\bnis\b(?! ?(?:n|native)\b)|\brsr\b|\bhalf[ -]?res(?:olution)?\b|\binterlaced\b"
                            r"|\brender resolution\b|\btaa[ :(-]*(?:q|quality|b|balanced|p|performance|up)\b")
MOD = re.compile(r"\b(?:mods?|modded)\b")
FG = re.compile(r"\b(?:fg|frame ?gen(?:eration)?|mfg|afmf ?\d?)\b")


def bolum_etiketi(metin, shader=False):
    """'1080p Ultra DLSS Quality + FG' -> {cozunurluk, ayar, olcekleme, olcekleyici, fg, rt, dlss5, kenar, degisik}
    ya da None. Doğaldan düşük çözünürlük ölçeği (ör. "75% RS") ölçekleme sayılır: olcekleme "ozel".
    shader=True (Minecraft Java): shader paketinin adı ve profili ayar sayılmaz, etikete "shader": bool eklenir."""
    m = metin.lower()
    ek = {}
    isin = bool(re.search(r"\b(rt|ray ?tracing|path ?tracing|pt)\b", m))
    if shader:
        ek = {"shader": bool(SHADER_PAKET.search(m))}
        m = SHADER_PAKET.sub(" ", m)
    if PERFORMANS_MODU.search(OLCEK_PERFORMANS.sub(" ", m)):
        ek["performans_modu"] = True
    if re.search(r"\b(msaa|ssaa|supersampl\w*|dsr|dldsr)\b", m):
        return None   # Ultra + MSAA gibi uygulamada olmayan ayarlar kullanılmaz
    if UYGULAMADA_YOK.search(m) or (not shader and MOD.search(m)):
        return None
    # DLSS 5 (nöral işleme) ayrı tutulur: ölçekleme değil, FPS'i düşüren ek bir efekt. Kalibrasyona girmez.
    dlss5 = bool(re.search(r"\bdlss ?5(\.\d)?\b|neural render", m))
    m = re.sub(r"\bdlss ?5(\.\d)?\b( neural rendering)?", " ", m) if dlss5 else m
    m = re.sub(r"\(\s*dlss ?\d?(?:\.\d)?\s*\)", " ", m)   # "DLAA (DLSS4.5)": sürüm notu, ölçekleme değil
    kenar = kenar_sinifi(m)
    coz = next((c for r, c in COZ if re.search(r, m)), "yok")
    if coz is None or coz == "yok":
        return None
    olcek = cozunurluk_olcegi(m, coz)
    if olcek == "ust":
        return None
    m = re.sub(NATIVE_AA, " ", m)   # Native AA ölçekleyici sanılmasın
    ayar = next((a for r, a in AYAR if re.search(r, m)), None)
    if not ayar:
        return None
    olc = next((o for r, o in OLCEK if re.search(r, m)), None)
    mod = next((o for r, o in OLCEK_MOD if re.search(r, m)), None) if olc else None
    if olc == "tsr" and not mod and olcek == "dogal":
        olc = None    # mod ve ölçek yazmayan TSR doğal çözünürlükte AA'dır (DLAA sınıfı)
    if olc:
        olcekleme = mod or ("ozel" if olcek == "dusuk" else "kalite")
    else:
        olcekleme = "ozel" if olcek == "dusuk" else "kapali"
        olc = "rs" if olcek == "dusuk" else None
    return {"cozunurluk": coz, "ayar": ayar, "olcekleme": olcekleme,
            "olcekleyici": olc, "fg": bool(FG.search(m)),
            "rt": isin, "dlss5": dlss5, "kenar": kenar,
            "degisik": bool(re.search(DEGISIK, m)), **ek}


def olcekleme_teknikleri(aciklama):
    """Açıklamadaki benchmark bölümlerinin (çözünürlüğü ve ön ayarı tanınan bölüm adları) andığı ölçekleme
    teknolojileri: {"dlss", "fsr", "xess"} alt kümesi. "Intro" gibi bölümler ve açıklamanın geri kalanı
    (sponsor, başka oyunlar) bakılmaz."""
    bulunan = set()
    for _, ad in bolum_satirlari(aciklama):
        if not bolum_etiketi(ad):
            continue
        m = ad.lower()
        bulunan |= {t for t, r in TEKNIK if re.search(r, m)}
    return bulunan


def olcekleme_kaydet(depo, oyun_id, vid, teknikler):
    """depo: {"appid": {"dlss": "video", ...}} (data/youtube/olcekleme.json). Her teknolojinin ilk görüldüğü video
    kalır. Değişti mi döner."""
    if not oyun_id or not teknikler:
        return False
    oyun = depo.setdefault(str(oyun_id), {})
    yeni = {t: vid for t in sorted(teknikler) if t not in oyun}
    oyun.update(yeni)
    return bool(yeni)


def bolum_satirlari(aciklama):
    """Açıklamadaki zaman damgalı satırlar: [(saniye, ad), ...] (etiketlenemeyenler dahil)."""
    satirlar = []
    for satir in (aciklama or "").splitlines():
        satir = re.sub(r"^[^\w(]+(?=\d{1,2}:\d{2})", "", satir)    # "▶️ 0:13 – Low" -> "0:13 – Low"
        for rx in BOLUM_RE:
            m = rx.match(satir)
            if m:
                t, ad = (m.group(1), m.group(2)) if rx is BOLUM_RE[0] else (m.group(2), m.group(1))
                satirlar.append((zaman_saniye(t), ad))
                break
    return sorted(satirlar)


def bolumleri_ayir(aciklama, sure, varsayilan_coz=None, shader=False):
    """varsayilan_coz: etiketinde çözünürlük yazmayan bölümlerin çözünürlüğü (laptop kanalı "1920×1080" notu)."""
    satirlar = bolum_satirlari(aciklama)
    bolumler = []
    for i, (bas, ad) in enumerate(satirlar):
        son = satirlar[i + 1][0] if i + 1 < len(satirlar) else sure
        etiket = bolum_etiketi(ad, shader)
        if not etiket and varsayilan_coz and not any(re.search(r, ad.lower()) for r, _ in COZ):
            etiket = bolum_etiketi(f"{varsayilan_coz}p {ad}", shader)
        if etiket and son - bas >= 20:
            bolumler.append({"bas": bas, "son": son, "ad_ham": ad, **etiket})
    # "Very High" sadece videoda Ultra yoksa Ultra sayılır; varsa atlanır (uygulamada 4 seviye var)
    for coz in {b["cozunurluk"] for b in bolumler}:
        ayni = [b for b in bolumler if b["cozunurluk"] == coz]
        ultra_var = any(b["ayar"] == "ultra" for b in ayni)
        for b in ayni:
            if b["ayar"] == "cok_yuksek":
                b["ayar"] = None if ultra_var else "ultra"
    return [b for b in bolumler if b["ayar"]]


def kalibrasyona_yarar(b):
    """Şimdilik sadece bu bölümler oyun katsayısına giriyor; hakkımızı diğerlerine harcamayalım."""
    return (b["cozunurluk"] == 1080 and b["olcekleme"] == "kapali" and not b["fg"] and not b["rt"]
            and not b.get("dlss5") and not b.get("degisik") and not b.get("performans_modu"))


def gonderilir(b):
    """Gemini'ye gönderilecek (ya da Gemini'nin bulduğu bölümlerden ölçümü tutulacak) bölüm: kalibrasyona yarar
    ve en az EN_KISA_BOLUM saniye. Daha kısa bölümde 5 sn'de 1 kareyle FPS sayacı güvenilir okunamaz."""
    return kalibrasyona_yarar(b) and b["son"] - b["bas"] >= EN_KISA_BOLUM


def kesit(b):
    """Bölümün Gemini'ye gönderilen aralığı (sn), en fazla 2 dakika: uzun bölümde menüden sonra (MENU_SONU), kısa bölümde
    en az EN_AZ_KESIT sn kalacak biçimde. "menusuz" (CPU ve kendi okuma kuralı olan kanal): başından 5 sn sonra.
    "kesit": yeniden okunacak kaydın aralığı, olduğu gibi."""
    if b.get("kesit"):
        return tuple(b["kesit"])
    bas = b["bas"] + (5 if b.get("menusuz") else max(5, min(MENU_SONU, b["son"] - b["bas"] - EN_AZ_KESIT)))
    return bas, min(b["son"], bas + BOLUM_EN_FAZLA)


def kayit_kesiti(k):
    """Kaydın yeniden okunacak aralığı. Eski kayıtların kesiti bölümün 5. saniyesinden başlar (menü dahil): menüden
    sonraya kayar, sonu değişmez. CPU ölçümü ve kendi okuma kuralı olan kanal olduğu gibi kalır."""
    bas, son = k["kesit"]
    if k.get("tur") == "cpu" or k.get("kanal") in KANAL_ISTEM or bas != k["bas"] + 5:
        return bas, son
    return kesit({"bas": k["bas"], "son": son})


# RAM satırı: "RAM:", "RAM -", "Memory:" ("Video Memory:", "GPU Memory -" değil)
_RAM_ETIKET = re.compile(r"(?<!video )(?<!graphics )(?<!gpu )\b(?:ram|memory)\b\s*[:\-–]", re.I)
_RAM_GB = re.compile(r"(\d{1,3})\s*GB\b(?!\s*(?:GDDR|VRAM))", re.I)
_KART_SATIRI = re.compile(r"\b[vg]ram\b|gddr|\b(?:gpus?|vga|graphics|video|nvidia|geforce|radeon|gtx|rtx)\b"
                          r"|\b(?:rx|gt|arc|vega) ?[ab]?\d", re.I)
_KAYIT_PC = re.compile(r"\bspecs?\b.*\b(?:recording|streaming|editing)\b", re.I)     # ikinci (kayıt) bilgisayar


# Videonun çekildiği bilgisayar olmayan listenin başlığı: "My Main PC (used for GPU testing, not gameplays):",
# "AMD AM5 PC USED for CPU testing:" (Ancient Gameplays, her açıklamada). Sonrasındaki işlemci ve RAM okunmaz.
_TEST_PC_LISTESI = re.compile(r"^[^\n:]*\bPC\b[^\n:]*\bused for\b", re.I | re.M)


def ram_bul(aciklama):
    """Açıklamadaki sistem RAM'i (GB) ya da None. Önce "RAM:" / "Memory:" satırları; yoksa ekran kartı satırı olmayan
    "16GB DDR4" / "16GB RAM". Ekran kartının belleği (kart satırı, GDDR, VRAM) hiç sayılmaz; birden fazla farklı
    değer varsa (iki test bilgisayarı) hangisi olduğu belli değildir: None. Kayıt bilgisayarının listesine bakılmaz."""
    satirlar = []
    for x in _TEST_PC_LISTESI.split(aciklama or "", maxsplit=1)[0].splitlines():
        if _KAYIT_PC.search(x):
            break
        satirlar.append(re.sub(r"\([^)]*\)", " ", x))       # "(2 x 8GB)", "(2GB reserved for VRAM)"
    bulunan = set()
    for x in satirlar:
        e = _RAM_ETIKET.search(x)
        g = _RAM_GB.search(x, e.end()) if e else None
        if g:
            bulunan.add(int(g.group(1)))
    if not bulunan:
        for x in satirlar:
            if not _KART_SATIRI.search(x):
                bulunan |= {int(g) for g in re.findall(r"(\d{1,3})\s*GB\s*(?:of\s*)?(?:DDR\d|RAM\b)", x, re.I)}
    return bulunan.pop() if len(bulunan) == 1 else None


def sistem_bilgisi(aciklama):
    a = _TEST_PC_LISTESI.split(aciklama or "", maxsplit=1)[0]
    # "CPU-Z - GPU-Z - System Specs" gibi araç adı işlemci satırı değildir (sonraki "CPU: ..." satırı okunur)
    cpu = re.search(r"\b(?:cpu|processor)\b(?!\s*[-–]\s*z\b)\s*[:\-–]\s*([^\n|]+)", a, re.I)
    if not cpu:
        cpu = re.search(r"\b((?:AMD )?Ryzen \d \d{4,5}\w*|(?:Intel )?Core (?:i\d|Ultra \d)[ -]\d{3,5}\w*)", a, re.I)
    return (cpu.group(1).strip()[:60] if cpu else None), ram_bul(a)


def kanal_islemcisi(kanal_id, yayin):
    """Açıklamasında işlemci yazmayan videonun işlemcisi: kanalın test işlemcisi, video o işlemci çıktıktan sonra
    yayımlandıysa; daha eski ya da tarihi bilinmeyen videoda None."""
    return KANAL_ISLEMCI.get(kanal_id) if (yayin or "")[:10] >= KANAL_ISLEMCI_BASLANGIC else None


# ------------------------------------------------------------------ eşleştirme (oyun, ekran kartı, işlemci)
# "Core" yazılmadan verilen Intel modeli: "i5-11400H", "i5 11400H", "Intel i7-12700H", "i9 13900HX".
# Önünde zaten "Core" olan ad ve Ryzen gibi diğer adlar değişmez.
_INTEL_COREZ = re.compile(r"(?<![\w-])(?<!core )(?<!core-)(i[3579])[ -](\d{4,5}[a-z]{0,3})(?![\w-])", re.I)


def intel_core_ekle(metin):
    """Yalın Intel modelini parça listesindeki biçime çevirir: "Intel i5-11400H" -> "Intel Core i5-11400H"."""
    return _INTEL_COREZ.sub(lambda m: f"Core {m.group(1).lower()}-{m.group(2)}", metin or "")


def _parca_normal(s):
    s = normal(s)
    s = re.sub(r"\b(nvidia|geforce|amd|radeon|intel|arc|graphics|gpu|desktop)\b", " ", s)
    return re.sub(r"\s+", " ", s).strip()


# Bellek yazmayan başlıklarda kartın en yaygın sürümü (ör. "RTX 2060" = 6 GB, "RTX 4060 Ti" = 8 GB).
# Anahtarlar _parca_normal'den geçmiş adlardır: marka sözcükleri silinir ("Arc A770" -> "a770").
YAYGIN_BELLEK = {"rtx 2060": 6, "rtx 3050": 8, "rtx 3060": 12, "rtx 3080": 10, "rtx 4060 ti": 8, "rtx 5060 ti": 16,
                 "gtx 1060": 6, "gtx 1650": 4, "gtx 1050": 2, "gtx 960": 2, "gtx 750 ti": 2, "gtx 780": 3, "gtx 770": 2,
                 "gtx 760": 2, "gt 730": 2, "gtx 680": 2, "gtx 670": 2, "gtx 660": 2, "rx 580": 8, "rx 570": 4,
                 "rx 6500 xt": 4, "rx 7600 xt": 16, "rx 9060 xt": 16, "r9 290x": 4, "r9 270x": 2, "hd 7970": 3, "a770": 16}
_BASKA_PARCA = r"\b(?:rtx|gtx|gt|rx|hd|r[579]|arc|ram|ddr\d|ryzen|core|cpu)\b"


class Eslestirici:
    def __init__(self, oyunlar, parcalar):
        self.oyun = {}
        self.tek_takma = set()   # tek sözcüklü takma adlar ("knight", "minecraft"): sadece başlık bölümünün başında
        self.tam = {}            # {oyun id: [normal() tam adlar]}: ":" sonrası oyunun kendi adının devamı mı?
        ana_aday = {}            # {ana ad: {oyun id}}
        for o in oyunlar:
            yalniz_arama = ARAMA_TAKMA.get(o["id"], ())     # uygulamadaki arama için; videoda başka oyun olabilir
            for i, ad in enumerate([o["ad"]] + [t for t in o.get("takma") or [] if t not in yalniz_arama]):
                for k in dict.fromkeys((normal(ad), roma_rakam(normal(ad)))):
                    if k:
                        self.tam.setdefault(o["id"], []).append(k)
                    if k and k not in self.oyun:
                        self.oyun[k] = o["id"]
                        if i > 0 and " " not in k:
                            self.tek_takma.add(k)
                # Ana ad: ilk ":" / " — " / " - " öncesi ("The Witcher 3: Wild Hunt — Remastered" -> "the witcher 3")
                ana = normal(re.split(r":|\s[-–—]\s", _kucuk(ad), maxsplit=1)[0])
                if ana and ana != normal(ad) and (" " in ana or re.search(r"\d", ana)):
                    for k in dict.fromkeys((ana, roma_rakam(ana))):
                        ana_aday.setdefault(k, set()).add(o["id"])
        if GTA5_ENHANCED in self.tam and GTA5_LEGACY in self.tam:
            for k in (*GTA5_ADLARI, "gta"):
                self.oyun[k] = GTA5_ENHANCED
            for k in GTA5_ADLARI:
                self.oyun[k + " legacy"] = GTA5_LEGACY
        # Ana ad sadece tek oyuna aitse ve başka bir oyunun tam adı değilse ("stalker" 3 oyunun ana adı: kullanılmaz)
        self.ana = {k: next(iter(v)) for k, v in ana_aday.items() if len(v) == 1 and k not in self.oyun}
        self.gpu = sorted(((_parca_normal(g["ad"]), g) for g in parcalar["gpu"]), key=lambda x: -len(x[0]))
        self.cpu = sorted(((_parca_normal(c["ad"]), c) for c in parcalar["cpu"]), key=lambda x: -len(x[0]))

    @staticmethod
    def _sonrasi(baslik, anahtar):
        """Başlıkta anahtarın (normal() adı) her geçişinden sonraki ham metin (küçük harf, noktasız kısaltma).
        Roma rakamı ve rakam aynıdır: "battlefield 5" "Battlefield V"de de bulunur."""
        metin = _kucuk(baslik)
        parcalar = [f"(?:{x}|{RAKAM_ROMA[x]})" if i and x in RAKAM_ROMA else re.escape(x)
                    for i, x in enumerate(anahtar.split())]
        desen = r"(?<![a-z0-9])" + r"[^a-z0-9]+".join(parcalar) + r"(?![a-z0-9])"
        return [metin[m.end():] for m in re.finditer(desen, metin)]

    @staticmethod
    def _bolum(geri):
        """Addan sonraki ham metnin, başlık bölümü bitene (" - ", "|", "(", "!" vb.) kadarki kısmı, normal()."""
        return normal(re.split(r"\s+[-–—|]\s+|[|(\[/!?]|\s+vs\.?\s", geri, maxsplit=1)[0])

    @staticmethod
    def _ayni_oyun(anahtar, sonra, tam_adlar=()):
        """Addan sonra gelen sözcükler (sonra: başlık bölümünün kalanı, normal()) aynı oyunu mu gösteriyor:
        sürüm/güncelleme/test eki (EK) ya da oyunun kendi tam adının başı, ardından en fazla EK ("the witcher 3"
        + "wild hunt next gen"). Devam tam adı bütünüyle tamamlıyorsa False: o zaman karar tam adın kurallarınındır
        ("call of duty" + "warzone rebirth" -> "call of duty warzone" + devam sözcüğü)."""
        if not sonra or EK.match(sonra):
            return True
        s, uygun = sonra.split(), False
        for t in tam_adlar:
            if not (t + " ").startswith(anahtar + " "):
                continue
            kalan = t[len(anahtar):].split()
            n = 0
            while n < len(kalan) and n < len(s) and kalan[n] == s[n]:
                n += 1
            if n and n == len(kalan):
                return False
            if n and (n == len(s) or EK.match(" ".join(s[n:]))):
                uygun = True
        return uygun

    @staticmethod
    def alt_baslikli(baslik, anahtar, tam_adlar=()):
        """Başlıkta oyun adından (normal() anahtarı) hemen sonra ":" ve bir sözcük geliyor mu? Örn. "Hell Let
        Loose: Vietnam" -> "hell let loose" için True. Bu ayrı bir oyun (devam / yan oyun) olabilir; tam adı
        listede olsaydı daha uzun eşleşme olarak o seçilirdi. Sayılmaz: ":" sonrası sürüm/güncelleme eki
        ("STALKER 2: Update 2.0", "The Witcher 3: Classic Edition") ya da oyunun kendi adının başı (bkz. _ayni_oyun)."""
        for geri in Eslestirici._sonrasi(baslik, anahtar):
            m = re.match(r"[ \t]*:[ \t]*(?=[a-z0-9])", geri)
            if m and not Eslestirici._ayni_oyun(anahtar, Eslestirici._bolum(geri[m.end():]), tam_adlar):
                return True
        return False

    def ana_uygun(self, baslik, k):
        """Ana ad ("the witcher 3", "stalker 2") sadece arkasından başka bir şey gelmiyorsa geçerli: başlık bölümü
        bitiyor (" - ", "|", "(" vb.) ya da gelen sözcükler aynı oyunu gösteriyor (EK, kendi adının devamı).
        "Call of Duty Black Ops 7" listedeki tek "Call of Duty: ..." oyununa eşleşmesin."""
        tam = self.tam.get(self.ana[k], ())
        for geri in self._sonrasi(baslik, k):
            if re.match(r"\s*(?:$|[-–—|(\[/,!?]|\.(?!\d))", geri):
                return True
            if self._ayni_oyun(k, self._bolum(re.sub(r"^\s*:", "", geri)), tam):
                return True
        return False

    def devamli(self, t, k):
        """normal() başlıkta (t, boşlukla çevrili) k'nin her geçişinden sonra bir devam sözcüğü (DEVAM) mü geliyor
        ve o tam ad listede yok mu? Örn. "rayman legends retold" -> "rayman legends" için True."""
        gecis = [m.end() for m in re.finditer(" " + re.escape(k) + " ", t)]
        if not gecis:
            return False
        for son in gecis:
            sonraki = t[son:].split(" ", 1)[0]
            if (ROMA.get(sonraki, sonraki) == ROMA.get(k.split()[-1], k.split()[-1])      # "Battlefield V / 5"
                    or (sonraki == "remake" and self.oyun.get(k) in REMAKE)):
                return False
            if (not DEVAM.fullmatch(sonraki) or k + " " + sonraki in self.oyun
                    or sonraki in map(str, EK_NUMARA.get(self.oyun.get(k), ()))):      # "Call of Duty: Warzone 3"
                return False
        return True

    def baska_anlamda(self, baslik, k, oyun_id):
        """Başlıkta k'nin her geçişi başka bir şeyi mi anlatıyor: oyun modu ("Dirty Bomb mode"), iyelik eki almış tek
        sözcük ("A Thief's End") ya da ayrı sayfası olan yenileme ("Crysis?? (Remastered)")."""
        gecis = self._sonrasi(baslik, k)
        return bool(gecis) and all(
            re.match(r"\s+mode\b", geri) or (" " not in k and re.match(r"'s\b", geri))
            or (oyun_id in YENILEMESI_AYRI and re.match(r"[\s?!:(]*remastered\b", geri)) for geri in gecis)

    def numara_celisir(self, baslik, k, oyun_id):
        """Başlıkta k'nin her geçişinden sonra, oyunun kendi adlarındaki numaralarla çelişen bir devam numarası mı
        geliyor? "Battlefield 5" -> "battlefield" (Battlefield 6'nın takma adı) ve "FIFA 17" -> "fifa" için True;
        "Kingdom Come 2" -> "Kingdom Come: Deliverance II" için False. Yıl ("Fortnite 2024") yalnız adı yıl numaralı
        oyunda (FC 27, F1 25) sayılır; "1" adında numara olmayan oyunun kendisidir."""
        if k.split()[-1].isdigit() or k.split()[-1] in ROMA:
            return False
        kendi = {int(x) for a in self.tam.get(oyun_id, ()) for x in roma_rakam(a).split() if x.isdigit()}
        kendi |= EK_NUMARA.get(oyun_id, set())
        gecis = self._sonrasi(baslik, k)
        for geri in gecis:
            m = NUMARA.match(geri)
            n = int(ROMA.get(m.group(1), m.group(1))) if m else None
            if n is None or n in kendi or (n == 1 and not kendi):
                return False
            if 1990 <= n <= 2035 and (n % 100 in kendi or not any(10 <= x < 100 for x in kendi)):
                return False
        return bool(gecis)

    def seri_baska_oyun(self, baslik, k, oyun_id):
        """k bir seri adıysa (SERI_ADLARI): başlıkta her geçişinden sonra bu oyunun adında olmayan sözcük mü geliyor?
        "Call of Duty Black Ops 4" True; "Call of Duty: Warzone", "Battlefield - RTX 4060" False."""
        if k not in SERI_ADLARI:
            return False
        kendi = {x for a in self.tam.get(oyun_id, ()) for x in a.split()} | {"online"} | set(
            map(str, EK_NUMARA.get(oyun_id, ())))
        gecis = self._sonrasi(baslik, k)
        for geri in gecis:
            if re.match(r"\s*(?:$|[-–—|(\[/,!?+])", geri):
                return False
            s = self._bolum(re.sub(r"^\s*:", "", geri)).split()
            n = 0
            while n < len(s) and s[n] in kendi:
                n += 1
            if any(x.isdigit() or x in ROMA for x in s[:n]):      # "Battlefield 6 : The ..." numarası tutuyor
                return False
            s = s[n:]
            if not s or EK.match(" ".join(s)):
                return False
        return bool(gecis)

    @staticmethod
    def _onceki_surum(baslik, ad, oyun_id, yayin):
        """Başlıktaki ortak ad (ESKI_SURUM), oyun çıkmadan yayımlanan videoda önceki sürümü mü gösteriyor? "Classic Edition"
        yazan Witcher 3 videosu, Remastered'dan sonra yayımlansa da eski sürümdür."""
        if oyun_id == WITCHER3 and " classic edition " in f" {normal(baslik)} ":
            return True
        tarih, _, ortak = ESKI_SURUM.get(oyun_id, ("", None, ()))
        return ((ortak is None or ad in ortak) and (yayin or tarih)[:10] < tarih
                and not (oyun_id == GTA5_ENHANCED and gta5_yazan_surum(baslik) == GTA5_ENHANCED))

    def baska_oyun(self, baslik, oyun_id, yayin=None):
        """Başlıkta oyunun bir adı geçiyor ama video kesin olarak başka oyunun mu (çelişen numara, serinin başka oyunu,
        "Legion" gibi devam sözcüğü, başka anlamda geçen ad, oyun çıkmadan önceki ortak ad)? Eski kayıtların denetimi
        içindir; ad hiç geçmiyorsa False. Rakamla devam (devamli) sayılmaz: "Cyberpunk 2077 2.0" sürüm numarasıdır."""
        t = " " + normal(baslik) + " "

        def baska(k):
            return self.baska_anlamda(baslik, k, oyun_id) or self._onceki_surum(baslik, k, oyun_id, yayin)
        return any(baska(k) or self.numara_celisir(baslik, k, oyun_id) or self.seri_baska_oyun(baslik, k, oyun_id)
                   or (self.devamli(t, k) and not re.search(" " + re.escape(k) + r" (?:\d|[ivx]+ )", t))
                   for k in self.tam.get(oyun_id, ()) if " " + k + " " in t) or any(
            baska(k) for k, v in self.ana.items() if v == oyun_id and " " + k + " " in t)

    @staticmethod
    def bolum_basinda(baslik, k):
        """k, başlığın " - ", "|", ":" vb. ile ayrılan bölümlerinden birinin başında mı? ("RTX 3060 - Knight Online"
        evet; "LEGO Batman: Legacy of the Dark Knight", "Destroying the RTX 5080 in Minecraft" hayır)"""
        return any((normal(p) + " ").startswith(k + " ")
                   for p in re.split(r"\s+[-–—|]\s+|[:!?(\[\]/|]|\s+vs\.?\s+", baslik or ""))

    def oyun_basliktan(self, baslik, yayin=None):
        """Başlığın herhangi bir yerinde geçen en uzun oyun adı (kelime sınırlarıyla). Sayılmayanlar: adından sonra
        ":" ve ek sözcük gelen ("Hell Let Loose: Vietnam" listedeki "Hell Let Loose" değildir), adından sonra devam
        numarası ya da "Remake / Retold" gelen ("Kingdom Come Deliverance 2" listedeki 1. oyun değildir; Roma rakamı
        ve rakam aynı sayılır) ve başlık bölümünün başında olmayan tek sözcüklü takma ad ("Dark Knight").
        ":" sonrası sürüm/güncelleme eki aynı oyundur ("STALKER 2: Update 2.0"). Tam ad geçmiyorsa tek oyuna ait
        ana ad da kabul edilir, arkasından başka sözcük gelmiyorsa ("The Witcher 3 Remastered", bkz. ana_uygun).
        Kısa ad ya da takma ad, numarası çelişiyorsa ("FIFA 17") ya da serinin başka oyunuysa sayılmaz.
        yayin: videonun yayın tarihi (ISO); eski sürümle ortak ad ("Overwatch", "CS:GO", "GTA 5") buna göre ayrılır."""
        ad, oyun_id = self._basliktan(baslik) or (None, None)
        if self._onceki_surum(baslik, ad, oyun_id, yayin):
            onceki = ESKI_SURUM[oyun_id][1]
            return onceki if onceki in self.tam else None
        return oyun_id

    def _basliktan(self, baslik):
        """oyun_basliktan'ın eşleştirmesi: (eşleşen ad, oyun kimliği) ya da None."""
        ham_t = " " + normal(baslik) + " "
        roma_t = " " + roma_rakam(normal(baslik)) + " "
        en = None

        def uygun(metin, tt, k, v):
            return not (self.alt_baslikli(metin, k, self.tam.get(v, ())) or self.devamli(tt, k)
                        or self.numara_celisir(metin, k, v) or self.seri_baska_oyun(metin, k, v)
                        or self.baska_anlamda(metin, k, v))

        def elenmis(v):
            """Oyunun tam adı başlığın bütününde geçiyor ve orada elenmiş mi ("Bloodlines 2")?"""
            for k in self.tam.get(v, ()):
                t = next((t for t in (ham_t, roma_t) if " " + k + " " in t), None)
                if t and not uygun(baslik, t, k, v):
                    return True
            return False
        for k, v in self.oyun.items():
            t = ham_t if " " + k + " " in ham_t else roma_t
            if (len(k) >= 4 and " " + k + " " in t and (en is None or len(k) > len(en[0]))
                    and uygun(baslik, t, k, v) and (k not in self.tek_takma or self.bolum_basinda(baslik, k))):
                en = (k, v)
        for k, v in self.ana.items():
            # Oyunun tam adı başlıkta geçiyorsa karar tam adın kurallarınındır (ana ad devam kuralını aşmasın:
            # "Kingdom Come: Deliverance 2", "Call of Duty: Warzone Rebirth")
            if (len(k) >= 4 and " " + k + " " in ham_t and (en is None or len(k) > len(en[0]))
                    and not any(" " + a + " " in ham_t for a in self.tam.get(v, ())) and self.ana_uygun(baslik, k)
                    and not self.numara_celisir(baslik, k, v) and not self.baska_anlamda(baslik, k, v)):
                en = (k, v)
        if en:
            return en
        # "The Witcher 3: Wild Hunt" gibi listedeki adın başı geçiyorsa (tek aday)
        for parca in re.split(r"\s+[-–—|]\s+|[!?(]", baslik):
            v = self.oyun_bul(parca) if len(normal(parca)) >= 8 else None
            tp = " " + normal(parca) + " "
            if v and not elenmis(v) and all(uygun(parca, tp, k, v)
                         for k, i in self.oyun.items() if i == v and tp.startswith(" " + k + " ")):
                return normal(parca), v
        return None

    @staticmethod
    def _aciklama_bellegi(aciklama, kart, bellekler):
        """Açıklamada kartın adıyla aynı satırda yazan bellek ("◾️ Nvidia GeForce GTX 780 3GB") ya da None. bellekler: o
        kartın var olan sürümleri. Önce özellik satırları, yoksa öteki satırlar; iki farklı değer varsa None. Bağlantı,
        oynatma listesi ve karşılaştırma satırlarına bakılmaz; araya başka parça ya da "RAM" girerse bellek onundur."""
        ad = r"[^a-z0-9\n]*".join(map(re.escape, kart.split()))
        desen = re.compile(rf"(?<![a-z0-9]){ad}(?![a-z0-9])(?!\s*(?:ti|super|xtx|xt|gre)\b)(?:(?!{_BASKA_PARCA}).){{0,40}}?"
                           r"(?<!\d)(\d{1,2}) ?gb\b(?!\s*(?:of\s*)?(?:ddr|ram|ssd))")
        satirlar = [_kucuk(x) for x in (aciklama or "").splitlines()
                    if not re.search(r"http|\bplaylist\b|\bcompared to\b", x, re.I)]
        for grup in ([x for x in satirlar if OZELLIK_SATIRI.match(x)], [x for x in satirlar if not OZELLIK_SATIRI.match(x)]):
            bulunan = {int(m) for x in grup for m in desen.findall(x)} & bellekler
            if bulunan:
                return bulunan.pop() if len(bulunan) == 1 else None
        return None

    def gpu_basliktan(self, baslik, aciklama=None):
        """Başlığın herhangi bir yerinde geçen ekran kartı. Konsol videoları (PS5/Xbox) None döner. Başlıkta bellek
        yazmıyorsa sürüm açıklamadan (_aciklama_bellegi)."""
        if re.search(r"\b(ps5|ps4|xbox|switch|steam deck)\b", baslik, re.I) and not re.search(
                r"\b(rtx|gtx|rx|arc)\b", baslik, re.I):
            return None
        laptop = bool(re.search(r"\b(laptop|mobile|max-?q|notebook)\b", baslik, re.I))
        t = " " + _parca_normal(re.sub(r"\b(laptop|mobile|max-?q|notebook)\b", " ", baslik, flags=re.I)) + " "
        adaylar = []
        for ad, p in self.gpu:
            if bool(p.get("laptop")) != laptop:
                continue
            a = re.sub(r"\s+", " ", re.sub(r"\blaptop\b", " ", ad)).strip()
            for anahtar, bellek in ((a, 2), (re.sub(r" \d+ ?gb$", "", a), 1)):
                i = t.find(" " + anahtar + " ")
                if i < 0 or not anahtar:
                    continue
                sonra = t[i + len(anahtar) + 2:].split(" ", 1)[0]
                if re.fullmatch(r"ti|super|xtx|xt|gre|s", sonra):     # 'RTX 4060 Ti' 'RTX 4060' değildir
                    continue
                if bellek == 1 and re.fullmatch(r"\d+ ?gb", sonra) and sonra.replace(" ", "") not in a.replace(" ", ""):
                    continue                                          # başlıkta başka bellek yazıyor
                adaylar.append([len(anahtar), bellek, 0, p.get("vram") or 0, p["ad"], re.sub(r" \d+ ?gb$", "", a)])
                break
        if not adaylar:
            return None
        # Bellek sürümü: önce başlığın herhangi bir yerinde yazan bellek ("Are 6GB of VRAM Enough?"), yoksa açıklamada
        # kartın yanında yazan, yoksa (masaüstünde) o kartın en yaygın sürümü, o da yoksa en büyük bellekli sürüm
        basliktaki = {int(x) for x in re.findall(r"\b(\d{1,2}) ?gb\b", baslik, re.I)}
        kart = max(adaylar)[5]
        yazan = self._aciklama_bellegi(aciklama, kart, {a[3] for a in adaylar if a[5] == kart}) if aciklama else None
        for a in adaylar:
            yaygin = None if laptop else YAYGIN_BELLEK.get(a[5])
            a[2] = 3 if a[3] in basliktaki else 2 if a[5] == kart and a[3] == yazan else 1 if yaygin == a[3] else 0
        return max(adaylar)[4]

    def oyun_bul(self, ad):
        n = normal(ad)
        if n in self.oyun:
            return self.oyun[n]
        # sondaki yıl / "remastered" vb. eklerle tekrar dene; en uzun ön ek eşleşmesi
        aday = [(len(k), v) for k, v in self.oyun.items() if len(k) >= 4 and (n.startswith(k + " ") or n == k)]
        if aday:
            return max(aday)[1]
        # videodaki ad, listedeki adın başı ise ("The Witcher 3: Wild Hunt" -> "... Wild Hunt — Remastered"):
        # sadece tek aday varsa kabul et
        aday = {v for k, v in self.oyun.items() if len(n) >= 8 and k.startswith(n + " ")}
        return aday.pop() if len(aday) == 1 else None

    def _parca(self, liste, metin, laptop=None):
        n = " " + _parca_normal(metin) + " "
        for ad, p in liste:
            if ad and " " + ad + " " in n:
                if laptop is not None and bool(p.get("laptop")) != laptop:
                    continue
                return p["ad"]
        return None

    def gpu_bul(self, metin):
        """Başlıktaki kart adı ('RTX 3060', 'RX 7600 XT 16GB', 'RTX 4060 Laptop') -> parcalar.json adı.
        'RTX 4060 Ti' asla 'RTX 4060' ile eşleşmez; bellek yazmıyorsa en çok bellekli sürüm alınır."""
        laptop = bool(re.search(r"\b(laptop|mobile|max-?q|notebook)\b", metin or "", re.I))
        n = _parca_normal(re.sub(r"\b(laptop|mobile|max-?q|notebook)\b", " ", metin or "", flags=re.I))
        n = re.sub(r"\bin 20\d\d\b.*$", "", n).strip()
        adaylar = []
        for ad, p in self.gpu:
            if bool(p.get("laptop")) != laptop:
                continue
            a = re.sub(r"\blaptop\b", " ", ad)
            a = re.sub(r"\s+", " ", a).strip()
            if a == n:
                return p["ad"]
            kalan_a = a[len(n):].strip() if a.startswith(n + " ") else None
            if kalan_a and re.fullmatch(r"\d+ ?gb", kalan_a):          # 'rtx 3060' -> 'rtx 3060 12gb'
                adaylar.append((1, p.get("vram") or 0, p["ad"]))
            kalan_n = n[len(a):].strip() if n.startswith(a + " ") else None
            if kalan_n and not re.match(r"(ti|super|xtx|xt|gre|s)\b", kalan_n):   # 'rx 6600 8gb' -> 'rx 6600'
                adaylar.append((0, len(a), p["ad"]))
        return max(adaylar)[2] if adaylar else None

    def cpu_bul(self, metin):
        return self._parca(self.cpu, intel_core_ekle(metin or ""))

    def cpular_basliktan(self, baslik):
        """Başlıktaki tüm işlemcileri geçiş sırasına göre döndürür (uzun eşleşme kısayı örter)."""
        t = " " + _parca_normal(baslik) + " "
        bulunan = []   # [(bas, son, ad)]
        for ad, p in self.cpu:
            if not ad:
                continue
            for m in re.finditer(r"(?<!\S)" + re.escape(ad) + r"(?!\S)", t):
                b, s = m.start(), m.end()
                if any(not (s <= eb or b >= es) for eb, es, _ in bulunan):
                    continue
                bulunan.append((b, s, p["ad"]))
        bulunan.sort(key=lambda x: x[0])
        return list(dict.fromkeys(x[2] for x in bulunan))

    def gpu_aciklamadan(self, aciklama):
        """Açıklamadaki tek ekran kartını bulur (önce GPU:/Graphics: satırı, yoksa kart adı geçen satır)."""
        a = aciklama or ""
        for m in re.finditer(r"^(?:gpu|graphics(?: card)?|vga|video card)\s*[:\-–]\s*(.+)$", a, re.I | re.M):
            g = self.gpu_basliktan(m.group(1))
            if g:
                return g
        for satir in a.splitlines():
            if re.search(r"\b(rtx|gtx|rx|arc|radeon|geforce)\b", satir, re.I):
                g = self.gpu_basliktan(satir)
                if g:
                    return g
        return None


def baslik_ayir(baslik):
    """zWORMz kalıbı: 'RTX 3050 6GB | Cyberpunk 2077 - 1080p, 1440p - Low, Medium' -> (gpu kısmı, oyun kısmı)"""
    if "|" not in baslik:
        return None, None
    gpu, geri = baslik.split("|", 1)
    oyun = re.split(r"\s+[-–—]\s+|\s+\(|\s+\d{3,4}p\b|\s+4k\b", geri.strip(), maxsplit=1, flags=re.I)[0]
    oyun = re.sub(r"\s+(benchmark|test(ed)?|gameplay)\b.*$", "", oyun, flags=re.I)
    return gpu.strip(), oyun.strip(" -–—:")


# ------------------------------------------------------------------ YouTube Data API
YT_BEKLE = (3, 10)      # geçici YouTube hatasından sonra bekleme (sn); bu kadar yeniden deneme


def yt_gecici_mi(hata):
    """Sunucu tarafı (5xx) ya da bağlantı hatası mı? 4xx (kota doldu, anahtar yanlış) geçici değildir."""
    return not isinstance(hata, urllib.error.HTTPError) or hata.code >= 500


class YouTube:
    def __init__(self, anahtar):
        self.anahtar = anahtar
        self.birim = 0
        self.arama = 0      # search.list sayısı (her biri ARAMA_BIRIM)

    def _get(self, yol, **p):
        """Geçici sunucu hatası (5xx, bağlantı / zaman aşımı) YT_BEKLE saniyelerinde yeniden denenir (her deneme 1
        birim sayılır); 4xx (kota, anahtar) hemen yükselir."""
        p["key"] = self.anahtar
        for bekle in (*YT_BEKLE, None):
            self.birim += 1
            try:
                return _istek(YT + yol + "?" + urllib.parse.urlencode(p), zaman=60)
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                if bekle is None or not yt_gecici_mi(e):
                    raise
                time.sleep(bekle)

    def yuklemeler(self, kanal_id, en_fazla_sayfa=EN_FAZLA_SAYFA):
        """Kanalın yüklemeleri, yeniden eskiye 50'şer kimlik (sayfa başına 1 kota birimi). Gezen döngü
        yeterli video bulunca durursa sonraki sayfalar hiç istenmez. İlk sayfadan sonraki kalıcı sunucu hatasında
        kanal o sayfada biter (kalan sayfalar sonraki çalıştırmada); çalıştırma düşmez."""
        uploads = "UU" + kanal_id[2:]          # kanalın "yüklemeler" listesi
        token = None
        for no in range(en_fazla_sayfa):
            p = {"part": "contentDetails", "playlistId": uploads, "maxResults": 50}
            if token:
                p["pageToken"] = token
            try:
                r = self._get("playlistItems", **p)
            except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
                if not no or not yt_gecici_mi(e):
                    raise
                print(f"YouTube geçici hatası: {KANALLAR.get(kanal_id, kanal_id)} arşivi {no}. sayfada kesildi", flush=True)
                return
            yield [i["contentDetails"]["videoId"] for i in r.get("items", [])]
            token = r.get("nextPageToken")
            if not token:
                return

    def ara(self, kanal_id, sorgu, en_fazla=15):
        """Kanalda (kanal_id None ise bütün YouTube'da) sorguyla video arar (search.list, ARAMA_BIRIM kota birimi).
        Dönüş: video kimlikleri."""
        self.arama += 1
        self.birim += ARAMA_BIRIM - 1          # _get 1 birim sayar
        r = self._get("search", part="id", **({"channelId": kanal_id} if kanal_id else {}), q=sorgu, type="video",
                      maxResults=en_fazla, order="relevance")
        return [i["id"]["videoId"] for i in r.get("items", []) if (i.get("id") or {}).get("videoId")]

    def detaylar(self, ids):
        if not ids:
            return []
        r = self._get("videos", part="snippet,contentDetails", id=",".join(ids[:50]))
        return r.get("items", [])


# ------------------------------------------------------------------ Gemini
class Gemini:
    def __init__(self, anahtar, model=None, istek_hakki=GUNLUK_ISTEK, zincir=None, kontrolcular=(), model_hakki=None,
                 gunluk_sayac=None, dolu_kaydi=None, kaydet=None):
        """zincir verilirse okumalar yalnız bu modellerle yapılır (ilki ana model; yedek / hafif yok, model listesi
        sorulmaz). kontrolcular: örneklem kontrolü ve doğrulama modelleri. model_hakki: {model: bugün kalan istek}.
        gunluk_sayac: bütçenin {model: bugün giden istek} sözlüğü; her deneme (zaman aşımı, 503, 5xx dahil) anında
        buna da eklenir. dolu_kaydi: bütçenin {model: 429 geldiğinde sayaç} sözlüğü (o gün için dolu modeller).
        kaydet(): sayaç / dolu kaydı değişince bütçeyi diske yazar (iş süre sınırında kesilse de sayım kaybolmasın)."""
        self.anahtar = anahtar
        self._zincir = list(zincir) if zincir else None
        self.kontrolcular = list(kontrolcular)
        self.model_hakki = dict(model_hakki or {})
        self.model_istek = {}          # bu çalıştırmada modele giden istek
        self.gunluk_sayac = gunluk_sayac if gunluk_sayac is not None else {}
        self.dolu_kaydi = dolu_kaydi if dolu_kaydi is not None else {}
        self._kaydet = kaydet
        self.ardisik_503 = 0           # arka arkaya geçici hata (503 / 5xx / zaman aşımı); başarıda sıfırlanır
        if self._zincir:
            self.model, self.yedek, self.hafif = self._zincir[0], None, None
        else:
            liste, hafifler = self._modeller()
            self.model = model or os.environ.get("GEMINI_MODEL") or (liste[0] if liste else "gemini-flash-latest")
            self.yedek = next((m for m in liste if m != self.model), "gemini-flash-latest")
            # Üçüncü yedek: video anlamayı destekleyen en yeni kararlı Flash-Lite (ör. gemini-3.5-flash-lite); daha hafif
            # olduğu için yoğunlukta (503) çoğu zaman hâlâ cevap verir. Okuma doğruluğu yine sıra/tutarlılık kontrolünden geçer.
            self.hafif = os.environ.get("GEMINI_HAFIF_MODEL") or (hafifler[0] if hafifler else "gemini-flash-lite-latest")
        self.gunluk_dolu = set(self.dolu_kaydi)   # bugün günlük sınırı dolan modeller (önceki çalıştırmalar dahil)
        self.istek_hakki = istek_hakki   # bu çalıştırmada atılabilecek en fazla istek (günlük toplamdan kalan)
        self.gonderilen = 0   # bu çalıştırmada Gemini'ye gönderilen video saniyesi
        self.video_saniye = {}   # aynısı video başına (sure_dagit oyunlara dağıtır)
        self.sure = 0
        self.istek = 0        # bu çalıştırmada generateContent'e giden istek (hatalılar dahil)
        self.basarili = 0     # bunlardan cevap (HTTP 200) alınanlar
        self.son_model = None  # son cevabı veren model (ölçüme yazılır)
        self.son_kullanim = {}

    @property
    def zincir(self):
        """Deneme sırası: verilen zincir, yoksa ana model, yedek, hafif (Flash-Lite)."""
        if getattr(self, "_zincir", None):
            return list(self._zincir)
        return list(dict.fromkeys((self.model, self.yedek, self.hafif)))

    def model_kalan(self, model):
        """Modelin bugün kalan isteği (sınırı bilinmeyen model için sınırsız)."""
        if model in getattr(self, "gunluk_dolu", ()):
            return 0
        if model not in getattr(self, "model_hakki", {}):
            return float("inf")
        return self.model_hakki[model] - self.model_istek.get(model, 0)

    def _say(self, model, n=1):
        """Modele giden denemeyi bu çalıştırmanın ve günün sayacına yazar (Google her denemeyi sayar)."""
        self.model_istek = getattr(self, "model_istek", {})
        self.model_istek[model] = self.model_istek.get(model, 0) + n
        sayac = getattr(self, "gunluk_sayac", None)
        if sayac is not None:
            sayac[model] = sayac.get(model, 0) + n
        if getattr(self, "_kaydet", None):
            self._kaydet()

    def _dolu_isaretle(self, model):
        """Google 429 verdi: model o kota günü için dolu; 429 geldiği andaki günlük sayaç saklanır (raporda)."""
        self.gunluk_dolu.add(model)
        kayit = getattr(self, "dolu_kaydi", None)
        if kayit is not None and model not in kayit:
            sayac = getattr(self, "gunluk_sayac", None) or {}
            kayit[model] = sayac.get(model, self.model_istek.get(model, 0))
        if getattr(self, "_kaydet", None):
            self._kaydet()

    def _modeller(self):
        """Hesapta kullanılabilen modeller, en yeniden eskiye: (flash'lar, flash-lite'lar). tts/image/live/audio/
        önizleme (preview/exp) modelleri alınmaz; model adları Google'ın models listesinden gelir, uydurulmaz."""
        try:
            r = _istek(GEM + "models?pageSize=200", baslik={"x-goog-api-key": self.anahtar}, zaman=60)
        except urllib.error.URLError:
            return [], []
        return self.model_sec(r.get("models", []))

    @staticmethod
    def model_sec(modeller):
        flash, hafif = [], []
        for m in modeller:
            ad = m["name"].split("/")[-1]
            if ("generateContent" not in m.get("supportedGenerationMethods", []) or "flash" not in ad
                    or re.search(r"tts|image|live|audio|exp|preview|thinking|omni", ad)):
                continue
            v = re.search(r"gemini-(\d+(?:\.\d+)?)", ad)
            (hafif if "lite" in ad else flash).append((float(v.group(1)) if v else 0, "latest" not in ad, -len(ad), ad))
        return [a[3] for a in sorted(flash, reverse=True)], [a[3] for a in sorted(hafif, reverse=True)]

    def _sor(self, video_id, istem, bas=None, son=None, kesitler=None, yalniz_ana=False, modeller=None):
        """Videonun sadece istenen aralıklarını, 5 saniyede 1 kareyle gönderir. kesitler=[(bas, son), ...] verilirse
        hepsi TEK istekte gider (ücretsiz katmanda günlük istek sayısı çok az: model başına 20)."""
        def parca(b, s_):
            meta = {"fps": KARE_HIZI}
            if b is not None:
                meta["startOffset"] = f"{int(b)}s"
            if s_ is not None:
                meta["endOffset"] = f"{int(s_)}s"
            return {"fileData": {"fileUri": f"https://www.youtube.com/watch?v={video_id}"}, "videoMetadata": meta}
        videolar = [parca(b, s_) for b, s_ in kesitler] if kesitler else [parca(bas, son)]
        govde = {
            "contents": [{"parts": videolar + [{"text": istem}]}],
            "generationConfig": {"temperature": 0, "responseMimeType": "application/json",
                                 **({"mediaResolution": MEDYA_COZUNURLUK} if MEDYA_COZUNURLUK else {})},
        }
        # Geçici hatada (503 vb.) sıradaki modelle tekrar (ana -> yedek -> hafif), en fazla EN_FAZLA_DENEME deneme;
        # hepsi olmazsa GeciciHata: video "geçici" işaretlenir, pencere devre kesiciyle durur. Günlük sınırı dolan
        # Her deneme (zaman aşımı, 503, 5xx dahil) günlük sayaca anında yazılır: Google da hepsini sayar. 429 (Google
        # isteği reddetti) sayılmaz; model o gün için "dolu" işaretlenir ve diğer modele geçilir. Yalnız açıkça
        # dakikalık sınır (PerMinute) yazan 429 beklenip bir kez daha denenir; yine 429 gelirse o da gün için dolu.
        r, deneme, son_hata = None, 0, "bütün modellerin günlük sınırı doldu"
        while r is None:
            # yalniz_ana: hafif model okumasının doğrulaması; sadece ana model, geçici hatada tek deneme.
            # modeller: örneklem kontrolü / doğrulama modelleri (sırayla; geçici hatada sıradakine geçilir)
            aday = list(modeller) if modeller else ([self.model] if yalniz_ana else self.zincir)
            acik = [m for m in aday if m not in self.gunluk_dolu and self.model_kalan(m) > 0]
            if not acik:
                dolan = [m for m in aday if self.model_kalan(m) <= 0]
                raise LimitDoldu(f"{', '.join(dolan)} günlük sınırı ({', '.join(str(MODEL_GUNLUK.get(m, '?')) for m in dolan)}"
                                 " istek) doldu" if dolan else son_hata)
            if not modeller and self.istek >= self.istek_hakki:
                raise LimitDoldu(f"günlük toplam {GUNLUK_ISTEK} istek sınırı doldu")
            model = acik[deneme % len(acik)]
            self.istek += 1
            self._say(model)
            try:
                r = _istek(GEM + f"models/{model}:generateContent", govde,
                           baslik={"x-goog-api-key": self.anahtar}, zaman=900)
            except urllib.error.HTTPError as e:
                ayrinti = _hata_ayrintisi(e)
                print(f"   {model}: HTTP {e.code} — {ayrinti}", flush=True)
                if e.code == 429:
                    self._say(model, -1)          # reddedilen istek Google'ın günlük sayımına girmez
                    sade = ayrinti.lower().replace("_", "")
                    if "perminute" not in sade or model in getattr(self, "_dakika_429", set()):
                        self._dolu_isaretle(model)   # günlük sınır modele özel: bu model bugün atlanır
                        son_hata = ayrinti
                        continue
                    self._dakika_429 = getattr(self, "_dakika_429", set()) | {model}
                if e.code not in (429, 500, 502, 503, 504):
                    raise
                if e.code != 429:
                    self.ardisik_503 = getattr(self, "ardisik_503", 0) + 1
                deneme += 1
                if deneme >= (len(acik) if modeller else 1 if yalniz_ana else EN_FAZLA_DENEME):
                    if e.code == 429:
                        self._dolu_isaretle(model)
                        raise LimitDoldu(ayrinti) from e
                    raise GeciciHata(f"HTTP {e.code}, {deneme} denemede de olmadı: {ayrinti}"[:200]) from e
                m = re.search(r"tekrar dene: (\d+(?:\.\d+)?)s", ayrinti)
                bekle = min(120, int(float(m.group(1))) + 2) if m else 20
                print(f"   {bekle} sn bekleniyor...", flush=True)
                time.sleep(bekle)
            except (TimeoutError, urllib.error.URLError) as e:
                print(f"   {model}: {e}", flush=True)
                self.ardisik_503 = getattr(self, "ardisik_503", 0) + 1
                deneme += 1
                if deneme >= (len(acik) if modeller else 1 if yalniz_ana else EN_FAZLA_DENEME):
                    raise GeciciHata(f"{e}, {deneme} denemede de olmadı"[:200]) from e
                print("   20 sn bekleniyor...", flush=True)
                time.sleep(20)
        self.basarili += 1
        self.ardisik_503 = 0
        self.son_model = model
        self.son_kullanim = r.get("usageMetadata") or {} if isinstance(r, dict) else {}     # token sayıları
        time.sleep(ISTEK_ARASI)
        return cevap_coz(r)

    def bul_ve_oku(self, video_id, modeller=None, ek_istem="", mod=False):
        istem = (
            "This is a PC game benchmark video. Find every segment where the game is tested with a specific "
            "resolution and graphics preset (the video usually shows the settings menu or a text label before each "
            "test). For each segment give its start (\"bas\") and end (\"son\") as \"m:ss\" text exactly as on the player's "
            "clock (e.g. \"11:44\", never 1144 or a number of seconds), the resolution (e.g. 1080p, 1440p, 4K), the preset "
            "name exactly as shown (e.g. Low, Medium, High, Very High, Ultra), the anti-aliasing method if shown "
            "(e.g. TAA, FXAA, SMAA, DLAA, FSR Native AA), the upscaler and its mode if any "
            "(e.g. DLSS Quality, FSR Balanced, or none), whether frame generation is on, and whether DLSS 5 neural rendering is on (write 'DLSS 5' in the label if it is). Then read the FPS from "
            "the performance overlay (MSI Afterburner / RivaTuner) at 5 different moments inside the segment. "
            + (ek_istem or OYNANIS_ISTEM) + LOW1_ISTEM + (MOD_ISTEM if mod else "")
            + "Only report what you can actually read; use null otherwise. Never estimate or guess. "
            "If the video shows two or more GPUs side by side, set \"birden_fazla_gpu\": true.\n"
            'Answer ONLY with JSON: {"birden_fazla_gpu": false, "bolumler": [{"bolum": 0, "bas": "0:30", "son": "3:20", '
            '"etiket": "1080p Ultra DLSS Quality FG", ' + (MOD_ORNEK if mod else "") + '"okumalar": [' + self._ornek_okuma(ek_istem) + ']}]}'
        )
        c = self._sor(video_id, istem, modeller=modeller) if modeller else self._sor(video_id, istem)
        self._gonderildi(video_id, self.sure)
        return c

    @staticmethod
    def bolumler_cevaptan(cevap, sure, shader=False):
        """bul_ve_oku cevabındaki bölümleri, açıklamadan çıkarılmış gibi bölüm listesine çevirir. Zamanlar "m:ss" metnidir;
        sayı gelmişse saniyedir, ama videonun süresini aşıyorsa ve hepsi öyle okunabiliyorsa dakika-saniyedir
        (11:44 yerine 1144). Videonun sonundan sonra başlayan bölüm atılır."""
        def oku(x):
            """(değer, düz sayı mı)"""
            if isinstance(x, str) and ":" in x:
                return zaman_saniye(x), False
            return int(x), True
        bolumler, zamanlar = [], []
        for b in cevap.get("bolumler", []):
            try:
                zamanlar.append((oku(b["bas"]), oku(b["son"]) if b.get("son") else (sure, False)))
            except (KeyError, IndexError, TypeError, ValueError):
                zamanlar.append(None)
        sayilar = [x for z in zamanlar if z for x, duz in z if duz]
        dakikali = bool(sayilar) and max(sayilar) > sure + 5 and all(x % 100 < 60 for x in sayilar)
        for i, (b, z) in enumerate(zip(cevap.get("bolumler", []), zamanlar)):
            b["bolum"] = i
            if not z:
                bolumler.append(None)
                continue
            bas, son = (x // 100 * 60 + x % 100 if duz and dakikali else x for x, duz in z)
            if bas >= sure:
                bolumler.append(None)
                continue
            etiket = bolum_etiketi(str(b.get("etiket") or ""), shader)
            if etiket and etiket["ayar"] == "cok_yuksek":
                etiket["ayar"] = "ultra"   # emin değil; sıra kontrolü ve elle kontrol yakalar
            bolumler.append({"bas": bas, "son": son, "ad_ham": str(b.get("etiket"))[:60], **etiket}
                            if etiket else None)
        return bolumler

    @staticmethod
    def _ornek_okuma(ek_istem, etiket=""):
        """İstemdeki örnek okuma. Kendi okuma kuralı olan kanalda (ek_istem) oynanış ve AVG istenmez."""
        if ek_istem:
            return '{"t": 75, ' + etiket + '"fps": 61, "low1": 48}'
        return ('{"t": 75, "oynanis": true, ' + etiket + '"fps": 61, "avg": 64, "low1": 48}, '
                '{"t": 95, "oynanis": false, ' + etiket + '"fps": null, "avg": null, "low1": null}')

    def oku(self, video_id, bolumler, yalniz_ana=False, modeller=None, ek_istem="", anlar=5, etiket=False,
            mod=False):
        """Verilen bölümler (en fazla ISTEK_BASI_BOLUM) TEK istekte gönderilir: her bölüm ayrı bir video kesiti,
        sırası bölüm numarasıdır. Numaraların 0..n-1 olduğunu çağıran numaralar_tamam ile kontrol eder. Her anın oynanış
        olup olmadığı ve ekrandaki AVG de istenir (degerlendir oynanis=True); kanalın kendi kuralı (ek_istem) varsa istenmez.
        etiket: her anda ekrandaki ayar etiketi de okunur (çok oyunlu videolar). mod: ekranda görülen Minecraft modu da."""
        kesitler = [kesit(b) for b in bolumler]
        istem = (
            f"You are given {len(kesitler)} clips from the same PC game benchmark video, in order (clip 0 is the "
            "first). Each clip is one test segment. A performance overlay (MSI Afterburner / RivaTuner) shows the "
            f"current FPS on screen, often also '1% low'. For EACH clip, read the FPS shown in the overlay at {anlar} "
            "different moments spread across that clip (skip menus and loading screens). " + (ek_istem or OYNANIS_ISTEM)
            + (ETIKET_ISTEM if etiket else "") + LOW1_ISTEM + (MOD_ISTEM if mod else "")
            + "Only report numbers you can "
            "actually read; if the overlay is not readable, use null. Never estimate or guess. "
            f"Return exactly one entry per clip, with \"bolum\" numbered 0 to {len(kesitler) - 1} in clip order, "
            "even if nothing is readable in that clip (then give an empty \"okumalar\" list). "
            "If two or more GPUs are shown side by side, set \"birden_fazla_gpu\": true.\n"
            'Answer ONLY with JSON: {"birden_fazla_gpu": false, "bolumler": [{"bolum": 0, ' + (MOD_ORNEK if mod else "") + '"okumalar": ['
            + self._ornek_okuma(ek_istem, '"genislik": 100, "etiket": "<label or null>", ' if etiket else "") + ']}]}'
        )
        c = (self._sor(video_id, istem, kesitler=kesitler, yalniz_ana=yalniz_ana, modeller=modeller) if modeller
             else self._sor(video_id, istem, kesitler=kesitler, yalniz_ana=yalniz_ana))
        self._gonderildi(video_id, sum(s_ - b for b, s_ in kesitler))
        return {"birden_fazla_gpu": bool(c.get("birden_fazla_gpu")), "bolumler": c.get("bolumler") or []}

    def cpu_oku(self, video_id, bolumler, cpular, yalniz_ana=False, modeller=None):
        """Yan yana CPU karşılaştırma bölümlerini TEK istekte okur; her panelin işlemci adı ve FPS okumaları."""
        kesitler = [kesit(b) for b in bolumler]
        adaylar = ", ".join(cpular)
        istem = (
            f"You are given {len(kesitler)} clips from a side-by-side PC CPU benchmark video, in order (clip 0 is the "
            "first). Each clip tests one game on multiple CPUs side by side with the same graphics card. "
            f"The CPUs compared in this video are: {adaylar}. "
            "For EACH clip and EACH CPU panel on screen, identify the CPU label matching one of the given CPUs and "
            "read the FPS shown in its performance overlay (MSI Afterburner / RivaTuner) at 5 different moments "
            "spread across that clip (skip menus and loading screens). " + LOW1_ISTEM
            + "Only report numbers you can actually read; if unreadable, use null. Never estimate or guess. "
            f"Return exactly one entry per clip, with \"bolum\" numbered 0 to {len(kesitler) - 1} in clip order.\n"
            'Answer ONLY with JSON: {"bolumler": [{"bolum": 0, "paneller": [{"cpu": "' + cpular[0] + '", '
            '"okumalar": [{"t": 45, "fps": 112, "low1": 84}]}]}]}'
        )
        c = (self._sor(video_id, istem, kesitler=kesitler, yalniz_ana=yalniz_ana, modeller=modeller) if modeller
             else self._sor(video_id, istem, kesitler=kesitler, yalniz_ana=yalniz_ana))
        self._gonderildi(video_id, sum(s_ - b for b, s_ in kesitler))
        return {"bolumler": c.get("bolumler") or []}

    def _gonderildi(self, video_id, saniye):
        self.gonderilen += saniye
        d = self.__dict__.setdefault("video_saniye", {})
        d[video_id] = d.get(video_id, 0) + saniye


def _hata_ayrintisi(e):
    """Google'ın hata cevabından hangi sınırın dolduğunu çıkarır (ör. 'GenerateRequestsPerDay..., limit 250')."""
    try:
        govde = json.loads(e.read().decode("utf-8"))
    except Exception:  # noqa: BLE001
        return str(e)
    hata = govde.get("error", {})
    parcalar = []
    for d in hata.get("details", []):
        for v in d.get("violations", []):
            parcalar.append(f"{v.get('quotaMetric', '')} / {v.get('quotaId', '')} (limit {v.get('quotaValue', '?')})")
        if d.get("retryDelay"):
            parcalar.append(f"tekrar dene: {d['retryDelay']}")
    return "; ".join(parcalar) or hata.get("message", str(e))[:300]


class LimitDoldu(Exception):
    """Gemini 429'u beklemeye rağmen sürdü: günlük/dakikalık ücretsiz sınır dolmuş olabilir."""


class GeminiHatasi(Exception):
    """Gemini'den kullanılabilir cevap alınamadı (meşgul, boş ya da beklenmedik cevap). Video başarısız sayılır."""


class GeciciHata(GeminiHatasi):
    """Sunucu yoğunluğu (5xx), zaman aşımı veya ağ hatası; videonun kendi suçu sayılmaz."""


def cevap_coz(r):
    """generateContent cevabındaki JSON nesnesi. Boş (aday yok, metin yok; ör. güvenlik engeli, MAX_TOKENS) ya da
    beklenmedik (JSON değil, "bolumler" liste değil) cevapta GeminiHatasi; bölüm listesindeki sözlük olmayan
    öğeler atılır."""
    if not isinstance(r, dict):
        raise GeminiHatasi("Gemini'den cevap gelmedi")
    neden = []
    geri = r.get("promptFeedback")
    if isinstance(geri, dict) and geri.get("blockReason"):
        neden.append(f"engel: {geri['blockReason']}")
    metin = ""
    for c in r.get("candidates") or []:
        if not isinstance(c, dict):
            continue
        if c.get("finishReason") not in (None, "STOP"):
            neden.append(f"bitiş: {c['finishReason']}")
        icerik = c.get("content")
        for p in (icerik.get("parts") or []) if isinstance(icerik, dict) else []:
            if isinstance(p, dict) and isinstance(p.get("text"), str):
                metin += p["text"]
    ek = f" ({', '.join(neden)})" if neden else ""
    bulunan = re.search(r"\{.*\}", metin, re.S)
    if not bulunan:
        raise GeminiHatasi(f"Gemini boş cevap döndürdü{ek}")
    try:
        c = json.loads(bulunan.group(0))
    except ValueError:
        raise GeminiHatasi(f"Gemini'nin cevabı geçerli JSON değil{ek}") from None
    bolumler = c.get("bolumler", [])
    if not isinstance(bolumler, list):
        raise GeminiHatasi(f"beklenmedik cevap: \"bolumler\" liste değil{ek}")
    c["bolumler"] = [b for b in bolumler if isinstance(b, dict)]
    return c


# ------------------------------------------------------------------ doğrulama
def oynanis_anlari(okumalar):
    """Oynanış anlarındaki okumalar, zaman sırasıyla. "oynanis" alanı hiç yazılmamışsa oynanış sayılır (kesit menüden
    sonra başlıyor); false ya da null yazılmışsa sayılmaz."""
    okumalar = [o for o in okumalar if isinstance(o, dict) and o.get("oynanis", True) is True]
    zamanli = all(isinstance(o.get("t"), (int, float)) for o in okumalar)
    return sorted(okumalar, key=lambda o: o["t"]) if zamanli else okumalar


def son_avg(okumalar):
    """Ekrandaki AVG'nin kesitin sonundaki değeri ya da None. Yalnız ilk yarıda okunmuşsa sayılmaz: bölüm başında
    oturmamış oluyor (GTX 1060 CS2: 301, sonra 253-266)."""
    son = [o.get("avg") for o in okumalar][len(okumalar) // 2:]
    return next((round(float(a), 1) for a in reversed(son)
                 if isinstance(a, (int, float)) and not isinstance(a, bool) and 1 <= a <= 1000), None)


def degerlendir(okumalar, kirp=False, oynanis=False):
    """5 (Lite: 7) andaki okumalardan ortanca FPS, yayılım ve durum. kirp: en az 2 * KIRPMA + 3 okuma varsa her
    uçtan KIRPMA değer atılır (tek bir yanlış okunmuş kare yayılımı bozmasın); "okuma" okunan toplam andır.
    oynanis: menü anları atılır; ekranda AVG varsa ve ortancayla uyuşuyorsa FPS odur ("avg", ortanca "anlik"te),
    uyuşmuyorsa "kontrol"; AVG yoksa okumalar AVGSIZ_YAYILIM içinde tutarlı olmalıdır."""
    okumalar = [o for o in okumalar if isinstance(o, dict)]   # bozuk cevap bütün çalıştırmayı durdurmasın
    okumalar = oynanis_anlari(okumalar) if oynanis else okumalar
    fps =[float(o["fps"]) for o in okumalar if isinstance(o.get("fps"), (int, float)) and 1 <= o["fps"] <= 1000]
    low = [float(o["low1"]) for o in okumalar if isinstance(o.get("low1"), (int, float)) and 1 <= o["low1"] <= 1000]
    if len(fps) < 3:
        return None
    okunan = len(fps)
    if kirp and len(fps) >= 2 * KIRPMA + 3:
        fps = sorted(fps)[KIRPMA:-KIRPMA]
        if len(low) >= 2 * KIRPMA + 3:
            low = sorted(low)[KIRPMA:-KIRPMA]
    ort = statistics.median(fps)
    yayilim = (max(fps) - min(fps)) / ort if ort else 9
    d = {"fps": round(ort, 1), "low1": round(statistics.median(low), 1) if len(low) >= 3 else None,
         "okuma": okunan, "yayilim": round(yayilim, 2),
         "durum": "otomatik" if yayilim <= (AVGSIZ_YAYILIM if oynanis else 0.25) else "kontrol"}
    if MEDYA_COZUNURLUK == MEDYA_YUKSEK:
        d["medya"] = "yuksek"
    if not oynanis:
        sorun = low1_sorunu(d["fps"], d["low1"])
    else:
        avg = son_avg(okumalar)
        sorun = low1_sorunu(d["fps"], d["low1"], avg or d["fps"])
        d["yontem"] = OKUMA_YONTEMI
        if avg:
            uyusuyor = abs(avg - ort) <= AVG_FARK * avg
            d.update(avg=avg, durum="otomatik" if uyusuyor else "kontrol")
            if uyusuyor:
                d.update(fps=avg, anlik=round(ort, 1))
            else:
                not_ekle(d, f"ekrandaki AVG {avg:g}, anlık okumalar {ort:g}")
    if sorun:
        d["low1"] = None
        not_ekle(d, sorun)
    return d


def low1_sorunu(fps, low1, avg=None):
    """low1 FPS'ten büyükse, FPS'in LOW1_ALT_ORAN'ından küçükse (ör. 0.1% low okunmuş) ya da avg verilmişse ona çok
    yakınsa (LOW1_UST_ORAN; ör. AVG satırı okunmuş) neden; değilse None."""
    if low1 is None or not fps:
        return None
    if low1 > fps or low1 < fps * LOW1_ALT_ORAN or (avg and low1 >= avg * LOW1_UST_ORAN):
        return f"low1 şüpheli ({low1:g}, FPS {avg or fps:g}), kaydedilmedi"
    return None


def okuma_yaz(k, d):
    """Kaydın değerlerini yeni okumanınkiyle (degerlendir) değiştirir. Çelişki doğrulaması yalnız değer aynı kaldıysa
    (%HAFIF_FARK içinde) yeni okumaya geçer."""
    ayni = d.get("fps") and k.get("fps") and abs(d["fps"] - k["fps"]) <= HAFIF_FARK * k["fps"]
    for a in ("avg", "anlik", "yontem", "medya") + (() if ayni and k.get("celiski") == "dogrulandi" else ("celiski",)):
        k.pop(a, None)
    k.update({a: d.get(a) for a in ("fps", "low1", "okuma", "yayilim", "durum")},
             **{a: d[a] for a in ("avg", "anlik", "yontem", "medya") if a in d})


SIRA = {"dusuk": 0, "orta": 1, "yuksek": 2, "ultra": 3}


def not_ekle(k, metin):
    """Ölçümün notuna ekler (aynısı varsa tekrar yazmaz)."""
    eski = [n for n in (k.get("not") or "").split("; ") if n]
    if metin not in eski:
        k["not"] = "; ".join(eski + [metin])


KILIT_DEGERLERI = (30, 60, 120, 144)   # yaygın FPS kilitleri (V-Sync / oyun içi sınır)
KILIT_YAKINLIK = 1                     # bu kadar FPS yakınındaki okuma o kilide takılmış sayılır


def kismi_kilit_isaretle(kayitlar):
    """Aynı video + oyun + çözünürlük + ölçekleme içinde en az 2 ayarın okuması aynı yaygın kilit değerinin (30 / 60 / 120 /
    144) KILIT_YAKINLIK FPS yakınındaysa bu okumalar kilide takılmış sayılır: "sinirli" (k'ya girmez). Örnek: Detroit
    RTX 3050 Laptop Düşük / Orta / Yüksek 59, Ultra 45 (2026-12-17). Dönüş: yeni işaretlenen kayıt sayısı."""
    gruplar, sayi = {}, 0
    for k in kayitlar:
        if k.get("tur") == "cpu" or not isinstance(k.get("fps"), (int, float)):
            continue
        gruplar.setdefault((k["video"], k.get("oyun_id"), k.get("cozunurluk"), k.get("olcekleme"), k.get("fg"),
                            k.get("dlss5", False), k.get("performans_modu", False)), []).append(k)
    for g in gruplar.values():
        for kilit in KILIT_DEGERLERI:
            yakin = [k for k in g if abs(k["fps"] - kilit) <= KILIT_YAKINLIK]
            if len({k.get("ayar") for k in yakin}) >= 2:
                for k in yakin:
                    if not k.get("sinirli"):
                        k["sinirli"] = True
                        not_ekle(k, f"FPS kilidi ~{kilit}")
                        sayi += 1
    return sayi


def sira_kontrol(kayitlar):
    """Aynı video + oyun + çözünürlük + ölçekleme içinde Düşük ≥ Orta ≥ Yüksek ≥ Ultra (±%5) olmalı."""
    gruplar = {}
    for k in kayitlar:
        if k.get("tur") == "cpu":
            continue
        gruplar.setdefault((k["video"], k.get("oyun_id"), k["cozunurluk"], k["olcekleme"], k["fg"], k.get("dlss5", False),
                            k.get("performans_modu", False)), []).append(k)
    for g in gruplar.values():
        g.sort(key=lambda k: SIRA[k["ayar"]])
        for a, b in zip(g, g[1:]):
            if a["ayar"] != b["ayar"] and b["fps"] > a["fps"] * 1.05:
                a["durum"] = b["durum"] = "kontrol"
                not_ekle(a, "ayar sırası tutarsız")
                not_ekle(b, "ayar sırası tutarsız")
        if len(g) >= 3 and max(k["fps"] for k in g) - min(k["fps"] for k in g) <= 1:
            for k in g:   # bütün ayarlarda aynı FPS: oyun FPS sınırına takılı
                k["sinirli"] = True
    kismi_kilit_isaretle(kayitlar)


def tekillestir(kayitlar):
    """Aynı videoda aynı ayar birden fazla ölçüldüyse (sadece kenar yumuşatma ya da sahne farklı) biri kalır:
    önce oyunun varsayılanı (TAA ya da AA yazmıyor), yoksa DLAA / Native AA, en son FXAA / SMAA (KENAR_SIRA).
    Aynı sınıfta birden fazlaysa en yüksek FPS'li. "kenar" alanı olmayan eski kayıtlar varsayılan sayılır."""
    def sira(k):
        return KENAR_SIRA.get(k.get("kenar", "varsayilan"), 0), -k["fps"]
    en = {}
    for k in kayitlar:
        if k.get("tur") == "cpu":
            a = ("cpu", k["video"], k["bas"], k.get("oyun_id"), k.get("cpu"), k["cozunurluk"], k["ayar"],
                 k["olcekleme"], k.get("olcekleyici"), k["fg"], k["rt"], k.get("dlss5", False))
        else:
            a = (k["video"], k.get("oyun_id"), k["cozunurluk"], k["ayar"], k["olcekleme"], k.get("olcekleyici"),
                 k["fg"], k["rt"], k.get("dlss5", False), k.get("performans_modu", False))
        if a not in en or sira(k) < sira(en[a]):
            en[a] = k
    return sorted(en.values(), key=lambda k: (k["video"], k["bas"], k.get("cpu") or ""))


# ------------------------------------------------------------------ ana akış
def _bolum_no(x):
    """Gemini'nin yazdığı bölüm numarası: tam sayı ya da rakamlardan oluşan metin; başka her şey hata."""
    if isinstance(x, bool):
        raise ValueError(x)
    if isinstance(x, int):
        return x
    if isinstance(x, str) and x.strip().isdigit():
        return int(x)
    raise ValueError(x)


def numaralar_tamam(cevap, n):
    """Cevapta her kesit için tam bir kayıt olmalı: bölüm numaraları (sırası önemsiz) tam olarak 0..n-1.
    Değilse (eksik, fazla, tekrar, 1'den başlayan) okumalar yanlış bölüme yazılabilir."""
    try:
        return sorted(_bolum_no(b["bolum"]) for b in cevap.get("bolumler") or []) == list(range(n))
    except (KeyError, TypeError, ValueError, AttributeError):
        return False


def _numaralar(cevap):
    try:
        return [b.get("bolum") for b in cevap.get("bolumler") or []]
    except AttributeError:
        return "?"


def _laptop_kartlari(metin, tablo):
    """Metinde geçen tablo kartları (numarayla: "Rtx 3050 4GB Laptop", "(5050) System Specs")."""
    return [k for k in tablo if re.search(rf"(?<!\d){k}(?!\d)", metin or "")]


def laptop_bolum_kartlari(aciklama, tablo):
    """{bölüm başlangıcı (sn): kart anahtarı}: tek kart anan satır (başlık satırı ya da "(5050) System Specs"
    bölümü) sonraki zaman damgalı bölümlerin kartıdır; iki kart anan satır belirsizdir (kart sıfırlanır)."""
    sonuc, kart = {}, None
    for satir in (aciklama or "").splitlines():
        ks = _laptop_kartlari(satir, tablo)
        if ks:
            kart = ks[0] if len(ks) == 1 else None
        t = bolum_satirlari(satir)
        if t and kart:
            sonuc[t[0][0]] = kart
    return sonuc


def grup_karti(g, p):
    """İsteğin (bölüm grubunun) kartı: laptop kanalında bölümün kartı, değilse videonun kartı."""
    return (g[0].get("gpu") if g else None) or p.get("gpu")


# ------------------------------------------------------------------ çok oyunlu videolar ("bir kart, 20 oyun")
COK_OYUN_EN_AZ = 3      # bölüm adlarında en az bu kadar farklı oyun varsa video çok oyunludur
OKUNDU = "okundu"
# Kartın normal bilgisayardaki 1080p FPS'ini göstermeyen videolar: karşılaştırma, harici kart, bulut, sürücü kare üretimi,
# VR ve konusu ölçekleme / kare üretimi olanlar ("FSR 4.1 on the RX 6600"; "|" sonrası yalnız içindekiler listesidir)
COK_OYUNLU_DISI = re.compile(r"\b(?:vs|versus|e-?gpu|(?:gpu|ex) dock|oculink|geforce now|cloud gaming|afmf ?\d?|fluid motion"
                             r"|lossless scaling|sli|crossfire|dual gpu|vr|linux|steam ?os|bazzite)\b|^[^|]*\b(?:fsr|dlss|xess|frame gen\w*)", re.I)
# Etikette (ve bölüm adında oyundan sonra) geçebilecek sözcükler. Başka bir sözcük varsa ayar bilinmiyor sayılır.
ETIKET_SOZCUK = set("1080p very high vhigh v ultra epic max maximum extreme insane cinematic medium med original normal low lowest "
                    "setting settings preset quality detail details graphics native res resolution render scale rs 100 "
                    "taa fxaa smaa dlaa aa no off dx dx11 dx12 directx 11 12 vulkan".split())
BOLUM_SOZCUK = {"conclusion", "gameplay"}       # bölüm adında oyunun yanında geçebilir ("Conclusion & Dota 2")
BOLUM_ANLATIM = r"(?:rest of the |final )?conclusion|intro|final"
# zWORMz'un listedeki addan başka yazdığı oyunlar
BOLUM_ADI_DUZELT = ((r"\brainbow (?:6|six) siege(?: x)?\b", "Rainbow Six Siege"), (r"\bcod(?=:? warzone)", "Call of Duty"),
                    (r"\bday z\b", "DayZ"))
OZELLIK_SATIRI = re.compile(r"^[^\w(#]*(?:(?:gpu|graphics(?: card)?)\s*[:\-–]\s*)?(?=(?:amd|nvidia|intel|geforce|radeon|rtx|gtx|rx)\b)",
                            re.I)


def ekran_etiketi(metin):
    """Ekrandaki ayar etiketi ("1080p Ultra") -> (bolum_etiketi alanları, None); kullanılamıyorsa (None, neden).
    Kurallar bölüm adındakilerle aynı (kalibrasyona_yarar); ek olarak tanınmayan sözcük ve ikinci ön ayar reddedilir."""
    m = re.sub(r"\bextr\b", "extreme", re.sub(r"\b1920\s*[x×]\s*1080\b", "1080p", _kucuk(metin)))
    if set(re.findall(r"\b(\d{3,4})p\b", m)) != {"1080"} or re.search(r"\b(?:4k|\d{3,4}\s*[x×]\s*\d{3,4})\b", m):
        return None, "1080p değil"
    e = bolum_etiketi(m)
    if not e:
        return None, "ön ayar tanınmadı"
    if not kalibrasyona_yarar(e):
        return None, "ölçekleme, kare üretimi, RT ya da değiştirilmiş ayar"
    if set(normal(m).split()) - ETIKET_SOZCUK:
        return None, "etikette tanınmayan sözcük"
    tek = re.sub(AYAR[0][0], " ", m)
    ayarlar = {a for r, a in AYAR if re.search(r, tek)} | ({"cok_yuksek"} if tek != m else set())
    if len(ayarlar) > 1:
        return None, "karışık ayar"
    return {**e, "ayar": "ultra" if e["ayar"] == "cok_yuksek" else e["ayar"]}, None


def _logosuz(etiket, bolum_adi):
    """Etiketin başındaki logo yazısı bölümün kendi oyununun adıysa atılır: "PUBG 1080p High" -> "1080p High"."""
    m = re.match(r"(.*?)\b(?:1080p|1920\s*[x×]\s*1080)\b", _kucuk(etiket), re.S)
    on = normal(m.group(1)).split() if m else []
    return _kucuk(etiket)[m.end(1):] if on and bolum_adi and set(on) <= set(normal(bolum_adi).split()) else etiket


def etiketli_okuma(okumalar, ad_ayar=None, bolum_adi=None):
    """Her anında "etiket" de okunan bölüm: (etiket alanları, etiketli okumalar, etiket yazısı) ya da (None, [], neden).
    Oyunun küçük pencerede gösterildiği ("genislik" < TAM_GENISLIK ya da yok: FPS yazısı çok küçük, Lite uyduruyor) ve
    etiketi okunamayan an sayılmaz; en az 3 an gerekir ve hepsi aynı ayarı göstermelidir (bölümün ortasında ölçekleme
    açılmış olabilir). ad_ayar: bölüm adında yazan ön ayar ("Counter Strike 2 (Low)"); etiket başkasını gösteriyorsa okunmaz."""
    okumalar = [o for o in okumalar if isinstance(o, dict) and isinstance(o.get("fps"), (int, float))
                and isinstance(o.get("etiket"), str) and o["etiket"].strip()]
    tam = [o for o in okumalar if isinstance(o.get("genislik"), (int, float)) and o["genislik"] >= TAM_GENISLIK]
    if len(okumalar) >= 3 > len(tam):
        return None, [], "oyun küçük pencerede"
    okumalar = tam
    if len(okumalar) < 3:
        return None, [], "etiket okunamadı"
    sonuc = [ekran_etiketi(_logosuz(o["etiket"], bolum_adi)) for o in okumalar]
    if len({(e["ayar"], e["kenar"]) if e else neden for e, neden in sonuc}) > 1:
        return None, [], "etiket bölüm içinde değişiyor"
    e, neden = sonuc[0]
    if e and ad_ayar and e["ayar"] != ad_ayar:
        return None, [], "etiket bölüm adıyla çelişiyor"
    return (e, okumalar, okumalar[0]["etiket"].strip()[:60]) if e else (None, [], neden)


def bolum_adindaki_oyun(ad, esl, yayin=None, gpu=None):
    """Çok oyunlu videonun bölüm adı -> (oyun kimliği, okunmama nedeni, etiket alanları). Oyun yoksa (None, None, None).
    Etiket alanları adda çözünürlük ve ön ayar yazıyorsa ordan; yazmıyorsa "etiket_oku" (ekrandan okunacak). Adın oyun dışındaki her sözcüğü bilinmelidir:
    "God Of War Ragnarok" listedeki "God of War", "Valheim VR" de "Valheim" değildir."""
    for desen, yeni in BOLUM_ADI_DUZELT:
        ad = re.sub(desen, yeni, ad, flags=re.I)
    ad = re.sub(rf"^\s*(?:{BOLUM_ANLATIM})\s*[&+]\s*|\s*[&+]\s*(?:{BOLUM_ANLATIM})\s*$", "", ad, flags=re.I)
    oyun_id = esl.oyun_basliktan(ad, yayin)
    if not oyun_id:
        return None, None, None
    if len({esl.oyun_basliktan(x, yayin) for x in re.split(r"\s*[&+/]\s*", ad)} - {None, oyun_id}):
        return oyun_id, "bölümde birden fazla oyun", None
    if oyun_id in MINECRAFT_JAVA or oyun_id == -10:
        return oyun_id, "Minecraft sürümü / shader belirsiz", None
    if oyun_id in (GTA5_ENHANCED, GTA5_LEGACY):
        oyun_id, surum_nedeni = gta5_surumu(ad, None, yayin, gpu)
        if not surum_nedeni:
            return oyun_id, SURUM_BELIRSIZ, None
    kendi = {x for t in (*esl.tam.get(oyun_id, ()), *(GTA5_ADLARI if oyun_id in (GTA5_ENHANCED, GTA5_LEGACY) else ()))
             for x in t.split()}
    kendi |= {ROMA.get(x, x) for x in kendi} | {str(n) for n in EK_NUMARA.get(oyun_id, ())} | BOLUM_SOZCUK
    ek = [x for x in normal(ad).split() if x not in kendi]
    if ek and any(re.fullmatch(r"\d{3,4}p|4k", x) for x in ek):
        etiket, neden = ekran_etiketi(" ".join(ek))
        if etiket or neden == "1080p değil":
            return oyun_id, neden, etiket
    if set(ek) - ETIKET_SOZCUK:
        return oyun_id, "bölüm adında başka oyun, mod ya da teknik", None
    ad_ayar = next((a for r, a in AYAR if re.search(r, " ".join(ek))), None)
    return oyun_id, None, {"ayar": None, "etiket_oku": True, "ad_ayar": "ultra" if ad_ayar == "cok_yuksek" else ad_ayar}


def _kartlar(metin, esl):
    """Metindeki farklı ekran kartları (bellek sürümleri tek karttır): [parcalar.json adı]. Listede olmayan bir kart da
    geçiyorsa sona None eklenir."""
    t = re.sub(r"\bcore ultra \d \w+|\b(?:ryzen|core)\b[^\n|,(]*?\b\w*\d{3,5}\w*", " ", metin, flags=re.I)   # işlemciler
    t = re.sub(r"(?<=\d)(ti|xtx|xt|super)\b", r" \1", t, flags=re.I)                                        # "5070Ti"
    bulunan = []
    while True:
        kart = esl.gpu_basliktan(t)
        if not kart:
            break
        bulunan.append(kart)
        ad = re.sub(r"\b(?:laptop|\d+ ?gb)\b", " ", _parca_normal(kart)).split()
        t2 = re.sub(r"(?<![a-z0-9])" + r"[^a-z0-9]+".join(map(re.escape, ad)) + r"(?![a-z0-9])", " ", _kucuk(t))
        if t2 == _kucuk(t):
            break
        t = t2
    if re.search(r"\b(?:rtx|gtx|rx|gt|hd) ?\d{3,4}\b", t, re.I):
        bulunan.append(None)
    return bulunan


def cok_oyunlu_kart(baslik, aciklama, esl):
    """(kart, watt) — kart başlıktan, başlıkta yoksa açıklamanın özellik satırından ("◾️ Nvidia GeForce RTX 3050 4GB Laptop
    GPU - up to 95W"). Birden fazla kart varsa ya da ikisi çelişiyorsa (None, None). Bellek ve laptop bilgisi özellik
    satırından tamamlanır; watt yalnız orada yazıyorsa dolu."""
    satirlar = [x for x in (aciklama or "").splitlines()
                if (OZELLIK_SATIRI.match(x) or re.match(r"^\W*compared to\b", x, re.I)) and "http" not in x
                and not any(r.match(x) for r in BOLUM_RE) and not re.search(r"\bplaylist\b", x, re.I)]
    satirda = [(k, x) for x in satirlar for k in _kartlar(x, esl)]
    baslikta = _kartlar(baslik, esl)

    def taban(kart):
        return re.sub(r"\s*\b(?:laptop|\d+ ?gb)\b", "", _parca_normal(kart or "?"))
    if len({taban(k) for k in baslikta + [k for k, _ in satirda]}) != 1 or None in baslikta or None in dict(satirda):
        return None, None
    adaylar = [k for k, _ in satirda] + baslikta
    laptop = [k for k in adaylar if "Laptop" in k]
    kart = (laptop or adaylar)[0]
    watt = next((int(m.group(1)) for k, x in satirda for m in [re.search(r"\b(\d{2,3}) ?W\b", x)] if m and "Laptop" in k), None)
    return kart, watt


def _uyumlu(gpu, cpu, esl):
    """Laptop kartı ya da dahili grafik bu işlemciyle aynı bilgisayarda olabilir mi (ör. Radeon 780M + Ryzen 7 9800X3D
    olamaz). Masaüstü kartı her işlemciyle olur (mini bilgisayarlar)."""
    g, c = (next((p for _, p in liste if p["ad"] == ad), {}) for liste, ad in ((esl.gpu, gpu), (esl.cpu, cpu)))
    if g.get("dahili"):
        intel = "Intel" in cpu
        return intel == bool(re.match(r"(?:Intel|Arc|Iris|U?HD)\b", gpu)) and bool(intel or c.get("laptop") or cpu.endswith("G"))
    return bool(c.get("laptop")) or not g.get("laptop")


def cok_oyunlu_islemci(baslik, aciklama, gpu, esl):
    """(işlemci, ham metin, RAM): başlıktaki tek işlemci, yoksa "CPU: ..." satırı, yoksa özellik satırlarındaki tek
    işlemci. Kanalın varsayılan masaüstü işlemcisi yazılmaz: bu videoların çoğu laptop ya da mini bilgisayardır.
    Açıklamadaki işlemci kartla aynı bilgisayarda olamazsa başka bir bilgisayar anlatılıyordur: işlemci ve RAM boş."""
    cpu, ham = _aciklama_islemcisi(aciklama, esl)
    ram, yabanci = ram_bul(aciklama), bool(cpu and gpu and not _uyumlu(gpu, cpu, esl))
    if yabanci:
        cpu, ham, ram = None, "", None
    baslikta = esl.cpular_basliktan(baslik)
    if len(baslikta) == 1 and baslikta[0] != cpu and (not gpu or _uyumlu(gpu, baslikta[0], esl)):
        cpu = ham = baslikta[0]
    return cpu, ham, ram


def _aciklama_islemcisi(aciklama, esl):
    ham = sistem_bilgisi(aciklama)[0]
    if ham and esl.cpu_bul(ham):
        return esl.cpu_bul(ham), ham
    satirlar = [x for x in (aciklama or "").splitlines() if OZELLIK_SATIRI.match(x) and re.search(r"\b(?:ryzen|intel core|core ultra)\b", x, re.I)]
    bulunan = {c for x in satirlar for c in [esl.cpu_bul(re.sub(r"\b(i[3579]) (?=\d{4,5})", r"\1-", x))] if c}
    if not ham and len(satirlar) == 1:      # listede olmayan işlemci ("◽️ Intel Core 7 230H"): adı cpu_ham'a
        ham = satirlar[0][re.search(r"\w", satirlar[0]).start():].strip()[:60]
    return (bulunan.pop() if len(bulunan) == 1 else None), ham or ""


def cok_oyunlu_bolumler(v, esl, gpu=None):
    """Adında listedeki bir oyun geçen bölümler: [(bölüm, okunmama nedeni ya da None)]. Çözünürlüğü ve ayarı adında
    yazmayan bölüm "etiket_oku" işaretlidir (ekrandan okunacak)."""
    sn, sure = v["snippet"], sure_saniye(v["contentDetails"]["duration"])
    satirlar = bolum_satirlari(sn.get("description"))
    baslik_coz = {c for r, c in COZ if re.search(r, sn["title"].lower())}
    sonuc = []
    for i, (bas, ad) in enumerate(satirlar):
        son = satirlar[i + 1][0] if i + 1 < len(satirlar) else sure
        oyun_id, neden, etiket = bolum_adindaki_oyun(ad, esl, sn.get("publishedAt"), gpu)
        if not oyun_id:
            continue
        if not neden and son - bas < EN_KISA_BOLUM:
            neden = f"{EN_KISA_BOLUM} saniyeden kısa"
        if not neden and etiket.get("etiket_oku") and baslik_coz and 1080 not in baslik_coz:
            neden = "1080p değil"
        sonuc.append(({"bas": bas, "son": son, "ad_ham": ad, "oyun_id": oyun_id, **(etiket or {})}, neden))
    return sonuc


def cok_oyunlu_mu(bolumler):
    return len({b["oyun_id"] for b, _ in bolumler}) >= COK_OYUN_EN_AZ


def cok_oyunlu_plan(v, kanal_id, esl, olculen, depo):
    """Çok oyunlu videonun planı; video çok oyunlu değilse None. "planlar": oyun başına bir okuma planı (video_plani
    biçiminde, "kismi": video okununca bitmiş sayılmaz). depo: bakılmış bölümler (COK_OYUNLU). durum video_plani'ndaki gibi:
    bütün bölümler bakılmışsa "bitti", kart bulunamadıysa "atla"."""
    vid, sn = v["id"], v["snippet"]
    aciklama = sn.get("description")
    gpu, watt = cok_oyunlu_kart(sn["title"], aciklama, esl)
    bolumler = cok_oyunlu_bolumler(v, esl, gpu)
    if not cok_oyunlu_mu(bolumler):
        return None
    cpu, cpu_ham, ram = cok_oyunlu_islemci(sn["title"], aciklama, gpu, esl)
    uygun = [b for b, neden in bolumler if not neden]
    p = {"vid": vid, "baslik": sn["title"], "sure": sure_saniye(v["contentDetails"]["duration"]), "gpu": gpu, "oyun_id": None,
         "cpu": cpu, "cpu_ham": cpu_ham, "ram": ram, "tum": [b for b, _ in bolumler], "uygun": uygun, "gruplar": [],
         "tahmini": 0, "neden": "", "teknik": set(), "yayin": sn.get("publishedAt"), "cok_oyunlu": True, "planlar": [],
         **({"tgp": watt} if watt else {})}
    if COK_OYUNLU_DISI.search(sn["title"]):
        return {**p, "durum": "bitti", "neden": "çok oyunlu video: karşılaştırma, harici kart, bulut, VR, ölçekleme ya da kare üretimi"}
    if not uygun:
        return {**p, "durum": "bitti", "neden": f"çok oyunlu video: 1080p, ölçeklemesiz, en az {EN_KISA_BOLUM} sn bölüm yok"}
    if not gpu:
        return {**p, "durum": "atla", "neden": "çok oyunlu video: tek ekran kartı bulunamadı"}
    bakilan = depo.get(vid) or {}
    oyunlar = {}
    for b in uygun:
        if str(b["bas"]) not in bakilan and (vid, b["bas"]) not in olculen:
            oyunlar.setdefault((b["oyun_id"], bool(b.get("etiket_oku"))), []).append(b)
    if not oyunlar:
        return {**p, "durum": "bitti", "neden": "çok oyunlu video: bütün bölümlere bakıldı"}
    planlar = [{**p, "durum": "oku", "oyun_id": oyun, "kismi": True, "uygun": bs, "tahmini": sum(s - b for b, s in map(kesit, bs)),
                "gruplar": [bs[i:i + ISTEK_BASI_BOLUM] for i in range(0, len(bs), ISTEK_BASI_BOLUM)]}
               for (oyun, _), bs in oyunlar.items()]
    return {**p, "durum": "oku", "planlar": planlar}


def cok_oyunlu_geri_al(islenen, olcumler, yt, esl):
    """Bölüm adları oyun olduğu için yanlışlıkla "işlendi" sayılmış videoları islenen'den çıkarır (yerinde; ayar.json
    "cok_oyunlu_geri_alma" ile bir kez). Eski usul ölçülmüş videoya dokunulmaz. Dönüş: çıkarılan video sayısı."""
    olcumlu = {k["video"] for k in olcumler if not k.get("cok_oyunlu")}
    ids, sayi = sorted(islenen - olcumlu), 0
    for i in range(0, len(ids), 50):
        for v in yt.detaylar(ids[i:i + 50]):
            if cok_oyunlu_mu(cok_oyunlu_bolumler(v, esl)):
                islenen.discard(v["id"])
                sayi += 1
    return sayi


def video_plani(v, kanal_id, esl, olculen, varsayilan_coz=None):
    """Bir video için ne yapılacağı; Gemini'ye istek atılmaz (kuru çalıştırma da bunu kullanır).
    varsayilan_coz: adında çözünürlük yazmayan bölümlerin çözünürlüğü.
    durum: "oku"   -> gruplar: her biri tek istek (bölüm listesi; None = bölümleri Gemini bulsun)
           "bitti" -> işlendi sayılır, istek gerekmez
           "atla"  -> şimdilik atlanır (eşleştirme ileride iyileşirse tekrar denenir; 1 kota birimi)"""
    vid, sn = v["id"], v["snippet"]
    sure = sure_saniye(v["contentDetails"]["duration"])
    aciklama = sn.get("description")
    gpu, oyun_id = esl.gpu_basliktan(sn["title"], aciklama), esl.oyun_basliktan(sn["title"], sn.get("publishedAt"))
    cpu_ham, ram = sistem_bilgisi(aciklama)
    if cpu_ham:
        cpu = esl.cpu_bul(cpu_ham)   # yazıyor ama tanınmıyorsa boş kalır: yanlış işlemci yazılmasın
    else:
        varsayilan = kanal_islemcisi(kanal_id, sn.get("publishedAt"))
        cpu = esl.cpu_bul(varsayilan) if varsayilan else None
    lap = KANAL_LAPTOP.get(kanal_id)
    minecraft = oyun_id in MINECRAFT_JAVA
    tum = bolumleri_ayir(aciklama, sure, 1080 if lap and FHD_NOTU.search(aciklama or "") else varsayilan_coz, minecraft)
    if kanal_id in KANAL_ISTEM:       # kendi okuma kuralı: kesiti de eskisi gibi
        for b in tum:
            b["menusuz"] = True
    if minecraft:
        satirlar = bolum_satirlari(aciklama)
        genel = "\n".join([sn["title"]] + [x for x in (aciklama or "").splitlines() if not any(r.match(x) for r in BOLUM_RE)])
        modlar = dict(zip((bas for bas, _ in satirlar), minecraft_modlari(genel, [ad for _, ad in satirlar])))
        for b in tum:
            b["oyun_id"] = minecraft_sayfasi(oyun_id, b)
            if b["oyun_id"] == MINECRAFT_ANA and modlar.get(b["bas"]):
                b["mod"] = modlar[b["bas"]]
    ek = {}
    if lap:
        # Kart: önce açıklamadaki kart başlıkları (bölüm bölüm), yoksa başlıktaki tek kart, yoksa açıklamada
        # geçen tek kart (test sistemi). Hiçbiri yoksa video atlanır. Kartı belirsiz bölüm okunmaz.
        bk = laptop_bolum_kartlari(aciklama, lap)
        baslikta, aciklamada = _laptop_kartlari(sn["title"], lap), _laptop_kartlari(aciklama, lap)
        tek = (baslikta[0] if len(baslikta) == 1 else
               aciklamada[0] if not baslikta and len(aciklamada) == 1 else None)
        okunur = any(gonderilir(b) for b in tum)
        for b in tum:
            anahtar = bk.get(b["bas"]) or tek
            if anahtar:
                b["gpu"], b["tgp"] = lap[anahtar]
        tum = [b for b in tum if b.get("gpu")]
        kartlar = sorted(dict.fromkeys(b["gpu"] for b in tum), key=lambda k: -GPU_AGIRLIK[gpu_sinifi(k)])
        gpu = kartlar[0] if kartlar else (lap[tek][0] if tek else None)
        ek = {"kartlar": kartlar or ([gpu] if gpu else []), "tgp": lap[tek][1] if tek else None}
        if not gpu and okunur:
            return {"vid": vid, "baslik": sn["title"], "sure": sure, "gpu": None, "oyun_id": oyun_id, "cpu": cpu,
                    "cpu_ham": cpu_ham, "ram": ram, "tum": [], "uygun": [], "gruplar": [], "tahmini": 0,
                    "teknik": olcekleme_teknikleri(aciklama), **ek, "durum": "atla",
                    "neden": "ekran kartı bulunamadı (başlıkta ve açıklamada test sistemi yok)"}
    surum_nedeni = None
    if oyun_id in (GTA5_ENHANCED, GTA5_LEGACY):
        oyun_id, surum_nedeni = gta5_surumu(sn["title"], aciklama, sn.get("publishedAt"), gpu)
    uygun = [b for b in tum if gonderilir(b)]
    p = {"vid": vid, "baslik": sn["title"], "sure": sure, "gpu": gpu, "oyun_id": oyun_id, "cpu": cpu,
         "cpu_ham": cpu_ham, "ram": ram, "tum": tum, "uygun": uygun, "gruplar": [], "tahmini": 0, "neden": "",
         "teknik": olcekleme_teknikleri(aciklama), "yayin": sn.get("publishedAt"), **ek}   # yayin: yalnız bellekte
    if not lap and cok_oyunlu_mu(cok_oyunlu_bolumler(v, esl, gpu)):     # bölümler oyun adı: cok_oyunlu_plan okur
        return {**p, "durum": "atla", "neden": "çok oyunlu video", "cok_oyunlu": True}
    # Bölüm listesi var ama hiçbiri okunmaya değmez (etiketi tanınmayanlar dahil, ör. "4K RT Overdrive"): hak harcanmaz.
    # Gemini'ye bölüm buldurmak sadece açıklamada hiç bölüm listesi yoksa.
    if (tum or len(bolum_satirlari(aciklama)) >= 2) and not uygun:
        return {**p, "durum": "bitti",
                "neden": f"1080p, ölçeklemesiz, ön ayarı değiştirilmemiş, en az {EN_KISA_BOLUM} sn bölüm yok"}
    sorun = [s for s, var in (("ekran kartı bulunamadı", gpu), ("oyun listede yok ya da bulunamadı", oyun_id))
             if not var]
    if sorun:
        return {**p, "durum": "atla", "neden": "; ".join(sorun)}
    if oyun_id == GTA5_ENHANCED and not surum_nedeni:      # ölçümü kullanılamayacak: istek harcanmaz
        return {**p, "durum": "bitti", "neden": SURUM_BELIRSIZ}
    if not uygun:           # açıklamada bölüm listesi yok: Gemini bölümleri kendisi bulur
        return {**p, "durum": "oku", "gruplar": [None], "tahmini": sure}
    # Önceki bir çalıştırmada ölçülmüş bölümler tekrar okunmaz (yarım kalan video kaldığı yerden devam eder)
    kalan = [b for b in uygun if (vid, b["bas"]) not in olculen]
    if not kalan:
        return {**p, "durum": "bitti", "neden": "bütün bölümler daha önce ölçülmüş"}
    # Bir istekte tek kart (laptop kanalında iki kartlı video): yüksek ağırlıklı kartın grupları önce
    gruplar = []
    for kart in sorted(dict.fromkeys(b.get("gpu") for b in kalan),
                       key=lambda k: -GPU_AGIRLIK[gpu_sinifi(k or gpu)]):
        kb = [b for b in kalan if b.get("gpu") == kart]
        gruplar += [kb[i:i + ISTEK_BASI_BOLUM] for i in range(0, len(kb), ISTEK_BASI_BOLUM)]
    return {**p, "durum": "oku", "gruplar": gruplar, "tahmini": sum(s - b for b, s in map(kesit, kalan))}


def hafif_isaretle(k, gem, kesit_):
    """Ölçüm hafif modelle (Flash-Lite) okunduysa ana modelle doğrulanana kadar "kontrol" (k'ya girmez):
    dogrulama="bekliyor", yeniden okunacak kesit saklanır. Ana ya da yedek modelin okuması olduğu gibi kalır."""
    if gem.son_model and gem.son_model == gem.hafif and gem.hafif != gem.model:
        k.update(durum="kontrol", dogrulama="bekliyor", kesit=list(kesit_))
        not_ekle(k, HAFIF_NOT)
    return k


def ornek_secilir(vid):
    """Video örneklem kontrolüne girer mi (kimliğin özetiyle; her çalıştırmada aynı karar)."""
    return int(hashlib.sha1(str(vid).encode("utf-8")).hexdigest(), 16) % ORNEK_ORANI == 0


def ornek_isaretle(k, gem, kesit_):
    """Okuyucu modelin (kontrol modelleri tanımlıysa) okuması örneklem videosundaysa kontrol bekler: ornek="bekliyor",
    yeniden okunacak kesit saklanır. Kayıt "otomatik" kalır (k'ya girer); kontrolde fark %15'i aşarsa "kontrol" olur."""
    if (getattr(gem, "kontrolcular", None) and k.get("model") == gem.model and not k.get("dogrulama")
            and ornek_secilir(k["video"])):
        k.update(ornek="bekliyor", kesit=list(kesit_))
    return k


def ornek_uygula(k, d, model, bugun=None):
    """Okuyucu modelin kaydı k ile kontrol modelinin okuması d'yi karşılaştırır. Dönüş: "tuttu" | "tutmadi"."""
    fark = abs(k["fps"] - d["fps"]) / d["fps"] if d.get("fps") else 1.0
    k.pop("kesit", None)
    k.pop("ornek_deneme", None)
    k.update(ornek_model=model, ornek_fps=d["fps"], ornek_fark=round(fark, 3),
             ornek_tarih=bugun or datetime.date.today().isoformat())
    if "yontem" in d:                   # AVG istenmiş okuma: kontrol modelinin gördüğü AVG, ekranda yoksa null
        k["ornek_avg"] = d.get("avg")
    if fark > ORNEK_FARK:
        k.update(ornek="tutmadi", durum="kontrol")
        not_ekle(k, f"örneklem kontrolünde {model} {d['fps']:g} okudu (fark %{round(fark * 100)})")
        return "tutmadi"
    k["ornek"] = "tuttu"
    return "tuttu"


def lite_orneklem_ozeti(olcumler, bugun=None, gun=LITE_KORUMA_GUN):
    """Kanal bazında son `gun` gündeki örneklem kontrolleri: {kanal: {"kontrol": n, "farkli": m, "kapali": bool}}.
    kapali: en az LITE_KORUMA_EN_AZ kontrolün %LITE_KORUMA_ORAN'ından fazlası >%15 farklı (Lite bu kanalı okumaz)."""
    bugun = bugun or datetime.date.today().isoformat()
    sinir = (datetime.date.fromisoformat(bugun) - datetime.timedelta(days=gun - 1)).isoformat()
    sonuc = {}
    for k in olcumler:
        if k.get("ornek") not in ("tuttu", "tutmadi") or (k.get("ornek_tarih") or "") < sinir:
            continue
        s = sonuc.setdefault(k.get("kanal"), {"kontrol": 0, "farkli": 0})
        s["kontrol"] += 1
        s["farkli"] += k["ornek"] == "tutmadi"
    for s in sonuc.values():
        s["kapali"] = s["kontrol"] >= LITE_KORUMA_EN_AZ and s["farkli"] > LITE_KORUMA_ORAN * s["kontrol"]
    return sonuc


ELLE_KONTROL = os.path.join(KLASOR, "elle_kontrol.json")


def elle_kontrol_satirlari(yol=None, adlar=None):
    """data/youtube/elle_kontrol.json'daki elle kontroller (en yeni önce): tarih, kanal, sonuç, okunan / görülen."""
    adlar = adlar or KANALLAR
    kontroller = (_oku(yol or ELLE_KONTROL, {}) or {}).get("kontroller") or []
    satirlar = []
    for k in sorted(kontroller, key=lambda k: k.get("tarih") or "", reverse=True):
        b = k.get("bolumler") or []
        farklar = [round((x["okunan"] - x["gorulen"]) / x["gorulen"] * 100) for x in b if x.get("gorulen")]
        satirlar.append(f"- {k.get('tarih')} · {adlar.get(k.get('kanal'), k.get('kanal'))} ({k.get('model')}): "
                        f"{'geçti' if k.get('sonuc') == 'gecti' else 'kaldı'} — " + ", ".join(
                            f"{x['okunan']:g}/{x['gorulen']:g}" for x in b)
                        + (f" (fark %{min(farklar)}..%{max(farklar)})" if farklar else "")
                        + (f"; {k['not']}" if k.get("not") else ""))
    return satirlar


def lite_orneklem_satirlari(olcumler, bugun=None, adlar=None):
    """Günlük rapor satırları: özet ve Lite'ın okumadığı kanallar için uyarı."""
    adlar = adlar or KANALLAR
    oz = lite_orneklem_ozeti(olcumler, bugun)
    n, m = sum(s["kontrol"] for s in oz.values()), sum(s["farkli"] for s in oz.values())
    satirlar = [f"- Lite örneklem kontrolü: son {LITE_KORUMA_GUN} gün {n} kontrol, {m} fark >%{round(ORNEK_FARK * 100)}"
                + (" (kanal bazında: " + ", ".join(f"{adlar.get(a, a)} {s['farkli']}/{s['kontrol']}"
                                                  for a, s in sorted(oz.items(), key=lambda x: str(x[0]))) + ")"
                   if oz else "")]
    for a, s in sorted(oz.items(), key=lambda x: str(x[0])):
        if s["kapali"]:
            satirlar.append(f"- ⚠️ Lite {adlar.get(a, a)} kanalında ana okuyucu değil: son {LITE_KORUMA_GUN} günde "
                            f"{s['farkli']}/{s['kontrol']} kontrol >%{round(ORNEK_FARK * 100)} farklı "
                            f"(sınır %{round(LITE_KORUMA_ORAN * 100)}); okuma {' + '.join(KONTROL_MODELLERI)} bütçesinde")
    return satirlar


def ornek_kontrol(gem, olcumler, sayac, en_fazla=ORNEK_PENCERE_ISTEK, bugun=None):
    """Örneklem kontrolü bekleyen kayıtları (en yeniler önce) kontrol modelleriyle yeniden okur; en fazla en_fazla
    istek. sayac: {"tuttu", "tutmadi", "okunamadi", "istek"}. Sınır dolarsa sayac["limit"]."""
    if not getattr(gem, "kontrolcular", None):
        return
    bekleyen = {}
    for k in sorted((k for k in olcumler if k.get("ornek") == "bekliyor" and k.get("kesit")),
                    key=lambda k: k.get("tarih") or "", reverse=True):
        bekleyen.setdefault(k["video"], []).append(k)
    for vid, kayitlar in bekleyen.items():
        kesitler = sorted({kayit_kesiti(k) for k in kayitlar})
        for i in range(0, len(kesitler), ISTEK_BASI_BOLUM):
            if sayac.get("istek", 0) >= en_fazla:
                return
            grup = kesitler[i:i + ISTEK_BASI_BOLUM]
            bolumler = [{"kesit": ks} for ks in grup]
            once = gem.istek
            try:
                kanal_ = kayitlar[0].get("kanal")
                cevap = gem.oku(vid, bolumler, modeller=gem.kontrolcular,
                                **({"ek_istem": KANAL_ISTEM[kanal_]} if kanal_ in KANAL_ISTEM else {}))
                okunan = {}
                if numaralar_tamam(cevap, len(grup)):
                    for b_cevap in cevap["bolumler"]:
                        okunan[grup[_bolum_no(b_cevap["bolum"])]] = degerlendir(b_cevap.get("okumalar") or [],
                                                                               oynanis=kanal_ not in KANAL_ISTEM)
            except LimitDoldu as e:
                sayac["istek"] = sayac.get("istek", 0) + gem.istek - once
                sayac["limit"] = str(e)
                return
            except GeciciHata:
                sayac["istek"] = sayac.get("istek", 0) + gem.istek - once
                return
            except Exception:  # noqa: BLE001  bozuk cevap: okunamamış sayılır
                okunan = {}
            sayac["istek"] = sayac.get("istek", 0) + gem.istek - once
            for k in [k for k in kayitlar if k.get("kesit")]:
                ks = kayit_kesiti(k)
                if ks not in grup:
                    continue
                d = okunan.get(ks)
                if d:
                    sonuc = ornek_uygula(k, d, gem.son_model or gem.kontrolcular[0], bugun)
                    sayac[sonuc] = sayac.get(sonuc, 0) + 1
                else:
                    k["ornek_deneme"] = k.get("ornek_deneme", 0) + 1
                    if k["ornek_deneme"] >= EN_FAZLA_DOGRULAMA:
                        k["ornek"] = "okunamadi"
                        k.pop("kesit", None)
                        sayac["okunamadi"] = sayac.get("okunamadi", 0) + 1


YANLIS_OYUN = "yanlış oyun"   # not: video başka oyunun (bkz. oyun_ram_duzelt); kayıt durur ama hiç yeniden okunmaz
SURUM_BELIRSIZ = "sürüm belirsiz"   # not: GTA V'in hangi sürümü bilinmiyor (bkz. gta5_surumu); hiç yeniden okunmaz

AYAR_FARKLI = "ayar uygulamada yok"   # not: test uygulamadaki ön ayarla yapılmamış (NIS, mod, 720p); hiç yeniden okunmaz


def yanlis_oyun_mu(k):
    """Kaydın oyunu yanlış ya da belirsiz mi, oyunun eski sürümü mü ("eski_surum") ya da ayarı uygulamada yok mu? Yeniden okunmaz; FPS okuması doğru
    olsa da "kontrol"deki kayıt "kontrol" kalır."""
    return bool(k.get("eski_surum") or {YANLIS_OYUN, SURUM_BELIRSIZ, AYAR_FARKLI} & set((k.get("not") or "").split("; ")))


def oyun_yuzunden_kontrol(k, neden):
    """Kaydı oyunu ya da ayarı yüzünden "kontrol"e alır: notuna neden (YANLIS_OYUN / SURUM_BELIRSIZ / AYAR_FARKLI) yazılır, bekleyen yeniden
    okumaları kalkar (kaydı geri açamasın, istek harcamasın)."""
    k["durum"] = "kontrol"
    not_ekle(k, neden)
    for alan in ("ornek", "dogrulama", "kesit"):
        if alan == "kesit" or k.get(alan) == "bekliyor":
            k.pop(alan, None)


def yalniz_kontrol_kayitlari(olcumler):
    """Hiç kabul edilen ölçümü olmayıp yalnız "kontrol" okuması olan oyunların onaylı kanallardaki 1080p "kontrol"
    kayıtlarının id()'leri (hangi model okumuş olursa olsun; tutarsa oyun ilk ölçümünü kazanır)."""
    onayli = set(onayli_kanallar())
    kabul = {k["oyun_id"] for k in olcumler if kabul_edilen(k, onayli)}
    return {id(k) for k in olcumler if k.get("durum") == "kontrol" and k.get("oyun_id") not in kabul and not yanlis_oyun_mu(k)
            and not k.get("deneme")
            and kabul_edilen({**k, "durum": "otomatik"}, onayli)}


def celisen_mi(k):
    """Tahminle çeliştiği için "kontrol"e alınmış (arac/celiski.py), yeniden okunmayı bekleyen kayıt mı?"""
    return k.get("durum") == "kontrol" and k.get("celiski") == "bekliyor"


def yeniden_okunacaklar(olcumler):
    """"kontrol" okumaları (yayılım / tutarsızlık), kontrol modelleriyle yeniden okunacaklar: önce tahminle çelişenler
    (celisen_mi; onlar kabul edilmiş testlerdi, uygulamadan çıktılar; içlerinde önce ölçümsüz kalan, en çok testi çelişen
    oyununkiler: tahmini o gün gereksinime döndü), sonra hiç kabul edilen
    ölçümü olmayan oyunlarınkiler (yalniz_kontrol_kayitlari), sonra Lite'ın öteki okumaları; hepsinde en yeniler
    önce. Örneklem kontrolünde tutmayan, birden fazla kartlı, yanlış oyuna yazılmış, deneme hakkı bitenler ve elle
    bakılacak deneme okumaları ("deneme") hariç. Çelişenin deneme hakkı ayrıdır ("celiski_deneme")."""
    yalniz = yalniz_kontrol_kayitlari(olcumler)
    yeniler = sorted(olcumler, key=lambda k: k.get("tarih") or "", reverse=True)
    celisen = [k for k in yeniler if celisen_mi(k) and k.get("celiski_deneme", 0) < YENIDEN_EN_FAZLA_DENEME and not yanlis_oyun_mu(k)]
    oyunlar = [k["oyun_id"] for k in celisen]
    celisen.sort(key=lambda k: (id(k) not in yalniz, -oyunlar.count(k["oyun_id"])))
    return celisen + [k for k in sorted(yeniler, key=lambda k: id(k) not in yalniz)
            if not celisen_mi(k)
            and (k.get("model") == OKUYUCU_MODEL or id(k) in yalniz) and k.get("durum") == "kontrol" and k.get("tur") != "cpu"
            and not k.get("onaysiz") and not k.get("deneme") and not k.get("performans_modu")
            and k.get("ornek") != "tutmadi" and "birden fazla kart" not in (k.get("not") or "") and not yanlis_oyun_mu(k)
            and k.get("yeniden") != "tuttu" and k.get("yeniden_deneme", 0) < YENIDEN_EN_FAZLA_DENEME]


def yeniden_uygula(k, d, model):
    """Kontrol modelinin okuması d tutarlıysa (kendi okuması otomatik ve Lite'ınkine %15 içinde) Lite kaydı
    "otomatik" olur; okuyan model "model"de kalır, yeniden okuyan ve değeri ayrıca yazılır. Dönüş: "tuttu" | "tutmadi"."""
    fark = abs(k["fps"] - d["fps"]) / d["fps"] if d.get("fps") else 1.0
    k.update(yeniden_model=model, yeniden_fps=d["fps"], yeniden_fark=round(fark, 3))
    k["yeniden_deneme"] = k.get("yeniden_deneme", 0) + 1
    if d.get("durum") == "otomatik" and fark <= ORNEK_FARK:
        k.update(yeniden="tuttu", durum="otomatik")
        k.pop("kesit", None)
        k.pop("not", None)
        not_ekle(k, f"{model} yeniden okudu: {d['fps']:g} (fark %{round(fark * 100)})")
        return "tuttu"
    k["yeniden"] = "tutmadi"
    return "tutmadi"


def celiski_uygula(k, d, model):
    """Tahminle çelişen testin güçlü modelle yeniden okunması (d). Yeni okuma eskisinin %HAFIF_FARK içindeyse test doğrudur:
    "otomatik"e döner ve "celiski": "dogrulandi" ile bir daha işaretlenmez. Farklıysa yeni değer geçer (eskisi "onceki_fps");
    o da çelişirse yeniden işaretlenir, deneme hakkı bitince "kontrol"de kalır. Kendi içinde tutarsız okuma kaydı
    değiştirmez. Dönüş: "dogrulandi" | "degisti" | "tutmadi"."""
    k["celiski_deneme"] = k.get("celiski_deneme", 0) + 1
    if d.get("durum") != "otomatik" or not d.get("fps"):
        return "tutmadi"
    eski = k["fps"]
    k["not"] = "; ".join(n for n in (k.get("not") or "").split("; ") if n and n != TK.CELISKI_NEDENI)
    if abs(d["fps"] - eski) <= HAFIF_FARK * eski:
        k.update(durum="otomatik", celiski="dogrulandi", yeniden_model=model, yeniden_fps=d["fps"],
                 yeniden_fark=round(abs(d["fps"] - eski) / d["fps"], 3))
        k.pop("kesit", None)
        not_ekle(k, f"tahminle çelişiyordu, {model} doğruladı: {d['fps']:g}")
        return "dogrulandi"
    okuma_yaz(k, d)
    k.update(onceki_fps=eski, model=model)
    if k.get("ornek") == "bekliyor":         # örneklem kontrolü Lite'ın okumasını sınar; bu değer artık Lite'ın değil
        k.pop("ornek")
    not_ekle(k, f"tahminle çelişiyordu, {model} yeniden okudu: {eski:g} -> {d['fps']:g}")
    return "degisti"


def cakisma_yeniden_okunacaklar(olcumler, kanal_id):
    """Kanal doğrulaması: kanalın zWORMz'la çakışan okumalarından (iki taraf da) Lite'ın okudukları; kontrol
    modelleriyle yeniden okunur (Lite'ın gürültüsü farkı bozmasın)."""
    ref, kanal = {}, {}
    for k in olcumler:
        a = TK._cakisma_anahtari(k)
        if a and k.get("kanal") == TK.REFERANS_KANAL:
            ref.setdefault(a, []).append(k)
        elif a and k.get("kanal") == kanal_id:
            kanal.setdefault(a, []).append(k)
    return [k for a in sorted(set(ref) & set(kanal), key=str) for k in kanal[a] + ref[a]
            if k.get("model") == OKUYUCU_MODEL and k.get("yeniden_deneme", 0) < YENIDEN_EN_FAZLA_DENEME]


def cakisma_uygula(k, d, model):
    """Çakışma okumasının değeri kontrol modelininkiyle değiştirilir (Lite'ın değeri onceki_lite_fps'te kalır)."""
    k["onceki_lite_fps"] = k["fps"]
    okuma_yaz(k, d)
    k["model"] = model
    for a in ("kesit", "ornek", "yeniden", "yeniden_deneme"):
        k.pop(a, None)
    return "tuttu"


def lite_kontrol_yeniden(gem, olcumler, sayac, en_fazla, yt=None, kayitlar=None, uygula=None):
    """Lite'ın "kontrol" okumalarını (ya da verilen kayıtları) kontrol modelleriyle (aynı kesit, kanal talimatıyla)
    yeniden okur; en fazla en_fazla istek. Kesiti saklanmamış eski kayıtların bölüm sınırları video açıklamasından
    kurulur (yt); açıklamada bölüm yoksa yalnız kontrol okuması olan oyunda ve tahminle çelişen testte bölümün ilk
    EN_KISA_BOLUM saniyesi (bundan kısa bölüm tutulmaz). Kaydı okuyan model en son denenir. uygula(k, d, model):
    varsayılan yeniden_uygula, tahminle çelişen testte celiski_uygula. sayac: {"tuttu", "tutmadi", "dogrulandi", "degisti",
    "okunamadi", "istek"}. Dönüş: değişen kayıtların videoları."""
    degisen = set()
    if not getattr(gem, "kontrolcular", None) or en_fazla <= 0:
        return degisen
    bekleyen, yalniz = {}, yalniz_kontrol_kayitlari(olcumler)
    for k in (yeniden_okunacaklar(olcumler) if kayitlar is None else kayitlar):
        bekleyen.setdefault(k["video"], []).append(k)
    eksik = [v for v, ks in bekleyen.items() if any(not k.get("kesit") for k in ks)]
    if eksik and yt is not None:
        for i in range(0, len(eksik), 50):
            for v in yt.detaylar(eksik[i:i + 50]):
                sure = sure_saniye(v["contentDetails"]["duration"])
                bas = {b["bas"]: b for b in bolumleri_ayir(v["snippet"].get("description"), sure)}
                for k in bekleyen.get(v["id"], []):
                    if not k.get("kesit") and k["bas"] in bas:
                        k["kesit"] = list(kesit({**bas[k["bas"]], "menusuz": k.get("kanal") in KANAL_ISTEM}))
                    elif not k.get("kesit") and (id(k) in yalniz or celisen_mi(k)) and k["bas"] + EN_KISA_BOLUM <= sure:
                        k["kesit"] = [k["bas"] + 5, k["bas"] + EN_KISA_BOLUM]
    for vid, kayitlar in bekleyen.items():
        kayitlar = [k for k in kayitlar if k.get("kesit")]
        kesitler = sorted({kayit_kesiti(k) for k in kayitlar})
        for i in range(0, len(kesitler), ISTEK_BASI_BOLUM):
            if sayac.get("istek", 0) >= en_fazla:
                return degisen
            grup = kesitler[i:i + ISTEK_BASI_BOLUM]
            kanal_ = kayitlar[0].get("kanal")
            once = gem.istek
            try:
                cevap = gem.oku(vid, [{"kesit": ks} for ks in grup],
                                modeller=sorted(gem.kontrolcular, key=lambda m: m == kayitlar[0].get("model")),
                                **({"ek_istem": KANAL_ISTEM[kanal_]} if kanal_ in KANAL_ISTEM else {}))
                okunan = {}
                if numaralar_tamam(cevap, len(grup)):
                    for bc in cevap["bolumler"]:
                        okunan[grup[_bolum_no(bc["bolum"])]] = degerlendir(bc.get("okumalar") or [],
                                                                          oynanis=kanal_ not in KANAL_ISTEM)
            except (LimitDoldu, GeciciHata) as e:
                sayac["istek"] = sayac.get("istek", 0) + gem.istek - once
                if isinstance(e, LimitDoldu):
                    sayac["limit"] = str(e)
                return degisen
            except Exception:  # noqa: BLE001
                okunan = {}
            sayac["istek"] = sayac.get("istek", 0) + gem.istek - once
            for k in [k for k in kayitlar if k.get("kesit")]:
                ks = kayit_kesiti(k)
                if ks not in grup:
                    continue
                d = okunan.get(ks)
                if d:
                    islem = uygula or (celiski_uygula if celisen_mi(k) else yeniden_uygula)
                    sonuc = islem(k, d, gem.son_model or gem.kontrolcular[0])
                    sayac[sonuc] = sayac.get(sonuc, 0) + 1
                    degisen.add(vid)
                else:
                    a = "celiski_deneme" if celisen_mi(k) else "yeniden_deneme"
                    k[a] = k.get(a, 0) + 1
                    sayac["okunamadi"] = sayac.get("okunamadi", 0) + 1
    return degisen


def uzak_kayit(oyunlar, parcalar):
    """f(kayıt): okunan FPS yayındaki tahminden 1,5 kattan (kanit.UZAK_ORAN) fazla uzak mı? Tahmini olmayan kayıtta False."""
    from kanit import uzaklik_denetimi      # kanit de bu modülü içe aktarır
    f = uzaklik_denetimi(oyunlar, parcalar)
    return lambda k: bool(k.get("fps") and f(k))


def kontrol_sirasi(olcumler, sira, doymus=(), uzak=None):
    """Referans kanalın (zWORMz) eski yöntemle okunmuş "kontrol" kayıtları: önce tahminden uzak olanlar (uzak: uzak_kayit),
    sonra popüler oyundan başlayarak (sira: {oyun: popülerlik}). Doymuş oyunların (doymus) kayıtları, oyunu ya da kartı
    belirsiz, FPS kilidine takılı ve deneme kayıtları ile hakkı bitenler hariç."""
    uygun = [k for k in olcumler
             if k.get("oyun_id") not in doymus and k.get("durum") == "kontrol" and k.get("kanal") == TK.REFERANS_KANAL and k.get("yontem") != OKUMA_YONTEMI
             and kabul_edilen({**k, "durum": "otomatik"}, {TK.REFERANS_KANAL}) and kalibrasyona_yarar(k)
             and not k.get("deneme") and not k.get("onaysiz") and not k.get("sinirli") and not yanlis_oyun_mu(k)
             and not celisen_mi(k)       # tahminle çelişen testi Lite değil güçlü model okur (yeniden_okunacaklar)
             and "birden fazla kart" not in (k.get("not") or "") and k.get("yontem_deneme", 0) < YENIDEN_EN_FAZLA_DENEME]
    # Videolar bütün okunur: bir kaydı uzak olan videonun bütün kayıtları öne geçer
    uzaklar = {k["video"] for k in uygun if uzak and uzak(k)}
    return sorted(uygun, key=lambda k: (k["video"] not in uzaklar, sira.get(k["oyun_id"], 10 ** 9), k["video"], k["bas"]))


def kontrol_yeniden_oku(gem, olcumler, sayac, saniye, yt, sira, bugun=None, bitti=None, doymus=(), uzak=None):
    """kontrol_sirasi'ndaki kayıtları okuyucu modelle yeni yöntemle (menüden sonraki kesit, AVG) baştan okur. Kabul edilen
    ("otomatik") yeni okuma eskisinin yerine geçer, eski değer "onceki_fps"te kalır; "kontrol" çıkan ya da videonun kabul
    edilmiş kayıtlarının ayar sırasına uymayan okumada eski kayıt korunur. Toplam video süresi saniye'yi aşmaz; bitti()
    doğruysa durur. Kesit açıklamadaki bölüm sınırlarından, bölüm listesi yoksa saklanan kesitten. sayac: {"okunan",
    "kabul", "okunamadi", "fark": [kabul edilenlerde eski/yeni fark, %], "limit"}. Dönüş: değişen kayıtların videoları."""
    degisen, bekleyen = set(), {}
    for k in kontrol_sirasi(olcumler, sira, doymus, uzak):
        bekleyen.setdefault(k["video"], []).append(k)
    ids, sinirlar = list(bekleyen), {}
    for i in range(0, len(ids), 50):
        if saniye < EN_AZ_KESIT or bitti and bitti():
            return degisen
        for v in yt.detaylar(ids[i:i + 50]):
            sinirlar[v["id"]] = {b["bas"]: b for b in bolumleri_ayir(v["snippet"].get("description"),
                                                                    sure_saniye(v["contentDetails"]["duration"]))}
        for vid in ids[i:i + 50]:
            aday = []
            for k in bekleyen[vid] if vid in sinirlar else []:       # silinmiş video okunamaz
                b = sinirlar[vid].get(k["bas"])
                if b or k.get("kesit"):
                    aday.append((k, kesit(b) if b else kayit_kesiti(k)))
            yeni, dur = [], False       # yeni: [(kayıt, eski hali)]
            for j in range(0, len(aday), ISTEK_BASI_BOLUM):
                grup = aday[j:j + ISTEK_BASI_BOLUM]
                sure = sum(s_ - b for _, (b, s_) in grup)
                if sure > saniye or bitti and bitti():
                    dur = True
                    break
                try:
                    cevap = gem.oku(vid, [{"kesit": ks} for _, ks in grup], anlar=LITE_AN_SAYISI)
                except (LimitDoldu, GeciciHata) as e:
                    if isinstance(e, LimitDoldu):
                        sayac["limit"] = str(e)
                    dur = True
                    break
                except Exception:  # noqa: BLE001  bozuk cevap: okunamamış sayılır
                    cevap = {"bolumler": []}
                saniye -= sure
                okunan = {}
                if numaralar_tamam(cevap, len(grup)):
                    okunan = {_bolum_no(bc["bolum"]): degerlendir(bc.get("okumalar") or [], kirp=True, oynanis=True)
                              for bc in cevap["bolumler"]}
                for n, (k, ks) in enumerate(grup):
                    d = okunan.get(n)
                    if not d:
                        k["yontem_deneme"] = k.get("yontem_deneme", 0) + 1
                        sayac["okunamadi"] = sayac.get("okunamadi", 0) + 1
                        continue
                    yeni.append((k, dict(k)))
                    for a in [a for a in k if a in ("not", "kesit", "yontem_deneme") or a.startswith(("ornek", "yeniden", "dogrulama"))]:
                        k.pop(a)
                    k["onceki_fps"] = k["fps"]
                    okuma_yaz(k, d)
                    k.update(model=gem.son_model or gem.model, tarih=bugun or datetime.date.today().isoformat())
                    if cevap.get("birden_fazla_gpu"):
                        k["durum"] = "kontrol"
                    ornek_isaretle(k, gem, ks)
            for k in _kontrol_karari(olcumler, vid, yeni):
                degisen.add(vid)
                sayac.setdefault("fark", []).append(round(abs(k["fps"] - k["onceki_fps"]) / k["onceki_fps"] * 100, 1))
                sayac["kabul"] = sayac.get("kabul", 0) + 1
            sayac["okunan"] = sayac.get("okunan", 0) + len(yeni)
            if dur:
                return degisen
    return degisen


def _kontrol_karari(olcumler, vid, yeni):
    """Yeniden okunan kayıtlardan (yeni: [(kayıt, eski hali)]) kabul edilenleri döndürür, ötekileri eski haline çevirir.
    Ayar sırası yalnız videonun kabul edilmiş kayıtlarıyla denetlenir: eski "kontrol" kayıtlarının değeri zaten şüpheli."""
    def geri_al(uygun):
        for k, eski in [x for x in yeni if not uygun(x[0])]:
            k.clear()
            k.update(eski, yontem_deneme=YENIDEN_EN_FAZLA_DENEME)
        return [x for x in yeni if uygun(x[0])]

    yeni = geri_al(lambda k: k["durum"] == "otomatik")
    while yeni:
        kabul = [k for k in olcumler if k["video"] == vid and k.get("durum") in ("otomatik", "onayli")]
        deneme = [dict(k) for k in kabul]
        sira_kontrol(deneme)
        uymayan = {id(k) for k, x in zip(kabul, deneme) if x["durum"] == "kontrol"}
        if not any(id(k) in uymayan for k, _ in yeni):
            sira_kontrol(kabul)         # FPS sınırına takılı okumaları da işaretler
            break
        yeni = geri_al(lambda k: id(k) not in uymayan)
    return [k for k, _ in yeni]


def kontrol_yeniden_satiri(butce, sirada=None):
    """Günlük rapor satırı: bugün yeniden okunan eski kontrol kayıtları; o gün hiç okunmadıysa None."""
    g = butce.get("kontrol_yeniden")
    if not g:
        return None
    fark = f"%{statistics.median(g['fark']):.1f}".replace(".", ",") if g.get("fark") else "—"
    return (f"Eski 'kontrol' kayıtları ({butce.get('tarih', 'bugün')}): yeniden okunan {g['okunan']}, kabul edilen {g['kabul']}, "
            f"okunamayan {g['okunamadi']} · kabul edilenlerde eski/yeni farkın ortancası {fark} · "
            f"{butce.get('kontrol_yeniden_saniye', 0) // 60} dk video" + (f" · sırada {sirada}" if sirada is not None else ""))


def model_sayac_satiri(butce):
    """Bugünkü model sayaçları; 429 ile dolan model için 429 geldiği andaki sayaç yazılır."""
    dolu = butce.get("model_dolu") or {}
    parca = []
    for m, n in MODEL_GUNLUK.items():
        s = f"{m}: {butce.get('model_istek', {}).get(m, 0)}/{n}"
        if m in dolu:
            s += f" (Google 429 verdi: bugün dolu; 429 geldiğinde sayaç {dolu[m]}/{n})"
        parca.append(s)
    return ", ".join(parca)


def _kontrol_kalan(gem, butce):
    """3.8 Flash + Hydrogen'in bugün kalan isteği, kanal paylarının (Benchmark Blitzz, kanal doğrulaması) kalanı hariç."""
    kalan = sum(max(0, min(gem.model_kalan(m), MODEL_GUNLUK.get(m, 0))) for m in getattr(gem, "kontrolcular", None) or [])
    return (kalan - sum(max(0, KANAL_GUNLUK_ISTEK.get(a, 0) - butce.get("kanal_istek", {}).get(a, 0)) for a in KANAL_MODELLER)
            - max(0, KANAL_DOGRULAMA_GUNLUK - butce.get("kanal_dogrulama", 0)))


def genis_kontrol_hakki(gem, butce):
    """Onaysız okumaların doğrulanmasına bugün kalan kontrol modeli isteği."""
    return max(0, min(GENIS_KONTROL_GUNLUK - butce["genis"].get("kontrol_istek", 0), _kontrol_kalan(gem, butce)))


def kontrol_modeli_kalani(gem, butce, genis=False):
    """3.8 Flash + Hydrogen'in bugün kalan isteği, örneklem kontrolü ve kanal payları ayrıldıktan sonra: Lite'ın "kontrol"
    okumalarının yeniden okunmasına kalan. genis: geniş arama açık; okumaların yarısı örnekleme girmediği için örneklem
    payından GENIS_KONTROL_GUNLUK'ü onaysız okumalara ayrılır."""
    ornek = ORNEK_GUNLUK - (GENIS_KONTROL_GUNLUK if genis else 0) - butce.get("ornek_istek", 0)
    ayrilan = GENIS_KONTROL_GUNLUK - butce["genis"].get("kontrol_istek", 0) if genis else 0
    return max(0, _kontrol_kalan(gem, butce) - max(0, ornek) - max(0, ayrilan))


# ------------------------------------------------------------------ kapsam önceliği ve kanal doğrulaması
def plan_kartlari(p):
    return [k for k in (p.get("kartlar") or [p.get("gpu")]) if k]


def az_temsil_mi(p):
    """Planın kartlarından biri yaygın ama az temsil edilen kart (AZ_TEMSIL) ya da laptop kartı mı?"""
    return any(k in AZ_TEMSIL or "Laptop" in k for k in plan_kartlari(p))


def kabul_edilen(k, onayli):
    """Kalibrasyona girecek türden ölçüm: onaylı kanal (kanala model kısıtı varsa izinli modelin okuması),
    otomatik/onaylı, 1080p, GPU ölçümü; oyunun eski sürümünden değil."""
    return (k.get("kanal") in onayli and k.get("tur") != "cpu" and k.get("durum") in ("otomatik", "onayli")
            and (k.get("kanal") not in KANAL_MODELLER or k.get("model") in KANAL_MODELLER[k.get("kanal")])
            and k.get("cozunurluk") == 1080 and k.get("oyun_id") is not None and k.get("gpu") and k.get("ayar")
            and not k.get("performans_modu") and not k.get("eski_surum"))


def uclu(k):
    return (k.get("oyun_id"), k.get("gpu"), k.get("ayar"))


def _elle_gruplari(olcumler, onayli, oyunlar, parcalar, onaysiz_kat, celisen=None):
    """topluluk_kalibrasyon.elle_gruplari: elle okumalar (elle_okumalar.json, olcumler.json'un yanında) ve onaysiz_kat ise
    geniş aramanın doğrulanmış onaysız ölçümleri"""
    okumalar = TK.elle_okumalar(olcumler, os.path.join(os.path.dirname(OLCUMLER), os.path.basename(TK.ELLE_OKUMALAR)))
    onaysiz = TK.onaysiz_olcumler(olcumler, okumalar) if onaysiz_kat else []
    if not okumalar and not onaysiz:
        return []
    return TK.elle_gruplari(okumalar, TK.surum_farklari(oyunlar), parcalar, None,
                            [k for k in olcumler if kabul_edilen(k, onayli)], onaysiz, celisen)


def elle_sayilanlar(olcumler, onayli, oyunlar, parcalar):
    """Kalibrasyona giren elle okumalar ("tahmine_kat" açıksa tahmine giren onaysız ölçümler de); kalibrasyon kapalıysa boş."""
    ayar = _oku(AYAR_DOSYA, {}) or {}
    return _elle_gruplari(olcumler, onayli, oyunlar, parcalar, TK.onaysiz_acik_mi(ayar)) if ayar.get("kalibrasyona_kat") else []


def onaysiz_durumu(olcumler, onayli, oyunlar, parcalar):
    """"tahmine_kat"tan bağımsız: ({onaysız ölçümüyle tahmine girebilecek oyunlar}, {çelişen oyun: {kanal: oran}})"""
    celisen = {}
    gruplar = _elle_gruplari(olcumler, onayli, oyunlar, parcalar, True, celisen)
    return {g["oyun_id"] for g in gruplar if g.get("onaysiz")}, celisen


def elle_videolar():
    """Elle okunan bütün videolar: aramada okunmaz (videonun otomatik kaydı elle okumayı kalibrasyondan çıkarırdı)"""
    return {k.get("video") for k in TK.elle_okumalar([], os.path.join(os.path.dirname(OLCUMLER), os.path.basename(TK.ELLE_OKUMALAR)))}


def kapsam_sayimi(olcumler, onayli, elle=()):
    """Kabul edilen otomatik ölçümlerden ve kalibrasyona giren elle okumalardan (elle: elle_sayilanlar): {"video": {oyun:
    farklı video sayısı (v)}, "kart": {kart: ölçüm sayısı}, "oyun_kart": {oyun: ölçülmüş kartlar}, "kart_video": {(oyun,
    kart): farklı video sayısı}}. Aynı video bir kez sayılır. Bütün öncelik kuralları ve Actions özeti bunu kullanır."""
    video, kart, oyun_kart, kart_video = {}, {}, {}, {}
    for k in [k for k in olcumler if kabul_edilen(k, onayli)] + list(elle):
        video.setdefault(k["oyun_id"], set()).add(k["video"])
        kart[k["gpu"]] = kart.get(k["gpu"], 0) + 1
        oyun_kart.setdefault(k["oyun_id"], set()).add(k["gpu"])
        kart_video.setdefault((k["oyun_id"], k["gpu"]), set()).add(k["video"])
    return {"video": {o: len(v) for o, v in video.items()}, "kart": kart, "oyun_kart": oyun_kart,
            "kart_video": {a: len(v) for a, v in kart_video.items()}}


def kart_puanlari(parcalar):
    """{ekran kartı adı (eski adlar dahil): puan}"""
    puan = {g["ad"]: g["puan"] for g in parcalar.get("gpu", []) if g.get("puan")}
    return {**{e: puan[y] for e, y in (parcalar.get("eskiAdlar") or {}).items() if y in puan}, **puan}


def eksigi_kapatir(kart, olculen, puan):
    """kart, oyunun ölçülmüş kartlarındaki (olculen) eksiği kapatır mı? Zayıf ya da güçlü kart hiç yoksa o gruptan kart; ikisi
    de varsa ve yalnız kart sayısı DOYMUS_KART'tan azsa ölçülmemiş herhangi bir kart."""
    p = [puan[k] for k in olculen if k in puan]
    zayif, guclu = any(x < ZAYIF_KART for x in p), any(x >= GUCLU_KART for x in p)
    if zayif and guclu:
        return len(olculen) < DOYMUS_KART and kart not in olculen
    x = puan.get(kart)
    return x is not None and (x < ZAYIF_KART and not zayif or x >= GUCLU_KART and not guclu)


def doymus_mu(oyun_id, sayim, puan):
    """Oyunun DOYMUS_VIDEO+ videosu ve DOYMUS_KART+ farklı kartı var; kartların biri zayıf, biri güçlü mü?"""
    kartlar = sayim["oyun_kart"].get(oyun_id, ())
    p = [puan[k] for k in kartlar if k in puan]
    return (sayim["video"].get(oyun_id, 0) >= DOYMUS_VIDEO and len(kartlar) >= DOYMUS_KART
            and any(x < ZAYIF_KART for x in p) and any(x >= GUCLU_KART for x in p))


def doymus_oyunlar(sayim, puan):
    return {o for o in sayim["video"] if doymus_mu(o, sayim, puan)}


def eksik_grup_bolumleri(p, sayim, puan):
    """Videosu yeten ama kart çeşidi eksik oyunda planın yalnız eksiği kapatan kartlı bölümleri (iki kartlı laptop videosu);
    öteki oyunlarda plan olduğu gibi."""
    oyun_id = p.get("oyun_id")
    if sayim["video"].get(oyun_id, 0) < DOYMUS_VIDEO or doymus_mu(oyun_id, sayim, puan):
        return p
    olculen = sayim["oyun_kart"].get(oyun_id, ())
    gruplar = [g for g in p["gruplar"] if eksigi_kapatir(grup_karti(g, p), olculen, puan)]
    if not gruplar or len(gruplar) == len(p["gruplar"]):       # boş: video kart istisnasıyla (kart_istisnasi) seçildi
        return p
    return {**p, "gruplar": gruplar, "kismi": True,
            "tahmini": (p["sure"] if None in gruplar else 0) + sum(s - b for g in gruplar if g for b, s in map(kesit, g))}


def _oncelikli_kayitlar():
    d = _oku(ONCELIKLI, {})
    return [x for x in (d.get("oyunlar") if isinstance(d, dict) else None) or []
            if isinstance(x, dict) and isinstance(x.get("id"), int)]


def canli_oyunlar():
    """Öncelikli listede "canli": true olan (sürekli güncellenen) oyunlar."""
    return {x["id"] for x in _oncelikli_kayitlar() if x.get("canli")}


def oncelikli_oyunlar(video_sayisi, guncel=None):
    """data/youtube/oncelikli_oyunlar.json'daki oyunlardan (dosyadaki sırayla) kabul edilen ölçümü AZ_VIDEO'dan az
    farklı videodan gelenler. Katsayısının olması (YouTube'dan ya da kullanıcı bildiriminden) oyunu düşürmez: tek
    videonun tahmini hâlâ kaba. "canli" oyunda ölçüt başka: yeni videolardan kabul edilen ölçümü (guncel: {oyun: sayı})
    CANLI_HEDEF'ten az olanlar. Dosya yoksa boş."""
    return [x["id"] for x in _oncelikli_kayitlar()
            if ((guncel or {}).get(x["id"], 0) < CANLI_HEDEF if x.get("canli") else video_sayisi.get(x["id"], 0) < AZ_VIDEO)]


def laptop_plani_mi(p):
    """Planın bütün kartları laptop kartı mı?"""
    kartlar = plan_kartlari(p)
    return bool(kartlar) and all("Laptop" in k for k in kartlar)


def kart_olcumu(p, kart_sayisi):
    """Planın en az ölçülen kartının kabul edilen ölçüm sayısı."""
    return min((kart_sayisi.get(k, 0) for k in plan_kartlari(p)), default=0)


def kapsam_anahtari(p, video_sayisi, oyun_sira, kart_sayisi=None, oyun_kart=None, oncelikli=(), kartlar=(),
                    canli_yeni=False, kart_video=None):
    """Okuma sırası: öncelikli kartın (kartlar) videosu en başta, az ölçülen kart önce. Sonra canlı oyunun yeni videosu
    (canli_yeni: yeni ölçümü CANLI_HEDEF'ten az), popülerlikle. Sonrası oyunun farklı video sayısına (v, kapsam_sayimi)
    göre: öncelikli listede ve v<2; v=0 popülerlikle; v=1 popülerlikle, ölçülenden farklı kart önce; v 2-5 az ölçülen
    kart, o karttan az videosu (kart_video) olan oyun, az videolu oyun, popülerlik; v 6+ en sonda (okunup okunmayacağına
    bekletme_nedeni karar verir). Eşitlikte az temsil edilen kart ve kart ağırlığı."""
    v = video_sayisi.get(p["oyun_id"], 0)
    sira = oyun_sira.get(p["oyun_id"], 10 ** 9)
    son = (not az_temsil_mi(p), -gpu_agirligi(p))
    ayni = min(((kart_video or {}).get((p["oyun_id"], k), 0) for k in plan_kartlari(p)), default=0)
    if any(k in kartlar for k in plan_kartlari(p)):
        return (-2, kart_olcumu(p, kart_sayisi or {}), ayni, v, sira, *son)
    if canli_yeni:
        return (-1, -1, sira, set(plan_kartlari(p)) <= (oyun_kart or {}).get(p["oyun_id"], set()), *son)
    if v < AZ_VIDEO:
        ayni_kart = v > 0 and set(plan_kartlari(p)) <= (oyun_kart or {}).get(p["oyun_id"], set())
        return (-1, v, sira, ayni_kart, *son) if p["oyun_id"] in oncelikli else (v, sira, ayni_kart, *son)
    return (AZ_VIDEO if v < DOYMUS_VIDEO else AZ_VIDEO + 1, kart_olcumu(p, kart_sayisi or {}), ayni, v, sira, *son)


def eski_video_siniri(bugun):
    """bugun'den ESKI_VIDEO_YIL yıl öncesi (ISO gün); bundan önce yayımlanan video eskidir."""
    return f"{int(bugun[:4]) - ESKI_VIDEO_YIL}{bugun[4:]}"


def yeni_video_mu(yayin, bugun):
    """Yayın tarihi biliniyor ve son ESKI_VIDEO_YIL yılda mı?"""
    return (yayin or "")[:10] >= eski_video_siniri(bugun)


def bekletme_nedeni(p, sayim, puan, bugun, cikis=None):
    """GPU videosu bu çalıştırmada okunmayacaksa nedeni, okunabilirse None. sayim: kapsam_sayimi, puan: kart_puanlari.
    "doymus": doymus_mu; "kart": oyunun DOYMUS_VIDEO+ videosu var, eksik kart grubunu bu video kapatmıyor; "eski": video ESKI_VIDEO_YIL yıldan eski ve oyunun zaten AZ_VIDEO+ videosu var (canlı
    oyunun eski FPS'i yeniyi bozmasın); "cikis": o kadar eski video oyunun çıkışından (cikis: {oyun: tarih}) da önce
    yayımlanmış: çoğu zaman serinin eski oyunudur ("FIFA 17" -> EA SPORTS FC 27). Bekletilen video işlenmiş sayılmaz."""
    v, yayin = sayim["video"].get(p.get("oyun_id"), 0), (p.get("yayin") or "")[:10]
    if p.get("tur") == "cpu":
        return None
    if v >= DOYMUS_VIDEO:
        if doymus_mu(p["oyun_id"], sayim, puan):
            return "doymus"
        if not any(eksigi_kapatir(k, sayim["oyun_kart"].get(p["oyun_id"], ()), puan) for k in plan_kartlari(p)):
            return "kart"
    if not yayin or yeni_video_mu(yayin, bugun):
        return None
    ilk = str((cikis or {}).get(p.get("oyun_id")) or "")
    return "eski" if v >= AZ_VIDEO else "cikis" if yayin[:len(ilk)] < ilk else None


def kapsam_tablosu(oyunlar, video_sayisi, videosu_olan, bekleyen, nedenler):
    """Actions özeti: ilk 100 / 200 / 500 oyunda 0, 1 ve 2+ videolu oyun sayısı, bekleyen ve bekletilen videolar,
    onaylı kanallarda okunabilir videosu bulunamayan en popüler oyunlar (videosu_olan: ölçümü ya da bekleyeni olan).
    nedenler: bekletilen videoların bekletme_nedeni değerleri."""
    satirlar = ["### Kapsam", "", "| Popülerlik | 0 video | 1 video | 2+ video |", "|---|---|---|---|"]
    for n in (100, 200, 500):
        v = [min(video_sayisi.get(o["id"], 0), AZ_VIDEO) for o in populer_havuz(oyunlar, n)]
        satirlar.append(f"| ilk {n} | {v.count(0)} | {v.count(1)} | {v.count(2)} |")
    yok = [o.get("ad", str(o["id"])) for o in populer_havuz(oyunlar, len(oyunlar)) if o["id"] not in videosu_olan]
    return satirlar + ["", f"Bekleyen video: {bekleyen} · doymuş oyun diye bekletilen: "
                           f"{nedenler.count('doymus')} · kart grubu zaten ölçülmüş diye bekletilen: {nedenler.count('kart')} · "
                           f"bugün {OYUN_GUNLUK_VIDEO} videosu okunan oyun diye bekletilen: {nedenler.count('gunluk')} · "
                           f"{ESKI_VIDEO_YIL} yıldan eski diye bekletilen: "
                           f"{nedenler.count('eski')} · oyunun çıkışından önceki eski video diye bekletilen: "
                           f"{nedenler.count('cikis')}",
                       "", f"Onaylı kanallarda uygun videosu bulunamayan en popüler {VIDEOSUZ_LISTE} oyun: "
                           + (", ".join(yok[:VIDEOSUZ_LISTE]) or "—")]


def yeni_bolumler(p, gorulen):
    """Planın gruplarından oyun + kart + ayarı gorulen'de olan bölümleri çıkarır ("Gemini bulsun" grubu olduğu gibi
    kalır). Dönüş: yeni plan (gruplar ve tahmini süre güncel)."""
    gruplar = []
    for g in p["gruplar"]:
        if g is None:
            gruplar.append(None)
            continue
        kalan = [b for b in g if (bolum_oyunu(p, b), b.get("gpu") or p["gpu"], b["ayar"]) not in gorulen]
        if kalan:
            gruplar.append(kalan)
    tahmini = (p["sure"] if None in gruplar else 0) + sum(s - b for g in gruplar if g for b, s in map(kesit, g))
    return {**p, "gruplar": gruplar, "tahmini": tahmini}


def cakisan_bolumler(p, ref_uclu):
    """Kanal doğrulaması için: planın yalnız zWORMz'un kabul edilen ölçümleriyle çakışacak bölümleri."""
    gruplar = []
    for g in p["gruplar"]:
        if g is None:
            continue
        kalan = [b for b in g if (bolum_oyunu(p, b), b.get("gpu") or p["gpu"], b["ayar"]) in ref_uclu]
        if kalan:
            gruplar.append(kalan)
    return {**p, "gruplar": gruplar, "kismi": True,
            "tahmini": sum(s - b for g in gruplar for b, s in map(kesit, g))}


def elle_kontrol_listesi(olcumler, kanal_id, oyun_ad=None, n=ELLE_KONTROL_SAYISI):
    """Laptop kanalının elle doğrulanacak n okuması: önce "otomatik" (tutarlı) okumalar, önce farklı videolardan,
    en yeniler önce; video bağlantısı + saniye + okunan FPS. Videoya bakıp FPS sayacıyla uyuşuyorsa ayar.json'da
    "elle": "dogrulandi" yazılır."""
    oyun_ad = oyun_ad or {}
    adaylar = sorted((k for k in olcumler if k.get("kanal") == kanal_id and k.get("tur") != "cpu" and k.get("fps")),
                     key=lambda k: (k.get("durum") == "otomatik", k.get("tarih") or "", k.get("video"), k.get("bas")),
                     reverse=True)
    secilen, videolar = [], set()
    for k in adaylar:                       # önce her videodan bir okuma
        if k["video"] not in videolar and len(secilen) < n:
            secilen.append(k)
            videolar.add(k["video"])
    for k in adaylar:                       # yetmezse aynı videolardan
        if len(secilen) >= n:
            break
        if k not in secilen:
            secilen.append(k)
    satirlar = []
    for k in secilen:
        t = int(k["bas"]) + 5
        satirlar.append(f"{len(satirlar) + 1}. https://youtu.be/{k['video']}?t={t} — "
                        f"{oyun_ad.get(k.get('oyun_id'), k.get('oyun_id'))} · {k.get('gpu')} · {k.get('ayar')} · "
                        f"{k.get('cozunurluk')}p: **{k['fps']:g} FPS** ({t // 60}:{t % 60:02d}'dan başlayarak "
                        f"bölüm bitene kadar, en çok 2 dk; okuyan: {k.get('model')})")
    return satirlar


def dogrulama_bekleyenler(olcumler):
    """{video: [bekleyen kayıtlar]}, video sırası korunur."""
    sonuc = {}
    for k in olcumler:
        if k.get("dogrulama") == "bekliyor" and k.get("kesit"):
            sonuc.setdefault(k["video"], []).append(k)
    return sonuc


def dogrulama_uygula(k, d, model):
    """Hafif model kaydı k'yi ana modelin okuması d (degerlendir sonucu) ile karşılaştırır. %HAFIF_FARK içinde
    uyuşursa "otomatik" (ana modelin okuması da tutarsızsa "kontrol" kalır); uyuşmazsa ana modelin okuması kalır.
    Dönüş: "dogrulandi" | "uyusmadi"."""
    # hafif notu ve ayar sırası notu atılır (sıra, doğrulanan değerlerle yeniden kontrol edilir: sira_kontrol)
    notlar = [n for n in (k.get("not") or "").split("; ") if n and n not in (HAFIF_NOT, "ayar sırası tutarsız")]
    k.pop("not", None)
    for n in notlar:
        not_ekle(k, n)
    k.pop("kesit", None)
    k.pop("dogrulama_deneme", None)
    if abs(k["fps"] - d["fps"]) <= HAFIF_FARK * d["fps"]:
        k.update(dogrulama="dogrulandi", dogrulayan=model, dogrulama_fps=d["fps"], durum=d["durum"])
        if d["durum"] != "otomatik":
            not_ekle(k, "ana modelin okuması da tutarsız")
        if "ekranda birden fazla kart" in notlar:
            k["durum"] = "kontrol"
        return "dogrulandi"
    hafif_fps = k["fps"]
    okuma_yaz(k, d)
    k.update(dogrulama="uyusmadi", model=model, hafif_fps=hafif_fps)
    k.pop("dogrulayan", None)
    if d.get("not"):
        not_ekle(k, d["not"])
    not_ekle(k, f"hafif model {hafif_fps:g} okumuştu, ana modelin okuması kaldı")
    if "ekranda birden fazla kart" in notlar:
        k["durum"] = "kontrol"
    return "uyusmadi"


def dogrula(gem, olcumler, sayac):
    """Hafif model okumalarını ana modelle yeniden okur (aynı video, aynı bölüm kesiti; sadece ana model). Ana model
    geçici hata verirse (müsait değil) doğrulama bu pencerede bırakılır; sınır dolarsa sayac["limit"] yazılır.
    sayac: {"dogrulandi", "uyusmadi", "okunamadi"} bu çalıştırmada artar. Dönüş: değişen kayıtların videoları."""
    degisen = set()
    kontrolcular = getattr(gem, "kontrolcular", None)
    if not kontrolcular and gem.model in gem.gunluk_dolu:
        return degisen
    for vid, kayitlar in dogrulama_bekleyenler(olcumler).items():
        cpu = [k for k in kayitlar if k.get("tur") == "cpu"]
        cpular = sorted({k["cpu"] for k in olcumler if k.get("tur") == "cpu" and k["video"] == vid and k.get("cpu")})
        kesitler = sorted({kayit_kesiti(k) for k in kayitlar})
        for i in range(0, len(kesitler), ISTEK_BASI_BOLUM):
            grup = kesitler[i:i + ISTEK_BASI_BOLUM]
            bolumler = [{"kesit": ks} for ks in grup]
            try:
                ek = {"modeller": kontrolcular} if kontrolcular else {}
                if kayitlar[0].get("kanal") in KANAL_ISTEM and not cpu:
                    ek["ek_istem"] = KANAL_ISTEM[kayitlar[0]["kanal"]]
                if cpu:
                    cevap = gem.cpu_oku(vid, bolumler, cpular, yalniz_ana=True, **ek)
                else:
                    cevap = gem.oku(vid, bolumler, yalniz_ana=True, **ek)
                okunan = {}
                if numaralar_tamam(cevap, len(grup)):
                    for b_cevap in cevap["bolumler"]:
                        ks = grup[_bolum_no(b_cevap["bolum"])]
                        if cpu:
                            for pnl in b_cevap.get("paneller") or []:
                                if isinstance(pnl, dict):
                                    okunan[(ks, str(pnl.get("cpu") or "").lower())] = degerlendir(pnl.get("okumalar") or [])
                        else:
                            okunan[(ks, None)] = degerlendir(b_cevap.get("okumalar") or [],
                                                             oynanis=kayitlar[0].get("kanal") not in KANAL_ISTEM)
            except GeciciHata:
                return degisen          # ana model müsait değil: sonraki pencerede
            except LimitDoldu as e:
                sayac["limit"] = str(e)
                return degisen
            except Exception:  # noqa: BLE001  bozuk cevap: bölümler okunamamış sayılır
                okunan = {}
            for k in [k for k in kayitlar if k.get("kesit")]:
                ks = kayit_kesiti(k)
                if ks not in grup:
                    continue
                d = okunan.get((ks, k["cpu"].lower() if k.get("tur") == "cpu" else None))
                if d:
                    sayac[dogrulama_uygula(k, d, gem.son_model or gem.model)] += 1
                    degisen.add(vid)
                else:
                    k["dogrulama_deneme"] = k.get("dogrulama_deneme", 0) + 1
                    if k["dogrulama_deneme"] >= EN_FAZLA_DOGRULAMA:
                        k["dogrulama"] = "okunamadi"   # "kontrol" kalır; elle bakılabilir
                        k.pop("kesit", None)
                        sayac["okunamadi"] += 1
    return degisen


def video_oku(gem, p, kanal_id, bugun):
    """Planın bütün gruplarını sırayla okur. Dönüş sözlüğü:
    kayitlar: geçerli ölçümler · adlar: {bas: bölüm adı} (rapor için) · satirlar: okunamayan bölümler
    hata: video başarısız sayılacaksa nedeni · limit: Gemini sınırı dolduysa Google'ın mesajı.
    bakilan: çok oyunlu videoda bakılan bölümler {bas: "okundu" ya da elenme nedeni} (bir daha okunmaz).
    Numara hatasında videonun bu çalıştırmadaki BÜTÜN ölçümleri atılır; sınır ya da başka bir hatada
    önceki grupların doğrulanmış ölçümleri kalır."""
    s = {"kayitlar": [], "adlar": {}, "satirlar": [], "hata": None, "limit": None, "gecici": False, "bakilan": {}}
    cok_gpu = False
    # Lite okuyucuyla okunan gruplar: 7 an, kırpılmış ortanca (bölüm listesi verilmişse)
    lite = not p.get("modeller") and gem.model == OKUYUCU_MODEL
    oynanis = kanal_id not in KANAL_ISTEM       # menü anları ve AVG; kendi okuma kuralı olan kanalda istenmez
    minecraft = p["oyun_id"] in MINECRAFT_JAVA
    for grup in p["gruplar"]:
        try:
            if grup is None:
                gem.sure = p["sure"]
                cevap = gem.bul_ve_oku(p["vid"], modeller=p.get("modeller"), ek_istem=KANAL_ISTEM.get(kanal_id, ""),
                                       **({"mod": True} if minecraft else {}))
                bolumler = [b if (b and gonderilir(b)) else None
                            for b in Gemini.bolumler_cevaptan(cevap, p["sure"], minecraft)]
                if minecraft:
                    var = [b for b in bolumler if b]
                    for b, mod in zip(var, minecraft_modlari(p["baslik"], [str(b.get("ad_ham")) for b in var])):
                        b.update(oyun_id=minecraft_sayfasi(p["oyun_id"], b), mod=mod)
                if not cevap.get("bolumler"):
                    s["hata"] = "Gemini videoda bölüm bulamadı"
                    break
            else:
                cevap = gem.oku(p["vid"], grup, **({"modeller": p["modeller"]} if p.get("modeller") else {}),
                                **({"ek_istem": KANAL_ISTEM[kanal_id]} if kanal_id in KANAL_ISTEM else {}),
                                **({"anlar": LITE_AN_SAYISI} if lite else {}), **({"mod": True} if minecraft else {}),
                                **({"etiket": True} if grup[0].get("etiket_oku") else {}))
                bolumler = grup
                if not numaralar_tamam(cevap, len(grup)):
                    s.update(kayitlar=[], adlar={}, satirlar=[], bakilan={},
                             hata=f"bölüm numaraları 0..{len(grup) - 1} değil: {_numaralar(cevap)}")
                    return s
        except LimitDoldu as e:
            s["limit"] = str(e)
            break
        except GeciciHata as e:
            s["hata"] = f"Gemini hatası: {e}"[:200]
            s["gecici"] = True
            break
        except Exception as e:  # noqa: BLE001  ağ / Gemini / bozuk cevap
            s["hata"] = f"Gemini hatası: {e}"[:200]
            break
        cok_gpu |= bool(cevap.get("birden_fazla_gpu"))
        for b_cevap in cevap["bolumler"]:
            b = bolumler[_bolum_no(b_cevap["bolum"])]
            if not b:
                continue
            okumalar, etiket = b_cevap.get("okumalar") or [], None
            if b.get("etiket_oku"):
                alanlar, okumalar, etiket = etiketli_okuma(oynanis_anlari(okumalar), b.get("ad_ayar"), b["ad_ham"])
                if not alanlar:
                    s["bakilan"][b["bas"]] = etiket
                    s["satirlar"].append(f"| {b['ad_ham']} | {etiket} | | | |")
                    continue
                b = {**b, **alanlar}
            d = degerlendir(okumalar, kirp=lite and grup is not None, oynanis=oynanis)
            if p.get("cok_oyunlu"):
                s["bakilan"][b["bas"]] = OKUNDU if d else "FPS okunamadı"
            if not d:
                s["satirlar"].append(f"| {b['ad_ham']} | okunamadı | | | |")
                continue
            s["adlar"][b["bas"]] = b["ad_ham"]
            mod = (b.get("mod") or performans_modlari(str(b_cevap.get("mod")))) if bolum_oyunu(p, b) == MINECRAFT_ANA else None
            s["kayitlar"].append(hafif_isaretle({
                "video": p["vid"], "kanal": kanal_id, "bas": b["bas"], "oyun_id": bolum_oyunu(p, b),
                "gpu": b.get("gpu") or p["gpu"], "cpu": p["cpu"], "ram": p["ram"], "cozunurluk": b["cozunurluk"],
                "ayar": b["ayar"], "olcekleme": b["olcekleme"], "olcekleyici": b["olcekleyici"], "fg": b["fg"],
                "rt": b["rt"], "dlss5": b.get("dlss5", False), "kenar": b.get("kenar", "varsayilan"),
                **({"tgp": b.get("tgp") or p.get("tgp")} if b.get("tgp") or p.get("tgp") else {}),
                **({"mod": mod} if mod else {}),      # modsuz oyunu anlatan sayfanın hesabına ve kanıtına girmez
                **({"cok_oyunlu": True, "etiket": etiket} if p.get("cok_oyunlu") else {}),
                **({"cpu_ham": p.get("cpu_ham") or "", "cpu_denendi": bugun} if not p["cpu"] else {}),
                **d, "tarih": bugun, "model": gem.son_model or gem.model}, gem, kesit(b)))
            ornek_isaretle(s["kayitlar"][-1], gem, kesit(b))
            k_son = s["kayitlar"][-1]
            if (kanal_id not in KANALLAR or k_son["durum"] == "kontrol" and k_son.get("model") == OKUYUCU_MODEL) and not k_son.get("kesit"):
                k_son["kesit"] = list(kesit(b))      # kontrol modelleriyle yeniden okunabilsin
    if cok_gpu:
        for k in s["kayitlar"]:
            k["durum"] = "kontrol"
            not_ekle(k, "ekranda birden fazla kart")
    return s


def cpu_video_mu(baslik):
    """Başlık birden fazla işlemci karşılaştırması ('vs') içeriyor mu?"""
    return bool(re.search(r"\bvs\.?\b", baslik or "", re.I))


def cpu_bolumleri_ayir(aciklama, sure, esl, baslik="", yayin=None, gpu=None):
    """CPU karşılaştırma videosundaki oyun bölümlerini çıkarır (1080p, ölçeklemesiz, FG/RT/DLSS 5 kapalı). Sürümü
    belirsiz GTA V bölümü (gta5_surumu; gpu: videonun kartı) alınmaz."""
    satirlar = bolum_satirlari(aciklama)
    if not satirlar:
        return []
    zamanli = {t for t, _ in satirlar}
    genel = (baslik or "") + "\n" + "\n".join(
        s for s in (aciklama or "").splitlines() if not any(rx.match(s) for rx in BOLUM_RE)
    )
    vars_coz = next((c for r, c in COZ if re.search(r, genel.lower())), None)
    vars_ayar = next((a for r, a in AYAR if re.search(r, genel.lower())), None)
    if vars_ayar == "cok_yuksek":
        vars_ayar = "ultra"
    bolumler = []
    for i, (bas, ad) in enumerate(satirlar):
        son = satirlar[i + 1][0] if i + 1 < len(satirlar) else sure
        if son - bas < EN_KISA_BOLUM:
            continue
        oyun_id = esl.oyun_basliktan(ad, yayin)
        if oyun_id in (GTA5_ENHANCED, GTA5_LEGACY):
            oyun_id, surum_nedeni = gta5_surumu(ad, aciklama, yayin, gpu)
            if not surum_nedeni:
                continue
        if not oyun_id:
            continue
        m = ad.lower()
        dlss5 = bool(re.search(r"\bdlss ?5(\.\d)?\b|neural render", m))
        coz = next((c for r, c in COZ if re.search(r, m)), vars_coz)
        ayar = next((a for r, a in AYAR if re.search(r, m)), vars_ayar) or "yuksek"
        if ayar == "cok_yuksek":
            ayar = "ultra"
        if coz != 1080 or cozunurluk_olcegi(m, coz) != "dogal":
            continue
        m_temiz = re.sub(NATIVE_AA, " ", m)
        olc = next((o for r, o in OLCEK if re.search(r, m_temiz)), None)
        if olc == "tsr" and not next((o for r, o in OLCEK_MOD if re.search(r, m_temiz)), None):
            olc = None
        b = {
            "bas": bas, "son": son, "ad_ham": ad, "oyun_id": oyun_id,
            "cozunurluk": coz, "ayar": ayar, "olcekleme": "ozel" if olc else "kapali",
            "olcekleyici": olc, "fg": bool(FG.search(m)),
            "rt": bool(re.search(r"\b(rt|ray ?tracing|path ?tracing|pt)\b", m)), "dlss5": dlss5,
            "kenar": kenar_sinifi(m), "degisik": bool(re.search(DEGISIK, m)),
        }
        if gonderilir(b):
            bolumler.append(b)
    return bolumler


def cpu_video_plani(v, kanal_id, esl, olculen_cpu):
    """Yan yana CPU karşılaştırma videosu için plan. "durum": "oku" | "bitti" | "atla"."""
    vid, sn = v["id"], v["snippet"]
    sure = sure_saniye(v["contentDetails"]["duration"])
    baslik, aciklama = sn["title"], sn.get("description") or ""
    cpular = esl.cpular_basliktan(baslik) if cpu_video_mu(baslik) else []
    gpu = esl.gpu_aciklamadan(aciklama)
    _, ram = sistem_bilgisi(aciklama)
    tum = bolum_satirlari(aciklama)
    uygun = [{**b, "menusuz": True} for b in cpu_bolumleri_ayir(aciklama, sure, esl, baslik, sn.get("publishedAt"), gpu)]
    p = {"vid": vid, "baslik": baslik, "sure": sure, "tur": "cpu", "cpular": cpular, "gpu": gpu,
         "oyun_id": None, "cpu": None, "cpu_ham": None, "ram": ram, "tum": tum, "uygun": uygun,
         "gruplar": [], "tahmini": 0, "neden": "", "teknik": set()}
    if not cpu_video_mu(baslik):
        return {**p, "durum": "bitti", "neden": "CPU karşılaştırma başlığı değil"}
    if tum and not uygun:
        return {**p, "durum": "bitti", "neden": f"1080p, ölçeklemesiz, en az {EN_KISA_BOLUM} sn oyun bölümü yok"}
    sorun = [s for s, var in (("başlıkta en az 2 işlemci bulunamadı", len(cpular) >= 2),
                              ("açıklamada ekran kartı bulunamadı", bool(gpu)),
                              ("oyun bölümleri bulunamadı", bool(uygun))) if not var]
    if sorun:
        return {**p, "durum": "atla", "neden": "; ".join(sorun)}
    kalan = [b for b in uygun if any((vid, b["bas"], c) not in olculen_cpu for c in cpular)]
    if not kalan:
        return {**p, "durum": "bitti", "neden": "bütün CPU bölümleri daha önce ölçülmüş"}
    gruplar = [kalan[i:i + ISTEK_BASI_BOLUM] for i in range(0, len(kalan), ISTEK_BASI_BOLUM)]
    return {**p, "durum": "oku", "gruplar": gruplar, "tahmini": sum(s - b for b, s in map(kesit, kalan))}


def cpu_video_oku(gem, p, kanal_id, bugun, esl):
    """CPU karşılaştırma planının bölümlerini yan yana paneller halinde okur."""
    s = {"kayitlar": [], "adlar": {}, "satirlar": [], "hata": None, "limit": None, "gecici": False}
    izinli = set(p["cpular"])
    for grup in p["gruplar"]:
        try:
            cevap = gem.cpu_oku(p["vid"], grup, p["cpular"])
            if not numaralar_tamam(cevap, len(grup)):
                s.update(kayitlar=[], adlar={}, satirlar=[],
                         hata=f"bölüm numaraları 0..{len(grup) - 1} değil: {_numaralar(cevap)}")
                return s
        except LimitDoldu as e:
            s["limit"] = str(e)
            break
        except GeciciHata as e:
            s["hata"] = f"Gemini hatası: {e}"[:200]
            s["gecici"] = True
            break
        except Exception as e:  # noqa: BLE001
            s["hata"] = f"Gemini hatası: {e}"[:200]
            break
        for b_cevap in cevap["bolumler"]:
            b = grup[_bolum_no(b_cevap["bolum"])]
            s["adlar"][b["bas"]] = b["ad_ham"]
            okunan_panel = 0
            for pnl in b_cevap.get("paneller") or []:
                if not isinstance(pnl, dict):
                    continue
                cpu_ad = esl.cpu_bul(str(pnl.get("cpu") or ""))
                if not cpu_ad or cpu_ad not in izinli:
                    continue
                d = degerlendir(pnl.get("okumalar") or [])
                if not d:
                    continue
                okunan_panel += 1
                s["kayitlar"].append(hafif_isaretle({
                    "tur": "cpu", "grup": f"{p['vid']}:{b['bas']}",
                    "video": p["vid"], "kanal": kanal_id, "bas": b["bas"],
                    "oyun_id": b["oyun_id"], "gpu": p["gpu"], "cpu": cpu_ad, "ram": p["ram"],
                    "cozunurluk": b["cozunurluk"], "ayar": b["ayar"], "olcekleme": b["olcekleme"],
                    "olcekleyici": b["olcekleyici"], "fg": b["fg"], "rt": b["rt"],
                    "dlss5": b.get("dlss5", False), "kenar": b.get("kenar", "varsayilan"),
                    **d, "tarih": bugun, "model": gem.son_model or gem.model,
                }, gem, kesit(b)))
            if not okunan_panel:
                s["satirlar"].append(f"| {b['ad_ham']} | okunamadı | | | |")
    return s


def cpu_hedef_doldu_mu(olcumler):
    """Onaylı/otomatik CPU ölçümleri hedefe (30+ ölçüm ve 10+ oyun) ulaştı mı?"""
    gecerli = [k for k in olcumler if k.get("tur") == "cpu" and k.get("durum") in ("otomatik", "onayli")
               and k.get("oyun_id") and k.get("cpu")]
    return len(gecerli) >= CPU_HEDEF_OLCUM and len({k["oyun_id"] for k in gecerli}) >= CPU_HEDEF_OYUN


def kota_gunu(simdi=None):
    """Gemini'nin ücretsiz günlük sınırının ait olduğu gün: sınırlar Pasifik saatiyle gece yarısı sıfırlanır
    (kışın 08:00, yazın 07:00 UTC; Türkiye saatiyle 11:00 / 10:00). Saat dilimi verisi yoksa UTC-8."""
    simdi = simdi or datetime.datetime.now(datetime.timezone.utc)
    try:
        from zoneinfo import ZoneInfo
        return simdi.astimezone(ZoneInfo("America/Los_Angeles")).date().isoformat()
    except Exception:  # noqa: BLE001  (tzdata yok)
        return (simdi.astimezone(datetime.timezone.utc) - datetime.timedelta(hours=8)).date().isoformat()


def cikti_yaz(**alanlar):
    """GitHub Actions adım çıktıları (ör. yeni_olcum=3): iş akışı yeni ölçüm varsa Günlük güncellemeyi başlatır."""
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as f:
            for a, d in alanlar.items():
                f.write(f"{a}={d}\n")


def ozet_yaz(metin):
    print(metin)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(metin + "\n")


def populer_havuz(oyunlar, n=POPULER_HAVUZ):
    """yayin/oyunlar.json'da "sira"sı en iyi (en küçük) n oyun; Steam dışı (negatif kimlikli) oyunlar dahil."""
    return sorted((o for o in oyunlar if o.get("sira") is not None and "id" in o), key=lambda o: o["sira"])[:n]


def populer_agirlik(v):
    """Farklı video sayısına (kapsam_sayimi) göre seçilme ağırlığı: 0 video 8, 1 video 4, 2-5 video 2, 6+ video 1."""
    return 8 if v == 0 else 4 if v < AZ_VIDEO else 2 if v < DOYMUS_VIDEO else 1


def _gun_once(gun, tarih, sure):
    """tarih (ISO) gun'den önceki sure gün içinde mi?"""
    try:
        return (datetime.date.fromisoformat(gun) - datetime.date.fromisoformat(tarih)).days < sure
    except (TypeError, ValueError):
        return False


def populer_sirasi(havuz, video_sayisi, depo, gun, rng=None, oncelikli=()):
    """Bugün denenecek popüler oyunlar, ağırlıklı rastgele sırada (Efraimidis-Spirakis: anahtar u^(1/w)).
    Son POPULER_TEKRAR_GUN günde seçilen oyunlar çıkar.
    rng verilmezse günün tarihiyle tohumlanır: aynı gündeki pencereler aynı sırayı görür.
    oncelikli: listedeki oyunlar verilen sırayla en başa (tekrar süresi onlarda da geçerli)."""
    rng = rng or random.Random(gun)
    adaylar = []
    for o in havuz:
        a = str(o["id"])
        if _gun_once(gun, depo.get("secilen", {}).get(a), POPULER_TEKRAR_GUN):
            continue
        adaylar.append((rng.random() ** (1 / populer_agirlik(video_sayisi.get(o["id"], 0))), o))
    yer = {a: i for i, a in enumerate(oncelikli)}
    return [o for _, o in sorted(adaylar, key=lambda x: (yer.get(x[1]["id"], len(yer)), -x[0]))]


def arama_sorgusu(ad):
    """Oyun adından YouTube arama sorgusu: ™/® ve parantez içi atılır ("Minecraft: Java Edition 1.8.9 (PvP)")."""
    ad = re.sub(r"[™®]|\s*\([^)]*\)", "", ad or "")
    return re.sub(r"\s+", " ", ad).strip()


def populer_kanallari(ayar_yolu=None):
    """Popüler aramada kanal sırası: önce ayar.json'da "dogrulandi" olanlar, sonra "kontrol"dekiler (KANALLAR
    sırasıyla; CPU karşılaştırma kanalı dahil). Kontrol kanalının ölçümleri mevcut kurala tabidir: kanal
    doğrulanana kadar kalibrasyona girmez (topluluk_kalibrasyon.youtube_gruplari), ama ölçüm durumu "otomatik"
    kaldığı için zWORMz ile çakışmaları kanal doğrulama sayacına yazılır."""
    onayli = onayli_kanallar(ayar_yolu)
    return onayli + [k for k in KANALLAR if k not in onayli]


def onayli_kanallar(ayar_yolu=None):
    """Ölçümleri k'ya giren kanallar: referans (zWORMz) ve ayar.json'da "dogrulandi" olanlar (KANALLAR sırasıyla)."""
    kanallar = (_oku(ayar_yolu or AYAR_DOSYA, {}) or {}).get("kanallar") or {}
    return [k for k in KANALLAR if (kanallar.get(k) or {}).get("durum") == "dogrulandi" or k == TK.REFERANS_KANAL]


def durdurulan_kanallar(ayar_yolu=None):
    """{kanal: neden}: hiçbir yolda istek harcanmayan kanallar. OKUMASI_DURDURULAN ve ayar.json'da elle "kontrol"e
    alınanlar (ölçümleri zaten kullanılmayacak). Mevcut ölçümleri dosyada kalır."""
    kanallar = (_oku(ayar_yolu or AYAR_DOSYA, {}) or {}).get("kanallar") or {}
    return {**{k: 'elle "kontrol" (data/youtube/ayar.json)' for k, d in kanallar.items() if d.get("elle") == "kontrol"},
            **OKUMASI_DURDURULAN}


# ------------------------------------------------------------------ öncelikli (yeni eklenen) ekran kartları
KART_ACIKLAMA = ("Yeni eklenen ekran kartları: YouTube FPS işi bunların videolarını arar. data/yeni_parcalar.json'daki yeni "
                 "kart buraya kendiliğinden girer; bu dosyayı yalnız arac/youtube_fps.py yazar. deneme: video "
                 "bulunamayan arama sayısı, bulunamadi: son boş aramanın günü, biten: listeden çıkanlar ve nedeni.")


def kart_listesi(depo, yeni_gpu, bugun):
    """oncelikli_kartlar.json'un güncel hali: yeni_parcalar.json'daki, daha önce listeye girmemiş ayrı ekran kartları
    eklenir (dahili grafiklerin kart videosu yoktur)."""
    depo = depo if isinstance(depo, dict) else {}
    kartlar, biten = dict(depo.get("kartlar") or {}), dict(depo.get("biten") or {})
    for g in yeni_gpu or []:
        if not g.get("dahili") and g["ad"] not in kartlar and g["ad"] not in biten:
            kartlar[g["ad"]] = {"eklenme": g.get("eklenme") or bugun, "deneme": 0}
    return {"aciklama": KART_ACIKLAMA, "kartlar": kartlar, "biten": biten}


def kart_videolari(olcumler, onayli):
    """{kart: kabul edilen ölçümü olan farklı videolar}"""
    sonuc = {}
    for k in olcumler:
        if kabul_edilen(k, onayli):
            sonuc.setdefault(k["gpu"], set()).add(k["video"])
    return sonuc


def kart_bitir(depo, kart, neden, bugun):
    depo["kartlar"].pop(kart, None)
    depo["biten"][kart] = {"neden": neden, "tarih": bugun}


def kart_tamamla(depo, videolar, bugun):
    """Kabul edilen ölçümü KART_HEDEF_VIDEO farklı videodan gelen kartları listeden çıkarır."""
    for kart in [k for k in depo["kartlar"] if len(videolar.get(k, ())) >= KART_HEDEF_VIDEO]:
        kart_bitir(depo, kart, f"{KART_HEDEF_VIDEO} video", bugun)


def kart_bulunamadi(depo, kart, bugun):
    """Boş aramayı sayar: kart VIDEO_YOK_GUN gün aranmaz, KART_EN_FAZLA_DENEME'de listeden düşer."""
    d = depo["kartlar"][kart]
    d.update(deneme=(d.get("deneme") or 0) + 1, bulunamadi=bugun)
    if d["deneme"] >= KART_EN_FAZLA_DENEME:
        kart_bitir(depo, kart, "video bulunamadı", bugun)


def aranacak_kartlar(depo, aranan, bugun):
    """Bugün aranabilecek kartlar, eklenme sırasıyla (bugün arananlar ve son VIDEO_YOK_GUN günde bulunamayanlar hariç)."""
    return [k for k, d in sorted(depo["kartlar"].items(), key=lambda x: x[1].get("eklenme") or "")
            if k not in aranan and not _gun_once(bugun, d.get("bulunamadi"), VIDEO_YOK_GUN)]


def kart_sorgusu(kart):
    return f"{kart} FPS test 1080p"


# Yalnız laptopta bulunan modeller: "R5 M330", "MX450", "940MX", "GTX 960M" (başlıkta "laptop" yazmasa da laptop kartı)
LAPTOP_MODELI = re.compile(r"\b(?:mx? ?\d{3}|\d{3,4}mx?)\b", re.I)


def kart_video_plani(v, kanal_id, kart, esl, olculen):
    """Aranan kart için video_plani. Yalnız laptopta bulunan modelin başlığında "laptop" yazmayabilir: o sözcük varmış
    gibi eşleştirilir."""
    baslik = v["snippet"]["title"]
    if "Laptop" in kart and LAPTOP_MODELI.search(kart) and esl.gpu_basliktan(baslik) is None:
        v = {**v, "snippet": {**v["snippet"], "title": "Laptop | " + baslik}}
    return {**video_plani(v, kanal_id, esl, olculen), "baslik": baslik}


def onaysiz_isaretle(kayitlar, kanal_adi=None):
    """Listemizde olmayan kanalın ölçümü: hep "kontrol" (Lite'ın yeniden okuma, örneklem ve doğrulama adımlarına da girmez).
    Tahmine ancak topluluk_kalibrasyon.elle_gruplari'nın kuralıyla girer; bunun için kanalın adı ("kanal_adi"; elle
    okumalarla karşılaştırılır) ve okumanın kendisinin doğruluğu ("okuma_onayi") yazılır: "avg" ekrandaki AVG anlık
    okumalarla uyuşuyor, "bekliyor" kontrol modeli aynı kesiti okuyacak (sonucu okuma_onayla yazar)."""
    for k in kayitlar:
        k["okuma_onayi"] = ("tutmadi" if "birden fazla kart" in (k.get("not") or "") else
                            "avg" if k.get("avg") and k["durum"] == "otomatik" else "bekliyor")
        k.update(durum="kontrol", onaysiz=True, **({"kanal_adi": kanal_adi} if kanal_adi else {}))
        for a in ("ornek", "dogrulama") + (() if k["okuma_onayi"] == "bekliyor" else ("kesit",)):
            k.pop(a, None)
        not_ekle(k, "onaysız kanal")


def okuma_onayla(k, d, model):
    """Onaysız okumanın kontrol modelinin aynı kesitten okumasıyla (d) karşılaştırılması. Dönüş: "tuttu" | "tutmadi"."""
    fark = abs(k["fps"] - d["fps"]) / d["fps"] if d.get("fps") else 1.0
    tuttu = fark <= ORNEK_FARK
    k.update(okuma_onayi="model" if tuttu else "tutmadi", onay_model=model, onay_fps=d["fps"], onay_fark=round(fark, 3))
    k.pop("kesit", None)
    return "tuttu" if tuttu else "tutmadi"


def onay_bekleyenler(olcumler, sira):
    """Kontrol modelinin okuyacağı onaysız kayıtlar, popüler oyundan başlayarak."""
    return sorted((k for k in olcumler if k.get("okuma_onayi") == "bekliyor" and k.get("kesit")
                   and k.get("yeniden_deneme", 0) < YENIDEN_EN_FAZLA_DENEME),
                  key=lambda k: (sira.get(k["oyun_id"], 10 ** 9), k["video"], k["bas"]))


def fps_motoru():
    """site/fps_motoru.py (uygulamadaki tahminin aynısı)"""
    yol = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "site")
    if yol not in sys.path:
        sys.path.append(yol)
    import fps_motoru as F
    return F


# ------------------------------------------------------------------ geniş arama (v < AZ_VIDEO olan oyunlar, bütün YouTube)
def oyun_sorgusu(ad):
    return f"{arama_sorgusu(ad)} FPS test 1080p"


def yasak_kanal_mi(ad):
    return TK.kanal_anahtari(ad) in {TK.kanal_anahtari(x) for x in YASAK_KANALLAR}


def hafif_oyunlar(oyunlar, parcalar):
    """Yüksek ayarda, en güçlü işlemciyle, her kartta (HAFIF_KART puanın altındakiler hariç) HAFIF_FPS'in üstünde tahmin
    edilen oyunların kimlikleri: kart farkı az şey anlatır, en son aranırlar."""
    from kanit import yayin_kurali      # kanit de bu modülü içe aktarır
    F = fps_motoru()
    kartlar = sorted((g for g in parcalar.get("gpu", []) if (g.get("puan") or 0) >= HAFIF_KART), key=lambda g: g["puan"])
    cpu = max((c for c in parcalar.get("cpu", []) if c.get("puan")), key=lambda c: c["puan"], default=None)
    if not kartlar or not cpu:
        return set()
    pc = [F.pc_olustur(g, cpu, 32) for g in kartlar]
    return {o["id"] for o in yayin_kurali(oyunlar) if (o.get("min") or o.get("oner")) and all(F.tahmin(o, p, "yuksek", 1080)[0] > HAFIF_FPS for p in pc)}


def genis_sirasi(oyunlar, video_sayisi, depo, bugun, hafif=(), videolu=()):
    """Bütün YouTube'da aranacak oyunlar: önce v=0, sonra v=1, içlerinde popülerlikle; FPS kilidi olan ve hafif oyunlar en
    sonda. Son VIDEO_YOK_GUN günde arananlar (bulunsa da: aynı arama aynı sonucu verir), daha çıkmamış oyunlar ve videolu
    (okunacak videosu bekleyen ya da onaysız okumaları yeterli / çelişen oyunlar) aranmaz."""
    def sira(o):
        return bool(o.get("fpsKilidi")) or o["id"] in hafif, video_sayisi.get(o["id"], 0), o.get("sira", 10 ** 9)
    return sorted((o for o in oyunlar if "id" in o and o.get("ad") and video_sayisi.get(o["id"], 0) < AZ_VIDEO
                   and o["id"] not in videolu and (o.get("cikis") or "") <= bugun
                   and not _gun_once(bugun, depo["aranan"].get(str(o["id"])), VIDEO_YOK_GUN)), key=sira)


# Ön ayarla yapılmamış test: "Optimized Settings", "Best Graphics Settings", modlu oyun
ELENEN_BASLIK = re.compile(r"\boptimi[sz]\w*|\bbest\b.{0,30}\bsettings?\b|\bsettings? guide\b|\bfps boost\b|\b(?:mods?|modded|modpack|reshade)\b", re.I)
OYUN_SATIRI = re.compile(r"^\W*(?:game|oyun)\s*[:\-–]\s*(.+?)\s*$", re.I | re.M)
AYAR_SATIRI = re.compile(r"^\W*(?:(?:graphics?|game|video|in-?game)\s+)?(?:settings?|preset|quality|ayarlar)\s*[:\-–]\s*(.+?)\s*$", re.I | re.M)
# Bölümlerden ayrı bir satırda açık olduğu yazan ölçekleme / kare üretme ("Upscaling: DLSS Quality", "Frame Generation: On")
OLCEK_ACIK = re.compile(r"\b(?:dlss|fsr|xess)\b[^\n]{0,20}\b(?:quality|balanced|performance|on|enabled)\b"
                        r"|\b(?:fg|frame ?gen(?:eration)?)\b[^\n]{0,12}\b(?:on|enabled|x[234]|[234]x)\b", re.I)


def yazan_cozunurluk(baslik, aciklama):
    """Başlıkta (yoksa açıklamada) yazan tek çözünürlük; birden fazlaysa ya da 1080p değilse 0, hiç yazmıyorsa None."""
    for metin in (baslik.lower(), aciklama.lower()):
        bulunan = {c for r, c in COZ if re.search(r, metin)} | ({1080} if FHD_NOTU.search(metin) else set())
        if bulunan:
            return 1080 if bulunan == {1080} else 0
    return None


def tek_ayar_bolumu(aciklama, sure):
    """Bölüm listesi olmayan videoda ayar açıklamada tek değer olarak yazıyorsa ("Settings: High") bütün videoyu kapsayan
    bölüm; yazmıyorsa ya da birden fazlaysa None."""
    satir = AYAR_SATIRI.search(aciklama)
    etiket = bolum_etiketi("1080p " + satir.group(1)) if satir else None
    if not etiket:
        return None
    bulunan = satir.group(1).lower()
    for r, a in AYAR:
        if re.search(r, bulunan):
            bulunan = re.sub(r, " ", bulunan, count=1)
            break
    if any(re.search(r, bulunan) for r, _ in AYAR):
        return None
    return {"bas": 0, "son": sure, "ad_ham": satir.group(1), **etiket, "ayar": "ultra" if etiket["ayar"] == "cok_yuksek" else etiket["ayar"]}


def genis_plani(v, oyun_id, esl, olculen):
    """Bütün YouTube'da bulunan video için (okuma planı, None) ya da (None, elenme nedeni). Oyun ve kart başlıkta, yoksa
    açıklamada; ayar ve 1080p bölüm adında, açıklamada ya da (bölüm listesi yoksa) ekranda; işlemci başlıkta ya da
    açıklamada yazmalı. Oyun eşleştirmesi oyun_basliktan'ın kurallarıyla."""
    sn, sure = v["snippet"], sure_saniye(v["contentDetails"]["duration"])
    baslik, aciklama, kanal_id = sn["title"], sn.get("description") or "", sn.get("channelId")
    if not kanal_id or kanal_id in KANALLAR or yasak_kanal_mi(sn.get("channelTitle")):
        return None, "kanal"
    if sure <= SHORTS_SANIYE or re.search(r"#shorts?\b", baslik + " " + aciklama, re.I):
        return None, "Shorts"
    if sure > GENIS_VIDEO_SANIYE:
        return None, f"{GENIS_VIDEO_SANIYE // 60} dakikadan uzun"
    if ELENEN_BASLIK.search(baslik):
        return None, "ön ayarla yapılmamış test"
    tam, oyun_satiri = baslik, OYUN_SATIRI.search(aciklama)
    if oyun_satiri and esl.oyun_basliktan(baslik, sn.get("publishedAt")) is None and not esl.baska_oyun(baslik, oyun_id, sn.get("publishedAt")):
        tam = f"{oyun_satiri.group(1)} | {tam}"
    kartlar = _kartlar(baslik, esl)
    if not kartlar:
        kartlar = [k for k in [cok_oyunlu_kart(baslik, aciklama, esl)[0]] if k]
        tam = " | ".join(kartlar + [tam])
    if len(kartlar) != 1 or not kartlar[0]:
        return None, "tek ekran kartı yazmıyor"
    p = {**video_plani({**v, "snippet": {**sn, "title": tam}}, kanal_id, esl, olculen, yazan_cozunurluk(baslik, aciklama)),
         "baslik": baslik}
    if p["oyun_id"] != oyun_id:
        return None, "başka oyun"
    if p["durum"] != "oku":
        return None, p["neden"]
    if p["gruplar"] == [None]:
        if yazan_cozunurluk(baslik, aciklama) == 0:
            return None, "1080p değil"
        tek = tek_ayar_bolumu(aciklama, sure)
        if tek and not gonderilir(tek):
            return None, "ölçekleme / kare üretme açık ya da ayar değiştirilmiş"
        if tek:
            p.update(tum=[tek], uygun=[tek], gruplar=[[tek]], tahmini=kesit(tek)[1] - kesit(tek)[0])
    bolumler = {ad for _, ad in bolum_satirlari(aciklama)}
    if not any(OLCEK_ADI.search(ad) for ad in bolumler):       # hangi bölümde açık olduğu belli değil
        diger = "\n".join(x for x in aciklama.splitlines() if not any(r.match(x) for r in BOLUM_RE))
        if OLCEK_ADI.search(re.sub(NATIVE_AA, " ", baslik.lower())) or OLCEK_ACIK.search(re.sub(NATIVE_AA, " ", diger.lower())):
            return None, "ölçekleme / kare üretme açık"
    cpu, ham, ram = cok_oyunlu_islemci(baslik, aciklama, p["gpu"], esl)
    if not cpu:
        return None, "işlemci yazmıyor ya da tanınmıyor"
    return {**p, "cpu": cpu, "cpu_ham": ham, "ram": ram}, None


OLCEK_ADI = re.compile(r"\b(?:dlss|fsr|xess)\b|" + FG.pattern, re.I)


def genis_sec(adaylar, puan, n=GENIS_VIDEO):
    """adaylar: [(plan, kanal kimliği, kanal adı)], arama sırasıyla -> en fazla n video, hepsi farklı kanaldan; mümkünse ilk
    ikisi biri zayıf (ELLE_ZAYIF_KART'ın altındaki önce: tahmini düşürme kuralı onu ister), biri güçlü kart. Bölüm listesi
    olmayan (bütün video gönderilir) ve günlük payı sınırlı RTX 50 / RX 9000 videoları sonda."""
    adaylar = sorted(adaylar, key=lambda a: (yeni_nesil_mi(a[0]), a[0]["gruplar"] == [None]))

    def ayni_kanal(a, b):
        return a[1] == b[1] or TK.kanal_anahtari(a[2]) == TK.kanal_anahtari(b[2])
    zayif = sorted((a for a in adaylar if puan.get(a[0]["gpu"], ZAYIF_KART) < ZAYIF_KART),
                   key=lambda a: puan[a[0]["gpu"]] >= TK.ELLE_ZAYIF_KART)
    guclu = [a for a in adaylar if puan.get(a[0]["gpu"], 0) >= GUCLU_KART]
    secilen = next(([z, g] for z in zayif for g in guclu if not ayni_kanal(z, g)), []) or zayif[:1]
    while len(secilen) < n:
        kalan = [a for a in adaylar if not any(ayni_kanal(a, b) for b in secilen)]
        if not kalan:
            break
        olan = {b[0]["gpu"] for b in secilen}
        secilen.append(next((a for a in kalan if a[0]["gpu"] not in olan), kalan[0]))
    return secilen[:n]


GENIS_ACIKLAMA = ("Geniş arama (arac/youtube_fps.py, 13. madde): aranan {oyun: son arama günü}, aday {oyun: okunmayı bekleyen "
                  "video kimlikleri}, olcumsuz {gün: {ilk N oyun: ölçümü olmayan sayısı}}, celiski {oyun: {kanal: gerçek / tahmin}}. "
                  "Yalnız bu betik yazar.")


def genis_ac(depo, bugun):
    """data/youtube/genis_arama.json: eksik alanlar tamamlanır, süresi geçen aramalar atılır."""
    depo = depo if isinstance(depo, dict) else {}
    return {"aciklama": GENIS_ACIKLAMA,
            "aranan": {o: t for o, t in (depo.get("aranan") or {}).items() if _gun_once(bugun, t, VIDEO_YOK_GUN)},
            "aday": dict(depo.get("aday") or {}), "celiski": dict(depo.get("celiski") or {}),
            "olcumsuz": {g: n for g, n in (depo.get("olcumsuz") or {}).items() if _gun_once(bugun, g, OLCUMSUZ_GUN)}}


def dagilim_sirasi(v):
    """Actions özetindeki dağılım: 0 / 1 / 2-5 / 6+ videolu oyun"""
    return min(v, 2) if v < DOYMUS_VIDEO else 3


def sure_dagit(gem, butce, video_oyun, olcumler):
    """Gönderilen video saniyelerini (yeni ve yeniden okumalar) butce["oyun_saniye"]e oyun başına ekler. Oyunu okunan plandan
    (video_oyun), yoksa videonun ölçümlerinden; CPU karşılaştırması gibi tek oyunu olmayan video sayılmaz."""
    oyunlar = {**{k["video"]: k.get("oyun_id") for k in olcumler if k.get("tur") != "cpu"}, **video_oyun}
    kayit = getattr(gem, "video_saniye", {})
    for vid in list(kayit):
        saniye, oyun = kayit.pop(vid), oyunlar.get(vid)
        if oyun is not None and saniye:
            butce["oyun_saniye"][str(oyun)] = butce["oyun_saniye"].get(str(oyun), 0) + saniye


def oncelik_satirlari(butce, genis_depo, bugun, oyun_ad, olcumler, giren, acik, tahmine_kat):
    """Actions özeti: günün okuma dağılımı, ölçümsüz oyun sayıları ve düne göre farkı, geniş arama (açıksa), çelişen oyunlar,
    en çok süre harcanan 5 oyun. giren: onaysiz_durumu'nun tahmine girebilecek oyunları."""
    def ad(i):
        return oyun_ad.get(int(i), str(i))
    d, sayilar = butce["dagilim"], genis_depo["olcumsuz"].get(bugun, {})
    onceki = max((g for g in genis_depo["olcumsuz"] if g < bugun), default=None)
    fark = {n: s - genis_depo["olcumsuz"][onceki][n] for n, s in sayilar.items() if n in genis_depo["olcumsuz"][onceki]} if onceki else {}
    r = ["", "### Öncelik", "",
         f"Bugün okunan {sum(d)} video: 0 videolu oyundan {d[0]} · 1 videoludan {d[1]} · 2-{DOYMUS_VIDEO - 1} videoludan {d[2]} · "
         f"{DOYMUS_VIDEO}+ videoludan {d[3]}",
         "", "Ölçümsüz oyun: " + " · ".join(
             f"ilk {n}: {s}" + (f" ({fark[n]:+d})" if fark.get(n) else " (0)" if n in fark else "")
             for n, s in sayilar.items()) + (f", {onceki} gününe göre" if onceki else " (önceki gün kaydı yok)")]
    if acik:
        g, videolar = butce["genis"], set(butce["genis"]["video"])
        onay = [k.get("okuma_onayi") for k in olcumler if k.get("onaysiz") and k["video"] in videolar]
        r += ["", f"Geniş arama (bugün): aranan {len(g['aranan'])} oyun, bulunan {g['bulunan']} video, okunan {len(videolar)}; kabul edilen "
                  f"(okuması doğrulanan) {sum(o in ('avg', 'model') for o in onay)} ölçüm, kontrol modelini bekleyen "
                  f"{onay.count('bekliyor')}, tutmayan {onay.count('tutmadi')} · süre {g['saniye'] // 60}/{GENIS_GUNLUK_SANIYE // 60} dk · "
                  f"tahmine girebilecek oyun: {len(giren)}"
                  + (f" ({', '.join(ad(i) for i in sorted(giren, key=ad))})" if giren else "")
                  + ("" if tahmine_kat else "; tahmine_kat kapalı, girmiyor")]
        if g["bulunamayan"]:
            r += ["", f"Geniş aramada videosu bulunamayan {len(g['bulunamayan'])} oyun: " + ", ".join(map(ad, g["bulunamayan"]))]
    if genis_depo["celiski"]:
        r += ["", f"Çelişki (kanalların gerçek / tahmin oranı %{round((TK.ONAYSIZ_KANAL_FARK - 1) * 100)}'ten fazla ayrı, tahmine girmez): "
              + " · ".join(f"{ad(i)} ({', '.join(f'{a} {x}' for a, x in o.items())})" for i, o in genis_depo["celiski"].items())]
    en_cok = sorted(butce["oyun_saniye"].items(), key=lambda x: (-x[1], ad(x[0])))[:5]
    return r + ["", "Bugün en çok süre harcanan 5 oyun: " + (", ".join(f"{ad(i)} {round(s / 60)} dk" for i, s in en_cok) or "—")]


def kart_tahmini(oyun, gpu, cpu, ram, ayar):
    """Uygulamanın 1080p tahmini (yuvarlanmamış); sonucu ekran kartı sınırlamıyorsa None."""
    F = fps_motoru()
    pc = F.pc_olustur(gpu, cpu, ram)
    fps, sinir = F.tahmin(oyun, pc, ayar, 1080)
    ham = F._ham(oyun, pc, ayar, 1080)[0]
    return None if sinir != "gpu" else ham if abs(ham - fps) < 1 else fps    # 3 FPS'te yuvarlama %15 fark demek


def puan_onerileri(olcumler, onayli, kartlar, oyunlar, parcalar):
    """Kabul edilen, ekran kartının sınırladığı en az KART_ONERI_OLCUM ölçümü tahminden (ortanca) KART_ONERI_FARK'tan fazla
    sapan kartlar için önerilen puan. Yalnız rapora yazılır; puan hiçbir yerde değiştirilmez."""
    from kanit import yayin_kurali      # kanit de bu modülü içe aktarır
    gpu, cpu = ({p["ad"]: p for p in parcalar.get(tur, []) if p.get("puan")} for tur in ("gpu", "cpu"))
    oyun = {o["id"]: o for o in yayin_kurali(oyunlar) if "id" in o}
    oranlar = {}
    for k in olcumler:
        if (k.get("gpu") not in kartlar or k["gpu"] not in gpu or not kabul_edilen(k, onayli) or k.get("cpu") not in cpu
                or k["oyun_id"] not in oyun or k.get("olcekleme") != "kapali" or k.get("fg") or k.get("rt")
                or k.get("dlss5") or k.get("sinirli") or not k.get("fps")):
            continue
        t = kart_tahmini(oyun[k["oyun_id"]], gpu[k["gpu"]], cpu[k["cpu"]], k.get("ram") or 16, k["ayar"])
        if t:
            oranlar.setdefault(k["gpu"], []).append((k["fps"] / t, k["video"]))
    sonuc = []
    for kart in kartlar:
        o = oranlar.get(kart, [])
        orta = statistics.median(x for x, _ in o) if o else 1.0
        if len(o) >= KART_ONERI_OLCUM and abs(orta - 1) > KART_ONERI_FARK:
            sonuc.append({"ad": kart, "puan": gpu[kart]["puan"], "oneri": float(f"{gpu[kart]['puan'] * orta ** (1 / 0.9):.3g}"),
                          "olcum": len(o), "video": len({v for _, v in o}), "sapma": round((orta - 1) * 100)})
    return sonuc


def kart_satirlari(depo, videolar, butce, bulunamayan, oneriler):
    """Actions özeti: öncelikli kartların durumu ve puan önerileri."""
    satirlar = ["", f"Öncelikli kartlar (yeni eklenen): bugün {len(butce.get('kart_aranan') or [])}/{KART_GUNLUK_ARAMA} arama, "
                    f"{butce.get('kart_istek', 0)}/{KART_GUNLUK_ISTEK} istek · "
                + (", ".join(f"{k} ({len(videolar.get(k, ()))}/{KART_HEDEF_VIDEO} video, boş arama "
                             f"{d.get('deneme') or 0}/{KART_EN_FAZLA_DENEME})" for k, d in depo["kartlar"].items()) or "liste boş")
                + (f" · bu çalıştırmada videosu bulunamayan: {', '.join(bulunamayan)}" if bulunamayan else "")]
    if oneriler:
        satirlar += ["", "### Puan önerisi", f"En az {KART_ONERI_OLCUM} gerçek ölçümü tahminden "
                     f"%{round(KART_ONERI_FARK * 100)}'den fazla sapan yeni kartlar (puan değiştirilmedi, karar senin):"]
        satirlar += [f"- {o['ad']}: puan {o['puan']:g} → {o['oneri']:g} ({o['olcum']} ölçüm, {o['video']} video; gerçek FPS "
                     f"tahminden %{abs(o['sapma'])} {'yüksek' if o['sapma'] > 0 else 'düşük'})" for o in oneriler]
    return satirlar


def gpu_sinifi(gpu):
    """Kart adı -> öncelik sınıfı. yuksek: GTX 10/16, RTX 20/30, RX 500/5000/6000, Arc A; normal: GTX 900, RTX 40,
    RX 7000; dusuk: RTX 50, RX 9000 (masaüstü ve Laptop aynı); tanınmayan (GT 1030, iGPU, RX 400...) None."""
    g = (gpu or "").upper()
    if re.search(r"\bARC\s*A\d{3}", g):
        return "yuksek"
    m = re.search(r"\b(GTX|RTX)\s*(\d{3,4})\b", g)
    if m:
        n = int(m.group(2))
        if m.group(1) == "GTX":
            return ("normal" if 900 <= n < 1000 else
                    "yuksek" if 1000 <= n < 1100 or 1600 <= n < 1700 else None)
        return {20: "yuksek", 30: "yuksek", 40: "normal", 50: "dusuk"}.get(n // 100) if n >= 1000 else None
    m = re.search(r"\bRX\s*(\d{3,4})\b", g)
    if m:
        n = int(m.group(1))
        return ("yuksek" if 500 <= n < 600 or 5000 <= n < 7000 else
                "normal" if 7000 <= n < 8000 else "dusuk" if 9000 <= n < 10000 else None)
    return None


def gpu_agirligi(p):
    """Planın seçim ağırlığı (iki kartlı laptop videosunda yüksek olanı); CPU karşılaştırma videoları nötr (1.0)."""
    if p.get("tur") == "cpu":
        return 1.0
    return max(GPU_AGIRLIK[gpu_sinifi(k)] for k in (p.get("kartlar") or [p.get("gpu")]))


def yeni_nesil_mi(p):
    """Bütünüyle günlük üst sınıra (YENI_NESIL_GUNLUK) tabi mi: bütün kartları RTX 50 / RX 9000 olan GPU videosu
    (CPU videosu değil). İki kartlı videonun yalnız RTX 50 / RX 9000 istekleri sınıra girer (calistir.oku)."""
    return p.get("tur") != "cpu" and all(gpu_sinifi(k) == "dusuk" for k in (p.get("kartlar") or [p.get("gpu")]))


def plan_oyunlari(p, tum=False):
    """Planın oyunları: GPU videosunda başlıktaki oyun, CPU karşılaştırmasında okunacak (tum=True: bütün uygun)
    bölümlerin oyunları."""
    if p.get("tur") == "cpu":
        bolumler = (p.get("uygun") or []) if tum else [b for g in (p.get("gruplar") or []) for b in (g or [])]
        return {b.get("oyun_id") for b in bolumler if b and b.get("oyun_id") is not None}
    return {p["oyun_id"]} if p.get("oyun_id") is not None else set()


def populer_temizle(depo, gun):
    """Süresi geçen "secilen" kayıtlarını atar."""
    return {"secilen": {a: t for a, t in (depo.get("secilen") or {}).items() if _gun_once(gun, t, POPULER_TEKRAR_GUN)}}


# Geniş aramanın günlük sayaçları: aranan ve bulunamayan oyunlar, bulunan video sayısı, okunan videolar
GENIS_SAYAC = {"saniye": 0, "kontrol_istek": 0, "aranan": (), "bulunamayan": (), "bulunan": 0, "video": ()}


def butce_ac(butce, gun):
    """Bütçe sayaçları: yeni kota gününde sıfırdan başlar; aynı günde eksik alanlar tamamlanır."""
    if butce.get("tarih") != gun:
        butce = {"tarih": gun, "saniye": 0, "cpu_saniye": 0, "cpu_istek": 0, "istek": 0,
                 "populer": 0, "populer_oyunlar": [], "populer_kanal": {}, "arama": 0, "yeni_nesil": 0,
                 "gpu_dagilim": {}, "model_istek": {}, "model_dolu": {}, "ornek_istek": 0, "kanal_dogrulama": 0,
                 "kanal_istek": {}, "laptop_saniye": 0, "yt_birim": 0, "kart_aranan": [], "kart_istek": 0,
                 "oyun_video": {}, "oyun_saniye": {}, "dagilim": [0, 0, 0, 0], "genis": dict(GENIS_SAYAC)}
    else:
        for a in ("saniye", "cpu_saniye", "cpu_istek", "istek", "populer", "arama", "yeni_nesil", "ornek_istek",
                  "kanal_dogrulama", "laptop_saniye", "yt_birim", "kart_istek"):
            butce.setdefault(a, 0)
        butce.setdefault("kart_aranan", [])
        butce.setdefault("oyun_video", {})
        butce.setdefault("oyun_saniye", {})
        butce.setdefault("dagilim", [0, 0, 0, 0])
        butce["genis"] = {**GENIS_SAYAC, **(butce.get("genis") or {})}
        butce.setdefault("populer_oyunlar", [])
        butce.setdefault("gpu_dagilim", {})
        butce.setdefault("model_istek", {})
        butce.setdefault("model_dolu", {})
        butce.setdefault("kanal_istek", {})
    return butce


def kota_dolu_mu(butce, gun):
    """Bu kota gününde bütün modellerin günlük sınırı, günlük toplam istek sınırı (GUNLUK_ISTEK) ya da günlük video
    süresi (GUNLUK_VIDEO_SANIYE) daha önce dolduysa True: iş YouTube'a ve Gemini'ye gitmeden biter."""
    return butce.get("tarih") == gun and (bool(butce.get("dolu")) or butce.get("istek", 0) >= GUNLUK_ISTEK
                                          or butce.get("saniye", 0) >= GUNLUK_VIDEO_SANIYE)


# "Oyun listede yok" videolarından otomatik oyun isteği (data/youtube/oyun_istekleri.json -> arac/gunluk.py
# istenen_oyunlar: uygulamadaki "Oyun iste" ile aynı akış; Steam'de bulunamazsa sessizce atlanır).
ISTENEN = os.path.join(KLASOR, "oyun_istekleri.json")
ISTEK_GUN = 30                     # bu kadar gün içinde görülen adlar istenir (uygulama istekleriyle aynı pencere)
KONSOL = re.compile(r"\b(ps5|ps4|playstation|xbox|series [xs]|switch ?2?|steam deck|rog ally|legion go|console)\b",
                    re.I)
# PC'de çıkmamış / çıkmayacak oyunlar: istek açılmaz
PC_DISI = re.compile(r"\b(gta ?(6|vi)|grand theft auto ?(6|vi))\b", re.I)
# Oyun adı değil, video yorumu / teknik konu: "AMD has Finally Done it", "FSR 4.1 is a Game Changer", "Worth Buying"
YORUM = re.compile(r"\b(i|my|you|can it|is it|what|how|why|worth|finally|years? old|years? later|games|gpus?|igpu"
                   r"|pc|dlss|fsr|xess|tested|testing|optimi[sz]ed|requirements?|minimum|recommended|vs|fps"
                   r"|benchmark|settings|\d{3,4}p|4k|season \d+)\b")


# Donanım inceleme / karşılaştırma videosu: başlıkta kart / işlemci adı + bu sözcükler ("GeForce 8800 GTX - 20 Years
# of a Legend", "RTX 5070 Review", "RX 9070 XT vs RTX 5070"). Oyun isteği üretmez.
DONANIM = re.compile(r"\b(geforce|radeon|nvidia|amd|intel|ryzen|core ?i[3579]|(?:gtx|rtx|rx|hd|gt) ?\d{3,4}|"
                     r"arc ?[ab]\d{3}|\d{4} ?(?:ti|xtx|xt|super))\b", re.I)
INCELEME = re.compile(r"\b(legend(ary)?|reviews?|vs\.?|versus|years?|unboxing|retrospective|anniversary|history|"
                      r"revisit(ed)?|tested in \d+ games)\b", re.I)


def donanim_incelemesi(baslik):
    return bool(DONANIM.search(baslik or "") and INCELEME.search(baslik or ""))


def oyun_adi_basliktan(baslik, esl):
    """Listede olmayan oyunun adı (istek metni, normal()) ya da None. Oyun, ekran kartı bölümünün hemen yanındaki
    başlık bölümüdür: kart başta ise ondan sonraki ("RTX 4060 - Gears of War: E-Day - ..."), değilse başlığın ilk
    bölümü ("Godfall - RTX 3070 + i9 10900K - ...", "Call of Duty: Warzone - Rebirth Island - RTX 3080 ..."). ":" sonrası sürüm eki ve sondaki "beta/demo" atılır ("STALKER 2:
    Update 2.0" -> "stalker 2"). Konsol videoları, PC'de olmayan oyunlar (GTA 6) ve yorum cümleleri None."""
    if KONSOL.search(baslik or "") or PC_DISI.search(baslik or "") or donanim_incelemesi(baslik):
        return None
    parcalar = [p.strip() for p in re.split(r"\s+[-–—|]\s+|\|", baslik or "") if p.strip()]
    kart = next((i for i, p in enumerate(parcalar) if esl.gpu_basliktan(p)), None)
    if kart is None or len(parcalar) < 2:
        return None
    parca = parcalar[1] if kart == 0 else parcalar[0]
    parca = re.split(r"\s[(\[]|[!?]|\.{2,}|…", parca)[0].strip(" :-–—")
    if esl.gpu_basliktan(parca) or esl.cpular_basliktan(parca) or DONANIM.search(parca):
        return None     # "oyun" bölümü bir donanım adı (listede olmayan eski kartlar dahil: "GeForce 8800 GTX")
    ad = re.split(r"\s*:\s*", parca, maxsplit=1)
    if len(ad) == 2 and EK.match(normal(ad[1]) + " "):
        parca = ad[0]
    metin = re.sub(r"( (beta|demo|early access))+$", "", normal(parca))
    if not (3 <= len(metin) <= 80) or not re.search(r"[a-z]", metin) or len(metin.split()) > 8 or YORUM.search(metin):
        return None
    return metin


def istek_kaydet(depo, metin, bugun):
    """depo: {metin: son görülme günü}. ISTEK_GUN'den eski kayıtlar atılır. Yeni bir ad eklendiyse True."""
    yeni = metin not in depo
    depo[metin] = bugun
    sinir = (datetime.date.fromisoformat(bugun) - datetime.timedelta(days=ISTEK_GUN)).isoformat()
    for m in [m for m, g in depo.items() if g < sinir]:
        del depo[m]
    return yeni


def laptop_dogrulama_satiri(ad, d):
    """Laptop kanalının topluluk doğrulama ilerlemesi (Günlük hesaplar, ayar.json "topluluk")."""
    return (f"\n{ad}: {(d.get('topluluk') or {}).get('cakisma', 0)}/{TK.KANAL_EN_AZ_CAKISMA} çakışma (topluluk)"
            + (f", medyan fark %{d['topluluk']['medyan_fark'] * 100:.0f}"
               if (d.get("topluluk") or {}).get("medyan_fark") is not None else "") + f" · durum: {d['durum']}")


def gpu_dagilim_satiri(butce):
    """Günlük özet satırı: bugün Gemini'ye giden isteklerin kart sınıfına göre dağılımı."""
    d = butce.get("gpu_dagilim", {})
    ek = [f"{ad}: {d[a]}" for a, ad in (("diger", "diğer kart"), ("cpu", "CPU videosu (sınırsız)")) if d.get(a)]
    return (f"GPU dağılımı bugün: GTX/RTX20-30: {d.get('yuksek', 0)}, RTX40/RX7000: {d.get('normal', 0)}, "
            f"RTX50/RX9000: {butce.get('yeni_nesil', 0)}/{YENI_NESIL_GUNLUK}" + (" · " + ", ".join(ek) if ek else ""))


def calistir(adet=3, sure_dk=None):
    """adet: en fazla okunacak video; sure_dk: çalıştırmanın süre sınırı (dakika). Tek çalıştırma günlük model /
    video sınırlarına ya da süre sınırına ulaşana kadar okur (GitHub'ın atladığı zamanlanmış çalışmalar kayıp olmaz);
    her ARA_KAYIT videoda bir dosyalar ara kaydedilir."""
    basla = time.monotonic()
    yt_anahtar, gem_anahtar = os.environ.get("YT_API_KEY"), os.environ.get("GEMINI_API_KEY")
    if not yt_anahtar or not gem_anahtar:
        sys.exit("YT_API_KEY ve GEMINI_API_KEY gerekli (GitHub Secrets).")
    kota = kota_gunu()
    butce = _oku(BUTCE, {})
    if kota_dolu_mu(butce, kota):
        # Bugünün Gemini sınırı daha önceki bir çalıştırmada doldu: YouTube kotası ve istek harcamadan bitir
        ozet_yaz(f"# YouTube FPS okuma — {datetime.date.today().isoformat()}\n\nGemini'nin bugünkü sınırı "
                 f"({kota}, Pasifik saati; günlük toplam {GUNLUK_ISTEK} istek) daha önceki bir çalıştırmada doldu; "
                 "hiç istek atılmadı. Sınır Türkiye saatiyle 11:00'de (yazın 10:00) sıfırlanır.")
        cikti_yaz(yeni_olcum=0, yeni_istek=0)
        return
    butce = butce_ac(butce, kota)
    # Okuyucu (Flash-Lite) + örneklem kontrol modelleri; her modelin günlük sınırı ayrı (MODEL_GUNLUK)
    yt = YouTube(yt_anahtar)
    yt_onceki = butce["yt_birim"]      # bugünün önceki çalıştırmalarının YouTube birimi (kota da Pasifik gününe göre)
    # Arşivin tamamı gezilir; bugünkü %60 pay (kalan aramalar ayrıldıktan sonra) buna yetmezse kısa gezilir
    bugun = datetime.date.today().isoformat()
    yeni_gpu = (_oku(YENI_PARCALAR, {}) or {}).get("gpu") or []
    kart_depo = kart_listesi(_oku(ONCELIKLI_KARTLAR, {}), yeni_gpu, bugun)
    genis, genis_depo = butce["genis"], genis_ac(_oku(GENIS, {}), bugun)

    def kart_arama_hakki():
        return min(KART_GUNLUK_ARAMA - len(butce["kart_aranan"]),
                   len(aranacak_kartlar(kart_depo, butce["kart_aranan"], bugun)))

    sayfa_siniri = (EN_FAZLA_SAYFA if yt_onceki + TAM_GEZME_BIRIM
                    + (max(0, GUNLUK_ARAMA - butce["arama"]) + max(0, kart_arama_hakki())) * ARAMA_BIRIM
                    <= YT_GUNLUK_BIRIM else KISA_SAYFA)
    gem = Gemini(gem_anahtar, istek_hakki=GUNLUK_ISTEK - butce["istek"], zincir=[OKUYUCU_MODEL],
                 kontrolcular=KONTROL_MODELLERI,
                 model_hakki={m: max(0, n - butce["model_istek"].get(m, 0)) for m, n in MODEL_GUNLUK.items()},
                 gunluk_sayac=butce["model_istek"], dolu_kaydi=butce["model_dolu"], kaydet=lambda: _yaz(BUTCE, butce))
    oyunlar_listesi = _oku(os.path.join(KOK, "yayin", "oyunlar.json"), [])
    parcalar = _oku(os.path.join(KOK, "yayin", "parcalar.json"), {"gpu": [], "cpu": []})
    puan = kart_puanlari(parcalar)
    esl = Eslestirici(oyunlar_listesi, parcalar)
    oyun_sira = {o["id"]: o.get("sira", 10 ** 9) for o in oyunlar_listesi if "id" in o}
    olcumler, islenen, hatalar = _oku(OLCUMLER, []), set(_oku(ISLENEN, [])), _oku(HATALAR, {})
    kalici = {v for v, h in hatalar.items() if h.get("sayi", 0) >= EN_FAZLA_HATA}
    kilit_yeni = kismi_kilit_isaretle(olcumler)     # kısmi FPS kilidi: eski okumalar da (k'ya girmez)
    # günlük işin çelişki denetimi (arac/celiski.py): durum burada kalıcı olur, 3. adımda güçlü modelle yeniden okunur
    celisen_yeni = TK.celiski_isaretle(olcumler, os.path.join(os.path.dirname(OLCUMLER), TK.CELISKILER))
    olculen = {(k["video"], k["bas"]) for k in olcumler if k.get("tur") != "cpu"}
    olculen_cpu = {(k["video"], k["bas"], k["cpu"]) for k in olcumler if k.get("tur") == "cpu" and k.get("cpu")}
    olc_depo = _oku(OLCEKLEME, {})
    istenen = _oku(ISTENEN, {})
    yeni_istek = []
    havuz = populer_havuz(oyunlar_listesi)
    havuz_id = {o["id"] for o in havuz}
    oyun_ad = {o["id"]: o.get("ad", str(o["id"])) for o in oyunlar_listesi if "id" in o}
    pop_depo = populer_temizle(_oku(POPULER, {}), bugun)
    pop_yeni_nesil = []     # videosu yalnız günlük payı dolmuş RTX 50 / RX 9000 kartlarla olan popüler oyunlar

    rapor = [f"# YouTube FPS okuma — {bugun}",
             f"Okuyucu model: `{gem.model}` · örneklem kontrolü: "
             + (", ".join(f"`{m}`" for m in getattr(gem, "kontrolcular", None) or []) or "—")
             + f" · bugünkü istek hakkı: {gem.istek_hakki}/{GUNLUK_ISTEK}", ""]
    ayar = _oku(AYAR_DOSYA, None)
    if isinstance(ayar, dict) and not ayar.get("ram_islemci_duzeltme"):
        try:
            s = tek_seferlik_duzeltme(olcumler, yt, kart_bellekleri(), bugun)
            _yaz(OLCUMLER, olcumler)                     # işaretten önce: yarıda kalan çalıştırmada da kaybolmasın
            ayar["ram_islemci_duzeltme"] = bugun         # bir daha çalışmaz
            _yaz(AYAR_DOSYA, ayar)
            rapor += tek_seferlik_satirlari(s) + [""]
        except Exception as e:  # noqa: BLE001 - tek seferlik kontrol okumayı durdurmamalı; sonraki çalıştırmada denenir
            rapor += [f"- Tek seferlik RAM / işlemci kontrolü yapılamadı ({type(e).__name__})", ""]
    if isinstance(ayar, dict) and not ayar.get("gta5_surum_duzeltme"):
        try:
            s = gta5_surum_duzelt(olcumler, yt)
            _yaz(OLCUMLER, olcumler)
            ayar["gta5_surum_duzeltme"] = bugun
            _yaz(AYAR_DOSYA, ayar)
            rapor += gta5_surum_satirlari(s) + [""]
        except Exception as e:  # noqa: BLE001 - yukarıdaki gibi: okuma sürer, sonraki çalıştırmada denenir
            rapor += [f"- GTA V sürüm ayrımı yapılamadı ({type(e).__name__})", ""]
    if isinstance(ayar, dict) and not ayar.get("kart_surumu_duzeltme"):
        try:
            s = kart_surumu_duzelt(olcumler, yt, esl)
            _yaz(OLCUMLER, olcumler)
            ayar["kart_surumu_duzeltme"] = bugun
            _yaz(AYAR_DOSYA, ayar)
            rapor += kart_surumu_satirlari(s) + [""]
        except Exception as e:  # noqa: BLE001 - yukarıdaki gibi: okuma sürer, sonraki çalıştırmada denenir
            rapor += [f"- Kart sürümü düzeltmesi yapılamadı ({type(e).__name__})", ""]
    if isinstance(ayar, dict) and set(ESKI_SURUM) - set(ayar.get("eski_surum_bakilan") or ()):
        try:
            s = eski_surum_isaretle(olcumler, yt, ayar.get("eski_surum_bakilan") or ())
            _yaz(OLCUMLER, olcumler)
            ayar["eski_surum_bakilan"] = sorted(ESKI_SURUM)      # listeye yeni oyun eklenirse yalnız ona bakılır
            _yaz(AYAR_DOSYA, ayar)
            rapor += eski_surum_satirlari(s) + [""]
        except Exception as e:  # noqa: BLE001 - yukarıdaki gibi: okuma sürer, sonraki çalıştırmada denenir
            rapor += [f"- Yenilenen oyunların eski ölçümlerine bakılamadı ({type(e).__name__})", ""]
    try:
        # İşlemcisi boş eski ölçümler düzeltilmiş eşleştirmeyle yeniden işlenir (kalibrasyona girebilsinler)
        cpu_satiri = cpu_tamamla_satiri(cpu_tamamla(olcumler, esl, yt))
    except Exception as e:  # noqa: BLE001 - yeniden eşleştirme okumayı durdurmamalı
        cpu_satiri = f"- İşlemcisi boş ölçümler yeniden eşleştirilemedi ({e})"
    if cpu_satiri:
        rapor += [cpu_satiri, ""]
    cok_acik, cok_depo = isinstance(ayar, dict) and ayar.get("cok_oyunlu") is True, _oku(COK_OYUNLU, {})
    if cok_acik and not ayar.get("cok_oyunlu_geri_alma"):
        try:
            sayi = cok_oyunlu_geri_al(islenen, olcumler, yt, esl)
            _yaz(ISLENEN, sorted(islenen))
            ayar["cok_oyunlu_geri_alma"] = bugun
            _yaz(AYAR_DOSYA, ayar)
            rapor += [f"- Çok oyunlu videolar: yanlışlıkla işlendi sayılmış {sayi} video yeniden değerlendirilecek", ""]
        except Exception as e:  # noqa: BLE001 - yukarıdaki gibi: okuma sürer, sonraki çalıştırmada denenir
            rapor += [f"- Çok oyunlu videolar geri alınamadı ({type(e).__name__})", ""]
    atlanan = []
    yeni = []
    lite_kapali = {a for a, s in lite_orneklem_ozeti(olcumler, bugun).items() if s["kapali"]}
    kontrol_dolu = set()     # Lite'ın okumadığı kanallar için kontrol modellerinin bütçesi bu pencerede bitti
    durum = {"okunan": 0, "dur": False}   # okunan: Gemini'ye gönderilen video sayısı (adet bununla sınırlı)
    onayli = set(onayli_kanallar())
    durdurulan = durdurulan_kanallar()
    istek_olcumleri = [k for k in olcumler if k.get("kanal") not in durdurulan]    # yeniden okunabilecek kayıtlar
    elle_okunan = elle_sayilanlar(olcumler, onayli, oyunlar_listesi, parcalar)
    elle_video = elle_videolar()
    sayim = kapsam_sayimi(olcumler, onayli, elle_okunan)      # her okumadan sonra yenilenir (sayim_yenile)
    kart_tamamla(kart_depo, kart_videolari(olcumler, onayli), bugun)
    kart_bulunamayan = []
    # onaylı kanallarda ölçümü ("kontrol" dahil) ya da okunabilir bekleyen videosu olan oyunlar
    videosu_olan = {k["oyun_id"] for k in olcumler if k.get("kanal") in onayli and k.get("oyun_id") is not None}

    # Canlı oyunlar: kabul edilen ölçümlerin videolarından hangileri son ESKI_VIDEO_YIL yıldan? Tarihler API'den alınır,
    # yalnız bellekte kalır.
    canli = canli_oyunlar()
    yeni_videolar = set()
    canli_video = sorted({k["video"] for k in olcumler if k.get("oyun_id") in canli and kabul_edilen(k, onayli)})
    for i in range(0, len(canli_video), 50):
        yeni_videolar |= {v["id"] for v in yt.detaylar(canli_video[i:i + 50])
                          if yeni_video_mu(v["snippet"].get("publishedAt"), bugun)}

    def yeni_olcumler():
        return [k for k in olcumler + yeni if k["video"] in yeni_videolar and kabul_edilen(k, onayli)]

    def guncel_say():
        sayim["guncel"] = {}
        for k in yeni_olcumler():
            sayim["guncel"][k["oyun_id"]] = sayim["guncel"].get(k["oyun_id"], 0) + 1

    guncel_say()

    def canli_yeni(p):
        """Yeni ölçümü az olan canlı oyunun yeni videosu mu?"""
        return (p.get("oyun_id") in canli and sayim["guncel"].get(p["oyun_id"], 0) < CANLI_HEDEF
                and yeni_video_mu(p.get("yayin"), bugun))

    def sayim_yenile():
        sayim.update(kapsam_sayimi(olcumler + yeni, onayli, elle_okunan))
        guncel_say()

    oyun_cikis = {o["id"]: o.get("cikis") for o in oyunlar_listesi if "id" in o}

    def bugun_okunan(oyun_id):
        """Oyunun bugün okunan videoları"""
        return butce["oyun_video"].get(str(oyun_id), [])

    def gunluk_doldu(p):
        """Oyunun bugün OYUN_GUNLUK_VIDEO başka videosu okundu mu? (yarım kalan video aynı gün sürebilir)"""
        okunan = bugun_okunan(p.get("oyun_id"))
        return p.get("tur") != "cpu" and p["vid"] not in okunan and len(okunan) >= OYUN_GUNLUK_VIDEO

    def bekletme(p):
        neden = None if canli_yeni(p) else bekletme_nedeni(p, sayim, puan, bugun, oyun_cikis)
        return neden or ("gunluk" if gunluk_doldu(p) else None)

    def doymus_kart_videosu(kart):
        """Kartın, videosu yeten oyunlardaki farklı video sayısı ("kontrol" kalan okuma da sayılır)"""
        return len({k["video"] for k in olcumler + yeni + elle_okunan if k.get("gpu") == kart and k.get("tur") != "cpu"
                    and sayim["video"].get(k.get("oyun_id"), 0) >= DOYMUS_VIDEO})

    def kart_istisnasi(p, acik_kartlar):
        """Doymuş oyunun videosu yine de okunur mu: ölçümü gereken (öncelikli ya da az temsil edilen) kartın doymamış oyunda
        okunabilir videosu (acik_kartlar) yok ve doymuş oyunlardan DOYMUS_KART_VIDEO'dan az videosu var."""
        return not gunluk_doldu(p) and any(
            (k in kart_depo["kartlar"] or az_temsil_mi({"gpu": k})) and k not in acik_kartlar
            and doymus_kart_videosu(k) < DOYMUS_KART_VIDEO for k in plan_kartlari(p))

    video_oyun = {}   # bu çalıştırmada okunan video -> oyun (sure_dagit)
    denenen = set()   # bu çalıştırmada planı çıkarılan videolar (öncelikli geçişte bakılanlar tekrar bakılmaz)

    def cok_depo_yaz():
        if cok_depo:
            _yaz(COK_OYUNLU, dict(sorted(cok_depo.items())))

    def ara_kayit():
        """Uzun çalıştırma iş süresi sınırında kesilirse emek kaybolmasın: ölçümler, işlenenler, hatalar, bütçe."""
        anahtar = lambda k: (k.get("tur") == "cpu", k["video"], k["bas"], k.get("cpu") if k.get("tur") == "cpu" else None)  # noqa: E731
        yeni_a = {anahtar(k) for k in yeni}
        _yaz(OLCUMLER, tekillestir([k for k in olcumler if anahtar(k) not in yeni_a] + yeni))
        _yaz(ISLENEN, sorted(islenen))
        _yaz(HATALAR, dict(sorted(hatalar.items())))
        cok_depo_yaz()
        _yaz(GENIS, genis_depo)
        butce["yt_birim"] = yt_onceki + yt.birim
        sure_dagit(gem, butce, video_oyun, olcumler)
        _yaz(BUTCE, butce)

    def planla(v, kanal_id, kanal_tur, istek_ac=True):
        """Videonun okunacak planları [(plan, bağlantı)]: tek oyunlu videoda en fazla bir, çok oyunluda oyun başına bir.
        Okunmayacaksa atlanana yazar (ve gerekirse oyun isteği açar), boş liste döner.
        istek_ac=False: listede olmayan oyun için istek açılmaz (kanal arşivinin eski sayfaları)."""
        p = cpu_video_plani(v, kanal_id, esl, olculen_cpu) if kanal_tur == "cpu" else video_plani(v, kanal_id, esl, olculen)
        if p.get("cok_oyunlu"):
            p = cok_oyunlu_plan(v, kanal_id, esl, olculen, cok_depo) if cok_acik else {**p, "neden": "çok oyunlu video (okuması kapalı)"}
        vid = p["vid"]
        denenen.add(vid)
        if kanal_tur != "cpu":
            olcekleme_kaydet(olc_depo, p["oyun_id"], vid, p["teknik"])
        link = f"https://youtu.be/{vid}"
        if p["durum"] == "oku":
            planlar = p.get("planlar") or [p]
            for x in planlar:
                if kanal_id in onayli and bekletme(x) != "cikis":
                    videosu_olan.update(plan_oyunlari(x))
            return [(x, link) for x in planlar]
        ad = vid if p["neden"] == SURUM_BELIRSIZ else p["baslik"][:80]      # sürüm kararında başlık loga yazılmaz
        atlanan.append(f"- atlandı: [{ad}]({link}) — {p['neden']}")
        if p["durum"] == "bitti":
            islenen.add(vid)
            hatalar.pop(vid, None)
        elif (istek_ac and kanal_tur != "cpu" and p.get("gpu") and not p.get("oyun_id") and not p.get("cok_oyunlu")
              and kanal_id not in KANAL_LAPTOP and kanal_id not in ISTEK_ACMAYAN):
            # (laptop kanalı: listede olmayan oyunun videosu okunmaz, oyun isteği de açılmaz)
            metin = oyun_adi_basliktan(p["baslik"], esl)
            if metin and istek_kaydet(istenen, metin, bugun):
                yeni_istek.append(metin)
        return []

    def oku(p, link, kanal_id, kanal_tur):
        """Bir videoyu okur, raporlar. Dönüş: None (devam), "kanal" (bu kanal bitti), "dur" (çalıştırma bitti)."""
        vid = p["vid"]
        if kanal_id in durdurulan:      # bu kanala istek harcanmaz
            return None
        if kanal_tur != "cpu" and not canli_yeni(p):
            p = eksik_grup_bolumleri(p, sayim, puan)
        if p.get("modeller"):
            if kanal_id in kontrol_dolu:      # kontrol modellerinin bütçesi bu çalıştırmada bitti
                return None
        elif kanal_id in KANAL_MODELLER and kanal_tur != "cpu":
            # yalnız izinli modellerle (Lite asla), günlük payı içinde; pay bitince video yarın sürer
            if kanal_id in kontrol_dolu:
                return None
            pay = KANAL_GUNLUK_ISTEK.get(kanal_id)
            if pay is not None:
                kalan_pay = pay - butce["kanal_istek"].get(kanal_id, 0)
                if kalan_pay <= 0:
                    return None
                if len(p["gruplar"]) > kalan_pay:
                    p = {**p, "gruplar": p["gruplar"][:kalan_pay], "kismi": True}
            p = {**p, "modeller": list(KANAL_MODELLER[kanal_id])}
        elif kanal_tur != "cpu" and kanal_id in lite_kapali and getattr(gem, "kontrolcular", None):
            # Lite koruması: bu kanal kontrol modelleriyle (3.8 Flash + Hydrogen bütçesi) okunur
            if kanal_id in kontrol_dolu:
                return None
            p = {**p, "modeller": list(gem.kontrolcular)}
        if durum["okunan"] >= adet:
            return "dur"
        if sure_dk and time.monotonic() - basla > sure_dk * 60:
            rapor.append(f"- Çalıştırma süre sınırına ({sure_dk} dk) ulaştı; kalan videolar sonraki çalıştırmada.")
            return "dur"
        if durum["okunan"] and durum["okunan"] % ARA_KAYIT == 0:
            ara_kayit()
        if butce["istek"] >= GUNLUK_ISTEK:
            rapor.append(f"- Günlük toplam {GUNLUK_ISTEK} Gemini isteği doldu, kalanlar yarın.")
            return "dur"
        if butce["saniye"] + p["tahmini"] > GUNLUK_VIDEO_SANIYE:
            rapor.append("- Günlük ücretsiz Gemini video süresi doldu, kalanlar yarın.")
            durum["sure_doldu"] = True
            return "dur"
        siniflar = ["cpu" if p.get("tur") == "cpu" else (gpu_sinifi(grup_karti(g, p)) or "diger")
                    for g in p["gruplar"]]
        yarim = False       # RTX 50 / RX 9000 istekleri bugün atlandı: video bitmiş sayılmaz, kalanı yarın
        if "dusuk" in siniflar and butce["yeni_nesil"] + siniflar.count("dusuk") > YENI_NESIL_GUNLUK:
            if all(s == "dusuk" for s in siniflar):
                return None     # RTX 50 / RX 9000 günlük payı doldu: bütçe harcanmaz, video yarın yine aday
            p = {**p, "gruplar": [g for g, s in zip(p["gruplar"], siniflar) if s != "dusuk"]}
            siniflar, yarim = [s for s in siniflar if s != "dusuk"], True
        istek = len(p["gruplar"])
        p_oyunlar = plan_oyunlari(p) & havuz_id
        populer = bool(p_oyunlar) and kanal_id in KANALLAR     # onaysız kanalın kart videosu popüler kotaya sayılmaz
        if p.get("populer_kota") and butce["populer"] + istek > POPULER_EN_FAZLA:
            # popüler kota (arama ile bulunan) evresinin üst sınırı; kapsam sırası (onaylı kanalların bekleyen
            # videoları, ölçümsüz popüler oyunlar önce) bu sınıra takılmaz: tek çalıştırma sınırlara kadar okur
            return None
        if kanal_tur == "cpu" and (butce["cpu_saniye"] + p["tahmini"] > CPU_GUNLUK_SANIYE
                                   or butce["cpu_istek"] + istek > CPU_GUNLUK_ISTEK):
            rapor.append("- Günlük CPU video payı (2 saat / 6 istek) doldu, kalan CPU videoları yarın.")
            return "kanal"
        durum["okunan"] += 1
        if p.get("oyun_id") in canli and yeni_video_mu(p.get("yayin"), bugun):
            yeni_videolar.add(vid)
        oncelikli = " · _önceki pencerede geçici hata aldı, önce denendi_" if hatalar.get(vid, {}).get("gecici") else ""
        if kanal_tur == "cpu":
            rapor.extend(["", f"## [{p['baslik']}]({link}) (CPU)",
                          f"Kart: **{p['gpu']}** · İşlemciler: {', '.join(p['cpular'])} · RAM: {p['ram'] or '?'} GB"
                          f" · {len(p['uygun'])} bölüm, {istek} istek · Kanal: {KANALLAR.get(kanal_id, kanal_id)}"
                          + oncelikli,
                          "", "| Bölüm | FPS | 1% low | Okuma | Durum |", "|---|---|---|---|---|"])
        else:
            rapor.extend(["", f"## [{p['baslik']}]({link})",
                          f"Kart: **{' + '.join(p.get('kartlar') or [p['gpu']])}**"
                          + (" (" + ", ".join(f"{k}: {w} W" for k, w in KANAL_LAPTOP[kanal_id].values()
                                              if k in (p.get("kartlar") or [])) + ")" if kanal_id in KANAL_LAPTOP else "")
                          + (" · _RTX 50 / RX 9000 bölümleri günlük pay dolduğu için yarın_" if yarim else "")
                          + f" · İşlemci: {p['cpu'] or p['cpu_ham'] or '?'} · RAM: {p['ram'] or '?'} GB"
                          + (f" · {len(p['uygun'])} bölüm, {istek} istek" if p["uygun"]
                             else " · _bölümleri Gemini videodan buldu_")
                          + f" · Kanal: {KANALLAR.get(kanal_id) or p.get('kanal_adi') or kanal_id}" + oncelikli,
                          "", "| Bölüm | FPS | 1% low | Okuma | Durum |", "|---|---|---|---|---|"])
        print(f">> {durum['okunan']}/{adet} okunuyor: {p['baslik'][:70]} ({p['sure'] // 60} dk, {istek} istek)",
              flush=True)
        once, once_istek = gem.gonderilen, gem.istek
        s = cpu_video_oku(gem, p, kanal_id, bugun, esl) if kanal_tur == "cpu" else video_oku(gem, p, kanal_id, bugun)
        harcanan_sn = gem.gonderilen - once
        butce["saniye"] += harcanan_sn
        if kanal_tur != "cpu" and laptop_plani_mi(p):
            butce["laptop_saniye"] += harcanan_sn
        if kanal_tur != "cpu" and harcanan_sn:
            okunan_ = butce["oyun_video"].setdefault(str(p["oyun_id"]), [])
            video_oyun[vid] = p["oyun_id"]
            if vid not in okunan_:
                okunan_.append(vid)
                butce["dagilim"][dagilim_sirasi(sayim["video"].get(p["oyun_id"], 0))] += 1
        butce["istek"] += gem.istek - once_istek
        if kanal_id in KANAL_MODELLER:
            butce["kanal_istek"][kanal_id] = butce["kanal_istek"].get(kanal_id, 0) + gem.istek - once_istek
        if populer:
            butce["populer"] += gem.istek - once_istek
            for oid in sorted(p_oyunlar):
                if oid not in butce["populer_oyunlar"]:
                    butce["populer_oyunlar"].append(oid)
                butce.setdefault("populer_kanal", {})[str(oid)] = KANALLAR.get(kanal_id, kanal_id)
                pop_depo.setdefault("secilen", {})[str(oid)] = bugun
        if kanal_tur == "cpu":
            butce["cpu_saniye"] += harcanan_sn
            butce["cpu_istek"] += gem.istek - once_istek
        # giden istekler grup sırasıyla sınıflara yazılır (tekrar denemeler son gruba)
        for i in range(gem.istek - once_istek):
            sinif = siniflar[min(i, len(siniflar) - 1)]
            butce["gpu_dagilim"][sinif] = butce["gpu_dagilim"].get(sinif, 0) + 1
            butce["yeni_nesil"] += sinif == "dusuk"
        if kanal_id not in KANALLAR:
            onaysiz_isaretle(s["kayitlar"], p.get("kanal_adi"))
        yeni.extend(s["kayitlar"])
        if s.get("bakilan"):
            cok_depo.setdefault(vid, {}).update({str(b): n for b, n in sorted(s["bakilan"].items())})
        # sıra kontrolü önceki çalıştırmalarda ölçülmüş bölümlerle birlikte (CPU videoları hariç)
        if kanal_tur != "cpu":
            sira_kontrol([k for k in olcumler + yeni if k["video"] == vid])
        for k in s["kayitlar"]:
            if k.get("onaysiz") and "ayar sırası tutarsız" in (k.get("not") or ""):
                k["okuma_onayi"] = "tutmadi"
                k.pop("kesit", None)
            etiket = s["adlar"].get(k["bas"], "?")
            if k.get("tur") == "cpu":
                etiket = f"{etiket} ({k['cpu']})"
            rapor.append(f"| {etiket} | {k['fps']} | {k['low1'] or '—'} | {k['okuma']} | "
                         f"{k['durum']}{' (' + k['not'] + ')' if k.get('not') else ''} |")
        rapor.extend(s["satirlar"])
        if s["limit"] and p.get("modeller"):
            # kontrol modellerinin bütçesi bitti: yalnız Lite'ın okumadığı kanal durur, diğer kanallar Lite'la sürer
            kontrol_dolu.add(kanal_id)
            rapor.extend([f"| — | 3.8 Flash + Hydrogen bütçesi doldu; bu kanalın kalan videoları yarın | | | |"])
            if not s["kayitlar"]:
                durum["okunan"] -= 1
            return None
        if s["limit"]:
            rapor.extend(["| — | Gemini sınırı doldu; kalan bölümler ve videolar sonraki çalıştırmada | | | |",
                          "", f"**Sebep:** `{s['limit']}`"])
            return "dur"
        if s["hata"] and s.get("gecici"):
            # Geçici hata (503 vb.): video "geçici" işaretlenir (başarısızlık sayılmaz, işlenmemiş kalır, sonraki
            # çalıştırmada önce denenir); 60-120 sn beklenip sonraki videoya geçilir. Arka arkaya ARDISIK_503_SINIR
            # geçici hata olursa (model uzun süre yoğun) çalıştırma durur: devre kesici.
            h = hatalar.setdefault(vid, {"sayi": 0})
            h["gecici"] = bugun
            butce["atlanan_503"] = butce.get("atlanan_503", 0) + 1
            if getattr(gem, "ardisik_503", 0) >= ARDISIK_503_SINIR:
                rapor.extend([f"| — | {s['hata']} (geçici sunucu hatası, videoya yazılmadı) | | | |",
                              f"| — | Devre kesici: arka arkaya {gem.ardisik_503} geçici hata; çalıştırma durdu, kalan "
                              f"günlük hak ({GUNLUK_ISTEK - butce['istek']} istek) sonraki çalıştırmaya; bu video orada "
                              "önce denenecek | | | |"])
                return "dur"
            rapor.append(f"| — | {s['hata']} (geçici sunucu hatası): video atlandı, sonraki çalıştırmada önce "
                         "denenecek | | | |")
            bekle_503()
            return None
        if s["hata"]:
            h = hatalar.setdefault(vid, {"sayi": 0})
            h.pop("gecici", None)
            h.update(sayi=h["sayi"] + 1, son=bugun, neden=s["hata"])
            rapor.append(f"| — | {s['hata']} — başarısız {h['sayi']}/{EN_FAZLA_HATA}"
                         + (", video kalıcı olarak atlanacak" if h["sayi"] >= EN_FAZLA_HATA else "") + " | | | |")
            return None
        if not yarim and not p.get("kismi"):   # kanal doğrulamasında okunmayan bölümler sonra okunabilir
            islenen.add(vid)
        hatalar.pop(vid, None)
        return None

    # P) Popüler kota: günün en az POPULER_EN_AZ isteği havuz oyunlarına; her pencere önce bunu doldurur. Oyunun videosuna
    # yalnız kanalların son 50 videosunda bakılır (playlistItems + videos.list, kanal başına 2 birim, pencere başına bir kez).
    # Öncelikli (ölçümü az popüler) oyunlar başta gelir ve onlar için kota POPULER_EN_FAZLA'ya kadar sürer.
    oncelikli = oncelikli_oyunlar(sayim["video"], sayim["guncel"])
    canli_eksik = [i for i in oncelikli if i in canli]
    if butce["populer"] < (POPULER_EN_FAZLA if oncelikli else POPULER_EN_AZ):
        kanal_sirasi = [k for k in populer_kanallari() if k not in durdurulan]
        son50 = {}

        def son50_al(kanal_id):
            if kanal_id not in son50:
                ids = next(iter(yt.yuklemeler(kanal_id, en_fazla_sayfa=1)), [])
                son50[kanal_id] = yt.detaylar([i for i in ids if i not in islenen and i not in kalici])
            return son50[kanal_id]

        def uygun_videolar(videolar, kanal_id, oid):
            """videolar arasında oid için okunacak videoların planları, video sırasıyla (durumu "bitti" olanlar
            işlenmiş sayılır)."""
            kanal_tur = KANAL_TUR.get(kanal_id, "gpu")
            bulunan = []
            for v in videolar:
                if v["id"] in islenen or v["id"] in kalici or v["id"] in denenen:
                    continue
                pl = (cpu_video_plani(v, kanal_id, esl, olculen_cpu) if kanal_tur == "cpu"
                      else video_plani(v, kanal_id, esl, olculen))
                if oid not in plan_oyunlari(pl, tum=True):
                    continue
                if pl["durum"] == "bitti":
                    islenen.add(pl["vid"])
                elif pl["durum"] == "oku" and oid in plan_oyunlari(pl):
                    if kanal_id in onayli and bekletme(pl) != "cikis":
                        videosu_olan.add(oid)
                    if not bekletme(pl) and (oid not in canli_eksik or canli_yeni(pl)):
                        bulunan.append(pl)
            return bulunan

        def sec(adaylar):
            """(plan, kanal_id, kanal_sırası, video_sırası) adaylarını sıralar: onaylı kanalın ×3 / ×1.5 (×0.5'ten
            büyük) videoları önce, çünkü kontrol kanalı ölçümleri kanal doğrulanana kadar k'ya girmez; kontrol
            kanalı ancak onaylı kanalda video yoksa ya da onun adayları yalnız ×0.5 (RTX 50 / RX 9000) ise öne
            geçer. Sonra kart ağırlığı, kanal sırası, video sırası. Günlük payı dolmuş RTX 50 / RX 9000 ayrı döner."""
            adaylar = sorted(adaylar, key=lambda a: (not (a[1] in onayli and gpu_agirligi(a[0]) > 0.5),
                                                     -gpu_agirligi(a[0]), a[2], a[3]))
            dolu = butce["yeni_nesil"] >= YENI_NESIL_GUNLUK
            return ([a for a in adaylar if not (dolu and yeni_nesil_mi(a[0]))],
                    [a for a in adaylar if dolu and yeni_nesil_mi(a[0])])

        for o in populer_sirasi(havuz, sayim["video"], pop_depo, bugun, None, oncelikli):
            if butce["populer"] >= (POPULER_EN_FAZLA if o["id"] in oncelikli else POPULER_EN_AZ) or durum["dur"]:
                break
            # aynı oyunun adayları arasında yüksek ağırlıklı kart önce
            adaylar, bekleyen = sec([(pl, kanal_id, ki, n) for ki, kanal_id in enumerate(kanal_sirasi)
                                     for n, pl in enumerate(uygun_videolar(son50_al(kanal_id), kanal_id, o["id"]))])
            if not adaylar and bekleyen:
                # videosu var ama yalnız RTX 50 / RX 9000 ile ve bugünkü payları doldu: yarın yine aday
                pop_yeni_nesil.append(o.get("ad", str(o["id"])))
            for pl, kanal_id, _, _ in adaylar:
                once_okunan = durum["okunan"]
                sonuc = oku({**pl, "populer_kota": True}, f"https://youtu.be/{pl['vid']}", kanal_id,
                            KANAL_TUR.get(kanal_id, "gpu"))
                if sonuc == "dur":
                    durum["dur"] = True
                if durum["okunan"] > once_okunan:
                    sayim_yenile()
                    denenen.add(pl["vid"])
                    pop_depo.setdefault("secilen", {})[str(o["id"])] = bugun
                if sonuc or durum["okunan"] > once_okunan:
                    break
    # 0) Hafif model (Flash-Lite) okumalarının ana modelle doğrulaması: ana model müsaitse aynı kesit yeniden okunur
    dogrulama = {"dogrulandi": 0, "uyusmadi": 0, "okunamadi": 0}
    once, once_istek = gem.gonderilen, gem.istek
    dogrulanan_video = dogrula(gem, istek_olcumleri, dogrulama)
    if dogrulama.get("limit"):
        rapor.append(f"- Doğrulama sırasında Gemini sınırı doldu: `{dogrulama['limit']}`")
        durum["dur"] = True
    butce["saniye"] += gem.gonderilen - once
    butce["istek"] += gem.istek - once_istek
    for vid in dogrulanan_video:   # doğrulanan değerlerle ayar sırası yeniden kontrol edilir
        sira_kontrol([k for k in olcumler if k["video"] == vid])
    # 0b) Örneklem kontrolü: okuyucu modelin okumalarından bir kısmı kontrol modelleriyle yeniden okunur (B)
    ornek = {"tuttu": 0, "tutmadi": 0, "okunamadi": 0, "istek": 0}
    if not durum["dur"]:
        once = gem.gonderilen
        ornek_kontrol(gem, istek_olcumleri, ornek, min(ORNEK_PENCERE_ISTEK, max(0, ORNEK_GUNLUK - butce["ornek_istek"])), bugun)
        butce["saniye"] += gem.gonderilen - once
        butce["istek"] += ornek["istek"]
        butce["ornek_istek"] += ornek["istek"]
    # 1) Önceki pencerede geçici hata (503) alan videolar önce
    oncelik = [v for v, h in hatalar.items() if h.get("gecici") and v not in islenen and v not in kalici]
    for i in range(0, len(oncelik), 50):
        for v in yt.detaylar(oncelik[i:i + 50]):
            kanal_id = v["snippet"].get("channelId")
            if kanal_id not in KANALLAR or durum["dur"]:
                continue
            kanal_tur = KANAL_TUR.get(kanal_id, "gpu")
            planlar = planla(v, kanal_id, kanal_tur)
            if len(planlar) > 1 or any(bekletme(p) for p, _ in planlar):
                denenen.discard(v["id"])        # kapsam sırasında bekleyen olarak sayılır (çok oyunlu video: oyun oyun)
                continue
            for p, link in planlar:
                if oku(p, link, kanal_id, kanal_tur) == "dur":
                    durum["dur"] = True
            sayim_yenile()
    # 2) Onaylı GPU kanallarının bütün bekleyen videoları tek listede, kapsam önceliğiyle (A); "kontrol"deki kanallar
    #    günlük küçük payla (C); sonra CPU karşılaştırma kanalları.
    kabul = [k for k in olcumler if kabul_edilen(k, onayli)]
    gorulen = {uclu(k) for k in kabul}                       # onaylı kanallarda ölçülmüş oyun + kart + ayar
    kanal_uclu = {}                                          # kanalın kendi ölçtüğü oyun + kart + ayar
    for k in olcumler:
        if k.get("tur") != "cpu" and k.get("durum") in ("otomatik", "onayli"):
            kanal_uclu.setdefault(k.get("kanal"), set()).add(uclu(k))
    adaylar, dogrulama_adaylari = [], []
    # Onaylı ama az çakışmayla onaylanmış kanal (Tech Imperium): çakışma sayısı CAKISMA_HEDEF olana kadar 2a'ya da girer
    kanal_ayar = (_oku(AYAR_DOSYA, {}) or {}).get("kanallar") or {}
    cakismasi_az = {k for k in onayli if k != TK.REFERANS_KANAL and k not in KANAL_LAPTOP
                    and not (kanal_ayar.get(k) or {}).get("elle")
                    and ((kanal_ayar.get(k) or {}).get("cakisma") or 0) < CAKISMA_HEDEF}
    gpu_kanallari = [k for k in KANALLAR if KANAL_TUR.get(k, "gpu") != "cpu" and k not in durdurulan]
    for kanal_id in gpu_kanallari:
        for sayfa_no, sayfa in enumerate(yt.yuklemeler(kanal_id, en_fazla_sayfa=sayfa_siniri)):
            ids = [i for i in sayfa if i not in islenen and i not in kalici and i not in denenen]
            for v in yt.detaylar(ids):
                for p, link in planla(v, kanal_id, "gpu", istek_ac=sayfa_no < ISTEK_SAYFA):
                    if kanal_id in onayli:
                        adaylar.append((p, link, kanal_id))
                    if kanal_id not in onayli or kanal_id in cakismasi_az:
                        dogrulama_adaylari.append((p, link, kanal_id))

    # K) Öncelikli kartlar: mevcut kanallarda okunabilir videosu olan kartı kapsam sırası (2b) en önce okur; olmayan
    #    bütün YouTube'da aranır. Popüler aramanın kalan hakkına dokunulmaz.
    for kart in aranacak_kartlar(kart_depo, butce["kart_aranan"], bugun):
        if durum["dur"] or len(butce["kart_aranan"]) >= KART_GUNLUK_ARAMA or butce["kart_istek"] >= KART_GUNLUK_ISTEK:
            break
        if any(kart in plan_kartlari(p) and not bekletme(p) for p, _, _ in adaylar):
            continue
        if (yt_onceki + yt.birim + (1 + max(0, GUNLUK_ARAMA - butce["arama"])) * ARAMA_BIRIM) > YT_GUNLUK_BIRIM:
            rapor.append("- Günlük YouTube payı doldu; öncelikli kart araması yarına kaldı.")
            break
        butce["kart_aranan"].append(kart)
        try:
            ids = yt.ara(None, kart_sorgusu(kart))
            videolar = yt.detaylar([i for i in ids if i not in islenen and i not in kalici and i not in denenen])
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:   # kota / ağ: okumalar kaybolmasın
            rapor.append(f"- Öncelikli kart araması yapılamadı ({type(e).__name__}); deneme sayılmadı.")
            break
        once_sayi, tamam, okunan = len(yeni), True, 0
        planlar = []            # (oyunun videosu yetiyor mu, oyunun bu karttan videosu, oyunun videosu, arama sırası, plan)
        for n, v in enumerate(videolar):
            kanal_id = v["snippet"].get("channelId")
            if (not kanal_id or kanal_id in KANALLAR        # mevcut kanalların arşivine yukarıda bakıldı
                    or yasak_kanal_mi(v["snippet"].get("channelTitle")) or v["id"] in elle_video):
                continue
            p = {**kart_video_plani(v, kanal_id, kart, esl, olculen), "kanal_adi": v["snippet"].get("channelTitle")}
            if (p["durum"] != "oku" or kart not in plan_kartlari(p) or p["sure"] > KART_VIDEO_SANIYE
                    or bekletme(p) == "cikis"):
                continue
            planlar.append((bekletme(p) in ("doymus", "kart"), sayim["kart_video"].get((p["oyun_id"], kart), 0),
                            sayim["video"].get(p["oyun_id"], 0), n, p, kanal_id))
        planlar.sort(key=lambda x: x[:4])
        # Doymuş oyun ancak kartın başka videosu yoksa, kart başına en çok DOYMUS_KART_VIDEO
        planlar = ([x for x in planlar if not x[0]]
                   or planlar[:max(0, DOYMUS_KART_VIDEO - doymus_kart_videosu(kart))])
        for *_, p, kanal_id in planlar:
            if okunan >= KART_HEDEF_VIDEO:
                break
            if gunluk_doldu(p):
                continue
            if butce["kart_istek"] + len(p["gruplar"]) > KART_GUNLUK_ISTEK:
                tamam = False
                break
            denenen.add(p["vid"])
            once_istek, once_okunan = gem.istek, durum["okunan"]
            sonuc = oku(p, f"https://youtu.be/{p['vid']}", kanal_id, "gpu")
            butce["kart_istek"] += gem.istek - once_istek
            okunan += durum["okunan"] > once_okunan
            gecici = bool(hatalar.get(p["vid"], {}).get("gecici"))
            if gecici:                                      # sonraki aramada yine bulunur; geçici listede birikmesin
                hatalar.pop(p["vid"])
            if gecici or sonuc or durum["okunan"] == once_okunan:
                tamam = False
            if sonuc == "dur":
                durum["dur"] = True
                break
        if tamam and not any(k["gpu"] == kart for k in yeni[once_sayi:]):
            kart_bulunamadi(kart_depo, kart, bugun)
            kart_bulunamayan.append(kart)

    # G) Geniş arama (13. madde): v < AZ_VIDEO olan ve onaylı kanallarda okunacak videosu olmayan oyunlar bütün YouTube'da.
    #    Eski sıradan (2b) önce: günlük sürenin GENIS_GUNLUK_SANIYE'si dolana kadar; kullanmadığı süre 2b'ye kalır.
    genis_acik = isinstance(ayar, dict) and (ayar.get("genis_arama") or {}).get("acik") is True

    def genis_say(alan, deger):
        genis[alan] = [*genis[alan], deger]

    def genis_planlari(oyun_id, videolar):
        sonuc = []
        for v in videolar:
            if v["id"] in islenen or v["id"] in kalici or v["id"] in denenen or v["id"] in elle_video:
                continue
            p, _ = genis_plani(v, oyun_id, esl, olculen)
            if p and bekletme(p) != "cikis":
                sonuc.append((p, v["snippet"]["channelId"], v["snippet"].get("channelTitle")))
        return sonuc

    def genis_oku(oyun_id, planlar):
        """Oyunun bekleyen videolarını (genis_depo["aday"]) okur; okunan listeden çıkar, geçici hata alan, günlük sınıra
        takılan ya da yarım kalan durur. Dönüş: geniş arama bu çalıştırmada sürsün mü."""
        bekleyen = genis_depo["aday"][str(oyun_id)] = [p["vid"] for p, _, _ in planlar]
        for p, kanal_id, kanal_adi in planlar:
            if gunluk_doldu(p):
                break
            if genis["saniye"] + p["tahmini"] > GENIS_GUNLUK_SANIYE:
                return False
            vid, once, once_okunan = p["vid"], gem.gonderilen, durum["okunan"]
            denenen.add(vid)
            sonuc = oku({**p, "kanal_adi": kanal_adi}, f"https://youtu.be/{vid}", kanal_id, "gpu")
            genis["saniye"] += gem.gonderilen - once
            if hatalar.get(vid, {}).get("gecici"):
                hatalar.pop(vid)
            elif sonuc != "dur" and durum["okunan"] > once_okunan:
                bekleyen.remove(vid)
                genis_say("video", vid)
            if sonuc == "dur":
                durum["dur"] = True
                return False
        if not bekleyen:
            del genis_depo["aday"][str(oyun_id)]
        return True

    if genis_acik and not durum["dur"]:
        surer = True
        try:
            ids = sorted({i for liste in genis_depo["aday"].values() for i in liste})
            detay = {v["id"]: v for i in range(0, len(ids), 50) for v in yt.detaylar(ids[i:i + 50])}
            for a in sorted(genis_depo["aday"], key=lambda a: (sayim["video"].get(int(a), 0), oyun_sira.get(int(a), 10 ** 9))):
                videolar = [detay[i] for i in genis_depo["aday"][a] if i in detay]      # silinen video düşer
                planlar = genis_planlari(int(a), videolar) if sayim["video"].get(int(a), 0) < AZ_VIDEO else []
                surer = surer and genis_oku(int(a), planlar)
            az_videolu = [o for o in oyunlar_listesi if sayim["video"].get(o.get("id"), 0) < AZ_VIDEO]
            yeterli, celisen_ = onaysiz_durumu(olcumler + yeni, onayli, oyunlar_listesi, parcalar)
            for o in genis_sirasi(az_videolu, sayim["video"], genis_depo, bugun, hafif_oyunlar(az_videolu, parcalar),
                                  {p["oyun_id"] for p, _, _ in adaylar if not bekletme(p)} | {int(a) for a in genis_depo["aday"]}
                                  | yeterli | set(celisen_)):
                if not surer or butce["arama"] >= GUNLUK_ARAMA:
                    break
                if yt_onceki + yt.birim + ARAMA_BIRIM + 1 + TAM_GEZME_BIRIM > YT_GUNLUK_BIRIM:
                    rapor.append("- Günlük YouTube payı doldu; geniş arama yarına kaldı.")
                    break
                butce["arama"] += 1
                planlar = genis_sec(genis_planlari(o["id"], yt.detaylar(yt.ara(None, oyun_sorgusu(o["ad"]), GENIS_SONUC))), puan)
                genis_depo["aranan"][str(o["id"])] = bugun
                genis_say("aranan", o["id"])
                if not planlar:
                    genis_say("bulunamayan", o["id"])
                    continue
                genis["bulunan"] += len(planlar)
                surer = genis_oku(o["id"], planlar)
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:     # kota / ağ: okumalar kaybolmasın
            rapor.append(f"- Geniş arama yapılamadı ({type(e).__name__}); oyun aranmış sayılmadı.")

    # G2) Onaysız okumalardan ekrandaki AVG'nin doğrulamadıkları kontrol modeliyle (aynı kesit). 7 saatlik sınır aşılmasın
    #     diye kalan süreye en uzun isteklerle sığacak kadar.
    onay = {"tuttu": 0, "tutmadi": 0, "okunamadi": 0, "istek": 0}
    onay_hak = 0 if durum["dur"] or not genis_acik else min(
        genis_kontrol_hakki(gem, butce), (GUNLUK_VIDEO_SANIYE - butce["saniye"]) // (ISTEK_BASI_BOLUM * BOLUM_EN_FAZLA))
    if onay_hak > 0:
        once = gem.gonderilen
        lite_kontrol_yeniden(gem, olcumler, onay, onay_hak, yt, onay_bekleyenler(olcumler + yeni, oyun_sira), okuma_onayla)
        butce["saniye"] += gem.gonderilen - once
        genis["saniye"] += gem.gonderilen - once
        butce["istek"] += onay["istek"]
        genis["kontrol_istek"] += onay["istek"]

    def yeni_olcumleri_say(once_sayi):
        for k in yeni[once_sayi:]:
            kanal_uclu.setdefault(k.get("kanal"), set()).add(uclu(k))
            if kabul_edilen(k, onayli):
                gorulen.add(uclu(k))
        if len(yeni) > once_sayi:
            sayim_yenile()

    # 2a) Kanal doğrulaması (C): laptop olmayan kanalda yalnız zWORMz'la çakışacak bölümler okunur: zWORMz'un kabul
    #     edilen ölçümleriyle ya da bekleyen videolarıyla aynı oyun + kart + ayar; ikinci durumda zWORMz tarafı da
    #     (yalnız o bölümler) okunur. Laptop kanalında (zWORMz'la çakışamaz) popüler oyunlar okunur. Günde en fazla
    #     KANAL_DOGRULAMA_GUNLUK istek, kanallar sırayla.
    def bolum_uclulari(p):
        return {(bolum_oyunu(p, b), b.get("gpu") or p["gpu"], b["ayar"]) for g in p["gruplar"] if g for b in g}

    ref_uclu = {uclu(k) for k in kabul if k.get("kanal") == TK.REFERANS_KANAL}
    if cok_acik:        # ayarı ekrandan okunacak bölümün (ayar None) çakışma ihtimali: aynı oyun + kart
        ref_uclu |= {(o, g, None) for o, g, _ in ref_uclu}
    ref_bekleyen = set().union(*[bolum_uclulari(p) for p, _, k in adaylar if k == TK.REFERANS_KANAL] or [set()])
    secim = {}
    for p, link, kanal_id in dogrulama_adaylari:
        sira_ = oyun_sira.get(p["oyun_id"], 10 ** 9)
        if kanal_id in KANAL_LAPTOP:
            q = yeni_bolumler(p, kanal_uclu.get(kanal_id, set()))
            anahtar = (0, 0, sira_)
        else:
            q = cakisan_bolumler(p, (ref_uclu | ref_bekleyen) - kanal_uclu.get(kanal_id, set()))
            hazir = bool(bolum_uclulari(q) & ref_uclu)       # zWORMz tarafı zaten ölçülmüş: çakışma hemen oluşur
            anahtar = (0 if hazir else 1, -sum(len(g) for g in q["gruplar"]), sira_)
        if q["gruplar"]:
            secim.setdefault(kanal_id, []).append((anahtar, q, link, kanal_id))
    for kanal_id in [k for k in secim if k not in KANAL_LAPTOP]:
        # zWORMz tarafı: kanalın ölçtüğü ya da bekleyen, zWORMz'da henüz ölçülmemiş oyun + kart + ayar
        hedef = (kanal_uclu.get(kanal_id, set()) | set().union(*[bolum_uclulari(x[1]) for x in secim[kanal_id]])) - ref_uclu
        for p, link, k in adaylar:
            if k != TK.REFERANS_KANAL:
                continue
            q = cakisan_bolumler(p, hedef)
            if q["gruplar"]:
                olculmus = bool(bolum_uclulari(q) & kanal_uclu.get(kanal_id, set()))
                secim[kanal_id].append(((0 if olculmus else 1, -sum(len(g) for g in q["gruplar"]),
                                         oyun_sira.get(p["oyun_id"], 10 ** 9)), q, link, k))
    sirali = {}
    for kanal_id, liste in secim.items():
        # kanalın kendi videosu ve zWORMz tarafı sırayla (ikisi de hazır olanlar önce)
        kendi = [x[1:] for x in sorted((x for x in liste if x[3] == kanal_id), key=lambda x: x[0])]
        ref = [x[1:] for x in sorted((x for x in liste if x[3] != kanal_id), key=lambda x: x[0])]
        sirali[kanal_id] = [x for ikili in zip(kendi, ref) for x in ikili] + kendi[len(ref):] + ref[len(kendi):]
    dogrulama_okunan = 0
    cakisma_yeniden = {"tuttu": 0, "okunamadi": 0, "istek": 0}
    for kanal_id in [k for k in KANALLAR if k not in onayli and k not in KANAL_LAPTOP and k not in durdurulan
                     and KANAL_TUR.get(k, "gpu") != "cpu"]:
        hak = KANAL_DOGRULAMA_GUNLUK - butce["kanal_dogrulama"]
        if hak <= 0 or durum["dur"]:
            break
        once_istek, once_sn = cakisma_yeniden["istek"], gem.gonderilen
        lite_kontrol_yeniden(gem, olcumler, cakisma_yeniden, once_istek + hak, yt,
                             kayitlar=cakisma_yeniden_okunacaklar(olcumler, kanal_id), uygula=cakisma_uygula)
        butce["kanal_dogrulama"] += cakisma_yeniden["istek"] - once_istek
        butce["istek"] += cakisma_yeniden["istek"] - once_istek
        butce["saniye"] += gem.gonderilen - once_sn
    while (not durum["dur"] and butce["kanal_dogrulama"] < KANAL_DOGRULAMA_GUNLUK
           and any(sirali.values())):
        for kanal_id in list(sirali):
            if not sirali[kanal_id] or durum["dur"] or butce["kanal_dogrulama"] >= KANAL_DOGRULAMA_GUNLUK:
                continue
            q, link, okunan_kanal = sirali[kanal_id].pop(0)
            if q["vid"] in islenen or bekletme(q) in ("doymus", "kart", "gunluk"):
                continue
            if kanal_id not in KANAL_LAPTOP and getattr(gem, "kontrolcular", None):
                # çakışma okumaları (iki taraf da) Lite yerine kontrol modelleriyle: Lite'ın gürültüsü farkı bozmasın
                q = {**q, "modeller": list(gem.kontrolcular)}
            once_istek, once_sayi, once_okunan = gem.istek, len(yeni), durum["okunan"]
            sonuc = oku(q, link, okunan_kanal, "gpu")
            butce["kanal_dogrulama"] += gem.istek - once_istek
            dogrulama_okunan += gem.istek > once_istek
            yeni_olcumleri_say(once_sayi)
            if sonuc == "dur":
                durum["dur"] = True
                if durum["okunan"] == once_okunan:
                    sirali[kanal_id].insert(0, (q, link, okunan_kanal))

    # 2b) Yeni ölçümü az olan canlı oyunların yeni videoları en önce (canli_yeni).
    #     Laptop payı: günlük sürenin LAPTOP_GUNLUK_SANIYE'si dolana kadar önce laptop kartlı videolar (az ölçülen kart
    #     önce); laptop videosu kalmazsa süre masaüstüne kalır.
    #     Onaylı kanallar: sıra her okumadan sonra yeniden hesaplanır (bir oyun okununca aynı oyunun diğer videoları
    #     geriye düşer); oyun + kart + ayarı ölçülmüş bölümler çıkarılır, hiç bölüm kalmayan video işlenmiş sayılır.
    kalan = list(adaylar)
    kapsam_okunan = 0

    def kapsam_sirasi(j):
        return kapsam_anahtari(kalan[j][0], sayim["video"], oyun_sira, sayim["kart"], sayim["oyun_kart"],
                               [i for i in oncelikli if i not in canli], kart_depo["kartlar"], canli_yeni(kalan[j][0]),
                               sayim["kart_video"])

    laptop_bitti = set()     # bu çalıştırmada laptop payında denenen videolar (kanal payı dolmuş olabilir)
    while not durum["dur"]:
        neden_ = [bekletme(x[0]) for x in kalan]
        acik_kartlar = {k for x, n in zip(kalan, neden_) if n in (None, "gunluk") for k in plan_kartlari(x[0])}
        okunabilir = [j for j, n in enumerate(neden_)
                      if not n or n in ("doymus", "kart") and kart_istisnasi(kalan[j][0], acik_kartlar)]
        if not okunabilir:       # kalanlar bekletiliyor (doymuş oyun / eski video): bekleyende kalır, işlenmiş sayılmaz
            break
        laptoplar = ([j for j in okunabilir if laptop_plani_mi(kalan[j][0]) and kalan[j][0]["vid"] not in laptop_bitti]
                     if butce["laptop_saniye"] < LAPTOP_GUNLUK_SANIYE
                     and not any(canli_yeni(kalan[j][0]) for j in okunabilir) else [])
        if laptoplar:
            i = min(laptoplar, key=lambda j: (kart_olcumu(kalan[j][0], sayim["kart"]), kapsam_sirasi(j)))
            laptop_bitti.add(kalan[i][0]["vid"])
        else:
            i = min(okunabilir, key=kapsam_sirasi)
        p, link, kanal_id = kalan.pop(i)
        # canlı oyunun yeni videosunda yalnız yeni ölçümler tekrar sayılır (eski sürümün ölçümü yenisini engellemez)
        p = yeni_bolumler(p, {uclu(k) for k in yeni_olcumler()} if canli_yeni(p)
                          else gorulen | kanal_uclu.get(kanal_id, set()))
        if not p["gruplar"]:
            if not p.get("cok_oyunlu"):     # çok oyunlu videonun başka oyunları kalmış olabilir
                islenen.add(p["vid"])
            atlanan.append(f"- atlandı: [{p['baslik'][:80]}]({link}) — bütün oyun + kart + ayar daha önce ölçülmüş")
            continue
        once_sayi, once_okunan = len(yeni), durum["okunan"]
        sonuc = oku(p, link, kanal_id, "gpu")
        kapsam_okunan += durum["okunan"] > once_okunan
        yeni_olcumleri_say(once_sayi)
        if sonuc == "dur":
            durum["dur"] = True
            if durum["okunan"] == once_okunan:      # okunmadan durdu (adet / sınır): bekleyende kalır
                kalan.append((p, link, kanal_id))
    butce["bekleyen"] = len(kalan) + sum(len(v) for v in sirali.values())
    nedenler = [bekletme(x[0]) for x in kalan]

    # 2c) CPU karşılaştırma kanalları (eski akış: sayfa sayfa, ilk okunabilir video)
    for kanal_id in [k for k in KANALLAR if KANAL_TUR.get(k, "gpu") == "cpu" and k not in durdurulan]:
        if durum["dur"]:
            break
        if cpu_hedef_doldu_mu(olcumler + yeni):
            rapor.append(f"- CPU hedefi ({CPU_HEDEF_OLCUM}+ ölçüm, {CPU_HEDEF_OYUN}+ oyun) doldu; CPU kanalı atlandı.")
            continue
        for sayfa in yt.yuklemeler(kanal_id, en_fazla_sayfa=sayfa_siniri):
            adaylar_cpu = []
            for idx, v in enumerate(yt.detaylar([i for i in sayfa
                                                 if i not in islenen and i not in kalici and i not in denenen])):
                adaylar_cpu += [(idx, *plan) for plan in planla(v, kanal_id, "cpu")]
            sonuc = None
            for _, p, link in adaylar_cpu:
                sonuc = oku(p, link, kanal_id, "cpu")
                if sonuc:
                    break
            if sonuc == "dur":
                durum["dur"] = True
            if sonuc:
                break

    # 3) Kalan 3.8 Flash + Hydrogen bütçesi: önce tahminle çelişen testler, sonra Lite'ın "kontrol" okumaları yeniden
    #    okunur (tutarlıysa "otomatik"). Henüz okunmamış çelişen değer ayar sırası denetiminde kardeşini düşürmez.
    yeniden = {"tuttu": 0, "tutmadi": 0, "okunamadi": 0, "istek": 0, "dogrulandi": 0, "degisti": 0}
    celisen_once = sum(k.get("celiski_deneme", 0) for k in istek_olcumleri)
    yeniden_hak = kontrol_modeli_kalani(gem, butce, genis_acik)
    if yeniden_hak:
        once = gem.gonderilen
        for vid in lite_kontrol_yeniden(gem, istek_olcumleri, yeniden, yeniden_hak, yt):
            sira_kontrol([k for k in olcumler if k["video"] == vid and not celisen_mi(k)])
        butce["saniye"] += gem.gonderilen - once
        butce["istek"] += yeniden["istek"]
        butce["yeniden_istek"] = butce.get("yeniden_istek", 0) + yeniden["istek"]

    celisen_sonucsuz = (sum(k.get("celiski_deneme", 0) for k in istek_olcumleri) - celisen_once
                        - yeniden["dogrulandi"] - yeniden["degisti"])

    # 4) zWORMz'un eski yöntemle okunmuş "kontrol" kayıtları (ayar.json "kontrol_yeniden"), popüler oyundan başlayarak.
    #    Yalnız yeni videolar bittiyse ya da 7 saatlik payları dolduysa; süresi ayrı sayılır, onların payından harcamaz.
    kontrol_yeniden = {}
    kontrol_acik = isinstance(ayar, dict) and ayar.get("kontrol_yeniden") is True
    harcanan = butce.get("kontrol_yeniden_saniye", 0)
    kontrol_hak = min(KONTROL_YENIDEN_SANIYE, KONTROL_TAVAN - max(butce["saniye"], GUNLUK_VIDEO_SANIYE)) - harcanan
    if (kontrol_acik and (not durum["dur"] or durum.get("sure_doldu")) and TK.REFERANS_KANAL not in lite_kapali
            and kontrol_hak >= EN_AZ_KESIT):
        ara_kayit()
        once, once_istek = gem.gonderilen, gem.istek
        kontrol_yeniden_oku(gem, istek_olcumleri, kontrol_yeniden, kontrol_hak, yt, oyun_sira, bugun,
                            bitti=lambda: sure_dk and time.monotonic() - basla > (sure_dk + 15) * 60,
                            doymus=doymus_oyunlar(sayim, puan), uzak=uzak_kayit(oyunlar_listesi, parcalar))
        butce["kontrol_yeniden_saniye"] = harcanan + gem.gonderilen - once
        butce["istek"] += gem.istek - once_istek
        gun = butce.setdefault("kontrol_yeniden", {"okunan": 0, "kabul": 0, "okunamadi": 0, "fark": []})
        for a in gun:
            gun[a] += kontrol_yeniden.get(a, [] if a == "fark" else 0)
        if kontrol_yeniden.get("limit"):
            rapor.append(f"- Eski kontrol kayıtları okunurken Gemini sınırı doldu: `{kontrol_yeniden['limit']}`")

    def _olcum_anahtar(k):
        return (k.get("tur") == "cpu", k["video"], k["bas"], k.get("cpu") if k.get("tur") == "cpu" else None)

    eski = {_olcum_anahtar(k) for k in yeni}
    olcumler = tekillestir([k for k in olcumler if _olcum_anahtar(k) not in eski] + yeni)
    _yaz(OLCUMLER, olcumler)
    _yaz(ISLENEN, sorted(islenen))
    _yaz(HATALAR, dict(sorted(hatalar.items())))
    cok_depo_yaz()
    elle_okunan = elle_sayilanlar(olcumler, onayli, oyunlar_listesi, parcalar)
    video_sayisi = kapsam_sayimi(olcumler, onayli, elle_okunan)["video"]
    genis_depo["olcumsuz"][bugun] = {str(n): sum(not video_sayisi.get(o["id"]) for o in populer_havuz(oyunlar_listesi, n))
                                     for n in OLCUMSUZ_ILK}
    onaysiz_giren, celisen_oyunlar = onaysiz_durumu(olcumler, onayli, oyunlar_listesi, parcalar)
    genis_depo["celiski"] = {str(a): o for a, o in celisen_oyunlar.items()}
    _yaz(GENIS, genis_depo)
    sure_dagit(gem, butce, video_oyun, olcumler)
    if set(gem.zincir) <= gem.gunluk_dolu or butce["istek"] >= GUNLUK_ISTEK:
        butce["dolu"] = True       # bu kota gününün sonraki çalıştırmaları hiç istek atmadan biter
    if getattr(gem, "gunluk_sayac", None) is not butce["model_istek"]:   # sayacı bütçeye anında yazmayan Gemini
        for m, n in (getattr(gem, "model_istek", None) or {}).items():
            butce["model_istek"][m] = butce["model_istek"].get(m, 0) + n
    butce["yt_birim"] = yt_onceki + yt.birim
    _yaz(BUTCE, butce)
    _yaz(OLCEKLEME, dict(sorted(olc_depo.items(), key=lambda x: int(x[0]))))
    kart_video = kart_videolari(olcumler, onayli)
    kart_tamamla(kart_depo, kart_video, bugun)
    _yaz(ONCELIKLI_KARTLAR, kart_depo)
    if istenen or os.path.exists(ISTENEN):
        _yaz(ISTENEN, dict(sorted(istenen.items())))
    _yaz(POPULER, {"secilen": dict(sorted(pop_depo["secilen"].items()))})
    kaydedilen = sum(_olcum_anahtar(k) in eski for k in olcumler)
    # Kanal doğrulaması: referans dışı kanallar zWORMz ile çapraz kontrol edilene kadar "kontrol" (k'ya girmez)
    kanallar = TK.kanal_durumlarini_kaydet(OLCUMLER, AYAR_DOSYA, adlar=KANALLAR)
    # doğrulama durum değiştirdiyse de Günlük güncelleme çalışsın (k yeniden hesaplanır)
    cikti_yaz(yeni_olcum=kaydedilen + dogrulama["dogrulandi"] + dogrulama["uyusmadi"] + kontrol_yeniden.get("kabul", 0),
              yeni_istek=len(yeni_istek))
    if atlanan:
        rapor += ["", f"Atlanan video: {len(atlanan)}" + (" (ilk 20'si)" if len(atlanan) > 20 else "")] + atlanan[:20]
    if yeni_istek:
        rapor += ["", f"Listede olmayan oyunlar için otomatik oyun isteği: {', '.join(yeni_istek)} "
                      "(Steam'de bulunursa eklenir; video sonraki çalıştırmada okunur)"]
    rapor += ["", f"Yeni ölçüm: **{len(yeni)}** (otomatik onay: {sum(k['durum'] == 'otomatik' for k in yeni)}, "
                  f"kontrol: {sum(k['durum'] == 'kontrol' for k in yeni)}) · Toplam: {len(olcumler)} · "
                  f"Kalıcı atlanan: {sum(h.get('sayi', 0) >= EN_FAZLA_HATA for h in hatalar.values())} · "
                  f"Geçici (sonraki pencerede önce): {sum(bool(h.get('gecici')) for h in hatalar.values())} · "
                  f"YouTube kota: {yt.birim} birim (search.list: {yt.arama} × {ARAMA_BIRIM}; bugün "
                  f"{butce['arama']} arama; bugün toplam {butce['yt_birim']}/{YT_GUNLUK_BIRIM}; arşiv "
                  f"{'sonuna kadar' if sayfa_siniri == EN_FAZLA_SAYFA else f'{KISA_SAYFA} sayfa'} gezildi) · Bugün Gemini'ye giden video: {butce['saniye'] // 60} dk",
               "", f"Popüler: {butce['populer']}/{POPULER_EN_AZ}-{POPULER_EN_FAZLA} okundu ("
                   + (", ".join(f"{oyun_ad.get(i, str(i))} [{butce.get('populer_kanal', {}).get(str(i), '?')}]"
                                for i in butce["populer_oyunlar"]) or "—")
                   + ")" + (f", yalnız RTX 50 / RX 9000 videosu olan (yarın): {', '.join(pop_yeni_nesil)}"
                      if pop_yeni_nesil else ""),
               "", gpu_dagilim_satiri(butce),
               "", f"Gemini'ye giden istek: {gem.istek} (başarılı {gem.basarili}) · "
                   f"bugün toplam: {butce['istek']}/{GUNLUK_ISTEK}",
               "", f"Hafif model okumaları: {sum(bool(k.get('dogrulama')) for k in olcumler)} "
                   f"(doğrulanan {sum(k.get('dogrulama') == 'dogrulandi' for k in olcumler)})"
                   + (f" · bu pencerede: doğrulanan {dogrulama['dogrulandi']}, uyuşmayan {dogrulama['uyusmadi']} "
                      f"(ana modelin okuması kaldı), okunamayan {dogrulama['okunamadi']}"
                      if any(dogrulama[a] for a in ("dogrulandi", "uyusmadi", "okunamadi")) else "")]
    rapor += ["", f"Kapsam sırası: bu pencerede {kapsam_okunan} video (onaylı kanallar), kanal doğrulaması için "
                  f"{dogrulama_okunan} video (bugün {butce['kanal_dogrulama']}/{KANAL_DOGRULAMA_GUNLUK} istek) · "
                  f"bekleyen okunacak video: {butce['bekleyen']}",
              "", f"Laptop payı: bugün {butce['laptop_saniye'] // 60}/{LAPTOP_GUNLUK_SANIYE // 60} dk · öncelikli "
                  f"oyun ({AZ_VIDEO} videonun altında): {len(oncelikli) - len(canli_eksik)}",
              "", f"Sürekli güncellenen oyunlar, son {ESKI_VIDEO_YIL} yıldan {CANLI_HEDEF} ölçümün altında: "
                  + (", ".join(f"{oyun_ad.get(i, str(i))} {sayim['guncel'].get(i, 0)}" for i in canli_eksik
                                if sayim['guncel'].get(i, 0) < CANLI_HEDEF) or "—"),
              "", f"Örneklem kontrolü ({', '.join(KONTROL_MODELLERI)}; fark >%{round(ORNEK_FARK * 100)} -> kontrol): "
                  f"bu pencerede {ornek['istek']} istek, tutan {ornek['tuttu']}, tutmayan {ornek['tutmadi']}, "
                  f"okunamayan {ornek['okunamadi']} · bekleyen {sum(k.get('ornek') == 'bekliyor' and k.get('kanal') not in durdurulan for k in olcumler)}"
                  + (f" · sınır: `{ornek['limit']}`" if ornek.get("limit") else ""),
              "", f"Lite 'kontrol' okumalarının yeniden okunması (kalan 3.8 Flash + Hydrogen bütçesi, {yeniden_hak} istek): "
                  f"{yeniden['istek']} istek, otomatiğe geçen {yeniden['tuttu']}, tutmayan {yeniden['tutmadi']}, "
                  f"okunamayan {yeniden['okunamadi']} · bekleyen {len(yeniden_okunacaklar([k for k in olcumler if k.get('kanal') not in durdurulan]))}",
              "", f"Tahminle çelişen testler: yeni işaretlenen {len(celisen_yeni)}, doğrulanan {yeniden['dogrulandi']}, "
                  f"değeri değişen {yeniden['degisti']}, sonuçsuz {celisen_sonucsuz} · bekleyen "
                  f"{sum(celisen_mi(k) and k.get('celiski_deneme', 0) < YENIDEN_EN_FAZLA_DENEME for k in olcumler)}",
              *(["", kontrol_yeniden_satiri(butce, len(kontrol_sirasi(olcumler, oyun_sira, doymus_oyunlar(sayim, puan))))
                 or "Eski 'kontrol' kayıtları: bugün yeniden okuma yapılmadı"] if kontrol_acik else []),
              "", f"503 nedeniyle atlanan video: {butce.get('atlanan_503', 0)} (bugün)",
              "", "Modellere giden istek (bugün, her deneme dahil): " + model_sayac_satiri(butce), ""]
    rapor += kart_satirlari(kart_depo, kart_video, butce, kart_bulunamayan, puan_onerileri(
        olcumler, onayli, [g["ad"] for g in yeni_gpu if not g.get("dahili")], oyunlar_listesi,
        parcalar)) + [""]
    rapor += kapsam_tablosu(oyunlar_listesi, video_sayisi, videosu_olan, butce["bekleyen"], nedenler)
    rapor += oncelik_satirlari(butce, genis_depo, bugun, oyun_ad, olcumler, onaysiz_giren, genis_acik, TK.onaysiz_acik_mi(ayar))
    if kilit_yeni:
        rapor += ["", f"Kısmi FPS kilidi: eski okumalardan {kilit_yeni} tanesi kilide takılmış işaretlendi (k'ya girmez)"]
    rapor += [""] + lite_orneklem_satirlari(olcumler, bugun)
    elle = elle_kontrol_satirlari()
    if elle:
        rapor += ["", "Elle kontroller (okunan / videoda görülen FPS):"] + elle
    rapor += [f"- Okuması durdurulan kanal: {KANALLAR.get(a, a)} — {n}" for a, n in durdurulan.items()
              if a in KANALLAR]
    rapor += [f"- {KANALLAR.get(a, a)}: yalnız {' / '.join(m)} okur (Lite okumaz); bugün "
              f"{butce['kanal_istek'].get(a, 0)}/{KANAL_GUNLUK_ISTEK.get(a, '∞')} istek"
              for a, m in KANAL_MODELLER.items() if a in KANALLAR]
    if cakisma_yeniden["istek"]:
        rapor += ["", f"Kanal doğrulaması: Lite'ın okuduğu çakışmalar kontrol modelleriyle yeniden okundu: "
                      f"{cakisma_yeniden['tuttu']} okuma ({cakisma_yeniden['istek']} istek)"]
    rapor += [laptop_dogrulama_satiri(d.get("ad", a), d) for a, d in kanallar.items() if d.get("laptop")]
    for a, kd in kanallar.items():
        if kd.get("laptop") and kd.get("durum") == "kontrol":
            liste = elle_kontrol_listesi(olcumler, a, oyun_ad)
            rapor += ["", f"### {kd.get('ad', a)}: elle kontrol listesi",
                      "Videoyu verilen saniyeden itibaren 2 dakika izle; FPS sayacının ortalaması okunan değere "
                      "%15 içinde yakınsa doğru. Hepsi doğruysa data/youtube/ayar.json'da bu kanalın kaydına "
                      "`\"elle\": \"dogrulandi\"` ekle."] + (liste or ["- henüz okuma yok"])
    if kanallar:
        rapor += ["", "Kanal doğrulaması: " + ", ".join(
            f"{d.get('ad', a)}: {d['durum']}" + ("" if d.get("referans") else f" ({d.get('cakisma', 0)} çakışma)")
            + (f" — sınırı {d['asim']} günü aştı; başka bir günde yine aşarsa düşer" if d.get("asim") else "")
            for a, d in kanallar.items())]
    ozet_yaz("\n".join(rapor))


def cpu_tamamla(olcumler, esl, yt=None, bugun=None):
    """İşlemcisi boş ölçümleri düzeltilmiş eşleştirmeyle yeniden işler (yerinde değiştirir).
    - "cpu_denendi" (tarih) işareti olmayan ölçümün videosunun açıklaması bir kez YouTube'dan alınır (50 video 1 kota
      birimi), sistem_bilgisi ile okunur ve ölçüm işaretlenir. İşaretli ölçüm bir daha API'ye gitmez: tanınmasa da,
      açıklaması alınamasa da (silinmiş/gizli video). Okuyucu işlemcisiz ölçümü zaten işaretli yazar.
    - Açıklamada işlemci yazmıyorsa kanalın test işlemcisi yalnız yeterince yeni videoya yazılır (kanal_islemcisi);
      yayın tarihi saklanmadığı için buna yalnız açıklama alınırken karar verilir, sonra boş kalır.
    - Kayıtlı ham metin (cpu_ham; "" = açıklamada işlemci satırı yok) her çalıştırmada API'siz yeniden eşleştirilir:
      cpu_bul düzelirse eski ölçüm de dolar.
    - Tanınırsa "cpu" yazılır, cpu_ham ve cpu_denendi silinir.
    Dönüş: {"doldurulan": [ölçüm], "taninmayan": [bu çalıştırmada ilk kez denenip tanınmayan], "kota": birim}."""
    bugun = bugun or datetime.date.today().isoformat()
    eksik = [k for k in olcumler if isinstance(k, dict) and k.get("tur") != "cpu" and not k.get("cpu") and k.get("video")]
    getir = sorted({k["video"] for k in eksik if "cpu_denendi" not in k}) if yt else []
    ham, yayin, birim = {}, {}, (yt.birim if yt else 0)
    for i in range(0, len(getir), 50):
        for v in yt.detaylar(getir[i:i + 50]):
            ham[v["id"]] = sistem_bilgisi(v["snippet"].get("description"))[0] or ""
            yayin[v["id"]] = v["snippet"].get("publishedAt")
    doldurulan, taninmayan = [], []
    for k in eksik:
        yeni = k["video"] in getir and "cpu_denendi" not in k
        h = k.get("cpu_ham")
        if yeni:
            h = ham.get(k["video"], h)     # açıklama alınamadıysa varsa eski ham metin kalır
            k["cpu_denendi"] = bugun
        if h is None:
            if yeni:
                taninmayan.append(k)
            continue
        metin = h or kanal_islemcisi(k.get("kanal"), yayin.get(k["video"]) if yeni else None)
        cpu = esl.cpu_bul(metin) if metin else None
        if cpu:
            k["cpu"] = cpu
            k.pop("cpu_ham", None)
            k.pop("cpu_denendi", None)
            doldurulan.append(k)
        else:
            k["cpu_ham"] = h
            if yeni:
                taninmayan.append(k)
    return {"doldurulan": doldurulan, "taninmayan": taninmayan, "kota": (yt.birim if yt else 0) - birim}


def cpu_tamamla_satiri(s):
    """cpu_tamamla sonucunun rapor satırı (boşsa None)."""
    if not s["doldurulan"] and not s["taninmayan"]:
        return None
    vid = sorted({k["video"] for k in s["doldurulan"]})
    tan = sorted({(k["video"], TK.cpu_ham_metni(k)) for k in s["taninmayan"]})
    return (f"- İşlemcisi boş ölçümler yeniden eşleştirildi: {len(s['doldurulan'])} ölçüm dolduruldu"
            + (f" ({', '.join(vid)})" if vid else "")
            + (f"; ilk kez denenip tanınmayan {len(s['taninmayan'])} ölçüm: "
               + ", ".join(f"{v} ({h})" for v, h in tan) if tan else "")
            + f" · YouTube kota: {s['kota']} birim")


def kart_bellekleri():
    """{kart adı: VRAM (GB)}: yayin/parcalar.json."""
    return {g["ad"]: g.get("vram") for g in _oku(os.path.join(KOK, "yayin", "parcalar.json"), {}).get("gpu", [])}


def tek_seferlik_duzeltme(olcumler, yt, bellek, bugun=None):
    """Eski kayıtlardaki iki okuma hatasını düzeltir (yerinde; ayar.json "ram_islemci_duzeltme" ile bir kez çalışır):
    - İşlemci: kanalın varsayılan işlemcisi yazılmış ama video o işlemciden eski ve açıklamasında işlemci satırı
      yoksa cpu boşaltılır (cpu_ham "" kalır; cpu_tamamla yeniden doldurmaz).
    - RAM: 8 GB ya da altı ve kartın VRAM'iyle aynı ya da kart GT 7xx ise ekran kartının belleği okunmuştur: None.
      Açıklamadaki RAM gerçekten bu değerse dokunulmaz.
    bellek: {kart adı: VRAM}. Dönüş: {"cpu": [ölçüm], "ram": [(ölçüm, eski değer)], "kota": birim}."""
    bugun, birim = bugun or datetime.date.today().isoformat(), yt.birim
    cpulu = [k for k in olcumler if k.get("tur") != "cpu" and k.get("cpu") and k["cpu"] == KANAL_ISLEMCI.get(k.get("kanal"))]
    ramli = [k for k in olcumler if k.get("tur") != "cpu" and k.get("ram") and k["ram"] <= 8
             and (k["ram"] == bellek.get(k.get("gpu")) or re.match(r"GT 7\d\d\b", k.get("gpu") or ""))]
    ids, bilgi = sorted({k["video"] for k in cpulu + ramli}), {}
    for i in range(0, len(ids), 50):
        for v in yt.detaylar(ids[i:i + 50]):
            bilgi[v["id"]] = (*sistem_bilgisi(v["snippet"].get("description")), v["snippet"].get("publishedAt"))
    s = {"cpu": [], "ram": []}
    for k in cpulu:
        ham, _, yayin = bilgi.get(k["video"], (None, None, None))
        if yayin and not ham and not kanal_islemcisi(k["kanal"], yayin):
            k.update(cpu=None, cpu_ham="", cpu_denendi=bugun)
            s["cpu"].append(k)
    for k in ramli:
        if bilgi.get(k["video"], (None, None))[1] != k["ram"]:
            s["ram"].append((k, k["ram"]))
            k["ram"] = None
    return {**s, "kota": yt.birim - birim}


def tek_seferlik_satirlari(s):
    """tek_seferlik_duzeltme sonucunun rapor satırları."""
    return [f"- Tek seferlik kontrol: {len(s['cpu'])} ölçümün işlemcisi, {len(s['ram'])} ölçümün RAM'i boşaltıldı "
            f"(YouTube kota: {s['kota']} birim)"] + \
           [f"  - işlemci: {k['video']}@{k['bas']} ({k.get('gpu')})" for k in s["cpu"]] + \
           [f"  - RAM {eski} GB: {k['video']}@{k['bas']} ({k.get('gpu')}, {k.get('cpu')})" for k, eski in s["ram"]]


def tek_seferlik_calistir():
    """Komut satırı: tek_seferlik_duzeltme'yi data/youtube/olcumler.json'a uygular. İşaret konmaz: ilk zamanlanmış
    çalıştırma, arada eklenen kayıtlar için bir kez daha bakar."""
    yt_anahtar = os.environ.get("YT_API_KEY")
    if not yt_anahtar:
        sys.exit("YT_API_KEY gerekli.")
    olcumler = _oku(OLCUMLER, [])
    s = tek_seferlik_duzeltme(olcumler, YouTube(yt_anahtar), kart_bellekleri())
    _yaz(OLCUMLER, olcumler)
    print("\n".join(tek_seferlik_satirlari(s)))


# GTA V Enhanced DirectX 12 "feature level 12_0" ister (oyunun hata iletisi). En yüksek düzeyi bunun altında olan
# kartlar (en.wikipedia.org/wiki/Feature_levels_in_Direct3D): NVIDIA Fermi, Kepler ve ilk Maxwell (GTX 745 / 750),
# AMD HD 5000 / 6000 ve ilk GCN (HD 7790, R7 260 / 360 ve R9 285 / 290 yeterlidir), Intel HD 2500 - 6000. Burada
# yazmayan kart "yetmez" sayılmaz.
DX12_0_YOK = re.compile(r"9500 GT\b|GT[SX]? [2-7]\d\d(?!\d)|HD [2-6]\d{3}\b|HD 7(?!790)\d{3}\b"
                        r"|R[579] (?:2[345]0|265|2[78]0X?|350|370)\b")
GTA5_SURUM_YAZISI = re.compile(rf"\b(?:{'|'.join(GTA5_ADLARI)}) (?:pc )?(legacy|enhanced)\b")


def gta5_yazan_surum(baslik, aciklama=None):
    """Başlığın, o söylemiyorsa açıklamanın açıkça yazdığı GTA V sürümü ("GTA V Legacy", "GTA 5 Enhanced") ya da None.
    Başlıkta "GTA 5 Legacy" öncedir, "Enhanced" ise herhangi bir yerde olabilir. Açıklama satır satır bakılır; başka
    videoya bağlantı veren satır ve iki sürümü birden anan açıklama sayılmaz."""
    b = normal(baslik)
    if "legacy" in GTA5_SURUM_YAZISI.findall(b):
        return GTA5_LEGACY
    if "enhanced" in b.split():
        return GTA5_ENHANCED
    surum = {s for m in (aciklama or "").splitlines() if "http" not in m.lower()
             for s in GTA5_SURUM_YAZISI.findall(normal(m))}
    return {"legacy": GTA5_LEGACY, "enhanced": GTA5_ENHANCED}[surum.pop()] if len(surum) == 1 else None


def gta5_surumu(baslik, aciklama, yayin, gpu):
    """"GTA 5" videosunun sürümü: (oyun kimliği, neden). Yeni videonun planı da kayıtlı ölçümlerin düzeltmesi de
    bununla karar verir. Sırayla: başlık / açıklama sürümü yazıyorsa o ("yazı"); video Enhanced çıkmadan yayımlandıysa
    Legacy ("tarih"); kart Enhanced'ı açamıyorsa (DX12_0_YOK) Legacy ("kart"); hiçbiri değilse sürüm belirsizdir:
    (Enhanced, None)."""
    yazan = gta5_yazan_surum(baslik, aciklama)
    if yazan:
        return yazan, "yazı"
    if yayin and yayin[:10] < ESKI_SURUM[GTA5_ENHANCED][0]:
        return GTA5_LEGACY, "tarih"
    if DX12_0_YOK.match(gpu or ""):
        return GTA5_LEGACY, "kart"
    return GTA5_ENHANCED, None


def gta5_surum_duzelt(olcumler, yt):
    """Enhanced'a yazılmış GTA V ölçümlerini sürümüne ayırır (yerinde; ayar.json "gta5_surum_duzeltme" ile bir kez
    çalışır; karar: gta5_surumu). Sürümü belirsiz kayıt Enhanced'da "kontrol" olur, notuna SURUM_BELIRSIZ yazılır.
    Ölçüm yeniden okunmaz; başlık, açıklama ve yayın tarihi yalnız bellekte kalır. Silinmiş videoda yalnız
    karta bakılır; videoların yarısından azı gelirse hiçbir kayda dokunulmaz (RuntimeError).
    Dönüş: {"legacy": {"yazı" | "tarih" | "kart": [ölçüm]}, "enhanced": [ölçüm], "belirsiz": [ölçüm], "kota": birim}."""
    birim, bilgi = yt.birim, {}
    kayitlar = [k for k in olcumler if k.get("oyun_id") == GTA5_ENHANCED]
    ids = sorted({k["video"] for k in kayitlar})
    for i in range(0, len(ids), 50):
        for v in yt.detaylar(ids[i:i + 50]):
            sn = v["snippet"]
            bilgi[v["id"]] = sn["title"], sn.get("description"), sn.get("publishedAt")
    if 2 * len(bilgi) < len(ids):
        raise RuntimeError("videoların çoğunun bilgisi alınamadı")
    s = {"legacy": {"yazı": [], "tarih": [], "kart": []}, "enhanced": [], "belirsiz": []}
    for k in kayitlar:
        k["oyun_id"], neden = gta5_surumu(*bilgi.get(k["video"], ("", None, None)), k.get("gpu"))
        if neden:
            (s["legacy"][neden] if k["oyun_id"] == GTA5_LEGACY else s["enhanced"]).append(k)
        else:
            oyun_yuzunden_kontrol(k, SURUM_BELIRSIZ)
            s["belirsiz"].append(k)
    return {**s, "kota": yt.birim - birim}


def gta5_surum_satirlari(s):
    """gta5_surum_duzelt sonucunun rapor satırları."""
    return [f"- GTA V sürüm ayrımı: {sum(map(len, s['legacy'].values()))} ölçüm Legacy'ye taşındı ("
            + ", ".join(f"{a} {len(v)}" for a, v in s["legacy"].items())
            + f"), {len(s['enhanced'])} ölçüm Enhanced'da kaldı, {len(s['belirsiz'])} ölçümün sürümü belirsiz "
            f"(YouTube kota: {s['kota']} birim)"] + \
           [f"  - belirsiz: {k['video']}@{k.get('bas')} ({k.get('gpu')}, {k.get('ayar')})" for k in s["belirsiz"]]


def eski_surum_isaretle(olcumler, yt, bakilan=()):
    """ESKI_SURUM'daki oyunlara yazılmış ölçümlerden videosu oyun çıkmadan yayımlananlara "eski_surum": true yazar (yerinde).
    İşaretli ölçüm silinmez; kalibrasyona ve kanıt listesine girmez, yeniden okunmaz. Oyun başına bir kez çalışır (bakilan:
    ayar.json "eski_surum_bakilan"); sonraki videoları zaten Eslestirici.oyun_basliktan eler. Yayın tarihi yalnız bellekte
    kalır. Silinmiş videoya dokunulmaz; videoların yarısından azı gelirse hiçbir kayda dokunulmaz (RuntimeError).
    Dönüş: {"isaretlenen": [ölçüm], "kota": birim}."""
    birim, yayin = yt.birim, {}
    kayitlar = [k for k in olcumler if k.get("oyun_id") in ESKI_SURUM and k["oyun_id"] not in bakilan and not k.get("eski_surum")]
    ids = sorted({k["video"] for k in kayitlar})
    for i in range(0, len(ids), 50):
        yayin.update((v["id"], v["snippet"].get("publishedAt")) for v in yt.detaylar(ids[i:i + 50]))
    if 2 * len(yayin) < len(ids):
        raise RuntimeError("videoların çoğunun bilgisi alınamadı")
    s = [k for k in kayitlar if yayin.get(k["video"]) and yayin[k["video"]][:10] < ESKI_SURUM[k["oyun_id"]][0]]
    for k in s:         # alan başa yazılır: sona eklenen alanlarla (yeniden okuma) push çakışması olmasın
        alanlar = list(k.items())
        yer = 1 + next((n for n, (a, _) in enumerate(alanlar) if a == "kanal"), 0)
        k.clear()
        k.update(alanlar[:yer] + [("eski_surum", True)] + alanlar[yer:])
    return {"isaretlenen": s, "kota": yt.birim - birim}


def eski_surum_satirlari(s):
    """eski_surum_isaretle sonucunun rapor satırları."""
    return [f"- Yenilenen oyunlar: {len(s['isaretlenen'])} ölçüm oyunun eski sürümünden, artık hesaba girmiyor "
            f"(YouTube kota: {s['kota']} birim)"] + \
           [f"  - {k['oyun_id']}: {k['video']}@{k.get('bas')} ({k.get('gpu')}, {k.get('ayar')})" for k in s["isaretlenen"]]


def kart_surumu_duzelt(olcumler, yt, esl):
    """Eski kayıtlarda iki eşleştirme hatasını düzeltir (yerinde; ayar.json "kart_surumu_duzeltme" ile bir kez çalışır):
    - Kart: başlıkta bellek yazmayan kartın yanlış sürümü ("GTX 780" -> 6GB) açıklamadakiyle, yoksa en yaygın sürümle
      değişir (gpu_basliktan). Yalnız aynı kartın bellek sürümü değişir.
    - Performance Mode: bölüm adında yazan kayıt "performans_modu" ile işaretlenir, "kontrol" olur (öğrenmeye girmez).
    CPU, çok oyunlu ve kendi kart tablosu olan kanalın kayıtlarına bakılmaz. Başlık ve açıklama yalnız bellekte kalır.
    Dönüş: {"kart": [(ölçüm, eski kart)], "performans": [ölçüm], "kota": birim}."""
    birim, bilgi = yt.birim, {}
    kayitlar = [k for k in olcumler if k.get("tur") != "cpu" and not k.get("cok_oyunlu") and k.get("kanal") not in KANAL_LAPTOP]
    ids = sorted({k["video"] for k in kayitlar})
    for i in range(0, len(ids), 50):
        for v in yt.detaylar(ids[i:i + 50]):
            aciklama = v["snippet"].get("description")
            bilgi[v["id"]] = (esl.gpu_basliktan(v["snippet"].get("title") or "", aciklama),
                              {bas for bas, ad in bolum_satirlari(aciklama) if (bolum_etiketi(ad) or {}).get("performans_modu")})
    if 2 * len(bilgi) < len(ids):
        raise RuntimeError("videoların çoğunun bilgisi alınamadı")

    def taban(kart):
        return re.sub(r" \d+ ?GB$", "", kart or "")
    s = {"kart": [], "performans": []}
    for k in kayitlar:
        kart, performans = bilgi.get(k["video"], (None, ()))
        if kart and kart != k.get("gpu") and taban(kart) == taban(k.get("gpu")):
            s["kart"].append((k, k["gpu"]))
            k["gpu"] = kart
        if k.get("bas") in performans and not k.get("performans_modu"):
            k["performans_modu"] = True
            k["durum"] = "kontrol"
            for a in ("ornek", "dogrulama", "kesit"):
                if a == "kesit" or k.get(a) == "bekliyor":
                    k.pop(a, None)
            s["performans"].append(k)
    return {**s, "kota": yt.birim - birim}


def kart_surumu_satirlari(s):
    """kart_surumu_duzelt sonucunun rapor satırları."""
    sayi = {}
    for k, eski in s["kart"]:
        sayi[eski, k["gpu"]] = sayi.get((eski, k["gpu"]), 0) + 1
    return [f"- Kart sürümü: {len(s['kart'])} ölçümün kartı düzeltildi, {len(s['performans'])} ölçüm Performance Mode "
            f"olarak ayrıldı (YouTube kota: {s['kota']} birim)"] + \
           [f"  - {eski} -> {yeni}: {n} ölçüm" for (eski, yeni), n in sorted(sayi.items())] + \
           [f"  - Performance Mode: {k['video']}@{k.get('bas')} ({k.get('gpu')})" for k in s["performans"]]


def oyun_ram_duzelt(olcumler, yt, esl):
    """Kayıtların videolarını yeniden eşleştirir ve RAM'lerini açıklamadan okur (yerinde). Başlık, açıklama ve yayın
    tarihi yalnız bellekte kalır.
    - Oyun (GPU ölçümleri): başlık listedeki başka oyunu gösteriyorsa oyun_id düzelir; orada aynı video + bölüm + kart
      + ayar zaten varsa ya da video listede olmayan başka oyununsa (Eslestirici.baska_oyun) kayıt silinmez: "kontrol"
      olur, notuna YANLIS_OYUN yazılır, bekleyen yeniden okumaları kalkar. Emin olunmayan kayda dokunulmaz. Minecraft
      sayfaları bölüme göre, GTA V'in sürümleri açıklama ve karta göre de (gta5_surum_duzelt) seçildiği için
      birbirinin yerine sayılır.
    - RAM (bütün ölçümler): ram_bul'un okuduğu değer yazılır; None ise kayıttaki değer kalır.
    Dönüş: {"tasinan": [(ölçüm, eski, yeni oyun)], "kontrol": [ölçüm], "emin_degil": [ölçüm], "ram_dolan": [ölçüm],
    "ram_duzelen": [(ölçüm, eski değer)], "ram_yok": [ölçüm], "kota": birim}."""
    birim, bilgi = yt.birim, {}
    ids = sorted({k["video"] for k in olcumler if k.get("video")})
    for i in range(0, len(ids), 50):
        for v in yt.detaylar(ids[i:i + 50]):
            sn = v["snippet"]
            bilgi[v["id"]] = (sn["title"], sn.get("publishedAt"), ram_bul(sn.get("description")))

    def anahtar(k, oyun):
        return k["video"], k.get("bas"), oyun, k.get("gpu"), k.get("ayar")
    var = {anahtar(k, k.get("oyun_id")) for k in olcumler if k.get("tur") != "cpu"}
    s = {a: [] for a in ("tasinan", "kontrol", "emin_degil", "ram_dolan", "ram_duzelen", "ram_yok")}
    for k in olcumler:
        if k.get("video") not in bilgi:
            continue
        baslik, yayin, ram = bilgi[k["video"]]
        if ram is None:
            s["ram_yok"].append(k)
        elif not k.get("ram"):
            k["ram"] = ram
            s["ram_dolan"].append(k)
        elif k["ram"] != ram:
            s["ram_duzelen"].append((k, k["ram"]))
            k["ram"] = ram
        eski = k.get("oyun_id")
        yeni = esl.oyun_basliktan(baslik, yayin)
        if (k.get("tur") == "cpu" or k.get("cok_oyunlu") or yeni == eski or (yeni in MINECRAFT_JAVA and eski in MINECRAFT_JAVA)
                or {yeni, eski} == {GTA5_ENHANCED, GTA5_LEGACY} or yanlis_oyun_mu(k)):
            continue
        if yeni and anahtar(k, yeni) not in var:
            k["oyun_id"] = yeni
            var.add(anahtar(k, yeni))
            s["tasinan"].append((k, eski, yeni))
        elif yeni or esl.baska_oyun(baslik, eski, yayin):
            oyun_yuzunden_kontrol(k, YANLIS_OYUN)
            s["kontrol"].append(k)
        else:
            s["emin_degil"].append(k)
    return {**s, "kota": yt.birim - birim}


def oyun_ram_calistir():
    """Komut satırı: oyun_ram_duzelt'i data/youtube/olcumler.json'a uygular (yeniden çalıştırmak zararsızdır)."""
    yt_anahtar = os.environ.get("YT_API_KEY")
    if not yt_anahtar:
        sys.exit("YT_API_KEY gerekli.")
    oyunlar = _oku(os.path.join(KOK, "yayin", "oyunlar.json"), [])
    ad = {o["id"]: o["ad"] for o in oyunlar}
    olcumler = _oku(OLCUMLER, [])
    s = oyun_ram_duzelt(olcumler, YouTube(yt_anahtar),
                        Eslestirici(oyunlar, _oku(os.path.join(KOK, "yayin", "parcalar.json"), {"gpu": [], "cpu": []})))
    _yaz(OLCUMLER, olcumler)

    def yer(k):
        return f"{k['video']}@{k.get('bas')} ({k.get('gpu')}, {k.get('ayar')})"
    print(f"YouTube kota: {s['kota']} birim")
    for k, eski, yeni in s["tasinan"]:
        print(f"taşındı: {ad.get(eski, eski)} -> {ad.get(yeni, yeni)}: {yer(k)}")
    for baslik, a in (("kontrole alındı", "kontrol"), ("emin değil", "emin_degil")):
        for k in s[a]:
            print(f"{baslik}: {ad.get(k['oyun_id'], k['oyun_id'])}: {yer(k)}")
    print(f"RAM: dolan {len(s['ram_dolan'])}, düzelen {len(s['ram_duzelen'])}, açıklamada okunamayan (dokunulmadı) "
          f"{len(s['ram_yok'])}")


def cpu_geri_doldur():
    """Komut satırı: data/youtube/olcumler.json'daki işlemcisi boş ölçümleri cpu_tamamla ile doldurur."""
    yt_anahtar = os.environ.get("YT_API_KEY")
    if not yt_anahtar:
        sys.exit("YT_API_KEY gerekli.")
    esl = Eslestirici(_oku(os.path.join(KOK, "yayin", "oyunlar.json"), []),
                      _oku(os.path.join(KOK, "yayin", "parcalar.json"), {"gpu": [], "cpu": []}))
    olcumler = _oku(OLCUMLER, [])
    s = cpu_tamamla(olcumler, esl, YouTube(yt_anahtar))
    _yaz(OLCUMLER, olcumler)
    print(cpu_tamamla_satiri(s) or f"Değişiklik yok (denenmiş ölçümler API'ye gitmez); YouTube kota: {s['kota']} birim")


def olcekleme_geri_doldur():
    """Daha önce işlenmiş (ayrıntısı artık istenmeyen) videoların açıklamalarını bir kez okuyup ölçekleme
    desteğini data/youtube/olcekleme.json'a ekler. YouTube kotası: 50 video başına 1 birim. Oyun: videonun
    ölçümlerindeki oyun, ölçümü yoksa başlıktan."""
    yt_anahtar = os.environ.get("YT_API_KEY")
    if not yt_anahtar:
        sys.exit("YT_API_KEY gerekli.")
    yt = YouTube(yt_anahtar)
    esl = Eslestirici(_oku(os.path.join(KOK, "yayin", "oyunlar.json"), []),
                      _oku(os.path.join(KOK, "yayin", "parcalar.json"), {"gpu": [], "cpu": []}))
    olcumler = _oku(OLCUMLER, [])
    oyun = {k["video"]: k["oyun_id"] for k in olcumler if k.get("oyun_id")}
    ids = sorted(set(_oku(ISLENEN, [])) | set(oyun) | set(_oku(HATALAR, {})))
    depo = _oku(OLCEKLEME, {})
    eklenen = []
    for i in range(0, len(ids), 50):
        for v in yt.detaylar(ids[i:i + 50]):
            oyun_id = oyun.get(v["id"]) or esl.oyun_basliktan(v["snippet"]["title"], v["snippet"].get("publishedAt"))
            once = set(depo.get(str(oyun_id), {}))
            if olcekleme_kaydet(depo, oyun_id, v["id"], olcekleme_teknikleri(v["snippet"].get("description"))):
                eklenen.append((oyun_id, sorted(set(depo[str(oyun_id)]) - once), v["id"]))
    _yaz(OLCEKLEME, dict(sorted(depo.items(), key=lambda x: int(x[0]))))
    print(f"{len(ids)} video, YouTube kota: {yt.birim} birim, yeni destek: {len(eklenen)}")
    for oyun_id, t, vid in eklenen:
        print(f"  {oyun_id}: {', '.join(t)} ({vid})")


if __name__ == "__main__":
    if sys.argv[1:] == ["--olcekleme"]:
        olcekleme_geri_doldur()
    elif sys.argv[1:] == ["--cpu-tamamla"]:
        cpu_geri_doldur()
    elif sys.argv[1:] == ["--ram-islemci-duzelt"]:
        tek_seferlik_calistir()
    elif sys.argv[1:] == ["--oyun-ram-duzelt"]:
        oyun_ram_calistir()
    else:
        argumanlar = [a for a in sys.argv[1:] if not a.startswith("--sure")]
        sure = next((int(a.split("=", 1)[1]) for a in sys.argv[1:] if a.startswith("--sure=")), None)
        calistir(int(argumanlar[0]) if argumanlar else 3, sure)
