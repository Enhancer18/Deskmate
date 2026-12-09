"""Drive the real DESKMATE firmware on a desktop and capture what the round display shows.

The firmware (firmware/DESKMATE/DESKMATE.ino) is compiled unmodified together with the host shim
(simulator/shim) into a shared library. This module plays the role of the laptop companion app
(sending time, weather, posture and music messages over the virtual serial port) and of the user
(taps and swipes on the touchscreen), with a virtual clock so minutes of reminder time pass instantly.
"""
import ctypes
import datetime as dt
import os
import shutil
import tempfile

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "build", "libdeskmate.so")

# Seattle, Tuesday 8 Dec 2026, 16:48 local (PST, UTC-8)
DEMO_LOCAL = dt.datetime(2026, 12, 8, 16, 48, 0)
PST = dt.timezone(dt.timedelta(hours=-8))


def epoch_for(local_dt):
    return int(local_dt.replace(tzinfo=PST).timestamp())


class Sim:
    """One fresh robot. Each instance loads its own copy of the library (fresh globals)."""

    def __init__(self, local_time=DEMO_LOCAL, weather=(10.4, 3, 1, 12.1, 6.8), link=True):
        tmp = tempfile.mkdtemp(prefix="dmsim")
        path = os.path.join(tmp, "libdeskmate.so")
        shutil.copy(LIB, path)
        self.L = ctypes.CDLL(path)
        self.L.dm_framebuffer.restype = ctypes.POINTER(ctypes.c_uint16)
        self.L.dm_serial_buffer.restype = ctypes.c_char_p
        self.L.dm_serial_send.argtypes = [ctypes.c_char_p]
        self.t = 1000
        self.log = []
        self.L.dm_init(self.t)
        if link:
            self.send("HELLO")
            self.send(f"EPOCH:{epoch_for(local_time)}")
            self.send("TZ:PST8PDT,M3.2.0,M11.1.0|SEATTLE")
            self.send("LOC:Seattle")
            if weather:
                self.weather(*weather)
        self.run(300)

    # ---- laptop side
    def send(self, line):
        self.L.dm_serial_send(line.encode())

    def weather(self, temp, code, is_day, hi, lo):
        self.send(f"W:{temp},{code},{is_day},{hi},{lo}")

    def drain(self):
        out = self.L.dm_serial_buffer().decode(errors="ignore")
        self.L.dm_serial_clear()
        lines = [x for x in out.split("\n") if x and x != "EVT:hb"]
        self.log += lines
        return lines

    # ---- time
    def run(self, ms, step=10):
        end = self.t + ms
        while self.t < end:
            self.t += step
            self.L.dm_tick(self.t)
        self.drain()

    def fast_forward(self, ms):
        """Skip time quickly (big steps), then settle with normal steps so the screen redraws."""
        self.run(ms - 500, step=250)
        self.run(500)

    def until(self, needle, max_ms=60 * 60_000, step=250):
        """Advance time until the robot sends a serial line containing `needle` (e.g. 'EVT:say')."""
        start = len(self.log)
        end = self.t + max_ms
        while self.t < end:
            self.t += step
            self.L.dm_tick(self.t)
            self.drain()
            if any(needle in x for x in self.log[start:]):
                self.run(600)
                return True
        raise TimeoutError(needle)

    # ---- user side
    def tap(self, x, y, hold=90):
        self.L.dm_touch(1, x, y)
        self.run(hold)
        self.L.dm_touch(0, x, y)
        self.run(200)

    def swipe(self, x0, x1, y=120, dur=200):
        steps = 10
        for i in range(steps + 1):
            self.L.dm_touch(1, int(x0 + (x1 - x0) * i / steps), y)
            self.run(dur // steps)
        self.L.dm_touch(0, x1, y)
        self.run(200)

    # ---- display
    def frame(self):
        fb = np.ctypeslib.as_array(self.L.dm_framebuffer(), shape=(240 * 240,)).copy()
        r = ((fb >> 11) & 31) * 255 // 31
        g = ((fb >> 5) & 63) * 255 // 63
        b = (fb & 31) * 255 // 31
        return Image.fromarray(np.stack([r, g, b], -1).reshape(240, 240, 3).astype("uint8"))

    def shot(self, scale=2, round_mask=True):
        im = self.frame().resize((240 * scale, 240 * scale), Image.NEAREST).convert("RGBA")
        if round_mask:
            m = Image.new("L", im.size, 0)
            ImageDraw.Draw(m).ellipse((0, 0, im.size[0] - 1, im.size[1] - 1), fill=255)
            im.putalpha(m)
        return im

    def record(self, ms, every=100, scale=2):
        frames = []
        end = self.t + ms
        while self.t < end:
            self.run(every)
            frames.append(self.shot(scale))
        return frames


# Touch targets taken from the firmware's button rectangles (centre points)
TAP = {
    "more": (120, 221),            # B_MORE chevron on Home
    "tile_work": (74, 83), "tile_music": (164, 83), "tile_chill": (74, 151), "tile_lock": (164, 151),
    "modes_settings": (86, 210), "modes_home": (154, 210),
    "allow_cam": (120, 163), "no_cam": (120, 199), "cal_continue": (120, 203),
    "rem_later": (60, 175), "rem_done": (137, 175), "rem_skip": (202, 175),
    "lock_row0": (120, 85), "lock_row1": (120, 122), "lock_row2": (120, 159),
    "lock_start": (120, 169), "lock_pause": (76, 166), "lock_exit": (164, 166),
    "dlg_keep": (120, 101), "dlg_end": (120, 141), "dlg_home": (120, 179),
    "music_play": (120, 205), "music_next": (164, 205), "music_prev": (76, 205),
    "work_pause": (120, 209), "work_home": (166, 204), "work_cam": (74, 204), "coffee": (172, 130),
    "cat0": (120, 58), "cat1": (120, 88), "cat2": (120, 118), "cat3": (120, 148), "cat4": (120, 178),
    "back": (120, 211),
}
