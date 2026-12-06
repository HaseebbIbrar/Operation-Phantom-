"""Consistency checks across the three missions' data and their levels.

Every id that dialogue, objectives, the evidence board, the final deduction or
a level refers to must exist, and every clue the player is meant to find must
be placed somewhere (in a level or handed over in a conversation).  Levels are
read with ``ast`` so these tests need no window.

Run:  python -m unittest discover tests
"""
import ast
import unittest
from pathlib import Path

from game.missions import MISSIONS, CLUES, STATEMENTS

ROOT = Path(__file__).resolve().parents[1]


def level_dict_keys(level_name, attr):
    """Keys of ``self.<attr> = {...}`` in game/world/levels/<level_name>.py."""
    tree = ast.parse((ROOT / "game" / "world" / "levels" / f"{level_name}.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Attribute) and node.targets[0].attr == attr
                and isinstance(node.value, ast.Dict)):
            return {k.value for k in node.value.keys}
    return set()


def conversations(mission):
    """Yield (owner, node_id, node) for every dialogue tree in a mission."""
    trees = {nid: d for nid, d in getattr(mission, "NPCS", {}).items()}
    for extra in ("PHONE", "TERMINAL"):
        if hasattr(mission, extra):
            trees[extra.lower()] = getattr(mission, extra)
    for owner, tree in trees.items():
        for node_id, node in tree["nodes"].items():
            yield owner, node_id, node


def conds_in(node):
    yield node.get("if")
    for ch in node.get("choices", []):
        yield ch.get("if")


class MissionDataTests(unittest.TestCase):
    def test_ids_are_unique(self):
        all_clues = [c.id for m in MISSIONS.values() for c in m.CLUES]
        all_statements = [s.id for m in MISSIONS.values() for s in m.STATEMENTS]
        self.assertEqual(len(all_clues), len(set(all_clues)))
        self.assertEqual(len(all_statements), len(set(all_statements)))

    def test_clue_mission_numbers(self):
        for n, m in MISSIONS.items():
            for c in m.CLUES:
                self.assertEqual(c.mission, n, c.id)

    def test_dialogue_references(self):
        for n, m in MISSIONS.items():
            for owner, node_id, node in conversations(m):
                where = f"M{n} {owner}:{node_id}"
                for cid in node.get("give", []):
                    self.assertIn(cid, CLUES, where)
                if "statement" in node:
                    self.assertIn(node["statement"], STATEMENTS, where)
                targets = [node.get("next")] + [ch.get("next") for ch in node.get("choices", [])]
                tree_nodes = (m.NPCS.get(owner) or getattr(m, owner.upper()))["nodes"]
                for t in targets:
                    if t is not None:
                        self.assertIn(t, tree_nodes, f"{where} -> {t}")
                for cond in conds_in(node):
                    for cid in (cond or {}).get("clues", []):
                        self.assertIn(cid, CLUES, where)

    def test_objective_references(self):
        for n, m in MISSIONS.items():
            ids = {o["id"] for o in m.OBJECTIVES}
            for o in m.OBJECTIVES:
                for part in ("done", "progress"):
                    for cid in o.get(part, {}).get("clues", []):
                        self.assertIn(cid, CLUES, o["id"])
                after = o.get("after", [])
                for a in ([after] if isinstance(after, str) else after):
                    self.assertIn(a, ids, o["id"])

    def test_board_and_final(self):
        m2, m3 = MISSIONS[2], MISSIONS[3]
        suspects = {s["id"] for s in m2.SUSPECTS}
        self.assertIn(m2.BOARD["culprit"], suspects)
        for cid, links in m2.BOARD["links"].items():
            self.assertIn(cid, CLUES)
            for suspect, slot in links:
                self.assertIn(suspect, suspects)
                self.assertIn(slot, ("motive", "means", "opportunity"))
        # the true culprit can be proven with M2 evidence alone
        for slot in ("motive", "means", "opportunity"):
            self.assertTrue(any([m2.BOARD["culprit"], slot] in links and CLUES[c].mission == 2
                                for c, links in m2.BOARD["links"].items()), slot)
        for q in m3.FINAL:
            self.assertEqual(sum(1 for o in q["options"] if o.get("correct")), 1, q["id"])
            for cid in q["evidence"]:
                self.assertIn(cid, CLUES, q["id"])
        for cid in m3.REVIEW:
            self.assertIn(cid, CLUES)

    def test_contradictions(self):
        for c in getattr(MISSIONS[1], "CONTRADICTIONS", []):
            self.assertIn(c["statement"], STATEMENTS, c["id"])
            for cid in c["clues"]:
                self.assertIn(cid, CLUES, c["id"])

    def test_every_clue_is_reachable(self):
        for n, m in MISSIONS.items():
            level = m.INFO["level"]
            spots = level_dict_keys(level, "clue_spots")
            given = {cid for _, _, node in conversations(m) for cid in node.get("give", [])}
            for c in m.CLUES:
                self.assertTrue(c.id in spots or c.id in given, f"M{n}: {c.id} is never placed or given")
            for cid in spots:
                self.assertIn(cid, {c.id for c in m.CLUES}, f"{level}: spot for unknown clue {cid}")

    def test_level_people_and_stations(self):
        for n, m in MISSIONS.items():
            level = m.INFO["level"]
            self.assertEqual(level_dict_keys(level, "npc_spots"), set(m.NPCS), f"M{n} NPC placements")
            for nid in getattr(m, "NPC_CONDITIONS", {}):
                self.assertIn(nid, m.NPCS)
            stations = level_dict_keys(level, "stations")
            for key, needs in (("phone", "PHONE"), ("terminal", "TERMINAL"), ("board", "BOARD"),
                               ("review", "REVIEW"), ("case_table", "FINAL")):
                if hasattr(m, needs):
                    self.assertIn(key, stations, f"M{n} needs a '{key}' station for {needs}")

    def test_carry_forward(self):
        for n, m in MISSIONS.items():
            for cid in m.INFO.get("carry_forward", []):
                self.assertEqual(CLUES[cid].mission, n, cid)


if __name__ == "__main__":
    unittest.main()
