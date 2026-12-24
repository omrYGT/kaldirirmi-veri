"""
Kaldırır mı? – yetişkin içerik kuralı (Play Store içerik politikası)

Steam'in içerik numaraları (content_descriptorids; Valve'ın enums_productinfo.proto dosyasındaki adlarıyla):
  1 NudityOrSexualContent   2 FrequentViolenceOrGore   3 AdultOnlySexualContent   4 GratuitousSexualContent
  5 AnyMatureContent
Kural: oyunun kendisinde ya da herhangi bir ek içeriğinde 3 veya 4 varsa oyun yetişkin içeriklidir. 1, 2 ve 5 yetmez
(Cyberpunk 2077, The Witcher 3 ve Baldur's Gate 3'te de var).

- Yeni oyun (arac/gunluk.py oyunlari_ekle): kurala takılan listeye girmez; data/haric_oyunlar.json "oyunlar"a
  "kaynak": "otomatik" ile yazılır ve günlük raporda görünür. Yanlış elenen "istisna"ya eklenince geri gelir.
- Listedeki oyun (listeyi_kontrol_et): her gün bir bölümüne sırayla bakılır (data/yetiskin_kontrol.json). Durumu
  değişen oyun SİLİNMEZ, yalnız raporda uyarılır.
- Steam yanıt vermezse YanitYok: yeni oyun o gün eklenmez, sonra yeniden denenir.
- Steam dışında dağıtılan 18+ yamalar bu numaralardan görülemez; supheli() etiketlere bakıp yalnız uyarı üretir.
"""
import json
import os
import time
import urllib.parse

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HARIC = os.path.join(KOK, "data", "haric_oyunlar.json")
KONTROL = os.path.join(KOK, "data", "yetiskin_kontrol.json")

NUMARALAR = {3: "yalnız yetişkinlere cinsel içerik", 4: "yoğun cinsellik / çıplaklık"}
ETIKETLER = {12095: "Sexual Content", 6650: "Nudity", 24904: "NSFW", 9130: "Hentai"}
ILK_ETIKET = 3            # bu etiketlerden biri oyunun ilk 3 etiketindeyse "şüpheli" uyarısı
PAKET = 50                # GetItems'ta bir istekte sorulan uygulama sayısı
GUNLUK_KONTROL = 50       # listedeki oyunlardan günde bakılan (bütün liste ~5 haftada bir döner)
EN_FAZLA_HATA = 3         # üst üste bu kadar yanıtsızda o günkü kontrol bırakılır
SURE_SINIRI = 5 * 60
BEKLEME = 1.5
EK_URL = "https://store.steampowered.com/api/dlcforapp?appid={}&cc={}&l=english"
OGE_URL = "https://api.steampowered.com/IStoreBrowseService/GetItems/v1/?input_json={}"


class YanitYok(Exception):
    """Steam yanıt vermedi ya da yanıt okunamadı."""


def _oku(yol, bos):
    try:
        with open(yol, encoding="utf-8") as f:
            veri = json.load(f)
        return veri if isinstance(veri, dict) else bos
    except (OSError, ValueError):
        return bos


def _yaz(yol, veri):
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=1)


# ------------------------------------------------------------------ data/haric_oyunlar.json
def _haric_oku(yol):
    """Dosya yoksa boş. Bozuksa (ör. elle düzenlerken virgül unutulmuş) ValueError: sessizce boş sayılsaydı çıkarılan
    oyunlar yayına geri dönerdi. Hata olunca yeni liste yazılmaz, eskisi yayında kalır."""
    yol = yol or HARIC
    if not os.path.exists(yol):
        return {}
    try:
        with open(yol, encoding="utf-8") as f:
            veri = json.load(f)
        for bolum in ("oyunlar", "istisna"):
            [int(a) for a in veri.get(bolum) or {}]
        return veri
    except (ValueError, AttributeError, TypeError) as e:
        raise ValueError(f"{os.path.basename(yol)} okunamadı, düzeltilmeli: {e}") from e


def _idler(yol, bolum):
    return {int(a) for a in _haric_oku(yol).get(bolum) or {}}


def istisnalar(yol=None):
    """Kurala takılsa da listede kalacak oyunlar (elle yazılır)."""
    return _idler(yol, "istisna")


def haric_oyunlar(yol=None):
    """Yayına girmeyen oyunlar: "oyunlar" eksi "istisna"."""
    return _idler(yol, "oyunlar") - istisnalar(yol)


def elenen_kaydet(appid, ad, neden, bugun, yol=None):
    veri = _haric_oku(yol)
    veri.setdefault("oyunlar", {})[str(appid)] = {"ad": ad, "neden": neden, "tarih": bugun, "kaynak": "otomatik"}
    _yaz(yol or HARIC, veri)


# ------------------------------------------------------------------ Steam
def _ogeler(idler, ulke, indir):
    istek = {"ids": [{"appid": i} for i in idler], "context": {"language": "english", "country_code": ulke.upper()},
             "data_request": {"include_tag_count": ILK_ETIKET}}
    v = indir(OGE_URL.format(urllib.parse.quote(json.dumps(istek, separators=(",", ":")))))
    ogeler = (v.get("response") or {}).get("store_items") if isinstance(v, dict) else None
    if not isinstance(ogeler, list):
        raise YanitYok("GetItems")
    return {o["id"]: o for o in ogeler if isinstance(o, dict) and o.get("success") == 1 and "id" in o}


