# OPERATION: PHANTOM

A third-person 3D investigation game in three connected missions, written in
Python with the Ursina engine (Panda3D) as an HCI and Computer Graphics
semester project.

You play Agent Wren of the Sentinel Directorate's internal affairs unit. A
classified encryption design, LANTERN, leaked from a defence contractor.
Every lead points to a code name, PHANTOM. You search rooms, examine evidence
in 3D, question witnesses, expose lies and build the case one deduction at a
time. The trail climbs from a night-shift engineer to a double agent to the
person who assigned you the case.

| | |
|---|---|
| ![Main menu](docs/screenshots/01_menu.png) | ![Mission 1](docs/screenshots/02_m1_office.png) |
| ![Dialogue](docs/screenshots/03_dialogue.png) | ![Evidence inspection](docs/screenshots/04_inspect.png) |
| ![Evidence board](docs/screenshots/07_m2_board.png) | ![Final deduction](docs/screenshots/10_m3_deduction.png) |

---

## 1. Run it

Requirements:
* Windows 10/11, macOS or Linux, with a GPU that supports OpenGL 3.2.
* Python 3.10 or newer. Tested on Python 3.14.3 with Ursina 8.3.0 and
  Panda3D 1.10.16, on an Intel UHD 620 laptop GPU.

```powershell
cd operation-phantom
python -m pip install -r requirements.txt
python main.py
```

Optional flags:

| Flag | Effect |
|---|---|
| `--windowed` | Always open in a window, even if Settings say fullscreen |
| `--size 1280x720` | Window size (default 1600x900) |
| `--fps` | Show the frame-rate counter |

The game saves automatically to `saves/progress.json` (settings to
`saves/settings.json`). Delete the folder to start over, or choose **New Game**.

## 2. Controls

| Action | Keys |
|---|---|
| Move (relative to camera) | `W A S D` |
| Run | `Shift` |
| Orbit camera | Mouse (or arrow keys) |
| Zoom | Mouse wheel |
| Interact: examine, search, talk, use | `E` |
| Case file: evidence, statements, contradictions | `Tab` |
| Show/hide objectives | `O` |
| Evidence board (Mission 2) | `B` |
| Pause / back | `Esc` |
| Help screen | `F1` |
| Dialogue: advance / choose | `Space`, `E`, `Enter` or click / `1`–`9` |
| Inspecting: rotate / tilt / zoom / flip | drag or `A D` / `W S` / wheel / `F` |
| Inspecting: add to case file / cross-reference | `E` / `R` |

Look at an object or a person: it lights up and a prompt such as
`[E] SEARCH  Desk V-14 Drawer` appears. Evidence you have not collected
gives off a faint amber glint.

## 3. How to play each mission

The objectives in the top-left corner always say what to do next. Counters
such as `2/5` show how far along you are.

### Mission 1: The Leak (Veyra Systems, 14th floor, 00:12)
The LANTERN specification was printed and carried out of the building
overnight.
1. **Interview the night staff.** Talk to Dana Cole (systems administrator),
   Marcus Reed (project manager) and Priya Shah (engineer). What they claim is
   recorded as a *statement* in the case file.
2. **Search the floor.** Examine and collect the evidence: the server-room
   access log, the print queue log, the camera-3 maintenance tag, a sticky note
   and a shredded envelope. Some items have a **hidden side**: press `F` while
   inspecting to flip them over.
3. **Expose contradictions.** Open the case file (`Tab`), choose a statement,
   press **Present** and pick the evidence that disproves it. Wrong evidence is
   rejected, with a hint.
4. **Check the alibis** that clear the innocent staff, then **confront the
   culprit**. A confrontation without the decisive physical evidence fails, so
   find it first.
5. **Report** on the secure phone in the lobby.

