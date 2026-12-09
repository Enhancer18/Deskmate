# Testing and validation

## What runs automatically

```bash
pip install -r requirements-dev.txt
make -C simulator native        # compiles the real firmware into a desktop library (needs g++)
pytest
```

| File | Tests | Needs hardware? |
|---|---|---|
| `tests/test_companion.py` | 10 | no |
| `tests/test_firmware_sim.py` | 7 (skipped if the simulator isn't built) | no |

### Companion (`test_companion.py`)
- calibration reports progress and finishes
- a sustained slouch gives exactly one `PS:bad`, then `PS:ok` after recovery
- slouches shorter than the hold time are ignored
- leaving the desk → `PS:away` → `PS:back`
- each deviation type (slouch, close, tilt, lean)
- landmark maths for an upright person, and rejection of low-visibility landmarks
- text cleaning for the robot's ASCII fonts, music messages, POSIX time-zone strings

### Firmware (`test_firmware_sim.py`)
These run **the unmodified `DESKMATE.ino`** through the [host simulator](../simulator):
- boot handshake (`EVT:hello` → `HELLO` → state + `EVT:need`)
- the water reminder fires at 3 min, asks three times with rising tone, then reports `EVT:missed:water`
- **Done** resets the tone: the next reminder is friendly again
- a Lock-In Deep Work round runs to `EVT:focus_done`, with reminders as a banner
- Work mode never requests the camera until **Enable camera** is tapped, and releases it on exit
- reminders keep running with no laptop connected
- the world-clock time zone rules (Seattle, Hyderabad, Bangkok, Berlin, Dallas) match the IANA database in ~3-hour steps through 2026, covering every daylight-saving switch

## Continuous integration

`.github/workflows/ci.yml` runs on every push and pull request:

| Job | What it proves |
|---|---|
| Tests | All of the above, on Ubuntu with Python 3.11 |
| Simulator | The WebAssembly build compiles and boots in Node (smoke test) |
| Firmware | The sketch compiles for `esp32:esp32:XIAO_ESP32S3` with OPI PSRAM and GFX Library for Arduino |

## How the simulator stays honest

- The firmware source is included **as-is**. The shim replaces only hardware: display, touch, serial, flash and clock.
- Drawing uses the same Adafruit-GFX algorithms as Arduino_GFX, and the native and WebAssembly builds produce **identical framebuffers** for the same input.
- What the simulator does *not* model: SPI timing, real touch noise, PSRAM limits, power, and the laptop's camera, voice and network. The browser page stands in for the companion app with simulated posture and music.

## Manual checks on the real device

> Record results here when you test on hardware (date, firmware commit, laptop).

| Check | Result |
|---|---|
| Boots to the pet; clock and weather appear when the app connects | |
| Swipe Home → Modes → World clock → Home | |
| Water reminder spoken and shown; Done / Later / Skip | |
| Work mode: Enable camera → calibration → posture reminder after ~45 s of slouching | |
| Unplug USB in Work mode → laptop camera light goes off | |
| Music mode with Spotify: title, play/pause, next | |
| Lock-In: Pomodoro runs, Exit asks first | |
