<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/brand/banner-dark.jpg">
    <img src="assets/brand/banner-light.jpg" alt="DeskMate: a pixel-pet desk companion clipped onto a laptop, next to two of its screens" width="100%">
  </picture>
</p>

<p align="center">
  <a href="https://github.com/Enhancer18/Deskmate/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/Enhancer18/Deskmate/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/Enhancer18/Deskmate/actions/workflows/pages.yml"><img alt="Website" src="https://github.com/Enhancer18/Deskmate/actions/workflows/pages.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="License" src="https://img.shields.io/github/license/Enhancer18/Deskmate"></a>
  <br>
  <img alt="ESP32-S3" src="https://img.shields.io/badge/ESP32--S3-XIAO-2F5D50">
  <img alt="Arduino" src="https://img.shields.io/badge/firmware-Arduino%20C%2B%2B-2F5D50">
  <img alt="Python" src="https://img.shields.io/badge/companion-Python%203.10%2B-2F5D50">
  <img alt="MediaPipe" src="https://img.shields.io/badge/vision-MediaPipe%20Pose-2F5D50">
</p>

<p align="center">
  <b>A pixel-pet desk companion that clips onto your laptop and nudges you to drink water, stretch, sit up and focus, so you never have to reach for your phone.</b>
</p>

<p align="center">
  <a href="https://enhancer18.github.io/Deskmate/"><b>Website & live simulator</b></a> ·
  <a href="#demo">Demo</a> ·
  <a href="#features">Features</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#build-your-own">Build your own</a> ·
  <a href="docs/ARCHITECTURE.md">Docs</a>
</p>

---

## Contents

