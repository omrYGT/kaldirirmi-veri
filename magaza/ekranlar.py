import os as _os
_KOK = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H = 1080, 1920
F = "/usr/share/fonts/opentype/inter/Inter-"
def font(s, b): return ImageFont.truetype(F + s + ".otf", b)
U = _os.path.join(_KOK, "magaza", "kaynak") + _os.sep  # kaynak ekran görüntüleri
import sys
# v0.4.0 ekran görüntüleri (RTX 3050 Laptop 75 W, Ryzen 5 7535HS, 16 GB). Eski görseller: eski_v03/
EKRANLAR = [  # (dosya, başlık, alt başlık); dosya None ise o görsel atlanır
 ("b53400d3-image.jpg", "Bilgisayarın hangi\noyunları kaldırır?", "Donanımını bir kez seç, 1500+ oyunu anında gör"),
 ("0e40213c-image.jpg", "Her oyun için\nanında sonuç", "CS2, VALORANT, Fortnite, PUBG ve daha fazlası"),
 ("ea2ff658-image.jpg", "Kaç FPS alacağını\nönceden öğren", "Her ayar için FPS aralığı ve güven seviyesi"),
 ("a9c0838d-image.jpg", "DLSS ve FSR ile\nne kadar artar?", "Ölçekleme açıkken FPS tahmini"),
 ("7df1f578-image.jpg", "Laptop'una göre\nhesaplar", "Ekran kartının watt değeri bile hesaba katılır"),
 ("4be9a074-image.jpg", "Yükseltince ne\nkazanırsın?", "Yeni ekran kartı ve işlemciyle FPS farkını gör"),
 ("ea7a4b2d-image.jpg", "Gereksinimleri senin\nyerine kontrol eder", "Kendi FPS'ini bildir, tahminler gelişsin"),
]
LIME = (184, 255, 61)

def arka():
    a, b, c = (11, 16, 54), (30, 58, 138), (3, 105, 161)
    bg = Image.new("RGB", (W, H))
    p = bg.load()
    for y in range(H):
        for x in range(0, W):
            t = min(1, max(0, y / H * 0.8 + x / W * 0.25))
            k = (a, b, t / 0.55) if t < 0.55 else (b, c, (t - 0.55) / 0.45)
            p[x, y] = tuple(int(k[0][i] + (k[1][i] - k[0][i]) * k[2]) for i in range(3))
    return bg.convert("RGBA")

taban = arka()
for i, (dosya, baslik, alt) in enumerate(EKRANLAR, 1):
    if dosya is None:
        print(i, "atlandı (ekran görüntüsü yok)")
        continue
    bg = taban.copy()
    d = ImageDraw.Draw(bg)
    # Başlık
    y = 90
    for satir in baslik.split("\n"):
        f = font("ExtraBold", 76)
        w = d.textlength(satir, font=f)
        d.text(((W - w) / 2, y), satir, font=f, fill=(255, 255, 255))
        y += 92
    f = font("Medium", 36)
    w = d.textlength(alt, font=f)
    d.text(((W - w) / 2, y + 16), alt, font=f, fill=LIME)
    # Ekran görüntüsü: üstteki durum çubuğunu kırp, ölçekle, yuvarlak köşe + çerçeve + gölge
    ss = Image.open(U + dosya).convert("RGB")
    ss = ss.crop((0, 110, ss.width, ss.height))
    ust = y + 90
    yuk = H - ust - 60
    gen = int(ss.width * yuk / ss.height)
    ss = ss.resize((gen, yuk), Image.LANCZOS).convert("RGBA")
    r = 46
    maske = Image.new("L", ss.size, 0)
    ImageDraw.Draw(maske).rounded_rectangle((0, 0, gen, yuk), radius=r, fill=255)
    ss.putalpha(maske)
    x0 = (W - gen) // 2
    golge = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(golge).rounded_rectangle((x0 - 6, ust + 18, x0 + gen + 6, ust + yuk + 24), radius=r, fill=(0, 0, 0, 150))
    bg = Image.alpha_composite(bg, golge.filter(ImageFilter.GaussianBlur(28)))
    cerceve = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(cerceve).rounded_rectangle((x0 - 10, ust - 10, x0 + gen + 10, ust + yuk + 10), radius=r + 10, fill=(18, 20, 32, 255), outline=(255, 255, 255, 40), width=2)
    bg = Image.alpha_composite(bg, cerceve)
    bg.alpha_composite(ss, (x0, ust))
    bg.convert("RGB").save(f"ekran_{i}.png", optimize=True)
    print(i, bg.size)
