"""
Kaldırır Mı? - Büyük yamalardan önce çekilmiş testler bugünkü oyundan farklı mı? (yalnız ölçüm; hiçbir hesabı değiştirmez)

YAMALAR'daki oyunların tahmine katılan otomatik ve onaylı ölçümlerini videonun yayın tarihine göre yamadan önce / sonra diye
ayırır (yama günü "sonra"dır), her grupta ölçülen FPS / tahmin oranının ortancasını karşılaştırır. Tahmin yayındaki
oyunlar.json ve parcalar.json ile, yani iki grubun da katıldığı bugünkü katsayıyla hesaplanır: katsayının kendisi iki grupta
aynı olduğu için farkı değiştirmez. İşlemci tavanındaki ölçümler (karar "cpu" / "kc" ya da tahmini tavan belirleyen) orana
girmez, ayrı sayılır: orada FPS'i kart değil işlemci belirler.

Çıktı: data/rapor/yama_farki.json ve yama_farki.md; oyun başına yalnız toplu sayılar. YouTube kuralı gereği yayın tarihi yalnız
bellekte kalır; video kimliği, başlık, kanal ve yayın tarihi dosyaya da loga da yazılmaz (hata iletisinde adres de yok).

Kullanım: GitHub'da Actions > "Yama farkı" > Run workflow (YT_API_KEY GitHub Secrets'tan gelir). Kota: 50 video başına 1 birim.
"""
import json
import os
import statistics
import sys
import urllib.error

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(KOK, k) for k in ("site", "motor", "arac")]
import fps_motoru as F  # noqa: E402
import kanit  # noqa: E402
import topluluk_kalibrasyon as TK  # noqa: E402
import youtube_fps as YF  # noqa: E402

RAPOR = os.path.join(KOK, "data", "rapor")
# (oyun, yama günü); iki büyük yaması olan oyun iki satırdır, her tarih ayrı karşılaştırılır
YAMALAR = ((1091500, "2023-09-21"),    # Cyberpunk 2077
           (-3, "2025-08-07"),         # Fortnite
           (1938090, "2022-11-16"),    # Call of Duty: Warzone
           (1172470, "2025-03-25"),    # Apex Legends
           (1716740, "2023-11-20"),    # Starfield
           (578080, "2023-09-06"),     # PUBG
           (1643320, "2025-11-17"), (1643320, "2026-08-20"),   # S.T.A.L.K.E.R. 2
           (1285190, "2026-03-24"),    # Borderlands 4
           (2479810, "2025-11-06"),    # Gray Zone Warfare
           (252490, "2026-06-04"),     # Rust
           (-4, "2026-12-08"))         # Minecraft Java


def yayin_tarihleri(idler, yt):
    """{video: "YYYY-AA-GG"} (yalnız bellekte; 50'lik gruplar). Silinmiş video yer almaz; yarısından azı gelirse
    RuntimeError (eski_surum_isaretle'deki gibi)."""
    idler, tarih = sorted(set(idler)), {}
    for i in range(0, len(idler), 50):
        for v in yt.detaylar(idler[i:i + 50]):
            if v["snippet"].get("publishedAt"):
                tarih[v["id"]] = v["snippet"]["publishedAt"][:10]
    if 2 * len(tarih) < len(idler):
        raise RuntimeError("videoların çoğunun bilgisi alınamadı")
    return tarih


def oranlar(olcumler, kararlar, oyunlar, parcalar, idler):
    """Tahmine katılan ölçümler: [(oyun, video, marka, ölçülen / tahmin ya da None)]; None: işlemci tavanında."""
    oyun = {o["id"]: o for o in kanit.yayin_kurali(oyunlar)}
    gpu, cpu = ({p["ad"]: p for p in parcalar[a]} for a in ("gpu", "cpu"))
    eski, sonuc = parcalar.get("eskiAdlar") or {}, []
    for k in olcumler:
        karar = kararlar.get(f"{k.get('video')}@{k.get('bas') or 0}")
        if k.get("oyun_id") not in idler or karar not in ("k", "kc", "cpu") or not kanit._onayli(k):
            continue
        o, g, c = oyun.get(k["oyun_id"]), gpu.get(eski.get(k["gpu"], k["gpu"])), cpu.get(eski.get(k["cpu"], k["cpu"]))
        if not o or not g or not c:
            continue
        tahmin, sinir = F.tahmin(o, F.pc_olustur(g, c, k.get("ram") or 16), k["ayar"], 1080)[:2]
        sonuc.append((k["oyun_id"], k["video"], g.get("marka") or "?",
                      None if karar != "k" or sinir == "cpu" else k["fps"] / tahmin))
    return sonuc


def _fark(once, sonra):
    """Sonraki ortanca oranın öncekinden farkı (%); gruplardan biri boşsa None"""
    return round(100 * (statistics.median(sonra) / statistics.median(once) - 1), 1) if once and sonra else None


