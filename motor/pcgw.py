"""
Kaldırır Mı? — PCGamingWiki MediaWiki API entegrasyonu
-------------------------------------------------------
Standart MediaWiki API (action=query, prop=revisions) üzerinden PCGamingWiki sayfalarından:
  - Oyun içi kesin FPS kilidi (fpsKilidi)
  - Ölçekleme desteği (DLSS / FSR / XeSS)
  - Çerçeve üretimi (FG: DLSS / FSR / XeSS)
  - Oyun motoru (Unreal Engine 5, Source 2 vb.)
bilgilerini çeker ve data/pcgw.json dosyasında 30 günlük önbellekle saklar.

Bot dostudur: tek istekte en fazla 40 başlık sorar, istekler arasında bekler ve kimlikli User-Agent gönderir.
Steam oyunlarında (id > 0) dönen sayfanın Steam AppID alanı birebir tutmadan kayıt kabul edilmez.
"""
import argparse
import datetime
import json
import os
import re
import time
import unicodedata
import urllib.parse
import urllib.request

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSYA = os.path.join(KOK, "data", "pcgw.json")
API_URL = "https://www.pcgamingwiki.com/w/api.php"
USER_AGENT = "KaldirirMiBot/1.0 (https://github.com/omrYGT/kaldirirmi-veri)"
GRUP_BOYUTU = 40
YENILEME_GUN = 30
GUNLUK_EN_FAZLA = 400
BEKLEME = 1.2
SURE_SINIRI = 6 * 60
TEKNOLOJILER = ("dlss", "fsr", "xess")

_YORUM_RE = re.compile(r"<!--.*?-->", re.S)
_MOTOR_RE = re.compile(r"\{\{\s*Infobox game/row/engine\s*\|\s*((?:\[\[[^\]]+\]\]|[^|}\n])+)", re.I)
# Oyunun yalnızca bir bölümüne / sürümüne ait kilit (ara sahne, çok oyunculu mod, GOG sürümü, fizik...) oyun kilidi sayılmaz
_KISIT_BAGLAM_RE = re.compile(
    r"\b(cutscene|cutscenes|menu|menus|loading|lobby|replay|photo mode|ui|multiplayer|online|hosting|"
    r"physics|gog|epic games|game center|fighting ground|mode|modes)\b", re.I)
# Kilidin açılabildiğini söyleyen not: "hackable" gibi kilit sayılmaz
_SERBEST_RE = re.compile(
    r"\b(uncapped|unlimited|unlocked|unlock|unlockable|uncap|hackable|remov\w*|disabl\w*|bypass\w*|"
    r"fix|fixes|fixed|ini|config\w*|cfg|mod|mods|modding|tweak\w*|launch option\w*|command line|"
    r"can be (?:raised|increased|changed|adjusted|set|lifted))\b", re.I)
# Yalnızca açık ifade: "capped/locked/limited at|to X"
_KILIT_KALIPLARI = (
    re.compile(r"\b(?:capped|locked|limited)\s+(?:at|to)\s+(?:a\s+maximum\s+of\s+)?(\d{2,3})\s*(?:fps|hz)?\b", re.I),
)


def _normal_ad(ad):
    s = re.sub(r"[™®©]", "", ad or "")
    s = unicodedata.normalize("NFKD", s)
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.lower().replace("&", " and ")
    s = re.sub(r"['`’]", "", s)
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def _sayfa_basligi(ad):
    return re.sub(r"[™®©]", "", ad or "").strip()


def _title_aday(ad):
    temiz = _sayfa_basligi(ad)
    if not temiz:
        return None
    harfler = [c for c in temiz if c.isalpha()]
    if len(harfler) >= 3 and sum(c.isupper() for c in harfler) / len(harfler) > 0.7:
        return temiz.title()
    return None


def _alan_oku(temiz_metin, ad):
    m = re.search(rf"^[ \t]*\|[ \t]*{re.escape(ad)}[ \t]*=[ \t]*([^\r\n]*)", temiz_metin, re.M | re.I)
    return m.group(1).strip() if m else ""


def _teknolojiler(metin):
    t = metin or ""
    sonuc = []
    for tek in TEKNOLOJILER:
        if re.search(rf"\b{tek}\b", t, re.I):
            sonuc.append(tek)
    return sonuc


