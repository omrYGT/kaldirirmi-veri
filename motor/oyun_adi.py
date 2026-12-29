"""
Oyun adı karşılaştırma: kullanıcının (ya da YouTube başlığının) yazdığı ad hangi oyun?

arac/gunluk.py oyun isteklerini bu kurallarla listeyle ve Steam aramasıyla karşılaştırır. Yanlış eşleşme, eşleşmemekten
kötüdür (istek sessizce kapanır): sayılar birebir aynı olmalı, yazım hatası payı dardır, iki oyun eşit yakınsa hiçbiri
seçilmez, "remake" / "remastered" kendiliğinden atılmaz (hangi oyunun yeniden yapım olduğunu TAKMA tablosu bilir).
"""
import functools
import hashlib
import re
import unicodedata

HARF = str.maketrans("ıİşŞğĞüÜöÖçÇ", "iissgguuoocc")
ROMA = {r: str(i) for i, r in enumerate(
    "ii iii iv v vi vii viii ix x xi xii xiii xiv xv xvi".split(), 2)}
# Yalnız baştaki kelime açılır. Birden çok seriye uyan kısaltmalar (ds, fs, tw) bilerek yok.
KISALTMA = {
    "cod": "call of duty", "gta": "grand theft auto", "cs": "counter strike", "re": "resident evil",
    "ac": "assassins creed", "nfs": "need for speed", "rdr": "red dead redemption", "gow": "god of war",
    "bf": "battlefield", "mgs": "metal gear solid", "ff": "final fantasy", "mk": "mortal kombat",
    "ets": "euro truck simulator", "ats": "american truck simulator", "dmc": "devil may cry", "tes": "elder scrolls",
    "tlou": "last of us", "aoe": "age of empires", "civ": "sid meiers civilization", "hoi": "hearts of iron",
    "mw": "call of duty modern warfare", "bo": "call of duty black ops", "msfs": "microsoft flight simulator",
    "kcd": "kingdom come deliverance", "hl": "half life", "fnaf": "five nights at freddys",
}
# Serinin ilk oyunu "1" ile istenmiş ama adında 1 yok (kural değil, tek tek doğrulandı: "god of war 1" gibi adlarda
# aynı adlı yeni oyun başka bir oyundur)
OZEL = {"internet cafe simulator 1": "internet cafe simulator"}
BAGLAC = {"of", "and", "in", "to", "at", "on", "for"}
# Listedeki adın sonundan atılan sürüm ekleri ("remastered" ve "remake" ayrı oyun olabilir: atılmaz)
SURUM_EKI = re.compile(
    r" (?:(?:definitive|complete|ultimate|gold|deluxe|special|enhanced|maximum|premium|anniversary|windows|legendary"
    r"|game of year|directors cut) edition|game of year|goty|directors cut)$")
# Video başlığında oyun adından sonra gelen yorum sözcükleri
YORUM = set("""performance performs performing graphics visuals stutter stutters stuttering stuttery optimization
optimisation optimized optimised unoptimized benchmark benchmarks fps framerate looking looks runs amazing terrible
terribly horrible horribly gorgeous stunning unplayable playable gameplay""".split())
BOS_SON = set("the a an and is are with in on of its has very so this still".split())


def sadele(metin):
    """Küçük harf, Türkçe ve aksanlı harfler sade, yalnız harf / rakam, tek boşluk: "Assassin’s Creed®: II" -> "assassins creed ii"."""
    m = unicodedata.normalize("NFKD", (metin or "").translate(HARF).lower().replace("™", "").replace("®", ""))
    m = "".join(c for c in m if not unicodedata.combining(c))
    m = re.sub(r"['’‘`´]", "", m).replace("&", " and ")
    m = re.sub(r"(?<=\b[^\W\d_])\.(?=[^\W\d_]\b)", "", m)     # "s.t.a.l.k.e.r." -> "stalker."
    return " ".join(re.sub(r"[^\w\s]|_", " ", m).split())


def ozet(metin):
    """data/oyun_istekleri.json anahtarı: sadeleştirilmiş adın SHA-256 özetinin ilk 16 karakteri. Depo herkese açık;
    kullanıcının yazdığı metin dosyaya yazılmaz. sadele() değişirse eski kayıtlar tanınmaz (oyunlar yeniden aranır)."""
    return hashlib.sha256(sadele(metin).encode("utf-8")).hexdigest()[:16]