def hesapla(olcumler, kararlar, oyunlar, parcalar, yt, yamalar=YAMALAR):
    """Oyun ve yama başına bir satır; yalnız toplu sayılar (alanlar: test_yama_farki Sizinti)."""
    satirlar = oranlar(olcumler, kararlar, oyunlar, parcalar, {i for i, _ in yamalar})
    tarih, sonuc = yayin_tarihleri([v for _, v, _, _ in satirlar], yt), []
    for oyun_id, yama in yamalar:
        gruplar, tavan, marka, tarihsiz = {"once": [], "sonra": []}, {"once": 0, "sonra": 0}, {}, 0
        for i, video, m, oran in satirlar:
            if i != oyun_id:
                continue
            if video not in tarih:
                tarihsiz += 1
                continue
            grup = "once" if tarih[video] < yama else "sonra"
            if oran is None:
                tavan[grup] += 1
                continue
            gruplar[grup].append(oran)
            marka.setdefault(m, {"once": [], "sonra": []})[grup].append(oran)
        sonuc.append({"oyun_id": oyun_id, "yama": yama,
                      **{a: {"test": len(x), "oran": round(statistics.median(x), 3) if x else None} for a, x in gruplar.items()},
                      "fark": _fark(**gruplar),
                      "marka": {m: {"once": len(x["once"]), "sonra": len(x["sonra"]), "fark": _fark(**x)}
                                for m, x in sorted(marka.items())},
                      "islemci_tavani": tavan, "tarihsiz": tarihsiz})
    return sonuc


def _yuzde(x):
    return "—" if x is None else f"{x:+.1f}%".replace(".", ",")


def _oran(x):
    return "—" if x is None else f"{x:.2f}".replace(".", ",")


def metin(sonuc, adlar):
    """data/rapor/yama_farki.md ve işin özet sayfası"""
    r = ["# Yamadan önce / sonra çekilmiş testler", "",
         "Oran: ölçülen FPS / bugünkü tahmin (ortanca). Fark eksi ise oyun yamadan sonra daha yavaş. Az testli gruplarda fark "
         "rastlantı olabilir. İşlemci tavanındaki testler orana girmez, ayrı sayılır.", "",
         "| Oyun | Yama | Önce: test | Önce: oran | Sonra: test | Sonra: oran | Fark | Markaya göre fark (önce / sonra test) "
         "| İşlemci tavanında (önce / sonra) | Tarihi alınamayan |", "|---|---|---|---|---|---|---|---|---|---|"]
    for s in sonuc:
        marka = "; ".join(f"{m} {_yuzde(x['fark'])} ({x['once']} / {x['sonra']})" for m, x in s["marka"].items()) or "—"
        r.append(f"| {adlar.get(s['oyun_id'], s['oyun_id'])} | {s['yama']} | {s['once']['test']} | {_oran(s['once']['oran'])} "
                 f"| {s['sonra']['test']} | {_oran(s['sonra']['oran'])} | {_yuzde(s['fark'])} | {marka} "
                 f"| {s['islemci_tavani']['once']} / {s['islemci_tavani']['sonra']} | {s['tarihsiz']} |")
    return "\n".join(r) + "\n"


def calistir(yayin=os.path.join(KOK, "yayin"), rapor=RAPOR):
    anahtar = os.environ.get("YT_API_KEY")
    if not anahtar:
        sys.exit("YT_API_KEY gerekli (GitHub Secrets).")
    oyunlar, parcalar = (YF._oku(os.path.join(yayin, ad), None) for ad in ("oyunlar.json", "parcalar.json"))
    if not oyunlar or not parcalar:
        sys.exit("yayin/oyunlar.json ya da parcalar.json okunamadı.")
    yt = YF.YouTube(anahtar)
    try:
        sonuc = hesapla(kanit.olcumleri_oku(), TK.kararlari_oku(), oyunlar, parcalar, yt)
    except (urllib.error.URLError, TimeoutError, ConnectionError, RuntimeError) as e:
        # Hatanın kendisi yazılmaz: adresinde video kimlikleri ve anahtar olabilir
        sys.exit(f"YouTube bilgisi alınamadı ({type(e).__name__}{f' {e.code}' if hasattr(e, 'code') else ''}); rapor yazılmadı.")
    YF._yaz(os.path.join(rapor, "yama_farki.json"),
            {"_aciklama": "arac/yama_farki.py: yamadan önce / sonra çekilmiş testlerin ölçülen / tahmin oranı. Hesaba katılmaz.",
             "oyunlar": sonuc})
    md = metin(sonuc, {o["id"]: o["ad"] for o in oyunlar})
    with open(os.path.join(rapor, "yama_farki.md"), "w", encoding="utf-8") as f:
        f.write(md)
    print(md + f"\nYouTube kota: {yt.birim} birim")


if __name__ == "__main__":
    calistir()
