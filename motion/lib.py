"""Briques communes : easing, sticker, illustrations vectorielles, étincelles."""
import math
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = __file__.rsplit("/", 1)[0]
FONT_BLACK = "/usr/share/fonts/opentype/inter/Inter-Black.otf"

# Palette reprise de la vidéo OPENMIND'Z
MAGENTA = (232, 70, 226)
MAGENTA_L = (240, 130, 236)
CYAN = (28, 159, 188)
CYAN_L = (90, 200, 222)
DARK = (22, 22, 26)
WHITE = (255, 255, 255)
GREY = (205, 205, 210)
YELLOW = (255, 206, 64)


# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease_out_back(t, s=1.70158):
    t = clamp(t) - 1
    return t * t * ((s + 1) * t + s) + 1


def ease_in_back(t, s=1.70158):
    t = clamp(t)
    return t * t * ((s + 1) * t - s)


def ease_out_cubic(t):
    return 1 - (1 - clamp(t)) ** 3


def ease_in_out(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


# ---------------------------------------------------------------- sticker
def load_sticker(width):
    """Sticker recadré + ombre portée douce, redimensionné à `width`."""
    im = Image.open(f"{HERE}/assets/sticker.png").convert("RGBA")
    im = im.crop(im.getbbox())
    h = round(im.height * width / im.width)
    im = im.resize((width, h), Image.LANCZOS)
    pad = 40
    out = Image.new("RGBA", (width + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
    shadow = Image.new("RGBA", out.size, (0, 0, 0, 0))
    a = im.getchannel("A").point(lambda v: v * 0.28)
    shadow.paste((20, 20, 30, 255), (pad + 10, pad + 16), a)
    shadow = shadow.filter(ImageFilter.GaussianBlur(14))
    out.alpha_composite(shadow)
    out.alpha_composite(im, (pad, pad))
    return out, pad


def transform(img, scale=1.0, angle=0.0, sx=1.0, sy=1.0):
    """Mise à l'échelle (avec squash/stretch) + rotation, ancre au bas-centre.
    Retourne (image, décalage x du point d'ancrage, décalage y)."""
    w = max(1, round(img.width * scale * sx))
    h = max(1, round(img.height * scale * sy))
    im = img.resize((w, h), Image.BICUBIC) if (w, h) != img.size else img
    if abs(angle) > 0.01:
        # rotation autour du bas-centre : on double la hauteur pour centrer le pivot
        big = Image.new("RGBA", (w, 2 * h), (0, 0, 0, 0))
        big.paste(im, (0, 0))
        big = big.rotate(angle, resample=Image.BICUBIC, expand=True)
        bb = big.getbbox() or (0, 0, 1, 1)
        cx, cy = big.width / 2, big.height / 2
        im = big.crop(bb)
        return im, cx - bb[0], cy - bb[1]
    return im, w / 2, h


def paste_anchor(canvas, im, ax, ay, x, y, opacity=1.0):
    """Colle `im` pour que son point d'ancrage (ax, ay) tombe en (x, y)."""
    if opacity <= 0:
        return
    if opacity < 1:
        im = im.copy()
        im.putalpha(im.getchannel("A").point(lambda v: v * opacity))
    _safe(canvas, im, round(x - ax), round(y - ay))


def _safe(canvas, im, x, y):
    # recadre la partie hors champ (alpha_composite refuse les coordonnées négatives)
    l, t = max(0, -x), max(0, -y)
    r, b = min(im.width, canvas.width - x), min(im.height, canvas.height - y)
    if r <= l or b <= t:
        return
    canvas.alpha_composite(im.crop((l, t, r, b)), (x + l, y + t))


# ---------------------------------------------------------------- étincelles ✦
def star4(d, cx, cy, r, color, thin=0.28):
    pts = []
    for i in range(8):
        a = math.pi / 4 * i - math.pi / 2
        rr = r if i % 2 == 0 else r * thin
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=color)


def sparkles(canvas, t, spots, seed=0, rate=2.2):
    """Petites étoiles ✦ qui scintillent (style des puces de la vidéo)."""
    d = ImageDraw.Draw(canvas)
    for i, (x, y, r, col) in enumerate(spots):
        ph = t * rate + i * 1.7 + seed
        k = 0.5 + 0.5 * math.sin(ph * math.pi)
        if k > 0.08:
            star4(d, x, y, r * (0.35 + 0.65 * k), col + (round(255 * min(1, k * 1.4)),))


# ---------------------------------------------------------------- illustrations
SS = 2          # suréchantillonnage pour des bords lisses
SIZE = 400      # taille finale (px) de chaque illustration


def _canvas():
    im = Image.new("RGBA", (SIZE * SS, SIZE * SS), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def _done(im):
    return im.resize((SIZE, SIZE), Image.LANCZOS)


def _S(*v):
    return [x * SS for x in v]


def _font(px):
    return ImageFont.truetype(FONT_BLACK, round(px * SS))


def _shadow_ellipse(d, cx, w, y=372):
    d.ellipse(_S(cx - w / 2, y - 10, cx + w / 2, y + 10), fill=(0, 0, 0, 40))


def ill_globe(t):
    im, d = _canvas()
    _shadow_ellipse(d, 200, 220)
    d.ellipse(_S(70, 60, 330, 320), fill=CYAN, outline=DARK, width=8 * SS)
    # méridiens qui tournent
    for k in range(3):
        ph = (t * 0.35 + k / 3) % 1
        w = abs(math.cos(ph * math.pi)) * 130
        d.ellipse(_S(200 - w, 64, 200 + w, 316), outline=WHITE + (150,), width=4 * SS)
    for y, w in ((130, 110), (190, 130), (250, 110)):
        d.line(_S(200 - w, y, 200 + w, y), fill=WHITE + (150,), width=4 * SS)
    # continents stylisés
    d.ellipse(_S(115, 115, 185, 175), fill=MAGENTA_L)
    d.ellipse(_S(210, 200, 285, 265), fill=MAGENTA_L)
    d.ellipse(_S(225, 105, 265, 140), fill=MAGENTA_L)
    d.ellipse(_S(70, 60, 330, 320), outline=DARK, width=8 * SS)
    # anneau orbital
    d.arc(_S(20, 150, 380, 240), 160, 380, fill=MAGENTA, width=10 * SS)
    a = math.radians((t * 120) % 360)
    sx, sy = 200 + 180 * math.cos(a), 195 + 45 * math.sin(a)
    if math.sin(a) > -0.3:
        d.ellipse(_S(sx - 14, sy - 14, sx + 14, sy + 14), fill=YELLOW, outline=DARK, width=4 * SS)
    return _done(im)


def ill_robot(t):
    im, d = _canvas()
    _shadow_ellipse(d, 200, 230)
    # antenne qui oscille
    a = math.radians(math.sin(t * 5) * 12)
    tx, ty = 200 + 60 * math.sin(a), 120 - 60 * math.cos(a)
    d.line(_S(200, 120, tx, ty), fill=DARK, width=8 * SS)
    d.ellipse(_S(tx - 18, ty - 18, tx + 18, ty + 18), fill=MAGENTA, outline=DARK, width=5 * SS)
    # oreilles
    d.rounded_rectangle(_S(52, 175, 82, 245), 10 * SS, fill=CYAN, outline=DARK, width=6 * SS)
    d.rounded_rectangle(_S(318, 175, 348, 245), 10 * SS, fill=CYAN, outline=DARK, width=6 * SS)
    # tête
    d.rounded_rectangle(_S(78, 115, 322, 340), 48 * SS, fill=DARK)
    d.rounded_rectangle(_S(102, 145, 298, 270), 30 * SS, fill=(40, 40, 48))
    # yeux qui clignent
    blink = 1.0 if (t % 2.6) > 0.15 else 0.15
    for ex in (155, 245):
        h = 26 * blink
        d.rounded_rectangle(_S(ex - 22, 205 - h, ex + 22, 205 + h), 18 * SS * blink + 1, fill=CYAN_L)
    # bouche LED
    for i in range(5):
        on = (i + int(t * 8)) % 5 < 3
        d.rounded_rectangle(_S(142 + i * 24, 293, 160 + i * 24, 309), 4 * SS,
                            fill=MAGENTA if on else (70, 70, 80))
    return _done(im)


def ill_chip(t):
    im, d = _canvas()
    _shadow_ellipse(d, 200, 230)
    # pistes qui s'allument
    glow = 0.5 + 0.5 * math.sin(t * 4)
    for i in range(5):
        p = 110 + i * 45
        col = CYAN if (i + int(t * 6)) % 2 else MAGENTA
        for seg in (((p, 20), (p, 90)), ((p, 310), (p, 380)), ((20, p), (90, p)), ((310, p), (380, p))):
            d.line(_S(*seg[0], *seg[1]), fill=col, width=7 * SS)
        for (x, y) in ((p, 20), (p, 380), (20, p), (380, p)):
            d.ellipse(_S(x - 9, y - 9, x + 9, y + 9), fill=col)
    d.rounded_rectangle(_S(85, 85, 315, 315), 34 * SS, fill=DARK)
    d.rounded_rectangle(_S(110, 110, 290, 290), 22 * SS, outline=CYAN, width=round((4 + 4 * glow) * SS))
    f = _font(92)
    d.text(_S(200, 202), "IA", font=f, anchor="mm", fill=WHITE)
    return _done(im)


def ill_stopwatch(t):
    im, d = _canvas()
    _shadow_ellipse(d, 200, 220)
    d.rounded_rectangle(_S(175, 30, 225, 70), 8 * SS, fill=DARK)
    d.rounded_rectangle(_S(160, 22, 240, 44), 10 * SS, fill=MAGENTA, outline=DARK, width=5 * SS)
    d.line(_S(300, 95, 330, 65), fill=DARK, width=14 * SS)
    d.ellipse(_S(60, 70, 340, 350), fill=WHITE, outline=DARK, width=12 * SS)
    # arc de progression qui tourne vite
    sweep = (t * 360 * 0.9) % 360
    d.pieslice(_S(85, 95, 315, 325), -90, -90 + sweep, fill=CYAN_L + (170,))
    for k in range(12):
        a = math.radians(k * 30)
        r1, r2 = (100, 120) if k % 3 else (90, 120)
        d.line(_S(200 + r1 * math.sin(a), 210 - r1 * math.cos(a),
                  200 + r2 * math.sin(a), 210 - r2 * math.cos(a)), fill=DARK, width=6 * SS)
    a = math.radians(sweep)
    d.line(_S(200, 210, 200 + 95 * math.sin(a), 210 - 95 * math.cos(a)), fill=MAGENTA, width=10 * SS)
    d.ellipse(_S(186, 196, 214, 224), fill=DARK)
    # traits de vitesse
    for i, y in enumerate((150, 210, 270)):
        L = 30 + 20 * math.sin(t * 9 + i)
        d.line(_S(40 - L, y, 40, y), fill=CYAN, width=8 * SS)
    return _done(im)


def ill_question(t):
    im, d = _canvas()
    _shadow_ellipse(d, 200, 200)
    d.polygon(_S(115, 270, 100, 352, 195, 270), fill=MAGENTA, outline=DARK)
    d.line(_S(115, 270, 100, 352, 195, 270), fill=DARK, width=9 * SS, joint="curve")
    d.rounded_rectangle(_S(50, 40, 350, 290), 70 * SS, fill=MAGENTA, outline=DARK, width=9 * SS)
    d.polygon(_S(122, 280, 112, 330, 182, 280), fill=MAGENTA)
    wob = math.sin(t * 6) * 8
    q = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(q).text(_S(200, 168), "?", font=_font(190), anchor="mm", fill=WHITE)
    q = q.rotate(wob, center=_S(200, 168), resample=Image.BICUBIC)
    im.alpha_composite(q)
    return _done(im)


def ill_briefcase(t):
    im, d = _canvas()
    _shadow_ellipse(d, 200, 240)
    # flèches circulaires « changement »
    rot = (t * 90) % 360
    for k in range(2):
        a0 = rot + k * 180
        d.arc(_S(20, 20, 380, 380), a0 + 20, a0 + 140, fill=CYAN if k else MAGENTA, width=14 * SS)
        a = math.radians(a0 + 140)
        cx, cy = 200 + 180 * math.cos(a), 200 + 180 * math.sin(a)
        tang = a + math.pi / 2
        pts = [(cx + 26 * math.cos(tang), cy + 26 * math.sin(tang)),
               (cx + 20 * math.cos(a), cy + 20 * math.sin(a)),
               (cx - 20 * math.cos(a), cy - 20 * math.sin(a))]
        d.polygon([(x * SS, y * SS) for x, y in pts], fill=CYAN if k else MAGENTA)
    d.rounded_rectangle(_S(160, 105, 240, 150), 16 * SS, outline=DARK, width=12 * SS)
    d.rounded_rectangle(_S(85, 135, 315, 300), 28 * SS, fill=DARK)
    d.rectangle(_S(85, 200, 315, 212), fill=(60, 60, 70))
    d.rounded_rectangle(_S(180, 188, 220, 226), 8 * SS, fill=YELLOW, outline=DARK, width=4 * SS)
    return _done(im)


def ill_warning(t):
    im, d = _canvas()
    _shadow_ellipse(d, 200, 260)
    blink = 0.5 + 0.5 * math.sin(t * 10)
    halo = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(halo).polygon(_S(200, 45, 350, 325, 50, 325), fill=MAGENTA + (round(170 * blink),))
    im.alpha_composite(halo.filter(ImageFilter.GaussianBlur(14 * SS)))
    d.polygon(_S(200, 40, 365, 335, 35, 335), fill=MAGENTA, outline=DARK)
    d.line(_S(200, 40, 365, 335, 35, 335, 200, 40), fill=DARK, width=12 * SS, joint="curve")
    d.rounded_rectangle(_S(186, 130, 214, 255), 14 * SS, fill=WHITE)
    d.ellipse(_S(184, 272, 216, 304), fill=WHITE)
    return _done(im)


def ill_siren(t):
    im, d = _canvas()
    _shadow_ellipse(d, 200, 250)
    # faisceaux rotatifs
    beams = Image.new("RGBA", im.size, (0, 0, 0, 0))
    bd = ImageDraw.Draw(beams)
    rot = (t * 260) % 360
    for k in range(2):
        a = math.radians(rot + 180 * k)
        for spread, alpha in ((0.32, 70), (0.18, 110)):
            p1 = (200 + 185 * math.cos(a - spread), 190 + 110 * math.sin(a - spread))
            p2 = (200 + 185 * math.cos(a + spread), 190 + 110 * math.sin(a + spread))
            bd.polygon([(200 * SS, 190 * SS), (p1[0] * SS, p1[1] * SS), (p2[0] * SS, p2[1] * SS)],
                       fill=MAGENTA + (alpha,))
    im.alpha_composite(beams.filter(ImageFilter.GaussianBlur(6 * SS)))
    d.rounded_rectangle(_S(80, 300, 320, 350), 14 * SS, fill=DARK)
    flash = 0.5 + 0.5 * math.sin(t * 16)
    col = tuple(round(MAGENTA[i] * (0.75 + 0.25 * flash) + 255 * 0.25 * flash * (i != 1)) for i in range(3))
    col = tuple(min(255, c) for c in col)
    d.pieslice(_S(110, 120, 290, 420), 180, 360, fill=col, outline=DARK, width=10 * SS)
    d.rectangle(_S(110, 268, 290, 300), fill=col)
    d.line(_S(110, 270, 110, 300), fill=DARK, width=10 * SS)
    d.line(_S(290, 270, 290, 300), fill=DARK, width=10 * SS)
    d.rounded_rectangle(_S(145, 175, 170, 250), 12 * SS, fill=WHITE + (200,))
    return _done(im)


def ill_stairs(t):
    im, d = _canvas()
    _shadow_ellipse(d, 200, 300)
    for i in range(4):
        x0 = 40 + i * 80
        top = 330 - (i + 1) * 60
        d.rectangle(_S(x0, top, x0 + 80, 345), fill=CYAN if i % 2 == 0 else CYAN_L, outline=DARK, width=6 * SS)
    # flèche qui monte en boucle
    p = (t * 0.6) % 1
    e = ease_in_out(p)
    x, y = 70 + e * 230, 245 - e * 190
    d.line(_S(70, 245, x, y), fill=MAGENTA + (160,), width=12 * SS)
    ang = math.atan2(-190, 230)
    pts = [(x + 34 * math.cos(ang), y + 34 * math.sin(ang)),
           (x + 22 * math.cos(ang + 2.2), y + 22 * math.sin(ang + 2.2)),
           (x + 22 * math.cos(ang - 2.2), y + 22 * math.sin(ang - 2.2))]
    d.polygon([(a * SS, b * SS) for a, b in pts], fill=MAGENTA, outline=DARK)
    # drapeau au sommet
    d.line(_S(330, 90, 330, 40), fill=DARK, width=6 * SS)
    wave = math.sin(t * 7) * 6
    d.polygon(_S(330, 40, 375, 50 + wave, 330, 62), fill=MAGENTA)
    return _done(im)


def ill_bulb(t):
    im, d = _canvas()
    _shadow_ellipse(d, 200, 200)
    on = ease_out_cubic(min(1, t / 0.6))
    pulse = 0.85 + 0.15 * math.sin(t * 5)
    glow = Image.new("RGBA", im.size, (0, 0, 0, 0))
    ImageDraw.Draw(glow).ellipse(_S(85, 45, 315, 285), fill=YELLOW + (round(190 * on * pulse),))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(16 * SS)))
    for k in range(8):
        a = math.radians(k * 45 - 90 + 22.5)
        r1, r2 = 150, 150 + 34 * on * pulse
        d.line(_S(200 + r1 * math.cos(a), 165 + r1 * math.sin(a),
                  200 + r2 * math.cos(a), 165 + r2 * math.sin(a)),
               fill=(MAGENTA if k % 2 else CYAN) + (round(255 * on),), width=10 * SS)
    body = tuple(round(GREY[i] + (YELLOW[i] - GREY[i]) * on) for i in range(3))
    d.ellipse(_S(95, 55, 305, 265), fill=body, outline=DARK, width=10 * SS)
    d.rectangle(_S(150, 240, 250, 270), fill=body)
    d.line(_S(150, 240, 150, 272), fill=DARK, width=10 * SS)
    d.line(_S(250, 240, 250, 272), fill=DARK, width=10 * SS)
    d.line(_S(170, 200, 185, 160, 200, 200, 215, 160, 230, 200), fill=DARK, width=7 * SS, joint="curve")
    for i in range(3):
        d.rounded_rectangle(_S(150, 272 + i * 24, 250, 292 + i * 24), 8 * SS, fill=(90, 90, 100) if i % 2 else DARK)
    d.rounded_rectangle(_S(175, 344, 225, 360), 6 * SS, fill=DARK)
    d.ellipse(_S(130, 90, 165, 140), fill=WHITE + (180,))
    return _done(im)


ILLUSTRATIONS = {
    "globe": ill_globe, "robot": ill_robot, "puce_ia": ill_chip, "chrono": ill_stopwatch,
    "question": ill_question, "metiers": ill_briefcase, "attention": ill_warning,
    "danger": ill_siren, "evoluer": ill_stairs, "ampoule": ill_bulb,
}
