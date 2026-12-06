"""Non-player characters.

An NPC is a procedural Humanoid plus behaviour:
* idles with breathing and small weight shifts,
* turns its head (and then its body) towards the player when nearby,
* gestures and nods while speaking in a dialogue,
* shows a floating name tag when the player is close.
"""
import math

from ursina import Entity, Text, Vec3, color, lerp

from game.core import clock
from game.world.characters import Humanoid
from game.ui import theme as T


class NPC(Entity):
    def __init__(self, npc_id, definition, player, **kwargs):
        super().__init__(**kwargs)
        self.npc_id = npc_id
        self.definition = definition
        self.player = player
        self.body = Humanoid(definition["outfit"], parent=self)
        self.home_yaw = self.rotation_y
        self.talking = False
        self.speaking = False
        self.tag = Text(definition["name"], parent=self, y=2.12, scale=4.5, origin=(0, 0), billboard=True,
                        color=T.TEXT, font=T.FONT_HEAD)
        self.role_tag = Text(definition.get("role", ""), parent=self, y=2.02, scale=3.2, origin=(0, 0),
                             billboard=True, color=T.TEXT_DIM, font=T.FONT_MONO)
        self.t = hash(npc_id) % 100 / 10
        self.tag.ignore = self.role_tag.ignore = True
        self.tag_shown = None
        self._show_tags(False)

    def _show_tags(self, show):
        # toggled only on change: rebuilding or re-colouring Text every frame is expensive
        if show != self.tag_shown:
            self.tag_shown = show
            self.tag.visible = self.role_tag.visible = show

    def update(self):
        dt = clock.world_dt()
        if dt <= 0 and not self.talking:
            return
        dt = dt or 1 / 60
        self.t += dt
        to = self.player.world_position - self.world_position
        dist = math.hypot(to.x, to.z)
        near = dist < 4.5
        # name tags appear when close (hidden during the conversation close-up)
        self._show_tags(2.4 < dist < 6 and not self.talking)

        target_yaw = math.degrees(math.atan2(to.x, to.z)) if (near or self.talking) else self.home_yaw
        rel = (target_yaw - self.rotation_y + 180) % 360 - 180
        if self.talking or (near and abs(rel) > 75):
            # turn the whole body
            self.rotation_y += rel * min(1, dt * 3)
            rel = (target_yaw - self.rotation_y + 180) % 360 - 180
        elif not near:
            back = (self.home_yaw - self.rotation_y + 180) % 360 - 180
            self.rotation_y += back * min(1, dt * 1.5)
        self.body.look_yaw = rel if (near or self.talking) else 0
        self.body.talk_amount = lerp(self.body.talk_amount, 1.0 if self.speaking else 0.0, min(1, dt * 5))
        # gentle weight shift
        self.body.body.x = math.sin(self.t * 0.6) * 0.012
        self.body.animate(dt, 0)
