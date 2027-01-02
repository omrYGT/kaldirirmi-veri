"""
Kaldırır Mı? – Sürüm haberinin kapağı ve metin içi görselleri (7 dil)

  python arac/haber_gorseli/uret.py 0.12.2
  python arac/haber_gorseli/uret.py 0.12.2 --yalniz kapak      yalnız adı verilen görseller (kapak, fps ...)
  python arac/haber_gorseli/uret.py 0.12.2 --ekran-atla        ekranları yeniden çekmeden (yalnız tasarım değişince)
  python arac/haber_gorseli/uret.py 0.12.2 --uygulama D:\\kaldirirmi     (ya da KALDIRIRMI_UYGULAMA ortam değişkeni)

Bilgisayarda, sürüm hazırlığında çalışır (GitHub Actions'ta değil). Adımlar:
  1. Uygulamanın gerçek ekranlarını çeker: flutter test tool/ekran_goruntuleri.dart (kapaklar internetten iner).
  2. Her görsel küçük bir HTML sayfasıdır; bilgisayardaki Edge (yoksa Chrome) görünmeden çizer.
  3. yayin/duyuru/X-Y-Z/ altına WebP yazar (en fazla 200 KB) ve data/surum_haberleri/X-Y-Z.json'daki adresleri
     günceller. Dosya yoksa iskeletini açar: 7 dilin metni oraya elle yazılır.
Uygulama görseli önbellekte tutar: push edilmiş bir görselin içeriği değişirse yeni ad alır (kapak-2), eskisi durur.
Sürümün renkleri, simgeleri ve ekranları: ayarlar.json. Gerekenler: Flutter, Pillow, Edge ya da Chrome.
"""
import argparse
import html
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

BURASI = Path(__file__).resolve().parent
KOK = BURASI.parents[1]
sys.path.insert(0, str(KOK / "motor"))
import surum_haberi  # noqa: E402

DILLER = ("tr",) + surum_haberi.DILLER
EN = 1380
KAPAK_BOYU = 645
CEKIM_SUREC = 4      # aynı anda çalışan flutter test
CIZIM_SUREC = 6
CEKIM_SURESI = 180   # sn: bir flutter test süreci en çok bu kadar bekler (31 ekranın çekimi yaklaşık 1 dk)
CIZIM_SURESI = 60    # sn: bir görselin çizimi
SERIT = 160          # sayfanın altında çizilip kırpılan şerit: yüklenme işareti burada
KART = "#18181B"     # uygulamadaki kart rengi (R.kart)
SIMGELER = {
    "kar": '<path d="M12 3v18M4.2 7.5l15.6 9M4.2 16.5l15.6-9M12 6.5L9.8 4.5M12 6.5l2.2-2M12 17.5l-2.2 2M12 17.5l2.2 2"/>',
    "fps": '<path d="M4 18a9 9 0 1 1 16 0M12 14l4-5"/><circle cx="12" cy="14" r="1.6"/>',
    "ara": '<circle cx="11" cy="11" r="6.5"/><path d="M16 16l5 5"/>',
    "indir": '<path d="M12 4v11M7.5 11l4.5 4.5L16.5 11M5 20h14"/>',
    "filtre": '<path d="M4 7h16M7 12h10M10 17h4"/>',
    "oyun": '<path d="M7 8h10a4 4 0 0 1 4 4l-.8 4.2a2.3 2.3 0 0 1-4 1L14.500 15h-5l-1.7 2.2a2.3 2.3 0 0 1-4-1L3 12a4 4 0 0 1 '
            '4-4zM8 11v3M6.5 12.5h3"/><circle cx="16" cy="12.5" r=".8"/>',
    "pc": '<rect x="3" y="4.5" width="18" height="12" rx="2"/><path d="M12 16.500v3.500M8 20h8"/>',
    "bildirim": '<path d="M6 16.500V11a6 6 0 0 1 12 0v5.500l1.500 1.500h-15zM10 20.500a2 2 0 0 0 4 0"/>',
    "ekran_karti": '<path d="M2.6 4.8v14.4h2.2"/><rect x="4.8" y="7.1" width="16.4" height="9.6" rx="1.3"/>'
                   '<circle cx="9.6" cy="11.9" r="2.6"/><path d="M9.6 9.3v5.2M7 11.9h5.2"/>'
                   '<path d="M14.2 10.1h4.6M14.2 13.7h4.6"/><path d="M7.4 16.7v2M11.2 16.7v2M15 16.7v2M18.4 16.7v2"/>',
}

# Yazı tipleri ve görseller yüklenince şeridi yeşile boyar; yüklenmeyen varsa kırmızı kalır
HAZIR = """<script>(async()=>{let t=true;
try{await Promise.all(['400','500','600'].map(w=>document.fonts.load(w+' 40px Onest','AğИ')))}catch(e){t=false}
if(document.fonts.size<3||![...document.fonts].every(f=>f.status==='loaded'))t=false;
for(const u of [...document.querySelectorAll('[data-g]')].map(o=>o.dataset.g)){const g=new Image();g.src=u;try{await g.decode()}catch(e){t=false}}
for(const o of document.querySelectorAll('.sig'))if(o.scrollWidth>o.clientWidth+1)t=false;
document.getElementById('durum').style.background=t?'#00FF00':'#FF0000'})()</script>"""

