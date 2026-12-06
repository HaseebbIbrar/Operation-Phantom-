"""MISSION 3 — PHANTOM IDENTITY: The Final Revelation.

Archive Nine, the Directorate's restricted records facility.  Deputy Director
Iris Calder has traced the PHANTOM key to the Director's own terminal.

The truth: Director Adrian Hale sold LANTERN to a private buyer (Kestrel
Holdings).  He coerced Dana Cole, paid off Tom Brandt, stored the stolen spec
in evidence locker K – a place only he could empty without questions – and
assigned Agent Wren expecting a quick scapegoat (Elena Voss).  The
investigation itself was his cover story.
"""
from game.core.state import Clue, Statement
from game.world.characters import Outfit

NUMBER = 3

INFO = {
    "number": 3,
    "code": "PHANTOM IDENTITY",
    "title": "The Final Revelation",
    "location": "ARCHIVE NINE  //  RESTRICTED FACILITY  //  23:40",
    "briefing": [
        "[ENCRYPTED — DEPUTY DIRECTOR I. CALDER]",
        "Archive Nine stores every seized item the Directorate has ever logged, including evidence locker K.",
        "The PHANTOM authorisation key was issued from a terminal inside the Director's office. I can't prove "
        "who used it. You can.",
        "Search the archive, re-examine what you found at Veyra and in the operations wing, and lay out the "
        "whole chain on the case table. If you are right, there is only one person it can be.",
    ],
    "debrief": [],
    "carry_forward": [],
    "complete_flag": "game_complete",
    "level": "archive",
}

CLUES = [
    Clue("c3_locker_k", "Evidence Locker K Contents", "physical", 3,
         "The printed LANTERN spec with a buyer hand-off note signed 'P'.",
         "Locker K holds a 42-page printout: LANTERN_SPEC_v3, Veyra print-room watermark, WS-12.\n"
         "Clipped to it: 'Kestrel collects Friday. Second instalment on receipt.  — P'\n"
         "Locker sign-out sheet: key K issued to OFFICE OF THE DIRECTOR.",
         prop="printout"),
    Clue("c3_auth_registry", "Authorisation Key Registry", "digital", 3,
         "Code PHANTOM was generated on terminal DIR-01 — the Director's own desk.",
         "AUTHORISATION KEY REGISTRY\n\nKey alias: PHANTOM\nGenerated on: DIR-01 (Office of the Director)\n"
         "Created: 14 Oct 22:51   Uses: 6\nAuthorising credential: A. HALE (biometric)",
         prop="terminal"),
    Clue("c3_assignment_memo", "Wren's Assignment Memo", "document", 3,
         "Hale's private note: 'close the case at the first credible suspect'.",
         "OFFICE OF THE DIRECTOR — INTERNAL\nRe: Veyra incident — Agent Wren\n\n"
         "'Wren is thorough but obedient. Steer toward the liaison team. Close the case at the first credible "
         "suspect (Voss preferred). Do not widen scope.'  — A.H.",
         prop="folder"),
    Clue("c3_audit_denied", "Calder's Denied Audit", "document", 3,
         "Calder's request to audit the Director's key usage was denied by Hale.",
         "REQUEST: Audit of authorisation keys issued from DIR terminals\nRequested by: I. CALDER\n"
         "Decision: DENIED — 'No operational justification.'  A. Hale",
         prop="document"),
    Clue("c3_buyer_mail", "Kestrel Holdings Correspondence", "digital", 3,
         "A private buyer confirming payment to 'P' for LANTERN v3.",
         "FROM: acquisitions@kestrel-holdings (offshore relay)\nTO: P\n\n'First instalment released. Second on "
         "delivery of LANTERN v3 complete. Our client values discretion.'",
         prop="terminal"),
    Clue("c3_stationery", "Stationery Issue Log", "document", 3,
         "Batch SD-DO-117 is issued only to the Office of the Director.",
         "FACILITIES — STATIONERY ISSUE\nBatch SD-DO-117: Embossed envelopes, crest\nIssued to: OFFICE OF THE "
         "DIRECTOR (exclusive)\nSigned: A. Hale",
         prop="document"),
    Clue("c3_calendar", "Hale's Diary Page", "document", 3,
         "Thursday 01:30 — 'Private — Harbour St.'",
         "A page torn from a pocket diary found in the Director's archive carrel:\n\nTHURSDAY\n01:30  Private — Harbour St.\n"
         "Friday   K to Kestrel",
         prop="document"),
]

