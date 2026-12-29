"""
Kaldırır Mı? - Parça (ekran kartı / işlemci) isteklerini işleme
---------------------------------------------------------------
Uygulamadan istenen parça Supabase'deki "parca_istekleri" tablosuna düşer (sunucu/parca_istegi.sql). Bu betik oyun
istekleriyle aynı iş akışında, ayrı adımda çalışır (.github/workflows/oyun_istegi.yml):  python arac/parca_istegi.py

  1. Son 30 günün isteklerini okur. Sunucu yalnız sadeleştirilmiş adı (marka ve ekler atılmış, küçük harf, boşluksuz)
     ve kaç kişinin istediğini verir.
  2. Parça listemizdeyse ekleme yok: "arama bulamadı" sayacı (data/rapor/parca_istegi.json).
  3. data/parca_katalogu.json'da tek ve kesin eşleşme varsa parça data/yeni_parcalar.json'a taşınır, kalıcı numara
     alır, yayin/ yeniden üretilir. Yeni ayrı ekran kartı YouTube FPS okuyucusunun öncelikli listesine de girer.
  4. Kesin eşleşme yoksa harf farkına bakılır (Eslestirici.yakin). Tek model en yakınsa o parça sayılır.
  5. Kalanlar ve kataloğun "onay" bekleyen parçaları otomatik seçilmez: istek onay kuyruğunda kalır.
  6. Otomatik eklenen AMD işlemcinin Windows'ta görünen adı data/amd_adlari.json'da yoksa uygulama onu bilgisayarda
     tanıyamayabilir: her çalıştırmada raporda ("windows_adi_eksik") ve özette listelenir. Ad uydurulmaz, elle eklenir.

GİZLİLİK: depo ve Actions kayıtları herkese açık. Kullanıcının yazdığı metin, sadeleştirilmiş hali ve cihaz kimliği
hiçbir dosyaya ya da çıktıya YAZILMAZ; yalnız bizim listemizdeki / kataloğumuzdaki adlar ve sayılar yazılır. Kuyruk
yalnız Supabase'dedir (sunucu/parca_onay_kuyrugu.sql). Metin hiçbir yapay zekâ servisine (Gemini dahil) gönderilmez.
"""
import datetime
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gunluk as G  # noqa: E402

EN_FAZLA_EKLEME = 10   # bir çalıştırmada listeye eklenen parça; kalanlar sonraki çalıştırmada
ISTEK_GUN = 30         # sunucudan okunan istek penceresi (gün)
TURLER = ("gpu", "cpu")
# Windows'ta adına uygulamanın atamadığı bir ek ("w/ Radeon 780M Graphics", "Eight-Core Processor") yazılan AMD aileleri
EKLI_AD = re.compile(r"Ryzen AI |Ryzen \d (7\d4\d(U|HS?)|8[5-9]\d\dG|8\d4\d(U|HS?)|2\d\d|[12]\d00X?)$|AMD (FX|A\d+)-|Athlon X4")

