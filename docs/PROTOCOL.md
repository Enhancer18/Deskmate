# Serial protocol

DESKMATE and the companion app talk over the USB-C cable:

- **115200 baud**, plain ASCII, one message per line, terminated by `\n`.
- The laptop opens the port with **DTR/RTS off** so connecting doesn't reset the ESP32.
- Messages from the robot start with `EVT:`. Messages from the laptop use short prefixes.
- The robot never blocks on serial: if nobody is reading, outgoing lines are dropped, so the touchscreen always stays responsive.

## Laptop → robot

| Message | Meaning |
|---|---|
| `HELLO` | Laptop app just connected. Robot replies with its state (`EVT:sound`, `EVT:phone`, `EVT:mode`, `EVT:cam`) and `EVT:need`. |
| `HB` | Heartbeat (every 2 s). |
| `EPOCH:<unix seconds>` | Sets the clock. Re-sent about every 10 minutes. |
| `TZ:<POSIX TZ>\|<NAME>` | Home time zone rule, e.g. `TZ:PST8PDT,M3.2.0,M11.1.0\|SEATTLE`. The robot handles daylight saving itself. |
| `LOC:<name>` | Weather location name shown in Settings → Device. |
| `W:<temp>,<code>,<is_day>,<hi>,<lo>` | Current weather (°C, [WMO weather code](https://open-meteo.com/en/docs), 1 = day / 0 = night, today's high/low). |
| `W:--` | No recent weather (older than 3 h). |
| `CAM:<state>` | Camera state: `on`, `off`, `nocam`, `denied` (blocked in Windows privacy settings), `error`. |
| `CAL:<pct>` · `CAL:done` · `CAL:fail` | Posture calibration progress. |
| `PS:seen` · `PS:low` | A person is / isn't clearly visible (sent at most every 2–3 s). |
| `PS:away` · `PS:back` | Nobody in view for 6 s / person returned. |
| `PS:bad` · `PS:ok` | Sustained poor posture started (rate-limited to once a minute) / posture is good again. |
| `PS:recal` | The camera seems to have moved; calibration restarts. |
| `PH:1` | Experimental phone-use guess (only if enabled on the robot). |
| `MUS:<state>` | Music: `playing`, `paused`, `none` (no player), `setup` (media control not installed on the laptop). |
| `MT:<title>\|<artist>` | Now-playing text (ASCII, trimmed). |

## Robot → laptop

| Message | Meaning |
|---|---|
| `EVT:hello` · `EVT:need` | Robot booted / is missing time or weather; laptop answers with a full state push. |
| `EVT:hb` | Heartbeat (every 2 s). If the robot goes silent for 15 s, the laptop releases the camera. |
| `EVT:say:<text>` | Speak this reminder in the normal voice. |
| `EVT:sayx:angry\|<text>` | Same voice, a little faster and sharper (third ignored reminder). |
| `EVT:sound:0\|1` | Sound & voice setting. |
| `EVT:phone:0\|1` | Experimental phone-use detection setting. |
| `EVT:mode:<mode>` | `home`, `work`, `music`, `chill`, `lockin`. Leaving `work` turns the camera off. |
| `EVT:cam:on\|off\|recal` | Start / stop the camera (Work mode only) or recalibrate. |
| `EVT:media:<cmd>` | `toggle`, `next`, `prev`, `status`. |
| `EVT:ack:<type>` · `EVT:skip:<type>` · `EVT:snooze:<type>` · `EVT:missed:<type>` | Reminder outcome. Types: `water`, `stretch`, `move`, `eyes`, `posture`, `sit`, `phone`, `coffee`. |
| `EVT:coffee` | Coffee logged from the mug in Work mode. |
| `EVT:focus_start:<technique>` · `EVT:focus_done` | Lock-in focus session started / round finished. |

## Example session

```
robot  → EVT:hello
laptop → HELLO
robot  → EVT:sound:1
robot  → EVT:phone:0
robot  → EVT:mode:home
robot  → EVT:cam:off
laptop → EPOCH:1797000000
laptop → TZ:PST8PDT,M3.2.0,M11.1.0|SEATTLE
laptop → LOC:Seattle
laptop → W:10.4,3,0,12.1,6.8
robot  → EVT:say:Time to drink some water!
robot  → EVT:ack:water
```
