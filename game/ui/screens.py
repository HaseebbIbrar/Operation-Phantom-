"""Full-screen menus: main menu, mission select, briefing, debrief, pause,
settings, controls/help and the ending.

Every screen uses the same panel/button style and the same keys
(ENTER = primary action, ESC = back), so once a player has learnt one screen
they know them all (HCI: consistency, learnability).
"""
from ursina import Entity, Text, camera, time, application, window, destroy, curve, color

from game import config
from game.ui import theme as T
from game.ui.widgets import Layer, panel, label, bar, AgencyButton, ConfirmDialog, play, wrap_text


def _fmt_time(seconds):
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


# ====================================================================== main menu
class MainMenu(Layer):
    quiet_toasts = True
    closable = False
    blocks_world = True

    def __init__(self, manager, save_error=""):
        super().__init__(manager, dim=False)
        ar = camera.aspect_ratio
        # left-side gradient so the 3D backdrop stays visible on the right
        Entity(parent=self, model="quad", color=T.c("bg_deep", 0.88), scale=(0.95, 1.2), x=-ar / 2 + 0.47, z=0.3)
        Entity(parent=self, model="quad", color=T.c("bg_deep", 0.45), scale=(ar + 0.2, 1.2), z=0.35)
        x = -ar / 2 + 0.1
        label("SENTINEL DIRECTORATE  //  INTERNAL AFFAIRS", self, (x, 0.36), T.SIZE_SMALL, T.FONT_MONO, T.ACCENT)
        label("OPERATION:", self, (x, 0.32), T.SIZE_H1 * 1.2, T.FONT_HEAD_MED, T.TEXT_DIM)
        label("PHANTOM", self, (x, 0.26), T.SIZE_TITLE * 1.25, T.FONT_HEAD, T.TEXT)
        bar(self, (x, 0.13), 0.5, 0.003, T.ACCENT_WARM)
        label("A third-person investigation in three missions.", self, (x, 0.11), T.SIZE_SMALL, col=T.TEXT_DIM)

        has_save = manager.has_save
        p = manager.progress if has_save else None
        y = 0.02
        bw = 0.42
        cont_text = "CONTINUE" + (f"   —   MISSION {p.mission}" if p and p.mission <= 3 else "")
        self.buttons = []
        self.buttons.append(AgencyButton(cont_text, manager.continue_game, self, (x + bw / 2, y), bw, 0.062,
                                         style="primary", enabled_=has_save and p is not None and p.mission <= 3))
        self.buttons.append(AgencyButton("NEW GAME", self._new_game, self, (x + bw / 2, y - 0.075), bw, 0.062))
        self.buttons.append(AgencyButton("MISSION SELECT", lambda: manager.push_layer(MissionSelect(manager)), self,
                                         (x + bw / 2, y - 0.15), bw, 0.062, enabled_=has_save))
        self.buttons.append(AgencyButton("SETTINGS", lambda: manager.push_layer(SettingsLayer(manager)), self,
                                         (x + bw / 2, y - 0.225), bw, 0.062))
        self.buttons.append(AgencyButton("CONTROLS & HELP", lambda: manager.push_layer(HelpLayer(manager)), self,
                                         (x + bw / 2, y - 0.3), bw, 0.062))
        self.buttons.append(AgencyButton("QUIT", self._quit, self, (x + bw / 2, y - 0.375), bw, 0.062,
                                         style="danger"))
        if save_error:
            label("SAVE PROBLEM: " + save_error + "  Start a new game to continue.", self, (x, -0.43),
                  T.SIZE_SMALL, col=T.DANGER, wrap=70)
        label("Python + Ursina  ·  HCI & Computer Graphics project", self, (ar / 2 - 0.03, -0.46), T.SIZE_SMALL * 0.9,
              T.FONT_MONO, T.TEXT_DIM, origin=(0.5, 0.5))

    def _new_game(self):
        if self.manager.has_save:
            self.manager.push_layer(ConfirmDialog(self.manager, "Start a new game?",
                                                  "Your saved progress will be overwritten.",
                                                  self.manager.new_game, yes_text="Start new", danger=True))
        else:
            self.manager.new_game()

    def _quit(self):
        self.manager.push_layer(ConfirmDialog(self.manager, "Quit the game?", "Progress is saved automatically.",
                                              application.quit, yes_text="Quit", danger=True))

    def handle_key(self, key):
        if key == "enter" and self.buttons[0].is_enabled:
            self.manager.continue_game()
            return True
        if key == "escape":
            self._quit()
            return True
        return False


