#!/usr/bin/env python3
"""
DESKMATE companion v7  -  runs on your Windows laptop, talks to the ESP32 over USB.

What it does
  * keeps the robot's clock right (the robot handles Seattle time + daylight saving itself)
  * fetches live weather (Open-Meteo, no key) for your location and caches it
  * speaks reminders with the Ana neural voice (falls back to the Windows voice)
  * Work Mode only: opens the camera, calibrates to YOUR posture, and tells the robot when
    you've been slouching for a while.  Video is processed on this laptop and never stored or sent.

The camera is ONLY on while the robot is in Work Mode, you allowed it on the robot's screen,
and monitoring isn't paused.  Leave Work Mode, press Pause, or unplug the robot and it is released.
"""
import argparse, asyncio, datetime, hashlib, json, math, os, queue, statistics, subprocess, sys
import tempfile, threading, time, urllib.parse, urllib.request

try:
    import serial
    import serial.tools.list_ports
except ImportError:
    serial = None

# =====================  SETTINGS YOU CAN CHANGE  =====================
PORT = "COM3"                 # the robot's port; set "AUTO" to find it by itself
LOCATION = "Seattle"          # weather city (any city name).  Or run:  python deskmate.py --city "Hyderabad"
LAT, LON, HOME_IANA = None, None, None    # optional manual override (else looked up from LOCATION)
CAMERA_INDEX = 0
SHOW_PREVIEW = False          # True = small window showing what the camera sees (off for privacy)

USE_NEURAL_VOICE = True
VOICE = "en-US-AnaNeural"
VOICE_RATE = "+0%"
VOICE_PITCH = "+0Hz"

# music mode: controls whatever is already playing through the Windows media session
# (Spotify desktop/web, YouTube Music, ...). Nothing is ever launched or opened by DeskMate.
MEDIA_PREFER_SPOTIFY = True   # if Spotify and another player are both active, control Spotify
MEDIA_KEYS_FALLBACK = False   # True = if 'winsdk' is not installed, send the media keys instead (can't read the title,
                              # and Windows may start the last-used player if none is open, so it is OFF by default)

# posture (all processing is local)
CALIBRATION_SECONDS = 10      # sit the way you WANT to sit while it learns
HOLD_SECONDS = 45             # slouch must last this long (30-60) before the robot says anything
GOOD_RECOVER_SECONDS = 4      # sitting well this long ends a slouch
REPEAT_SECONDS = 60           # while still slouching, re-notify the robot at most this often
AWAY_SECONDS = 6              # no person in view this long = "away" (checks pause)
DROP_FRAC = 0.18              # head sinks this much (relative to shoulder width) = slouch
CLOSE_FRAC = 0.18             # shoulders look this much wider = leaning in toward the screen
TILT_DEG = 10.0               # shoulders tilted this many degrees from your baseline
OFFSET_FRAC = 0.35            # head leaning sideways this much (x shoulder width)
SMOOTHING = 0.25              # 0-1, lower = smoother
MOTION_LIMIT = 0.12           # sudden movement bigger than this restarts the timer (normal motion)
FPS = 5
# ====================================================================

HOME = os.path.join(os.path.expanduser("~"), ".deskmate")
os.makedirs(HOME, exist_ok=True)
CACHE_FILE = os.path.join(HOME, "cache.json")
MODEL_PATH = os.path.join(HOME, "pose_landmarker_lite.task")
MODEL_URL = ("https://storage.googleapis.com/mediapipe-models/pose_landmarker/"
             "pose_landmarker_lite/float16/latest/pose_landmarker_lite.task")

POSIX_TZ = {
    "America/Los_Angeles": "PST8PDT,M3.2.0,M11.1.0", "America/Vancouver": "PST8PDT,M3.2.0,M11.1.0",
    "America/Denver": "MST7MDT,M3.2.0,M11.1.0", "America/Phoenix": "MST7",
    "America/Chicago": "CST6CDT,M3.2.0,M11.1.0", "America/New_York": "EST5EDT,M3.2.0,M11.1.0",
    "America/Toronto": "EST5EDT,M3.2.0,M11.1.0", "America/Anchorage": "AKST9AKDT,M3.2.0,M11.1.0",
    "Pacific/Honolulu": "HST10", "Europe/London": "GMT0BST,M3.5.0/1,M10.5.0",
    "Europe/Dublin": "GMT0IST,M3.5.0/1,M10.5.0", "Europe/Berlin": "CET-1CEST,M3.5.0,M10.5.0/3",
    "Europe/Paris": "CET-1CEST,M3.5.0,M10.5.0/3", "Europe/Madrid": "CET-1CEST,M3.5.0,M10.5.0/3",
    "Europe/Rome": "CET-1CEST,M3.5.0,M10.5.0/3", "Europe/Amsterdam": "CET-1CEST,M3.5.0,M10.5.0/3",
    "Asia/Kolkata": "IST-5:30", "Asia/Calcutta": "IST-5:30", "Asia/Bangkok": "ICT-7",
    "Asia/Singapore": "<+08>-8", "Asia/Tokyo": "JST-9", "Asia/Seoul": "KST-9", "Asia/Dubai": "<+04>-4",
    "Asia/Shanghai": "CST-8", "Australia/Sydney": "AEST-10AEDT,M10.1.0,M4.1.0/3",
}


