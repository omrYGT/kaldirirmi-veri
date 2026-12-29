"""
Kaldırır Mı? – Sürüm duyurusu otomasyonu

Günlük iş (arac/gunluk.py), yayin/uygulama.json'daki en yeni "son" sürüm (platformların en büyüğü) için
data/duyurular.json'da "surum-X-Y-Z" kaydı yoksa duyuruyu data/surum_notlari.json'daki metinle ekler:
  data/surum_notlari.json: {"notlar": {"0.10.1": {"baslik": "...", "ozet": "..."}}}
Notlarda o sürüm yoksa duyuru eklenmez, Günlük raporuna "Sürüm notu eksik: X" yazılır.
Eklenen duyuru Türkçedir; diğer diller haberler.py'deki DeepL akışıyla çevrilir.

Elle silinen sürüm duyurusu tekrar eklenmesin diye duyurusu bir kez görülmüş (eklenmiş ya da elle yazılmış)
sürümler data/surum_duyurusu.json'da tutulur: {"gorulen": ["0.9.0", "0.10.1"]}.
"""
import json
import os
import re

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
UYGULAMA = os.path.join(KOK, "yayin", "uygulama.json")
DUYURULAR = os.path.join(KOK, "data", "duyurular.json")
NOTLAR = os.path.join(KOK, "data", "surum_notlari.json")
DURUM = os.path.join(KOK, "data", "surum_duyurusu.json")


def _oku(yol, varsayilan):
    try:
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return varsayilan


def surum_sayisi(s):
    """"0.10.1" -> (0, 10, 1); okunamazsa None."""
    if not isinstance(s, str) or not re.fullmatch(r"\d+(\.\d+){1,3}", s.strip()):
        return None
    return tuple(int(x) for x in s.strip().split("."))


def magazada(uygulama, surum):
    """uygulama.json içeriğinde android ve windows "son" sürümlerinin ikisi de surum ((0, 12, 2)) ya da üstü mü? Eksik ya da
    bozuk bilgide hayır (site ve denetimler uygulamadan farklı sayı göstermesin)."""
    def uygun(platform):
        bilgi = uygulama.get(platform) if isinstance(uygulama, dict) else None
        son = surum_sayisi(bilgi.get("son")) if isinstance(bilgi, dict) else None
        return son is not None and (son + (0, 0, 0))[:3] >= surum
    return uygun("android") and uygun("windows")


def yayindaki_uygulama():
    """yayin/uygulama.json; okunamazsa None"""
    return _oku(UYGULAMA, None)


def en_yeni_surum(uygulama):
    """uygulama.json'daki platformların "son" sürümlerinin en büyüğü ("0.10.1"); yoksa None."""
    adaylar = [p.get("son") for p in (uygulama or {}).values() if isinstance(p, dict)]
    adaylar = [s.strip() for s in adaylar if surum_sayisi(s)]
    return max(adaylar, key=surum_sayisi) if adaylar else None


def duyuru_id(surum):
    return "surum-" + surum.replace(".", "-")


def duyuru_ekle(kayit, yol=DUYURULAR):
    """Duyuruyu listenin başına tek satır olarak ekler; dosyanın elle verilmiş biçimi (satır başına bir duyuru)
    korunur. Liste bulunamazsa dosya JSON olarak yeniden yazılır."""
    with open(yol, encoding="utf-8", newline="") as f:
        metin = f.read()
    nl = "\r\n" if "\r\n" in metin else "\n"
    satir = "  " + json.dumps(kayit, ensure_ascii=False)
    m = re.search(r'"duyurular"\s*:\s*\[[ \t]*\r?\n', metin)
    if m:
        bos = re.match(r"\s*\]", metin[m.end():])          # liste boşsa virgül yok
        metin = metin[:m.end()] + satir + ("" if bos else ",") + nl + metin[m.end():]
        json.loads(metin)                                   # biçim bozulduysa yazmadan hata ver
    else:
        veri = json.loads(metin) if metin.strip() else {}
        veri.setdefault("duyurular", []).insert(0, kayit)
        metin = json.dumps(veri, ensure_ascii=False, indent=1) + nl
    with open(yol, "w", encoding="utf-8", newline="") as f:
        f.write(metin)


def surum_duyurusu_ekle(bugun, uygulama_yol=UYGULAMA, duyuru_yol=DUYURULAR, not_yol=NOTLAR, durum_yol=DURUM):
    """Döndürür: {"surum": "0.10.1" | None, "durum": "eklendi" | "var" | "silinmis" | "not_eksik" | "surum_yok"}."""
    surum = en_yeni_surum(_oku(uygulama_yol, {}))
    if not surum:
        return {"surum": None, "durum": "surum_yok"}
    durum = _oku(durum_yol, {})
    gorulen = [s for s in durum.get("gorulen", []) if isinstance(s, str)] if isinstance(durum, dict) else []
    duyurular = _oku(duyuru_yol, {}).get("duyurular", [])
    var = {d.get("id") for d in duyurular if isinstance(d, dict)}
    # Dosyada duyurusu olan bütün sürümler görülmüş sayılır (elle yazılanlar dahil)
    yeni_gorulen = list(gorulen)
    for i in sorted(var - {None}):
        m = re.fullmatch(r"surum-(\d+(?:-\d+){1,3})", str(i))
        if m and m.group(1).replace("-", ".") not in yeni_gorulen:
            yeni_gorulen.append(m.group(1).replace("-", "."))

    if duyuru_id(surum) in var:
        sonuc = {"surum": surum, "durum": "var"}
    elif surum in gorulen:
        sonuc = {"surum": surum, "durum": "silinmis"}      # elle silinmiş: tekrar eklenmez
    else:
        notu = (_oku(not_yol, {}).get("notlar") or {}).get(surum)
        if not isinstance(notu, dict) or not notu.get("baslik"):
            sonuc = {"surum": surum, "durum": "not_eksik"}
        else:
            duyuru_ekle({"id": duyuru_id(surum), "tarih": bugun, "baslik": notu["baslik"],
                         "ozet": notu.get("ozet", ""), "url": ""}, duyuru_yol)
            yeni_gorulen.append(surum)
            sonuc = {"surum": surum, "durum": "eklendi"}
    if yeni_gorulen != gorulen:
        with open(durum_yol, "w", encoding="utf-8") as f:
            json.dump({"gorulen": sorted(yeni_gorulen, key=surum_sayisi)}, f, ensure_ascii=False, indent=1)
            f.write("\n")
    return sonuc


def rapor_satiri(sonuc):
    s, d = sonuc.get("surum"), sonuc.get("durum")
    if d == "eklendi":
        return f"- Sürüm duyurusu: {s} eklendi"
    if d == "not_eksik":
        return f"- ⚠️ Sürüm notu eksik: {s} (data/surum_notlari.json'a ekle)"
    if d == "silinmis":
        return f"- Sürüm duyurusu: {s} elle silinmiş, eklenmedi"
    if d == "var":
        return f"- Sürüm duyurusu: {s} var"
    return "- Sürüm duyurusu: yayin/uygulama.json'da sürüm bulunamadı"
