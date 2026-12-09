# Architecture

DeskMate is split across two programs that talk over the USB-C cable:

| | Firmware: `firmware/DESKMATE/DESKMATE.ino` | Companion: `companion/deskmate.py` |
|---|---|---|
| Runs on | Seeed XIAO ESP32-S3 + Round Display | The laptop it's clipped to |
| Language | Arduino C++ (single sketch, ~1,650 lines) | Python 3.10+ (single file, ~1,070 lines) |
| Owns | Everything you see and touch: UI, pet animation, reminder and focus scheduling, settings, world clock | Everything that needs a camera, speakers or the internet: posture vision, voice, weather, music, time sync |
| Without the other | Keeps running reminders and focus timers. Shows `Weather unavailable` and no clock until synced, plus a yellow status dot if the link drops after it was up. | Waits and retries every 2 s. Never opens the camera on its own. |

```mermaid
flowchart TB
  subgraph Laptop
    direction TB
    LINK["Link · serial reader/writer, auto-reconnect"]
    APP["App · message router (on_line)"]
    CAMT["Camera thread · OpenCV capture @ 5 fps"]
    PE["PostureEngine · calibrate, filter, decide"]
    VQ["Speech worker · edge-tts → MP3 cache → playback"]
    WXL["Weather loop · Open-Meteo every 15 min"]
    MB["MediaBridge · Windows media session / Spotify"]
    HK["Housekeeping · heartbeat, clock re-sync, camera watchdog"]
    LINK --> APP
    APP --> CAMT --> PE --> LINK
    APP --> VQ
    APP --> MB --> LINK
    WXL --> LINK
    HK --> LINK
  end
  subgraph Robot["ESP32-S3"]
    direction TB
    LOOP["loop(): readSerial → handleTouch → refreshClocks → workTick / lockTick → remindTick → linkTick → render (every 50 ms)"]
  end
  LINK <-- "USB CDC · 115200 baud · text lines" --> LOOP
```

## Firmware

### Main loop

`loop()` never blocks. Each pass:

1. **`readSerial()`** collects bytes into a line buffer and hands complete lines to `handleLine()`.
2. **`handleTouch()`** polls the I²C touch controller every 12 ms and classifies gestures:
   - movement over 10 px locks an axis
   - a horizontal move over 36 px is a **swipe**
   - a press shorter than 800 ms that started and ended on the same button is a **tap**
   - buttons get 6 px of slop
3. **`refreshClocks()`** recomputes home time and the five world-clock zones once per second from the synced epoch, using POSIX TZ rules, so daylight saving is handled on the robot.
4. **`workTick()` / `lockTick()`** advance Work and Lock-In state.
5. **`remindTick()`** decides which reminder, if any, to show (see below).
6. **`linkTick()`** sends `EVT:hb` every 2 s. Every 5 s it asks for state (`EVT:need` / `EVT:hello`) while the time or weather is missing or the link looks down.
7. **`render()`** runs every 50 ms (about 20 fps). It draws the active screen to a 240×240 `Arduino_Canvas` in PSRAM, then `flush()`es it to the GC9A01 in one go, so there's no flicker.

Serial output goes through `txLine()`, which **drops** a line instead of waiting when the USB buffer is full. If the laptop app isn't reading, the touchscreen still never stalls.

### Screens

`Home ⇄ Modes ⇄ World clock` form a swipe carousel (outside Work and Lock-In). Other screens are reached by buttons: Settings (categories → lists), camera permission, calibration, Work, Work details, Lock-In menu, detail, custom and running.

### Reminder scheduling

| Type | Default interval | Allowed in |
|---|---|---|
| Water | 3 min (Demo) / 45 min (Everyday) | **every mode**, even with work paused |
| Stretch | 5 / 45 min | Home, Music, Chill, Work; Lock-In breaks |
| Move | 6 / 60 min | same as stretch |
| Eye break | 10 / 20 min | same as stretch |
| Sitting too long | 90 min | Home, Music, Chill, Work |
| Posture | on `PS:bad` | Work, camera running and calibrated |
| Phone | on `PH:1` | Work, only if enabled in Privacy settings |
| Coffee | after the cut-off hour (default 14:00) | Work |

