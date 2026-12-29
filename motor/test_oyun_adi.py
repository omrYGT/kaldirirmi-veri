"""
Oyun adı eşleştirme kuralları (motor/oyun_adi.py): isteğin listedeki oyunla karşılaştırılması.
Yazım hataları örnektir (depo herkese açık: gerçek istekler buraya yazılmaz). Liste sabittir: günlük işin eklediği oyunlar bu testi
değiştirmez. Takma adlar gerçek TAKMA tablosundan gelir. Ağa çıkılmaz. Kullanım:  python motor/test_oyun_adi.py
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import oyun_adi as A  # noqa: E402
import uygulama_verisi as U  # noqa: E402

# (appid, Steam adı), popülerlik sırasıyla. Tuzaklar bilerek burada: aynı serinin öteki oyunları, yıllı adlar, yakın adlar.
OYUNLAR = [
    (730, "Counter-Strike 2"), (1938090, "Call of Duty®: Warzone™"), (271590, "Grand Theft Auto V Legacy"),
    (1245620, "ELDEN RING"), (4080220, "EA SPORTS FC™ 27"), (3405690, "EA SPORTS FC™ 26"), (292030, "The Witcher® 3: Wild Hunt"),
    (2933620, "Call of Duty®: Black Ops 6"), (3606480, "Call of Duty®: Black Ops 7"), (346110, "ARK: Survival Evolved"),
    (10, "Counter-Strike"), (2050650, "Resident Evil 4"), (3240220, "Grand Theft Auto V Enhanced"),
    (12210, "Grand Theft Auto IV: The Complete Edition"), (2622380, "ELDEN RING NIGHTREIGN"), (244210, "Assetto Corsa"),
    (1593500, "God of War"), (379720, "DOOM"), (883710, "Resident Evil 2"), (952060, "Resident Evil 3"),
    (1259420, "Days Gone"), (254700, "resident evil 4 (2005)"), (1172710, "Dune: Awakening"), (2399830, "ARK: Survival Ascended"),
    (108710, "Alan Wake"), (1888930, "The Last of Us™ Part I"), (1250, "Killing Floor"), (312, "Killing Floor 2"),
    (10180, "Call of Duty®: Modern Warfare® 2 (2009)"), (304240, "Resident Evil"), (2000950, "Call of Duty®: Modern Warfare®"),
    (805550, "Assetto Corsa Competizione"), (2208920, "Assassin's Creed Valhalla"), (3595230, "Call of Duty®: Modern Warfare® II"),
    (2531310, "The Last of Us™ Part II Remastered"), (3017860, "DOOM: The Dark Ages"),
    (42680, "Call of Duty®: Modern Warfare® 3 (2011)"), (2537590, "Microsoft Flight Simulator 2024"),
    (1985810, "Call of Duty®: Black Ops Cold War"), (1547000, "Grand Theft Auto: San Andreas – The Definitive Edition"),
    (4435490, "Call of Duty®: Modern Warfare® 4"), (1546990, "Grand Theft Auto: Vice City – The Definitive Edition"),
    (405310, "LEGO® MARVEL's Avengers"), (976590, "Bus Simulator 21 Next Stop"), (1172280, "BUS SIMULATOR"),
    (2543830, "Way of the Hunter 2"), (2225070, "Trackmania"), (2281730, "Combat Master: Season 5"),
    (2096610, "Crysis 3 Remastered"), (-1, "VALORANT"), (-2, "League of Legends"),
]
SIRA = {a: i for i, (a, _) in enumerate(OYUNLAR)}


def dizin():
    return A.Dizin(A.adlar(OYUNLAR, {**{i: U.TAKMA.get(i, []) + U.ARAMA_TAKMA.get(i, []) for i in U.TAKMA.keys() | U.ARAMA_TAKMA}, -1: ["valo"], -2: ["lol"]}, SIRA))


class Sadelestirme(unittest.TestCase):
    def test_sadele(self):
        self.assertEqual(A.sadele("Hollow Knight™: Silksong"), "hollow knight silksong")
        self.assertEqual(A.sadele("Assassin’s Creed"), A.sadele("assassins creed"))
        self.assertEqual(A.sadele("İBLİS"), "iblis")
        self.assertEqual(A.sadele("i̇blis"), "iblis")          # sunucunun lower() ile küçülttüğü "İ"
        self.assertEqual(A.sadele("NBA Lıve 2003"), "nba live 2003")
        self.assertEqual(A.sadele("Ghost of Yōtei"), "ghost of yotei")
        self.assertEqual(A.sadele("鬼谷八荒"), "鬼谷八荒")
        self.assertEqual(A.sadele(None), "")

    def test_roma_ve_arap_rakami_ayni(self):
        for a, b in (("Solasta II", "solasta 2"), ("Quake III Arena", "quake 3 arena"), ("Battlefield V", "battlefield5"),
                     ("The Last of Us Part I", "last of us part 1"), ("FINAL FANTASY XVI", "final fantasy 16"),
                     ("Mortal Kombat X", "mortal kombat 10")):
            self.assertEqual(A.anahtar(a), A.anahtar(b))
        self.assertEqual(A.anahtar("I am not a human"), "i am not a human")   # rakam değil
        self.assertNotEqual(A.anahtar("Modern Warfare II"), A.anahtar("Modern Warfare III"))

    def test_kisaltmalar_acilir(self):
        for a, b in (("gta 3", "grand theft auto 3"), ("gta6", "grand theft auto 6"), ("gta iii", "grand theft auto 3"),
                     ("cod black ops cold war", "call of duty black ops cold war"), ("cs source", "counter strike source"),
                     ("re4", "resident evil 4"), ("ac valhalla", "assassins creed valhalla"), ("rdr 2", "red dead redemption 2"),
                     ("nfs heat", "need for speed heat"), ("mw3", "call of duty modern warfare 3")):
            self.assertEqual(A.acik(a), b)
        self.assertEqual(A.acik("record of cod"), "record of cod")   # yalnız baştaki kısaltma açılır
        self.assertEqual(A.acik("hades 2"), "hades 2")

    def test_ozet_metni_geri_vermez_ve_sadelestirilmis_adla_ayni(self):
        o = A.ozet("Hollow Knight: Silksong")
        self.assertRegex(o, r"^[0-9a-f]{16}$")
        self.assertEqual(o, A.ozet("  hollow knight   SILKSONG "))
        self.assertNotEqual(o, A.ozet("hollow knight"))


class ListedekiOyun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.d = dizin()

    def bul(self, metin):
        return self.d.bul(metin)

    def test_kisaltma(self):
        for metin, appid in {
            "cod black ops cold war": 1985810, "cod modern warfare": 2000950, "cod warzone": 1938090, "gta vice city": 1546990,
            "gta san andres": 1547000, "gta vicecity": 1546990, "cs 1.6": 10, "cs16": 10, "flight 2024": 2537590,
            "gta 5": 271590, "gta online": 271590, "cod mw2": 3595230,
        }.items():
            self.assertEqual(self.bul(metin), appid, metin)

    def test_sayi_ve_ek(self):
        for metin, appid in {
            "the last of us part 1": 1888930, "resident evil 4 remake": 2050650, "re4 remake": 2050650,
            "call of duty: modern warfare (2019)": 2000950, "grand grand theft auto iv": 12210,
            "resident evil 4 2005": 254700, "grand theft auto iv": 12210,
        }.items():
            self.assertEqual(self.bul(metin), appid, metin)

    def test_yazim_hatasi(self):
        for metin, appid in {
            "volarant": -1, "aseta korsa": 244210, "asetto corsa": 244210, "call of dury": 1938090, "call og duty": 1938090,
            "assassin vallhala": 2208920, "way of hunter 2": 2543830, "combat maste": 2281730, "trakmania": 2225070,
            "assetto corsa competizone": 805550,
        }.items():
            self.assertEqual(self.bul(metin), appid, metin)

    def test_seri_karismaz(self):
        self.assertEqual(self.bul("resident evil 4"), 2050650)
        self.assertEqual(self.bul("resident evil 4 (2005)"), 254700)
        self.assertEqual(self.bul("call of duty modern warfare"), 2000950)
        self.assertEqual(self.bul("call of duty modern warfare ii"), 3595230)
        self.assertEqual(self.bul("call of duty modern warfare 2 (2009)"), 10180)
        self.assertEqual(self.bul("grand theft auto v"), 271590)

    def test_bilerek_acikta(self):
        for metin in (
            "fifa 23", "fifa 18", "gta 6", "gta vi", "grand theft auto vi", "gta6", "gta 3", "gta iii", "gta1",      # sayı farklı
            "call of duty modern warfare iii", "call of duty modrn warfare 3", "call of duty black ops 8",           # listede yok
            "alan wake 2", "alan wake remastered", "god of war 3", "gow 3", "resident evil 1 remake 2",
            "crysis 3", "gta vice city stories", "gta liberty city", "trackmania nations forever",                    # başka oyun
            "marvels avengers", "bum simulator", "assetto corsa evo",
            "halfh", "asett", "fifb", "gta san", "call of duty bl", "assassin ori", "pc g", "", "  ",             # yarım ad
            "eldens zer",                                        # ELDEN RING mi NIGHTREIGN mi belli değil
        ):
            self.assertIsNone(self.bul(metin), metin)

    def test_iki_aday_esit_yakinsa_baglanmaz(self):
        d = A.Dizin(A.adlar([(1, "Stone Harbor"), (2, "Stone Harber")], {}, {}))
        self.assertEqual(d.bul("stone harbor"), 1)
        self.assertIsNone(d.bul("stone harbur"))

    def test_gercek_kelime_yazim_hatasi_sayilmaz(self):
        # "racing" listede geçen bir kelime: "racing king" "raking king"in yazım hatası değil, başka bir oyundur
        d = A.Dizin(A.adlar([(1, "Raking King"), (2, "Racing Days")], {}, {}))
        self.assertIsNone(d.bul("racing king"))
        self.assertEqual(d.bul("rakyng king"), 1)

    def test_son_harfi_yazilmamis_kisa_kelime(self):
        d = A.Dizin(A.adlar([(1, "Deep Blue Cave"), (2, "Car Shop"), (3, "Card Game Shop")], {}, {}))
        self.assertEqual(d.bul("deep blue cav"), 1)
        self.assertIsNone(d.bul("car game shop"))       # "car" gerçek bir kelime

    def test_ortak_takma_ad_en_populer_oyunu_verir(self):
        self.assertEqual(self.bul("cod"), 1938090)
        self.assertEqual(self.bul("fifa"), 4080220)


class YoutubeAdi(unittest.TestCase):
    """YouTube FPS'in video başlığından çıkardığı ad: sondaki yorum atılır"""

    def test_kirp(self):
        for ad, beklenen in {
            "days gone amazing graphics and performance": "days gone", "dune awakening the stutter": "dune awakening",
            "ark performance descended": "ark", "killing floor 3 looking meh performing terribly": "killing floor 3",
        }.items():
            self.assertEqual(A.youtube_kirp(ad), beklenen)
        for ad in ("metal gear solid frame eater", "the amazing", "control resonant", "highguard"):
            self.assertEqual(A.youtube_kirp(ad), ad)          # yorum yok ya da geriye ad kalmıyor: dokunulmaz

    def test_listedeki_oyuna_gider_ama_devam_oyunu_gitmez(self):
        d = dizin()
        self.assertEqual(d.bul(A.youtube_kirp("days gone amazing graphics and performance")), 1259420)
        self.assertEqual(d.bul(A.youtube_kirp("dune awakening the stutter")), 1172710)
        self.assertEqual(d.bul(A.youtube_kirp("ark performance descended")), 346110)
        self.assertEqual(d.bul(A.youtube_kirp("doom the dark ages runs amazing")), 3017860)       # DOOM değil
        self.assertIsNone(d.bul(A.youtube_kirp("killing floor 3 looking meh performing terribly")))   # Killing Floor 2 değil
        self.assertIsNone(d.bul(A.youtube_kirp("resident evil outbreak performance")))            # "Resident Evil" ile başlıyor


class Duzeltme(unittest.TestCase):
    """Steam araması yazım hatasını düzeltmez: listede geçen kelimelere bakarak düzeltilmiş ad da aranır"""

    def test_duzelt(self):
        d = dizin()
        self.assertEqual(d.duzelt("call of duty modrn warfare 3"), "call of duty modern warfare 3")
        self.assertEqual(d.duzelt("cod modrn warfare 3"), "call of duty modern warfare 3")
        self.assertEqual(d.duzelt("hades 2"), "hades 2")
        self.assertEqual(d.duzelt("halfh"), "halfh")


if __name__ == "__main__":
    unittest.main()
