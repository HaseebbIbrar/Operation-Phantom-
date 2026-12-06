"""Game manager: the state machine that ties every system together.

States
  menu     – main menu over a slowly moving 3D backdrop
  playing  – a mission is loaded (gameplay, or a UI layer on top of it)

UI layers (dialogue, case file, inspector, pause...) form a stack.  Only the
top layer receives keys; if any layer "blocks the world" the world clock is
frozen, the cursor is released and the player cannot move (HCI: pause /
resume, no input leaking into the game while reading a menu).

Mission flow
  briefing -> play (objectives, evidence, dialogue, deductions) -> complete
  flag set -> debrief -> next mission ... -> ending.
Progress is autosaved whenever something important happens.
"""
import importlib
import math

from ursina import (Entity, Vec3, camera, mouse, time, window, application, invoke, Audio, scene)

from game.core.util import destroy_tree as destroy

from game import config
from game.core import clock
from game.core.events import bus
from game.core.state import Progress, check
from game.core.dialogue import DialogueRunner
from game.core.objectives import ObjectiveTracker
from game.core.interaction import Interactable, InteractionSystem
from game.core.player import Player
from game.core.camera_rig import CameraRig
from game.missions import MISSIONS, CLUES, STATEMENTS
from game.save_system import (load_progress, save_progress, delete_progress, load_settings, save_settings)
from game.ui import theme as T
from game.ui import widgets
from game.ui.widgets import ToastStack
from game.ui.hud import HUD
from game.ui.dialogue_view import DialogueLayer
from game.ui.case_file import CaseFileLayer
from game.ui.inspect_view import InspectLayer
from game.ui.board_view import BoardLayer
from game.ui.deduction_view import ReviewLayer, DeductionLayer
from game.ui.screens import (MainMenu, BriefingLayer, DebriefLayer, PauseMenu, HelpLayer, EndingLayer)
from game.world import stations
from game.world.lighting import LightRig
from game.world.npc import NPC


def _level_class(name):
    mod = importlib.import_module(f"game.world.levels.{name}")
    return next(v for k, v in vars(mod).items() if k.endswith("Level") and k != "Level")


