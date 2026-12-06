"""Level construction toolkit shared by all three missions.

A ``Level`` owns:
* ``static``    – geometry that never moves; merged with ``flattenStrong`` for speed
* ``dynamic``   – entities that animate or can be interacted with
* ``collision`` – the AABB collision world used by player and camera
* ``lights``    – a LightRig
* ``interactables`` / ``npcs`` – filled in by the mission

Walls are axis-aligned segments with optional door/window gaps, built from
real-size meshes with metre-based UVs (see geometry.py).
"""
from panda3d.core import ShaderAttrib, TransparencyAttrib
from ursina import Entity, Vec3, color

from game.core.util import destroy_tree as destroy

from game.core.collision import CollisionWorld
from game.world.agency_shader import agency_shader, material_attrib, set_atmosphere, update_camera_input
from game.world.geometry import box_mesh, quad_mesh, rounded_box_mesh, vertical_quad
from game.world.lighting import LightRig
from game.world import materials

WALL_HEIGHT = 3.2
WALL_THICK = 0.16


def rgb(r, g, b):
    return color.rgb(r / 255, g / 255, b / 255)


class Level:
    name = "level"
    fog = (0.03, 0.05, 0.08, 0.0, 12, 45)   # rgb, amount, start, end (metres)

    def __init__(self):
        set_atmosphere(self.fog)
        update_camera_input()          # make sure the inherited input exists before the first frame
        self.root = Entity(name=self.name)
        self.static = Entity(parent=self.root, shader=agency_shader, name="static")
        self.dynamic = Entity(parent=self.root, name="dynamic")
        self.collision = CollisionWorld()
        self.lights = LightRig(self.root)
        self.interactables = []
        self.npcs = []
        self.spawn_position = Vec3(0, 0, 0)
        self.spawn_yaw = 0
        self.bounds = (-20, 20, -20, 20)
        self._pending_static = []

    # ------------------------------------------------------------------
    # primitive builders
    # ------------------------------------------------------------------
    def make(self, mesh, position=(0, 0, 0), texture=None, col=color.white, rotation=(0, 0, 0),
             static=True, emission=None, spec=0.2, shininess=24, parent=None, scale=1, **kwargs):
        """Create a lit entity.  Static ones are baked into the merged mesh at finalize()."""
        e = Entity(parent=parent or (self.static if static else self.dynamic), model=mesh,
                   position=position, rotation=rotation, scale=scale,
                   texture=texture, color=col, shader=agency_shader, **kwargs)
        e.set_shader_input("specular_strength", spec)
        e.set_shader_input("shininess", shininess)
        if emission is not None:
            e.set_shader_input("emission", Vec3(*emission))
        e.mat_params = (spec, shininess, tuple(emission) if emission is not None else (0, 0, 0))
        e.setTransparency(TransparencyAttrib.M_none)
        return e

    def block(self, center, size, texture=None, col=color.white, uv=1.0, collide=True,
              camera_block=True, static=True, rounded=0.0, **kwargs):
        mesh = rounded_box_mesh(*size, bevel=rounded, uv_density=uv) if rounded else box_mesh(*size, uv_density=uv)
        e = self.make(mesh, center, texture=texture, col=col, static=static, **kwargs)
        if collide:
            self.collision.add_box(center, size, blocks_camera=camera_block)
        return e

    def floor(self, x0, z0, x1, z1, texture="carpet", y=0.0, uv=0.5, col=color.white, spec=0.1):
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        self.make(quad_mesh(x1 - x0, z1 - z0, uv_density=uv), (cx, y, cz),
                  texture=materials.get(texture), col=col, spec=spec)
        # thin slab under the floor so the camera never dips below it
        self.collision.add_box((cx, y - 0.25, cz), (x1 - x0, 0.5, z1 - z0), blocks_player=False)

    def ceiling(self, x0, z0, x1, z1, height=WALL_HEIGHT, texture="ceiling_tiles", uv=0.42, col=color.white):
        cx, cz = (x0 + x1) / 2, (z0 + z1) / 2
        self.make(quad_mesh(x1 - x0, z1 - z0, uv_density=uv, facing_down=True), (cx, height, cz),
                  texture=materials.get(texture), col=col, spec=0.05)
        self.collision.add_box((cx, height + 0.25, cz), (x1 - x0, 0.5, z1 - z0), blocks_player=False)

    def wall(self, a, b, height=WALL_HEIGHT, thick=WALL_THICK, texture="wall_plaster", col=color.white,
             gaps=(), uv=0.5, base_y=0.0, skirting=True):
        """Axis-aligned wall from point a=(x,z) to b=(x,z).

        gaps: iterable of (start, end, top) measured in metres along the wall
              from ``a``; ``top`` is the height of the opening (door ~2.2).
              A gap with a ``bottom`` (4-tuple) makes a window opening.
        """
        (ax, az), (bx, bz) = a, b
        horizontal = abs(az - bz) < 1e-6
        length = abs(bx - ax) if horizontal else abs(bz - az)
        sign = 1 if (bx - ax if horizontal else bz - az) >= 0 else -1
        tex = materials.get(texture)

        def seg(s0, s1, y0, y1):
            if s1 - s0 < 1e-3 or y1 - y0 < 1e-3:
                return
            mid = (s0 + s1) / 2 * sign
            cy = base_y + (y0 + y1) / 2
            if horizontal:
                center, size = (ax + mid, cy, az), (s1 - s0, y1 - y0, thick)
            else:
                center, size = (ax, cy, az + mid), (thick, y1 - y0, s1 - s0)
            self.block(center, size, texture=tex, col=col, uv=uv, spec=0.08)

        cursor = 0.0
        for gap in sorted(gaps):
            g0, g1, top = gap[0], gap[1], gap[2]
            bottom = gap[3] if len(gap) > 3 else 0.0
            seg(cursor, g0, 0, height)
            seg(g0, g1, top, height)          # lintel
            if bottom > 0:
                seg(g0, g1, 0, bottom)        # sill
            cursor = g1
        seg(cursor, length, 0, height)

        if skirting:
            dark = materials.get("dark_metal")
            off = thick / 2 + 0.012
            for side in (-1, 1):
                cursor = 0.0
                spans = []
                for gap in sorted(gaps):
                    if (gap[3] if len(gap) > 3 else 0) == 0:
                        spans.append((cursor, gap[0]))
                        cursor = gap[1]
                spans.append((cursor, length))
                for s0, s1 in spans:
                    if s1 - s0 < 0.05:
                        continue
                    mid = (s0 + s1) / 2 * sign
                    if horizontal:
                        c, s = (ax + mid, 0.05, az + side * off), (s1 - s0, 0.1, 0.02)
                    else:
                        c, s = (ax + side * off, 0.05, az + mid), (0.02, 0.1, s1 - s0)
                    self.make(box_mesh(*s), c, texture=dark, col=rgb(60, 64, 72), spec=0.3)

    def room(self, x0, z0, x1, z1, doors=None, texture="wall_plaster", col=color.white, height=WALL_HEIGHT,
             skip=()):
        """Four walls. doors: dict side->list of gaps, side in 'south','north','west','east'."""
        doors = doors or {}
        sides = {
            "south": ((x0, z0), (x1, z0)),
            "north": ((x0, z1), (x1, z1)),
            "west": ((x0, z0), (x0, z1)),
            "east": ((x1, z0), (x1, z1)),
        }
        for name, (a, b) in sides.items():
            if name in skip:
                continue
            self.wall(a, b, height=height, texture=texture, col=col, gaps=doors.get(name, ()))

    def window_view(self, center, width, height, facing="south", texture="window_night"):
        """An emissive skyline picture placed just outside a window opening."""
        # the picture must face back into the room (vertical_quad faces -Z)
        rot = {"south": 180, "north": 0, "west": -90, "east": 90}[facing]
        self.make(vertical_quad(width, height), center, rotation=(0, rot, 0),
                  texture=materials.get(texture), col=color.white, emission=(0.55, 0.6, 0.75), spec=0)

    # ------------------------------------------------------------------
    def finalize(self):
        """Merge static geometry: hundreds of entities become a few GPU batches."""
        self._bake_static()
        self.lights_ready()
        quiet(self.root)

    def _bake_static(self):
        root = self.static
        entities = [e for e in root.children]
        for top in entities:
            stack = [top]
            while stack:
                e = stack.pop()
                stack.extend(e.children)
                if e.model:
                    cp = e.model.copyTo(root)
                    cp.setTransform(e.model.getTransform(root))
                    # one shared ShaderAttrib per material so identical
                    # materials really merge (see agency_shader.material_attrib)
                    cp.setAttrib(material_attrib(*getattr(e, "mat_params", (0.25, 24, (0, 0, 0)))))
                    cp.setTransparency(TransparencyAttrib.M_none, 1)
            destroy(top)
        root.flattenStrong()

    def lights_ready(self):
        pass

    def update(self, dt):
        update_camera_input()
        self.lights.update(dt)

    def destroy(self):
        self.lights.destroy()
        destroy(self.root)
        self.collision.clear()



