"""Mission objectives.

Objective definition::

    {"id": "o_talk", "text": "Interview the night staff", "after": "o_arrive",
     "done": {"flags": ["met_dana", "met_reed", "met_priya"]},
     "progress": {"flags": ["met_dana", "met_reed", "met_priya"]}}   # optional "2/3" counter

An objective becomes *active* once its ``after`` objective is complete and is
*completed* when its ``done`` condition holds.  The tracker re-evaluates on
every relevant event and emits ``objective_completed`` / ``objective_added``.
"""
from game.core.events import bus
from game.core.state import check


class ObjectiveTracker:
    def __init__(self, objectives, progress):
        self.objectives = objectives
        self.progress = progress
        self.done = set()
        self.active = []
        # restore from flags (objectives store completion as flags so saves keep them)
        for o in objectives:
            if f"obj:{o['id']}" in progress.flags:
                self.done.add(o["id"])
        self._refresh(initial=True)

    def _is_available(self, o):
        after = o.get("after")
        if after is None:
            return True
        if isinstance(after, str):
            after = [after]
        return all(a in self.done for a in after)

    def _refresh(self, initial=False):
        changed = True
        while changed:
            changed = False
            for o in self.objectives:
                if o["id"] in self.done or not self._is_available(o):
                    continue
                if check(o.get("done"), self.progress) and o.get("done") is not None:
                    self.done.add(o["id"])
                    self.progress.set_flag(f"obj:{o['id']}")
                    if not initial:
                        bus.emit("objective_completed", objective=o)
                    changed = True
        new_active = [o for o in self.objectives if o["id"] not in self.done and self._is_available(o)]
        if not initial:
            old_ids = {o["id"] for o in self.active}
            for o in new_active:
                if o["id"] not in old_ids:
                    bus.emit("objective_added", objective=o)
        self.active = new_active

    def update(self):
        self._refresh()

    def counter(self, o):
        """Return (done, total) for objectives with a progress counter, else None."""
        p = o.get("progress")
        if not p:
            return None
        items = p.get("flags", []) + p.get("clues", [])
        have = sum(1 for f in p.get("flags", []) if f in self.progress.flags)
        have += sum(1 for c in p.get("clues", []) if c in self.progress.collected)
        return have, len(items)

    def is_done(self, oid):
        return oid in self.done
