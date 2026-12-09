# Design process

## The problem

Long study and work sessions at a laptop make it easy to forget water, breaks and posture. Phone reminders are easy to dismiss, and picking up the phone to check the time, set a timer or change a song often turns into scrolling. DeskMate puts those small tools and gentle accountability on a companion that sits at eye level.

## Questions from critiques

Throughout the quarter, class critiques returned to two questions:

| Question | How the design answers it |
|---|---|
| *Why isn't this just an app?* | An app lives behind other windows and on the phone that causes the distraction. DeskMate is always visible, needs no unlocking, and gives at-a-glance tools (world clock, weather, music, timers) so the phone can stay down. |
| *Is this a real problem?* | This came from the designer's own experience: hours at a desk without water or breaks, and phone checks that became doomscrolling. The escalating pet adds the accountability a dismissible notification lacks. |

> Add any other critique feedback, user tests or interviews here, with the date and what changed as a result.

## Prototype fidelity

| Stage | What it tested | Photos |
|---|---|---|
| **Low-fi:** cardboard, tape, sticky-note storyboard | Size on a laptop lid; "a face that reminds you" concept; screen flow (time on top, pet below, Done buttons, weather reactions, angry pet when ignored) | `assets/photos/lofi-cardboard.jpg` |
| **Mid-fi:** yellow PLA test prints | Shell shape, display fit (rim-ring tolerances), hinged clip, hinge pin, USB-C access | `prints-*.jpg`, `electronics.jpg`, `hinge-pin.jpg` |
| **High-fi:** white PLA enclosure + sprout, full firmware and companion app | The complete experience clipped onto a laptop | `hero.jpg`, `water-break.jpg` |

## Key pivots

1. **Eyes → pixel pet.** The first concept was a pair of expressive glowing eyes, inspired by desk robots like Eilik. A Tamagotchi-style pet replaced them because it can *act out* each reminder (sipping, stretching, marching, resting its eyes) and show feelings (happy, sad, cross).
2. **Display driver.** TFT_eSPI crashed in `init()` on the newer ESP32 core. Arduino_GFX with a PSRAM canvas worked and removed flicker.
3. **Where the intelligence lives.** Vision and voice moved to the laptop, which already has the camera, speakers, compute and internet. Timers stayed on the robot, so it keeps working if the app stops.
4. **Respecting focus.** Full-screen reminders during a focus round broke concentration, so focus rounds get a small banner that snoozes itself.
5. **Demo vs everyday intervals.** Demo intervals (water every 3 min, stretch 5, move 6, eyes 10) make the behaviour visible in a short demo. An Everyday preset (45 / 45 / 60 / 20 min) is one tap away in Settings → Wellness.

## Visual language

- **Palette.** Taken from the firmware's own design tokens: midnight `#17252D` screens, cream `#F5EBDD` text, sage `#A8C9A0` primary actions, peach `#E9AD91` accents, sky `#91BCD6` for focus. The brand adds forest `#2F5D50` and charcoal `#23262B`.
- **Round-screen layout.** All content stays inside a 104 px safe radius. A thin ring around the edge shows seconds, focus progress or calibration.
- **Pixel art at 4 px per cell**, drawn in code, so a single pet can wear headphones, a scarf or an umbrella, or hold a mug.
- **Accessibility.** Secondary text is about 7:1 contrast on midnight; there's a *Reduce motion* setting; every reminder is both shown and spoken.
