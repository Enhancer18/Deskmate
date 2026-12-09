"""Reminders, Lock-In and persistence diagrams."""
import os

from ds import ROOT, SVG

SCR = os.path.join(ROOT, "assets", "screens")


def reminder_scheduler(t):
    s = SVG(960, 560, t, "Reminder scheduling",
            "Demo versus Everyday intervals for water (3 vs 45 min), stretch (5 vs 45), move (6 vs 60) and eye breaks (10 vs 20); "
            "sitting is fixed at 90 min. Each reminder keeps its own clock; a 30-minute demo timeline shows them firing independently. "
            "When several are due, priority is coffee, water, posture, eyes, stretch, move, sit, phone, with 6 s between overlays.")
    s.header("Reminder scheduling", "Independent clocks, two presets, one overlay at a time.")
    # presets
    s.text(28, 112, "Intervals (minutes)", 14, "text", 600)
    s.rect(220, 101, 12, 12, fill="amber", stroke=None, r=3)
    s.text(238, 112, "Demo preset (factory default)", 12.5, "text2")
    s.rect(440, 101, 12, 12, fill="sage", stroke=None, r=3)
    s.text(458, 112, "Everyday preset", 12.5, "text2")
    rows = [("Water", 3, 45), ("Stretch", 5, 45), ("Move", 6, 60), ("Eye break", 10, 20), ("Sitting too long", 90, 90)]
    X0, scale = 160, 8.0
    for i, (n, d, e) in enumerate(rows):
        y = 134 + i * 36
        s.text(28, y + 18, n, 13.5, "text2")
        if n.startswith("Sitting"):
            s.rect(X0, y + 4, 90 * scale * 0.5, 18, fill="gray_soft", stroke=None, r=5)
            s.text(X0 + 8, y + 17.5, "90 · fixed, not in presets", 11.5, "text2", 500)
            continue
        s.rect(X0, y, e * scale, 12, fill="sage", stroke=None, r=4)
        s.text(X0 + e * scale + 8, y + 10.5, str(e), 11.5, "sage", 600, mono=True)
        s.rect(X0, y + 15, max(d * scale, 6), 12, fill="amber", stroke=None, r=4)
        s.text(X0 + d * scale + 8, y + 25.5, str(d), 11.5, "amber", 600, mono=True)
    s.text(X0 + 500, 152, "Settings → Wellness → Preset", 12, "text2")
    s.text(X0 + 500, 170, "toggles Demo ⇄ Everyday;", 12, "text2")
    s.text(X0 + 500, 188, "each interval also cycles", 12, "text2")
    s.text(X0 + 500, 206, "through its own option list.", 12, "text2")
    # independent clocks timeline (demo)
    s.text(28, 346, "Independent clocks · Demo preset, first 30 minutes after boot", 14, "text", 600)
    TX0, TW = 160, 760
    for m in range(0, 31, 5):
        x = TX0 + m / 30 * TW
        s.line(x, 362, x, 488, "line", 1)
        s.text(x, 506, f"{m}′", 11, "text2", anchor="middle")
    lanes = [("Water", 3, "amber"), ("Stretch", 5, "sage"), ("Move", 6, "sage"), ("Eyes", 10, "lav")]
    for i, (n, iv, col) in enumerate(lanes):
        y = 376 + i * 30
        s.text(28, y + 4, n, 13, "text2")
        s.line(TX0, y, TX0 + TW, y, "line", 1.5)
        m = iv
        while m <= 30:
            s.circle(TX0 + m / 30 * TW, y, 6, fill=col)
            m += iv
    s.text(28, 532, "Ideal schedule if every reminder is answered immediately; Later / Skip / missed and pauses shift each clock separately.", 12, "text2", italic=True)
    # priority
    s.text(560, 112 + 0, "", 1)
    return s.done()


def reminder_priority(t):
    s = SVG(960, 190, t, "Reminder priority order",
            "When several reminders are due at once: coffee, water, posture, eyes, stretch, move, sit, phone. A 6 second gap separates overlays.")
    s.header("Priority when several are due", "PRIO[] in the firmware · one overlay at a time · 6 s gap between them.")
    items = [("Coffee", "amber"), ("Water", "amber"), ("Posture", "amber"), ("Eyes", "lav"), ("Stretch", "sage"),
             ("Move", "sage"), ("Sit", "sage"), ("Phone", "gray")]
    x = 28
    for i, (n, col) in enumerate(items):
        w = 92
        s.rect(x, 100, w, 52, fill="surface", stroke="line", r=12)
        s.text(x + 14, 122, str(i + 1), 12, col, 700, mono=True)
        s.text(x + 14, 142, n, 14, "text", 600)
        if i < len(items) - 1:
            s.line(x + w + 4, 126, x + w + 18, 126, "text2", 1.6, arrow="text2")
        x += w + 22
    return s.done()


