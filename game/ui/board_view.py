"""Mission 2 evidence board.

Each suspect has three slots – MOTIVE, MEANS, OPPORTUNITY.  Select a piece
of evidence on the left, then click a slot to pin it (a clue can only be
pinned once; pinning it elsewhere moves it).  ACCUSE asks for confirmation
(HCI: confirmation for irreversible actions) and then reports which slots
hold up and which do not, so a wrong accusation teaches instead of punishing.
"""
from ursina import Entity, camera

from game.core.util import destroy_tree as destroy

from game.ui import theme as T
from game.ui.widgets import Layer, panel, label, bar, AgencyButton, ConfirmDialog, play
from game.ui.case_file import ItemList, clue_items
from game.core.deduction import SLOTS, place, clear_slot, evaluate_accusation

SLOT_LABELS = {"motive": "MOTIVE", "means": "MEANS", "opportunity": "OPPORTUNITY"}


class BoardLayer(Layer):
    quiet_toasts = True

    def __init__(self, manager):
        super().__init__(manager)
        self.m = manager
        self.board_def = manager.mission.BOARD
        self.suspects = manager.mission.SUSPECTS
        self.verdict = {}            # "suspect|slot" -> True/False after an accusation
        ar = camera.aspect_ratio
        W = min(ar - 0.08, 1.66)
        self.W = W
        left = -W / 2
        panel(self, (0, 0), (W, 0.92), z=0.1, col=T.c("navy", 0.97))
        label("EVIDENCE BOARD", self, (left + 0.03, 0.44), T.SIZE_H1, T.FONT_HEAD)
        label("Select evidence, then click a slot. Every accusation needs motive, means and opportunity.",
              self, (left + 0.03, 0.385), T.SIZE_SMALL, col=T.TEXT_DIM)
        AgencyButton("CLOSE", self.close, self, (W / 2 - 0.12, -0.425), 0.18, 0.045, hotkey_hint="ESC")
        self.list = ItemList(self, (left + 0.03, 0.33), 0.5, self._on_select, row_h=0.068, rows=10)
        self.list.empty_text = "No evidence collected yet."
        self.cols = Entity(parent=self)
        self.add_feedback_line((left + 0.56, -0.385), 80)
        self._refresh()
        play("open", 0.5)

    def _evidence_ids(self):
        return list(reversed(self.m.progress.collected))

    def _refresh(self):
        board = self.m.progress.board
        used = set(board.values())
        self.list.set_items(clue_items(self.m, self._evidence_ids(), used=used))
        self._draw_columns()

    def _on_select(self, cid):
        play("select", 0.3)

    def _draw_columns(self):
        for c in list(self.cols.children):
            destroy(c)
        board = self.m.progress.board
        x0 = -self.W / 2 + 0.58
        col_w = (self.W / 2 - 0.03 - x0) / 3
        for k, s in enumerate(self.suspects):
            cx = x0 + col_w * k + col_w / 2
            card = panel(self.cols, (cx, 0.0), (col_w - 0.02, 0.74), z=0.05, alpha=0.95)
            label(s["name"], self.cols, (cx, 0.335), T.SIZE_H2, T.FONT_HEAD, T.TEXT, origin=(0, 0.5))
            label(s["role"].upper(), self.cols, (cx, 0.285), T.SIZE_SMALL, T.FONT_MONO, T.TEXT_DIM, origin=(0, 0.5))
            bar(self.cols, (cx - (col_w - 0.06) / 2, 0.255), col_w - 0.06, col=T.c("panel_edge"))
            for j, slot in enumerate(SLOTS):
                key = f"{s['id']}|{slot}"
                cid = board.get(key)
                y = 0.18 - j * 0.15
                verdict = self.verdict.get(key)
                style = "secondary"
                if verdict is True:
                    style = "primary"
                elif verdict is False:
                    style = "danger"
                b = AgencyButton("", lambda sid=s["id"], sl=slot: self._click_slot(sid, sl), self.cols, (cx, y),
                                 col_w - 0.05, 0.12, style=style)
                label(SLOT_LABELS[slot], self.cols, (cx - (col_w - 0.05) / 2 + 0.012, y + 0.05), T.SIZE_SMALL * 0.85,
                      T.FONT_MONO, T.ACCENT_WARM, z=-0.03)
                if cid:
                    c = self.m.clues[cid]
                    label(c.title, self.cols, (cx - (col_w - 0.05) / 2 + 0.012, y + 0.02), T.SIZE_SMALL,
                          T.FONT_HEAD_MED, T.TEXT, z=-0.03, wrap=int(col_w * 70))
                    AgencyButton("x", lambda sid=s["id"], sl=slot: self._clear(sid, sl), self.cols,
                                 (cx + (col_w - 0.05) / 2 - 0.02, y + 0.04), 0.03, 0.03, style="danger")
                else:
                    label("— empty —", self.cols, (cx, y - 0.005), T.SIZE_SMALL, col=T.TEXT_DIM, z=-0.03,
                          origin=(0, 0.5))
            AgencyButton(f"ACCUSE {s['name'].split()[0].upper()}", lambda sid=s["id"]: self._accuse(sid),
                         self.cols, (cx, -0.31), col_w - 0.05, 0.06, style="danger")

    def _click_slot(self, suspect, slot):
        cid = self.list.selected
        if cid is None:
            self.say("SELECT EVIDENCE FIRST", "Choose a piece of evidence on the left, then click a slot.",
                         T.TEXT_DIM, sound="error")
            return
        place(self.m.progress.board, suspect, slot, cid)
        self.verdict.clear()
        play("drop", 0.6)
        self._refresh()

    def _clear(self, suspect, slot):
        clear_slot(self.m.progress.board, suspect, slot)
        self.verdict.clear()
        play("back", 0.5)
        self._refresh()

    def _accuse(self, suspect):
        result = evaluate_accusation(self.board_def, self.m.progress.board, suspect)
        name = next(s["name"] for s in self.suspects if s["id"] == suspect)
        if not result.complete:
            self.say("CASE INCOMPLETE", f"Pin a motive, a means and an opportunity on {name} before accusing.",
                         T.DANGER, sound="error")
            return
        self.m.push_layer(ConfirmDialog(self.m, "Name the mole?",
                                        f"You are about to formally accuse {name}. Director Hale will be informed.",
                                        lambda: self._resolve(result, name), yes_text="Accuse", danger=True))

    def _resolve(self, result, name):
        for v in result.verdicts:
            self.verdict[f"{result.suspect}|{v.slot}"] = v.valid
        if result.correct:
            self.m.progress.set_flag("mole_named")
            self.say("MOLE IDENTIFIED", f"The evidence holds: {name}. Interrogate him.", T.SUCCESS,
                         sound="success", duration=5)
            self.m.save()
        else:
            self.m.progress.add_mistake()
            weak = ", ".join(SLOT_LABELS[s] for s in result.weak_slots)
            fb = self.board_def["feedback"].get(result.suspect)
            if result.suspect == self.board_def["culprit"]:
                msg = f"Right instinct, weak case. These slots don't hold up: {weak}."
            else:
                msg = fb or f"These slots don't hold up: {weak}."
            self.say("ACCUSATION REJECTED", msg, T.DANGER, sound="error", duration=7)
        self._draw_columns()

    def handle_key(self, key):
        if key in ("down arrow",):
            self.list.move(1)
            return True
        if key in ("up arrow",):
            self.list.move(-1)
            return True
        if key == "b":
            self.close()
            return True
        return False
