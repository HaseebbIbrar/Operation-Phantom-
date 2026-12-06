"""Deduction logic for the three mission mechanics (pure Python, unit tested).

* Mission 1 – contradictions: present a statement together with the clue
  that contradicts it.
* Mission 2 – evidence board: attach clues to Motive / Means / Opportunity
  slots of a suspect, then accuse.
* Mission 3 – final deduction: answer questions, each backed by evidence.
"""
from dataclasses import dataclass, field

SLOTS = ("motive", "means", "opportunity")


# ---------------------------------------------------------------- M1
def check_contradiction(contradictions, statement_id, clue_id, solved):
    """Return (status, contradiction_or_None).

    status: 'solved' | 'already' | 'wrong_clue' | 'no_contradiction'
    ``wrong_clue`` means the statement *is* contradicted by something, just
    not by this clue – the UI uses it to give a gentle hint.
    """
    for c in contradictions:
        if c["statement"] == statement_id and clue_id in c["clues"]:
            if c["id"] in solved:
                return "already", c
            return "solved", c
    for c in contradictions:
        if c["statement"] == statement_id:
            return "wrong_clue", c
    return "no_contradiction", None


# ---------------------------------------------------------------- M2
@dataclass
class SlotVerdict:
    slot: str
    clue: str | None
    valid: bool


@dataclass
class AccusationResult:
    suspect: str
    complete: bool                 # all three slots filled
    verdicts: list = field(default_factory=list)
    correct: bool = False          # the right suspect AND every slot is valid

    @property
    def weak_slots(self):
        return [v.slot for v in self.verdicts if not v.valid]


def place(board, suspect, slot, clue_id):
    """Put a clue in a slot (a clue may only occupy one slot on the board)."""
    for key, value in list(board.items()):
        if value == clue_id:
            del board[key]
    board[f"{suspect}|{slot}"] = clue_id


def clear_slot(board, suspect, slot):
    board.pop(f"{suspect}|{slot}", None)


def evaluate_accusation(board_def, board, suspect):
    """board_def: {"culprit": id, "links": {clue_id: [[suspect, slot], ...]}}"""
    links = board_def["links"]
    verdicts = []
    for slot in SLOTS:
        cid = board.get(f"{suspect}|{slot}")
        valid = cid is not None and [suspect, slot] in [list(l) for l in links.get(cid, [])]
        verdicts.append(SlotVerdict(slot, cid, valid))
    complete = all(v.clue for v in verdicts)
    correct = complete and suspect == board_def["culprit"] and all(v.valid for v in verdicts)
    return AccusationResult(suspect, complete, verdicts, correct)


# ---------------------------------------------------------------- M3
def evaluate_final(questions, answers):
    """questions: [{"id", "options": [{"id", "correct": bool}], "evidence": [clue ids]}]
    answers: {question_id: (option_id, clue_id)}

    Returns {question_id: 'ok' | 'wrong_answer' | 'weak_evidence' | 'missing'}.
    """
    result = {}
    for q in questions:
        ans = answers.get(q["id"])
        if not ans or not ans[0] or not ans[1]:
            result[q["id"]] = "missing"
            continue
        option_id, clue_id = ans
        option = next((o for o in q["options"] if o["id"] == option_id), None)
        if option is None or not option.get("correct"):
            result[q["id"]] = "wrong_answer"
        elif clue_id not in q["evidence"]:
            result[q["id"]] = "weak_evidence"
        else:
            result[q["id"]] = "ok"
    return result
