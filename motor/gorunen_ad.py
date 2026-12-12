"""
Kaldırır Mı? – Görünen ad temizliği

Yayına giden görünen adlardan (yayin/oyunlar.json "ad", yayin/haberler.json "kaynak", site sayfa adresleri)
™ ® © işaretlerini ve bıraktıkları fazla boşlukları atar: "Call of Duty®: Warzone™" -> "Call of Duty: Warzone",
"Kingdom Rush  - Tower Defense" -> "Kingdom Rush - Tower Defense".
Ham adlar (data/*.json) değişmez: Steam, PCGamingWiki ve YouTube eşleştirmeleri onları kullanır.
"""
import re

ISARETLER = re.compile(r"[™®©]")


def temizle(ad):
    """İşaretleri siler, boşlukları teke indirir ve baştaki/sondaki boşlukları atar. Boş kalırsa ham adı döndürür."""
    if not isinstance(ad, str):
        return ad
    # Eşleştiricilerle (PCGW, YouTube, ölçekleme, Günlük) aynı kural: işaret boşluk bırakmadan silinir ve
    # boşluklar teke iner; böylece temiz addan çıkan eşleştirme anahtarı ham adınkiyle aynı kalır.
    s = ISARETLER.sub("", ad)
    s = re.sub(r"\s+", " ", s).strip()
    return s or ad
