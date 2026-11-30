"""
Kaldırır Mı? - Haberler
-----------------------
Uygulamanın "Haberler" sekmesinin indirdiği yayin/haberler.json dosyasını üretir. Günlük iş (arac/gunluk.py) çağırır.

Kaynaklar (hepsi resmî ve herkese açık):
  1. NVIDIA sürücüleri: NVIDIA'nın kendi sürücü arama servisinden en yeni GeForce Game Ready sürücüsü.
     Haberi Türkçe biz yazıyoruz; bağlantı NVIDIA'nın sürücü sayfasına gider.
  2. Oyun duyuruları: Steam'in haber servisinden, listemizdeki popüler ve yeni çıkan oyunların
     resmî duyuruları (yamalar, güncellemeler, etkinlikler). Başlık ve kısa bir özet gösterilir,
     tamamı için Steam'deki duyuruya gidilir. Bu duyurular İngilizcedir.
  3. Kaldırır Mı? duyuruları: data/duyurular.json'a elle yazılanlar (ör. "0.7.0 çıktı").

Çeviri: İngilizce duyuruların başlığı ve özeti DeepL ile Türkçeye çevrilir. Anahtar GitHub'da gizli olarak
(Settings > Secrets and variables > Actions > DEEPL_KEY) durur, depoya asla yazılmaz. Her metin bir kez
çevrilir ve data/ceviri_onbellek.json'da saklanır; anahtar yoksa ya da DeepL'e ulaşılamazsa haber İngilizce kalır.

Bir kaynak o gün ulaşılamazsa önceki dosyadaki haberleri kaybolmaz: eski ve yeni haberler birleştirilir,
sadece süresi dolanlar (oyun haberleri 21 gün, diğerleri 45 gün) düşer.

Elle denemek için:  python motor/haberler.py yayin
"""
import datetime
import hashlib
import html
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

SEMA = 1
USER_AGENT = "KaldirirMi-veri/1.0 (+https://github.com/omrYGT/kaldirirmi-veri)"
EN_FAZLA_HABER = 120
OYUN_HABER_GUN = 21  # oyun duyuruları bu kadar gün listede kalır
DIGER_HABER_GUN = 45  # sürücü ve Kaldırır Mı? duyuruları
OYUN_BASINA = 2  # bir oyundan en fazla kaç duyuru
POPULER_OYUN = 45  # haberine bakılan en popüler oyun sayısı
YENI_OYUN = 20  # haberine bakılan yeni çıkan oyun sayısı (son 60 gün)
BEKLEME = 0.4  # Steam'e iki istek arası saniye

NVIDIA_ADRES = (
    "https://gfwsl.geforce.com/services_toolkit/services/com/nvidia/services/AjaxDriverService.php"
    "?func=DriverManualLookup&psid=127&pfid=995&osID=57&languageCode=1033&isWHQL=1&dch=1&sort1=0&numberOfResults=1"
)
STEAM_HABER = (
    "https://api.steampowered.com/ISteamNews/GetNewsForApp/v2/"
    "?appid={id}&count=6&maxlength=0&format=json&feeds=steam_community_announcements"
)

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DUYURULAR = os.path.join(KOK, "data", "duyurular.json")
CEVIRI_ONBELLEK = os.path.join(KOK, "data", "ceviri_onbellek.json")


