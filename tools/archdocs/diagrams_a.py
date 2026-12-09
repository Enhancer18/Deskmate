"""Header, system overview, availability, firmware loop, rendering pipeline, screen navigation."""
import math
import os

from ds import ROOT, SVG

SCR = os.path.join(ROOT, "assets", "screens")


def header(t):
    s = SVG(960, 330, t, "Inside DeskMate",
            "Documentation banner: a laptop running the Python companion connected by a USB-C cable to the DeskMate device, "
            "with configured values: 115200 baud serial, 240 by 240 display, 50 ms render interval, 5 frames per second camera.")
    s.text(32, 62, "Inside DeskMate", 34, "text", 700)
    s.text(32, 92, "The embedded systems, computer vision and software architecture", 16, "text2")
    s.text(32, 114, "behind your little desk companion.", 16, "text2")
    # illustration: laptop -- cable -- device
    lx, ly = 560, 40
    s.rect(lx, ly, 170, 108, fill="lap", stroke="lap_line", r=10)
    s.rect(lx + 10, ly + 10, 150, 88, fill="lap_card", stroke="lap_line", r=6)
    for i, w in enumerate([90, 120, 70, 104]):
        s.rect(lx + 22, ly + 24 + i * 16, w, 6, fill="sage", stroke=None, r=3, opacity=0.55 if i else 0.9)
    s.path(f"M{lx - 14} {ly + 116} h198 l-10 10 h-178 z", color="lap_line", sw=1.5, fill="lap")
    s.text(lx + 85, ly + 146, "companion/deskmate.py", 12, "text2", 500, mono=True, anchor="middle")
    # device
    dx, dy, r = 850, 94, 50
    for ex, ey in [(-40, -40), (40, -40), (-44, 38), (44, 38)]:
        s.circle(dx + ex, dy + ey, 17, fill="dev", stroke="dev_line")
    s.circle(dx, dy, r + 10, fill="dev", stroke="dev_line")
    s.circle(dx, dy, r, fill="screen")
    s.circle(dx, dy, r - 5, stroke="sage", sw=2, dash=f"{2 * math.pi * (r - 5) * 0.7:.0f} 999")
    s.add(f'<g transform="translate({dx - 25},{dy - 18}) scale(2.1)" shape-rendering="crispEdges">{_pet()}</g>')
    s.text(dx, dy + r + 34, "firmware/DESKMATE", 12, "text2", 500, mono=True, anchor="middle")
    # cable with both directions
    s.line(lx + 190, ly + 54, dx - 66, ly + 54, "sage", 2.2, arrow="sage")
    s.line(lx + 190, ly + 76, dx - 66, ly + 76, "lav", 2.2, arrow="lav", start=True)
    s.line(dx - 66, ly + 76, dx - 66, ly + 76, "lav")
    # spec cards
    specs = [("115200", "baud", "USB CDC serial, text lines", "configured"), ("240 × 240", "px", "GC9A01 round IPS, 1.28″", "hardware"),
             ("50", "ms", "render interval (≈20 fps target)", "configured"), ("5", "fps", "camera analysis target", "configured")]
    for i, (v, u, d, k) in enumerate(specs):
        x = 32 + i * 228
        s.rect(x, 196, 212, 104, fill="surface", stroke="line", r=14)
        s.text(x + 16, 238, v, 28, "text", 700)
        s.text(x + 22 + len(v) * 15.6, 238, u, 15, "text2", 500)
        s.text(x + 16, 264, d, 12.5, "text2")
        s.chip(x + 16, 274, k, "gray" if k == "hardware" else "sage", h=19, fs=11)
    return s.done()


def _pet():
    import re
    svg = open(os.path.join(ROOT, "assets", "brand", "pet-happy.svg")).read()
    return re.search(r"</title>(.*)</svg>", svg, re.S).group(1)


