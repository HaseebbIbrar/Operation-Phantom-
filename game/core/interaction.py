"""Object interaction: selection, highlighting, prompts and activation.

Each frame the ``InteractionSystem`` chooses ONE focused target:
  * within ``range`` of the player,
  * inside a cone in front of the camera (what the player is looking at),
  * with a clear line of sight (no wall in between),
  * scoring nearest-to-screen-centre first, then distance.

The focused object is highlighted with a pulsing Fresnel rim (shader input
``highlight_color``) and a floating marker, and the HUD shows ``[E] verb name``.
Uncollected clues additionally show a soft "glint" so players can find them
(HCI: visibility), which can be turned off in Settings.
"""
import math

from ursina import Entity, Vec3, Vec4, camera, time, color

from game.core.util import destroy_tree as destroy

from game import config
from game.world.geometry import ellipsoid_mesh, cone_mesh

HIGHLIGHT = Vec4(0.25, 0.78, 1.0, 1.0)
HIGHLIGHT_WARM = Vec4(1.0, 0.69, 0.25, 1.0)


class Interactable:
    """Something the player can use.  ``entity`` is what gets highlighted."""

    def __init__(self, entity, name, verb="Examine", on_use=None, kind="object", focus_height=0.0,
                 range_=config.INTERACT_RANGE, condition=None, clue_id=None, locked_text=None):
        self.entity = entity
        self.name = name
        self.verb = verb
        self.on_use = on_use
        self.kind = kind                # object | clue | npc | station
        self.focus_height = focus_height
        self.range = range_
        self.condition = condition      # callable -> bool (available?)
        self.clue_id = clue_id
        self.locked_text = locked_text  # shown when condition is False
        self.enabled = True
        self.glint = None

    @property
    def point(self):
        return self.entity.world_position + Vec3(0, self.focus_height, 0)

    def _targets(self):
        """Every entity below ``entity`` that owns its own shader inputs.

        Shader inputs are inherited down the scene graph, but a child that sets
        its own value (e.g. each animated joint of a character) hides the
        parent's, so the highlight has to be applied to each of them.
        """
        if getattr(self, "_target_cache", None) is None:
            out, stack = [], [self.entity]
            while stack:
                e = stack.pop()
                if getattr(getattr(e, "shader", None), "name", "") == "agency_shader":
                    out.append(e)
                stack.extend(c for c in e.children if isinstance(c, Entity) and not getattr(c, "no_highlight", False))
            self._target_cache = out or [self.entity]
        return self._target_cache

    def set_highlight(self, strength, warm=False):
        base = HIGHLIGHT_WARM if warm else HIGHLIGHT
        value = Vec4(base.x, base.y, base.z, strength)
        for e in self._targets():
            try:
                e.set_shader_input("highlight_color", value)
            except Exception:
                pass


class InteractionSystem(Entity):
    def __init__(self, player, collision, is_active, is_collected, hints_enabled):
        super().__init__()
        self.player = player
        self.collision = collision
        self.is_active = is_active            # callable: gameplay running?
        self.is_collected = is_collected      # callable(clue_id) -> bool
        self.hints_enabled = hints_enabled    # callable -> bool
        self.items = []
        self.focused = None
        self.t = 0.0
        self.marker = Entity(model=cone_mesh(0.07, 0.0, 0.14, 4), color=color.rgb(0.3, 0.8, 1.0),
                             rotation_x=180, unlit=True, visible=False)
        self.on_focus_changed = None

    def register(self, item):
        self.items.append(item)
        if item.kind == "clue":
            item.glint = Entity(model=ellipsoid_mesh(6, 8), color=color.rgba(1, 0.75, 0.35, 0.8), unlit=True,
                                scale=0.06, position=item.point + Vec3(0, 0.15, 0))
        return item

    def unregister(self, item):
        if item in self.items:
            self.items.remove(item)
        if item.glint:
            destroy(item.glint)
            item.glint = None
        if self.focused is item:
            self._set_focus(None)

    def clear(self):
        for it in list(self.items):
            self.unregister(it)
        self._set_focus(None)

    def _set_focus(self, item):
        if item is self.focused:
            return
        if self.focused is not None:
            self.focused.set_highlight(0)
        self.focused = item
        self.marker.visible = item is not None
        if self.on_focus_changed:
            self.on_focus_changed(item)

    def _score(self, item):
        if not item.enabled:
            return None
        to = item.point - (self.player.world_position + Vec3(0, 1.2, 0))
        dist = math.hypot(to.x, to.z)
        if dist > item.range:
            return None
        # angle between camera forward (flattened) and the target
        fwd = camera.forward
        f2 = Vec3(fwd.x, 0, fwd.z).normalized()
        t2 = Vec3(to.x, 0, to.z)
        if t2.length() > 0.3:
            cos_a = f2.dot(t2.normalized())
            if cos_a < math.cos(math.radians(config.INTERACT_CONE_DEG)):
                return None
        else:
            cos_a = 1.0
        # line of sight: no wall between player chest and the object
        origin = self.player.world_position + Vec3(0, 1.2, 0)
        d = item.point - origin
        length = d.length()
        if length > 0.01:
            hit = self.collision.raycast(tuple(origin), tuple(d / length), length, camera_only=True)
            if hit is not None and hit < length - 0.45:
                return None
        return (1 - cos_a) * 2.0 + dist * 0.35

    def update(self):
        self.t += time.dt
        show_hints = self.hints_enabled()
        for it in self.items:
            if it.glint:
                collected = it.clue_id and self.is_collected(it.clue_id)
                it.glint.visible = show_hints and not collected and it.enabled
                if it.glint.visible:
                    s = 0.045 + 0.02 * (math.sin(self.t * 4 + it.point.x) * 0.5 + 0.5)
                    it.glint.scale = s
                    it.glint.position = it.point + Vec3(0, 0.18 + math.sin(self.t * 2) * 0.03, 0)

        if not self.is_active():
            self._set_focus(None)
            return
        best, best_score = None, None
        for it in self.items:
            s = self._score(it)
            if s is not None and (best_score is None or s < best_score):
                best, best_score = it, s
        self._set_focus(best)
        if self.focused:
            pulse = 0.35 + 0.25 * (math.sin(self.t * 5) * 0.5 + 0.5)
            self.focused.set_highlight(pulse, warm=self.focused.kind == "clue")
            self.marker.position = self.focused.point + Vec3(0, 0.45 + math.sin(self.t * 3) * 0.05, 0)
            self.marker.rotation_y += 90 * time.dt
            self.marker.color = color.rgb(1, 0.7, 0.3) if self.focused.kind == "clue" else color.rgb(0.3, 0.8, 1)

    def interact(self):
        it = self.focused
        if it is None:
            return False
        if it.condition is not None and not it.condition():
            return it.locked_text or "Not available yet."
        if it.on_use:
            it.on_use(it)
        return True
