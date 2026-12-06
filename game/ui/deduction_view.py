"""Mission 3: archive review terminal and the final deduction at the case table.

ReviewLayer     – choose an older piece of evidence and cross-reference it with
                  the archive (opens the inspector in "revisit" mode).
DeductionLayer  – answer WHO / HOW / WHY, each backed by one piece of evidence.
                  Submitting asks for confirmation; the result marks every
                  question as correct, wrong answer, or weak evidence.
"""
from ursina import Entity, camera

from game.core.util import destroy_tree as destroy

from game.ui import theme as T
from game.ui.widgets import Layer, panel, label, bar, AgencyButton, ConfirmDialog, play
from game.ui.case_file import ItemList, clue_items
from game.core.deduction import evaluate_final

STATUS_TEXT = {"ok": ("CONFIRMED", "success"), "wrong_answer": ("WRONG CONCLUSION", "danger"),
               "weak_evidence": ("EVIDENCE DOESN'T PROVE IT", "accent_warm"), "missing": ("INCOMPLETE", "text_dim")}


class ReviewLayer(Layer):
    quiet_toasts = True

    def __init__(self, manager):
        super().__init__(manager)
        self.m = manager
        review = [cid for cid in manager.mission.REVIEW]
        W = 1.2
        panel(self, (0, 0), (W, 0.8), z=0.1)
        label("ARCHIVE REVIEW TERMINAL", self, (-W / 2 + 0.03, 0.38), T.SIZE_H1, T.FONT_HEAD)
        label("Cross-reference evidence from earlier missions with Archive Nine's records.", self,
              (-W / 2 + 0.03, 0.325), T.SIZE_SMALL, col=T.TEXT_DIM)
        AgencyButton("CLOSE", self.close, self, (W / 2 - 0.12, -0.36), 0.18, 0.045, hotkey_hint="ESC")
        self.list = ItemList(self, (-W / 2 + 0.03, 0.27), W - 0.06, None, row_h=0.07, rows=6)
        self.list.empty_text = "None of the reviewable evidence is in your case file."
        self.ids = review
        self.add_feedback_line((-W / 2 + 0.03, -0.25), 100)
        self._fill()
        AgencyButton("CROSS-REFERENCE SELECTED", self._open, self, (-0.1, -0.33), 0.5, 0.06, style="primary",
                     hotkey_hint="ENTER")

    def _fill(self):
        p = self.m.progress
        items = []
        for cid in self.ids:
            c = self.m.clues[cid]
            have = cid in p.collected
            it = dict(id=cid, title=c.title, sub=c.summary if have else "Not in your case file.",
                      col=T.CATEGORY_COLORS.get(c.category), dim=not have)
            it["tag"] = "REVIEWED" if cid in p.revisited else f"M{c.mission}"
            it["tag_col"] = T.SUCCESS if cid in p.revisited else T.TEXT_DIM
            items.append(it)
        self.list.set_items(items)

    def _open(self):
        cid = self.list.selected
        if cid is None:
            return
        if cid not in self.m.progress.collected:
            self.say("NOT AVAILABLE", "That evidence isn't in your case file.", T.DANGER, sound="error")
            return
        self.m.open_inspect(self.m.clues[cid], "revisit")

    def on_reopen(self):
        self._fill()

    def handle_key(self, key):
        if key == "enter":
            self._open()
            return True
        if key == "down arrow":
            self.list.move(1)
            return True
        if key == "up arrow":
            self.list.move(-1)
            return True
        return False


