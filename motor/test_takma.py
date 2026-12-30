"""
Uygulamadaki oyun araması (kaldirirmi/lib/motor/modeller.dart: aramaNormal, kisaltmalarUret, Oyun.aramayaUyar) ile
takma adlar (uygulama_verisi.TAKMA, arama_takma, rakamli_ad). Arama kuralının Python kopyası burada; uygulamadaki değişirse bu da
değişmeli. Ağa çıkılmaz, dosya yazılmaz. Kullanım:  python motor/test_takma.py
"""
import json
import os
import re
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gorunen_ad  # noqa: E402
import uygulama_verisi as U  # noqa: E402

DATA = os.path.join(U.KOK, "data")
HARF = str.maketrans("ıİşŞğĞüÜöÖçÇ", "iissgguuoocc")
ROMA = {"i": "1", "ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6", "vii": "7", "viii": "8", "ix": "9", "x": "10"}


def normal(s):
    return re.sub(r"[^a-z0-9]", "", s.translate(HARF).lower())


def kisaltmalar(ad):
    k = [x for x in re.split(r"[^a-z0-9]+", re.sub("[’'®™]", "", ad.lower())) if x]
    if len(k) < 2:
        return set()
    return {"".join(x if x.isdigit() else ROMA[x] if roma and i and x in ROMA else x[0] for i, x in enumerate(k))
            for roma in (True, False)}


def uyar(q, ad, takma):
    q = normal(q)
    return q in normal(ad) or len(q) >= 2 and any(k.startswith(q) or len(q) >= 3 and q in k
                                                  for k in kisaltmalar(ad) | {normal(t) for t in takma})


def liste():
    """Yayına giren oyunlar: [(appid, görünen ad, takma adlar)]"""
    s, haric = {}, U.haric_oyunlar()
    for d in ("oyunlar", "ek_steam_oyunlari", "gunluk_oyunlar", "elle_oyunlar"):
        with open(os.path.join(DATA, d + ".json"), encoding="utf-8") as f:
            for g in json.load(f):
                if g["appid"] not in haric and U.yayinlanir(g):
                    ad = gorunen_ad.temizle(g["ad"])
                    s.setdefault(g["appid"], (g["appid"], ad, U.takma_adlar(g, ad)))
    return list(s.values())


class RakamliAd(unittest.TestCase):
    def test_roma_rakami(self):
        for ad, yeni in {
            "DARK SOULS III": "DARK SOULS 3", "Grand Theft Auto IV: The Complete Edition": "Grand Theft Auto 4: The Complete Edition",
            "The Elder Scrolls V: Skyrim": "The Elder Scrolls 5: Skyrim", "Grand Theft Auto V Legacy": "Grand Theft Auto 5 Legacy",
            "The Last of Us Part I": "The Last of Us Part 1", "The Last of Us Part II Remastered": "The Last of Us Part 2 Remastered",
            "Call of Duty: Black Ops II": "Call of Duty: Black Ops 2", "FINAL FANTASY XVI": "FINAL FANTASY 16",
        }.items():
            self.assertEqual(U.rakamli_ad(ad), yeni)
        for ad in ("SONIC X SHADOW GENERATIONS", "I Am Fish", "Portal 2", "ELDEN RING", "V Rising"):
            self.assertIsNone(U.rakamli_ad(ad), ad)


class Arama(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.liste = liste()

    def ara(self, q):
        return [i for i, ad, t in self.liste if uyar(q, ad, t)]

    def test_istenen_adlar_bulunur(self):
        """Kullanıcıların aramada bulamayıp istediği adlar"""
        for q, appid in {
            "gta vice city": 1546990, "gta san andreas": 1547000, "gta san": 1547000, "gta online": 271590, "gta iv": 12210,
            "cod black ops cold war": 1985810, "cod modern warfare": 2000950, "cod warzone": 1938090, "cod mw2": 3595230,
            "call of duty modern warfare 2019": 2000950, "call of duty black ops 2": 202970, "cs 1.6": 10, "cs16": 10,
            "counter strike 1.6": 10, "flight 2024": 2537590, "resident evil 4 remake": 2050650, "re4 remake": 2050650,
            "the last of us part 1": 1888930, "tlou": 1888930, "the last of us 2": 2531310, "ac valhalla": 2208920,
            "assassin valhalla": 2208920, "nfs heat": 1222680, "nfs most wanted": 1262560, "far cry blood dragon": 233270,
            "dark souls 3": 374320, "civilization 6": 289070, "civ 6": 289070, "battlefield 5": 1238810, "bf1": 1238840,
            "ff16": 2515020, "pes": 1665460, "kingdom come deliverance 2": 1771300,
        }.items():
            self.assertIn(appid, self.ara(q), q)

    def fazladan(self, aramalar):
        """{arama: {oyun adı}}: adında ya da baş harflerinde geçmediği halde yalnız TAKMA tablosu yüzünden çıkan oyunlar"""
        s = {}
        for i, ad, takma in self.liste:
            tablo = U.TAKMA.get(i, []) + U.ARAMA_TAKMA.get(i, [])
            if tablo:
                kendi = [t for t in takma if t not in tablo]
                for q in aramalar:
                    if uyar(q, ad, tablo) and not uyar(q, ad, kendi):
                        s.setdefault(q, set()).add(ad)
        return s

    def test_takma_ad_yalniz_kendi_oyununu_getirir(self):
        """Takma adın kendisi aranınca: tabloda onu taşımayan bir oyun, başka bir takma ad yüzünden çıkmamalı"""
        sahip = {}
        for i, ad, _ in self.liste:
            for t in U.TAKMA.get(i, []) + U.ARAMA_TAKMA.get(i, []):
                sahip.setdefault(normal(t), set()).add(ad)
        fazla = {(q, ad) for q, adlar in self.fazladan(sahip).items() for ad in adlar - sahip[q]}
        seri = {normal(t) for t in SERI}
        self.assertEqual({x for x in fazla if x[0] not in seri}, set())

    def test_baska_bir_sey_arayana_cikmaz(self):
        """Listedeki oyun adları ve adlarda geçen 3+ harfli kelimeler aranınca takma ad yüzünden çıkan oyunlar tek tek
        onaylıdır (KABUL). Yeni bir takma ad burada kalırsa çok kısa ya da çok geneldir."""
        kelimeler = {normal(ad) for _, ad, _ in self.liste} | {
            normal(k) for _, ad, _ in self.liste for k in re.split(r"[^\w]+", ad) if len(normal(k)) >= 3}
        fazla = {q: ad for q, ad in self.fazladan(kelimeler).items() if q not in KABUL}
        self.assertEqual(fazla, {})


# Kendisi bir serinin adı olan aramalar: serinin bütün oyunları çıkar
SERI = {"cod black ops", "cod modern warfare", "cod modern warfare 2", "civ v", "civ vi", "ffxv", "rdr"}
# Adlarda geçen ve takma ad yüzünden de sonuç getiren kelimeler (29.12.2026'da tek tek bakıldı)
KABUL = {
    "2015",                 # Need for Speed (2015)
    "2019",                 # Call of Duty: Modern Warfare (2019); ayrıca Airport Simulator 2019
    "delta", "remake", "ww2", "online", "line",     # MGS Delta, yeniden yapımlar, WWII, GTA Online
    "she", "sun",           # "nfs heat" / "nfs unbound" içinde rastlantı; iki ad da gerekli
}


if __name__ == "__main__":
    unittest.main()