class MissionSelect(Layer):
    quiet_toasts = True

    def __init__(self, manager):
        super().__init__(manager)
        from game.missions import MISSIONS
        p = manager.progress
        panel(self, (0, 0), (1.3, 0.7), z=0.1)
        label("MISSION SELECT", self, (-0.62, 0.32), T.SIZE_H1, T.FONT_HEAD)
        label("Replaying a mission restores your case file to how it was when that mission began.", self,
              (-0.62, 0.265), T.SIZE_SMALL, col=T.TEXT_DIM)
        for k, (n, mod) in enumerate(sorted(MISSIONS.items())):
            info = mod.INFO
            x = -0.42 + k * 0.42
            unlocked = n <= p.unlocked and (n == 1 or str(n) in p.checkpoints)
            done = n in p.completed
            panel(self, (x, -0.02), (0.38, 0.42), z=0.05, alpha=0.9)
            label(f"MISSION {n}", self, (x - 0.17, 0.17), T.SIZE_SMALL, T.FONT_MONO, T.ACCENT)
            label(info["code"], self, (x - 0.17, 0.14), T.SIZE_H2, T.FONT_HEAD)
            label(info["title"], self, (x - 0.17, 0.09), T.SIZE_SMALL, col=T.TEXT_DIM, wrap=34)
            status = "COMPLETED" if done else ("AVAILABLE" if unlocked else "LOCKED")
            label(status, self, (x - 0.17, 0.0), T.SIZE_SMALL, T.FONT_MONO,
                  T.SUCCESS if done else (T.ACCENT_WARM if unlocked else T.TEXT_DIM))
            AgencyButton("PLAY", lambda n=n: self._play(n), self, (x, -0.17), 0.3, 0.055, style="primary",
                         enabled_=unlocked)
        AgencyButton("BACK", self.close, self, (0, -0.3), 0.3, 0.05, hotkey_hint="ESC")

    def _play(self, n):
        self.manager.push_layer(ConfirmDialog(self.manager, f"Play mission {n}?",
                                              "Progress made after this mission started will be replaced.",
                                              lambda: self.manager.replay_mission(n), yes_text="Play"))


# ====================================================================== briefing / debrief
class BriefingLayer(Layer):
    quiet_toasts = True
    closable = False

    def __init__(self, manager, info, on_begin):
        super().__init__(manager)
        self.dim.color = T.c("bg_deep", 0.94)
        self.on_begin = on_begin
        ar = camera.aspect_ratio
        x = -0.62
        label(f"MISSION {info['number']}", self, (x, 0.38), T.SIZE_H2, T.FONT_MONO, T.ACCENT)
        label(info["code"], self, (x, 0.34), T.SIZE_TITLE, T.FONT_HEAD)
        label(info["title"].upper(), self, (x, 0.24), T.SIZE_H2, T.FONT_HEAD_MED, T.TEXT_DIM)
        bar(self, (x, 0.195), 1.24, 0.003, T.ACCENT_WARM)
        label(info["location"], self, (x, 0.18), T.SIZE_SMALL, T.FONT_MONO, T.ACCENT_WARM)
        self.paras = info["briefing"]
        self.text = label("", self, (x, 0.13), T.SIZE_BODY, wrap=84)
        self.full = wrap_text("\n\n".join(self.paras), 84)
        self.shown = 0.0
        self.btn = AgencyButton("BEGIN MISSION", self._begin, self, (0.47, -0.4), 0.3, 0.06, style="primary",
                                hotkey_hint="ENTER")
        label("Objectives appear top-left.   TAB opens the case file.   F1 shows the controls.", self,
              (x, -0.4), T.SIZE_SMALL, T.FONT_MONO, T.TEXT_DIM, origin=(-0.5, 0))
        play("glitch", 0.4)

    def update(self):
        if self.shown < len(self.full):
            self.shown += time.dt * 140
            self.text.text = self.full[:int(self.shown)]

    def _begin(self):
        self.close()
        self.on_begin()

    def handle_key(self, key):
        if key in ("enter", "space"):
            if self.shown < len(self.full):
                self.shown = len(self.full)
                self.text.text = self.full
            else:
                self._begin()
            return True
        return True


