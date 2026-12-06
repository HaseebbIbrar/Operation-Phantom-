# OPERATION: PHANTOM — Pre-production Plan

Status: **awaiting approval**. Nothing has been implemented yet. This file is the only one created so far.

---

## 0. Environment assessment (measured 2026-12-06)

| Item | Finding | Implication |
|---|---|---|
| Workspace `H:\claude` | Contains only unrelated SwooScale recruitment work (scripts, PHP uploads, reports). No game code, no 3D assets. Not a git repo. | The game gets its own self-contained folder `H:\claude\operation-phantom\` so nothing else is touched. Recommend `git init` inside it for safe iteration. |
| Python | 3.14.3 (64-bit, `python` / `py` both resolve to it) | Very new Python; anything we add must be verified on 3.14. |
| Ursina | 8.3.0 installed | Current major version. |
| Panda3D | 1.10.16, plus `panda3d-gltf` 1.3.0 and `panda3d-simplepbr` 0.13.1 | glTF/GLB model loading is available without extra installs. |
| Other libs | numpy 2.5.4, pillow 13.0.0, screeninfo, pyperclip | Pillow lets us generate textures procedurally. No other dependencies are needed. |
| GPU | Intel UHD Graphics 620, OpenGL 4.6, GLSL 4.60 | Integrated GPU, so performance is the main graphics risk. |
| CPU / RAM | i5-8365U, 15.8 GB | Adequate. |
| VS Code | Installed (`code` on PATH) | — |

**Smoke tests I ran (scratch files only, nothing added to the workspace):**
- An Ursina window opens. Directional, ambient, point and spot lights all construct. `lit_with_shadows_shader` compiles. Text renders.
- Steady-state FPS at 1280×720 with a 250-object test scene: **unlit 60 fps (vsync cap), shadow-mapped 50 fps, shadows with static meshes combined 60 fps.**
  - Conclusion: the target hardware can run real-time shadows if static geometry is merged into a few meshes per room. This becomes a firm rule of the architecture.

---

## 1. Proposed folder structure

```
operation-phantom/
├── main.py                     # entry point:  python main.py
├── requirements.txt            # ursina==8.3.0 (pins the verified version)
├── README.md                   # install, launch, controls, mission guide
├── PLAN.md                     # this file
├── game/
│   ├── __init__.py
│   ├── config.py               # paths (pathlib, Windows-safe), palette, key bindings, constants
│   ├── game_manager.py         # central state machine + mission loading/unloading
│   ├── settings.py             # user settings model (load/save JSON)
│   ├── save_system.py          # progress save/load, versioned JSON
│   ├── core/
│   │   ├── player.py           # third-person controller, collision, procedural walk cycle
│   │   ├── camera_rig.py       # orbit/follow camera: rotate, zoom, wall-collision, cutscene moves
│   │   ├── interaction.py      # Interactable base, focus selection, outline/pulse highlight, prompts
│   │   ├── evidence.py         # Clue dataclass, Inventory (dedupe), statement log
│   │   ├── dialogue.py         # data-driven dialogue graph, conditions on clues/flags
│   │   ├── objectives.py       # objective tracker with completion events
│   │   ├── deduction.py        # contradiction checks + evidence-board validation (pure logic)
│   │   └── events.py           # tiny pub/sub event bus decoupling systems from UI
│   ├── world/
│   │   ├── materials.py        # procedural textures (Pillow): carpet, concrete, wood, metal, screens
│   │   ├── props.py            # prop factory: desk, chair, monitor, server rack, shelf, door, lamp…
│   │   ├── characters.py       # NPC class: body, idle/talk/turn-to-player animations
│   │   ├── lighting.py         # per-mission lighting presets (ambient + directional + spots)
│   │   ├── level_base.py       # room builder: walls/floors/colliders, static-mesh combining
│   │   └── levels/
│   │       ├── office.py       # Mission 1 — Veyra Systems, 14th floor, night
│   │       ├── directorate.py  # Mission 2 — Sentinel Directorate operations wing
│   │       └── archive.py      # Mission 3 — Archive Nine restricted facility
│   ├── missions/
│   │   ├── mission_base.py     # Mission class: loads level + data, wires objectives & completion
│   │   ├── m1_leak.py          # mission data: clues, NPCs, dialogue, objectives, deduction
│   │   ├── m2_mole.py
│   │   └── m3_phantom.py
│   └── ui/
│       ├── theme.py            # one source of truth for colours, fonts, sizes, panel style
│       ├── widgets.py          # Panel, Button, ConfirmDialog, Toast, Tooltip
│       ├── hud.py              # objective tracker, interaction prompt, clue counter, toasts
│       ├── main_menu.py        # New / Continue / Settings / Controls / Quit
│       ├── briefing.py         # mission briefing & debrief screens (typewriter text)
│       ├── pause_menu.py       # Resume / Save / Settings / Controls / Main menu (confirm)
│       ├── settings_menu.py
│       ├── case_file.py        # inventory + statements tabs; "present contradiction"
│       ├── inspect_view.py     # 3D evidence inspection: rotate/zoom object + description
│       ├── dialogue_view.py
│       ├── evidence_board.py   # cork board with cards, string lines, suspect slots
│       └── ending.py           # final revelation, credits, investigation stats
├── assets/
│   ├── models/  textures/  fonts/  audio/
│   └── LICENSES.md             # source + licence for every third-party file
├── tests/
│   ├── test_inventory.py       # stdlib unittest, no window needed
│   ├── test_dialogue.py
│   ├── test_deduction.py
│   ├── test_save.py
│   └── test_mission_data.py    # every clue/NPC/objective id referenced actually exists
├── tools/
│   └── autoplay.py             # scripted playthrough that drives the real game and screenshots it
├── docs/
│   ├── CODE_WALKTHROUGH.md
│   ├── TESTING.md              # checklist + results + known limitations
│   └── screenshots/
└── saves/                      # created at runtime (progress.json, settings.json)
```

Why this shape: the **systems** (`core/`) know nothing about specific missions; **missions** are data plus a level builder; **UI** subscribes to events. Adding or changing a mission never touches the player, camera or dialogue code. That gives you reusable systems rather than three hardcoded missions.

---

## 2. Technical architecture

### 2.1 Game state machine (`game_manager.py`)
```
MAIN_MENU → BRIEFING → PLAYING ⇄ {DIALOGUE, INSPECT, CASE_FILE, EVIDENCE_BOARD, PAUSED}
                                 → DEBRIEF → (next mission BRIEFING | ENDING)
