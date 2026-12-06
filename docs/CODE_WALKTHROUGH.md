# Code walkthrough

This document follows the code the way the game runs: start-up, the main
loop, one mission, one clue from data file to case file, the three deduction
systems, and then rendering. File links are relative to the project root.

## 1. Big picture

```
main.py ──► GameManager (game/manager.py)
              │  state: "menu" | "playing"
              │  layers: [MainMenu] or [] / [PauseMenu] / [CaseFileLayer, InspectLayer] ...
              │
              ├── mission data   game/missions/m*.py      (pure data: clues, dialogue, objectives, solutions)
              ├── game logic     game/core/*              (window-free, unit-tested)
              ├── 3D world       game/world/*             (levels, props, characters, lights, shader)
              └── 2D interface   game/ui/*                (HUD, menus, inspector, case file, board, deduction)
```

Three rules hold the design together:

1. **Data drives the missions.** A mission is a Python module of plain
   dictionaries and dataclasses. The manager, UI and logic are shared, so
   adding a clue means one `Clue(...)` entry and one placement in a level.
2. **Logic does not need a window.** `game/core/state.py`, `dialogue.py`,
   `objectives.py`, `deduction.py`, `collision.py` and `save_system.py` import
   nothing from Ursina's rendering. This is why `tests/` runs in 0.1 s.
3. **The UI is a stack of layers.** Every full-screen UI (pause, case file,
   inspector, board, dialogue, confirm dialog...) is a `Layer`
   ([widgets.py](../game/ui/widgets.py)). The top layer gets the keyboard.
   Opening or closing a layer re-evaluates the game mode in
   `GameManager._update_mode()`: is the clock running, is the cursor locked, is
   the HUD visible, may the player move, may toasts show.

## 2. Start-up

[main.py](../main.py) puts the project root on `sys.path`, creates the
`Ursina` window (1600x900 by default, `--size`, `--windowed`, `--fps`), sets
`application.asset_folder` so `assets/` resolves from any working directory,
and creates the `GameManager`.

`GameManager.__init__` ([manager.py](../game/manager.py)):
* loads settings and progress (`save_system.load_settings/load_progress`); a
  corrupt or old-version save is reported on the main menu instead of
  crashing;
* creates the `ToastStack` (corner notifications) and starts the music;
* builds the Mission 1 office as a **menu backdrop**, with a slowly panning
  camera (`_menu_camera`), and pushes `MainMenu`.

## 3. Loading a mission

`GameManager.load_mission(n)`:

1. Clears layers, toasts and the previous mission (`_unload_mission` destroys
   the level, NPCs and interactables with `destroy_tree`, see section 9).
2. Stores a **checkpoint** (`progress.snapshot()`) the first time mission `n`
   starts. *Mission Select → Replay* restores from it.
3. Builds the level class named in `INFO["level"]` (`OfficeLevel`,
   `DirectorateLevel`, `ArchiveLevel`). `Level.build()` creates walls, floors,
   props and lights, and fills three dictionaries: `clue_spots`, `stations`
   and `npc_spots`. `Level.finalize()` merges static geometry and marks inert
   entities `ignore=True`.
4. Creates the `Player`, the `CameraRig` and the `InteractionSystem`.
5. For every clue spot it builds the world object
   ([stations.py](../game/world/stations.py) `BUILDERS`) and registers an
   `Interactable` of kind `"clue"`. Stations (phone, terminal, board, review,
   case table) become `"station"` interactables. NPCs get a `Humanoid` body, a
   collision box and a `"Talk to"` interactable. `NPC_CONDITIONS` can hide an
   NPC until a flag is set (Director Hale in Mission 3).
6. Starts the `ObjectiveTracker`, saves, and pushes the `BriefingLayer`.

## 4. One frame of gameplay

* `Player.update` reads `WASD` relative to the camera yaw, accelerates,
  resolves collisions against the level's boxes (`CollisionWorld`, circle vs
  AABB with sliding), and animates the procedural walk cycle
  (`Humanoid.animate`).
* `CameraRig.update` turns mouse movement into yaw/pitch (clamped, and it
  ignores the jump in the first frames after the cursor locks). It follows the
  player with `lerp`, ray-casts back and sideways from the pivot, and pulls the
  camera in before walls (`collision.raycast`), so the over-the-shoulder view
  never clips into geometry. During
  conversations `focus()` frames the speaker instead.
* `InteractionSystem.update` scores every interactable. A candidate must be
  in range, inside a cone around the camera's forward direction
  (`INTERACT_CONE_DEG`), and in line of sight (a ray from the player's chest
  must not hit a wall). The best score, favouring small angles then short
  distance, becomes **focused**. It gets a pulsing highlight tint
  (`set_highlight` on every agency-shader child), a bobbing marker cone, and
  the HUD prompt `[E] VERB  Name`. Uncollected clues show a small pulsing amber
  glint.
