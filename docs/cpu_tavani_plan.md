# İşlemci (CPU) tavanı: gerçek ölçümle doğrulama planı

Durum: **plan, kod yok.** Tarih: 2026-12-05.

## Sorun

Motor, işlemcinin verebileceği en yüksek FPS'i tek bir sabitle tahmin ediyor:

```
cpu_tavan = 100 × işlemci puanı / önerilen işlemci puanı      (önerilen yoksa: 60 × puan / minimum puan)
```

- "Önerilen işlemci = 100 FPS" ve "minimum işlemci = 60 FPS" sabitleri **hiçbir ölçümle sınanmadı.**
- `data/youtube/olcumler.json` içindeki 27 ölçümün hepsi güçlü işlemcili test bilgisayarlarından geliyor (Ryzen 7 9800X3D, i5-12600KF).
- Motor bu ölçümlerin hepsinde ekran kartını sınırlayıcı buluyor. Bu yüzden geri test CPU tarafını hiç görmüyor.
- `kalibrasyon/` klasöründeki veriler tek bir laptoptan geliyor.
- Uygulamada CPU kaynaklı uyarılar artık "İşlemcin sınırlayabilir (tahmini)" diyor. Bu plan tamamlanınca o dil yeniden değerlendirilir.

İlk düzeltme yapıldı: "X or Y" biçimindeki işlemci alternatiflerinde geometrik ortalama yerine **en zayıf** işlemci referans alınıyor (`motor/parcalar.py` → `islemci_alternatifi`). Bu düzeltme sabiti değiştirmiyor, sadece referansı düzeltiyor.

## 1. Hangi videolar?

Aranan video: **aynı ekran kartı, farklı işlemciler**, ekranda FPS sayacı (RTSS / MSI Afterburner) ve oyun oyun bölümler.

| Kanal | Neden uygun | Dikkat |
|---|---|---|
| Testing Games | "Ryzen 5 3600 vs 5600 vs i5-12400" tarzı, yan yana ekran, her oyun ayrı bölüm, RTSS sayacı. Tam aradığımız biçim. | Topluluk bu tür kanalların bazı sonuçlarından şüphe ediyor. Önce aşağıdaki güven kontrolünden geçmeli. |
| Hardware Unboxed | Çok işlemcili, aynı RTX 4090/5090 ile 1080p testleri. Güvenilir. | Ekranda sayaç yok, çubuk grafik var. Gemini grafikten okuyabilir ama ayrı bir istem gerekir. |
| Gamers Nexus | Titiz CPU testleri, ortalama ve %1 low. | Az oyun; grafik biçimi. Daha çok güven kontrolü için. |
| zWORMz Gaming (mevcut) | Zaten okunuyor. | Ekran kartı testi; işlemci hep 9800X3D. CPU tavanını sınamaz. |

Öneri sırası:
1. Testing Games ile başla, çünkü en çok veriyi en az istekle veriyor.
2. Sonuçları Hardware Unboxed ortalamalarıyla karşılaştır.

**Güven kontrolü:** Aynı oyun + işlemci + kart için iki kanalın sonucu %15'ten fazla ayrılıyorsa o kanalın o videosu kullanılmaz. Ayrılan videolar raporda listelenir.

Kanal kimlikleri (`UC...`) eklenirken elle doğrulanacak. Mevcut kuraldaki gibi isimle değil kimlikle eşleşecek.

## 2. Okuyucuda gereken değişiklikler (sonra yapılacak)

1. **Yeni video türü: "CPU karşılaştırma".** Başlıkta birden fazla işlemci adı ve "vs" geçer.
   - Ekran kartı başlıkta değil açıklamada yazar.
   - Kanal için bir `KANAL_TUR = "cpu"` ayarı eklenir.
2. **Yan yana ekran.** Bir bölümde 2–4 sayaç var.
   - Gemini her panelin işlemci adını ve FPS'ini ayrı okur.
   - Bir bölüm = 2–4 ölçüm. İstek başına veri GPU videolarına göre 2–4 kat fazla.
3. **Ölçüm kaydı:** Mevcut alanlara ek olarak:
   - `"tur": "cpu"`,
   - `"grup"` (video + bölüm; aynı ekrandaki ölçümleri bağlar).
