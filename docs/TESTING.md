# Concepts, testing and known limitations

## 1. Computer Graphics concepts demonstrated

| Concept | Where you see it in the game | Where it is in the code |
|---|---|---|
| **Modelling transformations** (translate, rotate, scale) | Every prop is placed with a position and a yaw. Clue props are scaled to fit the inspector. | `props.py`, `stations.py`, `inspect_view.py` (normalised `holder.scale = 0.2 / size`) |
| **Hierarchical transformations / scene graph** | Characters are jointed: hips → spine → head, shoulder → elbow → hand. Rotating a parent joint carries its children. | `world/characters.py` (`Humanoid`, `animate`) |
| **Coordinate frames / re-parenting** | The inspector moves the camera into a private studio below the level and returns it afterwards. NPC name tags are billboards that always face the camera. | `inspect_view.py` (`STUDIO_POS`, camera re-parenting), `npc.py` |
| **Viewing and projection** | Perspective camera: 68° FOV in play, 50° in the inspector. Near-plane tuning. Third-person orbit (yaw/pitch on a pivot) and zoom. | `core/camera_rig.py`, `inspect_view.py` |
| **Camera control** | Mouse orbit, wheel zoom, arrow-key orbit, collision pull-in, cinematic framing in conversations, the final arrest shot, the drifting menu camera. | `camera_rig.py` (`focus`, raycasts), `manager.py` (`_open_dialogue`, `_ending_sequence`, `_menu_camera`) |
| **Ambient light** | Every level's base light level and tint (cold blue at night, warmer in the morning). | `lighting.py` `ambient()`, levels |
| **Directional light + shadow mapping** | Moonlight / morning sun with shadows under desks and characters (3×3 PCF soft edges). | `lighting.py` `directional()`, `agency_shader.py` `sample_shadow` |
| **Point lights** | Room lights with distance attenuation. The inspector lamp. A flickering light in the field office and the vault. | `lighting.py` `point()`, `flicker()` |
| **Spot lights** | Cones over the reception desk, evidence board, case table, locker K and the Director's carrel. Soft cone edge. | `lighting.py` `spot()`, shader `spotCosCutoff` |
| **Shading model** | Per-fragment Lambert diffuse plus Blinn-Phong specular, with per-material shininess. Desks and lockers show highlights. | `agency_shader.py` (GLSL 1.50 vertex and fragment shader) |
| **Emission, fog** | Screens, signs and lamp bulbs glow. Each level has linear distance fog for depth. | `agency_shader.py` (`emission * tex.rgb`, `fog_*`), `set_atmosphere` |
| **Texture mapping** | Every surface is textured. Documents and screens use per-face UVs fitted to the face. | `geometry.py` (`box_mesh(..., fit=True)`) |
| **Procedural textures** | Carpet, concrete, marble, wood grain, metal, cork, documents, terminal screens and the city skyline, all generated with NumPy value noise and drawing. | `materials.py` |
| **Procedural geometry** | Walls with door and window openings, rounded boxes, cylinders, cones, the evidence props, the characters. | `geometry.py`, `level_base.py`, `props.py` |
| **Model loading** | Kenney OBJ furniture with a procedural fallback if a file is missing. | `assets.py`, `props._kenney` |
| **Animation** | Walk and idle cycles. NPCs turn to face you. Flickering and sweeping lights. Bobbing selection marker. Pulsing clue glint and highlight. Toast slide-in (`out_expo`). Typewriter text. Smooth camera blends. | `characters.py`, `npc.py`, `lighting.py`, `interaction.py`, `widgets.py`, `dialogue_view.py`, `camera_rig.py` |
| **Object selection (picking)** | Look at an object: it is chosen by view cone plus line-of-sight ray, then highlighted. | `interaction.py` `_score`, `collision.raycast` |
| **Highlight / inspect / collect** | Shader highlight uniform, the 3D inspector (rotate, tilt, zoom, flip to the hidden side), collection into the case file. | `interaction.set_highlight`, `inspect_view.py`, `manager.collect_clue` |
| **Collision detection** | Player circle vs. box colliders with sliding. Ray vs. box slab test for camera and line of sight. | `core/collision.py` |
| **Rendering performance** | Static geometry batched with `flattenStrong`. Characters baked per joint. Inert entities skipped by the update loop. One shader input per frame. | `level_base.finalize`, `characters.py`, `level_base.quiet`, `agency_shader.update_camera_input` |