def anahtar(metin):
    """Karşılaştırma anahtarı: rakam harften ayrılır, Roma rakamı Arap rakamı olur, "the" atılır."""
    m = re.sub(r"(?<=[^\W\d])(?=\d)|(?<=\d)(?=[^\W\d])", " ", sadele(metin)).split()
    k = []
    for i, t in enumerate(m):
        if i and t in ROMA:
            t = ROMA[t]
        elif i and t == "i" and (i == len(m) - 1 or m[i - 1] in ("part", "chapter", "episode")):
            t = "1"
        k.append(t)
    return " ".join([t for t in k if t != "the"] or k)


def acik(metin):
    """Baştaki kısaltması açılmış anahtar: "gta iii" -> "grand theft auto 3", "cod mw2" -> "call of duty modern warfare 2"."""
    k = anahtar(metin).split()
    if not k:
        return ""
    for kisa in KISALTMA:       # bitişik Roma rakamı: "gtav", "ffxvi"
        if k[0].startswith(kisa) and k[0][len(kisa):] in ROMA and (len(kisa) > 2 or kisa in ("ff", "bf", "mk")):
            k[:1] = [kisa, ROMA[k[0][len(kisa):]]]
            break
    a = " ".join([KISALTMA.get(k[0], k[0]), *k[1:]])
    a = re.sub(r"^(call of duty) (mw|bo)\b", lambda m: KISALTMA[m[2]], a)
    return OZEL.get(a, a)


def bicimler(metin):
    """Adın denenecek yazılışları: yazıldığı gibi, kısaltması açık, üst üste tekrarlanan kelime tek ("call call of duty")."""
    a = acik(metin)
    return [b for b in dict.fromkeys((anahtar(metin), a, re.sub(r"\b(\w+)( \1\b)+", r"\1", a))) if b]


def youtube_kirp(ad):
    """YouTube başlığından çıkarılan addan sondaki yorumu atar: "days gone amazing graphics" -> "days gone". Yorum
    sözcüğü yoksa ya da geriye ad kalmıyorsa ("the amazing") metin aynen döner. Adın "listedeki bir oyunla başlaması"
    yetmez: "doom the dark ages" DOOM, "killing floor 3" Killing Floor değildir."""
    k = sadele(ad).split()
    son = next((i for i, t in enumerate(k) if i and t in YORUM), None)
    k = k[:son] if son else []
    while k and k[-1] in BOS_SON:
        k.pop()
    return " ".join(k) or ad


@functools.lru_cache(maxsize=None)
def _ses(k):
    """Türkçe okunuşla yazılan adlar için: "korsa" = "corsa", "trakmania" = "trackmania", "aseta" ~ "assetto"."""
    k = re.sub(r"ck|c(?![heiy])|q", "k", k).replace("ph", "f").replace("w", "v")
    return re.sub(r"(.)\1+", r"\1", k)


@functools.lru_cache(maxsize=200_000)
def uzaklik(a, b):
    """Damerau-Levenshtein (yan yana iki harfin yer değişmesi 1)."""
    onceki2, onceki = None, list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        satir = [i]
        for j, y in enumerate(b, 1):
            d = min(onceki[j] + 1, satir[j - 1] + 1, onceki[j - 1] + (x != y))
            if i > 1 and j > 1 and x == b[j - 2] and a[i - 2] == y:
                d = min(d, onceki2[j - 2] + 1)
            satir.append(d)
        onceki2, onceki = onceki, satir
    return onceki[-1]


def adlar(oyunlar, takma, sira):
    """{anahtar: appid}. oyunlar: [(appid, ad)], takma: {appid: [takma ad]}, sira: {appid: popülerlik sırası}.
    Öncelik: tam ad, takma ad, sürüm eki atılmış ad. Aynı ad birden çok oyundaysa en popüleri."""
    oyunlar = sorted(oyunlar, key=lambda o: sira.get(o[0], 10 ** 9))
    s = {}
    for appid, ad in oyunlar:
        s.setdefault(anahtar(ad), appid)
    for appid, _ in oyunlar:
        for t in takma.get(appid, ()):
            for b in (anahtar(t), acik(t)):
                s.setdefault(b, appid)
    for appid, ad in oyunlar:
        k = anahtar(ad)
        while (m := SURUM_EKI.search(k)):
            k = k[:m.start()]
        s.setdefault(k, appid)
    s.pop("", None)
    return s


