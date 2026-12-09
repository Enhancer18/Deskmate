<p align="center">
  <img src="docs/images/banner.jpg" alt="DESKMATE: a tiny desk companion that looks after you" width="100%">
</p>

<h1 align="center">DESKMATE</h1>

<p align="center">
  <b>A pixel-pet desk companion that clips onto your laptop and nudges you to drink water, stretch, sit up straight and focus — without picking up your phone.</b>
</p>

<p align="center">
  <img alt="ESP32-S3" src="https://img.shields.io/badge/ESP32--S3-XIAO-E7352C?logo=espressif&logoColor=white">
  <img alt="Arduino" src="https://img.shields.io/badge/firmware-Arduino-00878F?logo=arduino&logoColor=white">
  <img alt="Python" src="https://img.shields.io/badge/companion-Python%203.10%2B-3776AB?logo=python&logoColor=white">
  <img alt="MediaPipe" src="https://img.shields.io/badge/posture-MediaPipe-0097A7">
  <img alt="Privacy" src="https://img.shields.io/badge/camera-local%20only-3E8E7E">
  <img alt="License" src="https://img.shields.io/badge/license-MIT-lightgrey">
</p>

<p align="center">
  <img src="docs/images/demo.gif" alt="DESKMATE home screen and water reminder" width="300">
</p>

