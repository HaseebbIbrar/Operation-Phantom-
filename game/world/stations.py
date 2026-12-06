"""Interactive world objects (dynamic, so they can be highlighted and animated).

Each builder returns an Entity placed in ``level.dynamic``.  These are the
things clues live in: terminals, printers, vending machines, coat racks...
"""
from ursina import Entity, Vec3, color

from game.world import materials
from game.world.geometry import box_mesh, rounded_box_mesh, cylinder_mesh, vertical_quad, cone_mesh
from game.world.level_base import rgb, bake_parts, quiet
from game.world.props import clue_prop, terminal_screen, _kenney

M = materials.get


def _root(level, pos, rot):
    return Entity(parent=level.dynamic, position=pos, rotation_y=rot)


def wall_terminal(level, pos, rot=0, accent=(64, 200, 255), seed=5):
    """Wall-mounted access terminal (screen faces -Z of its rotation)."""
    r = _root(level, pos, rot)
    level.make(rounded_box_mesh(0.5, 0.42, 0.06, 0.02), (0, 1.45, 0), col=rgb(28, 30, 36), parent=r, static=False)
    level.make(vertical_quad(0.42, 0.3), (0, 1.47, -0.035), texture=M("screen", seed=seed, accent=accent),
               col=color.black, emission=(0.8, 0.9, 1), parent=r, static=False)
    level.make(box_mesh(0.1, 0.1, 0.03, fit=True), (0.15, 1.18, -0.02), texture=M("keycard_panel"), col=color.white,
               emission=(0.2, 0.3, 0.3), parent=r, static=False)
    return r


def desk_terminal(level, pos, rot=0, seed=6, accent=(64, 200, 255)):
    """A stand-alone console on a small table (used for logs and registries)."""
    r = _root(level, pos, rot)
    level.make(rounded_box_mesh(0.9, 0.04, 0.6, 0.02), (0, 0.9, 0), texture=M("dark_metal"), parent=r, static=False)
    level.make(box_mesh(0.08, 0.88, 0.08), (0, 0.44, 0), col=rgb(30, 32, 38), parent=r, static=False)
    level.make(box_mesh(0.5, 0.03, 0.4), (0, 0.015, 0), col=rgb(30, 32, 38), parent=r, static=False)
    terminal_screen(level, (0, 0.92, 0.12), 0, parent=r, seed=seed, accent=accent, static=False)
    level.collision.add_box((pos[0], 0.45, pos[2]), (0.9, 0.9, 0.9), blocks_camera=False)
    return r


def printer(level, pos, rot=0):
    r = _root(level, pos, rot)
    level.make(rounded_box_mesh(0.75, 0.95, 0.65, 0.04), (0, 0.475, 0), col=rgb(200, 204, 210), parent=r, static=False,
               spec=0.4)
    level.make(box_mesh(0.6, 0.04, 0.4), (0, 0.98, 0.04), col=rgb(60, 64, 72), parent=r, static=False)
    level.make(box_mesh(0.18, 0.1, 0.02), (0.2, 0.86, -0.33), col=color.black, emission=(0.2, 0.7, 1.0), parent=r, static=False)
    level.make(box_mesh(0.21, 0.01, 0.29, fit=True), (-0.1, 1.01, 0.04), texture=M("paper", seed=12), parent=r, static=False)
    level.collision.add_box((pos[0], 0.5, pos[2]), (0.8, 1.0, 0.8))
    return r


def vending(level, pos, rot=0):
    r = _root(level, pos, rot)
    level.make(rounded_box_mesh(0.95, 1.95, 0.8, 0.03), (0, 0.975, 0), col=rgb(30, 60, 110), parent=r, static=False,
               spec=0.5)
    level.make(vertical_quad(0.6, 1.3), (-0.1, 1.15, -0.405), col=color.rgb(0.15, 0.18, 0.2),
               emission=(0.35, 0.4, 0.45), parent=r, static=False)
    for i in range(5):
        for k in range(4):
            level.make(box_mesh(0.1, 0.14, 0.05), (-0.32 + k * 0.15, 0.6 + i * 0.25, -0.38),
                       col=[rgb(200, 60, 50), rgb(240, 180, 40), rgb(60, 160, 80), rgb(220, 220, 230)][(i + k) % 4],
                       parent=r, static=False)
    level.make(box_mesh(0.18, 0.3, 0.02), (0.34, 1.2, -0.41), col=color.black, emission=(0.3, 1, 0.5), parent=r, static=False)
    level.collision.add_box((pos[0], 1, pos[2]), (1.0, 2.0, 0.85))
    return r


