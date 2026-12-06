"""Reusable interface widgets: panels, labels, buttons, dialogs, toasts, sounds.

Screens (`Layer` subclasses) are stacked by the game manager.  Only the top
layer receives keyboard input, which prevents keys "leaking" into the game
world while a menu is open.
"""
from ursina import (Entity, Text, Button, Quad, camera, color, invoke,
                    Vec2, Vec3, curve, mouse, Audio, time)

from game.core.util import destroy_tree as destroy

from game.ui import theme as T
from game.config import AUDIO_DIR

# ---------------------------------------------------------------- sound
_sound_state = {"volume": 0.8, "cache": {}}
SOUNDS = {
    "click": "click_002", "hover": "tick_002", "open": "open_002", "close": "close_002",
    "confirm": "confirmation_002", "success": "confirmation_004", "error": "error_004",
    "back": "back_002", "clue": "maximize_006", "statement": "pluck_002",
    "objective": "bong_001", "select": "select_003", "glitch": "glitch_002",
    "drop": "drop_002", "question": "question_002",
}


def set_volume(v):
    _sound_state["volume"] = v


def play(name, volume=1.0):
    """Play a UI sound; silently does nothing if the file is unavailable."""
    key = SOUNDS.get(name, name)
    path = AUDIO_DIR / "ui" / f"{key}.ogg"
    if not path.exists():
        return
    try:
        Audio(f"assets/audio/ui/{key}.ogg", volume=volume * _sound_state["volume"], auto_destroy=True)
    except Exception:
        pass


# ---------------------------------------------------------------- basics
def wrap_text(text, width):
    """Word-wrap text to ``width`` characters, keeping existing line breaks.

    Ursina applies ``Text.wordwrap`` only when the text is first created, so any
    text that changes later (typewriter effects, detail panels) is wrapped here.
    """
    import textwrap
    return "\n".join(textwrap.fill(line, width) if line.strip() else line for line in text.split("\n"))


def panel(parent=None, position=(0, 0), scale=(0.5, 0.3), col=None, edge=True, radius=0.012, z=0, alpha=None):
    """Rounded panel with a thin accent edge."""
    parent = parent or camera.ui
    root = Entity(parent=parent, position=Vec3(position[0], position[1], z))
    if edge:
        Entity(parent=root, model=Quad(radius=radius, aspect=scale[0] / scale[1]),
               scale=(scale[0] + 0.004, scale[1] + 0.004), color=T.PANEL_EDGE, z=0.002)
    body_col = col or T.PANEL
    if alpha is not None:
        body_col = color.rgba(body_col.r, body_col.g, body_col.b, alpha)
    root.body = Entity(parent=root, model=Quad(radius=radius, aspect=scale[0] / scale[1]),
                       scale=scale, color=body_col, z=0.001)
    root.size = scale
    for e in [root] + list(root.children):
        e.ignore = True
    return root


def label(text, parent=None, position=(0, 0), size=T.SIZE_BODY, font=None, col=None,
          origin=(-0.5, 0.5), wrap=None, z=-0.01, **kwargs):
    # Ursina's Text can't lay out an empty string with a wordwrap/centred origin,
    # so start with a space and set the real text afterwards.
    # Wrapping is done here in Python (Ursina's own wordwrap is unreliable once
    # text contains line breaks or is changed later).
    if wrap and text:
        text = wrap_text(text, wrap)
    t = Text(text=text or " ", parent=parent or camera.ui, position=Vec3(position[0], position[1], z),
             scale=T.ts(size), origin=origin, color=col or T.TEXT, **kwargs)
    if font:
        t.font = font
    if not text:
        t.text = ""
    t.ignore = True          # static text: skip Ursina's per-frame entity loop
    return t


def bar(parent, position, width, height=0.0025, col=None, z=-0.01):
    return Entity(parent=parent, model="quad", position=Vec3(position[0], position[1], z),
                  scale=(width, height), origin=(-0.5, 0), color=col or T.ACCENT, ignore=True)


