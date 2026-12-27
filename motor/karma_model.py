"""
Kaldırır Mı? - Karma model: kart düzeltmesi + oyuna özel ayar çarpanı
--------------------------------------------------------------------
Bugünkü kalibrasyon bir oyunun bütün ölçümlerinden tek katsayı (k) çıkarır. İki sistemli hata kalır:
  * bazı kartlar her oyunda puanlarından hızlı ya da yavaştır (ör. GTX 1650 ~%13 hızlı),
  * "Düşük" bir oyunda FPS'i 1,2 kat, başka oyunda 2 kat artırır; motor hepsinde 1,5 kullanır.
Bu modül onaylı YouTube ölçümlerinden üçünü birlikte öğrenir:

    log(ölçülen / katsayısız kart tahmini) = genel + oyun + kart + mimari + ayar + oyun x ayar

Her etki sıfıra çekilir (küçültme): etki = kalanların toplamı / (ağırlık + N0). N0, "bu kadar ölçüm gelene kadar
genel değere yakın dur" demektir. Uç ölçümler Huber ağırlığıyla yumuşatılır. Sadece standart kütüphane.

Çıktı (motor basit çarpanlar okur, öğrenme yalnız burada):
  kart:  {kart adı: fk}                     kartın FPS'ini çarpar; ölçümsüz kart mimarisinden alır, o da yoksa 1
                                            (komşu kartların düzeltmesi bulaşmaz; yalnız puan sırası bozulmasın diye kayar)
  oyun:  {oyun id: {"k": k, "ayar": {"dusuk": x, "orta": y, "yuksek": 1, "ultra": z}}}
Güvenlik: fk FK_SINIR içinde; puanı yüksek kartın düzeltilmiş gücü düşük olandan az olamaz ("Yükselt" listesi ters
dönmesin); ayar çarpanları Düşük >= Orta >= Yüksek >= Ultra ve AYAR_SINIR içinde.
"""
import math
import re

AYAR_SIRA = ("dusuk", "orta", "yuksek", "ultra")
N0 = {"oyun": 0.5, "kart": 5.0, "mimari": 8.0, "ayar": 1.0, "oyun_ayar": 3.0}
HUBER = 0.23                 # log birimi: bundan uzak (~%25) ölçümün ağırlığı azalır
TUR = 60                     # geri yerleştirme (backfitting) turu
US = 0.9                     # motorun kart puanı üssü
FK_SINIR = (0.85, 1.18)
K_SINIR = (0.35, 3.0)
AYAR_SINIR = {"dusuk": (1.05, 2.4), "orta": (1.0, 1.7), "ultra": (0.5, 1.0)}
MIMARI = (("Kepler", r"^GTX? ?[67]\d\d(?! Ti 4GB|50)|^GT 7"), ("Maxwell", r"^GTX (?:750|9\d\d)"),
          ("Pascal", r"^(?:GTX|GT) 10"), ("Turing 16", r"^GTX 16"), ("Turing 20", r"^RTX 20"),
          ("Ampere", r"^RTX 30"), ("Ada", r"^RTX 40"), ("Blackwell", r"^RTX 50"), ("Polaris", r"^RX [45]\d\d(?!\d)"),
          ("RDNA 1", r"^RX 5\d\d\d"), ("RDNA 2", r"^RX 6"), ("RDNA 3", r"^RX 7"), ("RDNA 4", r"^RX 9"),
          ("Arc", r"^Arc"))


def mimari(kart):
    """Kart kaydı -> mimari anahtarı (laptop ayrı) ya da None (tanınmayan, tümleşik)."""
    for ad, desen in MIMARI:
        if re.search(desen, kart["ad"]):
            return ad + (" Laptop" if kart.get("laptop") else "")
    return None


