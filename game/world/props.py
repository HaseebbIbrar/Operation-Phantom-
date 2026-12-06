"""Prop library: furniture and investigation objects.

Each builder takes the ``Level`` (so it can add collision and use the static
merge) and returns the root Entity.  Kenney CC0 models are used where they
exist; every Kenney call has a procedural fallback so a missing file never
breaks a level.
"""
from ursina import Entity, Vec3, color

from game.world import assets, materials
from game.world.geometry import (box_mesh, rounded_box_mesh, cylinder_mesh, vertical_quad,
                                 ellipsoid_mesh, quad_mesh, cone_mesh)
from game.world.level_base import rgb

M = materials.get


def _kenney(level, name, pos, rot=0, static=True, tint=None, collide=None, parent=None, scale=assets.KENNEY_SCALE):
    """Place a Kenney model; returns entity or None. collide=(sx, sz, height) or None."""
    e = assets.furniture(name, scale=scale, tint=tint, position=pos, rotation_y=rot,
                         parent=parent or (level.static if static else level.dynamic))
    if e is not None and collide:
        sx, sz, h = collide
        if rot % 180 == 90:
            sx, sz = sz, sx
        level.collision.add_box((pos[0], h / 2, pos[2]), (sx, h, sz))
    return e


# ====================================================================== furniture
def desk(level, pos, rot=0, monitor=True, screen_seed=0, chair=True, static=True):
    """Office desk with monitor/keyboard/chair. Facing: user sits at -Z side when rot=0."""
    x, y, z = pos
    root = Entity(parent=level.static if static else level.dynamic, position=pos, rotation_y=rot)
    d = _kenney(level, "desk", (0, 0, 0), parent=root)
    if d is None:
        level.make(rounded_box_mesh(1.45, 0.05, 0.75, 0.02, 1.5), (0, 0.74, 0), texture=M("wood"),
                   parent=root, spec=0.5, shininess=48)
        for sx in (-0.65, 0.65):
            level.make(box_mesh(0.05, 0.72, 0.65), (sx, 0.36, 0), texture=M("dark_metal"), parent=root)
    if monitor:
        terminal_screen(level, (0, 0.77, 0.18), 0, parent=root, seed=screen_seed)
        if _kenney(level, "computerKeyboard", (0, 0.77, -0.12), 180, parent=root) is None:
            level.make(box_mesh(0.45, 0.02, 0.15), (0, 0.78, -0.12), col=rgb(30, 32, 36), parent=root)
    if chair:
        if _kenney(level, "chairDesk", (0.05, 0, -0.62), 180, parent=root, tint=rgb(70, 76, 92)) is None:
            level.make(rounded_box_mesh(0.5, 0.08, 0.5, 0.05), (0, 0.48, -0.6), texture=M("fabric"), parent=root)
    # collision for the desk footprint (world space)
    w, dpt = (1.47, 0.8) if rot % 180 == 0 else (0.8, 1.47)
    level.collision.add_box((x, 0.38, z), (w, 0.76, dpt), blocks_camera=False)
    return root


def terminal_screen(level, pos, rot=0, parent=None, seed=0, accent=(64, 200, 255), size=(0.62, 0.38), static=True):
    """Monitor with an emissive procedurally generated screen."""
    root = Entity(parent=parent or (level.static if static else level.dynamic), position=pos, rotation_y=rot)
    sw, sh = size
    level.make(rounded_box_mesh(sw + 0.04, sh + 0.04, 0.04, 0.01), (0, 0.12 + sh / 2, 0), col=rgb(22, 24, 28),
               parent=root, spec=0.6, shininess=64)
    level.make(box_mesh(0.05, 0.12, 0.05), (0, 0.06, 0.02), col=rgb(30, 32, 36), parent=root)
    level.make(box_mesh(0.22, 0.015, 0.16), (0, 0.007, 0.02), col=rgb(30, 32, 36), parent=root)
    level.make(vertical_quad(sw, sh), (0, 0.12 + sh / 2, -0.022), texture=M("screen", seed=seed, accent=accent),
               col=color.black, emission=(0.75, 0.85, 1.0), parent=root, spec=0.9, shininess=90)
    return root


def server_rack(level, pos, rot=0):
    x, y, z = pos
    root = Entity(parent=level.static, position=pos, rotation_y=rot)
    level.make(box_mesh(0.62, 2.1, 0.9), (0, 1.05, 0), texture=M("dark_metal"), parent=root, spec=0.4, shininess=40)
    level.make(vertical_quad(0.52, 1.9), (0, 1.05, -0.452), texture=M("server_front"), col=color.white,
               emission=(0.35, 0.4, 0.45), parent=root)
    w, d = (0.62, 0.9) if rot % 180 == 0 else (0.9, 0.62)
    level.collision.add_box((x, 1.05, z), (w, 2.1, d))
    return root