# --- Sadeleştirme: sunucudaki public.parca_sade ile AYNI kurallar, aynı sırayla (ortak örnekler:
# sunucu/parca_sade_ornek.json). Biri değişirse öteki de değişmeli.
HARF = str.maketrans("ABCDEFGHIJKLMNOPQRSTUVWXYZıİşŞğĞüÜöÖçÇ", "abcdefghijklmnopqrstuvwxyziissgguuoocc")
LAPTOP = r"\b(laptop|notebook|dizustu|mobile)[a-z]*\b"
KURALLAR = {
    "gpu": [(re.compile(d), y) for d, y in (
        (r"\((r|tm|c)\)", " "),
        (r"[^a-z0-9]+", " "),
        (r"\bmax q\b", "maxq"),
        (r"\b(nvidia|geforce|radeon|intel|amd)+", " "),
        (r"\b\d{1,5} ?[gm]b\b", " "),
        (r"\b(\d{1,2}g|\d{2,3} ?bit|g?ddr\d?[a-z]?)\b", " "),
        (r"\b(\d*00) series\b", r"\1series"),           # "HD 5400 Series" tek kart değil, aile adı
        (LAPTOP, " "),
        (r"\b(ati|tm|graphics|graphic|gpu|vga|ekran|karti|kart|with|design|series|msi|asus|gigabyte|zotac|palit|evga"
         r"|sapphire|xfx|powercolor|pny|gainward|inno3d|asrock|galax|colorful|sparkle|afox|ventus|gaming|dual|tuf|rog"
         r"|strix|eagle|aorus|windforce|twin|oc|phoenix|pulse|nitro|red|devil|challenger|jetstream|trio|suprim|aero"
         r"|mech|armor|amp|trinity|founders|edition)\b", " "),
        (r"\brx vega\b", "vega"),
        (r" +", ""))],
    "cpu": [(re.compile(d), y) for d, y in (
        (r"\((r|tm|c)\)", " "),
        (r"@.*$", " "),
        (r"\b(with|radeon)\b.*$", " "),
        (r"\d+([.,]\d+)? ?[gm]hz\b", " "),
        (r"\b\d{1,2}(th|st|nd|rd|\.)? (gen|nesil)\b", " "),
        (r"[^a-z0-9]+", " "),
        (r"\b(intel|amd)+", " "),
        (r"\b(\d{1,2}|dual|triple|quad|six|eight|twelve|sixteen) ?core\b", " "),
        (r"\bcore(i[3579]|2|ultra)", r" \1"),
        (LAPTOP, " "),
        (r"\b(processor|cpu|apu|islemci|islemcisi|core|cores|tm)\b", " "),
        (r" +", " "),
        # Eski Core i: Windows "i7 CPU Q 720" der, modelin adı i7-720QM
        (r"\b(i[357]) x (9[24]0)\b", r"\1 \2xm"),
        (r"\b(i[357]) ([qul]) (\d{3})\b", r"\1 \3\2m"),
        (r"\b(i[357]) ([mksx]) (\d{3})\b", r"\1 \3\2"),
        (r" +", ""))],
}


def sade(metin, tur):
    """Parça adının karşılaştırma anahtarı: "NVIDIA GeForce RTX 3060 Ti 8GB" -> "rtx3060ti"."""
    m = (metin or "").translate(HARF)
    for desen, yeni in KURALLAR[tur]:
        m = desen.sub(yeni, m)
    return m


def laptop_mu(metin):
    """Ad laptop sürümü olduğunu açıkça söylüyor mu?"""
    return bool(re.search(LAPTOP, re.sub(r"[^a-z0-9]+", " ", (metin or "").translate(HARF))))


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


# Yalnız model numarası yazılınca ("3060", "M330", "E8400") tek modelse eşleşsin diye atılan seri adları
SERI = {
    "gpu": re.compile(r"^(?:rtx|gtx|gts|gt|rx|hd|uhd|arc|r[579])(?=[a-z]?\d{3})"),
    "cpu": re.compile(r"^(?:i[3579]|ryzen[3579](?:pro)?|ultra[3579]|2duo|2quad|pentium(?:gold|silver)?|celeron|xeon|fx"
                      r"|athlon(?:iix[234])?|phenomiix[2346])(?=[a-z]?\d{3})"),
}


# Onay kuyruğunda kalma nedeni -> Summary'deki adı
KUYRUK_NEDENLERI = {
    "model_yok": "Model numarası yok", "cok_model": "Birden çok modele uyuyor", "marka": "Markası belirsiz",
    "onay": "Katalogda var, onay bekliyor", "bilgisi_yok": "Gerçek parça ama katalogda bilgisi yok",
    "benzeri_yok": "Hiç benzeri yok",
}


