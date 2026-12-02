"""
Kaldırır Mı? - Kapak görseli düzeltme
-------------------------------------
Bazı oyunların kapak adresi elle tahmin edilmiş eski biçimdedir
(https://cdn.akamai.steamstatic.com/steam/apps/<id>/header.jpg). Steam yeni oyunlarda görselleri
başka bir adreste tuttuğu için bu adresler açılmaz ve uygulamada kapak yerine baş harfler görünür.

Bu adım, kapağı olmayan ya da tahmin edilmiş adresli Steam oyunları için Steam'in kendi verdiği
gerçek "header_image" adresini sorar ve data/kapak_duzeltme.json'a yazar. uygulama_verisi.py bu
dosyadaki adresi kullanır. Her oyun bir kez sorulur; bulunamayanlar 7 gün sonra tekrar denenir.

Steam dışı oyunlar için (eksi numaralı) data/kapak_duzeltme.json'daki "elle" bölümüne adres
yazılabilir: {"elle": {"-5": "https://..."}}
"""
import datetime
import json
import os
import re
import time

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSYA = os.path.join(KOK, "data", "kapak_duzeltme.json")
TAHMIN = re.compile(r"^https?://cdn\.akamai\.steamstatic\.com/steam/apps/\d+/header\.jpg$")
EN_FAZLA = 40
TEKRAR_GUN = 7


def _oku(yol, bos):
    try:
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return bos


def kaynak_oyunlar():
    """uygulama_verisi.py ile aynı kaynaklardan oyunları toplar (appid -> kapak)."""
    sonuc = {}
    for ad in ("oyunlar.json", "ek_steam_oyunlari.json", "gunluk_oyunlar.json", "elle_oyunlar.json"):
        for g in _oku(os.path.join(KOK, "data", ad), []):
            if isinstance(g, dict) and "appid" in g and g["appid"] not in sonuc:
                sonuc[g["appid"]] = g.get("kapak")
    return sonuc


def duzeltilecek(kapak):
    return not kapak or bool(TAHMIN.match(kapak))


def header_sor(appid, indir):
    """Steam'in verdiği gerçek başlık görseli adresi; olmazsa None."""
    try:
        veri = indir(f"https://store.steampowered.com/api/appdetails?appids={appid}&filters=basic&l=english")
    except Exception as e:  # noqa: BLE001
        print(f"  Kapak sorulamadı ({appid}): {e}")
        return None
    kayit = (veri or {}).get(str(appid)) or {}
    if not kayit.get("success"):
        return None
    adres = (kayit.get("data") or {}).get("header_image")
    return adres if isinstance(adres, str) and adres.startswith("http") else None


def calistir(bugun, indir, oyunlar=None, yol=DOSYA, bekle=1.5):
    """Eksik kapakları sorar. Özet sözlüğü döndürür."""
    oyunlar = kaynak_oyunlar() if oyunlar is None else oyunlar
    veri = _oku(yol, {})
    cozulen = dict(veri.get("cozulen", {}))
    bulunamayan = dict(veri.get("bulunamayan", {}))
    elle = dict(veri.get("elle", {}))
    sinir = (datetime.date.fromisoformat(bugun) - datetime.timedelta(days=TEKRAR_GUN)).isoformat()
    sorulacak = [a for a, k in oyunlar.items()
                 if isinstance(a, int) and a > 0 and duzeltilecek(k) and str(a) not in cozulen
                 and bulunamayan.get(str(a), "") <= sinir]
    yeni = 0
    for a in sorulacak[:EN_FAZLA]:
        adres = header_sor(a, indir)
        if adres:
            cozulen[str(a)] = adres
            bulunamayan.pop(str(a), None)
            yeni += 1
        else:
            bulunamayan[str(a)] = bugun
        if bekle:
            time.sleep(bekle)
    yeni_veri = {"aciklama": veri.get("aciklama", "Kapak adresi düzeltmeleri (motor/kapak_duzelt.py). "
                                     "'elle' bölümüne Steam dışı oyunlar için adres yazılabilir: {\"-5\": \"https://...\"}"),
                 "elle": elle, "cozulen": cozulen, "bulunamayan": bulunamayan}
    if yeni_veri != veri:
        with open(yol, "w", encoding="utf-8") as f:
            json.dump(yeni_veri, f, ensure_ascii=False, indent=1)
    eksik = sum(1 for a, k in oyunlar.items() if duzeltilecek(k) and str(a) not in cozulen and str(a) not in elle)
    return {"sorulan": min(len(sorulacak), EN_FAZLA), "yeni": yeni, "eksik": eksik}


def adresler(yol=DOSYA):
    """uygulama_verisi.py için: {"appid": "adres"} (elle yazılanlar önceliklidir)."""
    veri = _oku(yol, {})
    sonuc = dict(veri.get("cozulen", {}))
    sonuc.update(veri.get("elle", {}))
    return sonuc