* `LightRig.update` animates flickering and sweeping lights.
* `agency_shader.update_camera_input()` sends the camera position to the
  shader once per frame, for specular highlights and fog.
* `GameManager.update` accumulates play time per mission and, when the
  completion flag is set and no screen is open, runs `_complete_mission`.

Keys go to `GameManager.input`. With a layer open the top layer's
`handle_key` decides. Otherwise `E` interacts, `Tab` opens the case file,
`Esc` pauses, `O` toggles objectives, `B` opens the board (M2), and `F1` opens
help.

## 5. A clue from data to case file

1. **Data.** [m2_mole.py](../game/missions/m2_mole.py):
   `Clue("c2_encoder", "RX-9 Card Encoder", "physical", 2, summary, detail,
   prop="device", hidden_detail=..., hidden_side="back")`.
2. **Placement.** [directorate.py](../game/world/levels/directorate.py):
   `"c2_encoder": dict(builder="small", kind="device", pos=(4.45, 0.775,
   -4.15), name="Desk V-14 Drawer", verb="Search")`.
3. **World object.** `stations.small_on_surface` → `props.clue_prop("device")`
   builds the encoder from procedural meshes.
4. **Selection.** Looking at it focuses the interactable: highlight, marker,
   and the prompt `[E] SEARCH  Desk V-14 Drawer`.
5. **Inspection.** `E` → `GameManager.use_clue` → `open_inspect(clue,
   "collect")` pushes an `InspectLayer`
   ([inspect_view.py](../game/ui/inspect_view.py)). It suspends the camera rig
   and re-parents the camera to a private "studio" far below the level, with
   a backdrop sphere and an inspector lamp (an extra point light). It clones
   the prop at a normalised scale, and lets the player rotate (drag/`A D`), tilt
   (`W S`), zoom (wheel) and flip (`F`). Turning the object about 180° reveals
   the hidden side → `on_hidden_found` → "HIDDEN DETAIL" toast and
   `progress.examined_hidden`.
6. **Collection.** `E` → `collect_clue` → `Progress.collect()` refuses
   duplicates and emits `clue_collected` on the event bus. The bus refreshes
   objectives and the HUD counter and autosaves. Small objects are removed from
   the world.
7. **Case file.** `Tab` → `CaseFileLayer` lists the evidence with category
   colours, M1/M2/M3 tags and the hidden-detail state, and can re-open the
   inspector in view mode (`I`).

Statements follow the same path through dialogue: a node with
`"statement": "s2_voss_never"` records it, and `"give": [...]` hands over
testimony clues.

## 6. Dialogue

[core/dialogue.py](../game/core/dialogue.py) `DialogueRunner` walks a node
graph: `lines`, `choices` (with `if` conditions on clues/flags/statements and
`once`), `set` flags, `statement`, `give`, and `next`. NPCs return to a `hub`
node on later visits. [ui/dialogue_view.py](../game/ui/dialogue_view.py) draws
it with a typewriter effect (55 characters/s, skippable), numbered choices
(keys `1`–`9` or click), and greyed-out choices already asked. It frames the
speaker with a three-quarter camera shot.

## 7. The three deduction systems

All three live in [core/deduction.py](../game/core/deduction.py) as pure
functions, with a UI layer each. They escalate in complexity.

| Mission | Mechanic | Logic | UI |
|---|---|---|---|
| M1 | Present evidence against a statement | `check_contradiction(contradictions, statement, clue, solved)` → `solved / already / wrong_clue / no_contradiction` | Case file → Statements → Present ([case_file.py](../game/ui/case_file.py)) |
| M2 | Pin motive, means and opportunity to a suspect | `evaluate_accusation(board_def, board, suspect)` → per-slot verdicts; correct only if it's the culprit **and** every slot is valid | [board_view.py](../game/ui/board_view.py): incomplete cases are blocked, a ConfirmDialog guards the accusation, weak slots turn red |
| M3 | Who / how / why, each backed by evidence | `evaluate_final(questions, answers)` → `ok / wrong_answer / weak_evidence / missing` per question | [deduction_view.py](../game/ui/deduction_view.py) plus the `ReviewLayer`, which cross-references old clues (`revisit` mode in the inspector) |

A wrong call counts in `Progress.add_mistake()`, per mission for the debrief
and in total for the ending rating. It never ends the game: the player gets
specific feedback and tries again.

## 8. Rendering