```
- Each state decides: is the player able to move, is the mouse locked for camera orbit, is the world time-scaled to 0, and which UI is visible. This prevents the classic bugs where the camera spins while a menu is open, or the player walks during a dialogue.
- `Esc` always means "back one level / pause". It never quits silently.

### 2.2 Event bus (`events.py`)
Systems publish `clue_collected`, `statement_recorded`, `objective_completed`, `flag_set`, `mission_completed`. The HUD, objectives, toasts and the save system subscribe. This keeps modules loosely coupled and easy to explain in the walkthrough.

### 2.3 Player and camera
- **Player:** WASD relative to camera yaw, Shift to walk faster, smooth acceleration, and box-cast collision against level colliders. The character model rotates smoothly to face the movement direction.
- **Walk animation:** procedural. Limbs swing via sinusoidal rotation tied to speed, with head bob and an idle breathing scale. This visibly demonstrates rotation, translation and scale.
- **Camera rig:** a pivot entity follows the player with damping. The camera is a child of the pivot.
  - Mouse orbits the camera (yaw/pitch with clamped pitch).
  - Scroll wheel zooms between a min and max distance, smoothly.
  - A raycast from the player to the camera pulls the camera in front of walls so it never clips.
  - Short scripted camera moves frame NPCs when a dialogue starts.

### 2.4 Interaction
- An `Interactable` base class (subclasses: `ClueObject`, `NPC`, `Door`, `Terminal`, `BoardStation`).
- Each frame, the selector picks the best target. The rule is "within range AND within a view cone, nearest to screen centre", which is more reliable than a pure mouse raycast in third person.
- **Highlight:** the focused object pulses an accent rim/emissive tint and shows a world-space marker. A screen prompt appears: `[E] Examine Access Log`.
- **Collection:** a pickup animation (lift, spin, scale down into the HUD) followed by a toast `Clue added: Badge Access Log`.
  - Collected clues cannot be collected twice. A second interaction re-opens the inspection with the text "Already in case file". This is the duplicate-prevention requirement.

### 2.5 Evidence and inspection
- A `Clue` holds an id, title, category (document / physical / digital / testimony), description, examination notes, model or prop builder, the mission it belongs to, and `reveals` (flags or new dialogue options).
- The **inspect view** renders the object in a separate overlay region. The mouse drag rotates the object and scroll zooms it. Some clues have a hidden detail that appears only when the object is rotated to a certain side (for example, the serial number on the back of the badge encoder). This makes the transformations interactive, not just decorative.

### 2.6 Dialogue
- Dialogue is a data-driven graph: nodes have speaker, text and choices.
- Choices can require or set flags and clues, for example `requires: ["clue.badge_log"]`.
- Key lines are tagged as **statements** and get recorded in the Case File, so they can later be compared against evidence.
- The view shows a portrait plate, name, and typewriter text (click or Space to complete). Choices are numbered (1–4) for keyboard play. Previously chosen options are greyed out.

### 2.7 Deduction systems (escalating across missions)
| Mission | Mechanic | How it works |
|---|---|---|
| M1 | **Contradictions** | In the Case File, select a recorded statement and a clue, then press *Present*. A correct pair unlocks progress. A wrong pair gives specific, non-punishing feedback. |
| M2 | **Evidence board** | A cork board with three suspect columns and Motive / Means / Opportunity slots. Click a clue card, then a slot; red string lines are drawn. *Name the mole* is enabled only when slots are filled, then a confirmation dialog appears. Validation tells you *which slot is unsupported* without giving away the answer. |
| M3 | **Final deduction** | A cross-mission board including clues carried over from M1 and M2. Three questions: *Who is PHANTOM?*, *How did the data leave?*, *What was the operation really for?* Each answer needs supporting evidence. Confirm before submitting. |

All deduction logic is pure Python in `core/deduction.py`, so it is unit-testable without opening a window.

### 2.8 Lighting and rendering
- **Ambient:** low, cool navy ambient per mission.
- **Directional:** the shadow-casting "moonlight through windows" in M1, and the facility key light in M2 and M3.
- **Spotlights:** desk lamps, a server-room security light, an interrogation-room spot and a sweeping security-camera spot in M3.
  - Spots are animated: flicker, and a slow sweep in M3.
- **Emissive surfaces** for monitors, exit signs and keycard readers.
- Optional, toggleable in settings: light fog for depth, and a subtle vignette overlay.
- Performance rules:
  - Static props are combined into one mesh per room.
  - Only one shadow-casting light.
  - A Quality setting (Low: no shadows, High: shadows on).

### 2.9 Save system
- `saves/progress.json` stores: unlocked missions, current mission, collected clues, flags, recorded statements, board state, playtime and a schema version.
- Autosave happens on mission completion and on each clue pickup. Manual save is in the pause menu. *Continue* appears in the main menu only when a save exists.
- A corrupt or old save is detected. The player is offered "Start new game?" instead of the game crashing.
- `saves/settings.json` is kept separately, so resetting progress keeps the player's settings.

### 2.10 Asset loading with graceful fallback
`assets.load_model("desk")` tries the GLB file first. If it is missing or fails to load, it falls back to the procedural prop builder and logs one warning. **The game is fully playable even if `assets/models/` is empty.** This guarantees the brief's "handle missing assets gracefully" requirement and removes a delivery risk.

---

## 3. Story and implementation plan for all three missions

**Premise.** You are Agent **WREN** of the fictional **Sentinel Directorate**. Your handler, **Director Adrian Hale**, assigns you to investigate a leak of **Project LANTERN**, an encryption system built by the fictional contractor **Veyra Systems**. All organisations, people and technology are invented. There are no real-world hacking or surveillance methods; "access logs" and "badge clones" are narrative props only.

### MISSION 1 — THE LEAK (Veyra Systems office, 14th floor, night)
- **Layout:** lobby/reception, an open-plan office with 6 desks, a server room, a manager's glass office and a print room. It is compact: roughly 30 × 20 m.
- **Characters:**
  - **Dana Cole** — night systems administrator, nervous.
  - **Marcus Reed** — LANTERN project manager, defensive.
  - **Priya Shah** — night QA analyst, helpful but evasive about one thing.
- **Clues (8):**

| # | Clue | What it tells you |
|---|---|---|
| 1 | Badge access log terminal | Reed's badge opened the server room at 23:42. |
| 2 | Café receipt in Reed's coat | Bought across town at 23:38. Reed could not be in the building at 23:42. |
| 3 | Print-room log | The LANTERN spec was printed at 23:47 from workstation 12, which is Priya's. |
| 4 | Break-room vending timestamp | Priya was in the break room at 23:46. |
| 5 | Camera 3 maintenance tag | Camera 3 was offline 23:30–00:10. The tag has no ticket number. |
| 6 | Sticky note | "Thursday — locker K". |
| 7 | Shredded envelope | A fragment of Sentinel Directorate letterhead, to be reassembled in the inspect view. |
| 8 | Badge-encoder cable | Found behind the server rack. |

- **Contradictions to present (3):**
  1. Reed's statement "I left at 23:15" seems contradicted by the badge log, but is actually *confirmed* by the receipt. This means his badge was cloned.
  2. Dana says "Camera 3 outage was scheduled maintenance". The tag without a ticket number contradicts this.
  3. Priya says "I never printed anything tonight". The vending timestamp shows she was elsewhere, so her workstation was used remotely.
- **Resolution:** Dana confesses she was pressured to disable the camera by a caller using Directorate authorisation code "PHANTOM". The letterhead confirms the order came from *inside the Directorate*.
- **Debrief:** Mission 2 unlocks. Clues 5, 6 and 7 carry forward.

### MISSION 2 — THE MOLE (Sentinel Directorate operations wing)
- **Layout:** a secure corridor with keycard doors, an analyst bullpen, an archive room, an interrogation room and a briefing room containing the **evidence board station**.
- **Suspects:**
  - **Elena Voss** — cryptanalyst on the LANTERN liaison team.
  - **Tom Brandt** — field officer with recent unexplained travel.
  - **Samuel Okafor** — records and access-control lead.
- **Clues (9):**

| Clue | Detail |
|---|---|
| Visitor logbook | — |
| Badge-encoder device in Voss's desk drawer | Serial number visible only on the back in inspect mode. |
| Procurement record | That serial was bought on Brandt's expense account. |
| Brandt's travel file | He was in the Veyra Systems district on Thursday. |
| Locker K key tag | Ties to the M1 sticky note. |
| Okafor's access-change ledger | He granted Voss's desk to temporary maintenance on the night of the plant. |
| Encrypted courier slip | Signed "PHANTOM". |
| Voss's alibi email | — |
| Interrogation recording | — |

- **Twist:** the evidence is staged to frame Voss. The board, filled correctly, shows Brandt had motive (debt), means (bought the encoder) and opportunity (travel plus the locker). Voss's apparent evidence is undercut by Okafor's ledger.
- **Resolution:** you name Brandt. He admits being the courier, but claims PHANTOM's orders came with an authorisation format that *only the Director's office can issue*.
- **Debrief:** Mission 3 unlocks.

### MISSION 3 — PHANTOM IDENTITY (Archive Nine, restricted facility)
- **Layout:** a security checkpoint, a records vault with motion-sweep security spotlights (atmosphere only, not a stealth mechanic), a server gallery, locker bank K and a final confrontation room.
- **Characters:**
  - **Deputy Director Iris Calder** — suspicious of you at first.
  - **Archivist Noor Haddad** — helpful.
  - **Director Hale** — arrives for the finale.
- **New clues (6):**

| Clue | Detail |
|---|---|
| Locker K contents | A LANTERN printout with buyer handoff notes. |
| Authorisation key registry | The "PHANTOM" code was issued from the Director's terminal. |
| Hale's original assignment memo | It instructs you to "close the case at the first credible suspect". |
| Calder's audit request | It was denied by Hale two weeks earlier. |
| Offshore buyer correspondence | — |
| The stationery batch number | It matches the M1 envelope. |

- **Revisit:** the Case File shows all prior-mission clues. An archive terminal lets you "re-examine" M1 and M2 evidence with new context; new notes appear on old clues.
- **Final deduction:**

| Question | Answer |
|---|---|
| Who is PHANTOM? | **Hale.** |
| How did data leave? | The cloned badge, then the printed spec, then the Locker K courier. |
| Real purpose? | Hale sold LANTERN to a private buyer. He assigned *you* expecting a quick scapegoat (Voss), so the investigation itself was the cover story. |

- **Ending:**
  - A short scripted scene: the camera dolly-orbits the confrontation room and spotlights converge on Hale.
  - Then a mission-complete screen with stats: clues found X/23, contradictions, board accuracy, time.
  - Then credits. Wrong final answers give feedback and allow retry, so there is no dead end.

**Total content:** 3 levels, 9 named NPCs, about 23 clues, about 60 dialogue nodes and 3 deduction screens. That is ambitious but bounded, because it is all data on top of shared systems.

---

## 4. Controls (planned)
| Action | Key |
|---|---|
| Move | `W A S D` |
| Move faster | `Shift` |
| Orbit camera | Mouse movement (cursor locked during play) |
| Zoom | Mouse wheel |
| Interact / examine / talk | `E` |
| Case file (inventory and statements) | `Tab` |
| Evidence board (when unlocked) | `B` |
| Objectives detail | `O` |
| Pause / back | `Esc` |
| Controls help overlay | `F1` |
| Advance dialogue / choose | `Space` or click / `1–4` |

---

## 5. Dependencies and assets

**Python dependencies:** `ursina==8.3.0` only. It pulls in Panda3D, Pillow, screeninfo and pyperclip, all already installed. Everything else is the standard library: `json`, `pathlib`, `dataclasses`, `unittest`.

**Assets — two options. This needs your decision:**

| | Option A: procedural only | Option B (recommended): CC0 asset packs + procedural fallback |
|---|---|---|
| Furniture and props | Built from combined primitives plus generated textures (wood grain, carpet, brushed metal, glowing screens). Looks clean and stylised. | CC0 low-poly furniture/office kits (e.g. Kenney "Furniture Kit"), GLB. |
| Characters | Segmented procedural humanoids (stylised "mannequin agents") with procedural animation. | CC0 animated characters (e.g. Quaternius or Kenney character packs) if their glTF animations play correctly in Panda3D on Python 3.14. Otherwise we keep the procedural characters. |
| Audio | None or synthesised beeps. | CC0 UI/ambience sounds (e.g. Kenney "Interface Sounds"). |
| Font | Ursina default. | An OFL-licensed font (e.g. Inter or Rajdhani) for the agency UI. |
| Risk | Zero licence risk; less realistic. | Requires downloads. Every file is licence-checked and recorded in `assets/LICENSES.md`. |

Under Option B, **before downloading anything I will list each exact file, its source URL and its size, and ask you first.** The candidate pack names above are not yet verified. I'll confirm the availability and licence of each one at that point. In both options the game stays playable with zero external assets, thanks to the fallback loader in §2.10.

---

## 6. Staged implementation plan

Each stage ends with the game **run and actually played**. I'll test with the scripted autoplay harness plus screenshots, and by driving the real window, then fix issues before moving on.

| Stage | Deliverable | Exit test |
|---|---|---|
| **0. Scaffold + risk spikes** | Folder structure, `main.py`, config, `requirements.txt`, `git init`. Spikes (§7): spotlights under the lit shader, glTF animated character, camera wall collision. | Window launches from `python main.py`. Each spike has a yes/no result recorded. |
| **1. Movement core** | State machine, player controller with walk animation, camera rig (orbit, zoom, collision), a greybox test room with lighting. | Walk around; camera never clips through walls; zoom limits hold; 50+ fps. |
| **2. Interaction + evidence** | Interactable base, highlight and prompt, clue pickup animation, inventory with dedupe, inspect view, toasts, objective HUD. | Collect clues; duplicate pickup is blocked; inspect rotation and zoom work. |
| **3. Dialogue** | Dialogue engine, dialogue view, statement recording, conditional choices. | Conditions unlock choices; statements appear in the Case File. |
| **4. UI shell + save** | Main menu, briefing/debrief, pause (with time freeze), settings (sensitivity, invert Y, volume, quality, fullscreen, text size), confirmation dialogs, save/continue. | Pause really freezes the world; settings persist across restarts; a corrupt save is handled. |
| **5. Mission 1 complete** | Office level, 3 NPCs, 8 clues, contradiction mechanic, debrief, unlock. | Full M1 playthrough from a new game reaches the M2 briefing. |
| **6. Mission 2 complete** | Directorate level, 3 suspects, evidence board UI and validation. | Full M2 playthrough. A wrong accusation gives feedback and allows retry. |
| **7. Mission 3 complete** | Archive level, carried-over evidence, re-examination, final deduction, scripted ending, credits, stats. | Full new-game playthrough of M1 → M3 → ending. Continue from each saved point works. |
| **8. Polish** | Lighting presets per mission, materials, (Option B) assets swapped in, audio, UI animation, performance pass. | 45+ fps on the UHD 620 in all three levels at High quality. Screenshots taken. |
| **9. Documentation + final QA** | README, CODE_WALKTHROUGH, TESTING checklist with results, CG and HCI concept lists mapped to where they appear in the game, known limitations. | A clean-copy launch test following only the README; every unit test passes. |

---

## 7. Risk assessment

| # | Risk | Likelihood / impact | Mitigation (and when) |
|---|---|---|---|
| R1 | **Spotlights/point lights under Ursina's shadow shader.** Ursina's `lit_with_shadows_shader` is built around a directional sun light. Spot and point light contribution may not render with it even though the objects construct fine (confirmed they construct; *visual* effect not yet confirmed). | Medium / High (a CG requirement) | **Stage 0 spike.** Fallbacks in order: (a) Panda3D's per-pixel auto-shader (`setShaderAuto`), which supports all light types natively; (b) a small custom GLSL shader with N spot lights; (c) baked "light cone" meshes plus emissive pools. |
| R2 | **Performance on Intel UHD 620** | Medium / Medium | Measured: 50 fps with shadows, 60 fps combined. Combine static meshes per room, use one shadow caster, provide a Quality setting, and keep the level compact. |
| R3 | **Animated characters (glTF skinning) on Python 3.14 + panda3d-gltf 1.3** | Medium / Low | Stage 0 spike. Procedural segmented characters are the default anyway; imported characters are an upgrade, not a dependency. |
| R4 | **Third-person camera clipping through walls / disorienting orbit** | High if ignored / Medium | Player-to-camera raycast with smoothing, pitch clamp, minimum zoom, and cutscene framing for dialogue. Tested in Stage 1 in a deliberately cramped room. |
| R5 | **Mouse/input conflicts between gameplay and UI** (camera spinning in menus, clicks passing through UI) | High / Medium | A single state machine owns cursor lock and input routing (§2.1). Every UI state is tested for "does the world react?". |
| R6 | **Content volume** (3 levels, ~60 dialogue nodes) threatening completion of M3 | Medium / High | Systems first (Stages 1–4), then missions are data. Every stage ends playable, so if time runs short the polish stage shrinks, never Mission 3. |
| R7 | **Python 3.14 is very new**; a future Ursina/Panda3D update could break things | Low / Medium | Pin `ursina==8.3.0` in requirements. The README states Python 3.14 (tested) and notes 3.12/3.13 as likely compatible but untested. |
| R8 | **Text readability at different resolutions / DPI** (the UHD 620 laptop is 1920×1080 on a small panel) | Medium / Medium | A theme with a minimum font size, a text-size setting, high-contrast panels, and screenshots tested at 1280×720 and 1920×1080. |
| R9 | **Proving it works** — "the window opens" is not "the game works" | — | `tools/autoplay.py` drives real gameplay (move, interact, talk, solve) through each mission with screenshots. Unit tests cover the logic. I also do interactive passes in the real window. |
| R10 | **Save corruption / schema changes** during development | Low / Medium | A versioned schema, validation on load, and a friendly reset prompt. |
| R11 | **Asset licences** (Option B) | Low / High | CC0/OFL only. Each file is recorded in `assets/LICENSES.md` with its source URL. Nothing is downloaded without your OK. |
| R12 | **Scope creep** (stealth, combat, open world) | — | Explicitly excluded. Security spotlights in M3 are atmospheric only. |

---

## 8. Requirement traceability (summary)

| Brief requirement | Where it is satisfied |
|---|---|
| Translation, rotation, scaling | Player and NPC movement; procedural limb rotation; clue pickup (lift, spin, shrink); inspect view rotate and zoom; door slides; spotlight sweeps |
| Camera control | `camera_rig.py`: orbit, zoom, collision, dialogue framing, ending dolly |
| Ambient, directional, spot lighting | `lighting.py` presets per mission; animated flicker and sweep |
| Animation | Walk, idle and talk cycles; door, pickup and board-string animations; UI transitions |
| Selection, highlighting, inspection, collection | `interaction.py`, `inspect_view.py`, `evidence.py` |
| HCI: feedback, consistency, navigation, objectives, instructions, readability, user control, error prevention, confirmations | Toasts and prompts; `ui/theme.py`; state machine with consistent `Esc`; objective HUD; `F1` help; text-size setting; pause/resume; dedupe and disabled-until-valid buttons; confirm dialogs for accuse, quit and overwrite-save |
| Save/progress | `save_system.py` |
| Deliverables | README, requirements, LICENSES, CODE_WALKTHROUGH, TESTING (checklist, results, limitations), CG/HCI lists |
