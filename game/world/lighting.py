"""Scene light management.

Lights are created directly from Panda3D light classes so the level can track
and remove them cleanly when a mission is unloaded.  The custom
``agency_shader`` reads up to MAX_SCENE_LIGHTS of them (directional, point and
spot); ambient light is summed separately by Panda3D.
"""
import math

from panda3d.core import (AmbientLight, DirectionalLight, PointLight, Spotlight,
                          PerspectiveLens, Vec3 as PVec3, LVecBase4f)
from ursina import Entity, Vec3, scene

from game.config import MAX_SCENE_LIGHTS


def _col(rgb, intensity):
    return LVecBase4f(rgb[0] * intensity, rgb[1] * intensity, rgb[2] * intensity, 1)


class LightRig:
    """Owns every light of one level."""

    allow_shadows = True     # Settings -> "Dynamic shadows" (applied when a level is built)

    def __init__(self, parent):
        self.parent = parent
        self.nodes = []          # NodePaths attached with render.setLight
        self.animated = []       # (callable(dt)) for flicker / sweep
        self.sun = None

    def _attach(self, light, entity):
        np = entity.attachNewNode(light)
        scene.setLight(np)
        self.nodes.append(np)
        return np

    @property
    def count(self):
        return sum(1 for n in self.nodes if not isinstance(n.node(), AmbientLight))

    def ambient(self, rgb, intensity=1.0):
        light = AmbientLight("ambient")
        light.setColor(_col(rgb, intensity))
        holder = Entity(parent=self.parent)
        return self._attach(light, holder)

    def directional(self, direction, rgb, intensity=1.0, shadows=True, bounds=(-20, 20, -20, 20), res=2048):
        light = DirectionalLight("sun")
        light.setColor(_col(rgb, intensity))
        holder = Entity(parent=self.parent)
        holder.look_at(Vec3(*direction))
        np = self._attach(light, holder)
        if shadows and LightRig.allow_shadows:
            light.setShadowCaster(True, res, res)
            lens = light.getLens()
            x0, x1, z0, z1 = bounds
            size = max(x1 - x0, z1 - z0) * 1.25
            lens.setFilmSize(size, size)
            lens.setNearFar(-40, 40)
            # centre the shadow frustum on the level
            holder.position = Vec3((x0 + x1) / 2, 0, (z0 + z1) / 2)
        self.sun = (light, holder)
        return holder

    def point(self, position, rgb, intensity=1.0, radius=6.0):
        self._check_budget()
        light = PointLight("point")
        light.setColor(_col(rgb, intensity))
        light.setAttenuation((1, 0, 1.0 / (radius * radius * 0.25)))
        holder = Entity(parent=self.parent, position=position)
        self._attach(light, holder)
        holder.light = light
        holder.base_color = (rgb, intensity)
        return holder

    def spot(self, position, target, rgb, intensity=1.0, fov=45, radius=10.0, exponent=1.0):
        self._check_budget()
        light = Spotlight("spot")
        lens = PerspectiveLens()
        lens.setFov(fov)
        light.setLens(lens)
        light.setExponent(exponent)
        light.setColor(_col(rgb, intensity))
        light.setAttenuation((1, 0, 1.0 / (radius * radius * 0.25)))
        holder = Entity(parent=self.parent, position=position)
        holder.look_at(Vec3(*target))
        self._attach(light, holder)
        holder.light = light
        holder.base_color = (rgb, intensity)
        return holder

    def _check_budget(self):
        if self.count >= MAX_SCENE_LIGHTS:
            raise RuntimeError(f"Level exceeds {MAX_SCENE_LIGHTS} shader lights")

    # ---- animation helpers -------------------------------------------
    def flicker(self, holder, speed=13.0, depth=0.35, seed=0.0):
        rgb, intensity = holder.base_color
        state = {"t": seed}

        def tick(dt):
            state["t"] += dt
            t = state["t"]
            n = (math.sin(t * speed) * 0.5 + math.sin(t * speed * 2.7 + 1.3) * 0.3 + math.sin(t * 0.9) * 0.2)
            k = 1 - depth * max(0.0, n) ** 2
            holder.light.setColor(_col(rgb, intensity * k))
        self.animated.append(tick)

    def sweep(self, holder, center_target, amplitude_deg=35, speed=0.5):
        base_yaw = holder.rotation_y
        state = {"t": 0.0}

        def tick(dt):
            state["t"] += dt
            holder.rotation_y = base_yaw + math.sin(state["t"] * speed) * amplitude_deg
        self.animated.append(tick)

    def update(self, dt):
        for fn in self.animated:
            fn(dt)

    def remove(self, holder):
        """Remove one light (e.g. the temporary inspector light)."""
        for np in list(self.nodes):
            if np.getParent() == holder or np == holder:
                scene.clearLight(np)
                np.removeNode()
                self.nodes.remove(np)

    def destroy(self):
        for np in self.nodes:
            scene.clearLight(np)
            np.removeNode()
        self.nodes.clear()
        self.animated.clear()
