"""Posture engine: landmarks, pipeline, thresholds, temporal filtering, EMA, presence."""
import math
import random

from ds import SVG


def _figure(s, cx, base_y, scale=1.0, col="text", sw=2.2, tilt=0.0, head_dy=0.0, head_dx=0.0, head_tilt=0.0, width=1.0, dash=None, op=None):
    """Upper body as the webcam sees it. Returns key points."""
    half = 92 * scale * width
    t = math.radians(tilt)
    ls = (cx - half * math.cos(t), base_y - half * math.sin(t) * -1)       # image-left shoulder
    rs = (cx + half * math.cos(t), base_y - half * math.sin(t))
    mx, my = (ls[0] + rs[0]) / 2, (ls[1] + rs[1]) / 2
    hx, hy = mx + head_dx * scale, my - 112 * scale * width + head_dy * scale
    r = 40 * scale * width
    g = f'stroke="{s.c.get(col, col)}" stroke-width="{sw}" fill="none" stroke-linecap="round"' + (f' stroke-dasharray="{dash}"' if dash else "") + (f' opacity="{op}"' if op else "")
    # torso outline
    s.add(f'<path d="M{ls[0] - 18 * scale:.1f} {ls[1] + 70 * scale:.1f} Q{ls[0] - 14 * scale:.1f} {ls[1]:.1f} {ls[0] + 10:.1f} {ls[1] - 6:.1f} '
          f'L{mx - 16 * scale:.1f} {my - 24 * scale:.1f} M{mx + 16 * scale:.1f} {my - 24 * scale:.1f} L{rs[0] - 10:.1f} {rs[1] - 6:.1f} '
          f'Q{rs[0] + 14 * scale:.1f} {rs[1]:.1f} {rs[0] + 18 * scale:.1f} {rs[1] + 70 * scale:.1f}" {g}/>')
    ht = math.radians(head_tilt)
    s.add(f'<ellipse cx="{hx:.1f}" cy="{hy:.1f}" rx="{r * 0.86:.1f}" ry="{r:.1f}" transform="rotate({head_tilt} {hx:.1f} {hy:.1f})" {g}/>')
    ex = r * 0.9
    le = (hx - ex * math.cos(ht), hy - ex * math.sin(ht))
    re_ = (hx + ex * math.cos(ht), hy + ex * math.sin(ht))
    nose = (hx, hy + r * 0.25)
    s.add(f'<line x1="{le[0]:.1f}" y1="{le[1]:.1f}" x2="{re_[0]:.1f}" y2="{re_[1]:.1f}" {g}/>')
    for p_ in (le, re_):
        s.add(f'<circle cx="{p_[0]:.1f}" cy="{p_[1]:.1f}" r="{3 * scale + 1:.1f}" fill="{s.c.get(col, col)}"' + (f' opacity="{op}"' if op else "") + "/>")
    return dict(ls=ls, rs=rs, m=(mx, my), nose=nose, le=le, re=re_, head=(hx, hy), r=r)