def bookcase(level, pos, rot=0, wide=True):
    name = "bookcaseClosedWide" if wide else "bookcaseOpen"
    e = _kenney(level, name, pos, rot, collide=(1.6 if wide else 0.9, 0.5, 1.6), scale=0.24)
    if e is None:
        e = level.block((pos[0], 0.9, pos[2]), (1.6, 1.8, 0.45), texture=M("wood"))
    return e


def plant(level, pos, kind="pottedPlant"):
    e = _kenney(level, kind, pos, collide=(0.4, 0.4, 1.0))
    if e is None:
        level.make(cylinder_mesh(0.2, 0.45), pos, col=rgb(60, 50, 44))
        level.make(ellipsoid_mesh(), (pos[0], 0.85, pos[2]), col=rgb(40, 90, 50), scale=(0.6, 0.8, 0.6))
        level.collision.add_box((pos[0], 0.5, pos[2]), (0.4, 1, 0.4))
    return e


def sofa(level, pos, rot=0):
    e = _kenney(level, "loungeSofa", pos, rot, tint=rgb(70, 80, 110), collide=(1.96, 0.82, 0.9))
    if e is None:
        level.block((pos[0], 0.4, pos[2]), (1.9, 0.8, 0.8), texture=M("leather"))
    return e


def coffee_table(level, pos, rot=0):
    if _kenney(level, "tableCoffeeGlass", pos, rot, collide=(1.2, 0.7, 0.45)) is None:
        level.block((pos[0], 0.22, pos[2]), (1.2, 0.44, 0.7), texture=M("wood"))


def floor_lamp(level, pos):
    if _kenney(level, "lampSquareFloor", pos, collide=(0.3, 0.3, 1.7)) is None:
        level.make(cylinder_mesh(0.03, 1.6), pos, col=rgb(40, 40, 44))
    level.make(box_mesh(0.22, 0.02, 0.22), (pos[0], 1.62, pos[2]), col=color.white, emission=(1, 0.8, 0.5))


def reception_desk(level, pos, length=3.0, rot=0):
    x, y, z = pos
    root = Entity(parent=level.static, position=pos, rotation_y=rot)
    level.make(rounded_box_mesh(length, 1.05, 0.7, 0.08, 1.0), (0, 0.525, 0), texture=M("wood"), parent=root,
               spec=0.5, shininess=48)
    level.make(box_mesh(length + 0.1, 0.05, 0.85), (0, 1.07, 0.05), texture=M("marble"), parent=root,
               spec=0.9, shininess=96)
    level.make(box_mesh(length * 0.8, 0.04, 0.02), (0, 0.85, -0.36), col=color.white,
               emission=(0.2, 0.65, 0.9), parent=root)
    w, d = (length, 0.85) if rot % 180 == 0 else (0.85, length)
    level.collision.add_box((x, 0.55, z), (w, 1.1, d), blocks_camera=False)
    return root


def ceiling_light(level, pos, size=(1.2, 0.3), warm=False):
    """Emissive light panel – reads as a light source without costing a shader light."""
    em = (1.0, 0.92, 0.8) if warm else (0.85, 0.92, 1.0)
    level.make(box_mesh(size[0], 0.04, size[1]), pos, col=color.white, emission=em, spec=0)


def wall_screen(level, pos, rot, size=(1.6, 0.9), seed=3, accent=(64, 200, 255)):
    root = Entity(parent=level.static, position=pos, rotation_y=rot)
    level.make(box_mesh(size[0] + 0.06, size[1] + 0.06, 0.05), (0, 0, 0.02), col=rgb(16, 18, 22), parent=root)
    level.make(vertical_quad(*size), (0, 0, -0.01), texture=M("screen", seed=seed, accent=accent),
               col=color.black, emission=(0.8, 0.9, 1.0), parent=root)
    return root


def whiteboard(level, pos, rot):
    root = Entity(parent=level.static, position=pos, rotation_y=rot)
    level.make(box_mesh(1.9, 1.1, 0.04), (0, 0, 0.02), col=rgb(150, 155, 160), parent=root)
    level.make(vertical_quad(1.8, 1.0), (0, 0, -0.005), texture=M("whiteboard"), col=color.white, parent=root,
               emission=(0.1, 0.1, 0.1))
    return root


