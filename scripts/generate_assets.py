"""Generate original Fakhir Academy visual assets."""
from __future__ import annotations

import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.join(os.path.dirname(__file__), "..", "frontend", "assets")
os.makedirs(ROOT, exist_ok=True)


def font(size: int, bold: bool = False):
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def glow_layer(size, color, boxes, radius=28):
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for box in boxes:
        d.ellipse(box, fill=color)
    return layer.filter(ImageFilter.GaussianBlur(radius))


def add_stars(draw, w, h, n=90, seed=7):
    rng = random.Random(seed)
    for _ in range(n):
        x, y = rng.randint(0, w - 1), rng.randint(0, int(h * 0.55))
        a = rng.randint(80, 220)
        s = rng.choice([1, 1, 1, 2])
        draw.ellipse((x, y, x + s, y + s), fill=(180, 220, 255, a))


def draw_building(base: Image.Image):
    w, h = base.size
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    # Main campus block
    x0, y0, x1, y1 = int(w * 0.34), int(h * 0.28), int(w * 0.58), int(h * 0.92)
    d.polygon(
        [(x0, y0 + 40), (x0 + 40, y0), (x1, y0 + 18), (x1 - 10, y1), (x0 - 8, y1)],
        fill=(8, 16, 24, 235),
    )
    d.rectangle((x0 + 18, y0 + 70, x1 - 24, y1 - 20), fill=(6, 12, 20, 240))
    # Windows
    rng = random.Random(3)
    for row in range(6):
        for col in range(5):
            wx = x0 + 36 + col * 28
            wy = y0 + 92 + row * 36
            lit = rng.random() > 0.28
            color = (0, 180, 255, 210) if lit else (20, 40, 55, 180)
            d.rectangle((wx, wy, wx + 16, wy + 22), fill=color)
    # Neon sign
    d.rounded_rectangle((x0 + 28, y0 + 28, x1 - 40, y0 + 68), radius=6, fill=(4, 18, 30, 230), outline=(0, 217, 255, 255), width=2)
    d.text((x0 + 40, y0 + 36), "FAKHIR", font=font(22, True), fill=(80, 220, 255, 255))
    d.text((x0 + 128, y0 + 40), "ACADEMY", font=font(14, True), fill=(210, 240, 255, 255))
    # Side tower
    d.polygon(
        [(x0 - 70, y0 + 90), (x0 - 20, y0 + 70), (x0 + 8, y1), (x0 - 78, y1)],
        fill=(7, 14, 22, 230),
    )
    for row in range(5):
        d.rectangle((x0 - 52, y0 + 120 + row * 34, x0 - 34, y0 + 140 + row * 34), fill=(57, 255, 0, 140))
    # Green architectural strips
    d.rectangle((x1 - 18, y0 + 40, x1 - 10, y1 - 10), fill=(57, 255, 0, 160))
    glow = overlay.filter(ImageFilter.GaussianBlur(10))
    base.alpha_composite(glow)
    base.alpha_composite(overlay)


def draw_energy_ribbons(base: Image.Image, seed=11):
    w, h = base.size
    rng = random.Random(seed)
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    for i, color in enumerate([(0, 140, 255, 180), (57, 255, 0, 150), (0, 217, 255, 140)]):
        pts = []
        y = int(h * (0.25 + i * 0.12))
        for x in range(int(w * 0.42), w, 18):
            y += int(math.sin(x / 38 + i) * 16 + rng.randint(-6, 6))
            pts.append((x, y))
        if len(pts) > 1:
            d.line(pts, fill=color, width=7)
    blur = layer.filter(ImageFilter.GaussianBlur(8))
    base.alpha_composite(blur)
    base.alpha_composite(layer)