def posture_landmarks(t):
    s = SVG(960, 560, t, "Posture landmarks and metrics",
            "Upper body from the webcam's point of view with MediaPipe landmarks: nose, left and right shoulders, left and right ears and the "
            "shoulder midpoint. Annotated metrics: sw shoulder distance over frame width; hr vertical distance from the shoulder midpoint up to "
            "the nose divided by shoulder distance; tilt shoulder-line angle; off sideways nose offset divided by shoulder distance; ht ear-line "
            "angle; cx and cy the shoulder midpoint as a fraction of the frame.")
    s.header("Landmarks → metrics", "From landmarks_to_metrics(): lengths are divided by the shoulder distance, so distance to the camera cancels out.")
    FX, FY, FW, FH = 28, 92, 470, 440
    s.rect(FX, FY, FW, FH, fill="surface", stroke="line", r=14)
    s.text(FX + 14, FY + 22, "camera frame (w × h)", 11.5, "text2", mono=True)
    ls, rs = (130.0, 412.0), (360.0, 360.0)
    M = ((ls[0] + rs[0]) / 2, (ls[1] + rs[1]) / 2)
    Hc = (262.0, 222.0)
    le, re_ = (209.0, 212.0), (318.0, 236.0)
    N = (283.0, 252.0)
    body = "text2"
    # silhouette
    s.path(f"M{ls[0] - 40} {FY + FH} C {ls[0] - 46} {ls[1] + 40}, {ls[0] - 30} {ls[1] - 8}, {ls[0]} {ls[1] - 10} "
           f"C {ls[0] + 40} {ls[1] - 14}, 222 344, 232 300", body, 2)
    s.path(f"M{rs[0] + 42} {FY + FH} C {rs[0] + 46} {rs[1] + 40}, {rs[0] + 30} {rs[1] - 8}, {rs[0]} {rs[1] - 10} "
           f"C {rs[0] - 40} {rs[1] - 14}, 304 330, 300 296", body, 2)
    s.add(f'<ellipse cx="{Hc[0]}" cy="{Hc[1]}" rx="56" ry="68" transform="rotate(12 {Hc[0]} {Hc[1]})" fill="none" '
          f'stroke="{s.c["text2"]}" stroke-width="2"/>')
    # sw
    s.line(ls[0], ls[1], rs[0], rs[1], "sage", 2.4)
    s.line(ls[0], ls[1] + 40, rs[0], rs[1] + 40, "sage", 1.6, arrow="sage", start=True)
    s.text(M[0], M[1] + 66, "sw", 16, "sage", 700, mono=True, anchor="middle")
    # tilt
    s.line(ls[0], ls[1], ls[0] + 120, ls[1], "amber", 1.2, dash="4 4")
    import math as _m
    ang = _m.atan2(rs[1] - ls[1], rs[0] - ls[0])
    r = 130
    s.path(f"M{ls[0] + r} {ls[1]} A{r} {r} 0 0 0 {ls[0] + r * _m.cos(ang):.1f} {ls[1] + r * _m.sin(ang):.1f}", "amber", 2.2)
    s.text(ls[0] + r + 10, ls[1] + 2, "tilt", 15, "amber", 700, mono=True)
    # hr
    s.line(M[0], M[1], M[0], N[1], "lav", 2.2, arrow="lav")
    s.line(M[0] - 24, N[1], N[0] + 14, N[1], "lav", 1.2, dash="4 4")
    s.text(M[0] - 10, (M[1] + N[1]) / 2 + 20, "hr", 16, "lav", 700, mono=True, anchor="end")
    # off
    s.line(N[0], N[1], N[0], 318, "amber", 1.2, dash="3 4")
    s.line(M[0], 312, N[0], 312, "amber", 2, arrow="amber")
    s.text(N[0] + 8, 316, "off", 14, "amber", 700, mono=True)
    # ht
    dx, dy = re_[0] - le[0], re_[1] - le[1]
    s.line(le[0] - dx * 0.25, le[1] - dy * 0.25, re_[0] + dx * 0.55, re_[1] + dy * 0.55, "lav", 1.6, dash="5 4")
    s.line(re_[0], re_[1], re_[0] + 100, re_[1], "lav", 1.2, dash="3 4")
    a2 = _m.atan2(dy, dx)
    s.path(f"M{re_[0] + 86} {re_[1]} A86 86 0 0 1 {re_[0] + 86 * _m.cos(a2):.1f} {re_[1] + 86 * _m.sin(a2):.1f}", "lav", 2.2)
    s.text(re_[0] + 94, re_[1] + 16, "ht", 15, "lav", 700, mono=True)
    # cx, cy
    s.line(FX, M[1], ls[0] - 34, M[1], "text2", 1, dash="2 5")
    s.line(M[0], FY + FH, M[0], M[1] + 44, "text2", 1, dash="2 5")
    s.text(FX + 10, M[1] - 7, "cy", 14, "text2", 700, mono=True)
    s.text(M[0] + 8, FY + FH - 12, "cx", 14, "text2", 700, mono=True)
    # landmarks
    for (x, y), col in [(N, "lav"), (le, "lav"), (re_, "lav"), (ls, "sage"), (rs, "sage"), (M, "sage")]:
        s.circle(x, y, 6, fill=col, stroke="surface", sw=2.5)
    for (x, y), lab, tx, ty in [(N, "nose · 0", 410, 160), (re_, "ears · 7, 8", 410, 186), (rs, "shoulders · 11, 12", 380, 330), (M, "midpoint", 120, 372)]:
        s.line(x, y, tx - 4, ty - 4, "text2", 0.8, opacity=0.6)
        s.text(tx, ty, lab, 11.5, "text2")
    rows = [("sw", "sage", "shoulder distance ÷ frame width", "grows when you lean in"),
            ("hr", "lav", "(midpoint.y − nose.y) ÷ shoulder distance", "drops when you slouch"),
            ("tilt", "amber", "angle of the shoulder line (°)", "measured left → right in the image"),
            ("off", "amber", "(nose.x − midpoint.x) ÷ shoulder distance", "sideways lean"),
            ("ht", "lav", "angle of the ear line (°)", "only if both ears are visible"),
            ("cx · cy", "gray", "midpoint ÷ frame width · height", "detects a moved camera")]
    for i, (k_, col, f, note) in enumerate(rows):
        y = 92 + i * 64
        s.rect(518, y, 414, 56, fill="surface", stroke="line", r=12)
        s.text(534, y + 24, k_, 15, col, 700, mono=True)
        s.text(612, y + 24, f, 12.5, "text", 500)
        s.text(612, y + 44, note, 11.5, "text2")
    s.text(518, 492, "A frame is rejected (None) if the nose or either shoulder has", 11.5, "text2", italic=True)
    s.text(518, 509, "visibility < 0.5, or the shoulders span < 6% of the frame width.", 11.5, "text2", italic=True)
    s.text(518, 526, "wd (wrist-to-nose) is used only by the phone heuristic.", 11.5, "text2", italic=True)
    return s.done()


