"""
Kaldırır Mı? – Sürüm haberinin tam metni ve görselleri

Sürüm duyurusunun (duyuru-surum-X-Y-Z) detayı burada tutulur: data/surum_haberleri/X-Y-Z.json
  {"kapak": adres, "bloklar": [Türkçe bloklar], "diller": {"en": {"baslik", "ozet", "bloklar"}, "es": ..., ...}}
Türkçe başlık ve özet data/surum_notlari.json'da durur (tek yerde). Blok türleri uygulamanın bildikleri:
h, p, li ("x") ve img, link ("u"). Metinler elle yazılır; Gemini'ye ve DeepL'e gitmez.
Görseller yayin/duyuru/X-Y-Z/ altındadır, arac/haber_gorseli/uret.py üretir.

Uygulama detayı 7 gün sakladığı için yarım haber yayınlanmaz: bir dil, görsel ya da dosya eksikse detay yazılmaz
(duyuru eski hâliyle, düz özetle görünür) ve Günlük raporuna "Sürüm haberi görseli eksik: X" yazılır.
"""
import json
import os
import re

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KLASOR = os.path.join(KOK, "data", "surum_haberleri")
GORSEL_KLASORU = os.path.join(KOK, "yayin", "duyuru")
GORSEL_KOKU = "https://raw.githubusercontent.com/omrYGT/kaldirirmi-veri/main/yayin/duyuru/"
DILLER = ("en", "es", "pt", "de", "fr", "ru")   # Türkçe dışındakiler
ILK_SURUM = (0, 12, 1)                          # bundan önceki sürümlerin haberi düz özet
EN_BUYUK = 200 * 1024                           # görsel dosyası başına bayt
YAZI, ADRES = ("h", "p", "li"), ("img", "link")


def oku(surum, klasor=KLASOR):
    """Sürümün haberi ("0.12.1"); dosya yoksa ya da okunamıyorsa None."""
    try:
        with open(os.path.join(klasor, surum.replace(".", "-") + ".json"), encoding="utf-8") as f:
            veri = json.load(f)
    except (OSError, ValueError):
        return None
    return veri if isinstance(veri, dict) else None


def duyurudan_surum(kimlik):
    """"duyuru-surum-0-12-1" (ya da "surum-0-12-1") -> "0.12.1"; sürüm duyurusu değilse None."""
    m = re.fullmatch(r"(?:duyuru-)?surum-(\d+(?:-\d+){1,3})", str(kimlik))
    return m.group(1).replace("-", ".") if m else None


def _blok_hatasi(b):
    if not isinstance(b, dict):
        return "blok sözlük değil"
    if b.get("t") in YAZI:
        return None if isinstance(b.get("x"), str) and b["x"].strip() and set(b) == {"t", "x"} else "yazı boş ya da alanlar yanlış"
    if b.get("t") in ADRES:
        return None if str(b.get("u", "")).startswith("https://") and set(b) == {"t", "u"} else "adres boş ya da alanlar yanlış"
    return f"bilinmeyen blok türü: {b.get('t')}"


def _gorsel_hatasi(adres, surum, gorsel_klasoru):
    on = GORSEL_KOKU + surum.replace(".", "-") + "/"
    ad = str(adres or "")[len(on):]
    if not str(adres or "").startswith(on) or not re.fullmatch(r"[a-z0-9-]+\.(webp|jpg)", ad):
        return f"görsel adresi yanlış: {adres}"
    yol = os.path.join(gorsel_klasoru, surum.replace(".", "-"), ad)
    if not os.path.isfile(yol):
        return f"görsel dosyası yok: {ad}"
    if os.path.getsize(yol) > EN_BUYUK:
        return f"görsel 200 KB'tan büyük: {ad}"
    return None


def eksikler(surum, klasor=KLASOR, gorsel_klasoru=GORSEL_KLASORU):
    """Haberin eksikleri (yazı listesi); boşsa yayınlanabilir."""
    veri = oku(surum, klasor)
    if veri is None:
        return ["haber dosyası yok"]
    sonuc = []
    hata = _gorsel_hatasi(veri.get("kapak"), surum, gorsel_klasoru)
    if hata:
        sonuc.append(f"kapak: {hata}")
    diller = veri.get("diller") if isinstance(veri.get("diller"), dict) else {}
    yapi = None
    for dil in ("tr",) + DILLER:
        d = veri if dil == "tr" else diller.get(dil)
        bloklar = d.get("bloklar") if isinstance(d, dict) else None
        if not isinstance(bloklar, list) or not bloklar:
            sonuc.append(f"{dil}: blok yok")
            continue
        if dil != "tr" and not (d.get("baslik") and d.get("ozet")):
            sonuc.append(f"{dil}: başlık ya da özet yok")
        hatalar = [(i, h) for i, h in enumerate(map(_blok_hatasi, bloklar), 1) if h]
        if hatalar:
            sonuc += [f"{dil}: {i}. blok: {h}" for i, h in hatalar]
            continue
        gorseller = [b["u"] for b in bloklar if b["t"] == "img"]
        if not gorseller:
            sonuc.append(f"{dil}: metin içi görsel yok")
        sonuc += [f"{dil}: {h}" for h in (_gorsel_hatasi(u, surum, gorsel_klasoru) for u in gorseller) if h]
        turler = [b["t"] for b in bloklar]
        yapi = yapi or turler
        if turler != yapi:
            sonuc.append(f"{dil}: blok sırası Türkçeyle aynı değil")
    return sonuc


def yayindaki(kimlik, klasor=KLASOR, gorsel_klasoru=GORSEL_KLASORU):
    """Duyuru kimliğinin yayınlanabilir (eksiksiz) haberi; yoksa None."""
    surum = duyurudan_surum(kimlik)
    if not surum or oku(surum, klasor) is None or eksikler(surum, klasor, gorsel_klasoru):
        return None
    return oku(surum, klasor)


def rapor_satiri(surum, klasor=KLASOR, gorsel_klasoru=GORSEL_KLASORU):
    """Günlük raporu: en yeni sürümün görseli ya da blokları eksikse uyarı, değilse boş yazı."""
    if not surum or tuple(int(x) for x in surum.split(".")) < ILK_SURUM:
        return ""
    e = eksikler(surum, klasor, gorsel_klasoru)
    return f"- ⚠️ Sürüm haberi görseli eksik: {surum} ({'; '.join(e[:3])}{'…' if len(e) > 3 else ''})" if e else ""
