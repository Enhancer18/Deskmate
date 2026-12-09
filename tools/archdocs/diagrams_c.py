"""Companion app: workers, handshake, reconnection, weather, voice, media, camera lifecycle."""
from ds import SVG


def companion_workers(t):
    s = SVG(960, 430, t, "Companion worker threads",
            "Always running: Link.run on the main thread, speech_worker, weather_loop (15 min, retry 60 s), housekeeping (2 s heartbeat, "
            "clock re-sync about every 10 minutes, 15 s camera watchdog) and media_loop (wakes every 2 s, acts only in Music mode). "
            "Conditional: Camera._run exists only while the camera is on (5 fps), and short media_cmd threads run one music command each.")
    s.header("Worker threads", "Started once in App.run(); the camera thread is created on demand.")
    s.text(28, 110, "Always running", 13, "sage", 700)
    rows = [("Link.run", "main thread", "open port · read lines · route EVT:* · reconnect", "retry 2 s"),
            ("speech_worker", "daemon", "play queued phrases one at a time", "on demand"),
            ("weather_loop", "daemon", "fetch weather · cache · send W:", "15 min · retry 60 s"),
            ("housekeeping", "daemon", "HB · EPOCH re-sync · camera watchdog", "2 s · ~10 min · 15 s"),
            ("media_loop", "daemon", "poll media session, only in Music mode", "wakes every 2 s")]
    for i, (n, kind, job, tm) in enumerate(rows):
        y = 122 + i * 44
        s.rect(28, y, 904, 38, fill="lap", stroke="lap_line", r=10)
        s.circle(46, y + 19, 5, fill="sage")
        s.text(62, y + 24, n, 13.5, "text", 600, mono=True)
        s.text(212, y + 24, kind, 12, "text2")
        s.text(312, y + 24, job, 13, "text2")
        s.chip(932 - 14 - (len(tm) * 11 * 0.61 + 16), y + 9, tm, "sage", h=20, fs=11)
    s.text(28, 360, "Conditional", 13, "amber", 700)
    for i, (n, job, tm) in enumerate([("Camera._run", "created by EVT:cam:on in Work mode; ends on stop or error", "5 fps"),
                                      ("media_cmd", "one short thread per EVT:media command", "once")]):
        x = 28 + i * 458
        s.rect(x, 372, 446, 42, fill="amber_soft", stroke="amber", r=10, dash="5 4")
        s.text(x + 14, 391, n, 13.5, "text", 600, mono=True)
        s.text(x + 14, 407, job, 11.5, "text2")
        s.chip(x + 446 - 14 - (len(tm) * 11 * 0.61 + 16), 382, tm, "amber", h=20, fs=11)
    return s.done()


def _seq(t, title, desc, sub, msgs, h, notes=()):
    s = SVG(960, h, t, title, desc)
    s.header(title, sub)
    LX, RX = 150, 810
    for x, name, col, file in [(LX, "DeskMate firmware", "lav", "DESKMATE.ino"), (RX, "Python companion", "sage", "deskmate.py")]:
        s.rect(x - 110, 92, 220, 52, fill="dev" if col == "lav" else "lap", stroke=col, r=12, sw=1.5)
        s.text(x, 114, name, 14.5, "text", 600, anchor="middle")
        s.text(x, 133, file, 11.5, "text2", 500, mono=True, anchor="middle")
        s.line(x, 144, x, h - 24, col, 1.5, dash="4 6", opacity=0.7)
    y = 172
    for m in msgs:
        kind = m[0]
        if kind == "sec":
            s.rect(LX - 120, y - 14, RX - LX + 240, 24, fill="surface", stroke=None, r=8)
            s.text(LX - 108, y + 3, m[1], 11.5, "text2", 700)
            y += 30
            continue
        if kind == "note":
            side, text, col = m[1], m[2], m[3] if len(m) > 3 else "text2"
            x = LX + 14 if side == "L" else RX - 14
            s.text(x, y + 4, text, 12, col, 500, anchor="start" if side == "L" else "end", italic=True)
            y += 30
            continue
        direction, label, col = m[0], m[1], m[2]
        a, b = (LX + 4, RX - 6) if direction == ">" else (RX - 4, LX + 6)
        s.line(a, y, b, y, col, 2, arrow=col)
        s.text((LX + RX) / 2, y - 7, label, 12.5, col, 600, mono=True, anchor="middle")
        y += 34
    for n in notes:
        pass
    return s.done()


