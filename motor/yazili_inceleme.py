"""
Kaldırır Mı? - Yazılı incelemelerden oyun çarpanı (0.12.3, 01.01.2027)
----------------------------------------------------------------------
YouTube testi olmayan oyunun tahmini yalnız sistem gereksinimine dayanır; 30 oyunda donanım sitelerinin ölçümüne göre
ortalama hata %34, Alien: Isolation, Cities: Skylines II, DiRT Rally ve Ryse'da yaklaşık 2 kattı. data/yazili_incelemeler.json
(elle yazılır, hiçbir betik değiştirmez) bu ölçümleri taşır; burada zayıf ağırlıkla tek bir ekran kartı çarpanına çevrilir.

Kural
  * Yalnız kalibrasyonu (k, kc, karma) ve elle yazılmış "ek"i olmayan oyuna. Her üretimde yeniden hesaplanır: oyun gerçek test
    kazanınca çarpan kendiliğinden kalkar. Tek istisna: data/gereksinim_duzeltme.json kaydında "yazili": true olan oyun
    (Cities: Skylines II). Çarpan o kaydın "ek"inin ÜSTÜNE hesaplanır (işlemci tavanı düzeltilmiş tahminle) ve yayına tek
    "ek" çıkar: {"gpu": kaydınki x çarpan, "tum": kaydınki, "yazili": true}. Çarpan kalkınca kaydın "ek"i durur.
  * En az EN_AZ_KART farklı (listede tanınan) kart gerekir.
  * Her satırda ln(tahmin / gerçek); kaynak içinde ortanca, sonra kaynakların ortalaması. f, bu ortalamayı sıfırlayan
    çarpandır ve motorun kendisiyle aranır (işlemci tavanı, VRAM, FPS kilidi ve 30 FPS tabanı hesapta). Ortalama hiçbir f ile
    sıfırlanmıyorsa (ölçümü işlemci tavanı ya da taban belirliyor) çarpan yazılmaz.
  * Uygulanan: f^w, SINIR içinde. w tek kaynakta 0,6, iki ve üstünde 0,8: kaynaklar farklı sahne ölçüyor (Shadow of War:
    PurePC 1,41, Notebookcheck 0,88); bir kaynakla ötekini tahmin ederken en iyi ağırlık 0,7 çıktı.
Deneme (kartı dışarıda bırakma, w karşılaştırması): arac/yazili_deneme.py

Yayındaki alan: "ek": {"gpu": çarpan, "yazili": true}. Neden k ya da karma değil: ikisi de (0.12.2 dahil bütün sürümlerde)
oyunu "ölçümle ayarlandı" yapar, aralığı ±%40'tan ±%25'e indirir, güveni Düşük'ten Orta'ya çıkarır ve 30 FPS tabanını
kaldırır. "ek" bunların hiçbirini değiştirmez ve 0.7.0'dan beri okunur. Bedeli: motor "ek"li oyunda kart düzeltmesini (fk)
uygulamaz (Oyun.fkUygulanir). Bu yüzden f de fk'siz aranır ve ETKISIZ'den küçük düzeltme hiç yazılmaz: o oyunda fk'nin
kapanması, çarpanın kazandırdığından çok kaybettirir.
"yazili" işaretini uygulama okumaz; topluluk_kalibrasyon.surum_farklari onunla bu "ek"i hesaptan ayıklar. Böylece satırlar
k / kc / karma / fk / genel ayar çarpanları / kanal doğrulaması hesaplarının hiçbirine girmez (lowOran'a da).
"""
import json
import math
import os
import statistics
import sys

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSYA = os.path.join(KOK, "data", "yazili_incelemeler.json")
sys.path.insert(0, os.path.join(KOK, "site"))
import fps_motoru as F  # noqa: E402  (uygulamadaki tahminin aynısı)
import topluluk_kalibrasyon  # noqa: E402

EN_AZ_KART = 2
AGIRLIK_TEK, AGIRLIK_COK = 0.6, 0.8     # tek kaynak / iki ve üstü kaynak
SINIR = (0.40, 2.50)                    # uygulanan çarpan
ARAMA = (0.05, 20.0)                    # f'nin arandığı aralık
ETKISIZ = 0.02                          # 1'e bu kadar yakın çarpan yazılmaz
RAM = 16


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


