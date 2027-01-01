"""
Kaldırır mı? – Uygulama verisi hazırlayıcı (v0.2)

Girdi:  data/oyunlar.json          (steam_veri.py çıktısı)
        data/istatistik.json       (isteğe bağlı, steamspy_istatistik.py çıktısı: popülerlik)
Çıktı:  flutter/assets/data/oyunlar.json

v0.2 değişiklikleri
  * Gereksinim alanları Steam'in ham metninden yeniden ayrılır: "Video:", "Graphics Card:",
    tek satırlık "Minimum: 1.7 GHz, 512MB RAM, DirectX 8.1 ..." gibi biçimler de okunur.
  * Ekran kartı satırı yoksa DirectX sürümü kaba bir ölçü olarak kullanılır.
  * Minimum > önerilen çelişkileri düzeltilir (önerilen, minimumdan düşük olamaz).
  * Steam'in verdiği gerçek kapak adresi (kapakUrl) yedek görsel olarak eklenir.
  * istatistik.json varsa oyunlar olumlu inceleme sayısına göre popülerlik sırasına konur.
"""
import argparse
import datetime
import hashlib
import json
import math
import os
import re
import sys

sys.path.insert(0, os.path.dirname(__file__))
import parcalar as P  # noqa: E402
import acilmama  # noqa: E402
from arama_takma import ARAMA_TAKMA  # noqa: E402
import kapak_duzelt  # noqa: E402
import kanit  # noqa: E402
import parca_uret  # noqa: E402
import pcgw  # noqa: E402
import steam_ek  # noqa: E402
import steam_etiket  # noqa: E402
import rekabetci as R  # noqa: E402
import gorunen_ad  # noqa: E402
import steam_dikey  # noqa: E402
import topluluk_kalibrasyon  # noqa: E402
import yazili_inceleme  # noqa: E402
import yetiskin  # noqa: E402

KOK = os.path.join(os.path.dirname(__file__), "..")
YAZILIM = {'Animation & Modeling', 'Design & Illustration', 'Utilities', 'Photo Editing', 'Video Production',
           'Audio Production', 'Game Development', 'Software Training', 'Web Publishing', 'Education'}
YETISKIN = {'Sexual Content', 'Nudity'}
TR = {'Action': 'Aksiyon', 'Adventure': 'Macera', 'Indie': 'Bağımsız', 'Simulation': 'Simülasyon', 'RPG': 'RPG',
      'Strategy': 'Strateji', 'Massively Multiplayer': 'MMO', 'Casual': 'Gündelik', 'Racing': 'Yarış', 'Sports': 'Spor'}

# Aramada ve video başlıklarında kullanılan yaygın takma adlar (Steam uygulama numarasına göre). Yalnız aramada
# kullanılacak ad motor/arama_takma.py'ye yazılır.
TAKMA = {
    730: ["csgo", "cs go", "cs"], 359550: ["r6", "rainbow six", "siege"], 3240220: ["gta 5", "gta v", "gta"],
    271590: ["gta 5", "gta v", "gta"], 1172470: ["apex"], 381210: ["dbd"], 227300: ["ets", "euro truck"],
    578080: ["pubg"], 1245620: ["er", "elden"], 2358720: ["wukong"], 1086940: ["bg3", "baldurs gate"],
    1091500: ["cp2077", "cyberpunk"], 1174180: ["rdr2", "rdr 2", "red dead"], 570: ["dota"], 440: ["tf2"],
    1938090: ["cod", "call of duty", "warzone"], 2357570: ["ow", "ow2"], 1085660: ["d2"], 413150: ["sdv"],
    1771300: ["kcd2", "kingdom come"],
    4080220: ["fifa", "fifa27", "fc27", "eafc"],   # EA SPORTS FC 27 (FC 26'daki "fifa" de kalır)
}
_ROMA = {r: str(i) for i, r in enumerate("II III IV V VI VII VIII IX X XI XII XIII XIV XV XVI".split(), 2)}


def rakamli_ad(ad):
    """Roma rakamlı oyun adının Arap rakamlı yazılışı, yoksa None: "DARK SOULS III" -> "DARK SOULS 3". Uygulamadaki
    arama "dark souls 3" yazınca adı "III" olan oyunu bulamıyor. V ve X yalnız adın sonunda ya da ":" / "-" ve sürüm
    ekinden önce rakam sayılır ("SONIC X SHADOW" değişmez)."""
    k = ad.split()
    for i in range(1, len(k)):
        t = k[i].rstrip(":")
        son = i == len(k) - 1 or k[i].endswith(":") or k[i + 1] in ("-", "–", "—", "Legacy", "Enhanced")
        if t in _ROMA and (son or t not in ("V", "X")):
            k[i] = _ROMA[t] + k[i][len(t):]
        elif t == "I" and (son or k[i - 1] == "Part"):
            k[i] = "1" + k[i][1:]
    yeni = " ".join(k)
    return yeni if yeni != " ".join(ad.split()) else None


def takma_adlar(g, ad):
    """Oyunun aramada kullanılan bütün takma adları: TAKMA, veri dosyasındaki "takma", ARAMA_TAKMA ve rakamli_ad."""
    return list(dict.fromkeys(TAKMA.get(g['appid'], []) + (g.get('takma') or []) + ARAMA_TAKMA.get(g['appid'], [])
                              + [r.lower() for r in [rakamli_ad(ad)] if r]))


def yayinlanir(g, istisna=()):
    """Veri dosyasındaki kayıt oyun listesine girer mi? Programlar, türü bilinmeyenler ve yetişkin içerik girmez."""
    turler = set(g.get('turler') or [])
    return bool(turler) and not turler & YAZILIM and (g['appid'] in istisna or not turler & YETISKIN)


# Popülerlik sırasında elle öne alma: {appid: önüne geçeceği appid}. Uygulama aramada sonuçları liste
# sırasında gösterdiği için ortak takma adlı serilerde yeni oyun eskisinin hemen önüne konur.
ONCE = {4080220: 3405690}   # "fifa": FC 27, FC 26'dan önce

ETIKETLER = {
    "islemci": r"(?:Processor|CPU|İşlemci)",
    "ram": r"(?:Memory|RAM|Bellek|System Memory)",
    "ekran_karti": r"(?:Graphics(?:\s+Card|\s+Processor)?|Video(?:\s+Card)?|GPU|Ekran Kartı)",
    "directx": r"(?:DirectX|DirectX Version)",
}


