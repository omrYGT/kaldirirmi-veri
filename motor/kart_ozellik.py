"""
Kart sayfası için isteğe bağlı alanlar (uygulama 0.12.3+; eski sürümler okumaz; FPS hesabı değişmez).

Kaynaklar (ikisini de yalnız insan değiştirir; hiçbir betik yazmaz):
  data/kart_ozellik.json  kart: tdp, psu, pcie, surucu; teknoloji kuralları
  data/kart_fiyat.json    yaklaşık TL fiyat aralığı; isteğe bağlı magaza ve adres

Çıktı (yayin/parcalar.json, isteğe bağlı): "tdp", "psu", "pcie", "surucu", "teknoloji" (liste),
"fiyat" ({"alt", "ust", "tarih"} ve isteğe bağlı "magaza", "adres"). Bozuk kayıt üretimi durdurmaz, atlanır.
motor/uygulama_verisi.parca_listesi tahmin içindir; bu alanlar oraya yazılmaz.
"""
import datetime
import json
import os
import re
from urllib.parse import urlparse

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OZELLIK = os.path.join(KOK, "data", "kart_ozellik.json")
FIYAT = os.path.join(KOK, "data", "kart_fiyat.json")

PCIE = re.compile(r"\d+\.0 x\d+")
SURUCU = ("guncel", "guvenlik")
YENILE_GUN = 23     # günlük özet: fiyat tarihi bunu geçtiyse "yenilenecek"
ALANLAR = ("tdp", "psu", "pcie", "surucu", "teknoloji", "fiyat")
# Mağaza adresi: https, soru işareti yok, yalnız bu alan adları ve alt alanları
FIYAT_ALANLARI = (
    "vatanbilgisayar.com",
    "mediamarkt.com.tr",
    "teknosa.com",
    "itopya.com",
    "incehesap.com",
)

# seri adı -> kart adı kalıbı (masaüstü; laptop / dahili çağıran eler)
_SERI = {
    "RTX 50": re.compile(r"RTX 50\d0"),
    "RTX 40": re.compile(r"RTX 40\d0"),
    "RTX 30": re.compile(r"RTX 30\d0"),
    "RTX 20": re.compile(r"RTX 20\d0"),
    "RX 9000": re.compile(r"RX 9\d{3}"),
    "RX 7000": re.compile(r"RX 7\d{3}"),
    "RX 6000": re.compile(r"RX 6\d{3}"),
    "RX 5000": re.compile(r"RX 5\d{3}"),
    "Arc A": re.compile(r"Arc A"),
    "Arc B": re.compile(r"Arc B"),
}


def _oku(yol, bos):
    if not os.path.exists(yol):
        return bos
    try:
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return bos


def _tam_sayi(v):
    return isinstance(v, int) and not isinstance(v, bool) and v > 0


def _tarih(s):
    if not isinstance(s, str):
        return None
    try:
        return datetime.date.fromisoformat(s)
    except ValueError:
        return None


def _bugun(bugun=None):
    if isinstance(bugun, datetime.date):
        return bugun
    if isinstance(bugun, str):
        t = _tarih(bugun)
        if t:
            return t
    return datetime.datetime.now(datetime.timezone.utc).date()


def teknoloji_kodlari(ad, kurallar=None):
    """Masaüstü kart adına göre teknoloji kodları; kural yoksa boş liste."""
    if kurallar is None:
        kurallar = (_oku(OZELLIK, {}) or {}).get("teknoloji") or []
    if not isinstance(ad, str):
        return []
    for k in kurallar:
        if not isinstance(k, dict):
            continue
        kalip = _SERI.get(k.get("seri"))
        kodlar = k.get("kodlar")
        if kalip and kalip.match(ad) and isinstance(kodlar, list) and all(isinstance(x, str) and x for x in kodlar):
            return list(kodlar)
    return []


def _kart_kaydi(ad, k, atlanan):
    """Geçerli alanlar; bozuk alan atlanır ve atlanan listesine yazılır. Kayıt dict değilse None."""
    if not isinstance(k, dict):
        atlanan.append(f"{ad}: kayıt okunamadı")
        return None
    y = {}
    if "tdp" in k:
        if _tam_sayi(k["tdp"]):
            y["tdp"] = k["tdp"]
        else:
            atlanan.append(f"{ad}: tdp")
    if "psu" in k:
        if _tam_sayi(k["psu"]):
            y["psu"] = k["psu"]
        else:
            atlanan.append(f"{ad}: psu")
    if "pcie" in k:
        if isinstance(k["pcie"], str) and PCIE.fullmatch(k["pcie"]):
            y["pcie"] = k["pcie"]
        else:
            atlanan.append(f"{ad}: pcie")
    if "surucu" in k:
        if k["surucu"] in SURUCU:
            y["surucu"] = k["surucu"]
        else:
            atlanan.append(f"{ad}: surucu")
    return y