def _medyan(v):
    v = sorted(v)
    n = len(v)
    return (v[n // 2] if n % 2 else (v[n // 2 - 1] + v[n // 2]) / 2) if n else 0.0


def _sirali_yap(degerler, agirlik):
    """Azalmayan hale getirir (havuzlayarak: PAVA)."""
    bloklar = []
    for d, w in zip(degerler, agirlik):
        bloklar.append([d, w, 1])
        while len(bloklar) > 1 and bloklar[-2][0] > bloklar[-1][0]:
            b, a = bloklar.pop(), bloklar.pop()
            w2 = a[1] + b[1]
            bloklar.append([(a[0] * a[1] + b[0] * b[1]) / w2, w2, a[2] + b[2]])
    return [b[0] for b in bloklar for _ in range(b[2])]


def kart_carpanlari(kartlar, etki, sayi):
    """{kart: log etki} -> {kart adı: fk}: sınırlar ve puan sırası korunur. Sıralama havuzu yalnız ölçümlü kartlarla (kendi
    ölçümü ya da ölçümlü mimarisi olan) kurulur. Ölçümsüz kart kendi puanında kalır (fk 1); yalnız sıra bozuluyorsa puanı
    düşük en güçlü ölçümlü kart ile puanı yüksek en zayıf ölçümlü kartın arasına çekilir."""
    alt, ust = map(math.log, FK_SINIR)
    n = sum(sayi.values())
    # Ölçüm ağırlıklı ortalama 1 olsun: genel düzeyi oyunların k'si taşır, ölçümsüz oyunların tahmini topluca kaymaz
    orta = sum(etki.get(a, 0.0) * w for a, w in sayi.items()) / n if n else 0.0
    sira = sorted((g for g in kartlar if etki.get(g["ad"])), key=lambda g: (g["puan"], g["ad"]))
    ham = [US * math.log(g["puan"]) + min(ust, max(alt, etki[g["ad"]] - orta)) for g in sira]
    duz = _sirali_yap(ham, [0.25 + sayi.get(g["ad"], 0) for g in sira])
    fk = {g["ad"]: math.exp(min(ust, max(alt, d - US * math.log(g["puan"])))) for g, d in zip(sira, duz)}
    guc = [(g["puan"], US * math.log(g["puan"]) + math.log(fk[g["ad"]])) for g in sira]
    for g in kartlar:
        if g["ad"] not in fk:
            kendi = US * math.log(g["puan"])
            zayif = max((d for p, d in guc if p < g["puan"]), default=kendi)
            guclu = min((d for p, d in guc if p > g["puan"]), default=kendi)
            fk[g["ad"]] = math.exp(min(max(kendi, zayif), guclu) - kendi) if zayif > kendi or guclu < kendi else 1.0
    return fk


def ayar_tablosu(temel, etki):
    """Motorun genel çarpanları x oyunun etkisi -> Yüksek = 1 olacak biçimde, sıralı ve sınırlı."""
    c = {a: temel[a] * math.exp(etki.get(a, 0.0) - etki.get("yuksek", 0.0)) for a in AYAR_SIRA}
    for a, (alt, ust) in AYAR_SINIR.items():
        c[a] = min(ust, max(alt, c[a]))
    c["yuksek"] = 1.0
    c["dusuk"] = max(c["dusuk"], c["orta"])
    return {a: round(c[a], 3) for a in AYAR_SIRA}


def ogren(satirlar, kartlar, temel_ayar):
    """satirlar: [{"oyun", "kart" (ad), "ayar" (ya da None: elle ölçülmüş k), "y" = log(ölçülen / katsayısız kart
    tahmini), "agirlik"}]; kartlar: parcalar.json "gpu". -> {"kart": {...}, "oyun": {...}}"""
    kart = {g["ad"]: g for g in kartlar}
    s = [x for x in satirlar if x["kart"] in kart]
    if not s:
        return {"kart": {}, "oyun": {}}
    anahtar = [{"oyun": x["oyun"], "kart": x["kart"], "mimari": mimari(kart[x["kart"]]), "ayar": x["ayar"],
                "oyun_ayar": (x["oyun"], x["ayar"]) if x["ayar"] else None} for x in s]
    genel = _medyan([x["y"] for x in s])
    etki = {a: {} for a in N0}
    kalan = [x["y"] - genel for x in s]                     # y - genel - bütün etkiler
    agirlik = [x["agirlik"] for x in s]
    for tur in range(TUR):
        for ad, n0 in N0.items():
            t = {}
            for i, z in enumerate(anahtar):
                if z[ad] is not None:
                    a = t.setdefault(z[ad], [0.0, 0.0])
                    a[0] += agirlik[i] * (kalan[i] + etki[ad].get(z[ad], 0.0))
                    a[1] += agirlik[i]
            yeni = {j: p / (w + n0) for j, (p, w) in t.items()}
            for i, z in enumerate(anahtar):
                if z[ad] is not None:
                    kalan[i] += etki[ad].get(z[ad], 0.0) - yeni[z[ad]]
            etki[ad] = yeni
        if tur % 5 == 4:
            agirlik = [x["agirlik"] * min(1.0, HUBER / max(abs(e), 1e-9)) for x, e in zip(s, kalan)]
    sayi = {}
    for x in s:
        if x["ayar"]:
            sayi[x["kart"]] = sayi.get(x["kart"], 0) + 1
    log_kart = {g["ad"]: etki["kart"].get(g["ad"], 0.0) + etki["mimari"].get(mimari(g), 0.0) for g in kartlar}
    fk = kart_carpanlari(kartlar, log_kart, sayi)
    oyunlar = {}
    for o in {x["oyun"] for x in s}:
        e = {a: etki["ayar"].get(a, 0.0) + etki["oyun_ayar"].get((o, a), 0.0) for a in AYAR_SIRA}
        tablo = ayar_tablosu(temel_ayar, e)
        # k, son (sınırlanmış ve yuvarlanmış) kart ve ayar çarpanlarıyla yeniden: motor tam bunları kullanacak
        p = w = 0.0
        for i, x in enumerate(s):
            if x["oyun"] == o:
                r = x["y"] - math.log(fk[x["kart"]])
                if x["ayar"]:
                    r -= math.log(tablo[x["ayar"]] / temel_ayar[x["ayar"]])
                p += agirlik[i] * r
                w += agirlik[i]
        k = math.exp((p + N0["oyun"] * genel) / (w + N0["oyun"]))
        oyunlar[o] = {"k": round(min(K_SINIR[1], max(K_SINIR[0], k)), 3), "ayar": tablo}
    return {"kart": {a: round(v, 3) for a, v in fk.items()}, "oyun": oyunlar}
