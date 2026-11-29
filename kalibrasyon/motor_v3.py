"""FPS motoru v0.3 – gerçek ölçümlerle ayarlanmış (kalibrasyon/olcum_3050L.py)."""
import os as _os
_KOK = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import sys, math
sys.path.insert(0, _os.path.join(_KOK, 'inceleme'))
import motor_v2 as V2
from motor_v2 import OYUN, GPU, CPU, pc, karsilar
AYAR = {'dusuk': 1.5, 'orta': 1.2, 'yuksek': 1.0, 'ultra': 0.83}
VMIN, VREC = V2.VMIN, V2.VREC
K_IKISI = 46.0     # hem minimum hem önerilen varsa
K_ONER = 59.0      # sadece önerilen varsa: önerilen sistem Yüksek'te ~59 FPS
K_MIN = 31.0       # sadece minimum varsa: minimum sistem Yüksek'te ~31 FPS (Düşük'te ~46)
BILGISIZ_GPU = 4
US = 0.9
MAKS_ORAN = 2.5    # önerilen en fazla minimumun 2.5 katı sayılır

def gpu_fps(o, g):
    rec = (o['oner'] or {}).get('gpu'); mn = (o['min'] or {}).get('gpu')
    if rec and mn:
        rec = min(rec, mn * MAKS_ORAN)
        return K_IKISI * (g / rec) ** (US / 2) * (g / mn) ** (US / 2)
    if rec: return K_ONER * (g / rec) ** US
    if mn: return K_MIN * (g / mn) ** US
    return K_MIN * (g / BILGISIZ_GPU) ** US

def _ham(o, p, ayar, olc, k, cpu_us=True):
    rec = o['oner'] or {}; mn = o['min'] or {}
    gf = gpu_fps(o, p['g']) * k * o.get('k', 1.0)  # o['k']: ölçümlerden gelen oyun katsayısı
    ct = 100 * p['c'] / rec['cpu'] if rec.get('cpu') else (60 * p['c'] / mn['cpu'] if mn.get('cpu') else None)
    f = gf * AYAR[ayar] * olc; sin = 'GPU'
    if ct and f > ct: f = ct; sin = 'CPU'
    h = rec.get('ram') or mn.get('ram')
    if h and p['r'] < h:
        alt = mn.get('ram') and p['r'] < mn['ram']
        f *= .55 if alt else (.97 if p['r'] >= 16 else .88)
        if alt: sin = 'RAM'
    v = p['v']
    if v > 0:
        if mn.get('vram') and v < mn['vram']: f *= VMIN[ayar]
        elif rec.get('vram') and v < rec['vram']: f *= VREC[ayar]
    return f, sin

TABAN = True
def tahmin(o, p, ayar='yuksek', olc=1.0, duzeltme=1.0):
    # Taban işlemci/RAM sınırlarından sonra uygulanır (Dart ile aynı)
    taban = 1.0
    if TABAN and 'k' not in o and karsilar(p, o['min']):
        low = _ham(o, p, 'dusuk', 1.0, 1.0)[0]
        if 0 < low < 30: taban = 30 / low
    f, sin = _ham(o, p, ayar, olc, 1.0)
    return max(1, min(999, round(f * taban * duzeltme))), sin

def seviye(o, p, duzeltme=1.0):
    if tahmin(o, p, 'ultra', duzeltme=duzeltme)[0] >= 55: return 'Ultra'
    if tahmin(o, p, 'yuksek', duzeltme=duzeltme)[0] >= 55: return 'Yüksek'
    if tahmin(o, p, 'orta', duzeltme=duzeltme)[0] >= 50: return 'Orta'
    if tahmin(o, p, 'dusuk', duzeltme=duzeltme)[0] >= 28: return 'Düşük'
    return 'Kaldırmaz'
