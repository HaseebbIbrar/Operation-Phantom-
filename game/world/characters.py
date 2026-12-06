"""Procedural articulated humanoid used for the player and all NPCs.

The body is a hierarchy of joints (Entities) with mesh segments attached.
Animation is done purely with transformations, which makes the Computer
Graphics concepts explicit in code:

* walk cycle  -> sinusoidal ROTATION of hip/knee/shoulder/elbow joints
* body bob    -> TRANSLATION of the torso along Y
* breathing   -> SCALING of the chest
* head look   -> ROTATION of the neck joint towards a target
"""
import math

from ursina import Entity, Vec3, color, lerp

from game.world.agency_shader import agency_shader
from game.world.geometry import capsule_mesh, rounded_box_mesh, box_mesh, ellipsoid_mesh
from game.world import materials


def _c(rgb):
    return color.rgb(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255)


class Outfit:
    def __init__(self, jacket=(34, 40, 54), trousers=(28, 32, 42), shirt=(214, 220, 228),
                 tie=(120, 30, 40), skin=(214, 170, 140), hair=(40, 30, 24), shoes=(20, 18, 18),
                 hair_style="short", build="male", has_tie=True, coat=False):
        self.jacket, self.trousers, self.shirt, self.tie = jacket, trousers, shirt, tie
        self.skin, self.hair, self.shoes = skin, hair, shoes
        self.hair_style, self.build, self.has_tie, self.coat = hair_style, build, has_tie, coat


