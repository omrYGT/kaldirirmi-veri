"""FPS motoru v0.2 – Dart'a aktarılacak mantığın Python kopyası."""
import os as _os
_KOK = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import json, math
K = _os.path.join(_KOK, 'flutter', 'assets', 'data') + _os.sep
OYUN = json.load(open(K + 'oyunlar.json', encoding='utf-8'))
P = json.load(open(K + 'parcalar.json', encoding='utf-8'))
GPU = {g['ad']: g for g in P['gpu']}; CPU = {c['ad']: c for c in P['cpu']}
AYAR = {'dusuk': 1.7, 'orta': 1.3, 'yuksek': 1.0, 'ultra': 0.8}
VMIN = {'ultra': .75, 'yuksek': .85, 'orta': .93, 'dusuk': 1.0}
VREC = {'ultra': .88, 'yuksek': .95, 'orta': 1.0, 'dusuk': 1.0}
MIN_DUSUK_FPS = 45     # sadece minimum yayınlanmışsa: minimum sistem Düşük'te ~45 FPS
BILGISIZ_GPU = 4       # hiç ekran kartı bilgisi yoksa: çok hafif oyun say

def pc(gpu, cpu, ram, watt=None):
    g = GPU[gpu]; c = CPU[cpu]
    gp = g['puan'] * (watt / g['watt']) ** 0.33 if (g.get('laptop') and watt and g.get('watt')) else g['puan']
    return {'g': gp, 'c': c['puan'], 'r': ram, 'v': g.get('vram', 0), 'ad': f"{gpu} / {cpu} / {ram}GB"}

def karsilar(p, r):
    if not r or (r.get('gpu') is None and r.get('cpu') is None): return False
    if r.get('gpu') is not None and p['g'] < r['gpu']: return False
    if r.get('cpu') is not None and p['c'] < r['cpu']: return False
    if r.get('ram') is not None and p['r'] < r['ram']: return False
    if p['v'] > 0 and r.get('vram') is not None and p['v'] < r['vram']: return False
    return True

def _ham(o, p, ayar, olc, k):
    rec = o['oner'] or {}; mn = o['min'] or {}
    if rec.get('gpu'): gf = 60 * (p['g'] / rec['gpu']) ** .9
    elif mn.get('gpu'): gf = MIN_DUSUK_FPS / 1.7 * (p['g'] / mn['gpu']) ** .9
    else: gf = MIN_DUSUK_FPS / 1.7 * (p['g'] / BILGISIZ_GPU) ** .9
    gf *= k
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

def tahmin(o, p, ayar='yuksek', olc=1.0, duzeltme=1.0):
    k = 1.0
    if karsilar(p, o['min']):
        low = _ham(o, p, 'dusuk', 1.0, k)[0]
        if low < 30: k *= 30 / low
    if karsilar(p, o['oner']):
        hi = _ham(o, p, 'yuksek', 1.0, k)[0]
        if hi < 60: k *= 60 / hi
    f, sin = _ham(o, p, ayar, olc, k)
    return max(1, min(999, round(f * duzeltme))), sin

def seviye(o, p, duzeltme=1.0):
    if tahmin(o, p, 'ultra', duzeltme=duzeltme)[0] >= 55: return 'Ultra'
    if tahmin(o, p, 'yuksek', duzeltme=duzeltme)[0] >= 55: return 'Yüksek'
    if tahmin(o, p, 'orta', duzeltme=duzeltme)[0] >= 50: return 'Orta'
    if tahmin(o, p, 'dusuk', duzeltme=duzeltme)[0] >= 28: return 'Düşük'
    return 'Kaldırmaz'
