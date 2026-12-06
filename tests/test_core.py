"""Unit tests for the window-free game logic.  Run:  python -m unittest discover tests"""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from game.core.collision import CollisionWorld
from game.core.events import bus
from game.core.state import Clue, Statement, Progress, check
from game.core.dialogue import DialogueRunner
from game.core.objectives import ObjectiveTracker
from game.core import deduction
from game import save_system


def clue(cid, mission=1):
    return Clue(cid, cid.title(), "document", mission, "summary", "detail")


class CollisionTests(unittest.TestCase):
    def test_wall_blocks_circle(self):
        w = CollisionWorld()
        w.add_box((0, 1.5, -5), (10, 3, 0.16))
        x, z = 0, -4.0
        for _ in range(50):
            x, z = w.resolve_circle(x, z - 0.1, 0.35, 0.05, 1.8)
        self.assertAlmostEqual(z, -5 + 0.08 + 0.35, places=3)

    def test_box_below_player_height_ignored(self):
        w = CollisionWorld()
        w.add_box((0, -0.25, 0), (10, 0.5, 10))  # floor slab
        self.assertEqual(w.resolve_circle(1, 1, 0.35, 0.05, 1.8), (1, 1))

    def test_raycast_hits_first_box(self):
        w = CollisionWorld()
        w.add_box((0, 0, 5), (2, 2, 0.2))
        w.add_box((0, 0, 8), (2, 2, 0.2))
        self.assertAlmostEqual(w.raycast((0, 0, 0), (0, 0, 1), 20), 4.9, places=5)
        self.assertIsNone(w.raycast((0, 0, 0), (0, 0, -1), 20))
        self.assertIsNone(w.raycast((0, 0, 0), (0, 0, 1), 3))


class StateTests(unittest.TestCase):
    def setUp(self):
        bus.clear()

    def test_duplicate_collection_prevented(self):
        p = Progress()
        events = []
        bus.subscribe("clue_collected", lambda clue: events.append(clue.id))
        self.assertTrue(p.collect(clue("a")))
        self.assertFalse(p.collect(clue("a")))
        self.assertEqual(p.collected, ["a"])
        self.assertEqual(events, ["a"])

    def test_conditions(self):
        p = Progress(collected=["a", "b"], flags=["f"], contradictions=["x"])
        self.assertTrue(check(None, p))
        self.assertTrue(check({"clues": ["a", "b"], "flags": ["f"]}, p))
        self.assertFalse(check({"clues": ["c"]}, p))
        self.assertTrue(check({"any_clues": ["c", "b"]}, p))
        self.assertFalse(check({"not_flags": ["f"]}, p))
        self.assertTrue(check({"contradictions": 1}, p))
        self.assertFalse(check({"contradictions": 2}, p))


NPC = {
    "name": "Dana",
    "start": "intro",
    "return": "hub",
    "nodes": {
        "intro": {"lines": ["One", "Two"], "statement": "s1", "set": ["met"], "next": "hub"},
        "hub": {"lines": ["Hub"], "choices": [
            {"text": "Ask about tag", "next": "tag", "if": {"clues": ["tag"]}, "once": True},
            {"text": "Bye", "next": None},
        ]},
        "tag": {"lines": ["Fine."], "give": ["confession"], "next": "hub"},
    },
}


class DialogueTests(unittest.TestCase):
    def setUp(self):
        bus.clear()
        self.p = Progress()
        self.stmts = {"s1": Statement("s1", "Dana", "I was here", 1)}
        self.clues = {"confession": clue("confession"), "tag": clue("tag")}

    def test_flow_records_statement_and_flags(self):
        d = DialogueRunner("dana", NPC, self.p, self.stmts, self.clues).start()
        self.assertEqual(d.current_line, "One")
        self.assertIn("s1", self.p.statements)
        self.assertIn("met", self.p.flags)
        d.advance()
        self.assertEqual(d.current_line, "Two")
        d.advance()
        self.assertEqual(d.node_id, "hub")
        # conditional choice hidden without the clue
        self.assertEqual([c[1]["text"] for c in d.choices()], ["Bye"])

    def test_conditional_choice_and_return_to_hub(self):
        self.p.collected.append("tag")
        d = DialogueRunner("dana", NPC, self.p, self.stmts, self.clues).start()
        d.advance(); d.advance()
        texts = [c[1]["text"] for c in d.choices()]
        self.assertEqual(texts, ["Ask about tag", "Bye"])
        self.assertTrue(d.choose(0))
        self.assertIn("confession", self.p.collected)
        d.advance()
        self.assertEqual(d.node_id, "hub")
        used = [c[2] for c in d.choices()]
        self.assertEqual(used, [True, False])
        d.choose(1)
        self.assertTrue(d.finished)
        # second conversation resumes at the hub
        d2 = DialogueRunner("dana", NPC, self.p, self.stmts, self.clues).start()
        self.assertEqual(d2.node_id, "hub")


