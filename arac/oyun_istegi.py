"""
Kaldırır Mı? - Oyun isteklerini hızlı işleme
--------------------------------------------
GitHub Actions bunu bir oyun isteği gelince çalıştırır (.github/workflows/oyun_istegi.yml): Supabase'deki
"oyun_istekleri" tablosuna yeni kayıt düşünce Edge Function (supabase/functions/oyun-istegi) en fazla 30 dakikada
bir repository_dispatch gönderir. Elle de çalıştırılabilir:  python arac/oyun_istegi.py

Sadece bekleyen istekleri işler, günlük güncellemenin (arac/gunluk.py) aynı kodunu kullanır:
  1. Son 30 günün isteklerini Supabase'den okur, Steam'de arar (istenen_oyunlar; data/oyun_istekleri.json).
  2. Listede olmayan istenen oyunların gereksinimlerini Steam'den çeker, uygun olanları ekler (oyunlari_ekle).
  3. Oyun eklendiyse yayin/oyunlar.json ve yayin/surum.json'u yeniden üretir (oyun_listesini_yaz).
Haberler, kapak düzeltme, Steam inceleme bilgisi, topluluk kalibrasyonu ve yeni oyun taraması ÇALIŞMAZ;
onlar günlük işte kalır. Kalibrasyon katsayıları önceki günlük işin dosyalarından okunur.

Süre sınırı: Steam'e giden işler (arama, popülerlik, oyun ayrıntısı) en fazla SURE_SINIRI sürer; dolunca kalan
istekler ve oyunlar bir sonraki çalıştırmaya kalır. Böylece liste üretimi ve commit, iş akışının 15 dakikalık
sınırına (timeout-minutes) takılmadan biter (son Steam isteği yeniden denemelerle birkaç dakika uzayabilir).
"""
import datetime
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gunluk as G  # noqa: E402

SURE_SINIRI = 6 * 60   # saniye


def bekleyen_istekler(bugun, bitis=None):
    """Steam'de bulunan ama listede olmayan, bugün bakılacak istenen oyunların appid'leri, istek sırasıyla. Daha önce
    listeye girememiş olana (çıkmamış, gereksinimi yok) ancak vakti gelince yeniden bakılır (G.yeniden_bakilir)."""
    istenen = G.istenen_oyunlar(bugun, bitis)
    bilinen, atlanan = G.bilinen_oyunlar()
    return list(dict.fromkeys(int(a) for a in istenen if int(a) not in bilinen
                              and (int(a) not in atlanan or G.yeniden_bakilir(atlanan[int(a)], bugun))))


def calistir(bugun, sure_siniri=SURE_SINIRI):
    """Dönüş: {"bekleyen": [...appid], "eklenen": [...ad], "surum": yeni sürüm ya da None}"""
    bitis = time.monotonic() + sure_siniri
    G.SONUC.clear()
    bekleyen = bekleyen_istekler(bugun, bitis)
    print(f"Bugün bakılacak istenen oyun: {len(bekleyen)}")
    eklenen = G.oyunlari_ekle({a: "elle" for a in bekleyen}, bugun, bitis, tekrar=False) if bekleyen else []
    surum = None
    if eklenen:
        onceki = G.oku(os.path.join(G.YAYIN, "surum.json"), {}).get("surum")
        G.oyun_listesini_yaz()
        G.oyun_listesini_yaz(kalibrasyon_sonra=True)
        yeni = G.oku(os.path.join(G.YAYIN, "surum.json"), {}).get("surum")
        surum = yeni if yeni != onceki else None
    return {"bekleyen": bekleyen, "eklenen": eklenen, "surum": surum}


def main(bugun=None):
    bugun = bugun or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    print(f"Oyun istekleri: {bugun}")
    try:
        s = calistir(bugun)
    except Exception as e:  # noqa: BLE001 - iş kırmızı biter ama istisna metni (istenen ad geçebilir) loga yazılmaz
        hata = G.hata_yeri(e)
        print(f"Oyun istekleri işlenemedi: {hata}")
        raise SystemExit(1) from None
    ozet = [
        f"## Oyun istekleri ({bugun})",
        f"- Eklenen: {len(s['eklenen'])} " + (f"({', '.join(s['eklenen'][:20])})" if s["eklenen"]
                                             else f"— {G.eklenmeme_nedeni()}"),
        *G.istek_satirlari(),
        *G.yetiskin_satirlari(bugun),
        f"- Yeni liste sürümü: {s['surum'] or 'değişmedi'}",
    ]
    if G.ISTEK_RAPORU.get("sure_doldu"):
        ozet.append(f"- Süre sınırı ({SURE_SINIRI // 60} dk) doldu: kalanlar sonraki çalıştırmada işlenecek")
    print("\n".join(ozet))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("\n".join(ozet) + "\n")


if __name__ == "__main__":
    main()