class Dizin:
    """Listedeki adlarda arama ({ad: appid} sözlüğünden kurulur)"""

    def __init__(self, liste):
        self.ad, self.bitisik, self.ses, self.uzunluk, self.bas, self.kelimeler = {}, {}, {}, {}, {}, set()
        for ad, appid in liste.items():
            self.ad.setdefault(anahtar(ad), appid)
        for ad, appid in self.ad.items():
            k = tuple(ad.split())
            self.bitisik.setdefault("".join(k), set()).add(appid)
            self.ses.setdefault("".join(map(_ses, k)), set()).add((len(k), appid))
            self.uzunluk.setdefault(len(k), []).append((k, appid))
            self.kelimeler.update(k)
            for n in range(1, len(k) + 1):
                self.bas.setdefault(n, set()).add(k[:n])

    def _kelime(self, a, b):
        """İstekteki a, listedeki b'nin yazım hatası mı? Hata sayısı ya da None."""
        if a == b:
            return 0
        if a.isdigit() or b.isdigit():
            return None
        if b in BAGLAC:
            return 1 if uzaklik(a, b) == 1 else None
        if min(len(a), len(b)) >= 4 and (a + "s" == b or b + "s" == a):
            return 1
        if a in self.kelimeler:
            return None         # başka oyunların adında geçen gerçek bir kelime: yazım hatası değil
        if min(len(a), len(b)) < 4:     # "bum simulator", "bus simulator" değildir; yalnız son harfi eksikse
            return 1 if len(a) == 3 and len(b) == 4 and b.startswith(a) else None
        sa, sb = _ses(a), _ses(b)
        if abs(len(sa) - len(sb)) > 2:
            return None
        u = uzaklik(sa, sb)
        if u <= 1:
            return u
        if u == 2 and a[0] == b[0] and len(a) >= 6 and sorted(a) == sorted(b):
            return 1            # iki harf yer değiştirmiş: "volarant"
        return 2 if u == 2 and min(len(a), len(b)) >= 8 else None

    def _hata(self, istek, ad):
        """İki eşit uzunluktaki kelime dizisi arasındaki yazım hatası sayısı; sınırı aşarsa None."""
        uzun = sum(map(len, istek))
        if uzun < 6:
            return None         # yarım ve çok kısa adlar ("asett", "halfh") zorlanmaz
        sinir, toplam = 1 if uzun < 12 else 2, 0
        for a, b in zip(istek, ad):
            h = self._kelime(a, b)
            if h is None or toplam + h > sinir:
                return None
            toplam += h
        return toplam

    def _yakin(self, istek):
        en, bulunan = 9, set()
        for ad, appid in self.uzunluk.get(len(istek), ()):
            h = self._hata(istek, ad)
            if h is not None and h <= en:
                if h < en:
                    en, bulunan = h, set()
                bulunan.add(appid)
        return bulunan

    def bul(self, metin):
        """Listedeki oyunun appid'i; yoksa ya da birden çok oyuna eşit yakınsa None."""
        yazilislar = bicimler(metin)
        for b in yazilislar:
            if b in self.ad:
                return self.ad[b]
        for b in yazilislar:
            k = tuple(b.split())
            duz = "".join(k)
            # Kelimeleri farklı yerden bölünmüş ad ("san andreas" / "sanandreas"); aynı yerden bölünmüşse _yakin bakar
            bolunmus = {a for n, a in self.ses.get("".join(map(_ses, k)), ()) if n != len(k)} if len(duz) >= 8 else ()
            for aday in (self.bitisik.get(duz, ()) if len(duz) >= 4 else (), bolunmus, self._yakin(k)):
                if aday:
                    return next(iter(aday)) if len(aday) == 1 else None
        return None

    def duzelt(self, metin):
        """Steam'de aranacak, yazımı düzeltilmiş ad: başı listedeki adlardan yalnız birinin başına uyuyorsa o yazılışla
        ("cod modrn warfare 3" -> "call of duty modern warfare 3"). Uymuyorsa kısaltması açık ad."""
        k = tuple(acik(metin).split())
        for n in range(len(k), 0, -1):
            hatalar = {}
            for ad in self.bas.get(n, ()):
                h = self._hata(k[:n], ad)
                if h is not None:
                    hatalar.setdefault(h, set()).add(ad)
            if hatalar:
                en = hatalar[min(hatalar)]
                return " ".join((*(next(iter(en)) if len(en) == 1 else k[:n]), *k[n:]))
        return " ".join(k)