def reminder_escalation(t):
    s = SVG(960, 560, t, "Reminder escalation",
            "A water reminder as rendered by the firmware: first ask friendly, 45 seconds later firm ('Psst, still waiting for you'), "
            "45 seconds later cross ('Water. Now! I asked three times!'), and 45 seconds after that it is missed and rescheduled. "
            "Done, Later, Skip and Start (eye break) responses are listed with their rescheduling rules.")
    s.header("Escalation · friendly → firm → cross → missed", "Real firmware renders. Each ask lasts 45 s; the spoken line changes with the tone.")
    T = 150
    steps = [("reminder-water-1-friendly", "0 s · friendly", "say", "“Time to drink some water!”", "sage"),
             ("reminder-water-2-firm", "45 s · firm", "say", "“Hey, a gentle reminder. …”", "amber"),
             ("reminder-water-3-cross", "90 s · cross", "sayx:angry", "“Hey! I asked three times …”", "red")]
    for i, (img, lab, ev, line, col) in enumerate(steps):
        x = 28 + i * 228
        s.circle(x + T / 2, 106 + T / 2, T / 2 + 5, fill="surface", stroke=col, sw=2)
        s.image(os.path.join(SCR, img + ".png"), x, 106, T)
        s.pill(x + T / 2 - 56, 272, lab, col, fs=12)
        s.text(x, 320, "EVT:" + ev, 12, "lav", 600, mono=True)
        s.text(x, 340, line, 12, "text2", italic=True)
        s.line(x + T + 14, 181, x + 214, 181, "text2", 1.6, arrow="text2")
    # missed card
    x = 712
    s.rect(x, 106, 220, 150, fill="red_soft", stroke="red", r=16)
    s.icon("x", x + 16, 120, "red", 22)
    s.text(x + 46, 137, "135 s · missed", 15, "text", 600)
    for k, ln in enumerate(["No answer after the third ask.", "EVT:missed:water", "Due again in ½ interval", "(at least 1 min). Tone stays", "cross until Done."]):
        s.text(x + 16, 168 + k * 18, ln, 12, "red" if k == 1 else "text2", 500 if k == 1 else 400, mono=(k == 1))
    # responses
    s.text(28, 392, "Responses", 15, "text", 600)
    resp = [("Done", "sage", ["Full interval", "tone → friendly", "EVT:ack"]),
            ("Later", "amber", ["Snooze ½ interval", "clamped 1–5 min", "EVT:snooze"]),
            ("Skip", "gray", ["Full interval", "tone unchanged", "EVT:skip"]),
            ("Start · eye break", "lav", ["20 s countdown,", "then auto-Done +", "“open your eyes”"])]
    for i, (n, col, lines) in enumerate(resp):
        x = 28 + i * 228
        s.rect(x, 406, 216, 128, fill="surface", stroke="line", r=14)
        s.pill(x + 14, 420, n, col, fs=12.5)
        for k, ln in enumerate(lines):
            s.text(x + 16, 470 + k * 19, ln, 12.5, "lav" if ln.startswith("EVT") else "text2", 500 if ln.startswith("EVT") else 400,
                   mono=ln.startswith("EVT"))
    return s.done()


