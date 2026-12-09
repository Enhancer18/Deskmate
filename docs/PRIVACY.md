# Privacy and data handling

DeskMate uses a camera near your face, so it's designed to collect as little as possible.

## Camera

| Rule | Where it's enforced |
|---|---|
| Off by default; asked on the robot before first use (*Enable camera / Continue without camera*), choice saved, changeable in Settings → Privacy | firmware: `SC_PERM`, `cfg.camPerm` |
| Only requested in **Work** mode, and never while Work is paused | firmware: `camShouldRun()` |
| The laptop only opens it if the robot asks **and** the last reported mode is `work` | companion: `App.on_line` (`cam`) |
| Released when you leave Work, pause, unplug, or the robot stops talking for 15 s | companion: `Camera.stop`, `on_disconnect`, `housekeeping` |
| Released on every exit path (`finally:`), so the camera light goes off | companion: `Camera._run` |
| Frames are analysed in memory and discarded; nothing is written to disk or sent anywhere | companion: `Camera._run` |
| No preview window unless you turn on `SHOW_PREVIEW` | companion settings |

Only these words reach the robot: `CAM:*`, `CAL:*`, `PS:*` and (if enabled) `PH:1`.

## Network

| Service | Data sent | When |
|---|---|---|
| Open-Meteo geocoding | the city name you set | each time the app starts (result cached as an offline fallback) |
| Open-Meteo forecast | latitude and longitude | every 15 min |
| Microsoft Edge TTS (via `edge-tts`) | the reminder sentence | first time each phrase is spoken (then cached as MP3 in your temp folder) |
| Google MediaPipe model storage | — (download only) | once, for the pose model |

DeskMate has no accounts, no analytics and no telemetry.

## Files on your laptop

| Path | Contents |
|---|---|
| `~/.deskmate/cache.json` | Last location lookup and weather |
| `~/.deskmate/pose_landmarker_lite.task` | Pose model |
| `%TEMP%/deskmate_voice/*.mp3` | Cached reminder speech |

Delete them at any time; they're recreated when needed.

## On the robot

Settings, the camera permission choice and today's focus statistics are kept in the ESP32's flash (NVS). No images or personal data are stored on the robot.

## Experimental phone detection

It's off by default (Settings → Privacy → Phone reminders). When on, it uses the same in-memory pose landmarks (wrist near the face while looking down for 25 s). Nothing extra is recorded.