KAR_BETIGI = """<script>let s=17;const r=()=>(s=(s*16807)%2147483647)/2147483647;
const c=document.querySelector('canvas').getContext('2d');
for(let i=0;i<230;i++){const x=r()*1380,y=90+r()*555,q=r();if(x>70&&x<560&&y>185)continue;
const R=1.2+q*q*q*9,a=.18+.55*(1-q*.6),g=c.createRadialGradient(x,y,0,x,y,R);
g.addColorStop(0,`rgba(240,246,255,${a})`);g.addColorStop(q>.75?.35:.6,`rgba(240,246,255,${a*.8})`);
g.addColorStop(1,'rgba(240,246,255,0)');c.fillStyle=g;c.beginPath();c.arc(x,y,R,0,7);c.fill()}
function kar(id,w,h,r0,t){const L=r0*.62,N=7,P=[];
for(let i=0;i<=N;i++){const u=i/N,e=Math.sin(Math.PI*u);P.push([L+(w-2*L)*u,2-h*Math.pow(e,.5)*(.9+.12*Math.sin(i*1.9+t))])}
let p=`M${P[0]}`;for(let i=1;i<=N;i++){const a=P[i-1],b=P[i],m=(b[0]-a[0])*.5;p+=`C${a[0]+m},${a[1]} ${b[0]-m},${b[1]} ${b[0]},${b[1]}`}
p+=`Q${w-L+9},6 ${w-L-4},11`;const M=6;
for(let i=1;i<=M;i++){const x1=w-L-4-(w-2*L-8)*(i/M),x0=w-L-4-(w-2*L-8)*((i-1)/M);p+=`Q${(x0+x1)/2},${11+(i%2?7:1)} ${x1},11`}
p+=`Q${L-9},6 ${P[0]}`;
document.getElementById(id).innerHTML=`<defs><linearGradient id=g${id} x1=0 y1=0 x2=0 y2=1><stop offset=.2 stop-color=#fff />`+
`<stop offset=1 stop-color=#b9cff2 /></linearGradient></defs><path d="${p}Z" fill="url(#g${id})"/>`}
kar('k1',372,17,26,1);kar('k2',356,22,54,2.4);</script>"""