## 2. HCI concepts demonstrated

| Principle | Implementation |
|---|---|
| **Visibility of system status / feedback** | Objectives with `[x]`/`[ ]` and counters (`3/5`). Case-file counter. `[E] VERB Name` prompt, which says `LOCKED` when unavailable. Toasts for new evidence, statements, objectives and hidden details. Sounds for every action. Pulsing highlight and amber glint on uncollected clues. Board and deduction verdicts coloured green or red per slot. |
| **Match with the real world** | Case file, cork evidence board, case table, review terminal, documents that look like documents. Category colours for document, physical, digital and testimony. |
| **User control and freedom** | `Esc` closes any screen and pauses gameplay. Cancel on every confirmation. Evidence can be removed from a board slot (`x`). Replay any started mission from its checkpoint. Save & Main Menu. |
| **Consistency and standards** | One panel/button style and one `Layer` behaviour for every screen. Hotkey hints printed on buttons (`ENTER`, `ESC`, `TAB`). `E` always means interact, `Esc` always means back. |
| **Error prevention** | A clue cannot be collected twice. Accusations and the final deduction need complete answers before they can be submitted. Confirmation dialogs for accusing, submitting, New Game over a save, Restart, Save & Main Menu, and Quit. Locked missions cannot be replayed. |
| **Help users recover from errors** | Wrong evidence, accusations and deductions are rejected with *specific* feedback, never a dead end. Examples: "Right instinct, weak case: OPPORTUNITY doesn't hold up", or "Elena Voss was in Vienna...". |
| **Recognition rather than recall** | Statements are recorded verbatim. Dialogue choices already asked are dimmed. Review items are tagged `REVIEWED`. Objectives always state the next step and name the key (`[TAB] Case File, then Present`). |
| **Flexibility and efficiency** | Mouse or keyboard everywhere: number keys for dialogue choices, arrow keys to orbit, `A D W S` to rotate evidence. Shortcuts `Tab`, `B`, `O`, `F1`. Skippable typewriter. |
| **Aesthetic and minimalist design** | The HUD hides while a screen or conversation is open. Key hints can be turned off. Corner notifications wait while a full screen is open instead of covering it. |
| **Help and documentation** | Mission briefings, the `F1` help screen, key hints, and the briefing note "Objectives appear top-left...". |
| **Navigation** | Main menu → Continue / New / Mission Select / Settings / Help / Quit. Pause menu → Resume / Case File / Settings / Help / Restart / Save & Main Menu / Quit. Debrief → next mission or menu. |
| **Readability** | Python-side text wrapping. A text-scale setting (0.8–1.4). A dark backdrop behind objectives. Toasts limited to two lines and four at a time. High-contrast palette. |
| **Pause / resume** | Pausing stops the game clock, the player, the camera and the mission timer. Resume returns exactly where you were. |
| **Accessibility / personalisation** | Mouse sensitivity, invert-Y, master and music volume, shadows on/off (performance), fullscreen, text scale, key hints. All saved. |

## 3. Testing checklist

**How to run:** `python -m unittest discover tests` and
`python tools/autoplay.py <script>`. Autoplay drives the real game: it opens
screens with the same keys a player uses, calls the same handlers that buttons
call, asserts on game state and saves screenshots.

**Last full run:** 2026-12-06, Windows 10, Python 3.14.3, Ursina 8.3.0, Intel UHD 620, 1280x720, on mains power.

### 3.1 Automated

| # | Test | How | Result |
|---|---|---|---|
| A1 | Core logic: collision, conditions, dialogue flow, objectives, contradictions, board, final deduction | `tests/test_core.py` (16 tests) | PASS |
| A2 | Saves: round-trip, corrupt file reported, wrong version rejected, settings clamped | `tests/test_core.py` | PASS |
| A3 | Mission data integrity: every referenced clue, statement, node, objective, NPC and station exists. Every clue is placed or given. The culprit is provable with M2 evidence. One correct option per final question. | `tests/test_mission_data.py` (9 tests) | PASS |
| A4 | Smoke: menu → briefing → gameplay → dialogue → inspect → case file → pause | `autoplay.py smoke` | PASS, 56.7 fps |
| A5 | Full game in one session, M1 → debrief → M2 → debrief → M3 → ending | `autoplay.py full` | **59/59 PASS**, 55.4 fps (M2), 55.9 fps (M3) |
| A6 | Menu flows: save & quit to menu, continue, replay from checkpoint, locked mission refused | `autoplay.py flows` | 5/5 PASS |
| A7 | Per-mission scripts | `autoplay.py m1`, `m2`, `m3` | PASS |

