"""
Kaldırır Mı? - Yazılı inceleme çarpanının denemesi (motor/yazili_inceleme.py)

Kullanım:  python arac/yazili_deneme.py        (yalnız okur, hiçbir dosyaya yazmaz; birkaç saniye)

  1. Oyun başına: f, uygulanan çarpan, satırların ortalama hatası önce / sonra
  2. Kartı dışarıda bırakma: her oyunda bir kartın satırları ayrılır, çarpan kalanlardan bulunur, ayrılanlar tahmin edilir
  3. Aynı deneme sabit ağırlıkla (w = 0,4 / 0,6 / 0,8 / 1,0)
Hata: |tahmin / gerçek - 1|. "Önce" yayındaki tahmindir (kart düzeltmesi fk dahil), "sonra" motorun "ek"li tahmini.
"""
import json
import os
import statistics
import sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(KOK, "motor"))
import topluluk_kalibrasyon as TK  # noqa: E402
import yazili_inceleme as Y  # noqa: E402

AGIRLIKLAR = (0.4, 0.6, 0.8, 1.0)


def hatalar(o, olcumler, fk):
    """Satırların yüzde hataları, uygulamanın göstereceği tahminle (fk: {kart adı: kart düzeltmesi})"""
    return [100 * abs(Y.F.tahmin(o, {**x["pc"], "fk": fk.get(x["kart"], 1.0)}, x["ayar"], x["coz"])[0] / x["fps"] - 1)
            for x in olcumler]


def carpanli(o, olcumler, agirlik=None):
    """Oyunun bu ölçümlerle yayına yazılacak hali"""
    c = Y.carpan(o, olcumler, agirlik)
    ek = Y.ek_alani(c[1], o.get("ek")) if c else None
    return {**o, "ek": ek} if ek else o


def disarida(oyunlar, fk, agirlik=None):
    """oyunlar: [(oyun, ölçümler)] -> (önceki hatalar, sonraki hatalar)"""
    once, sonra = [], []
    for o, olcumler in oyunlar:
        for kart in sorted({x["kart"] for x in olcumler}):
            ayrilan, kalan = ([x for x in olcumler if (x["kart"] == kart) == a] for a in (True, False))
            once += hatalar(o, ayrilan, fk)
            sonra += hatalar(carpanli(o, kalan, agirlik), ayrilan, fk)
    return once, sonra


def _ozet(h):
    return f"ortalama %{statistics.mean(h):.1f}, ortanca %{statistics.median(h):.1f}"


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    yayin = {}
    for ad in ("oyunlar", "parcalar"):
        with open(os.path.join(KOK, "yayin", ad + ".json"), encoding="utf-8") as f:
            yayin[ad] = json.load(f)
    parcalar, satirlar = yayin["parcalar"], Y.oku()
    fk = {g["ad"]: Y.F.pc_olustur(g, {"puan": 1})["fk"] for g in parcalar["gpu"]}
    tum = {o["id"]: o for o in TK.surum_farklari(yayin["oyunlar"])}      # yazılı incelemenin kendi "ek"i olmadan
    oyunlar, atlanan = [], []
    for a, liste in satirlar.items():
        o, olcumler = tum.get(a), Y.olcumlere_cevir(liste, parcalar)
        neden = ("listede yok" if not o else "kendi testi var" if Y.F.kaynak(o) != "gereksinim" else "elle \"ek\"i var" if not Y.uygun(o)
                 else "tek kart" if len({x["kart"] for x in olcumler}) < Y.EN_AZ_KART else
                 "çarpan bulunamadı" if not Y.carpan(o, olcumler) else None)
        if neden:
            atlanan.append(f"{liste[0]['oyun']} ({neden})")
        else:
            oyunlar.append((o, olcumler))
    if not oyunlar:
        return print("Yazılı incelemeyle düzeltilen oyun yok: " + ", ".join(atlanan))
    print(f"{'Oyun':42} {'kaynak':>6} {'satır':>5} {'f':>6} {'çarpan':>7} {'önce':>7} {'sonra':>7}")
    once, sonra = [], []
    for o, olcumler in sorted(oyunlar, key=lambda x: Y.carpan(*x)[1]):
        (f, c), yeni = Y.carpan(o, olcumler), carpanli(o, olcumler)
        h1, h2 = hatalar(o, olcumler, fk), hatalar(yeni, olcumler, fk)
        once += h1
        sonra += h2
        print(f"{o['ad'][:42]:42} {len({x['kaynak'] for x in olcumler}):6} {len(olcumler):5} {f:6.3f} {c:7.3f} %{statistics.mean(h1):6.1f}"
              f" %{statistics.mean(h2):6.1f}{'' if 'ek' in yeni else '  (yazılmaz)'}")
    print(f"\n{len(oyunlar)} oyun, {len(once)} satır. Önce: {_ozet(once)} | sonra: {_ozet(sonra)}")
    print("Dokunulmayan: " + (", ".join(atlanan) or "yok"))
    once, sonra = disarida(oyunlar, fk)
    print(f"\nKartı dışarıda bırakma ({len(once)} satır): {_ozet(once)}  ->  {_ozet(sonra)}")
    for w in AGIRLIKLAR:
        print(f"  w = {w:.1f}: {_ozet(disarida(oyunlar, fk, w)[1])}")


if __name__ == "__main__":
    main()