def calistir(komut, sure, gunluk, cwd=None):
    """Komutu çalıştırır; (çıkış kodu, çıktısı) döner, [sure] saniyede bitmezse kod None. Takılan komut alt süreçleriyle
    birlikte kapatılır (flutter.bat ve Edge kapanınca açtıkları süreçler kalıyordu). Klavye bağlanmaz ve çıktı boru
    yerine dosyaya yazılır: açık kalan bir alt süreç bu betiği bekletemez."""
    with open(gunluk, "wb") as f:
        s = subprocess.Popen(komut, cwd=cwd, stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT)
        try:
            kod = s.wait(sure)
        except subprocess.TimeoutExpired:
            kod = None
            if os.name == "nt":
                subprocess.run(["taskkill", "/PID", str(s.pid), "/T", "/F"], stdin=subprocess.DEVNULL,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
            else:
                s.kill()
            try:
                s.wait(10)
            except subprocess.TimeoutExpired:
                pass
    return kod, Path(gunluk).read_text(encoding="utf-8", errors="replace")


# ---------------------------------------------------------------- ayar ve çekim planı

def ayar_oku(surum):
    """Sürümün ayarı; eksik alanlar (ya da sürümün tamamı) varsayılandan."""
    a = json.loads((BURASI / "ayarlar.json").read_text(encoding="utf-8"))
    ayar = {**a["varsayilan"], **a.get(surum, {})}
    if bilinmeyen := [s for s in ayar["simgeler"] if s not in SIMGELER]:
        sys.exit(f"Bilinmeyen simge: {', '.join(bilinmeyen)} (var olanlar: {', '.join(SIMGELER)})")
    if ayar["tema"] not in ("sade", "yilbasi"):
        sys.exit(f"Bilinmeyen tema: {ayar['tema']} (sade ya da yilbasi)")
    return ayar


def cekim_plani(ayar, adlar):
    """İstenen görseller için çekilecek ekranlar. Kapak tek adres olduğu için yalnız Türkçe."""
    plan = []

    # Sade temada "tarih" bütün ekranların günüdür (yılbaşı dönemi dışında kar ve geri sayım çıkmaz)
    gun = ayar.get("tarih") if ayar["tema"] == "sade" else None

    def ekle(ad, ekran, dil, en, boy, keskinlik, tarih=None, **ek):
        tarih = tarih or gun
        plan.append({"ad": ad, "ekran": ekran, "dil": dil, "en": en, "boy": boy, "keskinlik": keskinlik,
                     **({"tarih": tarih} if tarih else {}), **ek})

    def ekler(g):
        return {a: g[a] for a in ("oyun", "pc", "oyunlar", "cozunurluk", "hedef", "ayar", "kart") if a in g}

    def oyun(g):
        """Oyun sayfası: {"oyun": numara, "pc": {...}} verildiyse o oyun ve bilgisayar."""
        return ("oyun", ekler(g)) if "oyun" in g else ("cyberpunk_2077", {})
    if "kapak" in adlar:
        tel = ayar["telefon"]           # ekran adı, {"ekran": ...} ya da {"oyun": numara, "pc": {...}}
        if isinstance(tel, dict) and "ekran" in tel:
            ekle("kapak_telefon", tel["ekran"], "tr", 390, 844, 3, **ekler(tel))
        elif isinstance(tel, dict):
            ekran, ek = oyun(tel)
            ekle("kapak_telefon", ekran, "tr", 390, 844, 3, **ek, kaydir=True)
        else:
            ekle("kapak_telefon", tel, "tr", 390, 844, 3)
        arka = ayar["arka"]
        ekle("kapak_arka", arka["ekran"], "tr", 390, 844, 3, **ekler(arka))
        if ayar["tema"] == "yilbasi":
            ekle("kapak_atki", "atki", "tr", 1060, 140, 3, ayar["tarih"])
    for g in ayar["gorseller"]:
        if g["ad"] not in adlar:
            continue
        for dil in DILLER:
            if g["sablon"] in ("fps", "karar", "cozunurluk"):
                ekran, ek = oyun(g)
                ekle(g["ad"], ekran, dil, 340 if g["sablon"] == "fps" else 390, 1000, 4, sablon=g["sablon"], **ek)
            elif g["sablon"] == "liste":
                ekle(g["ad"], "olcumlu_oyunlar", dil, 380, 900, 4)
            elif g["sablon"] == "arama":
                ekle(g["ad"] + "_bul", "parca_arama", dil, 280, 640, 3)
                ekle(g["ad"] + "_iste", "parca_iste", dil, 280, 640, 3)
            else:
                ekle(g["ad"], g["ekran"], dil, g.get("en", 550), 900, 3, g.get("tarih"), **ekler(g))
    return plan


def ekranlari_cek(plan, uygulama, klasor):
    """Planı birkaç flutter test sürecine bölerek çeker."""
    flutter = shutil.which("flutter")
    if not flutter:
        sys.exit("flutter komutu bulunamadı (PATH).")
    klasor.mkdir(parents=True, exist_ok=True)

    def surec(i):
        yol = klasor / f"plan{i}.json"
        yol.write_text(json.dumps({"cikti": klasor.as_posix(), "cekimler": plan[i::CEKIM_SUREC]}), encoding="utf-8")
        for _ in range(2):      # flutter test bazen daha açılırken kilitleniyor: kapatılıp bir kez daha denenir
            sonuc = calistir([flutter, "test", "--no-pub", "tool/ekran_goruntuleri.dart",
                              f"--dart-define=HABER_PLANI={yol.as_posix()}"], CEKIM_SURESI, klasor / f"gunluk{i}.txt", uygulama)
            if sonuc[0] is not None:
                break
        return sonuc
    with ThreadPoolExecutor(CEKIM_SUREC) as havuz:
        sonuclar = list(havuz.map(surec, range(min(CEKIM_SUREC, len(plan)))))
    for kod, cikti in sonuclar:
        if kod != 0:
            neden = f"{CEKIM_SURESI} saniyede bitmedi, kapatıldı" if kod is None else "test başarısız"
            sys.exit(f"Ekran çekimi olmadı ({neden}):\n{cikti[-4000:]}")


class Cekim:
    """Bir ekranın görüntüsü ve içindeki kutuların yeri (görüntünün pikseliyle)."""

    def __init__(self, klasor, dil, ad):
        self.yol = klasor / dil / f"{ad}.png"
        veri = json.loads((klasor / dil / f"{ad}.json").read_text(encoding="utf-8"))
        self.keskinlik, self.kutular, self.yazilar = veri["keskinlik"], veri["kutular"], veri["yazilar"]
        with Image.open(self.yol) as g:
            self.en, self.boy = g.size
        if "ctrlF" in self.kutular:      # yalnız bilgisayarda olan etiket, telefon görüntüsünde kutunun rengiyle örtülür
            with Image.open(self.yol) as g:
                g = g.convert("RGBA")
            x0, y0, x1, y1 = self.kutular["ctrlF"]
            p = 4 * self.keskinlik
            ImageDraw.Draw(g).rectangle((x0 - 2 * p, y0 - p, x1 + 2 * p, y1 + p), fill=KART)
            g.save(self.yol)

    def parca(self, sol, ust, sag, alt, en, sinif=""):
        """(sol, ust, sag, alt) bölümünü [en] piksel genişlikte gösteren kutu."""
        boy = round((alt - ust) * en / (sag - sol))
        yol = self.yol.with_name(f"{self.yol.stem}_{sol:.0f}_{ust:.0f}_{en}.png")
        with Image.open(self.yol) as g:      # önceden kesilir: tarayıcı kocaman ekranı değil, küçük parçayı açar
            g.convert("RGB").resize((en, boy), Image.LANCZOS, (sol, ust, sag, alt)).save(yol)
        return f'<img class="{sinif}" src="{yol.as_uri()}" data-g="{yol.as_uri()}" width="{en}" height="{boy}">'


# ---------------------------------------------------------------- sayfalar: (HTML, yükseklik)

def kapak(surum, ayar, klasor, uygulama):
    tel, arka = Cekim(klasor, "tr", "kapak_telefon"), Cekim(klasor, "tr", "kapak_arka")
    kose, k = ayar["arka"]["kose"], arka.keskinlik
    x, y = [v / k - 16 for v in arka.kutular[kose][:2]] if isinstance(kose, str) else kose
    yb = ayar["tema"] == "yilbasi"
    dy = 0 if yb else -34
    tel_ust = 172 if yb else 84      # sade temada üstte atkı ve kar yok: telefonun daha çoğu görünür
    v1, v2 = ayar["renkler"]
    ikon = (uygulama / "ikon_e2/ikon_yuvarlak_1024.png").as_uri()
    en_yazi = 182 if len(surum) <= 6 else 150      # 0.12.10 da sola sığsın
    simge = "".join(f'<span><svg viewBox="0 0 24 24">{SIMGELER[s]}</svg></span>' for s in ayar["simgeler"])
    kar = lambda no, en: f'<svg id="{no}" width="{en}" height="40"></svg>' if yb else ""
    atki = ""
    if yb:
        a = Cekim(klasor, "tr", "kapak_atki")
        atki = f'<img class="atki" src="{a.yol.as_uri()}" data-g="{a.yol.as_uri()}">'
    return f"""<style>
body{{background:radial-gradient(860px 600px at 84% 22%,{v1} 0,{v1}66 34%,transparent 70%),radial-gradient(700px 520px at 4% 108%,{v2} 0,{v2}55 40%,transparent 72%),#0a0b0e}}
#tuval:before{{content:"";position:absolute;inset:0;background:radial-gradient(circle at 1px 1px,#ffffff12 1.2px,transparent 0) 0 0/34px 34px;mask:linear-gradient(100deg,transparent 30%,#000 78%)}}
.atki{{position:absolute;left:-10px;top:-4px;width:1400px;filter:drop-shadow(0 10px 14px #0009)}}
.sol{{position:absolute;left:84px;top:{200 + dy}px}}.sol img{{width:88px;height:88px;border-radius:21px;display:block;box-shadow:0 0 0 1.5px #ffffff2e,0 12px 28px #0009}}
.v{{font-size:{en_yazi}px;font-weight:600;letter-spacing:-8px;line-height:1;margin:26px 0 34px -7px;background:linear-gradient(180deg,#fff 30%,#c9ced8);-webkit-background-clip:text;color:transparent;padding-right:14px}}
.c{{display:flex;gap:14px}}.c span{{width:80px;height:80px;border-radius:24px;background:#ffffff12;border:1px solid #ffffff24;display:grid;place-items:center}}
.c svg{{width:40px;height:40px;stroke:#fff;fill:none;stroke-width:1.9;stroke-linecap:round;stroke-linejoin:round}}
.tw{{position:absolute;right:110px;top:{tel_ust}px;width:356px;height:770px;transform:rotate(7deg)}}
.kw{{position:absolute;right:394px;top:{236 + dy}px;width:372px;height:{ayar['arka'].get('boy', 352)}px;transform:rotate(-6deg)}}
.tw svg,.kw svg{{position:absolute;left:0;top:0;overflow:visible;filter:drop-shadow(0 5px 5px #0008)}}
.tel{{position:absolute;inset:0;border-radius:54px;background:linear-gradient(135deg,#5a5d66,#1d1e22 30%,#3b3d44);padding:9px;box-shadow:0 50px 100px #000d,0 0 0 1px #0008}}
.tel div{{width:100%;height:100%;border-radius:46px;background:#09090A url({tel.yol.as_uri()}) 0 6px/100% auto no-repeat}}
.kart{{position:absolute;inset:0;border-radius:26px;box-shadow:0 0 0 1px #ffffff2b,0 40px 80px #000c;background:{KART} url({arka.yol.as_uri()}) {-x * 1.067:.1f}px {-y * 1.067:.1f}px/{390 * 1.067:.1f}px auto no-repeat}}
canvas{{position:absolute;inset:0}}</style>{'<canvas width="1380" height="645"></canvas>' if yb else ''}
<div class="kw"><div class="kart" data-g="{arka.yol.as_uri()}"></div>{kar('k1', 372)}</div>
<div class="tw"><div class="tel" data-g="{tel.yol.as_uri()}"><div></div></div>{kar('k2', 356)}</div>{atki}
<div class="sol"><img src="{ikon}" data-g="{ikon}"><div class="v">{surum}</div><div class="c">{simge}</div></div>{KAR_BETIGI if yb else ''}""", KAPAK_BOYU


def _zemin(renk, yer):
    return (f"body{{background:radial-gradient(930px 630px at {yer},{renk} 0,{renk}55 40%,transparent 72%),#0b0c0c}}"
            "#tuval{display:flex;align-items:center;justify-content:center}")


def _oyun_solu(c, g):
    """Solda kapak, oyun adı, (ayarda verildiyse) bilgisayar ve karar cümlesindeki ayarın FPS'i."""
    pc = f"<i>{html.escape(c.yazilar['pc'])}</i>" if g.get("pc") else ""
    return (f"""<div class="a sig">{c.parca(*c.kutular['kapak'], 180, 'k')}<b>{html.escape(c.yazilar['oyun'])}</b>{pc}"""
            f"""<span style="color:{c.yazilar['renk']}">{html.escape(c.yazilar['fps'])}</span></div>""")


SOL = """.k{border-radius:27px;box-shadow:0 21px 45px #0009}
.a{width:400px}.a b{display:block;font-size:50px;font-weight:600;margin:30px 0 8px;letter-spacing:-.9px;white-space:nowrap}
.a i{display:block;font-style:normal;font-size:28px;color:#A1A1AA;margin:0 0 14px;white-space:normal;line-height:1.25}
.a span{display:block;font-size:69px;font-weight:600;letter-spacing:-2px;white-space:normal;line-height:1.05}"""


def fps(g, dil, klasor):
    """Solda oyun ve FPS'i, sağda ayarlara göre FPS satırları (oyun sayfasından kesilir)."""
    c = Cekim(klasor, dil, g["ad"])
    bx, by, bs, ba = c.kutular["fpsBasligi"]
    sx, sy, ss, sa = c.kutular["fpsSatirlari"]
    return f"""<style>{_zemin(g['renk'], '82% 24%')}#tuval{{gap:64px}}{SOL}
.b{{background:{KART};border-radius:39px;box-shadow:0 0 0 1.5px #ffffff26,0 45px 90px #000a;padding:36px 30px 30px}}.b img+img{{margin-top:20px}}</style>
{_oyun_solu(c, g)}
<div class="b">{c.parca(bx, by, bs, ba, 742)}{c.parca(sx, sy, ss, sa, 742)}</div>""", 705


def karar(g, dil, klasor):
    """Solda oyun, bilgisayar ve FPS'i, sağda sayfadaki karar cümlesi ve ayar çubuğu.
    Açılmayan oyunda ayar çubuğu yoktur: onun yerine neden kutusu kesilir."""
    c = Cekim(klasor, dil, g["ad"])
    k = c.keskinlik
    kx, ky, ks, ka = c.kutular["karar"]
    sag = max(ks, c.en - 20 * k)
    if "ayarAdlari" in c.kutular:
        _, ay, _, aa = c.kutular["ayarAdlari"]
        alt = c.parca(kx, ay - 14 * k, sag, aa + 2 * k, 740)
    else:
        ax, ay, asag, aa = c.kutular["acilmazKutusu"]
        alt = c.parca(ax, ay, asag, aa, 740)
    return f"""<style>{_zemin(g['renk'], '82% 24%')}#tuval{{gap:64px}}{SOL}
.a i{{font-size:26px;white-space:nowrap;line-height:1.2}}
.b{{background:#09090A;border-radius:39px;box-shadow:0 0 0 1.5px #ffffff26,0 45px 90px #000a;padding:44px 36px 40px}}.b img+img{{margin-top:44px}}</style>
{_oyun_solu(c, g)}
<div class="b">{c.parca(kx, ky, sag, ka, 740)}{alt}</div>""", 705


def cozunurluk(g, dil, klasor):
    """Solda oyun ve 1080p FPS'i, sağda beş çözünürlüğün Yüksek ayar FPS'i (uygulamanın kendi hesabı)."""
    c = Cekim(klasor, dil, g["ad"])
    satir = "".join(
        f'<div class="s"><b>{html.escape(s["etiket"])}</b><span style="color:{s["renk"]}">{html.escape(s["fps"])}</span></div>'
        for s in c.yazilar["cozunurlukler"])
    return f"""<style>{_zemin(g['renk'], '82% 24%')}#tuval{{gap:64px}}{SOL}
.a b{{white-space:normal}}
.b{{background:{KART};border-radius:39px;box-shadow:0 0 0 1.5px #ffffff26,0 45px 90px #000a;padding:28px 36px 24px;width:742px}}
.s{{display:flex;justify-content:space-between;align-items:center;padding:18px 8px;border-bottom:1px solid #ffffff14}}
.s:last-child{{border-bottom:0}}.s b{{font-size:36px;font-weight:500;color:#A1A1AA}}
.s span{{font-size:40px;font-weight:600;letter-spacing:-1px}}</style>
{_oyun_solu(c, g)}
<div class="b">{satir}</div>""", 705


def liste(g, dil, klasor):
    """Solda filtrenin adı ve oyun sayısı, sağda listenin ilk satırları (Oyunlar sayfasından kesilir)."""
    c = Cekim(klasor, dil, g["ad"])
    k = c.keskinlik
    _, sy, _, sa = c.kutular["olcumSiralama"]
    parcalar = [(sy, sa)]
    for i in range(g.get("satir", 5)):
        _, y0, _, y1 = c.kutular[f"satir{i}"]
        parcalar.append((y0, y1))
    ic = "".join(c.parca(8 * k, y0, c.en - 8 * k, y1, 800) for y0, y1 in parcalar)
    boy = sum(round((y1 - y0) * 800 / (c.en - 16 * k)) for y0, y1 in parcalar) + 44
    return f"""<style>{_zemin(g['renk'], '82% 24%')}#tuval{{gap:52px}}
.a{{width:400px}}.a div{{width:112px;height:112px;border-radius:33px;background:#ffffff12;border:1.5px solid #ffffff24;display:grid;place-items:center}}
.a svg{{width:58px;height:58px;stroke:#fff;fill:none;stroke-width:1.9;stroke-linecap:round}}
.a b{{display:block;font-size:54px;line-height:1.15;font-weight:600;margin:34px 0 14px;letter-spacing:-1px}}
.a span{{color:#4ADE80;font-size:46px;font-weight:600;letter-spacing:-1px;white-space:nowrap}}
.b{{background:#09090A;border-radius:39px;overflow:hidden;box-shadow:0 0 0 1.5px #ffffff26,0 45px 90px #000a;padding:22px 0;width:800px;height:{boy}px}}</style>
<div class="a sig"><div><svg viewBox="0 0 24 24">{SIMGELER['filtre']}</svg></div><b>{html.escape(c.yazilar['filtre'])}</b><span>{html.escape(c.yazilar['sayi'])}</span></div>
<div class="b">{ic}</div>""", boy + 100


def arama(g, dil, klasor):
    """Yan yana iki arama: solda yazım hatasına önerilenler, sağda listede olmayan parça ve isteme düğmesi."""
    en, paneller, boylar = 638, [], []
    for ad in ("_bul", "_iste"):
        c = Cekim(klasor, dil, g["ad"] + ad)
        k = c.keskinlik
        ust, iste = c.kutular["arama"][1] - 14 * k, c.kutular["iste"]
        alt = iste[1] - 26 * k if ad == "_bul" else iste[3] + 16 * k      # solda düğmeye kadar olan bölüm
        paneller.append(f'<div class="p">{c.parca(8 * k, ust, c.en - 8 * k, alt, en)}</div>')
        boylar.append((alt - ust) * en / (c.en - 16 * k))
    boy = round(max(boylar)) + 16
    return f"""<style>{_zemin(g['renk'], '16% 22%')}#tuval{{gap:32px}}
.p{{width:{en}px;height:{boy}px;border-radius:39px;overflow:hidden;background:{KART};box-shadow:0 0 0 1.5px #ffffff26,0 45px 90px #000a}}</style>
{''.join(paneller)}""", boy + 100


def ekran(g, dil, klasor):
    """Ekranın üstünden, "alt" kutusunun altına kadar olan bölümü, tam genişlikte."""
    c = Cekim(klasor, dil, g["ad"])
    alt = min(c.boy, c.kutular[g["alt"]][3] + 18 * c.keskinlik) if g.get("alt") else c.boy
    return c.parca(0, 0, c.en, alt, EN), round(alt * EN / c.en)


SABLONLAR = {"fps": fps, "karar": karar, "liste": liste, "arama": arama, "ekran": ekran, "cozunurluk": cozunurluk}


# ---------------------------------------------------------------- çizim

def tarayici_bul():
    ortam = [os.environ.get(a) for a in ("ProgramFiles(x86)", "ProgramFiles", "LOCALAPPDATA")]
    adaylar = [Path(o) / ek for ek in (r"Microsoft\Edge\Application\msedge.exe", r"Google\Chrome\Application\chrome.exe")
               for o in ortam if o]
    adaylar += [a for a in map(shutil.which, ("msedge", "google-chrome", "chromium")) if a]
    for a in adaylar:
        if Path(a).exists():
            return str(a)
    sys.exit("Edge ya da Chrome bulunamadı.")


def ciz(tarayici, uygulama, govde, boy, gecici, ad):
    """Sayfayı 1380 x [boy] çizer; yazı tipi ya da görsel yüklenmediyse, yazı taştıysa hatayla durur."""
    yazi_tipi = "".join(f"@font-face{{font-family:Onest;font-weight:{k};src:url({(uygulama / f'assets/fonts/Onest-{d}.ttf').as_uri()})}}"
                        for k, d in ((400, "Regular"), (500, "Medium"), (600, "SemiBold")))
    kaynak, cikan = gecici / f"{ad}.html", gecici / f"{ad}.png"
    kaynak.write_text(
        f'<!doctype html><meta charset="utf-8"><style>{yazi_tipi}*{{box-sizing:border-box;margin:0}}img{{display:block}}'
        f'body{{font-family:Onest;color:#F4F4F5;overflow:hidden;width:{EN}px;height:{boy}px}}'
        f'#tuval{{position:absolute;left:0;top:0;width:{EN}px;height:{boy}px;overflow:hidden}}'
        f'#durum{{position:absolute;left:0;top:{boy + 12}px;width:{EN}px;height:60px;background:#FF0000}}</style>'
        f'<div id="tuval">{govde}</div><div id="durum"></div>{HAZIR}', encoding="utf-8")
    neden = ""
    for deneme in range(3):
        cikan.unlink(missing_ok=True)
        kod, _ = calistir([tarayici, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
                        "--no-default-browser-check", "--disable-extensions", "--force-device-scale-factor=1",
                        "--force-color-profile=srgb", "--allow-file-access-from-files",
                        f"--user-data-dir={gecici / f'profil_{threading.get_ident()}'}", f"--virtual-time-budget={5000 * (deneme + 1)}",
                        f"--window-size={EN},{boy + SERIT}", f"--screenshot={cikan}", kaynak.as_uri()],
                          CIZIM_SURESI, gecici / f"{ad}.txt")
        if kod is None:
            neden = f"tarayıcı {CIZIM_SURESI} saniyede bitmedi, kapatıldı"
            continue
        son = time.time() + 5            # Edge dosyayı bazen ana süreç kapandıktan sonra yazar
        while not cikan.exists() and time.time() < son:
            time.sleep(0.1)
        if not cikan.exists():
            neden = "tarayıcı görüntü üretmedi"
            continue
        with Image.open(cikan) as g:
            g = g.convert("RGB")
        r, y, _ = g.getpixel((20, boy + 30))
        if y > 200 and r < 80:
            return g.crop((0, 0, EN, boy))
        neden = "görsel ya da yazı tipi yüklenmedi, ya da yazı sığmadı"
    sys.exit(f"{ad}: çizilemedi ({neden}).")


def webp(g):
    """En fazla 200 KB'lık WebP; sığana kadar kalite düşer."""
    for kalite in (92, 88, 84, 80, 75, 70, 60):
        b = io.BytesIO()
        g.save(b, "WEBP", quality=kalite, method=6)
        if b.tell() <= surum_haberi.EN_BUYUK:
            return b.getvalue()
    sys.exit("Görsel 200 KB'a sığmadı.")


def push_edilmis(yol):
    r = subprocess.run(["git", "cat-file", "-e", "origin/main:" + yol.relative_to(KOK).as_posix()], cwd=KOK,
                       capture_output=True)
    return r.returncode == 0


def dosya_adi(klasor, ad, icerik, yayinda=push_edilmis):
    """Görselin dosya adı: "kapak.webp"; push edilmiş son hâli farklıysa "kapak-2.webp", "kapak-3.webp" ..."""
    var = {int(m.group(1) or 1): y for y in klasor.glob(f"{ad}*.webp")
           if (m := re.fullmatch(re.escape(ad) + r"(?:-(\d+))?\.webp", y.name))}
    if not var:
        return f"{ad}.webp"
    son = max(var)
    if var[son].read_bytes() == icerik or not yayinda(var[son]):
        return var[son].name
    return f"{ad}-{son + 1}.webp"


# ---------------------------------------------------------------- haber dosyası

def adresleri_yaz(surum, adlar, gorseller, yol=None):
    """Yeni dosya adlarını haber dosyasına yazar. adlar: {"kapak": "kapak.webp", "fps-tr": "fps-tr.webp", ...}.
    Dosya yoksa iskeletini açar: metinler boştur, elle yazılana kadar test ve Günlük raporu eksik der."""
    yol = yol or Path(surum_haberi.KLASOR) / f"{surum.replace('.', '-')}.json"
    kok = surum_haberi.GORSEL_KOKU + surum.replace(".", "-") + "/"
    if yol.exists():
        veri = json.loads(yol.read_text(encoding="utf-8"))
    else:
        def bloklar(dil):
            liste = [{"t": "p", "x": ""}]
            for g in gorseller:
                liste += [{"t": "h", "x": ""}, {"t": "p", "x": ""}, {"t": "img", "u": f"{kok}{g}-{dil}.webp"}]
            return liste
        veri = {"kapak": kok + "kapak.webp", "bloklar": bloklar("tr"),
                "diller": {d: {"baslik": "", "ozet": "", "bloklar": bloklar(d)} for d in surum_haberi.DILLER}}
    if "kapak" in adlar:
        veri["kapak"] = kok + adlar["kapak"]
    for d in [veri, *veri["diller"].values()]:
        for b in d["bloklar"]:
            if b["t"] == "img":
                ad = re.sub(r"(-\d+)?\.webp$", "", b["u"].rsplit("/", 1)[-1])
                b["u"] = kok + adlar[ad] if ad in adlar else b["u"]
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_text(haber_metni(veri), encoding="utf-8", newline="\n")
    return yol


def haber_metni(veri):
    """Blok başına bir satır: elle okunup düzeltilebilsin."""
    s = lambda x: json.dumps(x, ensure_ascii=False)
    liste = lambda bloklar, girinti: "[\n" + ",\n".join(girinti + " " + s(b) for b in bloklar) + f"\n{girinti}]"
    diller = ",\n".join(f'  {s(d)}: {{\n   "baslik": {s(v["baslik"])},\n   "ozet": {s(v["ozet"])},\n'
                        f'   "bloklar": {liste(v["bloklar"], "   ")}\n  }}' for d, v in veri["diller"].items())
    return f'{{\n "kapak": {s(veri["kapak"])},\n "bloklar": {liste(veri["bloklar"], " ")},\n "diller": {{\n{diller}\n }}\n}}\n'


def main():
    a = argparse.ArgumentParser(description="Sürüm haberinin kapağını ve metin içi görsellerini üretir.")
    a.add_argument("surum", help="ör. 0.12.2")
    a.add_argument("--uygulama", default=os.environ.get("KALDIRIRMI_UYGULAMA") or str(KOK.parent / "kaldirirmi"),
                   help="Flutter projesinin klasörü")
    a.add_argument("--yalniz", default="", help="yalnız bu görseller, virgülle (kapak,fps)")
    a.add_argument("--ekran-atla", action="store_true", help="önceki çekimi kullan")
    s = a.parse_args()
    if not re.fullmatch(r"\d+\.\d+\.\d+", s.surum):
        sys.exit("Sürüm 0.12.2 biçiminde olmalı.")
    uygulama = Path(s.uygulama).resolve()
    if not (uygulama / "tool/ekran_goruntuleri.dart").exists():
        sys.exit(f"Uygulama projesi bulunamadı: {uygulama} (--uygulama ya da KALDIRIRMI_UYGULAMA ile ver)")
    ayar, basla = ayar_oku(s.surum), time.time()
    hepsi = ["kapak"] + [g["ad"] for g in ayar["gorseller"]]
    adlar = [x for x in s.yalniz.split(",") if x] or hepsi
    if bilinmeyen := [x for x in adlar if x not in hepsi]:
        sys.exit(f"Bilinmeyen görsel: {', '.join(bilinmeyen)} (var olanlar: {', '.join(hepsi)})")
    ham = uygulama / "build/haber_ekranlari" / s.surum
    if not s.ekran_atla:
        plan = cekim_plani(ayar, adlar)
        print(f"[1/2] {len(plan)} ekran çekiliyor...", flush=True)
        ekranlari_cek(plan, uygulama, ham)

    sayfalar = {"kapak": kapak(s.surum, ayar, ham, uygulama)} if "kapak" in adlar else {}
    for g in ayar["gorseller"]:
        if g["ad"] in adlar:
            sayfalar.update({f"{g['ad']}-{dil}": SABLONLAR[g["sablon"]](g, dil, ham) for dil in DILLER})
    print(f"[2/2] {len(sayfalar)} görsel çiziliyor...", flush=True)
    tarayici = tarayici_bul()
    with tempfile.TemporaryDirectory(prefix="haber_", ignore_cleanup_errors=True) as t:
        def yap(x):
            ad, (govde, boy) = x
            g = ciz(tarayici, uygulama, govde, boy, Path(t), ad)
            return ad, g.size, webp(g)
        with ThreadPoolExecutor(CIZIM_SUREC) as havuz:
            sonuc = list(havuz.map(yap, sayfalar.items()))
    klasor = Path(surum_haberi.GORSEL_KLASORU) / s.surum.replace(".", "-")
    klasor.mkdir(parents=True, exist_ok=True)
    yeni_adlar = {}
    for ad, (en, boy), icerik in sonuc:
        yeni_adlar[ad] = dosya_adi(klasor, ad, icerik)
        (klasor / yeni_adlar[ad]).write_bytes(icerik)
        print(f"  {yeni_adlar[ad]:20} {en}x{boy}  {len(icerik) / 1024:.0f} KB")
    yol = adresleri_yaz(s.surum, yeni_adlar, hepsi[1:])
    print(f"Tamam ({time.time() - basla:.0f} sn): {klasor}\nMetinler: {yol}")
    if eksik := surum_haberi.eksikler(s.surum):
        print(f"Yayına hazır değil, {len(eksik)} eksik:\n  " + "\n  ".join(eksik[:12]))


if __name__ == "__main__":
    for akis in (sys.stdout, sys.stderr):
        akis.reconfigure(encoding="utf-8", errors="replace")
    main()