def bilgi(appid, indir, bekle=time.sleep):
    """{"numaralar": {1, 5}, "etiketler": [12095, ...], "ekler": [(id, ad, {3, 4})]} (ekler: yalnız 3 / 4 olanlar).
    Oyun bir ülkenin mağazasında yoksa ötekine bakılır; ikisinde de yoksa None. Yanıt gelmezse YanitYok."""
    for ulke in ("us", "tr"):
        d = indir(EK_URL.format(appid, ulke))
        if not isinstance(d, dict) or "status" not in d:
            raise YanitYok("dlcforapp")
        if d["status"] != 1:
            continue
        adlar = {x["id"]: x.get("name") for x in d.get("dlc") or [] if isinstance(x, dict) and "id" in x}
        idler = [appid] + [i for i in adlar if i != appid]
        ogeler = {}
        for i in range(0, len(idler), PAKET):
            if i:
                bekle(BEKLEME)
            ogeler.update(_ogeler(idler[i:i + PAKET], ulke, indir))
        if appid not in ogeler:
            continue
        ekler = [(i, adlar[i], n) for i in idler[1:]
                 if (n := set(ogeler.get(i, {}).get("content_descriptorids") or []) & set(NUMARALAR))]
        return {"numaralar": set(ogeler[appid].get("content_descriptorids") or []),
                "etiketler": [t.get("tagid") for t in ogeler[appid].get("tags") or []], "ekler": ekler}
    return None


def _numara_yazi(numaralar):
    return ", ".join(f"{n} ({NUMARALAR[n]})" for n in sorted(numaralar))


def neden(b):
    """Kurala takılıyorsa Türkçe gerekçe, yoksa None."""
    kendi = b["numaralar"] & set(NUMARALAR)
    if kendi:
        return f"Steam içerik notu: {_numara_yazi(kendi)}"
    if b["ekler"]:
        i, ad, n = b["ekler"][0]
        diger = len(b["ekler"]) - 1
        return (f"yetişkin ek içeriği: {ad or i} ({i}), Steam içerik notu {_numara_yazi(n)}"
                + (f" ve {diger} ek içerik daha" if diger else ""))
    return None


def supheli(b):
    """Kurala takılmayan ama cinsellik etiketi en öndeki etiketlerinden olan oyunun etiketleri ("" : şüpheli değil)."""
    return ", ".join(ETIKETLER[t] for t in b["etiketler"][:ILK_ETIKET] if t in ETIKETLER)


# ------------------------------------------------------------------ listedeki oyunlar
def listeyi_kontrol_et(oyunlar, bugun, indir, yol=None, en_fazla=GUNLUK_KONTROL, bekle=time.sleep,
                       saat=time.monotonic):
    """Listedeki Steam oyunlarından en uzun süredir bakılmamış olanlara bakar (günde en_fazla). Kurala takılanlar
    dosyadaki "uyari"ya yazılır; listeden HİÇBİR oyun çıkarılmaz. Dönüş: {"sorulan", "hata"}"""
    yol = yol or KONTROL
    veri = _oku(yol, {})
    tarihler, uyari = veri.setdefault("oyunlar", {}), veri.setdefault("uyari", {})
    adlar = {o["id"]: o.get("ad") for o in oyunlar if isinstance(o.get("id"), int) and o["id"] > 0}
    for tablo in (tarihler, uyari):          # listeden çıkan oyunların kaydı kalmasın
        for a in [a for a in tablo if int(a) not in adlar]:
            del tablo[a]
    hak = en_fazla - sum(1 for t in tarihler.values() if t == bugun)
    sira = sorted((i for i in adlar if tarihler.get(str(i)) != bugun), key=lambda i: tarihler.get(str(i), ""))
    sonuc, ust_uste, basla = {"sorulan": 0, "hata": 0}, 0, saat()
    for appid in sira[:max(0, hak)]:
        if ust_uste >= EN_FAZLA_HATA or saat() - basla > SURE_SINIRI:
            break
        bekle(BEKLEME)
        try:
            b = bilgi(appid, indir, bekle)
        except YanitYok:
            sonuc["hata"] += 1
            ust_uste += 1
            continue
        ust_uste = 0
        sonuc["sorulan"] += 1
        tarihler[str(appid)] = bugun
        if b is None:
            continue                         # mağazada yok: eski uyarı varsa kalır
        n = neden(b)
        if n:
            uyari[str(appid)] = {"ad": adlar[appid], "neden": n,
                                 "tarih": (uyari.get(str(appid)) or {}).get("tarih") or bugun}
        else:
            uyari.pop(str(appid), None)
    _yaz(yol, veri)
    return sonuc


def uyarilar(yol=None, haric_yol=None):
    """Listede olup kurala takılan, henüz karar verilmemiş (hariç ya da istisna yazılmamış) oyunlar: {appid: kayıt}"""
    karar = haric_oyunlar(haric_yol) | istisnalar(haric_yol)
    return {int(a): k for a, k in (_oku(yol or KONTROL, {}).get("uyari") or {}).items() if int(a) not in karar}