### Mission 2: The Mole (Sentinel Directorate, operations wing, 08:10)
The PHANTOM code is a Directorate authorisation. Three people could have used
it.
1. **Question the three suspects**: Elena Voss, Tom Brandt and Samuel Okafor.
2. **Search the operations wing**: desks, the bullpen printer, the records
   office, the field office, a gym bag and a shredder tray.
3. **Build the case on the evidence board** in the briefing room (or press
   `B`). Pin a **motive**, the **means** and the **opportunity** to one suspect,
   then **Accuse**. A confirmation dialog appears first. A weak or wrong
   accusation is rejected and the slots that don't hold up turn red.
4. **Interrogate the mole.** Bring the document that proves who gave the
   orders.
5. **Report** to Director Hale from the secure terminal.

### Mission 3: Phantom Identity (Archive Nine, 23:40)
Deputy Director Calder believes the PHANTOM key came from the Director's own
office.
1. **Meet Calder** in the records vault. The archivist at the checkpoint can
   also help.
2. **Search Archive Nine**: the key registry console, evidence locker K, the
   Director's carrel and the facilities records.
3. **Re-examine old evidence** at the review terminal. Items from Missions 1
   and 2 read differently once they are cross-referenced with the archive
   (`R`).
4. **Make the final deduction** at the case table: *who* PHANTOM is, *how*
   LANTERN left Veyra and *why*. Back each answer with one piece of evidence.
   Each answer is marked confirmed, wrong conclusion or weak evidence.
5. **Tell Calder the case is ready**, then **confront PHANTOM**. The ending
   screen shows your times, evidence found and an agent rating.

<details>
<summary><b>Full solution (spoilers)</b></summary>

* **M1:** Present the Server Room Access Log against Reed ("I left at 23:15"),
  the Camera 3 Maintenance Tag against Dana (no ticket number) and the Print
  Queue Log against Priya ("I never printed anything"). The Café Receipt puts
  Reed at Harbour Street at 23:38. The Vending Machine Record puts Priya in the
  break room at 23:46. Someone else used their badge and workstation. Find the
  Badge Encoder Cable behind server rack 4, confront Dana, then phone the
  report in from the lobby.
* **M2:** Brandt: motive = Final Debt Notice, means = Procurement Record,
  opportunity = Vehicle Sign-out Log (the access ledger and locker tag also
  work). Interrogate him with the Encrypted Courier Slip.
* **M3:** Review the Shredded Envelope and the Courier Slip. Final deduction:
  *Hale* with the Authorisation Key Registry; *Cloned badge, printed spec,
  Brandt, locker K, buyer* with Locker K Contents; *Hale sold LANTERN...* with
  Wren's Assignment Memo.
</details>

## 4. Folder structure