- **Independent clocks.** Each reminder keeps its own due time from boot. Changing mode or screen never resets it, and pausing Work shifts all due times by the pause length.
- **One at a time.** Due reminders are picked in priority order (coffee, water, posture, eyes, stretch, move, sit, phone), with a 6 s gap between them.
- **Escalation.** An unanswered reminder is re-asked every 45 s. The tone goes **friendly → firm → cross** (`nag` level 0/1/2): firm speech starts with "Hey, a gentle reminder." and cross speech is sent as `EVT:sayx:angry|…`, which the laptop speaks faster and higher. After three asks it is **missed** and rescheduled for half the interval (at least 1 min).
- **Answers.**

  | Button | Effect |
  |---|---|
  | Done | Reschedules the full interval and resets the tone to friendly. |
  | Later | Snoozes for half the interval, clamped to 1–5 min. |
  | Skip | Reschedules without praise. |
  | Start (eye break) | Runs a 20 s eyes-closed countdown, then confirms out loud. |

- **Never in the way.** No full-screen reminder appears during camera permission or calibration. During a focus round it shows as a small banner that auto-snoozes after 15 s, followed by 90 s of quiet. When a focus round completes, water and move are released for the break.

```mermaid
stateDiagram-v2
  [*] --> Waiting
  Waiting --> Shown: due (and allowed in this mode)
  Shown --> Shown: 45 s, no answer (tone +1)
  Shown --> Missed: 3rd ask unanswered
  Shown --> Waiting: Done (full interval, tone reset)
  Shown --> Waiting: Later (snooze ½ interval, 1–5 min)
  Shown --> Waiting: Skip (full interval)
  Missed --> Waiting: ½ interval (≥ 1 min)
```

### Lock-In

Seven techniques live in a `TECH[]` table: Pomodoro 25/5 (4 rounds, then a 15 min long break), Deep Work 50/10, Extended Focus 90/20, 52/17, Flowtime (no timer; break = focus time ÷ 5, clamped to 5–30 min), Quick Start 5/1, and Custom (adjustable with +/−).

A finished round shows a 10 s celebration, then the break starts automatically. Pause shifts every timer. Exit asks *Keep going / End session / Back to Home*. Daily minutes, sessions and a day streak are saved to flash.

### Persistence

The ESP32 `Preferences` (NVS) store holds:
- display, wellness, focus and privacy settings
- the camera permission choice
- custom timer lengths
- today's focus statistics

Reminder due times are **not** stored and restart on reboot.

## Companion app

### Threads

| Thread | Job |
|---|---|
| `Link.run` (main) | Opens the port, reads lines, routes `EVT:` messages to `App.on_line`. |
| `speech_worker` | Plays queued phrases one at a time. |
| `weather_loop` | Fetches weather every 15 min (retries after 60 s on failure). |
| `housekeeping` | Heartbeat every 2 s, clock re-sync every ~10 min, camera watchdog. |
| `media_loop` | Polls the media session every 2 s, only in Music mode. |
| `Camera._run` | Exists only while the camera is on. |

### Connection and reconnection

- **Port.** `--port COM3`, or `--port AUTO` to pick the first port with Espressif's USB vendor ID (`0x303A`). The port opens at 115200 baud with **DTR and RTS held low**, so connecting doesn't reset the ESP32.
- **On connect.** The app waits 1.5 s, then sends `HELLO`, `EPOCH`, `TZ`, `LOC` and the cached weather.
- **On a write/read error or unplug.** The port is closed, the camera is stopped, and the app retries every 2 s (logging at most every 30 s).

```mermaid
sequenceDiagram
  participant R as Robot
  participant A as Companion
  R->>A: EVT:hello (on boot)
  A->>R: HELLO
  R->>A: EVT:sound / EVT:phone / EVT:mode / EVT:cam / EVT:need
  A->>R: EPOCH, TZ, LOC, W
  loop every 2 s
    A->>R: HB
    R->>A: EVT:hb
  end
  Note over A,R: unplugged → camera off, retry every 2 s → HELLO again
```

### Weather

1. **Find the city.** The city name is geocoded once with Open-Meteo, and the result is cached in `~/.deskmate/cache.json` so it works offline.
2. **Fetch conditions.** Current temperature, WMO weather code, day/night and today's high/low are fetched every 15 minutes and sent as `W:`.
3. **Handle stale data.** Weather older than 3 hours is sent as `W:--`, and the robot shows "Weather unavailable".

### Voice