1. [Demo](#demo)
2. [Why DeskMate](#why-deskmate)
3. [Features](#features)
4. [The pet](#the-pet)
5. [Posture intelligence](#posture-intelligence)
6. [How it works](#how-it-works)
7. [Hardware](#hardware)
8. [Design decisions](#design-decisions)
9. [Prototype evolution](#prototype-evolution)
10. [Build your own](#build-your-own)
11. [Testing](#testing)
12. [Privacy](#privacy)
13. [Limitations & roadmap](#limitations--roadmap)
14. [Credits](#credits)

## Demo

<table>
  <tr>
    <td width="50%"><img src="assets/photos/hero-crop.jpg" alt="The finished DeskMate clipped to the top of a laptop screen, showing a water-break reminder"></td>
    <td width="50%" align="center">
      <img src="assets/animations/device-demo.gif" alt="Real device: the pet on the home screen, then a water-break reminder" width="300"><br>
      <sub>Real device, filmed on a phone.</sub>
    </td>
  </tr>
</table>

**Demo video (2 min):** _link coming soon_ · **[Try the firmware in your browser →](https://enhancer18.github.io/Deskmate/#simulator)**

## Why DeskMate

As a grad student I lose hours at my desk and forget to drink water, stretch, or sit up straight. Phone notifications are easy to swipe away, and every time I picked up my phone to set a timer, check the time back home, or change a song, I'd end up doomscrolling.

**Why isn't this just an app?** Apps hide behind other windows. DeskMate sits at eye level on top of the screen, always on, and handles those small tasks (timers, world clock, weather, music) without a phone in your hand. A little pet looking right at you is much harder to ignore than a banner notification.

## Features

Every screen below was rendered by the **real firmware**, compiled unmodified for a desktop (see [Testing](#testing)).

<table>
  <tr>
    <td align="center"><img src="assets/screens/home-clear-day.png" width="150" alt="Home screen: clock, pet and temperature on a sunny day"><br><b>Home</b><br><sub>Clock, pet, live weather</sub></td>
    <td align="center"><img src="assets/screens/world-clock.png" width="150" alt="World clock with five cities"><br><b>World clock</b><br><sub>One swipe away</sub></td>
    <td align="center"><img src="assets/screens/modes.png" width="150" alt="Mode picker: Work, Music, Chill, Lock-In"><br><b>Modes</b><br><sub>Work · Music · Chill · Lock-In</sub></td>
    <td align="center"><img src="assets/screens/reminder-water-1-friendly.png" width="150" alt="Water break reminder with Later, Done and Skip"><br><b>Reminders</b><br><sub>Spoken and shown</sub></td>
  </tr>
  <tr>
    <td align="center"><img src="assets/screens/work-desk.png" width="150" alt="Work mode: pet typing at a desk with a session timer"><br><b>Work</b><br><sub>Session timer, coffee log</sub></td>
    <td align="center"><img src="assets/screens/lockin-menu.png" width="150" alt="Lock-In menu listing Pomodoro, Deep Work and Extended Focus"><br><b>Lock-In</b><br><sub>7 focus techniques</sub></td>
    <td align="center"><img src="assets/screens/music-playing.png" width="150" alt="Music mode showing the current track with media controls"><br><b>Music</b><br><sub>Controls your laptop player</sub></td>
    <td align="center"><img src="assets/screens/chill.png" width="150" alt="Chill mode: pet on a couch, rain in the window"><br><b>Chill</b><br><sub>Weather in the window</sub></td>
  </tr>
</table>

| | What it does |
|---|---|
| **Live weather** | The home scene follows real weather: sun, partly cloudy, overcast, fog, rain (the pet holds an umbrella), snow (it wears a scarf), and night. Useful in rooms without windows. |
| **World clock** | Seattle, Hyderabad, Bangkok, Berlin and Dallas, with day/night icons and ±1 day markers. Daylight saving is computed on the robot. |
| **Reminders** | Water, stretch, move, eye breaks (20-second guided countdown), sit too long, coffee after a cut-off hour, and posture. **Done / Later / Skip** on the touchscreen. Water reaches you in every mode. |
| **Lock-In** | Pomodoro 25/5 (long break after 4 rounds), Deep Work 50/10, Extended Focus 90/20, 52/17, Flowtime, a 5-minute Quick Start, and Custom. During focus, reminders shrink to a small banner, and leaving asks first. |
| **Music** | Shows what's playing in the laptop's media session (e.g. Spotify) with previous / play-pause / next. It never launches a player itself. |
| **Settings** | Brightness, 24-hour clock, quotes, reduce motion, reminder intervals with Demo and Everyday presets, coffee cut-off, Do Not Disturb, camera permission, sound. Saved to flash. |

## The pet

The pet is drawn cell by cell in code (no image files), so it can react to everything:

<table>
  <tr>
    <td align="center"><img src="assets/animations/home-idle.gif" width="150" alt="Pet idling: blinking and breathing"><br><sub>Blinks, breathes, hops</sub></td>
    <td align="center"><img src="assets/animations/home-rain.gif" width="150" alt="Pet holding an umbrella in the rain"><br><sub>Umbrella in the rain</sub></td>
    <td align="center"><img src="assets/animations/music-bop.gif" width="150" alt="Pet with headphones bopping to music"><br><sub>Bops to music</sub></td>
    <td align="center"><img src="assets/animations/work-typing.gif" width="150" alt="Pet typing at a desk"><br><sub>Types while you work</sub></td>
  </tr>
</table>

**Reminders with feelings.** If a reminder goes unanswered, it's asked again every 45 seconds, getting firmer each time. The voice gets a little faster and sharper on the third ask. After that the reminder counts as missed and comes back later. Tapping **Done** resets it to friendly.

<p align="center">
  <img src="assets/screens/reminder-water-1-friendly.png" width="160" alt="First ask: Water break? A few sips keep you going.">
  <img src="assets/screens/reminder-water-2-firm.png" width="160" alt="Second ask: Psst, still waiting for you.">
  <img src="assets/animations/reminder-cross.gif" width="160" alt="Third ask: Water. Now! I asked three times! with a shaking, cross pet">
  <img src="assets/screens/reminder-done-thanks.png" width="160" alt="After Done: the pet has heart eyes and says Thanks!">
</p>

Tap the pet and it hops. Touch the home screen and its eyes follow your finger.

## Posture intelligence

In **Work mode**, and only after you tap **Enable camera** on the robot, the laptop webcam checks your posture against **your own** baseline, not a generic "correct" pose.

<p align="center">
  <img src="assets/screens/work-camera-permission.png" width="150" alt="Camera permission screen">
  <img src="assets/screens/work-calibrating.png" width="150" alt="Calibration: Sit up tall, progress bar">
  <img src="assets/screens/work-calibrated.png" width="150" alt="Calibration done: All set!">
  <img src="assets/screens/work-posture-reset.png" width="150" alt="Posture reset reminder">
</p>

1. **Calibrate (10 s).** Sit the way you *want* to sit. MediaPipe Pose finds your nose, shoulders and ears. The app stores the median of each measurement, normalised by your shoulder width, so it works at any distance.
2. **Measure (5 fps).** For each frame it computes head height above the shoulders, shoulder width (leaning in), shoulder tilt, sideways lean and head tilt, then smooths them with an exponential filter.
3. **Filter time, not frames.** A deviation must last **45 s** before the robot hears about it. Sudden movement restarts the timer, **4 s** of good posture clears it, and repeat alerts are capped at one a minute. Leaving the desk for 6 s pauses checks. If the camera itself moves, calibration restarts.
4. **Tell the robot, not the cloud.** Only short words such as `PS:bad` and `PS:ok` cross the USB cable. The robot decides when to show the "Posture reset" reminder.

Details and thresholds: [docs/ARCHITECTURE.md#posture-engine](docs/ARCHITECTURE.md#posture-engine).

## How it works

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/diagrams/architecture-dark.svg">
    <img src="assets/diagrams/architecture-light.svg" width="100%" alt="DeskMate system architecture. Left: the laptop companion app in Python, with a weather service (Open-Meteo), posture intelligence (webcam, pose estimation, posture engine), media integration (Windows media session), time synchronization and neural voice synthesis. Middle: one USB serial link at 115200 baud. Laptop to DeskMate it carries W (weather), CAM (camera state), CAL (calibration), PS (posture state), MUS and MT (music state and title), and EPOCH and TZ (time sync). DeskMate to laptop it carries EVT:say (voice requests), EVT:mode, EVT:media, EVT:cam and EVT:ack. Right: the DeskMate ESP32-S3 firmware with the pixel-pet UI on a 240 by 240 canvas, the reminder and focus scheduler, and touch interaction.">
  </picture>
</p>

| | Firmware (ESP32-S3) | Companion (laptop) |
|---|---|---|
| Owns | UI and animation (20 fps), every reminder timer, focus sessions, settings, the world clock | Camera and pose, posture engine, voice, weather, music control, time sync |
| Works alone? | Yes: reminders and timers keep running. The clock and weather wait for the laptop. | Waits for the robot, reconnects automatically |
| Talks with | Newline-separated text at 115200 baud; writes never block the screen | Same; it re-syncs the clock every ~10 min and sends a heartbeat every 2 s |

- Full message reference: [docs/PROTOCOL.md](docs/PROTOCOL.md)
- Architecture, scheduling, camera lifecycle and reconnection: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

## Hardware

| | |
|---|---|
| Microcontroller | Seeed Studio XIAO ESP32-S3 (dual-core, 8 MB PSRAM in OPI mode, USB-C) |
| Display | Seeed Studio Round Display for XIAO: 1.28″ 240×240 GC9A01, capacitive touch on I²C `0x2E` |
| Enclosure | 3D-printed on a Bambu Lab P2S and X1 Carbon: bear-eared front housing, rim ring, back plate with hinged laptop clip, hinge pin, sprout topper |
| Host | Any laptop with a webcam. Voice and music control currently need Windows. |

<p align="center"><b>Exploded view:</b> <i>coming soon, rendered from the enclosure STL files</i></p>

Full parts list in [docs/BOM.md](docs/BOM.md) · pin map and assembly in [docs/HARDWARE.md](docs/HARDWARE.md) · print files in [hardware/enclosure](hardware/enclosure).

## Design decisions

| Decision | Why | Trade-off |
|---|---|---|
| **The laptop does vision and voice; the ESP32 does the UI** | Pose estimation and neural voice need far more compute than a microcontroller has, and the laptop already has a camera and speakers. | DeskMate needs the companion app for posture, voice, weather and music. |
| **Reminders live on the robot** | Timers keep running if the app crashes or the laptop sleeps, and the UI never waits on USB. | Reminder state resets when the robot reboots. |
| **Personal posture baseline, 45-second hold** | People sit differently. Comparing you to *you* and ignoring short movements cuts false alarms. | A slouch takes ~45 s to be flagged, which is intentional. |
| **Camera only in Work mode, opt-in on the device** | The permission lives on the thing you're looking at, and the camera turns off the moment you leave. | You can't get posture checks in other modes. |
| **Pixel pet, not a notification** | Emotion (friendly → cross) creates gentle accountability that banners lack. | Needs restraint: focus mode uses a small banner instead. |
| **Arduino_GFX + full-screen canvas in PSRAM** | Flicker-free redraws at 20 fps. TFT_eSPI crashed during `init()` on the newer ESP32 core. | Needs a board with PSRAM (OPI). |
| **Bitmap fonts generated from Liberation Sans** | Crisp text at small sizes, with tabular digits so timers don't jitter. | ASCII only. The laptop strips accents from song titles. |

## Prototype evolution

| Low-fi | Mid-fi | High-fi |
|---|---|---|
| <img src="assets/photos/lofi-cardboard.jpg" width="250" alt="Cardboard and tape prototype with a drawn smiling face"> | <img src="assets/photos/prints-housing.jpg" width="250" alt="Yellow PLA test prints of the bear-eared housing with the hinged clip"> | <img src="assets/photos/hero.jpg" width="250" alt="Final white enclosure with leaf sprout, clipped to a laptop"> |
| Cardboard and tape to test size and the "face on a laptop" idea. Interactions storyboarded on sticky notes. | Yellow test prints to tune the shell, the display fit (several rim-ring tolerances) and the hinged clip. | Final white print with a sprout topper, clipped over the laptop lid. |

**What changed along the way**
- **Face → pet.** The first UI concept was a pair of expressive glowing eyes. It became a Tamagotchi-style pixel pet that can *act out* each reminder (sipping water, stretching, marching, resting its eyes).
- **Display driver.** TFT_eSPI crashed during initialisation, so the display was moved to Arduino_GFX with an off-screen canvas.
- **Questions from critiques.** Class critiques kept asking *"Why isn't this just an app?"* and *"Is this a real problem?"*. The answers shaped the product: at-a-glance tools (world clock, weather, music, timers) so you don't pick up your phone, and the escalating pet for accountability.

More in [docs/DESIGN_PROCESS.md](docs/DESIGN_PROCESS.md).

<details>
<summary>Build photos</summary>

| | |
|---|---|
| <img src="assets/photos/electronics.jpg" width="380" alt="XIAO ESP32-S3 on the Round Display, seated in a yellow test housing"> | <img src="assets/photos/prints-rim-iterations.jpg" width="380" alt="Five rim-ring test prints next to two back plates"> |
| Electronics in a test housing | Rim-ring tolerance iterations |
| <img src="assets/photos/prints-backplates.jpg" width="380" alt="Two back plates with hinged laptop clips"> | <img src="assets/photos/cad-and-print.jpg" width="380" alt="Finished enclosure held next to its CAD model on screen"> |
| Back plates with hinged clips | Print vs. CAD |

</details>

## Build your own

**1 · Print the enclosure:** files and notes in [hardware/enclosure](hardware/enclosure).

**2 · Flash the firmware** (Arduino IDE 2)
1. Boards Manager: install **esp32 by Espressif Systems** (2.x and 3.x both work). Library Manager: install **GFX Library for Arduino**.
2. Open `firmware/DESKMATE/DESKMATE.ino`. Keep `dm_fonts.h` next to it.
3. **Tools → Board → XIAO_ESP32S3**, **Tools → PSRAM → OPI PSRAM**, then Upload.

**3 · Run the companion app**
```bash
cd companion
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python deskmate.py --port AUTO --city "Seattle"
```
`--port COM3` picks a port explicitly. `--music-test` checks music control and exits. Other settings (camera index, voice, posture sensitivity) are at the top of [`deskmate.py`](companion/deskmate.py).

Stuck? See [docs/TROUBLESHOOTING.md](docs/TROUBLESHOOTING.md).

## Testing

The firmware is tested **without hardware**. [`simulator/`](simulator) compiles the unmodified `DESKMATE.ino` against a small shim for the display, touch controller, serial port, flash storage and clock. One build is a native library for tests and screenshots; the other is a WebAssembly module that powers the [browser simulator](https://enhancer18.github.io/Deskmate/#simulator).

```bash
pip install -r requirements-dev.txt
make -C simulator native
pytest
```

| Suite | Checks |
|---|---|
| `tests/test_companion.py` | Posture engine: calibration, sustained slouch → one alert → recovery, short slouches ignored, away/back, deviation types, landmark maths, text cleaning, music messages, time zones |
| `tests/test_firmware_sim.py` | Real firmware: boot handshake, water reminder timing and 3-step escalation → missed, Done resets the tone, focus sessions use a banner, camera only on request in Work mode and released on exit, robot runs reminders without a laptop, world-clock DST rules matched against the IANA time zone database in ~3-hour steps across 2026 |
| CI | Runs all of the above, builds the WebAssembly simulator, and compiles the firmware for the XIAO ESP32-S3 |

More in [docs/TESTING.md](docs/TESTING.md).

## Privacy

- The camera is **off by default**. It turns on only in Work mode, after you allow it on the robot, and never while paused.
- Leave Work mode, press Pause, or unplug the robot, and the camera is released. If the robot goes silent for 15 s, the laptop releases it too.
- Frames are analysed **in memory on the laptop** and never saved or uploaded. Only short status words go to the robot.
- Network use: weather and city lookup (Open-Meteo), and the neural voice (Microsoft Edge TTS, which falls back to the offline Windows voice). The pose model is downloaded once from Google's MediaPipe storage.

Full details: [docs/PRIVACY.md](docs/PRIVACY.md).

## Limitations & roadmap

**Known limitations** (verified in code)
- Voice and music control use Windows APIs. On other systems the app runs, but those features fall back or turn off.
- Reminder timers aren't saved, so they restart when the robot reboots. Focus statistics are saved.
- World-clock cities are compiled into the firmware.
- Before the first time sync, the clock shows only `:` because the clock font contains digits and a colon only.
- The *Auto-start breaks* setting is stored but not yet used: breaks always start 10 s after a focus round ends.
- The Custom focus screen's break length isn't applied yet; Custom breaks are focus ÷ 5.
- *Do not disturb* is in the Wellness list but sits below the last reachable row, so it can't be toggled on the device yet.
- Phone-use detection is experimental and off by default.
- Posture detection is a wellness nudge, not a medical device.

**Roadmap** (not built yet)
- Eyes that follow your face as you move
- Coffee detection from the camera
- macOS voice and media support
- Editable world-clock cities
- A battery-powered, wireless version

## Credits

Designed and built by **Arpana**: concept and storyboard, UI and pixel art, firmware, companion app, enclosure CAD, 3D printing and assembly. Built for **TECHIN 511** at the University of Washington Global Innovation Exchange (GIX), Autumn 2026.

Built with [GFX Library for Arduino](https://github.com/moononournation/Arduino_GFX), [MediaPipe](https://developers.google.com/mediapipe), [OpenCV](https://opencv.org/), [edge-tts](https://github.com/rany2/edge-tts), [Open-Meteo](https://open-meteo.com/) and [pyserial](https://github.com/pyserial/pyserial). On-screen fonts are generated from Liberation Sans (SIL Open Font License 1.1).

[Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md) · Licensed under [MIT](LICENSE).