```
operation-phantom/
├── main.py                  entry point: window, flags, GameManager
├── requirements.txt         ursina==8.3.0 (pulls in panda3d, pillow, ...)
├── game/
│   ├── config.py            tunables: speeds, camera limits, light budget, save paths
│   ├── manager.py           GameManager: state machine, UI layer stack, mission loading,
│   │                        gameplay actions, autosave, per-frame update
│   ├── save_system.py       JSON save/settings with atomic writes and validation
│   ├── core/                window-free game logic (unit-tested)
│   │   ├── state.py         Clue, Statement, Progress, condition checks
│   │   ├── dialogue.py      branching dialogue runner
│   │   ├── objectives.py    objective tracker with counters and prerequisites
│   │   ├── deduction.py     contradictions (M1), evidence board (M2), final deduction (M3)
│   │   ├── events.py        event bus (HUD refresh, autosave, toasts)
│   │   ├── collision.py     box/circle collision and camera ray tests
│   │   ├── interaction.py   look-at selection, highlight, glint, [E] prompt
│   │   ├── player.py        third-person character controller
│   │   ├── camera_rig.py    orbit/zoom follow camera with collision and focus shots
│   │   ├── clock.py         pausable game clock
│   │   └── util.py          destroy_tree (recursive entity clean-up)
│   ├── missions/            mission data: clues, statements, dialogue, objectives, solutions
│   │   ├── m1_leak.py  m2_mole.py  m3_phantom.py
│   ├── world/               3D world building and rendering
│   │   ├── agency_shader.py GLSL shader: multi-light Blinn-Phong, spot cones, shadows, fog, emission
│   │   ├── lighting.py      LightRig: ambient/directional/point/spot, flicker and sweep animation
│   │   ├── materials.py     procedural textures (carpet, concrete, wood, screens, documents, skyline)
│   │   ├── geometry.py      procedural meshes (boxes, rounded boxes, cylinders, cones...)
│   │   ├── props.py         furniture and set dressing (Kenney models plus procedural props)
│   │   ├── stations.py      interactive objects: terminals, lockers, board, case table...
│   │   ├── characters.py    procedural jointed humanoids with walk/idle animation
│   │   ├── npc.py           NPCs: idle animation, turn-to-face, name tags
│   │   ├── level_base.py    walls with door/window gaps, floors, static batching
│   │   └── levels/          office.py (M1), directorate.py (M2), archive.py (M3)
│   └── ui/                  2D interface
│       ├── theme.py         colours, fonts, sizes
│       ├── widgets.py       panels, buttons, toasts, confirm dialog, Layer base class
│       ├── hud.py           objectives, prompt, hints, case counter, aim dot
│       ├── screens.py       main menu, mission select, briefing, debrief, pause, settings, help, ending
│       ├── dialogue_view.py conversation screen
│       ├── inspect_view.py  3D evidence inspector
│       ├── case_file.py     case file and present-evidence flow
│       ├── board_view.py    evidence board (M2)
│       └── deduction_view.py review terminal and final deduction (M3)
├── assets/                  third-party CC0/OFL assets, see assets/LICENSES.md
├── tests/                   unit tests (logic, saves, mission data integrity)
├── tools/
│   ├── autoplay.py          scripted driver that plays the real game and takes screenshots
│   ├── autoplay_scripts.py  smoke, m1, m2, m3, full, flows, perf scripts
│   ├── grid.py              screenshot contact sheets
│   └── spikes/              experiments kept for reference (level_view.py renders a level)
├── docs/
│   ├── CODE_WALKTHROUGH.md  how the code fits together
│   ├── TESTING.md           CG/HCI concept lists, test checklist, known limitations
│   └── screenshots/
├── PLAN.md                  the approved pre-production plan
└── saves/                   created at run time
```

## 5. Tests

```powershell
python -m unittest discover tests
```
Runs 25 tests: logic, saves, and data integrity across all three missions.

```powershell
python tools/autoplay.py full
```
Plays the whole game, M1 → M2 → M3 → ending, in the real engine and checks
59 assertions on the way. Other scripts: `smoke`, `m1`, `m2`, `m3`,
`flows`, `perf`. Screenshots go to `docs/screenshots/_tmp/`. Add
`PHANTOM_WINDOW=offscreen` (environment variable) to run without a visible
window. This is good for logic checks, but UI screenshots are only correct
onscreen.

See [docs/TESTING.md](docs/TESTING.md) for the checklist and results.

## 6. Documentation
* [docs/CODE_WALKTHROUGH.md](docs/CODE_WALKTHROUGH.md): architecture and a guided tour of the code.
* [docs/TESTING.md](docs/TESTING.md): Computer Graphics and HCI concepts with where to find them, the
  testing checklist, and known limitations.
* [assets/LICENSES.md](assets/LICENSES.md): every third-party asset, its source and licence.

## 7. Credits
Design, code, procedural textures, meshes and characters: the project team.
Furniture models and UI sounds: Kenney (CC0). Music: *Final Captain's Log*,
Ambience Pack 1 (OpenGameArt, CC0). Fonts: Rajdhani and Share Tech Mono (SIL
OFL 1.1). Engine: Ursina / Panda3D.