def elle_once_al(out, once=None):
    """ONCE tablosundaki oyunu, önüne geçeceği oyunun hemen önüne taşır (ikisi de listedeyse ve zaten önde değilse)."""
    once = ONCE if once is None else once
    for oyun, hedef in once.items():
        idler = [o['id'] for o in out]
        if oyun in idler and hedef in idler and idler.index(oyun) > idler.index(hedef):
            o = out.pop(idler.index(oyun))
            out.insert(idler.index(hedef), o)
    return out


def depolama_bilgisi(gereksinim):
    """Steam gereksinim metninden depolama boyutu (GB) ve SSD şartı.
    ssd: "gerekli" -> minimumda SSD isteniyor; "onerilen" -> sadece önerilende; yoksa alan yazılmaz."""
    def metin(seviye):
        return ((gereksinim or {}).get(seviye) or {}).get('ham') or ''
    mn, on = metin('minimum'), metin('onerilen')
    sonuc = {}
    for m in (on, mn):   # önce önerilen boyut (genelde daha güncel), yoksa minimum
        b = re.search(r'(?:storage|hard (?:disk|drive)(?: space)?|disk space)\s*:\s*(\d+(?:[.,]\d+)?)\s*(gb|mb|tb)', m, re.I)
        if b:
            sayi = float(b.group(1).replace(',', '.'))
            gb = sayi / 1024 if b.group(2).lower() == 'mb' else sayi * 1024 if b.group(2).lower() == 'tb' else sayi
            if 0.05 <= gb <= 2000:
                sonuc['gb'] = round(gb) if gb >= 1 else round(gb, 1)
                break
    ssd = re.compile(r'\bssd\b(?!\s*(?:not|isn.t)\s+required)', re.I)
    if ssd.search(mn) and not re.search(r'ssd\s*(?:recommended|önerilir)', mn, re.I):
        sonuc['ssd'] = 'gerekli'
    elif ssd.search(on) or ssd.search(mn):
        sonuc['ssd'] = 'onerilen'
    return sonuc or None


def alanlari_ayir(ham):
    """Ham gereksinim metnini alanlara ayırır. Etiketli satırlar yoksa tek satırlık metinden çıkarır."""
    alanlar = {}
    if not ham:
        return alanlar
    for satir in ham.splitlines():
        for alan, etiket in ETIKETLER.items():
            m = re.match(rf"^\s*{etiket}\s*\*?\s*:\s*(.+)$", satir, flags=re.I)
            if m and alan not in alanlar:
                alanlar[alan] = m.group(1).strip()
    if "islemci" in alanlar and re.fullmatch(r"\s*requires a 64-?bit processor and operating system\.?\s*", alanlar["islemci"], flags=re.I):
        del alanlar["islemci"]
    duz = re.sub(r"Requires a 64-?bit processor and operating system\.?", " ", " ".join(ham.splitlines()), flags=re.I)
    # Tek satırlık biçim: "Minimum: 1.7 GHz Processor, 512MB RAM, DirectX® 8.1 level Graphics Card ..."
    if "ram" not in alanlar:
        m = re.search(r"(\d+(?:[.,]\d+)?)\s?(GB|MB)\s*(?:of\s+)?(?:RAM|system memory|memory)\b", duz, flags=re.I)
        if m:
            alanlar["ram"] = m.group(0)
    if "islemci" not in alanlar:
        parcalar = [x for x in re.split(r",|\n", duz) if re.search(r"GHz|processor|i[3579]-|Ryzen|Pentium|Athlon|Celeron|Phenom|FX-", x, re.I)]
        if parcalar:
            alanlar["islemci"] = parcalar[0].replace("Minimum:", "").replace("Recommended:", "").strip()
    if "ekran_karti" not in alanlar:
        parcalar = [x for x in re.split(r",|\n", duz) if re.search(r"graphics|video card|GeForce|Radeon|GTX|RTX", x, re.I)]
        if parcalar:
            alanlar["ekran_karti"] = parcalar[0].replace("Minimum:", "").replace("Recommended:", "").strip()
        elif "directx" in alanlar:
            alanlar["ekran_karti"] = "DirectX " + alanlar["directx"]
        else:
            m = re.search(r"DirectX\W*\s*(?:Version\s*)?(\d+(?:\.\d+)?)", duz, flags=re.I)
            if m:
                alanlar["ekran_karti"] = f"DirectX {m.group(1)}"
    return alanlar


VERI_SEMASI = 1  # uygulamanın okuduğu veri biçimi; uyumsuz bir değişiklikte artırılır (uygulamadaki CanliVeri.sema ile aynı olmalı)
AYLAR = {a: i + 1 for i, a in enumerate(['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'])}


def cikis_tarihi(metin):
    """Steam'in İngilizce çıkış tarihini (21 Aug, 2012 / Aug 21, 2012) 2012-08-21 yapar. Gün yoksa None."""
    if not metin:
        return None
    m = re.match(r"^\s*(\d{1,2})\s+([A-Za-z]{3})[a-z]*\.?,?\s+(\d{4})\s*$", metin) or None
    if m:
        gun, ay, yil = m.group(1), m.group(2), m.group(3)
    else:
        m = re.match(r"^\s*([A-Za-z]{3})[a-z]*\.?\s+(\d{1,2}),?\s+(\d{4})\s*$", metin)
        if not m:
            return None
        ay, gun, yil = m.group(1), m.group(2), m.group(3)
    ay_no = AYLAR.get(ay.lower())
    if not ay_no:
        return None
    try:
        return datetime.date(int(yil), ay_no, int(gun)).isoformat()
    except ValueError:
        return None


def elle_cikislar(yol=None):
    """Elle doğrulanmış çıkış tarihleri: {appid: "2023-09-27"} (data/cikis_duzeltme.json). Hiçbir betik bu dosyaya
    yazmaz. Tarihi bozuk satır atlanır ve UYARI yazılır (günlük iş durmasın)."""
    yol = yol or os.path.join(KOK, 'data', 'cikis_duzeltme.json')
    if not os.path.exists(yol):
        return {}
    with open(yol, encoding='utf-8') as f:
        kayitlar = json.load(f).get('oyunlar', {})
    sonuc = {}
    for a, k in kayitlar.items():
        t = str(k.get('cikis'))
        try:
            if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', t):
                raise ValueError(t)
            sonuc[int(a)] = datetime.date.fromisoformat(t).isoformat()
        except ValueError:
            print(f'UYARI: cikis_duzeltme.json: {a} tarihi okunamadı ({t}), atlandı')
    return sonuc