class Humanoid(Entity):
    def __init__(self, outfit: Outfit = None, **kwargs):
        super().__init__(**kwargs)
        self.outfit = outfit or Outfit()
        o = self.outfit
        female = o.build == "female"
        self.shoulder_w = 0.20 if female else 0.235
        fabric = materials.get("fabric")

        def part(parent, mesh, rgb, pos=(0, 0, 0), tex=None, spec=0.15, shin=16, **kw):
            e = Entity(parent=parent, model=mesh, position=pos, color=_c(rgb),
                       texture=tex, shader=agency_shader, **kw)
            e.set_shader_input("specular_strength", spec)
            e.set_shader_input("shininess", shin)
            e.mat_params = (spec, shin, (0, 0, 0))
            return e

        # body root (translated for bob)
        self.body = Entity(parent=self)

        # ---------------- legs ----------------
        self.hips = []
        self.knees = []
        for side in (-1, 1):
            hip = Entity(parent=self.body, position=(side * 0.095, 0.93, 0))
            part(hip, capsule_mesh(0.5, 0.078), o.trousers, (0, -0.22, 0), tex=fabric)
            knee = Entity(parent=hip, position=(0, -0.44, 0))
            part(knee, capsule_mesh(0.48, 0.066), o.trousers, (0, -0.21, 0), tex=fabric)
            part(knee, rounded_box_mesh(0.1, 0.07, 0.26, 0.03), o.shoes, (0, -0.455, 0.04), spec=0.6, shin=48)
            self.hips.append(hip)
            self.knees.append(knee)

        # ---------------- torso ----------------
        self.torso = Entity(parent=self.body, position=(0, 0.93, 0))
        part(self.torso, rounded_box_mesh(0.34 if female else 0.36, 0.16, 0.2, 0.05), o.trousers, (0, 0.06, 0), tex=fabric)
        self.chest = Entity(parent=self.torso, position=(0, 0.14, 0))
        chest_w = 0.38 if female else 0.44
        jacket_len = 0.72 if o.coat else 0.5
        part(self.chest, rounded_box_mesh(chest_w, jacket_len, 0.22, 0.06), o.jacket,
             (0, 0.47 - jacket_len / 2, 0), tex=fabric)
        # shirt V and tie on the front (+Z is forward)
        part(self.chest, box_mesh(0.11, 0.2, 0.01), o.shirt, (0, 0.35, 0.111))
        if o.has_tie:
            part(self.chest, box_mesh(0.04, 0.2, 0.012), o.tie, (0, 0.33, 0.118), spec=0.4)
        # shoulders pads
        part(self.chest, capsule_mesh(chest_w + 0.02, 0.07), o.jacket, (0, 0.44, 0), tex=fabric,
             rotation=(0, 0, 90))

        # ---------------- arms ----------------
        self.shoulders = []
        self.elbows = []
        for side in (-1, 1):
            sh = Entity(parent=self.chest, position=(side * (chest_w / 2 + 0.03), 0.43, 0),
                        rotation_z=side * -7)
            part(sh, capsule_mesh(0.34, 0.06), o.jacket, (0, -0.15, 0), tex=fabric)
            el = Entity(parent=sh, position=(0, -0.3, 0))
            part(el, capsule_mesh(0.3, 0.052), o.jacket, (0, -0.13, 0), tex=fabric)
            part(el, capsule_mesh(0.12, 0.045), o.skin, (0, -0.31, 0.005), spec=0.1)
            self.shoulders.append(sh)
            self.elbows.append(el)

        # ---------------- head ----------------
        self.neck = Entity(parent=self.chest, position=(0, 0.5, 0))
        part(self.neck, capsule_mesh(0.14, 0.055), o.skin, (0, 0.04, 0))
        self.head = Entity(parent=self.neck, position=(0, 0.17, 0))
        part(self.head, ellipsoid_mesh(), o.skin, (0, 0, 0), scale=(0.2, 0.25, 0.22), spec=0.12)
        # nose and ears give the head a readable facing direction
        part(self.head, ellipsoid_mesh(), o.skin, (0, -0.01, 0.105), scale=(0.035, 0.05, 0.04))
        for side in (-1, 1):
            part(self.head, ellipsoid_mesh(), (30, 28, 30), (side * 0.04, 0.025, 0.098), scale=0.022, spec=0.9, shin=64)
            part(self.head, ellipsoid_mesh(), o.skin, (side * 0.1, 0, 0), scale=(0.03, 0.06, 0.045))
        self._build_hair(part, o)

        # merge the static parts of every joint (keeps joints animatable)
        from game.world.level_base import bake_parts
        for joint in [self.body, self.torso, self.chest, self.neck, self.head] + self.hips + self.knees                 + self.shoulders + self.elbows:
            bake_parts(joint, rigid=False)
        from game.world.level_base import quiet
        quiet(self)          # joints are animated by animate(), not by Ursina's update loop

        # animation state
        self.phase = 0.0
        self.walk_amount = 0.0
        self.breath = 0.0
        self.talk_amount = 0.0
        self.talk_time = 0.0
        self.look_yaw = 0.0          # desired head yaw relative to body, degrees
        self.gesture = 0.0

    def _build_hair(self, part, o):
        if o.hair_style == "bald":
            return
        if o.hair_style == "long":
            part(self.head, ellipsoid_mesh(), o.hair, (0, 0.035, -0.012), scale=(0.215, 0.235, 0.235), spec=0.3)
            part(self.head, rounded_box_mesh(0.2, 0.26, 0.08, 0.03), o.hair, (0, -0.09, -0.08), spec=0.3)
        elif o.hair_style == "bun":
            part(self.head, ellipsoid_mesh(), o.hair, (0, 0.035, -0.012), scale=(0.212, 0.232, 0.232), spec=0.3)
            part(self.head, ellipsoid_mesh(), o.hair, (0, 0.07, -0.12), scale=0.09, spec=0.3)
        else:  # short
            part(self.head, ellipsoid_mesh(), o.hair, (0, 0.04, -0.022), scale=(0.212, 0.2, 0.232), spec=0.3)
            part(self.head, ellipsoid_mesh(), o.hair, (0, -0.02, -0.04), scale=(0.2, 0.2, 0.19), spec=0.3)

    # ------------------------------------------------------------------
    def animate(self, dt, speed_ratio):
        """Advance procedural animation.  speed_ratio: 0 idle, 1 walk, ~1.7 run."""
        target = min(speed_ratio, 2.0)
        self.walk_amount = lerp(self.walk_amount, target, min(1, dt * 8))
        w = self.walk_amount
        self.phase += dt * (2.0 + 4.4 * w)
        s = math.sin(self.phase * 2)
        c = math.cos(self.phase * 2)

        swing = 28 * min(w, 1.3)
        for i, side in enumerate((1, -1)):
            self.hips[i].rotation_x = side * s * swing
            # knees only bend backwards
            self.knees[i].rotation_x = max(0.0, side * c) * 40 * min(w, 1.3)
            arm = -side * s * swing * 0.8
            self.shoulders[i].rotation_x = arm - self.gesture * (30 if i == 1 else 0)
            self.elbows[i].rotation_x = -12 * min(w, 1) - 15 - self.gesture * (45 if i == 1 else 0)

        # body bob (translation) and lean
        self.body.y = abs(s) * 0.035 * min(w, 1.5)
        self.torso.rotation_x = 4 * min(w, 1.5)

        # breathing (scale) + talking head nod
        self.breath += dt
        self.chest.scale_y = 1 + math.sin(self.breath * 1.6) * 0.012
        self.chest.scale_x = 1 + math.sin(self.breath * 1.6) * 0.008
        nod = 0.0
        if self.talk_amount > 0:
            self.talk_time += dt
            nod = math.sin(self.talk_time * 7) * 4 * self.talk_amount
            self.gesture = lerp(self.gesture, (math.sin(self.talk_time * 1.3) * 0.5 + 0.5) * self.talk_amount, min(1, dt * 3))
        else:
            self.gesture = lerp(self.gesture, 0, min(1, dt * 4))
        self.neck.rotation_y = lerp(self.neck.rotation_y, max(-70, min(70, self.look_yaw)), min(1, dt * 5))
        self.neck.rotation_x = nod