**Shader.** [agency_shader.py](../game/world/agency_shader.py) is a custom
GLSL 1.50 program. Ursina's stock lit shader reads only one directional light,
so this one reads up to 8 Panda3D lights (`MAX_SCENE_LIGHTS`) per fragment:
* directional: Lambert diffuse, Blinn-Phong specular, PCF shadow map;
* point: diffuse and specular with smooth distance attenuation;
* spot: the same, plus a cone with soft edge (`spotCosCutoff`, exponent);
* ambient term, emission (screens and lamps glow, modulated by their texture),
  and per-level linear distance fog (start, end, colour and strength);
* per-entity material uniforms: `specular_strength`, `shininess`, `emission`,
  `highlight_color` (selection tint).

**Lights.** [lighting.py](../game/world/lighting.py) `LightRig` wraps
Panda3D's `AmbientLight`, `DirectionalLight` (shadow-casting, fitted to the
level bounds), `PointLight` and `Spotlight`, and enforces the light budget.
`flicker()` and `sweep()` animate intensity and direction each frame. Each
level uses one ambient, one directional and 4–6 point or spot lights, keeping
one slot for the inspector lamp.

**Geometry.** [geometry.py](../game/world/geometry.py) builds meshes in code:
boxes with per-face UVs (`fit=True` maps a whole texture to a face, used for
paper and screens), rounded boxes, cylinders, cones and ellipsoids.
[level_base.py](../game/world/level_base.py) builds walls with door and window
gaps, skirting, floors and ceilings. `finalize()` merges all static geometry
(Panda3D `flattenStrong`), so hundreds of entities become a few GPU batches.

**Textures.** [materials.py](../game/world/materials.py) generates every
texture at start-up with NumPy and Pillow, from value noise and simple
drawing: carpet, concrete, marble, wood grain, brushed metal, cork, ceiling
tiles, documents with typed lines, terminal screens with charts, and a night
skyline with lit windows. No texture files ship with the game.

**Characters.** [characters.py](../game/world/characters.py) assembles a
humanoid from procedural primitives in a joint hierarchy (hips → spine → neck →
head, shoulders → elbows → hands, hips → knees → feet). `animate()` drives a
walk cycle and breathing idle by rotating the joints. This is hierarchical
transformation in action. After construction the parts of each joint are baked into one mesh per joint
(`bake_parts`), so a character costs a handful of draw calls.

**Models.** Kenney furniture (OBJ) loads through
[assets.py](../game/world/assets.py) with a procedural fallback if a file is
missing. Kenney models face −Z at rotation 0.

## 9. Performance notes (Intel UHD 620 target)

Measured problems and their fixes:
* **Per-entity shader inputs.** `shader.continuous_input` called
  `set_shader_input` on every entity every frame (about 330 calls). The camera
  position is now set once on the scene root and inherited. 32 → 46 fps.
* **Ursina's entity loop.** Ursina visits every entity every frame. Inert
  entities (walls, props, UI text) get `ignore=True` via `level_base.quiet()`
  and the UI helpers.
* **Leaked entities.** Ursina 8.3's `destroy()` does not destroy children, so
  closed menus left 229 live entities behind. `core/util.destroy_tree()`
  removes subtrees children-first: 411 → 147 entities, about 50 fps.
* **Text rebuilds.** Changing `Text.color` or `text` regenerates geometry. The
  HUD caches its prompt, and NPC name tags toggle `visible` instead of fading.

Result: 50–60 fps in all three levels at 1280x720 on mains power. On battery,
Windows throttles the CPU to about 1.6 GHz and the frame rate halves.

## 10. Saving

[save_system.py](../game/save_system.py) writes JSON atomically (temporary
file, then rename) with a version number. Loading validates the shape.
Unknown keys are ignored, and settings are clamped (`Settings.from_dict`). A
corrupt file is reported on the main menu rather than raising. The game
autosaves on every collected clue, solved deduction and mission completion,
and on *Save & Main Menu*. The event bus drives most of this:
`clue_collected`, `statement_recorded` and `flag_set` refresh the objectives
and HUD, and a completed objective triggers a toast and a save.

## 11. Extending the game

* **New clue:** add a `Clue` to the mission module, place it in the level's
  `clue_spots` (or `give` it in dialogue), and reference it from objectives,
  the board or the final deduction. Run `python -m unittest discover tests`:
  [test_mission_data.py](../tests/test_mission_data.py) fails if anything is
  unplaced or misspelled.
* **New NPC:** add an entry to `NPCS` (outfit and dialogue tree) and a spot in
  `npc_spots`.
* **New mission:** add `m4_*.py`, register it in
  [missions/\_\_init\_\_.py](../game/missions/__init__.py), and write a level
  class in `game/world/levels/`.
