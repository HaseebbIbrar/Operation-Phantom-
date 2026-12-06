"""Investigation state shared by every system: the case file and progress.

This module is pure Python (no Ursina) so it can be unit tested and saved
to JSON directly.

* ``Clue`` / ``Statement`` – static definitions coming from mission data.
* ``Progress``             – everything the player has done (save-game data).
* ``check(cond, progress)`` – evaluates the small condition language used by
  dialogue choices, objectives and interactables.
"""
from dataclasses import dataclass, field, asdict

from game.core.events import bus


@dataclass
class Clue:
    id: str
    title: str
    category: str              # document | physical | digital | testimony
    mission: int
    summary: str               # one line shown in lists
    detail: str                # full text shown in the inspector
    prop: str = "document"     # 3D prop builder key used by the inspector
    hidden_detail: str = ""    # revealed only when the object is turned over
    hidden_side: str = ""      # "back" -> rotate ~180 degrees to reveal
    revisit_note: str = ""     # extra note added during Mission 3 re-examination
    image: str = ""            # optional texture key (paper/screen) for documents


@dataclass
class Statement:
    id: str
    speaker: str
    text: str
    mission: int


@dataclass
class Progress:
    mission: int = 1
    unlocked: int = 1
    collected: list = field(default_factory=list)        # clue ids in pickup order
    statements: list = field(default_factory=list)       # statement ids
    flags: list = field(default_factory=list)
    used_choices: list = field(default_factory=list)     # "npc:node:index"
    examined_hidden: list = field(default_factory=list)  # clue ids whose hidden side was found
    revisited: list = field(default_factory=list)        # clue ids re-examined in M3
    contradictions: list = field(default_factory=list)   # contradiction ids solved
    board: dict = field(default_factory=dict)            # "suspect|slot" -> clue id
    wrong_attempts: int = 0                              # whole game (ending screen)
    mistakes: dict = field(default_factory=dict)         # "2" -> wrong calls in mission 2 (debrief)
    mission_time: dict = field(default_factory=dict)     # "1" -> seconds
    completed: list = field(default_factory=list)        # mission numbers finished
    playtime: float = 0.0
    talked_to: list = field(default_factory=list)
    checkpoints: dict = field(default_factory=dict)      # "2" -> progress snapshot when mission 2 began

    def snapshot(self):
        """Copy of the progress (without nested checkpoints) for mission replay."""
        d = self.to_dict()
        d.pop("checkpoints", None)
        return d

    # --------------------------------------------------------------
    def has_clue(self, cid):
        return cid in self.collected

    def has_flag(self, flag):
        return flag in self.flags

    def collect(self, clue: Clue):
        """Add a clue. Returns False (and changes nothing) if already collected."""
        if clue.id in self.collected:
            return False
        self.collected.append(clue.id)
        bus.emit("clue_collected", clue=clue)
        return True

    def record_statement(self, statement: Statement):
        if statement.id in self.statements:
            return False
        self.statements.append(statement.id)
        bus.emit("statement_recorded", statement=statement)
        return True

    def add_mistake(self):
        """Count a rejected accusation / contradiction / deduction."""
        self.wrong_attempts += 1
        key = str(self.mission)
        self.mistakes[key] = self.mistakes.get(key, 0) + 1

    def set_flag(self, flag):
        if flag in self.flags:
            return False
        self.flags.append(flag)
        bus.emit("flag_set", flag=flag)
        return True

    def to_dict(self):
        return asdict(self)

    @classmethod
    def from_dict(cls, data):
        known = {f for f in cls.__dataclass_fields__}
        clean = {k: v for k, v in data.items() if k in known}
        return cls(**clean)


def check(cond, progress: Progress):
    """Evaluate a condition dict. Missing keys are treated as 'no requirement'.

    Supported keys:
      clues: [ids]        all collected
      any_clues: [ids]    at least one collected
      flags: [flags]      all set
      not_flags: [flags]  none set
      statements: [ids]   all recorded
      contradictions: n   at least n contradictions solved (this mission counted globally)
    """
    if not cond:
        return True
    if any(c not in progress.collected for c in cond.get("clues", [])):
        return False
    any_c = cond.get("any_clues")
    if any_c and not any(c in progress.collected for c in any_c):
        return False
    if any(f not in progress.flags for f in cond.get("flags", [])):
        return False
    if any(f in progress.flags for f in cond.get("not_flags", [])):
        return False
    if any(s not in progress.statements for s in cond.get("statements", [])):
        return False
    if "contradictions" in cond and len(progress.contradictions) < cond["contradictions"]:
        return False
    return True
