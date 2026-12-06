"""Global configuration: paths, palette, key bindings and tuning constants.

Everything that a designer might want to tweak lives here so the rest of the
code base never hardcodes a colour, a key or a file path.
"""
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths (pathlib keeps them valid on Windows regardless of working directory)
# ---------------------------------------------------------------------------
ROOT_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT_DIR / "assets"
MODELS_DIR = ASSETS_DIR / "models"
TEXTURES_DIR = ASSETS_DIR / "textures"
FONTS_DIR = ASSETS_DIR / "fonts"
AUDIO_DIR = ASSETS_DIR / "audio"
SAVE_DIR = ROOT_DIR / "saves"
SCREENSHOT_DIR = ROOT_DIR / "docs" / "screenshots"
GENERATED_TEX_DIR = TEXTURES_DIR / "_generated"

GAME_TITLE = "OPERATION: PHANTOM"
SAVE_VERSION = 1

# ---------------------------------------------------------------------------
# Palette (RGB 0-255). Dark navy / charcoal world, cyan + amber accents.
# ---------------------------------------------------------------------------
PALETTE = {
    "bg_deep": (8, 12, 20),
    "navy": (16, 26, 44),
    "panel": (14, 20, 32),
    "panel_edge": (52, 78, 110),
    "charcoal": (38, 42, 50),
    "muted_blue": (70, 96, 128),
    "text": (226, 234, 244),
    "text_dim": (140, 156, 178),
    "accent": (64, 200, 255),       # interactive / selection
    "accent_warm": (255, 176, 64),  # clues / important
    "success": (90, 220, 150),
    "danger": (255, 92, 92),
}

# ---------------------------------------------------------------------------
# Controls
# ---------------------------------------------------------------------------
KEYS = {
    "forward": "w",
    "back": "s",
    "left": "a",
    "right": "d",
    "sprint": "shift",
    "interact": "e",
    "case_file": "tab",
    "board": "b",
    "objectives": "o",
    "pause": "escape",
    "help": "f1",
}

# ---------------------------------------------------------------------------
# Tuning
# ---------------------------------------------------------------------------
PLAYER_WALK_SPEED = 3.2
PLAYER_RUN_SPEED = 5.6
PLAYER_TURN_SPEED = 10.0
PLAYER_RADIUS = 0.35
PLAYER_HEIGHT = 1.8

CAMERA_MIN_DIST = 2.2
CAMERA_MAX_DIST = 9.0
CAMERA_DEFAULT_DIST = 5.0
CAMERA_PITCH_MIN = -35
CAMERA_PITCH_MAX = 70
CAMERA_HEIGHT = 1.55

INTERACT_RANGE = 2.4
INTERACT_CONE_DEG = 70

MAX_SCENE_LIGHTS = 8
