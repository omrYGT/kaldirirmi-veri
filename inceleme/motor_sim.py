"""Dart FPS motorunun birebir Python kopyası (inceleme için)."""
import os as _os
_KOK = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
import json, math
K = _os.path.join(_KOK, 'flutter', 'assets', 'data') + _os.sep
OYUN = json.load(open(K + 'oyunlar.json', encoding='utf-8'))
P = json.load(open(K + 'parcalar.json', encoding='utf-8'))
GPU = {g['ad']: g for g in P['gpu']}
CPU = {c['ad']: c for c in P['cpu']}
AYAR = {'dusuk': 1.7, 'orta': 1.3, 'yuksek': 1.0, 'ultra': 0.8}
VMIN = {'ultra': .75, 'yuksek': .85, 'orta': .93, 'dusuk': 1.0}
VREC = {'ultra': .88, 'yuksek': .95, 'orta': 1.0, 'dusuk': 1.0}

def pc(gpu, cpu, ram, watt=None):
    g = GPU[gpu]; c = CPU[cpu]
    gp = g['puan'] * (watt / g['watt']) ** 0.33 if (g.get('laptop') and watt and g.get('watt')) else g['puan']
    return {'g': gp, 'c': c['puan'], 'r': ram, 'v': g.get('vram', 0), 'ad': f"{gpu} / {cpu} / {ram}GB"}

def tahmin(o, p, ayar='yuksek', olc=1.0):
    rec = o['oner'] or {}; mn = o['min'] or {}
    if rec.get('gpu'): gf = 60 * (p['g'] / rec['gpu']) ** .9
    elif mn.get('gpu'): gf = 30 / 1.7 * (p['g'] / mn['gpu']) ** .9
    else: gf = 30 / 1.7 * (p['g'] / 8) ** .9
    ct = 100 * p['c'] / rec['cpu'] if rec.get('cpu') else (60 * p['c'] / mn['cpu'] if mn.get('cpu') else None)
    f = gf * AYAR[ayar] * olc; sin = 'GPU'
    if ct and f > ct: f = ct; sin = 'CPU'
    h = rec.get('ram') or mn.get('ram')
    if h and p['r'] < h:
        alt = mn.get('ram') and p['r'] < mn['ram']; f *= .55 if alt else .85
        if alt: sin = 'RAM'
    v = p['v']
    if v > 0:
        if mn.get('vram') and v < mn['vram']: f *= VMIN[ayar]
        elif rec.get('vram') and v < rec['vram']: f *= VREC[ayar]
    return max(1, min(999, round(f))), sin

def seviye(o, p):
    if tahmin(o, p, 'ultra')[0] >= 55: return 'Ultra'
    if tahmin(o, p, 'yuksek')[0] >= 55: return 'Yüksek'
    if tahmin(o, p, 'orta')[0] >= 50: return 'Orta'
    if tahmin(o, p, 'dusuk')[0] >= 28: return 'Düşük'
    return 'Kaldırmaz'