def draw_character(base: Image.Image):
    """Original anime-inspired student, not based on any copyrighted character."""
    w, h = base.size
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, cy = int(w * 0.76), int(h * 0.48)

    # Aura
    aura = Image.new("RGBA", base.size, (0, 0, 0, 0))
    ad = ImageDraw.Draw(aura)
    ad.ellipse((cx - 180, cy - 210, cx + 170, cy + 230), fill=(0, 140, 255, 70))
    ad.ellipse((cx - 120, cy - 80, cx + 140, cy + 220), fill=(57, 255, 0, 45))
    base.alpha_composite(aura.filter(ImageFilter.GaussianBlur(28)))

    # Body / jacket
    d.polygon(
        [
            (cx - 70, cy + 40),
            (cx - 110, cy + 210),
            (cx + 120, cy + 220),
            (cx + 86, cy + 36),
            (cx + 40, cy + 18),
            (cx - 30, cy + 16),
        ],
        fill=(10, 12, 16, 255),
    )
    d.polygon([(cx - 28, cy + 20), (cx - 8, cy + 92), (cx + 18, cy + 88), (cx + 36, cy + 18)], fill=(18, 22, 28, 255))
    d.line([(cx - 70, cy + 48), (cx - 40, cy + 20), (cx + 42, cy + 18), (cx + 86, cy + 46)], fill=(57, 255, 0, 230), width=4)
    d.polygon([(cx - 118, cy + 70), (cx - 150, cy + 190), (cx - 96, cy + 200), (cx - 78, cy + 86)], fill=(12, 14, 18, 255))
    d.polygon([(cx + 90, cy + 62), (cx + 150, cy + 170), (cx + 108, cy + 196), (cx + 70, cy + 90)], fill=(12, 14, 18, 255))
    d.line([(cx - 140, cy + 176), (cx - 104, cy + 188)], fill=(57, 255, 0, 200), width=3)

    # Neck / face
    d.rectangle((cx - 16, cy + 8, cx + 16, cy + 36), fill=(232, 196, 168, 255))
    d.ellipse((cx - 48, cy - 78, cx + 50, cy + 28), fill=(236, 204, 176, 255))
    # Hair
    hair = [
        (cx - 58, cy - 20),
        (cx - 70, cy - 70),
        (cx - 40, cy - 118),
        (cx - 8, cy - 96),
        (cx + 8, cy - 128),
        (cx + 36, cy - 100),
        (cx + 62, cy - 118),
        (cx + 70, cy - 60),
        (cx + 52, cy - 18),
        (cx + 28, cy - 42),
        (cx + 10, cy - 28),
        (cx - 12, cy - 46),
        (cx - 34, cy - 24),
    ]
    d.polygon(hair, fill=(18, 20, 28, 255))
    d.polygon([(cx - 50, cy - 30), (cx - 18, cy - 86), (cx + 8, cy - 40)], fill=(28, 40, 70, 255))
    # Eyes
    d.ellipse((cx - 28, cy - 28, cx - 8, cy - 10), fill=(245, 250, 255, 255))
    d.ellipse((cx + 10, cy - 28, cx + 30, cy - 10), fill=(245, 250, 255, 255))
    d.ellipse((cx - 23, cy - 25, cx - 13, cy - 13), fill=(0, 140, 255, 255))
    d.ellipse((cx + 15, cy - 25, cx + 25, cy - 13), fill=(0, 140, 255, 255))
    d.ellipse((cx - 20, cy - 23, cx - 16, cy - 17), fill=(220, 245, 255, 255))
    d.ellipse((cx + 18, cy - 23, cx + 22, cy - 17), fill=(220, 245, 255, 255))
    # Brows / mouth
    d.arc((cx - 32, cy - 38, cx - 4, cy - 22), 200, 340, fill=(20, 22, 28, 255), width=2)
    d.arc((cx + 6, cy - 38, cx + 34, cy - 22), 200, 340, fill=(20, 22, 28, 255), width=2)
    d.arc((cx - 10, cy + 2, cx + 12, cy + 16), 20, 160, fill=(160, 90, 90, 255), width=2)

    glow = layer.filter(ImageFilter.GaussianBlur(2))
    base.alpha_composite(glow)
    base.alpha_composite(layer)


def make_hero():
    w, h = 1920, 780
    img = Image.new("RGBA", (w, h), (2, 5, 6, 255))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        r = int(2 + 8 * t)
        g = int(5 + 10 * (1 - t))
        b = int(12 + 28 * (1 - abs(t - 0.25)))
        d.line([(0, y), (w, y)], fill=(r, g, b, 255))
    img.alpha_composite(glow_layer((w, h), (0, 140, 255, 90), [(980, -80, 1700, 420)], 70))
    img.alpha_composite(glow_layer((w, h), (57, 255, 0, 50), [(1280, 80, 1900, 620)], 80))
    add_stars(d, w, h)
    # ground
    d.polygon([(0, h), (0, int(h * 0.78)), (w, int(h * 0.72)), (w, h)], fill=(3, 8, 10, 255))
    draw_building(img)
    draw_energy_ribbons(img)
    draw_character(img)
    # left cinematic fade for text
    fade = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    fd = ImageDraw.Draw(fade)
    for x in range(0, 780):
        a = int(210 * (1 - x / 780))
        fd.line([(x, 0), (x, h)], fill=(2, 5, 6, a))
    img.alpha_composite(fade)
    img.convert("RGB").save(os.path.join(ROOT, "hero-banner.jpg"), quality=92)


def make_login_bg():
    w, h = 1920, 1080
    img = Image.new("RGBA", (w, h), (2, 5, 6, 255))
    d = ImageDraw.Draw(img)
    for y in range(h):
        t = y / h
        d.line([(0, y), (w, y)], fill=(2 + int(6 * t), 6, 10 + int(18 * (1 - t)), 255))
    img.alpha_composite(glow_layer((w, h), (0, 140, 255, 80), [(200, 80, 900, 700)], 90))
    img.alpha_composite(glow_layer((w, h), (57, 255, 0, 40), [(1100, 200, 1800, 900)], 100))
    add_stars(d, w, h, 120, 2)
    draw_building(img)
    draw_energy_ribbons(img, 4)
    img.convert("RGB").save(os.path.join(ROOT, "login-bg.jpg"), quality=90)


