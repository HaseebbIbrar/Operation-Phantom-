"""Lightweight collision world made of axis-aligned boxes (AABBs).

The levels are interiors made of walls and furniture, so AABBs are enough and
far cheaper/more predictable than a general physics engine:

* ``resolve_circle`` keeps the player (a vertical cylinder) out of boxes.
* ``raycast`` (slab method) is used by the camera rig to stop the camera
  from passing through walls, and by the interaction system for line of sight.

The module is pure Python (no Ursina import) so it can be unit tested.
"""
from dataclasses import dataclass
import math


@dataclass
class Box:
    min_x: float
    min_y: float
    min_z: float
    max_x: float
    max_y: float
    max_z: float
    tag: str = ""
    blocks_camera: bool = True
    blocks_player: bool = True

    @classmethod
    def from_center(cls, center, size, **kwargs):
        cx, cy, cz = center
        sx, sy, sz = size
        return cls(cx - sx / 2, cy - sy / 2, cz - sz / 2,
                   cx + sx / 2, cy + sy / 2, cz + sz / 2, **kwargs)


class CollisionWorld:
    def __init__(self):
        self.boxes = []

    def clear(self):
        self.boxes.clear()

    def add(self, box):
        self.boxes.append(box)
        return box

    def add_box(self, center, size, **kwargs):
        return self.add(Box.from_center(center, size, **kwargs))

    def remove(self, box):
        if box in self.boxes:
            self.boxes.remove(box)

    # ------------------------------------------------------------------
    def resolve_circle(self, x, z, radius, y_min, y_max, iterations=3):
        """Push a vertical cylinder at (x, z) out of every overlapping box.

        Returns the corrected (x, z).  Several iterations handle corners
        where two boxes meet.
        """
        for _ in range(iterations):
            moved = False
            for b in self.boxes:
                if not b.blocks_player:
                    continue
                if y_max <= b.min_y or y_min >= b.max_y:
                    continue
                # closest point on the box (in XZ) to the circle centre
                cx = min(max(x, b.min_x), b.max_x)
                cz = min(max(z, b.min_z), b.max_z)
                dx, dz = x - cx, z - cz
                dist_sq = dx * dx + dz * dz
                if dist_sq >= radius * radius:
                    continue
                if dist_sq > 1e-9:
                    dist = math.sqrt(dist_sq)
                    push = radius - dist
                    x += dx / dist * push
                    z += dz / dist * push
                else:
                    # centre is inside the box: push out along the shallowest axis
                    exits = [
                        (x - b.min_x + radius, -1, 0),
                        (b.max_x - x + radius, 1, 0),
                        (z - b.min_z + radius, 0, -1),
                        (b.max_z - z + radius, 0, 1),
                    ]
                    depth, ex, ez = min(exits, key=lambda e: e[0])
                    x += ex * depth
                    z += ez * depth
                moved = True
            if not moved:
                break
        return x, z

    def raycast(self, origin, direction, max_distance, camera_only=False):
        """Return distance to the first box hit along a ray, or None."""
        ox, oy, oz = origin
        dx, dy, dz = direction
        best = None
        for b in self.boxes:
            if camera_only and not b.blocks_camera:
                continue
            t = _ray_box(ox, oy, oz, dx, dy, dz, b)
            if t is not None and t <= max_distance and (best is None or t < best):
                best = t
        return best


def _ray_box(ox, oy, oz, dx, dy, dz, b):
    t_min, t_max = 0.0, float("inf")
    for o, d, lo, hi in ((ox, dx, b.min_x, b.max_x),
                         (oy, dy, b.min_y, b.max_y),
                         (oz, dz, b.min_z, b.max_z)):
        if abs(d) < 1e-9:
            if o < lo or o > hi:
                return None
        else:
            t1, t2 = (lo - o) / d, (hi - o) / d
            if t1 > t2:
                t1, t2 = t2, t1
            t_min, t_max = max(t_min, t1), min(t_max, t2)
            if t_min > t_max:
                return None
    return t_min
