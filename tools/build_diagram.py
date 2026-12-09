"""Builds the README architecture infographic: assets/diagrams/architecture-{light,dark}.svg

Self-contained SVG (no external fonts, scripts or images). Every component and protocol
identifier below was checked against companion/deskmate.py and firmware/DESKMATE/DESKMATE.ino.

    python tools/build_diagram.py
"""
import os
import re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "assets", "diagrams")

THEMES = {
    "dark": dict(
        bg="#111820", comm="#1B222C", comm_line="#2A3340",
        lap="#19282D", lap_card="#21373B", lap_line="#2C4A4F", sage="#92C9B3", sage_chip="#2E5450",
        dev="#24283A", dev_card="#30354B", dev_line="#3D4360", lav="#B7B9E8", lav_chip="#454B74",
        text="#F0F3F6", text2="#9BA9B5", screen="#17252D", screen_ring="#0B1116",
    ),
    "light": dict(
        bg="#FBFAF7", comm="#F2F3F6", comm_line="#E1E4EA",
        lap="#EDF5F0", lap_card="#FFFFFF", lap_line="#D3E6DB", sage="#2E7A62", sage_chip="#DDEFE6",
        dev="#F0EFFA", dev_card="#FFFFFF", dev_line="#DDDBF1", lav="#5A57AE", lav_chip="#E6E5F8",
        text="#18202A", text2="#56626E", screen="#17252D", screen_ring="#2A3640",
    ),
}

SANS = "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
MONO = "ui-monospace, SFMono-Regular, 'SF Mono', Menlo, Consolas, 'Liberation Mono', monospace"

# 24x24 outline icons, 1.8 stroke, round caps (drawn for this diagram)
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
}


def icon(name, x, y, color, size=22):
    s = size / 24
    return (f'<g transform="translate({x},{y}) scale({s:.4f})" fill="none" stroke="{color}" stroke-width="1.8" '
            f'stroke-linecap="round" stroke-linejoin="round">{ICONS[name]}</g>')


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def text(x, y, s, size, color, weight=400, family=SANS, anchor="start", extra=""):
    return (f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" font-weight="{weight}" '
            f'fill="{color}" text-anchor="{anchor}"{extra}>{esc(s)}</text>')


def chip(x, y, label, fg, bg, h=24, cw=8.2, fs=13.5):
    w = len(label) * cw + 18
    return (f'<rect x="{x}" y="{y}" width="{w:.0f}" height="{h}" rx="7" fill="{bg}"/>'
            + text(x + 9, y + h / 2 + 4.7, label, fs, fg, 500, MONO)), w


def pet_rects():
    svg = open(os.path.join(ROOT, "assets", "brand", "pet-happy.svg")).read()
    return re.search(r"</title>(.*)</svg>", svg, re.S).group(1)


