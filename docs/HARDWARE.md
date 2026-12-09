# Hardware

## Parts

See the [bill of materials](BOM.md).

## Pin map (as used by the firmware)

The XIAO sits on the Round Display's header, so these are fixed by the display board:

| Function | XIAO ESP32-S3 GPIO | In code |
|---|---|---|
| Display DC | 4 | `Arduino_ESP32SPI(4, 2, 7, 9, …)` |
| Display CS | 2 | |
| SPI SCK | 7 | |
| SPI MOSI | 9 | |
| Backlight (PWM, 5 kHz, 8-bit) | 43 | `BACKLIGHT` |
| Touch controller | I²C `0x2E` | `TOUCH_ADDR` |
| Touch interrupt (active low) | 44 | `TOUCH_INT` |
| I²C SDA / SCL | board defaults, 400 kHz | `Wire.begin(); Wire.setClock(400000)` |

If touches land mirrored on your display revision, set `TOUCH_FLIP_X` / `TOUCH_FLIP_Y` to `1` at the top of the sketch.

## Arduino settings

| Setting | Value |
|---|---|
| Board package | **esp32 by Espressif Systems**. Core 2.x and 3.x are both handled (the backlight code switches on `ESP_ARDUINO_VERSION_MAJOR`). |
| Board | `XIAO_ESP32S3` |
| PSRAM | **OPI PSRAM** (required; without it `gfx->begin()` fails and the serial log says so) |
| Library | **GFX Library for Arduino** (`Arduino_GFX_Library.h`) |

## Fonts

`dm_fonts.h` holds 1-bit bitmap fonts generated from Liberation Sans:
- 11, 13 and 16 px text
- 26 and 40 px tabular digits for clocks and timers (digits and `:` only)

Only ASCII is included, so the companion app strips accents from song titles before sending them.

## Assembly

1. Plug the XIAO ESP32-S3 into the Round Display's header (USB-C facing the edge).
2. Flash the firmware *before* closing the enclosure (see the [README](../README.md#build-your-own)). You should see the pet.
3. Seat the display in the front housing with the rim ring, keeping the USB-C port aligned with the side opening.
4. Attach the back plate. Fit the clip with the hinge pin.
5. Add the sprout on top.
6. Clip DeskMate over the top edge of the laptop lid, plug in USB-C, and start the companion app.

> Step details depend on the final enclosure files. Update this list if your parts go together differently.

## Enclosure

See [hardware/enclosure](../hardware/enclosure).
