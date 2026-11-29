"""Steam dışı oyunların kapak görsellerini IGDB'den bulur.

Kullanım:  python igdb_kapak.py
- Twitch geliştirici panelinden aldığın Client ID ve Client Secret'ı sorar.
  Secret ekranda görünmez, hiçbir dosyaya yazılmaz; sadece bu çalışma sırasında kullanılır.
- Sonuçta aynı klasöre kapaklar.json yazar. Bu dosyada sadece herkese açık resim adresleri vardır,
  gizli bilgi yoktur; Claude'a gönderebilirsin.
"""
import getpass
import json
import sys
import urllib.parse
import urllib.request

# uygulamadaki numara: IGDB'de aranacak ad
OYUNLAR = {
    -1: "Valorant",
    -2: "League of Legends",
    -3: "Fortnite",
    -4: "Minecraft: Java Edition",
    -10: "Minecraft",
    -5: "Genshin Impact",
    -6: "Roblox",
    -7: "World of Warcraft",
    -8: "Honkai: Star Rail",
    -9: "Zenless Zone Zero",
}


def istek(url, veri=None, basliklar=None):
    req = urllib.request.Request(url, data=veri, headers=basliklar or {}, method="POST")
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.loads(r.read().decode("utf-8"))


def main():
    print("Twitch geliştirici panelindeki bilgileri gir (dev.twitch.tv/console).")
    client_id = input("Client ID: ").strip()
    secret = getpass.getpass("Client Secret (yazarken görünmez, Enter'a bas): ").strip()
    if not client_id or not secret:
        sys.exit("Client ID ve Client Secret boş olamaz.")

    try:
        token = istek("https://id.twitch.tv/oauth2/token?" + urllib.parse.urlencode({
            "client_id": client_id, "client_secret": secret, "grant_type": "client_credentials"}))["access_token"]
    except Exception as e:
        sys.exit(f"Giriş yapılamadı, Client ID / Secret'ı kontrol et. ({e})")
    basliklar = {"Client-ID": client_id, "Authorization": f"Bearer {token}", "Accept": "application/json"}

    alanlar = "fields name,cover.image_id,version_parent,parent_game,total_rating_count;"

    def ara(sorgu):
        sonuc = istek("https://api.igdb.com/v4/games", sorgu.encode("utf-8"), basliklar)
        # Kapağı olmayanları ve güncelleme / DLC kayıtlarını (version_parent, parent_game) ele
        return [b for b in sonuc if b.get("cover") and not b.get("version_parent") and not b.get("parent_game")]

    sonuc = {}
    for no, ad in OYUNLAR.items():
        try:
            # Önce adı birebir aynı olan ana oyun; bulunamazsa genel arama
            bulunan = ara(f'{alanlar} where name = "{ad}"; limit 10;') or ara(f'search "{ad}"; {alanlar} limit 20;')
        except Exception as e:
            print(f"  ! {ad}: istek başarısız ({e})")
            continue
        bulunan.sort(key=lambda b: (b["name"].lower() != ad.lower(), -(b.get("total_rating_count") or 0)))
        secilen = (bulunan or [None])[0]
        if not secilen:
            print(f"  ! {ad}: kapak bulunamadı")
            continue
        url = f"https://images.igdb.com/igdb/image/upload/t_cover_big_2x/{secilen['cover']['image_id']}.jpg"
        sonuc[str(no)] = {"ad": secilen["name"], "kapak": url}
        print(f"  ✓ {ad:28} -> {secilen['name']}")

    with open("kapaklar.json", "w", encoding="utf-8") as f:
        json.dump(sonuc, f, ensure_ascii=False, indent=1)
    print(f"\nBitti! {len(sonuc)} kapak bulundu, kapaklar.json dosyasına yazıldı.")


if __name__ == "__main__":
    main()