class Eslestirici:
    """Sadeleştirilmiş ad -> ("listede", parça) | ("ekle", katalog kaydı) | ("kuyruk", None)

    Model = sadeleştirilmiş ad: aynı modelin bellek ve laptop sürümleri tek modeldir. "bilinen": kaynaklarda geçen ama
    kataloğa giremeyen gerçek adlar; başka bir modelin yazım hatası sanılmasınlar diye tutulur."""

    def __init__(self, parcalar, katalog):
        self.model, self.takma, self.kisa, self.ekler = {}, {}, {}, {}
        for tur in TURLER:
            m = {}
            for yer, kayitlar in (("liste", parcalar[tur]), ("katalog", katalog[tur])):
                for p in kayitlar:
                    m.setdefault(sade(p["ad"], tur), {"liste": [], "katalog": []})[yer].append(p)
            for ad in katalog.get("bilinen", {}).get(tur, []):
                m.setdefault(ad, {"liste": [], "katalog": []})
            takma = {}
            for eski, yeni in parcalar.get("eskiAdlar", {}).items():
                if sade(yeni, tur) in m:
                    takma.setdefault(sade(eski, tur), sade(yeni, tur))
            for p in katalog[tur]:
                for ad in (*p.get("diger_adlar", []), *G.parca_uret.amd_adlari(p["ad"])):
                    takma.setdefault(sade(ad, tur), sade(p["ad"], tur))
            for a in m:
                if a.endswith("super"):
                    takma.setdefault(a[:-4], a)          # "1660s"
            kisa = {}
            for a in m:
                k = SERI[tur].sub("", a)
                if k != a:
                    kisa.setdefault(k, set()).add(a)
            self.model[tur], self.kisa[tur] = m, kisa
            self.takma[tur] = {a: b for a, b in takma.items() if a not in m}
            # Üretilen AMD adındaki "w/" artığı ("ryzen78745hsw") seri eki değildir; yazım hatası kuralını değiştirmesin
            amd = {sade(ad, tur) for l in G.parca_uret.AMD_ADLARI.values() for ad in l}
            self.ekler[tur] = {e for a in (*m, *(self.takma[tur].keys() - amd)) for e in re.findall("[a-z]+", a)}

    def _sec(self, tur, anahtar, laptop):
        """Modelin listedeki / katalogdaki uygun sürümü. Sunucu markayı silerek gönderir ("GeForce 820M" ve "Radeon 820M":
        "820m"); aynı adın listede olmayan bir markası katalogdaysa hangisinin istendiği bilinemez: kuyruk."""
        m = self.model[tur][anahtar]
        listede, katalogda = ({p["marka"] for p in m[yer]} for yer in ("liste", "katalog"))
        if katalogda - listede and len(listede | katalogda) > 1:
            return "kuyruk", None

        def uygun(kayitlar, lap):
            return [p for p in kayitlar if tur == "cpu" or p.get("dahili") or bool(p["laptop"]) == lap]

        for yer, lap in (("liste", laptop), ("katalog", laptop), ("liste", not laptop), ("katalog", not laptop)):
            adaylar = sorted(uygun(m[yer], lap), key=lambda p: not p.get("yaygin"))
            if yer == "liste" and adaylar:
                return "listede", adaylar[0]
            if adaylar:
                # "Laptop" denmiş ama katalogda yalnız masaüstü sürümü var: aynı parça olduğu kesin değil
                kesin = len(adaylar) == 1 and not adaylar[0].get("onay") and not (laptop and lap != laptop)
                return ("ekle", adaylar[0]) if kesin else ("kuyruk", None)
        return "kuyruk", None

    def kesin(self, tur, ad):
        """Adın tam karşılığı olan modeller (birden çoksa belirsiz)"""
        if ad in self.model[tur]:
            return {ad}
        if ad in self.takma[tur]:
            return {self.takma[tur][ad]}
        ryzen = re.fullmatch(r"r([3579]\d{4}[a-z0-9]*)", ad) if tur == "cpu" else None     # "R5 5600": Ryzen 5 5600
        if ryzen:
            return self.kesin(tur, "ryzen" + ryzen[1])
        return self.kisa[tur].get(ad, set())

    def yakin(self, tur, ad):
        """Yazım hatası: en yakın modeller. Fark en çok 1, 7 karakterden uzun adda 2; rakamlarda her zaman en çok 1.
        Bilinen bir seri / ek (ör. "gtx", "m", "x3d") adayda yoksa bu yazım hatası değil başka modeldir."""
        rakam = "".join(re.findall(r"\d", ad))
        if len(ad) < 4 or len(rakam) < 2:
            return set()
        ekler = {e for e in re.findall("[a-z]+", ad) if e in self.ekler[tur]}
        en_iyi, bulunan = 2 if len(ad) > 7 else 1, set()
        for a in self.model[tur]:
            if abs(len(a) - len(ad)) > en_iyi or not ekler <= set(re.findall("[a-z]+", a)):
                continue
            u = uzaklik(ad, a)
            if u > en_iyi or uzaklik(rakam, "".join(re.findall(r"\d", a))) > 1:
                continue
            if u < en_iyi:
                en_iyi, bulunan = u, set()
            bulunan.add(a)
        return bulunan

    def _model(self, tur, ad, laptop, alg_ad, alg_laptop):
        """İsteğin gösterdiği tek model: (anahtar, laptop mu); yoksa ya da belirsizse None"""
        adaylar = (self.kesin(tur, ad) or self.yakin(tur, ad)) if ad else set()
        if len(adaylar) == 1:
            return next(iter(adaylar)), laptop
        # Algılanan ad, yalnız yazılan metin parça adı değilse ("ekran kartım") ya da belirsiz modellerden birini
        # doğruluyorsa kullanılır; açıkça başka bir parça yazılmışsa istek kuyruğa kalır
        alg = self.kesin(tur, alg_ad) if alg_ad else set()
        if len(alg) == 1 and (alg <= adaylar or len(re.findall(r"\d", ad)) < 3):
            return next(iter(alg)), alg_laptop
        return None

    def bul(self, tur, ad, laptop=False, alg_ad="", alg_laptop=False):
        """ad: kullanıcının yazdığı; alg_ad: uygulamanın bilgisayarda algıladığı (ikisi de sadeleştirilmiş)."""
        model = self._model(tur, ad, laptop, alg_ad, alg_laptop)
        return self._sec(tur, *model) if model else ("kuyruk", None)

    def kuyruk_nedeni(self, tur, ad, laptop=False, alg_ad="", alg_laptop=False):
        """bul "kuyruk" dediyse nedeni (KUYRUK_NEDENLERI anahtarı)."""
        model = self._model(tur, ad, laptop, alg_ad, alg_laptop)
        if model:
            m = self.model[tur][model[0]]
            listede, katalogda = ({p["marka"] for p in m[yer]} for yer in ("liste", "katalog"))
            if katalogda - listede and len(listede | katalogda) > 1:
                return "marka"
            return "onay" if m["katalog"] else "bilgisi_yok"
        if len(re.findall(r"\d", ad)) < 2:
            return "model_yok"
        return "cok_model" if len(self.kesin(tur, ad) or self.yakin(tur, ad)) > 1 else "benzeri_yok"


