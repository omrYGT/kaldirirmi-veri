import os as _os
_KOK = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H = 1024, 500
F = "/usr/share/fonts/opentype/inter/Inter-"
def font(stil, boy): return ImageFont.truetype(F + stil + ".otf", boy)

# Arka plan: uygulama ikonundaki okyanus geçişi (koyu lacivert -> mavi -> camgöbeği)
def karistir(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
renk = [(11, 16, 54), (30, 58, 138), (3, 105, 161)]
bg = Image.new("RGB", (W, H))
px = bg.load()
for x in range(W):
    for y in range(H):
        t = min(1, max(0, (x / W) * 0.75 + (y / H) * 0.35))
        px[x, y] = karistir(renk[0], renk[1], t / 0.6) if t < 0.6 else karistir(renk[1], renk[2], (t - 0.6) / 0.4)

# Hafif lime parıltı (ikonun vurgu rengi)
parilti = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(parilti)
d.ellipse((60, 40, 460, 440), fill=(184, 255, 61, 60))
parilti = parilti.filter(ImageFilter.GaussianBlur(90))
bg = Image.alpha_composite(bg.convert("RGBA"), parilti)

# İkon (yuvarlatılmış köşeli) + gölge
boy = 300
ikon = Image.open(_os.path.join(_KOK, "ikon", "cikti", "tam.png")).convert("RGBA").resize((boy, boy), Image.LANCZOS)
maske = Image.new("L", (boy, boy), 0)
ImageDraw.Draw(maske).rounded_rectangle((0, 0, boy, boy), radius=68, fill=255)
ikon.putalpha(maske)
golge = Image.new("RGBA", (W, H), (0, 0, 0, 0))
ImageDraw.Draw(golge).rounded_rectangle((110, 118, 110 + boy, 118 + boy), radius=68, fill=(0, 0, 0, 140))
golge = golge.filter(ImageFilter.GaussianBlur(22))
bg = Image.alpha_composite(bg, golge)
bg.alpha_composite(ikon, (100, 100))

# Metinler
d = ImageDraw.Draw(bg)
x0 = 445
d.text((x0, 118), "Kaldırır Mı?", font=font("ExtraBold", 84), fill=(255, 255, 255))
d.text((x0, 222), "Bilgisayarın hangi oyunları", font=font("Medium", 32), fill=(214, 228, 255))
d.text((x0, 262), "kaldırır, kaç FPS alırsın?", font=font("Medium", 32), fill=(214, 228, 255))

# Etiketler
lime = (184, 255, 61)
katman = Image.new("RGBA", (W, H), (0, 0, 0, 0))
dk = ImageDraw.Draw(katman)
x = x0
f = font("SemiBold", 22)
for etiket in ["1500+ oyun", "FPS tahmini", "DLSS / FSR"]:
    w = dk.textlength(etiket, font=f)
    dk.rounded_rectangle((x, 338, x + w + 32, 382), radius=22, fill=(184, 255, 61, 38), outline=lime + (255,), width=2)
    dk.text((x + 16, 347), etiket, font=f, fill=lime + (255,))
    x += w + 32 + 12
bg = Image.alpha_composite(bg, katman)
print("sag kenar", x)

bg.convert("RGB").save("tanitim_gorseli_1024x500.png", optimize=True)
print("ok", bg.size)
