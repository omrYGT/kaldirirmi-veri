"""
Kaldırır mı? - Steam veri toplama betiği
----------------------------------------
Ne yapar?
  1. En popüler Steam oyunlarının listesini alır (SteamSpy üzerinden).
  2. Her oyun için Steam'den sistem gereksinimlerini ve temel bilgileri çeker.
  3. Hepsini aynı klasöre "oyunlar.json" dosyası olarak kaydeder.

Nasıl çalıştırılır?
  Bu dosyanın olduğu klasörde:  python steam_veri.py
  (Ek bir kurulum gerekmez, sadece Python yeterlidir.)

Yarıda kesilirse tekrar çalıştırın: kaldığı yerden devam eder.
"""

import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from html import unescape

HEDEF_OYUN_SAYISI = 1500         # Kaç oyun çekilecek (öncekiler dahil)
BEKLEME_SANIYE = 1.5             # Steam'i yormamak için her istek arası bekleme
KLASOR = os.path.dirname(os.path.abspath(__file__))
CIKTI = os.path.join(KLASOR, "oyunlar.json")
ARA_KAYIT = os.path.join(KLASOR, "oyunlar_yarim.json")
USER_AGENT = "KaldirirMi-VeriToplayici/1.0 (kisisel proje)"


def indir(url, deneme=5):
    """URL'den JSON indirir. Hız sınırına takılırsa bekleyip tekrar dener."""
    bekle = 10
    for i in range(deneme):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            if e.code in (429, 403, 500, 502, 503):
                print(f"   ! Steam yavaşla dedi (kod {e.code}). {bekle} sn bekleniyor...")
                time.sleep(bekle)
                bekle = min(bekle * 2, 120)
            else:
                print(f"   ! Hata: {e.code}")
                return None
        except Exception as e:  # bağlantı kopması vb.
            print(f"   ! Bağlantı hatası: {e}. {bekle} sn sonra tekrar...")
            time.sleep(bekle)
            bekle = min(bekle * 2, 120)
    return None


def populer_oyunlar():
    """SteamSpy'dan en çok sahip olunan oyunları, yedek olarak top100 listelerini alır."""
    print("1/3  Popüler oyun listesi alınıyor...")
    idler = []
    hepsi = {}
    for sayfa in (0, 1):  # her sayfa 1000 oyun; SteamSpy bu istek için dakikada 1 sorguya izin veriyor
        if sayfa:
            print("   SteamSpy kuralı gereği 1 dakika bekleniyor...")
            time.sleep(61)
        veri = indir(f"https://steamspy.com/api.php?request=all&page={sayfa}")
        if veri:
            hepsi.update(veri)
    if hepsi:
        # Önce şu an çok oynananlar (ccu), sonra toplam sahip olunma sayısı
        def sahip(o):
            m = re.match(r"([\d,]+)", str(o.get("owners", "0")))
            return int(m.group(1).replace(",", "")) if m else 0
        sirali = sorted(hepsi.values(), key=lambda o: (int(str(o.get("ccu", 0)) or 0), sahip(o)), reverse=True)
        idler = [int(o["appid"]) for o in sirali]
    if len(idler) < HEDEF_OYUN_SAYISI:
        for istek in ("top100in2weeks", "top100forever"):
            v = indir(f"https://steamspy.com/api.php?request={istek}")
            if v:
                for o in v.values():
                    if int(o["appid"]) not in idler:
                        idler.append(int(o["appid"]))
            time.sleep(2)
    if not idler:
        print("   X Oyun listesi alınamadı. İnternet bağlantınızı kontrol edin.")
        return []
    print(f"   ✓ {len(idler)} aday oyun bulundu.")
    return idler


def temiz_metin(html):
    """Steam'in HTML formatındaki gereksinim metnini düz metne çevirir."""
    if not html:
        return ""
    metin = re.sub(r"<br\s*/?>|</li>|</p>", "\n", html, flags=re.I)
    metin = re.sub(r"<[^>]+>", "", metin)
    metin = unescape(metin)
    satirlar = [s.strip() for s in metin.splitlines() if s.strip()]
    return "\n".join(satirlar)


def alanlari_ayir(metin):
    """'Processor: ...', 'Graphics: ...' gibi satırları sözlüğe çevirir (ilk taslak)."""
    eslesme = {
        "isletim_sistemi": r"^(OS|İşletim Sistemi)\s*\*?:",
        "islemci": r"^(Processor|İşlemci|CPU)\s*:",
        "ram": r"^(Memory|Bellek|RAM)\s*:",
        "ekran_karti": r"^(Graphics|Ekran Kartı|Video Card|GPU)\s*:",
        "directx": r"^DirectX\s*:",
        "depolama": r"^(Storage|Hard Drive|Depolama|Hard Disk Space)\s*:",
    }
    sonuc = {}
    for satir in metin.splitlines():
        for alan, desen in eslesme.items():
            if re.match(desen, satir, flags=re.I):
                sonuc[alan] = re.sub(desen, "", satir, flags=re.I).strip()
    return sonuc


