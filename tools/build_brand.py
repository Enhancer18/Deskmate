"""Builds DeskMate brand assets: logo lockups (SVG/PNG), README banners (light/dark) and the
GitHub social preview. The pet mark comes from the firmware's own drawPet() (see
simulator/shim/dm_host.cpp: dm_render_pet) and the screens are real firmware renders.

    python tools/build_brand.py      # needs Pillow, fonttools, cairosvg and the Poppins font
"""
import os
import re

import cairosvg
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
BR = os.path.join(ROOT, "assets", "brand")
FONT_DIR = os.environ.get("POPPINS_DIR", "/usr/share/fonts/truetype/google-fonts")

CREAM, SAGE, FOREST, CHARCOAL, PEACH = "#F6EFE3", "#A8C9A0", "#2F5D50", "#23262B", "#E9AD91"
INK_SOFT_LIGHT, INK_SOFT_DARK = "#5B5F66", "#C9C2B6"


def hexrgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def text_path(text, weight="Bold", size=100):
    """Return (svg path d, advance width) for text set in Poppins, baseline at y=0."""
    f = TTFont(os.path.join(FONT_DIR, f"Poppins-{weight}.ttf"))
    gs, cmap, hmtx = f.getGlyphSet(), f.getBestCmap(), f["hmtx"]
    scale = size / f["head"].unitsPerEm
    pen = SVGPathPen(gs)
    x = 0
    for ch in text:
        g = cmap[ord(ch)]
        gs[g].draw(TransformPen(pen, (scale, 0, 0, -scale, x, 0)))
        x += hmtx[g][0] * scale
    return pen.getCommands(), x


def pet_inner(name="happy"):
    svg = open(os.path.join(BR, f"pet-{name}.svg")).read()
    return re.search(r"</title>(.*)</svg>", svg, re.S).group(1)


def lockup(ink, path):
    d, w = text_path("DeskMate", "Bold", 100)
    # pet is 24x21 cells; scale 6 -> 144x126
    W = int(144 + 36 + w + 8)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} 140" width="{W}" height="140" role="img" aria-label="DeskMate">'
           f'<title>DeskMate</title><g transform="translate(0,7) scale(6)" shape-rendering="crispEdges">{pet_inner()}</g>'
           f'<path transform="translate(180,104)" fill="{ink}" d="{d}"/></svg>')
    open(path, "w").write(svg)
    return svg


def round_screen(name, size):
    im = Image.open(os.path.join(ROOT, "assets", "screens", name + ".png")).convert("RGBA").resize((size, size), Image.LANCZOS)
    ring = Image.new("RGBA", (size + 24, size + 24), (0, 0, 0, 0))
    ImageDraw.Draw(ring).ellipse((0, 0, size + 23, size + 23), fill=hexrgb(CREAM) + (255,), outline=(0, 0, 0, 30), width=2)
    ring.alpha_composite(im, (12, 12))
    return ring


def rounded_photo(path, w, h, r=36, focus=0.45, box=None):
    im = Image.open(path).convert("RGB")
    if box:
        im = im.crop(tuple(int(v * (im.width if i % 2 == 0 else im.height)) for i, v in enumerate(box)))
    s = max(w / im.width, h / im.height)
    im = im.resize((int(im.width * s) + 1, int(im.height * s) + 1), Image.LANCZOS)
    top = int((im.height - h) * focus)
    im = im.crop(((im.width - w) // 2, top, (im.width - w) // 2 + w, top + h)).convert("RGBA")
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), r, fill=255)
    im.putalpha(m)
    return im