class AgencyButton(Button):
    """Consistent button: hover highlight, click sound, optional disabled state."""

    STYLES = {
        "primary": (T.c("accent", 0.22), T.c("accent", 0.45), T.ACCENT),
        "secondary": (T.c("navy", 0.95), T.c("muted_blue", 0.6), T.TEXT),
        "danger": (T.c("danger", 0.2), T.c("danger", 0.45), T.DANGER),
        "warm": (T.c("accent_warm", 0.18), T.c("accent_warm", 0.4), T.ACCENT_WARM),
    }

    def __init__(self, text, on_click=None, parent=None, position=(0, 0), width=0.32, height=0.055,
                 style="secondary", enabled_=True, size=T.SIZE_BODY, hotkey_hint="", **kwargs):
        base, hover, txt = self.STYLES[style]
        super().__init__(parent=parent or camera.ui, model=Quad(radius=0.008, aspect=width / height),
                         position=position, scale=(width, height), color=base,
                         highlight_color=hover, pressed_color=hover, text="", **kwargs)
        self.base_color = base
        self.label = Text(text or " ", parent=self, origin=(0, 0), scale=(T.ts(size) / width, T.ts(size) / height),
                          color=txt, z=-0.1, font=T.FONT_HEAD_MED)
        if hotkey_hint:
            Text(hotkey_hint, parent=self, origin=(0.5, 0), x=0.46, scale=(0.8 / width, 0.8 / height),
                 color=T.TEXT_DIM, z=-0.1, font=T.FONT_MONO)
        self._callback = on_click
        self.set_enabled(enabled_)

    def set_enabled(self, value):
        self.is_enabled = value
        self.alpha_factor = 1 if value else 0.35
        self.label.alpha = 1 if value else 0.4
        self.disabled = not value

    def on_mouse_enter(self):
        if getattr(self, "is_enabled", True):
            play("hover", 0.25)

    def on_click(self):
        if not getattr(self, "is_enabled", True):
            play("error", 0.5)
            return
        play("click", 0.6)
        if self._callback:
            self._callback()


# ---------------------------------------------------------------- layer
class Layer(Entity):
    """A full-screen UI layer managed by the game manager's stack."""
    closable = True          # Esc closes it
    blocks_world = True      # freezes the 3D world while open
    quiet_toasts = False     # hold corner notifications while this screen is open
    show_cursor = True

    def __init__(self, manager, dim=True, **kwargs):
        super().__init__(parent=camera.ui, **kwargs)
        self.manager = manager
        if dim:
            self.dim = Entity(parent=self, model="quad", scale=(4, 2), color=T.OVERLAY, z=0.5)

    def handle_key(self, key):
        """Return True if the key was consumed."""
        return False

    def add_feedback_line(self, position, width_chars=90):
        """Create the panel's inline feedback line (used instead of toasts so the
        message appears where the player is looking and never covers the panel)."""
        self._fb = label("", self, position, T.SIZE_SMALL * 1.05, col=T.TEXT, z=-0.05)
        self._fb_chars = width_chars

    def say(self, title, text, col=None, sound=None, **_):
        col = col or T.TEXT
        if getattr(self, "_fb", None) is None:
            self.manager.toast(title, text, col, sound=sound)
            return
        self._fb.text = wrap_text(f"{title} — {text}", self._fb_chars)
        self._fb.color = col
        if sound:
            play(sound, 0.6)

    def on_close(self):
        pass

    def close(self):
        self.manager.pop_layer(self)


