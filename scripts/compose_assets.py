"""Compose and clean Fakhir Academy visual assets."""
from __future__ import annotations

import os

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

ROOT = os.path.join(os.path.dirname(__file__), "..", "frontend", "assets")


def font(size: int, bold: bool = True):
    candidates = [
        r"C:\Windows\Fonts\segoeuib.ttf" if bold else r"C:\Windows\Fonts\segoeui.ttf",
        r"C:\Windows\Fonts\arialbd.ttf" if bold else r"C:\Windows\Fonts\arial.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def crop_watermark(im: Image.Image, frac: float = 0.075) -> Image.Image:
    w, h = im.size
    return im.crop((0, 0, w, int(h * (1 - frac))))


def save_jpeg(im: Image.Image, name: str, quality: int = 90) -> None:
    im.convert("RGB").save(os.path.join(ROOT, name), quality=quality, optimize=True)


def save_png(im: Image.Image, name: str) -> None:
    im.save(os.path.join(ROOT, name))


def process_login() -> Image.Image:
    src = os.path.join(ROOT, "_tmp_login-bg.jpg")
    im = crop_watermark(Image.open(src).convert("RGB"))
    im = ImageOps.fit(im, (1920, 1080), method=Image.Resampling.LANCZOS)
    im = ImageEnhance.Color(im).enhance(1.08)
    im = ImageEnhance.Contrast(im).enhance(1.08)
    overlay = Image.new("RGBA", im.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    d.rounded_rectangle((1180, 250, 1680, 330), radius=10, fill=(4, 16, 28, 170), outline=(0, 217, 255, 230), width=2)
    d.text((1210, 268), "FAKHIR ACADEMY", font=font(36), fill=(0, 217, 255, 255))
    glow = overlay.filter(ImageFilter.GaussianBlur(8))
    base = im.convert("RGBA")
    base.alpha_composite(glow)
    base.alpha_composite(overlay)
    save_jpeg(base, "login-bg.jpg", 90)
    return base.convert("RGB")


def process_portrait(src_name: str, dest_name: str) -> None:
    path = os.path.join(ROOT, src_name)
    if not os.path.exists(path):
        return
    im = crop_watermark(Image.open(path).convert("RGB"), 0.08)
    im = ImageOps.fit(im, (640, 640), method=Image.Resampling.LANCZOS)
    save_png(im, dest_name)


def make_logo() -> None:
    img = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    glow = Image.new("RGBA", (256, 256), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((28, 28, 228, 228), fill=(0, 140, 255, 90))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(18)))
    d = ImageDraw.Draw(img)
    d.polygon([(128, 46), (214, 96), (128, 146), (42, 96)], fill=(6, 18, 32, 255), outline=(0, 180, 255, 255))
    d.polygon([(128, 62), (192, 98), (128, 132), (64, 98)], fill=(0, 140, 255, 210))
    d.rectangle((120, 140, 136, 188), fill=(0, 180, 255, 230))
    d.polygon([(136, 154), (176, 174), (136, 182)], fill=(57, 255, 0, 230))
    d.ellipse((168, 168, 186, 186), fill=(57, 255, 0, 255))
    save_png(img, "logo-mark.png")


def make_quote() -> None:
    w, h = 840, 520
    img = Image.new("RGBA", (w, h), (7, 16, 24, 255))
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((280, 80, 800, 480), fill=(0, 140, 255, 110))
    gd.ellipse((420, 180, 820, 500), fill=(57, 255, 0, 50))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(36)))
    d = ImageDraw.Draw(img)
    d.polygon([(430, 300), (620, 170), (800, 270), (610, 400)], fill=(8, 24, 40, 255), outline=(0, 180, 255, 230))
    d.polygon([(430, 300), (250, 180), (140, 280), (430, 400)], fill=(8, 20, 36, 255), outline=(0, 217, 255, 230))
    d.line([(430, 300), (430, 400)], fill=(57, 255, 0, 230), width=4)
    for i in range(8):
        d.arc((470, 70 - i * 8, 760, 250), 200, 340, fill=(0, 180, 255, 90 - i * 8), width=2)
    save_png(img, "quote-book.png")


def process_sidebar() -> None:
    src = os.path.join(ROOT, "_tmp_sidebar-graduation.jpg")
    if os.path.exists(src):
        im = crop_watermark(Image.open(src).convert("RGB"), 0.08)
        im = ImageOps.fit(im, (840, 520), method=Image.Resampling.LANCZOS)
        save_png(im, "sidebar-graduation.png")


def compose_hero(login: Image.Image) -> None:
    canvas = ImageOps.fit(login, (1920, 860), method=Image.Resampling.LANCZOS).convert("RGBA")
    canvas = ImageEnhance.Brightness(canvas.convert("RGB")).enhance(0.72).convert("RGBA")
    portrait_path = os.path.join(ROOT, "admin-avatar.png")
    portrait = Image.open(portrait_path).convert("RGBA")
    portrait = ImageOps.fit(portrait, (620, 780), method=Image.Resampling.LANCZOS)
    # Soft left fade so the portrait blends into the academy scene.
    mask = Image.new("L", portrait.size, 0)
    md = ImageDraw.Draw(mask)
    for x in range(portrait.size[0]):
        alpha = 0 if x < 40 else min(255, int((x - 40) * 2.4))
        md.line([(x, 0), (x, portrait.size[1])], fill=alpha)
    portrait.putalpha(mask)
    canvas.alpha_composite(portrait, (1240, 70))
    fade = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    fd = ImageDraw.Draw(fade)
    for x in range(0, 860):
        a = int(210 * (1 - x / 860))
        fd.line([(x, 0), (x, canvas.size[1])], fill=(2, 5, 6, a))
    canvas.alpha_composite(fade)
    save_jpeg(canvas, "hero-banner.jpg", 92)
    save_png(portrait, "hero-character.png")


def main() -> None:
    process_portrait("_tmp_admin-avatar.jpg", "admin-avatar.png")
    process_portrait("_tmp_student-avatar.jpg", "student-avatar.png")
    process_portrait("_tmp_teacher-avatar.jpg", "teacher-avatar.png")
    login = process_login()
    process_sidebar()
    make_logo()
    make_quote()
    compose_hero(login)
    print("composed assets in", os.path.abspath(ROOT))


if __name__ == "__main__":
    main()
