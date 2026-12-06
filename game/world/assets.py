"""Model loading with graceful fallback.

``furniture(name)`` loads a Kenney OBJ model, normalises it (centred on X/Z,
standing on y = 0, scaled to metres) and converts its MTL material colours to
flat vertex colours so the custom shader can light it.  If the file is
missing or fails to load, ``None`` is returned and callers build a procedural
stand-in instead – the game never crashes because of a missing asset.
"""
from panda3d.core import (Filename, MaterialAttrib, ColorAttrib, TextureAttrib, NodePath)
from ursina import Entity, Vec3, color

from game.config import MODELS_DIR
from game.world.agency_shader import agency_shader

KENNEY_DIR = MODELS_DIR / "kenney_furniture"
KENNEY_SCALE = 0.2          # Kenney furniture units -> metres
_warned = set()
_missing = []


def _materials_to_colors(np):
    """Replace MaterialAttrib (Kd colour) with a flat ColorAttrib on every Geom."""
    for gn_path in np.findAllMatches("**/+GeomNode"):
        gn = gn_path.node()
        for i in range(gn.getNumGeoms()):
            state = gn.getGeomState(i)
            mat_attrib = state.getAttrib(MaterialAttrib)
            if mat_attrib and mat_attrib.getMaterial():
                m = mat_attrib.getMaterial()
                c = m.getDiffuse() if m.hasDiffuse() else m.getBaseColor()
                state = state.removeAttrib(MaterialAttrib).setAttrib(ColorAttrib.makeFlat(c))
                gn.setGeomState(i, state)


def load_raw(path):
    from ursina import application  # noqa: F401  (ensures base exists)
    import builtins
    loader = builtins.loader  # Panda3D global loader created by ShowBase
    try:
        np = loader.loadModel(Filename.fromOsSpecific(str(path)))
    except Exception:
        return None
    return np


def furniture(name, scale=KENNEY_SCALE, tint=None, **entity_kwargs):
    """Return an Entity holding the normalised Kenney model, or None if unavailable."""
    path = KENNEY_DIR / f"{name}.obj"
    if not path.exists():
        if name not in _warned:
            print(f"[assets] missing model {path.name}; using procedural fallback")
            _warned.add(name)
            _missing.append(name)
        return None
    raw = load_raw(path)
    if raw is None:
        return None
    _materials_to_colors(raw)
    holder = NodePath("kenney_" + name)
    raw.reparentTo(holder)
    raw.setScale(scale)
    lo, hi = raw.getTightBounds(holder)
    raw.setPos(-(lo.x + hi.x) / 2, -lo.y, -(lo.z + hi.z) / 2)
    holder.flattenStrong()
    e = Entity(model=holder, shader=agency_shader, **entity_kwargs)
    if tint is not None:
        e.color = tint
    e.set_shader_input("specular_strength", 0.25)
    e.set_shader_input("shininess", 24)
    e.mat_params = (0.25, 24, (0, 0, 0))
    e.setTransparency(0)
    return e


def furniture_size(name, scale=KENNEY_SCALE):
    """Footprint (sx, sy, sz) in metres of a Kenney model after normalisation."""
    raw = load_raw(KENNEY_DIR / f"{name}.obj")
    if raw is None:
        return None
    lo, hi = raw.getTightBounds()
    return Vec3(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z) * scale


def missing_assets():
    return list(_missing)