def reminder_states(t):
    s = SVG(960, 540, t, "Reminder state machine",
            "Waiting becomes Due when its clock expires; if allowed in the current mode and screen it is Shown, or shown as a 15 s Banner during "
            "a focus round. Shown re-asks every 45 s with rising tone and becomes Missed after the third ask. Done and Skip reschedule a full "
            "interval (Done also resets the tone); Later snoozes half the interval, clamped to 1 to 5 minutes; Missed reschedules half the "
            "interval, at least 1 minute. Banner answers or timeouts are followed by 90 s of quiet.")
    s.header("Reminder states", "Every transition and rescheduling rule in remindTick() and its helpers.")

    def st(x, y, w, name, sub, col):
        s.rect(x, y, w, 62, fill=col + "_soft", stroke=col, r=14, sw=1.5)
        s.text(x + w / 2, y + 26, name, 15, "text", 600, anchor="middle")
        s.text(x + w / 2, y + 46, sub, 12, "text2", anchor="middle")

    Y = 220
    st(28, Y, 170, "Waiting", "own dueAt clock", "gray")
    st(262, Y, 190, "Due", "allowed? overlay OK?", "amber")
    st(520, Y, 210, "Shown", "re-ask every 45 s · tone +1", "amber")
    st(800, Y, 134, "Missed", "after the 3rd ask", "red")
    st(520, 348, 210, "Banner", "focus round · 15 s", "lav")
    m = Y + 31
    s.line(198, m, 258, m, "text2", 1.8, arrow="text2")
    s.text(228, m - 8, "time", 11, "text2", anchor="middle")
    s.line(452, m, 516, m, "text2", 1.8, arrow="text2")
    s.text(484, m - 8, "normal", 11, "text2", anchor="middle")
    s.line(730, m, 796, m, "red", 1.8, arrow="red")
    s.text(763, m - 8, "+45 s", 11, "red", 600, anchor="middle")
    s.path(f"M357 {Y + 62} V379 H516", "lav", 1.6, arrow="lav")
    s.text(372, 372, "during a focus round", 11, "lav", 600)
    # return lanes
    s.path(f"M600 {Y} V172 H150 V{Y - 4}", "sage", 1.8, arrow="sage")
    s.text(375, 164, "Done · full interval, tone → friendly   |   Skip · full interval", 11.5, "sage", 600, anchor="middle")
    s.path(f"M650 {Y} V122 H90 V{Y - 4}", "amber", 1.8, arrow="amber")
    s.text(370, 114, "Later · snooze ½ interval, clamped to 1–5 min", 11.5, "amber", 600, anchor="middle")
    s.path(f"M520 400 H170 V{Y + 66}", "lav", 1.6, arrow="lav")
    s.text(345, 420, "Done / Later / 15 s timeout · then 90 s of quiet", 11.5, "lav", 600, anchor="middle")
    s.path(f"M867 {Y + 62} V470 H113 V{Y + 66}", "red", 1.6, arrow="red", dash="5 5")
    s.text(490, 462, "Missed · ½ interval, at least 1 min · tone stays until Done", 11.5, "red", 600, anchor="middle")
    s.text(28, 516, "Leaving the allowed mode, pausing Work or Do Not Disturb hides an active reminder; it is shown again once allowed.", 12, "text2", italic=True)
    return s.done()


