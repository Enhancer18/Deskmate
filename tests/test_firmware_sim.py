"""Behaviour tests that run the REAL firmware (firmware/DESKMATE/DESKMATE.ino) on the host.

Build the simulator first:  make -C simulator native
Tests are skipped automatically if the library hasn't been built.
"""
import datetime as dt
import os
import sys

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "simulator", "native"))
LIB = os.path.join(ROOT, "simulator", "native", "build", "libdeskmate.so")
pytestmark = pytest.mark.skipif(not os.path.exists(LIB), reason="run `make -C simulator native` first")

if os.path.exists(LIB):
    from deskmate_sim import DEMO_LOCAL, TAP, Sim

MIN = 60_000


def says(sim, needle):
    return [x for x in sim.log if needle in x]


def test_boot_handshake():
    s = Sim(link=False)
    assert "EVT:hello" in s.log
    s.send("HELLO")
    s.run(200)
    for line in ("EVT:sound:1", "EVT:phone:0", "EVT:mode:home", "EVT:cam:off", "EVT:need"):
        assert line in s.log


def test_water_reminder_escalates_three_times_then_is_missed():
    s = Sim(DEMO_LOCAL)
    t0 = s.t
    s.until("EVT:say:Time to drink some water!")
    assert 3 * MIN - 1000 <= s.t - t0 <= 3 * MIN + 1500          # demo preset: water every 3 minutes
    s.until("EVT:say:Hey, a gentle reminder. Time to drink some water!")
    s.until("EVT:sayx:angry|Hey! I asked three times.")
    s.until("EVT:missed:water")                                   # no answer after the third ask


def test_done_resets_to_friendly():
    s = Sim(DEMO_LOCAL)
    s.until("EVT:say:Time to drink")
    s.until("EVT:say:Hey, a gentle")
    s.tap(*TAP["rem_done"])
    assert "EVT:ack:water" in s.log
    n = len(s.log)
    s.until("water!")                                             # the next water reminder...
    water = [x for x in s.log[n:] if "water!" in x and x.startswith("EVT:say")]
    assert water[0] == "EVT:say:Time to drink some water!"       # ...starts friendly again


def test_focus_session_uses_banner_not_overlay():
    s = Sim(DEMO_LOCAL)
    s.tap(*TAP["more"])
    s.tap(*TAP["tile_lock"])
    s.tap(*TAP["lock_row1"])                                      # Deep Work
    s.tap(*TAP["lock_start"])
    assert "EVT:focus_start:Deep Work" in s.log
    s.until("EVT:say:Time to drink")
    # the timer screen is still visible (Pause / Exit buttons) and a small banner sits at the bottom
    s.tap(*TAP["lock_exit"])
    s.run(200)
    s.tap(*TAP["dlg_keep"])
    s.until("EVT:focus_done", max_ms=60 * MIN)


def test_camera_only_requested_in_work_mode_and_released_on_exit():
    s = Sim(DEMO_LOCAL)
    s.tap(*TAP["more"])
    s.tap(*TAP["tile_work"])
    assert "EVT:mode:work" in s.log
    assert "EVT:cam:on" not in s.log                              # nothing until the user allows it
    s.tap(*TAP["allow_cam"])
    assert "EVT:cam:on" in s.log
    s.send("CAM:on")
    s.send("CAL:done")
    s.run(300)
    s.tap(*TAP["cal_continue"])
    s.tap(*TAP["work_home"])
    assert s.log[-1] in ("EVT:cam:off",) or "EVT:cam:off" in s.log[-4:]


def test_world_clock_time_zones_follow_dst():
    # The robot computes the world clock itself from POSIX TZ rules; check the host TZ engine against zoneinfo.
    import ctypes
    from zoneinfo import ZoneInfo

    class TM(ctypes.Structure):
        _fields_ = [(n, ctypes.c_int) for n in ("sec", "min", "hour", "mday", "mon", "year", "wday", "yday", "isdst")] + \
                   [("_pad", ctypes.c_int), ("gmtoff", ctypes.c_long), ("zone", ctypes.c_void_p)]      # glibc's struct tm

    s = Sim(link=False)
    L = s.L
    L.dm_localtime_r.argtypes = [ctypes.POINTER(ctypes.c_long), ctypes.POINTER(TM)]
    cases = {"PST8PDT,M3.2.0,M11.1.0": "America/Los_Angeles", "IST-5:30": "Asia/Kolkata", "ICT-7": "Asia/Bangkok",
             "CET-1CEST,M3.5.0,M10.5.0/3": "Europe/Berlin", "CST6CDT,M3.2.0,M11.1.0": "America/Chicago"}
    for rule, iana in cases.items():
        L.dm_setenv(b"TZ", rule.encode(), 1)
        L.dm_tzset()
        t = int(dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc).timestamp())
        while t < int(dt.datetime(2027, 1, 1, tzinfo=dt.timezone.utc).timestamp()):
            tm = TM()
            L.dm_localtime_r(ctypes.byref(ctypes.c_long(t)), ctypes.byref(tm))
            ref = dt.datetime.fromtimestamp(t, ZoneInfo(iana))
            assert (tm.year + 1900, tm.mon + 1, tm.mday, tm.hour, tm.min) == (ref.year, ref.month, ref.day, ref.hour, ref.minute), (rule, ref)
            t += 3 * 3600 + 17 * 60                                   # ~3 h steps cover every DST switch


def test_robot_keeps_working_without_laptop():
    s = Sim(link=False)
    s.until("EVT:say:Time to drink")                              # reminders run on the robot's own timer
