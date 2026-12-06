"""World clock: lets the game freeze the 3D world (pause, menus) while UI keeps animating.

Every world animation multiplies by ``world_dt()`` instead of ``time.dt``.
"""
from ursina import time

_state = {"running": True, "elapsed": 0.0}


def set_running(value: bool):
    _state["running"] = bool(value)


def is_running():
    return _state["running"]


def world_dt():
    return time.dt if _state["running"] else 0.0


def tick():
    """Called once per frame by the game manager."""
    _state["elapsed"] += world_dt()


def elapsed():
    return _state["elapsed"]