class DeductionLayer(Layer):
    quiet_toasts = True

    def __init__(self, manager):
        super().__init__(manager)
        self.m = manager
        self.questions = manager.mission.FINAL
        self.answers = {q["id"]: [None, None] for q in self.questions}
        self.status = {}
        ar = camera.aspect_ratio
        W = min(ar - 0.08, 1.66)
        self.W = W
        left = -W / 2
        panel(self, (0, 0), (W, 0.94), z=0.1, col=T.c("navy", 0.97))
        label("FINAL DEDUCTION", self, (left + 0.03, 0.45), T.SIZE_H1, T.FONT_HEAD)
        label("Answer each question and back it with ONE piece of evidence: select evidence on the left, then "
              "click the question's evidence slot.", self, (left + 0.03, 0.395), T.SIZE_SMALL, col=T.TEXT_DIM,
              wrap=130)
        AgencyButton("CLOSE", self.close, self, (-W / 2 + 0.12, -0.43), 0.18, 0.045, hotkey_hint="ESC")
        self.list = ItemList(self, (left + 0.03, 0.34), 0.48, None, row_h=0.066, rows=10)
        self.list.set_items(clue_items(manager, list(reversed(manager.progress.collected))))
        self.q_root = Entity(parent=self)
        self.add_feedback_line((left + 0.03, -0.36), 44)
        self._draw()

    def _draw(self):
        for c in list(self.q_root.children):
            destroy(c)
        x0 = -self.W / 2 + 0.55
        w = self.W / 2 - 0.03 - x0
        y = 0.34
        for q in self.questions:
            opt, ev = self.answers[q["id"]]
            st = self.status.get(q["id"])
            h = 0.06 + 0.045 * ((len(q["options"]) + 1) // 2) + 0.07
            panel(self.q_root, (x0 + w / 2, y - h / 2), (w, h), z=0.05, alpha=0.95)
            label(q["question"], self.q_root, (x0 + 0.02, y - 0.012), T.SIZE_H2 * 0.9, T.FONT_HEAD, z=-0.02)
            if st:
                txt, col = STATUS_TEXT[st]
                label(txt, self.q_root, (x0 + w - 0.02, y - 0.02), T.SIZE_SMALL, T.FONT_MONO, T.c(col),
                      origin=(0.5, 0.5), z=-0.02)
            ow = (w - 0.05) / 2
            for k, o in enumerate(q["options"]):
                ox = x0 + 0.02 + ow / 2 + (k % 2) * (ow + 0.01)
                oy = y - 0.075 - (k // 2) * 0.045
                AgencyButton(o["text"], lambda qi=q["id"], oi=o["id"]: self._pick(qi, oi), self.q_root, (ox, oy), ow,
                             0.04, style="primary" if opt == o["id"] else "secondary", size=T.SIZE_SMALL * 0.9)
            ey = y - h + 0.04
            ev_text = f"EVIDENCE:  {self.m.clues[ev].title}" if ev else "EVIDENCE:  click to attach the selected item"
            AgencyButton(ev_text, lambda qi=q["id"]: self._attach(qi), self.q_root, (x0 + w / 2, ey), w - 0.04, 0.045,
                         style="warm" if ev else "secondary", size=T.SIZE_SMALL * 0.95)
            y -= h + 0.015
        AgencyButton("SUBMIT DEDUCTION", self._submit, self.q_root, (x0 + w / 2, -0.415), 0.4, 0.06, style="danger",
                     hotkey_hint="ENTER")

    def _pick(self, qid, oid):
        self.answers[qid][0] = oid
        self.status.pop(qid, None)
        play("select", 0.4)
        self._draw()

    def _attach(self, qid):
        cid = self.list.selected
        if cid is None:
            return
        self.answers[qid][1] = cid
        self.status.pop(qid, None)
        play("drop", 0.5)
        self._draw()

    def _submit(self):
        missing = [q for q in self.questions if not all(self.answers[q["id"]])]
        if missing:
            self.say("INCOMPLETE", "Every question needs an answer and a piece of evidence.", T.DANGER,
                         sound="error")
            return
        self.m.push_layer(ConfirmDialog(self.m, "Submit your deduction?",
                                        "Calder will act on your conclusion. Make sure each answer is backed by "
                                        "evidence that proves it.", self._resolve, yes_text="Submit", danger=True))

    def _resolve(self):
        result = evaluate_final(self.questions, {k: tuple(v) for k, v in self.answers.items()})
        self.status = result
        if all(v == "ok" for v in result.values()):
            self.m.progress.set_flag("final_solved")
            self.say("DEDUCTION CONFIRMED", "The chain is complete. Tell Calder the case is ready.", T.SUCCESS,
                         sound="success", duration=6)
            self.m.save()
        else:
            self.m.progress.add_mistake()
            self.say("NOT YET", "Some conclusions don't hold. Check the marked questions.", T.DANGER,
                         sound="error", duration=5)
        self._draw()

    def handle_key(self, key):
        if key == "enter":
            self._submit()
            return True
        if key == "down arrow":
            self.list.move(1)
            return True
        if key == "up arrow":
            self.list.move(-1)
            return True
        return False