def _not_kilidi(not_metin, alt, ust):
    """Nottaki açık "capped/locked at X" ifadesi: (X, cümle) ya da None."""
    metin = re.sub(r"\{\{[^{}]*\}\}|\[\[|\]\]", " ", not_metin or "")
    if not metin.strip():
        return None
    for cumle in re.split(r"[.;\n]", metin):
        c = cumle.strip()
        if not c or _KISIT_BAGLAM_RE.search(c):
            continue
        for rx in _KILIT_KALIPLARI:
            m = rx.search(c)
            if m:
                val = int(m.group(1))
                if alt <= val <= ust:
                    return val, c
    return None


def _kilit_bilgisi(v60, n60, v120, n120):
    """Kesin FPS kilidi: (değer, PCGW notu) ya da None.

    Kilit tanımı: oyunun kendi ayarlarından ya da ini/config dosyasıyla açılabilen sınır kilit DEĞİLDİR;
    yalnızca üçüncü taraf mod / araçla açılabilen sınır kilittir. PCGamingWiki ikisini de "hackable" yazar ve
    ayırt etmez; bu yüzden burada "hackable" hiç kilit sayılmaz, mod ile açılan kilitler (Elden Ring, Sekiro,
    Dark Souls, Tekken, NieR, Celeste, OMORI, Factorio...) data/fps_kilidi.json "kilitler"de elle tutulur.

    Yanlış kilit doğru tahmini bozar; emin olunmayan durumda kilit yok:
      - "60 fps" ya da "120 fps" alanı "hackable" ise kilit yok (ayarlardan / ini ile açılabiliyor).
      - Not kilidin açılabildiğini söylüyorsa (unlock, ini, mod, fix...) kilit yok.
      - Yalnızca notta açıkça "capped/locked/limited at|to X" geçiyorsa X alınır; varsayılan 60
        ya da nottaki çıplak sayı kilit sayılmaz.
    """
    v60 = (v60 or "").strip().lower()
    v120 = (v120 or "").strip().lower()
    if "hackable" in (v60, v120):
        return None
    if v60 == "false":
        adaylar, alt, ust = [("60 fps", v60, n60)], 20, 60
    elif v60 == "true" and v120 in ("false", "limited"):
        # Kilit notu bazen "60 fps notes" alanında durur (ör. Stardew Valley: "Capped at 60 FPS.")
        adaylar, alt, ust = [("120 fps", v120, n120), ("60 fps", v60, n60)], 60, 165
    else:
        return None
    if any(_SERBEST_RE.search(re.sub(r"\{\{[^{}]*\}\}", " ", n or "")) for _, _, n in adaylar):
        return None
    for alan, deger, notu in adaylar:
        bulunan = _not_kilidi(notu, alt, ust)
        if bulunan is not None:
            return bulunan[0], f"{alan}={deger}: {bulunan[1]}"
    return None


def _fps_kilidi_coz(v60, n60, v120, n120):
    b = _kilit_bilgisi(v60, n60, v120, n120)
    return b[0] if b else None


def sayfa_coz(wikitext, sayfa_adi=""):
    """PCGamingWiki wikitext içeriğinden yapılandırılmış oyun bilgisini çıkarır."""
    temiz = _YORUM_RE.sub("", wikitext or "")
    steam_appids = set()
    for alan in ("steam appid", "steam appid side"):
        for sayi in re.findall(r"\b\d+\b", _alan_oku(temiz, alan)):
            val = int(sayi)
            if val > 0:
                steam_appids.add(val)

    motor = None
    m_eng = _MOTOR_RE.search(temiz)
    if m_eng:
        eng = re.sub(r"\[\[[^|\]]*\|([^|\]]+)\]\]|\[\[([^\]]+)\]\]", r"\1\2", m_eng.group(1)).strip()
        if eng:
            motor = eng

    upscaling_val = _alan_oku(temiz, "upscaling").lower()
    olc = [] if upscaling_val == "false" else _teknolojiler(_alan_oku(temiz, "upscaling tech"))

    fg_val = _alan_oku(temiz, "framegen").lower()
    fg = [] if fg_val == "false" else _teknolojiler(_alan_oku(temiz, "framegen tech"))

    kilit_b = _kilit_bilgisi(
        _alan_oku(temiz, "60 fps"),
        _alan_oku(temiz, "60 fps notes"),
        _alan_oku(temiz, "120 fps"),
        _alan_oku(temiz, "120 fps notes"),
    )

    sonuc = {
        "sayfa": sayfa_adi,
        "steam_appid": sorted(steam_appids),
        "motor": motor,
        "olc": olc,
        "fg": fg,
        "fpsKilidi": kilit_b[0] if kilit_b else None,
        "kilitNotu": kilit_b[1] if kilit_b else None,
    }
    return sonuc