def posture_pipeline(t):
    s = SVG(960, 560, t, "Posture pipeline",
            "Webcam frames at 5 fps go to the pretrained MediaPipe Pose Landmarker (model inference), then landmarks_to_metrics computes "
            "normalised metrics. The deterministic PostureEngine calibrates a personal median baseline (10 s, at least 8 frames), smooths with an "
            "EMA (alpha 0.25), applies a motion gate (0.12), compares against the baseline, requires 45 s persistence (4 s to recover, repeat at "
            "most every 60 s) and emits PS messages over serial. Presence is tracked separately. The OpenCV Haar fallback only sees a face box.")
    s.header("From pixels to one word", "Model inference (pretrained) feeds a small, deterministic decision layer (PostureEngine).")
    # stage 1: model inference
    s.rect(28, 92, 300, 140, fill="gray_soft", stroke="line", r=14)
    s.text(44, 116, "MODEL INFERENCE", 11, "text2", 700)
    steps1 = [("camera", "Webcam", "OpenCV · 5 fps"), ("posture", "Pose Landmarker", "MediaPipe lite · 33 pts")]
    for i, (ic, n, d) in enumerate(steps1):
        x = 44 + i * 142
        s.rect(x, 128, 128, 88, fill="card", stroke="line", r=12)
        s.icon(ic, x + 12, 140, "gray", 20)
        s.text(x + 12, 184, n, 13, "text", 600)
        s.text(x + 12, 203, d, 11, "text2")
    s.line(172, 172, 184, 172, "gray", 1.8, arrow="gray")
    s.line(328, 172, 360, 172, "text2", 1.8, arrow="text2")
    # stage 2: metrics
    s.rect(364, 92, 150, 140, fill="surface", stroke="line", r=14)
    s.text(380, 116, "METRICS", 11, "text2", 700)
    s.text(380, 146, "landmarks_to_", 12.5, "text", 600, mono=True)
    s.text(380, 164, "metrics()", 12.5, "text", 600, mono=True)
    s.text(380, 190, "hr · sw · tilt", 11.5, "text2", mono=True)
    s.text(380, 207, "off · ht · cx · cy", 11.5, "text2", mono=True)
    s.line(514, 172, 546, 172, "text2", 1.8, arrow="text2")
    # stage 3: engine
    s.rect(550, 92, 382, 140, fill="lap", stroke="sage", r=14, sw=1.5)
    s.text(566, 116, "POSTUREENGINE · DETERMINISTIC", 11, "sage", 700)
    eng = [("Calibrate", "median"), ("EMA", "α 0.25"), ("Gate", "jump > 0.12"), ("Compare", "vs baseline"), ("Persist", "45 · 4 · 60 s")]
    for i, (n, d) in enumerate(eng):
        x = 562 + i * 73
        s.rect(x, 128, 66, 88, fill="lap_card", stroke="lap_line", r=10)
        s.text(x + 33, 166, n, 11.5, "text", 600, anchor="middle")
        s.text(x + 33, 186, d, 10, "text2", anchor="middle")
    s.line(741, 232, 741, 262, "sage", 1.8, arrow="sage")
    s.rect(560, 266, 362, 46, fill="sage_soft", stroke="sage", r=12)
    s.text(576, 294, "serial →", 12, "text2")
    s.text(640, 294, "CAL:n  CAL:done  PS:bad  PS:ok", 12.5, "sage", 600, mono=True)
    # presence branch
    s.rect(28, 252, 506, 64, fill="surface", stroke="line", r=12)
    s.text(44, 274, "Presence (checked first, every frame)", 13, "text", 600)
    s.text(44, 293, "seen → PS:seen (≤ 2 s) · no usable pose → PS:low (≤ 3 s)", 11.5, "text2")
    s.text(44, 309, "6 s without a pose → PS:away · returns → PS:back", 11.5, "text2")
    # spec cards
    specs = [("10 s", "calibration"), ("≥ 8", "frames"), ("0.25", "EMA α"), ("0.12", "motion gate"), ("45 s", "alert hold"),
             ("4 s", "recovery"), ("60 s", "repeat limit"), ("6 s", "away")]
    for i, (v, l) in enumerate(specs):
        x = 28 + i * 114
        s.rect(x, 332, 104, 70, fill="surface", stroke="line", r=12)
        s.text(x + 14, 364, v, 20, "text", 700)
        s.text(x + 14, 386, l, 11.5, "text2")
    s.text(28, 420, "Configured constants at the top of companion/deskmate.py (CALIBRATION_SECONDS, SMOOTHING, MOTION_LIMIT, HOLD_SECONDS, …), not measured performance.", 11.5, "text2", italic=True)
    # haar
    s.rect(28, 440, 904, 98, fill="amber_soft", stroke="amber", r=14, dash="5 4")
    s.icon("camera", 44, 456, "amber", 20)
    s.text(74, 472, "Fallback: OpenCV Haar face detector (if MediaPipe is unavailable)", 13.5, "text", 600)
    s.text(44, 498, "Uses the face box as a stand-in: sw = face width, hr = (frame height − face centre) ÷ face width, off from the frame centre.", 12, "text2")
    s.text(44, 518, "Limitations: no shoulders or ears, so tilt is always 0, head tilt and the phone heuristic are unavailable, and results are coarser.", 12, "text2")
    return s.done()