4. **k kalibrasyonunu korumak.** Oyun bazlı `k` ekran kartı tarafını ayarlar.
   - İşlemcinin sınırladığı ölçümler `k` hesabına girerse `k` bozulur.
   - `topluluk_kalibrasyon` ve `olcekleme_eslestir`, `"tur": "cpu"` ölçümleri ve motorun CPU sınırlı bulduğu ölçümleri `k` hesabından dışarıda bırakmalı.
   - Bu kural okuyucudan **önce** yazılmalı ve test edilmeli.

## 3. Gemini kotasının paylaşımı

Bugünkü sınırlar:
- Ücretsiz katmanda **model başına günde 20 istek**. İki model var (ana + yedek).
- **Günde ~8 saat video** sınırı var. Kodda 7 saat sayılıyor (`GUNLUK_VIDEO_SANIYE`, `data/youtube/butce.json`).

Öneri:
- **Tek sayaç kalır.** CPU okuyucusu aynı `butce.json`'u kullanır, toplam asla 7 saati aşmaz.
- **CPU payı sabit:** günde en fazla **2 saat video ve 6 istek** (`CPU_GUNLUK_SANIYE`, `CPU_GUNLUK_ISTEK`). Kalanı GPU okuyucusunda kalır.
- **Sıra:** aynı iş (workflow) önce GPU videolarını, sonra CPU videolarını işler.
  - GPU tarafı oyun başına `k` için asıl veri. Önceliği o korur.
  - CPU payı kullanılmazsa GPU'ya geçmez. Böylece bütçe hesabı basit kalır.
- **Hedefe ulaşınca CPU payı kapanır.** Hedef: 30+ ölçüm ve 10+ oyun (aşağıda). Sonra sadece yeni işlemci nesilleri için ayda birkaç video okunur.

Tahmini süre:
- Bir CPU videosu ~10 oyun ve 3 işlemci içerir; ~2 istekte ~30 ölçüm verir.
- Günde 6 istekle **ilk hafta içinde** karar eşiği (30 ölçüm / 10 oyun) aşılır. Bu sayı, güven kontrolünden geçen videolar yeterliyse geçerli.

## 4. Sabit nasıl öğrenilir?

### a) Hangi ölçümler kullanılır?

Sadece **işlemcinin gerçekten sınırladığı** ölçümler. Şartlar:
- Motorun ekran kartı tahmini ölçülen FPS'in en az 1,3 katı olmalı. Yani kart çok güçlü (ör. RTX 4090, 1080p).
- FPS kilidi, kare üretimi (FG) ve ölçekleme olmamalı. Mevcut okuyucu kuralları aynen geçerli.
- Oyunun önerilen ya da minimum işlemcisi tanınmış olmalı.

### b) Önce eğim, sonra sabit

1. **Eğim (ölçeklenme).** Aynı video + bölümdeki işlemci çiftlerinde oyun, kart ve ayar aynıdır.
   - Oran `fps_A / fps_B` ile `puan_A / puan_B` karşılaştırılır.
   - Motor bugün doğrusal varsayıyor (`fps ∝ puan`). Çiftlerden `fps ∝ puan^b` için `b` bulunur.
   - `b` 1'e yakınsa (%95 aralık 1'i içeriyorsa) formül değişmez. Değilse işlemci puanı ölçeği gözden geçirilir. Bu sabit değişikliğinden ayrı bir iş.
2. **Sabit.** Her ölçüm için:
   ```
   C_i = ölçülen FPS × önerilen işlemci puanı / işlemci puanı / ek.tum
   ```
   - Önerilen sabit `C` = oyunlara göre ağırlıklı medyan. Her oyun eşit sayılır, çok ölçümlü oyun baskın olmaz.
   - Minimum işlemci için aynı hesap ayrı yapılır. Hedef sabit: `60`.
3. **Oyun türü farkı.** Rekabetçi oyunlarla (CS2, VALORANT) AAA oyunlar arasında `C` belirgin ayrılıyorsa iki seçenek var:
   - tür bazlı iki sabit;
   - en az 3 ölçümlü oyunlarda, `k` gibi oyun bazlı CPU düzeltmesi.
   Önce tek sabit denenir.
4. **Ayar etkisi.** CPU videoları genelde 1080p Düşük/Orta ayarda çekilir. Uygulama 0.12.2'den beri tavan ayara göre çarpılır (`F.TAVAN_AYAR`: Düşük 1,10 · Orta 1,05 · Yüksek 1,00 · Ultra 0,95); önceki sürümler ayarı yok sayar. `C` hesaplanırken ölçülen FPS önce bu çarpana bölünür. Hatalar ayara göre ayrı raporlanır.

