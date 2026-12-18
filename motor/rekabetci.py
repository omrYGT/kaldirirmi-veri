"""
Kaldırır mı? – Rekabetçi oyunlar (uygulama 0.10.5+ "akıllı hedef": rekabetçi oyunda hedef 144, diğerlerinde 60 FPS)

Kural (Steam kullanıcı etiketleri: önbellekteki ilk 20 etiket + yayına giden etiketler):
  "competitive" ya da "e_sports"  VE  (fps, moba, dövüş, yarış, hero/arena shooter, battle royale
                                       ya da "tactical" + "shooter"/"fps")
Tek başına "PvP" ya da "competitive" yetmez (Elden Ring, Rust, GTA V'de de var).

data/rekabetci.json her zaman kazanır:
  "ekle"           etiketi olmayan ya da eksik oyunlar (Overwatch 2, Apex, Warzone...)
  "cikar"          kurala uyup rekabetçi olmayanlar (Left 4 Dead, Dota Underlords...)
  "kilit_belirsiz" FPS kilidi PCGamingWiki'den doğrulanamayan dövüş oyunları: akıllı hedef 144 isteyip yanlış
                   "Düşük" demesin diye rekabetçi yazılmaz (akıllı hedefte 60).

Çıktı (motor/uygulama_verisi.py ekler): "rekabetci": true — isteğe bağlı alan; eski sürümler okumaz, SEMA 1 değişmez.
"""
import json
import os

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DOSYA = os.path.join(KOK, "data", "rekabetci.json")

REKABET = {"competitive", "e_sports"}
TURLER = {"fps", "moba", "fighting", "2d_fighter", "3d_fighter", "racing", "hero_shooter", "arena_shooter",
          "battle_royale"}


def kural(etiketler):
    """Etiket anahtarlarından (steam_etiket.anahtar biçiminde) rekabetçi mi."""
    t = set(etiketler or ())
    taktik = "tactical" in t and ("shooter" in t or "fps" in t)
    return bool(REKABET & t) and (bool(TURLER & t) or taktik)


def _idler(d):
    sonuc = set()
    for a in (d or {}):
        try:
            sonuc.add(int(a))
        except (TypeError, ValueError):
            continue
    return sonuc


def oku(yol=DOSYA):
    """{"ekle": {id}, "cikar": {id}, "kilit_belirsiz": {id}} — dosya yoksa ya da bozuksa boş kümeler."""
    try:
        with open(yol, encoding="utf-8") as f:
            veri = json.load(f)
    except (OSError, ValueError):
        veri = {}
    if not isinstance(veri, dict):
        veri = {}
    return {k: _idler(veri.get(k) if isinstance(veri.get(k), dict) else {}) for k in ("ekle", "cikar", "kilit_belirsiz")}


def rekabetci_mi(appid, etiketler, liste):
    """Oyun rekabetçi sayılır mı. liste: oku()'nun sonucu."""
    if appid in liste["kilit_belirsiz"]:
        return False
    if appid in liste["ekle"]:
        return True
    if appid in liste["cikar"]:
        return False
    return kural(etiketler)
