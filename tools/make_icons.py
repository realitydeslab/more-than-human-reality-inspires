#!/usr/bin/env python3
"""Make the share image and icons from the site's own identity (black, lichen-green accent, title).

Writes assets/og-image.png (1200x630), assets/apple-touch-icon.png (180x180), favicon.ico and assets/favicon.svg.
Run once, or again if the title or palette changes:  python3 tools/make_icons.py
Fonts: Inter (Linux /usr/share/fonts/opentype/inter); the site itself uses NeueMontreal, which is not redistributed.
"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
A = ROOT / "assets"
BG, INK, MUTED, ACCENT, LINE = "#0a0a0a", "#f4f4f4", "#9b9b9b", "#b5e655", "#272727"
FONTS = Path("/usr/share/fonts/opentype/inter")


def font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / name), size)


def og() -> None:
    im = Image.new("RGB", (1200, 630), BG)
    d = ImageDraw.Draw(im)
    d.text((80, 70), "reality design lab", font=font("Inter-Medium.otf", 30), fill=INK)
    d.text((80, 108), "design new realities", font=font("Inter-Regular.otf", 22), fill="#6b6b6b")
    big = font("InterDisplay-Medium.otf", 92)
    d.text((80, 215), "Design with", font=big, fill=INK)
    d.text((80, 318), "more than humans.", font=font("InterDisplay-MediumItalic.otf", 92), fill=ACCENT)
    d.line((80, 470, 1120, 470), fill=LINE, width=2)
    d.text((80, 495), "More than Human Inspire", font=font("Inter-SemiBold.otf", 32), fill=INK)
    d.text((80, 540), "A bilingual gallery of papers, prototypes, artworks and products across nine fields",
           font=font("Inter-Regular.otf", 24), fill=MUTED)
    d.text((1120, 500), "more-than-human.reality.design", font=font("Inter-Regular.otf", 22), fill=MUTED, anchor="ra")
    im.save(A / "og-image.png", optimize=True)


def mark(size: int) -> Image.Image:
    im = Image.new("RGB", (size, size), BG)
    d = ImageDraw.Draw(im)
    r = size * 0.28
    c = size / 2
    d.ellipse((c - r, c - r, c + r, c + r), fill=ACCENT)
    return im


def icons() -> None:
    mark(180).save(A / "apple-touch-icon.png", optimize=True)
    mark(64).save(ROOT / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48), (64, 64)])
    (A / "favicon.svg").write_text(
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" fill="#0a0a0a"/>'
        '<circle cx="32" cy="32" r="18" fill="#b5e655"/></svg>\n')


if __name__ == "__main__":
    og()
    icons()
    print("wrote assets/og-image.png, assets/apple-touch-icon.png, assets/favicon.svg, favicon.ico")