# --- Dosyalar

def katalog_yaz(veri, yol=None):
    """data/parca_katalogu.json (ya da yol): her parça tek satırda (değişiklikler git'te okunabilsin)"""
    def satirlar(liste):
        return "[" + ",".join("\n  " + json.dumps(x, ensure_ascii=False) for x in liste) + "\n ]"

    alanlar = [f' {json.dumps(a)}: {satirlar(d) if a in TURLER else json.dumps(d, ensure_ascii=False)}'
               for a, d in veri.items()]
    with open(yol or os.path.join(G.DATA, "parca_katalogu.json"), "w", encoding="utf-8", newline="\n") as f:
        f.write("{\n" + ",\n".join(alanlar) + "\n}\n")


def _yaz_degistiyse(yol, veri):
    if G.oku(yol, None) != veri:
        os.makedirs(os.path.dirname(yol), exist_ok=True)
        G.yaz(yol, veri)


def gecici_fk(puan, kartlar):
    """Yeni kartın karma model çarpanı (günlük kalibrasyona kadar): 1, ama düzeltilmiş güç sırası bozulmayacak kadar."""
    us = 0.9   # motorun kart puanı üssü (motor/karma_model.py US)
    alt = max((g["puan"] ** us * g.get("fk", 1.0) for g in kartlar if g["puan"] <= puan), default=0)
    ust = min((g["puan"] ** us * g.get("fk", 1.0) for g in kartlar if g["puan"] >= puan), default=float("inf"))
    return round(min(max(1.0, alt / puan ** us), ust / puan ** us), 3)


def windows_adi_eksik(cpular):
    """Ekli ad bildiren ailelerden, Windows adı data/amd_adlari.json'da olmayan işlemciler: [ad]"""
    return [c["ad"] for c in cpular if EKLI_AD.search(c["ad"]) and not G.parca_uret.amd_adlari(c["ad"])]