def cikis_sec(g, elle):
    """Oyunun çıkış tarihi: önce elle doğrulanmış olan (elle_cikislar), yoksa veri dosyasındaki / Steam'deki."""
    return elle.get(g['appid']) or g.get('cikis') or cikis_tarihi(g.get('cikis_tarihi'))


def paketle(r):
    if not r:
        return None
    # Sıfır ya da negatif değerler okuma hatasıdır: bilinmiyor say
    temiz = {k: (round(r[k], 2) if isinstance(r.get(k), float) else r.get(k)) for k in ('gpu', 'cpu', 'ram', 'vram')}
    temiz = {k: (v if isinstance(v, (int, float)) and v > 0 else None) for k, v in temiz.items()}
    if not (temiz['gpu'] or temiz['cpu']):
        return None
    return temiz


def celiskiyi_duzelt(mn, on):
    """Önerilen sistem minimumdan zayıf olamaz; öyle yazılmışsa minimuma eşitle."""
    if not mn or not on:
        return on
    for k in ('gpu', 'cpu', 'ram', 'vram'):
        if mn.get(k) is not None and on.get(k) is not None and on[k] < mn[k]:
            on[k] = mn[k]
    return on


def populerlik_puani(ist):
    """Olumlu inceleme sayısı ana ölçü; sahip sayısı yardımcı. Anlık oyuncu sayısı (bot şişirmesine açık) kullanılmaz."""
    if not ist:
        return None
    olumlu = ist.get('olumlu', 0) or 0
    sahip = ist.get('sahip', 0) or 0
    return math.log10(olumlu + 1) * 2 + math.log10(sahip + 1)


def haric_oyunlar(yol=None):
    """data/haric_oyunlar.json'daki appid'ler (oyun olmayan uygulamalar ve yetişkin içerikli oyunlar; istisnalar hariç)."""
    return yetiskin.haric_oyunlar(yol)


def kalibrasyon_nesnesi(t, elle, harita_listesi=None):
    """İşlemci tavanı düzeltilen oyunun kc'yi bilen sürümler için kalibrasyonu (yayindaki "kalibrasyon" alanı):
    {"k", "kc", ["kcAyar"], "guven": {"olcum", "kullanici", "youtube", "elle", ["yuksek"]}, "aralik", ["haritalar": {"harita_id": c}]}.
    kcAyar: işlemci tavanı ayara göre değişen sürümlerin (0.12.2+) kc yerine kullandığı katsayı; öncekiler okumaz.
    Bu sürümler (uygulama Oyun.fromJson, site/fps_motoru) nesne geçerliyse k, guven, aralik ve harita katsayılarını
    buradan alır; eski sürümler alanı tanımaz ve üst düzey (kc'siz kuralla hesaplanmış) değerleri kullanır.
    t: topluluk_kalibrasyon.tavanli_kalibrasyonlar() kaydı; elle: oyunun elle ölçülmüş katsayısı var mı."""
    olcum = t.get('kullanici', 0) + t.get('youtube', 0) + (1 if elle else 0)
    n = {'k': t['k'], 'kc': t['kc'], **({'kcAyar': t['kcAyar']} if 'kcAyar' in t else {}),
         'guven': {'olcum': olcum, 'kullanici': t.get('kullanici', 0), 'youtube': t.get('youtube', 0), 'elle': elle},
         'aralik': kanit.aralik(olcum, elle)}
    if harita_listesi:
        top = t.get('haritalar') or {}
        n['haritalar'] = {h['id']: top.get(h['id'], h.get('c', 1.0)) for h in harita_listesi}
    return n


def parca_listesi():
    """Yayındaki parcalar.json'un tahmin için gereken bölümü, kart düzeltmesi (fk) dahil"""
    gpu, cpu = parca_uret.gpular(), parca_uret.cpular()
    parca_uret.olcum_puani_yaz(cpu)
    parca_uret.fk_ekle(gpu, topluluk_kalibrasyon.karma_oku()['kart'])
    return {'gpu': gpu, 'cpu': cpu, 'eskiAdlar': parca_uret.eski_adlar(gpu, cpu)}


def kanit_ekle(out, olcumler, parcalar):
    """0.10.0+: YouTube'da ölçülmüş FPS'ler (en fazla 12). Üst düzeyde eski sürümler için süzülmüş liste (eski_surum_kanitlari);
    farklıysa tam liste (katılmayanlar "dis" notuyla, data/kalibrasyon_kararlari.json) "kalibrasyon.kanit"te, k / kc'siz
    nesnede de. Kayıtların bütün tahmin alanları yazıldıktan sonra çağrılır: tahmine katılmayıp yayınlanan tahminden uzak
    olan test yazılmaz (kanit.uzaklik_denetimi). parcalar: parca_listesi(). Dönüş: gizlenenler (günlük rapor için)."""
    uzak = kanit.uzaklik_denetimi(out, parcalar)
    gizlenen, idler = [], {o['id']: o for o in out}
    liste = kanit.kanitlar(olcumler, topluluk_kalibrasyon.kararlari_oku(), uzak, gizlenen)
    for o in out:
        tam = liste.get(o['id']) or []
        eski = eski_surum_kanitlari(tam, 'k' in o, (o.get('guven') or {}).get('youtube', 0))
        if eski:
            o['kanit'] = eski
        if tam != eski:
            o.setdefault('kalibrasyon', {})['kanit'] = tam
    return [{'id': k['oyun_id'], 'ad': idler[k['oyun_id']]['ad'], 'video': k['video'], 'bas': k.get('bas') or 0,
             'gpu': k['gpu'], 'ayar': k['ayar'], 'fps': k['fps'], 'tahmin': t}
            for k, t in sorted(gizlenen, key=lambda x: (x[0]['oyun_id'], x[0]['video'], x[0].get('bas') or 0, x[0]['ayar']))]


