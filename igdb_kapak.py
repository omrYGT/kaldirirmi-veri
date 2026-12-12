"""Steam dışı oyunların kapak görsellerini IGDB'den bulur.

Kullanım:  python igdb_kapak.py
- Twitch geliştirici panelinden aldığın Client ID ve Client Secret'ı sorar.
  Secret ekranda görünmez, hiçbir dosyaya yazılmaz; sadece bu çalışma sırasında kullanılır.
- Sonuçta aynı klasöre kapaklar.json yazar. Bu dosyada sadece herkese açık resim adresleri vardır,
  gizli bilgi yoktur; Claude'a gönderebilirsin.
- Kapağı hâlâ olmayan oyunların (data/elle_oyunlar.json'da "kapak" yok ve data/kapak_duzeltme.json'ın "elle"
  bölümünde de yok) bulunan kapakları doğrudan data/kapak_duzeltme.json "elle" bölümüne yazılır.
  Varsayılan olarak sadece bu kapaksız oyunlar aranır; hepsini aramak için: python igdb_kapak.py --hepsi
"""
import getpass
import json
import os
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


KOK = os.path.dirname(os.path.abspath(__file__))
ELLE_OYUNLAR = os.path.join(KOK, "data", "elle_oyunlar.json")
KAPAK_DUZELTME = os.path.join(KOK, "data", "kapak_duzeltme.json")


def _oku(yol, bos):
    try:
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return bos


def kapaksizlar(oyunlar=OYUNLAR, elle_yol=ELLE_OYUNLAR, duzeltme_yol=KAPAK_DUZELTME):
    """OYUNLAR'dan kapağı hâlâ olmayanlar: elle_oyunlar.json'da "kapak" yok ve kapak_duzeltme.json "elle"de yok."""
    kapakli = {g.get("appid") for g in _oku(elle_yol, []) if isinstance(g, dict) and g.get("kapak")}
    elle = _oku(duzeltme_yol, {}).get("elle") or {}
    return {no: ad for no, ad in oyunlar.items() if no not in kapakli and str(no) not in elle}


def duzeltmeye_yaz(sonuc, eksikler, yol=KAPAK_DUZELTME):
    """Kapaksız oyunların bulunan kapaklarını kapak_duzeltme.json "elle" bölümüne yazar. Yazılan sayıyı döndürür."""
    veri = _oku(yol, {})
    elle = dict(veri.get("elle") or {})
    yazilan = 0
    for no in eksikler:
        if str(no) in sonuc and str(no) not in elle:
            elle[str(no)] = sonuc[str(no)]["kapak"]
            yazilan += 1
    if yazilan:
        veri["elle"] = dict(sorted(elle.items(), key=lambda x: int(x[0])))
        with open(yol, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=1)
    return yazilan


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

    eksikler = kapaksizlar()
    aranacak = OYUNLAR if "--hepsi" in sys.argv else eksikler
    print(f"Aranacak: {', '.join(aranacak.values()) or 'yok (bütün oyunların kapağı var)'}")
    sonuc = {}
    for no, ad in aranacak.items():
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
    yazilan = duzeltmeye_yaz(sonuc, eksikler)
    print(f"\nBitti! {len(sonuc)} kapak bulundu, kapaklar.json dosyasına yazıldı; "
          f"{yazilan} kapaksız oyun data/kapak_duzeltme.json'a eklendi.")


if __name__ == "__main__":
    main()
