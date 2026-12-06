"""Procedurally generated textures (numpy + Pillow), cached per name.

Generating textures at start-up means the game never fails because an image
file is missing, and every surface gets a material that reads as a real
material (carpet, concrete, wood grain, brushed metal...) instead of a flat
colour.  Asset files in ``assets/textures/<name>.png`` override the generated
version automatically when present.
"""
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from panda3d.core import SamplerState
from ursina import Texture

from game.config import TEXTURES_DIR

_cache = {}


# ---------------------------------------------------------------------------
# noise helpers
# ---------------------------------------------------------------------------
def _value_noise(size, cells, seed):
    """Smooth tileable value noise in 0..1, shape (size, size)."""
    rng = np.random.default_rng(seed)
    grid = rng.random((cells, cells))
    grid = np.pad(grid, ((0, 1), (0, 1)), mode="wrap")
    lin = np.linspace(0, cells, size, endpoint=False)
    i = lin.astype(int)
    f = lin - i
    f = f * f * (3 - 2 * f)  # smoothstep
    a = grid[np.ix_(i, i)]
    b = grid[np.ix_(i, i + 1)]
    c = grid[np.ix_(i + 1, i)]
    d = grid[np.ix_(i + 1, i + 1)]
    fx = f[None, :]
    fy = f[:, None]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def _fbm(size, seed, octaves=4, base_cells=4):
    out = np.zeros((size, size))
    amp, total = 1.0, 0.0
    for o in range(octaves):
        out += _value_noise(size, base_cells * 2 ** o, seed + o) * amp
        total += amp
        amp *= 0.5
    return out / total


def _tint(gray, low, high):
    """Map a 0..1 array to an RGB image between two colours."""
    low = np.array(low, dtype=float)
    high = np.array(high, dtype=float)
    rgb = low[None, None, :] + (high - low)[None, None, :] * gray[..., None]
    return Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8), "RGB")


# ---------------------------------------------------------------------------
# generators (each returns a PIL image)
# ---------------------------------------------------------------------------
def _carpet():
    n = _fbm(256, 11, 3, 8) * 0.5 + np.random.default_rng(1).random((256, 256)) * 0.5
    return _tint(n, (30, 38, 52), (62, 74, 94))


def _carpet_red():
    n = _fbm(256, 12, 3, 8) * 0.5 + np.random.default_rng(2).random((256, 256)) * 0.5
    return _tint(n, (60, 22, 26), (110, 46, 48))


def _concrete():
    n = _fbm(256, 21, 5, 4)
    speck = (np.random.default_rng(3).random((256, 256)) > 0.985) * -0.25
    return _tint(np.clip(n + speck, 0, 1), (70, 74, 80), (128, 132, 138))


def _floor_tiles():
    n = _fbm(256, 31, 3, 4) * 0.25 + 0.6
    img = _tint(n, (20, 24, 30), (78, 86, 98))
    d = ImageDraw.Draw(img)
    for k in (0, 128):
        d.line([(k, 0), (k, 256)], fill=(12, 14, 18), width=3)
        d.line([(0, k), (256, k)], fill=(12, 14, 18), width=3)
    return img


def _ceiling_tiles():
    rng = np.random.default_rng(41)
    n = 0.75 + rng.random((256, 256)) * 0.18
    img = _tint(n, (60, 62, 66), (205, 208, 212))
    d = ImageDraw.Draw(img)
    for k in (0, 255):
        d.line([(k, 0), (k, 256)], fill=(70, 72, 78), width=4)
        d.line([(0, k), (256, k)], fill=(70, 72, 78), width=4)
    return img


def _wall_panel():
    n = _fbm(256, 51, 3, 2) * 0.15 + 0.75
    img = _tint(n, (40, 46, 58), (110, 118, 134))
    d = ImageDraw.Draw(img)
    d.line([(0, 0), (0, 256)], fill=(48, 52, 62), width=2)
    return img


def _wall_plaster():
    n = _fbm(256, 52, 5, 4) * 0.25 + 0.7
    return _tint(n, (60, 66, 78), (150, 156, 168))