class ObjectiveTests(unittest.TestCase):
    def setUp(self):
        bus.clear()

    def test_sequential_objectives(self):
        p = Progress()
        objs = [
            {"id": "a", "text": "A", "done": {"flags": ["x"]}},
            {"id": "b", "text": "B", "after": "a", "done": {"clues": ["k"]},
             "progress": {"clues": ["k"]}},
        ]
        completed = []
        bus.subscribe("objective_completed", lambda objective: completed.append(objective["id"]))
        t = ObjectiveTracker(objs, p)
        self.assertEqual([o["id"] for o in t.active], ["a"])
        p.flags.append("x"); t.update()
        self.assertEqual([o["id"] for o in t.active], ["b"])
        self.assertEqual(t.counter(t.active[0]), (0, 1))
        p.collected.append("k"); t.update()
        self.assertEqual(completed, ["a", "b"])
        self.assertEqual(t.active, [])
        # restored from save flags
        t2 = ObjectiveTracker(objs, p)
        self.assertTrue(t2.is_done("b"))


class DeductionTests(unittest.TestCase):
    CONTRA = [{"id": "c1", "statement": "s1", "clues": ["k1", "k2"]}]

    def test_contradiction(self):
        self.assertEqual(deduction.check_contradiction(self.CONTRA, "s1", "k2", [])[0], "solved")
        self.assertEqual(deduction.check_contradiction(self.CONTRA, "s1", "k2", ["c1"])[0], "already")
        self.assertEqual(deduction.check_contradiction(self.CONTRA, "s1", "zz", [])[0], "wrong_clue")
        self.assertEqual(deduction.check_contradiction(self.CONTRA, "s9", "k1", [])[0], "no_contradiction")

    BOARD = {"culprit": "brandt", "links": {
        "debt": [["brandt", "motive"]], "receipt": [["brandt", "means"]],
        "travel": [["brandt", "opportunity"]], "encoder": [["voss", "means"]]}}

    def test_board_accusation(self):
        b = {}
        deduction.place(b, "brandt", "motive", "debt")
        deduction.place(b, "brandt", "means", "encoder")
        r = deduction.evaluate_accusation(self.BOARD, b, "brandt")
        self.assertFalse(r.complete)
        deduction.place(b, "brandt", "opportunity", "travel")
        r = deduction.evaluate_accusation(self.BOARD, b, "brandt")
        self.assertTrue(r.complete)
        self.assertFalse(r.correct)
        self.assertEqual(r.weak_slots, ["means"])
        deduction.place(b, "brandt", "means", "receipt")
        self.assertTrue(deduction.evaluate_accusation(self.BOARD, b, "brandt").correct)

    def test_clue_occupies_one_slot(self):
        b = {}
        deduction.place(b, "voss", "means", "encoder")
        deduction.place(b, "brandt", "means", "encoder")
        self.assertEqual(b, {"brandt|means": "encoder"})

    def test_final(self):
        qs = [{"id": "who", "options": [{"id": "hale", "correct": True}, {"id": "calder"}], "evidence": ["key"]}]
        self.assertEqual(deduction.evaluate_final(qs, {"who": ("hale", "key")}), {"who": "ok"})
        self.assertEqual(deduction.evaluate_final(qs, {"who": ("hale", "x")}), {"who": "weak_evidence"})
        self.assertEqual(deduction.evaluate_final(qs, {"who": ("calder", "key")}), {"who": "wrong_answer"})
        self.assertEqual(deduction.evaluate_final(qs, {}), {"who": "missing"})


class SaveTests(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())

    def tearDown(self):
        shutil.rmtree(self.dir)

    def test_roundtrip(self):
        p = Progress(mission=2, unlocked=2, collected=["a"], flags=["f"], board={"x|motive": "a"})
        save_system.save_progress(p, self.dir)
        loaded, err = save_system.load_progress(self.dir)
        self.assertEqual(err, "")
        self.assertEqual(loaded, p)

    def test_corrupt_save_is_reported(self):
        (self.dir / "progress.json").write_text("{not json", encoding="utf-8")
        loaded, err = save_system.load_progress(self.dir)
        self.assertIsNone(loaded)
        self.assertTrue(err)

    def test_wrong_version(self):
        (self.dir / "progress.json").write_text(json.dumps({"version": 999, "progress": {}}), encoding="utf-8")
        self.assertIsNone(save_system.load_progress(self.dir)[0])

    def test_settings_sanitised(self):
        (self.dir / "settings.json").write_text(json.dumps(
            {"mouse_sensitivity": 50, "invert_y": "yes", "bogus": 1, "master_volume": 0.3}), encoding="utf-8")
        s = save_system.load_settings(self.dir)
        self.assertEqual(s.mouse_sensitivity, 3.0)
        self.assertFalse(s.invert_y)
        self.assertAlmostEqual(s.master_volume, 0.3)


if __name__ == "__main__":
    unittest.main()
