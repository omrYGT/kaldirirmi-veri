# Claude için kurallar

Bu deponun kuralları **GEMINI.md**'de; önce onu oku ve uy.

Ek olarak:
- Testleri her zaman `python arac/testleri_calistir.py` ile çalıştır. Testlerden önce ve sonra `git status` temiz
  olmalı (betik bunu denetler; test repodaki bir dosyayı değiştirirse başarısız olur).
- Push'tan önce `git pull --rebase` yap.

## Sürüm hazırlığı
- Sürüm haberi: metin (7 dil), kapak ve görseller hazırlanır; Ömer'e önizleme gösterilir.
  1. `data/surum_notlari.json`'a sürümün Türkçe başlığı ve özeti yazılır.
  2. `arac/haber_gorseli/ayarlar.json`'a sürümün renkleri, simgeleri ve ekranları eklenir (yoksa sade bir kapak çizilir;
     en az bir metin içi görsel yine gerekir).
  3. `python arac/haber_gorseli/uret.py X.Y.Z` görselleri `yayin/duyuru/X-Y-Z/`'ye, adreslerini
     `data/surum_haberleri/X-Y-Z.json`'a yazar.
  4. O dosyaya 7 dilin metni elle yazılır. Eksik kalırsa `motor/test_surum_haberi.py` kalır.