def system_overview(t):
    s = SVG(960, 600, t, "DeskMate system overview",
            "The laptop companion has a serial Link with auto-reconnect feeding the App message router, five workers "
            "(camera worker with PostureEngine, speech worker, weather loop, media loop with MediaBridge, housekeeping) and talks "
            "over one USB serial link to the ESP32-S3 firmware, which runs a single non-blocking loop.")
    s.header("System overview", "One laptop process, one microcontroller loop, one USB serial link between them.")
    # laptop panel
    s.rect(24, 96, 560, 480, fill="lap", stroke="lap_line", r=16)
    s.icon("laptop", 42, 112, "sage", 24)
    s.text(76, 130, "Laptop · companion/deskmate.py", 16.5, "text", 600)
    # Link + router
    s.rect(44, 152, 520, 62, fill="lap_card", stroke="lap_line")
    s.icon("usb", 58, 170, "sage", 22)
    s.text(90, 176, "Link", 15, "text", 600)
    s.text(90, 197, "Opens the port, reads lines, writes under a lock, retries every 2 s", 12.5, "text2")
    s.chip(470, 168, "Link.run", "sage", fs=12)
    s.rect(44, 228, 520, 62, fill="lap_card", stroke="lap_line")
    s.icon("router", 58, 246, "sage", 22)
    s.text(90, 252, "App.on_line · message router", 15, "text", 600)
    s.text(90, 273, "Routes EVT:* from the robot to the right worker", 12.5, "text2")
    s.line(304, 214, 304, 228, "sage", 2)
    workers = [
        ("camera", "Camera worker", ["OpenCV capture, 5 fps", "PostureEngine → CAL / PS"], "amber", "on demand"),
        ("voice", "Speech worker", ["Queue → edge-tts → playback", "Windows voice fallback"], "sage", "always"),
        ("weather", "Weather loop", ["Open-Meteo every 15 min", "retry after 60 s"], "sage", "always"),
        ("music", "Media loop", ["MediaBridge polls every 2 s", "acts only in Music mode"], "sage", "always, idles"),
        ("clock", "Housekeeping", ["HB every 2 s · EPOCH ~10 min", "camera watchdog (15 s)"], "sage", "always"),
    ]
    for i, (ic, name, lines, col, when) in enumerate(workers):
        x = 44 + (i % 2) * 264
        y = 304 + (i // 2) * 88
        w = 256 if i < 4 else 520
        s.rect(x, y, w, 80, fill="lap_card", stroke="lap_line")
        s.icon(ic, x + 13, y + 12, "sage", 20)
        s.text(x + 42, y + 28, name, 14.5, "text", 600)
        for k, ln in enumerate(lines):
            s.text(x + 14, y + 50 + k * 18, ln, 12.5, "text2")
        s.chip(x + w - len(when) * 6.6 - 26, y + 10, when, "amber" if col == "amber" else "gray", h=20, fs=11)
    # USB bus
    s.rect(604, 96, 92, 480, fill="surface", stroke="line", r=16)
    s.icon("usb", 638, 112, "text2", 24)
    s.text(650, 158, "USB", 13, "text", 600, anchor="middle")
    s.text(650, 176, "115200", 12, "text2", 500, mono=True, anchor="middle")
    s.line(620, 230, 680, 230, "sage", 2.4, arrow="sage")
    s.text(650, 254, "W · CAM · CAL", 10.5, "sage", 500, mono=True, anchor="middle")
    s.text(650, 270, "PS · MUS · MT", 10.5, "sage", 500, mono=True, anchor="middle")
    s.text(650, 286, "EPOCH · TZ", 10.5, "sage", 500, mono=True, anchor="middle")
    s.line(680, 360, 620, 360, "lav", 2.4, arrow="lav")
    s.text(650, 384, "EVT:say", 10.5, "lav", 500, mono=True, anchor="middle")
    s.text(650, 400, "EVT:mode", 10.5, "lav", 500, mono=True, anchor="middle")
    s.text(650, 416, "EVT:media", 10.5, "lav", 500, mono=True, anchor="middle")
    s.text(650, 432, "EVT:cam · ack", 10.5, "lav", 500, mono=True, anchor="middle")
    s.text(650, 540, "HB ⇄", 11, "text2", 500, mono=True, anchor="middle")
    s.text(650, 556, "EVT:hb", 11, "text2", 500, mono=True, anchor="middle")
    # device panel
    s.rect(716, 96, 220, 480, fill="dev", stroke="dev_line", r=16)
    s.icon("chip", 732, 112, "lav", 24)
    s.text(764, 130, "ESP32-S3", 16.5, "text", 600)
    s.text(732, 152, "firmware/DESKMATE.ino", 12, "text2", 500, mono=True)
    blocks = [("loop() · non-blocking", "serial → touch → clocks →", "ticks → remind → link → draw"),
              ("Pixel-pet UI", "240×240 canvas in PSRAM", "flushed every 50 ms"),
              ("Scheduler", "reminders, focus rounds,", "Work timers"),
              ("Touch", "I²C poll every 12 ms", "taps · swipes · scroll"),
              ("Preferences (NVS)", "settings, camera choice,", "focus statistics")]
    for i, (n, a, b) in enumerate(blocks):
        y = 168 + i * 80
        s.rect(732, y, 188, 70, fill="dev_card", stroke="dev_line")
        s.text(746, y + 24, n, 14, "text", 600)
        s.text(746, y + 44, a, 12, "text2")
        s.text(746, y + 60, b, 12, "text2")
    return s.done()


def availability(t):
    s = SVG(960, 330, t, "What works without the laptop",
            "Left: features that keep working on the robot alone. Right: features that need the companion app.")
    s.header("When the laptop app isn't running", "The robot keeps its own timers; the laptop adds senses, voice and the internet.")
    cols = [("sage", "check", "Keeps working on DeskMate alone", [
        "Water, stretch, move, eye and sit reminders (on screen)",
        "Lock-In focus sessions and statistics",
        "Work mode timer and coffee log",
        "Touch, navigation, settings, pet animation",
        "Small yellow dot after 20 s without the laptop"]),
        ("amber", "laptop", "Needs the companion app", [
        "Clock and world clock (time comes from EPOCH)",
        "Weather scene and temperature",
        "Spoken reminders (voice)",
        "Posture checks (camera) and phone heuristic",
        "Music title and controls"])]
    for i, (col, ic, title, items) in enumerate(cols):
        x = 24 + i * 462
        s.rect(x, 92, 450, 214, fill="surface", stroke="line", r=16)
        s.icon(ic, x + 18, 108, col, 22)
        s.text(x + 50, 125, title, 16, "text", 600)
        for k, it in enumerate(items):
            y = 160 + k * 30
            s.circle(x + 26, y - 4.5, 4, fill=col)
            s.text(x + 42, y, it, 13.5, "text2")
    return s.done()


def firmware_loop(t):
    s = SVG(960, 520, t, "Firmware main loop",
            "loop() calls, in order: readSerial, handleTouch (polls every 12 ms), refreshClocks (once per second), workTick and lockTick, "
            "remindTick, linkTick (EVT:hb every 2 s, state request every 5 s), and render every 50 ms. Nothing blocks.")
    s.header("loop() · one pass, never blocking", "Each step returns immediately; timing comes from millis() checks, not delays.")
    cx, cy, R = 330, 292, 168
    steps = [("readSerial()", "line buffer → handleLine()", None),
             ("handleTouch()", "gesture classification", "every 12 ms"),
             ("refreshClocks()", "home + 5 world zones", "once per second"),
             ("workTick() / lockTick()", "Work & Lock-In state", None),
             ("remindTick()", "pick / escalate reminders", None),
             ("linkTick()", "heartbeat & state request", "EVT:hb 2 s · need 5 s"),
             ("render()", "draw canvas → flush()", "every 50 ms")]
    s.circle(cx, cy, R, stroke="line", sw=2, dash="3 6")
    s.circle(cx, cy, 64, fill="dev", stroke="dev_line")
    s.text(cx, cy - 4, "loop()", 18, "text", 700, mono=True, anchor="middle")
    s.text(cx, cy + 18, "~continuous", 12, "text2", anchor="middle")
    n = len(steps)
    for i, (fn, d, tm) in enumerate(steps):
        a = -math.pi / 2 + i * 2 * math.pi / n
        x, y = cx + R * math.cos(a), cy + R * math.sin(a)
        # arrow along the circle to next node
        a2 = a + 2 * math.pi / n
        mid = (a + a2) / 2
        s.path(f"M{cx + R * math.cos(a + 0.24):.1f} {cy + R * math.sin(a + 0.24):.1f} A{R} {R} 0 0 1 "
               f"{cx + R * math.cos(a2 - 0.24):.1f} {cy + R * math.sin(a2 - 0.24):.1f}", "lav", 2, arrow="lav")
        s.circle(x, y, 22, fill="dev_card", stroke="lav", sw=1.8)
        s.text(x, y + 5.5, str(i + 1), 15, "lav", 700, anchor="middle")
    # list on the right with timing annotations
    for i, (fn, d, tm) in enumerate(steps):
        y = 112 + i * 56
        s.rect(560, y, 376, 48, fill="surface", stroke="line", r=10)
        s.text(574, y + 20, f"{i + 1}", 13, "lav", 700, mono=True)
        s.text(594, y + 20, fn, 14, "text", 600, mono=True)
        s.text(594, y + 38, d, 12.5, "text2")
        if tm:
            s.chip(936 - 12 - (len(tm) * 11 * 0.61 + 16), y + 25, tm, "amber", h=18, fs=11)
    return s.done()


def rendering_pipeline(t):
    s = SVG(960, 300, t, "Rendering pipeline",
            "Screen functions draw into a 240 by 240 RGB565 Arduino_Canvas in PSRAM; every 50 ms render() calls gfx->flush(), "
            "which sends the whole frame over SPI to the GC9A01 round display.")
    s.header("Rendering pipeline", "Draw off-screen, then push one complete frame: no flicker, no partial redraws.")
    boxes = [("dev", "display", "UI logic", ["drawHome(), drawOverlay(),", "drawLockRun() … per screen", "pet drawn cell by cell"]),
             ("dev", "memory", "Arduino_Canvas", ["240 × 240 × RGB565", "= 115,200 bytes in PSRAM", "(OPI PSRAM required)"]),
             ("dev", "chip", "SPI bus", ["DC 4 · CS 2 · SCK 7", "MOSI 9", "Arduino_ESP32SPI"]),
             ("dev", "display", "GC9A01 panel", ["1.28″ round IPS", "backlight PWM on GPIO 43", "brightness from settings"])]
    w, gap = 210, 26
    for i, (f, ic, name, lines) in enumerate(boxes):
        x = 24 + i * (w + gap)
        s.rect(x, 96, w, 150, fill="dev_card" if i != 1 else "dev", stroke="lav" if i == 1 else "dev_line", r=14, sw=1.5 if i == 1 else 1)
        s.icon(ic, x + 16, 112, "lav", 22)
        s.text(x + 48, 129, name, 15, "text", 600)
        for k, ln in enumerate(lines):
            s.text(x + 16, 166 + k * 20, ln, 12.5, "text2")
        if i < 3:
            s.line(x + w + 3, 171, x + w + gap - 3, 171, "lav", 2, arrow="lav")
    s.chip(24, 262, "render() every 50 ms (configured)", "lav", fs=11.5)
    s.chip(300, 262, "fillScreen + draw + flush per frame", "gray", fs=11.5)
    return s.done()


def screen_navigation(t):
    s = SVG(960, 810, t, "Screen navigation map",
            "Home, Modes and World clock form a swipe carousel. From Modes, the gear opens Settings (categories, then a list) and the tiles open "
            "Work (camera permission, calibration, Work, Work details) and Lock-In (menu, details, custom, running session, leave dialog). "
            "Thumbnails are real firmware renders.")
    s.header("Screen navigation", "Real firmware renders. Solid arrows: tap · dashed arrows: swipe.")
    s.line(700, 40, 740, 40, "text2", 2, arrow="text2")
    s.text(748, 45, "tap", 13, "text2")
    s.line(800, 40, 840, 40, "lav", 2, arrow="lav", dash="5 5")
    s.text(848, 45, "swipe", 13, "text2")
    T = 112

    def node(img, x, y, label, sub=None):
        s.circle(x + T / 2, y + T / 2, T / 2 + 4, fill="surface", stroke="line")
        s.image(os.path.join(SCR, img + ".png"), x, y, T)
        s.text(x + T / 2, y + T + 22, label, 13.5, "text", 600, anchor="middle")
        if sub:
            s.text(x + T / 2, y + T + 39, sub, 11.5, "text2", anchor="middle")

    def tap(x1, y1, x2, y2, lab=None, lx=None, ly=None):
        s.line(x1, y1, x2, y2, "text2", 1.6, arrow="text2")
        if lab:
            s.text(lx if lx is not None else (x1 + x2) / 2, ly if ly is not None else min(y1, y2) - 7, lab, 10.5, "text2", anchor="middle")

    # carousel
    s.rect(24, 92, 540, 214, fill="dev", stroke="dev_line", r=16)
    s.text(40, 116, "Swipe carousel · wraps around", 12.5, "lav", 600)
    node("home-clear-day", 44, 132, "Home", "Music & Chill scenes")
    node("modes", 234, 132, "Modes", "4 tiles · gear · home")
    node("world-clock", 424, 132, "World clock", "5 cities")
    s.line(162, 176, 230, 176, "lav", 2, arrow="lav", dash="5 5")
    s.line(352, 176, 420, 176, "lav", 2, arrow="lav", dash="5 5")
    tap(162, 206, 230, 206, "chevron", ly=226)
    # settings
    s.rect(584, 92, 352, 214, fill="surface", stroke="line", r=16)
    s.text(600, 116, "Settings", 12.5, "text2", 600)
    node("settings", 604, 132, "Settings", "5 categories")
    node("settings-wellness", 794, 132, "Category list", "scrolls · Back")
    tap(720, 176, 790, 176)
    s.line(790, 206, 720, 206, "lav", 1.6, arrow="lav", dash="5 5")
    s.path("M334 150 C 370 96, 560 92, 602 170", "text2", 1.6, arrow="text2")
    s.text(468, 88, "gear icon", 10.5, "text2", anchor="middle")
    # work
    s.rect(24, 326, 912, 226, fill="lap", stroke="lap_line", r=16)
    s.text(40, 350, "Work mode · from the Work tile", 12.5, "sage", 600)
    node("work-camera-permission", 44, 366, "Camera permission", "only while choice is “Ask”")
    node("work-calibrating", 260, 366, "Calibration", "10 s · Continue / Skip")
    node("work-desk", 476, 366, "Work", "timer · pause · coffee")
    node("work-details", 692, 366, "Work details", "Recalibrate · Back")
    tap(160, 410, 256, 410, "Enable camera")
    tap(376, 410, 472, 410, "Continue")
    tap(592, 410, 688, 410, "camera icon")
    s.line(688, 436, 592, 436, "lav", 1.6, arrow="lav", dash="5 5")
    s.path("M100 520 C 100 546, 532 546, 532 522", "text2", 1.4, arrow="text2")
    s.text(316, 543, "Continue without camera", 10.5, "text2", anchor="middle")
    s.path("M748 366 C 748 340, 316 340, 316 362", "text2", 1.4, arrow="text2")
    s.text(560, 340, "Recalibrate", 10.5, "text2", anchor="middle")
    # lock-in
    s.rect(24, 572, 912, 220, fill="dev", stroke="dev_line", r=16)
    s.text(40, 596, "Lock-In · from the Lock-In tile", 12.5, "lav", 600)
    node("lockin-menu", 44, 618, "Lock-In menu", "7 techniques · scrolls")
    node("lockin-deep-work", 224, 618, "Details", "Start · Back")
    node("lockin-custom", 404, 618, "Custom", "+ / − · Start · Back")
    node("lockin-pomodoro-running", 584, 618, "Running", "Pause · Exit")
    node("lockin-leave-dialog", 764, 618, "Leave dialog", "Keep / End / Home")
    tap(160, 662, 220, 662)
    tap(340, 662, 400, 662, "Custom")
    tap(520, 662, 580, 662, "Start")
    tap(700, 662, 760, 662, "Exit")
    s.path("M280 618 C 280 596, 640 596, 640 614", "text2", 1.4, arrow="text2")
    s.text(460, 597, "Start (other techniques)", 10.5, "text2", anchor="middle")
    return s.done()