def _indir(adres, zaman_asimi=25):
    istek = urllib.request.Request(adres, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(istek, timeout=zaman_asimi) as r:
        return json.loads(r.read().decode("utf-8"))


def _oku(yol, bos):
    try:
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return bos


# ---------------------------------------------------------------- metin temizleme

_BBCODE_IMG = re.compile(r"\[img[^\]]*\].*?\[/img\]", re.I | re.S)
_BBCODE_VIDEO = re.compile(r"\[(previewyoutube|video)[^\]]*\].*?\[/\1\]", re.I | re.S)
_BBCODE = re.compile(r"\[/?[a-z][a-z0-9*]*(?:[ =][^\]]*)?\]", re.I)  # [b], [url=...], [p align="start"]
_HTML = re.compile(r"<[^>]+>")
_STEAM_RESIM = re.compile(r"\{STEAM_CLAN_IMAGE\}\S*", re.I)
_ADRES = re.compile(r"https?://\S+")


def temizle(metin, en_fazla=230):
    """Steam duyurusunun BBCode/HTML'li metninden düz, kısa bir özet çıkarır."""
    if not metin:
        return ""
    m = _BBCODE_IMG.sub(" ", metin)
    m = _BBCODE_VIDEO.sub(" ", m)
    m = _STEAM_RESIM.sub(" ", m)
    m = _HTML.sub(" ", m)
    m = _BBCODE.sub(" ", m)
    m = _ADRES.sub(" ", m)
    m = html.unescape(m)
    m = m.replace("\\[", "[").replace("\\]", "]")  # Steam düz köşeli parantezi \[ diye kaçırıyor
    m = re.sub(r"\\+(?=\s|$)", " ", m)  # tek başına kalan ters bölüler
    m = re.sub(r"\s+", " ", m).strip()
    if len(m) <= en_fazla:
        return m
    kes = m[:en_fazla].rsplit(" ", 1)[0].rstrip(",.;:-–")
    return kes + "…"


# ---------------------------------------------------------------- kaynaklar

def _surucu_bilgisi(veri):
    """NVIDIA yanıtında sürüm bilgisini taşıyan sözlüğü bulur (yapı iç içe; yeri değişebilir)."""
    if isinstance(veri, dict):
        if "Version" in veri and "ReleaseDateTime" in veri:
            return veri
        for v in veri.values():
            bulunan = _surucu_bilgisi(v)
            if bulunan:
                return bulunan
    elif isinstance(veri, list):
        for v in veri:
            bulunan = _surucu_bilgisi(v)
            if bulunan:
                return bulunan
    return None


def _oyunlar_notundan(notlar):
    """Sürüm notundaki "Game Ready for X, Y and Z" cümlesinden oyun adlarını çıkarmaya çalışır."""
    if not notlar:
        return []
    duz = temizle(urllib.parse.unquote(notlar), en_fazla=2000)
    m = re.search(r"Game Ready (?:Driver )?(?:provides the best gaming experience )?for ([^.]{3,160})", duz)
    if not m:
        return []
    parca = re.split(r",\s*|\s+and\s+|\s+ve\s+", m.group(1))
    return [p.strip(" .") for p in parca if 2 <= len(p.strip()) <= 60][:5]


def nvidia_haberi(indir=_indir):
    """En yeni GeForce Game Ready sürücüsünü Türkçe bir haber olarak döndürür; olmazsa None."""
    try:
        bilgi = _surucu_bilgisi(indir(NVIDIA_ADRES))
    except Exception as e:  # noqa: BLE001 - haber kaynağı hiçbir zaman günlük işi durdurmamalı
        print(f"  NVIDIA'ya ulaşılamadı: {e}")
        return None
    if not bilgi:
        return None
    surum = str(bilgi.get("Version", "")).strip()
    if not surum:
        return None
    try:
        tarih = datetime.datetime.strptime(str(bilgi.get("ReleaseDateTime", "")).strip(), "%a %b %d, %Y")
        tarih = tarih.replace(tzinfo=datetime.timezone.utc)
    except ValueError:
        tarih = datetime.datetime.now(datetime.timezone.utc)
    ad = urllib.parse.unquote(str(bilgi.get("Name", "GeForce Game Ready Driver")))
    oyunlar = _oyunlar_notundan(str(bilgi.get("ReleaseNotes", "")))
    if oyunlar:
        ozet = f"{', '.join(oyunlar)} için hazırlanmış yeni sürücü. "
    else:
        ozet = "Yeni oyunlar için iyileştirmeler ve hata düzeltmeleri içeren yeni sürücü. "
    ozet += "GeForce Experience ya da NVIDIA uygulamasından ya da NVIDIA'nın sitesinden indirebilirsin."
    tur_adi = "Game Ready" if "game ready" in ad.lower() else "GeForce"
    return {
        "id": f"nvidia-{surum}",
        "tur": "surucu",
        "baslik": f"NVIDIA yeni {tur_adi} sürücüsünü yayınladı: {surum}",
        "ozet": ozet,
        "url": str(bilgi.get("DetailsURL") or "https://www.nvidia.com/tr-tr/geforce/drivers/"),
        "tarih": int(tarih.timestamp()),
        "kaynak": "NVIDIA",
        "marka": "NVIDIA",
        "dil": "tr",
    }


def haber_oyunlari(oyunlar, bugun):
    """Haberine bakılacak oyunlar: en popülerler + son 60 günde çıkanlar (sadece Steam'dekiler)."""
    steam = [o for o in oyunlar if isinstance(o.get("id"), int) and o["id"] > 0]
    secilen = {o["id"]: o for o in steam[:POPULER_OYUN]}
    sinir = (bugun - datetime.timedelta(days=60)).isoformat()
    yeniler = [o for o in steam if (o.get("cikis") or "") >= sinir]
    for o in yeniler[:YENI_OYUN]:
        secilen.setdefault(o["id"], o)
    return list(secilen.values())


def oyun_haberleri(oyun, simdi, indir=_indir):
    """Bir oyunun son resmî Steam duyuruları."""
    try:
        veri = indir(STEAM_HABER.format(id=oyun["id"]))
    except Exception as e:  # noqa: BLE001
        print(f"  {oyun.get('ad')}: Steam haberine ulaşılamadı ({e})")
        return []
    sonuc = []
    sinir = simdi - OYUN_HABER_GUN * 86400
    for h in (veri.get("appnews") or {}).get("newsitems") or []:
        if h.get("feedname") not in (None, "steam_community_announcements"):
            continue
        tarih = int(h.get("date") or 0)
        baslik = (h.get("title") or "").strip()
        if tarih < sinir or not baslik:
            continue
        sonuc.append({
            "id": f"steam-{h.get('gid')}",
            "tur": "oyun",
            "baslik": baslik,
            "ozet": temizle(h.get("contents") or ""),
            "url": h.get("url") or f"https://store.steampowered.com/news/app/{oyun['id']}",
            "tarih": tarih,
            "kaynak": oyun.get("ad", ""),
            "oyunId": oyun["id"],
            "dil": "en",
        })
        if len(sonuc) >= OYUN_BASINA:
            break
    return sonuc


def elle_duyurular():
    """data/duyurular.json'daki Kaldırır Mı? duyuruları. Tarih "2026-12-01" biçiminde yazılır."""
    sonuc = []
    for d in _oku(DUYURULAR, {}).get("duyurular", []):
        try:
            tarih = datetime.datetime.fromisoformat(str(d["tarih"])).replace(tzinfo=datetime.timezone.utc)
        except (KeyError, ValueError):
            continue
        if not d.get("baslik") or not d.get("id"):
            continue
        sonuc.append({
            "id": f"duyuru-{d['id']}",
            "tur": "duyuru",
            "baslik": d["baslik"],
            "ozet": d.get("ozet", ""),
            "url": d.get("url", ""),
            "tarih": int(tarih.timestamp()),
            "kaynak": "Kaldırır Mı?",
            "dil": "tr",
        })
    return sonuc


# ---------------------------------------------------------------- çeviri

def _anahtar(metin):
    return hashlib.sha1(metin.encode("utf-8")).hexdigest()


def deepl_cevir(metinler, anahtar, gonder=None):
    """Metinleri DeepL ile Türkçeye çevirir (sırası korunur). Olmazsa None.
    Ücretsiz anahtarlar ":fx" ile biter ve ayrı adrese gider."""
    adres = ("https://api-free.deepl.com/v2/translate" if anahtar.endswith(":fx")
             else "https://api.deepl.com/v2/translate")

    def _gonder(govde):
        istek = urllib.request.Request(adres, data=json.dumps(govde).encode("utf-8"), method="POST", headers={
            "Authorization": f"DeepL-Auth-Key {anahtar}",
            "Content-Type": "application/json",
            "User-Agent": USER_AGENT,
        })
        with urllib.request.urlopen(istek, timeout=40) as r:
            return json.loads(r.read().decode("utf-8"))

    gonder = gonder or _gonder
    sonuc = []
    for i in range(0, len(metinler), 40):  # tek istekte en fazla 50 metin kabul ediliyor
        parca = metinler[i:i + 40]
        try:
            cevap = gonder({"text": parca, "source_lang": "EN", "target_lang": "TR"})
            ceviriler = [t["text"] for t in cevap["translations"]]
        except Exception as e:  # noqa: BLE001 - kota dolduysa ya da ulaşılamadıysa haberler İngilizce kalır
            print(f"  DeepL çevirisi yapılamadı: {e}")
            return None
        if len(ceviriler) != len(parca):
            return None
        sonuc.extend(ceviriler)
    return sonuc


def cevir(haberler, anahtar=None, gonder=None, onbellek_yolu=CEVIRI_ONBELLEK):
    """İngilizce haberlerin başlığını ve özetini Türkçeye çevirir. Kaç metnin yeni çevrildiğini döndürür.
    Önceden çevrilmiş metinler önbellekten gelir; DeepL'e sadece yeni metinler gider."""
    anahtar = anahtar if anahtar is not None else os.environ.get("DEEPL_KEY", "").strip()
    onbellek = _oku(onbellek_yolu, {})
    kayitli = dict(onbellek)  # dosyadaki hali (değiştiyse yeniden yazılır)
    bekleyen = [h for h in haberler if h.get("dil") == "en"]
    metinler = []
    for h in bekleyen:
        for alan in ("baslik", "ozet"):
            m = h.get(alan) or ""
            if m and _anahtar(m) not in onbellek and m not in metinler:
                metinler.append(m)
    yeni_cevrilen = 0
    if metinler and anahtar:
        ceviriler = deepl_cevir(metinler, anahtar, gonder)
        if ceviriler:
            for m, c in zip(metinler, ceviriler):
                onbellek[_anahtar(m)] = c
            yeni_cevrilen = len(ceviriler)
    kullanilan = {}
    for h in bekleyen:
        alanlar = [h.get(a) or "" for a in ("baslik", "ozet")]
        if all(not m or _anahtar(m) in onbellek for m in alanlar):
            for a, m in zip(("baslik", "ozet"), alanlar):
                if m:
                    kullanilan[_anahtar(m)] = onbellek[_anahtar(m)]
                    h[a] = onbellek[_anahtar(m)]
            h["dil"] = "tr"
            h["ceviri"] = True
    # Önbellekte sadece listede hâlâ duran haberlerin çevirileri kalır (dosya büyümez)
    if kullanilan != kayitli and (kullanilan or os.path.exists(onbellek_yolu)):
        os.makedirs(os.path.dirname(onbellek_yolu), exist_ok=True)
        with open(onbellek_yolu, "w", encoding="utf-8") as f:
            json.dump(kullanilan, f, ensure_ascii=False, indent=0)
    return yeni_cevrilen


# ---------------------------------------------------------------- birleştirme

def birlestir(eski, yeni, simdi):
    """Eski ve yeni haberleri kimliğe göre birleştirir; süresi dolanları atar, yeniden eskiye sıralar."""
    hepsi = {h["id"]: h for h in eski}
    hepsi.update({h["id"]: h for h in yeni})  # aynı kimlikte yeni bilgi geçerli
    kalan = []
    for h in hepsi.values():
        gun = OYUN_HABER_GUN if h.get("tur") == "oyun" else DIGER_HABER_GUN
        if h.get("tur") == "duyuru" and h["id"] not in {y["id"] for y in yeni}:
            continue  # duyurular.json'dan silinen duyuru uygulamadan da kalkar
        if int(h.get("tarih", 0)) >= simdi - gun * 86400:
            kalan.append(h)
    kalan.sort(key=lambda h: (-int(h["tarih"]), h["id"]))
    return kalan[:EN_FAZLA_HABER]


def uret(cikti, oyunlar=None, indir=_indir, bekle=BEKLEME):
    """yayin/haberler.json'u üretir. Özet sözlüğü döndürür."""
    simdi = int(time.time())
    bugun = datetime.datetime.now(datetime.timezone.utc).date()
    if oyunlar is None:
        oyunlar = _oku(os.path.join(cikti, "oyunlar.json"), [])
    yol = os.path.join(cikti, "haberler.json")
    eski = _oku(yol, {}).get("haberler", [])

    yeni = list(elle_duyurular())
    surucu = nvidia_haberi(indir)
    if surucu:
        yeni.append(surucu)
    oyun_sayisi = 0
    for o in haber_oyunlari(oyunlar, bugun):
        bulunan = oyun_haberleri(o, simdi, indir)
        oyun_sayisi += len(bulunan)
        yeni.extend(bulunan)
        if bekle:
            time.sleep(bekle)

    haberler = birlestir(eski, yeni, simdi)
    cevrilen = cevir(haberler)
    # Başlık ya da özet değiştiyse de (ör. temizleme düzeldiyse) dosya yeniden yazılır
    if haberler != eski or not os.path.exists(yol):
        os.makedirs(cikti, exist_ok=True)
        gecici = yol + ".gecici"
        with open(gecici, "w", encoding="utf-8") as f:
            json.dump({"sema": SEMA, "tarih": bugun.isoformat(), "haberler": haberler}, f,
                      ensure_ascii=False, indent=1)
        os.replace(gecici, yol)
    return {"toplam": len(haberler), "surucu": surucu["baslik"] if surucu else None, "oyun": oyun_sayisi,
            "cevrilen": cevrilen, "ingilizce": sum(1 for h in haberler if h.get("dil") == "en")}


if __name__ == "__main__":
    print(uret(sys.argv[1] if len(sys.argv) > 1 else os.path.join(KOK, "yayin")))