def _wood():
    size = 256
    y, x = np.mgrid[0:size, 0:size]
    warp = _fbm(size, 61, 3, 2) * 6
    rings = np.sin((x / size * 18 + warp) * np.pi) * 0.5 + 0.5
    fine = np.random.default_rng(6).random((size, size)) * 0.15
    n = np.clip(rings * 0.6 + _fbm(size, 62, 2, 8) * 0.3 + fine, 0, 1)
    return _tint(n, (52, 32, 20), (126, 84, 52))


def _wood_light():
    img = _wood()
    arr = np.asarray(img).astype(float) * np.array([1.35, 1.3, 1.25])
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def _metal():
    rng = np.random.default_rng(7)
    streaks = rng.random((256, 1)) * np.ones((1, 256))
    streaks = np.asarray(Image.fromarray((streaks * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8))) / 255
    n = streaks * 0.35 + _fbm(256, 71, 3, 4) * 0.25 + 0.4
    return _tint(np.clip(n, 0, 1), (70, 76, 86), (170, 178, 190))


def _dark_metal():
    img = _metal()
    arr = np.asarray(img).astype(float) * 0.45
    return Image.fromarray(arr.astype(np.uint8))


def _fabric():
    size = 128
    y, x = np.mgrid[0:size, 0:size]
    weave = ((x // 2 + y // 2) % 2) * 0.15
    n = weave + np.random.default_rng(8).random((size, size)) * 0.25 + 0.5
    return _tint(np.clip(n, 0, 1), (24, 28, 36), (60, 66, 80))


def _leather():
    n = _fbm(128, 81, 4, 8)
    return _tint(n, (18, 16, 18), (54, 46, 44))


def _cork():
    rng = np.random.default_rng(9)
    n = _fbm(256, 91, 3, 16) * 0.5 + rng.random((256, 256)) * 0.5
    return _tint(n, (110, 72, 38), (190, 140, 84))


def _paper(lines=14, seed=0, stamp=None):
    rng = random.Random(seed)
    img = Image.new("RGB", (256, 330), (232, 228, 216))
    d = ImageDraw.Draw(img)
    d.rectangle([16, 14, 120, 24], fill=(40, 46, 70))
    y = 44
    for _ in range(lines):
        w = rng.randint(120, 222)
        d.rectangle([16, y, 16 + w, y + 4], fill=(90, 92, 100))
        y += 18
    if stamp:
        d.rectangle([150, 260, 240, 300], outline=(180, 40, 40), width=3)
        d.text((158, 274), stamp, fill=(180, 40, 40))
    return img


def _screen(seed=0, accent=(64, 200, 255)):
    rng = random.Random(seed)
    img = Image.new("RGB", (256, 160), (6, 14, 26))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 256, 14], fill=(18, 40, 70))
    y = 22
    for _ in range(7):
        w = rng.randint(40, 200)
        col = accent if rng.random() < 0.3 else (90, 130, 170)
        d.rectangle([10, y, 10 + w, y + 5], fill=col)
        y += 12
    # small graph
    pts = [(150 + i * 10, 140 - rng.randint(5, 50)) for i in range(10)]
    d.line(pts, fill=accent, width=2)
    return img


def _server_front():
    img = Image.new("RGB", (128, 256), (14, 16, 20))
    d = ImageDraw.Draw(img)
    rng = random.Random(4)
    for row in range(16):
        y = 4 + row * 16
        d.rectangle([6, y, 122, y + 12], fill=(30, 34, 40), outline=(50, 54, 62))
        for k in range(rng.randint(2, 6)):
            x = 12 + k * 8
            col = rng.choice([(60, 255, 120), (64, 200, 255), (255, 170, 40), (60, 255, 120)])
            d.rectangle([x, y + 4, x + 3, y + 7], fill=col)
        for k in range(10):
            d.line([(70 + k * 5, y + 2), (70 + k * 5, y + 10)], fill=(20, 22, 26))
    return img


