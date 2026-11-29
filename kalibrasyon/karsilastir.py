"""İki oyun verisi dosyasını (eski / yeni) motor v0.3 ile karşılaştırır.

Kullanım: python3 karsilastir.py ESKI.json YENI.json
 1) Gerçek ölçümlerle (olcum_3050L.py) hata oranı
 2) Popüler oyunlarda üç örnek sistem için Yüksek ayar FPS'indeki büyük değişimler
"""
import os as _os
_KOK = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import json
import math
import statistics as st
import sys

sys.path.insert(0, _os.path.join(_KOK, 'inceleme'))
sys.path.insert(0, _os.path.join(_KOK, 'kalibrasyon'))
import motor_v2 as V2  # noqa: E402
import motor_v3 as V3  # noqa: E402
from olcum_3050L import OLCUM  # noqa: E402

ES = json.load(open(_os.path.join(_KOK, 'kalibrasyon', 'eslesme.json')))
KOTU = {'Control', 'Microsoft Flight Simulator'}
SISTEMLER = {
    '3050L': V2.pc('RTX 3050 Laptop 4GB', 'AMD Ryzen 5 7535HS', 16, 75),
    'UHD620': V2.pc('UHD 620', 'Intel Core i5-8250U', 8),
    '1650': V2.pc('GTX 1650', 'Intel Core i5-10400F', 16),
}


def hata(oyunlar):
    oy = {o['id']: o for o in oyunlar}
    p = SISTEMLER['3050L']
    e, icinde = [], 0
    for ad, i in ES.items():
        if ad in KOTU or i not in oy:
            continue
        for ger, a in zip(OLCUM[ad], ('dusuk', 'orta', 'yuksek', 'ultra')):
            if ger:
                t = V3.tahmin(oy[i], p, a)[0]
                e.append(math.log(t / ger))
                icinde += abs(math.log(t / ger)) <= math.log(1.25)
    return round((math.exp(st.mean(abs(x) for x in e)) - 1) * 100, 1), round(100 * icinde / len(e)), len(e)


def main():
    eski = json.load(open(sys.argv[1]))
    yeni = json.load(open(sys.argv[2]))
    print('Ölçümlü oyunlarda ort. hata %, ±25% içinde %, n')
    print('  eski:', hata(eski))
    print('  yeni:', hata(yeni))
    eo = {o['id']: o for o in eski}
    yeni.sort(key=lambda o: o['sira'])
    print('\nPopüler 400 oyunda Yüksek ayar FPS değişimi (%40\'tan büyük olanlar):')
    for o in yeni[:400]:
        if o['id'] not in eo:
            continue
        satir = []
        for ad, p in SISTEMLER.items():
            a, b = V3.tahmin(eo[o['id']], p)[0], V3.tahmin(o, p)[0]
            if max(a, b) / max(1, min(a, b)) > 1.4:
                satir.append(f"{ad}: {a}->{b}")
        if satir:
            print(f"  {o['sira']:3d} {o['ad'][:32]:32s} " + ' | '.join(satir))


if __name__ == '__main__':
    main()