def quiet(root, include_root=True):
    """Mark entities that never update or take input as ``ignore``.

    Ursina visits every entity every frame (enabled checks, ancestor walks...);
    with a few hundred props and character joints that loop cost as much as
    rendering.  Ignored entities are still drawn – they are just skipped by
    the per-frame Python loop.
    """
    stack = [root]
    while stack:
        e = stack.pop()
        stack.extend(c for c in e.children if isinstance(c, Entity))
        if e is root and not include_root:
            continue
        cls = type(e)
        if hasattr(cls, "update") or hasattr(cls, "input") or getattr(e, "scripts", None):
            continue
        e.ignore = True


def bake_parts(root, rigid=True):
    """Merge mesh parts under ``root`` into one flattened node, keeping ``root`` itself.

    rigid=True : every descendant is merged (stations, props that move as one).
    rigid=False: only direct children without children of their own are merged
                 (character joints keep their child joints animatable).
    """
    if getattr(root, "shader", None) is not agency_shader:
        root.shader = agency_shader        # provides the default inputs for merged parts
    geo = root.attachNewNode("geo")
    victims = []
    stack = list(root.children)
    while stack:
        e = stack.pop()
        if not hasattr(e, "model"):
            continue
        has_kids = bool(e.children)
        if not rigid and has_kids:
            continue
        if rigid:
            stack.extend(e.children)
        if e.model:
            cp = e.model.copyTo(geo)
            cp.setTransform(e.model.getTransform(root))
            cp.setAttrib(material_attrib(*getattr(e, "mat_params", (0.25, 24, (0, 0, 0)))))
            cp.setTransparency(TransparencyAttrib.M_none, 1)
            victims.append(e)
    for e in victims:
        if not e.children or rigid:
            destroy(e)
    geo.flattenStrong()
    return geo
