"""Scripts for tools/autoplay.py.  Each function yields steps:

  ("wait", frames) ("key", key[, wait]) ("call", fn[, wait]) ("shot", tag)
  ("log", fn_or_text) ("assert", fn, description) ("fps",) ("fps_reset",)
"""
import math

from ursina import Vec3


def goto(m, x, z, look_at=None):
    """Place the player and aim the camera like a player would."""
    def f():
        m.player.teleport((x, 0, z), m.player.rotation_y)
        if look_at is not None:
            dx, dz = look_at[0] - x, look_at[1] - z
            yaw = math.degrees(math.atan2(dx, dz))
            m.player.rotation_y = yaw
            m.rig.yaw = yaw
            m.rig.pitch = 12
            m.rig.position = m.player.world_position + Vec3(0, 1.55, 0)
    return f


def focused(m):
    it = m.interaction.focused if m.interaction else None
    return None if it is None else f"{it.kind}:{it.name}"


def smoke(m):
    yield ("shot", "00_menu")
    yield ("call", m.new_game, 30)
    yield ("shot", "01_briefing")
    yield ("key", "enter", 5)
    yield ("key", "enter", 30)
    yield ("shot", "02_spawn")
    yield ("assert", lambda: m.state == "playing" and not m.layers, "gameplay active after briefing")
    yield ("fps_reset",)
    yield ("wait", 120)
    yield ("fps",)
    # walk to Dana and talk
    yield ("call", goto(m, -7.8, 4.3, (-7.8, 5.6)), 20)
    yield ("log", lambda: "focused: " + str(focused(m)))
    yield ("shot", "03_dana_prompt")
    yield ("key", "e", 20)
    yield ("shot", "04_dialogue")
    for _ in range(4):
        yield ("key", "space", 3)
        yield ("key", "space", 8)
    yield ("shot", "05_dialogue_choices")
    yield ("key", "1", 10)
    yield ("key", "space", 3)
    yield ("key", "space", 3)
    yield ("key", "space", 3)
    yield ("key", "space", 8)
    yield ("shot", "06_after_choice")
    yield ("key", "escape", 15)
    yield ("assert", lambda: "s1_dana_alone" in m.progress.statements, "Dana statement recorded")
    # badge terminal
    yield ("call", goto(m, -7.0, 3.9, (-6.15, 3.9)), 20)
    yield ("log", lambda: "focused: " + str(focused(m)))
    yield ("key", "e", 30)
    yield ("shot", "07_inspect")
    yield ("key", "e", 15)
    yield ("assert", lambda: "c1_badge_log" in m.progress.collected, "badge log collected")
    yield ("shot", "08_after_collect")
    yield ("key", "tab", 20)
    yield ("shot", "09_casefile")
    yield ("key", "tab", 10)
    yield ("key", "escape", 15)
    yield ("shot", "10_pause")
    yield ("key", "escape", 10)
    yield ("assert", lambda: not m.layers, "pause closed")


def perf(m):
    """Measure frame rate with systems toggled one at a time."""
    yield ("call", m.new_game, 30)
    yield ("key", "enter", 5)
    yield ("key", "enter", 60)

    def measure(tag):
        yield ("fps_reset",)
        yield ("wait", 150)
        yield ("log", tag)
        yield ("fps",)

    yield from measure("baseline")
    yield ("call", lambda: setattr(m.hud, "enabled", False))
    yield from measure("no hud")
    yield ("call", lambda: setattr(m.interaction, "enabled", False))
    yield from measure("no hud, no interaction")
    yield ("call", lambda: [setattr(n, "enabled", False) for n in m.npcs.values()])
    yield from measure("+ no npcs")
    yield ("call", lambda: m.music and m.music.stop())
    yield from measure("+ no music")
    yield ("call", lambda: setattr(m.player, "enabled", False))
    yield from measure("+ no player")
    yield ("shot", "perf_view")


