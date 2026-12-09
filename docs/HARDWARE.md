# Hardware notes

## Parts

| Qty | Part | Notes |
|---|---|---|
| 1 | Seeed Studio XIAO ESP32-S3 | Must have PSRAM (the sketch draws to a 240×240 off-screen canvas). |
| 1 | Seeed Studio Round Display for XIAO | GC9A01 1.28" 240×240 IPS + capacitive touch. The XIAO plugs straight into its header. |
| 1 | USB-C data cable | To the laptop. |
| — | PLA filament | For the enclosure (white for the final, any colour for test prints). |

No soldering or extra wiring: the XIAO sits on the Round Display's socket.

## Pin map (as used in the firmware)

| Function | XIAO ESP32-S3 GPIO | Where in code |
|---|---|---|
| Display DC | 4 | `Arduino_ESP32SPI(4, 2, 7, 9, …)` |
| Display CS | 2 | |
| SPI SCK | 7 | |
| SPI MOSI | 9 | |
| Backlight (PWM) | 43 | `BACKLIGHT` |
| Touch I²C address | `0x2E` | `TOUCH_ADDR` |
| Touch interrupt | 44 | `TOUCH_INT` |
| I²C SDA/SCL | board defaults | `Wire.begin()` |

If touches land mirrored on your display revision, flip `TOUCH_FLIP_X` / `TOUCH_FLIP_Y` at the top of the sketch.

## Arduino IDE settings

| Setting | Value |
|---|---|
| Board package | esp32 by Espressif (2.x and 3.x are both handled — see `ESP_ARDUINO_VERSION_MAJOR` in the sketch) |
| Board | `XIAO_ESP32S3` |
| PSRAM | **OPI PSRAM** (without it the canvas fails and the serial log says so) |
| Library | GFX Library for Arduino (`Arduino_GFX_Library.h`) |

> Why Arduino_GFX and not TFT_eSPI? TFT_eSPI crashed in `tft.init()` on the newer ESP32 core during development; Arduino_GFX worked first time with a canvas for flicker-free redraws.

## Fonts

`dm_fonts.h` holds 1-bit bitmap fonts (11, 13, 16 px text and 26 / 40 px tabular digits for clocks and timers) generated from Liberation Sans. Only ASCII is included, which is why the companion app strips accents from song titles before sending them.

## Enclosure

See [`hardware/enclosure`](../hardware/enclosure/README.md).