def focus_techniques(t):
    s = SVG(960, 520, t, "Lock-In focus techniques",
            "Proportional bars: Pomodoro 25 focus 5 break (long break 15 after 4 rounds), Deep Work 50/10, Extended Focus 90/20, 52/17, "
            "Quick Start 5/1, Flowtime open-ended with break equal to focus divided by 5 clamped 5 to 30, Custom focus 5 to 120 minutes "
            "with break equal to focus divided by 5 (minimum 1).")
    s.header("Focus techniques", "Bars to scale (minutes). Data from the TECH[] table and lockBreakMinutes().")
    s.rect(560, 34, 12, 12, fill="lav", stroke=None, r=3)
    s.text(578, 45, "focus", 12.5, "text2")
    s.rect(640, 34, 12, 12, fill="sage", stroke=None, r=3)
    s.text(658, 45, "break", 12.5, "text2")
    s.rect(716, 34, 12, 12, fill="amber", stroke=None, r=3)
    s.text(734, 45, "long break", 12.5, "text2")
    X0, sc = 200, 6.2
    for m in range(0, 121, 15):
        x = X0 + m * sc
        s.line(x, 96, x, 432, "line", 1)
        s.text(x, 450, str(m), 11, "text2", anchor="middle")
    rows = [("Pomodoro", 25, 5, "4 rounds, then a 15 min long break"), ("Deep Work", 50, 10, ""), ("Extended Focus", 90, 20, ""),
            ("52/17", 52, 17, ""), ("Quick Start", 5, 1, "")]
    for i, (n, f, b, note) in enumerate(rows):
        y = 106 + i * 46
        s.text(28, y + 18, n, 14, "text", 500)
        s.rect(X0, y + 4, f * sc, 20, fill="lav", stroke=None, r=5)
        s.rect(X0 + f * sc + 3, y + 4, b * sc, 20, fill="sage", stroke=None, r=5)
        s.text(X0 + 8, y + 18.5, f"{f}", 11.5, "ink_on_accent", 700, mono=True)
        lab = f"{b}" + (f"  ·  {note}" if note else "")
        s.text(X0 + (f + b) * sc + 10, y + 18.5, lab, 11.5, "text2", 500)
    # flowtime
    y = 106 + 5 * 46
    s.text(28, y + 18, "Flowtime", 14, "text", 500)
    s.add(f'<defs><linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="{s.c["lav"]}"/><stop offset="1" stop-color="{s.c["lav"]}" stop-opacity="0"/></linearGradient></defs>')
    s.add(f'<rect x="{X0}" y="{y + 4}" width="{60 * sc}" height="20" rx="5" fill="url(#fade)"/>')
    s.text(X0 + 8, y + 18.5, "no timer", 11.5, "ink_on_accent", 700)
    s.text(X0 + 60 * sc + 10, y + 18.5, "“Take a break” ends focus · break = focus ÷ 5, 5–30 min", 11.5, "text2", 500)
    y += 46
    s.text(28, y + 18, "Custom", 14, "text", 500)
    s.rect(X0 + 5 * sc, y + 4, 115 * sc, 20, fill="lav", stroke="lav", r=5, dash="4 4", opacity=0.35)
    s.rect(X0, y + 4, 5 * sc, 20, fill="lav", stroke=None, r=5)
    s.text(X0 + 40, y + 18.5, "focus 5–120 min (± 5) · break = focus ÷ 5, at least 1 *", 11.5, "text", 500)
    s.text(28, 496, "* The Custom screen also lets you set a break length (1–30 min), but the current firmware does not use it; see the note below.", 12, "amber", italic=True)
    return s.done()


def pomodoro_cycle(t):
    s = SVG(960, 170, t, "Pomodoro cycle",
            "Pomodoro: four 25-minute focus rounds separated by 5-minute breaks; after the fourth round the break is 15 minutes.")
    s.header("Pomodoro long break", "Round counter lRound; a long break follows every 4th round (lRound % 4 == 0).")
    X0, sc = 28, 6.6
    x = X0
    for r in range(4):
        s.rect(x, 100, 25 * sc, 30, fill="lav", stroke=None, r=6)
        s.text(x + 25 * sc / 2, 120, f"Round {r + 1} · 25", 12, "ink_on_accent", 700, anchor="middle")
        x += 25 * sc + 3
        b = 15 if r == 3 else 5
        s.rect(x, 100, b * sc, 30, fill="amber" if r == 3 else "sage", stroke=None, r=6)
        s.text(x + b * sc / 2, 120, str(b), 12, "ink_on_accent", 700, anchor="middle")
        x += b * sc + 3
    s.text(28, 154, "Breaks start automatically 10 s after each round's celebration; the next round starts when you tap “Start next focus”.", 12, "text2", italic=True)
    return s.done()