def listeye_tasi(tur, parca, katalog, parcalar, bugun):
    """Katalog kaydını data/yeni_parcalar.json'a (listeye) taşır. YouTube FPS işi yeni ekran kartını oradan görüp
    data/youtube/oncelikli_kartlar.json'a kendisi ekler: iki iş aynı dosyayı yazıp push'ta çakışmasın."""
    yol = os.path.join(G.DATA, "yeni_parcalar.json")
    yeni = G.oku(yol, {"gpu": [], "cpu": []})
    kayit = {a: d for a, d in parca.items() if a not in ("hesap", "yil", "kaynak")}
    kaynaklar = ", ".join(f"{a} {d}" for a, d in parca["hesap"]["kaynaklar"].items())
    kayit.update(kaynak=f"Parça kataloğu: {kaynaklar} (kıyas: {', '.join(parca['hesap']['komsular'][:3])})",
                 eklenme=bugun, katalog=True)
    yeni[tur].append(kayit)
    katalog_yaz(yeni, yol)
    katalog[tur] = [p for p in katalog[tur] if p is not parca]
    katalog_yaz(katalog)
    if tur == "gpu":
        kyol = os.path.join(G.DATA, "karma_katsayilari.json")
        karma = G.oku(kyol, None)
        if karma and karma.get("kart"):
            karma["kart"][parca["ad"]] = gecici_fk(parca["puan"], parcalar["gpu"])
            G.yaz(kyol, karma)


# --- İş

ANAHTAR = ("tur", "sade", "laptop", "alg_sade", "alg_laptop")


def _gecerli(satir):
    """Sunucu satırı -> temiz istek ya da None (beklenmeyen alanlar ve biçimler atılır)"""
    if not isinstance(satir, dict) or satir.get("tur") not in TURLER or not isinstance(satir.get("kisi"), int):
        return None
    ad, alg = satir.get("sade"), satir.get("alg_sade") or ""
    if not all(isinstance(x, str) and re.fullmatch(r"[a-z0-9]{0,40}", x) for x in (ad, alg)) or not (ad or alg):
        return None
    return {"tur": satir["tur"], "sade": ad, "laptop": satir.get("laptop") is True, "alg_sade": alg,
            "alg_laptop": satir.get("alg_laptop") is True, "kisi": satir["kisi"]}