def census(m):
    """List entity types still visited by Ursina's per-frame loop."""
    from collections import Counter
    from ursina import scene
    yield ("call", m.new_game, 30)
    yield ("key", "enter", 5)
    yield ("key", "enter", 60)

    def count():
        c = Counter()
        for e in scene.entities:
            if e and e.enabled and not e.ignore:
                c[type(e).__name__ + ("/" + e.name if type(e).__name__ == "Entity" else "")] += 1
        return f"total {sum(c.values())} of {len(scene.entities)}: " + ", ".join(f"{k}={v}" for k, v in c.most_common(25))
    yield ("log", count)


def census2(m):
    from collections import Counter
    from ursina import scene
    yield ("call", m.new_game, 30)
    yield ("key", "enter", 5)
    yield ("key", "enter", 60)

    def detail():
        c = Counter()
        for e in scene.entities:
            if e and e.enabled and not e.ignore and type(e).__name__ in ("Entity", "AgencyButton"):
                par = e.parent
                chain = []
                while par is not None and len(chain) < 4:
                    chain.append(getattr(par, "name", "?") or type(par).__name__)
                    par = getattr(par, "parent", None)
                model = getattr(e.model, "name", None) if e.model else None
                c[f"{type(e).__name__} model={model} parents={'>'.join(chain)}"] += 1
        return "\n".join(f"{v} x {k}" for k, v in c.most_common(20))
    yield ("log", detail)


# ---------------------------------------------------------------- helpers for full playthroughs
def converse(m, picks, opener):
    """Open a conversation with ``opener()`` and click through it, choosing the
    choices whose text contains each string in ``picks`` (in order)."""
    def f():
        from game.ui.dialogue_view import DialogueLayer
        opener()
        layer = m.layers[-1]
        assert isinstance(layer, DialogueLayer), "dialogue did not open"
        chosen = []
        queue = list(picks)
        for _ in range(200):
            if layer not in m.layers:
                break
            if layer.typing:
                layer._finish_typing()
                continue
            choices = layer.runner.choices()
            if choices:
                if not queue:
                    return f"stuck at choices {[c[1]['text'] for c in choices]}"
                want = queue.pop(0)
                match = [c for c in choices if want.lower() in c[1]["text"].lower()]
                if not match:
                    return f"choice '{want}' not offered; have {[c[1]['text'] for c in choices]}"
                chosen.append(match[0][1]["text"][:40])
                layer._choose(match[0][0])
            else:
                layer._advance()
        return "talked: " + " | ".join(chosen)
    return f


def present(m, statement, clue):
    def f():
        m.open_case_file()
        cf = m.layers[-1]
        cf.set_tab("statements")
        cf.list.select(statement)
        cf._start_present()
        cf.list.select(clue)
        cf._present()
        result = statement + " vs " + clue + " -> " + ",".join(m.progress.contradictions)
        return result
    return f


def close_all(m):
    def f():
        while m.layers:
            m.layers[-1].close()
    return f


def collect(m, cid, flip=False):
    yield ("call", lambda: m.use_clue(cid), 15)
    if flip:
        yield ("key", "f", 45)
    yield ("key", "e", 10)
    yield ("assert", lambda: cid in m.progress.collected, f"collected {cid}")
    if flip:
        yield ("assert", lambda: cid in m.progress.examined_hidden, f"hidden side of {cid} found")


