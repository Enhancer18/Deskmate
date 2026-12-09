"""Unit tests for the pure-logic parts of the DESKMATE companion app.

These run anywhere (no robot, camera, or Windows needed):
    pip install -r requirements-dev.txt
    pytest
"""
import os
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "companion"))
import deskmate as dm  # noqa: E402

GOOD = {"cx": 0.5, "cy": 0.6, "sw": 0.30, "hr": 1.00, "tilt": 0.0, "off": 0.0}


def calibrate(engine, t0=0.0, frames=55, dt=0.2):
    """Feed steady 'good posture' frames until calibration finishes. Returns (out_lines, next_time)."""
    out, t = [], t0
    for _ in range(frames):
        out += engine.update(dict(GOOD), t)
        t += dt
    return out, t


def feed(engine, metrics, t, seconds, dt=0.2):
    out = []
    end = t + seconds
    while t < end:
        out += engine.update(dict(metrics) if metrics else None, t)
        t += dt
    return out, t


# ---------------------------------------------------------------- posture engine
def test_calibration_reports_progress_and_finishes():
    e = dm.PostureEngine(hold=2)
    out, _ = calibrate(e)
    assert "CAL:0" in out
    assert "CAL:done" in out
    assert e.calibrated
    assert abs(e.base["hr"] - 1.0) < 1e-9


def test_sustained_slouch_is_reported_once_then_recovers():
    e = dm.PostureEngine(hold=2)
    _, t = calibrate(e)
    slouch = dict(GOOD, hr=0.70)                     # head sank well past DROP_FRAC
    out, t = feed(e, slouch, t, 6)
    assert out.count("PS:bad") == 1                   # repeats are rate-limited by REPEAT_SECONDS
    out, t = feed(e, GOOD, t, dm.GOOD_RECOVER_SECONDS + 3)
    assert "PS:ok" in out


def test_short_slouch_under_hold_time_is_ignored():
    e = dm.PostureEngine(hold=30)
    _, t = calibrate(e)
    out, _ = feed(e, dict(GOOD, hr=0.70), t, 5)
    assert "PS:bad" not in out


def test_leaving_the_desk_is_away_then_back():
    e = dm.PostureEngine(hold=2)
    _, t = calibrate(e)
    out, t = feed(e, None, t, dm.AWAY_SECONDS + 1)
    assert "PS:away" in out
    out, _ = feed(e, GOOD, t, 1)
    assert "PS:back" in out


def test_deviation_reasons():
    e = dm.PostureEngine()
    e.base = dict(GOOD, ht=None)
    assert e.deviation(dict(GOOD)) == []
    assert "slouch" in e.deviation(dict(GOOD, hr=0.5))
    assert "close" in e.deviation(dict(GOOD, sw=0.5))
    assert "tilt" in e.deviation(dict(GOOD, tilt=20.0))
    assert "lean" in e.deviation(dict(GOOD, off=0.6))


# ---------------------------------------------------------------- landmarks -> metrics
def _lm(x, y, v=1.0):
    return SimpleNamespace(x=x, y=y, visibility=v)


def test_landmarks_to_metrics_upright_person():
    L = [_lm(0.5, 0.5, 0.0) for _ in range(33)]
    L[0] = _lm(0.50, 0.30)                            # nose
    L[11], L[12] = _lm(0.60, 0.60), _lm(0.40, 0.60)   # shoulders
    m = dm.landmarks_to_metrics(L, 640, 480)
    assert m is not None
    assert abs(m["tilt"]) < 1e-6                      # level shoulders
    assert abs(m["off"]) < 1e-6                       # head centred
    assert m["hr"] > 0                                # nose above shoulders


def test_landmarks_low_visibility_returns_none():
    L = [_lm(0.5, 0.5, 0.1) for _ in range(33)]
    assert dm.landmarks_to_metrics(L, 640, 480) is None


# ---------------------------------------------------------------- helpers + protocol
def test_clean_text_is_ascii_and_strips_separators():
    assert dm.clean_text("Café – “Song” | Live", 40) == "Cafe - Song Live"
    assert len(dm.clean_text("x" * 100, 28)) == 28


def test_media_lines():
    assert dm.MediaBridge.lines("playing", "Song", "Artist") == ["MUS:playing", "MT:Song|Artist"]
    assert dm.MediaBridge.lines("none", "", "") == ["MUS:none"]
    assert dm.MediaBridge.lines("setup", "", "") == ["MUS:setup"]


def test_posix_timezones():
    assert dm.posix_for("America/Los_Angeles") == "PST8PDT,M3.2.0,M11.1.0"
    assert dm.posix_for("Asia/Kolkata") == "IST-5:30"
