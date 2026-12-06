"""In-game heads-up display.

* top-left   – mission code + objective list with counters (HCI: visible goals)
* bottom     – interaction prompt "[E] Examine  Waste Bin" (HCI: affordance)
* bottom-left– key hints (HCI: instructions; can be hidden in Settings)
* top-right  – toast notifications (HCI: feedback), see widgets.ToastStack
* centre     – a small aim dot so players know what the camera is looking at

The HUD never owns game state: the manager calls ``refresh_objectives`` and
``set_prompt`` when things change.
"""
from ursina import Entity, Quad, Text, camera, color, curve, time, Vec3

from game.core.util import destroy_tree as destroy

from game.ui import theme as T
from game.ui.widgets import panel, label, bar


class HUD(Entity):
    def __init__(self, manager):
        super().__init__(parent=camera.ui)
        self.manager = manager
        ar = camera.aspect_ratio
        left = -ar / 2 + 0.03

        # ---------------- objectives
        self.obj_root = Entity(parent=self, position=(left, 0.46, 0))
        # soft backdrop keeps objectives readable over bright scenery (HCI: readability)
        self.obj_bg = Entity(parent=self.obj_root, model=Quad(radius=0.012), origin=(-0.5, 0.5),
                             position=(-0.015, 0.02, 0.01), scale=(0.5, 0.2), color=T.c("bg_deep", 0.55),
                             ignore=True)
        self.mission_label = label("", self.obj_root, (0, 0), T.SIZE_SMALL, T.FONT_MONO, T.ACCENT)
        self.mission_title = label("", self.obj_root, (0, -0.028), T.SIZE_H2, T.FONT_HEAD, T.TEXT)
        bar(self.obj_root, (0, -0.075), 0.42, col=T.c("accent", 0.6))
        self.obj_lines = []
        self.objectives_visible = True

        # ---------------- interaction prompt
        self.prompt_root = Entity(parent=self, position=(0, -0.33, 0), enabled=False)
        self.prompt_bg = panel(self.prompt_root, (0, 0), (0.5, 0.062), alpha=0.86)
        self.prompt_key = Entity(parent=self.prompt_root, model="quad", position=(-0.2, 0, -0.01),
                                 scale=(0.04, 0.04), color=T.ACCENT)
        Text("E", parent=self.prompt_root, position=(-0.2, 0, -0.02), origin=(0, 0), scale=T.ts(1.3),
             color=T.c("bg_deep"), font=T.FONT_HEAD)
        self.prompt_verb = label("", self.prompt_root, (-0.165, 0.016), T.SIZE_SMALL, T.FONT_MONO, T.ACCENT)
        self.prompt_name = label("", self.prompt_root, (-0.165, -0.002), T.SIZE_BODY, T.FONT_HEAD_MED, T.TEXT)
        self.prompt_state = label("", self.prompt_root, (0.235, 0.0), T.SIZE_SMALL, T.FONT_MONO, T.TEXT_DIM,
                                  origin=(0.5, 0))

        # ---------------- key hints
        self.hints = label("WASD move   SHIFT run   MOUSE look   WHEEL zoom   E interact\n"
                           "TAB case file   O objectives   ESC pause   F1 help",
                           self, (left, -0.43), T.SIZE_SMALL * 0.9, T.FONT_MONO, T.c("text_dim", 0.85))

        # ---------------- aim dot
        self.dot = Entity(parent=self, model="circle", scale=0.006, color=T.c("text", 0.55))

        # ---------------- case-file counter (bottom-right)
        self.case_counter = label("", self, (ar / 2 - 0.03, -0.43), T.SIZE_SMALL, T.FONT_MONO, T.ACCENT_WARM,
                                  origin=(0.5, 0.5))
        self._flash = 0.0

    # ------------------------------------------------------------------
    def set_mission(self, info):
        self.mission_label.text = f"MISSION {info['number']}  //  {info['code']}"
        self.mission_title.text = info["title"]

    def refresh_objectives(self, tracker):
        for t in self.obj_lines:
            destroy(t)
        self.obj_lines = []
        if tracker is None:
            return
        y = -0.095
        # completed objectives first (struck through look), then active ones
        for o in tracker.objectives:
            done = tracker.is_done(o["id"])
            active = o in tracker.active
            if not done and not active:
                continue
            counter = tracker.counter(o)
            suffix = f"  {counter[0]}/{counter[1]}" if counter and not done else ""
            mark = "[x]" if done else "[  ]"
            col = T.c("text_dim", 0.55) if done else T.TEXT
            t = label(f"{mark}  {o['text']}{suffix}", self.obj_root, (0, y), T.SIZE_SMALL, col=col, wrap=58)
            if not done:
                t.color = T.TEXT
            self.obj_lines.append(t)
            y -= 0.034 * (1 + t.text.count("\n"))
        self.obj_bg.scale_y = -y + 0.01
        self._set_obj_visible(self.objectives_visible)

    def toggle_objectives(self):
        self.objectives_visible = not self.objectives_visible
        self._set_obj_visible(self.objectives_visible)

    def _set_obj_visible(self, v):
        for t in self.obj_lines:
            t.enabled = v
        self.obj_bg.enabled = v

    def set_prompt(self, item, collected=False):
        locked = item is not None and item.condition is not None and not item.condition()
        key = (id(item), collected, locked)
        if key == getattr(self, "_prompt_key", None):
            return                      # unchanged: don't rebuild text geometry every frame
        self._prompt_key = key
        if item is None:
            self.prompt_root.enabled = False
            return
        self.prompt_root.enabled = True
        self.prompt_verb.text = item.verb.upper()
        self.prompt_name.text = item.name
        if item.condition is not None and not item.condition():
            self.prompt_state.text = "LOCKED"
            self.prompt_state.color = T.DANGER
        elif item.kind == "clue" and collected:
            self.prompt_state.text = "IN CASE FILE"
            self.prompt_state.color = T.SUCCESS
        elif item.kind == "clue":
            self.prompt_state.text = "EVIDENCE"
            self.prompt_state.color = T.ACCENT_WARM
        else:
            self.prompt_state.text = ""
        self.prompt_key.color = T.ACCENT_WARM if item.kind == "clue" else T.ACCENT

    def set_case_count(self, clues, statements):
        self.case_counter.text = f"CASE FILE  {clues} evidence  ·  {statements} statements   [TAB]"
        self._flash = 1.0

    def show_hints(self, value):
        self.hints.enabled = value

    def update(self):
        if self._flash > 0:
            self._flash = max(0.0, self._flash - time.dt * 1.5)
            k = self._flash
            self.case_counter.color = T.c("accent_warm", 1.0) if k > 0 else T.c("accent_warm", 0.75)
            self.case_counter.scale = T.ts(T.SIZE_SMALL) * (1 + 0.25 * k)
