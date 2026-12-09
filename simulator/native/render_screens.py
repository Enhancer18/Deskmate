"""Render every DESKMATE screen and a few animations from the real firmware.

    make -C simulator native          # builds simulator/native/build/libdeskmate.so
    python simulator/native/render_screens.py

Outputs go to assets/screens (PNG, 480x480, transparent outside the round panel)
and assets/animations (GIF).
"""
import datetime as dt
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from deskmate_sim import DEMO_LOCAL, TAP, Sim  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SCR = os.path.join(ROOT, "assets", "screens")
ANI = os.path.join(ROOT, "assets", "animations")
os.makedirs(SCR, exist_ok=True)
os.makedirs(ANI, exist_ok=True)
MIN = 60_000


def save(sim, name):
    sim.shot().save(os.path.join(SCR, name + ".png"), optimize=True)
    print("screen", name)


def gif(frames, name, ms=100):
    pal = [f.convert("RGB").convert("P", palette=1, colors=96) for f in frames]   # 1 = adaptive palette
    pal[0].save(os.path.join(ANI, name + ".gif"), save_all=True, append_images=pal[1:], duration=ms, loop=0, optimize=True)
    print("gif", name, len(frames))


# ---------- home in every weather (day + night)
DAY = DEMO_LOCAL.replace(hour=10, minute=30)
for name, w, when in [
    ("home-clear-day", (14.0, 0, 1, 16, 8), DAY), ("home-partly-day", (12.0, 2, 1, 14, 7), DAY),
    ("home-cloudy-day", (10.4, 3, 1, 12, 7), DAY), ("home-fog-day", (8.0, 45, 1, 10, 5), DAY),
    ("home-rain-day", (9.0, 61, 1, 11, 6), DAY), ("home-snow-day", (-1.0, 71, 1, 1, -4), DAY),
    ("home-clear-night", (6.0, 0, 0, 12, 4), DEMO_LOCAL), ("home-rain-night", (7.0, 61, 0, 10, 5), DEMO_LOCAL),
]:
    s = Sim(when, w)
    s.run(1200)
    save(s, name)

s = Sim(link=False)
s.run(1200)
save(s, "home-no-laptop")

# ---------- navigation: modes + world clock + settings
s = Sim(DEMO_LOCAL)
s.swipe(200, 60)
save(s, "modes")
s.swipe(200, 60)
save(s, "world-clock")
s.swipe(200, 60)                          # wraps back to Home
s.tap(*TAP["more"])
s.tap(*TAP["modes_settings"])
save(s, "settings")
s.tap(*TAP["cat1"])
save(s, "settings-wellness")

# ---------- reminders: friendly -> firm -> cross, then Done
s = Sim(DEMO_LOCAL)
s.until("EVT:say:Time to drink")          # demo preset: water every 3 min
save(s, "reminder-water-1-friendly")
s.until("EVT:say:Hey, a gentle")
save(s, "reminder-water-2-firm")
s.until("EVT:sayx:angry")
save(s, "reminder-water-3-cross")
angry = s.record(1600, every=80)
s.tap(*TAP["rem_done"])
s.run(300)
save(s, "reminder-done-thanks")
s.until("EVT:say:Time for a quick stretch")
save(s, "reminder-stretch")
s.tap(*TAP["rem_done"])
s.until("EVT:say:Stand up and move")
save(s, "reminder-move")
s.tap(*TAP["rem_done"])
s.until("EVT:say:Look at something")
save(s, "reminder-eyes")
s.tap(*TAP["rem_done"])                   # "Start" -> 20 s eyes-closed countdown
s.run(2500)
save(s, "reminder-eyes-countdown")
gif(angry, "reminder-cross", 80)

s = Sim(DEMO_LOCAL)
s.fast_forward(3 * MIN)
gif(s.record(2400, every=100), "reminder-water", 100)