def olcumlere_cevir(satirlar, parcalar):
    """Satırlar -> [{"kaynak", "kart", "pc", "ayar", "coz", "fps"}]; kartı ya da işlemcisi listede olmayan satır girmez.
    parcalar: parcalar.json içeriği. Bilgisayar fk'siz kurulur ("ek"li oyunda motor da uygulamaz)."""
    eski = parcalar.get("eskiAdlar") or {}
    gpu, cpu = ({p["ad"]: p for p in parcalar[a]} for a in ("gpu", "cpu"))
    sonuc = []
    for s in satirlar:
        cpu_ad = s.get("cpu") or s["cpuVarsayilan"]
        g, c = gpu.get(eski.get(s["gpu"], s["gpu"])), cpu.get(eski.get(cpu_ad, cpu_ad))
        if g and c:
            pc = {**F.pc_olustur(g, c, RAM, s.get("watt")), "fk": 1.0}
            sonuc.append({"kaynak": s["kaynak"], "kart": g["ad"], "pc": pc, "ayar": s["ayar"], "coz": s["coz"], "fps": s["fps"]})
    return sonuc


def ortalama_fark(o, olcumler):
    """ln(tahmin / gerçek): kaynak içinde ortanca, sonra kaynakların ortalaması"""
    kaynak = {}
    for x in olcumler:
        t = F.tahmin(o, x["pc"], x["ayar"], x["coz"])[0]
        kaynak.setdefault(x["kaynak"], []).append(math.log(t / x["fps"]))
    return statistics.mean(statistics.median(v) for v in kaynak.values())


def sifirlayan(o, olcumler):
    """ortalama_fark'ı sıfırlayan, 1'e en yakın ekran kartı çarpanı f; ARAMA içinde yoksa None (ikili arama). Oyunun
    "ek"i varsa f onun üstünedir."""
    temel = o.get("ek") or {}

    def fark(ln_f):
        return ortalama_fark({**o, "ek": {**temel, "gpu": temel.get("gpu", 1.0) * math.exp(ln_f)}}, olcumler)
    ilk = fark(0.0)
    if ilk == 0:
        return 1.0
    yakin, uzak = 0.0, math.log(ARAMA[0] if ilk > 0 else ARAMA[1])
    if fark(uzak) * ilk > 0:
        return None
    for _ in range(40):
        orta = (yakin + uzak) / 2
        if fark(orta) * ilk > 0:
            yakin = orta
        else:
            uzak = orta
    return math.exp(uzak)


def carpan(o, olcumler, agirlik=None):
    """(f, uygulanan çarpan) ya da None. Kart sayısına bakmaz (kural: oyunlara_ekle). agirlik: yalnız deneme için."""
    f = sifirlayan(o, olcumler) if olcumler else None
    if f is None:
        return None
    w = agirlik if agirlik is not None else AGIRLIK_TEK if len({x["kaynak"] for x in olcumler}) == 1 else AGIRLIK_COK
    return f, min(SINIR[1], max(SINIR[0], f ** w))


def ek_alani(uygulanan, temel=None):
    """Yayındaki "ek" ya da None (düzeltme ETKISIZ'den küçük). temel: oyunun gereksinim kaydından gelen "ek"i"""
    temel = temel or {}
    return {**temel, "gpu": round(temel.get("gpu", 1.0) * uygulanan, 3), "yazili": True} if abs(uygulanan - 1) > ETKISIZ else None


def uygun(o, haric=(), temeller=None):
    """Oyun yazılı incelemeyle düzeltilebilir mi: kalibrasyonu ve "ek"i yok, sürümlü aileden (Minecraft) değil. "ek" yalnız
    temeller'deki (None: topluluk_kalibrasyon.yazili_temelleri) kayıtla birebir aynıysa engel değildir."""
    if F.kaynak(o) != "gereksinim" or o["id"] in haric:
        return False
    if not o.get("ek"):
        return True
    return o["ek"] == (topluluk_kalibrasyon.yazili_temelleri() if temeller is None else temeller).get(o["id"])


def oyunlara_ekle(out, parcalar, haric=(), satirlar=None):
    """Uygun oyunlara "ek" yazar (kayıtlar yerinde değişir; başka alana dokunulmaz). satirlar: oku() çıktısı.
    Dönüş: [(oyun, f, uygulanan çarpan)]: çarpanı hesaplanan oyunlar, ETKISIZ yüzünden yazılmayanlar dahil."""
    satirlar = oku() if satirlar is None else satirlar
    temeller = topluluk_kalibrasyon.yazili_temelleri()
    sonuc = []
    for o in out:
        if o["id"] not in satirlar or not uygun(o, haric, temeller):
            continue
        olcumler = olcumlere_cevir(satirlar[o["id"]], parcalar)
        c = carpan(o, olcumler) if len({x["kart"] for x in olcumler}) >= EN_AZ_KART else None
        if c:
            sonuc.append((o, *c))
            ek = ek_alani(c[1], o.get("ek"))
            if ek:
                o["ek"] = ek
    return sonuc