1. **Queue.** Phrases from `EVT:say` / `EVT:sayx` go to a queue.
2. **Synthesise and cache.** Each phrase is synthesised with **edge-tts** (voice `en-US-AnaNeural`) and cached as an MP3 named by a hash of the voice, rate, pitch and text, so repeat phrases play instantly.
3. **Play.** Playback uses Windows' `MediaPlayer` through PowerShell. If the neural voice is unavailable (e.g. offline), it falls back to the built-in Windows voice.
4. **Cross tone.** Cross reminders use the same voice at +14% rate and +4 Hz pitch.

### Camera lifecycle

```mermaid
stateDiagram-v2
  [*] --> Off
  Off --> Opening: EVT:cam:on (only while mode = work)
  Opening --> Off: no camera → CAM:nocam
  Opening --> Off: frames all black for 4 s → CAM:denied (Windows privacy block)
  Opening --> Running: frames OK → CAM:on
  Running --> Running: CAL:%, CAL:done, PS:*
  Running --> Off: EVT:cam:off · mode ≠ work · Pause · unplug · robot silent 15 s
  Off --> [*]
```

- **What can turn it on.** Only the robot can: `EVT:cam:on`, accepted only when the last reported mode is `work`. The robot sends it only after **Enable camera** is tapped and while Work isn't paused.
- **What turns it off.** Release (`cap.release()`) happens in a `finally:` block, so the camera light goes off on every exit path.
- **Detectors.**
  - **MediaPipe Pose Landmarker (lite).** The model is downloaded once to `~/.deskmate/`.
  - **OpenCV Haar fallback.** Face box only, used if MediaPipe is unavailable.
- **Preview.** No preview window unless `SHOW_PREVIEW = True`.

### Posture engine

`PostureEngine` is pure logic: it takes a metrics dict per frame (or `None`) and returns protocol lines. That's why it's unit-tested without a camera.

**Metrics** (pixel landmarks, normalised by shoulder width):

| Key | Meaning |
|---|---|
| `hr` | Head height: vertical distance from the shoulder midpoint up to the nose ÷ shoulder width |
| `sw` | Shoulder width ÷ frame width (grows when you lean in) |
| `tilt` | Shoulder line angle (°) |
| `off` | Nose's sideways offset from the shoulder midpoint ÷ shoulder width |
| `ht` | Ear line angle (°), i.e. head tilt, when both ears are visible |
| `cx`, `cy` | Shoulder midpoint in the frame (to detect a moved camera) |

**Pipeline**

1. **Calibrate.** Collect at least 10 s and at least 8 frames, then store the **median** of each metric as your baseline. Progress is sent as `CAL:n`.
2. **Smooth.** Apply an exponential moving average to each metric (α = 0.25).
3. **Motion gate.** If any metric jumps by more than 0.12 between raw frames, the bad/good timers restart. Normal movement never triggers an alert.
4. **Deviation** (relative to your baseline):

   | Reason | Trigger |
   |---|---|
   | `slouch` | head height drops more than 18% |
   | `close` | shoulders look more than 18% wider |
   | `tilt` | shoulder line differs by more than 10° |
   | `lean` | sideways offset differs by more than 0.35 |
   | `head` | head tilt differs by more than 12° |

5. **Hold.** A deviation must persist for **45 s** before `PS:bad`, and `PS:bad` repeats at most every **60 s**. **4 s** of good posture sends `PS:ok` (only if an alert was raised).
6. **Presence.** No usable pose for 6 s sends `PS:away` (checks pause); `PS:back` follows when you return. Frames without a usable pose report `PS:low` at most every 3 s. The engine never guesses.
7. **Camera moved.** If the whole upper body shifts more than 14% of the frame for 8 s while the head-to-shoulder geometry is unchanged, the engine recalibrates (`PS:recal`).
8. **Phone (experimental, off by default).** A wrist near the face plus looking down for 25 s sends `PH:1`, at most once every 10 min.

All thresholds are named constants at the top of `deskmate.py`.

### Music

`MediaBridge` tries, in order:

1. **Windows media session** (`winsdk`, or the `winrt-*` packages on Python 3.13+). It reads title, artist and play state, and can toggle, skip or go back. If Spotify and another player are both active, Spotify wins.
2. **Spotify window title.** No install needed. It reads "Artist - Song" from the Spotify desktop window and sends media keys **only if Spotify is already running**.
3. Optionally, **plain media keys** (`MEDIA_KEYS_FALLBACK`, off by default, because Windows may otherwise launch a player).

**What gets sent.** Titles are converted to short ASCII for the robot's fonts. State is polled every 2 s in Music mode and re-sent every 5 s as a heartbeat. With no backend at all, the robot shows "Music not set up" with the install hint.