def log(*a):
    print(time.strftime("%H:%M:%S"), *a, flush=True)


# ---------------------------------------------------------------- cache + web
def load_cache():
    try:
        with open(CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_cache(c):
    try:
        with open(CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(c, f)
    except Exception:
        pass


def http_json(url, timeout=10):
    req = urllib.request.Request(url, headers={"User-Agent": "deskmate/6"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8"))


def posix_for(iana):
    if iana in POSIX_TZ:
        return POSIX_TZ[iana]
    try:                                    # unknown zone: fixed offset (no daylight saving)
        from zoneinfo import ZoneInfo
        off = datetime.datetime.now(ZoneInfo(iana)).utcoffset()
        mins = int(off.total_seconds() // 60)
        sign = "-" if mins >= 0 else "+"
        mins = abs(mins)
        log(f"note: no DST rule built in for {iana}; using a fixed UTC offset")
        return f"UTC{sign}{mins // 60}:{mins % 60:02d}" if mins % 60 else f"UTC{sign}{mins // 60}"
    except Exception:
        return POSIX_TZ["America/Los_Angeles"]


def resolve_location(name, cache):
    """-> dict(name, lat, lon, iana).  Uses the cache so it still works offline."""
    if LAT is not None and LON is not None:
        return {"name": name, "lat": LAT, "lon": LON, "iana": HOME_IANA or "America/Los_Angeles"}
    key = "geo:" + name.lower()
    try:
        url = ("https://geocoding-api.open-meteo.com/v1/search?count=1&language=en&format=json&name="
               + urllib.parse.quote(name))
        r = http_json(url)["results"][0]
        loc = {"name": r.get("name", name), "lat": r["latitude"], "lon": r["longitude"],
               "iana": r.get("timezone", "America/Los_Angeles")}
        cache[key] = loc
        save_cache(cache)
        return loc
    except Exception as e:
        if key in cache:
            return cache[key]
        log("could not look up location (offline?) - using Seattle:", e)
        return {"name": "Seattle", "lat": 47.61, "lon": -122.33, "iana": "America/Los_Angeles"}


def fetch_weather(loc):
    url = ("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s"
           "&current=temperature_2m,weather_code,is_day&daily=temperature_2m_max,temperature_2m_min"
           "&timezone=auto&forecast_days=1" % (loc["lat"], loc["lon"]))
    j = http_json(url)
    cur, day = j["current"], j["daily"]
    return {"t": cur["temperature_2m"], "code": cur["weather_code"], "day": int(cur.get("is_day", 1)),
            "hi": day["temperature_2m_max"][0], "lo": day["temperature_2m_min"][0], "at": time.time()}


# ---------------------------------------------------------------- voice
VOICE_CACHE = os.path.join(tempfile.gettempdir(), "deskmate_voice")
os.makedirs(VOICE_CACHE, exist_ok=True)
speech_q = queue.Queue()
_warned = set()


ANGRY_RATE, ANGRY_PITCH = "+14%", "+4Hz"      # same Ana voice, just quicker and a little sharper when DeskMate is cross


def make_mp3(text, rate=None, pitch=None):
    rate, pitch = rate or VOICE_RATE, pitch or VOICE_PITCH
    key = hashlib.md5(f"{VOICE}|{rate}|{pitch}|{text}".encode()).hexdigest()
    path = os.path.join(VOICE_CACHE, key + ".mp3")
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return path
    import edge_tts
    tmp = f"{path}.{threading.get_ident()}.tmp"

    async def go():
        await edge_tts.Communicate(text, VOICE, rate=rate, pitch=pitch).save(tmp)
    asyncio.run(go())
    os.replace(tmp, path)
    return path


def play_mp3(path):
    p = path.replace("'", "''")
    ps = ("Add-Type -AssemblyName presentationCore; "
          "$p = New-Object System.Windows.Media.MediaPlayer; "
          f"$p.Open([uri]'{p}'); $p.Play(); "
          "$t = 0; while (-not $p.NaturalDuration.HasTimeSpan -and $t -lt 50) { Start-Sleep -Milliseconds 100; $t++ }; "
          "if ($p.NaturalDuration.HasTimeSpan) { Start-Sleep -Milliseconds ([int]$p.NaturalDuration.TimeSpan.TotalMilliseconds + 300) } else { Start-Sleep -Seconds 4 }; "
          "$p.Close()")
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], creationflags=0x08000000)


def speak_windows(text):
    text = text.replace('"', "").replace("'", "")
    ps = ('Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; '
          f'$s.Speak("{text}")')
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], creationflags=0x08000000)


def speech_worker():
    while True:
        item = speech_q.get()
        text, rate, pitch = item if isinstance(item, tuple) else (item, None, None)
        done = False
        if USE_NEURAL_VOICE:
            try:
                play_mp3(make_mp3(text, rate, pitch))
                done = True
            except Exception as e:
                if "neural" not in _warned:
                    log("neural voice unavailable, using the Windows voice:", e)
                    _warned.add("neural")
        if not done:
            try:
                speak_windows(text)
            except Exception as e:
                log("speech error:", e)


# ---------------------------------------------------------------- posture engine (pure logic)
HEAD_TILT_DEG = 12.0      # head tilt away from your own baseline
CAM_MOVE_FRAC = 0.14      # shoulders shifted this much of the frame, for a while = camera was moved
CAM_MOVE_SECONDS = 8.0


class PostureEngine:
    """Calibrates to the user's own posture, then reports sustained deviations.
    Feed it metrics dicts (or None when nobody is in view); it returns protocol lines."""

    def __init__(self, hold=None):
        self.hold = HOLD_SECONDS if hold is None else hold
        self.reset()

    def reset(self):
        self.base = None
        self.buf = []
        self.calib_start = None
        self.sent_pct = -10
        self.sm = None
        self.prev_raw = None
        self.bad_since = None
        self.good_since = None
        self.flagged = False
        self.last_bad_sent = -1e9
        self.away_since = None
        self.is_away = False
        self.phone_since = None
        self.last_phone = -1e9
        self.reasons = []
        self.last_seen_sent = -1e9
        self.last_low_sent = -1e9
        self.moved_since = None

    @property
    def calibrated(self):
        return self.base is not None

    def _median(self, key):
        return statistics.median(m[key] for m in self.buf)

    def _finish_calibration(self):
        hr = [m["hr"] for m in self.buf]
        med = statistics.median(hr)
        mad = statistics.median(abs(x - med) for x in hr)
        self.base = {k: self._median(k) for k in ("sw", "hr", "tilt", "off", "cx", "cy")}
        hts = [m["ht"] for m in self.buf if "ht" in m]
        self.base["ht"] = statistics.median(hts) if len(hts) >= len(self.buf) // 2 else None
        self.base["noisy"] = bool(med and mad / abs(med) > 0.15)
        self.sm = dict(self.base)

    def deviation(self, sm):
        b, why = self.base, []
        if sm["hr"] < b["hr"] * (1 - DROP_FRAC):
            why.append("slouch")
        if sm["sw"] > b["sw"] * (1 + CLOSE_FRAC):
            why.append("close")
        if abs(sm["tilt"] - b["tilt"]) > TILT_DEG:
            why.append("tilt")
        if abs(sm["off"] - b["off"]) > OFFSET_FRAC:
            why.append("lean")
        if b.get("ht") is not None and sm.get("ht") is not None and abs(sm["ht"] - b["ht"]) > HEAD_TILT_DEG:
            why.append("head")
        return why

    def update(self, m, now, phone_enabled=False):
        out = []
        # ---- nobody in view
        if m is None:
            if not self.is_away and now - self.last_low_sent >= 3.0:      # frame without a usable pose: say so, never guess
                self.last_low_sent = now
                out.append("PS:low")
            if self.away_since is None:
                self.away_since = now
            if not self.is_away and now - self.away_since >= AWAY_SECONDS:
                self.is_away = True
                self.bad_since = None
                out.append("PS:away")
            return out
        self.away_since = None
        if now - self.last_seen_sent >= 2.0:
            self.last_seen_sent = now
            out.append("PS:seen")
        if self.is_away:
            self.is_away = False
            self.bad_since = None
            self.good_since = None
            out.append("PS:back")
        # ---- calibration
        if self.base is None:
            if self.calib_start is None:
                self.calib_start = now
            self.buf.append(m)
            el = now - self.calib_start
            pct = int(min(99, el / CALIBRATION_SECONDS * 100))
            if pct >= self.sent_pct + 10:
                self.sent_pct = pct
                out.append(f"CAL:{pct}")
            if el >= CALIBRATION_SECONDS and len(self.buf) >= 8:
                self._finish_calibration()
                self.buf = []
                out.append("CAL:done")
            return out
        # ---- smoothing + motion gate
        if self.sm is None:
            self.sm = dict(m)
        for k in ("sw", "hr", "tilt", "off", "cx", "cy"):
            self.sm[k] += SMOOTHING * (m[k] - self.sm[k])
        if "ht" in m:
            self.sm["ht"] = m["ht"] if self.sm.get("ht") is None else self.sm["ht"] + SMOOTHING * (m["ht"] - self.sm["ht"])
        # camera moved: the whole upper body shifts in the frame while head-to-shoulder geometry stays the same
        shifted = abs(self.sm["cy"] - self.base["cy"]) > CAM_MOVE_FRAC or abs(self.sm["cx"] - self.base["cx"]) > CAM_MOVE_FRAC
        if shifted and abs(self.sm["hr"] - self.base["hr"]) < 0.15 * abs(self.base["hr"]) + 0.05:
            if self.moved_since is None:
                self.moved_since = now
            elif now - self.moved_since >= CAM_MOVE_SECONDS:
                self.reset()
                out.append("PS:recal")
                out.append("CAL:0")
                return out
        else:
            self.moved_since = None
        moving = False
        if self.prev_raw is not None:
            jump = max(abs(m["hr"] - self.prev_raw["hr"]), abs(m["off"] - self.prev_raw["off"]),
                       abs(m["sw"] - self.prev_raw["sw"]) / max(self.base["sw"], 1e-6))
            moving = jump > MOTION_LIMIT
        self.prev_raw = dict(m)
        # ---- posture check
        why = self.deviation(self.sm)
        self.reasons = why
        if moving:                                    # normal movement: start over, say nothing
            self.bad_since = None
            self.good_since = None
        elif why:
            self.good_since = None
            if self.bad_since is None:
                self.bad_since = now
            if now - self.bad_since >= self.hold and now - self.last_bad_sent >= REPEAT_SECONDS:
                self.last_bad_sent = now
                self.flagged = True
                out.append("PS:bad")
        else:
            if self.good_since is None:
                self.good_since = now
            if now - self.good_since >= GOOD_RECOVER_SECONDS:
                self.bad_since = None
                if self.flagged:
                    self.flagged = False
                    out.append("PS:ok")
        # ---- experimental phone-use guess (off by default, set on the robot)
        if phone_enabled and "wd" in m:
            looking_down = self.sm["hr"] < self.base["hr"] * 0.95
            if m["wd"] < 0.9 and looking_down:
                if self.phone_since is None:
                    self.phone_since = now
                if now - self.phone_since >= 25 and now - self.last_phone >= 600:
                    self.last_phone = now
                    out.append("PH:1")
            else:
                self.phone_since = None
        return out


# ---------------------------------------------------------------- camera backends
class MPBackend:
    """MediaPipe Pose Landmarker (accurate shoulders + nose)."""
    name = "mediapipe"

    def __init__(self):
        import mediapipe as mp
        from mediapipe.tasks import python as mpp
        from mediapipe.tasks.python import vision
        if not os.path.exists(MODEL_PATH):
            log("downloading the pose model (one time, ~6 MB)...")
            urllib.request.urlretrieve(MODEL_URL, MODEL_PATH + ".part")
            os.replace(MODEL_PATH + ".part", MODEL_PATH)
        self.mp = mp
        opts = vision.PoseLandmarkerOptions(
            base_options=mpp.BaseOptions(model_asset_path=MODEL_PATH),
            running_mode=vision.RunningMode.VIDEO, num_poses=1)
        self.lm = vision.PoseLandmarker.create_from_options(opts)
        self.t0 = time.time()
        self.last_ts = -1

    def process(self, frame, cv2):
        h, w = frame.shape[:2]
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        ts = max(self.last_ts + 1, int((time.time() - self.t0) * 1000))
        self.last_ts = ts
        res = self.lm.detect_for_video(self.mp.Image(image_format=self.mp.ImageFormat.SRGB, data=rgb), ts)
        if not res.pose_landmarks:
            return None
        L = res.pose_landmarks[0]
        return landmarks_to_metrics(L, w, h)

    def close(self):
        try:
            self.lm.close()
        except Exception:
            pass


def landmarks_to_metrics(L, w, h):
    """Shoulder-width-normalised metrics from 33 pose landmarks (pixel space)."""
    def pt(i):
        return L[i].x * w, L[i].y * h, getattr(L[i], "visibility", 1.0) or 0.0
    nose, ls, rs = pt(0), pt(11), pt(12)
    if min(nose[2], ls[2], rs[2]) < 0.5:
        return None
    sw_px = math.hypot(ls[0] - rs[0], ls[1] - rs[1])
    if sw_px < 0.06 * w:
        return None
    mx, my = (ls[0] + rs[0]) / 2, (ls[1] + rs[1]) / 2
    left_, right_ = sorted((ls, rs), key=lambda q: q[0])       # left/right as seen in the image (avoids +-180 wrap)
    m = {"cx": mx / w, "cy": my / h, "sw": sw_px / w,
         "hr": (my - nose[1]) / sw_px,
         "tilt": math.degrees(math.atan2(right_[1] - left_[1], right_[0] - left_[0])),
         "off": (nose[0] - mx) / sw_px}
    le, re_ = pt(7), pt(8)                                      # ears: head tilt independent of the shoulders
    if min(le[2], re_[2]) > 0.5:
        a, b = sorted((le, re_), key=lambda q: q[0])
        m["ht"] = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    wr = [pt(15), pt(16)]
    vis = [p for p in wr if p[2] > 0.5]
    if vis:
        m["wd"] = min(math.hypot(p[0] - nose[0], p[1] - nose[1]) for p in vis) / sw_px
    return m


class HaarBackend:
    """Fallback: face box only (less precise: no shoulders)."""
    name = "haar"

    def __init__(self):
        import cv2
        if not hasattr(cv2, "CascadeClassifier"):
            raise RuntimeError("this OpenCV build has no CascadeClassifier")
        self.c = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        if self.c.empty():
            raise RuntimeError("could not load the face model")

    def process(self, frame, cv2):
        h, w = frame.shape[:2]
        g = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.c.detectMultiScale(g, 1.2, 5, minSize=(int(w * 0.1), int(w * 0.1)))
        if len(faces) == 0:
            return None
        x, y, fw, fh = max(faces, key=lambda f: f[2] * f[3])
        cx, cy = x + fw / 2, y + fh / 2
        return {"cx": cx / w, "cy": cy / h, "sw": fw / w, "hr": (h - cy) / fw, "tilt": 0.0, "off": (cx - w / 2) / fw}

    def close(self):
        pass


class Camera:
    """Owns the webcam.  Starts only on request; releases it the moment it stops."""

    def __init__(self, link):
        self.link = link
        self.thread = None
        self.stop_evt = threading.Event()
        self.recal_evt = threading.Event()
        self.phone_enabled = False

    @property
    def running(self):
        return self.thread is not None and self.thread.is_alive()

    def start(self):
        if self.running:
            return
        self.stop_evt.clear()
        self.recal_evt.clear()
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def stop(self):
        if not self.running:
            return
        self.stop_evt.set()
        self.thread.join(timeout=4)

    def recalibrate(self):
        self.recal_evt.set()

    def _run(self):
        link = self.link
        try:
            import cv2
        except Exception as e:
            log("camera: OpenCV missing:", e)
            link.send("CAM:error")
            return
        cap = None
        backend = None
        try:
            api = getattr(cv2, "CAP_DSHOW", 0) if os.name == "nt" else 0
            cap = cv2.VideoCapture(CAMERA_INDEX, api)
            if not cap.isOpened():
                link.send("CAM:nocam")
                log("camera: no camera found")
                return
            # first frames must actually arrive (Windows privacy block gives an open but empty camera)
            t_end, got = time.time() + 4, False
            while time.time() < t_end and not self.stop_evt.is_set():
                ok, fr = cap.read()
                if ok and fr is not None and fr.size and fr.max() > 0:
                    got = True
                    break
                time.sleep(0.1)
            if self.stop_evt.is_set():
                return
            if not got:
                link.send("CAM:denied")
                log("camera: no image - is camera access allowed in Windows Settings > Privacy > Camera?")
                return
            for factory in (MPBackend, HaarBackend):
                try:
                    backend = factory()
                    break
                except Exception as e:
                    log(f"camera: {factory.__name__} unavailable ({e})")
            if backend is None:
                link.send("CAM:error")
                log("camera: no posture detector available - the robot keeps working on timers only")
                return
            log("camera on (local only) -", backend.name)
            link.send("CAM:on")
            engine = PostureEngine()
            fails, period, last = 0, 1.0 / FPS, 0.0
            while not self.stop_evt.is_set():
                if self.recal_evt.is_set():
                    self.recal_evt.clear()
                    engine.reset()
                    link.send("CAL:0")
                dt = time.time() - last
                if dt < period:
                    time.sleep(period - dt)
                last = time.time()
                ok, frame = cap.read()
                if not ok or frame is None:
                    fails += 1
                    if fails > 30:
                        link.send("CAM:error")
                        log("camera: lost the camera")
                        break
                    continue
                fails = 0
                try:
                    m = backend.process(frame, cv2)
                except Exception as e:
                    log("detector error:", e)
                    m = None
                for line in engine.update(m, time.time(), self.phone_enabled):
                    link.send(line)
                    if line.startswith(("PS:", "CAL:done")):
                        log("posture ->", line, engine.reasons if line == "PS:bad" else "")
                if SHOW_PREVIEW:
                    cv2.putText(frame, "DeskMate - local only", (10, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    cv2.imshow("DeskMate camera", frame)
                    cv2.waitKey(1)
        finally:
            try:
                if backend:
                    backend.close()
            except Exception:
                pass
            if cap is not None:
                cap.release()                      # camera light goes off right here
            if SHOW_PREVIEW:
                try:
                    cv2.destroyAllWindows()
                except Exception:
                    pass
            link.send("CAM:off")
            log("camera released")


# ---------------------------------------------------------------- serial link
class Link:
    def __init__(self, port, handler):
        self.port, self.handler = port, handler
        self.ser = None
        self.lock = threading.Lock()
        self.connected = False
        self.last_rx = 0.0
        self.on_connect = lambda: None
        self.on_disconnect = lambda: None

    def _find_port(self):
        if self.port.upper() != "AUTO":
            return self.port
        for p in serial.tools.list_ports.comports():
            if p.vid == 0x303A:                 # Espressif USB
                return p.device
        return None

    def send(self, line):
        with self.lock:
            if not self.ser:
                return False
            try:
                self.ser.write((line + "\n").encode())
                return True
            except Exception:
                self._drop()
                return False

    def _drop(self):
        if self.ser:
            try:
                self.ser.close()
            except Exception:
                pass
        self.ser = None
        if self.connected:
            self.connected = False
            log("robot disconnected - will keep trying")
            threading.Thread(target=self.on_disconnect, daemon=True).start()

    def run(self):
        buf = b""
        while True:
            if not self.ser:
                name = self._find_port()
                try:
                    if not name:
                        raise OSError("robot not found")
                    s = serial.Serial(name, 115200, timeout=0.2)
                    try:
                        s.dtr = s.rts = False     # don't let opening the port reset the ESP32
                    except Exception:
                        pass
                    with self.lock:
                        self.ser = s
                    self.connected = True
                    self.last_rx = time.time()
                    log("robot connected on", name)
                    time.sleep(1.5)
                    self.send("HELLO")
                    self.on_connect()
                except Exception as e:
                    if not getattr(self, "_warn", 0) or time.time() - self._warn > 30:
                        log("waiting for the robot on", self.port, "-", e)
                        self._warn = time.time()
                    time.sleep(2)
                    continue
            try:
                data = self.ser.read(256)
            except Exception:
                with self.lock:
                    self._drop()
                continue
            if data:
                buf += data
                while b"\n" in buf:
                    ln, buf = buf.split(b"\n", 1)
                    s = ln.decode("utf-8", "ignore").strip()
                    if s:
                        self.last_rx = time.time()
                        try:
                            self.handler(s)
                        except Exception as e:
                            log("handler error:", e)


# ---------------------------------------------------------------- the app
# ---------------------------------------------------------------- music (Windows media session)
def clean_text(t, n):
    """ASCII-only, no separators, short: the robot's font is ASCII and the serial line is plain text."""
    import unicodedata
    t = (t or "").replace("\u2013", "-").replace("\u2014", "-").replace("\u2018", "'").replace("\u2019", "'")
    t = unicodedata.normalize("NFKD", t).encode("ascii", "ignore").decode()
    t = "".join(c for c in t if c.isprintable() and c not in "|\\").strip()
    return " ".join(t.split())[:n]


class WinMediaBackend:
    """Reads and controls the current Windows media session (what the volume flyout shows).
    Needs:  pip install winsdk   (or, on Python 3.13+:  pip install winrt-runtime winrt-Windows.Media.Control
        winrt-Windows.Foundation winrt-Windows.Foundation.Collections).    It never starts a player; with no session it reports 'none'."""
    name = "windows-media-session"

    def __init__(self):
        try:
            from winsdk.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as M
        except ImportError:                                  # newer Python versions: the 'winrt' packages instead of 'winsdk'
            from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager as M
        self.M = M

    async def _pick(self):
        mgr = await self.M.request_async()
        sessions = list(mgr.get_sessions())
        if MEDIA_PREFER_SPOTIFY:
            for s in sessions:
                if "spotify" in (s.source_app_user_model_id or "").lower():
                    return s
        return mgr.get_current_session()

    async def sessions(self):
        mgr = await self.M.request_async()
        return [s.source_app_user_model_id for s in mgr.get_sessions()]

    async def _status(self):
        s = await self._pick()
        if s is None:
            return "none", "", ""
        st = int(s.get_playback_info().playback_status)          # 4 = playing, 5 = paused
        props = await s.try_get_media_properties_async()
        return ("playing" if st == 4 else "paused"), props.title or "", props.artist or ""

    async def _cmd(self, c):
        s = await self._pick()
        if s is None:
            return False
        fn = {"toggle": s.try_toggle_play_pause_async, "play": s.try_play_async, "pause": s.try_pause_async,
              "next": s.try_skip_next_async, "prev": s.try_skip_previous_async}.get(c)
        return bool(fn and await fn())

    def status(self):
        return asyncio.run(self._status())

    def command(self, c):
        return asyncio.run(self._cmd(c))


class SpotifyWindowBackend:
    """No install needed (Windows only). The Spotify desktop app puts "Artist - Song" in its window title while playing and
    "Spotify Free/Premium" while paused. Controls use the global media keys, but ONLY when Spotify is already running,
    so nothing is ever started."""
    name = "spotify-window"
    VK = {"toggle": 0xB3, "play": 0xB3, "pause": 0xB3, "next": 0xB0, "prev": 0xB1}
    IGNORE = ("default ime", "msctfime", "gdi+", "mediaplayer", "dwm", "system tray", "chrome_")

    def __init__(self):
        if sys.platform != "win32":
            raise ImportError("Windows only")
        self.last = ("", "")

    def _titles(self):
        import ctypes
        from ctypes import wintypes
        u, k = ctypes.windll.user32, ctypes.windll.kernel32
        k.OpenProcess.restype = wintypes.HANDLE
        out = []
        proc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def cb(hwnd, _):
            n = u.GetWindowTextLengthW(hwnd)
            if n > 0:
                pid = wintypes.DWORD()
                u.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                h = k.OpenProcess(0x1000, False, pid.value)      # PROCESS_QUERY_LIMITED_INFORMATION
                if h:
                    buf, sz = ctypes.create_unicode_buffer(520), wintypes.DWORD(520)
                    if k.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(sz)) and buf.value.lower().endswith("spotify.exe"):
                        t = ctypes.create_unicode_buffer(n + 1)
                        u.GetWindowTextW(hwnd, t, n + 1)
                        out.append(t.value)
                    k.CloseHandle(h)
            return True

        u.EnumWindows(proc(cb), 0)
        return out

    def status(self):
        titles = [t.strip() for t in self._titles() if t.strip() and not t.lower().startswith(self.IGNORE)]
        for t in titles:
            if " - " in t and not t.lower().startswith("spotify"):
                artist, song = t.split(" - ", 1)
                self.last = (song, artist)
                return "playing", song, artist
        if any(t.lower().startswith("spotify") for t in titles):
            return "paused", self.last[0], self.last[1]
        return "none", "", ""

    def command(self, c):
        vk = self.VK.get(c)
        if not vk or self.status()[0] == "none":
            return False
        import ctypes
        ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
        ctypes.windll.user32.keybd_event(vk, 0, 2, 0)
        return True


class ChainBackend:
    """Tries the media session first, then the Spotify window. First one that sees a player wins."""
    def __init__(self, backends):
        self.backends = backends
        self.name = " + ".join(b.name for b in backends)

    def status(self):
        err = None
        for b in self.backends:
            try:
                st = b.status()
                if st[0] != "none":
                    return st
            except Exception as e:
                err = e
        if err and len(self.backends) == 1:
            raise err
        return "none", "", ""

    def command(self, c):
        for b in self.backends:
            try:
                if b.status()[0] != "none":
                    return b.command(c)
            except Exception:
                continue
        return False


class MediaKeysBackend:
    """Fallback without 'winsdk': global media keys. Cannot see what is playing."""
    name = "media-keys"
    VK = {"toggle": 0xB3, "next": 0xB0, "prev": 0xB1, "play": 0xB3, "pause": 0xB3}

    def status(self):
        return "paused", "", ""

    def command(self, c):
        import ctypes
        vk = self.VK.get(c)
        if not vk:
            return False
        ctypes.windll.user32.keybd_event(vk, 0, 0, 0)
        ctypes.windll.user32.keybd_event(vk, 0, 2, 0)
        return True


class MediaBridge:
    def __init__(self, backend=None):
        self.backend, self.warned = backend, False
        if self.backend is None:
            found = []
            try:
                found.append(WinMediaBackend())
            except Exception as e:
                log("music: media-session control not available (", e, ")  -> optional:  pip install winsdk")
            try:
                found.append(SpotifyWindowBackend())
            except Exception as e:
                log("music: Spotify window reader not available (", e, ")")
            if found:
                self.backend = ChainBackend(found)
            elif MEDIA_KEYS_FALLBACK and sys.platform == "win32":
                self.backend = MediaKeysBackend()

    def status(self):
        if self.backend is None:
            return "setup", "", ""                          # tells the robot to show how to fix it instead of "nothing playing"
        try:
            st, title, artist = self.backend.status()
            return st, clean_text(title, 28), clean_text(artist, 22)
        except Exception as e:
            if not self.warned:
                self.warned = True
                log("music: could not read the media session:", e)
            return "none", "", ""

    def command(self, c):
        if self.backend is None or c not in ("toggle", "play", "pause", "next", "prev"):
            return False
        try:
            return bool(self.backend.command(c))
        except Exception as e:
            log("music: command failed:", e)
            return False

    @staticmethod
    def lines(state, title, artist):
        out = [f"MUS:{state}"]
        if state not in ("none", "setup"):
            out.append(f"MT:{title}|{artist}")
        return out


class App:
    def __init__(self, port, city):
        self.cache = load_cache()
        self.loc = resolve_location(city, self.cache)
        self.tz = posix_for(self.loc["iana"])
        self.sound = True
        self.mode = "home"
        self.wx = self.cache.get("wx")
        self.link = Link(port, self.on_line)
        self.cam = Camera(self.link)
        self.media = MediaBridge()
        self.media_wake = threading.Event()
        self.media_last = None
        self.media_sent = 0.0
        self.link.on_connect = self.push_state
        self.link.on_disconnect = self.cam.stop        # robot gone -> camera off
        log(f"location: {self.loc['name']} ({self.loc['iana']})  TZ rule: {self.tz}")

    # ---- host -> robot
    def push_state(self):
        L = self.link
        L.send(f"EPOCH:{int(time.time())}")
        L.send(f"TZ:{self.tz}|{self.loc['name'].upper()[:12]}")
        L.send(f"LOC:{self.loc['name'][:20]}")
        self.push_weather()

    def push_weather(self):
        w = self.wx
        if w and time.time() - w["at"] < 3 * 3600:
            self.link.send("W:%.1f,%d,%d,%.1f,%.1f" % (w["t"], w["code"], w["day"], w["hi"], w["lo"]))
        else:
            self.link.send("W:--")

    # ---- robot -> host
    def on_line(self, s):
        if not s.startswith("EVT:"):
            return
        body = s[4:]
        key, _, val = body.partition(":")
        if key == "hb":
            return
        if key in ("hello", "need"):
            self.push_state()
        elif key == "say":
            if self.sound:
                log("say:", val)
                speech_q.put(val)
        elif key == "sayx":                                   # "angry|text": same voice, faster and sharper
            mood, _, text = val.partition("|")
            if self.sound and text:
                log("say (", mood, "):", text)
                speech_q.put((text, ANGRY_RATE, ANGRY_PITCH) if mood == "angry" else text)
        elif key == "sound":
            self.sound = val.strip() != "0"
        elif key == "phone":
            self.cam.phone_enabled = val.strip() == "1"
        elif key == "mode":
            self.mode = val
            if val != "work":
                self.cam.stop()
            if val == "music":
                self.media_last = None
                self.media_wake.set()
            log("mode ->", val)
        elif key == "media":
            if self.mode == "music" or val == "status":
                threading.Thread(target=self.media_cmd, args=(val.strip(),), daemon=True).start()
        elif key == "cam":
            if val == "on" and self.mode == "work":
                self.cam.start()
            elif val == "off":
                self.cam.stop()
            elif val == "recal":
                self.cam.recalibrate()
        elif key in ("ack", "skip", "snooze", "missed", "coffee", "focus_start", "focus_done"):
            log("robot:", body)

    # ---- music
    def push_media(self, force=False):
        st = self.media.status()
        now = time.time()
        if force or st != self.media_last or now - self.media_sent > 5:     # unchanged state is repeated now and then as a heartbeat
            if st != self.media_last:
                log("music:", st[0], "-", st[1], "/", st[2])
            for ln in MediaBridge.lines(*st):
                self.link.send(ln)
            self.media_last, self.media_sent = st, now

    def media_cmd(self, c):
        if c != "status":
            ok = self.media.command(c)
            log("music:", c, "->", "ok" if ok else "no media session")
            time.sleep(0.35)                                                # let the player update before reading it back
        self.push_media(force=True)

    def media_loop(self):
        while True:
            self.media_wake.wait(2.0)
            self.media_wake.clear()
            if self.mode == "music" and self.link.connected:
                try:
                    self.push_media()
                except Exception as e:
                    log("music poll error:", e)

    # ---- background chores
    def weather_loop(self):
        ok_wait, fail_wait = 15 * 60, 60
        while True:
            wait = fail_wait
            try:
                self.wx = fetch_weather(self.loc)
                self.cache["wx"] = self.wx
                save_cache(self.cache)
                self.push_weather()
                wait = ok_wait
                log("weather: %.1f C, code %d" % (self.wx["t"], self.wx["code"]))
            except Exception as e:
                log("weather unavailable (using cache if recent):", e)
            time.sleep(wait)

    def housekeeping(self):
        n = 0
        while True:
            time.sleep(2)
            n += 1
            if n % 300 == 0 and self.link.connected:           # re-sync the clock every ~10 min
                self.link.send(f"EPOCH:{int(time.time())}")
            if self.link.connected:
                self.link.send("HB")
                if self.cam.running and time.time() - self.link.last_rx > 15:
                    log("robot silent for 15 s - releasing the camera")
                    self.cam.stop()

    def run(self):
        threading.Thread(target=speech_worker, daemon=True).start()
        threading.Thread(target=self.weather_loop, daemon=True).start()
        threading.Thread(target=self.housekeeping, daemon=True).start()
        threading.Thread(target=self.media_loop, daemon=True).start()
        try:
            self.link.run()
        except KeyboardInterrupt:
            pass
        finally:
            self.cam.stop()


def main():
    ap = argparse.ArgumentParser(description="DESKMATE companion")
    ap.add_argument("--port", default=PORT)
    ap.add_argument("--city", default=LOCATION)
    ap.add_argument("--music-test", action="store_true", help="check the music connection and exit")
    a = ap.parse_args()
    if a.music_test:
        mb = MediaBridge()
        print("backend:", mb.backend.name if mb.backend else "NONE (see the fix line above)")
        for b in (mb.backend.backends if isinstance(mb.backend, ChainBackend) else []):
            try:
                if hasattr(b, "sessions"):
                    print("  media sessions found:", asyncio.run(b.sessions()) or "none - press play in Spotify first")
                elif hasattr(b, "_titles"):
                    print("  Spotify window titles:", b._titles() or "none - is the Spotify desktop app running?")
                print("  ", b.name, "->", b.status())
            except Exception as e:
                print("  ", b.name, "error:", e)
        print("status:", mb.status())
        return
    if serial is None:
        print("pyserial is missing:  pip install pyserial")
        sys.exit(1)
    log("DESKMATE companion starting. Camera stays OFF until you start Work Mode on the robot.")
    App(a.port, a.city).run()


if __name__ == "__main__":
    main()