def fiyat_adresi_gecerli(adres):
    """https, izinli alan adı (veya alt alanı), soru işaretinden sonrası yok."""
    if not isinstance(adres, str) or not adres or "?" in adres:
        return False
    try:
        u = urlparse(adres)
    except ValueError:
        return False
    if u.scheme != "https" or u.query or u.username or u.password:
        return False
    host = (u.hostname or "").lower().rstrip(".")
    if not host:
        return False
    return any(host == d or host.endswith("." + d) for d in FIYAT_ALANLARI)


def _fiyat_kaydi(ad, k, bugun, atlanan):
    if not isinstance(k, dict):
        atlanan.append(f"{ad}: fiyat okunamadı")
        return None
    alt, ust, tarih = k.get("alt"), k.get("ust"), _tarih(k.get("tarih"))
    if not (_tam_sayi(alt) and _tam_sayi(ust)):
        atlanan.append(f"{ad}: fiyat sayı değil ya da 0 ve altı")
        return None
    if alt > ust:
        atlanan.append(f"{ad}: fiyat alt > ust")
        return None
    if tarih is None:
        atlanan.append(f"{ad}: fiyat tarihi bozuk")
        return None
    if tarih > bugun:
        atlanan.append(f"{ad}: fiyat tarihi gelecekte")
        return None
    y = {"alt": alt, "ust": ust, "tarih": tarih.isoformat()}
    magaza, adres = k.get("magaza"), k.get("adres")
    if magaza is None and adres is None:
        return y
    if not (isinstance(magaza, str) and magaza.strip()):
        atlanan.append(f"{ad}: fiyat mağaza adı yok")
        return None
    if alt != ust:
        atlanan.append(f"{ad}: mağazalı fiyatta alt != ust")
        return None
    if not fiyat_adresi_gecerli(adres):
        atlanan.append(f"{ad}: fiyat adresi geçersiz")
        return None
    y["magaza"] = magaza.strip()
    y["adres"] = adres
    return y


def ekle(gpular, ozellik_yol=None, fiyat_yol=None, bugun=None):
    """Listedeki kartlara isteğe bağlı alanları yazar (yerinde). Laptop ve dahili grafikte teknoloji yok."""
    bugun = _bugun(bugun)
    oz = _oku(ozellik_yol or OZELLIK, {})
    fy = _oku(fiyat_yol or FIYAT, {})
    kartlar = oz.get("kartlar") if isinstance(oz, dict) else None
    fiyatlar = fy.get("fiyatlar") if isinstance(fy, dict) else None
    kurallar = oz.get("teknoloji") if isinstance(oz, dict) else None
    if not isinstance(kartlar, dict):
        kartlar = {}
    if not isinstance(fiyatlar, dict):
        fiyatlar = {}
    if not isinstance(kurallar, list):
        kurallar = []
    adlar = {g["ad"] for g in gpular}
    atlanan = []
    for ad in kartlar:
        if ad not in adlar:
            atlanan.append(f"{ad}: listede yok")
    for ad in fiyatlar:
        if ad not in adlar:
            atlanan.append(f"{ad}: fiyat listede yok")
    for g in gpular:
        ad = g["ad"]
        masaustu = not g.get("laptop") and not g.get("dahili")
        if masaustu:
            kodlar = teknoloji_kodlari(ad, kurallar)
            if kodlar:
                g["teknoloji"] = kodlar
        if ad in kartlar:
            kayit = _kart_kaydi(ad, kartlar[ad], atlanan)
            if kayit:
                g.update(kayit)
        if ad in fiyatlar:
            fiyat = _fiyat_kaydi(ad, fiyatlar[ad], bugun, atlanan)
            if fiyat:
                g["fiyat"] = fiyat
    ekle.son_atlanan = atlanan
    return atlanan


ekle.son_atlanan = []


def ozet_satirlari(bugun=None, gpular=None, ozellik_yol=None, fiyat_yol=None):
    """Günlük özet satırları. Söylenecek bir şey yoksa boş liste (bölüm çıkmaz)."""
    import parca_uret
    bugun = _bugun(bugun)
    gpular = gpular if gpular is not None else parca_uret.gpular()
    atlanan = ekle([dict(g) for g in gpular], ozellik_yol, fiyat_yol, bugun)
    fy = _oku(fiyat_yol or FIYAT, {})
    fiyatlar = fy.get("fiyatlar") if isinstance(fy, dict) else {}
    if not isinstance(fiyatlar, dict):
        fiyatlar = {}
    yenilenecek = []
    adlar = {g["ad"] for g in gpular}
    for ad, k in fiyatlar.items():
        if ad not in adlar or not isinstance(k, dict):
            continue
        tarih = _tarih(k.get("tarih"))
        if tarih is None or tarih > bugun:
            continue
        if (bugun - tarih).days > YENILE_GUN:
            yenilenecek.append(ad)
    satirlar = []
    if atlanan:
        satirlar.append("- Kart özelliği: atlanan kayıt: " + ", ".join(atlanan[:20])
                        + (f" (+{len(atlanan) - 20})" if len(atlanan) > 20 else ""))
    if yenilenecek:
        satirlar.append("- Kart fiyatı yenilenecek (23 günden eski): " + ", ".join(yenilenecek[:20])
                        + (f" (+{len(yenilenecek) - 20})" if len(yenilenecek) > 20 else ""))
    return satirlar
