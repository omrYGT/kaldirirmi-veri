"""
Kaldırır mı? - Popülerlik istatistikleri
----------------------------------------
SteamSpy'dan en çok sahip olunan 2000 oyunun olumlu inceleme ve sahip sayılarını alır,
aynı klasöre "istatistik.json" olarak kaydeder. Uygulamadaki "Popüler oyunlar" sıralaması
bu verilere göre yapılır (anlık oyuncu sayısı botlarla şişirilebildiği için kullanılmaz).

Çalıştırma:  python steamspy_istatistik.py      (yaklaşık 2 dakika sürer)
"""
import json
import os
import re
import sys
import time
import urllib.request

CIKTI = os.path.join(os.path.dirname(os.path.abspath(__file__)), "istatistik.json")
USER_AGENT = "KaldirirMi-VeriToplayici/1.0 (kisisel proje)"


def indir(url, deneme=4):
    for i in range(deneme):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:
            print(f"   ! Hata: {e}. 30 sn sonra tekrar denenecek...")
            time.sleep(30)
    return None


def sahip_sayisi(metin):
    m = re.match(r"([\d,]+)", str(metin or "0"))
    return int(m.group(1).replace(",", "")) if m else 0


def main():
    print("=" * 52)
    print("  Kaldırır mı? - Popülerlik istatistikleri")
    print("=" * 52)
    sonuc = {}
    for sayfa in (0, 1):
        if sayfa:
            print("   SteamSpy kuralı gereği 1 dakika bekleniyor...")
            time.sleep(61)
        print(f"   Sayfa {sayfa + 1}/2 indiriliyor...")
        veri = indir(f"https://steamspy.com/api.php?request=all&page={sayfa}")
        if not veri:
            print("   X Sayfa indirilemedi. İnternet bağlantını kontrol edip tekrar dene.")
            continue
        for appid, o in veri.items():
            sonuc[appid] = {"olumlu": int(o.get("positive") or 0), "olumsuz": int(o.get("negative") or 0),
                            "sahip": sahip_sayisi(o.get("owners"))}
    if not sonuc:
        return
    with open(CIKTI, "w", encoding="utf-8") as f:
        json.dump(sonuc, f, ensure_ascii=False)
    print(f"\n   ✓ {len(sonuc)} oyunun istatistiği kaydedildi: {CIKTI}")
    print("\nBitti! 'istatistik.json' dosyasını Claude'a gönderebilirsin.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nDurduruldu.")
    if sys.platform.startswith("win"):
        input("\nKapatmak için Enter'a basın...")