def eski_surum_kanitlari(tam, k_var, youtube):
    """kc'yi, "kalibrasyon" nesnesini ve "dis" notunu bilmeyen sürümler (0.10.3 ve öncesi) için üst düzey "kanit":
    o sürümler her testi "Benzer sistemde gerçek test" diye notsuz gösterir ve rozeti guven'den okur. Üst düzeyde k
    yoksa boş (o sürümde tahmin ölçümsüz: "ölçüm yok" yanında test görünmesin); varsa yalnız tahmine katılan (dis'siz)
    testler, en fazla guven.youtube kadar ("YouTube testleri: n" ile listelenen test sayısı çelişmesin).
    Tam liste kc'yi bilen sürümler için "kalibrasyon.kanit"e yazılır (main)."""
    if not k_var:
        return []
    return [x for x in tam if 'dis' not in x][:youtube]


def guven_kanit_tutarsizliklari(oyunlar):
    """Güven sayısı ile tahmine katılan kanıt sayısının çeliştiği oyunlar: [(id, ad, guven.youtube, katılan)].
    Uygulama (kc'yi bilen sürümler) guven'i "kalibrasyon.guven"den (yoksa üst düzeyden), test listesini
    "kalibrasyon.kanit"ten (yoksa üst düzeyden) okur ve "dis"siz test sayısının guven.youtube'a (en fazla 12)
    eşit olduğunu varsayar."""
    hatali = []
    for o in oyunlar:
        kal = o.get('kalibrasyon') if isinstance(o.get('kalibrasyon'), dict) else {}
        gv = kal.get('guven') if isinstance(kal.get('guven'), dict) else (o.get('guven') or {})
        youtube = gv.get('youtube', 0) or 0
        liste = kal['kanit'] if 'kanit' in kal else (o.get('kanit') or [])
        katilan = sum(1 for x in liste if 'dis' not in x)
        if katilan != min(youtube, kanit.EN_FAZLA_KANIT):
            hatali.append((o.get('id'), o.get('ad'), youtube, katilan))
    return hatali


def temel_katsayilari(out, temeller):
    """Sürüm satırları ({sürüm id: ana oyun id}, data/elle_oyunlar.json "temel"): ana oyunun ölçümle bulunan
    katsayıları (k ve kc; uygulamanın okuduğu gibi: geçerli "kalibrasyon" nesnesi, yoksa üst düzey k) sürümün
    elle yazılan farkının ("ek") üstüne uygulanır. Sürüme k / kc alanı olarak değil "ek" olarak yazılır:
        ek.tum <- ek.tum x kc   (motor tum'u hem ekran kartı FPS'ine hem işlemci tavanına uygular)
        ek.gpu <- ek.gpu x k / kc
    Motorda sonuç, sürümün ana oyunun k ve kc'sini taşımasıyla aynı (ekran kartı x k x ek, işlemci tavanı x kc x ek);
    ama ana oyunun ölçüm sayısı taşınmaz (kendi ölçümü yoksa rozet "tahmini") ve eski uygulama sürümleri de "ek"i okur.
    Sürümün kendi k / kc'si varsa (Minecraft + Shader, 22.12.2026) o da bu "ek"in üstüne hesaplanmıştır
    (topluluk_kalibrasyon.surumleri_kur): "ek" yine ana oyunla birleştirilir.
    Ana oyunun kc'si varsa onun k / kc'si de aynı biçimde "ek"e taşınır ("kalibrasyon" k = kc = 1, üst düzey k varsa
    1 olur): FPS'i değişmez, ama kc'yi okumayan 0.10.3 ve öncesi de aynı FPS'i görür; yoksa orada ana oyun işlemci
    tavanında kalıp shader'lı sürümünün altına düşerdi. "ek" bütün sürümlerin okuduğu tek sayıdır: ana oyunun kcAyar'ı
    ona sığmaz, yazılmaz (kalsaydı tavan iki kez çarpılırdı); bu ailede tavan kc ve ayarın çarpanıyla çarpılır."""
    idler = {o['id']: o for o in out}
    analar = {}
    for surum, temel in temeller.items():
        o, t = idler.get(surum), idler.get(temel)
        if o is None or t is None:
            continue
        kal = t.get('kalibrasyon') if isinstance(t.get('kalibrasyon'), dict) else {}
        k_kal, kc_kal = kal.get('k'), kal.get('kc')
        gecerli = (isinstance(k_kal, (int, float)) and k_kal > 0 and isinstance(kc_kal, (int, float))
                   and 1 <= kc_kal <= 10)
        k = float(k_kal) if gecerli else float(t.get('k') or 1.0)
        kc = float(kc_kal) if gecerli else 1.0
        yeni = topluluk_kalibrasyon.temel_eki(o.get('ek'), k, kc)
        if yeni:
            o['ek'] = yeni
        else:
            o.pop('ek', None)
        if gecerli:
            analar[temel] = (k, kc)
    for temel, (k, kc) in analar.items():
        t = idler[temel]
        if 'k' in t:
            t['k'] = 1.0
        t['kalibrasyon'] = {**{a: v for a, v in t['kalibrasyon'].items() if a != 'kcAyar'}, 'k': 1.0, 'kc': 1.0}
        ek = topluluk_kalibrasyon.temel_eki(t.pop('ek', None), k, kc)
        if ek:
            t['ek'] = ek


# min.dahili: geliştiricinin minimumda ayrı kartın yanında adını yazdığı dahili grafik
DAHILI_PAY = 0.8                   # o grafiğin puanının bu kadarı yeter (aynı seviyedeki komşu modeller de sayılsın)
DAHILI_ARALIK = (1.3, 5)           # min.gpu bu grafiğin puanının 1,3 katından çok, en fazla 5 katı olmalı
DAHILI_ENGEL = re.compile(r'720|does not run|not support', re.I)   # yalnız 720p için yazılmış ya da desteklenmiyor


def dahili_ekle(out):
    """30.12.2026+: isteğe bağlı min.dahili. "GTX 660 ya da Intel HD 630" yazan oyunda min.gpu yalnız GTX 660'tır
    (parcalar.gereksinim_cozumle); burada yazan dahili grafiğin puanı x DAHILI_PAY durur. Motor (uygulama 0.12.2+), kartı
    buna yeten bilgisayara da Düşük'te 30 FPS tabanı uygular (fps_motoru.dahili_yeter). Yalnız kaynağı "gereksinim" olan,
    "ek"i olmayan oyuna; hafif_ekle'den önce çağrılır (onun yazdığı "ek" engel değildir). Eski sürümler okumaz."""
    for o in out:
        metin, gpu = (o.get('minYazi') or {}).get('ekran_karti') or '', (o.get('min') or {}).get('gpu')
        if not gpu or o.get('ek') or kanit.F.kaynak(o) != 'gereksinim' or DAHILI_ENGEL.search(metin):
            continue
        puan = P.dahili_grafik(metin)
        if puan and DAHILI_ARALIK[0] * puan < gpu <= DAHILI_ARALIK[1] * puan:
            o['min']['dahili'] = round(puan * DAHILI_PAY, 1)