class DebriefLayer(Layer):
    quiet_toasts = True
    closable = False

    def __init__(self, manager, info, mission_seconds, on_continue, next_label):
        super().__init__(manager)
        self.dim.color = T.c("bg_deep", 0.94)
        self.on_continue = on_continue
        x = -0.62
        label(f"MISSION {info['number']} COMPLETE", self, (x, 0.38), T.SIZE_H2, T.FONT_MONO, T.SUCCESS)
        label(info["code"], self, (x, 0.34), T.SIZE_TITLE, T.FONT_HEAD)
        bar(self, (x, 0.24), 1.24, 0.003, T.SUCCESS)
        label("\n\n".join(info["debrief"]), self, (x, 0.2), T.SIZE_BODY, wrap=84)
        p = manager.progress
        n = info["number"]
        found = len([c for c in p.collected if manager.clues[c].mission == n])
        total = len([c for c in manager.clues.values() if c.mission == n])
        label(f"TIME  {_fmt_time(mission_seconds)}      EVIDENCE  {found}/{total}      "
              f"WRONG CALLS  {p.mistakes.get(str(n), 0)}", self, (x, -0.25), T.SIZE_SMALL, T.FONT_MONO, T.TEXT_DIM)
        label("Progress saved.", self, (x, -0.29), T.SIZE_SMALL, T.FONT_MONO, T.SUCCESS)
        AgencyButton(next_label, self._continue, self, (0.4, -0.4), 0.46, 0.06, style="primary",
                     hotkey_hint="ENTER")
        AgencyButton("MAIN MENU", manager.to_main_menu, self, (0.0, -0.4), 0.26, 0.06)
        play("success", 0.6)

    def _continue(self):
        self.close()
        self.on_continue()

    def handle_key(self, key):
        if key == "enter":
            self._continue()
        return True


# ====================================================================== pause
class PauseMenu(Layer):
    quiet_toasts = True

    def __init__(self, manager):
        super().__init__(manager)
        panel(self, (0, 0), (0.56, 0.74), z=0.1)
        label("PAUSED", self, (0, 0.32), T.SIZE_H1, T.FONT_HEAD, origin=(0, 0.5))
        info = manager.mission_info
        label(f"MISSION {info['number']}  //  {info['code']}", self, (0, 0.265), T.SIZE_SMALL, T.FONT_MONO,
              T.ACCENT, origin=(0, 0.5))
        y, bw = 0.18, 0.44
        items = [("RESUME", self.close, "primary", "ESC"),
                 ("CASE FILE", lambda: self._swap(manager.open_case_file), "secondary", "TAB"),
                 ("SETTINGS", lambda: manager.push_layer(SettingsLayer(manager)), "secondary", ""),
                 ("CONTROLS & HELP", lambda: manager.push_layer(HelpLayer(manager)), "secondary", "F1"),
                 ("RESTART MISSION", self._restart, "secondary", ""),
                 ("SAVE & MAIN MENU", self._menu, "warm", ""),
                 ("QUIT GAME", self._quit, "danger", "")]
        for text, fn, style, hint in items:
            AgencyButton(text, fn, self, (0, y), bw, 0.058, style=style, hotkey_hint=hint)
            y -= 0.072
        play("open", 0.4)

    def _swap(self, fn):
        self.close()
        fn()

    def _restart(self):
        self.manager.push_layer(ConfirmDialog(self.manager, "Restart this mission?",
                                              "Evidence and progress from this mission will be lost.",
                                              lambda: self.manager.replay_mission(self.manager.progress.mission),
                                              yes_text="Restart", danger=True))

    def _menu(self):
        self.manager.push_layer(ConfirmDialog(self.manager, "Return to the main menu?",
                                              "Your progress will be saved. You can continue from the menu.",
                                              self.manager.to_main_menu, yes_text="Main menu"))

    def _quit(self):
        def do_quit():
            self.manager.save()
            application.quit()
        self.manager.push_layer(ConfirmDialog(self.manager, "Quit the game?",
                                              "Your progress will be saved first.", do_quit, yes_text="Quit",
                                              danger=True))

    def handle_key(self, key):
        if key == "tab":
            self._swap(self.manager.open_case_file)
            return True
        if key == "f1":
            self.manager.push_layer(HelpLayer(self.manager))
            return True
        return False


