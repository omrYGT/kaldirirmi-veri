"""
Yalnız aramada kullanılan takma adlar (Steam uygulama numarasına göre).

Uygulamadaki ve sitedeki aramada bu adlar oyunu bulur, oyun istekleri de bunlarla listeye bağlanır (motor/oyun_adi.py).
YouTube başlıkları bunlarla EŞLEŞTİRİLMEZ (arac/youtube_fps.py): "GTA San Andreas" arayan Definitive Edition'ı bulmalı, ama
o adla yayımlanmış video 2004'teki oyunun olabilir ve FPS'i yanlış oyuna yazılırdı. Videoda da aranacak ad
uygulama_verisi.TAKMA'ya yazılır.

Uygulama 3+ harfte takma adın İÇİNDE de arar: kısa ve genel ad yazma (motor/test_takma.py denetler). Aynı ad birden çok oyunda
olabilir; uygulama popülerlik sırasıyla gösterir. Roma rakamlı adların Arap rakamlısı ("dark souls 3") yazılmaz:
uygulama_verisi.rakamli_ad() kendiliğinden ekler.
"""

ARAMA_TAKMA = {
    # Grand Theft Auto
    3240220: ["gta online"], 271590: ["gta online"],
    12210: ["gta 4", "gta iv"], 1547000: ["gta san andreas", "san andreas"], 1546990: ["gta vice city", "vice city", "gta vc"],
    # Call of Duty. "Modern Warfare 3" yılsız yazılmaz: 2011'deki oyun mu, 2023'teki "III" mü belli değil
    1938090: ["cod warzone"], 2933620: ["cod black ops 6", "cod bo6"], 3606480: ["cod black ops 7", "cod bo7"],
    1985810: ["cod black ops cold war", "cod cold war", "bocw"], 42700: ["cod black ops", "cod bo1"],
    202970: ["cod black ops 2", "cod bo2"], 311210: ["cod black ops 3", "cod bo3"],
    2000950: ["cod modern warfare", "call of duty modern warfare 2019"],
    3595230: ["cod modern warfare 2", "cod mw2"], 10180: ["cod modern warfare 2 2009", "cod mw2 2009"],
    42680: ["cod modern warfare 3 2011", "cod mw3 2011"], 4435490: ["cod modern warfare 4", "cod mw4"],
    7940: ["cod 4 modern warfare", "cod4 mw"], 10090: ["cod world at war", "cod waw"],
    476600: ["cod ww2", "call of duty ww2"], 292730: ["cod infinite warfare"], 209650: ["cod advanced warfare"],
    # Counter-Strike
    730: ["counter strike go"], 10: ["cs 1.6", "counter strike 1.6"], 240: ["cs source"], 80: ["cs condition zero", "cs cz"],
    # Resident Evil: listedeki 2, 3 ve 4 yeniden yapımlardır
    2050650: ["re4 remake", "resident evil 4 remake"], 254700: ["re4 2005"],
    883710: ["re2 remake", "resident evil 2 remake"], 952060: ["re3 remake", "resident evil 3 remake"],
    304240: ["re1", "resident evil 1"], 418370: ["re7 biohazard"],
    1196590: ["re8", "re village", "resident evil 8"],
    # Assassin's Creed
    2208920: ["ac valhalla", "assassin valhalla"], 812140: ["assassin odyssey"],
    582160: ["ac origins", "assassin origins"], 289650: ["ac unity"], 368500: ["ac syndicate"],
    311560: ["ac rogue"], 48190: ["ac brotherhood"], 201870: ["ac revelations"], 15100: ["assassins creed 1"],
    # Flight Simulator
    2537590: ["flight 2024", "msfs 2024", "fs 2024"], 1250410: ["flight 2020", "msfs 2020", "fs 2020"], 314160: ["fsx"],
    # The Last of Us
    1888930: ["tlou", "tlou 1", "the last of us 1", "the last of us remake"], 2531310: ["tlou 2", "the last of us 2"],
    # Need for Speed
    1262540: ["nfs", "nfs 2015"], 1222680: ["nfs heat"], 1262560: ["nfs most wanted"], 1262580: ["nfs payback"],
    1846380: ["nfs unbound"],
    # Far Cry
    233270: ["far cry blood dragon"], 371660: ["fc primal"],
    # Red Dead, Battlefield, God of War, Civilization, Final Fantasy
    2668510: ["rdr", "red dead redemption 1"], 1404210: ["rdr online"],
    1238840: ["bf1", "bf 1"], 1238820: ["bf3", "bf 3"], 1238860: ["bf4", "bf 4"], 1238810: ["bf5", "bf 5", "bfv"],
    1517290: ["bf2042", "bf 2042"], 1593500: ["gow"], 2322010: ["gow ragnarok"],
    289070: ["civ 6", "civ vi"], 1295660: ["civ 7", "civ vii"], 8930: ["civ 5", "civ v"],
    2515020: ["ff16", "ffxvi"], 637650: ["ff15", "ffxv"], 292120: ["ff13", "ffxiii"], 39210: ["ff14", "ffxiv"],
    # Yeniden yapımlar ve öteki sık yazılışlar
    1693980: ["dead space remake"], 2124490: ["silent hill 2 remake", "sh2 remake"],
    2417610: ["metal gear solid delta", "mgs delta"], 346110: ["ark"], 2399830: ["ark"],
    270880: ["ats", "american truck"], 1665460: ["pes"], 1659040: ["hitman 3"],
    359550: ["r6 siege", "r6s"], 2281730: ["combat master"], 292030: ["witcher 3", "witcher 3 wild hunt"],
}