# İki boyutlu ve hafif oyun: HAFIF_ETIKETLER'den en az biri var, AGIR_ETIKETLER'den hiçbiri yok (yayındaki "etiket")
HAFIF_ETIKETLER = {'metroidvania', 'pixel_graphics', '2d_platformer', 'side_scroller', 'card_game', 'deckbuilding',
                   'roguelike_deckbuilder', 'hand_drawn', 'board_game', 'idler', 'visual_novel', 'bullet_hell'}
AGIR_ETIKETLER = {'first_person', 'third_person', 'third_person_shooter', 'fps', '3d_platformer', 'realistic', 'vr',
                  'automobile_sim', 'flight', 'racing', 'driving', 'open_world_survival_craft', 'immersive_sim',
                  'walking_simulator', 'massively_multiplayer', 'mmorpg', 'voxel', 'cinematic', 'space',
                  'character_action_game', 'spectacle_fighter', '2d_fighter', 'fighting'}
HAFIF_MIN_GPU = 20      # minimum ekran kartı puanı bunun üstündeyse oyun hafif sayılmaz
# Etiketleri uyan ama üç boyutlu olan ölçümsüz oyunlar (elle bakıldı, 30.12.2026): çarpan almaz
HAFIF_DISI = {
    1971650,   # OCTOPATH TRAVELER II
    2066020,   # Soulstone Survivors
    769950,    # Panzer Strategy
    35720,     # Trine 2: Complete Story
    35700,     # Trine Enchanted Edition
    423230,    # Furi
    314660,    # Oddworld: New 'n' Tasty
    250320,    # The Wolf Among Us
    557340,    # My Friend Pedro
    1046930,   # Dota Underlords
    489520,    # Minion Masters
    880940,    # Pummel Party
    1455840,   # Dorfromantik
    1258080,   # Shop Titans
}


def hafif_ekle(out, surumlu=()):
    """30.12.2026+: ölçümsüz iki boyutlu ve hafif oyunlara "ek": {"gpu": 1.6} (topluluk_kalibrasyon.HAFIF_EK). Geliştiriciler bu
    oyunlara gerçek ihtiyacın çok üstünde kart yazıyor (Dead Cells, GT 1030, Yüksek: ölçülen 307, tahmin 55; Hollow Knight,
    Vega 8, Orta: 45'e karşı 36). Yalnız kaynağı "gereksinim" olan (k, kc, karma yok), elle yazılmış "ek"i olmayan oyuna;
    HAFIF_DISI ve surumlu (Minecraft ailesi) almaz. Her üretimde yeniden yazılır: oyun ölçülünce kendiliğinden kalkar."""
    for o in out:
        etiket, gpu = set(o.get('etiket') or ()), (o.get('min') or {}).get('gpu')
        if (kanit.F.kaynak(o) == 'gereksinim' and not o.get('ek') and o['id'] not in surumlu and o['id'] not in HAFIF_DISI
                and etiket & HAFIF_ETIKETLER and not etiket & AGIR_ETIKETLER and (gpu is None or gpu <= HAFIF_MIN_GPU)):
            o['ek'] = dict(topluluk_kalibrasyon.HAFIF_EK)


def karma_ekle(out, karma, olcutler):
    """25.12.2026+: isteğe bağlı "karma": {"k", "ayar", "yuksek"} (motor/karma_model.py; data/karma_katsayilari.json
    "oyun"). Yalnız k'si ya da kc'si olan ve sürüm farkı ("ek") olmayan oyuna; gereksinim çarpanı (data/gereksinim_duzeltme.json,
    aynı alan) engel değildir. Eski sürümler okumaz: k, kc, guven ve aralik aynen kalır. "yuksek": bugünkü kural, karma
    modelin geri test hatasıyla."""
    carpanlar = topluluk_kalibrasyon.gereksinim_duzeltmeleri()
    for o in out:
        kal = o.get('kalibrasyon') or {}
        m = karma.get(str(o['id']))
        if not m or (o.get('ek') and o['id'] not in carpanlar) or not ('k' in o or 'kc' in kal):
            continue
        gv = kal.get('guven') or o.get('guven') or {}
        o['karma'] = {'k': m['k'], 'ayar': dict(m['ayar']),
                      'yuksek': kanit.yuksek_guven(gv.get('olcum'), olcutler.get(str(o['id'])), 'karma_hata')}