def make_logo():
    img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    glow = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((40, 40, 216, 216), fill=(57, 255, 0, 90))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(img)
    d.polygon([(128, 38), (214, 86), (128, 134), (42, 86)], fill=(8, 28, 16, 255), outline=(57, 255, 0, 255))
    d.polygon([(128, 54), (196, 90), (128, 124), (60, 90)], fill=(57, 255, 0, 230))
    d.rectangle((118, 124, 138, 188), fill=(57, 255, 0, 230))
    d.polygon([(138, 150), (176, 168), (138, 176)], fill=(0, 217, 255, 230))
    d.ellipse((168, 162, 184, 178), fill=(0, 217, 255, 255))
    img.save(os.path.join(ROOT, "logo-mark.png"))


def make_sidebar_art():
    img = Image.new("RGBA", (420, 280), (3, 8, 7, 255))
    img.alpha_composite(glow_layer((420, 280), (0, 140, 255, 90), [(80, 40, 340, 240)], 30))
    d = ImageDraw.Draw(img)
    # books
    d.polygon([(90, 190), (210, 168), (330, 190), (210, 214)], fill=(10, 30, 48, 255), outline=(0, 140, 255, 180))
    d.polygon([(100, 176), (210, 156), (320, 176), (210, 198)], fill=(8, 24, 40, 255), outline=(0, 217, 255, 160))
    # cap
    d.polygon([(210, 70), (318, 118), (210, 166), (102, 118)], fill=(6, 18, 28, 255), outline=(0, 140, 255, 255))
    d.polygon([(210, 86), (292, 122), (210, 156), (128, 122)], fill=(0, 140, 255, 80))
    d.rectangle((202, 160, 218, 196), fill=(0, 180, 255, 220))
    d.polygon([(218, 168), (268, 188), (218, 196)], fill=(57, 255, 0, 220))
    d.ellipse((258, 182, 276, 200), fill=(57, 255, 0, 255))
    img.save(os.path.join(ROOT, "sidebar-graduation.png"))


def make_quote_book():
    w, h = 720, 420
    img = Image.new("RGBA", (w, h), (7, 16, 24, 255))
    img.alpha_composite(glow_layer((w, h), (0, 140, 255, 110), [(280, 80, 680, 380)], 40))
    img.alpha_composite(glow_layer((w, h), (57, 255, 0, 40), [(360, 160, 700, 400)], 36))
    d = ImageDraw.Draw(img)
    d.polygon([(360, 250), (520, 150), (680, 230), (520, 330)], fill=(8, 22, 36, 255), outline=(0, 180, 255, 220))
    d.polygon([(360, 250), (200, 160), (120, 240), (360, 330)], fill=(8, 20, 34, 255), outline=(0, 180, 255, 220))
    d.line([(360, 250), (360, 330)], fill=(0, 217, 255, 255), width=3)
    for i in range(7):
        d.arc((430, 90 - i * 8, 640, 250), 200, 340, fill=(0, 180, 255, 80 - i * 8), width=2)
    rng = random.Random(9)
    for _ in range(40):
        x, y = rng.randint(400, 690), rng.randint(40, 280)
        d.ellipse((x, y, x + 3, y + 3), fill=(120, 220, 255, rng.randint(80, 220)))
    img.save(os.path.join(ROOT, "quote-book.png"))


def make_avatar(name: str, colors):
    img = Image.new("RGBA", (256, 256), (7, 16, 24, 255))
    img.alpha_composite(glow_layer((256, 256), colors[0], [(20, 20, 236, 236)], 20))
    d = ImageDraw.Draw(img)
    d.ellipse((18, 18, 238, 238), outline=colors[1], width=4)
    d.ellipse((48, 42, 208, 190), fill=(228, 190, 160, 255))
    d.pieslice((40, 28, 216, 150), 200, 340, fill=(22, 24, 30, 255))
    d.ellipse((92, 108, 112, 128), fill=(20, 30, 50, 255))
    d.ellipse((144, 108, 164, 128), fill=(20, 30, 50, 255))
    d.arc((100, 132, 156, 168), 20, 160, fill=(150, 80, 80, 255), width=3)
    d.rounded_rectangle((58, 176, 198, 246), radius=40, fill=(16, 22, 28, 255))
    d.arc((70, 176, 186, 230), 200, 340, fill=colors[1], width=3)
    img.save(os.path.join(ROOT, name))


def main():
    make_hero()
    make_login_bg()
    make_logo()
    make_sidebar_art()
    make_quote_book()
    make_avatar("admin-avatar.png", [(57, 255, 0, 70), (57, 255, 0, 220)])
    make_avatar("teacher-avatar.png", [(0, 140, 255, 70), (0, 140, 255, 220)])
    make_avatar("student-avatar.png", [(0, 217, 255, 70), (0, 217, 255, 220)])
    print("assets written to", os.path.abspath(ROOT))


if __name__ == "__main__":
    main()