def _window_night():
    """City skyline at night, seen through office windows."""
    size_w, size_h = 512, 256
    img = Image.new("RGB", (size_w, size_h), (8, 12, 26))
    d = ImageDraw.Draw(img)
    # sky gradient
    for y in range(size_h):
        t = y / size_h
        d.line([(0, y), (size_w, y)], fill=(int(10 + 20 * t), int(16 + 22 * t), int(36 + 30 * t)))
    rng = random.Random(5)
    x = 0
    while x < size_w:
        w = rng.randint(30, 70)
        h = rng.randint(60, 200)
        d.rectangle([x, size_h - h, x + w, size_h], fill=(14, 18, 28))
        for wy in range(size_h - h + 6, size_h - 4, 9):
            for wx in range(x + 4, x + w - 4, 7):
                if rng.random() < 0.28:
                    c = rng.choice([(255, 210, 140), (190, 220, 255), (255, 240, 200)])
                    d.rectangle([wx, wy, wx + 3, wy + 4], fill=c)
        x += w + rng.randint(2, 10)
    return img


def _whiteboard():
    img = Image.new("RGB", (256, 160), (226, 230, 234))
    d = ImageDraw.Draw(img)
    rng = random.Random(3)
    for _ in range(6):
        x, y = rng.randint(10, 180), rng.randint(10, 120)
        d.rectangle([x, y, x + rng.randint(30, 60), y + 3], fill=(40, 70, 160))
    d.ellipse([150, 60, 230, 130], outline=(180, 50, 50), width=3)
    return img


def _keycard_panel():
    img = Image.new("RGB", (64, 96), (20, 22, 28))
    d = ImageDraw.Draw(img)
    d.rectangle([12, 12, 52, 50], fill=(30, 50, 70))
    d.ellipse([26, 64, 38, 76], fill=(60, 255, 140))
    return img


def _rug():
    n = _fbm(256, 101, 3, 8) * 0.3 + 0.5
    img = _tint(n, (26, 34, 54), (52, 64, 92))
    d = ImageDraw.Draw(img)
    d.rectangle([12, 12, 244, 244], outline=(150, 120, 70), width=4)
    return img


def _marble():
    size = 256
    y, x = np.mgrid[0:size, 0:size]
    warp = _fbm(size, 111, 5, 3) * 8
    veins = np.abs(np.sin((x + y) / size * 6 + warp))
    n = 0.75 + (veins ** 0.2) * 0.25
    return _tint(n, (40, 44, 52), (196, 200, 208))


def _glass():
    return Image.new("RGB", (8, 8), (150, 190, 220))


def _white():
    return Image.new("RGB", (8, 8), (255, 255, 255))


_GENERATORS = {
    "carpet": _carpet,
    "carpet_red": _carpet_red,
    "concrete": _concrete,
    "floor_tiles": _floor_tiles,
    "ceiling_tiles": _ceiling_tiles,
    "wall_panel": _wall_panel,
    "wall_plaster": _wall_plaster,
    "wood": _wood,
    "wood_light": _wood_light,
    "metal": _metal,
    "dark_metal": _dark_metal,
    "fabric": _fabric,
    "leather": _leather,
    "cork": _cork,
    "paper": _paper,
    "screen": _screen,
    "server_front": _server_front,
    "window_night": _window_night,
    "whiteboard": _whiteboard,
    "keycard_panel": _keycard_panel,
    "rug": _rug,
    "marble": _marble,
    "glass": _glass,
    "white": _white,
}


def _to_texture(img, repeat=True):
    tex = Texture(img.convert("RGBA"))
    t = tex._texture
    t.setMinfilter(SamplerState.FT_linear_mipmap_linear)
    t.setMagfilter(SamplerState.FT_linear)
    t.setAnisotropicDegree(4)
    mode = SamplerState.WM_repeat if repeat else SamplerState.WM_clamp
    t.setWrapU(mode)
    t.setWrapV(mode)
    return tex


def get(name, **params):
    """Return an Ursina Texture for ``name`` (cached).

    ``params`` are forwarded to the generator (e.g. paper(seed=3, stamp='SECRET'))
    and form part of the cache key.
    """
    key = (name, tuple(sorted(params.items())))
    if key in _cache:
        return _cache[key]
    override = TEXTURES_DIR / f"{name}.png"
    if not params and override.exists():
        img = Image.open(override)
    else:
        gen = _GENERATORS.get(name, _white)
        img = gen(**params) if params else gen()
    tex = _to_texture(img, repeat=name not in ("paper", "screen", "window_night", "whiteboard"))
    _cache[key] = tex
    return tex


def image(name, **params):
    """Return the raw PIL image (used by the UI for document close-ups)."""
    gen = _GENERATORS.get(name, _white)
    return gen(**params) if params else gen()