def posture_thresholds(t):
    s = SVG(960, 360, t, "Posture deviations",
            "Five deviations relative to the personal baseline: slouch when head height drops more than 18 percent; leaning in when shoulder width "
            "grows more than 18 percent; shoulder tilt more than 10 degrees; sideways lean when the nose offset changes by more than 0.35 shoulder widths; "
            "head tilt more than 12 degrees. Dashed figure: baseline. Solid: deviation.")
    s.header("Deviation types", "Dashed: your calibrated baseline · solid: the deviation. Wellness nudges, not diagnostic criteria.")
    cases = [("Slouch", "slouch", "hr < base × (1 − 0.18)", dict(head_dy=34)),
             ("Leaning in", "close", "sw > base × (1 + 0.18)", dict(width=1.22)),
             ("Shoulder tilt", "tilt", "|tilt − base| > 10°", dict(tilt=-13)),
             ("Sideways lean", "lean", "|off − base| > 0.35", dict(head_dx=40)),
             ("Head tilt", "head", "|ht − base| > 12°", dict(head_tilt=18))]
    for i, (name, key, rule, kw) in enumerate(cases):
        x = 28 + i * 184
        s.rect(x, 92, 172, 250, fill="surface", stroke="line", r=14)
        _figure(s, x + 86, 218, 0.62, "text2", 1.6, dash="4 4", op=0.7)
        _figure(s, x + 86, 218, 0.62, "amber", 2.2, **kw)
        s.text(x + 14, 296, name, 14, "text", 600)
        s.chip(x + 14, 306, key, "amber", h=20, fs=11)
        s.text(x + 14, 336, rule, 11, "text2", mono=True)
    return s.done()