# ====================================================================== settings
class Stepper(Entity):
    """Accessible value control:  LABEL   -  value  +"""

    def __init__(self, parent, y, text, get, set_, step, lo, hi, fmt):
        super().__init__(parent=parent, y=y)
        self.get, self.set_, self.step, self.lo, self.hi, self.fmt = get, set_, step, lo, hi, fmt
        label(text, self, (-0.42, 0.012), T.SIZE_BODY, T.FONT_HEAD_MED)
        AgencyButton("-", lambda: self.change(-1), self, (0.1, 0), 0.05, 0.045)
        self.value = label("", self, (0.22, 0.0), T.SIZE_BODY, T.FONT_MONO, T.ACCENT, origin=(0, 0))
        AgencyButton("+", lambda: self.change(1), self, (0.34, 0), 0.05, 0.045)
        self.refresh()

    def change(self, d):
        v = self.get()
        if isinstance(v, bool):
            self.set_(not v)
        else:
            self.set_(round(min(self.hi, max(self.lo, v + d * self.step)), 2))
        self.refresh()

    def refresh(self):
        self.value.text = self.fmt(self.get())


class SettingsLayer(Layer):
    quiet_toasts = True

    def __init__(self, manager):
        super().__init__(manager)
        s = manager.settings
        panel(self, (0, 0), (0.98, 0.82), z=0.1)
        label("SETTINGS", self, (-0.45, 0.37), T.SIZE_H1, T.FONT_HEAD)
        pct = lambda v: f"{int(round(v * 100))}%"
        onoff = lambda v: "ON" if v else "OFF"

        def setter(name, after=None):
            def f(v):
                setattr(s, name, v)
                if after:
                    after()
                manager.apply_settings()
            return f

        rows = [
            ("Mouse sensitivity", "mouse_sensitivity", 0.1, 0.2, 3.0, lambda v: f"{v:.1f}x"),
            ("Invert mouse Y", "invert_y", 0, 0, 0, onoff),
            ("Master volume", "master_volume", 0.1, 0.0, 1.0, pct),
            ("Music volume", "music_volume", 0.1, 0.0, 1.0, pct),
            ("Text size", "text_scale", 0.1, 0.8, 1.4, pct),
            ("Dynamic shadows", "shadows", 0, 0, 0, onoff),
            ("Clue glints & key hints", "show_hints", 0, 0, 0, onoff),
            ("Fullscreen", "fullscreen", 0, 0, 0, onoff),
        ]
        y = 0.27
        self.steppers = []
        for text, name, step, lo, hi, fmt in rows:
            self.steppers.append(Stepper(self, y, text, lambda n=name: getattr(s, n), setter(name), step, lo, hi, fmt))
            y -= 0.07
        label("Text size applies to newly opened screens. Shadows apply on the next mission load.", self,
              (-0.45, -0.3), T.SIZE_SMALL, col=T.TEXT_DIM, wrap=90)
        AgencyButton("RESET DEFAULTS", self._reset, self, (-0.2, -0.36), 0.3, 0.05)
        AgencyButton("DONE", self.close, self, (0.2, -0.36), 0.3, 0.05, style="primary", hotkey_hint="ESC")

    def _reset(self):
        from game.save_system import Settings
        d = Settings()
        for k in vars(d):
            setattr(self.manager.settings, k, getattr(d, k))
        self.manager.apply_settings()
        for st in self.steppers:
            st.refresh()

    def on_close(self):
        self.manager.save_settings()


# ====================================================================== help
HELP_TEXT = [
    ("MOVEMENT", "W A S D  move (relative to the camera)\nSHIFT  run\nMOUSE  orbit the camera   ARROW KEYS  orbit "
                 "without a mouse\nMOUSE WHEEL  zoom in / out"),
    ("INVESTIGATION", "Look at an object or person — it is highlighted and a prompt appears.\nE  interact: examine, "
                      "search, talk\nAmber sparkles mark evidence you have not collected yet (Settings can hide them)."),
    ("SCREENS", "TAB  case file (evidence, statements, contradictions)\nO  show / hide objectives\n"
                "B  evidence board (Mission 2)\nESC  pause / back\nF1  this help screen"),
    ("INSPECTING EVIDENCE", "Drag with the mouse or use A/D, W/S to turn the object. Some objects have a hidden "
                            "side — press F to flip them over. E adds the item to your case file."),
    ("MISSION MECHANICS", "M1  In the case file, select a statement and PRESENT the evidence that contradicts it.\n"
                          "M2  On the evidence board, pin motive, means and opportunity to a suspect, then accuse.\n"
                          "M3  Cross-reference old evidence at the review terminal, then make your final "
                          "deduction at the case table."),
]