# ---------- work mode: camera permission -> calibration -> desk -> posture
s = Sim(DEMO_LOCAL)
s.tap(*TAP["more"])
s.tap(*TAP["tile_work"])
save(s, "work-camera-permission")
s.tap(*TAP["allow_cam"])
s.send("CAM:on")
s.send("PS:seen")
s.send("CAL:60")
s.run(400)
save(s, "work-calibrating")
s.send("CAL:done")
s.run(400)
save(s, "work-calibrated")
s.tap(*TAP["cal_continue"])
s.fast_forward(int(1.5 * MIN))
save(s, "work-desk")
gif(s.record(2400, every=100), "work-typing", 100)
s.send("PS:bad")
s.run(800)
save(s, "work-posture-reset")

# ---------- music
s = Sim(DEMO_LOCAL)
s.tap(*TAP["more"])
s.tap(*TAP["tile_music"])
s.run(400)
save(s, "music-nothing-playing")
s.send("MUS:playing")
s.send("MT:Study Session|Lo-fi Radio")
s.run(600)
save(s, "music-playing")
frames = []
for _ in range(24):
    s.send("MUS:playing")
    frames += s.record(100, every=100)
gif(frames, "music-bop", 100)
s.send("MUS:paused")
s.send("MT:Study Session|Lo-fi Radio")
s.run(400)
save(s, "music-paused")

# ---------- chill
s = Sim(DEMO_LOCAL, (9.0, 61, 0, 11, 6))
s.tap(*TAP["more"])
s.tap(*TAP["tile_chill"])
s.run(600)
save(s, "chill")

# ---------- lock-in
s = Sim(DEMO_LOCAL)
s.tap(*TAP["more"])
s.tap(*TAP["tile_lock"])
save(s, "lockin-menu")
s.tap(*TAP["lock_row1"])
save(s, "lockin-deep-work")
s.tap(*TAP["lock_start"])
s.until("EVT:say:Time to drink")          # due during focus -> small banner, never a full-screen overlay
save(s, "lockin-focus-banner")
s.tap(*TAP["lock_exit"])
save(s, "lockin-leave-dialog")
s.tap(*TAP["dlg_keep"])
s.until("EVT:focus_done")                 # 50 minutes later
save(s, "lockin-round-complete")

s = Sim(DEMO_LOCAL)
s.tap(*TAP["more"])
s.tap(*TAP["tile_lock"])
s.tap(*TAP["lock_row0"])
s.tap(*TAP["lock_start"])
s.run(2000)
save(s, "lockin-pomodoro-running")

# ---------- idle pet animations
s = Sim(DAY, (14.0, 0, 1, 16, 8))
gif(s.record(6000, every=100), "home-idle", 100)
s = Sim(DAY, (9.0, 61, 1, 11, 6))
gif(s.record(3000, every=100), "home-rain", 100)
s = Sim(DAY, (-1.0, 71, 1, 1, -4))
gif(s.record(3000, every=100), "home-snow", 100)

# ---------- extra screens used by docs/ARCHITECTURE.md
def scroll_list(sim, y0=175, y1=75, times=4):
    for _ in range(times):
        sim.L.dm_touch(1, 120, y0)
        sim.run(30)
        for y in range(y0, y1, -8):
            sim.L.dm_touch(1, 120, y)
            sim.run(15)
        sim.L.dm_touch(0, 120, y1)
        sim.run(600)


s = Sim(DEMO_LOCAL)
s.tap(*TAP["more"])
s.tap(*TAP["tile_work"])
s.tap(*TAP["no_cam"])
s.run(400)
save(s, "work-no-camera")
s.tap(*TAP["work_cam"])
save(s, "work-details")

s = Sim(DEMO_LOCAL)
s.tap(*TAP["more"])
s.tap(*TAP["tile_lock"])
scroll_list(s)
s.run(1500)
save(s, "lockin-menu-scrolled")
s.tap(120, 155)                           # Custom row
save(s, "lockin-custom-detail")
s.tap(*TAP["lock_start"])
save(s, "lockin-custom")
for _ in range(5):
    s.tap(188, 132)                       # break + (5 -> 10 min)
s.run(300)
save(s, "lockin-custom-break10")
s.tap(120, 172)                           # Start
s.until("EVT:focus_done")
save(s, "lockin-celebration")