> 🎬 **Demo video (2 min):** _add your link here_ — see [Adding the demo video](#adding-the-demo-video).
>
> Final project for **TECHIN 511 · University of Washington Global Innovation Exchange (GIX) · Autumn 2026**.

---

## Why DESKMATE?

As a grad student I lose hours at my desk and forget to drink water, stretch, or sit up straight. Phone notifications are easy to swipe away — and every time I picked up my phone to set a timer, check the time back home, or change a song, I'd end up doomscrolling.

**Why isn't this just an app?** Apps hide behind other windows. DESKMATE sits at eye level on top of the laptop screen, always on, and does those small things — timers, world clock, weather, music — with no phone in my hand. A little pet looking right at you is much harder to ignore than a banner notification.

## Features

| | Feature | What it does |
|---|---|---|
| 🌤️ | **Home + live weather** | Pixel pet in a scene that changes with the real weather (sun, clouds, rain with an umbrella, snow with a scarf, fog, night). Useful in rooms without windows. |
| 🌍 | **World clock** | One swipe shows Seattle, Hyderabad, Bangkok, Berlin and Dallas, with day/night icons and ±1 day markers — see when to call family and friends. |
| 💧 | **Reminders with feelings** | Water, stretch, move and eye breaks. Each is spoken *and* shown. Ignore one and the pet goes from friendly → "Psst, still waiting" → grumpy ("I asked three times!"). **Done / Later / Skip** on the touchscreen. Water reaches you in every mode. |
| 🧍 | **Posture check (Work mode)** | The laptop webcam calibrates to *your* posture for 10 s, then flags slouching, leaning in, tilting or leaning sideways only when it lasts 45 s. |
| 💻 | **Work mode** | Pet types at a tiny desk; session timer, pause, coffee logger with an afternoon cut-off. |
| 🎯 | **Lock-in focus timers** | Pomodoro (25/5), Deep Work (50/10), Extended Focus (90/20), 52/17, Flowtime, Quick Start and Custom. Reminders shrink to a small banner during focus, and it asks "Leave this session?" before you quit. |
| 🎧 | **Music mode** | Shows what's playing (Spotify, YouTube Music… via the Windows media session) with prev / play-pause / next. The pet wears headphones and bops to the beat. |
| 🛋️ | **Chill mode** | The pet lounges on a couch with a window that shows the live weather. |
| ⚙️ | **Settings on-device** | Brightness, 24-h clock, quotes, reduce motion, reminder intervals (Demo / Everyday presets), coffee cut-off, Do Not Disturb, camera permission, sound & voice. Saved to flash. |

<p align="center">
  <img src="docs/images/screens.jpg" alt="DESKMATE screens: home, world clock, modes, reminders, posture, work, lock-in, music, chill" width="100%">
</p>

## How it works

The **laptop is the brain** and **DESKMATE is the face**. They talk over the USB-C cable with simple text lines (115200 baud).

<p align="center">
  <img src="docs/images/architecture.png" alt="Architecture: laptop companion app ↔ USB-C ↔ DESKMATE" width="520">
</p>

```mermaid
flowchart LR
  subgraph Laptop["💻 Laptop · companion/deskmate.py"]
    CAM[Webcam → MediaPipe pose<br/>posture engine] 
    VOICE[Neural voice<br/>edge-tts · Ana]
    WX[Open-Meteo<br/>weather + geocoding]
    MEDIA[Windows media session<br/>Spotify / YouTube Music]
    CLOCK[Clock + timezone sync]
  end
  subgraph Robot["🐻 DESKMATE · firmware/DESKMATE"]
    UI[Pixel-pet UI<br/>240×240 round touchscreen]
    REM[Reminder + focus<br/>scheduler]
    TOUCH[Touch: taps & swipes]
  end
  CAM -- "PS:bad / PS:ok / CAL:%" --> UI
  WX -- "W:temp,code,…" --> UI
  CLOCK -- "EPOCH / TZ" --> UI
  MEDIA -- "MUS / MT" --> UI
  REM -- "EVT:say:…" --> VOICE
  TOUCH -- "EVT:ack / snooze / mode / media" --> Laptop
```

- **Firmware** (`firmware/DESKMATE/DESKMATE.ino`) owns the UI, the pet animations, every reminder timer and the focus sessions. It keeps working on its own if the laptop app isn't running (serial writes never block the screen).
- **Companion** (`companion/deskmate.py`) does what the ESP32 can't: camera + pose estimation, neural voice, weather, and media control. It reconnects automatically if the robot is unplugged.
- Full message list: **[docs/PROTOCOL.md](docs/PROTOCOL.md)**.

## Hardware

| Part | Notes |
|---|---|
| [Seeed Studio XIAO ESP32-S3](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/) | Needs **OPI PSRAM** enabled (full-screen canvas). |
| [Seeed Studio Round Display for XIAO](https://wiki.seeedstudio.com/get_started_with_round_display/) | 1.28" 240×240 GC9A01 + capacitive touch (I²C `0x2E`). |
| USB-C cable | Power + data to the laptop. The port is left open on the side of the shell. |
| 3D-printed enclosure | Bear-eared front housing, back plate with hinged laptop clip, rim rings, hinge pin. See [hardware/enclosure](hardware/enclosure). |
| A laptop with a webcam | Windows for voice + music control; posture works wherever OpenCV/MediaPipe run. |

Pin map and build notes: **[docs/HARDWARE.md](docs/HARDWARE.md)**.

## Getting started

### 1 · Flash the firmware

1. Install the **esp32 by Espressif** board package (2.x or 3.x both work) and the **GFX Library for Arduino** library.
2. Open `firmware/DESKMATE/DESKMATE.ino` (keep `dm_fonts.h` in the same folder).
3. **Tools → Board:** `XIAO_ESP32S3` · **Tools → PSRAM:** `OPI PSRAM`.
4. Upload. You should see the pet, a `--:--` clock and "Weather unavailable" until the laptop app connects.

### 2 · Run the companion app

```bash
cd companion
python -m venv .venv && .venv\Scripts\activate      # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python deskmate.py --port COM3 --city "Seattle"     # or --port AUTO to find the ESP32 by itself
```

Useful flags:

| Flag | |
|---|---|
| `--port COM3` / `--port AUTO` | Serial port of the robot (AUTO looks for Espressif's USB ID). |
| `--city "Hyderabad"` | Weather location (any city name, looked up via Open-Meteo). |
| `--music-test` | Checks the music connection and exits. |

More settings (camera index, voice, posture sensitivity, preview window) are at the top of `deskmate.py`.

## Privacy

- The camera is **only on in Work mode**, after you tap **Enable camera** on the robot, and never while paused.
- Leave Work mode, press **Pause**, or unplug the robot and the camera is released immediately.
- Video is processed **on the laptop**, frame by frame. Nothing is recorded, stored or uploaded. Only short status words (`PS:bad`, `PS:ok`…) go to the robot.
- Phone-use detection is experimental and **off by default**.

## Build journey — low-fi → mid-fi → high-fi

| Low-fi | Mid-fi | High-fi |
|---|---|---|
| <img src="docs/images/lofi-cardboard.jpg" width="260"> | <img src="docs/images/prints-housing.jpg" width="260"> | <img src="docs/images/hero.jpg" width="260"> |
| Cardboard + tape to test size and the "face on a laptop" idea. | Yellow test prints to tune the shell, clip and hinge. | Final white shell with leaf sprout, clipped on the laptop. |

<details>
<summary>More build photos</summary>

| | |
|---|---|
| <img src="docs/images/electronics.jpg" width="380"> | <img src="docs/images/prints-rim-iterations.jpg" width="380"> |
| XIAO ESP32-S3 + Round Display seated in a test housing | Rim ring iterations for a snug display fit |
| <img src="docs/images/prints-backplates.jpg" width="380"> | <img src="docs/images/cad-and-print.jpg" width="380"> |
| Back plates with the hinged laptop clip | Printed part next to the CAD model |
| <img src="docs/images/at-home.jpg" width="380"> | <img src="docs/images/water-break.jpg" width="380"> |
| At home, night scene | Water break in the wild |

</details>

## Repository layout

```
deskmate/
├── firmware/DESKMATE/      Arduino sketch (UI, pet, reminders, focus timers) + bitmap fonts
├── companion/              Python laptop app (camera, voice, weather, music) + requirements
├── hardware/enclosure/     3D-printable enclosure files
├── docs/                   Protocol, hardware notes, images
└── tests/                  Unit tests for the posture engine and helpers
```

## Development

```bash
pip install -r requirements-dev.txt
pytest
```

The posture engine is pure logic (it takes metric dicts, returns protocol lines), so it is tested without a camera or robot. GitHub Actions runs the tests and compiles the firmware on every push.

## Adding the demo video

GitHub can't stream a large file from the repo itself. Either upload `DESKMATE - Final Project Video.mp4` to YouTube/Vimeo and paste the link at the top, **or** edit this README on github.com and drag the `.mp4` into the editor — GitHub hosts it and embeds a player.

## Roadmap

- Eyes that follow your face as you move
- Coffee detection from the camera (cup to mouth after the cut-off)
- macOS voice + media support
- Battery-powered, wireless version

## Credits

Designed and built by **Arpana** for TECHIN 511 at UW GIX.

Built with [GFX Library for Arduino](https://github.com/moononournation/Arduino_GFX), [MediaPipe](https://developers.google.com/mediapipe), [OpenCV](https://opencv.org/), [edge-tts](https://github.com/rany2/edge-tts), [Open-Meteo](https://open-meteo.com/) and [pyserial](https://github.com/pyserial/pyserial). On-screen fonts are bitmaps generated from Liberation Sans (SIL Open Font License 1.1).

## License

[MIT](LICENSE) © 2026 Arpana