def coat_rack(level, pos, rot=0):
    r = _root(level, pos, rot)
    if _kenney(level, "coatRackStanding", (0, 0, 0), static=False, parent=r) is None:
        level.make(cylinder_mesh(0.03, 1.8), (0, 0, 0), col=rgb(60, 40, 30), parent=r, static=False)
    # a coat hanging on it
    level.make(rounded_box_mesh(0.45, 0.9, 0.18, 0.06), (0, 1.15, -0.12), texture=M("fabric"),
               col=rgb(90, 80, 70), parent=r, static=False)
    level.collision.add_box((pos[0], 0.9, pos[2]), (0.5, 1.8, 0.5), blocks_camera=False)
    return r


def waste_bin(level, pos):
    r = _root(level, pos, 0)
    if _kenney(level, "trashcan", (0, 0, 0), static=False, parent=r, scale=0.14) is None:
        level.make(cylinder_mesh(0.17, 0.4), (0, 0, 0), col=rgb(50, 54, 60), parent=r, static=False)
    clue_prop("envelope", parent=r, y=0.45, rotation_y=20)
    return r


def camera_mast(level, pos, rot=0):
    """Wall-mounted CCTV camera with its maintenance tag hanging below."""
    r = _root(level, pos, rot)
    level.make(box_mesh(0.12, 0.12, 0.25), (0, 2.6, -0.1), col=rgb(210, 214, 220), parent=r, static=False, spec=0.6)
    level.make(cylinder_mesh(0.045, 0.06), (0, 2.6, -0.24), col=rgb(20, 20, 24), parent=r, static=False,
               rotation=(90, 0, 0))
    level.make(box_mesh(0.03, 0.6, 0.03), (0, 2.25, 0), col=rgb(120, 120, 128), parent=r, static=False)
    tag = clue_prop("tag", parent=r, position=(0, 1.75, -0.04), rotation=(90, 0, 0))
    return r


def small_on_surface(level, pos, kind, rot=0):
    """A clue object lying on a desk / shelf / floor."""
    r = _root(level, pos, rot)
    clue_prop(kind, parent=r)
    return r


def locker_door(level, pos, rot=0, letter="K"):
    r = _root(level, pos, rot)
    level.make(box_mesh(0.48, 1.88, 0.04), (0, 0.95, -0.27), texture=M("metal"), col=rgb(110, 40, 40), parent=r,
               static=False, spec=0.6)
    level.make(box_mesh(0.14, 0.14, 0.01), (0, 1.55, -0.295), col=color.white, emission=(0.9, 0.9, 0.9), parent=r,
               static=False)
    from ursina import Text
    Text(letter, parent=r, position=(0, 1.55, -0.31), scale=6, origin=(0, 0), color=color.black, rotation_y=0)
    return r


def phone_station(level, pos, rot=0):
    """Secure phone on a pedestal (report point)."""
    r = _root(level, pos, rot)
    level.make(rounded_box_mesh(0.3, 0.12, 0.22, 0.03), (0, 1.12, 0), col=rgb(30, 30, 34), parent=r, static=False,
               spec=0.6)
    level.make(rounded_box_mesh(0.26, 0.05, 0.07, 0.02), (0, 1.2, -0.05), col=rgb(20, 20, 22), parent=r, static=False)
    level.make(box_mesh(0.05, 0.02, 0.05), (0.1, 1.185, 0.06), col=color.black, emission=(1, 0.3, 0.2), parent=r,
               static=False)
    return r