def istekleri_isle(satirlar, bugun):
    """Dönüş: {"istek", "eklenen": [ad], "kuyrukta": sayı, "nedenler": {neden: sayı}, "surum": yeni sürüm ya da None,
    "adsiz": Windows adı eksik otomatik işlemciler}"""
    parcalar = G.oku(os.path.join(G.YAYIN, "parcalar.json"), {"gpu": [], "cpu": [], "eskiAdlar": {}})
    katalog = G.oku(os.path.join(G.DATA, "parca_katalogu.json"), {"gpu": [], "cpu": []})
    kayitli = G.oku(os.path.join(G.DATA, "yeni_parcalar.json"), {"gpu": [], "cpu": []})
    sinir = (datetime.date.fromisoformat(bugun) - datetime.timedelta(days=ISTEK_GUN)).isoformat()
    # Bu pencerede katalogdan eklenen parçanın isteği eklenmeden önce yapılmıştır: "arama bulamadı" sayılmaz
    taze = {(t, p["ad"]) for t in TURLER for p in kayitli[t] if p.get("katalog") and p["eklenme"] >= sinir}
    e = Eslestirici(parcalar, katalog)
    istekler = [s for s in map(_gecerli, satirlar) if s]
    eklenen, bulunamayan, sonuclar, nedenler = {}, {}, [], dict.fromkeys(KUYRUK_NEDENLERI, 0)
    for s in istekler:
        durum, p = e.bul(s["tur"], s["sade"], s["laptop"], s["alg_sade"], s["alg_laptop"])
        if durum == "ekle":
            anahtar = (s["tur"], p["ad"])
            if anahtar not in eklenen and len(eklenen) >= EN_FAZLA_EKLEME:
                continue
            eklenen[anahtar] = p
            sonuc = "eklendi"
        elif durum == "listede":
            sonuc = "eklendi" if (s["tur"], p["ad"]) in taze else "listede"
            if sonuc == "listede":
                bulunamayan[(s["tur"], p["ad"])] = bulunamayan.get((s["tur"], p["ad"]), 0) + s["kisi"]
        else:
            sonuc = "kuyrukta"
            nedenler[e.kuyruk_nedeni(s["tur"], s["sade"], s["laptop"], s["alg_sade"], s["alg_laptop"])] += 1
        sonuclar.append({**{a: s[a] for a in ANAHTAR}, "sonuc": sonuc})
    surum, kuyrukta = None, sum(nedenler.values())
    if eklenen:
        for (tur, _), p in eklenen.items():
            listeye_tasi(tur, p, katalog, parcalar, bugun)
        onceki = G.oku(os.path.join(G.YAYIN, "surum.json"), {}).get("surum")
        G.oyun_listesini_yaz()
        G.oyun_listesini_yaz(kalibrasyon_sonra=True)
        yeni = G.oku(os.path.join(G.YAYIN, "surum.json"), {}).get("surum")
        surum = yeni if yeni != onceki else None
    otomatik = [p for p in G.oku(os.path.join(G.DATA, "yeni_parcalar.json"), {}).get("cpu", []) if p.get("katalog")]
    adsiz = windows_adi_eksik(otomatik)      # elle eklenenin eksik adını test yakalar (arac/test_parca_istegi.py)
    ryol = os.path.join(G.DATA, "rapor", "parca_istegi.json")
    tum = G.oku(ryol, {}).get("eklenen", []) + [{"tur": t, "ad": a, "puan": p["puan"], "tarih": bugun}
                                               for (t, a), p in eklenen.items()]
    _yaz_degistiyse(ryol, {
        "aciklama": "Parça istekleri (arac/parca_istegi.py). arama_bulamadi: parça listede olduğu halde istenmiş (son 30"
                    " gün, kişi sayısı). windows_adi_eksik: otomatik eklenen, Windows'ta görünen adı data/amd_adlari.json'a"
                    " yazılması gereken işlemciler. Yalnız bizim parça adlarımız ve sayılar; kullanıcı metni yazılmaz.",
        "arama_bulamadi": [{"tur": t, "ad": a, "kisi": n}
                           for (t, a), n in sorted(bulunamayan.items(), key=lambda x: (-x[1], x[0]))],
        "windows_adi_eksik": adsiz, "kuyrukta": kuyrukta, "eklenen": tum})
    if sonuclar:
        G._supabase_cagir("parca_sonuc_yaz", {"p_sonuclar": sonuclar})
    return {"istek": len(istekler), "eklenen": [f"{a} ({p['puan']:g} puan)" for (_, a), p in eklenen.items()],
            "arama": sum(bulunamayan.values()), "kuyrukta": kuyrukta, "nedenler": nedenler, "surum": surum,
            "adsiz": adsiz}


def main(bugun=None):
    bugun = bugun or datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    satirlar = G._supabase_cagir("parca_istekleri_ozeti", {"p_gun": ISTEK_GUN})
    if not isinstance(satirlar, list):
        print("Parça istekleri okunamadı (sunucuya ulaşılamadı ya da sunucu/parca_istegi.sql henüz çalıştırılmadı)")
        return 0
    try:
        s = istekleri_isle(satirlar, bugun)
    except Exception as hata:  # noqa: BLE001 - hata metni kullanıcı verisi taşıyabilir: yalnız türü yazılır
        print(f"Parça istekleri işlenemedi: {type(hata).__name__}")
        return 1
    ozet = [f"## Parça istekleri ({bugun})",
            f"- Farklı istek (son {ISTEK_GUN} gün): {s['istek']}",
            f"- Eklenen: {len(s['eklenen'])}" + (f" ({', '.join(s['eklenen'])})" if s["eklenen"] else ""),
            f"- Listede olduğu halde istenen: {s['arama']} kişi (parçalar: data/rapor/parca_istegi.json)",
            f"- Onay kuyruğunda: {s['kuyrukta']} (adlar yalnız Supabase'de: sunucu/parca_onay_kuyrugu.sql)",
            *(f"  - {KUYRUK_NEDENLERI[n]}: {k}" for n, k in s["nedenler"].items() if k),
            *([f"- Windows adı eksik (data/amd_adlari.json'a eklenmeli): {', '.join(s['adsiz'])}"] if s["adsiz"] else []),
            f"- Yeni liste sürümü: {s['surum'] or 'değişmedi'}"]
    print("\n".join(ozet))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("\n".join(ozet) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
