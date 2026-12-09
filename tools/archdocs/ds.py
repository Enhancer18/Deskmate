"""DeskMate documentation design system: palettes, typography and SVG primitives.

Every diagram in assets/diagrams/architecture/ is built from these pieces so spacing, radii,
icons, arrows and colours stay consistent. Output is self-contained SVG (no fonts, scripts or
remote assets); text uses the visitor's system UI font.
"""
import base64
import io
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

SANS = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

THEMES = {
    "dark": dict(
        bg="#111820", surface="#1B222C", line="#2A3340", card="#222A35",
        lap="#19282D", lap_card="#21373B", lap_line="#2C4A4F",
        dev="#24283A", dev_card="#30354B", dev_line="#3D4360",
        sage="#92C9B3", sage_soft="#2E5450", lav="#B7B9E8", lav_soft="#454B74",
        amber="#D4A16D", amber_soft="#4A3B2C", red="#E0857B", red_soft="#4A2E2D",
        gray="#7D8894", gray_soft="#2E3742",
        text="#F0F3F6", text2="#9BA9B5", screen="#17252D", ink_on_accent="#111820",
    ),
    "light": dict(
        bg="#FBFAF7", surface="#F2F3F6", line="#E1E4EA", card="#FFFFFF",
        lap="#EDF5F0", lap_card="#FFFFFF", lap_line="#D3E6DB",
        dev="#F0EFFA", dev_card="#FFFFFF", dev_line="#DDDBF1",
        sage="#2E7A62", sage_soft="#DDEFE6", lav="#5A57AE", lav_soft="#E6E5F8",
        amber="#9A5E1E", amber_soft="#F6E8D8", red="#AE4A42", red_soft="#F6E0DD",
        gray="#6B7682", gray_soft="#E9ECEF",
        text="#18202A", text2="#56626E", screen="#17252D", ink_on_accent="#FFFFFF",
    ),
}

# 24x24 outline icons, stroke 1.8
ICONS = {
    "laptop": '<rect x="4" y="5" width="16" height="11" rx="1.5"/><path d="M2 19h20"/>',
    "weather": '<path d="M7 18h10a4 4 0 0 0 .6-7.95A5.5 5.5 0 0 0 7 11.5 3.25 3.25 0 0 0 7 18z"/>',
    "posture": '<circle cx="12" cy="5" r="2.2"/><path d="M12 8v7M7.5 10.5h9M9 21l3-6 3 6"/>',
    "camera": '<rect x="3" y="7" width="18" height="12" rx="2"/><circle cx="12" cy="13" r="3.2"/><path d="M9 7l1.2-2h3.6L15 7"/>',
    "music": '<path d="M9 18V6l11-2v12"/><circle cx="6.5" cy="18" r="2.5"/><circle cx="17.5" cy="16" r="2.5"/>',
    "clock": '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    "voice": '<path d="M4 10v4M8 7v10M12 4v16M16 8v8M20 10.5v3"/>',
    "usb": '<path d="M12 3v15"/><circle cx="12" cy="19.5" r="1.8"/><path d="M12 13l-4.5-3V7.5M12 11l4.5-2.5V6"/><rect x="5.8" y="5.5" width="3.4" height="2.2" rx=".5"/><circle cx="16.5" cy="5" r="1.3"/><path d="M10 3h4"/>',
    "chip": '<rect x="6" y="6" width="12" height="12" rx="1.5"/><rect x="9.5" y="9.5" width="5" height="5" rx=".6"/><path d="M9 2.5v3M15 2.5v3M9 18.5v3M15 18.5v3M2.5 9h3M2.5 15h3M18.5 9h3M18.5 15h3"/>',
    "touch": '<circle cx="12" cy="9" r="5.5" opacity=".45"/><circle cx="12" cy="9" r="2"/><path d="M12 11v5.5M8.5 19.5h7"/>',
    "timer": '<circle cx="12" cy="13.5" r="7.5"/><path d="M12 13.5V9.5M10 2.5h4M18.5 6.5l1.3-1.3"/>',
    "bell": '<path d="M6 16V11a6 6 0 0 1 12 0v5l1.5 2h-15z"/><path d="M10 20.5a2 2 0 0 0 4 0"/>',
    "display": '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="5"/>',
    "database": '<ellipse cx="12" cy="6" rx="7" ry="2.8"/><path d="M5 6v12c0 1.5 3.1 2.8 7 2.8s7-1.3 7-2.8V6M5 12c0 1.5 3.1 2.8 7 2.8s7-1.3 7-2.8"/>',
    "memory": '<rect x="3" y="7" width="18" height="10" rx="1.5"/><path d="M7 7v10M11 7v10M15 7v10M5 20v-3M19 20v-3"/>',
    "cloud": '<path d="M7 18h10a4 4 0 0 0 .6-7.95A5.5 5.5 0 0 0 7 11.5 3.25 3.25 0 0 0 7 18z"/>',
    "lock": '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "x": '<path d="M6 6l12 12M18 6L6 18"/>',
    "pin": '<path d="M12 21s-6.5-6.2-6.5-11a6.5 6.5 0 0 1 13 0c0 4.8-6.5 11-6.5 11z"/><circle cx="12" cy="10" r="2.3"/>',
    "file": '<path d="M7 3h7l4 4v14H7z"/><path d="M14 3v4h4"/>',
    "speaker": '<path d="M4 9.5h3.5L12 5.5v13l-4.5-4H4z"/><path d="M16 9a4 4 0 0 1 0 6M18.5 6.5a7.5 7.5 0 0 1 0 11"/>',
    "router": '<circle cx="12" cy="12" r="2.5"/><path d="M12 3v6.5M12 14.5V21M3 12h6.5M14.5 12H21"/>',
    "heart": '<path d="M12 20s-7.5-4.6-7.5-10a4.3 4.3 0 0 1 7.5-2.8A4.3 4.3 0 0 1 19.5 10c0 5.4-7.5 10-7.5 10z"/>',
    "refresh": '<path d="M19.5 8.5A8 8 0 1 0 20 13"/><path d="M20 4v5h-5"/>',
    "keyboard": '<rect x="2.5" y="6" width="19" height="12" rx="2"/><path d="M6 10h.01M9.5 10h.01M13 10h.01M16.5 10h.01M7 14h10"/>',
    "window": '<rect x="3" y="4.5" width="18" height="15" rx="2"/><path d="M3 9h18M6.5 6.8h.01M9 6.8h.01"/>',
    "pause": '<path d="M9 6v12M15 6v12"/>',
}