class ConfirmDialog(Layer):
    """Modal confirmation for important / irreversible actions (HCI: error prevention)."""

    def __init__(self, manager, title, message, on_yes, on_no=None, yes_text="Confirm",
                 no_text="Cancel", danger=False):
        super().__init__(manager)
        self.on_yes, self.on_no = on_yes, on_no
        panel(self, (0, 0), (0.78, 0.36), z=0.1)
        label(title.upper(), self, (-0.36, 0.14), T.SIZE_H2, T.FONT_HEAD, T.ACCENT_WARM if not danger else T.DANGER)
        label(message, self, (-0.36, 0.07), T.SIZE_BODY, wrap=52)
        AgencyButton(no_text, self._no, self, (-0.18, -0.12), 0.3, style="secondary", hotkey_hint="ESC")
        AgencyButton(yes_text, self._yes, self, (0.18, -0.12), 0.3,
                     style="danger" if danger else "primary", hotkey_hint="ENTER")
        play("question", 0.6)

    def _yes(self):
        self.close()
        if self.on_yes:
            self.on_yes()

    def _no(self):
        self.close()
        if self.on_no:
            self.on_no()

    def handle_key(self, key):
        if key in ("enter", "y"):
            self._yes()
            return True
        if key in ("escape", "n"):
            self._no()
            return True
        return True  # modal: swallow everything


class ToastStack(Entity):
    """Small notifications in the top-right corner (HCI: visible feedback).

    At most ``MAX`` toasts are shown; a new one pushes the oldest out, so the
    stack never grows over the rest of the screen.  Long texts are cut to two
    lines – the full information is always in the case file.
    """
    MAX = 4
    WIDTH = 0.42

    def __init__(self):
        super().__init__(parent=camera.ui)
        self.items = []
        self.pending = []        # toasts raised while a full screen holds them
        self.held = False

    def set_held(self, held):
        """While a full screen (board, case file, briefing...) is open, notifications
        wait instead of covering it; they appear when the screen closes."""
        if held == self.held:
            return
        self.held = held
        self.enabled = not held
        if not held:
            pending, self.pending = self.pending[-self.MAX:], []
            for args in pending:
                self.show(*args)

    def clear(self):
        self.pending = []
        for it in list(self.items):
            self._dismiss(it, relayout=False)

    @staticmethod
    def _two_lines(text, width=33):
        lines = wrap_text(text, width).split("\n")
        if len(lines) > 2:
            lines = lines[:2]
            lines[1] = lines[1][:width - 3].rstrip() + "..."
        return "\n".join(lines)

    def _layout(self, animate=True):
        y = 0.43
        for it in self.items:
            target = y - it.h / 2
            if animate:
                it.animate_y(target, duration=0.18)
            else:
                it.y = target
            y -= it.h + 0.01

    def show(self, title, text="", accent=None, duration=3.5, sound=None):
        if self.held:
            self.pending.append((title, text, accent, duration, None))
            if sound:
                play(sound, 0.7)
            return
        accent = accent or T.ACCENT
        while len(self.items) >= self.MAX:
            self._dismiss(self.items[0], relayout=False)
        body = self._two_lines(text) if text else ""
        n_lines = body.count("\n") + 1 if body else 0
        h = 0.045 + 0.024 * n_lines
        width = self.WIDTH
        root = Entity(parent=self, x=camera.aspect_ratio * 0.5 - 0.02, z=-0.2)
        root.h = h
        panel(root, (-width / 2, 0), (width, h), z=0)
        Entity(parent=root, model="quad", position=(-width + 0.004, 0, -0.01), scale=(0.006, h - 0.012),
               color=accent, ignore=True)
        if len(title) > 34:
            title = title[:32].rstrip() + "..."
        label(title, root, (-width + 0.02, h / 2 - 0.01), T.SIZE_SMALL * 1.05, T.FONT_HEAD, accent)
        if body:
            label(body, root, (-width + 0.02, h / 2 - 0.036), T.SIZE_SMALL, col=T.TEXT)
        self.items.append(root)
        self._layout(animate=False)
        root.x += 0.3
        root.animate_x(root.x - 0.3, duration=0.25, curve=curve.out_expo)
        if sound:
            play(sound, 0.7)
        invoke(self._dismiss, root, delay=duration)

    def _dismiss(self, root, relayout=True):
        if root in self.items:
            self.items.remove(root)
            destroy(root)
            if relayout:
                self._layout()
