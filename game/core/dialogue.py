"""Data-driven branching dialogue.

An NPC definition holds a graph of nodes::

    "nodes": {
        "intro": {"lines": ["Agent? At this hour?"], "next": "hub",
                  "statement": "s_dana_camera", "set": ["met_dana"]},
        "hub":   {"lines": ["What do you need?"],
                  "choices": [
                      {"text": "About camera 3...", "next": "camera",
                       "if": {"clues": ["c_cam_tag"]}, "once": True},
                      {"text": "That's all.", "next": None}]},
    }

* ``lines``      – shown one after another (typewriter in the UI)
* ``statement``  – recorded in the case file when the node is shown
* ``set``        – flags set when the node is shown
* ``give``       – clue ids added to the case file (testimony clues)
* ``choices``    – each may have an ``if`` condition and ``once``
* ``next``       – node id, or None to end the conversation
"""
from game.core.state import check


class DialogueRunner:
    def __init__(self, npc_id, npc_def, progress, statements, clues):
        self.npc_id = npc_id
        self.npc = npc_def
        self.progress = progress
        self.statements = statements      # id -> Statement
        self.clues = clues                # id -> Clue
        self.node_id = None
        self.node = None
        self.line_index = 0
        self.finished = False
        self.new_statements = []
        self.new_clues = []

    # ------------------------------------------------------------------
    def start(self):
        start = self.npc.get("start", "intro")
        # after the first meeting, conversations resume at the hub
        if self.npc_id in self.progress.talked_to and "return" in self.npc:
            start = self.npc["return"]
        if self.npc_id not in self.progress.talked_to:
            self.progress.talked_to.append(self.npc_id)
        self._enter(start)
        return self

    def _enter(self, node_id):
        if node_id is None or node_id not in self.npc["nodes"]:
            self.finished = True
            self.node = None
            return
        self.node_id = node_id
        self.node = self.npc["nodes"][node_id]
        self.line_index = 0
        for flag in self.node.get("set", []):
            self.progress.set_flag(flag)
        sid = self.node.get("statement")
        if sid and sid in self.statements:
            if self.progress.record_statement(self.statements[sid]):
                self.new_statements.append(sid)
        for cid in self.node.get("give", []):
            if cid in self.clues and self.progress.collect(self.clues[cid]):
                self.new_clues.append(cid)

    # ------------------------------------------------------------------
    @property
    def speaker(self):
        if self.node is None:
            return ""
        return self.node.get("speaker", self.npc["name"])

    @property
    def current_line(self):
        if self.node is None:
            return ""
        lines = self.node.get("lines", [""])
        return lines[min(self.line_index, len(lines) - 1)]

    def has_more_lines(self):
        return self.node is not None and self.line_index < len(self.node.get("lines", [""])) - 1

    def choices(self):
        """Visible choices as (index, choice, already_used)."""
        if self.node is None or self.has_more_lines():
            return []
        out = []
        for i, ch in enumerate(self.node.get("choices", [])):
            if not check(ch.get("if"), self.progress):
                continue
            key = f"{self.npc_id}:{self.node_id}:{i}"
            used = key in self.progress.used_choices
            if used and ch.get("once") and ch.get("hide_used", False):
                continue
            out.append((i, ch, used))
        return out

    def advance(self):
        """Move to the next line, or follow ``next`` if the node has no choices."""
        if self.node is None:
            self.finished = True
            return
        if self.has_more_lines():
            self.line_index += 1
            return
        if self.node.get("choices"):
            return  # wait for a choice
        self._enter(self.node.get("next"))

    def choose(self, index):
        ch = self.node["choices"][index]
        if not check(ch.get("if"), self.progress):
            return False
        key = f"{self.npc_id}:{self.node_id}:{index}"
        if key not in self.progress.used_choices:
            self.progress.used_choices.append(key)
        for flag in ch.get("set", []):
            self.progress.set_flag(flag)
        self._enter(ch.get("next"))
        return True