def main(cikti=None):
    d = json.load(open(os.path.join(KOK, 'data', 'oyunlar.json'), encoding='utf-8'))
    # Ek kaynaklar: SteamSpy listesinde görünmeyen Steam oyunları ve Steam dışı oyunlar (elle girilmiş,
    # resmi destek sayfalarından). Steam dışı oyunların numarası eksi sayıdır.
    gorulen = {g['appid'] for g in d}
    # gunluk_oyunlar.json: GitHub'daki günlük işin (arac/gunluk.py) bulduğu yeni Steam oyunları
    for ek_dosya in ('ek_steam_oyunlari.json', 'gunluk_oyunlar.json', 'elle_oyunlar.json'):
        yol_ek = os.path.join(KOK, 'data', ek_dosya)
        if os.path.exists(yol_ek):
            for g in json.load(open(yol_ek, encoding='utf-8')):
                if g['appid'] not in gorulen:
                    d.append(g)
                    gorulen.add(g['appid'])
    # Oyun olmayan uygulamalar ve yetişkin içerikli oyunlar (data/haric_oyunlar.json) yayına girmez
    haric, istisna = haric_oyunlar(), yetiskin.istisnalar()
    d = [g for g in d if g['appid'] not in haric]
    # Gerçek ölçümlerden türetilmiş oyun katsayıları (kalibrasyon/oyun_katsayi.py)
    kat_yol = os.path.join(KOK, 'data', 'oyun_katsayilari.json')
    katsayi = json.load(open(kat_yol)) if os.path.exists(kat_yol) else {}
    # Kullanıcı FPS bildirimlerinden gelen katsayılar (motor/topluluk_kalibrasyon.py) elle ölçülmüşlerin yerine geçer
    elle_olculen = set(katsayi)            # laptopta elle ölçülmüş oyunlar (topluluk eklenmeden önce)
    # k, guven, aralik ve harita katsayıları kc'yi okumayan sürümlerin (0.10.3 ve öncesi) anlamıyla: işlemci tavanı
    # düzeltilen (kc'li) oyunda kc'siz kuralın sonucu. Bu oyunların yeni değerleri (kc dahil) yalnız kc'yi bilen
    # sürümlerin okuduğu "kalibrasyon" nesnesine yazılır (kalibrasyon_nesnesi).
    katsayi.update(topluluk_kalibrasyon.katsayilar())
    tavanli = topluluk_kalibrasyon.tavanli_kalibrasyonlar()
    guven = topluluk_kalibrasyon.guven_bilgisi()
    # Harita bazlı FPS (ör. CS2): data/haritalar.json + kullanıcı bildirimlerinden düzeltilen katsayılar
    har_yol = os.path.join(KOK, 'data', 'haritalar.json')
    harita_listesi = json.load(open(har_yol, encoding='utf-8')) if os.path.exists(har_yol) else {}
    harita_topluluk = topluluk_kalibrasyon.harita_katsayilari()
    # Resmi DLSS 5 desteği olan oyunlar (data/dlss5.json)
    d5_yol = os.path.join(KOK, 'data', 'dlss5.json')
    dlss5_oyunlar = set(json.load(open(d5_yol, encoding='utf-8')).get('oyunlar', [])) if os.path.exists(d5_yol) else set()
    # Oyun içi kesin FPS kilidi: önce PCGamingWiki önbelleği, üzerine elle girilen data/fps_kilidi.json (her zaman kazanır)
    # ("haric"teki ayarlardan / ini ile açılabilen oyunlar hiç kilit almaz)
    fps_kilitleri = pcgw.etkin_kilitler()
    ist_yol = os.path.join(KOK, 'data', 'istatistik.json')
    ist = json.load(open(ist_yol, encoding='utf-8')) if os.path.exists(ist_yol) else {}
    # Oyun başına görüntü ölçekleme desteği (motor/olcekleme_eslestir.py üretir): {"appid": ["dlss", "fsr", "xess"]}
    # Açılmayan ya da eksik kapak adreslerinin düzeltilmiş hali (motor/kapak_duzelt.py)
    kapak_duzelt_adresleri = kapak_duzelt.adresler()
    olc_yol = os.path.join(KOK, 'data', 'olcekleme', 'destek.json')
    olc_destek = json.load(open(olc_yol, encoding='utf-8')) if os.path.exists(olc_yol) else {}
    carpanlar = topluluk_kalibrasyon.gereksinim_duzeltmeleri()
    # 0.10.0+: YouTube ölçümlerinden kanıt listesi ve %1 low oranı, Steam inceleme oranı ve oyun modları
    yt_olcumler = kanit.olcumleri_oku()
    low_oyun, low_genel = kanit.low_oranlari(yt_olcumler, kanit.low_incelemeler())
    steam_bilgi = steam_ek.bilgiler()
    # Steam kullanıcı etiketleri (benzer oyun önerileri; motor/steam_etiket.py, data/steam_etiket.json)
    steam_etiketleri = steam_etiket.etiketler()
    # 0.10.5+: rekabetçi oyunlar (akıllı hedef 144 FPS; motor/rekabetci.py, data/rekabetci.json)
    tum_etiket_anahtarlari = steam_etiket.tum_anahtarlar()
    rekabet_listesi = R.oku()
    # Gerçek dikey kapak adresi, yalnız varsayılan library_600x900.jpg adresinden farklıysa (motor/steam_dikey.py)
    dikey_adresler = steam_dikey.adresler()
    # Elle doğrulanmış çıkış tarihleri (data/cikis_duzeltme.json) Steam'dekini ezer
    elle_cikis = elle_cikislar()

    out = []
    # Gereksinimlerde tanınmayan ya da formülle tahmin edilen parçalar ve hiç okunamayan gereksinimler (günlük rapor)
    parca_olay = {}   # (tür, durum, ad) -> {"sayi": n, "oyunlar": [...], "yeni": bool}
    okunamayan = []
    temeller = {}   # sürüm satırı -> ana oyun (data/elle_oyunlar.json "temel")
    for i, g in enumerate(d):
        if not yayinlanir(g, istisna):   # Play Store içerik politikası: yetişkin içerikli oyunlar listelenmez
            continue
        mn_a = alanlari_ayir(g['gereksinim']['minimum']['ham'])
        on_a = alanlari_ayir(g['gereksinim']['onerilen']['ham'])
        P.OLAYLAR.clear()
        mn_c = P.gereksinim_cozumle(mn_a) if mn_a else None
        on_c = P.gereksinim_cozumle(on_a) if on_a else None
        mn = paketle(mn_c)
        on = paketle(on_c)
        yeni_oyun = g.get('kaynak') == 'gunluk'
        for olay in set(P.OLAYLAR):
            k = parca_olay.setdefault(olay, {'sayi': 0, 'oyunlar': [], 'yeni': False})
            k['sayi'] += 1
            k['yeni'] = k['yeni'] or yeni_oyun
            if len(k['oyunlar']) < 5:
                k['oyunlar'].append(g['ad'])
        for etiket, alanlar, c in (('minimum', mn_a, mn_c), ('önerilen', on_a, on_c)):
            if not alanlar:
                continue
            for alan, anahtar in (('ekran_karti', 'gpu'), ('islemci', 'cpu')):
                if (alanlar.get(alan) or '').strip() and (c is None or c.get(anahtar) is None):
                    okunamayan.append({'oyun': g['ad'], 'id': g['appid'], 'yeni': yeni_oyun, 'gereksinim': etiket,
                                       'alan': anahtar, 'metin': alanlar[alan][:200]})
        if mn is None and mn_a:
            mn = {'ram': P.ram_bul(mn_a.get('ram', '') or '')}
        on = celiskiyi_duzelt(mn, on)
        pop = populerlik_puani(ist.get(str(g['appid'])))
        if pop is None:
            pop = g.get('pop')
        out.append({
            # Görünen ad: ™ ® © ve fazla boşluk yok (ham ad data/'da kalır; eşleştirmeler onu kullanır)
            'id': g['appid'], 'ad': gorunen_ad.temizle(g['ad']), 'ucretsiz': g['ucretsiz'],
            '_pop': pop if pop is not None else -1, '_steamSira': i,
            # "Bağımsız" (Indie) çoğu oyunda var, o yüzden sadece başka türü olmayan oyunlarda yazılır
            'tur': [TR[t] for t in g['turler'] if t in TR and t != 'Indie'][:2]
                   or (['Bağımsız'] if 'Indie' in g['turler'] else ['Oyun']),
            'min': mn or {}, 'oner': on,
            'minYazi': {k: mn_a.get(k) for k in ('islemci', 'ekran_karti', 'ram')},
            'onerYazi': {k: on_a.get(k) for k in ('islemci', 'ekran_karti', 'ram')} if on_a else None,
            'kapakUrl': kapak_duzelt_adresleri.get(str(g['appid'])) or g.get('kapak'),
            'takma': takma_adlar(g, gorunen_ad.temizle(g['ad'])),
        })
        if str(g['appid']) in katsayi:
            out[-1]['k'] = katsayi[str(g['appid'])]
        if g.get('ek'):   # elle eklenen sürüm farkı katsayısı (tahmin; ölçüm değil): {"gpu": x, "tum": y}
            out[-1]['ek'] = g['ek']
        elif g['appid'] in carpanlar:   # yanıltıcı gereksinim: k / kc bu çarpanın üstüne hesaplandı
            out[-1]['ek'] = carpanlar[g['appid']]
        if g.get('temel') is not None:   # sürüm satırı: ana oyunun katsayıları "ek"e eklenir (temel_katsayilari)
            temeller[g['appid']] = g['temel']
        if g.get('not'):  # oyun sayfasında gösterilecek bilgi notu
            out[-1]['not'] = g['not']
        if g.get('notlar'):  # notun diğer dillerdeki hali: {"en": "...", "es": "...", ...} (0.8.0+)
            out[-1]['notlar'] = g['notlar']
        # 0.9.0+: güven rozeti. "olcum": tahmini düzelten gerçek ölçüm sayısı (kullanıcı cihazı + YouTube + elle)
        gv = guven.get(str(g['appid']), {})
        olcum = gv.get('kullanici', 0) + gv.get('youtube', 0) + (1 if str(g['appid']) in elle_olculen else 0)
        if olcum:
            out[-1]['guven'] = {'olcum': olcum, 'kullanici': gv.get('kullanici', 0),
                                'youtube': gv.get('youtube', 0), 'elle': str(g['appid']) in elle_olculen}
        # 0.10.0+: FPS aralığı (tahmin ± oran) ve %1 low / ortalama FPS oranı; her oyunda
        out[-1]['aralik'] = kanit.aralik(olcum, str(g['appid']) in elle_olculen)
        out[-1]['lowOran'] = low_oyun.get(g['appid'], low_genel)
        if g['appid'] > 0 and str(g['appid']) in steam_bilgi:   # 0.10.0+: Steam olumlu oranı ve oyun modları
            out[-1]['steam'] = steam_bilgi[str(g['appid'])]
        # Etiketler: elle yazılan (Steam dışı oyunlar, data/elle_oyunlar.json "etiket") her zaman kazanır
        etk = steam_etiket.secilen(g['etiket']) if g.get('etiket') else steam_etiketleri.get(str(g['appid']))
        if etk:
            out[-1]['etiket'] = etk
        if R.rekabetci_mi(g['appid'], set(etk or ()) | tum_etiket_anahtarlari.get(str(g['appid']), set()),
                          rekabet_listesi):
            out[-1]['rekabetci'] = True   # 0.10.5+: isteğe bağlı; eski sürümler okumaz
        if dikey_adresler.get(str(g['appid'])):
            out[-1]['dikey'] = dikey_adresler[str(g['appid'])]
        elif g['appid'] < 0 and str(out[-1].get('kapakUrl') or '').startswith(steam_dikey.IGDB_KAPAK):
            # Steam dışı oyun: varsayılan Steam adresi yok; kapağı zaten IGDB'nin dikey kapağı (igdb_kapak.py)
            out[-1]['dikey'] = out[-1]['kapakUrl']
        dep = depolama_bilgisi(g['gereksinim'])
        if dep:   # 0.9.0+: {"gb": 70, "ssd": "gerekli" | "onerilen"} — oyun sayfasında "SSD gerekli" etiketi
            out[-1]['depolama'] = dep
        if g['appid'] in dlss5_oyunlar:
            out[-1]['dlss5'] = True   # 0.9.0+: oyunda ayrı "DLSS 5" seçeneği gösterilir
        kilit = fps_kilitleri.get(str(g['appid']))
        if isinstance(kilit, int) and not isinstance(kilit, bool) and kilit > 0:
            out[-1]['fpsKilidi'] = kilit
        hl = harita_listesi.get(str(g['appid']))
        if isinstance(hl, list) and hl:  # [{"id": "mirage", "ad": "Mirage", "c": 1.06}, ...] (0.9.0+)
            top = harita_topluluk.get(str(g['appid']), {})
            out[-1]['haritalar'] = [{'id': h['id'], 'ad': h['ad'], 'c': top.get(h['id'], h.get('c', 1.0))}
                                    for h in hl]
        if str(g['appid']) in tavanli:   # 14.12.2026+: isteğe bağlı, eski sürümler okumaz (SEMA değişmez)
            out[-1]['kalibrasyon'] = kalibrasyon_nesnesi(tavanli[str(g['appid'])], str(g['appid']) in elle_olculen,
                                                         hl if isinstance(hl, list) else None)
        if olc_destek.get(str(g['appid'])):
            out[-1]['olc'] = olc_destek[str(g['appid'])]
        cikis = cikis_sec(g, elle_cikis)
        if cikis:  # "Yeni çıkanlar" bölümü için (2026-11-04 biçiminde)
            out[-1]['cikis'] = cikis

    temel_katsayilari(out, temeller)

    # 22.12.2026+: "Güven: Yüksek" kararı, yeni sürümün okuduğu guven sözlüğünde isteğe bağlı "yuksek": true
    # Sürümlü oyun ailesi (Minecraft ve sürümleri) almaz: FPS sürüme, moda ve shader paketine göre çok değişir
    olcutler = kanit.guven_olcutleri()
    surumlu = set(temeller) | set(temeller.values())
    for o in out:
        if o['id'] in surumlu:
            continue
        gv = (o.get('kalibrasyon') or {}).get('guven') or o.get('guven')
        if gv and kanit.yuksek_guven(gv['olcum'], olcutler.get(str(o['id']))):
            gv['yuksek'] = True
    karma_ekle(out, topluluk_kalibrasyon.karma_oku()['oyun'], olcutler)
    dahili_ekle(out)           # aşağıdaki ikisinden önce: yalnız onların yazdığı "ek" engel değil
    parcalar = parca_listesi()
    yazili = yazili_inceleme.oyunlara_ekle(out, parcalar, surumlu)   # hafif_ekle'den önce: ölçüm genel çarpandan iyidir
    hafif_ekle(out, surumlu)   # karmadan sonra: yalnız hiç ölçümü olmayan oyuna
    gizlenen_kanit = kanit_ekle(out, yt_olcumler, parcalar)
    acilmama.oyunlara_ekle(out)   # isteğe bağlı "kartSarti" ve "islemciSarti" (uygulama 0.12.3+)

    # Popülerlik sırası: istatistik varsa ona göre, yoksa Steam'den gelen sıraya göre
    if ist:
        out.sort(key=lambda o: (-o['_pop'], o['_steamSira']))
    out = elle_once_al(out)
    for sira, o in enumerate(out):
        o['sira'] = sira
        del o['_pop'], o['_steamSira']

    # Koruma: güven sayısı ile tahmine katılan test sayısı çelişirse liste yazılmaz (eski liste yayında kalır)
    tutarsiz = guven_kanit_tutarsizliklari(out)
    if tutarsiz:
        print('UYARI: güven sayısı ile tahmine katılan test sayısı çelişiyor, oyunlar.json / surum.json YAZILMADI: '
              + ', '.join(f'{ad} ({i}): guven.youtube {g}, katılan test {n}' for i, ad, g, n in tutarsiz))
    else:
        klasor = cikti or os.path.join(KOK, 'flutter', 'assets', 'data')
        os.makedirs(klasor, exist_ok=True)
        yol = os.path.join(klasor, 'oyunlar.json')
        yeni = json.dumps(out, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        with open(yol, 'wb') as f:
            f.write(yeni)
        # Parça listesi (motor/parca_uret.py aynı klasöre yazar) de sürüme dahil: biri değişince sürüm büyür
        parca_yol = os.path.join(klasor, 'parcalar.json')
        parca = open(parca_yol, 'rb').read() if os.path.exists(parca_yol) else b''
        ozet = hashlib.sha256(yeni + b'\n' + parca).hexdigest()
        surum_yol = os.path.join(klasor, 'surum.json')
        try:
            eski = json.load(open(surum_yol, encoding='utf-8'))
        except (OSError, ValueError):
            eski = {}
        if eski.get('sha256') != ozet:
            # Uygulama bu dosyaya bakıp yeni liste olup olmadığını anlar. surum: YYYYAAGGSS (UTC)
            simdi = datetime.datetime.now(datetime.timezone.utc)
            # Aynı saat içinde ikinci kez değişirse de sürüm büyüsün (uygulama sadece büyük sürümü indirir)
            surum = {'surum': max(int(simdi.strftime('%Y%m%d%H')), eski.get('surum', 0) + 1), 'sema': VERI_SEMASI,
                     'sayi': len(out), 'tarih': simdi.date().isoformat(), 'sha256': ozet}
            if parca:
                p = json.loads(parca)
                surum['parcaSayi'] = len(p['gpu']) + len(p['cpu'])
            with open(surum_yol, 'w', encoding='utf-8') as f:
                json.dump(surum, f, ensure_ascii=False, indent=1)
            print(f"Yeni liste yazıldı, sürüm {surum['surum']}")
        else:
            print('Liste değişmedi, sürüm aynı kaldı')
    # data/yeni_parcalar.json'daki "yoksay" listesi: incelenip bilerek eklenmeyen adlar (çok eski kartlar, yazım hataları)
    yp_yol = os.path.join(KOK, 'data', 'yeni_parcalar.json')
    yoksay = set(json.load(open(yp_yol, encoding='utf-8')).get('yoksay', [])) if os.path.exists(yp_yol) else set()
    rapor = {
        'aciklama': 'Günlük işin ürettiği rapor. "parcalar": gereksinimlerde geçip listemizde olmayan (taninmadi) ya da '
                    'formülle puanlanan (tahmin) parçalar; "yeni": günlük işin eklediği bir oyunda geçiyor. '
                    '"okunamayan": günlük işin eklediği oyunlarda ekran kartı / işlemci satırı okunamayanlar.',
        'parcalar': sorted(
            ({'tur': t, 'durum': du, 'ad': a, **v} for (t, du, a), v in parca_olay.items() if a not in yoksay),
            key=lambda x: (not x['yeni'], x['durum'] != 'taninmadi', -x['sayi'], x['ad'])),
        'okunamayan': [x for x in okunamayan if x['yeni']],
        'okunamayan_toplam': len(okunamayan),
        'guven_tutarsiz': [{'id': i, 'ad': ad, 'guven': g, 'katilan': n} for i, ad, g, n in tutarsiz],
        'gizlenen_kanit': gizlenen_kanit,
    }
    gpu_yok = sum(1 for o in out if not (o['min'] or {}).get('gpu') and not (o['oner'] or {}).get('gpu'))
    olc_var = sum(1 for o in out if o.get('olc'))
    print(f"{len(out)} oyun yazıldı | ekran kartı bilgisi olmayan: {gpu_yok} | popülerlik verisi: {'var' if ist else 'yok'}"
          f" | ölçekleme desteği bilinen: {olc_var} | yazılı incelemeyle düzeltilen: {sum(1 for o, *_ in yazili if 'ek' in o)}")
    taninmayan = [x for x in rapor['parcalar'] if x['durum'] == 'taninmadi']
    print(f"Tanınmayan parça adı: {len(taninmayan)} | okunamayan gereksinim: {len(okunamayan)}")
    return rapor


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description='Uygulamanın oyun listesini üretir')
    ap.add_argument('--cikti', help='oyunlar.json ve surum.json bu klasöre yazılır (varsayılan: flutter/assets/data)')
    main(ap.parse_args().cikti)