def m1(m):
    yield ("call", m.new_game, 30)
    yield ("key", "enter", 5)
    yield ("key", "enter", 30)
    # --- interviews
    yield ("call", goto(m, -7.8, 4.4, (-7.8, 5.6)), 10)
    yield ("call", converse(m, ["walk me through", "camera 3", "that's all"], lambda: m.talk_to("dana")), 10)
    yield ("call", goto(m, 9.2, 3.4, (9.2, 4.6)), 10)
    yield ("call", converse(m, ["where were you", "that's all"], lambda: m.talk_to("reed")), 10)
    yield ("call", goto(m, 3.0, -4.2, (3.0, -5.4)), 10)
    yield ("call", converse(m, ["print anything", "thanks"], lambda: m.talk_to("priya")), 10)
    yield ("assert", lambda: m.tracker.is_done("o1_staff"), "objective: interview staff")
    yield ("log", lambda: "statements " + ",".join(m.progress.statements))
    # --- evidence
    yield from collect(m, "c1_badge_log")
    yield from collect(m, "c1_print_log")
    yield ("call", lambda: m.use_clue("c1_cam_tag"), 15)
    yield ("key", "f", 50)
    yield ("shot", "m1_hidden_tag")
    yield ("key", "e", 10)
    yield ("assert", lambda: "c1_cam_tag" in m.progress.examined_hidden, "camera tag hidden side found")
    yield from collect(m, "c1_sticky")
    yield ("assert", lambda: not m.clue_items["c1_sticky"].entity.enabled, "sticky note removed from world")
    yield from collect(m, "c1_envelope", flip=True)
    yield ("assert", lambda: m.tracker.is_done("o1_evidence"), "objective: evidence")
    # duplicate collection must be impossible
    yield ("call", lambda: (m.collect_clue(m.clues["c1_badge_log"]), m.progress.collected.count("c1_badge_log"))[1])
    yield ("assert", lambda: m.progress.collected.count("c1_badge_log") == 1, "no duplicate clue")
    # --- contradictions (with one wrong attempt first)
    yield ("call", present(m, "s1_reed_left", "c1_sticky"), 10)
    yield ("assert", lambda: m.progress.wrong_attempts == 1 and not m.progress.contradictions, "wrong evidence rejected")
    yield ("shot", "m1_present_wrong")
    yield ("call", close_all(m), 5)
    yield ("call", present(m, "s1_reed_left", "c1_badge_log"), 10)
    yield ("shot", "m1_present_right")
    yield ("call", close_all(m), 5)
    yield ("call", present(m, "s1_dana_camera", "c1_cam_tag"), 5)
    yield ("call", close_all(m), 5)
    yield ("call", present(m, "s1_priya_print", "c1_print_log"), 5)
    yield ("call", close_all(m), 30)
    yield ("assert", lambda: m.tracker.is_done("o1_contra"), "objective: contradictions")
    # --- alibis
    yield from collect(m, "c1_receipt")
    yield from collect(m, "c1_vending")
    yield ("call", converse(m, ["badge opened", "receipt", "that's all"], lambda: m.talk_to("reed")), 10)
    yield ("call", converse(m, ["printed from your", "vending", "thanks"], lambda: m.talk_to("priya")), 10)
    yield ("assert", lambda: m.tracker.is_done("o1_alibi"), "objective: alibis")
    # --- confrontation: weak first (no cable), then with the cable
    yield ("call", converse(m, ["no ticket number", "i know this was you", "that's all"], lambda: m.talk_to("dana")), 10)
    yield ("assert", lambda: "dana_confessed" not in m.progress.flags, "weak confrontation does not end the case")
    yield from collect(m, "c1_encoder_cable")
    yield ("call", converse(m, ["cloned reed", "thank you"], lambda: m.talk_to("dana")), 10)
    yield ("assert", lambda: "c1_confession" in m.progress.collected, "confession recorded")
    # --- report
    yield ("call", goto(m, -8.7, -4.4, (-8.7, -5.5)), 10)
    yield ("call", converse(m, ["confessed"], lambda: m.use_station("phone")), 40)
    yield ("shot", "m1_debrief")
    yield ("assert", lambda: 1 in m.progress.completed and m.progress.mission == 2, "mission 1 complete, saved")
    yield ("log", lambda: f"wrong={m.progress.wrong_attempts} time={m.progress.mission_time}")


def board_accuse(m, pins, suspect):
    """Open the evidence board, pin ``pins`` ({(suspect, slot): clue}) and accuse."""
    def f():
        from game.core.deduction import place
        m.use_station("board")
        layer = m.layers[-1]
        for (sid, slot), cid in pins.items():
            layer.list.select(cid)
            layer._click_slot(sid, slot)
        layer._accuse(suspect)
        return f"board: {m.progress.board}"
    return f


def m2(m):
    yield ("call", m.new_game, 30)
    yield ("key", "enter", 5)
    yield ("key", "enter", 30)
    yield ("call", lambda: m.load_mission(2), 30)
    yield from m2_body(m)


