"""Conversation screen.

Lines are revealed with a typewriter effect; SPACE / E / ENTER / click skips
the effect or moves on.  Choices are numbered buttons (keys 1-9 also work).
Choices already asked are dimmed but still available, so the player can
re-read answers (HCI: recognition rather than recall).  Statements recorded
in the case file trigger a toast so the player knows something important was
said (HCI: feedback).
"""
from ursina import Entity, camera, time, mouse

from game.core.util import destroy_tree as destroy

from game.ui import theme as T
from game.ui.widgets import Layer, panel, label, bar, AgencyButton, play, wrap_text


class DialogueLayer(Layer):
    closable = True
    blocks_world = True

    def __init__(self, manager, runner, npc=None, role="", on_finish=None):
        super().__init__(manager, dim=False)
        self.runner = runner
        self.npc = npc
        self.on_finish = on_finish
        ar = camera.aspect_ratio
        w = min(ar - 0.12, 1.5)
        self.w = w
        # cinematic letterbox bars
        Entity(parent=self, model="quad", color=T.c("bg_deep", 0.9), scale=(ar + 0.1, 0.07), y=0.465, z=0.3)
        self.box = panel(self, (0, -0.33), (w, 0.27), alpha=0.93, z=0.1)
        self.name_text = label("", self, (-w / 2 + 0.04, -0.205), T.SIZE_H2, T.FONT_HEAD, T.ACCENT)
        self.role = label(role, self, (-w / 2 + 0.04, -0.243), T.SIZE_SMALL, T.FONT_MONO, T.TEXT_DIM)
        bar(self, (-w / 2 + 0.04, -0.265), w - 0.08, col=T.c("panel_edge"))
        self.wrap = int(w * 62)
        self.text = label("", self, (-w / 2 + 0.04, -0.28), T.SIZE_BODY * 1.05)
        self.hint = label("SPACE  continue", self, (w / 2 - 0.04, -0.435), T.SIZE_SMALL, T.FONT_MONO,
                          T.TEXT_DIM, origin=(0.5, 0.5))
        self.choice_root = Entity(parent=self)
        self.full_text = ""
        self.shown = 0.0
        self.typing = False
        self._shown_node = None
        self._show_line()
        play("open", 0.4)

    # ------------------------------------------------------------------
    def _announce_new(self):
        for sid in self.runner.new_statements:
            st = self.runner.statements[sid]
            self.manager.toast("STATEMENT RECORDED", f"{st.speaker}: \"{st.text}\"", T.c("accent"), sound="statement")
        for cid in self.runner.new_clues:
            cl = self.runner.clues[cid]
            self.manager.toast("NEW EVIDENCE", cl.title, T.ACCENT_WARM, sound="clue")
        self.runner.new_statements.clear()
        self.runner.new_clues.clear()

    def _show_line(self):
        if self.runner.finished:
            self._finish()
            return
        self._announce_new()
        self.name_text.text = self.runner.speaker.upper()
        self.full_text = wrap_text(self.runner.current_line, self.wrap)
        self.shown = 0.0
        self.typing = True
        self.text.text = ""
        self._clear_choices()
        self.hint.text = "SPACE  skip"
        if self.npc is not None:
            self.npc.speaking = True

    def _clear_choices(self):
        for c in list(self.choice_root.children):
            destroy(c)

    def _show_choices(self):
        self._clear_choices()
        choices = self.runner.choices()
        if not choices:
            self.hint.text = "SPACE  continue" if self.runner.node.get("next") else "SPACE  end conversation"
            return
        self.hint.text = "1-9  choose"
        n = len(choices)
        top = -0.205 + 0.058 * n + 0.02
        ar = camera.aspect_ratio
        x = ar / 2 - 0.05 - 0.34
        for k, (index, ch, used) in enumerate(choices):
            txt = f"{k + 1}.  {ch['text']}"
            style = "primary" if ch["text"].startswith("[") else "secondary"
            b = AgencyButton(txt, lambda i=index: self._choose(i), self.choice_root, (x, top - k * 0.058), 0.68,
                             0.05, style=style, size=T.SIZE_SMALL * 1.05)
            b.label.origin = (-0.5, 0)
            b.label.x = -0.47
            b.label.wordwrap = 70
            if used:
                b.label.color = T.c("text_dim", 0.8)
            b.choice_index = index
        self._visible_choices = [c[0] for c in choices]

    def _choose(self, index):
        if self.runner.choose(index):
            play("select", 0.5)
            self._show_line()

    def _finish_typing(self):
        self.typing = False
        self.text.text = self.full_text
        if self.npc is not None:
            self.npc.speaking = False
        if self.runner.has_more_lines():
            self.hint.text = "SPACE  continue"
        else:
            self._show_choices()

    def _advance(self):
        if self.typing:
            self._finish_typing()
            return
        if self.runner.has_more_lines():
            self.runner.advance()
            self._show_line()
            return
        if self.runner.choices():
            return  # waiting for a choice
        self.runner.advance()
        self._show_line()

    def _finish(self):
        self._announce_new()
        if self.npc is not None:
            self.npc.speaking = False
        self.close()

    def on_close(self):
        if self.npc is not None:
            self.npc.speaking = False
            self.npc.talking = False
        if self.on_finish:
            self.on_finish()

    # ------------------------------------------------------------------
    def handle_key(self, key):
        if key in ("space", "enter", "e", "left mouse down"):
            # mouse clicks on choice buttons are handled by the buttons themselves
            if key == "left mouse down" and mouse.hovered_entity and mouse.hovered_entity.has_ancestor(self.choice_root):
                return True
            self._advance()
            return True
        if key.isdigit() and not self.typing:
            k = int(key) - 1
            vis = getattr(self, "_visible_choices", [])
            if self.runner.choices() and 0 <= k < len(vis):
                self._choose(vis[k])
            return True
        return False

    def update(self):
        if self.typing:
            self.shown += time.dt * 55
            n = int(self.shown)
            if n >= len(self.full_text):
                self._finish_typing()
            else:
                self.text.text = self.full_text[:n]