def board_station(level, pos, rot=0, size=(2.6, 1.4)):
    """Evidence board (cork) – opens the deduction interface."""
    r = _root(level, pos, rot)
    level.make(box_mesh(size[0] + 0.12, size[1] + 0.12, 0.06), (0, 1.5, 0.03), texture=M("wood"), parent=r, static=False)
    level.make(vertical_quad(*size), (0, 1.5, 0), texture=M("cork"), col=color.white, parent=r, static=False)
    import random
    rng = random.Random(11)
    for i in range(8):
        px, py = rng.uniform(-1, 1) * size[0] * 0.38, 1.5 + rng.uniform(-1, 1) * size[1] * 0.32
        level.make(vertical_quad(0.22, 0.28), (px, py, -0.006), texture=M("paper", seed=40 + i, lines=6),
                   col=color.white, parent=r, static=False)
    level.make(box_mesh(size[0] * 0.8, 0.008, 0.005), (0, 1.55, -0.012), col=rgb(200, 30, 40), parent=r,
               static=False, rotation=(0, 0, 8))
    level.make(box_mesh(size[0] * 0.6, 0.008, 0.005), (0.2, 1.4, -0.012), col=rgb(200, 30, 40), parent=r,
               static=False, rotation=(0, 0, -14))
    return r


def case_table(level, pos, rot=0):
    """Final deduction table covered in files, with a lamp."""
    r = _root(level, pos, rot)
    level.make(rounded_box_mesh(2.2, 0.06, 1.2, 0.03), (0, 0.85, 0), texture=M("wood"), parent=r, static=False,
               spec=0.5, shininess=48)
    for sx in (-1.0, 1.0):
        for sz in (-0.5, 0.5):
            level.make(box_mesh(0.06, 0.82, 0.06), (sx, 0.41, sz), col=rgb(30, 30, 34), parent=r, static=False)
    for i, (dx, dz, a) in enumerate([(-0.6, 0.1, 10), (-0.2, -0.2, -8), (0.3, 0.15, 4), (0.7, -0.2, 20)]):
        clue_prop("folder" if i % 2 else "document", parent=r, position=(dx, 0.89, dz), rotation_y=a)
    level.collision.add_box((pos[0], 0.45, pos[2]), (2.2, 0.9, 1.2) if rot % 180 == 0 else (1.2, 0.9, 2.2),
                            blocks_camera=False)
    return r


BUILDERS = {
    "wall_terminal": lambda lv, s: wall_terminal(lv, s["pos"], s.get("rot", 0)),
    "desk_terminal": lambda lv, s: desk_terminal(lv, s["pos"], s.get("rot", 0), seed=s.get("seed", 6)),
    "printer": lambda lv, s: printer(lv, s["pos"], s.get("rot", 0)),
    "vending": lambda lv, s: vending(lv, s["pos"], s.get("rot", 0)),
    "coat_rack": lambda lv, s: coat_rack(lv, s["pos"], s.get("rot", 0)),
    "bin": lambda lv, s: waste_bin(lv, s["pos"]),
    "camera_mast": lambda lv, s: camera_mast(lv, s["pos"], s.get("rot", 0)),
    "small": lambda lv, s: small_on_surface(lv, s["pos"], s.get("kind", "document"), s.get("rot", 0)),
    "locker": lambda lv, s: locker_door(lv, s["pos"], s.get("rot", 0), s.get("letter", "K")),
    "phone": lambda lv, s: phone_station(lv, s["pos"], s.get("rot", 0)),
    "board": lambda lv, s: board_station(lv, s["pos"], s.get("rot", 0)),
    "case_table": lambda lv, s: case_table(lv, s["pos"], s.get("rot", 0)),
}


def build(level, spot):
    """Create the world object for a clue/station placement; never raises for unknown builders."""
    fn = BUILDERS.get(spot.get("builder"), BUILDERS["small"])
    root = fn(level, spot)
    bake_parts(root, rigid=True)      # one draw batch per material instead of dozens
    quiet(root)
    return root