def m2_body(m):
    yield ("shot", "m2_briefing")
    yield ("key", "enter", 5)
    yield ("key", "enter", 30)
    yield ("assert", lambda: m.state == "playing" and not m.layers and m.mission.NUMBER == 2, "mission 2 running")
    yield ("shot", "m2_spawn")
    yield ("fps_reset",)
    yield ("wait", 120)
    yield ("fps",)
    # --- suspects
    yield ("call", goto(m, 2.6, -1.4, (2.6, -2.6)), 10)
    yield ("shot", "m2_voss")
    yield ("call", converse(m, ["thursday night", "that's all"], lambda: m.talk_to("voss")), 10)
    yield ("call", goto(m, 8.2, 3.4, (8.2, 4.6)), 10)
    yield ("call", converse(m, ["thursday night", "elena voss", "that's all"], lambda: m.talk_to("brandt")), 10)
    yield ("call", goto(m, -6.8, 3.0, (-6.8, 4.2)), 10)
    yield ("call", converse(m, ["reset a desk lock", "that's all"], lambda: m.talk_to("okafor")), 10)
    yield ("assert", lambda: m.tracker.is_done("o2_suspects"), "objective: question suspects")
    # --- search
    yield ("call", goto(m, 4.45, -3.0, (4.45, -4.15)), 10)
    yield ("shot", "m2_desk_v14")
    yield from collect(m, "c2_encoder", flip=True)
    yield from collect(m, "c2_voss_email")
    yield from collect(m, "c2_visitor_log")
    yield from collect(m, "c2_procurement")
    yield from collect(m, "c2_access_ledger")
    yield from collect(m, "c2_okafor_memo")
    yield from collect(m, "c2_voss_transfer")
    yield ("call", goto(m, 8.9, 6.4, (8.95, 7.45)), 10)
    yield ("shot", "m2_field_office")
    yield from collect(m, "c2_debt")
    yield from collect(m, "c2_locker_tag")
    yield ("assert", lambda: m.tracker.is_done("o2_search"), "objective: search the wing")
    # --- follow-up questions unlocked by evidence
    yield ("call", converse(m, ["encoder was in your desk", "leave lantern", "that's all"],
                            lambda: m.talk_to("voss")), 10)
    yield ("call", converse(m, ["promotion", "ledger shows", "that's all"], lambda: m.talk_to("okafor")), 10)
    yield ("assert", lambda: "okafor_ledger_explained" in m.progress.flags, "Okafor explains the ledger")
    # --- board: incomplete, then wrong suspect, then right suspect
    yield ("call", board_accuse(m, {("voss", "means"): "c2_encoder", ("voss", "motive"): "c2_voss_transfer"},
                                "voss"), 10)
    yield ("assert", lambda: not any(type(l).__name__ == "ConfirmDialog" for l in m.layers),
           "incomplete accusation blocked before confirmation")
    yield ("call", close_all(m), 5)
    yield ("call", board_accuse(m, {("voss", "opportunity"): "c2_access_ledger"}, "voss"), 10)
    yield ("shot", "m2_confirm")
    yield ("key", "enter", 15)
    yield ("assert", lambda: m.progress.mistakes.get("2") == 1 and "mole_named" not in m.progress.flags,
           "wrong accusation rejected")
    yield ("shot", "m2_board_wrong")
    yield ("call", close_all(m), 5)
    yield ("call", board_accuse(m, {("brandt", "motive"): "c2_debt", ("brandt", "means"): "c2_procurement",
                                    ("brandt", "opportunity"): "c2_visitor_log"}, "brandt"), 10)
    yield ("key", "enter", 15)
    yield ("assert", lambda: "mole_named" in m.progress.flags, "mole named on the board")
    yield ("shot", "m2_board_right")
    yield ("call", close_all(m), 20)
    # --- interrogation: weak without the slip, then with it
    yield ("call", converse(m, ["you're the mole", "that's all"], lambda: m.talk_to("brandt")), 10)
    yield ("assert", lambda: "brandt_confessed" not in m.progress.flags, "weak interrogation does not break Brandt")
    yield from collect(m, "c2_courier_slip")
    yield ("call", converse(m, ["planted it"], lambda: m.talk_to("brandt")), 10)
    yield ("assert", lambda: "c2_brandt_testimony" in m.progress.collected, "Brandt testimony recorded")
    # --- report
    yield ("call", goto(m, 3.7, 3.2, (4.85, 3.2)), 10)
    yield ("call", converse(m, ["tom brandt was the courier"], lambda: m.use_station("terminal")), 40)
    yield ("shot", "m2_debrief")
    yield ("assert", lambda: 2 in m.progress.completed and m.progress.mission == 3, "mission 2 complete, saved")
    yield ("log", lambda: f"wrong={m.progress.wrong_attempts} time={m.progress.mission_time}")