class GameManager(Entity):
    def __init__(self):
        super().__init__()
        self.settings = load_settings()
        progress, self.save_error = load_progress()
        self.has_save = progress is not None
        self.progress = progress or Progress()
        self.clues, self.statements = CLUES, STATEMENTS
        self.layers = []
        self.toasts = ToastStack()
        self.toasts.z = -8
        self.state = "menu"
        self.level = self.player = self.rig = self.interaction = self.hud = self.tracker = None
        self.mission = None
        self.mission_info = MISSIONS[1].INFO
        self.contradictions = []
        self.npcs = {}
        self.npc_items = {}
        self.clue_items = {}
        self.pending_complete = False
        self.menu_t = 0.0
        self.music = None
        self._subscribe()
        self.apply_settings()
        self._start_music()
        self.show_main_menu()

    # ================================================================ events
    def _subscribe(self):
        bus.subscribe("clue_collected", self._on_progress_changed)
        bus.subscribe("statement_recorded", self._on_progress_changed)
        bus.subscribe("flag_set", self._on_flag)
        bus.subscribe("objective_completed", self._on_objective_completed)
        bus.subscribe("objective_added", self._on_objective_added)

    def _on_progress_changed(self, **_):
        if self.tracker:
            self.tracker.update()
            self.hud.refresh_objectives(self.tracker)
            self.hud.set_case_count(len(self.progress.collected), len(self.progress.statements))

    def _on_flag(self, flag, **_):
        self._on_progress_changed()
        self._update_npc_presence()
        if self.mission and flag == self.mission_info["complete_flag"]:
            self.pending_complete = True

    def _on_objective_completed(self, objective, **_):
        self.toast("OBJECTIVE COMPLETE", objective["text"], T.SUCCESS, sound="objective")
        self.save()

    def _on_objective_added(self, objective, **_):
        self.toast("NEW OBJECTIVE", objective["text"], T.ACCENT, duration=4.5)

    def toast(self, title, text="", accent=None, duration=3.5, sound=None):
        self.toasts.show(title, text, accent, duration, sound)

    # ================================================================ layers
    def push_layer(self, layer):
        if self.layers and getattr(layer, "covers", False):
            self.layers[-1].enabled = False
        self.layers.append(layer)
        layer.z = -0.6 * len(self.layers)
        self._update_mode()
        return layer

    def pop_layer(self, layer):
        if layer not in self.layers:
            return
        self.layers.remove(layer)
        try:
            layer.on_close()
        finally:
            destroy(layer)
        if self.layers and not self.layers[-1].enabled:
            self.layers[-1].enabled = True
            if hasattr(self.layers[-1], "on_reopen"):
                self.layers[-1].on_reopen()
        self._update_mode()

    def clear_layers(self):
        for layer in list(reversed(self.layers)):
            self.layers.remove(layer)
            try:
                layer.on_close()
            except Exception:
                pass
            destroy(layer)
        self._update_mode()

    def _update_mode(self):
        playing = self.state == "playing"
        free = playing and not self.layers
        blocking = any(getattr(l, "blocks_world", True) for l in self.layers)
        clock.set_running(playing and not blocking)
        if application.window_type == "onscreen":      # offscreen test runs have no OS cursor
            mouse.locked = free
            mouse.visible = not free
        if self.player:
            self.player.control_enabled = free
        if self.rig:
            self.rig.control_enabled = free
        self.toasts.set_held(any(getattr(l, "quiet_toasts", False) for l in self.layers))
        if self.hud:
            self.hud.enabled = free       # cinematic: no HUD while a screen or conversation is open

    # ================================================================ settings / audio
    def apply_settings(self):
        s = self.settings
        widgets.set_volume(s.master_volume)
        T.text_scale["value"] = s.text_scale
        LightRig.allow_shadows = s.shadows
        if application.window_type == "onscreen" and window.fullscreen != s.fullscreen:
            window.fullscreen = s.fullscreen
        if self.music:
            self.music.volume = s.music_volume * s.master_volume * 0.6
        if self.hud:
            self.hud.show_hints(s.show_hints)

    def save_settings(self):
        save_settings(self.settings)

    def _start_music(self):
        path = config.AUDIO_DIR / "music" / "ambience_captains_log.mp3"
        if not path.exists():
            return
        try:
            self.music = Audio("assets/audio/music/ambience_captains_log.mp3", loop=True, autoplay=True,
                               volume=self.settings.music_volume * self.settings.master_volume * 0.6)
        except Exception as exc:   # audio device missing etc. – the game still runs
            print("music unavailable:", exc)
            self.music = None

    # ================================================================ saving
    def save(self):
        if self.state != "playing" and not self.has_save:
            return
        try:
            save_progress(self.progress)
            self.has_save = True
        except OSError as exc:
            self.toast("SAVE FAILED", str(exc), T.DANGER, sound="error")

    # ================================================================ menu
    def show_main_menu(self):
        self.clear_layers()
        self._unload_mission()
        self.state = "menu"
        # menu backdrop: the office at night, seen through a slow camera drift
        try:
            LevelCls = _level_class("office")
            self.level = LevelCls()
            self.level.build()
            self.level.finalize()
            for spot in {**self.level.clue_spots, **self.level.stations}.values():
                stations.build(self.level, spot)
        except Exception as exc:
            print("menu backdrop failed:", exc)
            self.level = None
        camera.parent = scene
        camera.fov = 60
        self.menu_t = 0.0
        self.push_layer(MainMenu(self, self.save_error))
        self._update_mode()

    def _menu_camera(self):
        self.menu_t += time.dt
        t = self.menu_t * 0.05
        # slow pan across Veyra's open-plan office towards the night skyline
        s = math.sin(t)
        camera.position = Vec3(-3.5 * s, 2.1 + math.sin(t * 0.7) * 0.1, 2.0)
        camera.lookAt(Vec3(2.5 * s, 1.0, -8.0), Vec3(0, 1, 0))

    def to_main_menu(self):
        if self.state == "playing":
            self.save()
        self.show_main_menu()

    def new_game(self):
        delete_progress()
        self.progress = Progress()
        self.save_error = ""
        self.load_mission(1)

    def continue_game(self):
        n = self.progress.mission
        if n > 3:
            return
        self.load_mission(n)

    def replay_mission(self, n):
        snap = self.progress.checkpoints.get(str(n))
        old = self.progress
        if n == 1 and snap is None:
            new = Progress()
        elif snap is None:
            self.toast("NOT AVAILABLE", "That mission has not been started yet.", T.DANGER, sound="error")
            return
        else:
            new = Progress.from_dict(snap)
        new.checkpoints = {k: v for k, v in old.checkpoints.items() if int(k) <= n}
        new.unlocked = max(old.unlocked, n)
        new.completed = list(old.completed)
        new.playtime = old.playtime
        new.mission = n
        self.progress = new
        self.load_mission(n)

    # ================================================================ mission loading
    def _unload_mission(self):
        if self.interaction:
            self.interaction.clear()
            destroy(self.interaction.marker)
            destroy(self.interaction)
            self.interaction = None
        if self.rig:
            camera.parent = scene
            destroy(self.rig)
            self.rig = None
        if self.player:
            destroy(self.player)
            self.player = None
        if self.hud:
            destroy(self.hud)
            self.hud = None
        if self.level:
            self.level.destroy()
            self.level = None
        self.npcs.clear()
        self.npc_items.clear()
        self.clue_items.clear()
        self.tracker = None
        self.mission = None
        self.pending_complete = False

    def load_mission(self, n):
        self.clear_layers()
        self.toasts.clear()
        self._unload_mission()
        p = self.progress
        mission = MISSIONS[n]
        self.mission, self.mission_info = mission, mission.INFO
        p.mission = n
        p.unlocked = max(p.unlocked, n)
        if str(n) not in p.checkpoints:
            p.checkpoints[str(n)] = p.snapshot()
        self.contradictions = getattr(mission, "CONTRADICTIONS", [])
        clock.set_running(False)

        # ---------- level
        LevelCls = _level_class(mission.INFO["level"])
        level = LevelCls()
        level.build()
        level.finalize()
        self.level = level

        # ---------- player + camera
        self.player = Player(level.collision, lambda: self.rig)
        self.player.teleport(level.spawn_position, level.spawn_yaw)
        self.rig = CameraRig(self.player, level.collision, self.settings)
        self.rig.snap_behind_target()
        self.interaction = InteractionSystem(self.player, level.collision, lambda: self.state == "playing" and not self.layers,
                                             lambda cid: cid in self.progress.collected,
                                             lambda: self.settings.show_hints)
        self.interaction.on_focus_changed = self._on_focus
        self.hud = HUD(self)
        self.hud.set_mission(mission.INFO)
        self.hud.show_hints(self.settings.show_hints)

        # ---------- evidence locations
        for cid, spot in level.clue_spots.items():
            if cid not in CLUES:
                continue
            root = stations.build(level, spot)
            item = Interactable(root, spot.get("name", CLUES[cid].title), spot.get("verb", "Examine"),
                                on_use=lambda it, c=cid: self.use_clue(c), kind="clue",
                                focus_height=spot.get("height", 0.5), clue_id=cid,
                                condition=self._cond(spot.get("if")), locked_text=spot.get("locked"))
            item.spot = spot
            self.interaction.register(item)
            self.clue_items[cid] = item
            if spot.get("builder") == "small" and cid in p.collected:
                self._remove_small(cid)

        # ---------- stations (phone, terminals, board, case table...)
        for sid, spot in level.stations.items():
            root = stations.build(level, spot)
            item = Interactable(root, spot.get("name", sid), spot.get("verb", "Use"),
                                on_use=lambda it, s=sid: self.use_station(s), kind="station",
                                focus_height=spot.get("height", 1.0), condition=self._cond(spot.get("if")),
                                locked_text=spot.get("locked"))
            self.interaction.register(item)

        # ---------- characters
        for nid, ((x, z), yaw) in level.npc_spots.items():
            if nid not in mission.NPCS:
                continue
            npc = NPC(nid, mission.NPCS[nid], self.player, parent=level.dynamic, position=(x, 0, z), rotation_y=yaw)
            npc.home_yaw = yaw
            npc.collider_box = level.collision.add_box((x, 0.9, z), (0.6, 1.8, 0.6), blocks_camera=False)
            item = Interactable(npc, mission.NPCS[nid]["name"], "Talk to", on_use=lambda it, i=nid: self.talk_to(i),
                                kind="npc", focus_height=1.5, range_=2.7)
            self.interaction.register(item)
            self.npcs[nid], self.npc_items[nid] = npc, item
        self._update_npc_presence()

        # ---------- objectives
        self.tracker = ObjectiveTracker(mission.OBJECTIVES, p)
        self.hud.refresh_objectives(self.tracker)
        self.hud.set_case_count(len(p.collected), len(p.statements))
        self.save()

        self.state = "playing"
        fresh = not any(f"obj:{o['id']}" in p.flags for o in mission.OBJECTIVES) and not p.talked_to_in(n) \
            if hasattr(p, "talked_to_in") else True
        self.push_layer(BriefingLayer(self, mission.INFO, self._begin_play))

    def _begin_play(self):
        self._update_mode()
        self.toast(self.mission_info["location"], "Press F1 at any time for controls.", T.ACCENT_WARM, duration=5)

    def _cond(self, cond):
        if not cond:
            return None
        return lambda: check(cond, self.progress)

    def _update_npc_presence(self):
        if not self.mission:
            return
        conds = getattr(self.mission, "NPC_CONDITIONS", {})
        for nid, npc in self.npcs.items():
            present = check(conds.get(nid), self.progress)
            if npc.enabled != present:
                npc.enabled = present
            self.npc_items[nid].enabled = present
            box = getattr(npc, "collider_box", None)
            if box is not None:
                box.blocks_player = present

    # ================================================================ gameplay actions
    def _on_focus(self, item):
        if self.hud:
            collected = item is not None and item.kind == "clue" and item.clue_id in self.progress.collected
            self.hud.set_prompt(item, collected)

    def interact(self):
        result = self.interaction.interact()
        if isinstance(result, str):
            self.toast("NOT YET", result, T.TEXT_DIM, sound="error")

    def use_clue(self, cid):
        clue = CLUES[cid]
        mode = "view" if cid in self.progress.collected else "collect"
        self.open_inspect(clue, mode)

    def open_inspect(self, clue, mode="view"):
        layer = InspectLayer(self, clue, mode, on_collect=self.collect_clue, on_revisit=self.revisit_clue)
        layer.covers = True
        self.push_layer(layer)

    def collect_clue(self, clue):
        if self.progress.collect(clue):
            self.toast("EVIDENCE ADDED", f"{clue.title} — {clue.summary}", T.ACCENT_WARM, sound="clue", duration=4.5)
            item = self.clue_items.get(clue.id)
            if item is not None and item.spot.get("builder") == "small":
                self._remove_small(clue.id)
            self._on_focus(self.interaction.focused if self.interaction else None)
            self.save()
        else:
            self.toast("ALREADY IN CASE FILE", clue.title, T.TEXT_DIM)

    def _remove_small(self, cid):
        """Small objects are picked up: remove them from the world."""
        item = self.clue_items.get(cid)
        if item is None:
            return
        item.entity.enabled = False
        self.interaction.unregister(item)

    def on_hidden_found(self, clue):
        if clue.id not in self.progress.examined_hidden:
            self.progress.examined_hidden.append(clue.id)
            self.toast("HIDDEN DETAIL", clue.hidden_detail, T.ACCENT_WARM, sound="success", duration=5)
            self.save()

    def revisit_clue(self, clue):
        if clue.id not in self.progress.revisited:
            self.progress.revisited.append(clue.id)
            self.toast("CROSS-REFERENCED", clue.revisit_note or clue.title, T.ACCENT, sound="success", duration=5)
            self.progress.set_flag(f"rev:{clue.id}")
            self.save()

    def solve_contradiction(self, cdef):
        p = self.progress
        if cdef["id"] in p.contradictions:
            return
        p.contradictions.append(cdef["id"])
        self.toast("CONTRADICTION EXPOSED", cdef["title"], T.SUCCESS, sound="success", duration=5)
        for f in cdef.get("set", []):
            p.set_flag(f)
        self.save()

    def talk_to(self, nid):
        npc = self.npcs[nid]
        definition = self.mission.NPCS[nid]
        self._open_dialogue(nid, definition, npc)

    def _open_dialogue(self, did, definition, npc=None, focus_point=None):
        runner = DialogueRunner(did, definition, self.progress, STATEMENTS, CLUES).start()
        if npc is not None:
            npc.talking = True
            self.player.face(npc.world_position)
            target = npc.world_position
        else:
            target = focus_point or (self.player.world_position + self.player.forward * 2)
        # three-quarter close-up: the camera orbits ~30 degrees off the player-speaker
        # line, so the speaker's face is visible past the player's shoulder
        p = self.player.world_position
        d = Vec3(target.x - p.x, 0, target.z - p.z)
        yaw = math.degrees(math.atan2(d.x, d.z)) + 32
        head = Vec3(target.x, 1.45, target.z)
        self.rig.focus(head, yaw, pitch=4, distance=d.length() + 1.1, shoulder=0.0)
        layer = DialogueLayer(self, runner, npc, definition.get("role", ""), on_finish=self._end_dialogue)
        self.push_layer(layer)
        self.save()

    def _end_dialogue(self):
        if self.rig:
            self.rig.release()
        self.save()

    def use_station(self, sid):
        m = self.mission
        if sid == "phone" and hasattr(m, "PHONE"):
            self._open_dialogue("phone", m.PHONE, focus_point=self.clue_point(sid))
        elif sid == "terminal" and hasattr(m, "TERMINAL"):
            self._open_dialogue("terminal", m.TERMINAL, focus_point=self.clue_point(sid))
        elif sid == "board" and hasattr(m, "BOARD"):
            self.push_layer(BoardLayer(self))
        elif sid == "review" and hasattr(m, "REVIEW"):
            self.push_layer(ReviewLayer(self))
        elif sid == "case_table" and hasattr(m, "FINAL"):
            self.push_layer(DeductionLayer(self))

    def clue_point(self, sid):
        spot = self.level.stations.get(sid)
        if not spot:
            return None
        x, y, z = spot["pos"]
        return Vec3(x, 1.2, z)

    def open_case_file(self):
        self.push_layer(CaseFileLayer(self))

    # ================================================================ completion
    def _complete_mission(self):
        self.pending_complete = False
        p = self.progress
        n = self.mission_info["number"]
        if n not in p.completed:
            p.completed.append(n)
        p.unlocked = max(p.unlocked, min(3, n + 1))
        seconds = p.mission_time.get(str(n), 0.0)
        p.mission = n + 1
        save_progress(p)
        self.has_save = True
        if n < 3:
            self.push_layer(DebriefLayer(self, self.mission_info, seconds, lambda: self.load_mission(n + 1),
                                         f"CONTINUE TO MISSION {n + 1}"))
        else:
            self._ending_sequence()

    def _ending_sequence(self):
        # short cinematic: frame the culprit, then roll the ending screen
        hale = self.npcs.get("hale")
        if hale is not None and self.rig:
            pos = hale.world_position + Vec3(0, 1.6, 0)
            self.rig.focus(pos, hale.rotation_y + 180, pitch=4, distance=1.6)
        self.player.control_enabled = False
        self.rig.control_enabled = False
        self.toast("CASE CLOSED", "Director Hale is under arrest.", T.SUCCESS, sound="success", duration=3)
        invoke(lambda: self.push_layer(EndingLayer(self)), delay=3.0)

    # ================================================================ per-frame
    def input(self, key):
        if key.endswith(" up") or key == "left mouse up":
            return
        if self.layers:
            top = self.layers[-1]
            consumed = top.handle_key(key)
            if not consumed and key == config.KEYS["pause"] and getattr(top, "closable", True):
                top.close()
            return
        if self.state != "playing":
            return
        k = config.KEYS
        if key == k["pause"]:
            self.push_layer(PauseMenu(self))
        elif key == k["case_file"]:
            self.open_case_file()
        elif key == k["interact"]:
            self.interact()
        elif key == k["objectives"]:
            self.hud.toggle_objectives()
        elif key == k["help"]:
            self.push_layer(HelpLayer(self))
        elif key == k["board"] and hasattr(self.mission, "BOARD"):
            self.push_layer(BoardLayer(self))

    def update(self):
        if self.state == "menu":
            if self.level:
                self.level.update(time.dt)
            self._menu_camera()
            return
        clock.tick()
        wdt = clock.world_dt()
        if self.level:
            self.level.update(wdt)
        if self.state == "playing" and self.mission:
            if wdt > 0:
                self.progress.playtime += wdt
                key = str(self.mission_info["number"])
                self.progress.mission_time[key] = self.progress.mission_time.get(key, 0.0) + wdt
            if self.pending_complete and not self.layers:
                self._complete_mission()
            if self.hud and self.interaction and self.interaction.focused and not self.layers:
                self._on_focus(self.interaction.focused)