def window_strip(level, x0, x1, z, sill=0.9, top=2.6, facing="south"):
    """Skyline seen through a window band on a horizontal wall (wall built with a window gap)."""
    cx = (x0 + x1) / 2
    off = -0.35 if facing == "south" else 0.35
    level.window_view((cx, (sill + top) / 2, z + off), x1 - x0, top - sill, facing=facing)


def filing_cabinet(level, pos, rot=0):
    x, y, z = pos
    root = Entity(parent=level.static, position=pos, rotation_y=rot)
    level.make(rounded_box_mesh(0.5, 1.3, 0.6, 0.02), (0, 0.65, 0), texture=M("metal"), col=rgb(120, 126, 136),
               parent=root, spec=0.5, shininess=40)
    for i in range(4):
        level.make(box_mesh(0.18, 0.025, 0.02), (0, 0.25 + i * 0.3, -0.31), col=rgb(40, 40, 44), parent=root)
    level.collision.add_box((x, 0.65, z), (0.55, 1.3, 0.65))
    return root


def lockers(level, pos, count=6, rot=0, labels=None):
    x, y, z = pos
    root = Entity(parent=level.static, position=pos, rotation_y=rot)
    w = 0.5
    for i in range(count):
        lx = (i - (count - 1) / 2) * w
        level.make(box_mesh(w - 0.02, 1.9, 0.5), (lx, 0.95, 0), texture=M("metal"), col=rgb(80, 96, 120),
                   parent=root, spec=0.5, shininess=48)
        for k in range(3):
            level.make(box_mesh(0.3, 0.02, 0.01), (lx, 1.6 + k * 0.05, -0.255), col=rgb(30, 34, 40), parent=root)
    span = count * w
    wdt, dpt = (span, 0.5) if rot % 180 == 0 else (0.5, span)
    level.collision.add_box((x, 0.95, z), (wdt, 1.9, dpt))
    return root


def glass_partition(level, a, b, height=2.4):
    """Frosted glass wall segment (axis-aligned) – collision but camera can see through."""
    (ax, az), (bx, bz) = a, b
    horizontal = abs(az - bz) < 1e-6
    length = abs(bx - ax) if horizontal else abs(bz - az)
    cx, cz = (ax + bx) / 2, (az + bz) / 2
    size = (length, height, 0.04) if horizontal else (0.04, height, length)
    e = level.make(box_mesh(*size), (cx, height / 2, cz), col=color.rgba(0.55, 0.7, 0.85, 0.22), spec=1.0,
                   shininess=120, static=False)
    e.set_transparency(True)
    frame = (length, 0.06, 0.07) if horizontal else (0.07, 0.06, length)
    level.make(box_mesh(*frame), (cx, height, cz), col=rgb(40, 44, 52))
    level.make(box_mesh(*frame), (cx, 0.03, cz), col=rgb(40, 44, 52))
    level.collision.add_box((cx, height / 2, cz), size, blocks_camera=False)
    return e


def elevator(level, pos, rot=0):
    root = Entity(parent=level.static, position=pos, rotation_y=rot)
    level.make(box_mesh(1.6, 2.4, 0.08), (0, 1.2, 0), texture=M("metal"), col=rgb(150, 156, 166), parent=root,
               spec=0.9, shininess=80)
    level.make(box_mesh(0.01, 2.3, 0.1), (0, 1.15, -0.01), col=rgb(30, 30, 34), parent=root)
    level.make(box_mesh(0.3, 0.12, 0.02), (0, 2.6, -0.04), col=color.black, emission=(1, 0.5, 0.2), parent=root)
    return root


def cork_board(level, pos, rot, size=(2.4, 1.3)):
    root = Entity(parent=level.static, position=pos, rotation_y=rot)
    level.make(box_mesh(size[0] + 0.1, size[1] + 0.1, 0.05), (0, 0, 0.03), texture=M("wood"), parent=root)
    level.make(vertical_quad(*size), (0, 0, 0), texture=M("cork"), col=color.white, parent=root)
    import random
    rng = random.Random(7)
    for i in range(9):
        px, py = rng.uniform(-1, 1) * size[0] * 0.4, rng.uniform(-1, 1) * size[1] * 0.35
        level.make(vertical_quad(0.22, 0.28), (px, py, -0.005), texture=M("paper", seed=i, lines=6),
                   col=color.white, parent=root)
    return root