def review(m, cid):
    """Cross-reference one earlier clue at the archive review terminal."""
    def f():
        layer = m.layers[-1]
        layer.list.select(cid)
        layer._open()
        return f"reviewing {cid}"
    return f


def deduce(m, answers):
    """Fill the final deduction: answers = {question: (option, clue)} and submit."""
    def f():
        layer = m.layers[-1]
        for qid, (oid, cid) in answers.items():
            layer._pick(qid, oid)
            layer.list.select(cid)
            layer._attach(qid)
        layer._submit()
        return "answers " + ", ".join(f"{k}={v[0]}/{v[1]}" for k, v in answers.items())
    return f


def deduction_status(m):
    from game.ui.deduction_view import DeductionLayer
    layer = next((l for l in m.layers if isinstance(l, DeductionLayer)), None)
    return dict(layer.status) if layer else {}


def m3(m):
    yield ("call", m.new_game, 30)
    yield ("key", "enter", 5)
    yield ("key", "enter", 30)

    def seed_earlier_evidence():
        for c in m.clues.values():
            if c.mission < 3 and c.id not in m.progress.collected:
                m.progress.collected.append(c.id)
        m.load_mission(3)
    yield ("call", seed_earlier_evidence, 30)
    yield from m3_body(m)


def m3_body(m):
    yield ("shot", "m3_briefing")
    yield ("key", "enter", 5)
    yield ("key", "enter", 30)
    yield ("assert", lambda: m.state == "playing" and not m.layers and m.mission.NUMBER == 3, "mission 3 running")
    yield ("assert", lambda: not m.npcs["hale"].enabled, "Hale not present at the start")
    yield ("shot", "m3_spawn")
    yield ("fps_reset",)
    yield ("wait", 120)
    yield ("fps",)
    # --- arrival
    yield ("call", goto(m, -7.5, -4.6, (-7.5, -2.5)), 10)
    yield ("shot", "m3_haddad")
    yield ("call", converse(m, ["locker k", "director been here", "review terminal", "thanks"],
                            lambda: m.talk_to("haddad")), 10)
    yield ("call", goto(m, -8.6, 2.0, (-8.6, 3.2)), 10)
    yield ("call", converse(m, ["trust me", "archive nine matter", "back to work"], lambda: m.talk_to("calder")), 10)
    yield ("assert", lambda: m.tracker.is_done("o3_calder"), "objective: meet Calder")
    # --- search
    yield from collect(m, "c3_audit_denied")
    yield ("call", goto(m, 2.25, 7.4, (2.25, 8.7)), 10)
    yield ("shot", "m3_locker_k")
    yield from collect(m, "c3_locker_k")
    yield ("call", goto(m, 9.5, -2.9, (9.5, -4.2)), 10)
    yield from collect(m, "c3_auth_registry")
    yield from collect(m, "c3_stationery")
    yield ("call", goto(m, 9.0, 6.0, (9.0, 7.6)), 10)
    yield ("shot", "m3_carrel")
    yield from collect(m, "c3_buyer_mail")
    yield from collect(m, "c3_calendar")
    yield from collect(m, "c3_assignment_memo")
    yield ("assert", lambda: m.tracker.is_done("o3_search"), "objective: search the archive")
    # --- review terminal
    yield ("call", goto(m, 8.0, -0.4, (8.0, 0.85)), 10)
    yield ("call", lambda: m.use_station("review"), 15)
    yield ("shot", "m3_review")
    yield ("call", review(m, "c1_envelope"), 20)
    yield ("key", "r", 15)
    yield ("shot", "m3_review_xref")
    yield ("key", "escape", 15)
    yield ("call", review(m, "c2_courier_slip"), 20)
    yield ("key", "r", 15)
    yield ("key", "escape", 15)
    yield ("assert", lambda: m.tracker.is_done("o3_review"), "objective: review earlier evidence")
    yield ("call", close_all(m), 10)
    # --- final deduction: wrong suspect, then weak evidence, then right
    yield ("call", goto(m, 0.5, -4.6, (0.5, -3.0)), 10)
    yield ("call", lambda: m.use_station("case_table"), 15)
    yield ("call", deduce(m, {"who": ("calder", "c3_audit_denied"), "how": ("chain", "c3_locker_k"),
                             "why": ("sale", "c3_assignment_memo")}), 10)
    yield ("key", "enter", 15)
    yield ("log", lambda: f"status after wrong suspect: {deduction_status(m)}")
    yield ("assert", lambda: deduction_status(m).get("who") == "wrong_answer"
           and "final_solved" not in m.progress.flags, "wrong suspect rejected")
    yield ("shot", "m3_deduction_wrong")
    yield ("call", deduce(m, {"who": ("hale", "c1_sticky")}), 10)
    yield ("key", "enter", 15)
    yield ("assert", lambda: deduction_status(m).get("who") == "weak_evidence", "weak evidence flagged")
    yield ("call", deduce(m, {"who": ("hale", "c3_auth_registry")}), 10)
    yield ("key", "enter", 15)
    yield ("assert", lambda: "final_solved" in m.progress.flags, "final deduction confirmed")
    yield ("shot", "m3_deduction_right")
    yield ("call", close_all(m), 10)
    # --- Calder, then Hale
    yield ("call", goto(m, -8.6, 2.0, (-8.6, 3.2)), 10)
    yield ("call", converse(m, ["case is ready"], lambda: m.talk_to("calder")), 20)
    yield ("assert", lambda: m.npcs["hale"].enabled, "Hale arrives after the deduction")
    yield ("call", goto(m, 0.6, 5.6, (0.6, 6.9)), 15)
    yield ("shot", "m3_hale")
    yield ("call", converse(m, ["your terminal", "stationery", "locker k", "it's over"], lambda: m.talk_to("hale")), 10)
    yield ("assert", lambda: "s3_hale_never" in m.progress.statements, "Hale's lie recorded")
    yield ("wait", 60)
    yield ("shot", "m3_arrest")
    yield ("wait", 200)
    yield ("assert", lambda: any(type(l).__name__ == "EndingLayer" for l in m.layers), "ending screen shown")
    yield ("shot", "m3_ending")
    yield ("assert", lambda: 3 in m.progress.completed, "mission 3 complete, saved")
    yield ("log", lambda: f"wrong={m.progress.wrong_attempts} time={m.progress.mission_time}")


