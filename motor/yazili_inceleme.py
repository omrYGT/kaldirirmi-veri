"""
Kaldırır Mı? - Yazılı incelemeler (0.12.3, 01.01.2027)
------------------------------------------------------
data/yazili_incelemeler.json: YouTube testi olmayan oyunlarda donanım sitelerinin ölçümleri (elle yazılır, hiçbir betik
değiştirmez). Bu modül dosyayı okur ve satırları denetler.
"""
import json
import os
import sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSYA = os.path.join(KOK, "data", "yazili_incelemeler.json")
sys.path.insert(0, os.path.join(KOK, "site"))
import fps_motoru as F  # noqa: E402  (uygulamadaki tahminin aynısı)


def _pozitif(x):
    return F._sayi(x) and x > 0


def _gecerli(s):
    return (isinstance(s, dict) and type(s.get("oyun_id")) is int
            and all(isinstance(x, str) and x for x in (s.get("gpu"), s.get("cpu") or s.get("cpuVarsayilan"), s.get("kaynak")))
            and isinstance(s.get("ayar"), str) and s["ayar"] in F.AYAR and type(s.get("coz")) is int and s["coz"] in F.COZ_CARPANI
            and _pozitif(s.get("fps")) and (s.get("watt") is None or _pozitif(s["watt"])))


def oku(yol=DOSYA):
    """{oyun id: [satır, ...]}. Dosya yoksa ya da bozuksa uyarı yazılır ve boş döner; bozuk satır uyarıyla atlanır."""
    try:
        with open(yol, encoding="utf-8") as f:
            satirlar = json.load(f)["satirlar"]
        if not isinstance(satirlar, list):
            raise TypeError("satirlar liste değil")
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"UYARI: {os.path.basename(yol)} okunamadı, yazılı incelemeler hesaba katılmadı ({type(e).__name__}: {e})")
        return {}
    sonuc = {}
    for s in satirlar:
        if _gecerli(s):
            sonuc.setdefault(s["oyun_id"], []).append(s)
    bozuk = len(satirlar) - sum(len(v) for v in sonuc.values())
    if bozuk:
        print(f"UYARI: {os.path.basename(yol)}: {bozuk} bozuk satır atlandı")
    return sonuc