def serial_handshake(t):
    msgs = [("sec", "BOOT AND CONNECT"),
            (">", "EVT:hello", "lav"),
            ("note", "R", "opens the port with DTR/RTS low, waits 1.5 s"),
            ("<", "HELLO", "sage"),
            ("<", "EPOCH · TZ · LOC · W", "sage"),
            (">", "EVT:sound · EVT:phone · EVT:mode · EVT:cam", "lav"),
            (">", "EVT:need", "lav"),
            ("<", "EPOCH · TZ · LOC · W  (state pushed again)", "sage"),
            ("sec", "STEADY STATE"),
            ("<", "HB  (every 2 s)", "gray"),
            (">", "EVT:hb  (every 2 s)", "gray"),
            ("note", "L", "EVT:need every 5 s while time or weather is missing"),
            ("<", "EPOCH  (re-sync about every 10 min)", "sage")]
    return _seq(t, "Serial handshake",
                "Sequence: the firmware sends EVT:hello on boot; the companion opens the port, waits 1.5 s and sends HELLO, then EPOCH, TZ, LOC and W. "
                "On HELLO the firmware reports EVT:sound, EVT:phone, EVT:mode and EVT:cam and asks EVT:need, so the companion pushes state again. "
                "Then both sides send heartbeats every 2 s; the firmware repeats EVT:need every 5 s while time or weather is missing; EPOCH is re-sent about every 10 minutes.",
                "Exact identifiers from both programs, in the order they are sent.", msgs, 620)


def reconnection(t):
    msgs = [("sec", "CABLE UNPLUGGED"),
            ("note", "R", "read/write error → port closed, connected = False"),
            ("note", "R", "on_disconnect → camera stopped (camera light off)", "amber"),
            ("note", "R", "retry every 2 s · logs at most every 30 s"),
            ("note", "L", "timers keep running · after 20 s: yellow status dot", "amber"),
            ("note", "L", "EVT:hello every 5 s (nobody reading: dropped, never blocks)"),
            ("sec", "CABLE BACK"),
            ("note", "R", "port found → opened, waits 1.5 s"),
            ("<", "HELLO · EPOCH · TZ · LOC · W", "sage"),
            (">", "EVT:sound · EVT:phone · EVT:mode · EVT:cam · EVT:need", "lav"),
            ("note", "R", "camera only restarts if the robot asks (EVT:cam:on in Work)", "sage"),
            ("sec", "ROBOT SILENT, CABLE STILL IN"),
            ("note", "R", "no line for 15 s while the camera is on → camera released", "amber")]
    return _seq(t, "Connection loss and recovery",
                "When the cable is unplugged the companion closes the port, stops the camera and retries every 2 seconds; the robot keeps its timers, "
                "shows a yellow dot after 20 seconds and keeps sending EVT:hello every 5 seconds. When the cable returns the companion opens the port, "
                "waits 1.5 s and sends HELLO with the full state; the robot replies with its settings, mode and camera request. If the robot is silent "
                "for 15 s while the camera is on, the companion releases the camera.",
                "What each side does when the link drops and comes back.", msgs, 620)


def _pipeline(s, y, steps, col, w=None, gap=18, h=96):
    n = len(steps)
    w = w or (904 - gap * (n - 1)) / n
    for i, (ic, name, lines) in enumerate(steps):
        x = 28 + i * (w + gap)
        s.rect(x, y, w, h, fill="surface", stroke="line", r=12)
        if ic:
            s.icon(ic, x + 12, y + 12, col, 20)
        s.text(x + (40 if ic else 12), y + 28, name, 13.5, "text", 600)
        for k, ln in enumerate(lines):
            s.text(x + 12, y + 52 + k * 17, ln, 11.5, "text2", mono=ln.startswith(("W:", "~/", "%", "EVT")))
        if i < n - 1:
            s.line(x + w + 3, y + h / 2, x + w + gap - 3, y + h / 2, col, 1.8, arrow=col)
    return w


def weather_pipeline(t):
    s = SVG(960, 330, t, "Weather pipeline",
            "City name is geocoded with Open-Meteo on each start (falling back to the cached result, then Seattle), weather is fetched every 15 minutes "
            "(retry after 60 s), cached in ~/.deskmate/cache.json and sent as W:temp,code,is_day,hi,lo; data older than 3 hours is sent as W:--. "
            "The robot also treats weather as stale 3 hours after it arrived.")
    s.header("Weather pipeline", "Laptop fetches; robot only draws. Network use is limited to Open-Meteo.")
    _pipeline(s, 96, [("pin", "City lookup", ["--city / LOCATION", "geocode on each start", "cache → Seattle fallback"]),
                      ("weather", "Forecast", ["temp · WMO code · is_day", "today's high / low", "every 15 min, retry 60 s"]),
                      ("file", "Cache", ["~/.deskmate/cache.json", "location + last weather", "works offline"]),
                      ("usb", "Serial", ["W:t,code,day,hi,lo", "W:-- if older than 3 h", "pushed on connect"]),
                      ("display", "Robot", ["scene: clear, partly,", "cloudy, fog, rain, snow,", "night · stale after 3 h"])], "sage")
    s.chip(28, 212, "network", "amber", fs=11.5)
    s.text(110, 227, "City lookup and forecast call api.open-meteo.com (no key). Everything else is local.", 12.5, "text2")
    s.chip(28, 246, "stale", "gray", fs=11.5)
    s.text(110, 261, "Laptop: cached weather older than 3 h is sent as W:-- → robot shows “Weather unavailable”.", 12.5, "text2")
    s.text(110, 281, "Robot: weather received over 3 h ago shows “Weather not updated”.", 12.5, "text2")
    return s.done()


