<!-- Generated from tools/archdocs/ARCHITECTURE.src.md by tools/archdocs/build.py --md. Edit the source, then rebuild. -->
<sub>[DeskMate](../README.md) › Docs › **Architecture** · Related: [Protocol](PROTOCOL.md) · [Privacy](PRIVACY.md) · [Testing](TESTING.md) · [Hardware](HARDWARE.md) · [Troubleshooting](TROUBLESHOOTING.md)</sub>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/header-dark.svg">
  <img src="../assets/diagrams/architecture/header-light.svg" width="100%" alt="Inside DeskMate. The embedded systems, computer vision and software architecture behind your little desk companion. A laptop running the companion app is connected by USB-C to the DeskMate device. Configured values: 115200 baud serial, 240 by 240 pixel display, 50 millisecond render interval, 5 frames per second camera analysis.">
</picture>

> **Configured, not measured.** Numbers on this page are values set in the source code (intervals, thresholds, baud rate). DeskMate has no published performance benchmarks yet; nothing here is a measured frame rate, latency or accuracy figure.

## Contents

1. [System overview](#system-overview)
2. [Firmware](#firmware): [main loop](#main-loop) · [rendering](#rendering-pipeline) · [screens](#screens) · [reminders](#reminder-scheduling) · [Lock-In](#lock-in) · [persistence](#persistence)
3. [Companion app](#companion-app): [threads](#threads) · [connection](#connection-and-reconnection) · [weather](#weather) · [voice](#voice) · [music](#music) · [camera](#camera-lifecycle)
4. [Posture engine](#posture-engine): [landmarks](#landmarks-and-metrics) · [pipeline](#computer-vision-pipeline) · [calibration and filtering](#calibration-and-filtering) · [deviations](#deviation-types) · [timing](#temporal-decision-logic) · [presence](#presence-and-camera-movement) · [phone heuristic](#experimental-phone-heuristic) · [testing](#testing-the-posture-engine)
5. [Documentation notes](#documentation-notes-and-known-discrepancies)

---

## System overview

DeskMate is two programs joined by one USB-C cable. The **firmware** owns everything you see and touch. The **companion app** owns everything that needs a camera, speakers or the internet.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/system-overview-dark.svg">
  <img src="../assets/diagrams/architecture/system-overview-light.svg" width="100%" alt="System overview. Left: the laptop companion with Link (serial reader and writer with auto-reconnect), the App.on_line message router, and five workers: camera worker with PostureEngine (on demand), speech worker, weather loop, media loop, housekeeping. Middle: USB serial at 115200 baud carrying W, CAM, CAL, PS, MUS, MT, EPOCH and TZ to the device and EVT:say, EVT:mode, EVT:media, EVT:cam and EVT:ack back. Right: the ESP32-S3 firmware with the non-blocking loop, pixel-pet UI, scheduler, touch and Preferences storage.">
</picture>

| | Firmware · [`firmware/DESKMATE/DESKMATE.ino`](../firmware/DESKMATE/DESKMATE.ino) | Companion · [`companion/deskmate.py`](../companion/deskmate.py) |
|---|---|---|
| Runs on | Seeed XIAO ESP32-S3 + Round Display | The laptop it's clipped to |
| Language | Arduino C++ (single sketch, ~1,650 lines) | Python 3.10+ (single file, ~1,070 lines) |
| Owns | UI, pet animation, reminder and focus scheduling, settings, world clock | Posture vision, voice, weather, music, time sync |
| Without the other | Keeps running reminders and focus timers. Shows `Weather unavailable` and no clock until synced, plus a yellow status dot if the link drops after it was up. | Waits and retries every 2 s. Never opens the camera on its own. |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/availability-dark.svg">
  <img src="../assets/diagrams/architecture/availability-light.svg" width="100%" alt="Two columns. Keeps working on DeskMate alone: on-screen water, stretch, move, eye and sit reminders; Lock-In sessions and statistics; Work timer and coffee log; touch, navigation, settings and animation; a yellow dot after 20 seconds without the laptop. Needs the companion: clock and world clock, weather, spoken reminders, posture checks and the phone heuristic, music title and controls.">
</picture>

<details>
<summary>Mermaid source (system and data flow)</summary>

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

```mermaid
flowchart LR
  subgraph L["Laptop · companion/deskmate.py"]
    direction TB
    WX["Weather service (Open-Meteo)"]
    POS["Posture intelligence (webcam → pose → engine)"]
    MED["Media integration (Windows media session)"]
    CLK["Time synchronization"]
    TTS["Voice synthesis (edge-tts)"]
  end
  subgraph R["DeskMate · firmware/DESKMATE"]
    direction TB
    UI["Pixel-pet UI · 240×240 canvas"]
    SCH["Reminder & focus scheduler"]
    TCH["Touch interaction"]
  end
  WX -- "W:" --> UI
  POS -- "CAM: · CAL:" --> UI
  POS -- "PS:" --> SCH
  MED -- "MUS: · MT:" --> UI
  CLK -- "EPOCH: · TZ:" --> UI
  SCH -- "EVT:say / EVT:sayx" --> TTS
  SCH -- "EVT:ack / skip / snooze / missed" --> L
  TCH -- "EVT:mode" --> L
  TCH -- "EVT:media" --> MED
  TCH -- "EVT:cam" --> POS
```

Keep-alive: the laptop sends `HB` and the robot sends `EVT:hb` every 2 s. `HELLO` / `EVT:hello` / `EVT:need` start a state push. Full list in [PROTOCOL.md](PROTOCOL.md).
</details>

---

## Firmware

### Main loop

`loop()` never blocks. Every step returns immediately; timing comes from `millis()` comparisons, not `delay()`.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/firmware-loop-dark.svg">
  <img src="../assets/diagrams/architecture/firmware-loop-light.svg" width="100%" alt="The seven steps of loop() in a circle: 1 readSerial, 2 handleTouch (every 12 ms), 3 refreshClocks (once per second), 4 workTick and lockTick, 5 remindTick, 6 linkTick (EVT:hb every 2 s, state request every 5 s), 7 render (every 50 ms).">
</picture>

1. **`readSerial()`** collects bytes into a 200-byte line buffer and hands complete lines to `handleLine()`.
2. **`handleTouch()`** polls the I²C touch controller every 12 ms and classifies gestures:
   - movement over 10 px locks an axis
   - a horizontal move over 36 px is a **swipe**
   - a vertical drag scrolls lists, with momentum
   - a press shorter than 800 ms that started and ended on the same button is a **tap**
   - buttons get 6 px of slop
   - a pressed button flashes for 140 ms
3. **`refreshClocks()`** recomputes home time and the five world-clock zones once per second from the synced epoch, using POSIX TZ rules, so daylight saving is handled on the robot. It also resets the daily focus counters and coffee count at local midnight.
4. **`workTick()` / `lockTick()`** advance Work and Lock-In state.
5. **`remindTick()`** decides which reminder, if any, to show (see [Reminder scheduling](#reminder-scheduling)).
6. **`linkTick()`** sends `EVT:hb` every 2 s. Every 5 s it sends `EVT:need` (link up) or `EVT:hello` (link down) while the time or weather is missing or the link looks down. The link counts as down after 20 s without any line.
7. **`render()`** runs every 50 ms (a ~20 fps target) and draws the active screen.

**Why it stays responsive without the laptop.** Serial output goes through `txLine()`, which checks `Serial.availableForWrite()` and **drops** the line instead of waiting when the USB buffer is full. If the companion isn't reading, a normal `Serial.print` would stall every frame; dropping keeps the touchscreen live.

### Rendering pipeline

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/rendering-pipeline-dark.svg">
  <img src="../assets/diagrams/architecture/rendering-pipeline-light.svg" width="100%" alt="Four boxes: UI logic (per-screen draw functions, pet drawn cell by cell) draws into Arduino_Canvas (240 by 240 RGB565, 115,200 bytes in PSRAM), which is flushed over the SPI bus (DC 4, CS 2, SCK 7, MOSI 9) to the GC9A01 1.28 inch round panel with PWM backlight on GPIO 43.">
</picture>

- **Off-screen frame.** Each frame is drawn into an `Arduino_Canvas` in PSRAM (240 × 240 × 2 bytes = 115,200 bytes), then sent to the panel with `gfx->flush()`, so the screen never shows a half-drawn frame. This is why the board must have **OPI PSRAM** enabled.
- **Pet sprite.** The pet is drawn in code, cell by cell (4 px cells, `drawPet()`), so outfits and expressions are combinations of flags rather than image files.
- **Fonts.** Text uses 1-bit bitmap fonts from `dm_fonts.h`: Liberation Sans at 11, 13 and 16 px, plus 26 and 40 px tabular digits.

### Screens

`Home ⇄ Modes ⇄ World clock` form a swipe carousel outside Work and Lock-In. Other screens are reached by taps. Music and Chill are not separate screens: they change the Home scene.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/screen-navigation-dark.svg">
  <img src="../assets/diagrams/architecture/screen-navigation-light.svg" width="100%" alt="Screen map with real firmware renders. Swipe carousel: Home, Modes, World clock, wrapping around; a chevron on Home opens Modes. The gear on Modes opens Settings, then a category list. Work row: Camera permission (only while the choice is Ask), Enable camera to Calibration, Continue to Work, camera icon to Work details; Continue without camera goes straight to Work; Recalibrate returns to Calibration. Lock-In row: menu, Details, Custom, Running, Leave dialog.">
</picture>

<details>
<summary>Screen list (from <code>enum Scr</code>)</summary>

| Screen | Reached from | Leaves to |
|---|---|---|
| `SC_HOME` | boot · Home icon · swipe | Modes (chevron or swipe) · World (swipe) |
| `SC_MODES` | chevron · swipe | Work / Music / Chill / Lock-In tiles · Settings (gear) · Home |
| `SC_WORLD` | swipe | swipe |
| `SC_SETCAT` → `SC_SETLIST` | gear on Modes or Chill | Back · swipe right |
| `SC_PERM` | Work tile while camera choice is “Ask” | Enable camera → `SC_CALIB` · Continue without → `SC_WORK` |
| `SC_CALIB` | Enable / Recalibrate | Continue or Skip → `SC_WORK` |
| `SC_WORK` → `SC_WDETAIL` | camera icon | Back · Recalibrate |
| `SC_LMENU` → `SC_LDETAIL` → `SC_LCUSTOM` | Lock-In tile | Start → `SC_LRUN` · Back |
| `SC_LRUN` | Start | Exit dialog · summary · Home |
</details>

### Reminder scheduling

Every reminder type keeps **its own clock** from boot; changing mode or screen never resets it. Pausing Work shifts all due times by the pause length.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/reminder-scheduler-dark.svg">
  <img src="../assets/diagrams/architecture/reminder-scheduler-light.svg" width="100%" alt="Bar chart of Demo versus Everyday intervals in minutes: water 3 and 45, stretch 5 and 45, move 6 and 60, eye break 10 and 20; sitting fixed at 90. Below, a 30-minute timeline with each reminder firing on its own clock.">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/reminder-priority-dark.svg">
  <img src="../assets/diagrams/architecture/reminder-priority-light.svg" width="100%" alt="Priority order: 1 coffee, 2 water, 3 posture, 4 eyes, 5 stretch, 6 move, 7 sit, 8 phone.">
</picture>

| Type | Demo / Everyday interval | Allowed in |
|---|---|---|
| Water | 3 / 45 min | **every mode**, even with Work paused |
| Stretch | 5 / 45 min | Home, Music, Chill, Work; Lock-In breaks |
| Move | 6 / 60 min | same as stretch |
| Eye break | 10 / 20 min | same as stretch |
| Sitting too long | 90 min (fixed) | Home, Music, Chill, Work |
| Posture | on `PS:bad` | Work, camera running and calibrated |
| Phone | on `PH:1` | Work, only if enabled in Privacy settings |
| Coffee | after the cut-off hour (default 14:00) | Work |

- **Presets.** Demo intervals are the factory default; *Settings → Wellness → Preset* toggles Demo ⇄ Everyday. Each interval also cycles through its own options:

  | Reminder | Options (min) |
  |---|---|
  | Water | 3, 10, 20, 30, 45, 60, 90 |
  | Stretch | 5, 15, 30, 45, 60, 90 |
  | Move | 6, 15, 30, 45, 60, 90 |
  | Eyes | 10, 15, 20, 30, 45 |

- **One at a time.** Due reminders are picked in priority order (`PRIO[]`), with a 6 s gap between overlays.
- **Where overlays appear.** Never during camera permission or calibration. In a focus round, only a small banner. Water appears on every other screen, settings included. Other reminders skip the Settings, Lock-In menu and Custom screens.

#### Escalation

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/reminder-escalation-dark.svg">
  <img src="../assets/diagrams/architecture/reminder-escalation-light.svg" width="100%" alt="Real firmware renders of a water reminder: at 0 s friendly (Water break? A few sips keep you going), at 45 s firm (Psst, still waiting for you), at 90 s cross (Water. Now! I asked three times!), and at 135 s missed (EVT:missed:water, due again in half the interval, at least 1 minute; tone stays cross until Done). Responses: Done reschedules the full interval and resets the tone; Later snoozes half the interval, clamped to 1 to 5 minutes; Skip reschedules the full interval without resetting the tone; Start on an eye break runs a 20 second countdown then completes automatically.">
</picture>

**How the tone rises.**
- An unanswered reminder is re-asked every 45 s. Each showing raises its `nag` level: 0 friendly → 1 firm → 2 cross.
- Firm speech starts with *"Hey, a gentle reminder."*
- Cross speech is sent as `EVT:sayx:angry|…`, which the laptop speaks faster and higher. The pet shakes with a pout on screen.

**After three asks** the reminder is **missed** and rescheduled for half the interval (at least 1 min).

**Only Done resets the tone.** Later, Skip and missed leave `nag` where it was, so an ignored reminder comes back cross.

#### Reminder states

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/reminder-states-dark.svg">
  <img src="../assets/diagrams/architecture/reminder-states-light.svg" width="100%" alt="State machine. Waiting moves to Due when its clock expires. Due moves to Shown normally, or to Banner during a focus round. Shown re-asks every 45 s with tone plus one and moves to Missed after the third ask. Done or Skip return to Waiting with a full interval, Done also resetting the tone; Later returns with a snooze of half the interval clamped to 1 to 5 minutes; Banner answers or a 15 s timeout return with 90 s of quiet; Missed returns after half the interval, at least 1 minute.">
</picture>

| Button | Effect | Serial |
|---|---|---|
| **Done** | reschedule full interval, tone → friendly, pet shows hearts, “Thanks!” | `EVT:ack:<type>` |
| **Later** | snooze ½ interval, clamped 1–5 min | `EVT:snooze:<type>` |
| **Skip** | reschedule full interval | `EVT:skip:<type>` |
| **Start** (eye break) | 20 s eyes-closed countdown, then Done and *“You can open your eyes now.”* | `EVT:ack:eyes` |
| *(no answer ×3)* | missed: ½ interval, ≥ 1 min | `EVT:missed:<type>` |

**Posture specifics.**
- `PS:ok` while the posture reminder is showing dismisses it ("Nice posture").
- After any posture or phone answer, posture reminders pause for 10 minutes.

**Focus rounds.**
- Water, stretch, move and eyes appear as a small banner.
- If unanswered, the banner snoozes itself after 15 s.
- Any banner outcome is followed by 90 s of quiet.
- When a round completes, water and move are released for the break.

### Lock-In

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/focus-techniques-dark.svg">
  <img src="../assets/diagrams/architecture/focus-techniques-light.svg" width="100%" alt="Proportional bars in minutes: Pomodoro 25 focus and 5 break, long break 15 after 4 rounds; Deep Work 50 and 10; Extended Focus 90 and 20; 52/17; Quick Start 5 and 1; Flowtime with no timer and a break of focus divided by 5, clamped 5 to 30; Custom focus 5 to 120 minutes in steps of 5 with a break of focus divided by 5, at least 1. Footnote: the Custom break setting is shown but not used.">
</picture>

Seven techniques live in the `TECH[]` table. `lockBreakMinutes()` decides each break:

| Technique | Focus | Break | Notes |
|---|---|---|---|
| Pomodoro | 25 | 5 | after every 4th round, a 15 min long break |
| Deep Work | 50 | 10 | |
| Extended Focus | 90 | 20 | |
| 52/17 | 52 | 17 | |
| Flowtime | open-ended | focus ÷ 5, clamped 5–30 | “Take a break” ends the round |
| Quick Start | 5 | 1 | |
| Custom | 5–120 (± 5) | focus ÷ 5, at least 1 | see [discrepancies](#documentation-notes-and-known-discrepancies) |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/focus-pomodoro-dark.svg">
  <img src="../assets/diagrams/architecture/focus-pomodoro-light.svg" width="100%" alt="Pomodoro cycle drawn to scale: four 25-minute rounds with 5-minute breaks, and a 15-minute long break after the fourth.">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/focus-lifecycle-dark.svg">
  <img src="../assets/diagrams/architecture/focus-lifecycle-light.svg" width="100%" alt="Session lifecycle. Menu and Details lead to Focus. Focus can be paused and resumed. At 0:00 a 10-second Celebration leads automatically to Break, then Break's over, which offers Start next focus (round plus one, back to Focus) or Finish (to Summary). Exit from focus or break opens the Leave dialog: Keep going returns to the timer, End session goes to Summary, Back to Home ends and leaves.">
</picture>

**Voice.** The robot speaks at each stage:

| Moment | Line |
|---|---|
| Round starts | "Focus session started. You can do this!" |
| Round complete | "Great work! Take a breather." |
| Break starts | "Break time. Stretch and drink some water." |
| Break ends | "Break over. Ready to focus again?" |

**Statistics saved to flash:**
- sessions, minutes and a day streak (`lsess`, `lmin`, `lstreak`, `sday`, `lday`)
- saved when a round completes, and when you end a session that has more than one minute of focus
- daily counters reset at local midnight

The *Show daily progress* setting adds today's minutes to the summary screen.

### Persistence

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/persistence-dark.svg">
  <img src="../assets/diagrams/architecture/persistence-light.svg" width="100%" alt="Two panels. Persistent in NVS flash under the Preferences namespace deskmate: display keys bright, quotes, h24, reduce; wellness keys water, stretch, move, eyes, cutoff, cfgv; privacy keys camPerm, sound, phone; focus keys defTech, autoB, streak, cWork, cBrk; statistics lday, lsess, lmin, lstreak, sday. Volatile in RAM and lost on reboot: reminder clocks, reminder tone, Do Not Disturb, coffee count, time and weather, mode and screen.">
</picture>

**Persistent (NVS).** `Preferences`, namespace `deskmate`, holds:
- display, wellness, focus and privacy settings
- the camera permission choice
- custom timer lengths
- today's focus statistics

**Volatile (RAM).** These are lost on reboot:
- reminder due times and tone levels
- Do Not Disturb
- the coffee count
- the synced time and weather
- the current mode and screen

A one-time migration (`cfgv`) set the demo intervals on existing devices.

---

## Companion app

### Threads

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/companion-workers-dark.svg">
  <img src="../assets/diagrams/architecture/companion-workers-light.svg" width="100%" alt="Always running: Link.run on the main thread (retry every 2 s), speech_worker (on demand), weather_loop (15 min, retry 60 s), housekeeping (2 s heartbeat, about 10 minute clock re-sync, 15 s camera watchdog), media_loop (wakes every 2 s, acts only in Music mode). Conditional: Camera._run, created by EVT:cam:on in Work mode at 5 fps; media_cmd, one short thread per music command.">
</picture>

| Thread | Kind | Job |
|---|---|---|
| `Link.run` | main thread | Opens the port, reads lines, routes `EVT:` messages to `App.on_line`, reconnects. |
| `speech_worker` | daemon, always | Plays queued phrases one at a time. |
| `weather_loop` | daemon, always | Fetches weather every 15 min (retries after 60 s on failure). |
| `housekeeping` | daemon, always | Heartbeat every 2 s, clock re-sync every ~10 min, camera watchdog. |
| `media_loop` | daemon, always | Wakes every 2 s; polls the media session only in Music mode. |
| `Camera._run` | on demand | Exists only while the camera is on. |
| `media_cmd` | on demand | One short thread per `EVT:media` command. |

### Connection and reconnection

- **Port.** `--port COM3`, or `--port AUTO` to pick the first port with Espressif's USB vendor ID (`0x303A`).
- **Opening.** 115200 baud with **DTR and RTS held low**, so connecting doesn't reset the ESP32.
- **On connect.** The app waits 1.5 s, then sends `HELLO`, `EPOCH`, `TZ`, `LOC` and the cached weather.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/serial-handshake-dark.svg">
  <img src="../assets/diagrams/architecture/serial-handshake-light.svg" width="100%" alt="Two-lane sequence between DeskMate firmware and the Python companion. Boot and connect: EVT:hello; companion opens the port with DTR and RTS low and waits 1.5 s; HELLO; EPOCH, TZ, LOC, W; robot replies EVT:sound, EVT:phone, EVT:mode, EVT:cam and EVT:need; companion pushes EPOCH, TZ, LOC, W again. Steady state: HB and EVT:hb every 2 s; EVT:need every 5 s while time or weather is missing; EPOCH re-sync about every 10 minutes.">
</picture>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/reconnection-dark.svg">
  <img src="../assets/diagrams/architecture/reconnection-light.svg" width="100%" alt="Connection loss and recovery. Cable unplugged: the companion closes the port, stops the camera, retries every 2 s and logs at most every 30 s; the robot keeps its timers, shows a yellow dot after 20 s and sends EVT:hello every 5 s, dropped because nobody reads. Cable back: port opened, 1.5 s wait, HELLO with EPOCH, TZ, LOC and W; robot replies with settings, mode, camera request and EVT:need; the camera restarts only if the robot asks. Robot silent with cable in: after 15 s with the camera on, the companion releases the camera.">
</picture>

**On a read or write error, or an unplug:**
1. The port is closed and `connected` set to `False`.
2. `on_disconnect` stops the camera.
3. The app retries every 2 s, logging at most every 30 s.

<details>
<summary>Mermaid source</summary>

```mermaid
sequenceDiagram
  participant R as Robot
  participant A as Companion
  R->>A: EVT:hello (on boot)
  A->>R: HELLO
  A->>R: EPOCH, TZ, LOC, W
  R->>A: EVT:sound / EVT:phone / EVT:mode / EVT:cam / EVT:need
  A->>R: EPOCH, TZ, LOC, W
  loop every 2 s
    A->>R: HB
    R->>A: EVT:hb
  end
  Note over A,R: unplugged → camera off, retry every 2 s → HELLO again
```
</details>

### Weather

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/weather-pipeline-dark.svg">
  <img src="../assets/diagrams/architecture/weather-pipeline-light.svg" width="100%" alt="Weather pipeline: city lookup (geocoded on each start, cached, Seattle fallback), forecast (temperature, WMO code, day or night, high and low, every 15 minutes, retry after 60 s), cache file ~/.deskmate/cache.json, serial message W:t,code,day,hi,lo or W:-- if older than 3 hours, and the robot drawing clear, partly cloudy, cloudy, fog, rain, snow and night scenes, treating data as stale after 3 hours.">
</picture>

1. **Find the city.** The city name (`--city` / `LOCATION`) is geocoded with Open-Meteo **each time the app starts**. The result is cached in `~/.deskmate/cache.json`; if the lookup fails, the cached result is used, then Seattle. `LAT`/`LON` in the settings skip the lookup.
2. **Fetch conditions.** Current temperature, WMO weather code, day/night and today's high/low are fetched every 15 minutes and sent as `W:`.
3. **Handle stale data.**
   - **Laptop:** weather older than 3 hours is sent as `W:--`, and the robot shows "Weather unavailable".
   - **Robot:** it also ages weather on its own clock; after 3 hours it shows "Weather not updated".
4. **Draw the scene.** WMO codes map to a scene class:

   | WMO code | Scene |
   |---|---|
   | ≤ 1 | clear |
   | 2 | partly cloudy |
   | 3 | cloudy |
   | 45, 48 | fog |
   | 71–77, 85, 86 | snow |
   | other ≥ 51 | rain |

   `is_day = 0` selects the night palette. The pet adds a scarf in snow and an umbrella in rain.

### Voice

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/voice-pipeline-dark.svg">
  <img src="../assets/diagrams/architecture/voice-pipeline-light.svg" width="100%" alt="Voice pipeline: EVT:say or EVT:sayx:angry, ignored if sound is off; queue; MP3 cache keyed by md5 of voice, rate, pitch and text in the temp folder; edge-tts synthesis with en-US-AnaNeural on a cache miss (needs network); PowerShell MediaPlayer playback. Fallback to the Windows System.Speech voice. Tone table: friendly and firm use EVT:say at normal rate and pitch; cross uses EVT:sayx:angry at plus 14 percent rate and plus 4 Hz pitch.">
</picture>

1. **Queue.** Phrases from `EVT:say` / `EVT:sayx` go to `speech_q`, unless the robot's *Sound & voice* setting is off (`EVT:sound:0`).
2. **Synthesise and cache.** Each phrase is synthesised with **edge-tts** (voice `en-US-AnaNeural`) and cached as `%TEMP%/deskmate_voice/<md5(voice|rate|pitch|text)>.mp3`, so repeat phrases play instantly.
3. **Play.** Playback uses Windows' `MediaPlayer` through PowerShell and waits for the clip to finish.
4. **Fall back.** If the neural voice is unavailable (e.g. offline), the app uses the built-in Windows `System.Speech` voice and logs a warning once.

**Tone by escalation level:**

| Level | Message | Text | Rate / pitch |
|---|---|---|---|
| Friendly | `EVT:say` | `R_SAY[]` | default |
| Firm | `EVT:say` | “Hey, a gentle reminder. ” + `R_SAY[]` | default |
| Cross | `EVT:sayx:angry` | `R_ANGRY_SAY[]` | +14% / +4 Hz |

### Music

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/media-fallback-dark.svg">
  <img src="../assets/diagrams/architecture/media-fallback-light.svg" width="100%" alt="Music backends in order: 1 Windows media session via winsdk or winrt, reading title, artist and state and preferring Spotify (default); 2 Spotify window title with media keys only if Spotify is running (default); 3 global media keys, off by default, cannot read the title and may launch a player; otherwise MUS:setup and the robot shows Music not set up. Polling every 2 s in Music mode, re-sent every 5 s, re-read 0.35 s after a command.">
</picture>

`MediaBridge` builds a `ChainBackend`: the first backend that sees a player wins.

1. **Windows media session** (`winsdk`, or the `winrt-*` packages on Python 3.13+). It reads title, artist and play state, and can toggle, skip or go back. If Spotify and another player are both active, Spotify wins.
2. **Spotify window title.** No install needed. It reads "Artist - Song" from the Spotify desktop window and sends media keys **only if Spotify is already running**.
3. **Plain media keys** (`MEDIA_KEYS_FALLBACK`, **off by default**). Windows may otherwise launch a player, and this backend can't read the title.

**What the robot receives:**
- Titles converted to short ASCII for its fonts (`clean_text`).
- State polled every 2 s in Music mode and re-sent every 5 s as a heartbeat.
- After a command, state re-read 0.35 s later.
- With no backend at all: `MUS:setup`, so the robot shows "Music not set up" with the install hint.

### Camera lifecycle

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/camera-lifecycle-dark.svg">
  <img src="../assets/diagrams/architecture/camera-lifecycle-light.svg" width="100%" alt="Camera lifecycle. Gate on the robot: mode Work, Enable camera tapped and saved, Work not paused, then EVT:cam:on. Gate on the laptop: start only if the last EVT:mode is work. States: Off (CAM:off), Opening (DirectShow, 4 s check), Running (CAM:on, 5 fps). Opening can fail to Unavailable (CAM:nocam), Denied (CAM:denied, frames black for 4 s) or No detector (CAM:error). Shutdown paths: EVT:cam:off, mode not work, cable unplugged, robot silent 15 s, camera lost after more than 30 failed reads, app exit. Processing is local; only the one-time pose model download uses the network.">
</picture>

- **What can turn it on.** Only the robot can: `EVT:cam:on`, accepted only when the last reported mode is `work`. The robot sends it only after **Enable camera** is tapped (the choice is saved) and while Work isn't paused.
- **Opening checks, in order:**
  1. The device opens (otherwise `CAM:nocam`).
  2. A non-black frame arrives within 4 s (otherwise `CAM:denied`, usually Windows camera privacy).
  3. A pose detector loads (otherwise `CAM:error`).
- **What turns it off.** Release (`cap.release()`) is in a `finally:` block, so `CAM:off` is sent and the camera light goes off on every exit path:
  - `EVT:cam:off` (Pause, Continue without camera)
  - mode ≠ work
  - unplug (`on_disconnect`)
  - robot silent for 15 s (`housekeeping`)
  - more than 30 failed reads (`CAM:error`)
  - app exit
- **Local vs network.** Frames, landmarks, metrics and decisions stay in memory on the laptop. The network is used only for the one-time pose model download, weather and voice synthesis (see [Privacy](PRIVACY.md)). DeskMate is **not** an offline-only application.

---

## Posture engine

`PostureEngine` is a **deterministic decision layer**, not a model. A pretrained pose-estimation model (MediaPipe Pose Landmarker, lite) finds body landmarks in each frame; everything after that is ordinary code with named constants. That split is deliberate:

| | Model inference | PostureEngine |
|---|---|---|
| What | 33 body landmarks per frame | “is this person slouching, for long enough to say so?” |
| Where | `MPBackend.process()` → `landmarks_to_metrics()` | `PostureEngine.update()` |
| Trained? | yes, pretrained by Google; not trained or fine-tuned here | no: thresholds and timers |
| Testable without a camera | no | **yes**: feed it dicts, read the output lines |

### Landmarks and metrics

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/posture-landmarks-dark.svg">
  <img src="../assets/diagrams/architecture/posture-landmarks-light.svg" width="100%" alt="An upper body seen by the webcam with landmarks nose (0), ears (7, 8), shoulders (11, 12) and the shoulder midpoint. Annotations: sw, the shoulder distance; hr, the vertical distance from the midpoint up to nose level; tilt, the shoulder-line angle against a horizontal reference; off, the sideways offset from the midpoint to the nose; ht, the ear-line angle; cx and cy, the midpoint position in the frame. Formula cards repeat the definitions.">
</picture>

`landmarks_to_metrics()` (pixel coordinates; shoulder distance = `sw_px`):

| Key | Formula | Meaning |
|---|---|---|
| `sw` | `sw_px / w` | shoulder width as a fraction of the frame (grows when you lean in) |
| `hr` | `(midpoint.y − nose.y) / sw_px` | head height above the shoulders (drops when you slouch) |
| `tilt` | `atan2(Δy, Δx)` of the shoulder line, ° | left → right in the image, avoiding ±180° wrap |
| `off` | `(nose.x − midpoint.x) / sw_px` | sideways lean |
| `ht` | `atan2(Δy, Δx)` of the ear line, ° | head tilt; only when both ears have visibility > 0.5 |
| `cx`, `cy` | `midpoint / (w, h)` | shoulder midpoint in the frame (detects a moved camera) |
| `wd` | `min(wrist–nose distance) / sw_px` | only for the phone heuristic; visible wrists only |

A frame gives **no metrics** (`None`) if the nose or either shoulder has visibility < 0.5, or if the shoulders span less than 6% of the frame width.

### Computer vision pipeline

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/posture-pipeline-dark.svg">
  <img src="../assets/diagrams/architecture/posture-pipeline-light.svg" width="100%" alt="Pipeline: webcam at 5 fps through OpenCV, then the pretrained MediaPipe Pose Landmarker (model inference, 33 points), then landmarks_to_metrics, then the deterministic PostureEngine: calibrate with a median baseline, EMA with alpha 0.25, motion gate at 0.12, compare against the baseline, persist 45 s with 4 s recovery and 60 s repeat, then serial CAL and PS messages. Presence is checked first on every frame. Specification cards: 10 s calibration, at least 8 frames, EMA alpha 0.25, motion gate 0.12, 45 s hold, 4 s recovery, 60 s repeat, 6 s away. A dashed box describes the OpenCV Haar face fallback and its limitations.">
</picture>

**Fallback: OpenCV Haar face detector.** It's used only if MediaPipe can't load. It sees a face box, not a body:
- `sw` = face width ÷ frame width
- `hr` = (frame height − face centre) ÷ face width
- `off` is measured from the frame centre
- `tilt` is always 0

With no shoulders or ears, **head tilt and the phone heuristic are unavailable**, and results are coarser.

### Calibration and filtering

| Constant | Value | Role |
|---|---|---|
| `CALIBRATION_SECONDS` | 10 s | sit the way you *want* to sit; at least 8 frames are also required |
| baseline | median of each metric | robust to a few bad frames (`CAL:n` progress in 10% steps) |
| `SMOOTHING` | 0.25 | EMA coefficient per frame |
| `MOTION_LIMIT` | 0.12 | jump that counts as normal movement and restarts the timers |
| `HOLD_SECONDS` | 45 s | a deviation must last this long before `PS:bad` |
| `GOOD_RECOVER_SECONDS` | 4 s | good posture this long clears it (`PS:ok` if an alert was raised) |
| `REPEAT_SECONDS` | 60 s | at most one `PS:bad` per minute while it continues |
| `AWAY_SECONDS` | 6 s | no pose this long → `PS:away` |
| `FPS` | 5 | frames analysed per second (target) |

Each smoothed metric $s$ follows the raw value $x$ with an exponential moving average, frame by frame:

$$s_t = s_{t-1} + \alpha\,(x_t - s_{t-1}), \qquad \alpha = 0.25$$

At 5 fps (Δt = 0.2 s) this has a time constant of $-\Delta t / \ln(1-\alpha) \approx 0.7$ s. That's enough to ignore jitter, and well below the 45 s hold.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/posture-ema-dark.svg">
  <img src="../assets/diagrams/architecture/posture-ema-light.svg" width="100%" alt="Illustrative chart with synthetic data: a noisy raw head-height signal steps from 1.0 down to 0.74 at 20 seconds; the smoothed EMA line follows without the noise and settles below the slouch threshold at 0.82 times the baseline.">
</picture>

**Motion gate.** Between raw frames the jump is `max(|Δhr|, |Δoff|, |Δsw| / base_sw)`. Above 0.12 the frame counts as normal movement: both the bad and the good timers restart, and nothing is reported.

### Deviation types

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/posture-thresholds-dark.svg">
  <img src="../assets/diagrams/architecture/posture-thresholds-light.svg" width="100%" alt="Five panels, each with a dashed baseline figure and a solid deviated figure: slouch when hr drops below base times 0.82; leaning in when sw exceeds base times 1.18; shoulder tilt when tilt differs by more than 10 degrees; sideways lean when off differs by more than 0.35; head tilt when ht differs by more than 12 degrees.">
</picture>

| Reason | Rule (smoothed vs baseline) | Constant |
|---|---|---|
| `slouch` | `hr < base.hr × (1 − 0.18)` | `DROP_FRAC` |
| `close` | `sw > base.sw × (1 + 0.18)` | `CLOSE_FRAC` |
| `tilt` | `|tilt − base.tilt| > 10°` | `TILT_DEG` |
| `lean` | `|off − base.off| > 0.35` | `OFFSET_FRAC` |
| `head` | `|ht − base.ht| > 12°` (both ears seen in calibration and now) | `HEAD_TILT_DEG` |

> These are wellness nudges tuned for a desk, relative to **your own** baseline. They are not clinically validated and are not a medical or diagnostic tool.

### Temporal decision logic

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/posture-temporal-filtering-dark.svg">
  <img src="../assets/diagrams/architecture/posture-temporal-filtering-light.svg" width="100%" alt="Illustrative timeline over 200 seconds: a 20 second deviation is cleared after 4 s of good posture without an alert; a sustained deviation from 50 s is reset by sudden movement at 70 s, restarts, and sends PS:bad at 116 s after the 45 s hold; a second PS:bad follows at 176 s, at least 60 s later; posture returns at 185 s and PS:ok is sent at 189 s after 4 s of good posture.">
</picture>

### Presence and camera movement

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/posture-presence-dark.svg">
  <img src="../assets/diagrams/architecture/posture-presence-light.svg" width="100%" alt="Presence states: Seen with PS:seen at most every 2 s; No usable pose with PS:low at most every 3 s; after 6 s Away with PS:away; when the person returns Back with PS:back, timers cleared. In Work mode, 2 minutes of PS:away counts as a break on the robot. Camera moved: when the shoulder midpoint shifts more than 0.14 of the frame in x or y while hr stays within 0.15 times the baseline plus 0.05, for 8 seconds, the engine resets and sends PS:recal and CAL:0; the robot shows Camera moved.">
</picture>

- **No pose.**
  - The engine never guesses: frames without usable landmarks report `PS:low` at most every 3 s.
  - After 6 s it's `PS:away`: checks pause and the slouch timer clears.
  - On return, `PS:back` clears both timers.
- **Calibration order.** Presence is evaluated before calibration, so calibration only collects frames where a person is visible.
- **Camera moved** (`CAM_MOVE_FRAC` 0.14, `CAM_MOVE_SECONDS` 8). If the shoulder midpoint shifts more than 14% of the frame while head-to-shoulder geometry is unchanged, the engine assumes the camera moved. It resets and recalibrates (`PS:recal`, `CAL:0`).
- **Recalibrate on demand.** *Work details → Recalibrate* sends `EVT:cam:recal`, which restarts calibration without closing the camera.

### Experimental phone heuristic

**Experimental and off by default** (*Settings → Privacy → Phone reminders*, `EVT:phone:1`). It is **not** an object detector: there is no phone model.
- **What it uses.** The same pose landmarks: a wrist closer to the nose than 0.9 shoulder widths (`wd < 0.9`) while looking down (smoothed `hr` below 95% of baseline).
- **When it fires.** If that lasts 25 s, the laptop sends `PH:1`, at most once every 10 min. The robot shows a *Phone break?* reminder only in Work mode with the setting on.

### Testing the posture engine

Because `PostureEngine.update()` takes plain dicts and returns protocol lines, it's tested with **synthetic metrics**: no camera, model or robot.

```
synthetic metrics (dict per frame) ──► PostureEngine.update(m, t) ──► ["CAL:10", …, "CAL:done", "PS:bad", "PS:ok"]
```

`tests/test_companion.py` covers:
- calibration progress and completion
- a sustained slouch → exactly one `PS:bad` → `PS:ok` after recovery
- slouches shorter than the hold are ignored
- away → back
- each deviation type
- landmark maths and rejection of low-visibility frames

See [TESTING.md](TESTING.md) for how to run them.

---

## Documentation notes and known discrepancies

Found while auditing this page against the code. Behaviour was **not** changed; each item needs a decision.

| # | Where | What the code does | Status |
|---|---|---|---|
| 1 | Lock-In · Custom | The Custom screen lets you set a break (1–30 min, saved as `cBrk`), but `lockBreakMinutes()` uses `focus ÷ 5` for Custom. Verified in the simulator: break set to 10 → a 5-minute break ran. | firmware bug |
| 2 | Settings · Wellness | The list has 7 rows but scrolls to show only 6; **Do not disturb** (row 7) can't be reached on the device. Verified in the simulator. | firmware bug |
| 3 | Settings · Focus | *Auto-start breaks* (`autoB`) is saved but not used; breaks always start 10 s after a round. | known limitation (README) |
| 4 | Lock-In · Custom | The +/− buttons render as gear icons: `iconButton(..., 0)` draws a gear and the +/− label is drawn on it in the same cream colour. | UI glitch |
| 5 | Persistence | Do Not Disturb is not saved; it turns off on reboot. | open question |
| 6 | Companion | `base["noisy"]` is computed during calibration but never used. | unused code |
| 7 | Docs | The city is geocoded on **every** start (cached only as an offline fallback); older docs said "once". | fixed in docs |
