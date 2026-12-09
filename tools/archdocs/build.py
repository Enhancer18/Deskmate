"""Builds every diagram used by docs/ARCHITECTURE.md into assets/diagrams/architecture/ (light + dark).

    python tools/archdocs/build.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import diagrams_a as A  # noqa: E402
import diagrams_b as B  # noqa: E402
import diagrams_c as C  # noqa: E402
import diagrams_d as D  # noqa: E402
from ds import ROOT  # noqa: E402

OUT = os.path.join(ROOT, "assets", "diagrams", "architecture")
DIAGRAMS = {
    "header": A.header, "system-overview": A.system_overview, "availability": A.availability,
    "firmware-loop": A.firmware_loop, "rendering-pipeline": A.rendering_pipeline, "screen-navigation": A.screen_navigation,
    "reminder-scheduler": B.reminder_scheduler, "reminder-priority": B.reminder_priority,
    "reminder-escalation": B.reminder_escalation, "reminder-states": B.reminder_states,
    "focus-techniques": B.focus_techniques, "focus-pomodoro": B.pomodoro_cycle, "focus-lifecycle": B.focus_lifecycle,
    "persistence": B.persistence,
    "companion-workers": C.companion_workers, "serial-handshake": C.serial_handshake, "reconnection": C.reconnection,
    "weather-pipeline": C.weather_pipeline, "voice-pipeline": C.voice_pipeline, "media-fallback": C.media_fallback,
    "camera-lifecycle": C.camera_lifecycle,
    "posture-landmarks": D.posture_landmarks, "posture-pipeline": D.posture_pipeline, "posture-thresholds": D.posture_thresholds,
    "posture-temporal-filtering": D.posture_temporal, "posture-ema": D.posture_ema, "posture-presence": D.posture_presence,
}

def build_markdown():
    """docs/ARCHITECTURE.md = ARCHITECTURE.src.md with {{pic:name|alt}} expanded to light/dark <picture> blocks."""
    import re
    src = open(os.path.join(os.path.dirname(__file__), "ARCHITECTURE.src.md"), encoding="utf-8").read()

    def pic(m):
        name, alt = m.group(1), m.group(2).replace('"', "&quot;")
        return (f'<picture>\n  <source media="(prefers-color-scheme: dark)" srcset="../assets/diagrams/architecture/{name}-dark.svg">\n'
                f'  <img src="../assets/diagrams/architecture/{name}-light.svg" width="100%" alt="{alt}">\n</picture>')

    out = re.sub(r"\{\{pic:([a-z0-9-]+)\|(.+?)\}\}", pic, src)
    head = "<!-- Generated from tools/archdocs/ARCHITECTURE.src.md by tools/archdocs/build.py --md. Edit the source, then rebuild. -->\n"
    open(os.path.join(ROOT, "docs", "ARCHITECTURE.md"), "w", encoding="utf-8").write(head + out)
    print("docs/ARCHITECTURE.md written")


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if "--md" in sys.argv:
        build_markdown()
        sys.exit(0)
    only = sys.argv[1:]
    for name, fn in DIAGRAMS.items():
        if only and name not in only:
            continue
        for theme in ("light", "dark"):
            with open(os.path.join(OUT, f"{name}-{theme}.svg"), "w", encoding="utf-8") as f:
                f.write(fn(theme))
    print(len(DIAGRAMS), "diagrams →", OUT)