def voice_pipeline(t):
    s = SVG(960, 400, t, "Voice pipeline",
            "EVT:say and EVT:sayx:angry lines are checked against the Sound setting and queued; the speech worker looks up an MP3 cached by a hash "
            "of voice, rate, pitch and text, synthesises it with edge-tts (en-US-AnaNeural) if missing, and plays it through PowerShell's MediaPlayer. "
            "If the neural voice fails it falls back to the Windows System.Speech voice. Cross reminders use rate +14% and pitch +4 Hz.")
    s.header("Voice pipeline", "Robot decides what to say; laptop decides how it sounds.")
    _pipeline(s, 96, [("usb", "Event", ["EVT:say:<text>", "EVT:sayx:angry|<text>", "ignored if sound off"]),
                      ("voice", "Queue", ["speech_q (FIFO)", "one phrase at a time", "speech_worker"]),
                      ("file", "MP3 cache", ["md5(voice|rate|", "pitch|text).mp3", "%TEMP%/deskmate_voice"]),
                      ("cloud", "Synthesis", ["edge-tts on a miss", "en-US-AnaNeural", "needs network"]),
                      ("speaker", "Playback", ["PowerShell", "MediaPlayer", "waits for the clip"])], "sage")
    s.rect(28, 212, 904, 40, fill="amber_soft", stroke="amber", r=10, dash="5 4")
    s.text(44, 237, "Fallback: neural voice unavailable (e.g. offline) → Windows System.Speech voice, warned once in the log.", 12.5, "text", 500)
    s.text(28, 284, "Tone by escalation level", 13.5, "text", 600)
    tones = [("friendly", "sage", "EVT:say", "R_SAY text", "+0% · +0 Hz"),
             ("firm", "amber", "EVT:say", "“Hey, a gentle reminder. ” + R_SAY", "+0% · +0 Hz"),
             ("cross", "red", "EVT:sayx:angry", "R_ANGRY_SAY text", "+14% · +4 Hz")]
    for i, (lvl, col, ev, txt, rp) in enumerate(tones):
        x = 28 + i * 304
        s.rect(x, 296, 292, 84, fill="surface", stroke="line", r=12)
        s.pill(x + 12, 306, lvl, col, fs=11.5, h=22)
        s.text(x + 100, 322, ev, 12, "lav", 600, mono=True)
        s.text(x + 12, 348, txt, 11.5, "text2")
        s.text(x + 12, 368, "rate / pitch " + rp, 11.5, "text2", mono=True)
    return s.done()


def media_fallback(t):
    s = SVG(960, 380, t, "Music backend fallback",
            "MediaBridge chains backends and uses the first that sees a player: 1, the Windows media session (winsdk or winrt), preferring Spotify; "
            "2, the Spotify desktop window title with media keys only if Spotify is running; 3, optional global media keys, off by default. "
            "With no backend the robot is told MUS:setup. State is polled every 2 s in Music mode and re-sent every 5 s.")
    s.header("Music backends", "ChainBackend: first backend that sees a player wins. Nothing is ever launched.")
    tiers = [("1", "Windows media session", "winsdk · or winrt-* on Python 3.13+", "reads title, artist, state · prefers Spotify", "sage", "default"),
             ("2", "Spotify window title", "no install · Windows only", "“Artist - Song” from the window · media keys only if running", "sage", "default"),
             ("3", "Global media keys", "MEDIA_KEYS_FALLBACK = False", "can't read the title · may launch a player", "gray", "off by default"),
             ("—", "Nothing available", "", "robot shows “Music not set up” (MUS:setup)", "red", "")]
    for i, (n, name, req, does, col, tag) in enumerate(tiers):
        y = 92 + i * 62
        x = 28 + i * 26
        s.rect(x, y, 904 - i * 26, 54, fill=col + "_soft", stroke=col, r=12, dash="5 4" if col == "gray" else None)
        s.text(x + 18, y + 33, n, 16, col, 700, mono=True)
        s.text(x + 48, y + 23, name, 14, "text", 600)
        s.text(x + 48, y + 42, req, 11.5, "text2", mono=bool(req))
        s.text(x + 420, y + 33, does, 12.5, "text2")
        if tag:
            s.chip(x + 904 - i * 26 - 14 - (len(tag) * 11 * 0.61 + 16), y + 16, tag, col, h=20, fs=11)
    s.text(28, 352, "Polling: every 2 s in Music mode · unchanged state re-sent every 5 s as a heartbeat · after a command, state is re-read 0.35 s later.", 12, "text2", italic=True)
    return s.done()