def _varsayilan_indir(basliklar):
    veri = urllib.parse.urlencode({
        "action": "query",
        "format": "json",
        "titles": "|".join(basliklar),
        "prop": "revisions",
        "rvprop": "content",
        "rvslots": "main",
        "redirects": "1",
    }).encode("utf-8")
    req = urllib.request.Request(
        API_URL,
        data=veri,
        headers={
            "User-Agent": USER_AGENT,
            "Content-Type": "application/x-www-form-urlencoded; charset=utf-8",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=25) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception:  # noqa: BLE001 - ağ hatasında None döner, iş durmaz
        return None


def toplu_sor(basliklar, indir=None):
    """Verilen PCGamingWiki başlıklarını tek POST isteğinde çeker: {istenen_baslik: (nihai_baslik, sayfa_verisi)}."""
    if not basliklar:
        return {}
    cagir = indir or _varsayilan_indir
    yanit = cagir(list(basliklar))
    if not isinstance(yanit, dict) or "query" not in yanit:
        return None
    q = yanit["query"]
    norm = {x["from"]: x["to"] for x in q.get("normalized") or [] if "from" in x and "to" in x}
    yonlen = {x["from"]: x["to"] for x in q.get("redirects") or [] if "from" in x and "to" in x}
    sayfalar = {}
    for pid, p in (q.get("pages") or {}).items():
        try:
            if int(pid) < 0:
                continue
        except (TypeError, ValueError):
            continue
        baslik = p.get("title")
        rev = (p.get("revisions") or [{}])[0]
        metin = ((rev.get("slots") or {}).get("main") or {}).get("*")
        if isinstance(baslik, str) and isinstance(metin, str):
            sayfalar[baslik] = sayfa_coz(metin, baslik)

    sonuc = {}
    for b in basliklar:
        ad = b
        gorulen = set()
        while ad not in gorulen:
            gorulen.add(ad)
            if ad in norm:
                ad = norm[ad]
            elif ad in yonlen:
                ad = yonlen[ad]
            else:
                break
        if ad in sayfalar:
            sonuc[b] = (ad, sayfalar[ad])
    return sonuc


def oku(yol=DOSYA):
    try:
        with open(yol, encoding="utf-8") as f:
            veri = json.load(f)
    except (OSError, ValueError):
        veri = {}
    if not isinstance(veri.get("oyunlar"), dict):
        veri["oyunlar"] = {}
    if not isinstance(veri.get("gun"), dict):
        veri["gun"] = {}
    return veri


def yaz(veri, yol=DOSYA):
    os.makedirs(os.path.dirname(os.path.abspath(yol)), exist_ok=True)
    with open(yol, "w", encoding="utf-8") as f:
        json.dump(veri, f, ensure_ascii=False, indent=1, sort_keys=True)


def _yas(kayit, bugun):
    try:
        return (datetime.date.fromisoformat(bugun) - datetime.date.fromisoformat(kayit["tarih"])).days
    except (KeyError, TypeError, ValueError):
        return None


def sorulacaklar(oyunlar, onbellek, bugun):
    """Önce hiç sorulmamış oyunlar (popülerlik sırasıyla), sonra 30 günü geçenler (en eskisi önce)."""
    yeni, eski = [], []
    for o in oyunlar:
        oid = o.get("id")
        ad = o.get("ad")
        if not isinstance(oid, int) or not isinstance(ad, str) or not ad.strip():
            continue
        kayit = onbellek["oyunlar"].get(str(oid))
        yas = _yas(kayit, bugun) if isinstance(kayit, dict) else None
        if yas is None:
            yeni.append(o)
        elif yas >= YENILEME_GUN:
            eski.append((kayit["tarih"], o))
    return yeni + [o for _, o in sorted(eski, key=lambda x: x[0])]


def _eslesiyor_mu(o, cozulmus):
    oid = o["id"]
    if oid > 0:
        return oid in (cozulmus.get("steam_appid") or [])
    return _normal_ad(o["ad"]) == _normal_ad(cozulmus.get("sayfa") or "")


def _kayit_olustur(cozulmus, bugun):
    kayit = {"tarih": bugun, "bulundu": cozulmus is not None}
    if not cozulmus:
        return kayit
    if cozulmus.get("sayfa"):
        kayit["sayfa"] = cozulmus["sayfa"]
    if cozulmus.get("motor"):
        kayit["motor"] = cozulmus["motor"]
    if cozulmus.get("olc"):
        kayit["olc"] = cozulmus["olc"]
    if cozulmus.get("fg"):
        kayit["fg"] = cozulmus["fg"]
    if cozulmus.get("fpsKilidi") is not None:
        kayit["fpsKilidi"] = cozulmus["fpsKilidi"]
        if cozulmus.get("kilitNotu"):
            kayit["kilitNotu"] = cozulmus["kilitNotu"][:300]
    return kayit


def guncelle(oyunlar, bugun, indir=None, en_fazla=GUNLUK_EN_FAZLA, yol=DOSYA,
             bekle=time.sleep, saat=time.monotonic, sure_siniri=SURE_SINIRI):
    """PCGamingWiki önbelleğini GRUP_BOYUTU'luk gruplar halinde günceller."""
    veri = oku(yol)
    if veri["gun"].get("tarih") != bugun:
        veri["gun"] = {"tarih": bugun, "sayi": 0}
    kalan_hak = max(0, en_fazla - veri["gun"].get("sayi", 0)) if en_fazla is not None else len(oyunlar)
    adaylar = sorulacaklar(oyunlar, veri, bugun)
    sonuc = {"yeni": 0, "bulunan": 0, "hata": 0, "bekleyen": len(adaylar)}
    basla = saat()
    liste = adaylar[:kalan_hak]

    yedek_adaylar = []
    for i in range(0, len(liste), GRUP_BOYUTU):
        if saat() - basla > sure_siniri:
            break
        if i:
            bekle(BEKLEME)
        paket = liste[i:i + GRUP_BOYUTU]
        baslik_harita = {}
        basliklar = []
        for o in paket:
            b = _sayfa_basligi(o["ad"])
            if b:
                baslik_harita.setdefault(b, []).append(o)
                if len(baslik_harita[b]) == 1:
                    basliklar.append(b)
        gelen = toplu_sor(basliklar, indir=indir)
        if gelen is None:
            sonuc["hata"] += len(paket)
            break
        veri["gun"]["sayi"] = veri["gun"].get("sayi", 0) + len(paket)
        for o in paket:
            b = _sayfa_basligi(o["ad"])
            eslesen = gelen.get(b)
            if eslesen and _eslesiyor_mu(o, eslesen[1]):
                veri["oyunlar"][str(o["id"])] = _kayit_olustur(eslesen[1], bugun)
                sonuc["yeni"] += 1
                sonuc["bulunan"] += 1
            else:
                alt = _title_aday(o["ad"])
                if alt and alt != b:
                    yedek_adaylar.append((o, alt))
                else:
                    veri["oyunlar"][str(o["id"])] = _kayit_olustur(None, bugun)
                    sonuc["yeni"] += 1

    # ALL-CAPS başlıklar (ör. "ELDEN RING" -> "Elden Ring") için ikinci şans
    for i in range(0, len(yedek_adaylar), GRUP_BOYUTU):
        if saat() - basla > sure_siniri:
            break
        bekle(BEKLEME)
        paket = yedek_adaylar[i:i + GRUP_BOYUTU]
        basliklar = list(dict.fromkeys(alt for _, alt in paket))
        gelen = toplu_sor(basliklar, indir=indir)
        if gelen is None:
            sonuc["hata"] += len(paket)
            break
        for o, alt in paket:
            eslesen = gelen.get(alt)
            if eslesen and _eslesiyor_mu(o, eslesen[1]):
                veri["oyunlar"][str(o["id"])] = _kayit_olustur(eslesen[1], bugun)
                sonuc["yeni"] += 1
                sonuc["bulunan"] += 1
            else:
                veri["oyunlar"][str(o["id"])] = _kayit_olustur(None, bugun)
                sonuc["yeni"] += 1

    sonuc["bekleyen"] = max(0, sonuc["bekleyen"] - sonuc["yeni"])
    yaz(veri, yol)
    return sonuc


def kilitleri_yenile(bugun, indir=None, yol=DOSYA, bekle=time.sleep):
    """Önbellekte FPS kilidi olan oyunların sayfalarını 30 günü beklemeden yeniden sorar ve kilidi
    güncel kuralla yeniden çözer (kural değişince eski kayıtları düzeltmek için). Yeni kural eskisinden
    sıkı olduğundan kilidi olmayan oyunlara bakmak gerekmez.
    Dönüş: {"sorulan", "kalkan": [{id, sayfa, eski}], "degisen": [{id, sayfa, eski, yeni}], "bulunamayan": [id]}"""
    veri = oku(yol)
    hedef = {}
    for oid, k in veri["oyunlar"].items():
        if isinstance(k, dict) and k.get("fpsKilidi") and k.get("sayfa"):
            hedef.setdefault(k["sayfa"], []).append(oid)
    basliklar = sorted(hedef)
    sonuc = {"sorulan": sum(len(v) for v in hedef.values()), "kalkan": [], "degisen": [], "bulunamayan": []}
    for i in range(0, len(basliklar), GRUP_BOYUTU):
        if i:
            bekle(BEKLEME)
        paket = basliklar[i:i + GRUP_BOYUTU]
        gelen = toplu_sor(paket, indir=indir)
        if gelen is None:
            sonuc["bulunamayan"] += [oid for b in paket for oid in hedef[b]]
            continue
        for b in paket:
            for oid in hedef[b]:
                eski = veri["oyunlar"][oid]
                es = gelen.get(b)
                if not es or not _eslesiyor_mu({"id": int(oid), "ad": b}, es[1]):
                    sonuc["bulunamayan"].append(oid)
                    continue
                yeni = _kayit_olustur(es[1], bugun)
                if yeni.get("fpsKilidi") is None:
                    sonuc["kalkan"].append({"id": oid, "sayfa": b, "eski": eski["fpsKilidi"]})
                elif yeni["fpsKilidi"] != eski["fpsKilidi"]:
                    sonuc["degisen"].append({"id": oid, "sayfa": b, "eski": eski["fpsKilidi"], "yeni": yeni["fpsKilidi"]})
                veri["oyunlar"][oid] = yeni
    yaz(veri, yol)
    return sonuc


def fps_kilitleri(yol=DOSYA):
    """uygulama_verisi.py için: {"appid": 60, ...}."""
    sonuc = {}
    for a, k in oku(yol)["oyunlar"].items():
        v = k.get("fpsKilidi") if isinstance(k, dict) else None
        if isinstance(v, int) and not isinstance(v, bool) and v > 0:
            sonuc[str(a)] = v
    return sonuc


ELLE_KILIT = os.path.join(KOK, "data", "fps_kilidi.json")


def etkin_kilitler(yol=DOSYA, elle_yol=ELLE_KILIT):
    """Uygulamaya giden FPS kilitleri: PCGamingWiki önbelleği, üzerine elle girilen data/fps_kilidi.json
    "kilitler" (her zaman kazanır), sonra "haric"teki oyunlar çıkarılır. {"appid": 60, ...}"""
    try:
        with open(elle_yol, encoding="utf-8") as f:
            elle = json.load(f)
    except (OSError, ValueError):
        elle = {}
    sonuc = fps_kilitleri(yol)
    sonuc.update({str(k): v for k, v in (elle.get("kilitler") or {}).items()})
    for h in elle.get("haric") or []:
        sonuc.pop(str(h), None)
    return sonuc


def olcekleme_destegi(yol=DOSYA):
    """olcekleme_eslestir.py için: {"appid": ["dlss", "fsr", ...]}."""
    sonuc = {}
    for a, k in oku(yol)["oyunlar"].items():
        if not isinstance(k, dict):
            continue
        t = [x for x in (k.get("olc") or []) if x in TEKNOLOJILER]
        if t:
            sonuc[str(a)] = t
    return sonuc


def motorlar(yol=DOSYA):
    """{"appid": "Unreal Engine 5", ...}."""
    sonuc = {}
    for a, k in oku(yol)["oyunlar"].items():
        m = k.get("motor") if isinstance(k, dict) else None
        if isinstance(m, str) and m.strip():
            sonuc[str(a)] = m.strip()
    return sonuc


def _oyunlari_yukle():
    yol = os.path.join(KOK, "yayin", "oyunlar.json")
    if not os.path.exists(yol):
        yol = os.path.join(KOK, "flutter", "assets", "data", "oyunlar.json")
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="PCGamingWiki önbelleğini (data/pcgw.json) günceller")
    ap.add_argument("--en-fazla", type=int, default=None, help="En fazla kaç oyun sorulsun (varsayılan: tümü)")
    ap.add_argument("--kilitleri-yenile", action="store_true",
                    help="Sadece kilidi olan oyunları yeniden sor ve kilidi güncel kuralla çöz")
    args = ap.parse_args()
    bugun = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    if args.kilitleri_yenile:
        print(json.dumps(kilitleri_yenile(bugun), ensure_ascii=False, indent=1))
        raise SystemExit(0)
    oyunlar = sorted(_oyunlari_yukle(), key=lambda o: o.get("sira", 10 ** 9))
    sonuc = guncelle(oyunlar, bugun, en_fazla=args.en_fazla, sure_siniri=30 * 60)
    print(f"PCGamingWiki ({bugun}): {sonuc}")
