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
import datetime
import getpass
import json
import os
import sys
import urllib.parse
import urllib.request

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "motor"))
import steam_dikey  # noqa: E402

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


def giris(client_id, secret, istek=istek):
    """Twitch uygulama jetonu. Sır adrese değil gövdeye konur; hata metnine sır ya da yanıt yazılmaz."""
    govde = urllib.parse.urlencode({"client_id": client_id, "client_secret": secret,
                                    "grant_type": "client_credentials"}).encode("utf-8")
    try:
        return istek("https://id.twitch.tv/oauth2/token", govde,
                     {"Content-Type": "application/x-www-form-urlencoded"})["access_token"]
    except Exception as e:  # noqa: BLE001
        raise RuntimeError(f"Twitch girişi başarısız ({type(e).__name__})") from None


def kapak_ara(aranacak, client_id, token, istek=istek, yazdir=print):
    """{no: ad} için IGDB'de kapak arar: {"no": {"ad": IGDB adı, "kapak": adres}}."""
    basliklar = {"Client-ID": client_id, "Authorization": f"Bearer {token}", "Accept": "application/json"}
    alanlar = "fields name,cover.image_id,version_parent,parent_game,total_rating_count;"

    def ara(sorgu):
        sonuc = istek("https://api.igdb.com/v4/games", sorgu.encode("utf-8"), basliklar)
        # Kapağı olmayanları ve güncelleme / DLC kayıtlarını (version_parent, parent_game) ele
        return [b for b in sonuc if b.get("cover") and not b.get("version_parent") and not b.get("parent_game")]

    sonuc = {}
    for no, ad in aranacak.items():
        temiz = str(ad).replace('"', "")
        try:
            # Önce adı birebir aynı olan ana oyun; bulunamazsa genel arama
            bulunan = ara(f'{alanlar} where name = "{temiz}"; limit 10;') or ara(f'search "{temiz}"; {alanlar} limit 20;')
        except Exception as e:  # noqa: BLE001
            yazdir(f"  ! {ad}: istek başarısız ({type(e).__name__})")
            continue
        bulunan.sort(key=lambda b: (b["name"].lower() != temiz.lower(), -(b.get("total_rating_count") or 0)))
        if not bulunan:
            yazdir(f"  ! {ad}: kapak bulunamadı")
            continue
        secilen = bulunan[0]
        sonuc[str(no)] = {"ad": secilen["name"],
                          "kapak": f"https://images.igdb.com/igdb/image/upload/t_cover_big_2x/{secilen['cover']['image_id']}.jpg"}
        yazdir(f"  ✓ {ad} -> {secilen['name']}")
    return sonuc


def yayinda_kapaksizlar(yol=os.path.join(KOK, "yayin", "oyunlar.json"), duzeltme_yol=KAPAK_DUZELTME):
    """yayin/oyunlar.json'da kapakUrl'si olmayan oyunlar {no: ad} (kapak_duzeltme.json "elle"de olanlar hariç)."""
    elle = _oku(duzeltme_yol, {}).get("elle") or {}
    return {o["id"]: o["ad"] for o in _oku(yol, []) if isinstance(o, dict) and "id" in o
            and not o.get("kapakUrl") and str(o["id"]) not in elle}


def dikey_aranacaklar(yol, dikey_yol, bugun):
    """Steam'de dikey kapağı olmayan oyunlar {appid: ad}, popülerlik sırasıyla (steam_dikey.igdb_aranacaklar)."""
    oyunlar = sorted((o for o in _oku(yol, []) if isinstance(o, dict) and isinstance(o.get("id"), int) and o["id"] > 0),
                     key=lambda o: o.get("sira", 10 ** 9))
    return steam_dikey.igdb_aranacaklar([(o["id"], o.get("ad")) for o in oyunlar], bugun, dikey_yol)


