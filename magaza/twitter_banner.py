"""X (Twitter) kapak görseli: 1500x500.

X'te profil fotoğrafı kapağın sol alt köşesine biner ve telefonlarda üst/alt kenar biraz kırpılır;
bu yüzden yazılar ortada, telefon görüntüleri sağda tutulur.
Kullanım: python3 twitter_banner.py  ->  twitter_banner.png ve twitter_banner_yakinda.png
"""
import os as _os
_KOK = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1500, 500
F = "/usr/share/fonts/opentype/inter/Inter-"
U = _os.path.join(_KOK, "magaza", "kaynak") + _os.sep  # kaynak ekran görüntüleri
LIME = (184, 255, 61)


def font(stil, boy):
    return ImageFont.truetype(F + stil + ".otf", boy)


def karistir(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def arka_plan():
    # Uygulama ikonundaki okyanus geçişi (koyu lacivert -> mavi -> camgöbeği)
    renk = [(11, 16, 54), (30, 58, 138), (3, 105, 161)]
    bg = Image.new("RGB", (W, H))
    px = bg.load()
    for x in range(W):
        for y in range(H):
            t = min(1, max(0, (x / W) * 0.8 + (y / H) * 0.3))
            px[x, y] = karistir(renk[0], renk[1], t / 0.55) if t < 0.55 else karistir(renk[1], renk[2], (t - 0.55) / 0.45)
    bg = bg.convert("RGBA")
    # Hafif lime parıltılar
    parilti = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(parilti)
    d.ellipse((380, -120, 900, 380), fill=LIME + (34,))
    d.ellipse((1050, 160, 1550, 640), fill=(56, 189, 248, 60))
    bg = Image.alpha_composite(bg, parilti.filter(ImageFilter.GaussianBlur(110)))
    # Çok soluk ızgara (oyun/teknoloji havası)
    izgara = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(izgara)
    for x in range(0, W, 50):
        d.line((x, 0, x, H), fill=(255, 255, 255, 9))
    for y in range(0, H, 50):
        d.line((0, y, W, y), fill=(255, 255, 255, 9))
    return Image.alpha_composite(bg, izgara)


def telefon(dosya, yukseklik, aci):
    """Ekran görüntüsünden çerçeveli, gölgeli, eğik bir telefon görseli yapar."""
    ss = Image.open(U + dosya).convert("RGB")
    ss = ss.crop((0, 110, ss.width, ss.height - 90))  # üstte durum çubuğu, altta gezinme çubuğu
    gen = int(ss.width * yukseklik / ss.height)
    ss = ss.resize((gen, yukseklik), Image.LANCZOS).convert("RGBA")
    r, kenar = 30, 9
    maske = Image.new("L", ss.size, 0)
    ImageDraw.Draw(maske).rounded_rectangle((0, 0, gen, yukseklik), radius=r, fill=255)
    ss.putalpha(maske)
    gw, gh = gen + 2 * kenar, yukseklik + 2 * kenar
    tel = Image.new("RGBA", (gw + 120, gh + 120), (0, 0, 0, 0))
    golge = Image.new("RGBA", tel.size, (0, 0, 0, 0))
    ImageDraw.Draw(golge).rounded_rectangle((60, 78, 60 + gw, 78 + gh), radius=r + kenar, fill=(0, 0, 0, 160))
    tel = Image.alpha_composite(tel, golge.filter(ImageFilter.GaussianBlur(24)))
    ImageDraw.Draw(tel).rounded_rectangle((60, 60, 60 + gw, 60 + gh), radius=r + kenar,
                                          fill=(18, 20, 32, 255), outline=(255, 255, 255, 55), width=2)
    tel.alpha_composite(ss, (60 + kenar, 60 + kenar))
    return tel.rotate(aci, resample=Image.BICUBIC, expand=True)


def etiketler(bg, x, y, liste, f):
    katman = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(katman)
    for metin, ana in liste:
        w = d.textlength(metin, font=f)
        if ana:  # dolu beyaz etiket (öne çıkan bilgi)
            d.rounded_rectangle((x, y, x + w + 34, y + 44), radius=22, fill=(255, 255, 255, 255))
            d.text((x + 17, y + 9), metin, font=f, fill=(11, 16, 54, 255))
        else:
            d.rounded_rectangle((x, y, x + w + 34, y + 44), radius=22, fill=LIME + (38,), outline=LIME + (255,), width=2)
            d.text((x + 17, y + 9), metin, font=f, fill=LIME + (255,))
        x += w + 34 + 12
    return Image.alpha_composite(bg, katman), x


def kapak(dosya_adi, yakinda):
    bg = arka_plan()

    # Sağda iki telefon: arkada oyun detayı, önde ana sayfa
    arka = telefon("992a8f3e-image.jpg", 470, -7)
    on = telefon("9cacd1ae-image.jpg", 500, 6)
    bg.alpha_composite(arka, (1185, -40))
    bg.alpha_composite(on, (985, -10))

    # Yazılar (profil fotoğrafının bindiği sol alt köşeden uzak)
    d = ImageDraw.Draw(bg)
    x0 = 440
    d.text((x0, 92), "KALDIRIR MI?", font=font("Bold", 22), fill=LIME, spacing=4)
    d.text((x0, 124), "Bilgisayarın hangi", font=font("ExtraBold", 56), fill=(255, 255, 255))
    d.text((x0, 190), "oyunları kaldırır?", font=font("ExtraBold", 56), fill=(255, 255, 255))
    d.text((x0, 272), "Donanımını seç, her oyunda kaç FPS", font=font("Medium", 25), fill=(214, 228, 255))
    d.text((x0, 306), "alacağını önceden gör.", font=font("Medium", 25), fill=(214, 228, 255))
    liste = [("1500+ oyun", False), ("DLSS / FSR", False)]
    if yakinda:
        liste.append(("Yakında Google Play'de", True))
    else:
        liste.append(("Laptop watt hesabı", False))
    bg, sag = etiketler(bg, x0, 360, liste, font("SemiBold", 20))
    bg.convert("RGB").save(dosya_adi, optimize=True)
    print(dosya_adi, "etiketlerin sağ kenarı:", int(sag))


kapak("twitter_banner.png", yakinda=False)
kapak("twitter_banner_yakinda.png", yakinda=True)
