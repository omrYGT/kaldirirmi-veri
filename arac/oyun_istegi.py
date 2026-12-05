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
"""
import datetime
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gunluk as G  # noqa: E402


def bekleyen_istekler(bugun):
    """Steam'de bulunan ama listede olmayan (ve atlanmamış) istenen oyunların appid'leri, istek sırasıyla."""
    istenen = G.istenen_oyunlar(bugun)
    bilinen, atlanan = G.bilinen_oyunlar()
    return list(dict.fromkeys(int(a) for a in istenen if int(a) not in bilinen and int(a) not in atlanan))


def calistir(bugun):
    """Dönüş: {"bekleyen": [...appid], "eklenen": [...ad], "surum": yeni sürüm ya da None}"""
    bekleyen = bekleyen_istekler(bugun)
    print(f"Listede olmayan istenen oyun: {len(bekleyen)}")
    eklenen = G.oyunlari_ekle({a: "elle" for a in bekleyen}, bugun) if bekleyen else []
    surum = None
    if eklenen:
        onceki = G.oku(os.path.join(G.YAYIN, "surum.json"), {}).get("surum")
        G.oyun_listesini_yaz()
        G.oyun_listesini_yaz(kalibrasyon_sonra=True)
        yeni = G.oku(os.path.join(G.YAYIN, "surum.json"), {}).get("surum")
        surum = yeni if yeni != onceki else None
    return {"bekleyen": bekleyen, "eklenen": eklenen, "surum": surum}


def main():
    bugun = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    print(f"Oyun istekleri: {bugun}")
    s = calistir(bugun)
    ozet = [
        f"## Oyun istekleri ({bugun})",
        f"- İstek (son 30 gün): {G.ISTEK_RAPORU['istek']}, Steam'de eşleşen: {G.ISTEK_RAPORU['eslesen']}, "
        f"listede zaten olan: {G.ISTEK_RAPORU['zaten_var']}, bu çalıştırmada aranan: {G.ISTEK_RAPORU['aranan']}",
        f"- Listede olmayan istenen oyun: {len(s['bekleyen'])}",
        f"- Eklenen: {len(s['eklenen'])}" + (f" ({', '.join(s['eklenen'][:20])})" if s["eklenen"] else ""),
        f"- Yeni liste sürümü: {s['surum'] or 'değişmedi'}",
    ]
    print("\n".join(ozet))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("\n".join(ozet) + "\n")


if __name__ == "__main__":
    main()