def gunluk_calistir(ortam=None, istek=istek, yol=os.path.join(KOK, "yayin", "oyunlar.json"),
                    duzeltme_yol=KAPAK_DUZELTME, dikey_yol=steam_dikey.ONBELLEK, bugun=None):
    """Günlük iş için: anahtarlar TWITCH_CLIENT_ID / TWITCH_CLIENT_SECRET ortam değişkenlerinden (GitHub Secrets).
    İki iş: kapaksız oyunların kapağı (kapak_duzeltme.json "elle") ve Steam'de dikey kapağı olmayan oyunların dikey
    kapağı (data/steam_dikey.json "igdb"; günde en fazla steam_dikey.IGDB_GUNLUK, 30 günde bir).
    Döndürür: {"aranan", "bulunan", "yazilan", "dikey_aranan", "dikey_bulunan",
    "durum": "tamam" | "anahtar_yok" | "gerek_yok" | "giris_hatasi"}."""
    ortam = os.environ if ortam is None else ortam
    bugun = bugun or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    aranacak = yayinda_kapaksizlar(yol, duzeltme_yol)
    dikey = dikey_aranacaklar(yol, dikey_yol, bugun)
    sonuc = {"aranan": len(aranacak), "bulunan": 0, "yazilan": 0, "dikey_aranan": len(dikey), "dikey_bulunan": 0,
             "durum": "tamam"}
    if not aranacak and not dikey:
        sonuc["durum"] = "gerek_yok"
        return sonuc
    client_id, secret = ortam.get("TWITCH_CLIENT_ID", "").strip(), ortam.get("TWITCH_CLIENT_SECRET", "").strip()
    if not client_id or not secret:
        sonuc["durum"] = "anahtar_yok"
        return sonuc
    try:
        token = giris(client_id, secret, istek)
    except RuntimeError:
        sonuc["durum"] = "giris_hatasi"
        return sonuc
    if aranacak:
        bulunan = kapak_ara(aranacak, client_id, token, istek, yazdir=lambda *_: None)
        sonuc["bulunan"] = len(bulunan)
        sonuc["yazilan"] = duzeltmeye_yaz(bulunan, aranacak, duzeltme_yol)
    if dikey:
        bulunan = kapak_ara(dikey, client_id, token, istek, yazdir=lambda *_: None)
        sonuc["dikey_bulunan"] = len(bulunan)
        steam_dikey.igdb_yaz(bulunan, dikey, bugun, dikey_yol)
    return sonuc


def rapor_satiri(s):
    dikey = s.get("dikey_aranan", 0)
    if s["durum"] == "anahtar_yok":
        return (f"- IGDB kapak: anahtar yok (TWITCH_CLIENT_ID / TWITCH_CLIENT_SECRET), {s['aranan']} kapaksız oyun ve "
                f"{dikey} dikey kapaksız oyun aranamadı")
    if s["durum"] == "giris_hatasi":
        return f"- IGDB kapak: Twitch girişi başarısız, {s['aranan']} kapaksız oyun ve {dikey} dikey kapaksız oyun aranamadı"
    if s["durum"] == "gerek_yok":
        return "- IGDB kapak: kapaksız oyun yok, IGDB'de aranacak dikey kapak yok"
    return (f"- IGDB kapak: {s['bulunan']} bulundu ({s['aranan']} kapaksız oyun arandı, {s['yazilan']} eklendi); "
            f"Steam'de dikey kapağı olmayan {dikey} oyunun {s.get('dikey_bulunan', 0)} tanesine IGDB dikey kapağı bulundu")


def main():
    print("Twitch geliştirici panelindeki bilgileri gir (dev.twitch.tv/console).")
    client_id = input("Client ID: ").strip()
    secret = getpass.getpass("Client Secret (yazarken görünmez, Enter'a bas): ").strip()
    if not client_id or not secret:
        sys.exit("Client ID ve Client Secret boş olamaz.")
    try:
        token = giris(client_id, secret)
    except RuntimeError as e:
        sys.exit(f"{e}; Client ID / Secret'ı kontrol et.")
    eksikler = kapaksizlar()
    aranacak = OYUNLAR if "--hepsi" in sys.argv else eksikler
    print(f"Aranacak: {', '.join(aranacak.values()) or 'yok (bütün oyunların kapağı var)'}")
    sonuc = kapak_ara(aranacak, client_id, token)
    with open("kapaklar.json", "w", encoding="utf-8") as f:
        json.dump(sonuc, f, ensure_ascii=False, indent=1)
    yazilan = duzeltmeye_yaz(sonuc, eksikler)
    print(f"\nBitti! {len(sonuc)} kapak bulundu, kapaklar.json dosyasına yazıldı; "
          f"{yazilan} kapaksız oyun data/kapak_duzeltme.json'a eklendi.")


if __name__ == "__main__":
    main()