def focus_lifecycle(t):
    s = SVG(960, 500, t, "Lock-In session lifecycle",
            "From the Lock-In menu a technique starts a focus round (or Flowtime). Pause shifts all timers. When the round ends a 10 second "
            "celebration is shown, then the break starts automatically; when it ends, Break's over offers Start next focus or Finish. "
            "Exit opens a dialog: Keep going returns to the timer, End session shows the summary, Back to Home ends the session and leaves. "
            "Statistics are saved when a round completes and when a session with more than one minute of focus is ended.")
    s.header("Session lifecycle", "lockTick(), lockFocusDone(), lockBeginBreak(), lockEnd() · statistics saved to flash.")

    def st(x, y, w, name, sub, col, h=58):
        s.rect(x, y, w, h, fill=col + "_soft", stroke=col, r=14, sw=1.5)
        s.text(x + w / 2, y + 25, name, 14.5, "text", 600, anchor="middle")
        s.text(x + w / 2, y + 44, sub, 11.5, "text2", anchor="middle")

    Y = 150
    st(28, Y, 150, "Menu → Details", "pick a technique", "gray")
    st(222, Y, 160, "Focus", "countdown · Flowtime: open", "lav")
    st(430, Y, 160, "Celebration", "“Nice focus!” · 10 s", "sage")
    st(638, Y, 140, "Break", "countdown", "sage")
    st(818, Y, 120, "Break's over", "next or finish", "amber")
    st(222, 290, 160, "Paused", "timers shifted", "gray")
    st(430, 290, 230, "Leave dialog", "Keep going → back to the timer", "amber")
    st(738, 380, 200, "Summary", "time · rounds · today", "sage")
    m = Y + 29
    s.line(178, m, 218, m, "text2", 1.8, arrow="text2")
    s.line(382, m, 426, m, "text2", 1.8, arrow="text2")
    s.text(404, m - 9, "0:00", 10.5, "text2", mono=True, anchor="middle")
    s.line(590, m, 634, m, "text2", 1.8, arrow="text2")
    s.text(612, m - 9, "10 s", 10.5, "text2", anchor="middle")
    s.line(778, m, 814, m, "text2", 1.8, arrow="text2")
    s.path(f"M878 {Y} V112 H302 V{Y - 4}", "lav", 1.6, arrow="lav")
    s.text(590, 104, "Start next focus · round + 1", 11.5, "lav", 600, anchor="middle")
    s.path(f"M900 {Y + 58} V376", "sage", 1.6, arrow="sage")
    s.text(908, 300, "Finish", 11.5, "sage", 600)
    s.line(290, Y + 58, 290, 286, "text2", 1.6, arrow="text2", start=True)
    s.text(298, 250, "Pause / Resume", 11, "text2")
    s.path(f"M360 {Y + 58} C 400 250, 470 250, 500 286", "amber", 1.6, arrow="amber")
    s.text(440, 244, "Exit (focus or break)", 11.5, "amber", 600)
    s.path("M660 330 C 700 330, 700 409, 734 409", "sage", 1.6, arrow="sage")
    s.text(744, 372, "End session", 11, "sage", 600)
    s.text(430, 372, "Back to Home: end + leave", 11.5, "text2")
    s.text(28, 476, "Saved to flash on round complete (lockFocusDone) and on End if > 1 min of focus: sessions, minutes, day streak. Counters reset daily.", 12, "text2", italic=True)
    return s.done()


def persistence(t):
    s = SVG(960, 420, t, "Persistence",
            "Left: values saved in ESP32 NVS through Preferences: display, wellness and focus settings, camera permission, custom timer "
            "lengths and today's focus statistics. Right: volatile RAM state that resets on reboot: reminder due times and tone, Do Not "
            "Disturb, coffee count, synced time and weather, current mode and screen.")
    s.header("What survives a reboot", "Preferences namespace “deskmate” (NVS flash) vs RAM.")
    s.rect(24, 92, 452, 304, fill="sage_soft", stroke="sage", r=16, sw=1.5)
    s.icon("database", 42, 108, "sage", 24)
    s.text(76, 126, "Persistent · NVS flash", 16, "text", 600)
    groups = [("Display", "bright · quotes · h24 · reduce"), ("Wellness", "water · stretch · move · eyes · cutoff · cfgv"),
              ("Privacy", "camPerm · sound · phone"), ("Focus", "defTech · autoB · streak · cWork · cBrk"),
              ("Statistics", "lday · lsess · lmin · lstreak · sday")]
    for i, (g, keys) in enumerate(groups):
        y = 152 + i * 46
        s.text(44, y + 4, g, 13.5, "text", 600)
        s.text(44, y + 24, keys, 12, "sage", 500, mono=True)
    s.rect(492, 92, 444, 304, fill="gray_soft", stroke="line", r=16)
    s.icon("memory", 510, 108, "gray", 24)
    s.text(544, 126, "Volatile · RAM, lost on reboot", 16, "text", 600)
    vol = [("Reminder clocks", "every dueAt restarts from boot"), ("Reminder tone", "nag levels back to friendly"),
           ("Do Not Disturb", "dnd is not saved"), ("Coffee count", "also reset at midnight"),
           ("Time & weather", "until the laptop re-sends them"), ("Mode & screen", "boots to Home")]
    for i, (g, d) in enumerate(vol):
        y = 152 + i * 38
        s.text(512, y + 4, g, 13.5, "text", 600)
        s.text(672, y + 4, d, 12.5, "text2")
    return s.done()
