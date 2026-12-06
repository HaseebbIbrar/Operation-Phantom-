"""Scripted test driver: runs the real game and feeds it a sequence of actions.

    python tools/autoplay.py <script> [--size 1280x720]

A script is a Python list of steps defined in tools/autoplay_scripts.py.  Each
step runs after a number of frames; screenshots go to docs/screenshots/_tmp/.
This exercises the same code paths as a player (manager.input, interaction,
UI layers) and is used for the testing log in docs/TESTING.md.
"""
import os
import sys
import time as _t
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from ursina import Ursina, application, window, color, time, Entity  # noqa: E402
from panda3d.core import Filename  # noqa: E402

name = sys.argv[1]
OUT = ROOT / "docs" / "screenshots" / "_tmp"
OUT.mkdir(parents=True, exist_ok=True)

app = Ursina(title="autoplay", size=(1280, 720), development_mode=False, vsync=False,
             window_type=os.environ.get("PHANTOM_WINDOW", "onscreen"))
application.asset_folder = ROOT
window.color = color.rgb(0.02, 0.03, 0.05)
window.exit_button.visible = False

import tools.autoplay_scripts as scripts  # noqa: E402
from game.manager import GameManager  # noqa: E402
from game import save_system  # noqa: E402

# isolate test saves from the player's saves
save_system_dir = ROOT / "saves" / "_autoplay"
import game.config as cfg  # noqa: E402
cfg.SAVE_DIR = save_system_dir
save_system.SAVE_DIR = save_system_dir
if "--keep" not in sys.argv:
    for f in save_system_dir.glob("*.json"):
        f.unlink()

manager = GameManager()
steps = list(getattr(scripts, name)(manager))
state = {"frame": 0, "wait": 30, "i": 0, "t0": _t.time(), "frames": 0, "fps_t": _t.time()}
log = []


def shot(tag):
    path = OUT / f"{name}_{tag}.png"
    app.win.saveScreenshot(Filename.fromOsSpecific(str(path)))
    log.append(f"screenshot {path.name}")


class Driver(Entity):
    def update(self):
        state["frame"] += 1
        state["frames"] += 1
        if state["wait"] > 0:
            state["wait"] -= 1
            return
        if state["i"] >= len(steps):
            print("\n".join(log))
            print("AUTOPLAY DONE", name)
            application.quit()
            return
        step = steps[state["i"]]
        state["i"] += 1
        kind = step[0]
        try:
            if kind == "wait":
                state["wait"] = step[1]
            elif kind == "key":
                manager.input(step[1])
                state["wait"] = step[2] if len(step) > 2 else 5
            elif kind == "call":
                r = step[1]()
                if r is not None:
                    log.append(f"call -> {r}")
                state["wait"] = step[2] if len(step) > 2 else 5
            elif kind == "shot":
                shot(step[1])
                state["wait"] = 2
            elif kind == "log":
                log.append(str(step[1]() if callable(step[1]) else step[1]))
            elif kind == "fps":
                n, dt = state["frames"], _t.time() - state["fps_t"]
                log.append(f"fps {n / dt:.1f}")
            elif kind == "fps_reset":
                state["frames"], state["fps_t"] = 0, _t.time()
            elif kind == "assert":
                ok = step[1]()
                log.append(("PASS " if ok else "FAIL ") + step[2])
        except Exception as exc:  # report and continue so one failure doesn't hide others
            import traceback
            log.append(f"ERROR in step {state['i'] - 1} {step[0]}: {exc!r}")
            traceback.print_exc()


Driver()
app.run()