What A5 covers, step by step:
* **M1:** three interviews record statements. All clues are collected,
  including two hidden sides found by flipping. The sticky note disappears
  from the world. **A duplicate collection is refused.** **Wrong evidence is
  rejected** and counted. Three contradictions are exposed. Alibis are
  checked. **A weak confrontation does not end the case**; the encoder cable
  unlocks the confession. The phone report shows the debrief and saves.
* **M2:** the three suspects are questioned and ten clues collected, including
  the encoder's hidden serial. Evidence-gated follow-up questions unlock.
  **An incomplete accusation is blocked before the confirmation dialog.** A
  wrong suspect is rejected after confirmation. The correct board names the
  mole. **The interrogation fails without the courier slip** and succeeds with
  it. The terminal report shows the debrief.
* **M3:** **Hale is absent at the start.** Haddad and Calder are interviewed
  and seven archive clues collected. Two M1/M2 clues are cross-referenced. The
  final deduction rejects a **wrong suspect**, then flags **weak evidence**,
  then accepts the right chain. **Calder's "case is ready" brings Hale in.**
  The confrontation records his lie, plays the arrest shot and shows the
  ending screen. Mission 3 is saved as complete.

### 3.2 Visual checks (screenshots reviewed by eye)

| # | Check | Result |
|---|---|---|
| V1 | Each level renders from 6+ viewpoints: furniture faces the right way, no floating or buried props, lights where expected | PASS after fixes. Kenney models face −Z, and three levels were corrected. |
| V2 | Screens: menu, briefing, HUD, dialogue, inspector, case file, board, review, deduction, confirm, pause, debrief, ending | PASS. Toasts no longer cover screens and fit their panels. Arrow glyphs the fonts lack were replaced. |
| V3 | Hidden-side reveal, highlight, glint, name tags | PASS |
| V4 | Camera on spawn (no lock-time jump), conversation framing, arrest shot | PASS after the mouse-settle fix |

### 3.3 Manual checks still to do by a person

Autoplay cannot judge feel or sound, so these are **not yet verified**:
* mouse-look feel and default sensitivity; WASD movement against walls in
  every room;
* music and UI sound levels by ear (`assets/audio`), and the volume sliders;
* the fullscreen toggle and the `--size` flag at non-16:9 aspect ratios;
* the text-scale setting at 0.8 and 1.4 on every screen;
* a first-time player finishing each mission from the objectives alone
  (usability test);
* behaviour on another GPU or operating system.

## 4. Known limitations

* **Characters are procedural**, built from rounded primitives. They have no
  facial animation or lip sync. The CC0 Quaternius character pack could not be
  downloaded (host quota), see `assets/LICENSES.md`.
* **NPCs do not walk around.** They idle, breathe, turn to face the player and
  appear or disappear by story condition. There is no pathfinding.
* **One save slot**, with autosave. Replay restores a mission's start
  checkpoint.
* **UI layout targets 16:9.** Other aspect ratios work but have not been
  checked.
* **Performance depends on power mode.** 55–60 fps on an Intel UHD 620 on mains
  power; on battery (about 1.6 GHz) the frame rate roughly halves. Turning off
  Shadows in Settings helps.
* **Offscreen test mode** (`PHANTOM_WINDOW=offscreen`) is for logic and 3D
  checks only. Ursina scales the 2D UI incorrectly without a real window, so
  take UI screenshots onscreen.
* If Windows is locked or the display sleeps during an onscreen autoplay run,
  screenshots come out black. The game logic still runs.
* **English only.** Keyboard and mouse only, no gamepad.
* Some Kenney bookcases look dark inside because their back panel faces away
  from the room lights.