# ====================================================================== clue props
def clue_prop(kind, parent=None, **kwargs):
    """Small objects that represent evidence (used in the world and in the inspector)."""
    from game.world.agency_shader import agency_shader

    def part(mesh, pos=(0, 0, 0), tex=None, col=color.white, emission=None, scale=1, rot=(0, 0, 0)):
        e = Entity(parent=root, model=mesh, position=pos, texture=tex, color=col, shader=agency_shader,
                   scale=scale, rotation=rot)
        if emission:
            e.set_shader_input("emission", Vec3(*emission))
        return e

    kwargs_seed = [kwargs.pop("seed", 5)]
    root = Entity(parent=parent, **kwargs)
    if kind == "document":
        part(box_mesh(0.21, 0.003, 0.297, fit=True), tex=M("paper", seed=1, stamp="CONFIDENTIAL"))
    elif kind == "printout":
        for i in range(3):
            part(box_mesh(0.21, 0.003, 0.297, fit=True), (i * 0.004, i * 0.004, i * 0.006), tex=M("paper", seed=10 + i))
    elif kind == "receipt":
        part(box_mesh(0.07, 0.002, 0.16, fit=True), tex=M("paper", seed=4, lines=9), col=rgb(250, 248, 240))
    elif kind == "sticky":
        part(box_mesh(0.076, 0.003, 0.076), col=rgb(250, 220, 80))
        part(box_mesh(0.05, 0.001, 0.004), (0, 0.002, 0.015), col=rgb(40, 40, 60))
        part(box_mesh(0.04, 0.001, 0.004), (0, 0.002, -0.005), col=rgb(40, 40, 60))
    elif kind == "envelope":
        for i, (dx, dz, r) in enumerate([(0, 0, 0), (0.05, 0.03, 25), (-0.04, 0.05, -15)]):
            part(box_mesh(0.07, 0.002, 0.11, fit=True), (dx, i * 0.002, dz), tex=M("paper", seed=20 + i, lines=3),
                 col=rgb(225, 215, 190), rot=(0, r, 0))
        part(box_mesh(0.02, 0.0025, 0.02), (0.05, 0.007, 0.02), col=rgb(120, 30, 40))
    elif kind == "tag":
        part(box_mesh(0.09, 0.004, 0.15), col=rgb(250, 190, 40))
        part(box_mesh(0.07, 0.001, 0.03), (0, 0.003, 0.04), col=rgb(30, 30, 30))
        part(cylinder_mesh(0.008, 0.005), (0, 0.002, -0.06), col=rgb(40, 40, 40))
    elif kind == "device":
        part(rounded_box_mesh(0.16, 0.04, 0.1, 0.01), col=rgb(40, 44, 52))
        part(box_mesh(0.1, 0.002, 0.01), (0, 0.021, 0), col=rgb(10, 10, 10))
        part(box_mesh(0.01, 0.005, 0.01), (0.06, 0.022, 0.03), col=color.white, emission=(0.2, 1, 0.4))
    elif kind == "cable":
        part(box_mesh(0.05, 0.02, 0.03), (-0.1, 0, 0), col=rgb(30, 30, 34))
        part(box_mesh(0.2, 0.008, 0.008), (0, 0, 0), col=rgb(20, 20, 20))
        part(box_mesh(0.03, 0.012, 0.02), (0.11, 0, 0), col=rgb(160, 160, 170))
    elif kind == "keytag":
        part(cylinder_mesh(0.025, 0.004), col=rgb(200, 60, 60))
        part(box_mesh(0.012, 0.004, 0.07), (0, 0, 0.05), col=rgb(190, 190, 200))
    elif kind == "folder":
        part(box_mesh(0.24, 0.012, 0.32), col=rgb(170, 140, 80))
        part(box_mesh(0.21, 0.004, 0.29, fit=True), (0.004, 0.008, 0), tex=M("paper", seed=30))
        part(box_mesh(0.08, 0.002, 0.03), (0.06, 0.016, 0.12), col=rgb(180, 30, 40))
    elif kind == "phone":
        part(rounded_box_mesh(0.07, 0.01, 0.14, 0.01), col=rgb(20, 20, 24))
        part(box_mesh(0.06, 0.001, 0.12), (0, 0.006, 0), col=color.black, emission=(0.1, 0.4, 0.7))
    elif kind == "terminal":   # digital records are shown on a ruggedised tablet
        part(rounded_box_mesh(0.26, 0.014, 0.18, 0.012), col=rgb(30, 33, 40))
        part(box_mesh(0.22, 0.002, 0.14, fit=True), (0, 0.008, 0), tex=M("screen", seed=kwargs_seed[0], accent=(64, 200, 255)),
             col=color.black, emission=(0.8, 0.9, 1.0))
    elif kind == "box":
        part(rounded_box_mesh(0.4, 0.3, 0.3, 0.02), col=rgb(150, 120, 80))
    else:  # generic data chip
        part(rounded_box_mesh(0.08, 0.01, 0.05, 0.005), col=rgb(30, 60, 40))
    return root
