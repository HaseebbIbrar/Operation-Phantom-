"""Case file: every piece of evidence and every recorded statement.

Tabs:  EVIDENCE  |  STATEMENTS  |  CONTRADICTIONS (Mission 1)

Mission 1 mechanic – "Present":  choose a statement, press PRESENT EVIDENCE,
then choose the clue that contradicts it.  The game explains why a choice is
right, or gives a gentle hint when it is wrong (HCI: helpful error messages),
and the same contradiction can never be counted twice (error prevention).
"""
from ursina import Entity, camera

from game.core.util import destroy_tree as destroy

from game.ui import theme as T
from game.ui.widgets import Layer, panel, label, bar, AgencyButton, play
from game.core.deduction import check_contradiction

ROWS = 10


class ItemList(Entity):
    """Paged list of selectable rows (keyboard: UP/DOWN, mouse: click)."""

    def __init__(self, parent, position, width, on_select, row_h=0.058, rows=ROWS):
        super().__init__(parent=parent, position=(position[0], position[1], -0.01))
        self.width, self.row_h, self.rows = width, row_h, rows
        self.on_select = on_select
        self.items = []          # dicts: id, title, sub, col, tag
        self.page = 0
        self.selected = None
        self.row_root = Entity(parent=self)
        self.pager = label("", self, (width / 2, -rows * row_h - 0.012), T.SIZE_SMALL, T.FONT_MONO, T.TEXT_DIM,
                           origin=(0, 0.5))
        self.prev_btn = AgencyButton("PREV", self.prev_page, self, (0.05, -rows * row_h - 0.02), 0.09, 0.035,
                                     size=T.SIZE_SMALL)
        self.next_btn = AgencyButton("NEXT", self.next_page, self, (width - 0.05, -rows * row_h - 0.02), 0.09,
                                     0.035, size=T.SIZE_SMALL)
        self.empty_text = ""

    def set_items(self, items, keep=True):
        self.items = items
        ids = [i["id"] for i in items]
        if not keep or self.selected not in ids:
            self.selected = ids[0] if ids else None
        if self.selected in ids:
            self.page = ids.index(self.selected) // self.rows
        self.page = min(self.page, max(0, (len(items) - 1) // self.rows))
        self.redraw()

    def redraw(self):
        for c in list(self.row_root.children):
            destroy(c)
        start = self.page * self.rows
        page_items = self.items[start:start + self.rows]
        if not page_items:
            label(self.empty_text, self.row_root, (0.01, -0.01), T.SIZE_SMALL, col=T.TEXT_DIM, wrap=40)
        for k, it in enumerate(page_items):
            y = -k * self.row_h - self.row_h / 2
            sel = it["id"] == self.selected
            b = AgencyButton("", lambda i=it["id"]: self.select(i), self.row_root, (self.width / 2, y),
                             self.width, self.row_h - 0.006, style="primary" if sel else "secondary")
            if it.get("dim"):
                b.color = T.c("navy", 0.6)
            Entity(parent=self.row_root, model="quad", position=(0.006, y, -0.02), scale=(0.005, self.row_h - 0.016),
                   color=it.get("col", T.ACCENT))
            label(it["title"], self.row_root, (0.02, y + 0.022), T.SIZE_SMALL * 1.05, T.FONT_HEAD_MED,
                  T.TEXT if not it.get("dim") else T.TEXT_DIM, z=-0.03)
            label(it.get("sub", ""), self.row_root, (0.02, y - 0.001), T.SIZE_SMALL * 0.82, col=T.TEXT_DIM,
                  z=-0.03, wrap=int(self.width * 105))
            if it.get("tag"):
                label(it["tag"], self.row_root, (self.width - 0.012, y + 0.022), T.SIZE_SMALL * 0.8, T.FONT_MONO,
                      it.get("tag_col", T.TEXT_DIM), origin=(0.5, 0.5), z=-0.03)
        pages = max(1, (len(self.items) + self.rows - 1) // self.rows)
        self.pager.text = f"{self.page + 1} / {pages}" if pages > 1 else ""
        self.prev_btn.enabled = self.next_btn.enabled = pages > 1

    def select(self, item_id):
        self.selected = item_id
        self.redraw()
        if self.on_select:
            self.on_select(item_id)

    def move(self, d):
        ids = [i["id"] for i in self.items]
        if not ids:
            return
        k = ids.index(self.selected) if self.selected in ids else 0
        k = max(0, min(len(ids) - 1, k + d))
        self.page = k // self.rows
        self.select(ids[k])

    def prev_page(self):
        if self.page > 0:
            self.page -= 1
            self.redraw()

    def next_page(self):
        if (self.page + 1) * self.rows < len(self.items):
            self.page += 1
            self.redraw()


def clue_items(manager, ids, used=()):
    out = []
    for cid in ids:
        c = manager.clues[cid]
        tag = f"M{c.mission}"
        if cid in manager.progress.examined_hidden and c.hidden_detail:
            tag += " · HIDDEN"
        out.append(dict(id=cid, title=c.title, sub=c.summary, col=T.CATEGORY_COLORS.get(c.category, T.ACCENT),
                        tag=tag, dim=cid in used))
    return out


class CaseFileLayer(Layer):
    quiet_toasts = True

    def __init__(self, manager, tab="evidence"):
        super().__init__(manager)
        self.tab = tab
        self.present_statement = None        # statement id while choosing evidence to present
        ar = camera.aspect_ratio
        W, H = min(ar - 0.1, 1.62), 0.9
        self.W = W
        left = -W / 2
        panel(self, (0, 0), (W, H), z=0.1)
        label("CASE FILE", self, (left + 0.03, 0.43), T.SIZE_H1, T.FONT_HEAD, T.TEXT)
        info = manager.mission_info
        label(f"MISSION {info['number']}  //  {info['code']}", self, (left + 0.03, 0.375), T.SIZE_SMALL, T.FONT_MONO,
              T.ACCENT)
        self.tab_root = Entity(parent=self)
        self.list = ItemList(self, (left + 0.03, 0.29), 0.62, self._on_select)
        self.detail_root = Entity(parent=self)
        self.dx = left + 0.7
        self.banner = label("", self, (left + 0.03, 0.33), T.SIZE_SMALL, T.FONT_MONO, T.ACCENT_WARM)
        AgencyButton("CLOSE", self.close, self, (W / 2 - 0.12, -0.415), 0.18, 0.045, hotkey_hint="TAB")
        self.add_feedback_line((left + 0.03, -0.355), 60)
        self._build_tabs()
        self._fill()
        play("open", 0.5)

    # ------------------------------------------------------------------
    def _tabs(self):
        p = self.manager.progress
        tabs = [("evidence", f"EVIDENCE ({len(p.collected)})"),
                ("statements", f"STATEMENTS ({len(p.statements)})")]
        if self.manager.contradictions:
            solved = len([c for c in self.manager.contradictions if c["id"] in p.contradictions])
            tabs.append(("contradictions", f"CONTRADICTIONS ({solved})"))
        return tabs

    def _build_tabs(self):
        for c in list(self.tab_root.children):
            destroy(c)
        x = -self.W / 2 + 0.52
        for key, text in self._tabs():
            AgencyButton(text, lambda k=key: self.set_tab(k), self.tab_root, (x, 0.43), 0.25, 0.045,
                         style="primary" if key == self.tab else "secondary", size=T.SIZE_SMALL)
            x += 0.26

    def set_tab(self, tab):
        if tab != "evidence":
            self.present_statement = None
        self.tab = tab
        self._build_tabs()
        self._fill()

    def _fill(self):
        p = self.manager.progress
        self.banner.text = ""
        if self.tab == "evidence":
            self.list.empty_text = "No evidence yet. Look for highlighted objects and press E."
            self.list.set_items(clue_items(self.manager, list(reversed(p.collected))))
            if self.present_statement:
                st = self.manager.statements[self.present_statement]
                self.banner.text = f"PRESENTING AGAINST: {st.speaker} — choose the evidence"
        elif self.tab == "statements":
            self.list.empty_text = "No statements yet. Talk to people — key claims are recorded here."
            items = []
            for sid in reversed(p.statements):
                s = self.manager.statements[sid]
                contra = [c for c in self.manager.contradictions if c["statement"] == sid and c["id"] in p.contradictions]
                items.append(dict(id=sid, title=s.speaker, sub=f"\"{s.text}\"", col=T.CATEGORY_COLORS["testimony"],
                                  tag="CONTRADICTED" if contra else f"M{s.mission}",
                                  tag_col=T.DANGER if contra else T.TEXT_DIM))
            self.list.set_items(items)
        else:
            self.list.empty_text = "None exposed yet. Select a statement and press PRESENT EVIDENCE."
            items = []
            for c in self.manager.contradictions:
                if c["id"] in p.contradictions:
                    items.append(dict(id=c["id"], title=c["title"], sub=c["explain"], col=T.DANGER))
            self.list.set_items(items)
        self._show_detail(self.list.selected)

    def _on_select(self, item_id):
        play("select", 0.3)
        self._show_detail(item_id)

    def _clear_detail(self):
        for c in list(self.detail_root.children):
            destroy(c)

    def _show_detail(self, item_id):
        self._clear_detail()
        if item_id is None:
            return
        r, x = self.detail_root, self.dx
        wrap = int((self.W / 2 - x) * 95)
        p = self.manager.progress
        if self.tab == "evidence":
            c = self.manager.clues[item_id]
            col = T.CATEGORY_COLORS.get(c.category, T.ACCENT)
            label(T.CATEGORY_LABELS.get(c.category, ""), r, (x, 0.3), T.SIZE_SMALL, T.FONT_MONO, col)
            label(c.title, r, (x, 0.275), T.SIZE_H2, T.FONT_HEAD, T.TEXT)
            bar(r, (x, 0.225), self.W / 2 - x - 0.04, col=col)
            text = c.detail
            if c.id in p.examined_hidden and c.hidden_detail:
                text += "\n\nHIDDEN DETAIL: " + c.hidden_detail
            if c.id in p.revisited and c.revisit_note:
                text += "\n\nARCHIVE CROSS-REFERENCE: " + c.revisit_note
            label(text, r, (x, 0.2), T.SIZE_SMALL * 1.05, wrap=wrap)
            if self.present_statement:
                AgencyButton("PRESENT THIS EVIDENCE", self._present, r, (x + 0.2, -0.33), 0.4, 0.06, style="warm",
                             hotkey_hint="ENTER")
                AgencyButton("CANCEL", self._cancel_present, r, (x + 0.52, -0.33), 0.2, 0.06)
            else:
                AgencyButton("INSPECT IN 3D", lambda: self.manager.open_inspect(c, "view"), r, (x + 0.2, -0.33),
                             0.4, 0.06, style="primary", hotkey_hint="I")
        elif self.tab == "statements":
            s = self.manager.statements[item_id]
            label("STATEMENT", r, (x, 0.3), T.SIZE_SMALL, T.FONT_MONO, T.CATEGORY_COLORS["testimony"])
            label(s.speaker, r, (x, 0.275), T.SIZE_H2, T.FONT_HEAD, T.TEXT)
            bar(r, (x, 0.225), self.W / 2 - x - 0.04, col=T.CATEGORY_COLORS["testimony"])
            label(f"\"{s.text}\"", r, (x, 0.2), T.SIZE_BODY, wrap=wrap)
            solved = [c for c in self.manager.contradictions if c["statement"] == item_id and c["id"] in p.contradictions]
            for k, cdef in enumerate(solved):
                label("CONTRADICTED — " + cdef["explain"], r, (x, 0.05 - k * 0.12), T.SIZE_SMALL, col=T.DANGER, wrap=wrap)
            if self.manager.contradictions:
                can = any(c["statement"] == item_id and c["id"] not in p.contradictions
                          for c in self.manager.contradictions) or True
                AgencyButton("PRESENT EVIDENCE", self._start_present, r, (x + 0.2, -0.33), 0.4, 0.06,
                             style="warm", hotkey_hint="P", enabled_=can and bool(p.collected))
        else:
            c = next(cc for cc in self.manager.contradictions if cc["id"] == item_id)
            label("CONTRADICTION", r, (x, 0.3), T.SIZE_SMALL, T.FONT_MONO, T.DANGER)
            label(c["title"], r, (x, 0.275), T.SIZE_H2, T.FONT_HEAD, T.TEXT)
            bar(r, (x, 0.225), self.W / 2 - x - 0.04, col=T.DANGER)
            st = self.manager.statements[c["statement"]]
            label(f"{st.speaker}: \"{st.text}\"\n\n{c['explain']}", r, (x, 0.2), T.SIZE_SMALL * 1.05, wrap=wrap)

    # ------------------------------------------------------------------ present
    def _start_present(self):
        self.present_statement = self.list.selected
        self.tab = "evidence"
        self._build_tabs()
        self._fill()
        play("question", 0.5)

    def _cancel_present(self):
        self.present_statement = None
        self._fill()

    def _present(self):
        sid, cid = self.present_statement, self.list.selected
        if not sid or not cid:
            return
        status, cdef = check_contradiction(self.manager.contradictions, sid, cid, self.manager.progress.contradictions)
        st = self.manager.statements[sid]
        clue = self.manager.clues[cid]
        if status == "solved":
            self.manager.solve_contradiction(cdef)
            self.present_statement = None
            self.tab = "contradictions"
            self.list.selected = cdef["id"]
            self._build_tabs()
            self._fill()
        elif status == "already":
            self.say("ALREADY EXPOSED", "You have already used this evidence against that statement.",
                               T.TEXT_DIM, sound="error")
        elif status == "wrong_clue":
            self.manager.progress.add_mistake()
            self.say("DOESN'T HOLD UP", f"\"{clue.title}\" doesn't contradict {st.speaker}'s claim. "
                                                  "Something else does — check times and names.", T.DANGER, sound="error")
        else:
            self.manager.progress.add_mistake()
            self.say("NO CONTRADICTION", f"Nothing you have contradicts this statement — it may be true.",
                               T.DANGER, sound="error")

    # ------------------------------------------------------------------
    def handle_key(self, key):
        if key == "tab":
            self.close()
            return True
        if key in ("down arrow", "s"):
            self.list.move(1)
            return True
        if key in ("up arrow", "w"):
            self.list.move(-1)
            return True
        if key in ("right arrow", "d", "left arrow", "a"):
            tabs = [t[0] for t in self._tabs()]
            k = tabs.index(self.tab) + (1 if key in ("right arrow", "d") else -1)
            self.set_tab(tabs[k % len(tabs)])
            return True
        if key == "enter" and self.present_statement:
            self._present()
            return True
        if key == "p" and self.tab == "statements" and self.manager.contradictions and self.list.selected:
            self._start_present()
            return True
        if key == "i" and self.tab == "evidence" and self.list.selected and not self.present_statement:
            self.manager.open_inspect(self.manager.clues[self.list.selected], "view")
            return True
        if key == "escape" and self.present_statement:
            self._cancel_present()
            return True
        return False

    def on_reopen(self):
        self._build_tabs()
        self._fill()
