"""Gerçek ölçümü olan oyunlar için oyun bazlı düzeltme katsayısı üretir.

Motor, bir oyunun ne kadar ağır olduğunu sadece yapımcının yazdığı gereksinimlerden tahmin eder;
bazı oyunlar gereksinimlerine göre beklenenden ağır ya da hafiftir. Ölçümü olan oyunlarda bu fark
bir çarpan olarak saklanır ve motor tahmininde ekran kartı tarafına uygulanır. Böylece aynı düzeltme
başka ekran kartlarındaki tahminlere de taşınır.

Kaynak ölçümler yalnızca iç kalibrasyon için kullanılır; uygulamada ölçüm değerleri gösterilmez,
sadece buradan türetilen katsayı saklanır.

Çıktı: data/oyun_katsayilari.json  {appid: katsayi}
Kullanım: python3 oyun_katsayi.py
"""
import json
import math
import os
import statistics as st
import sys

KOK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KOK)
sys.path.insert(0, os.path.join(KOK, '..', 'inceleme'))
import motor_v2 as V2  # noqa: E402
import motor_v3 as V3  # noqa: E402
from olcum_3050L import OLCUM  # noqa: E402

KOTU = {'Control', 'Microsoft Flight Simulator',  # ölçüm sürümü / ayarları belirsiz
        'The Witcher 3: Wild Hunt'}               # ölçüm Remastered'dan (29.09.2026) önceki oyunun
SINIR = (0.35, 3.0)


def main():
    es = json.load(open(os.path.join(KOK, 'eslesme.json')))
    oyunlar = {o['id']: o for o in json.load(open(os.path.join(KOK, '..', 'flutter', 'assets', 'data', 'oyunlar.json')))}
    p = V2.pc('RTX 3050 Laptop 4GB', 'AMD Ryzen 5 7535HS', 16, 75)
    V3.TABAN = False  # katsayı ham motor tahminine göre hesaplanır
    katsayilar = {}
    for ad, appid in es.items():
        if ad in KOTU or appid not in oyunlar:
            continue
        o = dict(oyunlar[appid])
        o.pop('k', None)
        oranlar = []
        for ger, ayar in zip(OLCUM[ad], ('dusuk', 'orta', 'yuksek', 'ultra')):
            if not ger:
                continue
            tahmin, sinirlayan = V3.tahmin(o, p, ayar)
            if sinirlayan == 'GPU' and tahmin > 0:
                oranlar.append(math.log(ger / tahmin))
        if not oranlar:
            continue
        k = math.exp(st.mean(oranlar))
        katsayilar[str(appid)] = round(min(SINIR[1], max(SINIR[0], k)), 3)
    V3.TABAN = True
    yol = os.path.join(KOK, '..', 'data', 'oyun_katsayilari.json')
    json.dump(katsayilar, open(yol, 'w'), indent=1, sort_keys=True)
    degerler = sorted(katsayilar.values())
    print(f"{len(katsayilar)} oyun | en düşük {degerler[0]} | ortanca {degerler[len(degerler) // 2]} | en yüksek {degerler[-1]}")


if __name__ == '__main__':
    main()