### c) Karar kuralı (geri test ile aynı)

`arac/geri_test.py`'ye yeni bir aday eklenir: **"d) öğrenilmiş CPU sabiti"**.
- Oyun bazında çapraz doğrulama yapılır: her oyun, kendisi hiç görülmeden öğrenilen sabitle tahmin edilir.

Sabit sadece şu şartların hepsi sağlanırsa değişir:
- En az **30 ölçüm ve 10 oyun** (`EN_AZ_OLCUM`, `EN_AZ_OYUN`).
- Medyan yüzde hata hem "yok" hem "video" modunda **en az 2 puan** düşer (`KABUL_PUAN`).
- Oyunlar yeniden örneklenerek (bootstrap) bulunan %95 aralığın üst ucu 0'ın altında kalır.
- GPU tarafındaki mevcut geri test sonucu **kötüleşmez**. Mevcut 27 ölçüm CPU sınırına takılmadığı için değişmemeli.

### d) Değişiklik nereye yazılır?

Sabit dört yerde **birlikte** değişir. Eşitlik testi (`site/test_fps_motoru.py`) hepsini sınar:
- Dart: `lib/motor/fps_motoru.dart`
- `site/fps_motoru.py`
- `motor/topluluk_kalibrasyon.py` kopyası
- `arac/geri_test.py` kopyası

Uygulama sürümünden bağımsız olarak veriyle göndermek için bir seçenek: sabit `yayin/parcalar.json`'a yazılır (ör. `"cpuSabiti": {"oner": 100, "min": 60}`). Uygulama yoksa bugünkü değerleri kullanır. Bu bir şema eklemesi; `veriSemasi` artmaz.

## 5. Uygulamadaki dil

- Sabit doğrulanana kadar CPU uyarıları "(tahmini)" ve "İşlemci sınırı henüz gerçek ölçümle doğrulanmadı." notuyla kalır.
- Karar kuralı geçerse not kaldırılır. Uyarı metni "İşlemcin sınırlıyor: ..." olur.

## Sıra (özet)

1. ~~`k` hesabında CPU sınırlı ölçümleri dışlama kuralı ve testi.~~ **Yapıldı:** ekran kartı tahmini işlemci tavanının %90'ını geçen gruplar `k`'ya girmez, `data/cpu_sinirli.json`'a yazılır (`topluluk_kalibrasyon.CPU_YAKIN`; `geri_test` aynı kuralı uygular). İlk gün 27 ölçümün hiçbiri etkilenmedi (en yüksek oran 0,71). **06.12.2026 düzeltmesi:** oran artık katsayısız ekran kartı tahminiyle değil ÖLÇÜLEN FPS'le hesaplanır (ölçülen / tavan ≥ 0,9). Tahmin, k'si 1'den küçük oyunlarda fazla çıktığı için ekran kartının sınırladığı ölçümleri dışlıyordu (The Blood of Dawnwalker, RTX 4060 Düşük: tahmin 103, tavan 113, ölçülen 60). Tavandan uzak ölçümün oranı tavansız ekran kartı tahminine göre alınır. `cpu_sinirli.json`'daki `yakinlik` de ölçülen / tavan oldu.
2–6. adımlar (işlemci videolarını okuma) 0.10.0 sürümünden sonraya ertelendi.
2. ~~`KANAL_TUR = "cpu"`; yan yana ekran istemi; `"tur"` / `"grup"` alanları; `"tur": "cpu"` kayıtlarını `k` / `kanit` / GPU geri testinden dışlama.~~ **Kodlandı (`arac/youtube_fps.py`, `motor/topluluk_kalibrasyon.py`, `motor/kanit.py`, `arac/geri_test.py`).** Geriye yalnızca doğrulanmış `UC...` kanal kimliklerini `KANALLAR` ve `KANAL_TUR`'a eklemek kaldı.
3. ~~Kota payı: 2 saat + 6 istek, tek `butce.json`.~~ **Kodlandı (`CPU_GUNLUK_SANIYE`, `CPU_GUNLUK_ISTEK`, `cpu_hedef_doldu_mu`).**
4. Güven kontrolü raporu (iki kanal karşılaştırması).
5. Geri teste "d) öğrenilmiş CPU sabiti" adayı.
6. 30 ölçüm / 10 oyun eşiği aşılınca karar. Geçerse sabit dört kopyada birlikte değişir, uygulamadaki not kalkar.