STATEMENTS = [
    Statement("s3_hale_forged", "Director Hale", "DIR blocks can be forged by anyone with a template.", 3),
    Statement("s3_hale_never", "Director Hale", "I have never set foot in Archive Nine this year.", 3),
]

# Director Hale only walks into the archive once the case is ready (Calder's "ready" line).
NPC_CONDITIONS = {"hale": {"flags": ["hale_arrived"]}}

REVIEW = ["c1_envelope", "c2_courier_slip", "c1_sticky", "c2_locker_tag"]

FINAL = [
    {"id": "who", "question": "Who is PHANTOM?",
     "options": [
         {"id": "hale", "text": "Director Adrian Hale", "correct": True},
         {"id": "calder", "text": "Deputy Director Iris Calder"},
         {"id": "okafor", "text": "Samuel Okafor"},
         {"id": "voss", "text": "Elena Voss"},
     ],
     "evidence": ["c3_auth_registry", "c3_stationery", "c1_envelope", "c3_calendar", "c3_locker_k"]},
    {"id": "how", "question": "How did LANTERN leave Veyra and reach the buyer?",
     "options": [
         {"id": "chain", "text": "Cloned badge, printed spec, Brandt, locker K, buyer", "correct": True},
         {"id": "email", "text": "Priya Shah emailed the files to a buyer"},
         {"id": "drive", "text": "Elena Voss copied the files onto a drive"},
     ],
     "evidence": ["c3_locker_k", "c1_print_log", "c1_sticky", "c2_locker_tag", "c2_brandt_testimony",
                  "c1_encoder_cable", "c1_badge_log"]},
    {"id": "why", "question": "What was the operation really for?",
     "options": [
         {"id": "sale", "text": "Hale sold LANTERN and used this investigation to frame Voss", "correct": True},
         {"id": "exercise", "text": "It was a sanctioned counter-intelligence exercise"},
         {"id": "coup", "text": "Calder staged it to take the Director's job"},
     ],
     "evidence": ["c3_assignment_memo", "c3_buyer_mail", "c3_audit_denied"]},
]

OBJECTIVES = [
    {"id": "o3_calder", "text": "Meet Deputy Director Calder in the records vault",
     "done": {"flags": ["met_calder"]}},
    {"id": "o3_search", "text": "Search Archive Nine for the PHANTOM trail",
     "after": "o3_calder",
     "done": {"clues": ["c3_locker_k", "c3_auth_registry", "c3_assignment_memo", "c3_audit_denied",
                        "c3_buyer_mail", "c3_stationery"]},
     "progress": {"clues": ["c3_locker_k", "c3_auth_registry", "c3_assignment_memo", "c3_audit_denied",
                            "c3_buyer_mail", "c3_stationery"]}},
    {"id": "o3_review", "text": "Re-examine earlier evidence at the review terminal",
     "after": "o3_calder",
     "done": {"flags": ["rev:c1_envelope", "rev:c2_courier_slip"]},
     "progress": {"flags": ["rev:c1_envelope", "rev:c2_courier_slip"]}},
    {"id": "o3_deduce", "text": "Make your final deduction at the case table",
     "after": ["o3_search", "o3_review"], "done": {"flags": ["final_solved"]}},
    {"id": "o3_confront", "text": "Confront Director Hale",
     "after": "o3_deduce", "done": {"flags": ["game_complete"]}},
]