def build(theme):
    c = THEMES[theme]
    W, H = 1120, 690
    o = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
             f'aria-labelledby="t d">')
    o.append('<title id="t">DeskMate system architecture</title>')
    o.append('<desc id="d">The laptop companion app (weather, posture intelligence, media, time sync, voice) and the '
             'DeskMate ESP32-S3 firmware (pixel-pet UI, reminder and focus scheduler, touch) exchange text messages '
             'over one USB serial link: W, CAM, CAL, PS, MUS, MT, EPOCH and TZ flow from laptop to device; '
             'EVT:say, EVT:mode, EVT:media, EVT:cam and EVT:ack flow from device to laptop.</desc>')
    o.append('<defs>'
             f'<marker id="as" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{c["sage"]}"/></marker>'
             f'<marker id="al" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="{c["lav"]}"/></marker>'
             '</defs>')
    o.append(f'<rect width="{W}" height="{H}" rx="20" fill="{c["bg"]}"/>')

    # ---------- title + legend
    o.append(text(28, 52, "DeskMate system architecture", 26, c["text"], 700))
    o.append(text(28, 80, "Two programs, one USB-C cable. The laptop is the brain; DeskMate is the face.", 16, c["text2"]))
    lx = 742
    o.append(f'<line x1="{lx}" y1="50" x2="{lx + 34}" y2="50" stroke="{c["sage"]}" stroke-width="2.5" marker-end="url(#as)"/>')
    o.append(text(lx + 46, 55, "Laptop → DeskMate data", 15, c["text2"], 500))
    o.append(f'<line x1="{lx}" y1="78" x2="{lx + 34}" y2="78" stroke="{c["lav"]}" stroke-width="2.5" marker-start="url(#al)"/>')
    o.append(text(lx + 46, 83, "DeskMate → Laptop events", 15, c["text2"], 500))

    top, bot = 108, 666
    # ---------- left: laptop companion
    L0, LW = 24, 380
    o.append(f'<rect x="{L0}" y="{top}" width="{LW}" height="{bot - top}" rx="18" fill="{c["lap"]}" stroke="{c["lap_line"]}"/>')
    o.append(icon("laptop", L0 + 22, top + 22, c["sage"], 26))
    o.append(text(L0 + 60, top + 36, "Laptop Companion", 19, c["text"], 600))
    o.append(text(L0 + 60, top + 58, "Python · host processing", 14, c["text2"]))
    cards = [
        ("weather", "Weather service", "Open-Meteo API", ["W:"], "s"),
        ("posture", "Posture intelligence", "Webcam · pose · posture engine", ["CAM", "CAL", "PS"], "s"),
        ("music", "Media integration", "Windows media session", ["MUS", "MT"], "s"),
        ("clock", "Time synchronization", "Clock and time zone rules", ["EPOCH", "TZ"], "s"),
        ("voice", "Voice synthesis", "Neural voice via edge-tts", ["EVT:say"], "l"),
    ]
    y = top + 82
    ch = 84
    for ic, name, desc, chips, kind in cards:
        o.append(f'<rect x="{L0 + 16}" y="{y}" width="{LW - 32}" height="{ch}" rx="12" fill="{c["lap_card"]}" stroke="{c["lap_line"]}"/>')
        o.append(icon(ic, L0 + 32, y + 15, c["sage"], 22))
        o.append(text(L0 + 66, y + 31, name, 17, c["text"], 500))
        o.append(text(L0 + 66, y + 52, desc, 14.5, c["text2"]))
        cx = L0 + 66
        for k in chips:
            fg, bg = (c["sage"], c["sage_chip"]) if kind == "s" else (c["lav"], c["lav_chip"])
            s, w = chip(cx, y + 59, k, fg, bg, h=20, cw=7.8)
            o.append(s)
            cx += w + 6
        y += ch + 10

    # ---------- middle: communication layer
    M0, MW = 420, 280
    o.append(f'<rect x="{M0}" y="{top}" width="{MW}" height="{bot - top}" rx="18" fill="{c["comm"]}" stroke="{c["comm_line"]}"/>')
    o.append(icon("usb", M0 + 22, top + 22, c["text2"], 26))
    o.append(text(M0 + 60, top + 36, "USB serial link", 19, c["text"], 600))
    o.append(text(M0 + 60, top + 58, "USB-C · 115200 baud · text", 14, c["text2"]))

    def lane(y0, title, color, chipbg, rows, direction):
        h = 46 + len(rows) * 29 + 6
        o.append(f'<rect x="{M0 + 16}" y="{y0}" width="{MW - 32}" height="{h}" rx="12" fill="{c["bg"]}" stroke="{c["comm_line"]}"/>')
        # direction bar that runs out to both panels
        ay = y0 + 24
        mk = "as" if color == c["sage"] else "al"
        if direction > 0:
            o.append(f'<line x1="{L0 + LW - 2}" y1="{ay}" x2="{M0 + 30}" y2="{ay}" stroke="{color}" stroke-width="2.5"/>')
            o.append(f'<line x1="{M0 + MW - 30}" y1="{ay}" x2="{M0 + MW + 18}" y2="{ay}" stroke="{color}" stroke-width="2.5" marker-end="url(#{mk})"/>')
        else:
            o.append(f'<line x1="{L0 + LW + 4}" y1="{ay}" x2="{M0 + 30}" y2="{ay}" stroke="{color}" stroke-width="2.5" marker-start="url(#{mk})"/>')
            o.append(f'<line x1="{M0 + MW - 30}" y1="{ay}" x2="{M0 + MW + 20}" y2="{ay}" stroke="{color}" stroke-width="2.5"/>')
        o.append(text(M0 + MW / 2, ay + 5, title, 15, color, 600, anchor="middle"))
        ry = y0 + 52
        for ident, meaning in rows:
            s, w = chip(M0 + 28, ry - 3, ident, color, chipbg, h=23, cw=8.1)
            o.append(s)
            o.append(text(M0 + 28 + 112, ry + 13.4, meaning, 14.5, c["text2"]))
            ry += 29
        return y0 + h

    y = lane(top + 82, "Laptop → DeskMate", c["sage"], c["sage_chip"], [
        ("W:", "Weather"),
        ("CAM:", "Camera state"),
        ("CAL:", "Calibration"),
        ("PS:", "Posture state"),
        ("MUS · MT", "Music · title"),
        ("EPOCH · TZ", "Time sync"),
    ], +1)
    y = lane(y + 14, "DeskMate → Laptop", c["lav"], c["lav_chip"], [
        ("EVT:say", "Voice requests"),
        ("EVT:mode", "Mode changes"),
        ("EVT:media", "Play · skip"),
        ("EVT:cam", "Camera on/off"),
        ("EVT:ack", "Reminder done"),
    ], -1)
    o.append(text(M0 + MW / 2, bot - 18, "HB ⇄ EVT:hb keep-alive · every 2 s", 13, c["text2"], 400, MONO, "middle"))

    # ---------- right: device
    R0, RW = 716, 380
    o.append(f'<rect x="{R0}" y="{top}" width="{RW}" height="{bot - top}" rx="18" fill="{c["dev"]}" stroke="{c["dev_line"]}"/>')
    o.append(icon("chip", R0 + 22, top + 22, c["lav"], 26))
    o.append(text(R0 + 60, top + 36, "DeskMate Device", 19, c["text"], 600))
    o.append(text(R0 + 60, top + 58, "ESP32-S3 · embedded firmware", 14, c["text2"]))
    # hero card: pixel-pet UI
    hy, hh = top + 82, 214
    o.append(f'<rect x="{R0 + 16}" y="{hy}" width="{RW - 32}" height="{hh}" rx="12" fill="{c["dev_card"]}" stroke="{c["dev_line"]}"/>')
    cx, cy, r = R0 + 98, hy + hh / 2, 62
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{r + 7}" fill="{c["screen_ring"]}"/>')
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{c["screen"]}"/>')
    o.append(f'<circle cx="{cx}" cy="{cy}" r="{r - 6}" fill="none" stroke="#A8C9A0" stroke-width="2.4" '
             f'stroke-dasharray="{2 * 3.1416 * (r - 6) * 0.68:.1f} 999" transform="rotate(-90 {cx} {cy})" stroke-linecap="round"/>')
    o.append(f'<g transform="translate({cx - 38.4},{cy - 26}) scale(3.2)" shape-rendering="crispEdges">{pet_rects()}</g>')
    o.append(text(cx, cy - 33, "16:48", 12.5, "#F5EBDD", 600, SANS, "middle"))
    tx = R0 + 180
    o.append(icon("display", tx, hy + 22, c["lav"], 22))
    o.append(text(tx + 32, hy + 39, "Pixel-pet UI", 18, c["text"], 600))
    for i, line in enumerate(["240 × 240 canvas", "20 fps, flicker-free", "Pet drawn in code,", "reacts to weather,", "music and you"]):
        o.append(text(tx, hy + 70 + i * 21, line, 14.5, c["text2"]))
    o.append(text(tx, hy + hh - 18, "← W · MUS · MT · CAL", 13, c["sage"], 500, MONO))

    small = [
        ("bell", "Reminder & focus scheduler", "Breaks, posture, Lock-In timers", [("EVT:say", "l"), ("EVT:ack", "l"), ("← PS", "s")]),
        ("touch", "Touch interaction", "Taps and swipes on the screen", [("EVT:mode", "l"), ("EVT:media", "l"), ("EVT:cam", "l")]),
    ]
    y = hy + hh + 10
    for ic, name, desc, chips in small:
        o.append(f'<rect x="{R0 + 16}" y="{y}" width="{RW - 32}" height="{ch}" rx="12" fill="{c["dev_card"]}" stroke="{c["dev_line"]}"/>')
        o.append(icon(ic, R0 + 32, y + 15, c["lav"], 22))
        o.append(text(R0 + 66, y + 31, name, 17, c["text"], 500))
        o.append(text(R0 + 66, y + 52, desc, 14.5, c["text2"]))
        cxx = R0 + 66
        for k, kind in chips:
            fg, bg = (c["sage"], c["sage_chip"]) if kind == "s" else (c["lav"], c["lav_chip"])
            s, w = chip(cxx, y + 59, k, fg, bg, h=20, cw=7.8)
            o.append(s)
            cxx += w + 6
        y += ch + 10
    o.append(text(R0 + RW / 2, bot - 18, "Timers keep running without the laptop", 13, c["text2"], 400, SANS, "middle"))
    o.append("</svg>")
    return "\n".join(o)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    for t in THEMES:
        p = os.path.join(OUT, f"architecture-{t}.svg")
        open(p, "w", encoding="utf-8").write(build(t))
        print(p, os.path.getsize(p), "bytes")