def posture_temporal(t):
    s = SVG(960, 420, t, "Temporal decision logic",
            "Timeline over 200 seconds: a 20 second deviation does not alert; a sustained deviation starting at 50 s is reset by sudden movement at "
            "70 s, restarts at 71 s, triggers PS:bad at 116 s (45 s hold), repeats at most every 60 s (176 s), and after posture returns at 185 s "
            "PS:ok is sent after 4 s of good posture.")
    s.header("Time, not frames", "HOLD_SECONDS 45 · GOOD_RECOVER_SECONDS 4 · REPEAT_SECONDS 60 · motion gate restarts the timer.")
    X0, W, T = 120, 800, 200.0
    X = lambda sec: X0 + sec / T * W
    for sec in range(0, 201, 20):
        s.line(X(sec), 100, X(sec), 330, "line", 1)
        s.text(X(sec), 348, f"{sec}s", 11, "text2", anchor="middle")
    s.text(28, 126, "Posture", 13, "text2", 600)
    bands = [(0, 20, "good"), (20, 40, "dev"), (40, 50, "good"), (50, 185, "dev"), (185, 200, "good")]
    for a, b, k in bands:
        s.rect(X(a), 110, X(b) - X(a) - 2, 26, fill="amber" if k == "dev" else "sage_soft", stroke=None, r=6, opacity=0.85 if k == "dev" else None)
    s.text(X(30), 128, "brief", 11, "ink_on_accent", 700, anchor="middle")
    s.text(X(118), 128, "sustained deviation", 11, "ink_on_accent", 700, anchor="middle")
    s.text(28, 176, "Hold timer", 13, "text2", 600)
    for a, b, lab in [(20, 40, "20 s < 45 s"), (50, 70, ""), (71, 116, "45 s")]:
        s.rect(X(a), 164, X(b) - X(a), 18, fill="lav_soft", stroke="lav", r=5)
        if lab:
            s.text((X(a) + X(b)) / 2, 177, lab, 10.5, "lav", 700, anchor="middle")
    s.line(X(44), 160, X(44), 186, "text2", 1.6)
    s.text(X(44) + 4, 200, "4 s good → cleared, no alert", 10.5, "text2")
    s.line(X(70), 152, X(70), 196, "red", 2)
    s.text(X(70), 216, "sudden movement", 10.5, "red", 600, anchor="middle")
    s.text(X(70), 230, "timer restarts", 10.5, "red", anchor="middle")
    s.text(28, 276, "Serial", 13, "text2", 600)
    for sec, lab, col, dx in [(116, "PS:bad", "amber", -30), (176, "PS:bad", "amber", -60), (189, "PS:ok", "sage", 0)]:
        s.line(X(sec), 250, X(sec), 266, col, 2)
        s.pill(X(sec) + dx, 268, lab, col, fs=11, h=22)
    s.line(X(116), 300, X(176), 300, "amber", 1.4, arrow="amber", start=True)
    s.text((X(116) + X(176)) / 2, 318, "≥ 60 s apart", 10.5, "amber", 600, anchor="middle")
    s.line(X(185), 300, X(189), 300, "sage", 1.4)
    s.text(X(187), 318, "4 s", 10.5, "sage", 600, anchor="middle")
    s.text(28, 396, "Illustrative scenario (not recorded data). PS:ok is only sent if a PS:bad was raised. Times match the configured constants.", 12, "text2", italic=True)
    return s.done()


def posture_ema(t):
    s = SVG(960, 330, t, "Raw versus smoothed head height",
            "Illustrative synthetic data: a noisy raw head-height signal at 5 frames per second steps down at 20 seconds; the exponential moving "
            "average with alpha 0.25 follows it smoothly and crosses the slouch threshold at 82 percent of the baseline.")
    s.header("Exponential moving average", "sm ← sm + α · (raw − sm),  α = 0.25 per frame at 5 fps. Synthetic example data.")
    X0, Y0, W, H = 90, 96, 830, 190
    s.rect(X0, Y0, W, H, fill="surface", stroke="line", r=10)
    random.seed(7)
    fps, dur = 5, 40
    raw, sm = [], []
    v = 1.0
    for i in range(fps * dur):
        tt = i / fps
        target = 1.0 if tt < 20 else 0.74
        val = target + random.gauss(0, 0.045) + (0.12 if 9.6 < tt < 10.0 else 0)
        raw.append(val)
        v = v + 0.25 * (val - v)
        sm.append(v)
    ymin, ymax = 0.6, 1.2
    P = lambda i, val: (X0 + i / (fps * dur) * W, Y0 + H - (val - ymin) / (ymax - ymin) * H)
    s.path("M" + " L".join(f"{P(i, r)[0]:.1f} {P(i, r)[1]:.1f}" for i, r in enumerate(raw)), "gray", 1.1)
    s.path("M" + " L".join(f"{P(i, r)[0]:.1f} {P(i, r)[1]:.1f}" for i, r in enumerate(sm)), "sage", 2.6)
    for val, lab, col in [(1.0, "baseline", "text2"), (0.82, "slouch threshold (× 0.82)", "amber")]:
        y = P(0, val)[1]
        s.line(X0, y, X0 + W, y, col, 1.2, dash="5 5")
        s.text(X0 - 8, y + 4, f"{val:.2f}", 11, col, 600, mono=True, anchor="end")
        s.text(X0 + W - 8, y - 6, lab, 11, col, 600, anchor="end")
    for sec in range(0, 41, 10):
        s.text(X0 + sec / dur * W, Y0 + H + 18, f"{sec}s", 11, "text2", anchor="middle")
    s.line(X0 + 300, 312, X0 + 324, 312, "gray", 1.6)
    s.text(X0 + 332, 316, "raw hr, per frame", 12, "text2")
    s.line(X0 + 480, 312, X0 + 504, 312, "sage", 3)
    s.text(X0 + 512, 316, "smoothed sm['hr']", 12, "text2")
    return s.done()


