"""
Kaldırır mı? - Çelişki denetimi (günlük iş çalıştırır: arac/gunluk.py)

Onaylı YouTube testi, KENDİ VİDEOSU ÇIKARILARAK öğrenilen katsayıların tahminiyle (yayındaki karma model, arac/geri_test.py)
karşılaştırılır:
  Tahmini işlemci tavanı sınırlıyor ve test ondan yüksekse karşılaştırma tavansız (ekran kartı) tahminiyle yapılır: tavanın
    düşük olduğunu kanıtlayan tek video, kendi çıkarılınca o tavana göre "çelişiyor" sayılmasın (Rainbow Six Siege).
  ORAN'dan (1,8 kat) fazla ayrılan "otomatik" test -> data/youtube/celiskiler.json. Bu dosyadaki test her yerde "kontrol"
    sayılır (topluluk_kalibrasyon.celiski_isaretle; neden "tahminle çelişiyor"): tahmine ve kanıt listesine girmez.
    YouTube işi durumu olcumler.json'a işler ve testi daha güçlü modelle yeniden okur (youtube_fps.lite_kontrol_yeniden):
    eskisiyle aynı çıkarsa "celiski": "dogrulandi" olur ve bir daha işaretlenmez, farklıysa yeni değer geçer.
    İstisna: oyunun bütün testleri çelişiyor ve en az iki farklı video aynı yöndeyse o yöndeki testler hesapta kalır
    (birbirini destekliyorlar; hepsi çıksa oyun ölçümsüz kalırdı). Oyun düzeltme adayı olarak raporda görünür.
  Aynı oyunda en az iki farklı video tahminden aynı yönde ADAY_ORAN'dan (1,5 kat) fazla ayrılıyorsa oyun yalnız günlük
    rapora "düzeltme adayı" olarak yazılır (bkz. data/gereksinim_duzeltme.json); katsayı kendiliğinden değişmez.
Denetime girmeyenler: Minecraft ailesi (sürüm sayfaları), elle okumalar, onaysız kanal, 1080p dışı, ölçekleme / FG / RT,
işlemcisi bilinmeyen test.

Dosyayı yalnız günlük iş yazar, olcumler.json'u yalnız YouTube işi: iki iş aynı anda çalışınca birbirinin emeğini silmesin.

Kullanım:  python arac/celiski.py      (yalnız listeler, dosya yazmaz)
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geri_test as G  # noqa: E402

TK = G.TK
YOL = os.path.join(os.path.dirname(G.OLCUMLER), TK.CELISKILER)
ORAN = 1.8          # tahminden bu kattan fazla ayrılan test "kontrol"e gider
ADAY_ORAN = 1.5     # iki videosu aynı yönde bu kattan fazla ayrılan oyun düzeltme adayıdır
KUME = 20           # hız: bu kadar video birlikte çıkarılır (hiçbiri ötekiyle aynı oyunu ölçmez)
AYAR_AD = {"dusuk": "Düşük", "orta": "Orta", "yuksek": "Yüksek", "ultra": "Ultra"}
ACIKLAMA = ("Tahminden 1,8 kattan fazla ayrılan onaylı YouTube testleri. Günlük iş her gün baştan yazar (arac/celiski.py), elle "
            "değiştirme. Buradaki test tahmine katılmaz; YouTube işi daha güçlü modelle yeniden okur.")


def video_kumeleri(kayitlar):
    """Birlikte çıkarılacak videolar: en fazla KUME video, ikisi aynı oyunu ölçmez (aynı oyunun öbür videosu tahminin
    dayanağıdır, onunla birlikte çıkmamalı)."""
    oyunlar = {}
    for k in kayitlar:
        oyunlar.setdefault(k["video"], set()).add(k["oyun_id"])
    kumeler = []
    for video, ids in sorted(oyunlar.items()):
        for videolar, dolu in kumeler:
            if len(videolar) < KUME and not dolu & ids:
                break
        else:
            videolar, dolu = set(), set()
            kumeler.append((videolar, dolu))
        videolar.add(video)
        dolu |= ids
    return [v for v, _ in kumeler]


def karsilastirma_tahmini(veri, s, model, carpanlar):
    """Testin karşılaştırılacağı tahmin: yayındaki modelinki. Onu işlemci tavanı sınırlıyor ve test daha yüksekse tavansız
    tahmin; test ikisinin arasındaysa testin kendi değeri (yanlış olan tavandır, test değil)."""
    t = G.satir_tahminleri(veri, s, model, carpanlar)[1]
    if t["sinir"] != "cpu" or s["fps"] <= t["tahmin"]:
        return t["tahmin"]
    return min(s["fps"], G.satir_tahminleri(veri, {**s, "c": {**s["c"], "puan": math.inf}}, model, carpanlar)[1]["tahmin"])


def tahminler(veri):
    """[(ölçüm, kendi videosu olmadan karşılaştırılacağı tahmin)]: kalibrasyona girebilecek bütün testler"""
    aile = set(veri.temel) | set(veri.temel.values())
    kaynak = G.kalibrasyon_kaynagi(veri.olcumler)
    ogrenme, carpanlar = kaynak + G.elle_kaynagi(veri), TK.gereksinim_duzeltmeleri()
    satirlar = {}
    for k in kaynak:
        o = veri.oyun.get(k["oyun_id"])
        g, c = veri.parca(veri.gpu, k["gpu"]), veri.parca(veri.cpu, k["cpu"])
        if o and g and c and k.get("fps") and k["oyun_id"] not in aile:
            satirlar.setdefault(k["video"], []).append((k, {
                "video": k["video"], "oyun_id": k["oyun_id"], "o": o, "g": g, "c": c, "ram": k.get("ram") or 16,
                "ayar": k["ayar"], "coz": 1080, "fps": float(k["fps"])}))
    sonuc = []
    for kume in video_kumeleri([k for liste in satirlar.values() for k, _ in liste]):
        model = G.karma_modeli(veri, [k for k in ogrenme if k["video"] not in kume])
        sonuc += [(k, karsilastirma_tahmini(veri, s, model, carpanlar)) for v in sorted(kume) for k, s in satirlar[v]]
    return sonuc


def denetle(veri):
    """{"celisen": [...], "aday": [{"oyun_id", "ad", "testler": [...]}]}; dosyaya dokunmaz"""
    celisen, yonler, uyumlu = [], {}, set()     # uyumlu: çelişmeyen testi olan oyunlar
    for k, t in tahminler(veri):
        kat = max(t / k["fps"], k["fps"] / t)
        test = {"video": k["video"], "bas": k["bas"], "oyun_id": k["oyun_id"], "ad": veri.oyun[k["oyun_id"]].get("ad", ""),
                "gpu": k["gpu"], "cpu": k["cpu"], "ayar": k["ayar"], "fps": k["fps"], "tahmin": t}
        if kat <= ORAN:
            uyumlu.add(k["oyun_id"])
        elif k["durum"] == "otomatik" and k.get("celiski") != "dogrulandi":
            celisen.append(test)
        if kat > ADAY_ORAN:
            yonler.setdefault((k["oyun_id"], t < k["fps"]), []).append(test)
    korunan = {(a, yon) for (a, yon), liste in yonler.items() if a not in uyumlu and len({x["video"] for x in liste}) >= 2}
    celisen = [x for x in celisen if (x["oyun_id"], x["tahmin"] < x["fps"]) not in korunan]
    sira = lambda x: (x["oyun_id"], x["video"], x["bas"], x["ayar"])   # noqa: E731
    return {"celisen": sorted(celisen, key=sira),
            "aday": [{"oyun_id": a, "ad": liste[0]["ad"], "testler": sorted(liste, key=sira)}
                     for (a, _), liste in sorted(yonler.items()) if len({x["video"] for x in liste}) >= 2]}


def yaz(celisen, yol=YOL):
    with open(yol, "w", encoding="utf-8") as f:
        json.dump({"_aciklama": ACIKLAMA, "kayitlar": celisen}, f, ensure_ascii=False, indent=1)
        f.write("\n")


def gunluk(yol=YOL, oyunlar=None, parcalar=None):
    """Denetler ve celiskiler.json'u yazar. olcumler.json işaretsiz okunur: henüz işlenmemiş çelişki yarın da listede kalsın."""
    with open(G.OLCUMLER, encoding="utf-8") as f:
        sonuc = denetle(G.yayindaki(G.Veri(json.load(f), oyunlar, parcalar)))
    yaz(sonuc["celisen"], yol)
    return sonuc


def test_metni(x):
    return f"{x['gpu']}, {AYAR_AD.get(x['ayar'], x['ayar'])}: test {x['fps']:g}, tahmin {x['tahmin']:g}"


def rapor_satirlari(sonuc):
    """Günlük raporun satırları"""
    if not sonuc["celisen"]:
        satirlar = ["- Çelişki denetimi: tahminle çelişen yeni test yok"]
    else:
        satirlar = [f"- Çelişki denetimi: {len(sonuc['celisen'])} test tahminle çelişiyor, güçlü modelle yeniden okunacak: "
                    + " | ".join(f"{x['ad']}, {test_metni(x)}" for x in sonuc["celisen"])]
    return satirlar + [f"- Düzeltme adayı: {a['ad']} ({a['oyun_id']}), {len({x['video'] for x in a['testler']})} video: "
                       + " | ".join(test_metni(x) for x in a["testler"]) for a in sonuc["aday"]]


if __name__ == "__main__":
    print("\n".join(rapor_satirlari(denetle(G.yayindaki(G.Veri())))))