def shadow(img, radius=24, alpha=60, offset=(0, 14)):
    sh = Image.new("RGBA", (img.width + radius * 4, img.height + radius * 4), (0, 0, 0, 0))
    a = img.split()[-1].point(lambda v: v * alpha // 255)
    sh.paste((20, 20, 20, 255), (radius * 2 + offset[0], radius * 2 + offset[1]), a)
    return sh.filter(ImageFilter.GaussianBlur(radius))


def banner(W, H, dark, out, tagline_size=36, photo_x=0.60):
    bg, ink, soft = (CHARCOAL, CREAM, INK_SOFT_DARK) if dark else (CREAM, CHARCOAL, INK_SOFT_LIGHT)
    im = Image.new("RGBA", (W, H), hexrgb(bg) + (255,))
    # soft sage panel on the right
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((int(W * (photo_x - 0.04)), int(H * 0.08), W + 80, int(H * 0.92)), 48,
                        fill=hexrgb(FOREST if dark else "#E4EDDC") + (255,))
    # logo
    lock = os.path.join(BR, "logo-dark.svg" if dark else "logo-light.svg")
    lh = int(H * 0.16)
    lpng = cairosvg.svg2png(url=lock, output_height=lh)
    from io import BytesIO
    logo = Image.open(BytesIO(lpng)).convert("RGBA")
    x0 = int(W * 0.06)
    im.alpha_composite(logo, (x0, int(H * 0.22)))
    f1 = ImageFont.truetype(os.path.join(FONT_DIR, "Poppins-Medium.ttf"), tagline_size)
    f2 = ImageFont.truetype(os.path.join(FONT_DIR, "Poppins-Regular.ttf"), int(tagline_size * 0.62))
    y = int(H * 0.22) + lh + int(H * 0.07)
    for line in ["A pixel-pet desk companion that keeps", "you hydrated, upright and focused."]:
        d.text((x0, y), line, font=f1, fill=hexrgb(ink)); y += int(tagline_size * 1.35)
    y += int(tagline_size * 0.5)
    d.text((x0, y), "ESP32-S3  ·  round touchscreen  ·  on-device posture vision", font=f2, fill=hexrgb(soft))
    # real product photo + real firmware screens
    ph = rounded_photo(os.path.join(ROOT, "assets", "photos", "hero.jpg"), int(W * 0.25), int(H * 0.74), r=32, focus=0.5,
                       box=(0.14, 0.12, 0.74, 0.74))
    px, py = int(W * photo_x), int(H * 0.13)
    im.alpha_composite(shadow(ph), (px - 48, py - 48))
    im.alpha_composite(ph, (px, py))
    for name, cx, cy, sz in [("home-clear-day", 0.905, 0.34, 0.34), ("reminder-water-1-friendly", 0.88, 0.72, 0.30)]:
        rs = round_screen(name, int(H * sz))
        x, y2 = int(W * cx - rs.width / 2), int(H * cy - rs.height / 2)
        im.alpha_composite(shadow(rs, 18, 50), (x - 36, y2 - 36))
        im.alpha_composite(rs, (x, y2))
    im.convert("RGB").save(out, quality=88, optimize=True)


if __name__ == "__main__":
    lockup(CHARCOAL, os.path.join(BR, "logo-light.svg"))
    lockup(CREAM, os.path.join(BR, "logo-dark.svg"))
    for n in ("light", "dark"):
        cairosvg.svg2png(url=os.path.join(BR, f"logo-{n}.svg"), write_to=os.path.join(BR, f"logo-{n}.png"), output_height=280)
    cairosvg.svg2png(url=os.path.join(BR, "pet-happy.svg"), write_to=os.path.join(BR, "pet-happy.png"), output_width=480)
    cairosvg.svg2png(url=os.path.join(BR, "pet-happy.svg"), write_to=os.path.join(BR, "favicon.png"), output_width=64)
    banner(1600, 560, False, os.path.join(BR, "banner-light.jpg"))
    banner(1600, 560, True, os.path.join(BR, "banner-dark.jpg"))
    banner(1280, 640, False, os.path.join(BR, "social-preview.jpg"), tagline_size=27, photo_x=0.545)
    print("brand assets written to", BR)
