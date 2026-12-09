# Troubleshooting

## Firmware

| Symptom | Fix |
|---|---|
| Black screen; serial says `canvas failed - set Tools > PSRAM > OPI PSRAM` | Enable **Tools → PSRAM → OPI PSRAM** and upload again. |
| Compile error about `ledcAttach` / `ledcSetup` | Update to the latest **esp32 by Espressif** core. The sketch supports both 2.x and 3.x. |
| `Arduino_GFX_Library.h: No such file` | Install **GFX Library for Arduino** from the Library Manager. |
| Touches land in the wrong place (mirrored) | Set `TOUCH_FLIP_X` and/or `TOUCH_FLIP_Y` to `1` at the top of the sketch. |
| Clock shows only `:` and "Weather unavailable" | The companion app isn't connected yet. Start it, and check the port. |
| Small yellow dot at the top of the home screen | The link to the laptop was lost for more than 20 s. |

## Companion app

| Symptom | Fix |
|---|---|
| `pyserial is missing` | `pip install -r companion/requirements.txt` |
| `waiting for the robot on COM3` | Close the Arduino Serial Monitor (only one program can use the port). Try `--port AUTO`, or check Device Manager for the right COM number. Use a data USB cable. |
| Robot resets when the app starts | Shouldn't happen (DTR/RTS are held low). If it does, unplug and replug, then start the app first. |
| Calibration says *Laptop camera not ready*, or the log shows `CAM:denied` | Windows Settings → Privacy & security → Camera: allow camera access for desktop apps. Close other apps using the camera. |
| `CAM:nocam` | Wrong `CAMERA_INDEX` (try `1`), or no webcam. |
| Calibration says *I can't see you yet* | Sit centred with both shoulders in view and good lighting. |
| Posture alerts feel too eager or too lazy | Adjust `HOLD_SECONDS`, `DROP_FRAC`, `TILT_DEG` and friends at the top of `deskmate.py`. Recalibrate from Work details. |
| No voice, or the robotic Windows voice | The neural voice needs internet (Edge TTS). It falls back to the Windows voice offline. Check *Settings → Privacy → Sound & voice* on the robot. |
| Music: "Music not set up" | `pip install winsdk` (Python ≤ 3.12) or the `winrt-*` packages (3.13+). Run `python deskmate.py --music-test`. |
| Music: "No music playing" | Press play in Spotify or another player first. DeskMate never starts a player itself. |
| Weather: "Weather not updated" | No internet for over 3 hours. It updates automatically when you're back online. |

## Simulator

| Symptom | Fix |
|---|---|
| `make -C simulator web` fails: `wasm-ld: not found` | Install LLVM's linker: `sudo apt install lld` (or `brew install llvm` on macOS). |
| Browser page is blank when opened from disk | Browsers block WebAssembly from `file://`. Run `python -m http.server` in `site/` and open `http://localhost:8000`. |
