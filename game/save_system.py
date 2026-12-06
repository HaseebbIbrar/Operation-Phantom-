"""Save / load of progress and settings (JSON in the project's ``saves`` folder).

* Writes go to a temporary file first and are then renamed, so a crash
  during saving can never leave a half-written save.
* Loading validates the schema version and structure; a corrupt or
  incompatible save returns ``None`` with a reason, and the main menu offers
  to start a new game instead of crashing.
"""
import json
import os
from dataclasses import dataclass, asdict, field

from game.config import SAVE_DIR, SAVE_VERSION
from game.core.state import Progress

PROGRESS_FILE = "progress.json"
SETTINGS_FILE = "settings.json"


@dataclass
class Settings:
    mouse_sensitivity: float = 1.0
    invert_y: bool = False
    master_volume: float = 0.8
    music_volume: float = 0.5
    shadows: bool = True
    fullscreen: bool = False
    text_scale: float = 1.0
    show_hints: bool = True

    @classmethod
    def from_dict(cls, d):
        s = cls()
        for k, v in d.items():
            if not hasattr(s, k):
                continue                       # ignore unknown keys
            default = getattr(s, k)
            if isinstance(default, bool):
                if isinstance(v, bool):
                    setattr(s, k, v)
            elif isinstance(v, (int, float)) and not isinstance(v, bool):
                setattr(s, k, float(v))
        s.mouse_sensitivity = min(3.0, max(0.2, float(s.mouse_sensitivity)))
        s.text_scale = min(1.4, max(0.8, float(s.text_scale)))
        s.master_volume = min(1.0, max(0.0, float(s.master_volume)))
        s.music_volume = min(1.0, max(0.0, float(s.music_volume)))
        return s


def _path(name, folder=None):
    return (folder or SAVE_DIR) / name


def _atomic_write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, path)


def save_progress(progress: Progress, folder=None):
    _atomic_write(_path(PROGRESS_FILE, folder), {"version": SAVE_VERSION, "progress": progress.to_dict()})


def load_progress(folder=None):
    """Return (Progress or None, error message or '')."""
    path = _path(PROGRESS_FILE, folder)
    if not path.exists():
        return None, ""
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if data.get("version") != SAVE_VERSION:
            return None, "The save file is from an incompatible version."
        p = Progress.from_dict(data["progress"])
        if not isinstance(p.collected, list) or not 1 <= p.mission <= 4:
            return None, "The save file is damaged."
        return p, ""
    except (OSError, ValueError, KeyError, TypeError):
        return None, "The save file could not be read (it may be damaged)."


def has_save(folder=None):
    return _path(PROGRESS_FILE, folder).exists()


def delete_progress(folder=None):
    path = _path(PROGRESS_FILE, folder)
    if path.exists():
        path.unlink()


def save_settings(settings: Settings, folder=None):
    _atomic_write(_path(SETTINGS_FILE, folder), asdict(settings))


def load_settings(folder=None):
    path = _path(SETTINGS_FILE, folder)
    try:
        with open(path, "r", encoding="utf-8") as f:
            return Settings.from_dict(json.load(f))
    except (OSError, ValueError, TypeError):
        return Settings()