def esc(t):
    return str(t).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


class SVG:
    def __init__(self, w, h, theme, title, desc):
        self.w, self.h, self.c = w, h, THEMES[theme]
        self.parts = []
        c = self.c
        self.parts.append(
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-labelledby="t d">'
            f'<title id="t">{esc(title)}</title><desc id="d">{esc(desc)}</desc><defs>'
            + "".join(
                f'<marker id="a-{k}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="6.5" markerHeight="6.5" orient="auto-start-reverse">'
                f'<path d="M0 0L10 5L0 10z" fill="{c[k]}"/></marker>'
                for k in ("sage", "lav", "amber", "red", "gray", "text2"))
            + "</defs>"
            f'<rect width="{w}" height="{h}" rx="18" fill="{c["bg"]}"/>')

    def add(self, s):
        self.parts.append(s)

    def done(self):
        return "\n".join(self.parts + ["</svg>"])

    # --- primitives
    def text(self, x, y, s, size=14, color="text", weight=400, mono=False, anchor="start", italic=False, opacity=None):
        col = self.c.get(color, color)
        extra = (' font-style="italic"' if italic else "") + (f' opacity="{opacity}"' if opacity else "")
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-family="{MONO if mono else SANS}" font-size="{size}" font-weight="{weight}" '
                 f'fill="{col}" text-anchor="{anchor}"{extra}>{esc(s)}</text>')

    def rect(self, x, y, w, h, fill="surface", stroke="line", r=12, sw=1, dash=None, opacity=None):
        f = self.c.get(fill, fill)
        s = self.c.get(stroke, stroke) if stroke else "none"
        extra = (f' stroke-dasharray="{dash}"' if dash else "") + (f' opacity="{opacity}"' if opacity else "")
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{f}" stroke="{s}" stroke-width="{sw}"{extra}/>')

    def circle(self, cx, cy, r, fill="none", stroke=None, sw=1.5, dash=None):
        f = self.c.get(fill, fill)
        s = self.c.get(stroke, stroke) if stroke else "none"
        d = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{f}" stroke="{s}" stroke-width="{sw}"{d}/>')

    def line(self, x1, y1, x2, y2, color="text2", sw=2, arrow=None, start=False, dash=None, opacity=None):
        col = self.c.get(color, color)
        m = ""
        if arrow:
            m += f' marker-end="url(#a-{arrow})"'
            if start:
                m += f' marker-start="url(#a-{arrow})"'
        d = f' stroke-dasharray="{dash}"' if dash else ""
        o = f' opacity="{opacity}"' if opacity else ""
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{sw}" stroke-linecap="round"{m}{d}{o}/>')

    def path(self, d, color="text2", sw=2, arrow=None, fill="none", dash=None):
        col = self.c.get(color, color)
        f = self.c.get(fill, fill)
        m = f' marker-end="url(#a-{arrow})"' if arrow else ""
        da = f' stroke-dasharray="{dash}"' if dash else ""
        self.add(f'<path d="{d}" fill="{f}" stroke="{col}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"{m}{da}/>')

    def icon(self, name, x, y, color="text2", size=22):
        col = self.c.get(color, color)
        s = size / 24
        self.add(f'<g transform="translate({x:.1f},{y:.1f}) scale({s:.4f})" fill="none" stroke="{col}" stroke-width="1.8" '
                 f'stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</g>')

    def chip(self, x, y, label, color="sage", h=22, fs=12.5, anchor="start"):
        w = len(label) * fs * 0.61 + 16
        if anchor == "middle":
            x -= w / 2
        self.rect(x, y, w, h, fill=color + "_soft", stroke=None, r=7)
        self.text(x + 8, y + h / 2 + fs * 0.36, label, fs, color, 500, mono=True)
        return w

    def pill(self, x, y, label, color="sage", fs=12.5, h=24):
        """Filled accent pill (status)."""
        w = len(label) * fs * 0.58 + 22
        self.rect(x, y, w, h, fill=color, stroke=None, r=h / 2)
        self.text(x + w / 2, y + h / 2 + fs * 0.36, label, fs, "ink_on_accent", 600, anchor="middle")
        return w

    def header(self, title, sub=None, x=28, y=44):
        self.text(x, y, title, 21, "text", 700)
        if sub:
            self.text(x, y + 24, sub, 14, "text2")

    def legend(self, items, x, y, gap=22):
        for i, (color, label) in enumerate(items):
            yy = y + i * gap
            self.rect(x, yy - 9, 12, 12, fill=color, stroke=None, r=3)
            self.text(x + 20, yy + 1.5, label, 13, "text2")

    def card(self, x, y, w, h, title, lines=(), icon=None, accent="sage", fill="card", stroke="line", tsize=15, lsize=13, mono_lines=False):
        self.rect(x, y, w, h, fill=fill, stroke=stroke, r=12)
        tx = x + 14
        if icon:
            self.icon(icon, x + 13, y + 13, accent, 20)
            tx = x + 42
        self.text(tx, y + 28, title, tsize, "text", 600)
        for i, ln in enumerate(lines):
            self.text(x + 14, y + 52 + i * (lsize + 6), ln, lsize, "text2", mono=mono_lines)

    def image(self, path, x, y, size, round_=True):
        from PIL import Image
        im = Image.open(path).convert("RGBA").resize((int(size * 2), int(size * 2)), Image.LANCZOS)
        bg = Image.new("RGBA", im.size, (23, 37, 45, 255))
        bg.alpha_composite(im)
        buf = io.BytesIO()
        bg.convert("RGB").save(buf, "JPEG", quality=82, optimize=True)
        b64 = base64.b64encode(buf.getvalue()).decode()
        cid = f"c{abs(hash((path, x, y))) % 10**8}"
        if round_:
            self.add(f'<clipPath id="{cid}"><circle cx="{x + size / 2:.1f}" cy="{y + size / 2:.1f}" r="{size / 2:.1f}"/></clipPath>')
        clip = f' clip-path="url(#{cid})"' if round_ else ""
        self.add(f'<image href="data:image/jpeg;base64,{b64}" x="{x:.1f}" y="{y:.1f}" width="{size}" height="{size}"{clip}/>')
