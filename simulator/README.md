# Simulator

Runs the **unmodified** DeskMate firmware (`firmware/DESKMATE/DESKMATE.ino`) without the hardware.

```
simulator/
├── shim/                  stand-ins for the hardware the firmware talks to
│   ├── Arduino_GFX_Library.h   display (Adafruit-GFX drawing algorithms), Arduino core, fonts
│   ├── Wire.h                  I²C touch controller
│   ├── Preferences.h           ESP32 flash key/value store
│   └── dm_host.cpp             clock, serial, touch, POSIX time zones + #include of the firmware + C API
├── native/                desktop build, driven from Python
│   ├── deskmate_sim.py         Sim class: plays the laptop (serial) and the user (taps, swipes), virtual time
│   └── render_screens.py       renders assets/screens/*.png and assets/animations/*.gif
└── web/                   browser build
    ├── libc/                   tiny freestanding C library for WebAssembly
    └── deskmate-sim.js         runs deskmate.wasm in a <canvas> and acts as the companion app
```

## Build

```bash
make -C simulator native     # g++         -> native/build/libdeskmate.so
make -C simulator web        # clang+lld   -> web/deskmate.wasm
make -C simulator screens    # regenerate screenshots and GIFs
```

## C API

| Function | Purpose |
|---|---|
| `dm_init(ms)` / `dm_tick(ms)` | run `setup()` / one `loop()` pass at virtual time `ms` |
| `dm_framebuffer()` | 240×240 RGB565 frame last flushed to the panel |
| `dm_touch(down, x, y)` | finger on/off the touchscreen |
| `dm_serial_send(line)` | laptop → robot |
| `dm_serial_buffer()` / `dm_serial_length()` / `dm_serial_clear()` | robot → laptop |
| `dm_backlight()` | PWM duty (0–255) |
| `dm_render_pet(face, phones, scarf, key)` | draw only the pet with the firmware's `drawPet()` (used for the logo) |

## Fidelity

**Same as the device:**
- all firmware logic (screens, timers, reminders, focus, settings, serial protocol)
- drawing algorithms, fonts and RGB565 colours
- the native and WebAssembly builds give identical frames for the same input

**Not modelled:**
- SPI and flush timing, PSRAM limits, touch-controller noise, power and brightness response
- the companion app's camera, voice and network: the browser page simulates them