def full(m):
    """The whole game in one run: M1 -> debrief -> M2 -> debrief -> M3 -> ending."""
    yield from m1(m)
    yield ("key", "enter", 40)
    yield from m2_body(m)
    yield ("key", "enter", 40)
    yield from m3_body(m)
    yield ("log", lambda: f"completed={m.progress.completed} collected={len(m.progress.collected)}")


def flows(m):
    """Menu flows: save & quit to menu, continue, replay a mission from its checkpoint."""
    from game import save_system
    yield ("call", m.new_game, 30)
    yield ("key", "enter", 5)
    yield ("key", "enter", 30)
    yield from collect(m, "c1_badge_log")
    yield ("key", "escape", 15)
    yield ("shot", "flows_pause")
    yield ("call", m.to_main_menu, 30)
    yield ("assert", lambda: m.state == "menu" and save_system.has_save(), "back at the menu with a save")
    yield ("shot", "flows_menu_continue")
    yield ("call", m.continue_game, 30)
    yield ("key", "enter", 5)
    yield ("key", "enter", 30)
    yield ("assert", lambda: m.mission.NUMBER == 1 and "c1_badge_log" in m.progress.collected,
           "continue restores mission and evidence")
    yield ("call", lambda: m.replay_mission(1), 30)
    yield ("key", "enter", 5)
    yield ("key", "enter", 30)
    yield ("assert", lambda: m.mission.NUMBER == 1 and not m.progress.collected, "replay restarts from checkpoint")
    yield ("call", lambda: m.replay_mission(3), 10)
    yield ("assert", lambda: m.mission.NUMBER == 1, "locked mission cannot be replayed")