def oyun_sorgula(appid, deneme=5):
    """Steam'e oyunu sorar. Dönüş: (durum, ayrıntı); ayrıntı yalnız "tamam"da dolu.
    "tamam": oyun; "oyun_degil": DLC, demo, müzik, program (kesin); "magazada_yok": ne Türkiye ne ABD mağazasında var;
    "cevapsiz": Steam cevap vermedi, oyun hakkında bir şey söylemez (yeniden sorulmalı)."""
    for ulke in ("tr", "us"):       # Türkiye'de satılmayan oyun bir kez de ABD mağazasında sorulur
        if ulke == "us":
            time.sleep(BEKLEME_SANIYE)
        veri = indir(f"https://store.steampowered.com/api/appdetails?appids={appid}&cc={ulke}&l=english", deneme=deneme)
        kayit = veri.get(str(appid)) if isinstance(veri, dict) else None
        if not kayit:
            return "cevapsiz", None
        if kayit.get("success"):
            d = kayit["data"]
            return ("tamam", _ayrinti(appid, d)) if d.get("type") == "game" else ("oyun_degil", None)
    return "magazada_yok", None


def oyun_detayi(appid):
    """Oyunun ayrıntısı; hangi nedenle olursa olsun alınamadıysa None (nedeni gereken yer oyun_sorgula kullanır)."""
    return oyun_sorgula(appid)[1]


def _ayrinti(appid, d):
    gereksinim = d.get("pc_requirements") or {}
    if isinstance(gereksinim, list):  # bazı oyunlarda boş liste geliyor
        gereksinim = {}
    min_metin = temiz_metin(gereksinim.get("minimum", ""))
    oner_metin = temiz_metin(gereksinim.get("recommended", ""))
    return {
        "appid": appid,
        "ad": d.get("name"),
        "ucretsiz": d.get("is_free", False),
        "turler": [t.get("description") for t in d.get("genres", [])],
        "cikis_tarihi": (d.get("release_date") or {}).get("date"),
        "yakinda": bool((d.get("release_date") or {}).get("coming_soon")),
        "inceleme": (d.get("recommendations") or {}).get("total", 0),
        "kapak": d.get("header_image"),
        "gereksinim": {
            "minimum": {"ham": min_metin, "alanlar": alanlari_ayir(min_metin)},
            "onerilen": {"ham": oner_metin, "alanlar": alanlari_ayir(oner_metin)},
        },
    }


def main():
    print("=" * 52)
    print("  Kaldırır mı? - Steam veri toplama")
    print("=" * 52)

    oyunlar = {}
    atlananlar = set()
    if os.path.exists(CIKTI):
        with open(CIKTI, encoding="utf-8") as f:
            for o in json.load(f):
                oyunlar[int(o["appid"])] = o
        print(f"Daha önce çekilmiş {len(oyunlar)} oyun bulundu, bunlar tekrar indirilmeyecek.\n")
    if os.path.exists(ARA_KAYIT):
        with open(ARA_KAYIT, encoding="utf-8") as f:
            kayit = json.load(f)
        oyunlar.update({int(k): v for k, v in kayit.get("oyunlar", {}).items()})
        atlananlar = set(kayit.get("atlananlar", []))
        print(f"Önceki çalışmadan {len(oyunlar)} oyun bulundu, devam ediliyor.\n")

    idler = populer_oyunlar()
    if not idler:
        return

    print(f"\n2/3  Oyun detayları çekiliyor (hedef: {HEDEF_OYUN_SAYISI} oyun)...")
    kalan = max(0, HEDEF_OYUN_SAYISI - len(oyunlar))
    print(f"     {kalan} yeni oyun çekilecek. Tahmini süre: ~{int(kalan * BEKLEME_SANIYE * 1.4 / 60) + 2} dakika.")
    print("     Pencereyi kapatmayın. Yarıda kalırsa tekrar çalıştırın, kaldığı yerden devam eder.\n")
    for appid in idler:
        if len(oyunlar) >= HEDEF_OYUN_SAYISI:
            break
        if appid in oyunlar or appid in atlananlar:
            continue
        oyun = oyun_detayi(appid)
        if oyun and (oyun["gereksinim"]["minimum"]["ham"] or oyun["gereksinim"]["onerilen"]["ham"]):
            oyunlar[appid] = oyun
            print(f"   [{len(oyunlar):3}/{HEDEF_OYUN_SAYISI}] {oyun['ad']}")
        else:
            atlananlar.add(appid)
        if len(oyunlar) % 25 == 0:
            with open(ARA_KAYIT, "w", encoding="utf-8") as f:
                json.dump({"oyunlar": oyunlar, "atlananlar": list(atlananlar)}, f, ensure_ascii=False)
        time.sleep(BEKLEME_SANIYE)

    print("\n3/3  Kaydediliyor...")
    with open(CIKTI, "w", encoding="utf-8") as f:
        sira = {a: i for i, a in enumerate(idler)}
        json.dump(sorted(oyunlar.values(), key=lambda o: sira.get(o["appid"], 10**9)), f, ensure_ascii=False, indent=2)
    if os.path.exists(ARA_KAYIT):
        os.remove(ARA_KAYIT)
    boyut = os.path.getsize(CIKTI) / 1024
    print(f"   ✓ {len(oyunlar)} oyun kaydedildi: {CIKTI} ({boyut:.0f} KB)")
    print("\nBitti! 'oyunlar.json' dosyasını Claude'a gönderebilirsiniz.")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\nDurduruldu. Tekrar çalıştırırsanız kaldığı yerden devam eder.")
    if sys.platform.startswith("win"):
        input("\nKapatmak için Enter'a basın...")
