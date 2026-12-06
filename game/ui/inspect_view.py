"""Evidence inspector: examine a clue as a 3D object.

The camera is temporarily moved to an empty "studio" far below the level, so
the object can be shown large and well lit without walls clipping through it.
A dedicated point light (the "inspector lamp") lights the object; it is the
only light added at runtime and fits inside the shader's 8-light budget.

Controls (shown on screen):
  drag mouse / A D  rotate    W S  tilt    wheel  zoom    F  flip over
  E  add to case file         R  cross-reference (Mission 3)    ESC  close

CG concepts shown here: model transformations (rotation, scale, translation),
camera re-parenting, a spot-lit object with specular highlights.
"""
import math

from ursina import Entity, camera, held_keys, mouse, time, Vec3, color, lerp

from game.core.util import destroy_tree as destroy

from game.ui import theme as T
from game.ui.widgets import Layer, panel, label, bar, AgencyButton, play, wrap_text
from game.world.props import clue_prop
from game.world.geometry import ellipsoid_mesh

STUDIO_POS = Vec3(0, -300, 0)


def _all_descendants(e):
    out, stack = [], [e]
    while stack:
        n = stack.pop()
        out.append(n)
        stack.extend(n.children)
    return out


class InspectLayer(Layer):
    closable = True
    blocks_world = True

    def __init__(self, manager, clue, mode="view", on_collect=None, on_revisit=None):
        super().__init__(manager, dim=False)
        self.clue = clue
        self.mode = mode                 # collect | view | revisit
        self.on_collect = on_collect
        self.on_revisit = on_revisit
        progress = manager.progress
        self.hidden_found = clue.id in progress.examined_hidden
        self.revisited = clue.id in progress.revisited

        # ---------------- studio (3D)
        self.studio = Entity(position=STUDIO_POS)
        Entity(parent=self.studio, model=ellipsoid_mesh(16, 24), scale=8, color=T.c("bg_deep"),
               double_sided=True, unlit=True)
        self.pivot = Entity(parent=self.studio, position=(0.09, 0, 0.62))
        self.obj = clue_prop(clue.prop, parent=self.pivot, seed=sum(map(ord, clue.id)) % 50)
        self._normalise()
        for n in _all_descendants(self.obj):
            if getattr(n, "shader", None) is not None:
                try:
                    n.set_shader_input("receive_shadows", 0)
                    n.set_shader_input("fog_color", (0, 0, 0, 0))
                except Exception:
                    pass
        self.yaw, self.pitch = 20.0, -15.0
        self.target_yaw, self.target_pitch = self.yaw, self.pitch
        self.dist = 0.7

        self._saved_cam = (camera.parent, camera.position, camera.rotation, camera.fov)
        self.manager.rig.suspended = True
        camera.parent = self.studio
        camera.position = (0, 0, 0)
        camera.rotation = (0, 0, 0)
        camera.fov = 50
        self.lamp = None
        lights = manager.level.lights if manager.level else None
        if lights is not None:
            try:
                self.lamp = lights.point(tuple(STUDIO_POS + Vec3(-0.35, 0.45, 0.15)), (1.0, 0.95, 0.88), 2.2,
                                         radius=3.0)
            except RuntimeError:
                self.lamp = None
        self.lights = lights

        # ---------------- information panel (2D)
        ar = camera.aspect_ratio
        x0 = -ar / 2 + 0.05
        cat_col = T.CATEGORY_COLORS.get(clue.category, T.ACCENT)
        panel(self, (x0 + 0.3, 0.0), (0.6, 0.9), alpha=0.9, z=0.1)
        label("EVIDENCE INSPECTION", self, (x0 + 0.02, 0.425), T.SIZE_SMALL, T.FONT_MONO, T.TEXT_DIM)
        label(clue.title, self, (x0 + 0.02, 0.395), T.SIZE_H1, T.FONT_HEAD, T.TEXT, wrap=30)
        label(T.CATEGORY_LABELS.get(clue.category, ""), self, (x0 + 0.02, 0.325), T.SIZE_SMALL, T.FONT_MONO,
              cat_col)
        bar(self, (x0 + 0.02, 0.3), 0.56, col=cat_col)
        self.detail = label(clue.detail, self, (x0 + 0.02, 0.28), T.SIZE_SMALL * 1.05, wrap=50)
        self.hidden_label = label("", self, (x0 + 0.02, -0.12), T.SIZE_SMALL * 1.05, col=T.ACCENT_WARM, wrap=50)
        self.revisit_label = label("", self, (x0 + 0.02, -0.25), T.SIZE_SMALL * 1.05, col=T.c("accent"), wrap=50)
        self._refresh_hidden()
        self._refresh_revisit()

        label("DRAG / A D rotate    W S tilt    WHEEL zoom    F flip", self, (0.12, -0.44), T.SIZE_SMALL,
              T.FONT_MONO, T.TEXT_DIM, origin=(0, 0.5))

        # ---------------- buttons
        bx = x0 + 0.3
        if mode == "collect":
            self.primary = AgencyButton("ADD TO CASE FILE", self._collect, self, (bx, -0.36), 0.52, 0.06,
                                        style="warm", hotkey_hint="E")
        elif mode == "revisit":
            self.primary = AgencyButton("CROSS-REFERENCE WITH ARCHIVE", self._revisit, self, (bx, -0.36), 0.52,
                                        0.06, style="primary", hotkey_hint="R", enabled_=not self.revisited)
        else:
            self.primary = None
        AgencyButton("CLOSE", self.close, self, (bx, -0.42 if mode != "view" else -0.39), 0.52, 0.045,
                     hotkey_hint="ESC")
        if clue.hidden_side and not self.hidden_found:
            self.hint_flip = label("This object has another side. Turn it over.", self, (0.12, 0.43),
                                   T.SIZE_SMALL, T.FONT_MONO, T.ACCENT_WARM, origin=(0, 0.5))
        play("open", 0.5)

    # ------------------------------------------------------------------
    def _normalise(self):
        """Scale the prop so its largest dimension is ~0.26 m and centre it on the pivot."""
        self.obj.rotation_x = -60 if self.clue.prop in ("document", "printout", "receipt", "sticky", "envelope",
                                                         "tag", "folder", "phone", "terminal", "keytag") else 0
        holder = Entity(parent=self.pivot)
        self.obj.parent = holder
        try:
            mn, mx = self.obj.getTightBounds(holder)
            size = max(mx.x - mn.x, mx.y - mn.y, mx.z - mn.z)
            centre = (mn + mx) * 0.5
            self.obj.position = self.obj.position - Vec3(centre.x, centre.y, centre.z)
        except Exception:
            size = 0.2
        holder.scale = 0.2 / max(size, 0.01)
        self.holder = holder

    def _refresh_hidden(self):
        if self.clue.hidden_detail and self.hidden_found:
            self.hidden_label.text = wrap_text("HIDDEN DETAIL\n" + self.clue.hidden_detail, 50)
        else:
            self.hidden_label.text = ""

    def _refresh_revisit(self):
        if self.clue.revisit_note and (self.revisited or self.mode == "revisit" and self.revisited):
            self.revisit_label.text = wrap_text("ARCHIVE CROSS-REFERENCE\n" + self.clue.revisit_note, 50)
        else:
            self.revisit_label.text = ""

    def _collect(self):
        if self.on_collect:
            self.on_collect(self.clue)
        self.close()

    def _revisit(self):
        if self.revisited:
            return
        self.revisited = True
        if self.on_revisit:
            self.on_revisit(self.clue)
        self._refresh_revisit()
        if self.primary:
            self.primary.set_enabled(False)

    def _check_hidden(self):
        if not self.clue.hidden_side or self.hidden_found:
            return
        facing_back = abs(((self.yaw % 360) - 180)) < 50
        if facing_back:
            self.hidden_found = True
            self.manager.on_hidden_found(self.clue)
            self._refresh_hidden()
            if hasattr(self, "hint_flip"):
                self.hint_flip.text = "Hidden detail found."
                self.hint_flip.color = T.SUCCESS

    # ------------------------------------------------------------------
    def handle_key(self, key):
        if key == "e" and self.mode == "collect":
            self._collect()
            return True
        if key == "r" and self.mode == "revisit":
            self._revisit()
            return True
        if key == "f":
            self.target_yaw += 180
            play("select", 0.4)
            return True
        if key == "scroll up":
            self.dist = max(0.38, self.dist - 0.06)
            return True
        if key == "scroll down":
            self.dist = min(1.0, self.dist + 0.06)
            return True
        return False

    def update(self):
        dt = time.dt
        if held_keys["left mouse"] and not (mouse.hovered_entity and mouse.hovered_entity.has_ancestor(self)):
            self.target_yaw -= mouse.velocity[0] * 400
            self.target_pitch += mouse.velocity[1] * 300
        self.target_yaw += (held_keys["a"] - held_keys["d"]) * 120 * dt
        self.target_pitch += (held_keys["w"] - held_keys["s"]) * 90 * dt
        self.target_pitch = max(-80, min(80, self.target_pitch))
        self.yaw = lerp(self.yaw, self.target_yaw, min(1, dt * 10))
        self.pitch = lerp(self.pitch, self.target_pitch, min(1, dt * 10))
        self.pivot.rotation = Vec3(self.pitch, self.yaw, 0)
        self.pivot.z = lerp(self.pivot.z, self.dist, min(1, dt * 8))
        self._check_hidden()

    def on_close(self):
        parent, pos, rot, fov = self._saved_cam
        camera.parent = parent
        camera.position = pos
        camera.rotation = rot
        camera.fov = fov
        self.manager.rig.suspended = False
        if self.lamp is not None and self.lights is not None:
            self.lights.remove(self.lamp)
            destroy(self.lamp)
        destroy(self.studio)
        play("close", 0.4)