class HelpLayer(Layer):
    quiet_toasts = True

    def __init__(self, manager):
        super().__init__(manager)
        W = 1.4
        panel(self, (0, 0), (W, 0.9), z=0.1)
        label("CONTROLS & HELP", self, (-W / 2 + 0.04, 0.42), T.SIZE_H1, T.FONT_HEAD)
        y = 0.34
        for k, (head, body) in enumerate(HELP_TEXT):
            col_x = -W / 2 + 0.04 if k % 2 == 0 else 0.03
            if k % 2 == 0 and k:
                y -= 0.24
            label(head, self, (col_x, y), T.SIZE_SMALL, T.FONT_MONO, T.ACCENT)
            label(body, self, (col_x, y - 0.03), T.SIZE_SMALL * 1.02, wrap=60)
        AgencyButton("CLOSE", self.close, self, (0, -0.4), 0.3, 0.05, style="primary", hotkey_hint="ESC")

    def handle_key(self, key):
        if key == "f1":
            self.close()
            return True
        return False


# ====================================================================== ending
class EndingLayer(Layer):
    quiet_toasts = True
    closable = False

    def __init__(self, manager):
        super().__init__(manager)
        self.dim.color = T.c("bg_deep", 0.96)
        p = manager.progress
        x = -0.62
        label("CASE CLOSED", self, (x, 0.4), T.SIZE_H2, T.FONT_MONO, T.SUCCESS)
        label("OPERATION: PHANTOM", self, (x, 0.36), T.SIZE_TITLE, T.FONT_HEAD)
        bar(self, (x, 0.26), 1.24, 0.003, T.ACCENT_WARM)
        story = ("Director Adrian Hale was arrested in Archive Nine at 00:52, standing in front of evidence locker K. "
                 "The LANTERN specification was recovered unopened. Deputy Director Iris Calder assumed command of the "
                 "Sentinel Directorate the same night.\n\nDana Cole testified. Tom Brandt testified. Elena Voss — the "
                 "easy answer — was cleared and returned to duty.\n\nYou were assigned to close a case quietly. "
                 "You closed it properly.")
        label(story, self, (x, 0.22), T.SIZE_BODY, wrap=84)
        n_clues = len(p.collected)
        total = len(manager.clues)
        hidden = len(p.examined_hidden)
        total_hidden = len([c for c in manager.clues.values() if c.hidden_detail])
        times = "   ".join(f"M{k} {_fmt_time(v)}" for k, v in sorted(p.mission_time.items()))
        stats = (f"TOTAL TIME        {_fmt_time(p.playtime)}\n"
                 f"MISSION TIMES     {times}\n"
                 f"EVIDENCE FOUND    {n_clues} / {total}\n"
                 f"HIDDEN DETAILS    {hidden} / {total_hidden}\n"
                 f"CONTRADICTIONS    {len(p.contradictions)}\n"
                 f"WRONG CALLS       {p.wrong_attempts}")
        label(stats, self, (x, -0.06), T.SIZE_SMALL * 1.05, T.FONT_MONO, T.TEXT)
        rating = "FLAWLESS" if p.wrong_attempts == 0 else ("METHODICAL" if p.wrong_attempts <= 3 else "PERSISTENT")
        label("AGENT RATING", self, (0.2, -0.06), T.SIZE_SMALL, T.FONT_MONO, T.TEXT_DIM)
        label(rating, self, (0.2, -0.09), T.SIZE_H1, T.FONT_HEAD, T.ACCENT_WARM)
        label("CREDITS  ·  Design, code, procedural art: the project team  ·  Furniture & UI sounds: Kenney (CC0)  ·  "
              "Music: 'Final Captain's Log', Ambience Pack 1 (OpenGameArt, CC0)  ·  Fonts: Rajdhani, Share Tech Mono (OFL)  ·  "
              "Engine: Ursina / Panda3D", self, (x, -0.33), T.SIZE_SMALL * 0.9, col=T.TEXT_DIM, wrap=118)
        AgencyButton("MAIN MENU", manager.to_main_menu, self, (0.47, -0.43), 0.3, 0.055, style="primary",
                     hotkey_hint="ENTER")
        play("success", 0.7)

    def handle_key(self, key):
        if key == "enter":
            self.manager.to_main_menu()
        return True
