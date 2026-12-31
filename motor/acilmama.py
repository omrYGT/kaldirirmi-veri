"""
"Açılmaz" kararı: belli bir donanım özelliği olmayan ekran kartında ya da işlemcide hiç açılmayan oyunlar (uygulama 0.12.3+).

Kaynaklar (ikisini de yalnız insan değiştirir; hiçbir betik yazmaz, gereksinim metninden otomatik üretilmez):
  data/acilmama.json     oyun şartı: "kart" {appid: {"neden", "acilmaz": [nesil]}}, "islemci" {appid: "avx" | "f16c" | "avx2"}
  data/parca_nesli.json  parçanın nesli: "kart" {nesil: [kart]}, "islemci" {komut seti: [işlemci]}

Çıktı (isteğe bağlı alanlar, SEMA 1 değişmez; eski sürümler okumaz):
  yayin/oyunlar.json   "kartSarti": {"neden": "dx12", "acilmaz": ["nv_kepler", ...]}, "islemciSarti": "avx2"
  yayin/parcalar.json  ekran kartında "nesil", işlemcide "komut" (yok < avx < f16c < avx2)
Listede olmayan parçaya alan yazılmaz: boş alan hiçbir oyunu engellemez. Kararı motor verir (site/fps_motoru.acilmaz,
uygulama FpsMotoru.acilmaz); FPS hesabı değişmez.
"""
import json
import os

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OYUN_SARTLARI = os.path.join(KOK, "data", "acilmama.json")
PARCA_NESLI = os.path.join(KOK, "data", "parca_nesli.json")

NEDENLER = ("isin", "dx12u", "dx12", "vulkan", "surum")
NESILLER = ("yeni", "gtx16", "nv_eski", "nv_maxwell1", "nv_kepler", "rdna1", "vega", "amd_eski", "amd_dx11",
            "intel_eski", "intel_dx11")
KOMUTLAR = ("yok", "avx", "f16c", "avx2")     # azdan çoğa; "avx2" yalnız oyun şartında geçer (parçada boş = eksik yok)


def _oku(yol):
    if not os.path.exists(yol):
        return {}
    with open(yol, encoding="utf-8") as f:
        return json.load(f)


def oyun_sartlari(yol=None):
    """{appid: {"kartSarti": {...}, "islemciSarti": "avx2"}}: oyunlar.json'a eklenecek alanlar (kaynaklar yazılmaz).
    Tanınmayan neden, nesil ya da komut seti olan satır atlanır ve UYARI yazılır (günlük iş durmasın)."""
    d, sonuc = _oku(yol or OYUN_SARTLARI), {}
    for a, k in (d.get("kart") or {}).items():
        if k.get("neden") in NEDENLER and k.get("acilmaz") and set(k["acilmaz"]) <= set(NESILLER) - {"yeni"}:
            sonuc.setdefault(int(a), {})["kartSarti"] = {"neden": k["neden"], "acilmaz": list(k["acilmaz"])}
        else:
            print(f"UYARI: acilmama.json: {a} kart şartı okunamadı ({k}), atlandı")
    for a, komut in (d.get("islemci") or {}).items():
        if komut in KOMUTLAR[1:]:
            sonuc.setdefault(int(a), {})["islemciSarti"] = komut
        else:
            print(f"UYARI: acilmama.json: {a} işlemci şartı okunamadı ({komut}), atlandı")
    return sonuc


def parca_alanlari(yol=None):
    """({kart: nesil}, {işlemci: komut seti}); yalnız elle doğrulanmış liste"""
    d = _oku(yol or PARCA_NESLI)
    return tuple({ad: deger for deger, adlar in (d.get(tur) or {}).items() for ad in adlar} for tur in ("kart", "islemci"))


def parcalara_ekle(gpular, cpular, yol=None):
    """Listedeki kartlara "nesil", işlemcilere "komut" yazar (yerinde). Listede olmayana tahmin yazılmaz."""
    nesil, komut = parca_alanlari(yol)
    for liste, alan, tablo in ((gpular, "nesil", nesil), (cpular, "komut", komut)):
        for p in liste:
            if p["ad"] in tablo:
                p[alan] = tablo[p["ad"]]


def oyunlara_ekle(oyunlar, yol=None):
    """Listedeki oyunlara "kartSarti" ve "islemciSarti" yazar (yerinde)"""
    sartlar = oyun_sartlari(yol)
    for o in oyunlar:
        o.update(sartlar.get(o["id"], {}))