def camera_lifecycle(t):
    s = SVG(960, 540, t, "Camera lifecycle",
            "The robot sends EVT:cam:on only in Work mode after Enable camera is tapped and while not paused; the companion only starts the camera "
            "if the last reported mode is work. Opening can end in CAM:nocam (no camera), CAM:denied (frames stay black for 4 s) or CAM:error "
            "(no detector); otherwise CAM:on and Running. Leaving Work, Pause, EVT:cam:off, unplugging, robot silence for 15 s, or losing the "
            "camera all release it and send CAM:off.")
    s.header("Camera lifecycle", "Device-controlled, user-approved, Work-only. Every exit path releases the camera.")

    def st(x, y, w, name, sub, col, h=60, dash=None):
        s.rect(x, y, w, h, fill=col + "_soft", stroke=col, r=14, sw=1.5, dash=dash)
        s.text(x + w / 2, y + 26, name, 15, "text", 600, anchor="middle")
        s.text(x + w / 2, y + 45, sub, 11.5, "text2", mono=sub.startswith("CAM"), anchor="middle")

    # gate
    s.rect(28, 92, 260, 150, fill="dev", stroke="dev_line", r=14)
    s.icon("lock", 44, 106, "lav", 20)
    s.text(72, 122, "Gate on the robot", 14, "text", 600)
    for k, ln in enumerate(["mode == Work", "Enable camera tapped (saved)", "Work not paused", "→ EVT:cam:on"]):
        s.text(46, 150 + k * 21, ("✓ " if k < 3 else "") + ln, 12.5, "lav" if k == 3 else "text2", 600 if k == 3 else 400, mono=(k == 3))
    s.rect(28, 256, 260, 72, fill="lap", stroke="lap_line", r=14)
    s.text(44, 280, "Gate on the laptop", 14, "text", 600)
    s.text(44, 304, "start only if last EVT:mode is work", 12, "text2")
    st(330, 160, 150, "Off", "CAM:off", "gray")
    st(530, 160, 150, "Opening", "DirectShow · 4 s check", "amber")
    st(740, 160, 190, "Running", "CAM:on · 5 fps", "sage")
    s.line(288, 190, 326, 190, "lav", 1.8, arrow="lav")
    s.line(480, 190, 526, 190, "text2", 1.8, arrow="text2")
    s.line(680, 190, 736, 190, "sage", 1.8, arrow="sage")
    s.text(708, 182, "frames OK", 10.5, "sage", anchor="middle")
    st(470, 300, 130, "Unavailable", "CAM:nocam", "red", dash="5 4")
    st(616, 300, 130, "Denied", "CAM:denied", "red", dash="5 4")
    st(762, 300, 130, "No detector", "CAM:error", "red", dash="5 4")
    s.text(470, 382, "Checked in order: opens → non-black frame in 4 s → detector loads", 11, "text2", italic=True)
    for x in (535, 681, 827):
        s.line(605, 220, x, 296, "red", 1.4, arrow="red")
    s.text(500, 262, "no device", 10.5, "red", anchor="end")
    s.text(650, 270, "black 4 s", 10.5, "red")
    s.text(760, 262, "no MediaPipe / Haar", 10.5, "red")
    s.rect(330, 404, 600, 112, fill="surface", stroke="line", r=14)
    s.text(346, 428, "Shutdown paths → CAM:off, camera released in finally:", 13.5, "text", 600)
    paths = ["EVT:cam:off (Pause, Continue without camera)", "EVT:mode ≠ work", "cable unplugged (on_disconnect)",
             "robot silent 15 s (housekeeping)", "camera lost: >30 failed reads → CAM:error", "app exit"]
    for k, p in enumerate(paths):
        s.text(346 + (k % 2) * 300, 454 + (k // 2) * 20, "• " + p, 11.5, "text2")
    s.rect(28, 344, 260, 172, fill="surface", stroke="line", r=14)
    s.text(44, 368, "Where processing happens", 13.5, "text", 600)
    s.chip(44, 382, "local", "sage", fs=11.5)
    s.text(100, 397, "frames, pose, metrics,", 12, "text2")
    s.text(100, 414, "decisions (in memory)", 12, "text2")
    s.chip(44, 428, "network", "amber", fs=11.5)
    s.text(116, 443, "pose model download", 12, "text2")
    s.text(116, 460, "(first run only)", 12, "text2")
    s.text(44, 496, "No frame is stored or sent.", 12, "text", 600)
    return s.done()
