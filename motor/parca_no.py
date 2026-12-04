"""
Kaldırır mı? – Kalıcı parça numaraları (0.10.0+; 0.11'deki Ekip modu paylaşım kodu için)

yayin/parcalar.json'daki her ekran kartı ve işlemciye kalıcı bir "no" (tam sayı) verir.
Numaralar data/parca_no.json'da saklanır: {"gpu": {"RTX 5090": 1, ...}, "cpu": {...}}
Kurallar (dosya sadece büyür):
  * Var olan bir adın numarası asla değişmez, listeden çıkan parçanın kaydı da silinmez.
  * Yeniden adlandırılan parça (eskiAdlar: eski ad -> yeni ad) eski adın numarasını alır.
  * Yeni parça, o türde şimdiye kadar verilmiş en büyük numara + 1 alır (numara hiç yeniden kullanılmaz).
"""
import json
import os

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSYA = os.path.join(KOK, "data", "parca_no.json")


def oku(yol=DOSYA):
    try:
        with open(yol, encoding="utf-8") as f:
            veri = json.load(f)
    except (OSError, ValueError):
        veri = {}
    return {t: dict(veri.get(t) or {}) for t in ("gpu", "cpu")}


def _numarala(adlar, numaralar, eski_adlar):
    """numaralar sözlüğünü yerinde büyütür. Yeni numara alan adları döndürür."""
    listede = set(adlar)
    for eski, yeni in (eski_adlar or {}).items():
        # Eski ad hâlâ listedeyse bu bir yeniden adlandırma değildir (iki parça aynı numarayı almasın)
        if eski in numaralar and yeni not in numaralar and eski not in listede:
            numaralar[yeni] = numaralar[eski]
    en_buyuk = max(numaralar.values(), default=0)
    eklenen = []
    for ad in adlar:
        if ad not in numaralar:
            en_buyuk += 1
            numaralar[ad] = en_buyuk
            eklenen.append(ad)
    return eklenen


def numarala(gpular, cpular, eski_adlar, yol=DOSYA):
    """Parça listelerine "no" alanını ekler, yeni numara verildiyse dosyayı yazar.
    eski_adlar ekran kartı adları içindir (parcalar.json'daki "eskiAdlar"). Döndürür: yeni numara alan parça sayısı."""
    veri = oku(yol)
    eklenen = _numarala([g["ad"] for g in gpular], veri["gpu"], eski_adlar)
    eklenen += _numarala([c["ad"] for c in cpular], veri["cpu"], {})
    for tur, liste in (("gpu", gpular), ("cpu", cpular)):
        nolar = [veri[tur][p["ad"]] for p in liste]
        assert len(set(nolar)) == len(nolar), f"Aynı numarayı alan iki {tur}: {nolar}"
        for p in liste:
            p["no"] = veri[tur][p["ad"]]
    if eklenen or not os.path.exists(yol):
        with open(yol, "w", encoding="utf-8") as f:
            json.dump(veri, f, ensure_ascii=False, indent=1)
    return len(eklenen)