NPCS = {
    "calder": {
        "name": "Iris Calder", "role": "DEPUTY DIRECTOR",
        "outfit": Outfit(jacket=(28, 34, 50), trousers=(26, 28, 36), shirt=(230, 230, 236), skin=(220, 180, 156),
                         hair=(170, 170, 176), hair_style="bun", build="female", has_tie=False, coat=True),
        "start": "intro", "return": "hub",
        "nodes": {
            "intro": {"lines": [
                "Wren. You came alone? Good.",
                "Six weeks ago I asked to audit the keys issued from the Director's terminals. I was refused.",
                "Then LANTERN walked out of Veyra with a Directorate key attached. I don't believe in coincidences.",
                "The archive is yours. The registry terminal, the Director's carrel, locker bank K. Use the review "
                "terminal to look at your old evidence again — things read differently in here."],
                "set": ["met_calder"], "next": "hub"},
            "hub": {"lines": ["What do you need?"], "choices": [
                {"text": "Why trust me with this?", "next": "trust", "once": True},
                {"text": "Why does Archive Nine matter?", "next": "archive", "once": True},
                {"text": "The case is ready. Where is Hale?", "next": "ready", "if": {"flags": ["final_solved"]}},
                {"text": "Back to work.", "next": None},
            ]},
            "trust": {"lines": [
                "Because Hale chose you. He expected you to stop at Voss. You didn't.",
                "That makes you the one person in this building he never planned for."],
                "next": "hub"},
            "archive": {"lines": [
                "Everything seized goes into an evidence locker here. Signing a key out takes Director-level clearance.",
                "If you wanted to hide stolen goods in the safest building in the country, you'd hide them where you are the only one with a key."],
                "next": "hub"},
            "ready": {"lines": [
                "He's here. He came when he heard the archive alarms were silenced. He wants locker K.",
                "Go. I'll have security on the doors."],
                "set": ["hale_arrived"], "next": None},
        },
    },
    "haddad": {
        "name": "Noor Haddad", "role": "ARCHIVIST",
        "outfit": Outfit(jacket=(80, 90, 70), trousers=(50, 46, 40), shirt=(220, 210, 190), skin=(196, 150, 116),
                         hair=(36, 26, 22), hair_style="short", has_tie=False),
        "start": "intro", "return": "hub",
        "nodes": {
            "intro": {"lines": [
                "Noor Haddad, archivist. Deputy Director Calder said to give you whatever you ask for.",
                "Please don't touch the shelves. Anything else, ask."],
                "set": ["met_haddad"], "next": "hub"},
            "hub": {"lines": ["Something I can find for you?"], "choices": [
                {"text": "Who has been signing out locker K?", "next": "locker", "once": True},
                {"text": "Has the Director been here recently?", "next": "visits", "once": True},
                {"text": "How do I use the review terminal?", "next": "review", "once": True},
                {"text": "Thanks, Noor.", "next": None},
            ]},
            "locker": {"lines": [
                "Locker K? Only one key exists, and the sign-out sheet says the Director's office has had it for a month.",
                "The sheet is on the locker bank itself — have a look."],
                "next": "hub"},
            "visits": {"lines": [
                "The Director? Several times this month, late at night. He uses the carrel by the vault — "
                "nobody else is allowed in it."],
                "set": ["haddad_carrel"], "next": "hub"},
            "review": {"lines": [
                "Pick an older item from your case file and the archive cross-references it against our records.",
                "Start with anything carrying a batch number or an authorisation block."],
                "next": "hub"},
        },
    },
    "hale": {
        "name": "Adrian Hale", "role": "DIRECTOR, SENTINEL DIRECTORATE",
        "outfit": Outfit(jacket=(22, 24, 30), trousers=(22, 24, 30), shirt=(236, 238, 242), tie=(140, 20, 30),
                         skin=(226, 190, 164), hair=(200, 200, 204), hair_style="short", coat=True),
        "start": "intro",
        "nodes": {
            "intro": {"lines": [
                "Agent Wren. I closed this case. You were told you were done.",
                "Whatever Calder has been telling you, she's been after my chair for years."],
                "choices": [
                    {"text": "The PHANTOM key was generated on your terminal, with your biometric.", "next": "key"},
                ]},
            "key": {"lines": [
                "DIR blocks can be forged by anyone with a template.",
                "And I have never set foot in Archive Nine this year."],
                "statement": "s3_hale_never",
                "choices": [
                    {"text": "Your stationery delivered the cloning cable to Veyra. Batch SD-DO-117.", "next": "stationery"},
                ]},
            "stationery": {"lines": ["Stationery. You've built a career on envelopes now?"],
                           "choices": [
                               {"text": "Locker K has been signed out to your office for a month. The spec is inside, with Kestrel's note.",
                                "next": "locker"},
                           ]},
            "locker": {"lines": [
                "...",
                "Do you know what LANTERN is worth, Wren? More than this building. More than every pension in it.",
                "The Directorate was going to bury it in a vault and let it rot. Kestrel would have put it to use.",
                "I gave you the easy answer. Voss. She was even angry enough to be believable. You only had to take it."],
                "choices": [
                    {"text": "You assigned me to cover your own leak. It's over, Director.", "next": "end"},
                ]},
            "end": {"lines": [
                "...",
                "Calder's people are on the doors, I assume. Of course they are.",
                "Thorough but obedient. I got half of that right."],
                "set": ["game_complete"], "next": None},
        },
    },
}