def posture_presence(t):
    s = SVG(960, 404, t, "Presence and camera movement",
            "States: person seen (PS:seen at most every 2 s); no usable pose (PS:low at most every 3 s); after 6 s without a pose PS:away and checks "
            "pause; when the person returns PS:back and timers clear. On the robot, 2 minutes away counts as a move break. If the whole upper body "
            "shifts more than 14 percent of the frame for 8 s while head height stays within 15 percent plus 0.05, the camera is assumed moved: "
            "PS:recal and CAL:0, then a new 10 s calibration.")
    s.header("Presence and a moved camera", "The engine never guesses: no pose means no posture decision.")

    def st(x, y, w, name, sub, col, h=62):
        s.rect(x, y, w, h, fill=col + "_soft", stroke=col, r=14, sw=1.5)
        s.text(x + w / 2, y + 27, name, 14.5, "text", 600, anchor="middle")
        s.text(x + w / 2, y + 47, sub, 11.5, col, 600, mono=True, anchor="middle")

    Y = 128
    st(28, Y, 190, "Seen", "PS:seen ≤ 2 s", "sage")
    st(290, Y, 200, "No usable pose", "PS:low ≤ 3 s", "amber")
    st(562, Y, 170, "Away", "PS:away", "gray")
    st(790, Y, 142, "Back", "PS:back", "sage")
    s.line(218, Y + 31, 286, Y + 31, "amber", 1.8, arrow="amber")
    s.text(252, Y + 22, "lost", 10.5, "amber", anchor="middle")
    s.line(490, Y + 31, 558, Y + 31, "gray", 1.8, arrow="gray")
    s.text(524, Y + 22, "6 s", 10.5, "text2", anchor="middle")
    s.line(732, Y + 31, 786, Y + 31, "sage", 1.8, arrow="sage")
    s.path(f"M861 {Y} V106 H123 V{Y - 4}", "sage", 1.4, arrow="sage")
    s.text(492, 100, "timers cleared, checks resume", 11, "sage", 600, anchor="middle")
    s.text(28, 214, "Robot, in Work mode: 2 min of PS:away counts as a break (move and sit timers restart).", 12, "text2", italic=True)
    # camera moved
    s.rect(28, 232, 904, 150, fill="surface", stroke="line", r=14)
    s.icon("camera", 44, 248, "lav", 22)
    s.text(76, 265, "Camera moved → automatic recalibration", 14.5, "text", 600)
    cond = [("shift", "|Δcx| or |Δcy| > 0.14", "of the frame, vs baseline"), ("same body", "|Δhr| < 0.15·|hr₀| + 0.05", "head-to-shoulder unchanged"),
            ("for", "8 s", "CAM_MOVE_SECONDS")]
    for i, (a, b, c) in enumerate(cond):
        x = 44 + i * 222
        s.rect(x, 284, 210, 80, fill="card", stroke="line", r=12)
        s.text(x + 14, 306, a, 12, "text2", 600)
        s.text(x + 14, 328, b, 12, "text", 600, mono=True)
        s.text(x + 14, 348, c, 11, "text2")
    s.line(712, 324, 742, 324, "lav", 1.8, arrow="lav")
    s.rect(746, 284, 172, 80, fill="lav_soft", stroke="lav", r=12)
    s.text(760, 308, "reset()", 13, "lav", 700, mono=True)
    s.text(760, 328, "PS:recal · CAL:0", 12, "lav", 600, mono=True)
    s.text(760, 348, "robot: “Camera moved”", 11, "text2")
    return s.done()
